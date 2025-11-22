import os
import logging
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
                             QPushButton, QTextEdit, QTreeWidget, QTreeWidgetItem,
                             QSplitter, QMessageBox, QToolBar, QAction, 
                             QFileDialog, QStatusBar, QComboBox, QLineEdit,
                             QToolButton, QMenu, QInputDialog, QWidget, QGroupBox)
from PyQt6.QtCore import Qt, QFileInfo, QDir, QRegularExpression
from PyQt6.QtGui import QFont, QIcon, QTextCursor, QSyntaxHighlighter, QTextCharFormat, QColor
import json
import yaml

from utils.file_comments import FileComments

logger = logging.getLogger(__name__)

class SyntaxHighlighter(QSyntaxHighlighter):
    """语法高亮器"""
    
    def __init__(self, parent=None, file_type="text"):
        super().__init__(parent)
        self.file_type = file_type
        self.highlighting_rules = []
        
        self.setup_highlighting_rules()
    
    def setup_highlighting_rules(self):
        """设置高亮规则"""
        # 注释格式
        comment_format = QTextCharFormat()
        comment_format.setForeground(QColor(0, 128, 0))  # 绿色
        comment_format.setFontItalic(True)
        
        # 关键字格式
        keyword_format = QTextCharFormat()
        keyword_format.setForeground(QColor(0, 0, 255))  # 蓝色
        keyword_format.setFontWeight(QFont.Bold)
        
        # 字符串格式
        string_format = QTextCharFormat()
        string_format.setForeground(QColor(128, 0, 0))  # 红色
        
        # 数字格式
        number_format = QTextCharFormat()
        number_format.setForeground(QColor(255, 0, 255))  # 紫色
        
        if self.file_type == "properties":
            # Properties文件规则
            self.highlighting_rules.append((QtCore.QRegExp("#[^\n]*"), comment_format))
            self.highlighting_rules.append((QtCore.QRegExp("=[^\n]*"), keyword_format))
            self.highlighting_rules.append((QtCore.QRegExp("\".*\""), string_format))
            
        elif self.file_type == "json":
            # JSON文件规则
            self.highlighting_rules.append((QtCore.QRegExp("\".*\""), string_format))
            self.highlighting_rules.append((QtCore.QRegExp("\\b(true|false|null)\\b"), keyword_format))
            self.highlighting_rules.append((QtCore.QRegExp("\\b-?\\d+\\.?\\d*\\b"), number_format))
            
        elif self.file_type in ["yml", "yaml"]:
            # YAML文件规则
            self.highlighting_rules.append((QRegularExpression("#[^\n]*"), comment_format))
            self.highlighting_rules.append((QRegularExpression("^[^:]+:"), keyword_format))
            self.highlighting_rules.append((QRegularExpression(".*?"), string_format))
            self.highlighting_rules.append((QRegularExpression("\\b(true|false|yes|no|on|off|null)\\b"), keyword_format))
    
    def highlightBlock(self, text):
        """高亮文本块"""
        for pattern, format in self.highlighting_rules:
            expression = QtCore.QRegExp(pattern)
            index = expression.indexIn(text)
            while index >= 0:
                length = expression.matchedLength()
                self.setFormat(index, length, format)
                index = expression.indexIn(text, index + length)

