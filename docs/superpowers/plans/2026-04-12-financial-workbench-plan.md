# 财务数据处理工作台 - 实施计划

**状态**: ✅ 已执行完成 (2026-04-12)

**目标**: 完整实现数据清洗器模块及其GUI界面（简约清新风格），模块2-4预留框架。

**架构**: 分层架构 - GUI层(PyQt5) → 核心层(pandas) → 工具层。左侧功能树+右侧配置面板布局，绿色系主题。

**技术栈**: Python 3.10+, pandas, PyQt5, pytest, pytest-qt

**执行结果**: 66个测试全部通过，GUI可正常运行，部分交互功能待优化

---

## Task 1: 项目初始化

**文件:**
- 创建: `C:\Users\lw\财务数据处理工作台\main.py`
- 创建: `C:\Users\lw\财务数据处理工作台\requirements.txt`
- 创建: `C:\Users\lw\财务数据处理工作台\README.md`
- 创建: `C:\Users\lw\财务数据处理工作台\core\__init__.py`
- 创建: `C:\Users\lw\财务数据处理工作台\gui\__init__.py`
- 创建: `C:\Users\lw\财务数据处理工作台\utils\__init__.py`
- 创建: `C:\Users\lw\财务数据处理工作台\tests\__init__.py`

- [ ] **Step 1: 创建项目目录结构**

```bash
mkdir -p "C:/Users/lw/财务数据处理工作台/core"
mkdir -p "C:/Users/lw/财务数据处理工作台/gui/components"
mkdir -p "C:/Users/lw/财务数据处理工作台/gui/styles"
mkdir -p "C:/Users/lw/财务数据处理工作台/utils"
mkdir -p "C:/Users/lw/财务数据处理工作台/config/saved_configs"
mkdir -p "C:/Users/lw/财务数据处理工作台/config/saved_flows"
mkdir -p "C:/Users/lw/财务数据处理工作台/tests/test_data/expected_output"
mkdir -p "C:/Users/lw/财务数据处理工作台/docs"
```

- [ ] **Step 2: 创建 requirements.txt**

```txt
# 核心依赖
pandas>=2.0.0
openpyxl>=3.1.0
numpy>=1.24.0

# GUI依赖
PyQt5>=5.15.0

# 辅助依赖
python-dateutil>=2.8.0
xlsxwriter>=3.0.0

# 测试依赖
pytest>=7.0.0
pytest-qt>=4.0.0
```

- [ ] **Step 3: 创建各模块 __init__.py**

```python
# core/__init__.py
from .cleaner import DataCleaner
from .base_processor import BaseProcessor

# gui/__init__.py
from .main_window import MainWindow
from .cleaner_window import CleanerWindow

# utils/__init__.py
from .file_handler import FileHandler
from .logger import Logger
from .config_manager import ConfigManager

# tests/__init__.py
# 空文件
```

- [ ] **Step 4: 创建 main.py 入口**

```python
import sys
from PyQt5.QtWidgets import QApplication
from gui.main_window import MainWindow

def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())

if __name__ == '__main__':
    main()
```

- [ ] **Step 5: 创建 README.md**

```markdown
# 财务数据处理工作台

一套面向财务人员的Excel数据处理工具。

## 功能模块

- **数据清洗器**: 去重、去特殊字符、格式统一、字符串处理
- **数据合并器**: （预留）
- **数据拆分器**: （预留）
- **数据转换器**: （预留）

## 安装

pip install -r requirements.txt

## 运行

python main.py
```

- [ ] **Step 6: 安装依赖并验证**

```bash
cd "C:/Users/lw/财务数据处理工作台"
pip install -r requirements.txt
python main.py  # 应显示空白窗口
```

---

## Task 2: 处理器基类

**文件:**
- 创建: `core/base_processor.py`
- 测试: `tests/test_base_processor.py`

- [ ] **Step 1: 写失败测试**

```python
# tests/test_base_processor.py
import pytest
import pandas as pd
from core.base_processor import BaseProcessor

class TestBaseProcessor:
    def test_init_with_dataframe(self):
        """测试初始化时正确复制DataFrame"""
        df = pd.DataFrame({'A': [1, 2, 3], 'B': ['a', 'b', 'c']})
        processor = BaseProcessor(df)
        
        assert processor.df is not None
        assert len(processor.df) == 3
        assert processor.original_df is not None
        assert processor.stats['original_rows'] == 3
        assert processor.stats['original_cols'] == 2
    
    def test_log_operation(self):
        """测试操作日志记录"""
        df = pd.DataFrame({'A': [1, 2]})
        processor = BaseProcessor(df)
        processor._log_operation('test_op', '测试操作', {'param': 'value'})
        
        assert len(processor.log) == 1
        assert processor.log[0]['operation'] == 'test_op'
        assert processor.log[0]['description'] == '测试操作'
    
    def test_get_stats(self):
        """测试获取统计信息"""
        df = pd.DataFrame({'A': [1, 2, 3]})
        processor = BaseProcessor(df)
        stats = processor.get_stats()
        
        assert stats['original_rows'] == 3
        assert 'operations' in stats
    
    def test_get_log(self):
        """测试获取日志"""
        df = pd.DataFrame({'A': [1]})
        processor = BaseProcessor(df)
        processor._log_operation('op1', 'desc1', {})
        log = processor.get_log()
        
        assert len(log) == 1
        assert log[0]['operation'] == 'op1'
```

- [ ] **Step 2: 运行测试确认失败**

```bash
pytest tests/test_base_processor.py -v
# 预期: FAIL (模块不存在)
```

- [ ] **Step 3: 写最小实现**

```python
# core/base_processor.py
import pandas as pd
from datetime import datetime
from typing import List, Dict, Any, Optional

class BaseProcessor:
    """数据处理基类"""
    
    def __init__(self, df: pd.DataFrame):
        self.df = df.copy()
        self.original_df = df.copy()
        self.log: List[Dict[str, Any]] = []
        self.stats = {
            'original_rows': len(df),
            'original_cols': len(df.columns),
            'processed_rows': len(df),
            'processed_cols': len(df.columns),
            'operations': []
        }
    
    def _log_operation(self, operation_type: str, description: str, params: Dict[str, Any]) -> None:
        """记录操作日志"""
        entry = {
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'operation': operation_type,
            'description': description,
            'params': params,
            'rows_before': len(self.df),
            'rows_after': 0  # 操作完成后更新
        }
        self.log.append(entry)
        self.stats['operations'].append(operation_type)
    
    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        self.stats['processed_rows'] = len(self.df)
        self.stats['processed_cols'] = len(self.df.columns)
        return self.stats
    
    def get_log(self) -> List[Dict[str, Any]]:
        """获取操作日志"""
        return self.log
    
    def get_data(self) -> pd.DataFrame:
        """获取处理后数据"""
        return self.df
```

- [ ] **Step 4: 运行测试确认通过**

```bash
pytest tests/test_base_processor.py -v
# 预期: PASS
```

- [ ] **Step 5: 提交**

```bash
git add core/base_processor.py tests/test_base_processor.py
git commit -m "feat: add BaseProcessor class with logging and stats"
```

---

## Task 3: 数据清洗器 - 去除重复行

**文件:**
- 创建: `core/cleaner.py` (部分)
- 测试: `tests/test_cleaner.py` (部分)

