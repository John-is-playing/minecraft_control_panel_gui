import os
import subprocess
import platform
import logging

logger = logging.getLogger(__name__)

class JavaChecker:
    @staticmethod
    def check_java_installation():
        """检查Java安装情况并提供指导"""
        system = platform.system()
        
        if system == "Windows":
            return JavaChecker._check_windows_java()
        elif system == "Linux":
            return JavaChecker._check_linux_java()
        elif system == "Darwin":  # macOS
            return JavaChecker._check_macos_java()
        else:
            return "未知操作系统"
    
    @staticmethod
    def _check_windows_java():
        """在Windows上检查Java"""
        checks = []
        
        # 检查JAVA_HOME
        java_home = os.environ.get('JAVA_HOME')
        if java_home:
            java_exe = os.path.join(java_home, 'bin', 'java.exe')
            if os.path.exists(java_exe):
                checks.append(f"✓ JAVA_HOME 已设置: {java_home}")
            else:
                checks.append(f"✗ JAVA_HOME 指向的Java不存在: {java_exe}")
        else:
            checks.append("✗ JAVA_HOME 环境变量未设置")
        
        # 检查PATH中的java
        try:
            result = subprocess.run(["where", "java"], capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                java_paths = result.stdout.strip().split('\n')
                for path in java_paths:
                    if path.strip():
                        checks.append(f"✓ 在PATH中找到Java: {path.strip()}")
            else:
                checks.append("✗ 在PATH中未找到Java")
        except:
            checks.append("✗ 无法检查PATH中的Java")
        
        # 检查常见安装位置
        common_locations = [
            "C:\\Program Files\\Java",
            "C:\\Program Files (x86)\\Java",
            os.path.join(os.environ.get('ProgramFiles', 'C:\\Program Files'), "Java"),
            os.path.join(os.environ.get('ProgramFiles(x86)', 'C:\\Program Files (x86)'), "Java"),
        ]
        
        found_java = False
        for location in common_locations:
            if os.path.exists(location):
                jdks = []
                for item in os.listdir(location):
                    if item.startswith(('jdk', 'jre')):
                        jdks.append(item)
                if jdks:
                    checks.append(f"✓ 在 {location} 中找到Java安装: {', '.join(jdks)}")
                    found_java = True
        
        if not found_java:
            checks.append("✗ 在常见位置未找到Java安装")
        
        # 安装建议
        checks.append("\n安装建议:")
        checks.append("1. 下载并安装 Java 17 或更高版本")
        checks.append("2. 设置 JAVA_HOME 环境变量")
        checks.append("3. 将 %JAVA_HOME%\\bin 添加到 PATH")
        checks.append("4. 推荐使用: Eclipse Temurin, Amazon Corretto, 或 Oracle JDK")
        
        return "\n".join(checks)
    
    @staticmethod
    def _check_linux_java():
        """在Linux上检查Java"""
        checks = []
        
        # 检查java命令
        try:
            result = subprocess.run(["which", "java"], capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                java_path = result.stdout.strip()
                checks.append(f"✓ 找到Java: {java_path}")
                
                # 检查版本
                version_result = subprocess.run(["java", "-version"], capture_output=True, text=True, timeout=5)
                if version_result.returncode == 0:
                    checks.append("✓ Java版本检查通过")
            else:
                checks.append("✗ 未找到Java命令")
        except:
            checks.append("✗ 无法检查Java")
        
        # 安装建议
        checks.append("\n安装建议:")
        checks.append("Ubuntu/Debian: sudo apt install openjdk-17-jdk")
        checks.append("CentOS/RHEL: sudo yum install java-17-openjdk")
        checks.append("Arch: sudo pacman -S jdk-openjdk")
        
        return "\n".join(checks)
    
    @staticmethod
    def _check_macos_java():
        """在macOS上检查Java"""
        checks = []
        
        # 检查java命令
        try:
            result = subprocess.run(["which", "java"], capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                java_path = result.stdout.strip()
                checks.append(f"✓ 找到Java: {java_path}")
            else:
                checks.append("✗ 未找到Java命令")
        except:
            checks.append("✗ 无法检查Java")
        
        # 安装建议
        checks.append("\n安装建议:")
        checks.append("1. 使用 Homebrew: brew install openjdk@17")
        checks.append("2. 或从 Oracle 官网下载安装")
        
        return "\n".join(checks)
    
    @staticmethod
    def show_java_help_dialog(parent):
        """显示Java帮助对话框"""
        from PyQt6.QtWidgets import QDialog, QVBoxLayout, QTextEdit, QPushButton, QHBoxLayout
        
        dialog = QDialog(parent)
        dialog.setWindowTitle("Java安装帮助")
        dialog.setModal(True)
        dialog.resize(500, 400)
        
        layout = QVBoxLayout(dialog)
        
        # 显示检查结果
        check_result = JavaChecker.check_java_installation()
        text_edit = QTextEdit()
        text_edit.setPlainText(check_result)
        text_edit.setReadOnly(True)
        layout.addWidget(text_edit)
        
        # 按钮
        button_layout = QHBoxLayout()
        
        close_btn = QPushButton("关闭")
        close_btn.clicked.connect(dialog.accept)
        button_layout.addWidget(close_btn)
        
        layout.addLayout(button_layout)
        
        dialog.exec()