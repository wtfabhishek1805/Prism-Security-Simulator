"""The complete interface is one normal top-level Qt window. No input grabs."""
from __future__ import annotations

import math
from functools import lru_cache

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFontMetricsF, QBrush, QColor, QPainter, QPainterPath, QPixmap
from PySide6.QtWidgets import QWidget

from .engine import Frame, HISTORY_SECONDS, clock
from .orb import draw_orb
from .ui import (BG, BLUE, DIM, GOLD, ICE, INK, LINE, MINT, NO_BRUSH, NO_PEN, PANEL,
                 R, alpha, box, disc, font, glyph, gradient, halo, line, mark, stroke, txt)

EVENT_STYLES = {
    "info": ("Volume ready", "cube", ICE),
    "phase": ("Scan in progress", "scan", ICE),
    "ok": ("Verified", "check", DIM),
    "flag": ("Simulated threat detected", "alert", GOLD),
    "safe": ("Simulated threat isolated", "guard", MINT),
    "done": ("Cycle complete", "check", MINT),
}


def header(p, w, elapsed, frame):
    mark(p, -1, 25, 41)
    txt(p, 51, 45, "PRISM", 24, bold=True, track=1.8)
    if w > 760:
        line(p, 166, 33, 166, 57, "#2c3b4c")
        txt(p, 187, 45, "Security simulator", 16, "#b1c1d3")
    if w > 615:
        glyph(p, "cycle", w - 347, 45, 18, DIM)
        txt(p, w - 329, 45, f"Cycle {frame.cycle:02d}", 15, INK, limit=96)
    glyph(p, "clock", w - 213, 45, 17, DIM)
    txt(p, w - 196, 45, clock(elapsed), 15, INK, mono=True)
    box(p, w - 101, 30, 101, 30, 15, alpha(MINT, 14), alpha(MINT, 72))
    disc(p, w - 85, 45, 3, MINT)
    halo(p, w - 85, 45, 10, MINT, 110 + 50 * math.sin(elapsed * 3))
    txt(p, w - 74, 45, "SIMULATION", 10, MINT, bold=True, track=.55)
    line(p, 0, 87, w, 87)


def detail(p, x, cy, w, f: Frame):
    p.save()
    p.translate(x, cy - 165)
    # Stage rail, title and fictional path.
    for i in range(4):
        box(p, i * 22, 8, 16, 4, 2, MINT if i <= f.phase else "#24394d")
    label = "ALL PHASES COMPLETE" if f.done else f"PHASE 0{f.phase+1}  /  04"
    txt(p, 101, 10, label, 12, MINT, mono=True, track=1.2)
    txt(p, 0, 56, f.heading, 38 if w > 475 else 32, bold=True, track=-1.1, limit=w)
    glyph(p, "cycle" if f.done else "file", 9, 102, 18, DIM)
    txt(p, 29, 102, f.path, 14, "#a2b8cc", mono=True, limit=w-30)
    bar = max(5, w*f.progress)
    box(p, 0, 130, w, 6, 3, "#213346")
    box(p, 0, 130, bar, 6, 3, gradient(0, 0, max(80, bar), 0, "#4a8aff", ICE, MINT))
    if not f.done:
        halo(p, bar - 2, 133, 14, MINT, 145)
        disc(p, bar-2, 133, 2.7, INK)
    for fraction in f.markers:
        line(p, w * fraction, 129, w * fraction, 137, BG, 3)
    # Three counters share a single baseline.
    stats = (("pages", "Files scanned", f.checked, ICE),
             ("alert", "Threats", f.flagged, GOLD),
             ("guard", "Isolated", f.isolated, MINT))
    for i, (ic, name, n, col) in enumerate(stats):
        left = (0, .395, .725)[i] * w
        if i:
            line(p, left - .056 * w, 166, left - .056 * w, 218, LINE)
        glyph(p, ic, left + 9, 173, 18, col)
        txt(p, left + 25, 173, name, 14, "#adc0d3")
        txt(p, left, 207, f"{n:,}", 29, INK if not i or not n else col, bold=True, track=-.6)
    # Alerts stay inside the display, never in the system notification area.
    title, ic, color = EVENT_STYLES[f.notice.kind]
    detail_text = f.notice.text
    if f.notice.kind == "phase":
        title = "Virtual volume active"
        detail_text = f"Checking the {f.zone} test environment"
    if f.notice.kind == "info":
        title = "Simulation started"
    box(p, 0, 253, w, 77, 13, alpha(color, 13), alpha(color, 48))
    box(p, 16, 271, 41, 41, 11, alpha(color, 21))
    glyph(p, ic, 36.5, 291.5, 23, color)
    p.setOpacity(min(1, .5 + max(0, f.t-f.notice.at)*2.4))
    txt(p, 73, 280, title, 15, color, bold=True, limit=w-84)
    txt(p, 73, 303, detail_text, 14, "#bacbdb", limit=w-84)
    p.restore()


