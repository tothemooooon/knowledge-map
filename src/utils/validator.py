# -*- coding: utf-8 -*-
"""
数据验证和安全模块
提供输入验证、数据清理和安全检查功能
"""

import os
import re
import hashlib
import magic
from pathlib import Path
from typing import Any, List, Dict, Optional, Union, Tuple
import json
import logging
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class ValidationResult:
    """验证结果"""
    is_valid: bool
    errors: List[str]
    warnings: List[str]
    sanitized_data: Any = None


class InputValidator:
    """输入验证器"""

    def __init__(self):
        # 允许的文件扩展名
        self.allowed_extensions = {'.pptx', '.pdf', '.docx', '.txt', '.json'}

        # 文件大小限制（字节）
        self.max_file_size = 100 * 1024 * 1024  # 100MB

        # 危险文件签名
        self.dangerous_signatures = [
            b'PK\x03\x04',  # ZIP/Office文档（需要额外检查）
            b'\x4d\x5a',     # Windows可执行文件
            b'\x7fELF',      # Linux可执行文件
            b'\xca\xfe\xba\xbe',  # Java类文件
            b'\xfe\xed\xfa',     # Mach-O可执行文件
        ]

        # SQL注入模式
        self.sql_injection_patterns = [
            r"(\b(SELECT|INSERT|UPDATE|DELETE|DROP|CREATE|ALTER|EXEC|UNION)\b)",
            r"(\b(OR|AND)\s+\d+\s*=\s*\d+)",
            r"(\b(OR|AND)\s+['\"][\w\s]*['\"]\s*=\s*['\"][\w\s]*['\"])",
            r"(;|\-\-|\/\*|\*\/)",
            r"(\b(SCRIPT|JAVASCRIPT|VBSCRIPT|ONLOAD|ONERROR)\b)",
        ]

        # XSS模式
        self.xss_patterns = [
            r"<\s*script[^>]*>.*?<\s*/\s*script\s*>",
            r"<\s*iframe[^>]*>.*?<\s*/\s*iframe\s*>",
            r"javascript\s*:",
            r"on\w+\s*=",
            r"<\s*img[^>]*src\s*=\s*['\"]\s*javascript:",
        ]

        # 路径遍历模式
        self.path_traversal_patterns = [
            r"\.\.[\\/]",
            r"[\\/]\.\.[\\/]",
            r"\.\.[\\/]\.\.[\\/]",
        ]

    def validate_file_path(self, file_path: Union[str, Path]) -> ValidationResult:
        """验证文件路径"""
        errors = []
        warnings = []
        sanitized_path = None

        try:
            if isinstance(file_path, str):
                path = Path(file_path)
            else:
                path = file_path

            # 基本检查
            if not path:
                errors.append("文件路径为空")
                return ValidationResult(False, errors, warnings)

            # 路径遍历检查
            path_str = str(path)
            for pattern in self.path_traversal_patterns:
                if re.search(pattern, path_str, re.IGNORECASE):
                    errors.append(f"路径包含潜在危险字符: {pattern}")
                    break

            # 文件扩展名检查
            if path.suffix.lower() not in self.allowed_extensions:
                errors.append(f"不支持的文件类型: {path.suffix}")
                return ValidationResult(False, errors, warnings)

            # 文件存在性检查
            if not path.exists():
                errors.append("文件不存在")
                return ValidationResult(False, errors, warnings)

            # 文件大小检查
            file_size = path.stat().st_size
            if file_size > self.max_file_size:
                errors.append(f"文件过大: {file_size / (1024*1024):.1f}MB (限制: {self.max_file_size / (1024*1024)}MB)")
                return ValidationResult(False, errors, warnings)

            if file_size == 0:
                errors.append("文件为空")
                return ValidationResult(False, errors, warnings)

            # 文件类型检查（基于内容）
            if not self._validate_file_content(path):
                errors.append("文件内容验证失败")
                return ValidationResult(False, errors, warnings)

            # 清理路径
            sanitized_path = path.resolve()

            # 警告检查
            if file_size > 50 * 1024 * 1024:  # 50MB
                warnings.append("文件较大，处理可能需要较长时间")

        except Exception as e:
            errors.append(f"路径验证过程中发生错误: {str(e)}")
            logger.error(f"文件路径验证失败: {e}")

        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            sanitized_data=sanitized_path
        )

    def _validate_file_content(self, file_path: Path) -> bool:
        """验证文件内容"""
        try:
            with open(file_path, 'rb') as f:
                header = f.read(1024)  # 读取前1024字节

            # 检查危险文件签名
            for signature in self.dangerous_signatures:
                if header.startswith(signature):
                    # 特殊处理：ZIP/Office文档需要进一步检查
                    if signature == b'PK\x03\x04' and file_path.suffix.lower() in self.allowed_extensions:
                        continue  # 允许的Office文档
                    else:
                        logger.warning(f"检测到危险文件签名: {signature.hex()}")
                        return False

            # 使用python-magic进行更精确的文件类型检测（如果可用）
            try:
                import magic
                file_type = magic.from_file(str(file_path))
                logger.info(f"检测到文件类型: {file_type}")

                # 检查是否为预期的文件类型
                expected_types = {
                    '.pptx': ['Microsoft PowerPoint', 'ZIP archive'],
                    '.pdf': ['PDF'],
                    '.docx': ['Microsoft Word', 'ZIP archive'],
                    '.txt': ['ASCII text', 'UTF-8 Unicode text'],
                    '.json': ['JSON data']
                }

                if file_path.suffix.lower() in expected_types:
                    if not any(expected in file_type for expected in expected_types[file_path.suffix.lower()]):
                        logger.warning(f"文件类型不匹配: 期望 {expected_types[file_path.suffix.lower()]}, 检测到 {file_type}")

            except ImportError:
                logger.debug("python-magic未安装，跳过深度文件类型检查")

            return True

        except Exception as e:
            logger.error(f"文件内容验证失败: {e}")
            return False

    def validate_text_input(self, text: str, max_length: int = 10000,
                           allow_html: bool = False) -> ValidationResult:
        """验证文本输入"""
        errors = []
        warnings = []
        sanitized_text = text

        try:
            if not isinstance(text, str):
                errors.append("输入必须是字符串")
                return ValidationResult(False, errors, warnings)

            # 长度检查
            if len(text) > max_length:
                errors.append(f"文本过长: {len(text)} (限制: {max_length})")
                sanitized_text = text[:max_length]

            # XSS检查
            if not allow_html:
                for pattern in self.xss_patterns:
                    if re.search(pattern, text, re.IGNORECASE | re.DOTALL):
                        errors.append(f"检测到潜在的XSS攻击: {pattern}")
                        break

            # SQL注入检查
            for pattern in self.sql_injection_patterns:
                if re.search(pattern, text, re.IGNORECASE):
                    errors.append(f"检测到潜在的SQL注入: {pattern}")
                    break

            # 清理文本
            sanitized_text = self._sanitize_text(text, allow_html)

            # 警告检查
            if len(sanitized_text) < len(text) * 0.8:
                warnings.append("文本在清理过程中被大量修改")

        except Exception as e:
            errors.append(f"文本验证过程中发生错误: {str(e)}")
            logger.error(f"文本验证失败: {e}")

        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            sanitized_data=sanitized_text
        )

    def _sanitize_text(self, text: str, allow_html: bool = False) -> str:
        """清理文本"""
        if not allow_html:
            # 移除HTML标签
            text = re.sub(r'<[^>]+>', '', text)

        # 移除控制字符
        text = re.sub(r'[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]', '', text)

        # 标准化空白字符
        text = re.sub(r'\s+', ' ', text)

        # 移除首尾空白
        text = text.strip()

        return text

    def validate_json_data(self, data: Any, schema: Optional[Dict] = None) -> ValidationResult:
        """验证JSON数据"""
        errors = []
        warnings = []
        sanitized_data = None

        try:
            if isinstance(data, str):
                # 如果是字符串，尝试解析
                try:
                    parsed_data = json.loads(data)
                except json.JSONDecodeError as e:
                    errors.append(f"JSON解析失败: {e}")
                    return ValidationResult(False, errors, warnings)
            else:
                parsed_data = data

            # 基本类型检查
            if not isinstance(parsed_data, (dict, list)):
                errors.append("JSON数据必须是对象或数组")
                return ValidationResult(False, errors, warnings)

            # 大小检查
            json_str = json.dumps(parsed_data, ensure_ascii=False)
            if len(json_str.encode('utf-8')) > 50 * 1024 * 1024:  # 50MB
                errors.append("JSON数据过大")
                return ValidationResult(False, errors, warnings)

            # 递归验证和清理
            sanitized_data = self._sanitize_json_data(parsed_data)

            # Schema验证（如果提供）
            if schema:
                schema_errors = self._validate_schema(sanitized_data, schema)
                errors.extend(schema_errors)

        except Exception as e:
            errors.append(f"JSON验证过程中发生错误: {str(e)}")
            logger.error(f"JSON验证失败: {e}")

        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            sanitized_data=sanitized_data
        )

    def _sanitize_json_data(self, data: Any, max_depth: int = 100) -> Any:
        """递归清理JSON数据"""
        if max_depth <= 0:
            raise ValueError("JSON数据嵌套过深")

        if isinstance(data, dict):
            return {
                self._sanitize_text(str(k), allow_html=False)[:1000]: self._sanitize_json_data(v, max_depth - 1)
                for k, v in data.items()
                if k is not None
            }
        elif isinstance(data, list):
            return [self._sanitize_json_data(item, max_depth - 1) for item in data]
        elif isinstance(data, str):
            return self._sanitize_text(data, allow_html=False)[:10000]
        else:
            return data

    def _validate_schema(self, data: Any, schema: Dict) -> List[str]:
        """验证JSON Schema"""
        errors = []

        # 简单的schema验证实现
        if 'type' in schema:
            expected_type = schema['type']
            if expected_type == 'object' and not isinstance(data, dict):
                errors.append(f"期望对象类型，实际为 {type(data).__name__}")
            elif expected_type == 'array' and not isinstance(data, list):
                errors.append(f"期望数组类型，实际为 {type(data).__name__}")
            elif expected_type == 'string' and not isinstance(data, str):
                errors.append(f"期望字符串类型，实际为 {type(data).__name__}")

        if 'required' in schema and isinstance(data, dict):
            for required_field in schema['required']:
                if required_field not in data:
                    errors.append(f"缺少必需字段: {required_field}")

        return errors


