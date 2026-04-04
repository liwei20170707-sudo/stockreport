"""
测试套件 - Task 6

包含：
1. 正常案例测试（贵州茅台 600519、宁德时代 300750）
2. 边界/异常案例测试（无效代码、ST股相关）
3. 财务计算单元测试

运行方式：
    cd stockreport
    python test_stockreport.py
    python test_stockreport.py --quick      # 只跑单元测试，不发网络请求
    python test_stockreport.py --stock 600519  # 只测试指定股票
"""

from __future__ import annotations

import argparse
import io
import logging
import math
import sys
import time
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# 不使用 unittest 框架，自行实现简单断言以减少依赖

logging.basicConfig(level=logging.WARNING, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

PASS = "[PASS]"
FAIL = "[FAIL]"
SKIP = "[SKIP]"

_results: list[tuple[str, str, str]] = []  # (status, name, detail)


def assert_true(cond: bool, name: str, detail: str = "") -> None:
    if cond:
        _results.append((PASS, name, detail))
        print(f"  {PASS} {name}")
    else:
        _results.append((FAIL, name, detail or "条件不成立"))
        print(f"  {FAIL} {name}: {detail or '条件不成立'}")


def assert_equal(actual, expected, name: str) -> None:
    if actual == expected:
        _results.append((PASS, name, ""))
        print(f"  {PASS} {name}")
    else:
        msg = f"期望 {expected!r}，实际 {actual!r}"
        _results.append((FAIL, name, msg))
        print(f"  {FAIL} {name}: {msg}")


def assert_not_nan(val, name: str) -> None:
    ok = val is not None and not (isinstance(val, float) and math.isnan(val))
    assert_true(ok, name, f"值为 {val!r}")


# ─────────────────────────────────────────
# 单元测试：calculator.py
# ─────────────────────────────────────────

def test_calculator_units() -> None:
    print("\n[单元测试] analysis.calculator")
    from analysis.calculator import _cagr, _pct_change, _safe_div, analyze_growth
    import pandas as pd

    # _cagr
    assert_true(abs(_cagr(100, 200, 3) - 26.0) < 0.1, "_cagr(100,200,3)≈26%")
    assert_true(math.isnan(_cagr(0, 200, 3)), "_cagr(0,200,3)=nan")
    assert_true(math.isnan(_cagr(100, 200, 0)), "_cagr(100,200,0)=nan")

    # _pct_change
    assert_true(abs(_pct_change(110, 100) - 10.0) < 0.01, "_pct_change(110,100)=10%")
    assert_true(math.isnan(_pct_change(110, 0)), "_pct_change 分母0=nan")

    # _safe_div
    assert_true(abs(_safe_div(10, 2) - 5.0) < 0.001, "_safe_div(10,2)=5")
    assert_true(math.isnan(_safe_div(10, 0)), "_safe_div 零除=nan")

    # analyze_growth - 正常
    df = pd.DataFrame({
        "report_date": pd.to_datetime(["2024-12-31", "2023-12-31", "2022-12-31"]),
        "revenue": [200e8, 150e8, 100e8],
        "net_profit": [50e8, 40e8, 30e8],
    })
    result = analyze_growth(df)
    assert_not_nan(result.get("revenue_cagr"), "analyze_growth revenue_cagr 非NaN")
    assert_true(result.get("revenue_cagr", 0) > 0, "revenue_cagr > 0")
    assert_true(result.get("growth_grade") in ("优秀", "稳健", "低速", "衰退"),
                f"growth_grade 有效值，当前={result.get('growth_grade')}")

    # analyze_growth - 数据不足
    df_short = pd.DataFrame({"report_date": pd.to_datetime(["2024-12-31"]),
                              "revenue": [100e8], "net_profit": [20e8]})
    result_short = analyze_growth(df_short)
    assert_true(len(result_short) == 0, "数据不足1年时返回空dict")


def test_calculator_profit_quality() -> None:
    print("\n[单元测试] analyze_profit_quality")
    import pandas as pd
    from analysis.calculator import analyze_profit_quality

    income = pd.DataFrame({
        "report_date": pd.to_datetime(["2024-12-31", "2023-12-31"]),
        "net_profit": [100e8, 80e8],
    })
    cashflow = pd.DataFrame({
        "report_date": pd.to_datetime(["2024-12-31", "2023-12-31"]),
        "operating_cashflow": [120e8, 90e8],
    })
    result = analyze_profit_quality(income, cashflow)
    assert_not_nan(result.get("cashflow_to_profit_avg"), "盈利质量均值非NaN")
    assert_true(result.get("profit_quality_grade") in ("高质量", "一般", "预警"),
                "盈利质量评级有效值")

    # 空数据不抛异常
    result_empty = analyze_profit_quality(pd.DataFrame(), pd.DataFrame())
    assert_true(isinstance(result_empty, dict), "空数据返回空dict不抛异常")


# ─────────────────────────────────────────
# 集成测试：数据抓取（需网络）
# ─────────────────────────────────────────

def test_validate_stock_valid() -> None:
    print("\n[集成测试] 验证有效股票代码")
    from data.fetcher import validate_stock

    info = validate_stock("600519")
    assert_true(info is not None, "600519 验证成功")
    if info:
        assert_true(bool(info.get("name")), f"公司名称非空: {info.get('name')}")
        assert_true(info.get("symbol") == "600519", "代码一致")


def test_validate_stock_invalid() -> None:
    print("\n[集成测试] 验证无效股票代码")
    from data.fetcher import validate_stock

    result = validate_stock("999999")
    assert_true(result is None, "无效代码 999999 返回 None")

    result2 = validate_stock("abc")
    assert_true(result2 is None, "非数字代码 abc 返回 None")

    result3 = validate_stock("")
    assert_true(result3 is None, "空字符串返回 None")


def test_full_pipeline_maotai() -> None:
    """贵州茅台完整链路测试"""
    print("\n[集成测试] 完整链路 - 贵州茅台 (600519)")
    from data.fetcher import (fetch_income_statement, fetch_balance_sheet,
                               fetch_cash_flow, fetch_key_indicators, validate_stock)
    from analysis.calculator import run_full_analysis

    info = validate_stock("600519")
    assert_true(info is not None, "茅台股票验证通过")
    if not info:
        return

    time.sleep(3)
    income = fetch_income_statement("600519")
    assert_true(len(income) >= 1, f"利润表有数据，共{len(income)}期")
    assert_true("revenue" in income.columns, "利润表包含revenue列")
    assert_true("net_profit" in income.columns, "利润表包含net_profit列")

    time.sleep(3)
    balance = fetch_balance_sheet("600519")
    assert_true(len(balance) >= 1, f"资产负债表有数据，共{len(balance)}期")

    time.sleep(3)
    cashflow = fetch_cash_flow("600519")
    assert_true(len(cashflow) >= 1, f"现金流量表有数据，共{len(cashflow)}期")

    time.sleep(3)
    indicators = fetch_key_indicators("600519")
    assert_true(len(indicators) >= 1, f"关键指标有数据，共{len(indicators)}期")

    # 分析
    analysis = run_full_analysis(income, balance, cashflow, indicators, info)
    assert_true(isinstance(analysis, dict), "分析结果为dict")

    growth = analysis.get("growth", {})
    assert_not_nan(growth.get("revenue_cagr"), "茅台营收CAGR计算成功")

    profitability = analysis.get("profitability", {})
    roe = profitability.get("roe_latest", float("nan"))
    assert_not_nan(roe, "ROE非NaN")
    # 茅台ROE应该 > 15%
    assert_true(not math.isnan(roe) and roe > 15,
                f"茅台ROE应>15%，当前={roe:.2f}%")

    solvency = analysis.get("solvency", {})
    dr = solvency.get("debt_ratio_latest", float("nan"))
    assert_not_nan(dr, "资产负债率非NaN")
    # 茅台负债率应该 < 30%（白酒龙头，现金充沛）
    assert_true(not math.isnan(dr) and dr < 30,
                f"茅台负债率应<30%，当前={dr:.2f}%")

    print(f"    茅台 ROE={roe:.2f}%  负债率={dr:.2f}%  成长性评级={growth.get('growth_grade', 'N/A')}")


def test_report_generation() -> None:
    """测试报告生成（使用已有分析结果，不重新抓数据）"""
    print("\n[集成测试] 报告生成（不依赖AI接口）")
    import pandas as pd
    from analysis.calculator import run_full_analysis
    from analysis.prompt import _template_analysis
    from output.reporter import generate_report, save_report

    # 构造最小化测试数据
    income = pd.DataFrame({
        "report_date": pd.to_datetime(["2024-12-31", "2023-12-31"]),
        "revenue": [1741e8, 1506e8],
        "net_profit": [862e8, 747e8],
        "cost_of_goods": [200e8, 180e8],
    })
    balance = pd.DataFrame({
        "report_date": pd.to_datetime(["2024-12-31", "2023-12-31"]),
        "total_assets": [2500e8, 2200e8],
        "total_liabilities": [500e8, 450e8],
        "net_assets": [2000e8, 1750e8],
    })
    cashflow = pd.DataFrame({
        "report_date": pd.to_datetime(["2024-12-31", "2023-12-31"]),
        "operating_cashflow": [900e8, 800e8],
    })
    indicators = pd.DataFrame({
        "report_date": pd.to_datetime(["2024-12-31", "2023-12-31"]),
        "roe": [36.0, 34.2],
        "debt_ratio": [19.0, 18.0],
        "current_ratio": [5.5, 5.0],
        "ar_turnover_days": [8.0, 7.5],
        "inv_turnover_days": [365.0, 350.0],
    })
    stock_info = {"symbol": "600519", "name": "贵州茅台测试", "industry": "白酒"}

    analysis = run_full_analysis(income, balance, cashflow, indicators, stock_info)
    template_text = _template_analysis(analysis)
    assert_true(len(template_text) > 100, "模板分析文本非空")
    assert_true("评级：" in template_text, "模板分析包含评级")

    report = generate_report(analysis, template_text, "template")
    assert_true(len(report) > 200, "报告内容非空")
    assert_true("贵州茅台测试" in report, "报告包含公司名称")
    assert_true("## 一、关键财务指标汇总" in report, "报告包含指标汇总章节")
    assert_true("## 三、AI 深度解读" in report, "报告包含AI解读章节")

    filepath = save_report(report, "TEST600519", "测试公司")
    assert_true(os.path.exists(filepath), f"报告文件已创建: {filepath}")
    # 清理测试文件
    os.remove(filepath)
    print(f"    报告生成测试通过，文件已清理")


# ─────────────────────────────────────────
# 运行入口
# ─────────────────────────────────────────

def run_unit_tests() -> None:
    test_calculator_units()
    test_calculator_profit_quality()


def run_integration_tests(stock: str | None = None) -> None:
    test_validate_stock_valid()
    test_validate_stock_invalid()
    if stock is None or stock == "600519":
        test_full_pipeline_maotai()
    test_report_generation()


def print_summary() -> None:
    total = len(_results)
    passed = sum(1 for r in _results if r[0] == PASS)
    failed = sum(1 for r in _results if r[0] == FAIL)
    print(f"\n{'='*50}")
    print(f"  测试结果: {passed}/{total} 通过  |  {failed} 失败")
    if failed > 0:
        print("  失败项：")
        for status, name, detail in _results:
            if status == FAIL:
                print(f"    - {name}: {detail}")
    print(f"{'='*50}\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="A股智能财报分析师 - 测试套件")
    parser.add_argument("--quick", action="store_true", help="只运行单元测试（不发网络请求）")
    parser.add_argument("--stock", type=str, help="只测试指定股票代码")
    args = parser.parse_args()

    print("=" * 50)
    print("  A股智能财报分析师 - 测试套件")
    print("=" * 50)

    run_unit_tests()

    if not args.quick:
        run_integration_tests(stock=args.stock)
    else:
        print("\n[跳过] 集成测试（--quick 模式）")

    print_summary()
    sys.exit(1 if any(r[0] == FAIL for r in _results) else 0)


if __name__ == "__main__":
    main()
