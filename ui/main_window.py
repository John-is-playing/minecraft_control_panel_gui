import os
import logging
from PyQt6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                             QPushButton, QListWidget, QTabWidget, QTextEdit,
                             QLineEdit, QSplitter, QLabel, QMessageBox, QProgressBar,
                             QGroupBox, QFormLayout, QComboBox, QSpinBox, QCheckBox,
                             QMenu, QToolBar, QSystemTrayIcon, QApplication,
                             QDialog, QDialogButtonBox, QScrollArea)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt6.QtGui import QIcon, QFont, QAction

from ui.dialogs.install_server_dialog import InstallServerDialog
from ui.dialogs.configure_server_dialog import ConfigureServerDialog
from ui.dialogs.set_java_dialog import SetJavaDialog
from ui.widgets.console_widget import ConsoleWidget
from ui.widgets.cpu_monitor_widget import CPUMonitorWidget
from core.cpu_monitor_manager import CPUMonitorManager

logger = logging.getLogger(__name__)

class EULADialog(QDialog):
    def __init__(self, server_name, eula_content, parent=None):
        super().__init__(parent)
        self.server_name = server_name
        self.eula_content = eula_content
        self.init_ui()
    
    def init_ui(self):
        """初始化UI"""
        self.setWindowTitle(f"Minecraft EULA 确认 - {self.server_name}")
        self.setModal(True)
        self.resize(600, 500)
        
        layout = QVBoxLayout(self)
        
        # 标题
        title_label = QLabel("Minecraft 最终用户许可协议 (EULA)")
        title_label.setFont(QFont("Arial", 14, QFont.Bold))
        layout.addWidget(title_label)
        
        # EULA内容区域
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        
        eula_content_widget = QWidget()
        eula_layout = QVBoxLayout(eula_content_widget)
        
        eula_text = QTextEdit()
        eula_text.setHtml(self.eula_content)
        eula_text.setReadOnly(True)
        eula_text.setFont(QFont("Arial", 10))
        eula_layout.addWidget(eula_text)
        
        scroll_area.setWidget(eula_content_widget)
        layout.addWidget(scroll_area)
        
        # 确认复选框
        self.accept_checkbox = QCheckBox("我已阅读、理解并同意遵守 Minecraft 最终用户许可协议")
        layout.addWidget(self.accept_checkbox)
        
        # 按钮
        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        
        # 初始时OK按钮禁用
        ok_button = button_box.button(QDialogButtonBox.StandardButton.Ok)
        ok_button.setEnabled(False)
        self.accept_checkbox.toggled.connect(ok_button.setEnabled)
        
        layout.addWidget(button_box)
    
    def is_accepted(self):
        """返回用户是否接受了EULA"""
        return self.accept_checkbox.isChecked()