class DataCleaner:
    """数据清理器"""

    @staticmethod
    def clean_text(text: str) -> str:
        """清理文本"""
        if not isinstance(text, str):
            return ""

        # 移除多余空白
        text = re.sub(r'\s+', ' ', text)

        # 移除特殊字符
        text = re.sub(r'[^\w\s\u4e00-\u9fff.,!?;:()\[\]{}"\'-]', ' ', text)

        # 清理重复字符
        text = re.sub(r'(.)\1{2,}', r'\1\1', text)

        return text.strip()

    @staticmethod
    def clean_concept_name(concept: str) -> str:
        """清理概念名称"""
        if not isinstance(concept, str):
            return ""

        # 移除常见的无用前缀和后缀
        prefixes_to_remove = ['第', '一、', '二、', '三、', '1.', '2.', '3.']
        suffixes_to_remove = ['：', ':', '。', '.', '，', ',']

        for prefix in prefixes_to_remove:
            if concept.startswith(prefix):
                concept = concept[len(prefix):]
                break

        for suffix in suffixes_to_remove:
            if concept.endswith(suffix):
                concept = concept[:-len(suffix)]

        # 清理文本
        concept = DataCleaner.clean_text(concept)

        # 长度限制
        if len(concept) > 100:
            concept = concept[:100]

        return concept.strip()

    @staticmethod
    def deduplicate_list(items: List[str], case_sensitive: bool = False) -> List[str]:
        """去重列表"""
        if not case_sensitive:
            seen = set()
            result = []
            for item in items:
                item_lower = item.lower()
                if item_lower not in seen:
                    seen.add(item_lower)
                    result.append(item)
            return result
        else:
            return list(dict.fromkeys(items))


