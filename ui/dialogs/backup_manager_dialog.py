import os
import logging
from datetime import datetime
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
                             QListWidget, QTextEdit, QGroupBox,
                             QFormLayout, QSpinBox, QCheckBox, QMessageBox,
                             QSplitter, QProgressBar, QInputDialog, QLineEdit, QWidget)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFont

logger = logging.getLogger(__name__)

class BackupManagerDialog(QDialog):
    def __init__(self, server_name, backup_manager, parent=None):
        super().__init__(parent)
        self.server_name = server_name
        self.backup_manager = backup_manager
        self.init_ui()
        self.load_backups()
        
        # 连接信号
        self.backup_manager.backup_progress.connect(self.on_backup_progress)
        self.backup_manager.backup_finished.connect(self.on_backup_finished)
    
    def init_ui(self):
        """初始化UI"""
        self.setWindowTitle(f"备份管理 - {self.server_name}")
        self.setModal(True)
        self.resize(700, 500)
        
        layout = QVBoxLayout(self)
        
        # 创建分割器
        splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # 左侧备份列表
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        
        # 备份操作按钮
        backup_buttons_layout = QHBoxLayout()
        
        self.create_backup_btn = QPushButton("创建备份")
        self.create_backup_btn.clicked.connect(self.create_backup)
        backup_buttons_layout.addWidget(self.create_backup_btn)
        
        self.restore_backup_btn = QPushButton("恢复备份")
        self.restore_backup_btn.clicked.connect(self.restore_backup)
        backup_buttons_layout.addWidget(self.restore_backup_btn)
        
        self.delete_backup_btn = QPushButton("删除备份")
        self.delete_backup_btn.clicked.connect(self.delete_backup)
        backup_buttons_layout.addWidget(self.delete_backup_btn)
        
        left_layout.addLayout(backup_buttons_layout)
        
        # 备份列表
        left_layout.addWidget(QLabel("备份列表:"))
        
        self.backup_list = QListWidget()
        self.backup_list.currentItemChanged.connect(self.on_backup_selected)
        left_layout.addWidget(self.backup_list)
        
        splitter.addWidget(left_widget)
        
        # 右侧备份详情和设置
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        
        # 备份详情
        details_group = QGroupBox("备份详情")
        details_layout = QFormLayout(details_group)
        
        self.backup_name_label = QLabel("未选择")
        details_layout.addRow("备份名称:", self.backup_name_label)
        
        self.backup_time_label = QLabel("未选择")
        details_layout.addRow("创建时间:", self.backup_time_label)
        
        self.backup_size_label = QLabel("未选择")
        details_layout.addRow("文件大小:", self.backup_size_label)
        
        self.backup_description_label = QLabel("未选择")
        details_layout.addRow("描述:", self.backup_description_label)
        
        right_layout.addWidget(details_group)
        
        # 自动备份设置
        auto_backup_group = QGroupBox("自动备份设置")
        auto_backup_layout = QFormLayout(auto_backup_group)
        
        self.auto_backup_check = QCheckBox("启用自动备份")
        self.auto_backup_check.toggled.connect(self.toggle_auto_backup)
        auto_backup_layout.addRow(self.auto_backup_check)
        
        interval_layout = QHBoxLayout()
        self.auto_backup_interval = QSpinBox()
        self.auto_backup_interval.setRange(1, 168)
        self.auto_backup_interval.setValue(24)
        self.auto_backup_interval.setSuffix(" 小时")
        interval_layout.addWidget(QLabel("备份间隔:"))
        interval_layout.addWidget(self.auto_backup_interval)
        interval_layout.addStretch()
        auto_backup_layout.addRow(interval_layout)
        
        keep_layout = QHBoxLayout()
        self.keep_backup_count = QSpinBox()
        self.keep_backup_count.setRange(1, 100)
        self.keep_backup_count.setValue(10)
        self.keep_backup_count.setSuffix(" 个备份")
        keep_layout.addWidget(QLabel("保留数量:"))
        keep_layout.addWidget(self.keep_backup_count)
        keep_layout.addStretch()
        auto_backup_layout.addRow(keep_layout)
        
        self.cleanup_btn = QPushButton("清理旧备份")
        self.cleanup_btn.clicked.connect(self.cleanup_old_backups)
        auto_backup_layout.addRow(self.cleanup_btn)
        
        right_layout.addWidget(auto_backup_group)
        
        # 备份进度
        progress_group = QGroupBox("备份进度")
        progress_layout = QVBoxLayout(progress_group)
        
        self.progress_label = QLabel("就绪")
        progress_layout.addWidget(self.progress_label)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        progress_layout.addWidget(self.progress_bar)
        
        right_layout.addWidget(progress_group)
        
        right_layout.addStretch()
        
        splitter.addWidget(right_widget)
        
        # 设置分割比例
        splitter.setSizes([300, 400])
        
        layout.addWidget(splitter)
        
        # 按钮
        button_layout = QHBoxLayout()
        
        self.refresh_btn = QPushButton("刷新")
        self.refresh_btn.clicked.connect(self.load_backups)
        button_layout.addWidget(self.refresh_btn)
        
        button_layout.addStretch()
        
        self.close_btn = QPushButton("关闭")
        self.close_btn.clicked.connect(self.accept)
        button_layout.addWidget(self.close_btn)
        
        layout.addLayout(button_layout)
        
        # 检查自动备份状态
        self.check_auto_backup_status()
    
    def load_backups(self):
        """加载备份列表"""
        self.backup_list.clear()
        backups = self.backup_manager.list_backups(self.server_name)
        
        for backup in backups:
            timestamp = datetime.fromisoformat(backup['timestamp'])
            display_text = f"{backup['backup_name']} ({timestamp.strftime('%Y-%m-%d %H:%M')})"
            self.backup_list.addItem(display_text)
        
        if backups:
            self.backup_list.setCurrentRow(0)
    
    def on_backup_selected(self, current, previous):
        """当选择备份时"""
        if current:
            backup_name = current.text().split(' (')[0]
            backups = self.backup_manager.list_backups(self.server_name)
            
            for backup in backups:
                if backup['backup_name'] == backup_name:
                    self.backup_name_label.setText(backup['backup_name'])
                    
                    timestamp = datetime.fromisoformat(backup['timestamp'])
                    self.backup_time_label.setText(timestamp.strftime('%Y-%m-%d %H:%M:%S'))
                    
                    file_size = backup.get('file_size', 0)
                    self.backup_size_label.setText(self.format_file_size(file_size))
                    
                    self.backup_description_label.setText(backup.get('description', '无描述'))
                    break
    
    def format_file_size(self, size_bytes):
        """格式化文件大小"""
        if size_bytes == 0:
            return "0 B"
        
        size_names = ["B", "KB", "MB", "GB"]
        i = 0
        while size_bytes >= 1024 and i < len(size_names) - 1:
            size_bytes /= 1024.0
            i += 1
        
        return f"{size_bytes:.1f} {size_names[i]}"
    
    def create_backup(self):
        """创建备份"""
        backup_name, ok = QInputDialog.getText(
            self,
            "创建备份",
            "输入备份名称:",
            text=f"{self.server_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        )
        
        if ok and backup_name:
            description, ok = QInputDialog.getText(
                self,
                "备份描述",
                "输入备份描述 (可选):"
            )
            
            if ok:
                self.progress_bar.setVisible(True)
                self.progress_label.setText("正在创建备份...")
                
                # 在后台线程中创建备份
                import threading
                thread = threading.Thread(
                    target=self.backup_manager.create_backup,
                    args=(self.server_name, backup_name, description)
                )
                thread.daemon = True
                thread.start()
    
    def restore_backup(self):
        """恢复备份"""
        current_item = self.backup_list.currentItem()
        if not current_item:
            QMessageBox.warning(self, "警告", "请先选择一个备份")
            return
        
        backup_name = current_item.text().split(' (')[0]
        
        reply = QMessageBox.question(
            self,
            "确认恢复",
            f"确定要恢复备份 '{backup_name}' 吗？这将覆盖当前服务器文件！",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            self.progress_bar.setVisible(True)
            self.progress_label.setText("正在恢复备份...")
            
            # 在后台线程中恢复备份
            import threading
            thread = threading.Thread(
                target=self.backup_manager.restore_backup,
                args=(self.server_name, backup_name)
            )
            thread.daemon = True
            thread.start()
    
    def delete_backup(self):
        """删除备份"""
        current_item = self.backup_list.currentItem()
        if not current_item:
            QMessageBox.warning(self, "警告", "请先选择一个备份")
            return
        
        backup_name = current_item.text().split(' (')[0]
        
        reply = QMessageBox.question(
            self,
            "确认删除",
            f"确定要删除备份 '{backup_name}' 吗？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            if self.backup_manager.delete_backup(self.server_name, backup_name):
                QMessageBox.information(self, "成功", "备份已删除")
                self.load_backups()
            else:
                QMessageBox.critical(self, "错误", "删除备份失败")
    
    def toggle_auto_backup(self, enabled):
        """切换自动备份"""
        if enabled:
            interval = self.auto_backup_interval.value()
            if self.backup_manager.start_auto_backup(self.server_name, interval):
                QMessageBox.information(self, "成功", f"已启用自动备份，间隔: {interval}小时")
            else:
                QMessageBox.critical(self, "错误", "启用自动备份失败")
                self.auto_backup_check.setChecked(False)
        else:
            if self.backup_manager.stop_auto_backup(self.server_name):
                QMessageBox.information(self, "成功", "已禁用自动备份")
            else:
                QMessageBox.critical(self, "错误", "禁用自动备份失败")
                self.auto_backup_check.setChecked(True)
    
    def cleanup_old_backups(self):
        """清理旧备份"""
        keep_count = self.keep_backup_count.value()
        if self.backup_manager.cleanup_old_backups(self.server_name, keep_count):
            QMessageBox.information(self, "成功", f"已清理旧备份，保留最新的 {keep_count} 个备份")
            self.load_backups()
        else:
            QMessageBox.information(self, "信息", "无需清理备份")
    
    def check_auto_backup_status(self):
        """检查自动备份状态"""
        # 这里可以添加检查自动备份状态的逻辑
        # 目前简单设置为未启用
        self.auto_backup_check.setChecked(False)
    
    def on_backup_progress(self, server_name, message):
        """备份进度更新"""
        if server_name == self.server_name:
            self.progress_label.setText(message)
    
    def on_backup_finished(self, server_name, success, message):
        """备份完成"""
        if server_name == self.server_name:
            self.progress_bar.setVisible(False)
            self.progress_label.setText("就绪")
            
            if success:
                QMessageBox.information(self, "成功", message)
                self.load_backups()
            else:
                QMessageBox.critical(self, "错误", message)