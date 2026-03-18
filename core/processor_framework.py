"""
数据处理框架核心模块
整合配置加载、插件管理、处理流程
"""
import os
import sys
import time
import yaml
import logging
import importlib
import importlib.util
from typing import Dict, Any, List, Optional, Type
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent))

from interfaces import (
    DataReader, DataProcessor, DataValidator, DataOutputter,
    Plugin, ConfigType
)
from utils.di_container import DIContainer, ComponentNotRegisteredError

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ConfigLoader:
    """配置加载器，支持配置文件加载和热加载"""

    def __init__(self, config_path: str = "config/config.yaml"):
        self.config_path = config_path
        self._config: ConfigType = {}
        self._last_modified: float = 0
        self._last_check: float = 0
        self._hot_reload_enabled: bool = False
        self._check_interval: int = 5

    def load(self, force: bool = False) -> ConfigType:
        """加载配置文件"""
        try:
            if not os.path.exists(self.config_path):
                raise FileNotFoundError(f"配置文件不存在: {self.config_path}")

            current_modified = os.path.getmtime(self.config_path)

            if force or not self._config:
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    self._config = yaml.safe_load(f) or {}
                self._last_modified = current_modified
                self._setup_hot_reload()
                logger.info(f"配置已加载: {self.config_path}")

            return self._config

        except yaml.YAMLError as e:
            logger.error(f"YAML解析错误: {e}")
            raise
        except Exception as e:
            logger.error(f"加载配置失败: {e}")
            raise

    def _setup_hot_reload(self) -> None:
        """设置热加载参数"""
        framework_config = self._config.get('framework', {})
        hot_reload_config = framework_config.get('hot_reload', {})
        self._hot_reload_enabled = hot_reload_config.get('enabled', False)
        self._check_interval = hot_reload_config.get('interval', 5)

    def check_and_reload(self) -> bool:
        """检查配置是否变更并重新加载"""
        if not self._hot_reload_enabled:
            return False

        current_time = time.time()
        if current_time - self._last_check < self._check_interval:
            return False

        self._last_check = current_time

        try:
            current_modified = os.path.getmtime(self.config_path)
            if current_modified > self._last_modified:
                logger.info("检测到配置变更，正在重新加载...")
                self.load(force=True)
                return True
        except Exception as e:
            logger.warning(f"检查配置变更失败: {e}")

        return False

    def get_config(self, section: Optional[str] = None) -> ConfigType:
        """获取配置"""
        self.check_and_reload()

        if section:
            return self._config.get(section, {})
        return self._config


class PluginManager:
    """插件管理器，负责插件的加载、注册和初始化"""

    def __init__(self, container: DIContainer, config_loader: ConfigLoader):
        self.container = container
        self.config_loader = config_loader
        self._plugins: Dict[str, Plugin] = {}
        self._plugin_classes: Dict[str, Type] = {}
        self._logger = logging.getLogger(self.__class__.__name__)

    def load_plugins(self, plugins_dir: str = "plugins") -> int:
        """从目录加载所有插件"""
        loaded_count = 0

        if not os.path.exists(plugins_dir):
            self._logger.warning(f"插件目录不存在: {plugins_dir}")
            return 0

        config = self.config_loader.get_config('plugins')
        enabled_plugins = config.get('enabled', [])

        for filename in os.listdir(plugins_dir):
            if not filename.endswith('.py') or filename.startswith('__'):
                continue

            plugin_name = filename[:-3]

            if enabled_plugins and plugin_name not in enabled_plugins:
                continue

            try:
                self._load_plugin_file(plugins_dir, filename)
                loaded_count += 1
            except Exception as e:
                self._logger.error(f"加载插件 '{plugin_name}' 失败: {e}")

        self._logger.info(f"成功加载 {loaded_count} 个插件")
        return loaded_count

    def _load_plugin_file(self, plugins_dir: str, filename: str, instance_mode: str = 'singleton') -> None:
        """加载单个插件文件"""
        plugin_name = filename[:-3]
        file_path = os.path.join(plugins_dir, filename)

        spec = importlib.util.spec_from_file_location(plugin_name, file_path)
        if spec is None or spec.loader is None:
            raise ImportError(f"无法加载模块: {file_path}")

        module = importlib.util.module_from_spec(spec)
        sys.modules[plugin_name] = module
        spec.loader.exec_module(module)

        plugin_class = self._find_plugin_class(module, plugin_name)
        if plugin_class is None:
            raise ValueError(f"在 '{filename}' 中未找到有效的插件类")

        self._plugin_classes[plugin_name] = plugin_class
        self._logger.debug(f"插件 '{plugin_name}' 已加载")

    def _find_plugin_class(self, module, plugin_name: str) -> Optional[Type]:
        """在模块中查找插件类"""
        for attr_name in dir(module):
            attr = getattr(module, attr_name)
            if (isinstance(attr, type) and
                issubclass(attr, Plugin) and
                attr is not Plugin):
                return attr
        return None

    def initialize_plugins(self) -> None:
        """初始化所有已加载的插件并注册到容器"""
        config = self.config_loader.get_config('plugins')
        plugin_configs = config.get('configs', {})

        for name, plugin_class in self._plugin_classes.items():
            try:
                specific_config = plugin_configs.get(name, {})
                instance = plugin_class()

                if instance.initialize(specific_config):
                    self._plugins[name] = instance
                    self._logger.info(f"插件 '{name}' v{instance.version} 初始化成功")
                    self._register_instance_to_container(instance, name)
                else:
                    self._logger.warning(f"插件 '{name}' 初始化失败")

            except Exception as e:
                self._logger.error(f"初始化插件 '{name}' 时出错: {e}")

    def _register_instance_to_container(self, instance: Plugin, name: str) -> None:
        """将已初始化的插件实例注册到依赖注入容器"""
        if isinstance(instance, DataReader):
            self.container.register_singleton(
                DataReader, factory=lambda: instance, name=name
            )

        if isinstance(instance, DataValidator):
            self.container.register_singleton(
                DataValidator, factory=lambda: instance, name=name
            )

        if isinstance(instance, DataOutputter):
            self.container.register_singleton(
                DataOutputter, factory=lambda: instance, name=name
            )

        if isinstance(instance, DataProcessor):
            self.container.register_singleton(
                DataProcessor, factory=lambda: instance, name=name
            )

    def get_plugin(self, name: str) -> Optional[Plugin]:
        """获取已初始化的插件实例"""
        return self._plugins.get(name)

    def shutdown_all(self) -> None:
        """关闭所有插件"""
        for name, plugin in self._plugins.items():
            try:
                plugin.shutdown()
                self._logger.info(f"插件 '{name}' 已关闭")
            except Exception as e:
                self._logger.error(f"关闭插件 '{name}' 时出错: {e}")