def activity(p, x, y, w, h, f):
    box(p, x, y, w, h, 17, PANEL, LINE)
    glyph(p, "activity", x+34, y+31, 20, ICE)
    txt(p, x+55, y+31, "Scan activity", 17, bold=True)
    txt(p, x+w-25, y+31, "EVENT LOG", 11, DIM, mono=True, track=1.2, align="right")
    line(p, x+23, y+58, x+w-23, y+58)
    n = 5 if h >= 228 else (4 if h >= 188 else 3)
    gap = (h - 74) / n
    for i, event in enumerate(f.log[:n]):
        cy = y+64+(i+.5)*gap
        color = EVENT_STYLES[event.kind][2]
        p.save()
        if i == 0:
            p.setOpacity(.5 + .5 * min(1, (f.t-event.at)*6))
        elif i >= 3:
            p.setOpacity(.8)
        txt(p, x+24, cy, clock(event.at)[3:], 13, DIM, mono=True)
        disc(p, x+89, cy, 3, color)
        txt(p, x+106, cy, event.text, 14, "#c3d2e1" if event.kind == "ok" else color,
            limit=w-126)
        p.restore()


def chart(p, x, y, w, h, f):
    box(p, x, y, w, h, 17, PANEL, LINE)
    glyph(p, "pulse", x+34, y+31, 21, MINT)
    txt(p, x+55, y+31, "Scan rate", 17, bold=True)
    txt(p, x+w-25, y+31, f"LAST {HISTORY_SECONDS} S", 11, DIM, mono=True,
        track=1.1, align="right")
    label = f"{int(f.rate):,}"
    txt(p, x+24, y+74, label, 27, bold=True, track=-.6)
    txt(p, x+32+QFontMetricsF(font(27, True, False, -.6)).horizontalAdvance(label), y+78, "files/s", 14, DIM)
    left, base, width, height = x+25, y+h-24, w-51, h-123
    for i in range(3):
        line(p, left, base - i*height/2, left+width, base - i*height/2, "#1c3043")
    path = QPainterPath()
    inc = width/(len(f.graph)-1)
    peak = max(3400, max(f.graph)*1.12)
    last_y = base
    for i, v in enumerate(f.graph):
        px, py = left+i*inc, base - height*min(1., v/peak)
        if i:
            path.cubicTo(px-inc*.5, last_y, px-inc*.5, py, px, py)
        else:
            path.moveTo(px, py)
        last_y = py
    fill = QPainterPath(path)
    fill.lineTo(left+width, base)
    fill.lineTo(left, base)
    fill.closeSubpath()
    p.setPen(NO_PEN)
    p.setBrush(QBrush(gradient(0, base-height, 0, base, alpha(MINT, 88), alpha(MINT, 0))))
    p.drawPath(fill)
    p.setBrush(NO_BRUSH)
    p.setPen(stroke(gradient(left, 0, left+width, 0, BLUE, ICE, MINT), 2.15))
    p.drawPath(path)
    halo(p, left+width, last_y, 15, MINT, 150)
    disc(p, left+width, last_y, 4, MINT)
    disc(p, left+width, last_y, 1.8, INK)


