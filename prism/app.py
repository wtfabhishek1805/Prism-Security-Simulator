"""Single-window controller, using the Qt event loop for all animation and exit."""
from __future__ import annotations

from PySide6.QtCore import QElapsedTimer, QTimer, Qt
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import QApplication

from .dashboard import Dashboard
from .engine import LoopManager
from .ui import app_icon, load_fonts


class AnimationManager:
    def __init__(self, window, callback):
        self.clock = QElapsedTimer()
        self.timer = QTimer(window)
        self.timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.timer.timeout.connect(callback)

    def start(self):
        self.clock.start()
        self.timer.start(32)

    def stop(self):
        self.timer.stop()


class ShortcutHandler:
    def __init__(self, window, exit_callback):
        self.key = QShortcut(QKeySequence("Ctrl+Shift+Q"), window)
        self.key.setContext(Qt.ShortcutContext.WindowShortcut)
        self.key.setAutoRepeat(False)
        self.key.activated.connect(exit_callback)


class CleanupManager:
    """App data is all in memory. The launchers own their own temporary files."""
    def __init__(self, animation, shortcut):
        self.animation = animation
        self.shortcut = shortcut
        self.closed = False

    def stop(self):
        if not self.closed:
            self.closed = True
            self.animation.stop()
            self.shortcut.key.setEnabled(False)


class Controller:
    def __init__(self, app):
        self.app = app
        self.loop = LoopManager()
        self.window = Dashboard(self.loop.sample(0))
        self.animation = AnimationManager(self.window, self.tick)
        self.shortcut = ShortcutHandler(self.window, self.close)
        self.cleanup = CleanupManager(self.animation, self.shortcut)
        self.window.closing.connect(self.cleanup.stop)
        self.app.aboutToQuit.connect(self.cleanup.stop)

    def start(self):
        self.window.showFullScreen()
        self.animation.start()

    def tick(self):
        if self.cleanup.closed:
            return
        elapsed = self.animation.clock.elapsed() / 1000
        self.window.present(self.loop.sample(elapsed), elapsed)

    def close(self):
        self.cleanup.stop()
        self.window.close()
        self.app.quit()


def run() -> int:
    app = QApplication(["Prism"])
    app.setApplicationName("Prism")
    app.setQuitOnLastWindowClosed(True)
    load_fonts()
    app.setWindowIcon(app_icon())
    controller = Controller(app)
    controller.start()
    try:
        return app.exec()
    finally:
        controller.cleanup.stop()