class DataProcessingFramework:
    """数据处理框架核心类"""

    def __init__(self, config_path: str = "config/config.yaml"):
        self.config_loader = ConfigLoader(config_path)
        self.container = DIContainer()
        self.plugin_manager = PluginManager(self.container, self.config_loader)
        self._logger = logging.getLogger(self.__class__.__name__)
        self._initialized = False

    def initialize(self) -> bool:
        """初始化框架"""
        try:
            self.config_loader.load()

            plugins_config = self.config_loader.get_config('plugins')
            plugins_dir = plugins_config.get('directory', 'plugins')
            self.plugin_manager.load_plugins(plugins_dir)

            self.plugin_manager.initialize_plugins()

            self._initialized = True
            self._logger.info("数据处理框架初始化完成")
            return True

        except Exception as e:
            self._logger.error(f"框架初始化失败: {e}")
            return False

    def run(self) -> bool:
        """执行完整的数据处理流程：读取 → 验证 → 输出"""
        if not self._initialized:
            if not self.initialize():
                return False

        try:
            data_source_config = self.config_loader.get_config('data_source')
            validation_config = self.config_loader.get_config('validation')
            output_config = self.config_loader.get_config('output')

            source_type = data_source_config.get('type', 'csv')

            data = self._read_data(source_type, data_source_config)
            if data is None:
                return False

            self._logger.info(f"成功读取 {len(data)} 条记录")

            is_valid, errors = self._validate_data(data, validation_config)

            if not is_valid:
                self._logger.error(f"数据验证失败: {errors}")
                if validation_config.get('stop_on_error', True):
                    return False

            self._output_results(data, is_valid, errors, output_config)

            return True

        except Exception as e:
            self._logger.error(f"数据处理过程中出错: {e}")
            return False

    def _read_data(self, source_type: str, config: ConfigType) -> Optional[List[Dict[str, Any]]]:
        """读取数据"""
        try:
            reader = self.container.get_instance(DataReader, name=f"{source_type}_reader")
            type_config = config.get(source_type, {})
            source_path = type_config.get('path', f'data/sample_data.{source_type}')
            data = reader.read(source_path, type_config)
            return data

        except ComponentNotRegisteredError:
            self._logger.error(f"未找到 '{source_type}' 类型的数据读取器")
            return None
        except Exception as e:
            self._logger.error(f"读取数据失败: {e}")
            return None

    def _validate_data(self, data: List[Dict[str, Any]], config: ConfigType) -> tuple:
        """验证数据"""
        try:
            validator = self.container.get_instance(DataValidator, name='basic_validator')
            return validator.validate(data, config)

        except ComponentNotRegisteredError:
            self._logger.warning("未找到数据验证器，跳过验证")
            return True, []
        except Exception as e:
            self._logger.error(f"验证数据失败: {e}")
            return False, [str(e)]

    def _output_results(self, data: List[Dict[str, Any]], is_valid: bool,
                        errors: List[str], config: ConfigType) -> None:
        """输出处理结果"""
        output_type = config.get('type', 'console')

        if output_type == 'console':
            self._output_to_console(data, is_valid, errors, config)
        else:
            self._output_to_console(data, is_valid, errors, config)

    def _output_to_console(self, data: List[Dict[str, Any]], is_valid: bool,
                           errors: List[str], config: ConfigType) -> None:
        """输出到控制台"""
        print("\n" + "=" * 60)
        print("数据处理结果")
        print("=" * 60)
        print(f"处理时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"记录总数: {len(data)}")
        print(f"验证状态: {'通过' if is_valid else '失败'}")

        if not is_valid and errors:
            print("\n验证错误:")
            for i, error in enumerate(errors[:10], 1):
                print(f"  {i}. {error}")
            if len(errors) > 10:
                print(f"  ... 还有 {len(errors) - 10} 条错误")

        if config.get('include_raw', False) and data:
            print("\n数据预览:")
            for i, record in enumerate(data[:5], 1):
                print(f"  [{i}] {record}")
            if len(data) > 5:
                print(f"  ... 还有 {len(data) - 5} 条记录")

        print("=" * 60 + "\n")

    def shutdown(self) -> None:
        """关闭框架，释放资源"""
        self._logger.info("正在关闭数据处理框架...")
        self.plugin_manager.shutdown_all()
        self._initialized = False
