# processor
data
你是一位资深 Python 工程师，请严格按照以下要求创建完整的文件夹结构和代码文件，实现一个插件化、支持依赖注入和配置热加载的数据分析框架重构任务。
你需按以下要求创建完整文件夹结构+可运行代码，实现**插件化架构、依赖注入、配置热加载**的数据分析框架：

## 1. 先创建文件夹
```bash
mkdir -p config core plugins utils data
```

## 2. 生成以下8个文件的完整代码（无语法错误，可直接运行）
### (1) ./interfaces.py
- **核心功能**：定义抽象接口，解耦框架与具体实现
- 要求：用abc实现DataReader（读取数据）、DataProcessor（处理数据）、DataValidator（验证数据）、DataOutputter（输出数据）、Plugin（插件通用）抽象类；定义ConfigType=Dict[str, Any]

### (2) ./utils/di_container.py
- **核心功能**：轻量级依赖注入容器，管理组件实例
- 要求：实现register_singleton（单例模式）、register_prototype（原型模式）、get_instance（获取实例）方法；处理组件未注册异常；依赖injector库

### (3) ./config/config.yaml
- **核心功能**：集中管理所有配置，支持热加载
- 要求：YAML格式，包含framework（热加载开关/间隔）、data_source（CSV/JSON路径/编码）、validation（必填字段/值范围）、output（输出路径/类型）、plugins（插件启用/实例模式）配置节点

### (4) ./core/processor_framework.py
- **核心功能**：框架核心，整合配置加载、插件管理、处理流程
- 要求：实现ConfigLoader（加载/热加载配置）、PluginManager（加载/注册/初始化插件）、DataProcessingFramework（执行读取→验证→输出完整流程）；依赖pyyaml库；处理文件/插件异常

### (5) ./plugins/csv_reader.py
- **核心功能**：CSV数据源读取插件
- 要求：实现DataReader+Plugin接口；读取指定路径CSV文件，返回结构化数据；处理文件读取异常

### (6) ./plugins/json_reader.py
- **核心功能**：JSON数据源读取插件
- 要求：实现DataReader+Plugin接口；读取指定路径JSON文件，返回结构化数据；处理文件读取异常

### (7) ./plugins/basic_validator.py
- **核心功能**：基础数据验证插件
- 要求：实现DataValidator+Plugin接口；检查必填字段、数值范围；返回（是否通过、错误信息列表）

### (8) ./data_processor.py
- **核心功能**：框架主入口
- 要求：初始化DataProcessingFramework并执行run()；捕获全局异常；开头注明依赖安装命令：`pip install pyyaml injector`

## 3. 输出要求
- 按「文件夹指令→文件路径+代码块」顺序输出；
- 最后补充测试步骤（测试数据示例+运行命令+预期输出+热加载验证方法）。

