#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试UI响应性脚本 - 验证服务器启动的非阻塞实现

此脚本模拟GUI应用程序调用服务器控制器的启动方法，
并验证调用过程是否是非阻塞的。
"""

import os
import sys
import time
import threading
import random

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

class MockQtSignal:
    """模拟Qt的信号类，用于测试"""
    def emit(self, *args, **kwargs):
        print(f"信号发出: {args}, {kwargs}")

class MockSettingsManager:
    """模拟设置管理器，用于测试"""
    def get_server_settings(self, server_name):
        return {
            "java_path": "java",
            "ip": "localhost",
            "port": 25565,
            "java_args": "-Xmx2G -Xms1G"
        }

class MockProcess:
    """模拟服务器进程，用于测试"""
    def __init__(self):
        self.returncode = None
    
    def communicate(self):
        return ("模拟输出", "")
    
    def poll(self):
        return None
    
    def terminate(self):
        self.returncode = 0

class TestUIResponsiveness:
    """测试UI响应性的类"""
    
    def __init__(self):
        self.test_start_time = 0
        self.test_duration = 10  # 测试持续时间（秒）
        self.ui_responsive = True
        self.last_ui_update = 0
        self.update_interval = 0.1  # UI更新间隔（秒）
        
    def start_ui_updates(self):
        """模拟UI更新循环"""
        self.test_start_time = time.time()
        self.last_ui_update = time.time()
        
        print("开始模拟UI更新循环...")
        
        while time.time() - self.test_start_time < self.test_duration:
            # 模拟UI更新
            current_time = time.time()
            
            # 检查是否应该更新UI
            if current_time - self.last_ui_update >= self.update_interval:
                # 模拟UI更新操作
                ui_update_time = time.time()
                
                # 生成一些随机的UI更新操作
                update_type = random.choice(["按钮状态更新", "进度条更新", "文本更新", "状态检查"])
                print(f"[{time.strftime('%H:%M:%S')}] 执行UI更新: {update_type}")
                
                # 模拟UI更新耗时
                ui_process_time = time.time() - ui_update_time
                
                # 如果UI更新耗时过长，标记为非响应
                if ui_process_time > self.update_interval * 2:
                    print(f"警告: UI更新耗时过长! {ui_process_time:.4f}秒 > {self.update_interval * 2:.4f}秒")
                    self.ui_responsive = False
                
                self.last_ui_update = current_time
            
            # 小延迟，避免CPU占用过高
            time.sleep(0.01)
        
        print(f"UI更新循环完成。UI响应性: {'✓ 正常' if self.ui_responsive else '✗ 异常'}")
        return self.ui_responsive
    
    def test_server_controller(self):
        """测试服务器控制器的非阻塞性"""
        print("\n=== 开始测试服务器控制器非阻塞性 ===")
        
        # 导入服务器控制器
        from core.server_controller import ServerController
        
        # 创建模拟对象
        mock_settings_manager = MockSettingsManager()
        
        # 创建服务器控制器实例
        controller = ServerController(
            base_path="./data/servers"
        )
        
        # 替换内部的settings_manager为我们的模拟对象
        controller.settings_manager = mock_settings_manager
        
        # 替换信号为模拟信号
        controller.server_output = MockQtSignal()
        controller.server_state_changed = MockQtSignal()
        
        # 模拟服务器名称
        test_server_name = "test_server"
        
        print(f"模拟启动服务器: {test_server_name}")
        
        # 在实际代码中，这行调用会启动一个线程执行实际的服务器启动逻辑
        # 这里我们将其替换为模拟的线程启动，以避免实际启动服务器
        original_start_server_in_thread = controller._start_server_in_thread
        
        def mock_start_server_in_thread(server_name, java_path="java", xmx="2G", xms="1G", extra_args=""):
            print(f"模拟在后台线程中启动服务器: {server_name}")
            # 模拟一些耗时操作，但不会阻塞主线程
            for i in range(5):
                controller.server_output.emit(server_name, f"模拟服务器启动过程... {i+1}/5")
                time.sleep(1)  # 模拟启动过程中的延迟
            controller.server_output.emit(server_name, "模拟服务器启动完成")
        
        # 替换原方法
        controller._start_server_in_thread = mock_start_server_in_thread
        
        # 启动UI更新线程
        ui_thread = threading.Thread(target=self.start_ui_updates)
        ui_thread.start()
        
        # 在主线程中调用启动服务器方法
        print("调用start_server方法...")
        start_time = time.time()
        result = controller.start_server(test_server_name)
        end_time = time.time()
        
        # 检查调用是否立即返回（非阻塞）
        call_duration = end_time - start_time
        print(f"start_server方法调用耗时: {call_duration:.4f}秒")
        
        if call_duration > 0.1:  # 如果调用时间超过100ms，可能存在阻塞
            print(f"警告: start_server方法调用可能存在阻塞！耗时 {call_duration:.4f}秒 > 0.1秒")
        else:
            print(f"✓ start_server方法调用正常，非阻塞")
        
        # 等待UI更新线程完成
        ui_thread.join()
        
        # 恢复原方法
        controller._start_server_in_thread = original_start_server_in_thread
        
        print("\n=== 测试完成 ===")
        return self.ui_responsive and call_duration <= 0.1

if __name__ == "__main__":
    print("===== Minecraft 服务器管理器 UI响应性测试 =====")
    
    tester = TestUIResponsiveness()
    success = tester.test_server_controller()
    
    if success:
        print("\n✅ 测试通过！UI响应性良好，服务器启动操作是非阻塞的。")
        sys.exit(0)
    else:
        print("\n❌ 测试失败！可能存在UI阻塞问题。")
        sys.exit(1)
