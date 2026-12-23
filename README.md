# 小米 6（sagit）Ubuntu 22.04 手机化改造套件

把一台刷了 Ubuntu 22.04（aarch64）的小米 6 改造成可触屏使用的「类 MIUI」随身设备，并支持 Moonlight + Sunshine 硬件编码串流。

> 设备：Xiaomi Mi 6 (sagit, msm8998) · Ubuntu 22.04.5 LTS arm64 · 内核 `6.0.0-mi6-suspend1`
> 用户：`sagit`（uid 1000）· 显示：DSI-1 1080x1920@60Hz 面板
>
> 当前稳定形态：**恢复 Ubuntu 原版 GNOME 桌面（ubuntu 会话），原始竖屏 1080x1920，不旋转不缩放**。MIUI 外壳与横屏脚本保留在仓库中但已停用（自启动 `Hidden=true`）；如需重新启用可参考下文。

![home](docs/screenshots/home.png)

![quick-panel](docs/screenshots/quick-panel.png)

## 特性

- **DSI 面板 60Hz**：修复后实测 60.16Hz（内核改动见 [docs/kernel-notes.md](docs/kernel-notes.md)）
- **GPU 硬件加速**：freedreno FD540（Xorg glamor / Mesa GLX），Chrome 开启 GPU 合成
- **轻量桌面**：LXQt + openbox（无边框最大化应用）
- **MIUI 风格自研桌面外壳**（`shell/miui_shell.py`，PyQt5，单进程约 2% CPU / 110MB 内存）
  - 顶部状态栏：时间、WiFi、电池百分比；点击/下滑打开快捷面板
  - 大时钟 + 日期 + 应用网格 + 底部 Dock
  - 右侧悬浮按钮组：虚拟键盘 / 主页（圆圈）/ 多任务，可上下拖动
  - 底部手势条：单击回桌面、双击关闭当前应用
  - 多任务切换页：最近任务卡片、单个关闭、全部关闭
  - 下拉快捷面板：WiFi / 蓝牙 / 飞行模式 / 静音 / 截图 / 设置 / 亮度滑块 / 音量滑块 / 关机 / 重启
- **虚拟键盘**：matchbox-keyboard，无边框停靠底部、显示在应用上方；弹出时自动隐藏手势条
- **横屏 1280x720**：xrandr 旋转 + 1.5 倍缩放输出到 1080p 面板，并同步旋转触摸矩阵
- **Sunshine 串流（Venus 硬件编码）**：`encoder = v4l2m2m`，实测 720p 约 22fps，CPU 占用比软件编码低约一半
- **电源键 / 音量键**：短按电源键开关屏；音量键调节音量与静音（openbox 绑定）
- **防自动熄屏 / 亮度修复**：禁用 DPMS、开机设置亮度
- **电池保养**：`battery-guard` 让长期插电时电量在 70%~90% 循环
- **开机自动进入桌面**：`mi6-graphical.service` 延迟 30s 启动 GDM，自动登录 sagit → LXQt → MIUI 外壳
- **日志辅助**：`kern-live`（/dev/kmsg 落盘）、`power-live`（电池/电流/温度采样）

## 目录结构

```
shell/miui_shell.py            MIUI 风格桌面外壳（PyQt5）
scripts/bin-landscape.sh       横屏 1280x720 + 触摸旋转矩阵（自启动）
scripts/bin-nodpms.sh          关闭 DPMS + 开机亮度 1800
scripts/mi6-brightness         亮度设置助手（sudo 免密）
scripts/power-key.py           电源键短按开关屏（直接写 bl_power）
scripts/battery-guard.sh       电池 70-90 循环保护
scripts/kern-live.sh           内核日志落盘
scripts/power-live.sh          电源采样
config/sunshine.conf           Sunshine 配置（x11 抓屏 + v4l2m2m + 30fps）
config/autostart/*.desktop     自启动项（外壳、横屏、DPMS、隐藏 LXQt 面板/桌面）
config/systemd/*.service       systemd 服务单元
config/openbox-additions.xml   openbox 无边框/键盘位置/音量键配置片段
config/sudoers.mi6-helpers     免密 sudo 助手白名单
config/battery-guard           电池保护参数
bin/sunshine-v4l2m2m           已编译的 Sunshine（支持 v4l2m2m 硬编）
tools/mkboot.py                Android boot 镜像重打包脚本
docs/kernel-notes.md           内核 DSI 60Hz 改动记录
```

## 安装

> 建议先 `git clone` 到设备上的 `~/mi6-ubuntu-mods`，再以 `sagit` 用户执行 `sudo bash install.sh`。
> 脚本按本机路径 `/home/sagit`、用户 `sagit` 编写，其他环境需自行调整。

```bash
# 1. 依赖包
sudo apt-get update
sudo apt-get install -y lxqt-core openbox matchbox-keyboard wmctrl xdotool \
    python3-pyqt5 x11-xserver-utils rfkill pulseaudio-utils \
    fonts-noto-cjk gnome-screenshot

# 2. 安装文件并启用服务
sudo bash install.sh

# 3. 重启（或注销后重新登录）
sudo reboot
```

