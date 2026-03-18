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

sys.path.insert(0, str(Path(__file__).parent.parent))

from interfaces import DataValidator, Plugin, ConfigType

logger = logging.getLogger(__name__)


class BasicValidator(DataValidator, Plugin):
    """基础数据验证器插件"""

    def __init__(self):
        self._initialized = False
        self._config: ConfigType = {}
        self._errors: List[str] = []

    @property
    def name(self) -> str:
        return "basic_validator"

    @property
    def version(self) -> str:
        return "1.0.0"

    def initialize(self, config: Optional[ConfigType] = None) -> bool:
        try:
            self._config = config or {}
            self._initialized = True
            logger.info("基础验证器插件初始化成功")
            return True
        except Exception as e:
            logger.error(f"基础验证器插件初始化失败: {e}")
            return False

    def shutdown(self) -> None:
        self._initialized = False
        self._config = {}
        logger.info("基础验证器插件已关闭")

    def validate(self, data: List[Dict[str, Any]], config: Optional[ConfigType] = None) -> Tuple[bool, List[str]]:
        if not self._initialized:
            raise RuntimeError("插件未初始化，请先调用 initialize()")

        if not data:
            return True, []

        merged_config = {**self._config, **(config or {})}

        self._errors = []

        strict_mode = merged_config.get('strict_mode', False)
        stop_on_first_error = merged_config.get('stop_on_first_error', False)

        required_fields = merged_config.get('required_fields', [])
        value_ranges = merged_config.get('value_ranges', {})
        custom_rules = merged_config.get('custom_rules', {})

        for record_index, record in enumerate(data, start=1):
            record_errors = self._validate_record(
                record, record_index,
                required_fields, value_ranges, custom_rules
            )

            if record_errors:
                self._errors.extend(record_errors)

                if stop_on_first_error:
                    break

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
        errors = []

        for field in required_fields:
            if field not in record or record[field] is None or record[field] == '':
                errors.append(f"记录 {index}: 必填字段 '{field}' 缺失或为空")

        for field, range_config in value_ranges.items():
            if field in record and record[field] is not None:
                value = record[field]
                min_val = range_config.get('min')
                max_val = range_config.get('max')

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

        for field, pattern in custom_rules.items():
            if field.endswith('_pattern'):
                continue

            if field in record and record[field] is not None:
                value = str(record[field])
                if not re.match(pattern, value):
                    errors.append(
                        f"记录 {index}: 字段 '{field}' 的值 '{value}' 不符合规则 '{pattern}'"
                    )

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

    def get_dependencies(self) -> List[str]:
        return []


BasicValidatorPlugin = BasicValidator
