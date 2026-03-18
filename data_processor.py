#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据处理框架主入口

依赖安装命令：
    pip install pyyaml

功能说明：
    本程序是一个插件化、支持依赖注入和配置热加载的数据分析框架。
    支持从CSV/JSON文件读取数据，进行验证，并输出处理结果。

使用方法：
    python data_processor.py

项目结构：
    .
    ├── config/
    │   └── config.yaml          # 配置文件
    ├── core/
    │   └── processor_framework.py  # 框架核心
    ├── plugins/
    │   ├── csv_reader.py        # CSV读取插件
    │   ├── json_reader.py       # JSON读取插件
    │   └── basic_validator.py   # 数据验证插件
    ├── utils/
    │   └── di_container.py      # 依赖注入容器
    ├── data/                    # 数据目录
    ├── interfaces.py            # 抽象接口定义
    └── data_processor.py        # 主入口（本文件）
"""
import sys
import os
import logging
from pathlib import Path

# 添加当前目录到路径
sys.path.insert(0, str(Path(__file__).parent))

from core.processor_framework import DataProcessingFramework


def setup_logging():
    """配置日志"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout)
        ]
    )


def main():
    """
    主函数
    初始化数据处理框架并执行数据处理流程
    """
    setup_logging()
    logger = logging.getLogger(__name__)

    logger.info("=" * 60)
    logger.info("数据分析框架启动")
    logger.info("=" * 60)

    framework = None

    try:
        # 初始化框架
        framework = DataProcessingFramework(config_path="config/config.yaml")

        # 执行数据处理流程
        success = framework.run()

        if success:
            logger.info("数据处理完成")
            return 0
        else:
            logger.error("数据处理失败")
            return 1

    except FileNotFoundError as e:
        logger.error(f"文件未找到: {e}")
        return 1

    except PermissionError as e:
        logger.error(f"权限错误: {e}")
        return 1

    except Exception as e:
        logger.exception(f"程序执行过程中发生错误: {e}")
        return 1

    finally:
        # 关闭框架，释放资源
        if framework:
            framework.shutdown()

        logger.info("=" * 60)
        logger.info("程序结束")
        logger.info("=" * 60)


if __name__ == "__main__":
    sys.exit(main())