class SecurityChecker:
    """安全检查器"""

    @staticmethod
    def calculate_file_hash(file_path: Path) -> str:
        """计算文件哈希"""
        hash_md5 = hashlib.md5()
        try:
            with open(file_path, "rb") as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hash_md5.update(chunk)
            return hash_md5.hexdigest()
        except Exception as e:
            logger.error(f"计算文件哈希失败: {e}")
            return ""

    @staticmethod
    def check_malicious_patterns(content: str) -> List[str]:
        """检查恶意模式"""
        patterns = [
            r'<\s*script[^>]*>',
            r'javascript\s*:',
            r'eval\s*\(',
            r'exec\s*\(',
            r'system\s*\(',
            r'shell_exec\s*\(',
            r'passthru\s*\(',
            r'file_get_contents\s*\(',
            r'fopen\s*\(',
            r'unlink\s*\(',
            r'rmdir\s*\(',
            r'mkdir\s*\(',
            r'chmod\s*\(',
        ]

        found_patterns = []
        for pattern in patterns:
            if re.search(pattern, content, re.IGNORECASE):
                found_patterns.append(pattern)

        return found_patterns

    @staticmethod
    def sanitize_filename(filename: str) -> str:
        """清理文件名"""
        # 移除危险字符
        filename = re.sub(r'[<>:"/\\|?*]', '', filename)

        # 移除控制字符
        filename = re.sub(r'[\x00-\x1f\x7f]', '', filename)

        # 替换空格为下划线
        filename = re.sub(r'\s+', '_', filename)

        # 限制长度
        if len(filename) > 255:
            name, ext = os.path.splitext(filename)
            filename = name[:255-len(ext)] + ext

        return filename.strip()


