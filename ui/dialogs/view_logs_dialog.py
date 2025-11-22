import os
import glob
from datetime import datetime
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
                             QTextEdit, QPushButton, QComboBox, QFileDialog,
                             QMessageBox, QSplitter, QListWidget, QWidget)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QTextCursor
import logging

logger = logging.getLogger(__name__)

class ViewLogsDialog(QDialog):
    def __init__(self, server_name, base_path="./data/servers", parent=None):
        super().__init__(parent)
        self.server_name = server_name
        self.base_path = base_path
        self.server_path = os.path.join(base_path, server_name)
        self.logs_path = os.path.join(self.server_path, "logs")
        self.init_ui()
        self.load_log_files()
    
    def init_ui(self):
        """初始化UI"""
        self.setWindowTitle(f"服务器日志 - {self.server_name}")
        self.setModal(False)  # 非模态对话框，可以同时操作其他窗口
        self.resize(800, 600)
        
        layout = QVBoxLayout(self)
        
        # 标题和刷新按钮
        header_layout = QHBoxLayout()
        header_layout.addWidget(QLabel(f"服务器日志: {self.server_name}"))
        header_layout.addStretch()
        
        self.refresh_btn = QPushButton("刷新")
        self.refresh_btn.clicked.connect(self.load_log_files)
        header_layout.addWidget(self.refresh_btn)
        
        self.export_btn = QPushButton("导出日志")
        self.export_btn.clicked.connect(self.export_logs)
        header_layout.addWidget(self.export_btn)
        
        layout.addLayout(header_layout)
        
        # 创建分割器
        splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # 日志文件列表
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        
        left_layout.addWidget(QLabel("日志文件:"))
        
        self.log_files_list = QListWidget()
        self.log_files_list.currentItemChanged.connect(self.on_log_file_selected)
        left_layout.addWidget(self.log_files_list)
        
        splitter.addWidget(left_widget)
        
        # 日志内容显示
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        
        right_layout.addWidget(QLabel("日志内容:"))
        
        self.log_content = QTextEdit()
        self.log_content.setReadOnly(True)
        self.log_content.setFont(QFont("Consolas", 9))
        self.log_content.setStyleSheet("background-color: #1e1e1e; color: #ffffff;")
        right_layout.addWidget(self.log_content)
        
        # 日志控制按钮
        control_layout = QHBoxLayout()
        
        self.clear_btn = QPushButton("清空显示")
        self.clear_btn.clicked.connect(self.clear_log_display)
        control_layout.addWidget(self.clear_btn)
        
        self.wrap_check = QPushButton("切换换行")
        self.wrap_check.setCheckable(True)
        self.wrap_check.setChecked(True)
        self.wrap_check.toggled.connect(self.toggle_word_wrap)
        control_layout.addWidget(self.wrap_check)
        
        control_layout.addStretch()
        
        right_layout.addLayout(control_layout)
        
        splitter.addWidget(right_widget)
        
        # 设置分割比例
        splitter.setSizes([200, 600])
        
        layout.addWidget(splitter)
        
        # 状态栏
        status_layout = QHBoxLayout()
        
        self.status_label = QLabel("就绪")
        status_layout.addWidget(self.status_label)
        
        status_layout.addStretch()
        
        self.close_btn = QPushButton("关闭")
        self.close_btn.clicked.connect(self.accept)
        status_layout.addWidget(self.close_btn)
        
        layout.addLayout(status_layout)
    
    def load_log_files(self):
        """加载日志文件列表"""
        self.log_files_list.clear()
        
        if not os.path.exists(self.logs_path):
            self.status_label.setText(f"错误: 日志目录不存在 - {self.logs_path}")
            return
        
        # 查找所有日志文件
        log_files = []
        
        # latest.log
        latest_log = os.path.join(self.logs_path, "latest.log")
        if os.path.exists(latest_log):
            log_files.append(("latest.log", latest_log))
        
        # 其他日志文件（按时间排序）
        other_logs = glob.glob(os.path.join(self.logs_path, "*.log.gz"))
        other_logs.extend(glob.glob(os.path.join(self.logs_path, "*.log")))
        
        # 过滤掉latest.log
        other_logs = [f for f in other_logs if not f.endswith("latest.log")]
        
        # 按修改时间排序
        other_logs.sort(key=os.path.getmtime, reverse=True)
        
        for log_file in other_logs:
            filename = os.path.basename(log_file)
            log_files.append((filename, log_file))
        
        # 添加到列表
        for filename, full_path in log_files:
            self.log_files_list.addItem(f"{filename}")
        
        if log_files:
            # 默认选择最新的日志文件
            self.log_files_list.setCurrentRow(0)
            self.status_label.setText(f"找到 {len(log_files)} 个日志文件")
        else:
            self.status_label.setText("未找到日志文件")
    
    def on_log_file_selected(self, current, previous):
        """当选择日志文件时"""
        if not current:
            return
        
        filename = current.text()
        log_file_path = os.path.join(self.logs_path, filename)
        
        if not os.path.exists(log_file_path):
            self.status_label.setText(f"错误: 文件不存在 - {log_file_path}")
            return
        
        try:
            self.status_label.setText(f"正在读取: {filename}")
            
            # 读取日志文件
            if filename.endswith('.gz'):
                import gzip
                with gzip.open(log_file_path, 'rt', encoding='utf-8', errors='ignore') as f:
                    content = f.read()
            else:
                with open(log_file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()
            
            self.log_content.setText(content)
            
            # 滚动到底部（显示最新内容）
            cursor = self.log_content.textCursor()
            cursor.movePosition(QTextCursor.MoveOperation.End)
            self.log_content.setTextCursor(cursor)
            
            file_size = os.path.getsize(log_file_path)
            self.status_label.setText(f"已加载: {filename} ({self.format_file_size(file_size)})")
            
        except Exception as e:
            error_msg = f"读取日志文件失败: {str(e)}"
            self.status_label.setText(error_msg)
            self.log_content.setText(error_msg)
            logger.error(error_msg)
    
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
    
    def clear_log_display(self):
        """清空日志显示"""
        self.log_content.clear()
        self.status_label.setText("显示已清空")
    
    def toggle_word_wrap(self, checked):
        """切换换行模式"""
        if checked:
            self.log_content.setLineWrapMode(QTextEdit.WidgetWidth)
        else:
            self.log_content.setLineWrapMode(QTextEdit.NoWrap)
    
    def export_logs(self):
        """导出日志到文件"""
        current_item = self.log_files_list.currentItem()
        if not current_item:
            QMessageBox.warning(self, "警告", "请先选择一个日志文件")
            return
        
        filename = current_item.text()
        log_file_path = os.path.join(self.logs_path, filename)
        
        if not os.path.exists(log_file_path):
            QMessageBox.warning(self, "错误", "选择的日志文件不存在")
            return
        
        # 选择保存位置
        save_path, _ = QFileDialog.getSaveFileName(
            self,
            "导出日志文件",
            f"{self.server_name}_{filename}",
            "日志文件 (*.log);;所有文件 (*.*)"
        )
        
        if save_path:
            try:
                import shutil
                shutil.copy2(log_file_path, save_path)
                QMessageBox.information(self, "成功", f"日志文件已导出到: {save_path}")
            except Exception as e:
                QMessageBox.critical(self, "错误", f"导出失败: {str(e)}")