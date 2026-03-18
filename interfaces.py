"""
核心接口定义模块
定义抽象接口，解耦框架与具体实现
"""
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Tuple, Optional

# 配置类型定义
ConfigType = Dict[str, Any]


class DataReader(ABC):
    """数据读取器抽象接口"""

    @abstractmethod
    def read(self, source: str, config: Optional[ConfigType] = None) -> List[Dict[str, Any]]:
        """
        从指定源读取数据

        Args:
            source: 数据源路径或标识
            config: 可选的配置参数

        Returns:
            结构化数据列表
        """
        pass

    @abstractmethod
    def supports(self, source_type: str) -> bool:
        """
        检查是否支持指定的数据源类型

        Args:
            source_type: 数据源类型标识

        Returns:
            是否支持该类型
        """
        pass


class DataProcessor(ABC):
    """数据处理器抽象接口"""

    @abstractmethod
    def process(self, data: List[Dict[str, Any]], config: Optional[ConfigType] = None) -> List[Dict[str, Any]]:
        """
        处理数据

        Args:
            data: 输入数据
            config: 可选的配置参数

        Returns:
            处理后的数据
        """
        pass


class DataValidator(ABC):
    """数据验证器抽象接口"""

    @abstractmethod
    def validate(self, data: List[Dict[str, Any]], config: Optional[ConfigType] = None) -> Tuple[bool, List[str]]:
        """
        验证数据

        Args:
            data: 待验证的数据
            config: 可选的配置参数

        Returns:
            (是否通过验证, 错误信息列表)
        """
        pass


class DataOutputter(ABC):
    """数据输出器抽象接口"""

    @abstractmethod
    def output(self, data: List[Dict[str, Any]], destination: str, config: Optional[ConfigType] = None) -> bool:
        """
        输出数据到指定目标

        Args:
            data: 要输出的数据
            destination: 输出目标路径或标识
            config: 可选的配置参数

        Returns:
            输出是否成功
        """
        pass

    @abstractmethod
    def supports(self, output_type: str) -> bool:
        """
        检查是否支持指定的输出类型

        Args:
            output_type: 输出类型标识

        Returns:
            是否支持该类型
        """
        pass


class Plugin(ABC):
    """插件通用抽象接口"""

    @property
    @abstractmethod
    def name(self) -> str:
        """插件名称"""
        pass

    @property
    @abstractmethod
    def version(self) -> str:
        """插件版本"""
        pass

    @abstractmethod
    def initialize(self, config: Optional[ConfigType] = None) -> bool:
        """
        初始化插件

        Args:
            config: 插件配置

        Returns:
            初始化是否成功
        """
        pass

    @abstractmethod
    def shutdown(self) -> None:
        """关闭插件，释放资源"""
        pass

    def get_dependencies(self) -> List[str]:
        """
        获取插件依赖的其他插件名称列表

        Returns:
            依赖插件名称列表
        """
        return []
