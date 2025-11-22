from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
                             QComboBox, QPushButton, QFormLayout, QGroupBox,
                             QMessageBox, QListWidget, QSplitter, QToolBar,
                             QListWidgetItem, QMenu, QInputDialog, QWidget)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon, QAction
import logging
import os

logger = logging.getLogger(__name__)

class SetJavaDialog(QDialog):
    def __init__(self, server_name, java_manager, parent=None):
        super().__init__(parent)
        self.server_name = server_name
        self.java_manager = java_manager
        self.init_ui()
        self.load_java_versions()
    
    def init_ui(self):
        """初始化UI"""
        self.setWindowTitle(f"管理 Java 版本 - {self.server_name}")
        self.setModal(True)
        self.resize(600, 400)
        
        layout = QVBoxLayout(self)
        
        # 创建工具栏
        toolbar = QToolBar()
        
        add_action = QAction("添加Java", self)
        add_action.triggered.connect(self.show_add_java_dialog)
        toolbar.addAction(add_action)
        
        refresh_action = QAction("刷新", self)
        refresh_action.triggered.connect(self.refresh_java_versions)
        toolbar.addAction(refresh_action)
        
        remove_action = QAction("移除", self)
        remove_action.triggered.connect(self.remove_selected_java)
        toolbar.addAction(remove_action)
        
        layout.addWidget(toolbar)
        
        # 创建分割器
        splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # Java版本列表
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        
        left_layout.addWidget(QLabel("可用的Java版本:"))
        
        self.java_list = QListWidget()
        self.java_list.currentItemChanged.connect(self.on_java_selected)
        self.java_list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.java_list.customContextMenuRequested.connect(self.show_java_context_menu)
        left_layout.addWidget(self.java_list)
        
        splitter.addWidget(left_widget)
        
        # Java详细信息
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        
        info_group = QGroupBox("Java详细信息")
        info_layout = QFormLayout(info_group)
        
        self.java_name_label = QLabel("未选择")
        info_layout.addRow("名称:", self.java_name_label)
        
        self.java_version_label = QLabel("未选择")
        info_layout.addRow("版本:", self.java_version_label)
        
        self.java_path_label = QLabel("未选择")
        info_layout.addRow("路径:", self.java_path_label)
        
        self.java_type_label = QLabel("未选择")
        info_layout.addRow("类型:", self.java_type_label)
        
        right_layout.addWidget(info_group)
        
        # 验证状态
        status_group = QGroupBox("验证状态")
        status_layout = QVBoxLayout(status_group)
        
        self.validation_label = QLabel("未验证")
        status_layout.addWidget(self.validation_label)
        
        self.validate_btn = QPushButton("验证此Java")
        self.validate_btn.clicked.connect(self.validate_selected_java)
        self.validate_btn.setEnabled(False)
        status_layout.addWidget(self.validate_btn)
        
        right_layout.addWidget(status_group)
        
        # 应用到服务器
        server_group = QGroupBox("服务器设置")
        server_layout = QVBoxLayout(server_group)
        
        server_layout.addWidget(QLabel(f"为服务器 '{self.server_name}' 设置Java版本:"))
        
        self.apply_btn = QPushButton("应用选中的Java")
        self.apply_btn.clicked.connect(self.apply_java_to_server)
        self.apply_btn.setEnabled(False)
        server_layout.addWidget(self.apply_btn)
        
        right_layout.addWidget(server_group)
        
        right_layout.addStretch()
        
        splitter.addWidget(right_widget)
        
        # 设置分割比例
        splitter.setSizes([200, 400])
        
        layout.addWidget(splitter)
        
        # 按钮
        button_layout = QHBoxLayout()
        
        self.close_btn = QPushButton("关闭")
        self.close_btn.clicked.connect(self.accept)
        button_layout.addWidget(self.close_btn)
        
        layout.addLayout(button_layout)
    
    def load_java_versions(self):
        """加载Java版本"""
        self.java_list.clear()
        java_versions = self.java_manager.list_java_versions()
        
        # 按类型分组显示
        custom_versions = []
        system_versions = []
        other_versions = []
        
        for key, info in java_versions.items():
            item_text = info.get("display_name", f"{info['name']} ({info['version']})")
            item = QListWidgetItem(item_text)
            item.setData(Qt.ItemDataRole.UserRole, key)
            
            java_type = info.get("type", "unknown")
            if java_type == "custom":
                custom_versions.append(item)
            elif java_type in ["system", "common"]:
                system_versions.append(item)
            else:
                other_versions.append(item)
        
        # 添加分组标题
        if custom_versions:
            self.java_list.addItem(QListWidgetItem("--- 自定义Java版本 ---"))
            for item in custom_versions:
                self.java_list.addItem(item)
        
        if system_versions:
            self.java_list.addItem(QListWidgetItem("--- 系统Java版本 ---"))
            for item in system_versions:
                self.java_list.addItem(item)
        
        if other_versions:
            self.java_list.addItem(QListWidgetItem("--- 其他Java版本 ---"))
            for item in other_versions:
                self.java_list.addItem(item)
    
    def on_java_selected(self, current, previous):
        """Java版本选择改变"""
        if current and current.data(Qt.ItemDataRole.UserRole):
            java_key = current.data(Qt.ItemDataRole.UserRole)
            java_versions = self.java_manager.list_java_versions()
            
            if java_key in java_versions:
                info = java_versions[java_key]
                
                self.java_name_label.setText(info.get("name", "未知"))
                self.java_version_label.setText(info.get("version", "未知"))
                self.java_path_label.setText(info.get("path", "未知"))
                
                java_type = info.get("type", "unknown")
                type_display = {
                    "custom": "自定义",
                    "system": "系统",
                    "common": "常见安装",
                    "fallback": "回退"
                }.get(java_type, "未知")
                self.java_type_label.setText(type_display)
                
                self.validate_btn.setEnabled(True)
                self.apply_btn.setEnabled(True)
                
                # 检查Java是否可用
                java_path = info.get("path", "")
                if self.java_manager.is_java_available(java_path):
                    self.validation_label.setText("✓ Java可用")
                    self.validation_label.setStyleSheet("color: green;")
                else:
                    self.validation_label.setText("✗ Java不可用")
                    self.validation_label.setStyleSheet("color: red;")
    
    def show_java_context_menu(self, position):
        """显示Java列表的上下文菜单"""
        item = self.java_list.itemAt(position)
        if not item or not item.data(Qt.ItemDataRole.UserRole):
            return
        java_key = item.data(Qt.ItemDataRole.UserRole)
        java_versions = self.java_manager.list_java_versions()
        
        if java_key not in java_versions:
            return
        
        info = java_versions[java_key]
        java_type = info.get("type", "")
        
        menu = QMenu(self)
        
        if java_type == "custom":
            remove_action = menu.addAction("移除这个Java版本")
            remove_action.triggered.connect(lambda: self.remove_java_version(java_key))
        
        rename_action = menu.addAction("重命名")
        rename_action.triggered.connect(lambda: self.rename_java_version(java_key))
        
        menu.exec_(self.java_list.mapToGlobal(position))
    
    def show_add_java_dialog(self):
        """显示添加Java对话框"""
        from ui.dialogs.add_java_dialog import AddJavaDialog
        dialog = AddJavaDialog(self.java_manager, self)
        if dialog.exec() == AddJavaDialog.accepted:
            self.load_java_versions()
    
    def refresh_java_versions(self):
        """刷新Java版本列表"""
        self.java_manager.refresh_java_versions()
        self.load_java_versions()
        QMessageBox.information(self, "刷新完成", "Java版本列表已刷新")
    
    def remove_selected_java(self):
        """移除选中的Java版本"""
        current_item = self.java_list.currentItem()
        if not current_item or not current_item.data(Qt.ItemDataRole.UserRole):
            QMessageBox.warning(self, "警告", "请先选择一个Java版本")
            return
        
        java_key = current_item.data(Qt.ItemDataRole.UserRole)
        self.remove_java_version(java_key)
    
    def remove_java_version(self, java_key):
        """移除指定的Java版本"""
        java_versions = self.java_manager.list_java_versions()
        
        if java_key not in java_versions:
            return
        
        info = java_versions[java_key]
        java_type = info.get("type", "")
        
        if java_type != "custom":
            QMessageBox.warning(self, "警告", "只能移除自定义的Java版本")
            return
        
        reply = QMessageBox.question(
            self,
            "确认移除",
            f"确定要移除Java版本 '{info['name']}' 吗?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            if self.java_manager.remove_java_version(java_key):
                QMessageBox.information(self, "成功", "Java版本已移除")
                self.load_java_versions()
            else:
                QMessageBox.critical(self, "错误", "移除Java版本失败")
    
    def rename_java_version(self, java_key):
        """重命名Java版本"""
        java_versions = self.java_manager.list_java_versions()
        
        if java_key not in java_versions:
            return
        
        info = java_versions[java_key]
        current_name = info.get("name", "")
        
        new_name, ok = QInputDialog.getText(
            self,
            "重命名Java版本",
            "输入新的Java版本名称:",
            text=current_name
        )
        
        if ok and new_name.strip():
            # 更新Java版本信息
            info["name"] = new_name.strip()
            info["display_name"] = f"{new_name.strip()} ({info.get('version', '未知')})"
            
            # 如果是自定义版本，保存更改
            if info.get("type") == "custom":
                self.java_manager._save_custom_java_versions()
            
            self.load_java_versions()
    
    def validate_selected_java(self):
        """验证选中的Java"""
        current_item = self.java_list.currentItem()
        if not current_item or not current_item.data(Qt.ItemDataRole.UserRole):
            return
        
        java_key = current_item.data(Qt.ItemDataRole.UserRole)
        java_versions = self.java_manager.list_java_versions()
        
        if java_key not in java_versions:
            return
        
        info = java_versions[java_key]
        java_path = info.get("path", "")
        
        if self.java_manager.is_java_available(java_path):
            self.validation_label.setText("✓ Java验证成功")
            self.validation_label.setStyleSheet("color: green;")
            QMessageBox.information(self, "验证成功", "Java版本验证成功")
        else:
            self.validation_label.setText("✗ Java验证失败")
            self.validation_label.setStyleSheet("color: red;")
            QMessageBox.warning(self, "验证失败", "Java版本验证失败，请检查Java路径")
    
    def apply_java_to_server(self):
        """应用选中的Java到服务器"""
        current_item = self.java_list.currentItem()
        if not current_item or not current_item.data(Qt.ItemDataRole.UserRole):
            QMessageBox.warning(self, "警告", "请先选择一个Java版本")
            return
        
        java_key = current_item.data(Qt.ItemDataRole.UserRole)
        
        if self.java_manager.set_java_for_server(self.server_name, java_key):
            QMessageBox.information(self, "成功", f"已为服务器 {self.server_name} 设置Java版本")
            self.accept()
        else:
            QMessageBox.critical(self, "错误", "设置Java版本失败")