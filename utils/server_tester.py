import os
import subprocess
import logging
import tempfile
import shutil
from datetime import datetime

logger = logging.getLogger(__name__)

class ServerTester:
    @staticmethod
    def test_server_jar(server_path, java_path="java"):
        """测试服务器JAR文件是否能正常运行"""
        jar_path = os.path.join(server_path, "server.jar")
        if not os.path.exists(jar_path):
            return False, "server.jar不存在"
        
        # 检查文件大小
        file_size = os.path.getsize(jar_path)
        if file_size < 1000:
            return False, f"JAR文件太小 ({file_size} 字节)，可能下载不完整"
        
        # 测试JAR文件是否有效
        try:
            result = subprocess.run(
                [java_path, "-jar", jar_path, "--version"],
                capture_output=True,
                text=True,
                timeout=10,
                cwd=server_path
            )
            
            if result.returncode == 0:
                return True, f"JAR文件有效: {result.stdout.strip()}"
            else:
                return False, f"JAR文件测试失败: {result.stderr.strip()}"
                
        except subprocess.TimeoutExpired:
            return False, "JAR文件测试超时"
        except Exception as e:
            return False, f"测试JAR文件时发生错误: {str(e)}"
    
    @staticmethod
    def diagnose_startup_issue(server_name, base_path="./data/servers"):
        """诊断服务器启动问题"""
        server_path = os.path.join(base_path, server_name)
        diagnostics = []
        
        diagnostics.append(f"=== 服务器启动问题诊断: {server_name} ===")
        diagnostics.append(f"诊断时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # 检查服务器目录
        if not os.path.exists(server_path):
            diagnostics.append("❌ 服务器目录不存在")
            return diagnostics
        
        # 检查JAR文件
        jar_path = os.path.join(server_path, "server.jar")
        if os.path.exists(jar_path):
            file_size = os.path.getsize(jar_path)
            diagnostics.append(f"✅ server.jar存在 ({file_size} 字节)")
            
            # 测试JAR文件
            success, message = ServerTester.test_server_jar(server_path)
            if success:
                diagnostics.append(f"✅ JAR文件测试通过: {message}")
            else:
                diagnostics.append(f"❌ JAR文件测试失败: {message}")
        else:
            diagnostics.append("❌ server.jar不存在")
        
        # 检查EULA
        eula_path = os.path.join(server_path, "eula.txt")
        if os.path.exists(eula_path):
            try:
                with open(eula_path, 'r') as f:
                    content = f.read()
                if 'eula=true' in content.lower():
                    diagnostics.append("✅ EULA已接受")
                else:
                    diagnostics.append("❌ EULA未接受")
            except Exception as e:
                diagnostics.append(f"❌ 无法读取EULA文件: {e}")
        else:
            diagnostics.append("❌ EULA文件不存在")
        
        # 检查Java版本兼容性
        try:
            # 获取Java版本
            java_version_result = subprocess.run(
                ["java", "-version"],
                capture_output=True,
                text=True,
                timeout=5
            )
            
            if java_version_result.returncode == 0:
                java_version = java_version_result.stderr.split('\n')[0]
                diagnostics.append(f"✅ Java可用: {java_version}")
                
                # 检查是否为支持的Java版本
                if "version \"21" in java_version_result.stderr:
                    diagnostics.append("✅ 使用Java 21 (推荐用于Minecraft 1.17+)")
                elif "version \"17" in java_version_result.stderr:
                    diagnostics.append("⚠️ 使用Java 17 (适用于Minecraft 1.18+)")
                elif "version \"16" in java_version_result.stderr:
                    diagnostics.append("⚠️ 使用Java 16 (适用于Minecraft 1.17)")
                elif "version \"11" in java_version_result.stderr:
                    diagnostics.append("⚠️ 使用Java 11 (适用于Minecraft 1.16.5及以下)")
                elif "version \"8" in java_version_result.stderr:
                    diagnostics.append("❌ 使用Java 8 (不适用于Minecraft 1.17+)")
                else:
                    diagnostics.append("⚠️ 使用未知Java版本")
            else:
                diagnostics.append("❌ Java不可用")
        except Exception as e:
            diagnostics.append(f"❌ 检查Java时发生错误: {e}")
        
        # 检查内存设置
        diagnostics.append("\n--- 内存设置建议 ---")
        diagnostics.append("Minecraft服务器推荐内存设置:")
        diagnostics.append("- 小型服务器 (1-5人): -Xms1G -Xmx2G")
        diagnostics.append("- 中型服务器 (5-20人): -Xms2G -Xmx4G")
        diagnostics.append("- 大型服务器 (20+人): -Xms4G -Xmx8G 或更高")
        
        # 检查可能的快照版本问题
        diagnostics.append("\n--- 快照版本注意事项 ---")
        diagnostics.append("快照版本可能存在的问题:")
        diagnostics.append("- 不稳定，可能崩溃")
        diagnostics.append("- 需要特定Java版本")
        diagnostics.append("- 可能存在兼容性问题")
        diagnostics.append("- 建议使用最新正式版以获得最佳稳定性")
        
        diagnostics.append("\n=== 诊断完成 ===")
        return diagnostics
    
    @staticmethod
    def create_test_environment():
        """创建测试环境"""
        temp_dir = tempfile.mkdtemp(prefix="mc_test_")
        logger.info(f"创建测试环境: {temp_dir}")
        return temp_dir
    
    @staticmethod
    def cleanup_test_environment(temp_dir):
        """清理测试环境"""
        if os.path.exists(temp_dir):
            shutil.rmtree(temp_dir)
            logger.info(f"清理测试环境: {temp_dir}")