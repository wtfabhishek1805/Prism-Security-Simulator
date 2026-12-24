"""Build the optional one-click, development-PC-only copy helper for E:."""
import argparse
from pathlib import Path
import py_compile
import sys

from PyInstaller.archive.writers import CArchiveWriter, ZlibArchiveWriter
from PyInstaller.archive.readers import CArchiveReader
from freeze_explicit import ROOT, BUILD, windows_gui


def make_helper(python, site):
    if sys.version_info[:2] != (3, 12):
        raise RuntimeError("Use CPython 3.12")
    loader = site / "PyInstaller/loader"
    build = BUILD / "deploy"
    build.mkdir(exist_ok=True, parents=True)
    entries = []
    for name in ("pyimod01_archive", "pyimod02_importers", "pyimod03_ctypes", "pyimod04_pywin32"):
        pyc = build / (name + ".pyc")
        py_compile.compile(str(loader / (name+".py")), str(pyc), dfile=name+".py", doraise=True)
        entries.append((name, str(pyc), True, "m"))
    entries.extend([
        ("pyiboot01_bootstrap", str(loader / "pyiboot01_bootstrap.py"), True, "s"),
        ("deploy_usb", str(ROOT / "deploy_usb.py"), True, "s"),
        ("base_library.zip", str(python / "python312.zip"), False, "x"),
        ("Python-LICENSE.txt", str(python / "LICENSE.txt"), True, "x")
    ])
    for name in ("python3.dll", "python312.dll", "vcruntime140.dll", "vcruntime140_1.dll",
                 "_ctypes.pyd", "libffi-8.dll", "_hashlib.pyd", "libcrypto-3.dll",
                 "_bz2.pyd", "_lzma.pyd", "unicodedata.pyd", "_decimal.pyd"):
        entries.append((name, str(python / name), True, "b"))
    pyz = build / "PYZ-00.pyz"
    ZlibArchiveWriter(str(pyz), [], {})
    entries.append((pyz.name, str(pyz), False, "z"))
    pkg = build / "Deploy_to_E.pkg"
    CArchiveWriter(str(pkg), entries, "python312.dll")
    target = ROOT / "Deploy_to_E.exe"
    windows_gui(site / "PyInstaller/bootloader/Windows-64bit-intel/run.exe", target)
    with target.open("ab") as f:
        f.write(pkg.read_bytes())
    reader = CArchiveReader(str(target))
    assert "deploy_usb" in reader.toc and "main" not in reader.toc
    for name, path, _, typ in entries:
        if typ in ("b", "x", "z") and reader.extract(name) != Path(path).read_bytes():
            raise RuntimeError(f"Bad entry {name}")
    print("Verified copy helper", target)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("embed", type=Path)
    ap.add_argument("packages", type=Path)
    args = ap.parse_args()
    make_helper(args.embed.resolve(), args.packages.resolve())