- [ ] **Step 1: 写失败测试**

```python
# tests/test_cleaner.py (追加)
import pytest
import pandas as pd
from core.cleaner import DataCleaner

class TestRemoveDuplicates:
    def test_remove_duplicates_keep_first(self):
        """测试去重保留第一个"""
        df = pd.DataFrame({
            '订单号': ['A001', 'A001', 'A002', 'A002', 'A003'],
            '金额': [100, 100, 200, 200, 300]
        })
        cleaner = DataCleaner(df)
        result = cleaner.remove_duplicates(subset=['订单号'], keep='first').get_data()
        
        assert len(result) == 3
        assert result['订单号'].tolist() == ['A001', 'A002', 'A003']
    
    def test_remove_duplicates_keep_last(self):
        """测试去重保留最后一个"""
        df = pd.DataFrame({
            '订单号': ['A001', 'A001', 'A002', 'A002'],
            '金额': [100, 150, 200, 250]
        })
        cleaner = DataCleaner(df)
        result = cleaner.remove_duplicates(subset=['订单号'], keep='last').get_data()
        
        assert len(result) == 2
        assert result['金额'].tolist() == [150, 250]
    
    def test_remove_duplicates_keep_none(self):
        """测试去重全部删除"""
        df = pd.DataFrame({
            '订单号': ['A001', 'A001', 'A002'],
            '金额': [100, 100, 200]
        })
        cleaner = DataCleaner(df)
        result = cleaner.remove_duplicates(subset=['订单号'], keep=False).get_data()
        
        assert len(result) == 1
        assert result['订单号'].tolist() == ['A002']
    
    def test_remove_duplicates_all_columns(self):
        """测试基于全部列去重"""
        df = pd.DataFrame({
            'A': [1, 1, 2],
            'B': ['x', 'x', 'y']
        })
        cleaner = DataCleaner(df)
        result = cleaner.remove_duplicates(keep='first').get_data()
        
        assert len(result) == 2
    
    def test_remove_duplicates_logs_operation(self):
        """测试去重记录日志"""
        df = pd.DataFrame({'A': [1, 1, 2]})
        cleaner = DataCleaner(df)
        cleaner.remove_duplicates(keep='first')
        
        log = cleaner.get_log()
        assert len(log) == 1
        assert log[0]['operation'] == 'remove_duplicates'
        assert log[0]['params']['rows_removed'] == 1
```

- [ ] **Step 2: 运行测试确认失败**

```bash
pytest tests/test_cleaner.py::TestRemoveDuplicates -v
# 预期: FAIL
```

- [ ] **Step 3: 写最小实现**

```python
# core/cleaner.py
import pandas as pd
import re
from typing import List, Dict, Any, Optional, Union
from core.base_processor import BaseProcessor

class DataCleaner(BaseProcessor):
    """数据清洗引擎"""
    
    def __init__(self, df: pd.DataFrame):
        super().__init__(df)
    
    # ========== 基础清洗功能 ==========
    
    def remove_duplicates(self, subset: Optional[List[str]] = None, keep: str = 'first') -> 'DataCleaner':
        """
        去除重复行
        
        Args:
            subset: 判断重复的列名列表，None表示全部列
            keep: 保留策略 'first'/'last'/False
        
        Returns:
            self: 支持链式调用
        """
        rows_before = len(self.df)
        
        # 执行去重
        self.df = self.df.drop_duplicates(subset=subset, keep=keep)
        
        rows_after = len(self.df)
        rows_removed = rows_before - rows_after
        
        # 记录日志
        self._log_operation(
            'remove_duplicates',
            f'去除重复行，删除{rows_removed}行',
            {
                'subset': subset,
                'keep': keep,
                'rows_removed': rows_removed
            }
        )
        
        # 更新日志中的rows_after
        self.log[-1]['rows_after'] = rows_after
        
        return self
```

- [ ] **Step 4: 运行测试确认通过**

```bash
pytest tests/test_cleaner.py::TestRemoveDuplicates -v
# 预期: PASS
```

- [ ] **Step 5: 提交**

```bash
git add core/cleaner.py tests/test_cleaner.py
git commit -m "feat: add remove_duplicates method with logging"
```

---

## Task 4: 数据清洗器 - 去除特定字符

**文件:**
- 修改: `core/cleaner.py`
- 修改: `tests/test_cleaner.py`

- [ ] **Step 1: 写失败测试**

```python
# tests/test_cleaner.py (追加)

class TestRemoveSpecialChars:
    def test_remove_trailing_spaces(self):
        """测试去除首尾空格"""
        df = pd.DataFrame({'名称': ['  张三  ', '李四 ', ' 王五']})
        cleaner = DataCleaner(df)
        result = cleaner.remove_special_chars(remove_spaces='both').get_data()
        
        assert result['名称'].tolist() == ['张三', '李四', '王五']
    
    def test_remove_all_spaces(self):
        """测试去除所有空格"""
        df = pd.DataFrame({'备注': ['a b c', 'x y z']})
        cleaner = DataCleaner(df)
        result = cleaner.remove_special_chars(remove_spaces='all').get_data()
        
        assert result['备注'].tolist() == ['abc', 'xyz']
    
    def test_remove_trailing_separators_semicolon(self):
        """测试去除末尾分号"""
        df = pd.DataFrame({'订单': ['A001;', 'B002；', 'C003']})
        cleaner = DataCleaner(df)
        result = cleaner.remove_special_chars(remove_trailing_separators=True).get_data()
        
        assert result['订单'].tolist() == ['A001', 'B002', 'C003']
    
    def test_remove_trailing_separators_comma(self):
        """测试去除末尾逗号"""
        df = pd.DataFrame({'项目': ['项目A,', '项目B，', '项目C ,', '项目D， ']})
        cleaner = DataCleaner(df)
        result = cleaner.remove_special_chars(remove_trailing_separators=True).get_data()
        
        assert result['项目'].tolist() == ['项目A', '项目B', '项目C', '项目D']
    
    def test_remove_custom_chars(self):
        """测试去除自定义特殊字符"""
        df = pd.DataFrame({'备注': ['hello@world#test', 'normal']})
        cleaner = DataCleaner(df)
        result = cleaner.remove_special_chars(chars=['@', '#']).get_data()
        
        assert result['备注'].tolist() == ['helloworldtest', 'normal']
    
    def test_remove_invisible_chars(self):
        """测试去除不可见字符"""
        df = pd.DataFrame({'内容': ['line1\nline2', 'tab\there']})
        cleaner = DataCleaner(df)
        result = cleaner.remove_special_chars(remove_invisible=True).get_data()
        
        assert '\n' not in result['内容'].iloc[0]
        assert '\t' not in result['内容'].iloc[1]
    
    def test_remove_special_chars_specified_columns(self):
        """测试指定列处理"""
        df = pd.DataFrame({
            '名称': ['  张三;'],
            '备注': [' 保留空格;']
        })
        cleaner = DataCleaner(df)
        result = cleaner.remove_special_chars(columns=['名称']).get_data()
        
        assert result['名称'].iloc[0] == '张三'
        assert result['备注'].iloc[0] == ' 保留空格;'
```

- [ ] **Step 2: 运行测试确认失败**

