"""Combine the frozen Windows GUI and native portable launcher. Runs at build time only."""
import hashlib
from pathlib import Path
import subprocess
import sys

import pefile

ROOT = Path(__file__).resolve().parents[1]


def check_binary(path, subsystem):
    with pefile.PE(str(path), fast_load=True) as pe:
        if pe.FILE_HEADER.Machine != 0x8664 or pe.OPTIONAL_HEADER.Subsystem != subsystem:
            raise RuntimeError(f"Unexpected architecture or Windows subsystem at {path}")


def wrap():
    session = ROOT / "frozen" / "PrismSession.exe"
    check_binary(session, 3)
    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    target = dist / "Prism-1.1.exe"
    zig = [sys.executable, "-m", "ziglang"]
    subprocess.run(zig + ["rc", "/I", ".", "/fo", "frozen/portable.res", "launcher/portable.rc"],
                   cwd=ROOT, check=True)
    subprocess.run(zig + ["cc", "-target", "x86_64-windows-gnu", "-Os", "-s", "-municode",
                         "-Wl,--subsystem,windows", "launcher/portable.c", "frozen/portable.res",
                         "-luser32", "-lole32", "-o", "dist/Prism-1.1.exe"], cwd=ROOT, check=True)
    check_binary(target, 2)
    with pefile.PE(str(target), fast_load=True) as pe:
        pe.parse_data_directories(directories=[2])
        resources = {e.id: e for e in pe.DIRECTORY_ENTRY_RESOURCE.entries}
        if not {10, 14, 16, 24}.issubset(resources):
            raise RuntimeError("Missing payload, icon, version or manifest.")
        payload = resources[10].directory.entries[0].directory.entries[0].data.struct
        embedded = pe.get_data(payload.OffsetToData, payload.Size)
        if embedded != session.read_bytes():
            raise RuntimeError("Embedded session differs from the PyInstaller build.")
    digest = hashlib.sha256(target.read_bytes()).hexdigest()
    (dist / "Prism-1.1.sha256").write_text(digest + "  Prism-1.1.exe\n", encoding="ascii")
    print(f"Verified {target} ({target.stat().st_size:,} bytes)\nSHA-256 {digest}")


if __name__ == "__main__":
    wrap()
