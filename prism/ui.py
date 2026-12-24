"""Qt drawing primitives. Sizes use logical pixels, including at fractional DPI."""
from functools import lru_cache
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (QBrush, QColor, QFont, QFontDatabase, QFontMetricsF, QIcon,
                           QLinearGradient, QPainter, QPen, QPixmap, QPolygonF,
                           QRadialGradient)

ASSETS = Path(__file__).resolve().parent.parent / "assets"
BG = "#080e19"
PANEL = "#0d1726"
LINE = "#203144"
INK = "#f1f7ff"
DIM = "#90a6bd"
MINT = "#50edc1"
ICE = "#60d9fc"
GOLD = "#ffc178"
BLUE = "#649aff"
NO_PEN = Qt.PenStyle.NoPen
NO_BRUSH = Qt.BrushStyle.NoBrush
R = QRectF
P = QPointF


def load_fonts():
    for name in ("Inter_400Regular", "Inter_700Bold", "DMMono_400Regular"):
        QFontDatabase.addApplicationFont(str(ASSETS / (name + ".ttf")))


@lru_cache(maxsize=96)
def font(size, bold=False, mono=False, track=0):
    f = QFont("DM Mono" if mono else "Inter")
    f.setPixelSize(size)
    if bold:
        f.setWeight(QFont.Weight.Bold)
    if track:
        f.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, track)
    f.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
    return f


def txt(p, x, cy, label, size, color=INK, *, bold=False, mono=False,
        track=0, align="left", limit=None):
    f = font(size, bold, mono, track)
    p.setFont(f)
    m = QFontMetricsF(f)
    if limit and m.horizontalAdvance(label) > limit:
        label = m.elidedText(label, Qt.TextElideMode.ElideRight, limit)
    if align != "left":
        x -= m.horizontalAdvance(label) * (.5 if align == "center" else 1)
    p.setPen(QColor(color))
    p.drawText(P(x, cy + (m.ascent() - m.descent()) * .5), label)


def alpha(color, amount):
    c = QColor(color)
    c.setAlpha(round(max(0, min(255, amount))))
    return c


def stroke(color, weight=1):
    return QPen(QBrush(color if not isinstance(color, str) else QColor(color)), weight,
                Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)


def line(p, x1, y1, x2, y2, color=LINE, weight=1):
    p.setPen(stroke(color, weight))
    p.drawLine(P(x1, y1), P(x2, y2))


def box(p, x, y, w, h, radius, color, border=None):
    p.setPen(stroke(border) if border is not None else NO_PEN)
    p.setBrush(QBrush(QColor(color) if isinstance(color, str) else color))
    p.drawRoundedRect(R(x, y, w, h), radius, radius)


def disc(p, x, y, radius, color):
    p.setPen(NO_PEN)
    p.setBrush(QBrush(QColor(color) if isinstance(color, str) else color))
    p.drawEllipse(P(x, y), radius, radius)


def halo(p, x, y, radius, color, opacity):
    grad = QRadialGradient(P(x, y), radius)
    grad.setColorAt(0, alpha(color, opacity))
    grad.setColorAt(.45, alpha(color, opacity * .33))
    grad.setColorAt(1, alpha(color, 0))
    disc(p, x, y, radius, grad)


def gradient(x, y, end_x, end_y, *colors):
    g = QLinearGradient(x, y, end_x, end_y)
    for i, c in enumerate(colors):
        g.setColorAt(i / (len(colors) - 1), QColor(c))
    return g


def mark(p, x, y, s):
    """Folded triangular ribbon, shared by the dashboard and Windows app icon."""
    p.save()
    p.translate(x, y)
    p.scale(s / 40, s / 40)
    for pts, colors in (
        ([(1, 33), (17.5, 4), (22, 12), (10, 33)], (MINT, "#4fc7ff")),
        ([(20, 3), (25, 3), (40, 30), (30, 30), (17.5, 7)], (MINT, "#3895ef")),
        ([(13, 33), (18, 25), (37, 25), (32.5, 33)], ("#52a3ff", "#7c7bff")),
    ):
        p.setPen(NO_PEN)
        p.setBrush(QBrush(gradient(8, 2, 26, 33, *colors)))
        p.drawPolygon(QPolygonF([P(a, b) for a, b in pts]))
    p.restore()


def icon_bitmap(size):
    pix = QPixmap(size, size)
    pix.fill(Qt.GlobalColor.transparent)
    with QPainter(pix) as p:
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        box(p, 0, 0, size, size, size * .23, BG)
        mark(p, size * .09, size * .125, size * .82)
    return pix


def app_icon():
    ico = QIcon()
    for n in (16, 32, 48, 64, 128, 256):
        ico.addPixmap(icon_bitmap(n))
    return ico


# Outlined 24-unit glyphs. They are decorative labels, never interactive controls.
_GLYPHS = {
    "pages": [[(7, 3), (15, 3), (20, 8), (20, 21), (7, 21), (7, 3)],
              [(14, 3), (14, 9), (20, 9)], [(3, 7), (3, 17)]],
    "file": [[(5, 2), (14, 2), (20, 8), (20, 22), (5, 22), (5, 2)],
             [(14, 2), (14, 8), (20, 8)], [(9, 13), (16, 13)], [(9, 17), (14, 17)]],
    "alert": [[(12, 3), (22, 20), (2, 20), (12, 3)], [(12, 9), (12, 13)], [(12, 16), (12, 16.3)]],
    "guard": [[(12, 2), (21, 6), (20, 14), (17, 19), (12, 22), (7, 19), (4, 14), (3, 6), (12, 2)],
              [(8.5, 12), (11, 14.5), (16, 9.5)]],
    "pulse": [[(2, 13), (6, 13), (10, 4), (14, 20), (18, 10), (20, 13), (23, 13)]],
    "activity": [[(3, 6), (5, 6)], [(9, 6), (21, 6)], [(3, 12), (5, 12)], [(9, 12), (21, 12)],
                 [(3, 18), (5, 18)], [(9, 18), (18, 18)]],
    "clock": [[(12, 7), (12, 12), (16, 14)]],
    "check": [[(5, 12), (10, 17), (19, 7)]],
    "cycle": [[(21, 4), (21, 10), (15, 10)], [(3, 20), (3, 14), (9, 14)]],
    "cube": [[(12, 2), (21, 7), (21, 17), (12, 22), (3, 17), (3, 7), (12, 2)],
             [(3, 7), (12, 12), (21, 7)], [(12, 12), (12, 22)]],
    "scan": [[(3, 9), (3, 4), (8, 4)], [(16, 4), (21, 4), (21, 9)],
             [(3, 15), (3, 20), (8, 20)], [(16, 20), (21, 20), (21, 15)], [(6, 12), (18, 12)]],
}
_SHAPES = {key: [QPolygonF([P(x, y) for x, y in points]) for points in lines]
           for key, lines in _GLYPHS.items()}


def glyph(p, shape, x, y, size, color):
    p.save()
    p.translate(x - size / 2, y - size / 2)
    p.scale(size / 24, size / 24)
    p.setPen(stroke(color, 1.8))
    p.setBrush(NO_BRUSH)
    if shape == "clock":
        p.drawEllipse(R(2, 2, 20, 20))
    if shape == "cycle":
        p.drawArc(R(3, 3, 18, 18), 16 * 15, 16 * 145)
        p.drawArc(R(3, 3, 18, 18), 16 * 195, 16 * 145)
    for path in _SHAPES[shape]:
        p.drawPolyline(path)
    p.restore()
