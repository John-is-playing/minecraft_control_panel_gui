import psutil
import time
from datetime import datetime
from collections import deque
from typing import Dict, List, Optional, Tuple


class CPUMonitor:
    """CPU监控类，用于获取和处理CPU使用率数据"""
    
    def __init__(self):
        """初始化CPU监控器"""
        self._last_cpu_times = None
        self._process_cpu_history = {}  # 用于存储进程的CPU使用率历史
        self._process_last_times = {}    # 用于存储进程的上次CPU时间
        self._initialize_cpu_times()
    
    def _initialize_cpu_times(self):
        """初始化CPU时间数据，避免首次获取时的错误"""
        try:
            self._last_cpu_times = psutil.cpu_times_percent(interval=0.1, percpu=True)
        except (psutil.AccessDenied, psutil.ZombieProcess, Exception) as e:
            # 捕获可能的异常，但不中断程序
            print(f"初始化CPU监控时出错: {e}")
            self._last_cpu_times = None
    
    def get_cpu_usage(self) -> Dict:
        """
        获取当前CPU使用情况
        
        Returns:
            Dict: 包含时间戳、总体使用率和各核心使用率的字典
        """
        try:
            # 获取总体CPU使用率
            total_usage = psutil.cpu_percent(interval=0.1)
            
            # 获取各核心CPU使用率
            per_core_usage = psutil.cpu_percent(interval=0.1, percpu=True)
            
            # 获取当前时间戳
            timestamp = datetime.now().isoformat()
            
            return {
                "timestamp": timestamp,
                "total_usage": total_usage,
                "per_core_usage": per_core_usage,
                "core_count": len(per_core_usage),
                "success": True
            }
            
        except (psutil.AccessDenied, psutil.ZombieProcess) as e:
            return {
                "timestamp": datetime.now().isoformat(),
                "total_usage": 0.0,
                "per_core_usage": [],
                "core_count": 0,
                "error": f"权限错误: {str(e)}",
                "success": False
            }
        except Exception as e:
            return {
                "timestamp": datetime.now().isoformat(),
                "total_usage": 0.0,
                "per_core_usage": [],
                "core_count": 0,
                "error": f"获取CPU使用率失败: {str(e)}",
                "success": False
            }
    
    def get_cpu_info(self) -> Dict:
        """
        获取CPU基本信息
        
        Returns:
            Dict: 包含CPU核心数等基本信息
        """
        try:
            # 获取CPU物理核心数
            physical_cores = psutil.cpu_count(logical=False) or 0
            
            # 获取CPU逻辑核心数
            logical_cores = psutil.cpu_count(logical=True) or 0
            
            # 获取CPU频率信息
            cpu_freq = psutil.cpu_freq()
            if cpu_freq:
                cpu_freq_info = {
                    "current": cpu_freq.current,
                    "min": cpu_freq.min,
                    "max": cpu_freq.max
                }
            else:
                cpu_freq_info = None
            
            return {
                "physical_cores": physical_cores,
                "logical_cores": logical_cores,
                "cpu_freq": cpu_freq_info,
                "success": True
            }
            
        except Exception as e:
            return {
                "physical_cores": None,
                "logical_cores": None,
                "cpu_freq": {"current": None, "min": None, "max": None},
                "error": f"获取CPU信息失败: {str(e)}",
                "success": False
            }
    
    def get_cpu_times(self) -> Dict:
        """
        获取CPU时间分配信息
        
        Returns:
            Dict: 包含用户时间、系统时间、空闲时间等信息
        """
        try:
            cpu_times = psutil.cpu_times_percent(interval=0.1, percpu=False)
            
            result = {
                "user": cpu_times.user,
                "system": cpu_times.system,
                "idle": cpu_times.idle,
                "success": True
            }
            
            # 不同平台可能有额外字段，尝试添加
            if hasattr(cpu_times, 'nice'):
                result['nice'] = cpu_times.nice
            if hasattr(cpu_times, 'iowait'):
                result['iowait'] = cpu_times.iowait
            if hasattr(cpu_times, 'irq'):
                result['irq'] = cpu_times.irq
            if hasattr(cpu_times, 'softirq'):
                result['softirq'] = cpu_times.softirq
            if hasattr(cpu_times, 'steal'):
                result['steal'] = cpu_times.steal
                
            return result
            
        except Exception as e:
            return {
                "user": 0.0,
                "system": 0.0,
                "idle": 100.0,
                "error": f"获取CPU时间信息失败: {str(e)}",
                "success": False
            }
    
    def get_cpu_metrics(self) -> Dict:
        """
        获取所有CPU相关指标的综合信息
        
        Returns:
            Dict: 包含所有CPU指标的综合信息
        """
        try:
            # 获取所有CPU相关信息
            usage_data = self.get_cpu_usage()
            info_data = self.get_cpu_info()
            times_data = self.get_cpu_times()
            
            # 合并所有数据
            combined_data = {
                "timestamp": usage_data.get("timestamp"),
                "cpu_usage": usage_data,
                "cpu_info": info_data,
                "cpu_times": times_data,
                "success": usage_data.get("success", False) and 
                          info_data.get("success", False) and 
                          times_data.get("success", False)
            }
            
            return combined_data
        except Exception as e:
            # 出错时返回最小数据
            return {
                "timestamp": datetime.now().isoformat(),
                "cpu_usage": {"timestamp": datetime.now().isoformat(), "total_usage": 0.0, "per_core_usage": [], "core_count": 0, "success": False},
                "cpu_info": {"physical_cores": None, "logical_cores": None, "cpu_freq": {"current": None, "min": None, "max": None}, "success": False},
                "cpu_times": {"user": 0.0, "system": 0.0, "idle": 100.0, "success": False},
                "error": f"获取CPU综合指标时出错: {str(e)}",
                "success": False
            }
    
    def get_process_cpu_usage(self, pid: int) -> Dict:
        """
        获取特定进程的CPU使用率
        
        Args:
            pid: 进程ID
            
        Returns:
            Dict: 包含进程CPU使用率的字典
        """
        try:
            # 检查进程是否存在
            if not psutil.pid_exists(pid):
                return {
                    "timestamp": datetime.now().isoformat(),
                    "process_usage": 0.0,
                    "pid": pid,
                    "error": f"进程 {pid} 不存在",
                    "success": False
                }
            
            # 获取进程对象
            process = psutil.Process(pid)
            
            # 获取进程名称
            process_name = process.name()
            
            # 获取进程CPU使用率（非阻塞方式，需要两次调用间隔至少0.1秒）
            # 第一次调用通常返回0.0，所以我们需要使用历史记录来计算
            current_time = datetime.now()
            
            # 获取进程CPU时间
            with process.oneshot():
                cpu_percent = process.cpu_percent(interval=0.1)
            
            # 确保返回的使用率在合理范围内（0-100%）
            # psutil可能返回超过100%的值，特别是在多核心系统上
            # 我们需要将其除以逻辑核心数来获得正确的进程CPU使用率
            logical_cores = psutil.cpu_count(logical=True) or 1
            # 计算归一化使用率，确保在0-100%范围内
            normalized_usage = cpu_percent / logical_cores
            normalized_usage = max(0.0, min(normalized_usage, 100.0))
            
            # 更新历史记录
            if pid not in self._process_cpu_history:
                self._process_cpu_history[pid] = deque(maxlen=60)  # 保留60个历史点
            self._process_cpu_history[pid].append(normalized_usage)
            
            return {
                "timestamp": current_time.isoformat(),
                "process_usage": normalized_usage,
                "pid": pid,
                "process_name": process_name,
                "history": list(self._process_cpu_history[pid]),
                "success": True
            }
            
        except psutil.NoSuchProcess:
            return {
                "timestamp": datetime.now().isoformat(),
                "process_usage": 0.0,
                "pid": pid,
                "error": f"进程 {pid} 不存在",
                "success": False
            }
        except psutil.AccessDenied:
            return {
                "timestamp": datetime.now().isoformat(),
                "process_usage": 0.0,
                "pid": pid,
                "error": f"无法访问进程 {pid}，权限不足",
                "success": False
            }
        except psutil.ZombieProcess:
            return {
                "timestamp": datetime.now().isoformat(),
                "process_usage": 0.0,
                "pid": pid,
                "error": f"进程 {pid} 是僵尸进程",
                "success": False
            }
        except Exception as e:
            return {
                "timestamp": datetime.now().isoformat(),
                "process_usage": 0.0,
                "pid": pid,
                "error": f"获取进程CPU使用率失败: {str(e)}",
                "success": False
            }
