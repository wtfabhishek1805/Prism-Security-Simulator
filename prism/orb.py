"""Procedural animated scan field with cached paths and bounded rendering work."""
from __future__ import annotations

import math
from functools import lru_cache
from random import Random

from PySide6.QtGui import QFontMetricsF, QPainter, QPainterPath, QPixmap, QRadialGradient
from PySide6.QtCore import Qt

from .ui import (ASSETS, BLUE, ICE, INK, MINT, NO_BRUSH, NO_PEN, P, R, alpha, disc, font, gradient,
                 halo, line, stroke, txt)

sin, cos, TAU = math.sin, math.cos, math.tau


def polar(r, angle):
    return P(r * cos(angle), r * sin(angle))


@lru_cache(maxsize=2)
def field(resolution):
    """Only rebuild the fine static ticks and dot field on resolution changes."""
    image = QPixmap(resolution, resolution)
    image.fill(Qt.GlobalColor.transparent)
    rng = Random(67)
    with QPainter(image) as p:
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.scale(resolution / 440, resolution / 440)
        p.translate(220, 220)
        halo(p, 0, 0, 217, "#016fbe", 90)
        p.setBrush(NO_BRUSH)
        for radius, col, width in [(196, "#497e9c", .65), (177, "#5896a9", .65),
                                   (159, ICE, .7), (152, BLUE, 1), (136, BLUE, .5)]:
            p.setPen(stroke(alpha(col, 74), width))
            p.drawEllipse(P(), radius, radius)
        for i in range(180):
            a = TAU * i / 180
            major = i % 15 == 0
            start = 184 if major else (187 if i % 5 == 0 else 190)
            p.setPen(stroke(alpha(ICE, 150 if major else 65), 1.3 if major else 1))
            p.drawLine(polar(start, a), polar(193, a))
        for i in range(4):
            p.rotate(90)
            line(p, 199, 0, 208, 0, alpha(ICE, 130), 1.2)
            line(p, 203.5, -3, 203.5, 3, alpha(ICE, 130), 1.2)
        # Dotted spherical meridians behind the wave surface.
        for j in range(-34, 35):
            y = 148 * sin(j * .044)
            width = 148 * cos(j * .044)
            for i in range(-31, 32):
                x = width * sin(i * .049 + .015 * (j % 2))
                if x*x + y*y > 66**2:
                    disc(p, x, y, .64, alpha(ICE if y < 0 else BLUE, rng.randint(32, 104)))
        for _ in range(220):
            pt = polar(rng.uniform(116, 213), rng.random() * TAU)
            disc(p, pt.x(), pt.y(), rng.uniform(.25, 1.1), alpha(ICE, rng.randint(28, 160)))
    return image


@lru_cache(maxsize=1)
def mesh():
    # One family of contours, shared between frames. No external media or OpenGL.
    curves = []
    for i in range(61):
        u = i / 60
        a = TAU * u
        path = QPainterPath()
        for j in range(161):
            t = TAU * j / 160
            r = 127 + 13 * sin(3 * t + a * .76) + 7 * sin(5 * t - a) + 5 * cos(8 * t + a * .45)
            r -= 34 * (1 - u) * (.5 + .5 * sin(2 * t - .25 + a * .48))
            pt = polar(r, t)
            if j == 0:
                path.moveTo(pt)
            else:
                path.lineTo(pt)
        curves.append(path)
    return curves


def surface(side):
    image = QPixmap(960, 960)
    image.fill(Qt.GlobalColor.transparent)
    with QPainter(image) as p:
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.translate(480, 480)
        p.scale(3, 3)
        p.setBrush(NO_BRUSH)
        col = gradient(-115, -100, 115, 100, MINT, ICE, "#348df7", "#827dff")
        for i, path in enumerate(mesh()):
            if side < 0 and i % 2:
                continue
            p.setOpacity((.16 + .47 * (i / 60)**3) * (1 if side > 0 else .53))
            p.setPen(stroke(col, .77 if side > 0 else .58))
            p.drawPath(path)
    return image


@lru_cache(maxsize=6)
def artwork(name, resolution):
    source = QPixmap(str(ASSETS / (name + ".png")))
    if source.isNull():
        source = field(1210) if name == "field" else surface(int(name[7:]))
    target = resolution if name == "field" else int(resolution * .91)
    return source.scaledToWidth(target, Qt.TransformationMode.SmoothTransformation)


def draw_orb(p, cx, cy, size, frame, density):
    p.save()
    p.translate(cx, cy)
    p.scale(size / 440, size / 440)
    resolution = min(1440, max(440, int(size * density)))
    p.drawPixmap(R(-220, -220, 440, 440), artwork("field", resolution), R(0, 0, resolution, resolution))
    a = TAU * frame.t / frame.period
    p.setBrush(NO_BRUSH)
    # Counter-rotating wire surfaces give the sphere a slow rolling motion.
    for side in (1, -1):
        p.save()
        p.rotate(16 * side + 82 * frame.tilt + a * (3.5 if side > 0 else -1.8))
        p.scale(1, side * (.97 + .032 * sin(a * .43)))
        texture = artwork(f"surface{side}", resolution)
        p.drawPixmap(R(-160, -160, 320, 320), texture, R(texture.rect()))
        p.restore()
    # Circular scanner and moving samples.
    p.setBrush(NO_BRUSH)
    for i in range(3):
        angle = (i * 120 + a * 12) % 360
        p.setPen(stroke(alpha(ICE, 128), 1.15))
        p.drawArc(R(-177, -177, 354, 354), int(angle * 16), 16 * 31)
    sweep = 360 * frame.progress
    ring = gradient(-146, 120, 112, -124, BLUE, ICE, MINT)
    p.setPen(stroke("#193f56", 4))
    p.drawEllipse(P(), 168, 168)
    if sweep > 0:
        p.setPen(stroke(ring, 4.3))
        p.drawArc(R(-168, -168, 336, 336), 90 * 16, -int(sweep * 16))
    for i in range(9):
        angle = a * (.22 + (i % 3) * .082) * (-1 if i % 2 else 1) + TAU * i / 9
        pt = polar(132 + 18 * sin(i * 2.7 + .43 * a), angle)
        color = ICE if i % 3 else MINT
        halo(p, pt.x(), pt.y(), 12, color, 150)
        disc(p, pt.x(), pt.y(), 1.8 if i % 3 else 2.3, INK)
    pt = polar(168, math.radians(sweep - 90))
    halo(p, pt.x(), pt.y(), 21, MINT, 230)
    disc(p, pt.x(), pt.y(), 5, MINT)
    disc(p, pt.x(), pt.y(), 2.9, INK)
    grad = QRadialGradient(P(), 126)
    for r, opacity in ((0., 255), (.55, 248), (.78, 145), (1., 0)):
        grad.setColorAt(r, alpha("#071525", opacity))
    disc(p, 0, 0, 126, grad)
    value = "100" if frame.done else str(min(99, int(100 * frame.progress)))
    # Align the percent mark to the number's cap height.
    edge = QFontMetricsF(font(77, True, False, -3.1)).horizontalAdvance(value) / 2
    txt(p, -17, -9, value, 77, INK, bold=True, align="center", track=-3.1)
    txt(p, edge + 3, -22, "%", 29, MINT, bold=True, align="center")
    txt(p, 0, 42, "COMPLETE" if frame.done else "SCANNED", 11,
        "#a4c3da", bold=True, align="center", track=2.1)
    p.restore()
