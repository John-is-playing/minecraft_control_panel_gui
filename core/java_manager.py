import os
import subprocess
import platform
import logging
import json
import shutil

logger = logging.getLogger(__name__)

class JavaManager:
    def __init__(self, java_versions_path="./data/java_versions"):
        self.java_versions_path = java_versions_path
        self.custom_java_file = os.path.join(java_versions_path, "custom_java_versions.json")
        os.makedirs(java_versions_path, exist_ok=True)
        self.java_versions = self._detect_java_versions()
        self._load_custom_java_versions()
    
    def _load_custom_java_versions(self):
        """加载自定义Java版本"""
        try:
            if os.path.exists(self.custom_java_file):
                with open(self.custom_java_file, 'r', encoding='utf-8') as f:
                    custom_versions = json.load(f)
                
                for name, info in custom_versions.items():
                    # 验证自定义Java是否仍然存在
                    if os.path.exists(info["path"]):
                        self.java_versions[name] = info
                    else:
                        logger.warning(f"自定义Java路径不存在: {info['path']}")
        except Exception as e:
            logger.error(f"加载自定义Java版本失败: {e}")
    
    def _save_custom_java_versions(self):
        """保存自定义Java版本"""
        try:
            custom_versions = {}
            for name, info in self.java_versions.items():
                if name.startswith("custom_"):
                    custom_versions[name] = info
            
            with open(self.custom_java_file, 'w', encoding='utf-8') as f:
                json.dump(custom_versions, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"保存自定义Java版本失败: {e}")
    
    def _detect_java_versions(self):
        """检测系统中已安装的Java版本"""
        java_versions = {}
        
        # 检查 JAVA_HOME 环境变量
        java_home = os.environ.get('JAVA_HOME')
        if java_home:
            java_path = os.path.join(java_home, 'bin', 'java')
            if platform.system() == "Windows":
                java_path += ".exe"
            
            if os.path.exists(java_path):
                try:
                    result = subprocess.run([java_path, "-version"], capture_output=True, text=True, timeout=5)
                    if result.returncode == 0:
                        java_versions["java_home"] = {
                            "path": java_path,
                            "version": self._parse_java_version(result.stderr),
                            "name": "JAVA_HOME",
                            "display_name": f"JAVA_HOME ({self._parse_java_version(result.stderr)})",
                            "type": "system"
                        }
                except Exception as e:
                    logger.warning(f"检测JAVA_HOME失败: {e}")
        
        # 在系统PATH中查找Java
        java_paths = self._find_java_in_path()
        for i, java_path in enumerate(java_paths):
            try:
                result = subprocess.run([java_path, "-version"], capture_output=True, text=True, timeout=5)
                if result.returncode == 0:
                    version = self._parse_java_version(result.stderr)
                    key = f"system_java_{i}"
                    java_versions[key] = {
                        "path": java_path,
                        "version": version,
                        "name": f"系统Java {i+1}",
                        "display_name": f"系统Java ({version}) - {java_path}",
                        "type": "system"
                    }
            except Exception as e:
                logger.debug(f"检测Java路径 {java_path} 失败: {e}")
        
        # 查找常见Java安装路径
        common_paths = self._get_common_java_paths()
        for path_info in common_paths:
            # 处理通配符路径
            if '*' in path_info["path"]:
                import glob
                matched_paths = glob.glob(path_info["path"])
                for matched_path in matched_paths:
                    if os.path.exists(matched_path):
                        try:
                            result = subprocess.run([matched_path, "-version"], capture_output=True, text=True, timeout=5)
                            if result.returncode == 0:
                                version = self._parse_java_version(result.stderr)
                                key = f"common_java_{path_info['name']}_{os.path.basename(os.path.dirname(os.path.dirname(matched_path)))}"
                                java_versions[key] = {
                                    "path": matched_path,
                                    "version": version,
                                    "name": f"{path_info['name']} {version}",
                                    "display_name": f"{path_info['name']} ({version})",
                                    "type": "common"
                                }
                        except Exception as e:
                            logger.debug(f"检测常见Java路径 {matched_path} 失败: {e}")
            else:
                if os.path.exists(path_info["path"]):
                    try:
                        result = subprocess.run([path_info["path"], "-version"], capture_output=True, text=True, timeout=5)
                        if result.returncode == 0:
                            version = self._parse_java_version(result.stderr)
                            key = f"common_java_{path_info['name']}"
                            java_versions[key] = {
                                "path": path_info["path"],
                                "version": version,
                                "name": path_info["name"],
                                "display_name": f"{path_info['name']} ({version})",
                                "type": "common"
                            }
                    except Exception as e:
                        logger.debug(f"检测常见Java路径 {path_info['path']} 失败: {e}")
        
        # 如果没有找到任何Java版本，提供一个默认选项
        if not java_versions:
            logger.warning("未检测到任何Java版本")
            java_versions["default"] = {
                "path": "java",
                "version": "未知 - 请确保Java在PATH中",
                "name": "默认Java",
                "display_name": "默认Java (请确保Java在系统PATH中)",
                "type": "fallback"
            }
        else:
            # 添加一个默认选项使用系统PATH中的java
            java_versions["system_default"] = {
                "path": "java",
                "version": "系统PATH中的Java",
                "name": "系统默认Java",
                "display_name": "系统PATH中的Java",
                "type": "system"
            }
        
        return java_versions
    
    def _find_java_in_path(self):
        """在系统PATH中查找Java"""
        java_paths = []
        
        if platform.system() == "Windows":
            # 在Windows上使用where命令
            try:
                result = subprocess.run(["where", "java"], capture_output=True, text=True, timeout=5)
                if result.returncode == 0:
                    paths = result.stdout.strip().split('\n')
                    for path in paths:
                        path = path.strip()
                        if path and os.path.exists(path):
                            java_paths.append(path)
            except Exception as e:
                logger.debug(f"使用where命令查找Java失败: {e}")
            
            # 也检查常见的安装目录
            program_files = os.environ.get('ProgramFiles', 'C:\\Program Files')
            program_files_x86 = os.environ.get('ProgramFiles(x86)', 'C:\\Program Files (x86)')
            
            possible_paths = [
                os.path.join(program_files, "Java"),
                os.path.join(program_files_x86, "Java"),
                os.path.join(os.environ.get('SystemDrive', 'C:'), "Program Files", "Java"),
                os.path.join(os.environ.get('SystemDrive', 'C:'), "Program Files (x86)", "Java"),
            ]
            
            for base_path in possible_paths:
                if os.path.exists(base_path):
                    for item in os.listdir(base_path):
                        full_path = os.path.join(base_path, item)
                        if os.path.isdir(full_path):
                            java_exe = os.path.join(full_path, "bin", "java.exe")
                            if os.path.exists(java_exe):
                                java_paths.append(java_exe)
        else:
            # 在Linux/Mac上使用which和find
            try:
                result = subprocess.run(["which", "java"], capture_output=True, text=True, timeout=5)
                if result.returncode == 0:
                    path = result.stdout.strip()
                    if path and os.path.exists(path):
                        java_paths.append(path)
            except Exception as e:
                logger.debug(f"使用which命令查找Java失败: {e}")
        
        return java_paths
    
    def _get_common_java_paths(self):
        """获取常见的Java安装路径"""
        common_paths = []
        system = platform.system()
        
        if system == "Windows":
            drives = ["C:", "D:", "E:"]
            for drive in drives:
                common_paths.extend([
                    {
                        "name": "Oracle JDK",
                        "path": os.path.join(drive, "Program Files", "Java", "jdk-*", "bin", "java.exe")
                    },
                    {
                        "name": "OpenJDK", 
                        "path": os.path.join(drive, "Program Files", "OpenJDK", "jdk-*", "bin", "java.exe")
                    },
                    {
                        "name": "Amazon Corretto",
                        "path": os.path.join(drive, "Program Files", "Amazon Corretto", "jdk-*", "bin", "java.exe")
                    },
                    {
                        "name": "Eclipse Temurin",
                        "path": os.path.join(drive, "Program Files", "Eclipse Foundation", "jdk-*", "bin", "java.exe")
                    }
                ])
        elif system == "Linux":
            common_paths.extend([
                {
                    "name": "System OpenJDK",
                    "path": "/usr/lib/jvm/java-*-openjdk-*/bin/java"
                },
                {
                    "name": "Oracle JDK", 
                    "path": "/usr/lib/jvm/jdk-*/bin/java"
                }
            ])
        elif system == "Darwin":  # macOS
            common_paths.extend([
                {
                    "name": "Homebrew OpenJDK",
                    "path": "/usr/local/opt/openjdk@*/bin/java"
                },
                {
                    "name": "Oracle JDK",
                    "path": "/Library/Java/JavaVirtualMachines/jdk-*.jdk/Contents/Home/bin/java"
                }
            ])
        
        return common_paths
    
    def _parse_java_version(self, version_output):
        """解析Java版本输出"""
        lines = version_output.split('\n')
        for line in lines:
            if 'version' in line.lower():
                # 提取版本号
                import re
                match = re.search(r'["\'](\d+\.\d+\.\d+[_\.]\d+)["\']', line)
                if match:
                    return match.group(1)
                match = re.search(r'["\'](\d+\.\d+\.\d+)["\']', line)
                if match:
                    return match.group(1)
                match = re.search(r'(\d+\.\d+\.\d+[_\.]\d+)', line)
                if match:
                    return match.group(1)
                match = re.search(r'(\d+\.\d+\.\d+)', line)
                if match:
                    return match.group(1)
        return "未知版本"
    
    def set_java_for_server(self, server_name, java_version_key):
        """为服务器设置Java版本"""
        try:
            # 验证Java版本是否存在
            java_versions = self.list_java_versions()
            if java_version_key not in java_versions:
                logger.error(f"Java版本 {java_version_key} 不存在")
                return False
            
            # 保存到服务器设置中
            from managers.server_settings_manager import ServerSettingsManager
            settings_manager = ServerSettingsManager()
            
            # 保存Java版本键
            success = settings_manager.update_setting(server_name, "java_version_key", java_version_key)
            
            # 同时保存Java路径，便于直接使用
            java_path = java_versions[java_version_key].get("path", "")
            settings_manager.update_setting(server_name, "java_path", java_path)
            
            logger.info(f"为服务器 {server_name} 设置Java版本: {java_version_key} (路径: {java_path})")
            return success
        except Exception as e:
            logger.error(f"为服务器设置Java版本失败: {e}")
            return False
    
    def list_java_versions(self):
        """列出所有可用的Java版本"""
        return self.java_versions
    
    def get_default_java_path(self):
        """获取默认Java路径"""
        if self.java_versions:
            # 优先使用JAVA_HOME
            if "java_home" in self.java_versions:
                return self.java_versions["java_home"]["path"]
            # 否则使用第一个可用的Java
            first_key = next(iter(self.java_versions))
            return self.java_versions[first_key]["path"]
        else:
            return "java"  # 回退到系统PATH中的java
    
    def is_java_available(self, java_path="java"):
        """检查Java是否可用"""
        try:
            if java_path == "java":
                # 检查系统PATH中的java
                result = subprocess.run([java_path, "-version"], capture_output=True, text=True, timeout=5)
                return result.returncode == 0
            else:
                # 检查指定路径的Java
                if os.path.exists(java_path):
                    result = subprocess.run([java_path, "-version"], capture_output=True, text=True, timeout=5)
                    return result.returncode == 0
                return False
        except:
            return False
    
    def add_java_version(self, java_path, java_name):
        """手动添加Java版本"""
        try:
            # 验证Java路径
            if not os.path.exists(java_path):
                logger.error(f"Java路径不存在: {java_path}")
                return False
            
            # 获取Java版本信息
            result = subprocess.run([java_path, "-version"], capture_output=True, text=True, timeout=10)
            if result.returncode != 0:
                logger.error(f"Java验证失败: {result.stderr}")
                return False
            
            version = self._parse_java_version(result.stderr)
            
            # 添加到Java版本列表
            custom_key = f"custom_{java_name.replace(' ', '_').lower()}"
            self.java_versions[custom_key] = {
                "path": java_path,
                "version": version,
                "name": java_name,
                "display_name": f"{java_name} ({version})",
                "type": "custom"
            }
            
            # 保存自定义Java版本
            self._save_custom_java_versions()
            
            logger.info(f"成功添加自定义Java版本: {java_name} ({version})")
            return True
            
        except Exception as e:
            logger.error(f"添加Java版本失败: {e}")
            return False
    
    def remove_java_version(self, java_key):
        """移除Java版本（仅限自定义版本）"""
        try:
            if java_key in self.java_versions and self.java_versions[java_key].get("type") == "custom":
                del self.java_versions[java_key]
                self._save_custom_java_versions()
                logger.info(f"已移除Java版本: {java_key}")
                return True
            else:
                logger.warning(f"无法移除系统Java版本: {java_key}")
                return False
        except Exception as e:
            logger.error(f"移除Java版本失败: {e}")
            return False
    
    def refresh_java_versions(self):
        """刷新Java版本列表"""
        self.java_versions = self._detect_java_versions()
        self._load_custom_java_versions()
        logger.info("已刷新Java版本列表")