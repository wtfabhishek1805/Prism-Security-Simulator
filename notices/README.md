# Third-party components

Prism includes an unmodified 64-bit CPython 3.12 runtime, the PyInstaller 6.15 bootloader and Python support modules, and the dynamically linked PySide6, Shiboken6 and Qt 6.8.3 libraries. The Windows runtime libraries originate in the CPython and Qt for Python distributions.

- [CPython 3.12.10](https://www.python.org/downloads/release/python-31210/) and its notices are in Python-LICENSE.txt.
- [PyInstaller 6.15.0](https://github.com/pyinstaller/pyinstaller/tree/v6.15.0) includes a bootloader exception in PyInstaller-COPYING.txt.
- [Qt 6.8.3 source](https://download.qt.io/archive/qt/6.8/6.8.3/single/) and [Qt for Python 6.8.3 source](https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.8.3-src/) are available from The Qt Company. The LGPLv3 and GPLv3 texts accompany this project. Qt, PySide and Shiboken remain replaceable. To use modified builds, substitute compatible wheels or shared libraries and follow the included build instructions. No restriction is placed on debugging modifications to those libraries.
- Inter and DM Mono are bundled with their SIL Open Font License texts in the assets folder.
- Zig is a build tool only. The portable launcher uses the Windows APIs and the Windows C runtime.

These links are for developers. The application has no download or update step.
