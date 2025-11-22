import os
import logging

logger = logging.getLogger(__name__)

class FileComments:
    """文件注释提供器"""
    
    @staticmethod
    def get_comments_for_file(filename, file_type=None):
        """获取文件的注释"""
        if not file_type:
            file_type = FileComments._detect_file_type(filename)
        
        if file_type == "properties":
            return FileComments._get_properties_comments()
        elif file_type == "json":
            return FileComments._get_json_comments()
        elif file_type == "yml" or file_type == "yaml":
            return FileComments._get_yaml_comments()
        elif file_type == "txt":
            return FileComments._get_txt_comments()
        else:
            return {}
    
    @staticmethod
    def _detect_file_type(filename):
        """检测文件类型"""
        ext = os.path.splitext(filename)[1].lower().lstrip('.')
        if ext in ['properties', 'conf', 'cfg']:
            return "properties"
        elif ext == 'json':
            return "json"
        elif ext in ['yml', 'yaml']:
            return "yml"
        elif ext == 'txt':
            return "txt"
        else:
            return "unknown"
    
    @staticmethod
    def _get_properties_comments():
        """获取properties文件的注释"""
        return {
            "server-port": "服务器端口 (1-65535)",
            "max-players": "最大玩家数量",
            "online-mode": "在线模式 (true/false) - 如果为true，服务器会验证玩家正版",
            "level-seed": "世界种子 - 留空使用随机种子",
            "gamemode": "游戏模式 (survival/creative/adventure/spectator)",
            "enable-command-block": "启用命令方块 (true/false)",
            "motd": "服务器描述 - 显示在服务器列表中",
            "pvp": "允许PVP (true/false)",
            "difficulty": "难度 (peaceful/easy/normal/hard)",
            "hardcore": "极限模式 (true/false) - 如果为true，玩家死亡后无法复活",
            "allow-flight": "允许飞行 (true/false)",
            "view-distance": "视距 (3-32) - 玩家可以看到的区块数量",
            "simulation-distance": "模拟距离 (3-32) - 服务器模拟的区块数量",
            "spawn-protection": "出生点保护半径 (0-1000000) - 0表示禁用",
            "max-tick-time": "最大tick时间 (毫秒) - 单个tick的最大执行时间",
            "enable-rcon": "启用RCON (true/false) - 远程控制",
            "rcon.port": "RCON端口",
            "rcon.password": "RCON密码",
            "white-list": "启用白名单 (true/false)",
            "enforce-whitelist": "强制白名单 (true/false)",
            "spawn-animals": "生成动物 (true/false)",
            "spawn-monsters": "生成怪物 (true/false)",
            "spawn-npcs": "生成村民 (true/false)",
            "generate-structures": "生成结构 (true/false)",
            "level-type": "世界类型 (default/flat/large_biomes/amplified)",
            "allow-nether": "允许下界 (true/false)",
            "network-compression-threshold": "网络压缩阈值 (0-1500) - 数据包压缩大小阈值",
            "resource-pack": "资源包URL",
            "resource-pack-sha1": "资源包SHA1校验和",
            "entity-broadcast-range-percentage": "实体广播范围百分比",
            "max-world-size": "最大世界大小 (1-29999984)",
            "function-permission-level": "函数权限等级 (1-4)",
            "op-permission-level": "OP权限等级 (1-4)"
        }
    
    @staticmethod
    def _get_json_comments():
        """获取JSON文件的注释"""
        return {
            "通用注释": "JSON文件使用键值对格式，注意引号和逗号的使用",
            "数组": "使用方括号 [] 表示数组",
            "对象": "使用花括号 {} 表示对象",
            "字符串": "必须使用双引号包围",
            "数字": "直接写数字，不需要引号",
            "布尔值": "使用 true 或 false，不需要引号",
            "null": "使用 null 表示空值"
        }
    
    @staticmethod
    def _get_yaml_comments():
        """获取YAML文件的注释"""
        return {
            "通用注释": "YAML使用缩进表示层次结构",
            "键值对": "使用 键: 值 格式，注意冒号后的空格",
            "列表": "使用短横线 - 表示列表项",
            "多行字符串": "使用 | 保留换行符，或使用 > 折叠换行符",
            "注释": "使用 # 表示注释",
            "缩进": "必须使用空格，不要使用制表符"
        }
    
    @staticmethod
    def _get_txt_comments():
        """获取TXT文件的注释"""
        return {
            "通用注释": "纯文本文件，可以包含任何文本内容",
            "编码": "建议使用UTF-8编码",
            "换行": "Windows使用CRLF，Linux/Mac使用LF"
        }
    
    @staticmethod
    def get_comment_for_line(file_type, line):
        """获取特定行的注释"""
        comments = FileComments.get_comments_for_file("", file_type)
        
        # 对于properties文件，查找键的注释
        if file_type == "properties" and '=' in line:
            key = line.split('=')[0].strip()
            return comments.get(key, "")
        
        # 对于其他文件类型，返回通用注释
        return comments.get("通用注释", "")