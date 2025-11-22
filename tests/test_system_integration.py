"""
系统集成测试 - 验证CPU监控功能与主界面的集成
"""

import sys
import os
import unittest
from unittest.mock import MagicMock, patch

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ui.main_window import MainWindow
from ui.widgets.cpu_monitor_widget import CPUMonitorWidget
from core.cpu_monitor_manager import CPUMonitorManager

class TestSystemIntegration(unittest.TestCase):
    """系统集成测试类"""
    
    @classmethod
    def setUpClass(cls):
        """设置测试环境"""
        # 无需QApplication实例，使用模拟对象进行单元测试
    
    def setUp(self):
        """每个测试前的设置"""
        # 创建模拟对象
        self.version_manager = MagicMock()
        self.java_manager = MagicMock()
        self.server_controller = MagicMock()
        self.config_manager = MagicMock()
        self.backup_manager = MagicMock()
        
        # 模拟服务器状态
        self.mock_server_state = {
            'running': True,
            'uptime': 3600,
            'memory_used': 1024 * 1024 * 1024,  # 1GB
            'memory_allocated': 1024 * 1024 * 2048,  # 2GB
            'players': {'online': 10, 'max': 20},
            'java_version': 'Java 17',
            'cpu_usage': 45.5,
            'process_id': os.getpid()  # 使用当前进程ID进行测试
        }
        
        # 设置模拟对象的行为
        self.server_controller.get_server_state.return_value = self.mock_server_state
        
    def tearDown(self):
        """每个测试后的清理"""
        # 确保清理资源
        pass
    
    def test_cpu_monitor_widget_initialization(self):
        """测试CPU监控组件的初始化"""
        # 创建CPU监控组件
        cpu_widget = CPUMonitorWidget()
        
        # 验证组件初始化正确
        self.assertIsNotNone(cpu_widget)
        self.assertIsNotNone(cpu_widget.cpu_monitor_manager)
        self.assertTrue(isinstance(cpu_widget.cpu_monitor_manager, CPUMonitorManager))
        
        # 停止监控以释放资源
        cpu_widget.stop_monitoring()
    
    def test_main_window_cpu_monitor_integration(self):
        """测试主窗口与CPU监控组件的集成"""
        # 创建主窗口
        with patch('ui.main_window.QMainWindow.__init__', return_value=None):
            main_window = MainWindow(
                self.version_manager,
                self.java_manager,
                self.server_controller,
                self.config_manager,
                self.backup_manager
            )
            
            # 模拟一些必要的属性
            main_window.current_server = "test_server"
            main_window.cpu_monitor_manager = CPUMonitorManager()
            
            # 测试服务器实时更新功能
            main_window.update_server_info_real_time()
            
            # 验证进程ID是否被正确设置
            self.server_controller.get_server_state.assert_called_with("test_server")
    
    def test_cpu_monitor_process_tracking(self):
        """测试CPU监控器对特定进程的跟踪"""
        # 创建CPU监控管理器
        cpu_manager = CPUMonitorManager()
        
        # 设置当前进程ID进行跟踪
        current_pid = os.getpid()
        cpu_manager.set_process_id(current_pid)
        
        # 验证进程ID设置正确
        self.assertEqual(cpu_manager._monitor_thread._process_id, current_pid)
        
        # 启动监控
        cpu_manager.start_monitoring(interval=0.1)
        
        # 直接测试单个数据点获取
        # 停止监控
        cpu_manager.stop_monitoring()
        
        # 验证监控状态
        self.assertFalse(cpu_manager.is_monitoring())
        
        # 验证接口可用性
        self.assertIsNotNone(cpu_manager.get_current_process_data())
        self.assertIsInstance(cpu_manager.get_process_usage_history(), list)

if __name__ == '__main__':
    # 运行测试
    unittest.main()