class MainWindow(QMainWindow):
    def __init__(self, version_manager, java_manager, server_controller, config_manager, backup_manager):
        super().__init__()
        self.version_manager = version_manager
        self.java_manager = java_manager
        self.server_controller = server_controller
        self.config_manager = config_manager
        self.backup_manager = backup_manager
        
        # 初始化CPU监控管理器 (将在后面与监控组件共享)
        
        # 连接信号
        self.server_controller.server_output.connect(self.on_server_output)
        self.server_controller.server_state_changed.connect(self.on_server_state_changed)
        self.server_controller.eula_acceptance_required.connect(self.on_eula_acceptance_required)
        
        # 实时更新计时器
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.update_server_info_real_time)
        self.update_timer.start(1000)  # 每秒更新一次
        
        self.pending_server_start = None  # 等待EULA确认的服务器
        
        self.init_ui()
        self.refresh_server_list()
    
    def init_ui(self):
        """初始化UI"""
        self.setWindowTitle("Minecraft 服务器控制面板")
        self.setGeometry(100, 100, 1200, 800)
        
        # 设置应用图标
        if os.path.exists("resources/icons/app_icon.png"):
            self.setWindowIcon(QIcon("resources/icons/app_icon.png"))
        
        # 创建中心部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 创建主布局
        main_layout = QHBoxLayout(central_widget)
        
        # 创建左侧服务器列表区域
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        
        # 服务器列表标题和按钮
        server_header_layout = QHBoxLayout()
        server_label = QLabel("服务器列表")
        server_label.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        server_header_layout.addWidget(server_label)
        server_header_layout.addStretch()
        
        self.refresh_btn = QPushButton("刷新")
        self.refresh_btn.clicked.connect(self.refresh_server_list)
        server_header_layout.addWidget(self.refresh_btn)
        
        self.install_btn = QPushButton("安装服务器")
        self.install_btn.clicked.connect(self.show_install_dialog)
        server_header_layout.addWidget(self.install_btn)
        
        left_layout.addLayout(server_header_layout)
        
        # 服务器列表
        self.server_list = QListWidget()
        self.server_list.currentItemChanged.connect(self.on_server_selected)
        left_layout.addWidget(self.server_list)
        
        control_layout = QHBoxLayout()
    
        self.start_btn = QPushButton("启动")
        self.start_btn.clicked.connect(self.start_selected_server)
        control_layout.addWidget(self.start_btn)
        
        self.stop_btn = QPushButton("停止")
        self.stop_btn.clicked.connect(self.stop_selected_server)
        control_layout.addWidget(self.stop_btn)
        
        self.force_stop_btn = QPushButton("强制停止")
        self.force_stop_btn.clicked.connect(self.force_stop_selected_server)
        self.force_stop_btn.setStyleSheet("background-color: #ff6b6b; color: white;")
        control_layout.addWidget(self.force_stop_btn)
        
        self.restart_btn = QPushButton("重启")
        self.restart_btn.clicked.connect(self.restart_selected_server)
        control_layout.addWidget(self.restart_btn)
        
        left_layout.addLayout(control_layout)
        
        # 服务器信息 - 增强显示
        info_group = QGroupBox("服务器信息 - 实时更新")
        info_layout = QFormLayout(info_group)
        
        self.server_status_label = QLabel("未知")
        info_layout.addRow("状态:", self.server_status_label)
        
        self.server_uptime_label = QLabel("未知")
        info_layout.addRow("运行时间:", self.server_uptime_label)
        
        self.server_java_label = QLabel("未知")
        info_layout.addRow("Java版本:", self.server_java_label)
        
        self.server_memory_label = QLabel("未知")
        info_layout.addRow("内存使用:", self.server_memory_label)
        
        self.server_players_label = QLabel("未知")
        info_layout.addRow("在线玩家:", self.server_players_label)
        
        # 添加性能监控
        self.performance_label = QLabel("就绪")
        self.performance_label.setStyleSheet("color: green;")
        info_layout.addRow("性能状态:", self.performance_label)
        
        left_layout.addWidget(info_group)
        
        # 服务器管理按钮
        manage_layout = QVBoxLayout()
        
        self.configure_btn = QPushButton("配置服务器")
        self.configure_btn.clicked.connect(self.show_configure_dialog)
        manage_layout.addWidget(self.configure_btn)
        
        self.set_java_btn = QPushButton("设置Java版本")
        self.set_java_btn.clicked.connect(self.show_set_java_dialog)
        manage_layout.addWidget(self.set_java_btn)
        
        self.delete_btn = QPushButton("删除服务器")
        self.delete_btn.clicked.connect(self.delete_selected_server)
        manage_layout.addWidget(self.delete_btn)
        
        left_layout.addLayout(manage_layout)
        
        left_layout.addStretch()
        
        # 创建右侧选项卡区域
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        
        # 创建选项卡控件
        self.tab_widget = QTabWidget()
        
        # 创建控制台选项卡
        console_tab = QWidget()
        console_layout = QVBoxLayout(console_tab)
        
        # 控制台标题
        console_label = QLabel("服务器控制台")
        console_label.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        console_layout.addWidget(console_label)
        
        # 控制台输出
        self.console_widget = ConsoleWidget()
        console_layout.addWidget(self.console_widget)
        
        # 命令输入区域
        command_layout = QHBoxLayout()
        
        self.command_input = QLineEdit()
        self.command_input.setPlaceholderText("输入服务器命令...")
        self.command_input.returnPressed.connect(self.send_command)
        command_layout.addWidget(self.command_input)
        
        self.send_btn = QPushButton("发送")
        self.send_btn.clicked.connect(self.send_command)
        command_layout.addWidget(self.send_btn)
        
        console_layout.addLayout(command_layout)
        
        # 添加控制台选项卡
        self.tab_widget.addTab(console_tab, "控制台")
        
        # 创建并添加CPU监控选项卡
        self.cpu_monitor_widget = CPUMonitorWidget()
        self.tab_widget.addTab(self.cpu_monitor_widget, "CPU监控")
        
        # 共享CPU监控管理器实例
        self.cpu_monitor_manager = self.cpu_monitor_widget.cpu_monitor_manager
        
        # 添加到右侧布局
        right_layout.addWidget(self.tab_widget)
        
        # 使用分割器
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(left_widget)
        splitter.addWidget(right_widget)
        splitter.setSizes([300, 700])
        
        main_layout.addWidget(splitter)
        
        # 创建菜单栏
        self.create_menus()
        
        # 创建工具栏
        self.create_toolbar()
        
        # 初始化状态
        self.current_server = None
        self.update_control_buttons()
        
        # CPU监控已经通过CPU监控组件启动
    
    def on_eula_acceptance_required(self, server_name, eula_content):
        """处理EULA确认请求"""
        self.pending_server_start = server_name
        
        dialog = EULADialog(server_name, eula_content, self)
        result = dialog.exec()
        
        if result == QDialog.accepted and dialog.is_accepted():
            # 用户接受了EULA
            if self.server_controller.accept_eula(server_name, True):
                QMessageBox.information(self, "EULA已接受", f"已为服务器 {server_name} 接受Minecraft EULA")
                # 重新尝试启动服务器
                if server_name == self.pending_server_start:
                    self._start_server_after_eula(server_name)
            else:
                QMessageBox.critical(self, "错误", "接受EULA失败")
        else:
            # 用户拒绝了EULA
            self.server_controller.accept_eula(server_name, False)
            QMessageBox.warning(self, "EULA未接受", "必须接受Minecraft EULA才能启动服务器")
        
        self.pending_server_start = None
    
    def _start_server_after_eula(self, server_name):
        """在EULA接受后启动服务器"""
        # 获取Java版本并让用户选择
        java_versions = self.java_manager.list_java_versions()
        if not java_versions:
            QMessageBox.warning(self, "警告", "未检测到Java环境，请先安装Java")
            return
        
        # 检查默认Java是否可用
        default_java_path = self.java_manager.get_default_java_path()
        if self.java_manager.is_java_available(default_java_path):
            # 使用默认Java启动
            self.server_controller.start_server(server_name, default_java_path)
        else:
            # 显示Java选择对话框
            self.show_java_selection_dialog()
    
    def update_server_info_real_time(self):
        """实时更新服务器信息"""
        if not self.current_server:
            return
        
        status = self.server_controller.get_server_status(self.current_server)
        self.update_control_buttons()
        
        # 更新状态标签
        if status["status"] == "running":
            self.server_status_label.setText("🟢 运行中")
            self.server_status_label.setStyleSheet("color: green; font-weight: bold;")
            
            # 更新运行时间
            self.server_uptime_label.setText(status.get("uptime", "未知"))
            
            # 更新Java信息
            java_path = status.get("java_path", "未知")
            if java_path:
                java_name = os.path.basename(os.path.dirname(os.path.dirname(java_path)))
                self.server_java_label.setText(f"{java_name}")
            else:
                self.server_java_label.setText("未知")
            
            # 更新内存使用
            self.server_memory_label.setText(status.get("memory", "未知"))
            
            # 更新玩家信息
            self.server_players_label.setText(status.get("players", "0/0"))
            
            # 性能状态监控
            memory_usage = status.get("memory", "0MB")
            if "MB" in memory_usage:
                try:
                    mem_value = float(memory_usage.replace("MB", ""))
                    if mem_value > 4000:
                        self.performance_label.setText("⚠️ 高内存使用")
                        self.performance_label.setStyleSheet("color: orange; font-weight: bold;")
                    elif mem_value > 2000:
                        self.performance_label.setText("🔵 正常")
                        self.performance_label.setStyleSheet("color: blue;")
                    else:
                        self.performance_label.setText("✅ 良好")
                        self.performance_label.setStyleSheet("color: green;")
                except ValueError:
                    self.performance_label.setText("就绪")
                    self.performance_label.setStyleSheet("color: green;")
            
            # 获取进程ID并设置到CPU监控管理器
            process_id = status.get("process_id")
            if process_id and hasattr(self, 'cpu_monitor_manager') and self.cpu_monitor_manager:
                try:
                    # 设置进程ID到CPU监控管理器，监控特定进程
                    self.cpu_monitor_manager.set_process_id(process_id)
                except Exception as e:
                    logger.error(f"设置CPU监控进程ID时出错: {e}")
        else:
            self.server_status_label.setText("🔴 已停止")
            self.server_status_label.setStyleSheet("color: red; font-weight: bold;")
            self.server_uptime_label.setText("00:00:00")
            self.server_java_label.setText("未知")
            self.server_memory_label.setText("0MB")
            self.server_players_label.setText("0/0")
            self.performance_label.setText("就绪")
            self.performance_label.setStyleSheet("color: green;")
            
            # 服务器停止时，清除进程ID监控
            if hasattr(self, 'cpu_monitor_manager') and self.cpu_monitor_manager:
                try:
                    self.cpu_monitor_manager.set_process_id(None)
                except Exception as e:
                    logger.error(f"清除CPU监控进程ID时出错: {e}")
    
    def start_selected_server(self):
        """启动选中的服务器"""
        if not self.current_server:
            return
        
        # 直接调用启动，EULA检查会在server_controller中处理
        java_versions = self.java_manager.list_java_versions()
        if not java_versions:
            QMessageBox.warning(self, "警告", "未检测到Java环境，请先安装Java")
            return
        
        # 检查默认Java是否可用
        default_java_path = self.java_manager.get_default_java_path()
        if self.java_manager.is_java_available(default_java_path):
            # 使用默认Java启动
            self.server_controller.start_server(self.current_server, default_java_path)
        else:
            # 显示Java选择对话框
            self.show_java_selection_dialog()

    # 其他方法保持不变...
    def create_menus(self):
        """创建菜单栏"""
        menubar = self.menuBar()
        
        # 文件菜单
        file_menu = menubar.addMenu('文件')
        
        exit_action = QAction('退出', self)
        exit_action.setShortcut('Ctrl+Q')
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # 服务器菜单
        server_menu = menubar.addMenu('服务器')
        
        install_action = QAction('安装新服务器', self)
        install_action.triggered.connect(self.show_install_dialog)
        server_menu.addAction(install_action)
        
        refresh_action = QAction('刷新服务器列表', self)
        refresh_action.triggered.connect(self.refresh_server_list)
        server_menu.addAction(refresh_action)
        
        server_menu.addSeparator()
        
        # 新增的服务器配置菜单
        edit_properties_action = QAction('编辑服务器配置', self)
        edit_properties_action.triggered.connect(self.show_edit_properties_dialog)
        server_menu.addAction(edit_properties_action)
        
        server_settings_action = QAction('服务器设置', self)
        server_settings_action.triggered.connect(self.show_server_settings_dialog)
        server_menu.addAction(server_settings_action)
        
        file_editor_action = QAction('文件编辑器', self)
        file_editor_action.triggered.connect(self.show_file_editor)
        server_menu.addAction(file_editor_action)
        
        backup_action = QAction('备份管理', self)
        backup_action.triggered.connect(self.show_backup_dialog)
        server_menu.addAction(backup_action)
        
        server_menu.addSeparator()
        
        java_management_action = QAction('Java版本管理', self)
        java_management_action.triggered.connect(self.show_java_management)
        server_menu.addAction(java_management_action)
        
        view_logs_action = QAction('查看服务器日志', self)
        view_logs_action.triggered.connect(self.show_server_logs)
        server_menu.addAction(view_logs_action)
        
        troubleshooting_action = QAction('问题解决向导', self)
        troubleshooting_action.triggered.connect(self.show_troubleshooting_wizard)
        server_menu.addAction(troubleshooting_action)
        
        # 工具菜单
        tools_menu = menubar.addMenu('工具')
        
        java_check_action = QAction('Java安装检查', self)
        java_check_action.triggered.connect(self.show_java_help)
        tools_menu.addAction(java_check_action)
        
        add_java_action = QAction('手动添加Java', self)
        add_java_action.triggered.connect(self.show_add_java_dialog)
        tools_menu.addAction(add_java_action)
        
        server_test_action = QAction('服务器启动测试', self)
        server_test_action.triggered.connect(self.show_server_test)
        tools_menu.addAction(server_test_action)
        
        # 帮助菜单
        help_menu = menubar.addMenu('帮助')
        
        about_action = QAction('关于', self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)

    def show_server_settings_dialog(self):
        """显示服务器设置对话框"""
        if not self.current_server:
            QMessageBox.warning(self, "警告", "请先选择一个服务器")
            return
        
        from ui.dialogs.server_settings_dialog import ServerSettingsDialog
        dialog = ServerSettingsDialog(self.current_server, self.server_controller.settings_manager, self)
        dialog.exec()

    def show_file_editor(self):
        """显示文件编辑器"""
        if not self.current_server:
            QMessageBox.warning(self, "警告", "请先选择一个服务器")
            return
        
        from ui.dialogs.file_editor_dialog import FileEditorDialog
        dialog = FileEditorDialog(self.current_server, self.server_controller.base_path, self)
        dialog.exec()

    def stop_selected_server(self):
        """停止选中的服务器"""
        if not self.current_server:
            return
        
        # 获取停止命令
        stop_command = self.server_controller.settings_manager.get_stop_command(self.current_server)
        
        reply = QMessageBox.question(
            self,
            "确认停止",
            f"确定要停止服务器 '{self.current_server}' 吗？\n将使用停止命令: {stop_command}",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            self.server_controller.stop_server(self.current_server)

    def force_stop_selected_server(self):
        """强制停止选中的服务器"""
        if not self.current_server:
            return
        
        reply = QMessageBox.warning(
            self,
            "确认强制停止",
            f"确定要强制停止服务器 '{self.current_server}' 吗？\n这可能会导致数据丢失！",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            self.server_controller.force_stop_server(self.current_server)

    def show_troubleshooting_wizard(self):
        """显示问题解决向导"""
        if not self.current_server:
            QMessageBox.warning(self, "警告", "请先选择一个服务器")
            return
        
        from ui.dialogs.troubleshooting_wizard import TroubleshootingWizard
        wizard = TroubleshootingWizard(
            self.current_server, 
            self.server_controller, 
            self.version_manager, 
            self
        )
        wizard.exec()

    def show_server_test(self):
        """显示服务器启动测试"""
        if not self.current_server:
            QMessageBox.warning(self, "警告", "请先选择一个服务器")
            return
        
        from utils.server_tester import ServerTester
        from PyQt6.QtWidgets import QDialog, QVBoxLayout, QTextEdit, QPushButton, QHBoxLayout
        from PyQt6.QtGui import QFont
        
        class ServerTestDialog(QDialog):
            def __init__(self, server_name, base_path, parent=None):
                super().__init__(parent)
                self.server_name = server_name
                self.base_path = base_path
                self.init_ui()
                self.run_test()
            
            def init_ui(self):
                """初始化UI"""
                self.setWindowTitle(f"服务器启动测试 - {self.server_name}")
                self.setModal(True)
                self.resize(600, 400)
                
                layout = QVBoxLayout(self)
                
                # 测试结果
                self.test_output = QTextEdit()
                self.test_output.setReadOnly(True)
                self.test_output.setFont(QFont("Consolas", 9))
                layout.addWidget(self.test_output)
                
                # 按钮
                button_layout = QHBoxLayout()
                
                self.refresh_btn = QPushButton("重新测试")
                self.refresh_btn.clicked.connect(self.run_test)
                button_layout.addWidget(self.refresh_btn)
                
                button_layout.addStretch()
                
                self.close_btn = QPushButton("关闭")
                self.close_btn.clicked.connect(self.accept)
                button_layout.addWidget(self.close_btn)
                
                layout.addLayout(button_layout)
            
            def run_test(self):
                """运行测试"""
                self.test_output.clear()
                diagnostics = ServerTester.diagnose_startup_issue(self.server_name, self.base_path)
                
                for line in diagnostics:
                    self.test_output.append(line)
        
        dialog = ServerTestDialog(self.current_server, self.server_controller.base_path, self)
        dialog.exec()

    def show_edit_properties_dialog(self):
        """显示编辑服务器配置对话框"""
        if not self.current_server:
            QMessageBox.warning(self, "警告", "请先选择一个服务器")
            return
        
        from ui.dialogs.edit_server_properties_dialog import EditServerPropertiesDialog
        dialog = EditServerPropertiesDialog(self.current_server, self.config_manager, self)
        dialog.exec()

    def show_backup_dialog(self):
        """显示备份管理对话框"""
        if not self.current_server:
            QMessageBox.warning(self, "警告", "请先选择一个服务器")
            return
        
        from ui.dialogs.backup_manager_dialog import BackupManagerDialog
        dialog = BackupManagerDialog(self.current_server, self.backup_manager, self)
        dialog.exec()

    def show_server_logs(self):
        """显示服务器日志"""
        if not self.current_server:
            QMessageBox.warning(self, "警告", "请先选择一个服务器")
            return
        
        from ui.dialogs.view_logs_dialog import ViewLogsDialog
        dialog = ViewLogsDialog(self.current_server, self.server_controller.base_path, self)
        dialog.exec()

    def show_java_management(self):
        """显示Java版本管理"""
        if not self.current_server:
            QMessageBox.warning(self, "警告", "请先选择一个服务器")
            return
        
        dialog = SetJavaDialog(self.current_server, self.java_manager, self)
        dialog.exec()

    def show_add_java_dialog(self):
        """显示手动添加Java对话框"""
        from ui.dialogs.add_java_dialog import AddJavaDialog
        dialog = AddJavaDialog(self.java_manager, self)
        if dialog.exec() == AddJavaDialog.accepted:
            # 刷新Java版本列表
            QMessageBox.information(self, "成功", "Java版本已添加")

    def show_java_help(self):
        """显示Java安装帮助"""
        from utils.java_checker import JavaChecker
        JavaChecker.show_java_help_dialog(self)
        
    def create_toolbar(self):
        """创建工具栏"""
        toolbar = self.addToolBar('主工具栏')
        
        if os.path.exists("resources/icons/refresh_icon.png"):
            refresh_action = QAction(QIcon("resources/icons/refresh_icon.png"), '刷新', self)
        else:
            refresh_action = QAction('刷新', self)
        refresh_action.triggered.connect(self.refresh_server_list)
        toolbar.addAction(refresh_action)
        
        toolbar.addSeparator()
        
        if os.path.exists("resources/icons/start_icon.png"):
            start_action = QAction(QIcon("resources/icons/start_icon.png"), '启动服务器', self)
        else:
            start_action = QAction('启动', self)
        start_action.triggered.connect(self.start_selected_server)
        toolbar.addAction(start_action)
        
        if os.path.exists("resources/icons/stop_icon.png"):
            stop_action = QAction(QIcon("resources/icons/stop_icon.png"), '停止服务器', self)
        else:
            stop_action = QAction('停止', self)
        stop_action.triggered.connect(self.stop_selected_server)
        toolbar.addAction(stop_action)
        
        if os.path.exists("resources/icons/restart_icon.png"):
            restart_action = QAction(QIcon("resources/icons/restart_icon.png"), '重启服务器', self)
        else:
            restart_action = QAction('重启', self)
        restart_action.triggered.connect(self.restart_selected_server)
        toolbar.addAction(restart_action)
    
    def refresh_server_list(self):
        """刷新服务器列表"""
        self.server_list.clear()
        servers = self.version_manager.list_installed_versions()
        
        for server in servers:
            self.server_list.addItem(server)
        
        if servers and not self.current_server:
            self.server_list.setCurrentRow(0)
        
        logger.info("已刷新服务器列表")
    
    def on_server_selected(self, current, previous):
        """当选择服务器时"""
        if current:
            self.current_server = current.text()
            self.update_server_info_real_time()  # 立即更新信息
            self.console_widget.clear()
            self.console_widget.append_output(f"已选择服务器: {self.current_server}")
        else:
            self.current_server = None
        
        self.update_control_buttons()
    
    def update_server_info(self):
        """更新服务器信息（兼容旧方法）"""
        self.update_server_info_real_time()
    
    def update_control_buttons(self):
        """更新控制按钮状态"""
        has_selection = self.current_server is not None
        
        self.start_btn.setEnabled(has_selection)
        self.stop_btn.setEnabled(has_selection)
        self.restart_btn.setEnabled(has_selection)
        self.configure_btn.setEnabled(has_selection)
        self.set_java_btn.setEnabled(has_selection)
        self.delete_btn.setEnabled(has_selection)
        self.send_btn.setEnabled(has_selection)
        self.command_input.setEnabled(has_selection)
        
        if has_selection:
            status = self.server_controller.get_server_status(self.current_server)
            is_running = status["status"] == "running"
            
            self.start_btn.setEnabled(not is_running)
            self.stop_btn.setEnabled(is_running)
            self.restart_btn.setEnabled(is_running)
    
    def show_install_dialog(self):
        """显示安装服务器对话框"""
        dialog = InstallServerDialog(self.version_manager, self.config_manager, self)
        if dialog.exec() == InstallServerDialog.accepted:
            server_name, version_id = dialog.get_selected_server()
            self.refresh_server_list()
            # 选择新安装的服务器
            items = self.server_list.findItems(server_name, Qt.MatchExactly)
            if items:
                self.server_list.setCurrentItem(items[0])
    
    def install_server(self, server_name, version_id):
        """安装服务器"""
        # 显示进度对话框
        progress_dialog = QMessageBox(self)
        progress_dialog.setWindowTitle("安装服务器")
        progress_dialog.setText(f"正在安装服务器 {server_name}...")
        progress_dialog.setStandardButtons(QMessageBox.StandardButton.Cancel)
        progress_dialog.show()
        
        # 在后台线程中安装
        def do_install():
            success, message = self.version_manager.install_version(version_id, server_name)
            if success:
                # 自动接受EULA - 现在改为手动确认
                # self.config_manager.configure_eula(server_name, True)
                pass
            
            progress_dialog.accept()
            
            if success:
                QMessageBox.information(self, "安装成功", f"服务器 {server_name} 安装完成")
                self.refresh_server_list()
            else:
                QMessageBox.critical(self, "安装失败", f"安装失败: {message}")
        
        import threading
        thread = threading.Thread(target=do_install)
        thread.daemon = True
        thread.start()
    
    def on_server_output(self, server_name, output):
        """处理服务器输出"""
        if server_name == self.current_server:
            self.console_widget.append_output(output)
    
    def on_server_state_changed(self, server_name, state):
        """处理服务器状态变化"""
        if server_name == self.current_server:
            self.update_control_buttons()
            if state == "running":
                # 服务器启动成功，获取进程ID并设置到CPU监控器
                process_id = self.server_controller.get_server_process_id(server_name)
                if process_id:
                    self.console_widget.append_output(f"服务器 {server_name} 进程ID: {process_id}")
                    # 设置CPU监控器监控特定进程
                    self.cpu_monitor_manager.set_process_id(process_id)
                    self.console_widget.append_output(f"已设置CPU监控器监控服务器进程")
            elif state == "stopped":
                self.console_widget.append_output(f"服务器 {server_name} 已停止")
                # 清除进程ID，恢复监控总体CPU
                self.cpu_monitor_manager.set_process_id(None)
                # 重置进程监控显示
                if hasattr(self, 'cpu_monitor_widget'):
                    self.cpu_monitor_widget.reset_process_monitoring()
        self.update_control_buttons()
    
    def send_command(self):
        """发送命令到服务器"""
        if not self.current_server:
            return
        
        command = self.command_input.text().strip()
        if command:
            if self.server_controller.send_command(self.current_server, command):
                self.command_input.clear()
            else:
                QMessageBox.warning(self, "发送失败", "无法发送命令到服务器")
    
    def delete_selected_server(self):
        """删除选中的服务器"""
        if not self.current_server:
            return
        
        reply = QMessageBox.question(
            self,
            "确认删除",
            f"确定要删除服务器 '{self.current_server}' 吗？\n这将删除所有服务器文件！",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            if self.version_manager.delete_version(self.current_server):
                QMessageBox.information(self, "成功", f"服务器 {self.current_server} 已删除")
                self.current_server = None
                self.refresh_server_list()
            else:
                QMessageBox.critical(self, "错误", "删除服务器失败")
    
    def show_configure_dialog(self):
        """显示配置服务器对话框"""
        if not self.current_server:
            return
        
        dialog = ConfigureServerDialog(self.current_server, self.config_manager, self)
        dialog.exec()
    
    def show_set_java_dialog(self):
        """显示设置Java对话框"""
        if not self.current_server:
            return
        
        dialog = SetJavaDialog(self.current_server, self.java_manager, self)
        dialog.exec()
    
    def restart_selected_server(self):
        """重启选中的服务器"""
        if not self.current_server:
            return
        
        if self.server_controller.restart_server(self.current_server):
            self.console_widget.append_output(f"正在重启服务器 {self.current_server}...")
        else:
            QMessageBox.critical(self, "错误", "重启服务器失败")
    
    def show_java_selection_dialog(self):
        """显示Java选择对话框"""
        from PyQt6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QLabel, QComboBox, QPushButton, QMessageBox
        
        dialog = QDialog(self)
        dialog.setWindowTitle("选择Java版本")
        dialog.setModal(True)
        dialog.resize(400, 150)
        
        layout = QVBoxLayout(dialog)
        
        layout.addWidget(QLabel("检测到多个Java版本，请选择一个来启动服务器:"))
        
        java_combo = QComboBox()
        java_versions = self.java_manager.list_java_versions()
        
        for key, info in java_versions.items():
            display_text = info.get("display_name", f"{info['name']} ({info['version']})")
            java_combo.addItem(display_text, key)
        
        layout.addWidget(java_combo)
        
        # 按钮布局
        button_layout = QHBoxLayout()
        
        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(dialog.reject)
        button_layout.addWidget(cancel_btn)
        
        ok_btn = QPushButton("启动")
        def start_with_selected_java():
            selected_key = java_combo.currentData()
            java_info = java_versions[selected_key]
            java_path = java_info["path"]
            
            if self.java_manager.is_java_available(java_path):
                self.server_controller.start_server(self.current_server, java_path)
                dialog.accept()
            else:
                QMessageBox.warning(dialog, "警告", f"选择的Java路径不可用: {java_path}")
        
        ok_btn.clicked.connect(start_with_selected_java)
        button_layout.addWidget(ok_btn)
        
        layout.addLayout(button_layout)
        
        dialog.exec()
    
    def show_about(self):
        """显示关于对话框"""
        QMessageBox.about(self, "关于", 
                         "Minecraft 服务器控制面板\n\n"
                         "版本: 1.0\n"
                         "作者: Minecraft Control Panel Team\n\n"
                         "一个功能强大的Minecraft服务器管理工具")

    def closeEvent(self, event):
        """
        处理窗口关闭事件
        确保所有资源被正确释放，特别是CPU监控线程
        """
        # 停止更新计时器
        if hasattr(self, 'update_timer'):
            self.update_timer.stop()
        
        # 关闭CPU监控管理器
        if hasattr(self, 'cpu_monitor_manager') and self.cpu_monitor_manager:
            try:
                # 调用shutdown方法安全关闭监控线程
                self.cpu_monitor_manager.shutdown()
            except Exception as e:
                logger.warning(f"关闭CPU监控管理器时出错: {e}")
        
        # 接受关闭事件
        event.accept()