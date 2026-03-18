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

# 添加父目录到路径以导入 interfaces
sys.path.insert(0, str(Path(__file__).parent.parent))

from interfaces import DataReader, Plugin, ConfigType

logger = logging.getLogger(__name__)


class JsonReader(DataReader, Plugin):
    """
    JSON数据读取器插件
    支持读取JSON文件并返回结构化数据
    支持JSON数组或JSON Lines格式
    """

    def __init__(self):
        self._initialized = False
        self._config: ConfigType = {}

    @property
    def name(self) -> str:
        """插件名称"""
        return "json_reader"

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
            logger.info(f"JSON读取器插件初始化成功")
            return True
        except Exception as e:
            logger.error(f"JSON读取器插件初始化失败: {e}")
            return False

    def shutdown(self) -> None:
        """关闭插件，释放资源"""
        self._initialized = False
        self._config = {}
        logger.info("JSON读取器插件已关闭")

    def supports(self, source_type: str) -> bool:
        """
        检查是否支持指定的数据源类型

        Args:
            source_type: 数据源类型标识

        Returns:
            是否支持该类型
        """
        return source_type.lower() in ['json', 'application/json']

    def read(self, source: str, config: Optional[ConfigType] = None) -> List[Dict[str, Any]]:
        """
        从JSON文件读取数据

        支持以下JSON格式：
        1. JSON数组: [{"id": 1, "name": "a"}, {"id": 2, "name": "b"}]
        2. 单个对象: {"id": 1, "name": "a"} -> 返回包含单个元素的列表
        3. JSON Lines: 每行一个JSON对象

        Args:
            source: JSON文件路径
            config: 可选的配置参数，可覆盖默认配置
                - encoding: 文件编码，默认 utf-8
                - parse_dates: 是否自动解析日期，默认 True
                - date_format: 日期格式，默认自动检测
                - root_key: 如果JSON是对象，指定包含数据的键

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
        parse_dates = merged_config.get('parse_dates', True)
        root_key = merged_config.get('root_key', None)

        # 检查文件是否存在
        if not os.path.exists(source):
            raise FileNotFoundError(f"JSON文件不存在: {source}")

        if not os.path.isfile(source):
            raise ValueError(f"指定的路径不是文件: {source}")

        try:
            # 首先尝试作为标准JSON读取
            with open(source, 'r', encoding=encoding) as f:
                content = f.read().strip()

            if not content:
                logger.warning(f"文件为空: {source}")
                return []

            # 尝试解析为JSON
            try:
                data = json.loads(content)
            except json.JSONDecodeError:
                # 如果不是标准JSON，尝试JSON Lines格式
                data = self._parse_json_lines(content)

            # 处理数据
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
        """
        解析JSON Lines格式（每行一个JSON对象）

        Args:
            content: 文件内容

        Returns:
            解析后的数据列表
        """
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
        """
        处理解析后的数据

        Args:
            data: 解析后的JSON数据
            root_key: 数据根键
            parse_dates: 是否解析日期

        Returns:
            处理后的数据列表
        """
        # 如果指定了root_key，提取对应的数据
        if root_key and isinstance(data, dict):
            data = data.get(root_key, [])

        # 如果是单个对象，转换为列表
        if isinstance(data, dict):
            data = [data]

        # 如果不是列表，报错
        if not isinstance(data, list):
            raise ValueError(f"不支持的JSON格式，期望数组或对象，得到: {type(data).__name__}")

        # 处理每条记录
        result = []
        for item in data:
            if not isinstance(item, dict):
                logger.warning(f"跳过非对象类型的数据项: {type(item).__name__}")
                continue

            # 转换值类型
            processed_item = self._convert_values(item, parse_dates)
            result.append(processed_item)

        return result

    def _convert_values(self, item: Dict[str, Any], parse_dates: bool) -> Dict[str, Any]:
        """
        转换数据项中的值类型

        Args:
            item: 数据项
            parse_dates: 是否解析日期

        Returns:
            转换后的数据项
        """
        result = {}
        for key, value in item.items():
            result[key] = self._convert_single_value(value, parse_dates)
        return result

    def _convert_single_value(self, value: Any, parse_dates: bool) -> Any:
        """
        转换单个值

        Args:
            value: 原始值
            parse_dates: 是否解析日期

        Returns:
            转换后的值
        """
        if value is None:
            return None

        if isinstance(value, bool):
            return value

        if isinstance(value, (int, float)):
            return value

        if isinstance(value, str):
            # 尝试解析日期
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
        """
        尝试将字符串解析为日期

        Args:
            value: 字符串值

        Returns:
            datetime对象或None
        """
        # 常见的日期格式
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
        """
        获取插件依赖的其他插件名称列表

        Returns:
            依赖插件名称列表
        """
        return []


# 为了通过模块名加载，提供类别名
JsonReaderPlugin = JsonReader
