import os
import logging
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
                             QLineEdit, QComboBox, QPushButton, QFormLayout,
                             QGroupBox, QProgressBar, QMessageBox)
from PyQt6.QtCore import QThread, pyqtSignal

logger = logging.getLogger(__name__)

class VersionLoaderThread(QThread):
    """版本加载线程"""
    versions_loaded = pyqtSignal(list)
    error_occurred = pyqtSignal(str)
    
    def __init__(self, version_manager, is_snapshot=False):
        super().__init__()
        self.version_manager = version_manager
        self.is_snapshot = is_snapshot
    
    def run(self):
        """运行线程"""
        try:
            versions = self.version_manager.get_available_versions(
                cache=True, 
                latest=False, 
                snapshot=self.is_snapshot
            )
            self.versions_loaded.emit(versions)
        except Exception as e:
            self.error_occurred.emit(str(e))

class InstallServerThread(QThread):
    """安装服务器线程"""
    install_finished = pyqtSignal(bool, str)
    progress_update = pyqtSignal(str)
    
    def __init__(self, version_manager, config_manager, server_name, version_id, is_snapshot=False):
        super().__init__()
        self.version_manager = version_manager
        self.config_manager = config_manager
        self.server_name = server_name
        self.version_id = version_id
        self.is_snapshot = is_snapshot
    
    def run(self):
        """运行安装"""
        try:
            version_type = "快照" if self.is_snapshot else "正式"
            self.progress_update.emit(f"开始安装{version_type}服务器 {self.server_name}...")
            self.progress_update.emit(f"版本ID: {self.version_id}")
            
            success, message = self.version_manager.install_version(
                self.version_id, 
                self.server_name, 
                self.is_snapshot
            )
            
            if success:
                self.progress_update.emit("安装成功，正在配置EULA...")
                # 自动接受EULA
                self.config_manager.configure_eula(self.server_name, True)
                self.progress_update.emit("配置完成")
            
            self.install_finished.emit(success, message)
        except Exception as e:
            self.install_finished.emit(False, str(e))

