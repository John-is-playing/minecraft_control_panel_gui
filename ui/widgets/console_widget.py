from PyQt6.QtWidgets import QTextEdit, QVBoxLayout, QWidget, QPushButton, QHBoxLayout, QApplication
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QTextCursor, QColor

class ConsoleWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()
    
    def init_ui(self):
        """初始化UI"""
        layout = QVBoxLayout(self)
        
        # 控制台输出区域
        self.console_output = QTextEdit()
        self.console_output.setReadOnly(True)
        self.console_output.setFont(QFont("Consolas", 10))
        self.console_output.setStyleSheet("background-color: black; color: white;")
        layout.addWidget(self.console_output)
        
        # 控制按钮
        button_layout = QHBoxLayout()
        
        self.clear_btn = QPushButton("清空")
        self.clear_btn.clicked.connect(self.clear)
        button_layout.addWidget(self.clear_btn)
        
        button_layout.addStretch()
        layout.addLayout(button_layout)
    
    def append_output(self, text):
        """添加输出到控制台"""
        try:
            # 移动到末尾
            cursor = self.console_output.textCursor()
            cursor.movePosition(QTextCursor.MoveOperation.End)
            self.console_output.setTextCursor(cursor)
            
            # 添加带时间戳的文本
            from datetime import datetime
            timestamp = datetime.now().strftime("%H:%M:%S")
            formatted_text = f"[{timestamp}] {text}"
            
            self.console_output.insertPlainText(formatted_text + "\n")
            
            # 自动滚动到底部
            self.console_output.ensureCursorVisible()
            
            # 强制刷新显示
            QApplication.processEvents()
        except Exception as e:
            print(f"控制台输出错误: {e}")
    
    def clear(self):
        """清空控制台"""
        self.console_output.clear()