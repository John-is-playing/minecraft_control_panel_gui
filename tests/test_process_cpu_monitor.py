import os
import sys
import time
import subprocess
import logging

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 导入PyQt6模块，确保信号槽机制工作
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QTimer

from core.cpu_monitor import CPUMonitor
from core.cpu_monitor_manager import CPUMonitorManager

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_process_cpu_monitor():
    """
    测试获取特定进程CPU使用率的功能
    """
    print("===== 测试进程CPU监控功能 =====")
    
    # 创建一个占用CPU的测试进程
    print("创建测试进程...")
    # 使用多行Python代码
    code = """
import time
import sys
try:
    i = 0
    while True:
        i += 1
        if i % 1000000 == 0:
            i = 0
            # 避免CPU使用率过高
            time.sleep(0.001)
except KeyboardInterrupt:
    sys.exit(0)
"""
    cmd = ["python", "-c", code]
    process = subprocess.Popen(cmd)
    process_id = process.pid
    print(f"测试进程ID: {process_id}")
    
    # 创建QApplication实例，确保信号槽机制工作
    app = QApplication(sys.argv)
    
    try:
        # 测试CPUMonitor直接获取进程CPU使用率
        print("\n测试CPUMonitor直接获取进程CPU使用率:")
        monitor = CPUMonitor()
        
        # 第一次调用通常返回0.0，需要等待一下
        time.sleep(0.2)
        
        # 进行多次测试
        for i in range(1, 4):
            try:
                # 直接获取进程CPU使用率
                result = monitor.get_process_cpu_usage(process_id)
                if result.get('success', False):
                    print(f"  进程CPU使用率 {i}: {result['process_usage']:.2f}%")
                else:
                    print(f"  进程CPU使用率 {i}: 无法获取 ({result.get('error', '未知错误')})")
            except Exception as e:
                print(f"  进程CPU使用率 {i}: 错误 - {str(e)}")
            time.sleep(1.0)
        
        # 测试CPUMonitorManager监控特定进程
        print("\n测试CPUMonitorManager监控特定进程:")
        manager = CPUMonitorManager(history_size=60)
        
        # 创建回调函数来打印实时数据和调试信息
        def on_process_cpu_data_updated(data):
            print(f"  信号触发! 数据: {data}")
            if data.get('success', False):
                print(f"  实时进程CPU使用率: {data.get('process_usage', 0):.2f}%")
            else:
                print(f"  数据获取失败: {data.get('error', '未知错误')}")
        
        # 创建错误处理回调
        def on_error_occurred(error_msg):
            print(f"  错误发生: {error_msg}")
        
        # 连接信号
        print("  连接信号...")
        manager.process_cpu_data_updated.connect(on_process_cpu_data_updated)
        manager.error_occurred.connect(on_error_occurred)
        
        # 先开始监控
        print(f"  启动监控，间隔0.5秒...")
        manager.start_monitoring(interval=0.5)
        
        # 然后设置要监控的进程ID
        print(f"  设置监控进程ID: {process_id}")
        manager.set_process_id(process_id)
        
        # 使用QTimer来控制测试流程，确保事件循环运行
        def run_test_steps():
            # 运行测试步骤并在完成后退出应用
            print("  等待收集数据...")
            
            # 模拟等待4秒收集数据
            for i in range(4):
                print(f"  等待第{i+1}秒...")
                time.sleep(1)
                app.processEvents()  # 处理事件队列
            
            # 获取历史数据
            print("  获取历史数据...")
            history = manager.get_process_usage_history()
            print(f"  收集到的历史数据点: {len(history)}")
            print(f"  历史数据内容: {history}")
            
            # 显示一些历史数据点
            if len(history) > 0:
                print(f"  最新数据点: {history[-1]:.2f}%")
                if len(history) > 1:
                    print(f"  数据范围: {min(history):.2f}% - {max(history):.2f}%")
            
            # 直接检查_current_process_cpu_data
            print(f"  当前进程CPU数据: {manager.get_current_process_cpu_data()}")
            
            # 停止监控
            manager.stop_monitoring()
            # 确保信号断开连接
            manager.process_cpu_data_updated.disconnect(on_process_cpu_data_updated)
            print("测试完成!")
            
            # 停止应用
            QTimer.singleShot(0, app.quit)
        
        # 立即运行测试步骤
        run_test_steps()
        
        # 运行事件循环
        sys.exit(app.exec())
        
    except Exception as e:
        print(f"测试过程中出错: {str(e)}")
    finally:
        # 清理测试进程
        print("\n清理测试进程...")
        try:
            # 确保manager停止
            if 'manager' in locals():
                manager.stop_monitoring()
            # 终止测试进程
            process.terminate()
            process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            process.kill()
        except Exception as e:
            print(f"清理过程中出错: {e}")
        print("测试进程已终止")

if __name__ == "__main__":
    test_process_cpu_monitor()