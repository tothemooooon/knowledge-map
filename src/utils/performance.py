# -*- coding: utf-8 -*-
"""
性能优化模块
提供缓存、并行处理和性能监控功能
"""

import time
import functools
import threading
import multiprocessing
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor, as_completed
from typing import Any, Callable, Dict, List, Optional, Union
import json
import pickle
import hashlib
from pathlib import Path
import logging
from dataclasses import dataclass, asdict
from collections import defaultdict
import psutil
import gc

logger = logging.getLogger(__name__)


@dataclass
class PerformanceMetrics:
    """性能指标"""
    operation_name: str
    duration: float
    memory_usage_mb: float
    cpu_usage_percent: float
    success: bool
    error_message: str = ""
    timestamp: float = 0.0
    additional_metrics: Dict[str, Any] = None

    def __post_init__(self):
        if self.additional_metrics is None:
            self.additional_metrics = {}
        if self.timestamp == 0.0:
            self.timestamp = time.time()


class MemoryCache:
    """内存缓存实现"""

    def __init__(self, max_size: int = 1000, ttl: Optional[float] = None):
        """
        初始化内存缓存

        Args:
            max_size: 最大缓存项数
            ttl: 生存时间（秒）
        """
        self.max_size = max_size
        self.ttl = ttl
        self.cache = {}
        self.access_times = {}
        self.creation_times = {}
        self.lock = threading.RLock()

    def _is_expired(self, key: str) -> bool:
        """检查缓存项是否过期"""
        if self.ttl is None:
            return False
        return time.time() - self.creation_times.get(key, 0) > self.ttl

    def _evict_if_needed(self):
        """如果需要，清理缓存"""
        while len(self.cache) >= self.max_size:
            # 找到最少使用的项
            oldest_key = min(self.access_times.keys(), key=lambda k: self.access_times[k])
            self._remove_item(oldest_key)

    def _remove_item(self, key: str):
        """移除缓存项"""
        self.cache.pop(key, None)
        self.access_times.pop(key, None)
        self.creation_times.pop(key, None)

    def get(self, key: str) -> Optional[Any]:
        """获取缓存值"""
        with self.lock:
            if key in self.cache and not self._is_expired(key):
                self.access_times[key] = time.time()
                return self.cache[key]
            elif key in self.cache:
                # 过期了，移除
                self._remove_item(key)
            return None

    def set(self, key: str, value: Any):
        """设置缓存值"""
        with self.lock:
            current_time = time.time()

            # 如果键已存在，更新值
            if key in self.cache:
                self.cache[key] = value
                self.access_times[key] = current_time
                return

            # 检查是否需要清理
            self._evict_if_needed()

            # 添加新项
            self.cache[key] = value
            self.access_times[key] = current_time
            self.creation_times[key] = current_time

    def clear(self):
        """清空缓存"""
        with self.lock:
            self.cache.clear()
            self.access_times.clear()
            self.creation_times.clear()

    def size(self) -> int:
        """获取缓存大小"""
        return len(self.cache)

    def cleanup_expired(self):
        """清理过期项"""
        with self.lock:
            expired_keys = [key for key in self.cache if self._is_expired(key)]
            for key in expired_keys:
                self._remove_item(key)


class FileCache:
    """文件缓存实现"""

    def __init__(self, cache_dir: str = "cache", ttl: Optional[float] = None):
        """
        初始化文件缓存

        Args:
            cache_dir: 缓存目录
            ttl: 生存时间（秒）
        """
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.ttl = ttl

    def _get_cache_path(self, key: str) -> Path:
        """获取缓存文件路径"""
        # 使用MD5哈希作为文件名
        key_hash = hashlib.md5(key.encode('utf-8')).hexdigest()
        return self.cache_dir / f"{key_hash}.cache"

    def _is_expired(self, cache_path: Path) -> bool:
        """检查缓存文件是否过期"""
        if self.ttl is None:
            return False

        try:
            mtime = cache_path.stat().st_mtime
            return time.time() - mtime > self.ttl
        except OSError:
            return True

    def get(self, key: str) -> Optional[Any]:
        """获取缓存值"""
        cache_path = self._get_cache_path(key)

        if not cache_path.exists() or self._is_expired(cache_path):
            return None

        try:
            with open(cache_path, 'rb') as f:
                return pickle.load(f)
        except Exception as e:
            logger.error(f"读取缓存文件失败: {e}")
            # 删除损坏的缓存文件
            try:
                cache_path.unlink()
            except:
                pass
            return None

    def set(self, key: str, value: Any):
        """设置缓存值"""
        cache_path = self._get_cache_path(key)

        try:
            with open(cache_path, 'wb') as f:
                pickle.dump(value, f)
        except Exception as e:
            logger.error(f"写入缓存文件失败: {e}")

    def clear(self):
        """清空缓存"""
        try:
            for cache_file in self.cache_dir.glob("*.cache"):
                cache_file.unlink()
        except Exception as e:
            logger.error(f"清空文件缓存失败: {e}")

    def cleanup_expired(self):
        """清理过期文件"""
        try:
            for cache_file in self.cache_dir.glob("*.cache"):
                if self._is_expired(cache_file):
                    cache_file.unlink()
        except Exception as e:
            logger.error(f"清理过期缓存失败: {e}")


