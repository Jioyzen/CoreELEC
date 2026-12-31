# Jeff2021 Box 2.0 · S905X2-NU

镜像默认使用 NU 的设备树和 RTL8822BS SDIO 驱动。Amlogic DT ID 沿用已通过实机启动验证的值，以保留 OEM U-Boot 的交接行为。CoreELEC ID 使用独立的 g12a_s905x2_u212_2g_jeff2021_nu。

- 仅在设备树显式启用板载 SDIO 兼容项时，跳过 CMD11 电压切换前的 DAT 低电平检查。切换后继续检查和调谐，限频 167 MHz。
- 同一次构建用实际内核和符号版本编译 88x2bs，增加 SDIO RX 容量检查。系统通过板载 RTL8822BS 的 SDIO ID 自动加载厂商模块。驱动读取网卡自己的 MAC，系统仅为这款 SDIO 芯片替换原驱动。
- aml_pm 使用盒子 Android 设备树的寄存器地址，禁用未连接外置 PHY 的 MDIO 端口。
- 保留 Jiefu 海报墙版和官方 CEC、TEE 配置。镜像不打包 dovi.ko。

## 启动和换盒联网

包含本次改动的 NU 镜像默认让 Kodi 立即启动，联网和校时在后台继续。
如果媒体库依赖开机即用的网络共享，可以在 Kodi 系统设置的电源管理中增加等待时间。
升级会保留手动设置的秒数。如仍有等待，请检查 `powermanagement.waitfornetwork` 是否显式设为 10。

NU 默认开启 Wi-Fi 后台扫描，优先走网线，并关闭 ConnMan 的外网探测。
系统允许使用网关校时，备用时间服务器为 `ntp.aliyun.com`、`cn.pool.ntp.org` 和 `0.pool.ntp.org`。
已有的 `/storage/.config/connman_main.conf` 优先于镜像内置配置。

### 让同一只 U 盘在多台 NU 上自动连接同一个 Wi-Fi

Kodi 普通配网记录包含网卡 MAC。只在一台盒子上使用时，照常配网即可。
如果经常换盒，首次启动后接网线，在 CE 开启 SSH，将下面的 IP 换成盒子的有线地址。

~~~sh
ssh -t root@192.168.1.100 jiefu-wifi
~~~

1. 依次输入 Wi-Fi 名称和密码。密码不回显。支持广播名称的 WPA/WPA2 个人网络，使用 IPv4 DHCP，关闭此配置的 IPv6。
2. 保存后拔下网线，在路由器上确认无线地址。SSH 可能随网线断开。用无线地址重新登录，执行 `connmanctl services` 和 `ip link show wlan0` 检查连接和 MAC。
3. 正常关机后将盘插入另一台 NU。进入同一网络覆盖范围后，检查它是否使用自己的 MAC 联网。DHCP 分配的地址可能不同。

`jiefu-wifi` 在盘上创建 `/storage/.cache/connman/homewifi.config`，按网络名称匹配，不限定网卡。
普通配网记录不会自动转换。已有手工配置的维护盘无需再执行此命令。
在 CE 交互终端运行 `jiefu-wifi --replace` 可更换网络，`jiefu-wifi --forget` 可删除该工具生成的配置。
这两个命令都保留手工配置和其他网络记录。变更时建议接网线，以免当前 SSH 断开。

**请勿公开已配网的存储分区。** 配置权限为 `0600`，密码以可读形式保存在盘上。
格式化存储分区后需重新配置。分发镜像不含个人网络资料。

## 构建

在构建主机以普通用户运行以下命令。

~~~sh
./tools/jiefu/test.sh
./tools/jiefu/build.sh
~~~

可以在 ~/.config/coreelec-jiefu-nu/build.env 中设置独立的 BUILD_DIR、TARGET_DIR、并发数和共享下载缓存 SOURCES_DIR。统一工作流的构建和发布说明见 [README.md](README.md)。

首次安装使用 Jiefu-NU.img.gz 写入独立 U 盘或 SD 卡。已有 NU 镜像可使用同名前缀的更新 tar。NU 使用 jiefu-nu-channel，BU 继续使用 jiefu-channel。两个通道分别校验设备树 ID、版本、制品名与 SHA-256。

此前逐项修复已在运行中的盒子上验证，镜像级验证以该次构建的验证报告和实机启动记录为准。
