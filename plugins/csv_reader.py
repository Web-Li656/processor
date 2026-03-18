"""
CSV数据读取插件
实现DataReader和Plugin接口，支持从CSV文件读取数据
"""
import os
import sys
import csv
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional

sys.path.insert(0, str(Path(__file__).parent.parent))

from interfaces import DataReader, Plugin, ConfigType

logger = logging.getLogger(__name__)


class CsvReader(DataReader, Plugin):
    """CSV数据读取器插件"""

    def __init__(self):
        self._initialized = False
        self._config: ConfigType = {}

    @property
    def name(self) -> str:
        return "csv_reader"

    @property
    def version(self) -> str:
        return "1.0.0"

    def initialize(self, config: Optional[ConfigType] = None) -> bool:
        try:
            self._config = config or {}
            self._initialized = True
            logger.info("CSV读取器插件初始化成功")
            return True
        except Exception as e:
            logger.error(f"CSV读取器插件初始化失败: {e}")
            return False

    def shutdown(self) -> None:
        self._initialized = False
        self._config = {}
        logger.info("CSV读取器插件已关闭")

    def supports(self, source_type: str) -> bool:
        return source_type.lower() in ['csv', 'text/csv']

    def read(self, source: str, config: Optional[ConfigType] = None) -> List[Dict[str, Any]]:
        if not self._initialized:
            raise RuntimeError("插件未初始化，请先调用 initialize()")

        merged_config = {**self._config, **(config or {})}

        encoding = merged_config.get('encoding', 'utf-8')
        delimiter = merged_config.get('delimiter', ',')
        has_header = merged_config.get('has_header', True)
        skip_empty_lines = merged_config.get('skip_empty_lines', True)

        if not os.path.exists(source):
            raise FileNotFoundError(f"CSV文件不存在: {source}")

        if not os.path.isfile(source):
            raise ValueError(f"指定的路径不是文件: {source}")

        data = []

        try:
            with open(source, 'r', encoding=encoding, newline='') as f:
                if has_header:
                    reader = csv.DictReader(f, delimiter=delimiter)
                else:
                    reader = csv.reader(f, delimiter=delimiter)
                    headers = None

                for row_num, row in enumerate(reader, start=1):
                    try:
                        if skip_empty_lines:
                            if has_header:
                                if all(v is None or str(v).strip() == '' for v in row.values()):
                                    continue
                            else:
                                if all(v is None or str(v).strip() == '' for v in row):
                                    continue

                        if not has_header:
                            if headers is None:
                                headers = [f"column_{i}" for i in range(len(row))]
                            row = dict(zip(headers, row))

                        cleaned_row = {}
                        for key, value in row.items():
                            if key is not None:
                                key = str(key).strip()
                            if value is not None:
                                value = str(value).strip()
                                value = self._convert_value(value)
                            cleaned_row[key] = value

                        data.append(cleaned_row)

                    except Exception as e:
                        logger.warning(f"处理第 {row_num} 行时出错: {e}")
                        continue

            logger.info(f"成功从 '{source}' 读取 {len(data)} 条记录")
            return data

        except UnicodeDecodeError as e:
            raise ValueError(f"文件编码错误，请检查编码设置 (当前: {encoding}): {e}")
        except csv.Error as e:
            raise ValueError(f"CSV格式错误: {e}")
        except PermissionError:
            raise PermissionError(f"无权限读取文件: {source}")
        except Exception as e:
            raise RuntimeError(f"读取CSV文件时发生错误: {e}")

    def _convert_value(self, value: str) -> Any:
        if value == '' or value is None:
            return None

        try:
            return int(value)
        except ValueError:
            pass

        try:
            return float(value)
        except ValueError:
            pass

        lower_value = value.lower()
        if lower_value in ('true', 'yes', '1', 'on'):
            return True
        if lower_value in ('false', 'no', '0', 'off'):
            return False

        return value

    def get_dependencies(self) -> List[str]:
        return []


CsvReaderPlugin = CsvReader
