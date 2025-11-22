import os
import logging
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
                             QLineEdit, QPushButton, QFormLayout, QGroupBox,
                             QCheckBox, QSpinBox, QTextEdit, QTabWidget,
                             QWidget, QMessageBox, QComboBox)
from PyQt6.QtCore import Qt

from managers.server_settings_manager import ServerSettingsManager

logger = logging.getLogger(__name__)

class ServerSettingsDialog(QDialog):
    def __init__(self, server_name, settings_manager, parent=None):
        super().__init__(parent)
        self.server_name = server_name
        self.settings_manager = settings_manager
        self.original_settings = {}
        self.init_ui()
        self.load_settings()
    
    def init_ui(self):
        """初始化UI"""
        self.setWindowTitle(f"服务器设置 - {self.server_name}")
        self.setModal(True)
        self.resize(500, 400)
        
        layout = QVBoxLayout(self)
        
        # 创建选项卡
        self.tab_widget = QTabWidget()
        
        # 基本设置选项卡
        self.basic_tab = QWidget()
        self.basic_layout = QVBoxLayout(self.basic_tab)
        self.setup_basic_tab()
        self.tab_widget.addTab(self.basic_tab, "基本设置")
        
        # 命令设置选项卡
        self.commands_tab = QWidget()
        self.commands_layout = QVBoxLayout(self.commands_tab)
        self.setup_commands_tab()
        self.tab_widget.addTab(self.commands_tab, "命令设置")
        
        # 高级设置选项卡
        self.advanced_tab = QWidget()
        self.advanced_layout = QVBoxLayout(self.advanced_tab)
        self.setup_advanced_tab()
        self.tab_widget.addTab(self.advanced_tab, "高级设置")
        
        layout.addWidget(self.tab_widget)
        
        # 按钮
        button_layout = QHBoxLayout()
        
        self.reset_btn = QPushButton("重置")
        self.reset_btn.clicked.connect(self.reset_settings)
        button_layout.addWidget(self.reset_btn)
        
        button_layout.addStretch()
        
        self.cancel_btn = QPushButton("取消")
        self.cancel_btn.clicked.connect(self.reject)
        button_layout.addWidget(self.cancel_btn)
        
        self.save_btn = QPushButton("保存")
        self.save_btn.clicked.connect(self.save_settings)
        button_layout.addWidget(self.save_btn)
        
        layout.addLayout(button_layout)
    
    def setup_basic_tab(self):
        """设置基本设置选项卡"""
        # Java设置组
        java_group = QGroupBox("Java设置")
        java_layout = QFormLayout(java_group)
        
        self.java_args_input = QLineEdit()
        self.java_args_input.setPlaceholderText("-Xmx2G -Xms1G -XX:+UseG1GC")
        java_layout.addRow("Java参数:", self.java_args_input)
        
        self.basic_layout.addWidget(java_group)
        
        # 自动重启组
        restart_group = QGroupBox("自动重启")
        restart_layout = QFormLayout(restart_group)
        
        self.auto_restart_check = QCheckBox("启用自动重启")
        restart_layout.addRow(self.auto_restart_check)
        
        self.restart_delay_input = QSpinBox()
        self.restart_delay_input.setRange(1, 300)
        self.restart_delay_input.setValue(10)
        self.restart_delay_input.setSuffix(" 秒")
        restart_layout.addRow("重启延迟:", self.restart_delay_input)
        
        self.max_restart_attempts_input = QSpinBox()
        self.max_restart_attempts_input.setRange(1, 10)
        self.max_restart_attempts_input.setValue(3)
        self.max_restart_attempts_input.setSuffix(" 次")
        restart_layout.addRow("最大重启尝试次数:", self.max_restart_attempts_input)
        
        self.backup_before_restart_check = QCheckBox("重启前备份")
        restart_layout.addRow(self.backup_before_restart_check)
        
        self.basic_layout.addWidget(restart_group)
        
        self.basic_layout.addStretch()
    
    def setup_commands_tab(self):
        """设置命令设置选项卡"""
        # 服务器命令组
        commands_group = QGroupBox("服务器命令")
        commands_layout = QFormLayout(commands_group)
        
        self.stop_command_input = QLineEdit()
        self.stop_command_input.setPlaceholderText("stop")
        commands_layout.addRow("停止命令:", self.stop_command_input)
        
        self.restart_command_input = QLineEdit()
        self.restart_command_input.setPlaceholderText("restart")
        commands_layout.addRow("重启命令:", self.restart_command_input)
        
        self.commands_layout.addWidget(commands_group)
        
        # 命令说明
        help_group = QGroupBox("命令说明")
        help_layout = QVBoxLayout(help_group)
        
        help_text = QTextEdit()
        help_text.setReadOnly(True)
        help_text.setPlainText(
            "常用服务器命令:\n\n"
            "停止命令:\n"
            "- stop: 正常停止服务器 (默认)\n"
            "- end: 某些服务器的停止命令\n"
            "- shutdown: 关闭服务器\n\n"
            "重启命令:\n"
            "- restart: 重启服务器 (默认)\n"
            "- reload: 重新加载配置\n"
            "- /restart: 某些插件服务器的重启命令\n\n"
            "注意: 不同服务器和插件可能支持不同的命令"
        )
        help_layout.addWidget(help_text)
        
        self.commands_layout.addWidget(help_group)
    
    def setup_advanced_tab(self):
        """设置高级设置选项卡"""
        # 性能设置组
        performance_group = QGroupBox("性能设置")
        performance_layout = QFormLayout(performance_group)
        
        self.performance_preset_combo = QComboBox()
        self.performance_preset_combo.addItems([
            "默认 (适合大多数服务器)",
            "低内存 (适合小型服务器)",
            "高性能 (适合大型服务器)",
            "自定义"
        ])
        self.performance_preset_combo.currentTextChanged.connect(self.on_performance_preset_changed)
        performance_layout.addRow("性能预设:", self.performance_preset_combo)
        
        self.advanced_layout.addWidget(performance_group)
        
        # 自定义设置组
        custom_group = QGroupBox("自定义设置")
        custom_layout = QFormLayout(custom_group)
        
        self.custom_settings_input = QTextEdit()
        self.custom_settings_input.setPlaceholderText("在此添加自定义设置...")
        custom_layout.addRow("自定义设置:", self.custom_settings_input)
        
        self.advanced_layout.addWidget(custom_group)
        
        self.advanced_layout.addStretch()
    
    def load_settings(self):
        """加载设置"""
        settings = self.settings_manager.get_server_settings(self.server_name)
        self.original_settings = settings.copy()
        
        # 基本设置
        self.java_args_input.setText(settings.get("java_args", "-Xmx2G -Xms1G"))
        self.auto_restart_check.setChecked(settings.get("auto_restart", False))
        self.restart_delay_input.setValue(settings.get("auto_restart_delay", 10))
        self.max_restart_attempts_input.setValue(settings.get("max_restart_attempts", 3))
        self.backup_before_restart_check.setChecked(settings.get("backup_before_restart", True))
        
        # 命令设置
        self.stop_command_input.setText(settings.get("stop_command", "stop"))
        self.restart_command_input.setText(settings.get("restart_command", "restart"))
        
        # 高级设置
        custom_settings = {k: v for k, v in settings.items() if k not in [
            "java_args", "auto_restart", "auto_restart_delay", "max_restart_attempts",
            "backup_before_restart", "stop_command", "restart_command", "created", "last_modified"
        ]}
        
        if custom_settings:
            import json
            self.custom_settings_input.setPlainText(json.dumps(custom_settings, indent=2, ensure_ascii=False))
    
    def save_settings(self):
        """保存设置"""
        try:
            settings = {}
            
            # 基本设置
            settings["java_args"] = self.java_args_input.text().strip()
            settings["auto_restart"] = self.auto_restart_check.isChecked()
            settings["auto_restart_delay"] = self.restart_delay_input.value()
            settings["max_restart_attempts"] = self.max_restart_attempts_input.value()
            settings["backup_before_restart"] = self.backup_before_restart_check.isChecked()
            
            # 命令设置
            settings["stop_command"] = self.stop_command_input.text().strip() or "stop"
            settings["restart_command"] = self.restart_command_input.text().strip() or "restart"
            
            # 高级设置
            custom_settings_text = self.custom_settings_input.toPlainText().strip()
            if custom_settings_text:
                try:
                    import json
                    custom_settings = json.loads(custom_settings_text)
                    settings.update(custom_settings)
                except json.JSONDecodeError:
                    QMessageBox.warning(self, "警告", "自定义设置不是有效的JSON格式")
                    return
            
            if self.settings_manager.save_server_settings(self.server_name, settings):
                QMessageBox.information(self, "成功", "服务器设置已保存")
                self.accept()
            else:
                QMessageBox.critical(self, "错误", "保存设置失败")
        
        except Exception as e:
            logger.error(f"保存设置时发生错误: {e}")
            QMessageBox.critical(self, "错误", f"保存设置时发生错误: {str(e)}")
    
    def reset_settings(self):
        """重置设置"""
        reply = QMessageBox.question(
            self,
            "确认重置",
            "确定要重置所有设置为默认值吗？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            self.settings_manager.save_server_settings(self.server_name, {})
            self.load_settings()
            QMessageBox.information(self, "成功", "设置已重置为默认值")
    
    def on_performance_preset_changed(self, preset):
        """性能预设改变"""
        if preset == "默认 (适合大多数服务器)":
            self.java_args_input.setText("-Xmx2G -Xms1G -XX:+UseG1GC")
        elif preset == "低内存 (适合小型服务器)":
            self.java_args_input.setText("-Xmx1G -Xms512M -XX:+UseG1GC")
        elif preset == "高性能 (适合大型服务器)":
            self.java_args_input.setText("-Xmx4G -Xms2G -XX:+UseG1GC -XX:+UnlockExperimentalVMOptions -XX:+DisableExplicitGC")