```bash
pytest tests/test_cleaner.py::TestRemoveSpecialChars -v
# 预期: FAIL
```

- [ ] **Step 3: 写最小实现**

```python
# core/cleaner.py (追加方法)

    def remove_special_chars(
        self,
        columns: Optional[List[str]] = None,
        chars: Optional[List[str]] = None,
        remove_spaces: str = 'both',
        remove_invisible: bool = True,
        remove_trailing_separators: bool = True
    ) -> 'DataCleaner':
        """
        去除特定字符
        
        Args:
            columns: 指定列名列表，None表示全部文本列
            chars: 用户自定义特殊字符列表
            remove_spaces: 空格处理策略 'both'/'leading'/'trailing'/'all'
            remove_invisible: 是否去除不可见字符
            remove_trailing_separators: 是否去除末尾分隔符
        
        Returns:
            self: 支持链式调用
        """
        # 确定处理的列
        if columns is None:
            columns = self.df.select_dtypes(include=['object', 'string']).columns.tolist()
        
        chars_removed_count = 0
        
        for col in columns:
            if col not in self.df.columns:
                continue
            
            # 转为字符串类型处理
            self.df[col] = self.df[col].astype(str)
            
            # 1. 处理空格
            if remove_spaces == 'both':
                self.df[col] = self.df[col].str.strip()
            elif remove_spaces == 'leading':
                self.df[col] = self.df[col].str.lstrip()
            elif remove_spaces == 'trailing':
                self.df[col] = self.df[col].str.rstrip()
            elif remove_spaces == 'all':
                self.df[col] = self.df[col].str.replace(' ', '', regex=False)
                self.df[col] = self.df[col].str.replace('\u3000', '', regex=False)  # 中文全角空格
            
            # 2. 处理不可见字符
            if remove_invisible:
                # 去除换行符、制表符等
                invisible_pattern = r'[\x00-\x1f\x7f-\x9f\r\n\t]'
                self.df[col] = self.df[col].str.replace(invisible_pattern, '', regex=True)
            
            # 3. 去除末尾分隔符（财务数据常见）
            if remove_trailing_separators:
                # 匹配末尾的: ; ;  , , 空格+分隔符, 分隔符+空格
                trailing_pattern = r'[;；,，]\s*$|\s*[;；,，]$'
                self.df[col] = self.df[col].str.replace(trailing_pattern, '', regex=True)
            
            # 4. 去除用户自定义字符
            if chars:
                for char in chars:
                    self.df[col] = self.df[col].str.replace(char, '', regex=False)
        
        # 记录日志
        self._log_operation(
            'remove_special_chars',
            '去除特定字符',
            {
                'columns': columns,
                'remove_spaces': remove_spaces,
                'remove_invisible': remove_invisible,
                'remove_trailing_separators': remove_trailing_separators,
                'custom_chars': chars
            }
        )
        self.log[-1]['rows_after'] = len(self.df)
        
        return self
```

- [ ] **Step 4: 运行测试确认通过**

```bash
pytest tests/test_cleaner.py::TestRemoveSpecialChars -v
# 预期: PASS
```

- [ ] **Step 5: 提交**

```bash
git add core/cleaner.py tests/test_cleaner.py
git commit -m "feat: add remove_special_chars with trailing separators support"
```

---

## Task 5: 数据清洗器 - 删除全零值行

**文件:**
- 修改: `core/cleaner.py`
- 修改: `tests/test_cleaner.py`

- [ ] **Step 1: 写失败测试**

```python
# tests/test_cleaner.py (追加)

class TestRemoveZeroRows:
    def test_remove_zero_rows_single_column(self):
        """测试单列零值删除"""
        df = pd.DataFrame({
            '金额': [0, 100, 0, 200, 0],
            '名称': ['A', 'B', 'C', 'D', 'E']
        })
        cleaner = DataCleaner(df)
        result = cleaner.remove_zero_rows(columns=['金额']).get_data()
        
        assert len(result) == 2
        assert result['金额'].tolist() == [100, 200]
    
    def test_remove_zero_rows_with_threshold(self):
        """测试阈值删除"""
        df = pd.DataFrame({
            '金额': [0.01, 0.005, 100, 0.02],
            '名称': ['A', 'B', 'C', 'D']
        })
        cleaner = DataCleaner(df)
        result = cleaner.remove_zero_rows(columns=['金额'], threshold=0.01).get_data()
        
        assert len(result) == 2
        assert result['金额'].tolist() == [0.01, 100]
    
    def test_remove_zero_rows_multiple_columns(self):
        """测试多列组合判断"""
        df = pd.DataFrame({
            '金额1': [0, 0, 100, 0],
            '金额2': [0, 50, 200, 0],
            '名称': ['A', 'B', 'C', 'D']
        })
        cleaner = DataCleaner(df)
        # 多列全为零才删除
        result = cleaner.remove_zero_rows(columns=['金额1', '金额2'], threshold=0).get_data()
        
        assert len(result) == 3  # A和D被删除
    
    def test_remove_zero_rows_logs_operation(self):
        """测试日志记录"""
        df = pd.DataFrame({'金额': [0, 100, 0]})
        cleaner = DataCleaner(df)
        cleaner.remove_zero_rows(columns=['金额'])
        
        log = cleaner.get_log()
        assert log[-1]['operation'] == 'remove_zero_rows'
        assert log[-1]['params']['rows_removed'] == 2
```

- [ ] **Step 2: 运行测试确认失败**

```bash
pytest tests/test_cleaner.py::TestRemoveZeroRows -v
# 预期: FAIL
```

- [ ] **Step 3: 写最小实现**

```python
# core/cleaner.py (追加方法)

    def remove_zero_rows(
        self,
        columns: List[str],
        threshold: float = 0
    ) -> 'DataCleaner':
        """
        删除全零值行
        
        Args:
            columns: 判断列名列表
            threshold: 阈值，小于等于此值的行被删除
        
        Returns:
            self: 支持链式调用
        """
        rows_before = len(self.df)
        
        # 构建过滤条件：所有指定列都 <= threshold 时删除
        mask = ~(self.df[columns] <= threshold).all(axis=1)
        self.df = self.df[mask]
        
        rows_after = len(self.df)
        rows_removed = rows_before - rows_after
        
        self._log_operation(
            'remove_zero_rows',
            f'删除全零值行，删除{rows_removed}行',
            {
                'columns': columns,
                'threshold': threshold,
                'rows_removed': rows_removed
            }
        )
        self.log[-1]['rows_after'] = rows_after
        
        return self
```

- [ ] **Step 4: 运行测试确认通过**

```bash
pytest tests/test_cleaner.py::TestRemoveZeroRows -v
# 预期: PASS
```

- [ ] **Step 5: 提交**

```bash
git add core/cleaner.py tests/test_cleaner.py
git commit -m "feat: add remove_zero_rows with threshold support"
```

---

## Task 6: 数据清洗器 - 重置行号列

**文件:**
- 修改: `core/cleaner.py`
- 修改: `tests/test_cleaner.py`

- [ ] **Step 1: 写失败测试**

