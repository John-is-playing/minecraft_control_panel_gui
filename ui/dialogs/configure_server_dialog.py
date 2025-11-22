from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
                             QLineEdit, QPushButton, QFormLayout, QGroupBox,
                             QSpinBox, QCheckBox, QComboBox, QScrollArea, QWidget, QMessageBox)
from PyQt6.QtCore import Qt
import logging

logger = logging.getLogger(__name__)

class ConfigureServerDialog(QDialog):
    def __init__(self, server_name, config_manager, parent=None):
        super().__init__(parent)
        self.server_name = server_name
        self.config_manager = config_manager
        self.properties = {}
        self.init_ui()
        self.load_properties()
    
    def init_ui(self):
        """初始化UI"""
        self.setWindowTitle(f"配置服务器 - {self.server_name}")
        self.setModal(True)
        self.resize(500, 600)
        
        layout = QVBoxLayout(self)
        
        # 创建滚动区域
        scroll_area = QScrollArea()
        scroll_widget = QWidget()
        self.scroll_layout = QVBoxLayout(scroll_widget)
        
        # 常用配置组
        common_group = QGroupBox("常用配置")
        common_layout = QFormLayout(common_group)
        
        self.port_input = QSpinBox()
        self.port_input.setRange(1, 65535)
        self.port_input.setValue(25565)
        common_layout.addRow("服务器端口:", self.port_input)
        
        self.max_players_input = QSpinBox()
        self.max_players_input.setRange(1, 1000)
        self.max_players_input.setValue(20)
        common_layout.addRow("最大玩家数:", self.max_players_input)
        
        self.motd_input = QLineEdit()
        self.motd_input.setPlaceholderText("服务器描述")
        common_layout.addRow("服务器描述:", self.motd_input)
        
        self.online_mode_check = QCheckBox()
        self.online_mode_check.setChecked(True)
        common_layout.addRow("在线模式:", self.online_mode_check)
        
        self.pvp_check = QCheckBox()
        self.pvp_check.setChecked(True)
        common_layout.addRow("允许PVP:", self.pvp_check)
        
        self.gamemode_combo = QComboBox()
        self.gamemode_combo.addItems(["survival", "creative", "adventure", "spectator"])
        common_layout.addRow("默认游戏模式:", self.gamemode_combo)
        
        self.difficulty_combo = QComboBox()
        self.difficulty_combo.addItems(["peaceful", "easy", "normal", "hard"])
        common_layout.addRow("难度:", self.difficulty_combo)
        
        self.scroll_layout.addWidget(common_group)
        
        # 高级配置组
        advanced_group = QGroupBox("高级配置")
        advanced_layout = QFormLayout(advanced_group)
        
        self.level_seed_input = QLineEdit()
        self.level_seed_input.setPlaceholderText("留空使用随机种子")
        advanced_layout.addRow("世界种子:", self.level_seed_input)
        
        self.view_distance_input = QSpinBox()
        self.view_distance_input.setRange(3, 32)
        self.view_distance_input.setValue(10)
        advanced_layout.addRow("视距:", self.view_distance_input)
        
        self.command_blocks_check = QCheckBox()
        advanced_layout.addRow("启用命令方块:", self.command_blocks_check)
        
        self.hardcore_check = QCheckBox()
        advanced_layout.addRow("极限模式:", self.hardcore_check)
        
        self.scroll_layout.addWidget(advanced_group)
        
        scroll_widget.setLayout(self.scroll_layout)
        scroll_area.setWidget(scroll_widget)
        scroll_area.setWidgetResizable(True)
        layout.addWidget(scroll_area)
        
        # 按钮
        button_layout = QHBoxLayout()
        
        self.cancel_btn = QPushButton("取消")
        self.cancel_btn.clicked.connect(self.reject)
        button_layout.addWidget(self.cancel_btn)
        
        self.save_btn = QPushButton("保存")
        self.save_btn.clicked.connect(self.save_configuration)
        button_layout.addWidget(self.save_btn)
        
        layout.addLayout(button_layout)
    
    def load_properties(self):
        """加载服务器属性"""
        self.properties = self.config_manager.get_server_properties(self.server_name)
        
        # 设置常用属性
        self.port_input.setValue(int(self.properties.get("server-port", 25565)))
        self.max_players_input.setValue(int(self.properties.get("max-players", 20)))
        self.motd_input.setText(self.properties.get("motd", "A Minecraft Server"))
        self.online_mode_check.setChecked(self.properties.get("online-mode", "true").lower() == "true")
        self.pvp_check.setChecked(self.properties.get("pvp", "true").lower() == "true")
        
        gamemode = self.properties.get("gamemode", "survival")
        index = self.gamemode_combo.findText(gamemode)
        if index >= 0:
            self.gamemode_combo.setCurrentIndex(index)
        
        difficulty = self.properties.get("difficulty", "easy")
        index = self.difficulty_combo.findText(difficulty)
        if index >= 0:
            self.difficulty_combo.setCurrentIndex(index)
        
        # 设置高级属性
        self.level_seed_input.setText(self.properties.get("level-seed", ""))
        self.view_distance_input.setValue(int(self.properties.get("view-distance", 10)))
        self.command_blocks_check.setChecked(self.properties.get("enable-command-block", "false").lower() == "true")
        self.hardcore_check.setChecked(self.properties.get("hardcore", "false").lower() == "true")
    
    def save_configuration(self):
        """保存配置"""
        try:
            # 收集属性
            properties = {}
            
            # 常用属性
            properties["server-port"] = str(self.port_input.value())
            properties["max-players"] = str(self.max_players_input.value())
            properties["motd"] = self.motd_input.text()
            properties["online-mode"] = str(self.online_mode_check.isChecked()).lower()
            properties["pvp"] = str(self.pvp_check.isChecked()).lower()
            properties["gamemode"] = self.gamemode_combo.currentText()
            properties["difficulty"] = self.difficulty_combo.currentText()
            
            # 高级属性
            seed = self.level_seed_input.text().strip()
            if seed:
                properties["level-seed"] = seed
            properties["view-distance"] = str(self.view_distance_input.value())
            properties["enable-command-block"] = str(self.command_blocks_check.isChecked()).lower()
            properties["hardcore"] = str(self.hardcore_check.isChecked()).lower()
            
            # 保存配置
            if self.config_manager.configure_server_properties(self.server_name, properties):
                QMessageBox.information(self, "成功", "服务器配置已保存")
                self.accept()
            else:
                QMessageBox.critical(self, "错误", "保存配置失败")
        
        except Exception as e:
            logger.error(f"保存配置时发生错误: {e}")
            QMessageBox.critical(self, "错误", f"保存配置时发生错误: {str(e)}")