class PerformanceMonitor:
    """性能监控器"""

    def __init__(self):
        self.metrics: List[PerformanceMetrics] = []
        self.operation_stats = defaultdict(list)
        self.lock = threading.Lock()

    def record_metrics(self, metrics: PerformanceMetrics):
        """记录性能指标"""
        with self.lock:
            self.metrics.append(metrics)
            self.operation_stats[metrics.operation_name].append(metrics)

    def get_operation_stats(self, operation_name: str) -> Dict[str, Any]:
        """获取操作统计信息"""
        with self.lock:
            if operation_name not in self.operation_stats:
                return {}

            operation_metrics = self.operation_stats[operation_name]

            durations = [m.duration for m in operation_metrics]
            success_count = sum(1 for m in operation_metrics if m.success)
            total_count = len(operation_metrics)

            return {
                'operation_name': operation_name,
                'total_count': total_count,
                'success_count': success_count,
                'success_rate': success_count / total_count if total_count > 0 else 0,
                'avg_duration': sum(durations) / len(durations) if durations else 0,
                'min_duration': min(durations) if durations else 0,
                'max_duration': max(durations) if durations else 0,
                'avg_memory_mb': sum(m.memory_usage_mb for m in operation_metrics) / len(operation_metrics) if operation_metrics else 0,
                'avg_cpu_percent': sum(m.cpu_usage_percent for m in operation_metrics) / len(operation_metrics) if operation_metrics else 0
            }

    def get_all_stats(self) -> Dict[str, Any]:
        """获取所有统计信息"""
        with self.lock:
            stats = {
                'total_operations': len(self.metrics),
                'operation_stats': {}
            }

            for operation_name in self.operation_stats:
                stats['operation_stats'][operation_name] = self.get_operation_stats(operation_name)

            return stats

    def clear_metrics(self):
        """清空指标"""
        with self.lock:
            self.metrics.clear()
            self.operation_stats.clear()


def memory_cache(max_size: int = 1000, ttl: Optional[float] = None):
    """内存缓存装饰器"""
    cache = MemoryCache(max_size, ttl)

    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # 生成缓存键
            cache_key = f"{func.__name__}_{hash((args, tuple(sorted(kwargs.items()))))}"

            # 尝试从缓存获取
            result = cache.get(cache_key)
            if result is not None:
                logger.debug(f"缓存命中: {func.__name__}")
                return result

            # 执行函数
            result = func(*args, **kwargs)

            # 存入缓存
            cache.set(cache_key, result)
            logger.debug(f"缓存存储: {func.__name__}")

            return result

        return wrapper
    return decorator


def file_cache(cache_dir: str = "cache", ttl: Optional[float] = None):
    """文件缓存装饰器"""
    cache = FileCache(cache_dir, ttl)

    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # 生成缓存键
            cache_key = f"{func.__name__}_{hash((args, tuple(sorted(kwargs.items()))))}"

            # 尝试从缓存获取
            result = cache.get(cache_key)
            if result is not None:
                logger.debug(f"文件缓存命中: {func.__name__}")
                return result

            # 执行函数
            result = func(*args, **kwargs)

            # 存入缓存
            cache.set(cache_key, result)
            logger.debug(f"文件缓存存储: {func.__name__}")

            return result

        return wrapper
    return decorator


def performance_monitor(monitor: Optional[PerformanceMonitor] = None):
    """性能监控装饰器"""
    if monitor is None:
        monitor = PerformanceMonitor()

    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # 记录开始状态
            start_time = time.time()
            process = psutil.Process()
            start_memory = process.memory_info().rss / 1024 / 1024  # MB
            start_cpu = process.cpu_percent()

            try:
                # 执行函数
                result = func(*args, **kwargs)

                # 记录成功指标
                end_time = time.time()
                end_memory = process.memory_info().rss / 1024 / 1024  # MB
                end_cpu = process.cpu_percent()

                metrics = PerformanceMetrics(
                    operation_name=func.__name__,
                    duration=end_time - start_time,
                    memory_usage_mb=end_memory - start_memory,
                    cpu_usage_percent=end_cpu - start_cpu,
                    success=True
                )

                monitor.record_metrics(metrics)
                return result

            except Exception as e:
                # 记录失败指标
                end_time = time.time()
                end_memory = process.memory_info().rss / 1024 / 1024  # MB
                end_cpu = process.cpu_percent()

                metrics = PerformanceMetrics(
                    operation_name=func.__name__,
                    duration=end_time - start_time,
                    memory_usage_mb=end_memory - start_memory,
                    cpu_usage_percent=end_cpu - start_cpu,
                    success=False,
                    error_message=str(e)
                )

                monitor.record_metrics(metrics)
                raise

        return wrapper
    return decorator


