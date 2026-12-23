#!/usr/bin/env bash
# 小米6 Ubuntu 手机化套件安装脚本（在设备上以 sudo bash install.sh 执行）
set -euo pipefail

REPO="$(cd "$(dirname "$0")" && pwd)"
USER_NAME="${SUDO_USER:-sagit}"
USER_HOME="$(getent passwd "$USER_NAME" | cut -d: -f6)"
USER_UID="$(id -u "$USER_NAME")"

if [ "$(id -u)" -ne 0 ]; then
    echo "请使用 sudo 运行：sudo bash install.sh" >&2
    exit 1
fi

echo "==> 用户: $USER_NAME (uid=$USER_UID, home=$USER_HOME)"

as_user() {
    runuser -u "$USER_NAME" -- env HOME="$USER_HOME" XDG_RUNTIME_DIR="/run/user/$USER_UID" "$@"
}

echo "==> 安装可执行文件"
install -d -o "$USER_NAME" -g "$USER_NAME" "$USER_HOME/.local/lib/mi6-mobile-ui/shell"
install -o "$USER_NAME" -g "$USER_NAME" -m 755 "$REPO/shell/miui_shell.py" \
    "$USER_HOME/.local/lib/mi6-mobile-ui/shell/miui_shell.py"

install -o "$USER_NAME" -g "$USER_NAME" -m 755 "$REPO/scripts/bin-landscape.sh" "$USER_HOME/bin-landscape.sh"
install -o "$USER_NAME" -g "$USER_NAME" -m 755 "$REPO/scripts/bin-nodpms.sh" "$USER_HOME/bin-nodpms.sh"

install -m 755 "$REPO/scripts/mi6-brightness" /usr/local/sbin/mi6-brightness
install -m 755 "$REPO/scripts/battery-guard.sh" /usr/local/sbin/battery-guard.sh
install -m 755 "$REPO/scripts/kern-live.sh" /usr/local/sbin/kern-live.sh
install -m 755 "$REPO/scripts/power-live.sh" /usr/local/sbin/power-live.sh
install -d /usr/local/lib/mi6-network-screen
install -m 755 "$REPO/scripts/power-key.py" /usr/local/lib/mi6-network-screen/power-key.py
install -m 644 "$REPO/config/battery-guard" /etc/default/battery-guard
install -m 755 "$REPO/bin/sunshine-v4l2m2m" /usr/bin/sunshine

echo "==> sudo 免密助手"
install -m 440 "$REPO/config/sudoers.mi6-helpers" /etc/sudoers.d/mi6-helpers
visudo -cf /etc/sudoers.d/mi6-helpers >/dev/null

echo "==> systemd 服务"
install -m 644 "$REPO/config/systemd/"*.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable mi6-graphical.service battery-guard.service kern-live.service power-live.service
systemctl disable sunshine.service >/dev/null 2>&1 || true
systemctl enable mi6-network-screen-key.service 2>/dev/null || true
# 省电/稳定：禁用高功耗后台服务（不需要可自行重新 enable）
systemctl disable --now dsh-web.service docker.service containerd.service docker.socket \
    lxc.service lxc-monitord.service lxcfs.service istoreos-host-net.service >/dev/null 2>&1 || true
if [ -f /var/lib/lxc/istoreos/config ]; then
    sed -i 's/^lxc.start.auto *=.*/lxc.start.auto = 0/' /var/lib/lxc/istoreos/config
fi

echo "==> 自启动项"
install -d -o "$USER_NAME" -g "$USER_NAME" "$USER_HOME/.config/autostart"
for f in "$REPO/config/autostart/"*.desktop; do
    install -o "$USER_NAME" -g "$USER_NAME" -m 644 "$f" "$USER_HOME/.config/autostart/"
done

echo "==> Sunshine 配置"
install -d -o "$USER_NAME" -g "$USER_NAME" "$USER_HOME/.config/sunshine"
install -o "$USER_NAME" -g "$USER_NAME" -m 644 "$REPO/config/sunshine.conf" "$USER_HOME/.config/sunshine/sunshine.conf"

echo "==> openbox 配置"
as_user python3 "$REPO/tools/patch_openbox.py"

echo "==> GDM 自动登录"
if [ -f /etc/gdm3/custom.conf ]; then
    sed -i 's/^#\?WaylandEnable=.*/WaylandEnable=false/' /etc/gdm3/custom.conf
    sed -i 's/^#\?AutomaticLoginEnable=.*/AutomaticLoginEnable=true/' /etc/gdm3/custom.conf
    sed -i "s/^#\?AutomaticLogin=.*/AutomaticLogin=$USER_NAME/" /etc/gdm3/custom.conf
    sed -i 's/^#\?DefaultSession=.*/DefaultSession=ubuntu.desktop/' /etc/gdm3/custom.conf
    grep -q '^WaylandEnable=' /etc/gdm3/custom.conf || sed -i '/^\[daemon\]/a WaylandEnable=false' /etc/gdm3/custom.conf
fi
if [ -f "/var/lib/AccountsService/users/$USER_NAME" ]; then
    sed -i 's/^Session=.*/Session=ubuntu/; s/^XSession=.*/XSession=ubuntu/' "/var/lib/AccountsService/users/$USER_NAME"
fi

echo "==> 完成！建议执行 sudo reboot 重启验证。"
echo "    Sunshine 手动启动：sudo systemctl start sunshine"
