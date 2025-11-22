import os
import subprocess
import time
import threading
import logging
import shutil
import glob
from PyQt6.QtCore import QObject, pyqtSignal
from mcstatus import JavaServer

from managers.config_manager import ConfigManager
from managers.server_settings_manager import ServerSettingsManager

logger = logging.getLogger(__name__)

class ServerController(QObject):
    # 定义信号
    server_output = pyqtSignal(str, str)  # server_name, output
    server_state_changed = pyqtSignal(str, str)  # server_name, state
    eula_acceptance_required = pyqtSignal(str, str)  # server_name, eula_content
    
    def __init__(self, base_path="./data/servers"):
        super().__init__()
        self.base_path = base_path
        self.running_servers = {}
        self.config_manager = ConfigManager(base_path)
        self.settings_manager = ServerSettingsManager(base_path)
    
    def start_server(self, server_name, java_path="java", xmx="2G", xms="1G", extra_args=""):
        """启动服务器（非阻塞版本）"""
        # 快速检查是否已在运行，避免创建不必要的线程
        if server_name in self.running_servers:
            logger.warning(f"服务器 {server_name} 已在运行")
            self.server_output.emit(server_name, "警告: 服务器已在运行")
            return False
            
        # 启动一个新线程来执行实际的服务器启动逻辑
        server_start_thread = threading.Thread(
            target=self._start_server_in_thread,
            args=(server_name, java_path, xmx, xms, extra_args),
            daemon=True
        )
        server_start_thread.start()
        
        # 立即返回，避免阻塞UI
        logger.info(f"已开始服务器 {server_name} 的启动流程（非阻塞模式）")
        self.server_output.emit(server_name, "正在准备启动服务器...")
        return True
    
    def _start_server_in_thread(self, server_name, java_path="java", xmx="2G", xms="1G", extra_args=""):
        """在线程中执行服务器启动的实际逻辑"""
        try:
            server_path = os.path.join(self.base_path, server_name)
            
            # 详细的路径检查
            if not os.path.exists(server_path):
                error_msg = f"服务器目录不存在: {server_path}"
                logger.error(error_msg)
                self.server_output.emit(server_name, f"错误: {error_msg}")
                return
            
            # 优先使用设置中保存的Java路径
            settings = self.settings_manager.get_server_settings(server_name)
            saved_java_path = settings.get("java_path", None)
            if saved_java_path and os.path.exists(saved_java_path):
                java_path = saved_java_path
                logger.info(f"使用保存的Java路径: {java_path}")
            elif java_path:
                logger.info(f"使用传入的Java路径: {java_path}")
            else:
                logger.warning(f"未找到保存的Java路径，使用默认Java")
                java_path = "java"
            
            # 首先检查Java是否可用
            from core.java_manager import JavaManager
            java_manager = JavaManager()
            if not java_manager.is_java_available(java_path):
                error_msg = f"Java路径不可用: {java_path}。请检查Java安装并在设置中配置正确的Java路径。"
                logger.error(error_msg)
                self.server_output.emit(server_name, f"错误: {error_msg}")
                return
            
            # 查找server.jar文件
            jar_path = self._find_server_jar(server_path)
            if not jar_path:
                error_msg = f"服务器JAR文件不存在。请检查服务器安装。目录: {server_path}"
                logger.error(error_msg)
                self.server_output.emit(server_name, f"错误: {error_msg}")
                
                # 列出目录内容以便调试
                try:
                    files = os.listdir(server_path)
                    file_list = ", ".join(files) if files else "空目录"
                    self.server_output.emit(server_name, f"目录内容: {file_list}")
                except Exception as e:
                    self.server_output.emit(server_name, f"无法列出目录内容: {e}")
                
                return
            
            # 检查JAR文件大小
            jar_size = os.path.getsize(jar_path)
            logger.info(f"JAR文件大小: {jar_size} 字节")
            if jar_size < 1000:  # 如果文件太小，可能下载不完整
                error_msg = f"JAR文件可能下载不完整，文件大小只有 {jar_size} 字节"
                logger.error(error_msg)
                self.server_output.emit(server_name, f"错误: {error_msg}")
                return
            
            # 检查EULA状态 - 新增手动确认逻辑
            eula_accepted = self._check_and_prompt_eula(server_name, server_path)
            if not eula_accepted:
                logger.warning(f"用户未接受EULA，取消启动服务器 {server_name}")
                self.server_output.emit(server_name, "启动取消: 用户未接受Minecraft EULA")
                return
            
            # 获取服务器设置
            server_settings = self.settings_manager.get_server_settings(server_name)
            java_args = server_settings.get("java_args", f"-Xmx{xmx} -Xms{xms}")
            
            # 构建启动命令 - 使用绝对路径
            cmd = [
                java_path
            ]
            
            # 添加Java参数
            if java_args:
                cmd.extend(java_args.split())
            
            # 添加JAR文件和其他参数
            cmd.extend([
                "-jar", os.path.abspath(jar_path),
                "nogui"
            ])
            
            # 添加额外参数
            if extra_args:
                cmd.extend(extra_args.split())
            
            logger.info(f"启动命令: {' '.join(cmd)}")
            logger.info(f"工作目录: {os.path.abspath(server_path)}")
            logger.info(f"Java路径: {java_path}")
            logger.info(f"JAR路径: {os.path.abspath(jar_path)}")
            logger.info(f"Java参数: {java_args}")
            
            self.server_output.emit(server_name, f"启动命令: {' '.join(cmd)}")
            self.server_output.emit(server_name, f"工作目录: {os.path.abspath(server_path)}")
            self.server_output.emit(server_name, f"Java参数: {java_args}")
            
            # 启动服务器进程
            try:
                process = subprocess.Popen(
                    cmd,
                    cwd=os.path.abspath(server_path),
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,  # 单独捕获stderr
                    stdin=subprocess.PIPE,
                    universal_newlines=True,
                    bufsize=1,
                    text=True
                )
            except Exception as e:
                error_msg = f"创建进程失败: {str(e)}"
                logger.error(error_msg)
                self.server_output.emit(server_name, f"错误: {error_msg}")
                return
            
            # 保存进程信息
            self.running_servers[server_name] = {
                "process": process,
                "start_time": time.time(),
                "java_path": java_path,
                "java_args": java_args,
                "extra_args": extra_args,
                "last_player_check": 0,  # 记录上次玩家检查时间
                "cached_players": "0/0"  # 缓存玩家信息
            }
            
            # 启动线程读取输出
            output_thread = threading.Thread(
                target=self._read_server_output,
                args=(server_name, process),
                daemon=True
            )
            output_thread.start()
            
            # 启动线程读取错误输出
            error_thread = threading.Thread(
                target=self._read_server_error,
                args=(server_name, process),
                daemon=True
            )
            error_thread.start()
            
            logger.info(f"服务器 {server_name} 进程已启动")
            self.server_output.emit(server_name, "服务器进程已启动，等待输出...")
            self.server_state_changed.emit(server_name, "running")
            
        except Exception as e:
            logger.error(f"启动服务器失败: {e}")
            self.server_output.emit(server_name, f"错误: 启动失败 - {str(e)}")
        finally:
            if server_name in self.running_servers:
                logger.info(f"服务器 {server_name} 启动流程完成")
    
    def _check_and_prompt_eula(self, server_name, server_path):
        """检查EULA状态并提示用户确认"""
        eula_path = os.path.join(server_path, "eula.txt")
        
        # 如果EULA文件不存在，需要用户确认
        if not os.path.exists(eula_path):
            logger.info(f"EULA文件不存在，需要用户确认: {eula_path}")
            
            # 读取EULA内容
            eula_content = self._get_eula_content()
            
            # 发送信号要求UI显示EULA确认对话框
            self.eula_acceptance_required.emit(server_name, eula_content)
            
            # 这里需要等待UI层的响应，但由于是异步的，我们需要在UI层处理
            # UI层会调用 accept_eula 方法来设置EULA
            return False
        
        # 检查EULA内容
        try:
            with open(eula_path, 'r', encoding='utf-8') as f:
                eula_content = f.read()
            
            if 'eula=true' in eula_content.lower():
                logger.info(f"EULA已接受: {eula_path}")
                return True
            else:
                logger.info(f"EULA未接受，需要用户确认: {eula_path}")
                
                # 读取EULA内容
                eula_text = self._get_eula_content()
                
                # 发送信号要求UI显示EULA确认对话框
                self.eula_acceptance_required.emit(server_name, eula_text)
                return False
                
        except Exception as e:
            logger.warning(f"检查EULA失败: {e}")
            # 如果读取失败，也需要用户确认
            eula_text = self._get_eula_content()
            self.eula_acceptance_required.emit(server_name, eula_text)
            return False
    
    def _get_eula_content(self):
        """获取EULA内容"""
        return """（注意：此协议为Mojang对于Minecraft的EULA协议，而非本启动器协议！）
<div class="MC_Link_Style_RichText">
                    <h1><b>Minecraft&nbsp;最终用户许可协议&nbsp;(“EULA”)<br>
 &nbsp;</b></h1>
<h2><b>概述</b></h2>
<p>本 EULA 是您和我们（Mojang AB 和微软公司或（如适用）下文的“企业信息”一节列出的其当地关联公司之一）之间达成的法律协议。您应该阅读完整内容，但此处简要总结了一些要点以便为您提供指导，完整条款和条件仍然适用。</p>
<ul>
<li>本 Minecraft EULA 和<a href="https://www.microsoft.com/servicesagreement" data-bi-id="n1a3" data-bi-ct="text" data-bi-cn="微软服务协议" data-bi-ecn="微软服务协议">微软服务协议</a>共同适用于所有 Minecraft 服务。</li>
<li>您的内容为您所有，但请负责任和安全地分享它。</li>
<li>我们的社区标准帮助我们建立一个对所有人开放和安全的社区。</li>
<li>您可以开发工具、插件和服务，前提是它们看起来不是官方项目或者看起来未经过我们批准，例如不使用我们的徽标。</li>
<li>未经我们允许，请勿分发或将我们创建的任何内容用于商业用途。</li>
<li>我们会尽可能做到公开、诚实和相信他人，希望您对我们也是如此。</li>
</ul>
<p>本 EULA 适用于所有 Minecraft 网站、软件、体验和服务（简称“服务”），但&nbsp;<a href="https://shop.minecraft.net/" data-bi-id="n2a3" data-bi-ct="text" data-bi-cn="minecraft shop" data-bi-ecn="minecraft shop">Minecraft Shop</a>&nbsp;和&nbsp;<a href="https://education.minecraft.net/" data-bi-id="n3a3" data-bi-ct="text" data-bi-cn="minecraft education" data-bi-ecn="minecraft education">Minecraft Education</a>&nbsp;除外，它们有各自的独立条款。<b></b></p>
<h2><b>简介</b></h2>
<p>如果您购买、下载或使用我们的任何服务，或者如果您点击接受本 EULA，则意味着您同意本 Minecraft EULA 和<a href="https://www.microsoft.com/servicesagreement" data-bi-id="n4a3" data-bi-ct="text" data-bi-cn="微软服务协议" data-bi-ecn="微软服务协议">微软服务协议</a>，因此请仔细阅读它们。如果您是未成年人，在理解这些条款和条件方面有困难，请要求您的父母或法定监护人解释，尤其是在您的父母或法定监护人负责创建您的微软帐户并代表您接受所有条款时。请记得不时查阅本文和<a href="https://www.microsoft.com/servicesagreement" data-bi-id="n5a3" data-bi-ct="text" data-bi-cn="微软服务协议" data-bi-ecn="微软服务协议">微软服务协议</a>，因为我们可能更新这些条款和条件，此类更新将在您下次使用我们的服务时生效。<b></b></p>
<h2><b>帐户条款</b></h2>
<p>对于微软平台（包括我们的网站、微软商店和 Xbox），我们的游戏需要使用微软帐户，并且通过我们的网站、微软商店或 Xbox 购买游戏或 Minecraft Realms 订阅也需要微软帐户。<a href="https://www.microsoft.com/servicesagreement" data-bi-id="n6a3" data-bi-ct="text" data-bi-cn="微软服务协议" data-bi-ecn="微软服务协议">微软服务协议</a>包含适用于您的微软帐户的所有条款。<b></b></p>
<p>如果您通过不需要微软帐户的平台购买我们的游戏，如&nbsp;Sony PlayStation、Nintendo、Apple iOS、Google Play&nbsp;或&nbsp;Steam，请查看这些平台的条款，因为它们将适用于您的购买。<a href="https://www.microsoft.com/servicesagreement" data-bi-id="n7a3" data-bi-ct="text" data-bi-cn="微软服务协议" data-bi-ecn="微软服务协议">微软服务协议</a>仍可能适用于您在我们的服务中使用微软帐户的情况（如跨平台游戏和&nbsp;Minecraft Realms）。<br>
</p>
<p>Minecraft Education&nbsp;是一个例外。Minecraft Education&nbsp;通过与购买&nbsp;Minecraft Education&nbsp;供您使用的学校或组织签订的团体协议提供，因此请查看您的团体的法律协议条款。</p>
<p><a href="https://shop.minecraft.net/" data-bi-id="n8a3" data-bi-ct="text" data-bi-cn="minecraft shop" data-bi-ecn="minecraft shop">Minecraft Shop</a>&nbsp;是另一个例外。Minecraft Shop 由我们在 Snow Commerce 的朋友管理，他们不属于我们或微软。请查看他们的条款和条件，因为这些条款和条件适用于您在 Minecraft Shop 的购买行为。<b></b></p>
<p>如果您过去注册了 Mojang 账户，您必须迁移到微软帐户才能继续使用这些服务。您可以在此找到存档的旧 Mojang 帐户条款：<a href="http://aka.ms/archivedterms" data-bi-id="n9a3" data-bi-ct="text" data-bi-cn="mojang 帐户条款" data-bi-ecn="mojang 帐户条款">Mojang 帐户条款</a>。<b></b></p>
<h2><b>您可以和不可以用&nbsp;Minecraft&nbsp;软件和内容做的事情</b></h2>
<p>您购买我们的游戏后，可以下载、安装和畅玩这些游戏。对于 Minecraft：Java 版的 服务器版本，您可以将其安装在服务器上并主持在线游戏。</p>
<p>但是，除非我们明确同意，否则您不得分发我们创建的任何内容。“分发我们创建的任何内容”是指：</p>
<ul>
<li>向任何其他人提供我们的游戏软件或内容；</li>
<li>将我们创建的任何内容用于商业用途；</li>
<li>试图通过我们创建的任何内容赚钱；或者</li>
<li>允许其他人以不公平或不合理的方式访问我们创建的任何内容。</li>
</ul>
<p>因此，为清楚起见，“游戏”或“我们提供的内容”包括但不限于服务以及我们将来可能发布的任何其他游戏。它还包括游戏的更新、补丁、可下载内容、市场内容、加载项或修改版本、这些内容的一部分、商品、视听内容，或我们提供的任何其他内容。</p>
<p>除此之外，我们对您做的事情要求非常宽松，事实上我们鼓励您做一些很酷的事情，只是不要做我们规定不能做的那些事情即可。我们已制定详细的&nbsp;<a href="http://aka.ms/MCUsageGuidelines" data-bi-id="n10a3" data-bi-ct="text" data-bi-cn="minecraft 使用准则" data-bi-ecn="minecraft 使用准则">Minecraft 使用准则</a>，说明您可以或不可以使用我们提供的内容（包括我们游戏的截图和录制的视频）做哪些事情。这些 Minecraft 使用准则是我们给予社区的额外权限，以鼓励创造力和社区互动，但我们保留更改它们或撤回权限的权利，尤其是当我们看到有人利用或滥用这些权限时。Minecraft 使用准则经常更改，并且我们有权在任何时候撤回其中的权限，而不另行通知。</p>
<h2><b>使用&nbsp;mod</b></h2>
<p>如果您已购买 Minecraft：Java 版，您可以尽情试用或通过改动、添加工具或插件（我们统称为“Mod”）来修改它。所谓“Mod”是指您或其他人的原创作品，不包含我们有版权的代码或内容的实质部分。当您将您的 Mod 与 Minecraft：Java 版 进行组合时，我们将这种组合称为游戏的“Mod 版本”。我们对哪些内容构成 Mod、哪些不构成 Mod 拥有最终决定权。您不得分发我们的游戏或软件的任何 Mod 版本，如果您没有使用 Mod 来恶意破坏，我们将不甚感激。基本上，Mod 可以分发；游戏客户端或服务器软件的 Mod 版本的入侵版本不可以分发。</p>
<p>您从头开始为 Minecraft：Java 版创建的 任何 Mod 均归您所有（包括事先运行的 Mod 和内存中 Mod），您可以对它们执行任何所需操作，只要您不通过出售它们来赚钱/尝试通过它们赚钱，并且不分发游戏的 Mod 版本即可。记住，Mod 是您的原创作品，不包含我们代码或内容的实质部分。您只拥有您创建的内容，而不拥有我们的代码或内容。</p>
<p>当我们更新游戏时，一些更改可能不太适用于其他软件，例如 Mod。我们对此表示遗憾，但我们不会对此承担责任。如果您遇到这种情况，请尝试运行较旧版本。</p>
<p>为了确保我们游戏的完整性，我们需要所有游戏下载和更新都来自我们授权的来源：我们还需要确保第三方工具/服务看起来不是“官方的”，因为我们无法保证它们的质量。这是我们对 Minecraft 客户承担的责任的一部分。请确保您阅读了我们的&nbsp;<a href="http://aka.ms/MCUsageGuidelines" data-bi-id="n11a3" data-bi-ct="text" data-bi-cn="minecraft 使用准则" data-bi-ecn="minecraft 使用准则">Minecraft 使用准则</a>，因为我们可能去除违反 Minecraft 使用准则的 Mod 或其他软件。</p>
<h2><b>目录</b></h2>
<p><a href="https://www.microsoft.com/servicesagreement" data-bi-id="n12a3" data-bi-ct="text" data-bi-cn="微软服务协议" data-bi-ecn="微软服务协议">微软服务协议</a>规定“您对您的内容拥有所有权”，这适用于 Minecraft。我们不拥有您创造的原始内容。不过，我们将拥有我们的财产和作品的副本（或实质性副本）和衍生品，但是，如果您创造了原始内容，则不归我们拥有。现举例如下：</p>
<ul>
<li>单一的 Minecraft 方块（包括其纹理和其“外观”）– 归我们拥有；</li>
<li>您创造的有过山车穿过的哥特式大教堂 – 不归我们拥有。</li>
</ul>
<h2><b>网络安全</b></h2>
<p><b>如果您在我们的游戏中与人们交谈，请当心。无论是您还是我们都很难确定人们说的哪些话是真的，甚至很难确定人们实际上是否与其所声称的身份相符。在披露有关您自己的信息之前，始终应该三思。</b></p>
<p>我们在<a href="https://www.microsoft.com/en-us/DigitalSafety/resources" target="_blank" data-bi-id="n13a3" data-bi-ct="text" data-bi-cn="此处" data-bi-ecn="此处">此处</a>提供有用的资源，可以帮助您安全地使用互联网。</p>
<h2><b>MINECRAFT&nbsp;的社区标准</b></h2>
<p>作为 Xbox 游戏工作室，Mojang 工作室确认&nbsp;<a href="https://www.xbox.com/legal/community-standards" data-bi-id="n14a3" data-bi-ct="text" data-bi-cn="xbox 社区标准" data-bi-ecn="xbox 社区标准">Xbox 社区标准</a>，参与 Minecraft 社区的所有 Minecraft 玩家应对遵循这些标准负责。这些 Minecraft 社区标准是对 Xbox 社区标准的补充，是我们保持 Minecraft 社区安全和有趣的价值观的声明。<br>
</p>
<h2><b>我们的价值观</b></h2>
<p>包容的精神存在于我们的价值观，它是维持充满活力和热情的社区的关键。</p>
<ol>
<li>Minecraft 适合每个人</li>
<li>多元化是我们社区的动力</li>
<li>与他人一起玩游戏应该是安全和包容的</li>
<li>这里没有仇恨的容身之地</li>
</ol>
<h2><b>Minecraft&nbsp;适合每个人，而多元化是我们社区的动力</b></h2>
<ul>
<li>Minecraft 在世界各国均有销售，因此我们的平台必须让所有背景的人都感到安全和包容。</li>
<li>Minecraft 社区的每个玩家都应该有一个展示真实自我的地方，并在一个包容所有人的环境中建造、制作、创造和表达自己。我们渴望成为一个社区，让所有人都可以享受 Minecraft 带来的乐趣。</li>
<li>Minecraft 社区是您的社区，同时也是其他人的社区。请务必以礼貌和尊重的态度表达意见。不要像苦力怕一样爆掉！</li>
</ul>
<h2><b>与他人一起玩游戏应该是安全和包容的，这里没有仇恨的容身之地</b></h2>
<ul>
<li>为了确保每个人在 Minecraft 社区受到欢迎和包容，我们对仇恨言论、恐怖主义或暴力极端主义内容、欺凌、骚扰、性引诱、欺诈或威胁他人采取零容忍政策。</li>
<li>您用 Minecraft 制作的 mod、皮肤、建筑、realm、资料包和其他内容，是展示对您有意义的内容和表达您的创造力的好方法。然而，我们不允许出现描绘仇恨或极端偏见或鼓励非法活动的内容。</li>
<li>欺诈是指为个人或经济利益而使用欺骗或虚假陈述的任何企图。实施欺诈的人规避了为每个人保持公平和财务安全的程序。<b></b></li>
</ul>
<p>Minecraft 的世界由玩家建立，并为玩家服务。无论您是在创意模式中建造最宏伟的城堡，还是在生存模式中努力打倒末影龙，玩家的安全是 Mojang 的首要任务，其目的是确保每个人在以自己的方式作出贡献时感到安全。</p>
<p>我们保留暂停或永久禁止任何违反这些社区标准或本 EULA 的权利。欲详细了解我们的管理政策，如何举报玩家，以及如何对有关您帐户的主动强制执行措施提出上诉，请点击<a href="https://www.minecraft.net/community-standards" data-bi-id="n15a3" data-bi-ct="text" data-bi-cn="此处" data-bi-ecn="此处">此处</a>。</p>
<h2><b>REALMS</b></h2>
<p>Minecraft Realm（简称“Realm”）是我们的在线服务，允许玩家在由我们托管的专用服务器上与其他玩家一起游戏。Realm 不包括在您购买的 Minecraft 中；它是游戏的附加功能。我们只在与服务兼容的帐户、设备、平台和各版本的 Minecraft 上提供 Realm。Realm 需要带有 Xbox Live 资料的微软帐户；某些国家可能对微软帐户提供 Xbox Live 资料的对象和方式有限制。</p>
<p>Realm 是一种订购服务，费用将于订购时在相应的购买页面和/或平台上详细说明，或者费用就是兑换卡或礼品卡的购买价格。在购买 Realm 时，还将适用相应的购买页面、平台、兑换卡和/或礼品卡的条款和条件。Realm 是一种服务，一旦您的 Realm 可供使用，即表示您开始享受此服务。如果您在购买后决定取消您的 Realm，您的取消将受到适用的商店或平台规则的约束。</p>
<p>在获取您的 Realm 之后，您将有权访问一个专用 Realm，您可以在 Realm 上自己玩 Minecraft，或者您可以邀请其他几个玩家和您一起玩 Minecraft（数量取决于您获取的 Realm 的版本）。不过，您<b>不能</b>执行以下操作：</p>
<ul>
<li>出售、租赁、出租、转让、赠送或以其他方式处理您的 Realm 访问权限，或者接受财务、商业或其他利益让其他人使用您的 Realm。</li>
</ul>
<p>正如我们在“内容”一节提到的，您的内容（例如，您创建的世界）仍归您所有。然而，我们保留我们的 Minecraft 知识产权的所有权，其中包括游戏本身（包括其内容，如我们的方块的纹理和我们的角色皮肤）和我们的服务，以及各自的衍生品。当您为使用 Realm 付费时，您并没有购买支持您的 Realm 的物理服务器硬件的所有权，您购买的是根据本 EULA 使用 Realm 的许可。您拥有的与 Realm 相关的唯一权限就是本 EULA 中规定的权限，以及您依照法律拥有的具体法定例外和权利（包括所谓的公平使用或公平交易的权利），但它们通常适用于您的内容而非 Realm 本身。</p>
<p>某些版本的 Realm 可能允许您备份您的 Realm 的数据，在这种情况下，您可以将数据下载到您的设备，并在您自己（合法）的 Minecraft 版本中使用。</p>
<p>因为我们为用户提供了在其 Realm 内创建自己世界的自由，而且在技术上我们不可能监控 Realm 内的所有用户内容，请注意：</p>
<ul>
<li>除非我们另外指明，否则任何用户内容中表达的观点均属于各个作者或创作者的观点，而不是我们或与我们关联的任何人的观点；</li>
<li>我们对于所有用户内容不承担任何责任（并且根据适用的法律及在适用法律允许的范围内，我们对所有用户内容不作任何保证或声明，而且不承担所有责任），包括其中表达的任何评论、意见或言论；</li>
<li>您使用 Minecraft Realm，即表明您承认我们没有责任监督或审查任何用户内容中的具体内容，并且所有用户内容是在不要求我们行使任何控制或判断的基础上提供的；</li>
<li>当您与其他玩家交流时，不要邀请您未曾实际相见的人与您实际相见。</li>
</ul>
<p>不过，如果我们认为适当（例如，因为您违反了这些条款或者我们收到我们认为能够证明此类行为的投诉），我们可以删除、拒绝或暂停您访问任何用户内容，以及取消或者暂停您发布、提供或访问用户内容的能力，包括取消或暂停您访问您的 Realm 或其他 Realm。如果以及在我们实际知道用户内容和 Realm 违法时，我们还将迅速采取行动，删除或禁止访问这些用户内容。</p>
<h2><b>隐私</b></h2>
<p><a href="https://go.microsoft.com/fwlink/?LinkId=521839" data-bi-id="n16a3" data-bi-ct="text" data-bi-cn="微软隐私声明" data-bi-ecn="微软隐私声明">微软隐私声明</a>适用于所有 Minecraft 服务。唯一的例外是&nbsp;<a href="https://shop.minecraft.net/" data-bi-id="n17a3" data-bi-ct="text" data-bi-cn="minecraft shop" data-bi-ecn="minecraft shop">Minecraft Shop</a>，它由我们在 Snow Commerce 的朋友管理，他们不属于我们或微软。请查看他们的条款和条件，因为其条款将适用于您对 Minecraft Shop 的使用。</p>
<h2><b>一般条款</b></h2>
<p>您当地的法律可能会赋予您本 EULA 无法更改的权利；如果是这样情况，本 EULA 将在法律允许的范围内适用。</p>
<p>如果有适当理由，我们可能会不时更改本 EULA，例如更改我们的游戏、惯例或法律义务。但这些更改只在法律允许的范围内生效。在后一种情况下，我们会在更改生效前通知您，方法是在我们的网站上张贴通知，或者通过其他合理的方式。虽然在这方面我们会尽量做到公平，但有时法律会有变化，或者有人会做一些影响游戏的其他用户的事情，因此我们需要禁止这种行为。</p>
<p>如果您向我们提出有关 Minecraft 的建议，则该建议是免费的，我们没有义务接受或考虑。这意味着我们可以通过所需的任何方式使用或不使用您的建议，且不必向您支付报酬。如果您认为我们应为您的建议支付报酬，那么除非您提前告诉我们您希望得到报酬<b>并且</b>我们已经以书面形式回复，要求您提交该建议，否则请不要将您的建议告诉我们。</p>
<p>如果您想通知我们您认为有人正在侵犯您在我们服务上的知识产权，请在<a href="https://www.microsoft.com/info/cpyrtInfrg.aspx" data-bi-id="n18a3" data-bi-ct="text" data-bi-cn="此处" data-bi-ecn="此处">此处</a>提交通知。在适当的情况下，我们可能会终止屡次侵权的用户的帐户。我们保留根据我们自己的判断撤下任何内容的权利。</p>
<h2>公司信息</h2>
<p>Mojang AB<br>
Söder Mälarstrand 43<br>
SE-11825, Stockholm<br>
Sweden<br>
Organization number: 556819-2388</p>
<p>Microsoft Corporation<br>
One Microsoft Way<br>
Redmond, WA 98052-6399, U.S.A</p>
<p>对于巴西的用户：<br>
Microsoft do Brasil Importação e Comércio de Software e Video Games Ltda. &nbsp;<br>
Avenida Nações Unidas, 12901<br>
City of Sao Pãulo, State of Sao Pãulo, 04578-000, Brazil&nbsp;</p>

                </div>
"""
    
    def accept_eula(self, server_name, accepted=True):
        """接受EULA"""
        try:
            if self.config_manager.configure_eula(server_name, accepted):
                logger.info(f"EULA已{'接受' if accepted else '拒绝'} for {server_name}")
                return True
            else:
                logger.error(f"配置EULA失败 for {server_name}")
                return False
        except Exception as e:
            logger.error(f"接受EULA时发生错误: {e}")
            return False
    
    def _find_server_jar(self, server_path):
        """查找服务器JAR文件"""
        # 首先检查server.jar
        jar_path = os.path.join(server_path, "server.jar")
        if os.path.exists(jar_path):
            logger.info(f"找到server.jar: {jar_path}")
            return jar_path
        
        # 查找Vanilla-release-*.jar
        jar_files = glob.glob(os.path.join(server_path, "Vanilla-release-*.jar"))
        if jar_files:
            jar_path = jar_files[0]
            logger.info(f"找到Vanilla-release JAR: {jar_path}")
            # 复制为server.jar以便后续使用
            new_jar_path = os.path.join(server_path, "server.jar")
            shutil.copy2(jar_path, new_jar_path)
            logger.info(f"已将 {os.path.basename(jar_path)} 复制为 server.jar")
            return new_jar_path
        
        # 查找Vanilla-snapshot-*.jar
        jar_files = glob.glob(os.path.join(server_path, "Vanilla-snapshot-*.jar"))
        if jar_files:
            jar_path = jar_files[0]
            logger.info(f"找到Vanilla-snapshot JAR: {jar_path}")
            # 复制为server.jar以便后续使用
            new_jar_path = os.path.join(server_path, "server.jar")
            shutil.copy2(jar_path, new_jar_path)
            logger.info(f"已将 {os.path.basename(jar_path)} 复制为 server.jar")
            return new_jar_path
        
        # 查找任何其他JAR文件
        jar_files = glob.glob(os.path.join(server_path, "*.jar"))
        if jar_files:
            jar_path = jar_files[0]
            logger.info(f"找到其他JAR文件: {jar_path}")
            return jar_path
        
        logger.error(f"在目录 {server_path} 中未找到任何JAR文件")
        return None
    
    def _read_server_output(self, server_name, process):
        """读取服务器标准输出"""
        try:
            logger.info(f"开始读取服务器 {server_name} 的标准输出")
            unicode_decode_error_count = 0
            
            while True:
                try:
                    output = process.stdout.readline()
                except UnicodeDecodeError as e:
                    if unicode_decode_error_count >= 5:
                        logger.fatal(f"UnicodeDecodeError, info: {e}, fatal.")
                        raise Exception(f"UnicodeDecodeError, info: {e}, fatal.")
                    logger.error(f"UnicodeDecodeError, info: {e}, skipped.")
                    unicode_decode_error_count += 1
                    continue
                if output == '' and process.poll() is not None:
                    break
                if output:
                    output = output.strip()
                    logger.info(f"[{server_name} STDOUT] {output}")
                    self.server_output.emit(server_name, output)
            
            # 进程结束后的清理
            returncode = process.poll()
            if server_name in self.running_servers:
                del self.running_servers[server_name]
            
            logger.info(f"服务器 {server_name} 已停止，返回码: {returncode}")
            self.server_state_changed.emit(server_name, "stopped")
            
        except Exception as e:
            logger.error(f"读取服务器输出时发生错误: {e}")
            if server_name in self.running_servers:
                del self.running_servers[server_name]
            self.server_state_changed.emit(server_name, "stopped")
    
    def _read_server_error(self, server_name, process):
        """读取服务器错误输出"""
        try:
            logger.info(f"开始读取服务器 {server_name} 的错误输出")
            
            while True:
                error_output = process.stderr.readline()
                if error_output == '' and process.poll() is not None:
                    break
                if error_output:
                    error_output = error_output.strip()
                    logger.error(f"[{server_name} STDERR] {error_output}")
                    self.server_output.emit(server_name, f"错误: {error_output}")
            
        except Exception as e:
            logger.error(f"读取服务器错误输出时发生错误: {e}")
    
    def stop_server(self, server_name, force=False):
        """停止服务器"""
        try:
            if server_name not in self.running_servers:
                logger.warning(f"服务器 {server_name} 未在运行")
                return False
            
            process = self.running_servers[server_name]["process"]
            
            if not force:
                # 发送停止命令
                stop_command = self.settings_manager.get_stop_command(server_name)
                try:
                    process.stdin.write(f"{stop_command}\n")
                    process.stdin.flush()
                    logger.info(f"已向服务器 {server_name} 发送停止命令: {stop_command}")
                    self.server_output.emit(server_name, f"发送停止命令: {stop_command}")
                except Exception as e:
                    logger.warning(f"无法发送停止命令: {e}")
                    force = True  # 如果发送命令失败，强制停止
            
            if force:
                # 强制终止
                logger.warning(f"强制停止服务器 {server_name}")
                process.terminate()
            
            # 等待进程结束
            try:
                returncode = process.wait(timeout=30)
                logger.info(f"服务器 {server_name} 已停止，返回码: {returncode}")
                return True
            except subprocess.TimeoutExpired:
                # 如果正常停止超时，强制杀死
                logger.warning(f"服务器 {server_name} 停止超时，强制杀死")
                process.kill()
                returncode = process.wait()
                logger.warning(f"服务器 {server_name} 已强制杀死，返回码: {returncode}")
                return True
        except Exception as e:
            logger.error(f"停止服务器失败: {e}")
            return False
    
    def restart_server(self, server_name):
        """重启服务器"""
        if self.stop_server(server_name):
            # 等待一段时间确保进程完全停止
            time.sleep(3)
            server_info = self.running_servers.get(server_name, {})
            java_path = server_info.get("java_path", "java")
            java_args = server_info.get("java_args", "-Xmx2G -Xms1G")
            extra_args = server_info.get("extra_args", "")
            return self.start_server(server_name, java_path, "", "", extra_args)
        return False
    
    def send_command(self, server_name, command):
        """向服务器发送命令"""
        try:
            if server_name not in self.running_servers:
                logger.warning(f"服务器 {server_name} 未在运行")
                return False
            
            process = self.running_servers[server_name]["process"]
            process.stdin.write(f"{command}\n")
            process.stdin.flush()
            logger.info(f"向服务器 {server_name} 发送命令: {command}")
            self.server_output.emit(server_name, f"发送命令: {command}")
            return True
        except Exception as e:
            logger.error(f"发送命令失败: {e}")
            return False
    
    def get_server_status(self, server_name):
        """获取服务器状态"""
        if server_name in self.running_servers:
            uptime = time.time() - self.running_servers[server_name]["start_time"]
            hours = int(uptime // 3600)
            minutes = int((uptime % 3600) // 60)
            seconds = int(uptime % 60)
            
            # 获取内存使用信息
            process = self.running_servers[server_name]["process"]
            memory_info = ""
            try:
                import psutil
                ps_process = psutil.Process(process.pid)
                memory_usage = ps_process.memory_info().rss / 1024 / 1024  # MB
                memory_info = f"{memory_usage:.1f}MB"
            except (ImportError, psutil.NoSuchProcess):
                memory_info = "未知"
            
            return {
                "status": "running",
                "uptime": f"{hours:02d}:{minutes:02d}:{seconds:02d}",
                "uptime_seconds": uptime,
                "java_path": self.running_servers[server_name]["java_path"],
                "java_args": self.running_servers[server_name].get("java_args", ""),
                "memory": memory_info,
                "players": self._get_online_players(server_name)  # 需要实现在线玩家获取
            }
        else:
            return {
                "status": "stopped",
                "uptime": "00:00:00",
                "uptime_seconds": 0,
                "java_path": "",
                "java_args": "",
                "memory": "0MB",
                "players": "0/0"
            }
    
    def _get_online_players(self, server_name):
        """获取在线玩家信息（带缓存机制，避免频繁网络调用阻塞UI）"""
        # 检查是否有缓存，如果缓存存在且未过期，直接返回缓存值
        if (server_name in self.running_servers and 
            'cached_players' in self.running_servers[server_name] and 
            'last_player_check' in self.running_servers[server_name]):
            
            # 仅每5秒检查一次玩家状态，避免频繁网络调用
            current_time = time.time()
            if current_time - self.running_servers[server_name]['last_player_check'] < 5:
                return self.running_servers[server_name]['cached_players']
        
        # 启动一个新线程来执行实际的玩家查询，避免阻塞UI
        def check_players(): 
            try:
                # 获取服务器设置
                server_settings = self.settings_manager.get_server_settings(server_name)
                
                # 从设置中获取服务器的IP和端口，如果没有设置，则使用默认值
                ip = server_settings.get('ip', 'localhost')
                port = server_settings.get('port', 25565)
                
                # 构建服务器地址
                server_address = f"{ip}:{port}"
                
                # 使用mcstatus连接服务器
                server = JavaServer.lookup(server_address)
                
                # 获取服务器状态
                status = server.status()
                
                # 获取玩家数量信息
                online_players = status.players.online
                max_players = status.players.max
                
                # 格式化玩家信息
                players_info = f"{online_players}/{max_players}"
                
                # 更新缓存
                if server_name in self.running_servers:
                    self.running_servers[server_name]['cached_players'] = players_info
                    self.running_servers[server_name]['last_player_check'] = time.time()
                    
                return players_info
                
            except Exception as e:
                # 记录错误信息，但仅在调试模式下详细记录
                logger.debug(f"获取服务器 {server_name} 在线玩家信息失败: {e}")
                # 即使出错也更新缓存，避免重复尝试
                if server_name in self.running_servers:
                    self.running_servers[server_name]['cached_players'] = "0/0"
                    self.running_servers[server_name]['last_player_check'] = time.time()
                return "0/0"
        
        # 启动后台线程检查玩家
        threading.Thread(target=check_players, daemon=True).start()
        
        # 立即返回当前缓存的值或默认值
        if (server_name in self.running_servers and 
            'cached_players' in self.running_servers[server_name]):
            return self.running_servers[server_name]['cached_players']
        return "0/0"
    
    def get_running_servers(self):
        """获取所有运行中的服务器"""
        return list(self.running_servers.keys())
    
    def get_server_process_id(self, server_name):
        """
        获取服务器进程ID
        
        Args:
            server_name: 服务器名称
        
        Returns:
            int: 进程ID，如果服务器未运行则返回None
        """
        if server_name in self.running_servers:
            process = self.running_servers[server_name].get("process")
            if process:
                try:
                    return process.pid
                except Exception as e:
                    logger.error(f"获取服务器 {server_name} 进程ID失败: {e}")
        return None
    
    def force_stop_server(self, server_name):
        """强制停止服务器"""
        return self.stop_server(server_name, force=True)