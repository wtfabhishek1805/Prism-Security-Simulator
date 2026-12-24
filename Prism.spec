# -*- mode: python ; coding: utf-8 -*-
# Windows PyInstaller one-file session with a shared console for the portable launcher.
from pathlib import Path

root = Path(SPECPATH)
a = Analysis(
    [str(root / "main.py")],
    pathex=[str(root)],
    binaries=[],
    datas=[(str(root / "assets"), "assets")],
    hiddenimports=[],
    hookspath=[],
    excludes=["tkinter", "unittest", "pydoc", "PySide6.QtNetwork", "PySide6.QtQml"],
    noarchive=False,
)
# Raster widgets only. No QML engine, network plugins, image codecs, or hardware GL.
a.binaries = [
    entry for entry in a.binaries
    if ("plugins/" not in entry[0].replace("\\", "/").lower()
        or entry[0].replace("\\", "/").lower().endswith("platforms/qwindows.dll"))
    and not entry[0].lower().endswith(("opengl32sw.dll", "d3dcompiler_47.dll"))
]
a.datas = [entry for entry in a.datas if not entry[0].lower().endswith(".qm")]
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, a.binaries, a.datas, [], name="PrismSession",
    debug=False, bootloader_ignore_signals=False, strip=False, upx=False,
    console=True, icon=str(root / "assets" / "Prism.ico"),
    disable_windowed_traceback=False, uac_admin=False,
)