class ParallelProcessor:
    """并行处理器"""

    def __init__(self, max_workers: Optional[int] = None):
        """
        初始化并行处理器

        Args:
            max_workers: 最大工作线程数
        """
        self.max_workers = max_workers or min(32, (os.cpu_count() or 1) + 4)

    def process_parallel(self, func: Callable, items: List[Any],
                        use_processes: bool = False) -> List[Any]:
        """
        并行处理项目列表

        Args:
            func: 处理函数
            items: 要处理的项目列表
            use_processes: 是否使用进程池（True）还是线程池（False）

        Returns:
            处理结果列表
        """
        if not items:
            return []

        executor_class = ProcessPoolExecutor if use_processes else ThreadPoolExecutor

        with executor_class(max_workers=self.max_workers) as executor:
            # 提交所有任务
            future_to_item = {executor.submit(func, item): item for item in items}

            # 收集结果
            results = []
            for future in as_completed(future_to_item):
                item = future_to_item[future]
                try:
                    result = future.result()
                    results.append(result)
                except Exception as e:
                    logger.error(f"处理项目失败: {item}, 错误: {e}")
                    results.append(None)

        return results

    def process_chunks(self, func: Callable, items: List[Any],
                      chunk_size: int = 10, use_processes: bool = False) -> List[Any]:
        """
        分块并行处理

        Args:
            func: 处理函数
            items: 要处理的项目列表
            chunk_size: 块大小
            use_processes: 是否使用进程池

        Returns:
            处理结果列表
        """
        if not items:
            return []

        # 分块
        chunks = [items[i:i + chunk_size] for i in range(0, len(items), chunk_size)]

        def process_chunk(chunk):
            return [func(item) for item in chunk]

        # 并行处理块
        chunk_results = self.process_parallel(process_chunk, chunks, use_processes)

        # 展平结果
        results = []
        for chunk_result in chunk_results:
            if chunk_result:
                results.extend(chunk_result)

        return results


class MemoryOptimizer:
    """内存优化器"""

    @staticmethod
    def optimize_memory():
        """优化内存使用"""
        # 强制垃圾回收
        collected = gc.collect()
        logger.debug(f"垃圾回收: 清理了 {collected} 个对象")

        # 获取当前内存使用情况
        process = psutil.Process()
        memory_info = process.memory_info()
        memory_mb = memory_info.rss / 1024 / 1024

        logger.debug(f"当前内存使用: {memory_mb:.1f} MB")

        return memory_mb

    @staticmethod
    def limit_memory_usage(max_memory_mb: float):
        """限制内存使用"""
        process = psutil.Process()
        memory_mb = process.memory_info().rss / 1024 / 1024

        if memory_mb > max_memory_mb:
            logger.warning(f"内存使用过高: {memory_mb:.1f} MB > {max_memory_mb} MB")
            MemoryOptimizer.optimize_memory()

            # 再次检查
            memory_mb = process.memory_info().rss / 1024 / 1024
            if memory_mb > max_memory_mb:
                logger.error(f"内存优化后仍然过高: {memory_mb:.1f} MB")

        return memory_mb


# 全局实例
memory_cache_instance = MemoryCache()
file_cache_instance = FileCache()
performance_monitor_instance = PerformanceMonitor()


def get_memory_cache() -> MemoryCache:
    """获取内存缓存实例"""
    return memory_cache_instance


def get_file_cache() -> FileCache:
    """获取文件缓存实例"""
    return file_cache_instance


def get_performance_monitor() -> PerformanceMonitor:
    """获取性能监控实例"""
    return performance_monitor_instance


if __name__ == "__main__":
    # 测试性能功能
    print("=== 性能优化测试 ===")

    # 测试缓存
    @memory_cache(max_size=10)
    def fibonacci(n):
        if n <= 1:
            return n
        return fibonacci(n-1) + fibonacci(n-2)

    start_time = time.time()
    result = fibonacci(30)
    duration = time.time() - start_time
    print(f"斐波那契数列计算: {result}, 耗时: {duration:.3f}s")

    # 再次计算（应该使用缓存）
    start_time = time.time()
    result = fibonacci(30)
    duration = time.time() - start_time
    print(f"缓存计算: {result}, 耗时: {duration:.3f}s")

    # 测试并行处理
    def square(x):
        time.sleep(0.1)  # 模拟耗时操作
        return x * x

    processor = ParallelProcessor(max_workers=4)
    numbers = list(range(10))

    start_time = time.time()
    results = processor.process_parallel(square, numbers)
    duration = time.time() - start_time
    print(f"并行处理: {results}, 耗时: {duration:.3f}s")

    # 测试内存优化
    memory_mb = MemoryOptimizer.optimize_memory()
    print(f"当前内存使用: {memory_mb:.1f} MB")

    # 测试性能监控
    @performance_monitor()
    def test_function(n):
        time.sleep(0.05)
        return n * 2

    for i in range(5):
        test_function(i)

    stats = performance_monitor_instance.get_all_stats()
    print(f"性能统计: {stats}")

    print("性能优化测试完成")