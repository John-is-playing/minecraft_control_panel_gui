import os
import platform
import subprocess
import logging

logger = logging.getLogger(__name__)

def is_java_installed():
    """检查Java是否安装"""
    try:
        result = subprocess.run(["java", "-version"], capture_output=True, text=True, timeout=5)
        return result.returncode == 0
    except:
        return False

def get_system_info():
    """获取系统信息"""
    system = platform.system()
    release = platform.release()
    architecture = platform.architecture()[0]
    
    return {
        "system": system,
        "release": release,
        "architecture": architecture
    }

def format_file_size(size_bytes):
    """格式化文件大小"""
    if size_bytes == 0:
        return "0 B"
    
    size_names = ["B", "KB", "MB", "GB", "TB"]
    i = 0
    while size_bytes >= 1024 and i < len(size_names) - 1:
        size_bytes /= 1024.0
        i += 1
    
    return f"{size_bytes:.2f} {size_names[i]}"

def ensure_directory(path):
    """确保目录存在"""
    os.makedirs(path, exist_ok=True)

def find_jar_files(directory):
    """在目录中查找JAR文件"""
    jar_files = []
    for root, dirs, files in os.walk(directory):
        for file in files:
            if file.endswith('.jar'):
                jar_files.append(os.path.join(root, file))
    return jar_files