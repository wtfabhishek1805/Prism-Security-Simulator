"""Render real Qt dashboard frames to a specified folder without starting a session."""
import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PySide6.QtGui import QImage, QPainter
from PySide6.QtWidgets import QApplication
from prism.dashboard import render
from prism.engine import SimulationEngine
from prism.ui import load_fonts

if __name__ == "__main__":
    app = QApplication(["preview", "-platform", "offscreen"])
    load_fonts()
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    engine = SimulationEngine(Random(97), 3)
    moment = next(e.at for e in engine.events if e.kind == "flag" and e.at > engine.duration*.47)+.86
    for w, h, t in ((1440, 900, moment), (1366, 768, 2.4), (1024, 768, 12.0),
                    (960, 540, engine.duration+1), (800, 1050, moment), (540, 960, 21.9),
                    (1920, 1080, moment)):
        image = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
        with QPainter(image) as painter:
            render(painter, w, h, 1, engine.frame(t), 105+t)
        if not image.save(str(out / f"{w}x{h}.png")):
            raise RuntimeError("Image export failed")
