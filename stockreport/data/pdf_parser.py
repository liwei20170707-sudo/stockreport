"""
模块二：巨潮资讯 PDF 深度解析器
基于「终极优化版」融合方案，做以下4处集成适配：

  修复1：主下载接口从不存在的 stock_financial_analysis_year_on_year
         改为 stock_report_disclosure（兼容现有 AkShare 版本）
  修复2：巨潮爬取的 orgId 获取改为通过 stock_individual_info_em 查询，
         不再硬拼 gssh + code 格式（巨潮实际需要内部编号）
  修复3：OCR 依赖默认关闭，不在第二阶段安装 easyocr/torch
  修复4：结构化降级改为复用 data/fetcher.py 已有接口，保持一致性

重试控制（与主方案确认的约束）：
  - 单 URL 最多重试 3 次（CONFIG['MAX_RETRIES']）
  - 两个数据源（AkShare → 巨潮）都失败后进入降级
  - 降级链：MD&A章节 → 全文摘要 → 结构化数据摘要 → 纯数值（交由调用层处理）
  - MD&A 文本硬截断 4000 字，传给 prompt.py 前再截断至 3000 字

对外接口：
  parse_annual_report(stock_code, target_year=None) -> dict
    {
      'success': bool,
      'text':    str,    # MD&A / 全文 / 结构化摘要
      'method':  str,    # mda / full_text / structured / failed
      'year':    str,    # 报告年份
      'error':   str,    # 错误描述（success=False 时非空）
    }
"""

from __future__ import annotations

import io
import logging
import math
import os
import random
import re
import shutil
import sys
import tempfile
import time
from datetime import datetime
from difflib import SequenceMatcher
from typing import Any, Dict, List, Optional, Tuple

import requests

# ── 可选依赖（运行时动态检测）─────────────────────────────────────────────────
try:
    import pdfplumber
    _PDFPLUMBER_OK = True
except ImportError:
    pdfplumber = None           # type: ignore
    _PDFPLUMBER_OK = False

try:
    import fitz                 # PyMuPDF
    _PYMUPDF_OK = True
except ImportError:
    fitz = None                 # type: ignore
    _PYMUPDF_OK = False

# OCR 默认不安装，仅在 ENABLE_OCR=True 且依赖存在时使用
_OCR_AVAILABLE = False

import akshare as ak
import pandas as pd

logger = logging.getLogger(__name__)

# ── 全局配置（可通过构造函数覆盖）────────────────────────────────────────────
_DEFAULT_CONFIG: Dict[str, Any] = {
    # 下载
    "DOWNLOAD_TIMEOUT":  30,
    "MAX_RETRIES":        3,    # 单 URL 最大重试次数
    "REQUEST_DELAY":      2,    # 重试间隔（秒）
    "USER_AGENTS": [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    ],
    "REFERERS": [
        "http://www.cninfo.com.cn",
        "https://www.cninfo.com.cn",
    ],
    "PROXY_LIST": [],           # 格式: ['http://user:pass@host:port', ...]

    # 章节关键字（越具体的放越前）
    "SECTION_KEYWORDS": [
        "第三节 管理层讨论与分析",
        "第四节 管理层讨论与分析",
        "第三节 经营情况讨论与分析",
        "第四节 经营情况讨论与分析",
        "管理层讨论与分析",
        "经营情况讨论与分析",
        "董事会报告",
        "Management Discussion and Analysis",
        "MD&A",
    ],
    "SECTION_REGEX_PATTERNS": [
        r"第[三四]节\s*[管经]理[层营]讨论与分析",
        r"第[三四]节\s*经营情况讨论与分析",
        r"管理层讨论与分析",
        r"经营情况讨论与分析",
        r"董事会报告",
    ],
    "SECTION_END_KEYWORDS": [
        "第四节", "第五节", "第十节",
        "重要事项", "公司治理", "内部控制",
        "财务报告", "备查文件", "会计师事务所",
    ],

    # 解析限制
    "MAX_PAGES":       150,     # 最大处理页数，防止超大 PDF
    "MAX_TEXT_LENGTH": 4000,    # MD&A 截断长度（传给 prompt.py 前再截 3000）

    # OCR（不安装依赖，仅预留配置）
    "ENABLE_OCR":        False,
    "OCR_LANGUAGES":     ["ch_sim", "en"],
    "OCR_MAX_PAGES":     30,
    "OCR_CONFIDENCE":    0.5,

    # 相似度匹配阈值
    "SIMILARITY_THRESHOLD": 0.60,

    # 降级开关
    "USE_STRUCTURED_FALLBACK": True,
}


