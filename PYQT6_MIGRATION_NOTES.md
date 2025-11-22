# PyQt5 到 PyQt6 迁移说明

本文档总结了将 Minecraft Control Panel GUI 从 PyQt5 迁移到 PyQt6 所做的主要变更。

## 1. QMessageBox 枚举类型变更

在 PyQt6 中，`QMessageBox` 的按钮类型枚举被移到了 `QMessageBox.StandardButton` 命名空间下：

**PyQt5:**
```python
QMessageBox.Yes
QMessageBox.No
QMessageBox.Save
QMessageBox.Discard
QMessageBox.Cancel
```

**PyQt6:**
```python
QMessageBox.StandardButton.Yes
QMessageBox.StandardButton.No
QMessageBox.StandardButton.Save
QMessageBox.StandardButton.Discard
QMessageBox.StandardButton.Cancel
```

## 2. 对话框返回值常量变更

对话框返回值常量从大写改为小写：

**PyQt5:**
```python
QDialog.Accepted
QDialog.Rejected
AddJavaDialog.Accepted
InstallServerDialog.Accepted
```

**PyQt6:**
```python
QDialog.accepted
QDialog.rejected
AddJavaDialog.accepted
InstallServerDialog.accepted
```

## 3. Qt 枚举类型路径变更

许多 Qt 枚举类型在 PyQt6 中被重新组织到了特定的枚举命名空间下：

### 3.1 上下文菜单策略

**PyQt5:**
```python
Qt.CustomContextMenu
```

**PyQt6:**
```python
Qt.ContextMenuPolicy.CustomContextMenu
```

### 3.2 用户数据角色

**PyQt5:**
```python
Qt.UserRole
```

**PyQt6:**
```python
Qt.ItemDataRole.UserRole
```

## 4. 受影响的文件

- `ui/dialogs/backup_manager_dialog.py`
- `ui/dialogs/file_editor_dialog.py`
- `ui/dialogs/add_java_dialog.py`
- `ui/dialogs/set_java_dialog.py`
- `ui/dialogs/troubleshooting_wizard.py`
- `ui/main_window.py`

## 5. 迁移建议

在未来的开发中，请使用 PyQt6 的枚举类型格式。如果需要添加新功能，确保使用正确的 PyQt6 API。

## 6. 验证测试

所有迁移后的功能已通过基本测试，确保程序能够正常启动和运行。