@lru_cache(maxsize=1)
def backdrop(outer_w, h, margin, cx, center, size, cards_y, resolution):
    bg = QPixmap(round(outer_w * resolution), round(h * resolution))
    bg.fill(QColor(BG))
    with QPainter(bg) as p:
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.scale(resolution, resolution)
        p.translate(margin, 0)
        halo(p, cx, center, size*.94, "#153966", 102)
        halo(p, cx-size*.18, center-size*.1, size*.47, "#035d77", 63)
        # Subtle engineering grid near the scanner only.
        p.save()
        p.setClipRect(R(-margin, 88, outer_w, cards_y-89))
        for i in range(-12, 13):
            for j in range(-9, 10):
                fade = max(0, 1-math.hypot(i/12, j/10))
                if fade > .1:
                    disc(p, cx+i*27, center+j*27, .93, alpha(ICE, 58*fade))
        p.restore()
    return bg


def render(p, width, height, density, f, elapsed):
    p.fillRect(R(0, 0, width, height), QColor(BG))
    p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing
                     | QPainter.RenderHint.SmoothPixmapTransform)
    # Scale in logical units, cap line lengths on ultrawide displays.
    portrait = width < height * 1.16
    thin = height > width * 1.75
    if portrait:
        scale = min(width / (680 if thin else 810), height / (1370 if thin else 1170))
        max_width, max_height = 1100, 1540 if thin else 1330
    else:
        scale = min(width / 1230, height / 736)
        max_width, max_height = 1470, 957
    outer_w, h = min(max_width, width/scale), min(max_height, height/scale)
    margin = 46 if portrait else 65
    w = outer_w - 2*margin
    p.save()
    p.translate((width-scale*w)*.5, (height-h*scale)*.5)
    p.scale(scale, scale)
    if portrait:
        cards_h = 444 if thin else 230
        cards_y = h-64-cards_h
        center = (84 + cards_y - 380) * .5
        cx = w*.5
        size = min(503, (center-86)*2)
        detail_y = cards_y-204
    else:
        cards_h = min(250, max(193, h*.264))
        cards_y = h-65-cards_h
        center = detail_y = (cards_y+87) * .5
        cx = w * .217
        size = min(w*.424, (cards_y-87)*.98)
    bg = backdrop(outer_w, h, margin, cx, center, size, cards_y, min(scale*density, 2))
    p.drawPixmap(R(-margin, 0, outer_w, h), bg, R(bg.rect()))
    header(p, w, elapsed, f)
    draw_orb(p, cx, center, size, f, density*scale)
    if portrait:
        dw = min(w, 690)
        detail(p, (w-dw)*.5, detail_y, dw, f)
    else:
        detail(p, w*.48, detail_y, w*.52, f)
    if thin:
        activity(p, 0, cards_y, w, 221, f)
        chart(p, 0, cards_y+239, w, 205, f)
    else:
        split = w * .59
        activity(p, 0, cards_y, split-10, cards_h, f)
        chart(p, split+10, cards_y, w-split-10, cards_h, f)
    glyph(p, "cube", 9, h-31, 17, DIM)
    txt(p, 25, h-31, "Fictional data only. No device files are accessed.", 13, DIM, limit=w-198)
    glyph(p, "cycle", w-126, h-31, 17, DIM)
    txt(p, w, h-31, "Continuous mode", 13, DIM, align="right")
    p.restore()


class Dashboard(QWidget):
    closing = Signal()

    def __init__(self, frame):
        super().__init__(None, Qt.WindowType.Window | Qt.WindowType.FramelessWindowHint)
        self.setWindowTitle("Prism | Security simulation")
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent)
        self.frame, self.elapsed = frame, 0.0

    def present(self, frame, elapsed):
        self.frame, self.elapsed = frame, elapsed
        self.update()

    def paintEvent(self, event):
        with QPainter(self) as p:
            render(p, self.width(), self.height(), self.devicePixelRatioF(), self.frame, self.elapsed)

    def closeEvent(self, event):
        self.closing.emit()
        event.accept()
