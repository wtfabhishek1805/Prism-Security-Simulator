"""Build using PyInstaller's archive API and an explicit set of Win64 wheels.

Alternative to a native Windows Analysis build. Supply a CPython 3.12 x64
embeddable distribution and a site-packages directory made from the pinned
Windows wheels. Use a matching Python 3.12 host, PyInstaller 6.15 and LIEF 0.17.3.
No system DLLs are copied from the build machine.
"""
import argparse
import importlib.util
from pathlib import Path
import py_compile
import struct
import sys
import zipfile

import lief
from PyInstaller.archive.writers import CArchiveWriter, ZlibArchiveWriter
from PyInstaller.archive.readers import CArchiveReader
from PyInstaller.utils.win32.winmanifest import create_application_manifest

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "frozen"


def resource_directory(number):
    d = lief.PE.ResourceDirectory()
    d.id = number
    return d


def windows_gui(boot, exe):
    """Set the requested application icon and Windows version manifest."""
    binary = lief.PE.parse(str(boot))
    top = resource_directory(0)

    def group(kind, items):
        level = resource_directory(kind)
        for i, blob in enumerate(items, 1):
            node = resource_directory(i)
            data = lief.PE.ResourceData(list(blob), 0)
            data.id = 0 if kind == 24 else 1033
            node.add_child(data)
            level.add_child(node)
        top.add_child(level)

    ico = (ROOT / "assets/Prism.ico").read_bytes()
    count = struct.unpack_from("<H", ico, 4)[0]
    icons, directory = [], bytearray(ico[:6])
    for i in range(count):
        pos = 6 + i*16
        length, start = struct.unpack_from("<II", ico, pos + 8)
        icons.append(ico[start:start+length])
        directory.extend(ico[pos:pos+12] + struct.pack("<H", i+1))
    group(3, icons)
    group(14, [directory])
    # Let PyInstaller supply its normal v6 Common Controls declaration.
    group(24, [create_application_manifest()])
    binary.set_resources(top)
    config = lief.PE.Builder.config_t()
    config.resources = True
    builder = lief.PE.Builder(binary, config)
    builder.build()
    builder.write(str(exe))


def freeze(python, packages):
    if sys.version_info[:2] != (3, 12):
        raise RuntimeError("Use Python 3.12 to match python312.dll")
    BUILD.mkdir(exist_ok=True)
    with zipfile.ZipFile(python / "python312.zip") as lib:
        if lib.read("os.pyc")[:4] != importlib.util.MAGIC_NUMBER:
            raise RuntimeError("Mismatched bytecode")
    entries = []
    def add(path, target, kind="b", compress=True):
        entries.append((target.replace("/", "\\"), str(path), compress, kind))

    loader = packages / "PyInstaller" / "loader"
    for name in ("pyimod01_archive", "pyimod02_importers", "pyimod03_ctypes", "pyimod04_pywin32"):
        pyc = BUILD / (name + ".pyc")
        py_compile.compile(str(loader / (name+".py")), str(pyc), dfile=name+".py", doraise=True)
        add(pyc, name, "m")
    add(loader / "pyiboot01_bootstrap.py", "pyiboot01_bootstrap", "s")
    add(ROOT / "tools" / "qt_paths.py", "qt_paths", "s")
    add(ROOT / "main.py", "main", "s")
    add(python / "python312.zip", "base_library.zip", "x", False)
    add(python / "LICENSE.txt", "Python-LICENSE.txt", "x")
    for name in ("python3.dll", "python312.dll", "vcruntime140.dll", "vcruntime140_1.dll",
                 "_bz2.pyd", "_lzma.pyd", "_ctypes.pyd", "libffi-8.dll", "unicodedata.pyd",
                 "_decimal.pyd", "pyexpat.pyd", "_queue.pyd", "_elementtree.pyd",
                 "select.pyd", "_socket.pyd"):
        add(python / name, name)
    for name in ("msvcp140.dll", "msvcp140_1.dll", "msvcp140_2.dll",
                 "msvcp140_codecvt_ids.dll", "concrt140.dll"):
        add(packages / "PySide6" / name, name)
    for pkg, files in {
        "shiboken6": ("Shiboken.pyd", "shiboken6.abi3.dll"),
        "PySide6": ("QtCore.pyd", "QtGui.pyd", "QtWidgets.pyd", "pyside6.abi3.dll",
                    "Qt6Core.dll", "Qt6Gui.dll", "Qt6Widgets.dll", "plugins/platforms/qwindows.dll")
    }.items():
        for name in files:
            add(packages / pkg / name, pkg+"/"+name)
        for path in sorted((packages / pkg).glob("*.py")):
            if path.stem in ("__init__", "_config", "_git_shiboken_module_version", "_git_pyside_version"):
                add(path, pkg+"/"+path.name, "x")
    for path in sorted((ROOT / "assets").iterdir()):
        if path.is_file():
            add(path, "assets/"+path.name, "x")
    code = {}
    modules = []
    for path in sorted((ROOT / "prism").glob("*.py")):
        key = "prism" if path.stem == "__init__" else "prism."+path.stem
        code[key] = compile(path.read_bytes(), "prism/"+path.name, "exec")
        modules.append((key, str(path), "PYMODULE"))
    archive = BUILD / "PYZ-00.pyz"
    ZlibArchiveWriter(str(archive), modules, code)
    add(archive, archive.name, "z", False)
    pkg = BUILD / "PrismSession.pkg"
    CArchiveWriter(str(pkg), entries, "python312.dll")
    exe = BUILD / "PrismSession.exe"
    # Share the launcher's console. The GUI bootloader would import LoadIconMetric
    # at load time, before Python can handle a compatibility failure.
    windows_gui(packages / "PyInstaller/bootloader/Windows-64bit-intel/run.exe", exe)
    with exe.open("ab") as f:
        f.write(pkg.read_bytes())
    reader = CArchiveReader(str(exe))
    if set(reader.toc) != {e[0] for e in entries}:
        raise RuntimeError("PyInstaller table mismatch")
    for name, path, _, kind in entries:
        if kind in ("b","x","z") and reader.extract(name) != Path(path).read_bytes():
            raise RuntimeError(f"Embedded file failed verification: {name}")
    print("Verified", exe, "with", len(entries), "entries")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("embed", type=Path)
    parser.add_argument("packages", type=Path)
    args = parser.parse_args()
    freeze(args.embed.resolve(), args.packages.resolve())
