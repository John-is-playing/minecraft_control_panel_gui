import sys
import os

# 添加当前目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from managers.config_manager import ConfigManager

def test_configure_server_properties():
    # 初始化ConfigManager
    config_manager = ConfigManager()
    
    # 测试服务器名称
    test_server_name = "test_server"
    
    # 测试属性
    test_properties = {
        "server-port": "25565",
        "motd": "Test Server",
        "max-players": "10"
    }
    
    print(f"测试配置服务器 {test_server_name} 的server.properties...")
    
    # 调用配置方法
    result = config_manager.configure_server_properties(test_server_name, test_properties)
    
    # 检查结果
    if result:
        print("✓ 配置成功！")
        # 验证文件是否存在
        properties_path = os.path.join(config_manager.base_path, test_server_name, "server.properties")
        if os.path.exists(properties_path):
            print(f"✓ 文件已创建: {properties_path}")
            # 读取文件内容进行验证
            with open(properties_path, 'r', encoding='utf-8') as f:
                content = f.read()
                print("文件内容预览:")
                print("-" * 50)
                print(content[:200] + "..." if len(content) > 200 else content)
                print("-" * 50)
        else:
            print("✗ 文件创建失败")
    else:
        print("✗ 配置失败！")

if __name__ == "__main__":
    test_configure_server_properties()
