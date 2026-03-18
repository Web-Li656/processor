"""
基础数据验证插件
实现DataValidator和Plugin接口，提供数据验证功能
"""
import os
import sys
import re
import logging
from pathlib import Path
from typing import Dict, Any, List, Tuple, Optional, Union

# 添加父目录到路径以导入 interfaces
sys.path.insert(0, str(Path(__file__).parent.parent))

from interfaces import DataValidator, Plugin, ConfigType

logger = logging.getLogger(__name__)


class BasicValidator(DataValidator, Plugin):
    """
    基础数据验证器插件
    支持必填字段检查、数值范围验证、正则表达式验证
    """

    def __init__(self):
        self._initialized = False
        self._config: ConfigType = {}
        self._errors: List[str] = []

    @property
    def name(self) -> str:
        """插件名称"""
        return "basic_validator"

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
            logger.info(f"基础验证器插件初始化成功")
            return True
        except Exception as e:
            logger.error(f"基础验证器插件初始化失败: {e}")
            return False

    def shutdown(self) -> None:
        """关闭插件，释放资源"""
        self._initialized = False
        self._config = {}
        logger.info("基础验证器插件已关闭")

    def validate(self, data: List[Dict[str, Any]], config: Optional[ConfigType] = None) -> Tuple[bool, List[str]]:
        """
        验证数据

        Args:
            data: 待验证的数据列表
            config: 验证配置，可包含：
                - required_fields: 必填字段列表
                - value_ranges: 数值范围配置 {字段名: {min: x, max: y}}
                - custom_rules: 自定义规则 {字段名: 正则表达式}
                - strict_mode: 严格模式，默认 False
                - stop_on_first_error: 遇到第一个错误时停止，默认 False

        Returns:
            (是否通过验证, 错误信息列表)
        """
        if not self._initialized:
            raise RuntimeError("插件未初始化，请先调用 initialize()")

        if not data:
            return True, []

        # 合并配置
        merged_config = {**self._config, **(config or {})}

        # 重置错误列表
        self._errors = []

        # 验证配置
        strict_mode = merged_config.get('strict_mode', False)
        stop_on_first_error = merged_config.get('stop_on_first_error', False)

        # 获取验证规则
        required_fields = merged_config.get('required_fields', [])
        value_ranges = merged_config.get('value_ranges', {})
        custom_rules = merged_config.get('custom_rules', {})

        # 逐条验证数据
        for record_index, record in enumerate(data, start=1):
            record_errors = self._validate_record(
                record, record_index,
                required_fields, value_ranges, custom_rules
            )

            if record_errors:
                self._errors.extend(record_errors)

                if stop_on_first_error:
                    break

        # 验证结果
        is_valid = len(self._errors) == 0

        if is_valid:
            logger.info(f"数据验证通过，共验证 {len(data)} 条记录")
        else:
            logger.warning(f"数据验证失败，发现 {len(self._errors)} 个错误")

        return is_valid, self._errors

    def _validate_record(self, record: Dict[str, Any], index: int,
                         required_fields: List[str],
                         value_ranges: Dict[str, Dict[str, Any]],
                         custom_rules: Dict[str, str]) -> List[str]:
        """
        验证单条记录

        Args:
            record: 数据记录
            index: 记录索引
            required_fields: 必填字段
            value_ranges: 数值范围
            custom_rules: 自定义规则

        Returns:
            错误信息列表
        """
        errors = []

        # 1. 必填字段验证
        for field in required_fields:
            if field not in record or record[field] is None or record[field] == '':
                errors.append(f"记录 {index}: 必填字段 '{field}' 缺失或为空")

        # 2. 数值范围验证
        for field, range_config in value_ranges.items():
            if field in record and record[field] is not None:
                value = record[field]
                min_val = range_config.get('min')
                max_val = range_config.get('max')

                # 尝试转换为数值
                try:
                    num_value = float(value)

                    if min_val is not None and num_value < min_val:
                        errors.append(
                            f"记录 {index}: 字段 '{field}' 的值 {num_value} 小于最小值 {min_val}"
                        )

                    if max_val is not None and num_value > max_val:
                        errors.append(
                            f"记录 {index}: 字段 '{field}' 的值 {num_value} 大于最大值 {max_val}"
                        )

                except (ValueError, TypeError):
                    errors.append(f"记录 {index}: 字段 '{field}' 的值 '{value}' 不是有效的数值")

        # 3. 自定义规则验证（正则表达式）
        for field, pattern in custom_rules.items():
            # 跳过非字段规则（如 email_pattern 是通用规则）
            if field.endswith('_pattern'):
                continue

            if field in record and record[field] is not None:
                value = str(record[field])
                if not re.match(pattern, value):
                    errors.append(
                        f"记录 {index}: 字段 '{field}' 的值 '{value}' 不符合规则 '{pattern}'"
                    )

        # 4. 邮箱格式验证（特殊处理）
        email_pattern = custom_rules.get('email_pattern')
        if email_pattern:
            for field in record:
                if 'email' in field.lower() and record[field] is not None:
                    value = str(record[field])
                    if value and not re.match(email_pattern, value):
                        errors.append(
                            f"记录 {index}: 字段 '{field}' 的邮箱格式无效: '{value}'"
                        )

        return errors

    def validate_field_types(self, data: List[Dict[str, Any]],
                            field_types: Dict[str, type]) -> Tuple[bool, List[str]]:
        """
        验证字段类型（额外功能）

        Args:
            data: 数据列表
            field_types: 字段类型配置 {字段名: 期望类型}

        Returns:
            (是否通过验证, 错误信息列表)
        """
        errors = []

        for record_index, record in enumerate(data, start=1):
            for field, expected_type in field_types.items():
                if field in record and record[field] is not None:
                    value = record[field]
                    if not isinstance(value, expected_type):
                        errors.append(
                            f"记录 {record_index}: 字段 '{field}' 期望类型 {expected_type.__name__}, "
                            f"实际类型 {type(value).__name__}"
                        )

        return len(errors) == 0, errors

    def validate_unique(self, data: List[Dict[str, Any]],
                       fields: List[str]) -> Tuple[bool, List[str]]:
        """
        验证字段唯一性（额外功能）

        Args:
            data: 数据列表
            fields: 需要唯一的字段列表

        Returns:
            (是否通过验证, 错误信息列表)
        """
        errors = []

        for field in fields:
            seen = set()
            duplicates = set()

            for record_index, record in enumerate(data, start=1):
                if field in record:
                    value = record[field]
                    if value in seen:
                        duplicates.add(value)
                    else:
                        seen.add(value)

            if duplicates:
                errors.append(
                    f"字段 '{field}' 存在重复值: {', '.join(map(str, list(duplicates)[:5]))}"
                )

        return len(errors) == 0, errors

    def get_validation_summary(self) -> Dict[str, Any]:
        """
        获取验证摘要信息

        Returns:
            验证摘要字典
        """
        return {
            'total_errors': len(self._errors),
            'error_categories': self._categorize_errors(),
            'sample_errors': self._errors[:5] if self._errors else []
        }

    def _categorize_errors(self) -> Dict[str, int]:
        """
        对错误进行分类统计

        Returns:
            错误分类统计
        """
        categories = {
            'missing_required': 0,
            'out_of_range': 0,
            'invalid_format': 0,
            'type_error': 0,
            'other': 0
        }

        for error in self._errors:
            if '必填' in error or '缺失' in error:
                categories['missing_required'] += 1
            elif '小于最小值' in error or '大于最大值' in error:
                categories['out_of_range'] += 1
            elif '格式' in error or '不符合规则' in error:
                categories['invalid_format'] += 1
            elif '类型' in error:
                categories['type_error'] += 1
            else:
                categories['other'] += 1

        return categories

    def get_dependencies(self) -> List[str]:
        """
        获取插件依赖的其他插件名称列表

        Returns:
            依赖插件名称列表
        """
        return []


# 为了通过模块名加载，提供类别名
BasicValidatorPlugin = BasicValidator
