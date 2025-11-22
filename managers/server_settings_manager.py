import os
import json
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

class ServerSettingsManager:
    def __init__(self, base_path="./data/servers"):
        self.base_path = base_path
        self.settings_file = "server_settings.json"
    
    def get_server_settings(self, server_name):
        """获取服务器设置"""
        settings_path = os.path.join(self.base_path, server_name, self.settings_file)
        default_settings = {
            "stop_command": "stop",
            "restart_command": "restart",
            "auto_restart": False,
            "auto_restart_delay": 10,
            "backup_before_restart": True,
            "max_restart_attempts": 3,
            "java_args": "-Xmx2G -Xms1G",
            "created": datetime.now().isoformat(),
            "last_modified": datetime.now().isoformat(),
            "startup_success_indicator": "Done",   # 启动成功关键字
            "enable_online_query": True            # 是否启用异步玩家查询
        }
        
        if os.path.exists(settings_path):
            try:
                with open(settings_path, 'r', encoding='utf-8') as f:
                    user_settings = json.load(f)
                
                # 合并设置，用户设置覆盖默认设置
                merged_settings = {**default_settings, **user_settings}
                merged_settings["last_modified"] = datetime.now().isoformat()
                return merged_settings
            except Exception as e:
                logger.error(f"读取服务器设置失败: {e}")
                return default_settings
        else:
            # 如果设置文件不存在，创建默认设置文件
            self.save_server_settings(server_name, default_settings)
            return default_settings
    
    def save_server_settings(self, server_name, settings):
        """保存服务器设置"""
        try:
            settings_path = os.path.join(self.base_path, server_name, self.settings_file)
            settings["last_modified"] = datetime.now().isoformat()
            
            with open(settings_path, 'w', encoding='utf-8') as f:
                json.dump(settings, f, ensure_ascii=False, indent=2)
            
            logger.info(f"已保存服务器 {server_name} 的设置")
            return True
        except Exception as e:
            logger.error(f"保存服务器设置失败: {e}")
            return False
    
    def update_setting(self, server_name, key, value):
        """更新单个设置"""
        settings = self.get_server_settings(server_name)
        settings[key] = value
        return self.save_server_settings(server_name, settings)
    
    def get_stop_command(self, server_name):
        """获取停止命令"""
        settings = self.get_server_settings(server_name)
        return settings.get("stop_command", "stop")
    
    def get_restart_command(self, server_name):
        """获取重启命令"""
        settings = self.get_server_settings(server_name)
        return settings.get("restart_command", "restart")
    
    def get_java_args(self, server_name):
        """获取Java参数"""
        settings = self.get_server_settings(server_name)
        return settings.get("java_args", "-Xmx2G -Xms1G")