# -*- coding: utf-8 -*-
"""
系统配置管理模块
集中管理所有配置参数和设置
"""

import os
import json
from pathlib import Path
from typing import Dict, Any, Optional
from dataclasses import dataclass, asdict


@dataclass
class ParserConfig:
    """解析器配置"""
    max_slides: int = 200
    min_text_length: int = 2
    max_text_length: int = 1000
    max_file_size_mb: int = 100
    enable_image_extraction: bool = True
    enable_notes_extraction: bool = True


@dataclass
class KnowledgeExtractionConfig:
    """知识抽取配置"""
    min_confidence: float = 0.6
    max_concepts_per_slide: int = 20
    enable_relation_extraction: bool = True
    enable_hierarchy_extraction: bool = True
    custom_keywords_file: Optional[str] = None


@dataclass
class GraphConfig:
    """图配置"""
    max_nodes_display: int = 100
    max_relationships_display: int = 500
    enable_centrality_analysis: bool = True
    enable_path_finding: bool = True
    default_node_size: int = 15
    default_edge_width: int = 2


@dataclass
class VisualizationConfig:
    """可视化配置"""
    default_width: int = 1200
    default_height: int = 800
    color_scheme: str = "default"
    enable_physics: bool = True
    physics_strength: float = 1.0
    show_labels: bool = True
    font_size: int = 12


@dataclass
class PerformanceConfig:
    """性能配置"""
    enable_caching: bool = True
    cache_size_mb: int = 100
    enable_parallel_processing: bool = True
    max_workers: int = 4
    enable_memory_optimization: bool = True


@dataclass
class LoggingConfig:
    """日志配置"""
    level: str = "INFO"
    enable_file_logging: bool = True
    log_file_path: str = "logs/app.log"
    max_log_file_size_mb: int = 10
    backup_count: int = 5
    enable_console_logging: bool = True


@dataclass
class SecurityConfig:
    """安全配置"""
    enable_input_validation: bool = True
    max_upload_size_mb: int = 50
    allowed_file_extensions: list = None
    enable_sanitization: bool = True
    max_concurrent_requests: int = 10

    def __post_init__(self):
        if self.allowed_file_extensions is None:
            self.allowed_file_extensions = ['.pptx', '.pdf', '.docx']


