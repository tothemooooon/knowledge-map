# -*- coding: utf-8 -*-
"""
日志管理模块
提供统一的日志记录功能
"""

import os
import sys
import logging
import logging.handlers
from pathlib import Path
from typing import Optional, Dict, Any
import json
import traceback
from datetime import datetime


class ColoredFormatter(logging.Formatter):
    """彩色日志格式化器"""

    # ANSI颜色代码
    COLORS = {
        'DEBUG': '\033[36m',    # 青色
        'INFO': '\033[32m',     # 绿色
        'WARNING': '\033[33m',  # 黄色
        'ERROR': '\033[31m',    # 红色
        'CRITICAL': '\033[35m', # 紫色
    }
    RESET = '\033[0m'

    def format(self, record):
        # 添加颜色
        if hasattr(record, 'levelname') and record.levelname in self.COLORS:
            record.levelname = f"{self.COLORS[record.levelname]}{record.levelname}{self.RESET}"

        return super().format(record)


class JSONFormatter(logging.Formatter):
    """JSON格式日志格式化器"""

    def format(self, record):
        log_entry = {
            'timestamp': datetime.fromtimestamp(record.created).isoformat(),
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
            'module': record.module,
            'function': record.funcName,
            'line': record.lineno
        }

        # 添加异常信息
        if record.exc_info:
            log_entry['exception'] = {
                'type': record.exc_info[0].__name__,
                'message': str(record.exc_info[1]),
                'traceback': traceback.format_exception(*record.exc_info)
            }

        # 添加额外字段
        if hasattr(record, 'extra_fields'):
            log_entry.update(record.extra_fields)

        return json.dumps(log_entry, ensure_ascii=False)


