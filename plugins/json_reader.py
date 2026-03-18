"""
JSON数据读取插件
实现DataReader和Plugin接口，支持从JSON文件读取数据
"""
import os
import sys
import json
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional, Union
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent))

from interfaces import DataReader, Plugin, ConfigType

logger = logging.getLogger(__name__)


class JsonReader(DataReader, Plugin):
    """JSON数据读取器插件"""

    def __init__(self):
        self._initialized = False
        self._config: ConfigType = {}

    @property
    def name(self) -> str:
        return "json_reader"

    @property
    def version(self) -> str:
        return "1.0.0"

    def initialize(self, config: Optional[ConfigType] = None) -> bool:
        try:
            self._config = config or {}
            self._initialized = True
            logger.info("JSON读取器插件初始化成功")
            return True
        except Exception as e:
            logger.error(f"JSON读取器插件初始化失败: {e}")
            return False

    def shutdown(self) -> None:
        self._initialized = False
        self._config = {}
        logger.info("JSON读取器插件已关闭")

    def supports(self, source_type: str) -> bool:
        return source_type.lower() in ['json', 'application/json']

    def read(self, source: str, config: Optional[ConfigType] = None) -> List[Dict[str, Any]]:
        if not self._initialized:
            raise RuntimeError("插件未初始化，请先调用 initialize()")

        merged_config = {**self._config, **(config or {})}

        encoding = merged_config.get('encoding', 'utf-8')
        parse_dates = merged_config.get('parse_dates', True)
        root_key = merged_config.get('root_key', None)

        if not os.path.exists(source):
            raise FileNotFoundError(f"JSON文件不存在: {source}")

        if not os.path.isfile(source):
            raise ValueError(f"指定的路径不是文件: {source}")

        try:
            with open(source, 'r', encoding=encoding) as f:
                content = f.read().strip()

            if not content:
                logger.warning(f"文件为空: {source}")
                return []

            try:
                data = json.loads(content)
            except json.JSONDecodeError:
                data = self._parse_json_lines(content)

            result = self._process_data(data, root_key, parse_dates)

            logger.info(f"成功从 '{source}' 读取 {len(result)} 条记录")
            return result

        except UnicodeDecodeError as e:
            raise ValueError(f"文件编码错误，请检查编码设置 (当前: {encoding}): {e}")
        except PermissionError:
            raise PermissionError(f"无权限读取文件: {source}")
        except Exception as e:
            raise RuntimeError(f"读取JSON文件时发生错误: {e}")

    def _parse_json_lines(self, content: str) -> List[Dict[str, Any]]:
        data = []
        lines = content.split('\n')

        for line_num, line in enumerate(lines, start=1):
            line = line.strip()
            if not line:
                continue

            try:
                obj = json.loads(line)
                data.append(obj)
            except json.JSONDecodeError as e:
                logger.warning(f"解析第 {line_num} 行失败: {e}")
                continue

        return data

    def _process_data(self, data: Any, root_key: Optional[str],
                      parse_dates: bool) -> List[Dict[str, Any]]:
        if root_key and isinstance(data, dict):
            data = data.get(root_key, [])

        if isinstance(data, dict):
            data = [data]

        if not isinstance(data, list):
            raise ValueError(f"不支持的JSON格式，期望数组或对象，得到: {type(data).__name__}")

        result = []
        for item in data:
            if not isinstance(item, dict):
                logger.warning(f"跳过非对象类型的数据项: {type(item).__name__}")
                continue

            processed_item = self._convert_values(item, parse_dates)
            result.append(processed_item)

        return result

    def _convert_values(self, item: Dict[str, Any], parse_dates: bool) -> Dict[str, Any]:
        result = {}
        for key, value in item.items():
            result[key] = self._convert_single_value(value, parse_dates)
        return result

    def _convert_single_value(self, value: Any, parse_dates: bool) -> Any:
        if value is None:
            return None

        if isinstance(value, bool):
            return value

        if isinstance(value, (int, float)):
            return value

        if isinstance(value, str):
            if parse_dates:
                date_value = self._try_parse_date(value)
                if date_value:
                    return date_value
            return value

        if isinstance(value, list):
            return [self._convert_single_value(v, parse_dates) for v in value]

        if isinstance(value, dict):
            return self._convert_values(value, parse_dates)

        return value

    def _try_parse_date(self, value: str) -> Optional[Union[datetime, str]]:
        date_formats = [
            '%Y-%m-%d',
            '%Y-%m-%d %H:%M:%S',
            '%Y-%m-%dT%H:%M:%S',
            '%Y-%m-%dT%H:%M:%SZ',
            '%Y/%m/%d',
            '%Y/%m/%d %H:%M:%S',
            '%d-%m-%Y',
            '%d/%m/%Y',
        ]

        for fmt in date_formats:
            try:
                return datetime.strptime(value, fmt)
            except ValueError:
                continue

        return None

    def get_dependencies(self) -> List[str]:
        return []


JsonReaderPlugin = JsonReader
