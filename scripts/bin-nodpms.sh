#!/bin/sh
export DISPLAY=:0
export XAUTHORITY=/run/user/1000/gdm/Xauthority
xset s off s noblank -dpms
xset dpms 0 0 0
sudo -n /usr/local/sbin/mi6-brightness 1200 2>/dev/null || true
