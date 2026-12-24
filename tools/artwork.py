"""Generate app artwork from the same Qt paths that define the live design."""
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PySide6.QtCore import QByteArray, QBuffer, QIODevice
from PySide6.QtWidgets import QApplication
from prism.ui import ASSETS, icon_bitmap
from prism.orb import field, surface


def export():
    blobs = []
    sizes = (16, 24, 32, 48, 64, 128, 256)
    with (ASSETS / "Prism.ico").open("wb") as out:
        out.write(struct.pack("<HHH", 0, 1, len(sizes)))
        offset = 6 + len(sizes)*16
        for size in sizes:
            data = QByteArray()
            buf = QBuffer(data)
            buf.open(QIODevice.OpenModeFlag.WriteOnly)
            assert icon_bitmap(size).save(buf, "PNG")
            buf.close()
            blobs.append(bytes(data))
            out.write(struct.pack("<BBBBHHII", size % 256, size % 256, 0, 0, 1, 32, len(data), offset))
            offset += len(data)
        out.write(b"".join(blobs))
    assert field(1210).save(str(ASSETS / "field.png"))
    for side in (1,-1):
        assert surface(side).save(str(ASSETS / f"surface{side}.png"))


if __name__ == "__main__":
    app = QApplication(["artwork", "-platform", "offscreen"])
    export()