class FileEditorDialog(QDialog):
    def __init__(self, server_name, base_path="./data/servers", parent=None):
        super().__init__(parent)
        self.server_name = server_name
        self.base_path = base_path
        self.server_path = os.path.join(base_path, server_name)
        self.current_file = None
        self.original_content = ""
        self.is_modified = False
        self.syntax_highlighter = None
        
        self.init_ui()
        self.load_file_tree()
    
    def init_ui(self):
        """初始化UI"""
        self.setWindowTitle(f"文件编辑器 - {self.server_name}")
        self.setModal(False)  # 非模态对话框，可以同时编辑多个文件
        self.resize(900, 600)
        
        layout = QVBoxLayout(self)
        
        # 创建工具栏
        toolbar = QToolBar()

        self.editor = QTextEdit()
        self.editor.setFont(QFont("Consolas", 10))
        self.editor.setLineWrapMode(QTextEdit.NoWrap)
        
        self.highlighter = SyntaxHighlighter(self.editor.document(), self.file_type)
        
        # 文件操作
        new_file_action = QAction("新建文件", self)
        new_file_action.triggered.connect(self.new_file)
        toolbar.addAction(new_file_action)
        
        open_file_action = QAction("打开文件", self)
        open_file_action.triggered.connect(self.open_file)
        toolbar.addAction(open_file_action)
        
        save_action = QAction("保存", self)
        save_action.triggered.connect(self.save_file)
        toolbar.addAction(save_action)
        
        save_as_action = QAction("另存为", self)
        save_as_action.triggered.connect(self.save_file_as)
        toolbar.addAction(save_as_action)
        
        toolbar.addSeparator()
        
        # 编辑操作
        undo_action = QAction("撤销", self)
        undo_action.triggered.connect(self.editor.undo)
        toolbar.addAction(undo_action)
        
        redo_action = QAction("重做", self)
        redo_action.triggered.connect(self.editor.redo)
        toolbar.addAction(redo_action)
        
        toolbar.addSeparator()
        
        # 查找
        find_action = QAction("查找", self)
        find_action.triggered.connect(self.show_find_dialog)
        toolbar.addAction(find_action)
        
        layout.addWidget(toolbar)
        
        # 创建分割器
        splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # 左侧文件树
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        
        left_layout.addWidget(QLabel("文件浏览器:"))
        
        self.file_tree = QTreeWidget()
        self.file_tree.setHeaderLabel("文件")
        self.file_tree.itemDoubleClicked.connect(self.on_file_selected)
        self.file_tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.file_tree.customContextMenuRequested.connect(self.show_file_context_menu)
        left_layout.addWidget(self.file_tree)
        
        splitter.addWidget(left_widget)
        
        # 右侧编辑器
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        
        # 文件信息栏
        file_info_layout = QHBoxLayout()
        
        self.file_path_label = QLabel("未选择文件")
        file_info_layout.addWidget(self.file_path_label)
        
        file_info_layout.addStretch()
        
        self.encoding_combo = QComboBox()
        self.encoding_combo.addItems(["UTF-8", "GBK", "ISO-8859-1", "UTF-16"])
        self.encoding_combo.currentTextChanged.connect(self.reload_file_with_encoding)
        file_info_layout.addWidget(QLabel("编码:"))
        file_info_layout.addWidget(self.encoding_combo)
        
        right_layout.addLayout(file_info_layout)
        
        # 编辑器
        self.editor = QTextEdit()
        self.editor.setFont(QFont("Consolas", 10))
        self.editor.textChanged.connect(self.on_text_changed)
        right_layout.addWidget(self.editor)
        
        # 注释面板
        comments_group = QGroupBox("文件注释")
        comments_layout = QVBoxLayout(comments_group)
        
        self.comments_display = QTextEdit()
        self.comments_display.setReadOnly(True)
        self.comments_display.setMaximumHeight(120)
        self.comments_display.setFont(QFont("Microsoft YaHei", 9))
        comments_layout.addWidget(self.comments_display)
        
        right_layout.addWidget(comments_group)
        
        splitter.addWidget(right_widget)
        
        # 设置分割比例
        splitter.setSizes([250, 650])
        
        layout.addWidget(splitter)
        
        # 状态栏
        self.status_bar = QStatusBar()
        self.status_bar.showMessage("就绪")
        layout.addWidget(self.status_bar)
        
        # 按钮
        button_layout = QHBoxLayout()
        
        self.reload_btn = QPushButton("重新加载")
        self.reload_btn.clicked.connect(self.reload_file)
        button_layout.addWidget(self.reload_btn)
        
        button_layout.addStretch()
        
        self.close_btn = QPushButton("关闭")
        self.close_btn.clicked.connect(self.close_editor)
        button_layout.addWidget(self.close_btn)
        
        layout.addLayout(button_layout)
    
    def load_file_tree(self):
        """加载文件树"""
        self.file_tree.clear()
        
        if not os.path.exists(self.server_path):
            self.status_bar.showMessage(f"错误: 服务器目录不存在 - {self.server_path}")
            return
        
        root_item = QTreeWidgetItem(self.file_tree, [self.server_name])
        root_item.setData(0, Qt.ItemDataRole.UserRole, self.server_path)
        
        self._populate_tree(root_item, self.server_path)
        self.file_tree.expandItem(root_item)
        
        self.status_bar.showMessage(f"已加载文件树: {self.server_path}")
    
    def _populate_tree(self, parent_item, path):
        """填充文件树"""
        try:
            for item in os.listdir(path):
                item_path = os.path.join(path, item)
                
                if os.path.isdir(item_path):
                    # 跳过一些不需要显示的目录
                    if item in ['.git', '__pycache__', 'cache', 'crash-reports']:
                        continue
                    
                    dir_item = QTreeWidgetItem(parent_item, [item])
                    dir_item.setData(0, Qt.ItemDataRole.UserRole, item_path)
                    self._populate_tree(dir_item, item_path)
                else:
                    # 只显示文本文件
                    if self._is_text_file(item):
                        file_item = QTreeWidgetItem(parent_item, [item])
                        file_item.setData(0, Qt.ItemDataRole.UserRole, item_path)
        except Exception as e:
            logger.error(f"加载文件树失败: {e}")
    
    def _is_text_file(self, filename):
        """检查是否为文本文件"""
        text_extensions = ['.txt', '.json', '.properties', '.yml', '.yaml', '.conf', '.cfg', '.log', '.md']
        return any(filename.lower().endswith(ext) for ext in text_extensions)
    
    def on_file_selected(self, item, column):
        """当选择文件时"""
        file_path = item.data(0, Qt.ItemDataRole.UserRole)
        
        if os.path.isfile(file_path):
            self.load_file(file_path)
    
    def load_file(self, file_path):
        """加载文件"""
        try:
            # 检查文件是否已修改
            if self.is_modified:
                reply = QMessageBox.question(
                    self,
                    "未保存的更改",
                    "当前文件有未保存的更改，是否保存？",
                    QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel,
                    QMessageBox.StandardButton.Save
                )
                
                if reply == QMessageBox.StandardButton.Save:
                    if not self.save_file():
                        return  # 如果保存失败，不加载新文件
                elif reply == QMessageBox.StandardButton.Cancel:
                    return
            
            # 读取文件
            encoding = self.encoding_combo.currentText()
            try:
                with open(file_path, 'r', encoding=encoding) as f:
                    content = f.read()
            except UnicodeDecodeError:
                # 如果编码错误，尝试其他编码
                for enc in ['UTF-8', 'GBK', 'ISO-8859-1']:
                    if enc != encoding:
                        try:
                            with open(file_path, 'r', encoding=enc) as f:
                                content = f.read()
                            self.encoding_combo.setCurrentText(enc)
                            break
                        except UnicodeDecodeError:
                            continue
                else:
                    # 如果所有编码都失败，使用二进制模式
                    with open(file_path, 'rb') as f:
                        content = f.read().decode('utf-8', errors='replace')
            
            self.current_file = file_path
            self.original_content = content
            self.is_modified = False
            
            # 更新编辑器
            self.editor.setPlainText(content)
            
            # 更新UI
            self.file_path_label.setText(f"当前文件: {os.path.basename(file_path)}")
            self.update_window_title()
            
            # 设置语法高亮
            self.setup_syntax_highlighting(file_path)
            
            # 加载文件注释
            self.load_file_comments(file_path)
            
            self.status_bar.showMessage(f"已加载文件: {file_path}")
            
        except Exception as e:
            error_msg = f"加载文件失败: {str(e)}"
            logger.error(error_msg)
            self.status_bar.showMessage(error_msg)
            QMessageBox.critical(self, "错误", error_msg)
    
    def setup_syntax_highlighting(self, file_path):
        """设置语法高亮"""
        # 移除现有的高亮器
        if self.syntax_highlighter:
            self.syntax_highlighter.setDocument(None)
            self.syntax_highlighter = None
        
        # 根据文件类型设置高亮器
        filename = os.path.basename(file_path)
        file_type = FileComments._detect_file_type(filename)
        
        if file_type != "unknown":
            self.syntax_highlighter = SyntaxHighlighter(self.editor.document(), file_type)
    
    def load_file_comments(self, file_path):
        """加载文件注释"""
        filename = os.path.basename(file_path)
        file_type = FileComments._detect_file_type(filename)
        
        comments = FileComments.get_comments_for_file(filename, file_type)
        
        if comments:
            comments_text = f"文件类型: {file_type}\n\n"
            
            if file_type == "properties":
                comments_text += "Properties文件注释:\n"
                for key, comment in comments.items():
                    comments_text += f"- {key}: {comment}\n"
            else:
                comments_text += "文件注释:\n"
                for key, comment in comments.items():
                    comments_text += f"- {comment}\n"
            
            self.comments_display.setPlainText(comments_text)
        else:
            self.comments_display.setPlainText("暂无此文件的注释信息")
    
    def on_text_changed(self):
        """文本改变时"""
        if self.current_file:
            current_content = self.editor.toPlainText()
            self.is_modified = (current_content != self.original_content)
            self.update_window_title()
    
    def update_window_title(self):
        """更新窗口标题"""
        base_title = f"文件编辑器 - {self.server_name}"
        if self.current_file:
            filename = os.path.basename(self.current_file)
            if self.is_modified:
                self.setWindowTitle(f"{base_title} - {filename} *")
            else:
                self.setWindowTitle(f"{base_title} - {filename}")
        else:
            self.setWindowTitle(base_title)
    
    def save_file(self):
        """保存文件"""
        if not self.current_file:
            return self.save_file_as()
        
        try:
            content = self.editor.toPlainText()
            encoding = self.encoding_combo.currentText()
            
            with open(self.current_file, 'w', encoding=encoding) as f:
                f.write(content)
            
            self.original_content = content
            self.is_modified = False
            self.update_window_title()
            
            self.status_bar.showMessage(f"已保存文件: {self.current_file}")
            return True
            
        except Exception as e:
            error_msg = f"保存文件失败: {str(e)}"
            logger.error(error_msg)
            self.status_bar.showMessage(error_msg)
            QMessageBox.critical(self, "错误", error_msg)
            return False
    
    def save_file_as(self):
        """另存为"""
        if not self.current_file:
            default_path = self.server_path
        else:
            default_path = self.current_file
        
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "另存为",
            default_path,
            "所有文件 (*.*);;文本文件 (*.txt);;JSON文件 (*.json);;Properties文件 (*.properties)"
        )
        
        if file_path:
            self.current_file = file_path
            return self.save_file()
        
        return False
    
    def reload_file(self):
        """重新加载文件"""
        if self.current_file:
            if self.is_modified:
                reply = QMessageBox.question(
                    self,
                    "未保存的更改",
                    "当前文件有未保存的更改，重新加载将丢失这些更改。确定要继续吗？",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No
                )
                
                if reply == QMessageBox.StandardButton.No:
                    return
            
            self.load_file(self.current_file)
    
    def reload_file_with_encoding(self, encoding):
        """使用指定编码重新加载文件"""
        if self.current_file and not self.is_modified:
            self.load_file(self.current_file)
    
    def new_file(self):
        """新建文件"""
        file_name, ok = QInputDialog.getText(
            self,
            "新建文件",
            "输入文件名:",
            text="new_file.txt"
        )
        
        if ok and file_name:
            file_path = os.path.join(self.server_path, file_name)
            
            if os.path.exists(file_path):
                QMessageBox.warning(self, "警告", f"文件已存在: {file_path}")
                return
            
            try:
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write("")
                
                # 重新加载文件树并选择新文件
                self.load_file_tree()
                self.find_and_select_file(file_path)
                
            except Exception as e:
                QMessageBox.critical(self, "错误", f"创建文件失败: {str(e)}")
    
    def open_file(self):
        """打开文件"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "打开文件",
            self.server_path,
            "所有文件 (*.*);;文本文件 (*.txt);;JSON文件 (*.json);;Properties文件 (*.properties)"
        )
        
        if file_path:
            self.load_file(file_path)
    
    def show_find_dialog(self):
        """显示查找对话框"""
        find_text, ok = QInputDialog.getText(
            self,
            "查找",
            "查找内容:"
        )
        
        if ok and find_text:
            cursor = self.editor.textCursor()
            document = self.editor.document()
            
            # 清除之前的高亮
            cursor.clearSelection()
            
            # 查找文本
            found = document.find(find_text, cursor)
            
            if not found.isNull():
                self.editor.setTextCursor(found)
            else:
                QMessageBox.information(self, "查找", "未找到匹配的文本")
    
    def show_file_context_menu(self, position):
        """显示文件上下文菜单"""
        item = self.file_tree.itemAt(position)
        if not item:
            return
        
        file_path = item.data(0, Qt.ItemDataRole.UserRole)
        if not file_path or not os.path.isfile(file_path):
            return
        
        menu = QMenu(self)
        
        open_action = menu.addAction("打开")
        open_action.triggered.connect(lambda: self.load_file(file_path))
        
        menu.addSeparator()
        
        rename_action = menu.addAction("重命名")
        rename_action.triggered.connect(lambda: self.rename_file(file_path))
        
        delete_action = menu.addAction("删除")
        delete_action.triggered.connect(lambda: self.delete_file(file_path))
        
        menu.exec_(self.file_tree.mapToGlobal(position))
    
    def rename_file(self, file_path):
        """重命名文件"""
        new_name, ok = QInputDialog.getText(
            self,
            "重命名文件",
            "输入新文件名:",
            text=os.path.basename(file_path)
        )
        
        if ok and new_name:
            new_path = os.path.join(os.path.dirname(file_path), new_name)
            
            try:
                os.rename(file_path, new_path)
                
                # 如果重命名的是当前文件，更新当前文件
                if self.current_file == file_path:
                    self.current_file = new_path
                    self.update_window_title()
                
                # 重新加载文件树
                self.load_file_tree()
                
                self.status_bar.showMessage(f"已重命名文件: {new_name}")
                
            except Exception as e:
                QMessageBox.critical(self, "错误", f"重命名文件失败: {str(e)}")
    
    def delete_file(self, file_path):
        """删除文件"""
        reply = QMessageBox.question(
            self,
            "确认删除",
            f"确定要删除文件 '{os.path.basename(file_path)}' 吗？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            try:
                os.remove(file_path)
                
                # 如果删除的是当前文件，清空编辑器
                if self.current_file == file_path:
                    self.current_file = None
                    self.editor.clear()
                    self.comments_display.clear()
                    self.update_window_title()
                
                # 重新加载文件树
                self.load_file_tree()
                
                self.status_bar.showMessage(f"已删除文件: {file_path}")
                
            except Exception as e:
                QMessageBox.critical(self, "错误", f"删除文件失败: {str(e)}")
    
    def find_and_select_file(self, file_path):
        """查找并选择文件"""
        def find_item(parent, path):
            for i in range(parent.childCount()):
                item = parent.child(i)
                if item.data(0, Qt.ItemDataRole.UserRole) == path:
                    return item
                found = find_item(item, path)
                if found:
                    return found
            return None
        
        root = self.file_tree.invisibleRootItem()
        item = find_item(root, file_path)
        
        if item:
            self.file_tree.setCurrentItem(item)
            self.load_file(file_path)
    
    def close_editor(self):
        """关闭编辑器"""
        if self.is_modified:
            reply = QMessageBox.question(
                self,
                "未保存的更改",
                "当前文件有未保存的更改，是否保存？",
                QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel,
                QMessageBox.StandardButton.Save
            )
            
            if reply == QMessageBox.StandardButton.Save:
                if not self.save_file():
                    return  # 如果保存失败，不关闭
            elif reply == QMessageBox.StandardButton.Cancel:
                return
        
        self.accept()
    
    def closeEvent(self, event):
        """关闭事件"""
        self.close_editor()
        event.accept()