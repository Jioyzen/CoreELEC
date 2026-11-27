# Jeff2021 Box 2.0 · S905X2-NU

镜像默认使用 NU 的设备树和 RTL8822BS SDIO 驱动。Amlogic DT ID 沿用已通过实机启动验证的值，以保留 OEM U-Boot 的交接行为。CoreELEC ID 使用独立的 g12a_s905x2_u212_2g_jeff2021_nu。

- 仅在设备树显式启用板载 SDIO 兼容项时，跳过 CMD11 电压切换前的 DAT 低电平检查。切换后继续检查和调谐，限频 167 MHz。
- 同一次构建用实际内核和符号版本编译 88x2bs，增加 SDIO RX 容量检查。启动服务优先加载厂商模块，SDR104 或绑定失败时回退 rtw_8822bs。无线 MAC 由硬件供给。
- aml_pm 使用盒子 Android 设备树的寄存器地址，禁用未连接外置 PHY 的 MDIO 端口。
- 保留 Jiefu 媒体完整版和官方 CEC、TEE 配置。镜像不打包 dovi.ko。

在构建主机以普通用户运行：

~~~sh
./tools/jiefu/test.sh
./tools/jiefu/build.sh
~~~

可以在 ~/.config/coreelec-jiefu-nu/build.env 中设置独立的 BUILD_DIR、TARGET_DIR、并发数和共享下载缓存 SOURCES_DIR。Actions 的 Jiefu S905X2-NU 工作流默认上传校验后的构建产物，发布预览版本需要单独启用 publish。

首次安装使用 CE22-Jiefu-NU-*.img.gz 写入独立 U 盘或 SD 卡。已有 NU 镜像可使用同名前缀的更新 tar。NU 使用 jiefu-nu-channel，BU 继续使用 jiefu-channel。两个通道分别校验设备树 ID、版本、制品名与 SHA-256。

此前逐项修复已在运行中的盒子上验证，镜像级验证以该次构建的验证报告和实机启动记录为准。