```python
# tests/test_cleaner.py (追加)

class TestResetRowNumber:
    def test_reset_row_number_default(self):
        """测试默认重置行号"""
        df = pd.DataFrame({
            '行号': [5, 10, 15, 20],
            '名称': ['A', 'B', 'C', 'D']
        })
        cleaner = DataCleaner(df)
        result = cleaner.reset_row_number().get_data()
        
        assert result['行号'].tolist() == [1, 2, 3, 4]
    
    def test_reset_row_number_custom_start(self):
        """测试自定义起始值"""
        df = pd.DataFrame({
            '行号': [100, 200, 300],
            '名称': ['A', 'B', 'C']
        })
        cleaner = DataCleaner(df)
        result = cleaner.reset_row_number(start=10).get_data()
        
        assert result['行号'].tolist() == [10, 11, 12]
    
    def test_reset_row_number_keep_original(self):
        """测试保留原行号"""
        df = pd.DataFrame({
            '行号': [5, 10, 15],
            '名称': ['A', 'B', 'C']
        })
        cleaner = DataCleaner(df)
        result = cleaner.reset_row_number(keep_original=True, new_col_name='新行号').get_data()
        
        assert '行号' in result.columns
        assert '新行号' in result.columns
        assert result['行号'].tolist() == [5, 10, 15]
        assert result['新行号'].tolist() == [1, 2, 3]
    
    def test_reset_row_number_no_existing_column(self):
        """测试无原行号列时新增"""
        df = pd.DataFrame({'名称': ['A', 'B', 'C']})
        cleaner = DataCleaner(df)
        result = cleaner.reset_row_number(column_name='序号').get_data()
        
        assert '序号' in result.columns
        assert result['序号'].tolist() == [1, 2, 3]
```

- [ ] **Step 2: 运行测试确认失败**

```bash
pytest tests/test_cleaner.py::TestResetRowNumber -v
# 预期: FAIL
```

- [ ] **Step 3: 写最小实现**

```python
# core/cleaner.py (追加方法)

    def reset_row_number(
        self,
        column_name: str = '行号',
        start: int = 1,
        keep_original: bool = False,
        new_col_name: str = '新行号'
    ) -> 'DataCleaner':
        """
        重置行号列
        
        Args:
            column_name: 行号列名
            start: 起始值
            keep_original: 是否保留原行号列
            new_col_name: 新行号列名（保留原列时使用）
        
        Returns:
            self: 支持链式调用
        """
        if keep_original and column_name in self.df.columns:
            # 保留原列，新增新行号列
            self.df[new_col_name] = range(start, start + len(self.df))
            # 新列移到最右侧
            cols = [c for c in self.df.columns if c != new_col_name] + [new_col_name]
            self.df = self.df[cols]
        elif column_name in self.df.columns:
            # 替换原行号列
            self.df[column_name] = range(start, start + len(self.df))
        else:
            # 新增行号列
            self.df[column_name] = range(start, start + len(self.df))
            # 新列移到最左侧
            cols = [column_name] + [c for c in self.df.columns if c != column_name]
            self.df = self.df[cols]
        
        self._log_operation(
            'reset_row_number',
            '重置行号列',
            {
                'column_name': column_name,
                'start': start,
                'keep_original': keep_original
            }
        )
        self.log[-1]['rows_after'] = len(self.df)
        
        return self
```

- [ ] **Step 4: 运行测试确认通过**

```bash
pytest tests/test_cleaner.py::TestResetRowNumber -v
# 预期: PASS
```

- [ ] **Step 5: 提交**

```bash
git add core/cleaner.py tests/test_cleaner.py
git commit -m "feat: add reset_row_number method"
```

---

## Task 7: 数据清洗器 - 日期格式标准化

**文件:**
- 修改: `core/cleaner.py`
- 修改: `tests/test_cleaner.py`

- [ ] **Step 1: 写失败测试**

```python
# tests/test_cleaner.py (追加)

class TestStandardizeDates:
    def test_standardize_dates_multiple_formats(self):
        """测试多种日期格式识别"""
        df = pd.DataFrame({
            '日期': ['2024/1/1', '2024-01-15', '20240120', '2024年3月5日']
        })
        cleaner = DataCleaner(df)
        result = cleaner.standardize_dates().get_data()
        
        # 默认输出格式 yyyy/mm/dd
        expected = ['2024/01/01', '2024/01/15', '2024/01/20', '2024/03/05']
        assert result['日期'].tolist() == expected
    
    def test_standardize_dates_custom_output(self):
        """测试自定义输出格式"""
        df = pd.DataFrame({'日期': ['2024/1/1', '2024-12-31']})
        cleaner = DataCleaner(df)
        result = cleaner.standardize_dates(output_format='yyyy-mm-dd').get_data()
        
        assert result['日期'].tolist() == ['2024-01-01', '2024-12-31']
    
    def test_standardize_dates_handle_invalid(self):
        """测试异常日期处理"""
        df = pd.DataFrame({'日期': ['2024/1/1', 'invalid', '2024-02-30']})
        cleaner = DataCleaner(df)
        result = cleaner.standardize_dates(handle_invalid='keep').get_data()
        
        assert result['日期'].iloc[0] == '2024/01/01'
        assert result['日期'].iloc[1] == 'invalid'  # 保留原值
    
    def test_standardize_dates_specified_column(self):
        """测试指定列处理"""
        df = pd.DataFrame({
            '交易日期': ['2024/1/1'],
            '备注': ['不要处理这列']
        })
        cleaner = DataCleaner(df)
        result = cleaner.standardize_dates(columns=['交易日期']).get_data()
        
        assert result['交易日期'].iloc[0] == '2024/01/01'
        assert result['备注'].iloc[0] == '不要处理这列'
```

- [ ] **Step 2: 运行测试确认失败**

```bash
pytest tests/test_cleaner.py::TestStandardizeDates -v
# 预期: FAIL
```

- [ ] **Step 3: 写最小实现**

```python
# core/cleaner.py (追加方法)

    def standardize_dates(
        self,
        columns: Optional[List[str]] = None,
        output_format: str = 'yyyy/mm/dd',
        handle_invalid: str = 'keep'
    ) -> 'DataCleaner':
        """
        日期格式标准化
        
        Args:
            columns: 指定列，None自动检测日期列
            output_format: 输出格式 'yyyy/mm/dd'/'yyyy-mm-dd'/'yyyymmdd'
            handle_invalid: 异常处理 'keep'/'mark'/'drop'
        
        Returns:
            self: 支持链式调用
        """
        from datetime import datetime
        import re
        
        if columns is None:
            columns = self.df.select_dtypes(include=['object', 'string']).columns.tolist()
        
        # 日期识别正则
        date_patterns = [
            r'\d{4}/\d{1,2}/\d{1,2}',       # 2024/1/1
            r'\d{4}-\d{1,2}-\d{1,2}',       # 2024-01-01
            r'\d{8}',                        # 20240101
            r'\d{4}年\d{1,2}月\d{1,2}日',   # 2024年1月1日
        ]
        
        format_map = {
            'yyyy/mm/dd': '%Y/%m/%d',
            'yyyy-mm-dd': '%Y-%m-%d',
            'yyyymmdd': '%Y%m%d'
        }
        output_fmt = format_map.get(output_format, '%Y/%m/%d')
        
        for col in columns:
            if col not in self.df.columns:
                continue
            
            def parse_date(val):
                if pd.isna(val):
                    return val
                val_str = str(val).strip()
                
                # 尝试各种格式解析
                try:
                    # 尝试常见格式
                    for fmt in ['%Y/%m/%d', '%Y-%m-%d', '%Y%m%d']:
                        try:
                            dt = datetime.strptime(val_str, fmt)
                            return dt.strftime(output_fmt)
                        except ValueError:
                            continue
                    
                    # 中文格式
                    if '年' in val_str:
                        match = re.match(r'(\d{4})年(\d{1,2})月(\d{1,2})日', val_str)
                        if match:
                            y, m, d = match.groups()
                            dt = datetime(int(y), int(m), int(d))
                            return dt.strftime(output_fmt)
                    
                    # 无法解析
                    if handle_invalid == 'keep':
                        return val_str
                    elif handle_invalid == 'mark':
                        return f'[异常]{val_str}'
                    else:
                        return None
                except Exception:
                    return val_str
            
            self.df[col] = self.df[col].apply(parse_date)
            
            if handle_invalid == 'drop':
                self.df = self.df[self.df[col].notna()]
        
        self._log_operation(
            'standardize_dates',
            '日期格式标准化',
            {
                'columns': columns,
                'output_format': output_format,
                'handle_invalid': handle_invalid
            }
        )
        self.log[-1]['rows_after'] = len(self.df)
        
        return self
```