class InstallServerDialog(QDialog):
    def __init__(self, version_manager, config_manager, parent=None):
        super().__init__(parent)
        self.version_manager = version_manager
        self.config_manager = config_manager
        self.versions = []
        self.snapshot_versions = []
        self.current_version_type = "正式版"
        self.install_thread = None
        self.init_ui()
        self.load_versions()
    
    def init_ui(self):
        """初始化UI"""
        self.setWindowTitle("安装新服务器")
        self.setModal(True)
        self.resize(400, 300)
        
        layout = QVBoxLayout(self)
        
        # 服务器信息组
        info_group = QGroupBox("服务器信息")
        info_layout = QFormLayout(info_group)
        
        self.server_name_input = QLineEdit()
        info_layout.addRow("服务器名称:", self.server_name_input)
        
        # 版本类型选择
        self.version_type_combo = QComboBox()
        self.version_type_combo.addItems(["正式版", "快照版"])
        self.version_type_combo.currentTextChanged.connect(self.on_version_type_changed)
        info_layout.addRow("版本类型:", self.version_type_combo)
        
        self.version_combo = QComboBox()
        self.version_combo.setEnabled(False)
        info_layout.addRow("Minecraft版本:", self.version_combo)
        
        layout.addWidget(info_group)
        
        # 进度显示
        self.progress_label = QLabel("准备安装...")
        layout.addWidget(self.progress_label)
        
        # 进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)
        
        # 按钮
        button_layout = QHBoxLayout()
        
        self.cancel_btn = QPushButton("取消")
        self.cancel_btn.clicked.connect(self.on_cancel)
        button_layout.addWidget(self.cancel_btn)
        
        self.install_btn = QPushButton("安装")
        self.install_btn.clicked.connect(self.start_installation)
        self.install_btn.setEnabled(False)
        button_layout.addWidget(self.install_btn)
        
        layout.addLayout(button_layout)
    
    def on_version_type_changed(self, version_type):
        """版本类型改变"""
        self.current_version_type = version_type
        if version_type == "正式版":
            self.load_versions()
        else:
            self.load_snapshot_versions()
    
    def load_versions(self):
        """加载正式版本列表"""
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 0)
        self.progress_label.setText("正在加载正式版本列表...")
        
        self.thread = VersionLoaderThread(self.version_manager, False)
        self.thread.versions_loaded.connect(self.on_versions_loaded)
        self.thread.error_occurred.connect(self.on_versions_error)
        self.thread.start()
    
    def load_snapshot_versions(self):
        """加载快照版本列表"""
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 0)
        self.progress_label.setText("正在加载快照版本列表...")
        
        self.thread = VersionLoaderThread(self.version_manager, True)
        self.thread.versions_loaded.connect(self.on_versions_loaded)
        self.thread.error_occurred.connect(self.on_versions_error)
        self.thread.start()
    
    def on_versions_loaded(self, versions):
        """版本加载完成"""
        self.progress_bar.setVisible(False)
        
        if self.current_version_type == "正式版":
            self.versions = versions
        else:
            self.snapshot_versions = versions
        
        if versions:
            self.version_combo.clear()
            for version in versions:
                self.version_combo.addItem(version)
            self.version_combo.setEnabled(True)
            self.install_btn.setEnabled(True)
            self.progress_label.setText(f"{self.current_version_type}列表加载完成，共 {len(versions)} 个版本")
        else:
            self.progress_label.setText(f"无法获取{self.current_version_type}列表")
            QMessageBox.warning(self, "警告", f"无法获取{self.current_version_type}列表")
    
    def on_versions_error(self, error):
        """版本加载错误"""
        self.progress_bar.setVisible(False)
        self.progress_label.setText(f"加载错误: {error}")
        QMessageBox.critical(self, "错误", f"加载版本列表时发生错误: {error}")
    
    def start_installation(self):
        """开始安装"""
        server_name = self.server_name_input.text().strip()
        
        if not server_name:
            QMessageBox.warning(self, "警告", "请输入服务器名称")
            return
        
        # 检查服务器是否已存在
        existing_servers = self.version_manager.list_installed_versions()
        if server_name in existing_servers:
            QMessageBox.warning(self, "警告", f"服务器 '{server_name}' 已存在")
            return
        
        version_index = self.version_combo.currentIndex()
        if version_index < 0:
            QMessageBox.warning(self, "警告", "请选择Minecraft版本")
            return
        
        is_snapshot = (self.current_version_type == "快照版")
        if is_snapshot:
            if version_index < len(self.snapshot_versions):
                version_id = self.snapshot_versions[version_index]
            else:
                QMessageBox.warning(self, "警告", "选择的快照版本无效")
                return
        else:
            if version_index < len(self.versions):
                version_id = self.versions[version_index]
            else:
                QMessageBox.warning(self, "警告", "选择的正式版本无效")
                return
        
        # 禁用UI
        self.server_name_input.setEnabled(False)
        self.version_type_combo.setEnabled(False)
        self.version_combo.setEnabled(False)
        self.install_btn.setEnabled(False)
        self.cancel_btn.setText("取消安装")
        
        # 显示进度
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 0)
        
        # 启动安装线程
        self.install_thread = InstallServerThread(
            self.version_manager, 
            self.config_manager,
            server_name, 
            version_id,
            is_snapshot
        )
        self.install_thread.install_finished.connect(self.on_install_finished)
        self.install_thread.progress_update.connect(self.on_progress_update)
        self.install_thread.start()
    
    def on_progress_update(self, message):
        """更新安装进度"""
        self.progress_label.setText(message)
    
    def on_install_finished(self, success, message):
        """安装完成"""
        self.progress_bar.setVisible(False)
        
        if success:
            self.progress_label.setText("安装成功！")
            QMessageBox.information(self, "安装成功", f"服务器安装完成: {message}")
            self.accept()
        else:
            self.progress_label.setText(f"安装失败: {message}")
            QMessageBox.critical(self, "安装失败", f"安装失败: {message}")
            
            # 重新启用UI
            self.server_name_input.setEnabled(True)
            self.version_type_combo.setEnabled(True)
            self.version_combo.setEnabled(True)
            self.install_btn.setEnabled(True)
            self.cancel_btn.setText("取消")
    
    def on_cancel(self):
        """取消操作"""
        if self.install_thread and self.install_thread.isRunning():
            # 如果安装正在进行，终止线程
            self.install_thread.terminate()
            self.install_thread.wait()
        
        self.reject()
    
    def get_selected_server(self):
        """获取选择的服务器信息"""
        server_name = self.server_name_input.text().strip()
        version_index = self.version_combo.currentIndex()
        
        if self.current_version_type == "正式版" and version_index < len(self.versions):
            version_id = self.versions[version_index]
        elif self.current_version_type == "快照版" and version_index < len(self.snapshot_versions):
            version_id = self.snapshot_versions[version_index]
        else:
            version_id = ""
        
        return server_name, version_id