"""Exercise Qt in-process. The Windows package and physical USB need separate smoke tests."""
import os
from random import Random
import unittest

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QAbstractButton

from prism.app import Controller
from prism.dashboard import render
from prism.engine import SimulationEngine
from prism.ui import ASSETS, load_fonts


class InterfaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication(["test", "-platform", "offscreen"])
        cls.app.setQuitOnLastWindowClosed(False)
        load_fonts()

    def session(self):
        c = Controller(self.app)
        c.start()
        c.window.activateWindow()
        self.app.processEvents()
        self.assertTrue(c.window.isFullScreen())
        self.assertTrue(c.window.windowFlags() & Qt.WindowType.FramelessWindowHint)
        self.assertFalse(c.window.windowFlags() & Qt.WindowType.WindowStaysOnTopHint)
        self.assertFalse(c.window.findChildren(QAbstractButton))
        self.assertTrue(c.animation.timer.isActive())
        return c

    def test_shortcut_every_stage(self):
        for phase in range(5):
            with self.subTest(phase=phase):
                c = self.session()
                # Move the time origin, retaining a running timer and the real shortcut.
                c.loop.start = -c.loop.scan.boundaries[phase]*c.loop.scan.duration - .3
                c.tick()
                self.assertEqual(c.window.frame.done, phase == 4)
                if phase < 4:
                    self.assertEqual(c.window.frame.phase, phase)
                QTest.keyClick(c.window, Qt.Key.Key_Q,
                               Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier)
                self.app.processEvents()
                self.assertTrue(c.cleanup.closed)
                self.assertFalse(c.animation.timer.isActive())
                self.assertFalse(c.window.isVisible())
                self.assertFalse(c.shortcut.key.isEnabled())
                c.cleanup.stop()
                c.window.deleteLater()

    def test_ordinary_close_and_unrelated_keys(self):
        c = self.session()
        for key in (Qt.Key.Key_Escape, Qt.Key.Key_Q):
            QTest.keyClick(c.window, key)
            self.assertTrue(c.window.isVisible())
        QTest.keyClick(c.window, Qt.Key.Key_Q, Qt.KeyboardModifier.ControlModifier)
        self.assertTrue(c.animation.timer.isActive())
        c.window.close()
        self.assertTrue(c.cleanup.closed)
        self.assertFalse(c.animation.timer.isActive())
        self.assertFalse(c.window.isVisible())
        c.window.deleteLater()

    def test_timer_ticks_and_restarts(self):
        c = self.session()
        c.loop.start = -c.loop.scan.length + .005
        for _ in range(20):
            QTest.qWait(20)
            if c.window.frame.cycle >= 2:
                break
        self.assertEqual(c.window.frame.cycle, 2)
        self.assertTrue(c.animation.timer.isActive())
        c.window.close()
        c.window.deleteLater()

    def test_renderer_and_assets(self):
        plan = SimulationEngine(Random(88), 2)
        for name in ("field.png", "surface1.png", "surface-1.png"):
            self.assertFalse(QImage(str(ASSETS / name)).isNull())
        for w, h in ((1366,768),(1920,1080),(1024,768),(800,1050),(540,960),(2100,850)):
            image = QImage(w, h, QImage.Format.Format_RGB32)
            with QPainter(image) as painter:
                render(painter, w, h, 1, plan.frame(22.1), 66)
            self.assertNotEqual(image.pixelColor(w//2,h//2).name(), "#000000")
