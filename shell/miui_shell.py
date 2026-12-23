#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MIUI 风格轻量桌面外壳（X11 / PyQt5）"""
import os
import re
import subprocess
import time

from PyQt5.QtCore import Qt, QTimer, QSize, QRectF, pyqtSignal
from PyQt5.QtGui import (QColor, QFont, QLinearGradient, QPainter,
                         QPainterPath, QPen, QBrush, QIcon, QRegion)
from PyQt5.QtWidgets import (QApplication, QWidget, QToolButton, QGridLayout,
                             QVBoxLayout, QHBoxLayout, QMenu, QLabel, QSlider)

W, H = 1280, 720
FONT = "Noto Sans CJK SC"

APPS = [
    ("浏览器", "chromium-browser", "/usr/local/bin/chromium"),
    ("文件", "system-file-manager", "pcmanfm-qt"),
    ("终端", "utilities-terminal", "qterminal"),
    ("设置", "preferences-system", "gnome-control-center"),
    ("相机", "camera-photo", "/usr/bin/python3 /home/sagit/.local/lib/mi6-camera/mi6-photo-viewer.py"),
    ("图库", "image-x-generic", "lximage-qt"),
    ("音乐", "audio-x-generic", "lollypop"),
    ("计算器", "accessories-calculator", "gnome-calculator"),
    ("文本", "accessories-text-editor", "featherpad"),
    ("截图", "applets-screenshooter", "gnome-screenshot --interactive"),
    ("音量", "multimedia-volume-control", "pavucontrol-qt"),
    ("监视", "utilities-system-monitor", "qps"),
]

DOCK = [
    ("浏览器", "chromium-browser", "/usr/local/bin/chromium"),
    ("文件", "system-file-manager", "pcmanfm-qt"),
    ("终端", "utilities-terminal", "qterminal"),
    ("设置", "preferences-system", "gnome-control-center"),
]

CLASS_MAP = [
    ("chrom", "chromium-browser", "浏览器"),
    ("pcmanfm", "system-file-manager", "文件"),
    ("qterminal", "utilities-terminal", "终端"),
    ("control-center", "preferences-system", "设置"),
    ("featherpad", "accessories-text-editor", "文本"),
    ("lximage", "image-x-generic", "图库"),
    ("lollypop", "audio-x-generic", "音乐"),
    ("calculator", "accessories-calculator", "计算器"),
    ("pavucontrol", "multimedia-volume-control", "音量"),
    ("qps", "utilities-system-monitor", "监视"),
    ("photo-viewer", "camera-photo", "相机"),
    ("screenshot", "applets-screenshooter", "截图"),
]


def read_battery():
    try:
        for d in sorted(os.listdir("/sys/class/power_supply")):
            p = "/sys/class/power_supply/" + d
            try:
                if open(p + "/type").read().strip() == "Battery":
                    return int(open(p + "/capacity").read().strip())
            except Exception:
                pass
    except Exception:
        pass
    return -1


def wifi_online():
    try:
        return open("/sys/class/net/wlan0/operstate").read().strip() == "up"
    except Exception:
        return False


def list_windows():
    """返回 [(wid, class, title)]，排除本外壳及虚拟键盘"""
    try:
        out = subprocess.check_output(["wmctrl", "-lx"], text=True, stderr=subprocess.DEVNULL)
    except Exception:
        return []
    wins = []
    for line in out.splitlines():
        parts = line.split(None, 4)
        if len(parts) < 4:
            continue
        wid, desk, cls = parts[0], parts[1], parts[2]
        title = parts[4] if len(parts) > 4 else ""
        low = (cls + " " + title).lower()
        if "miui" in low or title == "Keyboard":
            continue
        if desk == "-1" and cls == "N/A":
            continue
        wins.append((wid, cls, title))
    return wins


def app_meta(cls, title):
    low = cls.lower()
    for key, icon, name in CLASS_MAP:
        if key in low:
            return icon, name
    return "application-x-executable", (title or "应用")


class ClockWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update)
        self.timer.start(1000)

    def paintEvent(self, ev):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        t = time.localtime()
        p.setPen(QColor(255, 255, 255, 240))
        p.setFont(QFont(FONT, 66, QFont.Bold))
        p.drawText(self.rect().adjusted(0, 0, 0, -34), Qt.AlignLeft | Qt.AlignVCenter,
                   time.strftime("%H:%M", t))
        p.setPen(QColor(255, 255, 255, 195))
        p.setFont(QFont(FONT, 15))
        wd = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"][t.tm_wday]
        p.drawText(self.rect().adjusted(4, 0, 0, 6), Qt.AlignLeft | Qt.AlignBottom,
                   "%d月%d日 %s" % (t.tm_mon, t.tm_mday, wd))
        p.end()