class SystemLogger:
    """系统日志管理器"""

    def __init__(self, name: str = "MonetaryFinanceKG", config: Optional[Dict[str, Any]] = None):
        """
        初始化日志管理器

        Args:
            name: 日志器名称
            config: 日志配置
        """
        self.name = name
        self.config = config or {}
        self.logger = logging.getLogger(name)
        self._setup_logger()

    def _setup_logger(self):
        """设置日志器"""
        # 清除现有处理器
        self.logger.handlers.clear()

        # 设置日志级别
        level = getattr(logging, self.config.get('level', 'INFO').upper())
        self.logger.setLevel(level)

        # 设置日志格式
        log_format = self.config.get('format',
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        formatter = logging.Formatter(log_format)

        # 控制台处理器
        if self.config.get('enable_console', True):
            console_handler = logging.StreamHandler(sys.stdout)

            # 使用彩色格式化器（如果不是Windows或支持ANSI）
            if sys.platform != 'win32' or self.config.get('use_colors', False):
                console_formatter = ColoredFormatter(log_format)
            else:
                console_formatter = formatter

            console_handler.setFormatter(console_formatter)
            self.logger.addHandler(console_handler)

        # 文件处理器
        if self.config.get('enable_file', True):
            log_file = self.config.get('log_file', 'logs/app.log')
            self._setup_file_handler(log_file, formatter)

        # JSON文件处理器
        if self.config.get('enable_json_file', False):
            json_file = self.config.get('json_log_file', 'logs/app.json')
            json_formatter = JSONFormatter()
            self._setup_file_handler(json_file, json_formatter)

        # 防止日志传播到根日志器
        self.logger.propagate = False

    def _setup_file_handler(self, log_file: str, formatter: logging.Formatter):
        """设置文件处理器"""
        try:
            # 确保日志目录存在
            log_path = Path(log_file)
            log_path.parent.mkdir(parents=True, exist_ok=True)

            # 创建轮转文件处理器
            max_bytes = self.config.get('max_file_size_mb', 10) * 1024 * 1024
            backup_count = self.config.get('backup_count', 5)

            file_handler = logging.handlers.RotatingFileHandler(
                log_file,
                maxBytes=max_bytes,
                backupCount=backup_count,
                encoding='utf-8'
            )
            file_handler.setFormatter(formatter)
            self.logger.addHandler(file_handler)

        except Exception as e:
            print(f"设置文件日志处理器失败: {e}")

    def debug(self, message: str, **kwargs):
        """记录调试信息"""
        self._log(logging.DEBUG, message, **kwargs)

    def info(self, message: str, **kwargs):
        """记录信息"""
        self._log(logging.INFO, message, **kwargs)

    def warning(self, message: str, **kwargs):
        """记录警告"""
        self._log(logging.WARNING, message, **kwargs)

    def error(self, message: str, **kwargs):
        """记录错误"""
        self._log(logging.ERROR, message, **kwargs)

    def critical(self, message: str, **kwargs):
        """记录严重错误"""
        self._log(logging.CRITICAL, message, **kwargs)

    def exception(self, message: str, **kwargs):
        """记录异常（包含堆栈信息）"""
        kwargs['exc_info'] = True
        self._log(logging.ERROR, message, **kwargs)

    def _log(self, level: int, message: str, **kwargs):
        """内部日志记录方法"""
        extra_fields = {k: v for k, v in kwargs.items()
                       if k not in ['exc_info']}

        if extra_fields:
            # 创建带有额外字段的LogRecord
            record = self.logger.makeRecord(
                self.logger.name, level, "", 0, message, (), None
            )
            record.extra_fields = extra_fields
            if kwargs.get('exc_info'):
                record.exc_info = sys.exc_info()
            self.logger.handle(record)
        else:
            self.logger.log(level, message, exc_info=kwargs.get('exc_info'))

    def log_function_call(self, func_name: str, args: tuple = (), kwargs: dict = None):
        """记录函数调用"""
        kwargs = kwargs or {}
        self.debug(f"调用函数 {func_name}",
                  args_count=len(args),
                  kwargs_keys=list(kwargs.keys()))

    def log_performance(self, operation: str, duration: float, **metrics):
        """记录性能信息"""
        self.info(f"性能统计 - {operation}",
                 duration=f"{duration:.3f}s",
                 **metrics)

    def log_data_processing(self, data_type: str, input_count: int,
                          output_count: int, **details):
        """记录数据处理信息"""
        self.info(f"数据处理 - {data_type}",
                 input_count=input_count,
                 output_count=output_count,
                 success_rate=f"{output_count/input_count:.2%}" if input_count > 0 else 0,
                 **details)

    def log_error_with_context(self, error: Exception, context: Dict[str, Any]):
        """记录带上下文的错误信息"""
        self.error(f"错误发生: {str(error)}",
                 error_type=type(error).__name__,
                 context=context)

    def create_child_logger(self, name: str) -> 'SystemLogger':
        """创建子日志器"""
        child_name = f"{self.name}.{name}"
        return SystemLogger(child_name, self.config)


# 日志装饰器
def log_execution_time(logger: Optional[SystemLogger] = None):
    """记录函数执行时间的装饰器"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            start_time = datetime.now()
            func_logger = logger or get_default_logger()

            try:
                func_logger.log_function_call(func.__name__, args, kwargs)
                result = func(*args, **kwargs)

                duration = (datetime.now() - start_time).total_seconds()
                func_logger.log_performance(
                    f"函数执行 - {func.__name__}",
                    duration,
                    success=True
                )

                return result

            except Exception as e:
                duration = (datetime.now() - start_time).total_seconds()
                func_logger.log_performance(
                    f"函数执行 - {func.__name__}",
                    duration,
                    success=False,
                    error=str(e)
                )

                func_logger.log_error_with_context(
                    e,
                    {
                        'function': func.__name__,
                        'args': str(args)[:200],
                        'kwargs': str(kwargs)[:200],
                        'duration': duration
                    }
                )

                raise

        return wrapper
    return decorator


def setup_logging(config: Dict[str, Any]) -> SystemLogger:
    """设置全局日志系统"""
    logger = SystemLogger("MonetaryFinanceKG", config)

    # 设置第三方库的日志级别
    logging.getLogger('pptx').setLevel(logging.WARNING)
    logging.getLogger('jieba').setLevel(logging.WARNING)
    logging.getLogger('matplotlib').setLevel(logging.WARNING)
    logging.getLogger('PIL').setLevel(logging.WARNING)

    return logger


def get_default_logger() -> SystemLogger:
    """获取默认日志器"""
    return SystemLogger("MonetaryFinanceKG")


# 全局日志器实例
default_logger = None


def init_logger(config: Optional[Dict[str, Any]] = None) -> SystemLogger:
    """初始化全局日志器"""
    global default_logger
    default_logger = SystemLogger("MonetaryFinanceKG", config)
    return default_logger


def get_logger() -> SystemLogger:
    """获取全局日志器"""
    global default_logger
    if default_logger is None:
        default_logger = get_default_logger()
    return default_logger


def debug(message: str, **kwargs):
    """记录调试信息"""
    get_logger().debug(message, **kwargs)


def info(message: str, **kwargs):
    """记录信息"""
    get_logger().info(message, **kwargs)


def warning(message: str, **kwargs):
    """记录警告"""
    get_logger().warning(message, **kwargs)


def error(message: str, **kwargs):
    """记录错误"""
    get_logger().error(message, **kwargs)


def exception(message: str, **kwargs):
    """记录异常"""
    get_logger().exception(message, **kwargs)


if __name__ == "__main__":
    # 测试日志功能
    config = {
        'level': 'DEBUG',
        'enable_console': True,
        'enable_file': True,
        'log_file': 'logs/test.log',
        'use_colors': True
    }

    logger = setup_logging(config)

    print("=== 日志系统测试 ===")

    # 测试不同级别的日志
    logger.debug("这是一条调试信息")
    logger.info("这是一条信息")
    logger.warning("这是一条警告")
    logger.error("这是一条错误")

    # 测试带额外字段的日志
    logger.info("数据处理完成",
              input_count=100,
              output_count=95,
              duration=1.23)

    # 测试异常记录
    try:
        1 / 0
    except Exception:
        logger.exception("发生了除零错误")

    # 测试性能记录
    import time
    start_time = time.time()
    time.sleep(0.1)
    duration = time.time() - start_time
    logger.log_performance("测试操作", duration, items_processed=10)

    print("日志测试完成")