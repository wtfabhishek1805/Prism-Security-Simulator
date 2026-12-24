"""Explicit-archive build only. Pin Qt discovery to this app's extracted plugins."""
import os
import sys

os.environ["QT_PLUGIN_PATH"] = os.path.join(sys._MEIPASS, "PySide6", "plugins")
os.environ["QT_QPA_PLATFORM_PLUGIN_PATH"] = os.path.join(os.environ["QT_PLUGIN_PATH"], "platforms")