class StatusBar(QWidget):
    clicked = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(38)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update)
        self.timer.start(1000)
        self.press_pos = None
        self.dragged = False

    def paintEvent(self, ev):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w = self.width()
        cy = 19
        # 左侧时间（加大）
        p.setPen(QColor(255, 255, 255, 240))
        p.setFont(QFont(FONT, 13, QFont.DemiBold))
        p.drawText(QRectF(18, 0, 130, 38), Qt.AlignVCenter | Qt.AlignLeft,
                   time.strftime("%H:%M"))

        # 右侧：电池百分比 + 电池图标 + WiFi（互不重叠）
        cap = read_battery()
        right = w - 18
        # 电池图标 32x16，右对齐
        bx = right - 34
        p.setPen(QPen(QColor(255, 255, 255, 230), 2))
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(QRectF(bx, cy - 8, 30, 16), 4, 4)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 230))
        p.drawRect(QRectF(bx + 30, cy - 3.5, 3.5, 7))
        if cap >= 0:
            col = QColor(255, 255, 255, 230) if cap > 20 else QColor(255, 90, 90, 240)
            p.setBrush(col)
            p.drawRoundedRect(QRectF(bx + 2.5, cy - 5.5, max(2.0, 25.0 * cap / 100.0), 11), 2, 2)
        # 百分比文字（电池左侧）
        p.setPen(QColor(255, 255, 255, 235))
        p.setFont(QFont(FONT, 12, QFont.DemiBold))
        txt = "%d%%" % cap if cap >= 0 else "--"
        p.drawText(QRectF(bx - 78, 0, 70, 38), Qt.AlignVCenter | Qt.AlignRight, txt)

        # WiFi 图标（百分比文字左侧，间隔充足）
        cx = bx - 78 - 30
        if wifi_online():
            for r in (13, 8.5, 4):
                p.setPen(QPen(QColor(255, 255, 255, 235), 2.2))
                p.drawArc(QRectF(cx - r, cy - r + 3, 2 * r, 2 * r), 45 * 16, 90 * 16)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 255, 255, 240))
            p.drawEllipse(QRectF(cx - 2, cy + 3, 4, 4))
        else:
            p.setPen(QPen(QColor(255, 255, 255, 140), 2))
            p.drawLine(cx - 7, cy - 5, cx + 7, cy + 7)
            p.drawLine(cx + 7, cy - 5, cx - 7, cy + 7)
        p.end()

    def mousePressEvent(self, ev):
        self.press_pos = ev.pos()
        self.dragged = False

    def mouseMoveEvent(self, ev):
        if self.press_pos is not None and not self.dragged:
            if ev.pos().y() - self.press_pos.y() > 22:
                self.dragged = True
                self.clicked.emit()

    def mouseReleaseEvent(self, ev):
        if self.press_pos is not None and not self.dragged:
            if (ev.pos() - self.press_pos).manhattanLength() < 20:
                self.clicked.emit()


class AppButton(QToolButton):
    def __init__(self, name, icon, cmd, icon_size=68, parent=None):
        super().__init__(parent)
        self.app_name, self.app_icon, self.cmd = name, icon, cmd
        self.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
        self.setText(name)
        self.setIcon(QIcon.fromTheme(icon))
        self.setIconSize(QSize(icon_size, icon_size))
        self.setFixedSize(icon_size + 54, icon_size + 44)
        self.setCursor(Qt.PointingHandCursor)
        self.setStyleSheet("""
            QToolButton {
                background: transparent;
                color: #ffffff;
                border: none;
                border-radius: 18px;
                font-size: 13px;
                font-family: '%s';
                padding-top: 4px;
            }
            QToolButton:pressed { background: rgba(255,255,255,0.16); }
        """ % FONT)


