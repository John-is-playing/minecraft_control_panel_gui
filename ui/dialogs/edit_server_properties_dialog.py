import os
import logging
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
                             QLineEdit, QPushButton, QFormLayout, QGroupBox,
                             QCheckBox, QSpinBox, QComboBox, QTextEdit,
                             QTabWidget, QWidget, QScrollArea, QMessageBox,
                             QSplitter, QListWidget, QInputDialog)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont

logger = logging.getLogger(__name__)

class EditServerPropertiesDialog(QDialog):
    def __init__(self, server_name, config_manager, parent=None):
        super().__init__(parent)
        self.server_name = server_name
        self.config_manager = config_manager
        self.properties = {}
        self.original_properties = {}
        self.init_ui()
        self.load_properties()
    
    def init_ui(self):
        """初始化UI"""
        self.setWindowTitle(f"编辑服务器配置 - {self.server_name}")
        self.setModal(True)
        self.resize(800, 600)
        
        layout = QVBoxLayout(self)
        
        # 创建选项卡
        self.tab_widget = QTabWidget()
        
        # 基本设置选项卡
        self.basic_tab = QWidget()
        self.basic_layout = QVBoxLayout(self.basic_tab)
        self.setup_basic_tab()
        self.tab_widget.addTab(self.basic_tab, "基本设置")
        
        # 网络设置选项卡
        self.network_tab = QWidget()
        self.network_layout = QVBoxLayout(self.network_tab)
        self.setup_network_tab()
        self.tab_widget.addTab(self.network_tab, "网络设置")
        
        # 游戏设置选项卡
        self.game_tab = QWidget()
        self.game_layout = QVBoxLayout(self.game_tab)
        self.setup_game_tab()
        self.tab_widget.addTab(self.game_tab, "游戏设置")
        
        # 高级设置选项卡
        self.advanced_tab = QWidget()
        self.advanced_layout = QVBoxLayout(self.advanced_tab)
        self.setup_advanced_tab()
        self.tab_widget.addTab(self.advanced_tab, "高级设置")
        
        layout.addWidget(self.tab_widget)
        
        # 按钮
        button_layout = QHBoxLayout()
        
        self.reset_btn = QPushButton("重置")
        self.reset_btn.clicked.connect(self.reset_to_default)
        button_layout.addWidget(self.reset_btn)
        
        self.cancel_btn = QPushButton("取消")
        self.cancel_btn.clicked.connect(self.reject)
        button_layout.addWidget(self.cancel_btn)
        
        self.save_btn = QPushButton("保存")
        self.save_btn.clicked.connect(self.save_properties)
        button_layout.addWidget(self.save_btn)
        
        layout.addLayout(button_layout)
    
    def setup_basic_tab(self):
        """设置基本设置选项卡"""
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        layout = QVBoxLayout(content)
        
        # 服务器信息
        info_group = QGroupBox("服务器信息")
        info_layout = QFormLayout(info_group)
        
        self.motd_input = QLineEdit()
        self.motd_input.setPlaceholderText("服务器描述")
        info_layout.addRow("服务器描述 (motd):", self.motd_input)
        
        self.max_players_input = QSpinBox()
        self.max_players_input.setRange(1, 1000)
        self.max_players_input.setValue(20)
        info_layout.addRow("最大玩家数:", self.max_players_input)
        
        layout.addWidget(info_group)
        
        # 游戏模式
        game_group = QGroupBox("游戏模式")
        game_layout = QFormLayout(game_group)
        
        self.gamemode_combo = QComboBox()
        self.gamemode_combo.addItems(["survival", "creative", "adventure", "spectator"])
        game_layout.addRow("默认游戏模式:", self.gamemode_combo)
        
        self.force_gamemode_check = QCheckBox()
        game_layout.addRow("强制游戏模式:", self.force_gamemode_check)
        
        self.difficulty_combo = QComboBox()
        self.difficulty_combo.addItems(["peaceful", "easy", "normal", "hard"])
        game_layout.addRow("难度:", self.difficulty_combo)
        
        self.hardcore_check = QCheckBox()
        game_layout.addRow("极限模式:", self.hardcore_check)
        
        self.pvp_check = QCheckBox()
        self.pvp_check.setChecked(True)
        game_layout.addRow("允许PVP:", self.pvp_check)
        
        layout.addWidget(game_group)
        
        # 世界设置
        world_group = QGroupBox("世界设置")
        world_layout = QFormLayout(world_group)
        
        self.level_name_input = QLineEdit()
        self.level_name_input.setPlaceholderText("世界名称")
        world_layout.addRow("世界名称:", self.level_name_input)
        
        self.level_seed_input = QLineEdit()
        self.level_seed_input.setPlaceholderText("留空使用随机种子")
        world_layout.addRow("世界种子:", self.level_seed_input)
        
        self.level_type_combo = QComboBox()
        self.level_type_combo.addItems(["minecraft:normal", "minecraft:flat", "minecraft:large_biomes", "minecraft:amplified"])
        world_layout.addRow("世界类型:", self.level_type_combo)
        
        self.generate_structures_check = QCheckBox()
        self.generate_structures_check.setChecked(True)
        world_layout.addRow("生成结构:", self.generate_structures_check)
        
        self.allow_nether_check = QCheckBox()
        self.allow_nether_check.setChecked(True)
        world_layout.addRow("允许下界:", self.allow_nether_check)
        
        layout.addWidget(world_group)
        
        scroll.setWidget(content)
        self.basic_layout.addWidget(scroll)
    
    def setup_network_tab(self):
        """设置网络设置选项卡"""
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        layout = QVBoxLayout(content)
        
        # 网络配置
        network_group = QGroupBox("网络配置")
        network_layout = QFormLayout(network_group)
        
        self.server_port_input = QSpinBox()
        self.server_port_input.setRange(1, 65535)
        self.server_port_input.setValue(25565)
        network_layout.addRow("服务器端口:", self.server_port_input)
        
        self.server_ip_input = QLineEdit()
        self.server_ip_input.setPlaceholderText("留空绑定所有IP")
        network_layout.addRow("服务器IP:", self.server_ip_input)
        
        self.online_mode_check = QCheckBox()
        self.online_mode_check.setChecked(True)
        network_layout.addRow("在线模式:", self.online_mode_check)
        
        self.white_list_check = QCheckBox()
        network_layout.addRow("白名单:", self.white_list_check)
        
        self.enforce_whitelist_check = QCheckBox()
        network_layout.addRow("强制白名单:", self.enforce_whitelist_check)
        
        layout.addWidget(network_group)
        
        # 视图距离
        view_group = QGroupBox("视图和模拟距离")
        view_layout = QFormLayout(view_group)
        
        self.view_distance_input = QSpinBox()
        self.view_distance_input.setRange(3, 32)
        self.view_distance_input.setValue(10)
        view_layout.addRow("视图距离:", self.view_distance_input)
        
        self.simulation_distance_input = QSpinBox()
        self.simulation_distance_input.setRange(3, 32)
        self.simulation_distance_input.setValue(10)
        view_layout.addRow("模拟距离:", self.simulation_distance_input)
        
        layout.addWidget(view_group)
        
        scroll.setWidget(content)
        self.network_layout.addWidget(scroll)
    
    def setup_game_tab(self):
        """设置游戏设置选项卡"""
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        layout = QVBoxLayout(content)
        
        # 生物生成
        mobs_group = QGroupBox("生物生成")
        mobs_layout = QFormLayout(mobs_group)
        
        self.spawn_animals_check = QCheckBox()
        self.spawn_animals_check.setChecked(True)
        mobs_layout.addRow("生成动物:", self.spawn_animals_check)
        
        self.spawn_monsters_check = QCheckBox()
        self.spawn_monsters_check.setChecked(True)
        mobs_layout.addRow("生成怪物:", self.spawn_monsters_check)
        
        self.spawn_npcs_check = QCheckBox()
        self.spawn_npcs_check.setChecked(True)
        mobs_layout.addRow("生成村民:", self.spawn_npcs_check)
        
        layout.addWidget(mobs_group)
        
        # 玩家设置
        player_group = QGroupBox("玩家设置")
        player_layout = QFormLayout(player_group)
        
        self.player_idle_timeout_input = QSpinBox()
        self.player_idle_timeout_input.setRange(0, 10080)
        self.player_idle_timeout_input.setValue(0)
        self.player_idle_timeout_input.setSuffix(" 分钟 (0=禁用)")
        player_layout.addRow("玩家空闲超时:", self.player_idle_timeout_input)
        
        self.spawn_protection_input = QSpinBox()
        self.spawn_protection_input.setRange(0, 1000000)
        self.spawn_protection_input.setValue(16)
        self.spawn_protection_input.setSuffix(" 方块")
        player_layout.addRow("出生点保护:", self.spawn_protection_input)
        
        self.allow_flight_check = QCheckBox()
        player_layout.addRow("允许飞行:", self.allow_flight_check)
        
        layout.addWidget(player_group)
        
        scroll.setWidget(content)
        self.game_layout.addWidget(scroll)
    
    def setup_advanced_tab(self):
        """设置高级设置选项卡"""
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        layout = QVBoxLayout(content)
        
        # 命令和权限
        commands_group = QGroupBox("命令和权限")
        commands_layout = QFormLayout(commands_group)
        
        self.enable_command_block_check = QCheckBox()
        commands_layout.addRow("启用命令方块:", self.enable_command_block_check)
        
        self.function_permission_level_input = QSpinBox()
        self.function_permission_level_input.setRange(1, 4)
        self.function_permission_level_input.setValue(2)
        commands_layout.addRow("函数权限等级:", self.function_permission_level_input)
        
        self.op_permission_level_input = QSpinBox()
        self.op_permission_level_input.setRange(1, 4)
        self.op_permission_level_input.setValue(4)
        commands_layout.addRow("OP权限等级:", self.op_permission_level_input)
        
        layout.addWidget(commands_group)
        
        # 性能设置
        performance_group = QGroupBox("性能设置")
        performance_layout = QFormLayout(performance_group)
        
        self.max_tick_time_input = QSpinBox()
        self.max_tick_time_input.setRange(0, 1000000)
        self.max_tick_time_input.setValue(60000)
        self.max_tick_time_input.setSuffix(" 毫秒")
        performance_layout.addRow("最大tick时间:", self.max_tick_time_input)
        
        self.network_compression_threshold_input = QSpinBox()
        self.network_compression_threshold_input.setRange(-1, 1500)
        self.network_compression_threshold_input.setValue(256)
        performance_layout.addRow("网络压缩阈值:", self.network_compression_threshold_input)
        
        layout.addWidget(performance_group)
        
        # 其他设置
        other_group = QGroupBox("其他设置")
        other_layout = QFormLayout(other_group)
        
        self.enable_rcon_check = QCheckBox()
        other_layout.addRow("启用RCON:", self.enable_rcon_check)
        
        self.enable_query_check = QCheckBox()
        other_layout.addRow("启用查询:", self.enable_query_check)
        
        self.enforce_secure_profile_check = QCheckBox()
        self.enforce_secure_profile_check.setChecked(True)
        other_layout.addRow("强制安全配置文件:", self.enforce_secure_profile_check)
        
        layout.addWidget(other_group)
        
        scroll.setWidget(content)
        self.advanced_layout.addWidget(scroll)
    
    def load_properties(self):
        """加载服务器属性"""
        self.properties = self.config_manager.get_server_properties(self.server_name)
        self.original_properties = self.properties.copy()
        
        # 基本设置
        self.motd_input.setText(self.properties.get("motd", "A Minecraft Server"))
        self.max_players_input.setValue(int(self.properties.get("max-players", 20)))
        
        gamemode = self.properties.get("gamemode", "survival")
        index = self.gamemode_combo.findText(gamemode)
        if index >= 0:
            self.gamemode_combo.setCurrentIndex(index)
        
        self.force_gamemode_check.setChecked(self.properties.get("force-gamemode", "false").lower() == "true")
        
        difficulty = self.properties.get("difficulty", "easy")
        index = self.difficulty_combo.findText(difficulty)
        if index >= 0:
            self.difficulty_combo.setCurrentIndex(index)
        
        self.hardcore_check.setChecked(self.properties.get("hardcore", "false").lower() == "true")
        self.pvp_check.setChecked(self.properties.get("pvp", "true").lower() == "true")
        
        self.level_name_input.setText(self.properties.get("level-name", "world"))
        self.level_seed_input.setText(self.properties.get("level-seed", ""))
        
        level_type = self.properties.get("level-type", "minecraft:normal")
        index = self.level_type_combo.findText(level_type)
        if index >= 0:
            self.level_type_combo.setCurrentIndex(index)
        
        self.generate_structures_check.setChecked(self.properties.get("generate-structures", "true").lower() == "true")
        self.allow_nether_check.setChecked(self.properties.get("allow-nether", "true").lower() == "true")
        
        # 网络设置
        self.server_port_input.setValue(int(self.properties.get("server-port", 25565)))
        self.server_ip_input.setText(self.properties.get("server-ip", ""))
        self.online_mode_check.setChecked(self.properties.get("online-mode", "true").lower() == "true")
        self.white_list_check.setChecked(self.properties.get("white-list", "false").lower() == "true")
        self.enforce_whitelist_check.setChecked(self.properties.get("enforce-whitelist", "false").lower() == "true")
        
        self.view_distance_input.setValue(int(self.properties.get("view-distance", 10)))
        self.simulation_distance_input.setValue(int(self.properties.get("simulation-distance", 10)))
        
        # 游戏设置
        self.spawn_animals_check.setChecked(self.properties.get("spawn-animals", "true").lower() == "true")
        self.spawn_monsters_check.setChecked(self.properties.get("spawn-monsters", "true").lower() == "true")
        self.spawn_npcs_check.setChecked(self.properties.get("spawn-npcs", "true").lower() == "true")
        
        self.player_idle_timeout_input.setValue(int(self.properties.get("player-idle-timeout", 0)))
        self.spawn_protection_input.setValue(int(self.properties.get("spawn-protection", 16)))
        self.allow_flight_check.setChecked(self.properties.get("allow-flight", "false").lower() == "true")
        
        # 高级设置
        self.enable_command_block_check.setChecked(self.properties.get("enable-command-block", "false").lower() == "true")
        self.function_permission_level_input.setValue(int(self.properties.get("function-permission-level", 2)))
        self.op_permission_level_input.setValue(int(self.properties.get("op-permission-level", 4)))
        
        self.max_tick_time_input.setValue(int(self.properties.get("max-tick-time", 60000)))
        self.network_compression_threshold_input.setValue(int(self.properties.get("network-compression-threshold", 256)))
        
        self.enable_rcon_check.setChecked(self.properties.get("enable-rcon", "false").lower() == "true")
        self.enable_query_check.setChecked(self.properties.get("enable-query", "false").lower() == "true")
        self.enforce_secure_profile_check.setChecked(self.properties.get("enforce-secure-profile", "true").lower() == "true")
    
    def collect_properties(self):
        """收集所有属性"""
        properties = {}
        
        # 基本设置
        properties["motd"] = self.motd_input.text()
        properties["max-players"] = str(self.max_players_input.value())
        properties["gamemode"] = self.gamemode_combo.currentText()
        properties["force-gamemode"] = str(self.force_gamemode_check.isChecked()).lower()
        properties["difficulty"] = self.difficulty_combo.currentText()
        properties["hardcore"] = str(self.hardcore_check.isChecked()).lower()
        properties["pvp"] = str(self.pvp_check.isChecked()).lower()
        properties["level-name"] = self.level_name_input.text()
        properties["level-seed"] = self.level_seed_input.text()
        properties["level-type"] = self.level_type_combo.currentText()
        properties["generate-structures"] = str(self.generate_structures_check.isChecked()).lower()
        properties["allow-nether"] = str(self.allow_nether_check.isChecked()).lower()
        
        # 网络设置
        properties["server-port"] = str(self.server_port_input.value())
        properties["server-ip"] = self.server_ip_input.text()
        properties["online-mode"] = str(self.online_mode_check.isChecked()).lower()
        properties["white-list"] = str(self.white_list_check.isChecked()).lower()
        properties["enforce-whitelist"] = str(self.enforce_whitelist_check.isChecked()).lower()
        properties["view-distance"] = str(self.view_distance_input.value())
        properties["simulation-distance"] = str(self.simulation_distance_input.value())
        
        # 游戏设置
        properties["spawn-animals"] = str(self.spawn_animals_check.isChecked()).lower()
        properties["spawn-monsters"] = str(self.spawn_monsters_check.isChecked()).lower()
        properties["spawn-npcs"] = str(self.spawn_npcs_check.isChecked()).lower()
        properties["player-idle-timeout"] = str(self.player_idle_timeout_input.value())
        properties["spawn-protection"] = str(self.spawn_protection_input.value())
        properties["allow-flight"] = str(self.allow_flight_check.isChecked()).lower()
        
        # 高级设置
        properties["enable-command-block"] = str(self.enable_command_block_check.isChecked()).lower()
        properties["function-permission-level"] = str(self.function_permission_level_input.value())
        properties["op-permission-level"] = str(self.op_permission_level_input.value())
        properties["max-tick-time"] = str(self.max_tick_time_input.value())
        properties["network-compression-threshold"] = str(self.network_compression_threshold_input.value())
        properties["enable-rcon"] = str(self.enable_rcon_check.isChecked()).lower()
        properties["enable-query"] = str(self.enable_query_check.isChecked()).lower()
        properties["enforce-secure-profile"] = str(self.enforce_secure_profile_check.isChecked()).lower()
        
        return properties
    
    def save_properties(self):
        """保存属性"""
        try:
            properties = self.collect_properties()
            
            if self.config_manager.configure_server_properties(self.server_name, properties):
                QMessageBox.information(self, "成功", "服务器配置已保存")
                self.accept()
            else:
                QMessageBox.critical(self, "错误", "保存配置失败")
        
        except Exception as e:
            logger.error(f"保存配置时发生错误: {e}")
            QMessageBox.critical(self, "错误", f"保存配置时发生错误: {str(e)}")
    
    def reset_to_default(self):
        """重置为默认值"""
        reply = QMessageBox.question(
            self,
            "确认重置",
            "确定要重置所有设置为默认值吗？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            self.properties = self.config_manager.get_default_server_properties()
            self.load_properties()