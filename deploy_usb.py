"""Development-side deployment to the user-confirmed E: drive only."""
from __future__ import annotations

import ctypes
import hashlib
import os
from pathlib import Path
import re
import stat
import sys
from dataclasses import dataclass

FOLDER = "USB_PRANK_MACHINE"
EXE = "Prism-1.1.exe"
BASE = Path(sys.executable) if getattr(sys, "frozen", False) else Path(__file__)
DIST = BASE.resolve().parent / "dist"
CONFIRMED_DRIVE = "E:"
REMOVABLE = 2


@dataclass(frozen=True)
class Volume:
    root: Path
    identity: str
    label: str


def drive_letter(raw: str) -> str:
    match = re.fullmatch(r"([a-zA-Z])(?::\\?)?", raw.strip())
    if match is None:
        raise ValueError("Enter just one drive letter, for example E:")
    return match[1].upper() + ":"


def inspect(letter: str) -> Volume:
    if sys.platform != "win32":
        raise OSError("Deployment requires Windows.")
    from ctypes import wintypes as w
    root = drive_letter(letter) + "\\"
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    drive_type = kernel.GetDriveTypeW
    drive_type.argtypes = [w.LPCWSTR]
    drive_type.restype = w.UINT
    if drive_type(root) != REMOVABLE:
        raise ValueError(f"Windows does not report {root} as a removable drive. Stopped.")
    info = kernel.GetVolumeInformationW
    info.argtypes = [w.LPCWSTR, w.LPWSTR, w.DWORD, ctypes.POINTER(w.DWORD),
                     ctypes.POINTER(w.DWORD), ctypes.POINTER(w.DWORD), w.LPWSTR, w.DWORD]
    info.restype = w.BOOL
    name = ctypes.create_unicode_buffer(261)
    serial = w.DWORD()
    if not info(root, name, len(name), ctypes.byref(serial), None, None, None, 0):
        raise ctypes.WinError(ctypes.get_last_error())
    volume = kernel.GetVolumeNameForVolumeMountPointW
    volume.argtypes = [w.LPCWSTR, w.LPWSTR, w.DWORD]
    volume.restype = w.BOOL
    uid = ctypes.create_unicode_buffer(128)
    if not volume(root, uid, len(uid)):
        raise ctypes.WinError(ctypes.get_last_error())
    return Volume(Path(root), f"{uid.value}-{serial.value:08X}", name.value or "No label")


def digest(file: Path) -> str:
    with file.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def copy_verified(source: Path, expected: str, target: Volume, recheck) -> Path:
    """No overwrite, unlink, glob, format, drive scan or recursive operation."""
    if source.stat().st_size == 0 or digest(source) != expected:
        raise ValueError("Local build did not pass the SHA-256 check.")
    if recheck() != target:
        raise ValueError("Drive changed since confirmation. No copy started.")
    folder = target.root / FOLDER
    folder.mkdir(exist_ok=True)
    attr = folder.lstat()
    if (not stat.S_ISDIR(attr.st_mode) or folder.is_symlink()
            or getattr(attr, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
        raise ValueError("The destination must be an ordinary directory on the removable drive.")
    if recheck() != target:
        raise ValueError("Drive changed. No copy started.")
    path = folder / EXE
    # Exclusive creation also protects against a concurrent writer at this location.
    with source.open("rb") as src, path.open("xb") as dst:
        while chunk := src.read(1024 * 1024):
            dst.write(chunk)
        dst.flush()
        os.fsync(dst.fileno())
    if recheck() != target or path.stat().st_size != source.stat().st_size or digest(path) != expected:
        raise OSError("Could not verify the copy. A partial file may remain. Do not run it.")
    return path


def main() -> int:
    if sys.platform != "win32":
        print("USB deployment is supported on Windows 10 and 11 only.")
        return 1
    if sys.version_info < (3, 11):
        print("The deployment helper requires Python 3.11 or newer.")
        return 1
    try:
        source = DIST / EXE
        checksum = (DIST / "Prism-1.1.sha256").read_text("ascii").strip().split()
        if (len(checksum) != 2 or checksum[1] != EXE
                or not re.fullmatch("[0-9a-f]{64}", checksum[0]) or not source.is_file()):
            raise ValueError("Build missing or invalid. Check the dist folder.")
        letter = drive_letter(CONFIRMED_DRIVE)
        print(f"Checking the selected drive {letter}")
        target = inspect(letter)
        print(f"Windows reports a removable drive at {letter} ({target.label}).")
        destination = target.root / FOLDER / EXE
        if os.path.lexists(destination):
            raise FileExistsError(f"Destination already exists at {destination}")
        print(f"Copying only {source.stat().st_size:,} bytes to {destination}")
        path = copy_verified(source, checksum[0], target, lambda: inspect(letter))
        print(f"Verified {path}\nSHA-256 {checksum[0]}\nUse Windows Eject before unplugging.")
        return 0
    except FileExistsError:
        print("Destination already exists. No file was overwritten or removed.")
    except (OSError, ValueError, EOFError, KeyboardInterrupt) as exc:
        print(f"Deployment stopped. {exc}\nNo automatic deletion. Check for an incomplete copy.")
    return 1


if __name__ == "__main__":
    code = main()
    if getattr(sys, "frozen", False) and sys.stdin is not None and sys.stdin.isatty():
        try:
            input("Press Enter to close this window.")
        except (EOFError, KeyboardInterrupt):
            pass
    raise SystemExit(code)
