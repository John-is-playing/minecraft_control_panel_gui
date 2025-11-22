import os
import platform
import logging
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
                             QLineEdit, QPushButton, QFormLayout, QGroupBox,
                             QFileDialog, QMessageBox, QTextEdit, QProgressBar)
from PyQt6.QtCore import QThread, pyqtSignal

logger = logging.getLogger(__name__)

class JavaValidationThread(QThread):
    """Java验证线程"""
    validation_finished = pyqtSignal(bool, str, str)  # success, version, message
    validation_progress = pyqtSignal(str)
    
    def __init__(self, java_path):
        super().__init__()
        self.java_path = java_path
    
    def run(self):
        """运行验证"""
        try:
            self.validation_progress.emit("正在验证Java路径...")
            
            # 检查文件是否存在
            if not os.path.exists(self.java_path):
                self.validation_finished.emit(False, "", f"Java路径不存在: {self.java_path}")
                return
            
            # 检查是否是Java可执行文件
            if platform.system() == "Windows":
                if not self.java_path.lower().endswith("java.exe"):
                    self.validation_progress.emit("警告: 选择的文件可能不是Java可执行文件")
            else:
                if not self.java_path.endswith("java"):
                    self.validation_progress.emit("警告: 选择的文件可能不是Java可执行文件")
            
            # 验证Java版本
            import subprocess
            self.validation_progress.emit("正在检查Java版本...")
            result = subprocess.run([self.java_path, "-version"], 
                                  capture_output=True, text=True, timeout=10)
            
            if result.returncode != 0:
                self.validation_finished.emit(False, "", f"Java验证失败: {result.stderr}")
                return
            
            # 解析版本信息
            version = self._parse_java_version(result.stderr)
            self.validation_finished.emit(True, version, f"Java验证成功: {version}")
            
        except subprocess.TimeoutExpired:
            self.validation_finished.emit(False, "", "Java验证超时")
        except Exception as e:
            self.validation_finished.emit(False, "", f"Java验证错误: {str(e)}")
    
    def _parse_java_version(self, version_output):
        """解析Java版本"""
        lines = version_output.split('\n')
        for line in lines:
            if 'version' in line.lower():
                import re
                match = re.search(r'["\'](\d+\.\d+\.\d+[_\.]\d+)["\']', line)
                if match:
                    return match.group(1)
                match = re.search(r'["\'](\d+\.\d+\.\d+)["\']', line)
                if match:
                    return match.group(1)
        return "未知版本"

