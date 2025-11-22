import os
import logging
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
                             QPushButton, QTextEdit, QCheckBox, QGroupBox,
                             QProgressBar, QMessageBox, QWizard, QWizardPage)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QFont

logger = logging.getLogger(__name__)

class TroubleshootingWizard(QWizard):
    def __init__(self, server_name, server_controller, version_manager, parent=None):
        super().__init__(parent)
        self.server_name = server_name
        self.server_controller = server_controller
        self.version_manager = version_manager
        self.server_path = os.path.join(self.server_controller.base_path, server_name)
        
        self.setWindowTitle(f"服务器问题解决向导 - {server_name}")
        self.setModal(True)
        self.resize(600, 400)
        
        self.addPage(WelcomePage())
        self.addPage(EulaCheckPage())
        self.addPage(JavaCheckPage())
        self.addPage(JarCheckPage())
        self.addPage(ConclusionPage())
    
    def get_server_name(self):
        return self.server_name
    
    def get_server_path(self):
        return self.server_path

class WelcomePage(QWizardPage):
    def __init__(self):
        super().__init__()
        self.setTitle("欢迎使用服务器问题解决向导")
        self.setSubTitle("这个向导将帮助您诊断和解决服务器启动问题")
        
        layout = QVBoxLayout()
        
        label = QLabel(
            "这个向导将逐步检查以下常见问题:\n\n"
            "1. EULA接受状态\n"
            "2. Java版本兼容性\n"
            "3. 服务器JAR文件完整性\n"
            "4. 其他可能的问题\n\n"
            "点击\"下一步\"开始诊断。"
        )
        label.setWordWrap(True)
        layout.addWidget(label)
        
        self.setLayout(layout)

class EulaCheckPage(QWizardPage):
    def __init__(self):
        super().__init__()
        self.setTitle("检查EULA")
        self.setSubTitle("确保已接受Minecraft EULA")
        
        layout = QVBoxLayout()
        
        self.status_label = QLabel("正在检查EULA...")
        layout.addWidget(self.status_label)
        
        self.eula_check = QCheckBox("我已阅读并接受Minecraft EULA")
        self.eula_check.toggled.connect(self.completeChanged)
        layout.addWidget(self.eula_check)
        
        self.fix_button = QPushButton("自动修复EULA")
        self.fix_button.clicked.connect(self.fix_eula)
        layout.addWidget(self.fix_button)
        
        self.setLayout(layout)
    
    def initializePage(self):
        server_path = self.wizard().get_server_path()
        eula_path = os.path.join(server_path, "eula.txt")
        
        if os.path.exists(eula_path):
            try:
                with open(eula_path, 'r') as f:
                    content = f.read()
                if 'eula=true' in content.lower():
                    self.status_label.setText("✅ EULA已接受")
                    self.eula_check.setChecked(True)
                else:
                    self.status_label.setText("❌ EULA未接受")
                    self.eula_check.setChecked(False)
            except Exception as e:
                self.status_label.setText(f"❌ 无法读取EULA文件: {e}")
        else:
            self.status_label.setText("❌ EULA文件不存在")
            self.eula_check.setChecked(False)
    
    def fix_eula(self):
        from managers.config_manager import ConfigManager
        config_manager = ConfigManager()
        server_name = self.wizard().get_server_name()
        
        if config_manager.configure_eula(server_name, True):
            self.status_label.setText("✅ EULA已自动修复")
            self.eula_check.setChecked(True)
            QMessageBox.information(self, "成功", "EULA已自动接受")
        else:
            QMessageBox.critical(self, "错误", "修复EULA失败")
    
    def isComplete(self):
        return self.eula_check.isChecked()

class JavaCheckPage(QWizardPage):
    def __init__(self):
        super().__init__()
        self.setTitle("检查Java")
        self.setSubTitle("确保Java版本兼容")
        
        layout = QVBoxLayout()
        
        self.status_label = QLabel("正在检查Java...")
        layout.addWidget(self.status_label)
        
        self.java_info = QTextEdit()
        self.java_info.setReadOnly(True)
        self.java_info.setMaximumHeight(150)
        layout.addWidget(self.java_info)
        
        self.setLayout(layout)
    
    def initializePage(self):
        import subprocess
        try:
            # 获取Java版本
            result = subprocess.run(
                ["java", "-version"],
                capture_output=True,
                text=True,
                timeout=5
            )
            
            if result.returncode == 0:
                java_version = result.stderr.split('\n')[0]
                self.status_label.setText("✅ Java可用")
                
                info_text = f"Java信息:\n{result.stderr}"
                
                # 检查Java版本兼容性
                if "version \"21" in result.stderr:
                    info_text += "\n\n✅ 使用Java 21 (推荐用于Minecraft 1.17+)"
                elif "version \"17" in result.stderr:
                    info_text += "\n\n✅ 使用Java 17 (适用于Minecraft 1.18+)"
                elif "version \"16" in result.stderr:
                    info_text += "\n\n⚠️ 使用Java 16 (适用于Minecraft 1.17)"
                elif "version \"11" in result.stderr:
                    info_text += "\n\n⚠️ 使用Java 11 (适用于Minecraft 1.16.5及以下)"
                elif "version \"8" in result.stderr:
                    info_text += "\n\n❌ 使用Java 8 (不适用于Minecraft 1.17+)"
                else:
                    info_text += "\n\n⚠️ 使用未知Java版本"
                
                self.java_info.setText(info_text)
            else:
                self.status_label.setText("❌ Java不可用")
                self.java_info.setText("无法获取Java版本信息")
        except Exception as e:
            self.status_label.setText("❌ 检查Java时发生错误")
            self.java_info.setText(f"错误: {str(e)}")
    
    def isComplete(self):
        return True