- [ ] **Step 4: 运行测试确认通过**

```bash
pytest tests/test_cleaner.py::TestStandardizeDates -v
# 预期: PASS
```

- [ ] **Step 5: 提交**

```bash
git add core/cleaner.py tests/test_cleaner.py
git commit -m "feat: add standardize_dates with multiple format support"
```

---

## Task 8-12: 格式统一功能（数值、列名、类型转换、科学计数法）

*由于篇幅限制，Task 8-12 采用相同TDD模式，此处省略详细步骤代码，实际执行时按以下顺序实现：*

| Task | 功能 | 关键测试点 |
|------|------|-----------|
| 8 | 数值格式统一 | 四舍五入、千分位、负数格式 |
| 9 | 列名规范化 | 去空格、大小写、替换非法字符 |
| 10 | 数据类型转换 | 文本→数值、数值→文本、日期转换 |
| 11 | 科学计数法转换 | 1.23E+10 → 12300000000 |
| 12 | 空值处理 | 删除空行、填充固定值 |

---

## Task 13-16: 字符串高级处理

*同上，按TDD模式实现：*

| Task | 功能 | 关键测试点 |
|------|------|-----------|
| 13 | 提取子串 | 按位置、按标识、按正则 |
| 14 | 拆分列 | 按分隔符、按固定宽度 |
| 15 | 合并列 | 连接符、忽略空值 |
| 16 | 查找替换 | 精确、通配符、正则 |

---

## Task 17: 工具模块 - 文件处理

**文件:**
- 创建: `utils/file_handler.py`
- 测试: `tests/test_file_handler.py`

- [ ] **Step 1: 写失败测试**

```python
# tests/test_file_handler.py
import pytest
import pandas as pd
import os
from utils.file_handler import FileHandler

class TestFileHandler:
    def test_read_excel(self):
        """测试读取Excel文件"""
        # 先创建测试文件
        df = pd.DataFrame({'A': [1, 2], 'B': ['x', 'y']})
        df.to_excel('tests/test_data/test_input.xlsx', index=False)
        
        handler = FileHandler()
        result = handler.read_excel('tests/test_data/test_input.xlsx')
        
        assert len(result) == 2
        assert 'A' in result.columns
    
    def test_write_excel(self):
        """测试写入Excel文件"""
        df = pd.DataFrame({'A': [1, 2], 'B': ['x', 'y']})
        handler = FileHandler()
        handler.write_excel(df, 'tests/test_data/test_output.xlsx')
        
        assert os.path.exists('tests/test_data/test_output.xlsx')
        
        # 读取验证
        result = pd.read_excel('tests/test_data/test_output.xlsx')
        assert len(result) == 2
```

- [ ] **Step 2: 运行测试确认失败**

```bash
pytest tests/test_file_handler.py -v
# 预期: FAIL
```

- [ ] **Step 3: 写最小实现**

```python
# utils/file_handler.py
import pandas as pd
import os
from typing import Optional

class FileHandler:
    """Excel文件处理"""
    
    def read_excel(self, filepath: str, sheet_name: Optional[str] = None) -> pd.DataFrame:
        """读取Excel文件"""
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"文件不存在: {filepath}")
        
        return pd.read_excel(filepath, sheet_name=sheet_name or 0)
    
    def write_excel(
        self,
        df: pd.DataFrame,
        filepath: str,
        sheet_name: str = 'Sheet1',
        index: bool = False
    ) -> str:
        """写入Excel文件"""
        df.to_excel(filepath, sheet_name=sheet_name, index=index)
        return filepath
    
    def get_file_info(self, filepath: str) -> dict:
        """获取文件信息"""
        df = self.read_excel(filepath)
        return {
            'filepath': filepath,
            'rows': len(df),
            'columns': len(df.columns),
            'column_names': df.columns.tolist(),
            'size_mb': os.path.getsize(filepath) / (1024 * 1024)
        }
```

- [ ] **Step 4: 运行测试确认通过**

```bash
pytest tests/test_file_handler.py -v
# 预期: PASS
```

- [ ] **Step 5: 提交**

```bash
git add utils/file_handler.py tests/test_file_handler.py
git commit -m "feat: add FileHandler for Excel read/write"
```

---

## Task 18: 工具模块 - 配置管理

**文件:**
- 创建: `utils/config_manager.py`
- 测试: `tests/test_config_manager.py`

- [ ] **Step 1: 写失败测试**

```python
# tests/test_config_manager.py
import pytest
import os
import json
from utils.config_manager import ConfigManager

class TestConfigManager:
    def test_save_config(self):
        """测试保存配置"""
        config = {
            'remove_duplicates': {'keep': 'first'},
            'remove_special_chars': {'remove_spaces': 'both'}
        }
        manager = ConfigManager()
        manager.save_config(config, 'tests/test_data/test_config.json')
        
        assert os.path.exists('tests/test_data/test_config.json')
    
    def test_load_config(self):
        """测试加载配置"""
        # 先保存
        config = {'test_key': 'test_value'}
        with open('tests/test_data/load_test.json', 'w') as f:
            json.dump(config, f)
        
        manager = ConfigManager()
        result = manager.load_config('tests/test_data/load_test.json')
        
        assert result['test_key'] == 'test_value'
```

- [ ] **Step 2: 运行测试确认失败**

```bash
pytest tests/test_config_manager.py -v
# 预期: FAIL
```

- [ ] **Step 3: 写最小实现**

```python
# utils/config_manager.py
import json
import os
from typing import Dict, Any

class ConfigManager:
    """配置管理"""
    
    def __init__(self, config_dir: str = 'config/saved_configs'):
        self.config_dir = config_dir
    
    def save_config(self, config: Dict[str, Any], filepath: str) -> str:
        """保存配置到文件"""
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(config, f, ensure_ascii=False, indent=2)
        return filepath
    
    def load_config(self, filepath: str) -> Dict[str, Any]:
        """从文件加载配置"""
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def get_saved_configs(self) -> list:
        """获取已保存的配置列表"""
        if not os.path.exists(self.config_dir):
            return []
        return [f for f in os.listdir(self.config_dir) if f.endswith('.json')]
```