# 全局验证器实例
input_validator = InputValidator()
data_cleaner = DataCleaner()
security_checker = SecurityChecker()


def validate_file_input(file_path: Union[str, Path]) -> ValidationResult:
    """验证文件输入"""
    return input_validator.validate_file_path(file_path)


def validate_text_input(text: str, max_length: int = 10000) -> ValidationResult:
    """验证文本输入"""
    return input_validator.validate_text_input(text, max_length)


def sanitize_data(data: Any) -> Any:
    """清理数据"""
    if isinstance(data, str):
        return data_cleaner.clean_text(data)
    elif isinstance(data, list):
        return [sanitize_data(item) for item in data]
    elif isinstance(data, dict):
        return {key: sanitize_data(value) for key, value in data.items()}
    else:
        return data


if __name__ == "__main__":
    # 测试验证功能
    print("=== 数据验证和安全测试 ===")

    validator = InputValidator()

    # 测试文件路径验证
    test_file = Path("../货币金融学/第2章 货币与货币制度.pptx")
    if test_file.exists():
        result = validator.validate_file_path(test_file)
        print(f"文件验证结果: {result.is_valid}")
        if result.errors:
            print(f"错误: {result.errors}")
        if result.warnings:
            print(f"警告: {result.warnings}")

    # 测试文本验证
    test_texts = [
        "正常文本内容",
        "<script>alert('xss')</script>",
        "SELECT * FROM users WHERE id = 1 OR 1=1",
        "../../../etc/passwd"
    ]

    for text in test_texts:
        result = validator.validate_text_input(text)
        print(f"文本验证结果: {result.is_valid} - {text[:20]}...")
        if result.errors:
            print(f"  错误: {result.errors}")

    # 测试数据清理
    dirty_text = "  这是一个  包含  多余空白的   文本！！  "
    clean_text = data_cleaner.clean_text(dirty_text)
    print(f"清理前: '{dirty_text}'")
    print(f"清理后: '{clean_text}'")

    # 测试概念清理
    concept = "1. 货币的定义：这是货币的概念说明。"
    clean_concept = data_cleaner.clean_concept_name(concept)
    print(f"概念清理前: '{concept}'")
    print(f"概念清理后: '{clean_concept}'")

    print("验证和安全测试完成")