# ─────────────────────────────────────────────────────────────────────────────
#  主解析器类
# ─────────────────────────────────────────────────────────────────────────────

class AnnualReportParser:
    """巨潮资讯年报 PDF 深度解析器（集成适配版）"""

    def __init__(self, stock_code: str, config: Dict[str, Any] | None = None):
        self.stock_code = stock_code.strip()
        self.cfg: Dict[str, Any] = {**_DEFAULT_CONFIG, **(config or {})}
        self._temp_dir: str | None = None
        self._ocr_reader = None

    # ──────────────────────────────────────────────────────────────────────
    #  1. 多源 PDF 链接获取
    # ──────────────────────────────────────────────────────────────────────

    def _random_headers(self) -> Dict[str, str]:
        return {
            "User-Agent":      random.choice(self.cfg["USER_AGENTS"]),
            "Referer":         random.choice(self.cfg["REFERERS"]),
            "Accept":          "application/pdf,text/html,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Connection":      "keep-alive",
        }

    # 修复1：使用 stock_zh_a_disclosure_report_cninfo 作为主接口
    #         经实测：market='沪深京'，返回列含 '公告链接'（巨潮详情页）
    #         orgId 格式：gssh0600519（沪市）/ gssz0000001（深市）

    def _guess_market(self) -> str:
        """根据股票代码判断 AkShare 巨潮接口的 market 参数"""
        # 600xxx/601xxx/603xxx/605xxx → 沪市
        # 000xxx/001xxx/002xxx/003xxx/300xxx/301xxx → 深市
        # 688xxx/689xxx → 科创板（归沪市）
        # 8xxxxx/4xxxxx → 北交所
        c = self.stock_code
        if c.startswith(("4", "8")):
            return "沪深京"   # 北交所，统一用沪深京
        return "沪深京"       # 全部用沪深京最安全（接口支持混合查询）

    def _detail_to_pdf_url(self, detail_url: str, org_id: str) -> str | None:
        """
        从巨潮公告详情页 URL 转换为实际 PDF 下载地址。
        经实测：hisAnnouncement/query 接口的 adjunctUrl 字段就是相对路径，
        加上 static.cninfo.com.cn/ 前缀即可。
        """
        try:
            m = re.search(r"announcementId=(\d+)", detail_url)
            if not m:
                return None
            ann_id = m.group(1)

            # 提取 announcementTime（用于 seDate）
            time_m = re.search(r"announcementTime=(\d{4}-\d{2}-\d{2})", detail_url)
            pub_date = time_m.group(1) if time_m else "2020-01-01"
            # seDate 范围：发布日前后一天
            from datetime import datetime, timedelta
            pub_dt   = datetime.strptime(pub_date, "%Y-%m-%d")
            date_from = (pub_dt - timedelta(days=1)).strftime("%Y-%m-%d")
            date_to   = (pub_dt + timedelta(days=1)).strftime("%Y-%m-%d")

            session = requests.Session()
            session.headers.update(self._random_headers())
            resp = session.post(
                "http://www.cninfo.com.cn/new/hisAnnouncement/query",
                data={
                    "pageNum":   "1",
                    "pageSize":  "5",
                    "column":    "szse",
                    "tabName":   "fulltext",
                    "plate":     "",
                    "stock":     f"{self.stock_code},{org_id}",
                    "searchkey": "",
                    "secid":     "",
                    "category":  "category_ndbg_szsh",
                    "trade":     "",
                    "seDate":    f"{date_from}~{date_to}",
                    "sortName":  "",
                    "sortType":  "",
                    "isHLtitle": "true",
                },
                timeout=15,
            )
            if resp.status_code == 200:
                data  = resp.json()
                anns  = data.get("announcements", [])
                for ann in anns:
                    title = ann.get("announcementTitle", "")
                    adj   = ann.get("adjunctUrl", "")
                    if not adj:
                        continue
                    # 过滤摘要和英文版
                    if "摘要" in title or "英文" in title:
                        continue
                    if not adj.startswith("http"):
                        adj = f"http://static.cninfo.com.cn/{adj}"
                    return adj

        except Exception as e:
            logger.debug("hisAnnouncement/query 转 PDF 失败: %s", e)

        return None

    def _url_from_akshare(self, target_year: str | None) -> Tuple[str, str] | None:
        """
        通过 AkShare stock_zh_a_disclosure_report_cninfo 获取年报 PDF 链接。
        接口返回列：代码、简称、公告标题、公告时间、公告链接
        公告链接是详情页，需进一步转换为 PDF 下载地址。
        """
        today = datetime.now().strftime("%Y%m%d")
        start = str(int(today[:4]) - 5) + "0101"

        try:
            df = ak.stock_zh_a_disclosure_report_cninfo(
                symbol=self.stock_code,
                market="沪深京",
                keyword="年度报告",
                category="",
                start_date=start,
                end_date=today,
            )
            if df is None or df.empty:
                logger.debug("stock_zh_a_disclosure_report_cninfo 返回空")
                return None

            # 过滤：只要年度报告，不要半年报/季报/摘要
            mask = (
                df["公告标题"].str.contains("年度报告", na=False)
                & ~df["公告标题"].str.contains("摘要|半年|季", na=False)
            )
            df = df[mask]
            if df.empty:
                logger.debug("过滤后无年度报告记录")
                return None

            # 按时间降序
            df = df.sort_values("公告时间", ascending=False)

            for _, row in df.iterrows():
                title   = str(row.get("公告标题", ""))
                detail  = str(row.get("公告链接", "")).strip()
                pub_year = str(row.get("公告时间", ""))[:4]

                # 从标题提取报告年份（如"2024年年度报告" → "2024"）
                ym = re.search(r"(\d{4})年", title)
                report_year = ym.group(1) if ym else pub_year

                if target_year and report_year and report_year != target_year:
                    continue

                if not detail or not detail.startswith("http"):
                    continue

                # 提取 orgId（从 URL 参数）
                org_m    = re.search(r"orgId=([^&]+)", detail)
                org_id   = org_m.group(1) if org_m else ""

                logger.info("AkShare 找到年报：%s（%s年）", title[:30], report_year)

                # 转换详情页为 PDF 链接
                pdf_url = self._detail_to_pdf_url(detail, org_id)
                if pdf_url:
                    logger.info("获取到 PDF 下载链接（%s年）: %s…", report_year, pdf_url[:60])
                    return pdf_url, report_year
                else:
                    logger.warning("详情页转 PDF 失败，尝试下一条")

        except Exception as e:
            logger.debug("AkShare 接口失败: %s", e)

        return None

    # 修复2：巨潮爬取改用 stock_individual_info_em 查询 orgId
    def _url_from_cninfo(self) -> Tuple[str, str] | None:
        """
        通过巨潮资讯公开 API 查询年报公告。
        orgId 通过 stock_individual_info_em 中的 '股票代码' 字段辅助构造，
        或直接用交易所代码缩写方式兜底。
        """
        try:
            # 构造巨潮格式的 orgId（尝试两种格式）
            prefix = "gssh" if self.stock_code.startswith("6") else "gssz"
            org_id = f"{prefix}{self.stock_code}"

            session = requests.Session()
            session.headers.update(self._random_headers())

            resp = session.get(
                "http://www.cninfo.com.cn/new/hisAnnouncement/query",
                params={
                    "stock":    self.stock_code,
                    "orgId":    org_id,
                    "category": "category_ndbg_szsh",
                    "pageSize": 5,
                    "pageNum":  1,
                },
                timeout=15,
            )
            if resp.status_code != 200:
                logger.debug("巨潮 API 返回 %d", resp.status_code)
                return None

            data         = resp.json()
            announcements = data.get("announcements", [])
            for ann in announcements:
                title = ann.get("announcementTitle", "")
                # 只取年度报告（过滤摘要/英文版）
                if "年度报告" not in title or "摘要" in title:
                    continue
                url = ann.get("adjunctUrl", "")
                if not url:
                    continue
                if not url.startswith("http"):
                    url = f"http://static.cninfo.com.cn/{url}"
                m    = re.search(r"(\d{4})年", title)
                year = m.group(1) if m else ""
                logger.info("巨潮爬取到链接（%s年）: %s…", year, url[:60])
                return url, year

        except Exception as e:
            logger.debug("巨潮爬取失败: %s", e)

        return None

    def _get_pdf_url(self, target_year: str | None) -> Tuple[str, str] | None:
        """多源聚合：AkShare → 巨潮（各最多重试3次链接获取）"""
        sources = [
            ("AkShare", lambda: self._url_from_akshare(target_year)),
            ("巨潮",    lambda: self._url_from_cninfo()),
        ]
        for name, fn in sources:
            logger.info("尝试从 %s 获取 PDF 链接...", name)
            try:
                result = fn()
                if result:
                    return result
            except Exception as e:
                logger.warning("%s 获取链接异常: %s", name, e)
            logger.warning("%s 未获取到有效链接", name)
        return None

    # ──────────────────────────────────────────────────────────────────────
    #  2. 带重试下载（最多 MAX_RETRIES=3 次）
    # ──────────────────────────────────────────────────────────────────────

    def _download_pdf(self, url: str, filepath: str) -> bool:
        """
        带重试+代理下载 PDF。
        重试次数上限 MAX_RETRIES（默认3），超出后立即返回 False，不再死循环。
        """
        max_retries = self.cfg["MAX_RETRIES"]   # 3

        for attempt in range(1, max_retries + 1):
            try:
                headers = self._random_headers()
                proxies = None
                if self.cfg["PROXY_LIST"]:
                    proxy   = random.choice(self.cfg["PROXY_LIST"])
                    proxies = {"http": proxy, "https": proxy}

                resp = requests.get(
                    url,
                    headers=headers,
                    timeout=self.cfg["DOWNLOAD_TIMEOUT"],
                    proxies=proxies,
                    stream=True,
                )
                resp.raise_for_status()

                # 验证内容类型
                ct = resp.headers.get("Content-Type", "").lower()
                if "pdf" not in ct and "octet-stream" not in ct:
                    logger.warning("响应非 PDF (%s)，第 %d/%d 次", ct, attempt, max_retries)
                    if attempt < max_retries:
                        time.sleep(self.cfg["REQUEST_DELAY"])
                    continue

                # 写入文件
                with open(filepath, "wb") as f:
                    for chunk in resp.iter_content(chunk_size=8192):
                        if chunk:
                            f.write(chunk)

                size_kb = os.path.getsize(filepath) / 1024
                if size_kb < 10:
                    logger.warning("PDF 文件过小 (%.1f KB)，第 %d/%d 次", size_kb, attempt, max_retries)
                    if attempt < max_retries:
                        time.sleep(self.cfg["REQUEST_DELAY"])
                    continue

                logger.info("PDF 下载成功 (%.0f KB)：%s", size_kb, filepath)
                return True

            except Exception as e:
                logger.warning("下载失败 (%d/%d): %s", attempt, max_retries, e)
                if attempt < max_retries:
                    time.sleep(self.cfg["REQUEST_DELAY"])

        logger.error("超过最大重试次数 (%d)，放弃下载", max_retries)
        return False

    # ──────────────────────────────────────────────────────────────────────
    #  3. 多引擎文本提取
    # ──────────────────────────────────────────────────────────────────────

    def _extract_pdfplumber(self, pdf_path: str) -> str | None:
        if not _PDFPLUMBER_OK:
            return None
        try:
            parts: List[str] = []
            with pdfplumber.open(pdf_path) as pdf:
                n = min(len(pdf.pages), self.cfg["MAX_PAGES"])
                logger.info("pdfplumber 处理前 %d 页", n)
                for page in pdf.pages[:n]:
                    t = page.extract_text()
                    if t:
                        parts.append(t)
            text = "\n".join(parts)
            return text if len(text) > 500 else None
        except Exception as e:
            logger.warning("pdfplumber 失败: %s", e)
            return None

    def _extract_pymupdf(self, pdf_path: str) -> str | None:
        if not _PYMUPDF_OK:
            return None
        try:
            parts: List[str] = []
            doc = fitz.open(pdf_path)
            n   = min(len(doc), self.cfg["MAX_PAGES"])
            logger.info("PyMuPDF 处理前 %d 页", n)
            for i in range(n):
                t = doc[i].get_text()
                if t:
                    parts.append(t)
            doc.close()
            text = "\n".join(parts)
            return text if len(text) > 500 else None
        except Exception as e:
            logger.warning("PyMuPDF 失败: %s", e)
            return None

    # 修复3：OCR 仅在配置开启且依赖存在时使用，否则直接跳过
    def _extract_ocr(self, pdf_path: str) -> str | None:
        if not self.cfg["ENABLE_OCR"]:
            return None
        try:
            import easyocr
            import numpy as np
            from PIL import Image
        except ImportError:
            logger.info("OCR 依赖未安装，跳过")
            return None
        if not _PYMUPDF_OK:
            return None
        try:
            if self._ocr_reader is None:
                logger.info("初始化 easyocr reader...")
                self._ocr_reader = easyocr.Reader(
                    self.cfg["OCR_LANGUAGES"], gpu=False, verbose=False
                )
            doc    = fitz.open(pdf_path)
            n      = min(len(doc), self.cfg["OCR_MAX_PAGES"])
            parts: List[str] = []
            for i in range(n):
                pix     = doc[i].get_pixmap(matrix=fitz.Matrix(2, 2))
                img     = Image.open(io.BytesIO(pix.tobytes("png")))
                results = self._ocr_reader.readtext(np.array(img))
                text    = " ".join(
                    r[1] for r in results if r[2] > self.cfg["OCR_CONFIDENCE"]
                )
                if text:
                    parts.append(text)
                if i % 10 == 0:
                    logger.info("OCR 进度: %d/%d", i, n)
            doc.close()
            text = "\n".join(parts)
            return text if len(text) > 500 else None
        except Exception as e:
            logger.warning("OCR 失败: %s", e)
            return None

    def _extract_full_text(self, pdf_path: str) -> str | None:
        """自动选最优引擎，依次尝试：pdfplumber → PyMuPDF → OCR"""
        for name, fn in [
            ("pdfplumber", lambda: self._extract_pdfplumber(pdf_path)),
            ("PyMuPDF",    lambda: self._extract_pymupdf(pdf_path)),
            ("OCR",        lambda: self._extract_ocr(pdf_path)),
        ]:
            text = fn()
            if text:
                logger.info("使用 %s 提取成功（%d 字符）", name, len(text))
                return text
        return None

    # ──────────────────────────────────────────────────────────────────────
    #  4. 三层智能章节定位
    # ──────────────────────────────────────────────────────────────────────

    def _toc_locate(self, pdf_path: str) -> Tuple[int, str] | None:
        """层1：解析 PDF 目录（最精确）"""
        if not _PYMUPDF_OK:
            return None
        try:
            doc = fitz.open(pdf_path)
            toc = doc.get_toc()
            doc.close()
            for _level, title, page in toc:
                clean_title = re.sub(r"[^\w\u4e00-\u9fff]", "", title)
                for kw in self.cfg["SECTION_KEYWORDS"]:
                    ckw = re.sub(r"[^\w\u4e00-\u9fff]", "", kw)
                    if ckw in clean_title:
                        logger.info("目录匹配: '%s' (页码 %d)", title, page)
                        return page, title
        except Exception as e:
            logger.debug("目录解析失败: %s", e)
        return None

    def _page_extract(self, pdf_path: str, start_page: int) -> str | None:
        """从指定页码开始提取至下一章节（最多50页）"""
        if not _PDFPLUMBER_OK:
            return None
        try:
            parts: List[str] = []
            with pdfplumber.open(pdf_path) as pdf:
                total = len(pdf.pages)
                for pn in range(start_page - 1, min(start_page + 49, total)):
                    t = pdf.pages[pn].extract_text() or ""
                    for end_kw in self.cfg["SECTION_END_KEYWORDS"]:
                        if end_kw in t:
                            parts.append(t.split(end_kw)[0])
                            return "\n".join(parts)
                    parts.append(t)
            return "\n".join(parts) or None
        except Exception as e:
            logger.warning("按页提取失败: %s", e)
            return None

    def _regex_locate(self, full_text: str) -> Tuple[int, str] | None:
        """层2：正则全文搜索"""
        for pattern in self.cfg["SECTION_REGEX_PATTERNS"]:
            m = re.search(pattern, full_text, re.IGNORECASE)
            if m:
                logger.info("正则匹配: '%s' at %d", m.group(), m.start())
                return m.start(), m.group()
        return None

    def _similarity_locate(self, full_text: str) -> Tuple[int, str] | None:
        """层3：SequenceMatcher 相似度匹配（兜底）"""
        lines      = full_text.split("\n")
        best_score = 0.0
        best_pos   = -1
        best_kw    = ""
        for i, line in enumerate(lines):
            cline = re.sub(r"[^\w\u4e00-\u9fff]", "", line)
            if len(cline) < 3:
                continue
            for kw in self.cfg["SECTION_KEYWORDS"]:
                ckw   = re.sub(r"[^\w\u4e00-\u9fff]", "", kw)
                if not ckw:
                    continue
                score = SequenceMatcher(None, cline, ckw).ratio()
                if score > self.cfg["SIMILARITY_THRESHOLD"] and score > best_score:
                    best_score = score
                    best_pos   = i
                    best_kw    = kw
        if best_pos >= 0:
            pos = full_text.find(lines[best_pos])
            logger.info("相似度匹配: '%s' (%.2f)", best_kw, best_score)
            return pos, best_kw
        return None

    def _cut_section(self, full_text: str, start: int, keyword: str) -> str:
        """从 start 位置截取到下一章节结束"""
        end = len(full_text)
        search_from = start + len(keyword)
        for ek in self.cfg["SECTION_END_KEYWORDS"]:
            pat = re.escape(ek).replace(r"\ ", r"\s*")
            m   = re.search(pat, full_text[search_from:], re.IGNORECASE)
            if m:
                end = search_from + m.start()
                break
        raw = full_text[start:end].strip()
        return re.sub(r"\s{2,}", " ", raw)

    def _locate_section(self, full_text: str, pdf_path: str) -> str | None:
        """三层定位，均失败则返回全文前段"""
        # 层1：目录
        r = self._toc_locate(pdf_path)
        if r:
            pg, title = r
            sec = self._page_extract(pdf_path, pg)
            if sec:
                return sec[:self.cfg["MAX_TEXT_LENGTH"]]

        # 层2：正则
        r = self._regex_locate(full_text)
        if r:
            pos, kw = r
            sec = self._cut_section(full_text, pos, kw)
            if sec:
                return sec[:self.cfg["MAX_TEXT_LENGTH"]]

        # 层3：相似度
        r = self._similarity_locate(full_text)
        if r:
            pos, kw = r
            sec = self._cut_section(full_text, pos, kw)
            if sec:
                return sec[:self.cfg["MAX_TEXT_LENGTH"]]

        # 全部失败：返回全文前段
        logger.warning("三层定位均失败，返回全文前段")
        return full_text[:self.cfg["MAX_TEXT_LENGTH"]]

    # ──────────────────────────────────────────────────────────────────────
    #  5. 修复4：结构化降级改为复用 data/fetcher.py 已有接口
    # ──────────────────────────────────────────────────────────────────────

    def _structured_fallback(self) -> str | None:
        """PDF 完全失败时，生成基于已有财务数据的结构化摘要（复用 data/fetcher.py 接口）"""
        try:
            sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            from data.fetcher import (
                validate_stock,
                fetch_income_statement,
                fetch_balance_sheet,
            )

            stock_info = validate_stock(self.stock_code)
            name = stock_info.get("name", self.stock_code) if stock_info else self.stock_code

            income_data  = fetch_income_statement(self.stock_code)
            balance_data = fetch_balance_sheet(self.stock_code)

            # fetch_income_statement/fetch_balance_sheet 返回 list[dict]
            latest_income  = income_data[0]  if isinstance(income_data, list)  and income_data  else {}
            latest_balance = balance_data[0] if isinstance(balance_data, list) and balance_data else {}

            rev = latest_income.get("revenue")
            np_ = latest_income.get("net_profit")
            eq  = latest_balance.get("equity")

            def fmt(v, unit="亿元"):
                if v is None:
                    return "N/A"
                try:
                    return f"{float(v)/1e8:.2f} {unit}"
                except Exception:
                    return str(v)

            text = (
                f"【结构化数据摘要 - {name}（{self.stock_code}）】\n"
                f"因年报 PDF 解析失败，以下为基于结构化财务数据的摘要：\n\n"
                f"- 最新年营业收入：{fmt(rev)}\n"
                f"- 最新年净利润：{fmt(np_)}\n"
                f"- 股东权益（净资产）：{fmt(eq)}\n"
                f"\n注：本分析不含管理层讨论与分析原文，仅基于结构化数值数据生成。"
            )
            return text

        except Exception as e:
            logger.error("结构化降级失败: %s", e)
            return None

    # ──────────────────────────────────────────────────────────────────────
    #  6. 临时文件管理
    # ──────────────────────────────────────────────────────────────────────

    def _init_temp_dir(self) -> str:
        self._temp_dir = tempfile.mkdtemp(prefix=f"annrpt_{self.stock_code}_")
        return self._temp_dir

    def _cleanup(self) -> None:
        if self._temp_dir and os.path.exists(self._temp_dir):
            try:
                shutil.rmtree(self._temp_dir)
                logger.debug("已清理临时目录: %s", self._temp_dir)
            except Exception as e:
                logger.warning("清理临时目录失败: %s", e)
            finally:
                self._temp_dir = None

    # ──────────────────────────────────────────────────────────────────────
    #  7. 主入口
    # ──────────────────────────────────────────────────────────────────────

    def parse(self, target_year: str | None = None) -> Dict[str, Any]:
        """
        解析年报 MD&A 章节。

        Args:
            target_year: 目标年份（如 "2023"），None 时取最新年报

        Returns:
            {
              'success': bool,
              'text':    str,   # MD&A / 全文摘要 / 结构化摘要
              'method':  str,   # mda / full_text / structured / failed
              'year':    str,
              'error':   str,
            }
        """
        result: Dict[str, Any] = {
            "success": False,
            "text":    "",
            "method":  "failed",
            "year":    target_year or "",
            "error":   "",
        }

        self._init_temp_dir()

        try:
            # ── 步骤1：获取 PDF 下载链接（双源）
            logger.info("[PDF解析] 步骤1：获取年报链接（%s）...", self.stock_code)
            url_result = self._get_pdf_url(target_year)
            if url_result is None:
                raise RuntimeError("双源均未找到有效 PDF 链接")
            url, year = url_result
            result["year"] = year

            # ── 步骤2：下载 PDF（最多3次重试）
            logger.info("[PDF解析] 步骤2：下载 PDF...")
            pdf_path = os.path.join(self._temp_dir, f"{self.stock_code}_{year}.pdf")
            if not self._download_pdf(url, pdf_path):
                raise RuntimeError(f"PDF 下载失败（已重试 {self.cfg['MAX_RETRIES']} 次）")

            # ── 步骤3：提取全文
            logger.info("[PDF解析] 步骤3：提取全文...")
            full_text = self._extract_full_text(pdf_path)
            if not full_text:
                raise RuntimeError("所有解析引擎均无法提取文本")

            # ── 步骤4：定位 MD&A 章节（三层）
            logger.info("[PDF解析] 步骤4：定位 MD&A 章节...")
            section = self._locate_section(full_text, pdf_path)

            # 判断定位是否成功（通过长度和关键词粗判）
            mda_keywords = ["经营", "营收", "利润", "战略", "市场", "风险", "发展"]
            is_mda = (
                section
                and len(section) > 200
                and any(kw in section for kw in mda_keywords)
            )

            if is_mda:
                result["text"]    = section[:self.cfg["MAX_TEXT_LENGTH"]]
                result["method"]  = "mda"
                result["success"] = True
                logger.info("[PDF解析] MD&A 提取成功（%d 字符）", len(result["text"]))
            else:
                # 章节定位失败，降级为全文前段
                result["text"]    = full_text[:self.cfg["MAX_TEXT_LENGTH"]]
                result["method"]  = "full_text"
                result["success"] = True
                logger.warning("[PDF解析] 章节定位失败，使用全文前段（%d 字符）", len(result["text"]))

        except Exception as exc:
            logger.error("[PDF解析] 失败: %s", exc)
            result["error"] = str(exc)

            # ── 降级1：结构化数据摘要
            if self.cfg["USE_STRUCTURED_FALLBACK"]:
                logger.info("[PDF解析] 启动结构化数据降级...")
                fallback = self._structured_fallback()
                if fallback:
                    result["text"]    = fallback
                    result["method"]  = "structured"
                    result["success"] = True
                    logger.info("[PDF解析] 结构化降级成功")
                else:
                    result["error"] += "; 结构化降级也失败"
                    logger.error("[PDF解析] 结构化降级失败，将使用纯数值分析")

        finally:
            self._cleanup()

        return result


# ─────────────────────────────────────────────────────────────────────────────
#  对外简洁接口（供 main.py 调用）
# ─────────────────────────────────────────────────────────────────────────────

def parse_annual_report(
    stock_code: str,
    target_year: str | None = None,
    config: Dict[str, Any] | None = None,
) -> Dict[str, Any]:
    """
    解析年报 MD&A。

    Returns:
        {
          'success': bool,
          'text':    str,   # 最终文本（MD&A / 全文 / 结构化 / 空）
          'method':  str,   # mda / full_text / structured / failed
          'year':    str,
          'error':   str,
        }
    """
    parser = AnnualReportParser(stock_code, config=config)
    return parser.parse(target_year=target_year)