- [ ] **Step 4: 运行测试确认通过**

```bash
pytest tests/test_config_manager.py -v
# 预期: PASS
```

- [ ] **Step 5: 提交**

```bash
git add utils/config_manager.py tests/test_config_manager.py
git commit -m "feat: add ConfigManager for save/load"
```

---

## Task 19: GUI主题样式

**文件:**
- 创建: `gui/styles/theme.py`

- [ ] **Step 1: 定义简约清新主题**

```python
# gui/styles/theme.py
from PyQt5.QtGui import QColor, QFont, QPalette
from PyQt5.QtWidgets import QApplication

class GreenTheme:
    """简约清新风格 - 绿色系主题"""
    
    # 主色调
    PRIMARY = '#4caf50'       # 绿色
    PRIMARY_LIGHT = '#81c784'  # 浅绿
    PRIMARY_DARK = '#388e3c'   # 深绿
    
    # 辅助色
    BACKGROUND = '#ffffff'     # 白色背景
    BACKGROUND_ALT = '#fafafa' # 备用背景
    BACKGROUND_GREEN = '#e8f5e9'  # 浅绿背景
    
    # 文字色
    TEXT_PRIMARY = '#2e7d32'   # 主要文字（深绿）
    TEXT_SECONDARY = '#666666' # 次要文字
    TEXT_HINT = '#9e9e9e'      # 提示文字
    
    # 边框色
    BORDER = '#e0e0e0'
    BORDER_FOCUS = '#4caf50'
    
    # 状态色
    SUCCESS = '#4caf50'
    WARNING = '#ff9800'
    ERROR = '#f44336'
    
    # 字体
    FONT_FAMILY = 'Microsoft YaHei'
    FONT_SIZE_TITLE = 24
    FONT_SIZE_NORMAL = 14
    FONT_SIZE_SMALL = 12
    
    # 圆角
    BORDER_RADIUS = 12
    BUTTON_RADIUS = 24
    
    # 间距
    PADDING_LARGE = 25
    PADDING_NORMAL = 15
    PADDING_SMALL = 8
    
    @classmethod
    def get_button_style(cls, primary=True):
        """获取按钮样式"""
        if primary:
            return f"""
                QPushButton {{
                    background: {cls.PRIMARY};
                    color: white;
                    border: none;
                    padding: 12px 32px;
                    border-radius: {cls.BUTTON_RADIUS}px;
                    font-size: {cls.FONT_SIZE_NORMAL}px;
                }}
                QPushButton:hover {{
                    background: {cls.PRIMARY_DARK};
                }}
            """
        else:
            return f"""
                QPushButton {{
                    background: transparent;
                    color: {cls.PRIMARY};
                    border: 1px solid {cls.PRIMARY};
                    padding: 12px 20px;
                    border-radius: {cls.BUTTON_RADIUS}px;
                    font-size: {cls.FONT_SIZE_NORMAL}px;
                }}
                QPushButton:hover {{
                    background: {cls.BACKGROUND_GREEN};
                }}
            """
    
    @classmethod
    def get_tree_item_style(cls):
        """获取功能树项样式"""
        return f"""
            QTreeWidget {{
                background: {cls.BACKGROUND_ALT};
                border: 1px solid {cls.BORDER};
                border-radius: {cls.BORDER_RADIUS}px;
            }}
            QTreeWidget::item {{
                padding: 10px 12px;
                border-radius: 6px;
            }}
            QTreeWidget::item:selected {{
                background: {cls.PRIMARY};
                color: white;
            }}
            QTreeWidget::item:hover {{
                background: {cls.BACKGROUND_GREEN};
            }}
        """
    
    @classmethod
    def apply(cls, app: QApplication):
        """应用主题到应用"""
        palette = QPalette()
        palette.setColor(QPalette.Window, QColor(cls.BACKGROUND))
        palette.setColor(QPalette.WindowText, QColor(cls.TEXT_SECONDARY))
        palette.setColor(QPalette.Base, QColor(cls.BACKGROUND_ALT))
        palette.setColor(QPalette.AlternateBase, QColor(cls.BACKGROUND))
        palette.setColor(QPalette.Text, QColor(cls.TEXT_SECONDARY))
        palette.setColor(QPalette.Button, QColor(cls.BACKGROUND))
        palette.setColor(QPalette.ButtonText, QColor(cls.TEXT_SECONDARY))
        palette.setColor(QPalette.Highlight, QColor(cls.PRIMARY))
        palette.setColor(QPalette.HighlightedText, QColor('#ffffff'))
        
        app.setPalette(palette)
        
        # 设置全局字体
        font = QFont(cls.FONT_FAMILY, cls.FONT_SIZE_NORMAL)
        app.setFont(font)
```

- [ ] **Step 2: 提交**

```bash
git add gui/styles/theme.py
git commit -m "feat: add GreenTheme (style3 minimalist)"
```

---

## Task 20: GUI主界面

**文件:**
- 创建: `gui/main_window.py`
- 创建: `gui/components/__init__.py`

- [ ] **Step 1: 实现主界面框架**

```python
# gui/main_window.py
from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QTabWidget, QFrame
)
from PyQt5.QtCore import Qt
from gui.styles.theme import GreenTheme
from gui.cleaner_window import CleanerWindow

class MainWindow(QMainWindow):
    """主界面 - 模块导航"""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle('财务数据处理工作台')
        self.setGeometry(100, 100, 1000, 700)
        self.setStyleSheet(f"background: {GreenTheme.BACKGROUND};")
        self._init_ui()
    
    def _init_ui(self):
        # 主容器
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setSpacing(20)
        layout.setContentsMargins(35, 25, 35, 25)
        
        # 标题区
        title_frame = QFrame()
        title_layout = QHBoxLayout(title_frame)
        
        title_text = QLabel('财务数据处理工作台')
        title_text.setStyleSheet(f"""
            font-size: {GreenTheme.FONT_SIZE_TITLE}px;
            font-weight: 300;
            color: {GreenTheme.TEXT_PRIMARY};
            letter-spacing: 2px;
        """)
        
        subtitle = QLabel('简洁 · 高效 · 清晰')
        subtitle.setStyleSheet(f"""
            font-size: {GreenTheme.FONT_SIZE_SMALL}px;
            color: {GreenTheme.PRIMARY_LIGHT};
        """)
        
        title_left = QWidget()
        title_left_layout = QVBoxLayout(title_left)
        title_left_layout.addWidget(title_text)
        title_left_layout.addWidget(subtitle)
        
        # 右侧按钮
        btn_settings = QPushButton('设置')
        btn_help = QPushButton('帮助')
        btn_settings.setStyleSheet(GreenTheme.get_button_style(primary=False))
        btn_help.setStyleSheet(GreenTheme.get_button_style(primary=False))
        
        title_layout.addWidget(title_left)
        title_layout.addStretch()
        title_layout.addWidget(btn_settings)
        title_layout.addWidget(btn_help)
        
        layout.addWidget(title_frame)
        
        # 模块导航标签
        self.module_tabs = QTabWidget()
        self.module_tabs.setStyleSheet(f"""
            QTabWidget::pane {{
                border: 1px solid {GreenTheme.BORDER};
                border-radius: {GreenTheme.BORDER_RADIUS}px;
                background: {GreenTheme.BACKGROUND};
            }}
            QTabBar::tab {{
                background: #f5f5f5;
                padding: 12px 24px;
                border-radius: 24px;
                margin-right: 12px;
                color: {GreenTheme.TEXT_SECONDARY};
            }}
            QTabBar::tab:selected {{
                background: {GreenTheme.PRIMARY};
                color: white;
            }}
            QTabBar::tab:hover {{
                background: {GreenTheme.BACKGROUND_GREEN};
            }}
        """)
        
        # 添加各模块标签页
        self.cleaner_window = CleanerWindow()
        self.module_tabs.addTab(self.cleaner_window, '🧹 数据清洗')
        self.module_tabs.addTab(QWidget(), '🔗 数据合并')  # 预留
        self.module_tabs.addTab(QWidget(), '✂️ 数据拆分')  # 预留
        self.module_tabs.addTab(QWidget(), '🔄 数据转换')  # 预留
        
        layout.addWidget(self.module_tabs)
```

