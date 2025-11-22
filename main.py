import sys
import os
import logging
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QIcon
from PyQt6.QtCore import QFile, QTextStream

from ui.main_window import MainWindow
from core.version_manager import VersionManager
from core.java_manager import JavaManager
from core.server_controller import ServerController
from managers.config_manager import ConfigManager
from managers.backup_manager import BackupManager

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def setup_logging():
    """设置日志"""
    os.makedirs("logs", exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler("logs/app.log"),
            logging.StreamHandler()
        ]
    )

def load_stylesheet(app):
    """加载样式表"""
    try:
        file = QFile("resources/styles/style.qss")
        if file.open(QFile.ReadOnly | QFile.Text):
            stream = QTextStream(file)
            app.setStyleSheet(stream.readAll())
    except:
        # 如果样式表加载失败，使用默认样式
        pass

def main():
    # 创建必要的目录
    os.makedirs("./data/servers", exist_ok=True)
    os.makedirs("./data/java_versions", exist_ok=True)
    os.makedirs("./data/backups", exist_ok=True)
    os.makedirs("./logs", exist_ok=True)
    os.makedirs("./resources/icons", exist_ok=True)
    os.makedirs("./resources/styles", exist_ok=True)
    
    # 设置日志
    setup_logging()
    
    # 创建应用
    app = QApplication(sys.argv)
    app.setApplicationName("Minecraft Server Control Panel")
    app.setApplicationVersion("1.0.0")
    
    # 加载样式表
    load_stylesheet(app)
    
    # 初始化管理器
    version_manager = VersionManager()
    java_manager = JavaManager()
    config_manager = ConfigManager()
    backup_manager = BackupManager()
    server_controller = ServerController()
    
    # 创建主窗口
    window = MainWindow(version_manager, java_manager, server_controller, config_manager, backup_manager)
    window.show()
    
    # 运行应用
    sys.exit(app.exec())

if __name__ == "__main__":
    main()