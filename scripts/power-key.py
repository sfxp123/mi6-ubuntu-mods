#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Observe only pm8941_pwrkey KEY_POWER; short presses toggle lock/blank."""
import json
import os
from pathlib import Path
import select
import struct
import subprocess
import time


def screen_off():
    return Path('/sys/class/backlight/backlight/bl_power').read_text().strip() != '0'


def set_blank(value):
    """关屏/亮屏：优先用 X11 DPMS；亮屏时重新初始化一次面板，避免背光亮但黑屏"""
    if Path('/tmp/.X11-unix/X0').exists():
        cmd = ['runuser', '-u', 'sagit', '--', 'env',
               'DISPLAY=:0',
               'XAUTHORITY=/run/user/1000/gdm/Xauthority',
               'XDG_RUNTIME_DIR=/run/user/1000',
               'xset', 'dpms', 'force', 'off' if value else 'on']
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
        if not value:
            subprocess.run(['runuser', '-u', 'sagit', '--', 'sh', '/home/sagit/bin-landscape.sh'],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15)
        print(json.dumps({'short_power_press': True, 'requested_blank': bool(value),
                          'mode': 'dpms', 'returncode': result.returncode,
                          'error': result.stderr.strip() or None}), flush=True)
    else:
        Path('/sys/class/backlight/backlight/bl_power').write_text('4' if value else '0')
        print(json.dumps({'short_power_press': True, 'requested_blank': bool(value),
                          'mode': 'bl_power',
                          'bl_power': Path('/sys/class/backlight/backlight/bl_power').read_text().strip()}), flush=True)


def main():
    assert os.geteuid() == 0
    assert b'xiaomi,sagit' in Path('/sys/firmware/devicetree/base/compatible').read_bytes().split(b'\0')
    devices = [p for p in Path('/sys/class/input').glob('event*')
               if (p / 'device/name').read_text().strip() == 'pm8941_pwrkey']
    assert len(devices) == 1
    fd = os.open('/dev/input/' + devices[0].name, os.O_RDONLY | os.O_NONBLOCK)
    event = struct.Struct('@llHHi')
    pressed = None
    cached_off = screen_off()
    print(json.dumps({'started': True, 'device': devices[0].name,
                      'scope': 'KEY_POWER116 only; no device grab or other input logging'}), flush=True)
    try:
        while True:
            ready, _, _ = select.select([fd], [], [], 0.2)
            if not ready:
                cached_off = screen_off()
                continue
            data = os.read(fd, event.size * 16)
            assert len(data) % event.size == 0
            for offset in range(0, len(data), event.size):
                _sec, _usec, kind, code, value = event.unpack_from(data, offset)
                if kind != 1 or code != 116:
                    continue
                if value == 1:
                    # Cache precedes this press, so Shell's own lock-screen
                    # wake handling cannot reverse our intended toggle.
                    pressed = (time.monotonic(), cached_off)
                elif value == 0 and pressed is not None:
                    started, was_off = pressed
                    pressed = None
                    if time.monotonic() - started < 1.5:
                        try:
                            set_blank(not was_off)
                        except (OSError, subprocess.SubprocessError) as error:
                            print(json.dumps({'action_error': str(error)}), flush=True)
                    cached_off = screen_off()
    finally:
        os.close(fd)


if __name__ == '__main__':
    main()
