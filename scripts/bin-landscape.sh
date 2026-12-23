#!/bin/sh
# 启动时把 DSI-1 转成横屏 1280x720 逻辑分辨率（缩小抓屏成本，提升串流帧率）
export DISPLAY=:0
export XAUTHORITY=/run/user/1000/gdm/Xauthority

i=0
while [ $i -lt 30 ]; do
    xrandr --query >/dev/null 2>&1 && break
    i=$((i + 1))
    sleep 1
done

# 强制重新初始化面板，避免开机后背光亮但黑屏
xrandr --output DSI-1 --off >/dev/null 2>&1
sleep 1
xrandr --output DSI-1 --auto --rotate right >/dev/null 2>&1
sleep 1

# 先回到基准状态，避免 RRSetScreenSize 冲突
xrandr --output DSI-1 --rotate right --scale 1x1 --fb 1920x1080 >/dev/null 2>&1
sleep 1
if ! xrandr --output DSI-1 --rotate right --scale 0.6666x0.6666 --fb 1280x720 >/dev/null 2>&1; then
    sleep 1
    xrandr --output DSI-1 --rotate right --scale 0.6666x0.6666 --fb 1280x720 >/dev/null 2>&1
fi

ID=$(xinput list | awk '/Synaptics S3330/ {match($0,/id=[0-9]+/); print substr($0,RSTART+3,RLENGTH-3); exit}')
[ -n "$ID" ] && xinput set-prop "$ID" "Coordinate Transformation Matrix" 0 -1 1 1 0 0 0 0 1
xset dpms force on >/dev/null 2>&1
exit 0
