from PyQt6.QtCore import QObject, QThread, pyqtSignal, pyqtSlot
import time
from collections import deque
from typing import Dict, List, Optional
from .cpu_monitor import CPUMonitor


class CPUMonitorThread(QThread):
    """CPU监控线程类，用于在后台收集CPU使用率数据"""
    
    # 定义信号
    cpu_data_updated = pyqtSignal(dict)
    process_cpu_data_updated = pyqtSignal(dict)
    error_occurred = pyqtSignal(str)
    
    def __init__(self, interval: float = 1.0, parent: Optional[QObject] = None):
        """
        初始化CPU监控线程
        
        Args:
            interval: 数据收集间隔（秒）
            parent: 父对象
        """
        super().__init__(parent)
        self._interval = interval
        self._running = False
        self._cpu_monitor = CPUMonitor()
        self._process_id = None
    
    def run(self) -> None:
        """运行监控线程，定期收集CPU数据"""
        self._running = True
        
        try:
            while self._running:
                try:
                    # 获取CPU使用数据
                    cpu_data = self._cpu_monitor.get_cpu_usage()
                    
                    if self._running:  # 再次检查，确保在获取数据后线程仍需运行
                        if cpu_data.get("success", False):
                            # 发送数据更新信号
                            self.cpu_data_updated.emit(cpu_data)
                        else:
                            # 发送错误信号
                            error_msg = cpu_data.get("error", "未知错误")
                            self.error_occurred.emit(f"CPU数据收集错误: {error_msg}")
                        
                        # 如果设置了进程ID，则获取进程CPU使用数据
                        if self._process_id is not None and self._running:
                            process_cpu_data = self._cpu_monitor.get_process_cpu_usage(self._process_id)
                            
                            if self._running:  # 再次检查
                                if process_cpu_data.get("success", False):
                                    # 发送进程CPU数据更新信号
                                    self.process_cpu_data_updated.emit(process_cpu_data)
                                else:
                                    # 发送错误信号
                                    error_msg = process_cpu_data.get("error", "未知错误")
                                    self.error_occurred.emit(f"进程CPU数据收集错误: {error_msg}")
                    
                except Exception as e:
                    if self._running:  # 只在运行时发送错误
                        self.error_occurred.emit(f"CPU监控线程异常: {str(e)}")
                
                # 等待指定的时间间隔，使用更短的sleep周期以便快速响应停止信号
                wait_steps = int(self._interval * 20)  # 分成更多小步
                for _ in range(wait_steps):
                    if not self._running:
                        break
                    time.sleep(0.05)  # 更短的睡眠间隔
        finally:
            # 确保线程退出前的清理工作
            self._running = False
    
    def stop(self, timeout: int = 3000) -> None:
        """停止监控线程
        
        Args:
            timeout: 等待线程终止的超时时间（毫秒）
        """
        # 立即设置停止标志
        self._running = False
        
        # 增加等待次数，尝试多次等待线程终止
        max_attempts = 3
        current_timeout = timeout
        
        for attempt in range(max_attempts):
            if self.wait(current_timeout):
                # 线程成功终止
                return
            
            # 减少后续尝试的超时时间
            current_timeout = max(current_timeout // 2, 500)  # 至少等待500毫秒
        
        # 如果多次尝试后仍未终止，在极端情况下使用terminate
        if self.isRunning():
            try:
                import logging
                logging.warning(f"CPU监控线程未能在多次尝试后终止，将使用terminate()强制终止")
                # 在PyQt6中，terminate()是不推荐的方法，但在这种情况下是必要的
                self.terminate()
                # 给terminate一些时间来执行
                self.wait(1000)
            except Exception as e:
                import logging
                logging.error(f"强制终止CPU监控线程时出错: {str(e)}")
    
    def set_interval(self, interval: float) -> None:
        """
        设置数据收集间隔
        
        Args:
            interval: 新的收集间隔（秒）
        """
        if interval > 0:
            self._interval = interval
    
    def set_process_id(self, process_id: Optional[int]) -> None:
        """
        设置要监控的进程ID
        
        Args:
            process_id: 进程ID，如果为None则停止监控特定进程
        """
        self._process_id = process_id


class CPUMonitorManager(QObject):
    """CPU监控管理器，负责管理监控线程和数据历史记录"""
    
    # 定义信号
    cpu_data_updated = pyqtSignal(dict)
    process_cpu_data_updated = pyqtSignal(dict)
    error_occurred = pyqtSignal(str)
    
    def __init__(self, history_size: int = 60, parent: Optional[QObject] = None):
        """
        初始化CPU监控管理器
        
        Args:
            history_size: 历史数据记录大小
            parent: 父对象
        """
        super().__init__(parent)
        
        # 初始化监控线程
        self._monitor_thread = CPUMonitorThread(interval=1.0, parent=self)
        self._monitor_thread.cpu_data_updated.connect(self._on_cpu_data_updated)
        self._monitor_thread.process_cpu_data_updated.connect(self._on_process_cpu_data_updated)
        self._monitor_thread.error_occurred.connect(self._on_error_occurred)
        
        # 初始化历史数据
        self._history_size = history_size
        self._total_usage_history = deque(maxlen=history_size)
        self._per_core_usage_history = deque(maxlen=history_size)
        self._process_usage_history = deque(maxlen=history_size)
        self._timestamps = deque(maxlen=history_size)
        
        # 是否正在监控
        self._is_monitoring = False
        
        # 当前CPU数据
        self._current_cpu_data = None
        self._current_process_cpu_data = None
    
    @pyqtSlot(dict)
    def _on_cpu_data_updated(self, cpu_data: Dict) -> None:
        """
        处理CPU数据更新
        
        Args:
            cpu_data: CPU使用数据
        """
        # 保存当前CPU数据
        self._current_cpu_data = cpu_data
        
        # 保存历史数据
        self._save_history_data(cpu_data)
        
        # 添加历史数据信息
        enhanced_data = cpu_data.copy()
        enhanced_data["total_usage_history"] = list(self._total_usage_history)
        enhanced_data["per_core_usage_history"] = list(self._per_core_usage_history)
        enhanced_data["timestamps"] = list(self._timestamps)
        
        # 发送增强的数据更新信号
        self.cpu_data_updated.emit(enhanced_data)
    
    @pyqtSlot(dict)
    def _on_process_cpu_data_updated(self, process_cpu_data: Dict) -> None:
        """
        处理进程CPU数据更新
        
        Args:
            process_cpu_data: 进程CPU使用数据
        """
        # 保存当前进程CPU数据
        self._current_process_cpu_data = process_cpu_data
        
        # 保存进程CPU历史数据 - 确保只有在数据成功获取时才添加
        if process_cpu_data.get("success", False):
            process_usage = process_cpu_data.get("process_usage", 0)
            self._process_usage_history.append(process_usage)
            
            # 同时保存对应的时间戳
            timestamp = process_cpu_data.get("timestamp", time.time())
            self._timestamps.append(timestamp)
        
        # 添加历史数据信息
        enhanced_data = process_cpu_data.copy()
        enhanced_data["process_usage_history"] = list(self._process_usage_history)
        enhanced_data["timestamps"] = list(self._timestamps)
        
        # 发送增强的进程CPU数据更新信号
        self.process_cpu_data_updated.emit(enhanced_data)
    
    @pyqtSlot(str)
    def _on_error_occurred(self, error_message: str) -> None:
        """
        处理错误
        
        Args:
            error_message: 错误信息
        """
        self.error_occurred.emit(error_message)
    
    def _save_history_data(self, cpu_data: Dict) -> None:
        """
        保存历史数据
        
        Args:
            cpu_data: CPU使用数据
        """
        timestamp = cpu_data.get("timestamp")
        total_usage = cpu_data.get("total_usage", 0)
        per_core_usage = cpu_data.get("per_core_usage", [])
        
        # 保存时间戳和总体使用率
        if timestamp is not None:
            self._timestamps.append(timestamp)
            self._total_usage_history.append(total_usage)
            
            # 保存各核心使用率
            self._per_core_usage_history.append(per_core_usage)
    
    def start_monitoring(self, interval: float = 1.0) -> bool:
        """
        开始CPU监控
        
        Args:
            interval: 数据收集间隔（秒）
        
        Returns:
            bool: 是否成功开始监控
        """
        try:
            if not self._is_monitoring:
                # 设置间隔
                self._monitor_thread.set_interval(interval)
                
                # 启动监控线程
                self._monitor_thread.start()
                self._is_monitoring = True
                
                return True
            return False
            
        except Exception as e:
            self.error_occurred.emit(f"启动CPU监控失败: {str(e)}")
            return False
    
    def stop_monitoring(self, timeout: int = 3000) -> bool:
        """
        停止CPU监控
        
        Args:
            timeout: 等待线程终止的超时时间（毫秒）
        
        Returns:
            bool: 是否成功停止监控
        """
        try:
            if self._is_monitoring:
                # 先将标志设置为False
                self._is_monitoring = False
                
                # 停止监控线程，传入超时时间
                self._monitor_thread.stop(timeout)
                
                return True
            return False
            
        except Exception as e:
            self.error_occurred.emit(f"停止CPU监控失败: {str(e)}")
            return False
    
    def is_monitoring(self) -> bool:
        """
        检查是否正在监控
        
        Returns:
            bool: 当前监控状态
        """
        return self._is_monitoring
    
    def set_history_size(self, size: int) -> None:
        """
        设置历史数据大小
        
        Args:
            size: 新的历史数据大小
        """
        if size > 0:
            self._history_size = size
            
            # 调整队列大小
            self._total_usage_history = deque(self._total_usage_history, maxlen=size)
            self._per_core_usage_history = deque(self._per_core_usage_history, maxlen=size)
            self._process_usage_history = deque(self._process_usage_history, maxlen=size)
            self._timestamps = deque(self._timestamps, maxlen=size)
    
    def set_process_id(self, process_id: Optional[int]) -> None:
        """
        设置要监控的进程ID
        
        Args:
            process_id: 进程ID，如果为None则停止监控特定进程
        """
        self._monitor_thread.set_process_id(process_id)
        
        # 如果停止监控进程，清除相关历史数据
        if process_id is None:
            self._process_usage_history.clear()
            self._current_process_cpu_data = None
            # 发送空数据信号，确保UI重置
            import datetime
            empty_data = {
                "timestamp": datetime.datetime.now().isoformat(),
                "process_usage": 0.0,
                "pid": None,
                "error": "未监控进程",
                "success": False
            }
            self.process_cpu_data_updated.emit(empty_data)
    
    def get_history_data(self) -> Dict:
        """
        获取历史数据
        
        Returns:
            Dict: 历史数据字典
        """
        return {
            "timestamps": list(self._timestamps),
            "total_usage_history": list(self._total_usage_history),
            "per_core_usage_history": list(self._per_core_usage_history),
            "process_usage_history": list(self._process_usage_history),
            "history_size": self._history_size
        }
    
    def clear_history(self) -> None:
        """
        清除历史数据
        """
        self._total_usage_history.clear()
        self._per_core_usage_history.clear()
        self._process_usage_history.clear()
        self._timestamps.clear()
    
    def get_current_cpu_data(self) -> Dict:
        """
        获取当前CPU数据
        
        Returns:
            Dict: 当前CPU使用数据，如果没有数据则返回None
        """
        return self._current_cpu_data
    
    def get_current_process_cpu_data(self) -> Dict:
        """
        获取当前进程CPU数据
        
        Returns:
            Dict: 当前进程CPU使用数据，如果没有数据则返回None
        """
        return self._current_process_cpu_data
    
    def get_process_usage_history(self):
        """
        获取特定进程CPU使用率历史数据
        
        Returns:
            List[float]: 进程CPU使用率历史数据列表
        """
        return list(self._process_usage_history)
    
    def __del__(self):
        """析构函数，确保线程正确停止"""
        try:
            # 使用较短的超时时间，避免析构过程阻塞太久
            self.stop_monitoring(timeout=2000)
        except:
            # 捕获所有异常，避免在析构过程中抛出异常
            pass
    
    def shutdown(self) -> None:
        """
        安全关闭方法，应在应用程序关闭前调用
        确保所有资源被正确释放
        """
        self.stop_monitoring()
        # 断开所有信号连接
        try:
            self._monitor_thread.cpu_data_updated.disconnect()
            self._monitor_thread.process_cpu_data_updated.disconnect()
            self._monitor_thread.error_occurred.disconnect()
        except:
            pass
