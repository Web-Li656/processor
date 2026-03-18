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

# 添加父目录到路径以导入 interfaces
sys.path.insert(0, str(Path(__file__).parent.parent))

from interfaces import DataReader, Plugin, ConfigType

logger = logging.getLogger(__name__)


class CsvReader(DataReader, Plugin):
    """
    CSV数据读取器插件
    支持读取CSV文件并返回结构化数据
    """

    def __init__(self):
        self._initialized = False
        self._config: ConfigType = {}

    @property
    def name(self) -> str:
        """插件名称"""
        return "csv_reader"

    @property
    def version(self) -> str:
        """插件版本"""
        return "1.0.0"

    def initialize(self, config: Optional[ConfigType] = None) -> bool:
        """
        初始化插件

        Args:
            config: 插件配置

        Returns:
            初始化是否成功
        """
        try:
            self._config = config or {}
            self._initialized = True
            logger.info(f"CSV读取器插件初始化成功")
            return True
        except Exception as e:
            logger.error(f"CSV读取器插件初始化失败: {e}")
            return False

    def shutdown(self) -> None:
        """关闭插件，释放资源"""
        self._initialized = False
        self._config = {}
        logger.info("CSV读取器插件已关闭")

    def supports(self, source_type: str) -> bool:
        """
        检查是否支持指定的数据源类型

        Args:
            source_type: 数据源类型标识

        Returns:
            是否支持该类型
        """
        return source_type.lower() in ['csv', 'text/csv']

    def read(self, source: str, config: Optional[ConfigType] = None) -> List[Dict[str, Any]]:
        """
        从CSV文件读取数据

        Args:
            source: CSV文件路径
            config: 可选的配置参数，可覆盖默认配置
                - encoding: 文件编码，默认 utf-8
                - delimiter: 分隔符，默认 ','
                - has_header: 是否有表头，默认 True
                - skip_empty_lines: 是否跳过空行，默认 True
                - chunk_size: 分块读取大小，默认 0（不分块）

        Returns:
            结构化数据列表，每条记录是一个字典

        Raises:
            FileNotFoundError: 文件不存在时抛出
            PermissionError: 无权限读取文件时抛出
            ValueError: 文件格式错误时抛出
        """
        if not self._initialized:
            raise RuntimeError("插件未初始化，请先调用 initialize()")

        # 合并配置
        merged_config = {**self._config, **(config or {})}

        # 配置参数
        encoding = merged_config.get('encoding', 'utf-8')
        delimiter = merged_config.get('delimiter', ',')
        has_header = merged_config.get('has_header', True)
        skip_empty_lines = merged_config.get('skip_empty_lines', True)

        # 检查文件是否存在
        if not os.path.exists(source):
            raise FileNotFoundError(f"CSV文件不存在: {source}")

        if not os.path.isfile(source):
            raise ValueError(f"指定的路径不是文件: {source}")

        data = []

        try:
            with open(source, 'r', encoding=encoding, newline='') as f:
                # 创建CSV读取器
                if has_header:
                    reader = csv.DictReader(f, delimiter=delimiter)
                else:
                    # 无表头时使用默认列名
                    reader = csv.reader(f, delimiter=delimiter)
                    headers = None

                for row_num, row in enumerate(reader, start=1):
                    try:
                        # 跳过空行
                        if skip_empty_lines:
                            if has_header:
                                if all(v is None or str(v).strip() == '' for v in row.values()):
                                    continue
                            else:
                                if all(v is None or str(v).strip() == '' for v in row):
                                    continue

                        # 处理无表头的情况
                        if not has_header:
                            if headers is None:
                                headers = [f"column_{i}" for i in range(len(row))]
                            row = dict(zip(headers, row))

                        # 数据清洗：去除空白字符
                        cleaned_row = {}
                        for key, value in row.items():
                            if key is not None:
                                key = str(key).strip()
                            if value is not None:
                                value = str(value).strip()
                                # 尝试转换为数值类型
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
        """
        尝试将字符串值转换为合适的类型

        Args:
            value: 字符串值

        Returns:
            转换后的值
        """
        if value == '' or value is None:
            return None

        # 尝试转换为整数
        try:
            return int(value)
        except ValueError:
            pass

        # 尝试转换为浮点数
        try:
            return float(value)
        except ValueError:
            pass

        # 尝试转换为布尔值
        lower_value = value.lower()
        if lower_value in ('true', 'yes', '1', 'on'):
            return True
        if lower_value in ('false', 'no', '0', 'off'):
            return False

        # 保持字符串
        return value

    def get_dependencies(self) -> List[str]:
        """
        获取插件依赖的其他插件名称列表

        Returns:
            依赖插件名称列表
        """
        return []


# 为了通过模块名加载，提供类别名
CsvReaderPlugin = CsvReader
