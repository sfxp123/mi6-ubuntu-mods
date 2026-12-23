#!/usr/bin/env python3
"""向 ~/.config/openbox/rc.xml 合并：无边框应用、虚拟键盘规则、音量键绑定。"""
import os
from pathlib import Path

home = Path(os.path.expanduser("~"))
dst = home / ".config/openbox/rc.xml"
src = Path("/etc/xdg/openbox/rc.xml")

dst.parent.mkdir(parents=True, exist_ok=True)
if not dst.exists():
    dst.write_text(src.read_text())

s = dst.read_text()

if 'type="normal"' not in s:
    s = s.replace("</applications>", """  <application type="normal">
    <decor>no</decor>
  </application>
</applications>""", 1)

if 'title="Keyboard"' not in s:
    s = s.replace("</applications>", """  <application title="Keyboard">
    <decor>no</decor>
    <position force="yes"><x>0</x><y>432</y></position>
    <layer>above</layer>
    <skip_taskbar>yes</skip_taskbar>
  </application>
</applications>""", 1)

if "XF86AudioRaiseVolume" not in s:
    s = s.replace("</keyboard>", """  <keybind key="XF86AudioRaiseVolume">
    <action name="Execute">
      <command>sh -c "XDG_RUNTIME_DIR=/run/user/1000 pactl set-sink-volume @DEFAULT_SINK@ +5%"</command>
    </action>
  </keybind>
  <keybind key="XF86AudioLowerVolume">
    <action name="Execute">
      <command>sh -c "XDG_RUNTIME_DIR=/run/user/1000 pactl set-sink-volume @DEFAULT_SINK@ -5%"</command>
    </action>
  </keybind>
  <keybind key="XF86AudioMute">
    <action name="Execute">
      <command>sh -c "XDG_RUNTIME_DIR=/run/user/1000 pactl set-sink-mute @DEFAULT_SINK@ toggle"</command>
    </action>
  </keybind>
</keyboard>""", 1)

dst.write_text(s)
print("openbox rc.xml patched:", dst)
