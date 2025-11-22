"""
简单CPU监控功能测试脚本
"""

import sys
import os
import time

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.cpu_monitor_manager import CPUMonitorManager

def test_cpu_monitor_basic_functions():
    """测试CPU监控管理器的基本功能"""
    print("开始CPU监控功能测试...")
    
    # 创建CPU监控管理器实例
    cpu_manager = CPUMonitorManager()
    print("✓ CPU监控管理器创建成功")
    
    # 测试设置进程ID
    current_pid = os.getpid()
    cpu_manager.set_process_id(current_pid)
    print(f"✓ 进程ID设置成功: {current_pid}")
    
    # 测试启动监控
    cpu_manager.start_monitoring(interval=0.5)
    print("✓ 监控启动成功")
    
    # 验证监控状态
    if cpu_manager.is_monitoring():
        print("✓ 监控状态验证成功")
    else:
        print("✗ 监控状态验证失败")
    
    # 等待几秒钟收集数据
    print("等待收集数据...")
    time.sleep(2)
    
    # 获取当前进程数据
    process_data = cpu_manager.get_current_process_cpu_data()
    if process_data:
        print(f"✓ 获取进程数据成功: {process_data}")
    else:
        print("✗ 获取进程数据失败")
    
    # 获取历史数据
    history_data = cpu_manager.get_process_usage_history()
    print(f"✓ 历史数据点数量: {len(history_data)}")
    print(f"  历史数据内容: {history_data}")
    
    # 测试停止监控
    cpu_manager.stop_monitoring()
    print("✓ 监控停止成功")
    
    # 验证停止状态
    if not cpu_manager.is_monitoring():
        print("✓ 停止状态验证成功")
    else:
        print("✗ 停止状态验证失败")
    
    print("\n测试完成!")

if __name__ == "__main__":
    test_cpu_monitor_basic_functions()