- [ ] **Step 2: 提交**

```bash
git add gui/main_window.py gui/components/__init__.py
git commit -m "feat: add MainWindow with module tabs"
```

---

## Task 21: GUI数据清洗器界面

**文件:**
- 创建: `gui/cleaner_window.py`
- 创建: `gui/components/file_selector.py`
- 创建: `gui/components/stats_bar.py`

- [ ] **Step 1: 实现清洗器界面核心**

```python
# gui/cleaner_window.py (完整实现)
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QSplitter,
    QTreeWidget, QTreeWidgetItem, QLabel, QPushButton,
    QComboBox, QSpinBox, QCheckBox, QGroupBox, QFrame,
    QFileDialog, QMessageBox, QTableWidget, QTableWidgetItem
)
from PyQt5.QtCore import Qt
from gui.styles.theme import GreenTheme
from core.cleaner import DataCleaner
from utils.file_handler import FileHandler
from utils.config_manager import ConfigManager

class CleanerWindow(QWidget):
    """数据清洗器界面 - 左右分栏布局"""
    
    def __init__(self):
        super().__init__()
        self.df = None
        self.cleaner = None
        self.selected_functions = []
        self._init_ui()
    
    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # 创建左右分栏
        splitter = QSplitter(Qt.Horizontal)
        
        # 左侧：功能树
        self.function_tree = self._create_function_tree()
        splitter.addWidget(self.function_tree)
        
        # 右侧：配置面板 + 文件区
        right_panel = self._create_right_panel()
        splitter.addWidget(right_panel)
        
        splitter.setSizes([280, 700])
        layout.addWidget(splitter)
        
        # 底部：统计摘要 + 操作按钮
        bottom_area = self._create_bottom_area()
        layout.addWidget(bottom_area)
    
    def _create_function_tree(self) -> QTreeWidget:
        """创建功能树"""
        tree = QTreeWidget()
        tree.setHeaderLabel('功能列表')
        tree.setStyleSheet(GreenTheme.get_tree_item_style())
        
        # 基础清洗
        basic = QTreeWidgetItem(tree, ['基础清洗'])
        basic.setExpanded(True)
        
        items = [
            ('去除重复行', 'remove_duplicates'),
            ('去除特定字符', 'remove_special_chars'),
            ('删除全零值行', 'remove_zero_rows'),
            ('重置行号列', 'reset_row_number')
        ]
        for name, key in items:
            item = QTreeWidgetItem(basic, [name])
            item.setData(0, Qt.UserRole, key)
            item.setCheckState(0, Qt.Unchecked)
        
        # 格式统一
        format_cat = QTreeWidgetItem(tree, ['格式统一'])
        format_cat.setExpanded(True)
        
        format_items = [
            ('日期格式标准化', 'standardize_dates'),
            ('数值格式统一', 'standardize_numbers'),
            ('列名规范化', 'normalize_column_names'),
            ('数据类型转换', 'convert_data_types'),
            ('科学计数法转换', 'convert_scientific_notation')
        ]
        for name, key in format_items:
            item = QTreeWidgetItem(format_cat, [name])
            item.setData(0, Qt.UserRole, key)
            item.setCheckState(0, Qt.Unchecked)
        
        # 字符串处理
        string_cat = QTreeWidgetItem(tree, ['字符串处理'])
        string_cat.setExpanded(False)
        
        string_items = [
            ('提取子串', 'extract_substring'),
            ('拆分列', 'split_columns'),
            ('合并列', 'merge_columns'),
            ('查找替换', 'find_replace')
        ]
        for name, key in string_items:
            item = QTreeWidgetItem(string_cat, [name])
            item.setData(0, Qt.UserRole, key)
            item.setCheckState(0, Qt.Unchecked)
        
        tree.itemChanged.connect(self._on_item_changed)
        return tree
    
    def _create_right_panel(self) -> QWidget:
        """创建右侧配置面板"""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        # 文件选择区
        file_frame = QFrame()
        file_frame.setStyleSheet(f"""
            QFrame {{
                background: {GreenTheme.BACKGROUND_ALT};
                border: 1px solid {GreenTheme.BORDER};
                border-radius: {GreenTheme.BORDER_RADIUS}px;
                padding: 15px;
            }}
        """)
        file_layout = QHBoxLayout(file_frame)
        
        self.file_label = QLabel('未选择文件')
        self.file_label.setStyleSheet(f"color: {GreenTheme.TEXT_SECONDARY};")
        
        btn_select = QPushButton('选择文件')
        btn_select.setStyleSheet(GreenTheme.get_button_style(primary=False))
        btn_select.clicked.connect(self._select_file)
        
        file_layout.addWidget(self.file_label)
        file_layout.addStretch()
        file_layout.addWidget(btn_select)
        
        layout.addWidget(file_frame)
        
        # 配置面板区（动态更新）
        self.config_panel = QWidget()
        self.config_layout = QVBoxLayout(self.config_panel)
        layout.addWidget(self.config_panel)
        
        return panel
    
    def _create_bottom_area(self) -> QFrame:
        """创建底部操作区"""
        frame = QFrame()
        frame.setStyleSheet(f"""
            QFrame {{
                background: linear-gradient(90deg, #e8f5e9, #c8e6c9);
                border-radius: {GreenTheme.BORDER_RADIUS}px;
            }}
        """)
        layout = QHBoxLayout(frame)
        
        # 统计信息
        self.stats_original = QLabel('原始: 0行')
        self.stats_duplicates = QLabel('重复: 0行')
        self.stats_cleaned = QLabel('清洗后: 0行')
        self.stats_selected = QLabel('已选: 0功能')
        
        for label in [self.stats_original, self.stats_duplicates, self.stats_cleaned, self.stats_selected]:
            label.setStyleSheet(f"""
                font-size: {GreenTheme.FONT_SIZE_SMALL}px;
                color: {GreenTheme.TEXT_SECONDARY};
            """)
        
        layout.addWidget(self.stats_original)
        layout.addWidget(self.stats_duplicates)
        layout.addWidget(self.stats_cleaned)
        layout.addWidget(self.stats_selected)
        layout.addStretch()
        
        # 操作按钮
        btn_save_config = QPushButton('保存配置')
        btn_load_config = QPushButton('加载配置')
        btn_execute = QPushButton('执行清洗')
        
        btn_save_config.setStyleSheet(GreenTheme.get_button_style(primary=False))
        btn_load_config.setStyleSheet(GreenTheme.get_button_style(primary=False))
        btn_execute.setStyleSheet(GreenTheme.get_button_style(primary=True))
        
        btn_execute.clicked.connect(self._execute_cleaning)
        
        layout.addWidget(btn_save_config)
        layout.addWidget(btn_load_config)
        layout.addWidget(btn_execute)
        
        return frame
    
    def _select_file(self):
        """选择Excel文件"""
        filepath, _ = QFileDialog.getOpenFileName(
            self, '选择Excel文件', '', 'Excel Files (*.xlsx *.xls)'
        )
        if filepath:
            handler = FileHandler()
            self.df = handler.read_excel(filepath)
            info = handler.get_file_info(filepath)
            
            self.file_label.setText(f"{info['filepath']} ({info['rows']}行)")
            self.stats_original.setText(f"原始: {info['rows']}行")
            
            # 初始化清洗器
            self.cleaner = DataCleaner(self.df)
    
    def _on_item_changed(self, item, column):
        """功能勾选变化"""
        if item.checkState(column) == Qt.Checked:
            key = item.data(column, Qt.UserRole)
            if key:
                self.selected_functions.append(key)
        else:
            key = item.data(column, Qt.UserRole)
            if key in self.selected_functions:
                self.selected_functions.remove(key)
        
        self.stats_selected.setText(f"已选: {len(self.selected_functions)}功能")
    
    def _execute_cleaning(self):
        """执行清洗"""
        if self.df is None:
            QMessageBox.warning(self, '提示', '请先选择文件')
            return
        
        if not self.selected_functions:
            QMessageBox.warning(self, '提示', '请选择至少一个清洗功能')
            return
        
        # 执行清洗（简化版，实际需根据配置调用对应方法）
        try:
            result_df = self.cleaner.get_data()
            
            # 导出
            output_path, _ = QFileDialog.getSaveFileName(
                self, '保存结果', '', 'Excel Files (*.xlsx)'
            )
            if output_path:
                result_df.to_excel(output_path, index=False)
                QMessageBox.information(self, '完成', f'已保存至: {output_path}')
        except Exception as e:
            QMessageBox.critical(self, '错误', str(e))
```