`install.sh` 会：
- 安装外壳、脚本、systemd 服务并 `enable`
- 安装自启动项，隐藏 lxqt-panel 与 pcmanfm 桌面图标
- 复制并修改 `~/.config/openbox/rc.xml`（无边框应用、键盘位置、音量键绑定）
- 配置 `/etc/sudoers.d/mi6-helpers`
- 设置 GDM 自动登录与默认 LXQt 会话

### 可选：Chrome GPU

Chrome 默认用 Flatpak 安装时，`/usr/local/bin/chromium` 包装脚本不要带 `--disable-gpu`：

```sh
#!/bin/sh
exec /usr/bin/flatpak run org.chromium.Chromium --disable-dev-shm-usage "$@"
```

实测走 Mesa GLX（freedreno FD540）硬件合成，视频渲染 CPU 占用明显下降。

## Sunshine 串流

Sunshine **默认不随开机启动**，需要时手动开启：

```bash
sudo systemctl start sunshine     # 启动（约 25 秒后可用）
sudo systemctl stop sunshine      # 停止
```

配置文件 `~/.config/sunshine/sunshine.conf`：

```ini
capture = x11
encoder = v4l2m2m
fps = 30
```

### 重要：分辨率必须 128 对齐

Qualcomm Venus 硬件编码器要求**宽度是 128 的整数倍**，否则会花屏（横条纹）：

| Moonlight 分辨率 | 结果 |
|---|---|
| **1280x720** | ✅ 正常 |
| **1920x1080** | ✅ 正常 |
| 1600x720 | ❌ 花屏 |
| 1080x1920 | ❌ 花屏 |

桌面逻辑分辨率已固定为 **1280x720**（`bin-landscape.sh` 中 `--scale 0.6666x0.6666`），Moonlight 里也请选择 **1280x720**。

如果不想用硬件编码，把 `encoder` 改成 `software` 即可（更慢，但任何分辨率都能用）。

## 操作说明

- **顶部状态栏**：点击或从顶部向下滑 → 快捷面板；点面板外空白处收起
- **右侧悬浮按钮组**（上→下）：虚拟键盘 / 主页（圆圈）/ 多任务；可整体上下拖动
- **底部白色手势条**：单击回桌面，双击关闭当前应用
- **电源键**：短按关闭/点亮屏幕（通过 X11 DPMS `xset dpms force off/on`，X 与 Sunshine 不受影响；服务不能设 `PrivateTmp=yes`，否则看不到 `/tmp/.X11-unix/X0`）
- **音量键**：音量加 / 音量减 / 静音
- **多任务页**：点卡片切回应用，点卡片右上角 ✕ 关闭该应用，右上角「全部关闭」
- **虚拟键盘**：点悬浮组顶部键盘按钮弹出/收起；切回桌面或进入多任务会自动收起

## 已知问题 / 注意

1. **开机自动启动图形界面需要延迟 30 秒**：若开机立即拉起 GDM，设备会在约 2 分钟后静默重启；`mi6-graphical.service` 里 `sleep 30` 已规避。
2. **Sunshine 硬编分辨率限制**：见上文 128 对齐要求。
3. **下拉快捷面板仅在主页可用**：应用全屏时状态栏被覆盖，暂不支持应用内下拉。
4. **屏幕亮度较低**：默认亮度 1800/4095（约 44%），可在快捷面板调节。
5. **电量**：设备较老，建议使用 5V/2A 充电头；电脑 USB 口只有 0.5A，充电很慢。
6. **boot 镜像**：本仓库不包含设备专属 boot.img，请用 `tools/mkboot.py` 基于本机 `/dev/disk/by-partlabel/boot` 与 `/boot/initrd.img-*` 自行打包/备份。
7. **内核改动**：见 `docs/kernel-notes.md`，需在对应内核源码中合入后重新编译。
8. **DSI 停帧/黑屏注意**：命令模式 DSI + 60Hz 补丁下，`xrandr --output DSI-1 --off/--auto` 或写 `bl_power` 开关背光偶发导致面板停帧（X 正常、画面冻结或黑屏）；此时普通 `reboot` 不一定复位，需完全 `poweroff` 后再开机。启动脚本已避免 `--off/--auto`，电源键改用 DPMS。


## 供电与稳定性（重要）

本机实测踩过的坑：**电脑 USB 口只有 500mA**，而开机时后台服务（`dsh-web` 的 node、`dockerd`、`containerd`、istoreos LXC 里的 `linkease/quickstart/clash`）瞬时功耗会超过 500mA，导致电池反向放电、电压从 3.8V 跌到 3.5V 触发欠压复位，表现为「开机 1~2 分钟自己重启、桌面出不来」。

建议：
- 使用 **5V/2A 充电头**，不要用电脑 USB 口充电；
- 关闭用不到的后台服务（`install.sh` 默认会禁用它们）：

```bash
sudo systemctl disable --now dsh-web.service docker.service containerd.service \
    docker.socket lxc.service lxc-monitord.service lxcfs.service istoreos-host-net.service
sudo sed -i 's/^lxc.start.auto *=.*/lxc.start.auto = 0/' /var/lib/lxc/istoreos/config
```

- 屏幕亮度默认 1200/4095（约 29%），可在快捷面板调节；电量低时尽量关屏充电。
- 可用 `cat /sys/class/power_supply/bms/{capacity,voltage_now,current_now,status}` 查看电池状态，`current_now` 为正表示在充电。

## License

MIT