class HomeBar(QWidget):
    """底部手势条：单击回桌面，双击关闭当前应用"""
    def __init__(self, shell):
        super().__init__(None, Qt.FramelessWindowHint | Qt.X11BypassWindowManagerHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.shell = shell
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.resize(220, 16)
        self.move((W - 220) // 2, H - 22)
        self.setMask(QRegion(0, 0, 220, 16, QRegion.Rectangle))
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.shell.go_home)

    def paintEvent(self, ev):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(232, 236, 244))
        p.drawRoundedRect(QRectF(0, 2, 220, 12), 6, 6)
        p.end()

    def mousePressEvent(self, ev):
        self.timer.start(220)

    def mouseDoubleClickEvent(self, ev):
        self.timer.stop()
        self.shell.close_current()


class FloatingDock(QWidget):
    """右侧悬浮按钮组：键盘 / 主页 / 多任务，可上下拖动"""
    BTN = 46
    GAP = 12

    def __init__(self, shell):
        super().__init__(None, Qt.FramelessWindowHint | Qt.X11BypassWindowManagerHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.shell = shell
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        total_h = self.BTN * 3 + self.GAP * 2
        self.resize(self.BTN, total_h)
        self.move(W - self.BTN - 4, H // 2 - total_h // 2)
        reg = QRegion()
        for i in range(3):
            reg = reg.united(QRegion(1, i * (self.BTN + self.GAP) + 1, self.BTN - 2, self.BTN - 2, QRegion.Ellipse))
        self.setMask(reg)
        self.drag_y = None
        self.moved = False
        self.press_idx = -1

    def paintEvent(self, ev):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        for i in range(3):
            y = i * (self.BTN + self.GAP)
            p.setPen(QPen(QColor(255, 255, 255, 160), 2))
            p.setBrush(QColor(30, 44, 74))
            p.drawEllipse(QRectF(2, y + 2, self.BTN - 4, self.BTN - 4))
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(245, 247, 252))
            cx = self.BTN / 2.0
            if i == 0:  # 键盘
                p.drawRoundedRect(QRectF(10, y + 14, 26, 18), 4, 4)
                p.setBrush(QColor(30, 44, 74))
                for r in range(2):
                    for c in range(5):
                        p.drawRect(QRectF(13 + c * 4.4, y + 18 + r * 4.6, 2.8, 2.6))
                p.drawRect(QRectF(18, y + 27.5, 10, 2.2))
            elif i == 1:  # 主页（圆圈）
                p.setPen(QPen(QColor(245, 247, 252), 2.6))
                p.setBrush(Qt.NoBrush)
                p.drawEllipse(QRectF(cx - 8.5, y + 23 - 8.5, 17, 17))
            else:  # 多任务（两个叠放方块）
                p.drawRoundedRect(QRectF(13, y + 13, 18, 18), 3, 3)
                p.setBrush(QColor(30, 44, 74))
                p.drawRoundedRect(QRectF(17, y + 17, 12, 12), 2, 2)
                p.setBrush(QColor(245, 247, 252))
                p.drawRoundedRect(QRectF(20, y + 20, 9, 9), 2, 2)
        p.end()

    def _index_at(self, y):
        idx = int(y // (self.BTN + self.GAP))
        if 0 <= idx < 3 and (y % (self.BTN + self.GAP)) <= self.BTN:
            return idx
        return -1

    def mousePressEvent(self, ev):
        self.drag_y = ev.globalPos().y()
        self.moved = False
        self.press_idx = self._index_at(ev.pos().y())

    def mouseMoveEvent(self, ev):
        if self.drag_y is not None:
            dy = ev.globalPos().y() - self.drag_y
            if abs(dy) > 10:
                self.moved = True
            if self.moved:
                y = self.y() + (ev.globalPos().y() - self.drag_y)
                y = max(40, min(H - self.height() - 40, y))
                self.move(W - self.BTN - 4, y)
                self.drag_y = ev.globalPos().y()

    def mouseReleaseEvent(self, ev):
        self.drag_y = None
        if self.moved:
            return
        idx = self.press_idx
        if idx == 0:
            self.shell.toggle_keyboard()
        elif idx == 1:
            self.shell.go_home()
        elif idx == 2:
            self.shell.show_recents()

    def mouseDoubleClickEvent(self, ev):
        if self._index_at(ev.pos().y()) == 1:
            self.shell.close_current()


class RecentsPage(QWidget):
    """多任务切换页"""
    def __init__(self, shell):
        super().__init__(shell)
        self.shell = shell
        self.setGeometry(0, 0, W, H)
        self.setVisible(False)
        self.title = QLabel("最近任务", self)
        self.title.setStyleSheet("color: #ffffff; font-size: 22px; font-family: '%s'; font-weight: 600;" % FONT)
        self.title.move(48, 46)
        self.close_all = QToolButton(self)
        self.close_all.setText("全部关闭")
        self.close_all.setFixedSize(120, 40)
        self.close_all.setStyleSheet("""
            QToolButton { background: rgba(255,255,255,0.16); color: #fff; border: none;
                          border-radius: 20px; font-size: 14px; font-family: '%s'; }
            QToolButton:pressed { background: rgba(255,255,255,0.28); }
        """ % FONT)
        self.close_all.move(W - 168, 42)
        self.close_all.clicked.connect(self.close_all_windows)
        self.empty = QLabel("没有最近任务", self)
        self.empty.setAlignment(Qt.AlignCenter)
        self.empty.setStyleSheet("color: rgba(255,255,255,0.6); font-size: 18px; font-family: '%s';" % FONT)
        self.empty.setGeometry(0, 0, W, H)
        self.cards = []

    def paintEvent(self, ev):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor(14, 22, 42, 245))
        p.end()

    def reload(self):
        for c in self.cards:
            c.deleteLater()
        self.cards = []
        wins = list_windows()
        self.empty.setVisible(len(wins) == 0)
        x0, y0 = 48, 108
        cw, ch, gx, gy = 380, 168, 24, 24
        for i, (wid, cls, title) in enumerate(wins[:8]):
            card = RecentCard(self, wid, cls, title)
            card.setGeometry(x0 + (i % 3) * (cw + gx), y0 + (i // 3) * (ch + gy), cw, ch)
            card.show()
            self.cards.append(card)

    def close_all_windows(self):
        for wid, cls, title in list_windows():
            subprocess.run(["wmctrl", "-i", "-c", wid], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        QTimer.singleShot(500, self.reload)


class RecentCard(QWidget):
    def __init__(self, page, wid, cls, title):
        super().__init__(page)
        self.page, self.wid = page, wid
        self.setCursor(Qt.PointingHandCursor)
        self.setStyleSheet("""
            RecentCard { background: rgba(255,255,255,0.10); border-radius: 18px; }
        """)
        icon, name = app_meta(cls, title)
        ic = QLabel(self)
        ic.setPixmap(QIcon.fromTheme(icon).pixmap(64, 64))
        ic.setGeometry(22, 22, 64, 64)
        ic.setStyleSheet("background: transparent;")
        nm = QLabel(name, self)
        nm.setStyleSheet("color: #fff; font-size: 17px; font-weight: 600; background: transparent; font-family: '%s';" % FONT)
        nm.setGeometry(100, 22, 230, 30)
        tt = QLabel((title or "").strip() or name, self)
        tt.setWordWrap(False)
        tt.setStyleSheet("color: rgba(255,255,255,0.65); font-size: 13px; background: transparent; font-family: '%s';" % FONT)
        tt.setGeometry(100, 56, 250, 22)
        fm = tt.fontMetrics()
        tt.setText(fm.elidedText((title or "").strip(), Qt.ElideRight, 250))
        self.wid_lbl = wid
        self.close_btn = QToolButton(self)
        self.close_btn.setText("✕")
        self.close_btn.setGeometry(334, 14, 34, 34)
        self.close_btn.setStyleSheet("""
            QToolButton { background: rgba(0,0,0,0.35); color: #fff; border: none; border-radius: 17px; font-size: 15px; }
            QToolButton:pressed { background: rgba(255,255,255,0.3); }
        """)
        self.close_btn.clicked.connect(self.close_win)

    def mousePressEvent(self, ev):
        self.page.shell.switch_to(self.wid)

    def close_win(self):
        subprocess.run(["wmctrl", "-i", "-c", self.wid], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        QTimer.singleShot(400, self.page.reload)


class PanelCatcher(QWidget):
    def __init__(self, shell):
        super().__init__(shell)
        self.shell = shell
        self.setGeometry(0, 0, W, H)
        self.setVisible(False)

    def paintEvent(self, ev):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(0, 0, 0, 110))
        p.end()

    def mousePressEvent(self, ev):
        self.shell.close_panel()


class ToggleButton(QToolButton):
    def __init__(self, key, text, icon, parent=None):
        super().__init__(parent)
        self.key = key
        self.setText(text)
        self.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
        self.setIcon(QIcon.fromTheme(icon))
        self.setIconSize(QSize(40, 40))
        self.setFixedSize(112, 96)
        self.setCursor(Qt.PointingHandCursor)
        self.setActive(False)

    def setActive(self, active):
        self.active = active
        bg = "rgba(59,130,246,0.92)" if active else "rgba(255,255,255,0.12)"
        self.setStyleSheet("""
            QToolButton {
                background: %s;
                color: #ffffff;
                border: none;
                border-radius: 18px;
                font-size: 13px;
                font-family: '%s';
                padding-top: 6px;
            }
            QToolButton:pressed { background: rgba(255,255,255,0.28); }
        """ % (bg, FONT))


class QuickPanel(QWidget):
    """下拉状态栏 / 快捷开关面板"""
    PANEL_H = 430

    def __init__(self, shell):
        super().__init__(shell)
        self.shell = shell
        self.setGeometry(0, 0, W, self.PANEL_H)
        self.setVisible(False)
        self.env = os.environ.copy()
        self.env.update({"DISPLAY": ":0", "XAUTHORITY": "/run/user/1000/gdm/Xauthority",
                         "XDG_RUNTIME_DIR": "/run/user/1000"})
        self._loading = False

        lay = QVBoxLayout(self)
        lay.setContentsMargins(40, 20, 40, 18)
        lay.setSpacing(14)

        head = QHBoxLayout()
        title = QLabel("快捷开关", self)
        title.setStyleSheet("color: #fff; font-size: 20px; font-weight: 600; font-family: '%s'; background: transparent;" % FONT)
        head.addWidget(title)
        head.addStretch(1)
        self.info = QLabel("", self)
        self.info.setStyleSheet("color: rgba(255,255,255,0.85); font-size: 15px; font-family: '%s'; background: transparent;" % FONT)
        head.addWidget(self.info)
        lay.addLayout(head)

        row = QHBoxLayout()
        row.setSpacing(14)
        self.btns = {}
        for key, text, icon in (("wifi", "WiFi", "network-wireless"),
                                ("bt", "蓝牙", "bluetooth"),
                                ("air", "飞行模式", "airplane-mode"),
                                ("mute", "静音", "audio-volume-muted"),
                                ("shot", "截图", "applets-screenshooter"),
                                ("settings", "设置", "preferences-system")):
            b = ToggleButton(key, text, icon, self)
            b.clicked.connect(lambda checked=False, k=key: self.on_toggle(k))
            row.addWidget(b)
            self.btns[key] = b
        lay.addLayout(row)

        # 亮度
        brow = QHBoxLayout()
        bl = QLabel("亮度", self)
        bl.setFixedWidth(56)
        bl.setStyleSheet("color: rgba(255,255,255,0.85); font-size: 15px; font-family: '%s'; background: transparent;" % FONT)
        self.bright = QSlider(Qt.Horizontal, self)
        self.bright.setRange(1, 4095)
        self.bright.setStyleSheet(self._slider_css())
        brow.addWidget(bl)
        brow.addWidget(self.bright, 1)
        lay.addLayout(brow)

        # 音量
        vrow = QHBoxLayout()
        vl = QLabel("音量", self)
        vl.setFixedWidth(56)
        vl.setStyleSheet("color: rgba(255,255,255,0.85); font-size: 15px; font-family: '%s'; background: transparent;" % FONT)
        self.vol = QSlider(Qt.Horizontal, self)
        self.vol.setRange(0, 100)
        self.vol.setStyleSheet(self._slider_css())
        vrow.addWidget(vl)
        vrow.addWidget(self.vol, 1)
        lay.addLayout(vrow)

        brow2 = QHBoxLayout()
        brow2.setSpacing(16)
        brow2.addStretch(1)
        for text, fn in (("关机", lambda: subprocess.Popen(["lxqt-leave", "--shutdown"])),
                         ("重启", lambda: subprocess.Popen(["lxqt-leave", "--reboot"])),
                         ("收起", self.shell.close_panel)):
            b = QToolButton(self)
            b.setText(text)
            b.setFixedSize(120, 44)
            b.setStyleSheet("""
                QToolButton { background: rgba(255,255,255,0.14); color: #fff; border: none;
                              border-radius: 22px; font-size: 15px; font-family: '%s'; }
                QToolButton:pressed { background: rgba(255,255,255,0.3); }
            """ % FONT)
            b.clicked.connect(fn)
            brow2.addWidget(b)
        lay.addLayout(brow2)

        self._bright_timer = QTimer(self)
        self._bright_timer.setSingleShot(True)
        self._bright_timer.timeout.connect(self._apply_brightness)
        self.bright.valueChanged.connect(self._on_bright_changed)

        self._vol_timer = QTimer(self)
        self._vol_timer.setSingleShot(True)
        self._vol_timer.timeout.connect(self._apply_volume)
        self.vol.valueChanged.connect(self._on_vol_changed)

    @staticmethod
    def _slider_css():
        return """
            QSlider::groove:horizontal { height: 8px; background: rgba(255,255,255,0.18); border-radius: 4px; }
            QSlider::sub-page:horizontal { background: #4f8cff; border-radius: 4px; }
            QSlider::handle:horizontal { width: 26px; height: 26px; margin: -9px 0;
                border-radius: 13px; background: #ffffff; }
        """

    def paintEvent(self, ev):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(18, 26, 46, 245))
        p.drawRoundedRect(QRectF(-24, -30, W + 48, self.PANEL_H + 30), 30, 30)
        p.end()

    # ---------- 状态 ----------
    def _rfkill_state(self, kind):
        try:
            out = subprocess.check_output(["rfkill", "list", kind], text=True,
                                          stderr=subprocess.DEVNULL, timeout=2)
            return "Soft blocked: yes" not in out
        except Exception:
            return True

    def _read_brightness(self):
        try:
            return int(open("/sys/class/backlight/backlight/brightness").read().strip())
        except Exception:
            return 1800

    def _read_volume(self):
        try:
            out = subprocess.check_output(["pactl", "get-sink-volume", "@DEFAULT_SINK@"],
                                          env=self.env, text=True, stderr=subprocess.DEVNULL, timeout=2)
            m = re.search(r"(\d+)%", out)
            return int(m.group(1)) if m else 50
        except Exception:
            return 50

    def refresh(self):
        self._loading = True
        cap = read_battery()
        t = time.localtime()
        self.info.setText("%s  %s  %s" % (time.strftime("%H:%M", t), "WiFi已连接" if wifi_online() else "WiFi未连接",
                                         ("电量 %d%%" % cap) if cap >= 0 else ""))
        wifi = self._rfkill_state("wifi")
        bt = self._rfkill_state("bluetooth")
        air = not wifi and not bt
        self.btns["wifi"].setActive(wifi)
        self.btns["bt"].setActive(bt)
        self.btns["air"].setActive(air)
        try:
            muted = "yes" in subprocess.check_output(["pactl", "get-sink-mute", "@DEFAULT_SINK@"],
                                                     env=self.env, text=True, stderr=subprocess.DEVNULL, timeout=2)
        except Exception:
            muted = False
        self.btns["mute"].setActive(muted)
        self.btns["mute"].setText("已静音" if muted else "静音")
        self.bright.setValue(max(1, min(4095, self._read_brightness())))
        self.vol.setValue(max(0, min(100, self._read_volume())))
        self._loading = False

    # ---------- 交互 ----------
    def on_toggle(self, key):
        if key == "wifi":
            if self._rfkill_state("wifi"):
                subprocess.run(["sudo", "-n", "/usr/sbin/rfkill", "block", "wifi"],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            else:
                subprocess.run(["sudo", "-n", "/usr/sbin/rfkill", "unblock", "wifi"],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        elif key == "bt":
            if self._rfkill_state("bluetooth"):
                subprocess.run(["sudo", "-n", "/usr/sbin/rfkill", "block", "bluetooth"],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            else:
                subprocess.run(["sudo", "-n", "/usr/sbin/rfkill", "unblock", "bluetooth"],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        elif key == "air":
            if not self._rfkill_state("wifi") and not self._rfkill_state("bluetooth"):
                subprocess.run(["sudo", "-n", "/usr/sbin/rfkill", "unblock", "all"],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            else:
                subprocess.run(["sudo", "-n", "/usr/sbin/rfkill", "block", "all"],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        elif key == "mute":
            subprocess.run(["pactl", "set-sink-mute", "@DEFAULT_SINK@", "toggle"],
                           env=self.env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        elif key == "shot":
            self.shell.close_panel()
            self.shell.launch("gnome-screenshot --interactive")
            return
        elif key == "settings":
            self.shell.close_panel()
            self.shell.launch("gnome-control-center")
            return
        QTimer.singleShot(400, self.refresh)

    def _on_bright_changed(self, v):
        if not self._loading:
            self._bright_timer.start(120)

    def _apply_brightness(self):
        subprocess.run(["sudo", "-n", "/usr/local/sbin/mi6-brightness", str(self.bright.value())],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def _on_vol_changed(self, v):
        if not self._loading:
            self._vol_timer.start(120)

    def _apply_volume(self):
        subprocess.run(["pactl", "set-sink-volume", "@DEFAULT_SINK@", "%d%%" % self.vol.value()],
                       env=self.env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


class Shell(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("MIUI Shell")
        self.setWindowFlags(Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_X11NetWmWindowTypeDesktop, True)
        self.setAttribute(Qt.WA_TranslucentBackground, False)
        self.app_windows = []
        self.keyboard_proc = None
        self.resize(W, H)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self.status = StatusBar(self)
        root.addWidget(self.status)

        body = QVBoxLayout()
        body.setContentsMargins(54, 4, 54, 0)
        body.setSpacing(0)
        self.clock = ClockWidget(self)
        self.clock.setFixedSize(420, 150)
        body.addWidget(self.clock)
        body.addSpacing(12)

        grid = QGridLayout()
        grid.setHorizontalSpacing(18)
        grid.setVerticalSpacing(14)
        grid.setAlignment(Qt.AlignCenter)
        for i, (name, icon, cmd) in enumerate(APPS):
            b = AppButton(name, icon, cmd, 66)
            b.clicked.connect(lambda checked=False, c=cmd: self.launch(c))
            grid.addWidget(b, i // 6, i % 6, Qt.AlignCenter)
        body.addLayout(grid)
        body.addStretch(1)

        dock_row = QHBoxLayout()
        dock_row.setAlignment(Qt.AlignCenter)
        dock_row.setSpacing(18)
        for name, icon, cmd in DOCK:
            b = AppButton(name, icon, cmd, 52)
            b.setText("")
            b.setFixedSize(78, 78)
            b.clicked.connect(lambda checked=False, c=cmd: self.launch(c))
            dock_row.addWidget(b)
        body.addLayout(dock_row)
        body.addSpacing(38)
        root.addLayout(body, 1)

        self.recents = RecentsPage(self)
        self.catcher = PanelCatcher(self)
        self.panel = QuickPanel(self)
        self.status.clicked.connect(self.open_panel)
        self.bar = HomeBar(self)
        self.fdock = FloatingDock(self)

    def paintEvent(self, ev):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        g = QLinearGradient(0, 0, W, H)
        g.setColorAt(0.0, QColor(18, 32, 66))
        g.setColorAt(0.45, QColor(38, 66, 122))
        g.setColorAt(1.0, QColor(92, 70, 148))
        p.fillRect(self.rect(), g)
        for cx, cy, r, col in ((1050, 120, 260, QColor(255, 140, 200, 26)),
                               (140, 640, 280, QColor(80, 190, 255, 26)),
                               (900, 620, 220, QColor(140, 120, 255, 30))):
            grad = QLinearGradient(cx - r, cy - r, cx + r, cy + r)
            grad.setColorAt(0, col)
            grad.setColorAt(1, QColor(col.red(), col.green(), col.blue(), 0))
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(grad))
            p.drawEllipse(QRectF(cx - r, cy - r, 2 * r, 2 * r))
        p.end()

    def showEvent(self, ev):
        super().showEvent(ev)
        self.bar.show()
        self.fdock.show()
        self.bar.raise_()
        self.fdock.raise_()

    # ---------- 应用启动与窗口管理 ----------
    def launch(self, cmd):
        self.close_panel()
        env = os.environ.copy()
        env["DISPLAY"] = ":0"
        env["XAUTHORITY"] = "/run/user/1000/gdm/Xauthority"
        before = set(w[0] for w in list_windows())
        try:
            subprocess.Popen(cmd, shell=True, env=env,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             start_new_session=True)
        except Exception:
            return
        self.recents.setVisible(False)
        for delay in (700, 1400, 2400):
            QTimer.singleShot(delay, lambda b=before: self._fullscreen_new(b))

    def _fullscreen_new(self, before):
        now = list_windows()
        new = [w[0] for w in now if w[0] not in before]
        for wid in new:
            subprocess.run(["wmctrl", "-i", "-r", wid, "-b", "remove,fullscreen"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            subprocess.run(["wmctrl", "-i", "-r", wid, "-b", "add,maximized_vert,maximized_horz"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if wid not in self.app_windows:
                self.app_windows.append(wid)
        live = set(w[0] for w in now)
        self.app_windows = [w for w in self.app_windows if w in live]

    def open_panel(self):
        if self.panel.isVisible():
            self.close_panel()
            return
        self.recents.setVisible(False)
        self._kill_keyboard()
        self.catcher.setGeometry(0, 0, W, H)
        self.catcher.show()
        self.catcher.raise_()
        self.fdock.setVisible(False)
        self.panel.refresh()
        self.panel.show()
        self.panel.raise_()

    def close_panel(self):
        self.panel.setVisible(False)
        self.catcher.setVisible(False)
        self.fdock.setVisible(True)
        self.fdock.raise_()

    def go_home(self):
        self.close_panel()
        self.recents.setVisible(False)
        self._kill_keyboard()
        for wid, cls, title in list_windows():
            subprocess.run(["wmctrl", "-i", "-r", wid, "-b", "add,hidden"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.show()
        self.bar.raise_()
        self.fdock.raise_()

    def _kill_keyboard(self):
        if self.keyboard_proc is not None:
            if self.keyboard_proc.poll() is None:
                self.keyboard_proc.terminate()
            self.keyboard_proc = None
        self.bar.show()
        self.bar.raise_()

    def close_current(self):
        try:
            wid = subprocess.check_output(["xdotool", "getactivewindow"], text=True,
                                          stderr=subprocess.DEVNULL).strip()
            if wid:
                subprocess.run(["wmctrl", "-i", "-c", wid],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            pass

    # ---------- 多任务 ----------
    def show_recents(self):
        self.close_panel()
        self._kill_keyboard()
        for wid, cls, title in list_windows():
            subprocess.run(["wmctrl", "-i", "-r", wid, "-b", "add,hidden"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.show()
        QTimer.singleShot(250, self._open_recents)

    def _open_recents(self):
        self.recents.setGeometry(0, 0, W, H)
        self.recents.reload()
        self.recents.setVisible(True)
        self.recents.raise_()
        self.bar.raise_()
        self.fdock.raise_()

    def switch_to(self, wid):
        self.recents.setVisible(False)
        self._kill_keyboard()
        subprocess.Popen(["wmctrl", "-i", "-r", wid, "-b", "remove,hidden"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.Popen(["wmctrl", "-i", "-a", wid], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.Popen(["wmctrl", "-i", "-r", wid, "-b", "remove,fullscreen"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.Popen(["wmctrl", "-i", "-r", wid, "-b", "add,maximized_vert,maximized_horz"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # ---------- 虚拟键盘 ----------
    def toggle_keyboard(self):
        if self.keyboard_proc is not None and self.keyboard_proc.poll() is None:
            self.keyboard_proc.terminate()
            self.keyboard_proc = None
            self.bar.show()
            self.bar.raise_()
            return
        env = os.environ.copy()
        env["DISPLAY"] = ":0"
        env["XAUTHORITY"] = "/run/user/1000/gdm/Xauthority"
        self.keyboard_proc = subprocess.Popen(
            ["matchbox-keyboard", "--fontptsize", "14"], env=env,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        self.bar.setVisible(False)
        QTimer.singleShot(500, self._raise_keyboard)
        QTimer.singleShot(1500, self._check_keyboard)

    def _check_keyboard(self):
        if self.keyboard_proc is not None and self.keyboard_proc.poll() is not None:
            self.keyboard_proc = None
            self.bar.show()
            self.bar.raise_()
        elif self.keyboard_proc is not None:
            QTimer.singleShot(1500, self._check_keyboard)

    def _raise_keyboard(self):
        try:
            out = subprocess.check_output(["xdotool", "search", "--name", "^Keyboard$"],
                                          text=True, stderr=subprocess.DEVNULL)
            for dec in out.split():
                hexid = hex(int(dec))
                subprocess.run(["wmctrl", "-i", "-r", hexid, "-b", "add,above"],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            pass


def main():
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, False)
    app = QApplication([])
    app.setFont(QFont(FONT, 10))
    QIcon.setThemeName("Papirus")
    shell = Shell()
    shell.setGeometry(0, 0, W, H)
    shell.showFullScreen()
    shell.bar.show()
    shell.fdock.show()
    shell.raise_()
    shell.activateWindow()
    raise SystemExit(app.exec_())


if __name__ == "__main__":
    main()
