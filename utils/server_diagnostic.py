import os
import platform
import subprocess
import logging
import glob
from PyQt6.QtWidgets import QDialog, QVBoxLayout, QTextEdit, QPushButton, QHBoxLayout
from PyQt6.QtGui import QFont

logger = logging.getLogger(__name__)

class ServerDiagnostic:
    @staticmethod
    def diagnose_server(server_name, base_path="./data/servers"):
        """诊断服务器问题"""
        server_path = os.path.join(base_path, server_name)
        diagnostics = []
        
        diagnostics.append(f"=== 服务器诊断: {server_name} ===")
        
        # 检查服务器目录
        if not os.path.exists(server_path):
            diagnostics.append("❌ 服务器目录不存在")
            return diagnostics
        else:
            diagnostics.append("✅ 服务器目录存在")
        
        # 详细检查JAR文件
        diagnostics.append("\n--- JAR文件检查 ---")
        jar_files = []
        
        # 检查server.jar
        server_jar = os.path.join(server_path, "server.jar")
        if os.path.exists(server_jar):
            jar_files.append(("server.jar", server_jar))
            diagnostics.append(f"✅ 找到 server.jar ({os.path.getsize(server_jar)} 字节)")
        else:
            diagnostics.append("❌ 未找到 server.jar")
        
        # 检查Vanilla-release JAR文件
        release_jars = glob.glob(os.path.join(server_path, "Vanilla-release-*.jar"))
        for jar in release_jars:
            jar_files.append((os.path.basename(jar), jar))
            diagnostics.append(f"✅ 找到 {os.path.basename(jar)} ({os.path.getsize(jar)} 字节)")
        
        # 检查Vanilla-snapshot JAR文件
        snapshot_jars = glob.glob(os.path.join(server_path, "Vanilla-snapshot-*.jar"))
        for jar in snapshot_jars:
            jar_files.append((os.path.basename(jar), jar))
            diagnostics.append(f"✅ 找到 {os.path.basename(jar)} ({os.path.getsize(jar)} 字节)")
        
        # 检查其他JAR文件
        other_jars = glob.glob(os.path.join(server_path, "*.jar"))
        other_jars = [jar for jar in other_jars if "Vanilla-" not in jar and "server.jar" not in jar]
        for jar in other_jars:
            jar_files.append((os.path.basename(jar), jar))
            diagnostics.append(f"✅ 找到 {os.path.basename(jar)} ({os.path.getsize(jar)} 字节)")
        
        if not jar_files:
            diagnostics.append("❌ 未找到任何JAR文件")
        else:
            diagnostics.append(f"📦 总共找到 {len(jar_files)} 个JAR文件")
        
        # 检查EULA
        diagnostics.append("\n--- EULA检查 ---")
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
        
        # 检查server.properties
        diagnostics.append("\n--- 配置文件检查 ---")
        properties_path = os.path.join(server_path, "server.properties")
        if os.path.exists(properties_path):
            diagnostics.append("✅ server.properties存在")
        else:
            diagnostics.append("⚠️ server.properties不存在（首次启动时会自动创建）")
        
        # 检查logs目录
        diagnostics.append("\n--- 日志目录检查 ---")
        logs_path = os.path.join(server_path, "logs")
        if os.path.exists(logs_path):
            diagnostics.append("✅ logs目录存在")
            
            # 检查最新日志
            latest_log = os.path.join(logs_path, "latest.log")
            if os.path.exists(latest_log):
                file_size = os.path.getsize(latest_log)
                diagnostics.append(f"✅ latest.log存在 ({file_size} 字节)")
                
                # 读取最后几行日志
                try:
                    with open(latest_log, 'r', encoding='utf-8', errors='ignore') as f:
                        lines = f.readlines()[-10:]  # 最后10行
                    if lines:
                        diagnostics.append("最近日志:")
                        for line in lines[-5:]:  # 显示最后5行
                            diagnostics.append(f"  {line.strip()}")
                except Exception as e:
                    diagnostics.append(f"❌ 无法读取日志: {e}")
            else:
                diagnostics.append("❌ latest.log不存在")
        else:
            diagnostics.append("❌ logs目录不存在")
        
        # 检查Java
        diagnostics.append("\n--- Java检查 ---")
        try:
            result = subprocess.run(["java", "-version"], capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                diagnostics.append("✅ Java可用")
                # 解析Java版本
                for line in result.stderr.split('\n'):
                    if 'version' in line.lower():
                        diagnostics.append(f"  Java版本: {line.strip()}")
            else:
                diagnostics.append("❌ Java不可用")
        except:
            diagnostics.append("❌ Java未安装或不在PATH中")
        
        diagnostics.append("\n=== 诊断完成 ===")
        return diagnostics

class DiagnosticDialog(QDialog):
    def __init__(self, server_name, base_path, parent=None):
        super().__init__(parent)
        self.server_name = server_name
        self.base_path = base_path
        self.init_ui()
        self.run_diagnostic()
    
    def init_ui(self):
        """初始化UI"""
        self.setWindowTitle(f"服务器诊断 - {self.server_name}")
        self.setModal(True)
        self.resize(600, 400)
        
        layout = QVBoxLayout(self)
        
        # 诊断结果
        self.diagnostic_output = QTextEdit()
        self.diagnostic_output.setReadOnly(True)
        self.diagnostic_output.setFont(QFont("Consolas", 9))
        layout.addWidget(self.diagnostic_output)
        
        # 按钮
        button_layout = QHBoxLayout()
        
        self.refresh_btn = QPushButton("重新诊断")
        self.refresh_btn.clicked.connect(self.run_diagnostic)
        button_layout.addWidget(self.refresh_btn)
        
        button_layout.addStretch()
        
        self.close_btn = QPushButton("关闭")
        self.close_btn.clicked.connect(self.accept)
        button_layout.addWidget(self.close_btn)
        
        layout.addLayout(button_layout)
    
    def run_diagnostic(self):
        """运行诊断"""
        self.diagnostic_output.clear()
        diagnostics = ServerDiagnostic.diagnose_server(self.server_name, self.base_path)
        
        for line in diagnostics:
            self.diagnostic_output.append(line)