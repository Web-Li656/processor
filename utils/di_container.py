"""
轻量级依赖注入容器
管理组件实例，支持单例和原型模式
"""
from typing import Dict, Any, Type, Callable, Optional
from enum import Enum
import threading


class ScopeType(Enum):
    """作用域类型"""
    SINGLETON = "singleton"  # 单例模式：全局唯一实例
    PROTOTYPE = "prototype"  # 原型模式：每次创建新实例


class ComponentNotRegisteredError(Exception):
    """组件未注册异常"""
    pass


class DIContainer:
    """
    轻量级依赖注入容器
    支持单例和原型两种实例化模式
    """

    def __init__(self):
        # 存储注册信息: {接口/名称: (实现类/工厂函数, 作用域类型)}
        self._registrations: Dict[str, Tuple[Any, ScopeType]] = {}
        # 存储单例实例: {接口/名称: 实例}
        self._singletons: Dict[str, Any] = {}
        # 线程锁，保证线程安全
        self._lock = threading.RLock()

    def register_singleton(self, interface: Type, implementation: Optional[Type] = None,
                          factory: Optional[Callable[..., Any]] = None, name: Optional[str] = None) -> 'DIContainer':
        """
        注册单例模式组件

        Args:
            interface: 接口类或标识类型
            implementation: 实现类（可选，如果使用工厂函数则不需要）
            factory: 工厂函数（可选，用于自定义实例创建）
            name: 注册名称（可选，默认使用接口类名）

        Returns:
            容器自身，支持链式调用
        """
        key = name or interface.__name__

        with self._lock:
            if factory:
                self._registrations[key] = (factory, ScopeType.SINGLETON)
            elif implementation:
                self._registrations[key] = (implementation, ScopeType.SINGLETON)
            else:
                raise ValueError("必须提供 implementation 或 factory 参数")

        return self

    def register_prototype(self, interface: Type, implementation: Optional[Type] = None,
                           factory: Optional[Callable[..., Any]] = None, name: Optional[str] = None) -> 'DIContainer':
        """
        注册原型模式组件

        Args:
            interface: 接口类或标识类型
            implementation: 实现类（可选，如果使用工厂函数则不需要）
            factory: 工厂函数（可选，用于自定义实例创建）
            name: 注册名称（可选，默认使用接口类名）

        Returns:
            容器自身，支持链式调用
        """
        key = name or interface.__name__

        with self._lock:
            if factory:
                self._registrations[key] = (factory, ScopeType.PROTOTYPE)
            elif implementation:
                self._registrations[key] = (implementation, ScopeType.PROTOTYPE)
            else:
                raise ValueError("必须提供 implementation 或 factory 参数")

        return self

    def get_instance(self, interface: Type, name: Optional[str] = None, *args, **kwargs) -> Any:
        """
        获取组件实例

        Args:
            interface: 接口类或标识类型
            name: 注册名称（可选，默认使用接口类名）
            *args: 传递给构造函数的 positional 参数
            **kwargs: 传递给构造函数的 keyword 参数

        Returns:
            组件实例

        Raises:
            ComponentNotRegisteredError: 组件未注册时抛出
        """
        key = name or interface.__name__

        with self._lock:
            if key not in self._registrations:
                raise ComponentNotRegisteredError(f"组件 '{key}' 未在容器中注册")

            implementation, scope = self._registrations[key]

            if scope == ScopeType.SINGLETON:
                # 单例模式：检查是否已创建
                if key not in self._singletons:
                    # 创建实例
                    if callable(implementation) and not isinstance(implementation, type):
                        # 工厂函数
                        self._singletons[key] = implementation(*args, **kwargs)
                    else:
                        # 类构造函数
                        self._singletons[key] = implementation(*args, **kwargs)
                return self._singletons[key]

            else:
                # 原型模式：每次创建新实例
                if callable(implementation) and not isinstance(implementation, type):
                    # 工厂函数
                    return implementation(*args, **kwargs)
                else:
                    # 类构造函数
                    return implementation(*args, **kwargs)

    def is_registered(self, interface: Type, name: Optional[str] = None) -> bool:
        """
        检查组件是否已注册

        Args:
            interface: 接口类或标识类型
            name: 注册名称（可选）

        Returns:
            是否已注册
        """
        key = name or interface.__name__
        return key in self._registrations

    def unregister(self, interface: Type, name: Optional[str] = None) -> bool:
        """
        注销组件

        Args:
            interface: 接口类或标识类型
            name: 注册名称（可选）

        Returns:
            是否成功注销
        """
        key = name or interface.__name__

        with self._lock:
            if key in self._registrations:
                del self._registrations[key]
                if key in self._singletons:
                    del self._singletons[key]
                return True
            return False

    def clear(self) -> None:
        """清空容器中的所有注册信息和实例"""
        with self._lock:
            self._registrations.clear()
            self._singletons.clear()

    def get_registered_names(self) -> list:
        """
        获取所有已注册的组件名称

        Returns:
            组件名称列表
        """
        with self._lock:
            return list(self._registrations.keys())


# 全局默认容器实例
_default_container = DIContainer()


def get_default_container() -> DIContainer:
    """获取默认的依赖注入容器"""
    return _default_container


def register_singleton(interface: Type, implementation: Optional[Type] = None,
                       factory: Optional[Callable[..., Any]] = None, name: Optional[str] = None) -> DIContainer:
    """在默认容器中注册单例"""
    return _default_container.register_singleton(interface, implementation, factory, name)


def register_prototype(interface: Type, implementation: Optional[Type] = None,
                       factory: Optional[Callable[..., Any]] = None, name: Optional[str] = None) -> DIContainer:
    """在默认容器中注册原型"""
    return _default_container.register_prototype(interface, implementation, factory, name)


def get_instance(interface: Type, name: Optional[str] = None, *args, **kwargs) -> Any:
    """从默认容器获取实例"""
    return _default_container.get_instance(interface, name, *args, **kwargs)


def inject(interface: Type, name: Optional[str] = None):
    """
    装饰器：自动注入依赖

    用法:
        @inject(DataReader, name='csv')
        def process_data(reader: DataReader):
            pass
    """
    def decorator(func: Callable) -> Callable:
        def wrapper(*args, **kwargs):
            instance = get_instance(interface, name)
            return func(instance, *args, **kwargs)
        return wrapper
    return decorator