class AddJavaDialog(QDialog):
    def __init__(self, java_manager, parent=None):
        super().__init__(parent)
        self.java_manager = java_manager
        self.validation_thread = None
        self.init_ui()
    
    def init_ui(self):
        """初始化UI"""
        self.setWindowTitle("手动添加 Java")
        self.setModal(True)
        self.resize(500, 400)
        
        layout = QVBoxLayout(self)
        
        # Java路径选择组
        path_group = QGroupBox("Java 路径")
        path_layout = QFormLayout(path_group)
        
        # Java路径输入
        path_input_layout = QHBoxLayout()
        self.java_path_input = QLineEdit()
        self.java_path_input.setPlaceholderText("选择Java可执行文件路径...")
        path_input_layout.addWidget(self.java_path_input)
        
        self.browse_btn = QPushButton("浏览...")
        self.browse_btn.clicked.connect(self.browse_java_path)
        path_input_layout.addWidget(self.browse_btn)
        
        path_layout.addRow("Java路径:", path_input_layout)
        
        # Java名称
        self.java_name_input = QLineEdit()
        self.java_name_input.setPlaceholderText("为此Java版本起个名字...")
        path_layout.addRow("Java名称:", self.java_name_input)
        
        layout.addWidget(path_group)
        
        # 验证信息组
        info_group = QGroupBox("验证信息")
        info_layout = QVBoxLayout(info_group)
        
        self.validation_progress = QProgressBar()
        self.validation_progress.setVisible(False)
        info_layout.addWidget(self.validation_progress)
        
        self.validation_output = QTextEdit()
        self.validation_output.setReadOnly(True)
        self.validation_output.setMaximumHeight(100)
        info_layout.addWidget(self.validation_output)
        
        layout.addWidget(info_group)
        
        # 常见Java路径提示
        tips_group = QGroupBox("提示")
        tips_layout = QVBoxLayout(tips_group)
        
        tips_text = QTextEdit()
        tips_text.setReadOnly(True)
        tips_text.setMaximumHeight(120)
        
        if platform.system() == "Windows":
            tips_content = """常见Java路径:
• Oracle JDK: C:\\Program Files\\Java\\jdk-版本号\\bin\\java.exe
• OpenJDK: C:\\Program Files\\OpenJDK\\jdk-版本号\\bin\\java.exe  
• Amazon Corretto: C:\\Program Files\\Amazon Corretto\\jdk-版本号\\bin\\java.exe
• Eclipse Temurin: C:\\Program Files\\Eclipse Foundation\\jdk-版本号\\bin\\java.exe

提示: 通常选择JDK目录下的bin\\java.exe文件"""
        else:
            tips_content = """常见Java路径:
• Oracle JDK: /usr/lib/jvm/jdk-版本号/bin/java
• OpenJDK: /usr/lib/jvm/java-版本号-openjdk/bin/java
• 自定义安装: /opt/java/版本号/bin/java

提示: 通常选择JDK目录下的bin/java文件"""
        
        tips_text.setText(tips_content)
        tips_layout.addWidget(tips_text)
        
        layout.addWidget(tips_group)
        
        # 按钮
        button_layout = QHBoxLayout()
        
        self.cancel_btn = QPushButton("取消")
        self.cancel_btn.clicked.connect(self.reject)
        button_layout.addWidget(self.cancel_btn)
        
        self.validate_btn = QPushButton("验证")
        self.validate_btn.clicked.connect(self.validate_java)
        button_layout.addWidget(self.validate_btn)
        
        self.add_btn = QPushButton("添加")
        self.add_btn.clicked.connect(self.add_java)
        self.add_btn.setEnabled(False)
        button_layout.addWidget(self.add_btn)
        
        layout.addLayout(button_layout)
        
        # 连接信号
        self.java_path_input.textChanged.connect(self.on_java_path_changed)
    
    def browse_java_path(self):
        """浏览Java路径"""
        if platform.system() == "Windows":
            file_filter = "Java可执行文件 (java.exe);;所有文件 (*.*)"
            default_path = "C:\\Program Files\\Java"
        else:
            file_filter = "Java可执行文件 (java);;所有文件 (*.*)"
            default_path = "/usr/lib/jvm"
        
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "选择Java可执行文件",
            default_path,
            file_filter
        )
        
        if file_path:
            self.java_path_input.setText(file_path)
            
            # 自动生成Java名称
            dir_name = os.path.basename(os.path.dirname(os.path.dirname(file_path)))
            if not self.java_name_input.text():
                self.java_name_input.setText(dir_name)
    
    def on_java_path_changed(self, text):
        """Java路径改变时的处理"""
        self.add_btn.setEnabled(False)
        self.validation_output.clear()
    
    def validate_java(self):
        """验证Java路径"""
        java_path = self.java_path_input.text().strip()
        
        if not java_path:
            QMessageBox.warning(self, "警告", "请输入Java路径")
            return
        
        if not os.path.exists(java_path):
            QMessageBox.warning(self, "警告", f"Java路径不存在: {java_path}")
            return
        
        # 禁用UI
        self.java_path_input.setEnabled(False)
        self.browse_btn.setEnabled(False)
        self.validate_btn.setEnabled(False)
        self.cancel_btn.setEnabled(False)
        
        # 显示进度
        self.validation_progress.setVisible(True)
        self.validation_progress.setRange(0, 0)  # 无限进度
        
        # 启动验证线程
        self.validation_thread = JavaValidationThread(java_path)
        self.validation_thread.validation_finished.connect(self.on_validation_finished)
        self.validation_thread.validation_progress.connect(self.on_validation_progress)
        self.validation_thread.start()
    
    def on_validation_progress(self, message):
        """验证进度更新"""
        self.validation_output.append(f"> {message}")
    
    def on_validation_finished(self, success, version, message):
        """验证完成"""
        self.validation_progress.setVisible(False)
        
        # 重新启用UI
        self.java_path_input.setEnabled(True)
        self.browse_btn.setEnabled(True)
        self.validate_btn.setEnabled(True)
        self.cancel_btn.setEnabled(True)
        
        self.validation_output.append(f"> {message}")
        
        if success:
            self.add_btn.setEnabled(True)
            
            # 如果名称为空，使用版本号作为名称
            if not self.java_name_input.text().strip():
                self.java_name_input.setText(f"Java {version}")
            
            QMessageBox.information(self, "验证成功", f"Java验证成功!\n版本: {version}")
        else:
            QMessageBox.warning(self, "验证失败", message)
    
    def add_java(self):
        """添加Java版本"""
        java_path = self.java_path_input.text().strip()
        java_name = self.java_name_input.text().strip()
        
        if not java_name:
            QMessageBox.warning(self, "警告", "请输入Java名称")
            return
        
        # 检查名称是否已存在
        existing_versions = self.java_manager.list_java_versions()
        if java_name in existing_versions:
            reply = QMessageBox.question(
                self,
                "确认覆盖",
                f"Java名称 '{java_name}' 已存在，是否覆盖?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.No:
                return
        
        # 添加Java版本
        if self.java_manager.add_java_version(java_path, java_name):
            QMessageBox.information(self, "成功", f"Java版本 '{java_name}' 添加成功")
            self.accept()
        else:
            QMessageBox.critical(self, "错误", "添加Java版本失败")