class JarCheckPage(QWizardPage):
    def __init__(self):
        super().__init__()
        self.setTitle("检查服务器文件")
        self.setSubTitle("确保服务器JAR文件完整有效")
        
        layout = QVBoxLayout()
        
        self.status_label = QLabel("正在检查服务器文件...")
        layout.addWidget(self.status_label)
        
        self.file_info = QTextEdit()
        self.file_info.setReadOnly(True)
        self.file_info.setMaximumHeight(200)
        layout.addWidget(self.file_info)
        
        self.reinstall_button = QPushButton("重新安装服务器")
        self.reinstall_button.clicked.connect(self.reinstall_server)
        layout.addWidget(self.reinstall_button)
        
        self.setLayout(layout)
    
    def initializePage(self):
        server_path = self.wizard().get_server_path()
        
        if not os.path.exists(server_path):
            self.status_label.setText("❌ 服务器目录不存在")
            self.file_info.setText("服务器目录不存在，请重新安装服务器。")
            return
        
        # 检查文件
        info_text = "服务器目录内容:\n"
        
        try:
            files = os.listdir(server_path)
            for file in files:
                file_path = os.path.join(server_path, file)
                if os.path.isfile(file_path):
                    size = os.path.getsize(file_path)
                    info_text += f"- {file} ({size} 字节)\n"
                else:
                    info_text += f"- {file}/ (目录)\n"
        except Exception as e:
            info_text += f"无法列出目录内容: {e}\n"
        
        # 检查JAR文件
        jar_path = os.path.join(server_path, "server.jar")
        if os.path.exists(jar_path):
            size = os.path.getsize(jar_path)
            if size > 1000000:  # 大于1MB
                self.status_label.setText("✅ 服务器JAR文件存在且大小正常")
                info_text += f"\n✅ server.jar 大小正常 ({size} 字节)"
            else:
                self.status_label.setText("⚠️ 服务器JAR文件可能不完整")
                info_text += f"\n⚠️ server.jar 文件较小 ({size} 字节)，可能下载不完整"
        else:
            self.status_label.setText("❌ 服务器JAR文件不存在")
            info_text += "\n❌ server.jar 不存在"
        
        self.file_info.setText(info_text)
    
    def reinstall_server(self):
        reply = QMessageBox.question(
            self,
            "确认重新安装",
            "确定要重新安装服务器吗？这将删除所有现有文件并重新下载。",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            server_name = self.wizard().get_server_name()
            
            # 这里可以添加重新安装逻辑
            # 由于重新安装需要知道版本信息，这里只是示意
            QMessageBox.information(
                self,
                "重新安装",
                "请使用\"安装新服务器\"功能重新安装服务器。"
            )
    
    def isComplete(self):
        return True

class ConclusionPage(QWizardPage):
    def __init__(self):
        super().__init__()
        self.setTitle("诊断完成")
        self.setSubTitle("查看诊断结果和建议")
        
        layout = QVBoxLayout()
        
        self.conclusion_text = QTextEdit()
        self.conclusion_text.setReadOnly(True)
        layout.addWidget(self.conclusion_text)
        
        self.setLayout(layout)
    
    def initializePage(self):
        conclusion = "诊断完成！\n\n"
        conclusion += "根据检查结果，建议:\n\n"
        
        conclusion += "1. 确保已接受EULA\n"
        conclusion += "2. 使用兼容的Java版本 (推荐Java 17或21)\n"
        conclusion += "3. 确保服务器文件完整\n"
        conclusion += "4. 检查服务器日志获取详细错误信息\n\n"
        
        conclusion += "如果问题仍然存在，请尝试:\n"
        conclusion += "- 重新安装服务器\n"
        conclusion += "- 使用正式版而不是快照版\n"
        conclusion += "- 检查系统内存是否充足\n"
        conclusion += "- 查看服务器控制台输出\n"
        
        self.conclusion_text.setText(conclusion)