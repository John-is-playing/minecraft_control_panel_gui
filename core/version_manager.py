import os
import shutil
import logging
import requests
import hashlib
from os.path import join
from os import makedirs

logger = logging.getLogger(__name__)

class VersionManager:
    def __init__(self, base_path="./data/servers"):
        self.base_path = base_path
        os.makedirs(base_path, exist_ok=True)
    
    def get_available_versions(self, cache=True, latest=False, snapshot=False):
        """获取可用的Minecraft版本"""
        try:
            if snapshot:
                # 使用快照API
                url = "https://download.fastmirror.net/api/v3/Vanilla/snapshot"
                response = requests.get(url)
                data = response.json()
                
                if data["success"]:
                    count = data["data"]["count"]
                    url = f"https://download.fastmirror.net/api/v3/Vanilla/snapshot?offset=0&limit={count}"
                    data = requests.get(url).json()
                    if data["success"]:
                        versions = []
                        for build in data["data"]["builds"]:
                            versions.append(build["core_version"])
                        return versions
                logger.error(f"获取快照版本列表失败: {data.get('message', 'Unknown error')}")
                return []
            else:
                from get_vanilla import get_versions_list
                success, message, versions = get_versions_list(cache=cache, lastest=latest)
                if success:
                    if latest:
                        return [versions["core_version"]]
                    else:
                        return [v["core_version"] for v in versions]
                else:
                    logger.error(f"获取版本列表失败: {message}")
                    return []
        except Exception as e:
            logger.error(f"获取版本列表时发生错误: {e}")
            return []
    
    def install_version(self, version_id, server_name, is_snapshot=False):
        """安装指定版本的服务器"""
        try:
            server_path = os.path.join(self.base_path, server_name)
            
            if is_snapshot:
                # 快照版本安装
                success, message = self._download_snapshot(version_id, server_path)
            else:
                # 正式版本安装
                from get_vanilla import download_version
                success, message = download_version(version_id, server_path)
            
            if success:
                logger.info(f"成功安装版本 {version_id} 到服务器 {server_name}")
                return True, message
            else:
                logger.error(f"安装失败: {message}")
                return False, message
        except Exception as e:
            logger.error(f"安装版本时发生错误: {e}")
            return False, str(e)
    
    def _download_snapshot(self, version_id, file_dir):
        """下载快照版本"""
        try:
            logger.info(f"开始下载快照版本: {version_id}")
            
            # 构建下载URL
            url = f"https://download.fastmirror.net/download/Vanilla/snapshot/{version_id}"
            logger.info(f"下载URL: {url}")
            
            # 发送请求
            response = requests.get(url, stream=True, timeout=30)
            response.raise_for_status()
            
            # 检查内容长度
            total_size = int(response.headers.get('content-length', 0))
            logger.info(f"文件总大小: {total_size} 字节")
            
            if total_size == 0:
                return False, "下载内容为空，可能版本不存在"
            
            # 确保目录存在
            makedirs(file_dir, exist_ok=True)
            
            # 构建文件名
            filename = f"Vanilla-snapshot-{version_id}.jar"
            file_path = join(file_dir, filename)
            
            # 下载文件
            downloaded_size = 0
            with open(file_path, "wb") as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
                        downloaded_size += len(chunk)
            
            # 验证下载完整性
            final_size = os.path.getsize(file_path)
            if final_size != total_size and total_size > 0:
                logger.warning(f"下载文件大小不匹配: 期望 {total_size}, 实际 {final_size}")
            
            if final_size == 0:
                os.remove(file_path)
                return False, "下载文件为空"
            
            if final_size < 1000000:  # 如果文件小于1MB，可能不是有效的服务器JAR
                # 检查文件内容
                with open(file_path, 'rb') as f:
                    header = f.read(4)
                    if header != b'PK\x03\x04':  # ZIP文件头
                        os.remove(file_path)
                        return False, "下载的文件不是有效的JAR文件"
            
            # 创建server.jar的符号链接或复制文件
            server_jar_path = join(file_dir, "server.jar")
            if os.path.exists(file_path):
                # 如果是Windows，直接复制文件
                # 如果是Unix-like系统，可以创建符号链接
                import platform
                if platform.system() == "Windows":
                    shutil.copy2(file_path, server_jar_path)
                else:
                    if os.path.exists(server_jar_path):
                        os.remove(server_jar_path)
                    os.symlink(filename, server_jar_path)
                
                logger.info(f"快照版本下载成功: {filename}, 文件大小: {final_size} 字节")
                return True, f"下载 {version_id} 成功"
            else:
                return False, "下载文件不存在"
                
        except requests.exceptions.RequestException as e:
            error_msg = f"下载请求失败: {e}"
            logger.error(error_msg)
            return False, error_msg
        except Exception as e:
            error_msg = f"下载快照时发生错误: {e}"
            logger.error(error_msg)
            return False, error_msg
    
    def delete_version(self, server_name):
        """删除服务器版本"""
        try:
            server_path = os.path.join(self.base_path, server_name)
            if os.path.exists(server_path):
                shutil.rmtree(server_path)
                logger.info(f"已删除服务器 {server_name}")
                return True
            else:
                logger.warning(f"服务器 {server_name} 不存在")
                return False
        except Exception as e:
            logger.error(f"删除服务器时发生错误: {e}")
            return False
    
    def list_installed_versions(self):
        """列出已安装的服务器版本"""
        try:
            servers = []
            for item in os.listdir(self.base_path):
                server_path = os.path.join(self.base_path, item)
                if os.path.isdir(server_path):
                    # 检查是否有server.jar或Vanilla-release-*.jar或Vanilla-snapshot-*.jar
                    jar_path = os.path.join(server_path, "server.jar")
                    if os.path.exists(jar_path):
                        servers.append(item)
                    else:
                        # 检查Vanilla jar文件
                        import glob
                        jar_files = glob.glob(os.path.join(server_path, "Vanilla-*.jar"))
                        if jar_files:
                            servers.append(item)
            return servers
        except Exception as e:
            logger.error(f"列出已安装版本时发生错误: {e}")
            return []