class SystemConfig:
    """系统配置管理器"""

    def __init__(self, config_file: Optional[str] = None):
        """
        初始化配置管理器

        Args:
            config_file: 配置文件路径
        """
        self.config_file = config_file or "config.json"
        self.base_dir = Path(__file__).parent.parent.parent

        # 默认配置
        self.parser = ParserConfig()
        self.knowledge_extraction = KnowledgeExtractionConfig()
        self.graph = GraphConfig()
        self.visualization = VisualizationConfig()
        self.performance = PerformanceConfig()
        self.logging = LoggingConfig()
        self.security = SecurityConfig()

        # 加载配置文件
        self.load_config()

        # 设置路径
        self._setup_paths()

    def _setup_paths(self):
        """设置系统路径"""
        self.data_dir = self.base_dir / "data"
        self.raw_data_dir = self.data_dir / "raw"
        self.processed_data_dir = self.data_dir / "processed"
        self.graph_data_dir = self.data_dir / "graph"
        self.cache_dir = self.base_dir / "cache"
        self.logs_dir = self.base_dir / "logs"
        self.temp_dir = self.base_dir / "temp"

        # 创建必要的目录
        for dir_path in [self.data_dir, self.processed_data_dir, self.graph_data_dir,
                         self.cache_dir, self.logs_dir, self.temp_dir]:
            dir_path.mkdir(parents=True, exist_ok=True)

    def load_config(self):
        """从文件加载配置"""
        config_path = self.base_dir / self.config_file
        if config_path.exists():
            try:
                with open(config_path, 'r', encoding='utf-8') as f:
                    config_data = json.load(f)

                # 更新各个配置对象
                if 'parser' in config_data:
                    self.parser = ParserConfig(**config_data['parser'])
                if 'knowledge_extraction' in config_data:
                    self.knowledge_extraction = KnowledgeExtractionConfig(**config_data['knowledge_extraction'])
                if 'graph' in config_data:
                    self.graph = GraphConfig(**config_data['graph'])
                if 'visualization' in config_data:
                    self.visualization = VisualizationConfig(**config_data['visualization'])
                if 'performance' in config_data:
                    self.performance = PerformanceConfig(**config_data['performance'])
                if 'logging' in config_data:
                    self.logging = LoggingConfig(**config_data['logging'])
                if 'security' in config_data:
                    self.security = SecurityConfig(**config_data['security'])

                print(f"配置已从 {config_path} 加载")

            except Exception as e:
                print(f"加载配置文件失败: {e}，使用默认配置")

    def save_config(self):
        """保存配置到文件"""
        config_path = self.base_dir / self.config_file
        try:
            config_data = {
                'parser': asdict(self.parser),
                'knowledge_extraction': asdict(self.knowledge_extraction),
                'graph': asdict(self.graph),
                'visualization': asdict(self.visualization),
                'performance': asdict(self.performance),
                'logging': asdict(self.logging),
                'security': asdict(self.security)
            }

            with open(config_path, 'w', encoding='utf-8') as f:
                json.dump(config_data, f, ensure_ascii=False, indent=2)

            print(f"配置已保存到 {config_path}")

        except Exception as e:
            print(f"保存配置文件失败: {e}")

    def get_paths(self) -> Dict[str, str]:
        """获取所有路径配置"""
        return {
            'base_dir': str(self.base_dir),
            'data_dir': str(self.data_dir),
            'raw_data_dir': str(self.raw_data_dir),
            'processed_data_dir': str(self.processed_data_dir),
            'graph_data_dir': str(self.graph_data_dir),
            'cache_dir': str(self.cache_dir),
            'logs_dir': str(self.logs_dir),
            'temp_dir': str(self.temp_dir)
        }

    def validate_config(self) -> bool:
        """验证配置的有效性"""
        try:
            # 验证数值范围
            if not (1 <= self.parser.max_slides <= 1000):
                raise ValueError("parser.max_slides 应在 1-1000 之间")

            if not (0.0 <= self.knowledge_extraction.min_confidence <= 1.0):
                raise ValueError("knowledge_extraction.min_confidence 应在 0.0-1.0 之间")

            if not (1 <= self.graph.max_nodes_display <= 1000):
                raise ValueError("graph.max_nodes_display 应在 1-1000 之间")

            if not (0.0 <= self.visualization.physics_strength <= 10.0):
                raise ValueError("visualization.physics_strength 应在 0.0-10.0 之间")

            if self.performance.max_workers <= 0:
                raise ValueError("performance.max_workers 应大于 0")

            # 验证日志级别
            valid_log_levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
            if self.logging.level not in valid_log_levels:
                raise ValueError(f"logging.level 应为以下之一: {valid_log_levels}")

            return True

        except Exception as e:
            print(f"配置验证失败: {e}")
            return False

    def get_environment_info(self) -> Dict[str, Any]:
        """获取环境信息"""
        import sys
        import platform

        return {
            'python_version': sys.version,
            'platform': platform.platform(),
            'architecture': platform.architecture(),
            'processor': platform.processor(),
            'working_directory': os.getcwd(),
            'config_loaded': self.config_file,
            'paths': self.get_paths()
        }

    def __str__(self):
        """配置信息的字符串表示"""
        info = []
        info.append("系统配置信息:")
        info.append(f"  解析器: 最大幻灯片数={self.parser.max_slides}, 最小文本长度={self.parser.min_text_length}")
        info.append(f"  知识抽取: 最小置信度={self.knowledge_extraction.min_confidence}")
        info.append(f"  图配置: 最大显示节点数={self.graph.max_nodes_display}")
        info.append(f"  可视化: 尺寸={self.visualization.default_width}x{self.visualization.default_height}")
        info.append(f"  性能: 缓存={self.performance.enable_caching}, 并行处理={self.performance.enable_parallel_processing}")
        info.append(f"  日志: 级别={self.logging.level}, 文件日志={self.logging.enable_file_logging}")
        info.append(f"  安全: 输入验证={self.security.enable_input_validation}")

        return "\n".join(info)


# 全局配置实例
config = SystemConfig()


def get_config() -> SystemConfig:
    """获取全局配置实例"""
    return config


def update_config(**kwargs):
    """更新配置"""
    for key, value in kwargs.items():
        if hasattr(config, key):
            setattr(config, key, value)
        else:
            print(f"未知配置项: {key}")


def reload_config():
    """重新加载配置"""
    global config
    config = SystemConfig()
    return config


if __name__ == "__main__":
    # 测试配置管理
    print("=== 系统配置测试 ===")

    # 显示当前配置
    print(config)

    # 验证配置
    is_valid = config.validate_config()
    print(f"\n配置验证: {'通过' if is_valid else '失败'}")

    # 显示环境信息
    env_info = config.get_environment_info()
    print(f"\nPython版本: {env_info['python_version'].split()[0]}")
    print(f"平台: {env_info['platform']}")

    # 显示路径信息
    print(f"\n数据目录: {config.data_dir}")
    print(f"日志目录: {config.logs_dir}")
    print(f"缓存目录: {config.cache_dir}")

    # 测试配置保存
    print(f"\n测试配置保存...")
    config.save_config()
    print("配置测试完成")