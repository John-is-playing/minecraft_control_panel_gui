import os
import shutil
import zipfile
import logging
import threading
import time
from datetime import datetime, timedelta
from PyQt6.QtCore import QObject, pyqtSignal

logger = logging.getLogger(__name__)

class BackupManager(QObject):
    backup_progress = pyqtSignal(str, str)  # server_name, message
    backup_finished = pyqtSignal(str, bool, str)  # server_name, success, message
    
    def __init__(self, base_path="./data/servers", backup_path="./data/backups"):
        super().__init__()
        self.base_path = base_path
        self.backup_path = backup_path
        self.timer_thread = None
        self.backup_timers = {}
        os.makedirs(backup_path, exist_ok=True)
    
    def create_backup(self, server_name, backup_name=None, description=""):
        """创建服务器备份"""
        try:
            server_dir = os.path.join(self.base_path, server_name)
            if not os.path.exists(server_dir):
                error_msg = f"服务器目录不存在: {server_dir}"
                logger.error(error_msg)
                self.backup_finished.emit(server_name, False, error_msg)
                return False
            
            # 创建备份名称
            if not backup_name:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                backup_name = f"{server_name}_{timestamp}"
            
            backup_dir = os.path.join(self.backup_path, server_name)
            os.makedirs(backup_dir, exist_ok=True)
            
            backup_file = os.path.join(backup_dir, f"{backup_name}.zip")
            
            self.backup_progress.emit(server_name, "开始创建备份...")
            
            # 创建备份
            with zipfile.ZipFile(backup_file, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for root, dirs, files in os.walk(server_dir):
                    # 跳过一些不需要备份的目录
                    if 'logs' in dirs:
                        dirs.remove('logs')
                    if 'crash-reports' in dirs:
                        dirs.remove('crash-reports')
                    if 'cache' in dirs:
                        dirs.remove('cache')
                    
                    for file in files:
                        file_path = os.path.join(root, file)
                        arcname = os.path.relpath(file_path, server_dir)
                        zipf.write(file_path, arcname)
                        self.backup_progress.emit(server_name, f"备份文件: {file}")
            
            # 添加备份信息
            backup_info = {
                "server_name": server_name,
                "backup_name": backup_name,
                "timestamp": datetime.now().isoformat(),
                "description": description,
                "file_size": os.path.getsize(backup_file)
            }
            
            info_file = os.path.join(backup_dir, f"{backup_name}.info")
            import json
            with open(info_file, 'w', encoding='utf-8') as f:
                json.dump(backup_info, f, ensure_ascii=False, indent=2)
            
            success_msg = f"备份创建成功: {backup_name}.zip"
            logger.info(success_msg)
            self.backup_finished.emit(server_name, True, success_msg)
            return True
            
        except Exception as e:
            error_msg = f"创建备份失败: {str(e)}"
            logger.error(error_msg)
            self.backup_finished.emit(server_name, False, error_msg)
            return False
    
    def restore_backup(self, server_name, backup_name):
        """恢复服务器备份"""
        try:
            server_dir = os.path.join(self.base_path, server_name)
            backup_file = os.path.join(self.backup_path, server_name, f"{backup_name}.zip")
            
            if not os.path.exists(backup_file):
                error_msg = f"备份文件不存在: {backup_file}"
                logger.error(error_msg)
                return False
            
            self.backup_progress.emit(server_name, "开始恢复备份...")
            
            # 清空服务器目录（保留备份）
            if os.path.exists(server_dir):
                for item in os.listdir(server_dir):
                    item_path = os.path.join(server_dir, item)
                    if os.path.isfile(item_path):
                        os.remove(item_path)
                    elif os.path.isdir(item_path):
                        shutil.rmtree(item_path)
            
            # 解压备份
            with zipfile.ZipFile(backup_file, 'r') as zipf:
                zipf.extractall(server_dir)
            
            success_msg = f"备份恢复成功: {backup_name}"
            logger.info(success_msg)
            self.backup_finished.emit(server_name, True, success_msg)
            return True
            
        except Exception as e:
            error_msg = f"恢复备份失败: {str(e)}"
            logger.error(error_msg)
            self.backup_finished.emit(server_name, False, error_msg)
            return False
    
    def delete_backup(self, server_name, backup_name):
        """删除备份"""
        try:
            backup_file = os.path.join(self.backup_path, server_name, f"{backup_name}.zip")
            info_file = os.path.join(self.backup_path, server_name, f"{backup_name}.info")
            
            if os.path.exists(backup_file):
                os.remove(backup_file)
            if os.path.exists(info_file):
                os.remove(info_file)
            
            logger.info(f"已删除备份: {backup_name}")
            return True
            
        except Exception as e:
            logger.error(f"删除备份失败: {e}")
            return False
    
    def list_backups(self, server_name):
        """列出服务器的所有备份"""
        backups = []
        try:
            backup_dir = os.path.join(self.backup_path, server_name)
            if os.path.exists(backup_dir):
                for file in os.listdir(backup_dir):
                    if file.endswith('.info'):
                        info_file = os.path.join(backup_dir, file)
                        import json
                        with open(info_file, 'r', encoding='utf-8') as f:
                            backup_info = json.load(f)
                            backups.append(backup_info)
            
            # 按时间排序
            backups.sort(key=lambda x: x['timestamp'], reverse=True)
            return backups
            
        except Exception as e:
            logger.error(f"列出备份失败: {e}")
            return []
    
    def start_auto_backup(self, server_name, interval_hours=24):
        """开始自动备份"""
        try:
            if server_name in self.backup_timers:
                self.stop_auto_backup(server_name)
            
            def backup_job():
                while server_name in self.backup_timers:
                    self.create_backup(server_name, description="自动备份")
                    time.sleep(interval_hours * 3600)
            
            timer_thread = threading.Thread(target=backup_job)
            timer_thread.daemon = True
            self.backup_timers[server_name] = timer_thread
            timer_thread.start()
            
            logger.info(f"已启动自动备份: {server_name}, 间隔: {interval_hours}小时")
            return True
            
        except Exception as e:
            logger.error(f"启动自动备份失败: {e}")
            return False
    
    def stop_auto_backup(self, server_name):
        """停止自动备份"""
        if server_name in self.backup_timers:
            del self.backup_timers[server_name]
            logger.info(f"已停止自动备份: {server_name}")
            return True
        return False
    
    def cleanup_old_backups(self, server_name, keep_count=10):
        """清理旧备份，只保留指定数量的最新备份"""
        try:
            backups = self.list_backups(server_name)
            if len(backups) > keep_count:
                for backup in backups[keep_count:]:
                    self.delete_backup(server_name, backup['backup_name'])
                logger.info(f"已清理 {len(backups) - keep_count} 个旧备份")
                return True
            return False
        except Exception as e:
            logger.error(f"清理旧备份失败: {e}")
            return False