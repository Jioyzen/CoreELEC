# S905X2 CoreELEC 22 NO 海报墙版

基于 [CoreELEC](https://github.com/CoreELEC/CoreELEC) 官方 `coreelec-22`，为以下三台 S905X2 盒子维护专用镜像。三台盒子统一维护海报墙版。

| 设备 | 源码分支 | 镜像文件名标识 |
| --- | --- | --- |
| 电焊哥 SEI500 · S905X2-K · RTL8822CS · 支持杜比视界 | [`sei500-8822cs`](https://github.com/Jioyzen/CoreELEC/tree/sei500-8822cs) | `SEI500` |
| 杰夫与友 Jeff2021 · S905X2-BU · RTL8822CS · PI.4333 | [`jiefu-bu-8822cs`](https://github.com/Jioyzen/CoreELEC/tree/jiefu-bu-8822cs) | `Jiefu-BU` |
| 杰夫与友 Jeff2021 Box 2.0 · S905X2-NU · RTL8822BS · PI.4371 | [`jiefu-nu-8822bs`](https://github.com/Jioyzen/CoreELEC/tree/jiefu-nu-8822bs)（默认分支） | `Jiefu-NU` |

镜像预置各自的设备树。请按板型和无线芯片选包，其他 S905X2 盒子的内存布局、无线配置和启动参数可能不同。

[下载最新版](https://github.com/Jioyzen/CoreELEC/releases/latest) · [构建记录](https://github.com/Jioyzen/CoreELEC/actions)

## CoreELEC 的 Amlogic-NO（New Order）更新的内容
有不少朋友问NO版本有哪些更新，与NG有啥区别，官方并没有统一的做总结，但是大致有以下区别：

CoreELEC 的 Amlogic-NO（New Order）相比 Amlogic-NG，属于一次底层平台的大规模升级，而不只是 Linux 内核从 4.9 升级到 5.15
1. 底层架构重构：64 位用户空间、Linux 5.15、更新的驱动和系统组件。
2. 视频播放改进：音画同步、字幕卡顿、杜比视界处理等。
3. 杜比视界 FEL 支持：NO 已经实现双层杜比视界，不再是 NG 独有的能力。
4. 设备支持扩大：支持更新的 Amlogic SoC，同时淘汰部分老芯片。
5. Kodi 22 与 FFmpeg 升级：媒体播放框架与解码组件更新。
6. 插件兼容性变化：原先 NG 上的 32 位二进制插件不能直接沿用。
但是实际效果需要自测，不代表所有设备都能工作正常，我这台S905X2就是个例子，遇到的问题并不少。

## 机型适配

- **SEI500 · S905X2-K**：修复启动与 HDMI 4K60 花屏、红外重载和 RTL8822CS 吞吐，适配关机红外唤醒及电源指示灯。保留完整 DV/FEL 解码与合成，修复部分 P7 FEL 影片 seek 或续播后的色块和绿线。
- **Jeff2021 · S905X2-BU**：适配显示交接、保留内存和 USB 控制器，修复 RTL8822CS 的 SDIO、蓝牙固件和遥控重复键策略。
- **Jeff2021 Box 2.0 · S905X2-NU**：使用独立 DTB。修正板载 SDIO 的 CMD11 电压切换，启用 SDR104，按 RTL8822BS 的 SDIO ID 自动加载带接收长度检查的厂商驱动，由网卡提供 MAC。补齐电源管理寄存器，禁用空的外置 MDIO 端口。此前运行中的盒子应用这些修复后，重启实测 Wi-Fi 单流上传约 470 Mbps、下载约 438 Mbps。

两台杰夫设备均沿用官方 CEC 默认配置，由官方加载器处理 TEE/DV 探测。SEI500 镜像内置对应的 `dovi.ko`。

## SEI500 启动和换盒联网

包含本次改动的 SEI500 镜像默认让 Kodi 立即启动，联网和校时在后台继续。
如果媒体库依赖开机即用的网络共享，可以在 Kodi 系统设置的电源管理中增加等待时间。
升级会保留手动设置的秒数。如仍有等待，请检查 `powermanagement.waitfornetwork` 是否显式设为 10。

SEI500 默认开启 Wi-Fi 后台扫描，优先走网线，并关闭 ConnMan 的外网探测。
系统允许使用网关校时，备用时间服务器为 `ntp.aliyun.com`、`cn.pool.ntp.org` 和 `0.pool.ntp.org`。
已有的 `/storage/.config/connman_main.conf` 优先于镜像内置配置。

### 让同一只 U 盘在多台 SEI500 上自动连接同一个 Wi-Fi

Kodi 普通配网记录包含网卡 MAC。只在一台盒子上使用时，照常配网即可。
如果经常换盒，首次启动后接网线，在 CE 开启 SSH，将下面的 IP 换成盒子的有线地址。

~~~sh
ssh -t root@192.168.1.100 jiefu-wifi
~~~

1. 依次输入 Wi-Fi 名称和密码。密码不回显。支持广播名称的 WPA/WPA2 个人网络，使用 IPv4 DHCP，关闭此配置的 IPv6。
2. 保存后拔下网线，在路由器上确认无线地址。SSH 可能随网线断开。用无线地址重新登录，执行 `connmanctl services` 和 `ip link show wlan0` 检查连接和 MAC。
3. 正常关机后将盘插入另一台同型号的 SEI500。进入同一网络覆盖范围后，检查它是否使用自己的 MAC 联网。DHCP 分配的地址可能不同。

`jiefu-wifi` 在盘上创建 `/storage/.cache/connman/homewifi.config`，按网络名称匹配，不限定网卡。
普通配网记录不会自动转换。已有手工配置的维护盘无需再执行此命令。
在 CE 交互终端运行 `jiefu-wifi --replace` 可更换网络，`jiefu-wifi --forget` 可删除该工具生成的配置。
这两个命令都保留手工配置和其他网络记录。变更时建议接网线，以免当前 SSH 断开。

**请勿公开已配网的存储分区。** 配置权限为 `0600`，密码以可读形式保存在盘上。
格式化存储分区后需重新配置。分发镜像不含个人网络资料。

## 海报墙版

海报墙版首次启动会自动扩容、重启并部署插件和服务，可在屏幕上查看进度。

### 海报墙版功能特点

海报墙版预装了桌面皮肤、媒体库管理、海报墙、天气和网络存储工具。刷写后会自动部署插件、依赖和服务主程序，首次部署不需要联网下载这些组件；连接网络后即可配置媒体来源、获取天气和刮削影片。

- **定制桌面**：默认使用 Embuary Mod（Jioyzen）皮肤，提供程序坞、圆角应用卡片、内置壁纸切换和天气卡片，补全系统及常用菜单的中文翻译。
- **媒体入库**：支持电影和电视剧目录扫描、TMDb 匹配、可选的 AI 兜底识别、手动匹配与扫描结果查看。电视剧以剧目录和季目录为主要匹配依据。
- **海报展示与播放**：按电影、电视剧、系列合集、纪录片、演唱会分类浏览，支持类型、地区、年份和评分筛选，以及添加日期、评分、标题、发行日期排序；各分类分别保留排序选择。电影、剧集、季和演员信息使用配套详情页面，并提供继续观看入口。
- **首次启动引导**：后台部署时显示进度，首次进入桌面提供一次性 Wi-Fi 连接向导；已有网络连接或没有无线模块时跳过。天气默认按国内出口 IP 定位到城市，也可手动搜索城市或区县。

### 主要内置插件与服务

| 组件 | 用途 |
| --- | --- |
| **Embuary Mod（Jioyzen）** | 默认桌面皮肤，整合海报墙、媒体库、应用和设置入口，提供天气卡片及配套界面样式。 |
| **海报墙** | 展示 Kodi 媒体库中的影片和剧集，提供分类、筛选、排序、详情、季集选择和播放进度展示。 |
| **AI 刮削入库** | 从插件内添加媒体目录，完成扫描、匹配和写入 Kodi 媒体库；支持海报图片缓存及独立的演员图片缓存，显示任务进度与匹配结果。 |
| **Chinese（Jioyzen）** | 持续维护的简体中文语言包，补全 Kodi 与当前界面的中文翻译。 |
| **天气卡片** | 使用中国天气网数据，显示温度、天气现象、高低温、湿度和风力；支持自动定位，以及中文、拼音首字母和全拼搜索位置，无需天气账户或 API 密钥。 |
| **Alist 管理** | 配合内置 Alist 主程序管理网络存储，提供启动、停止、自启动、状态查看和主程序更新。 |
| **OpenList 管理** | 配合内置 OpenList 主程序使用，提供服务管理、版本更新和管理页面入口；与 Alist 使用独立的程序及数据目录。 |
| **CloudDrive2 管理** | 配合内置 CloudDrive2 主程序挂载网盘，提供服务控制、自启动、状态查看和主程序更新。 |
| **Emby（EmbyCon） / JellyCon** | 连接已有的 Emby、Jellyfin 媒体服务器，浏览和播放服务端媒体库；JellyCon 默认禁用，需要时可在插件管理中启用。 |
| **TMDB CN Optimization / TMDb TV CN Optimization** | 为 Kodi 的传统视频源入库流程提供电影、电视剧刮削，也保留了官方 TMDb 电视剧刮削器。 |
| **Embuary Info** | 补充媒体与演职人员信息查询入口。 |
| **USB 光驱操作** | 提供 USB 光驱及光盘的挂载、弹出和播放入口。 |
| **JRE for BD-J menus** | 内置 Java 运行环境，供蓝光 BD-J 菜单使用。 |
| **VFS Stream Fast** | 为 HTTP、HTTPS 和 WebDAV 网络文件提供读缓冲及预读功能。 |
| **Jioyzen Kodi Add-ons** | 内置自维护插件仓库，可通过 Kodi 获取后续插件更新。插件源码与安装入口见 [kodi-addons](https://github.com/Jioyzen/kodi-addons)。 |

Alist、OpenList 和 CloudDrive2 的管理插件与主程序均包含在镜像中，首次部署后即可在对应管理页面配置使用。这三个服务默认不启动，可按需启动并设置开机自启动；后续主程序更新也在各自的管理插件中进行。

### 媒体库使用方式

- **使用 AI 刮削入库**：从桌面的“媒体库”入口进入插件，添加媒体目录并扫描。AI 兜底识别可配置 DeepSeek 或其他兼容 OpenAI 的接口；未配置 AI 密钥时仍可使用常规文件名解析和 TMDb 匹配。
- **使用 Kodi 视频源**：在 Kodi 中添加视频来源、选择内容类型及刮削器，按传统流程入库。

两种方式均使用 Kodi 媒体数据库，入库后可在海报墙中统一浏览和播放。首次入库后，可在“媒体库”中按需执行“缓存海报图片”及“缓存演员图片”，提前下载图片，减少后续浏览时的网络等待。

### 海报墙版界面预览

![桌面、应用、海报墙首页和系统设置](images/media-edition-home.png)

![电影、电视剧海报墙和筛选](images/media-edition-library.png)

![电影、演员、电视剧和选集详情](images/media-edition-details.png)

## 首次刷写

1. 按上表选择对应设备的 `.img.gz`，用支持 gzip 镜像的工具写入 U 盘或 SD 卡。
2. 按盒子已有的外置启动方式开机，镜像会使用自己的设备树。
3. 等待首次启动完成扩容与离线部署，再配置网络和媒体来源。

建议使用至少 4GB 的介质，系统分区为 1GB。个人服务器账号与 API 密钥需自行配置。

## 升级与自动更新

- `.img.gz` 用于首次刷写，`.tar` 用于同机型升级。已有匹配机型的海报墙版可将 `.tar` 复制到 `/storage/.update/`（或 SMB 的 `Update` 共享），然后重启。换机型时使用对应设备的启动镜像。
- 在 **CoreELEC 设置 → 更新** 可配置手动检查或自动下载。更新程序校验设备、版本、文件大小和 SHA-256，下载后在重启时安装。
- SEI500、BU 和 NU 分别使用 `media-channel`、`jiefu-channel` 和 `jiefu-nu-channel` 的 `update.json`。通道发布后才能在设置里看到更新，也可以下载对应机型的 Release 升级包。
- 已部署过临时修复的设备，升级前备份配置，并清理会覆盖镜像配置的旧无线替换服务、`LD_PRELOAD` 和 DTB 覆盖项。

## 构建与发布

在装好 CoreELEC 构建依赖的 Ubuntu 24.04 x86_64 主机上，以普通用户检出对应分支后执行。

| 源码分支 | 构建命令 | 默认产物目录 |
| --- | --- | --- |
| `sei500-8822cs` | `./tools/media/build.sh` | `target/s905x2-media-release/` |
| `jiefu-bu-8822cs` | `./tools/jiefu/build.sh` | `target/jiefu/jiefu-release/` |
| `jiefu-nu-8822bs` | `./tools/jiefu/build.sh` | `target/jiefu-nu/jiefu-release/` |

统一工作流 **构建并发布海报墙版** 使用本机自托管 runner，依次构建三台盒子的 `.img.gz` 和 `.tar`。每周日北京时间 03:00 自动合并官方 `coreelec-22`。手动运行可选择是否合并上游，默认直接使用设备分支源码。

三套产物全部通过校验后，工作流发布一份 Latest，并将三个机型通道分别指向本机型的升级包。

三条设备分支使用同一份 README。从默认分支维护内容，更新后将 README 同步至其余两条设备分支。

## 项目来源与许可

本项目 fork 自 [CoreELEC](https://github.com/CoreELEC/CoreELEC)，CoreELEC 基于 LibreELEC。原项目及第三方组件的版权和许可证保持有效；本项目补丁按对应组件许可证发布。SEI500 镜像内置的 Amlogic `dovi.ko` 保留其原有 AML 许可信息，文件校验值记录在板型 manifest 中。