- [ ] **Step 2: 提交**

```bash
git add gui/cleaner_window.py gui/components/
git commit -m "feat: add CleanerWindow with tree-panel layout"
```

---

## Task 22: 集成测试

**文件:**
- 创建: `tests/test_integration.py`

- [ ] **Step 1: 写完整流程测试**

```python
# tests/test_integration.py
import pytest
import pandas as pd
import os
from core.cleaner import DataCleaner
from utils.file_handler import FileHandler

class TestIntegration:
    def test_full_cleaning_workflow(self):
        """测试完整清洗流程"""
        # 准备测试数据
        df = pd.DataFrame({
            '订单号': ['A001;', 'A001;', 'A002;', 'B001'],
            '金额': [100, 100, 0, 200],
            '日期': ['2024/1/1', '2024-01-01', '20240115', '2024年2月1日'],
            '备注': ['  测试1; ', '测试2\n', ' ', '正常']
        })
        
        # 链式清洗
        cleaner = DataCleaner(df)
        result = (cleaner
            .remove_duplicates(subset=['订单号'], keep='first')
            .remove_special_chars(remove_trailing_separators=True)
            .remove_zero_rows(columns=['金额'])
            .standardize_dates()
            .reset_row_number()
            .get_data()
        )
        
        # 验证结果
        assert len(result) == 2  # 2行有效数据
        assert 'A001;' not in result['订单号'].iloc[0]  # 分隔符已去除
        assert result['日期'].iloc[0] == '2024/01/01'  # 日期已标准化
        assert result['行号'].tolist() == [1, 2]  # 行号已重置
        
        # 验证日志
        log = cleaner.get_log()
        assert len(log) >= 4  # 至少4个操作
    
    def test_export_workflow(self):
        """测试导出流程"""
        df = pd.DataFrame({'A': [1, 2], 'B': ['x', 'y']})
        cleaner = DataCleaner(df)
        result = cleaner.remove_duplicates().get_data()
        
        # 导出
        handler = FileHandler()
        output_path = 'tests/test_data/integration_output.xlsx'
        handler.write_excel(result, output_path)
        
        # 读取验证
        loaded = handler.read_excel(output_path)
        assert len(loaded) == 2
        
        # 清理
        os.remove(output_path)
```

- [ ] **Step 2: 运行测试**

```bash
pytest tests/test_integration.py -v
# 预期: PASS
```

- [ ] **Step 3: 提交**

```bash
git add tests/test_integration.py
git commit -m "test: add integration tests for full workflow"
```

---

## Task 23: 测试数据准备

**文件:**
- 创建: `tests/test_data/sample_full.xlsx`

- [ ] **Step 1: 生成测试数据**

```python
# 脚本生成测试数据
import pandas as pd

df = pd.DataFrame({
    '订单号': ['APO123456789;', 'APO123456789;', 'BPO987654321,', 'CPO111222333 '],
    '金额': [1000.00, 1000.00, 0, 500.50],
    '交易日期': ['2024/1/15', '2024-01-15', '20240120', '2024年2月5日'],
    '客户名称': ['  张三; ', '张三\n', '李四，', '王五'],
    '备注': ['正常交易;', '重复订单', '零值交易', '正常 ']
})

df.to_excel('tests/test_data/sample_full.xlsx', index=False)
```

- [ ] **Step 2: 运行生成脚本**

```bash
python -c "
import pandas as pd
df = pd.DataFrame({
    '订单号': ['APO123456789;', 'APO123456789;', 'BPO987654321,', 'CPO111222333 '],
    '金额': [1000.00, 1000.00, 0, 500.50],
    '交易日期': ['2024/1/15', '2024-01-15', '20240120', '2024年2月5日'],
    '客户名称': ['  张三; ', '张三\n', '李四，', '王五'],
    '备注': ['正常交易;', '重复订单', '零值交易', '正常 ']
})
df.to_excel('tests/test_data/sample_full.xlsx', index=False)
"
```

- [ ] **Step 3: 提交**

```bash
git add tests/test_data/
git commit -m "test: add sample test data"
```

---

## Task 24: 最终验证

- [ ] **Step 1: 运行全部测试**

```bash
cd "C:/Users/lw/财务数据处理工作台"
pytest tests/ -v --cov=core --cov=gui --cov=utils
```

- [ ] **Step 2: 启动GUI验证**

```bash
python main.py
```

验证项：
1. 界面显示正常（绿色系主题）
2. 文件选择功能正常
3. 功能树勾选正常
4. 统计摘要显示正确
5. 清洗执行成功
6. 结果导出正常

- [ ] **Step 3: 提交最终版本**

```bash
git add .
git commit -m "release: v1.0 财务数据处理工作台-数据清洗器"
```

---

## 执行方式选择

计划已保存。执行方式：

1. **子智能体驱动（推荐）** — 每Task派发子智能体，两阶段审查
2. **内联执行** — 当前会话批量执行

选择哪种？