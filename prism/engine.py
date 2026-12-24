"""Time-based fiction. No paths in this module ever go to a filesystem API."""
from __future__ import annotations

import math
from dataclasses import dataclass
from itertools import accumulate
from random import Random

# Step names, virtual paths, invented stems, extensions and activity descriptions.
STEPS = (
    ("Indexing modules", "Runtime", ("kernel_map", "atlas", "io_bridge", "dispatch"),
     ("dll", "sys", "bin"), "Indexed"),
    ("Checking signatures", "Signatures", ("cert_store", "signal", "identity", "token_map"),
     ("cat", "dat", "bin"), "Verified"),
    ("Scanning archives", "Archives", ("bundle", "delta_cache", "snapshot", "backup"),
     ("pak", "zip", "cab"), "Inspected"),
    ("Verifying integrity", "Integrity", ("manifest", "checksum", "ledger", "block_index"),
     ("db", "dat", "json"), "Validated"),
)
ZONES = ("Helix", "Solstice", "Vector", "Northstar", "Strata", "Meridian", "Orbit")
SIGNALS = ("Specter", "Echo", "Cinder", "Mirage", "Phantom", "Vortex", "Cipher", "Drift")
HOLD = 3.0
SAMPLES_PER_SECOND = 2
HISTORY_SECONDS = 24


def clock(seconds: float) -> str:
    minutes, second = divmod(int(seconds), 60)
    return f"{minutes // 60:02d}:{minutes % 60:02d}:{second:02d}"


@dataclass(frozen=True, slots=True)
class Event:
    at: float
    kind: str
    text: str


@dataclass(frozen=True, slots=True)
class Frame:
    cycle: int
    t: float
    duration: int
    phase: int
    heading: str
    path: str
    progress: float
    markers: tuple[float, ...]
    checked: int
    flagged: int
    isolated: int
    rate: float
    graph: tuple[float, ...]
    log: tuple[Event, ...]
    notice: Event
    done: bool
    tilt: float
    period: float
    zone: str


class SimulationEngine:
    """Plan one synthetic scan. A frame is a pure function of elapsed time."""

    def __init__(self, rng: Random, number: int):
        self.number = number
        self.zone = rng.choice(ZONES)
        self.tilt = rng.choice((-1, 1)) * rng.uniform(0.11, 0.31)
        self.period = rng.uniform(3.6, 5.7)
        self.duration = rng.randint(36, 52)
        self.length = self.duration + HOLD
        self.order = (0, *rng.sample([1, 2], 2), 3)
        self.boundaries = (0.0, rng.uniform(.17, .22), rng.uniform(.44, .53),
                           rng.uniform(.75, .81), 1.0)
        # Integrate the same rates used in the graph for a coherent count.
        base = rng.randint(2300, 4100)
        rates = []
        for i in range(self.duration * SAMPLES_PER_SECOND + 1):
            pulse = 1 + .18 * math.sin(i * .31) + .12 * math.cos(i * .67)
            rates.append(int(base * pulse * rng.uniform(.69, 1.24)))
        rates[-1] = 0
        self.rates = tuple(rates)
        self.totals = tuple(accumulate(
            ((a + b) / (2 * SAMPLES_PER_SECOND) for a, b in zip(rates, rates[1:])),
            initial=0.0))
        self.markers = tuple(self.count(bound * self.duration) / self.totals[-1]
                             for bound in self.boundaries[1:-1])
        self.files = []
        for i in range(self.duration * 4):
            step = STEPS[self.phase(i / 4)]
            self.files.append(f"{rng.choice(step[2])}_{rng.randrange(4096):03X}.{rng.choice(step[3])}")
        events = [Event(0, "info", f"{self.zone} virtual volume mounted")]
        for b in self.boundaries[:-1]:
            t = b * self.duration
            events.append(Event(t, "phase", STEPS[self.phase(t + .001)][0]))
        for i in range(1, int(self.duration / 1.45)):
            t = i * 1.45
            events.append(Event(t, "ok", f"{STEPS[self.phase(t)][4]} {self.filename(t)}"))
        threats = rng.randint(3, 6)
        for i, name in enumerate(rng.sample(SIGNALS, threats)):
            t = self.duration * (.075 + .83 * (i + rng.uniform(.03, .55)) / threats)
            label = f"{name}.{rng.randint(10, 99)}"
            events.append(Event(t, "flag", f"{label} detected in {self.filename(t)}"))
            events.append(Event(min(t + rng.uniform(3.2, 6.5), self.duration - .8),
                                "safe", f"{label} isolated in the sandbox"))
        events.append(Event(self.duration, "done", "Scan complete. All simulated threats isolated."))
        self.events = tuple(sorted(events, key=lambda e: e.at))

    def phase(self, t: float) -> int:
        index = sum(t >= b * self.duration for b in self.boundaries[1:-1])
        return self.order[index]

    def filename(self, t: float) -> str:
        return self.files[min(len(self.files) - 1, int(t * 4))]

    def count(self, t: float) -> float:
        if t >= self.duration:
            return self.totals[-1]
        pos = max(t, 0.) * SAMPLES_PER_SECOND
        i = int(pos)
        f = pos - i
        a, b = self.rates[i:i + 2]
        return self.totals[i] + (a * f + (b - a) * f * f / 2) / SAMPLES_PER_SECOND

    def speed(self, t: float) -> float:
        if not 0 <= t < self.duration:
            return 0.0
        pos = t * SAMPLES_PER_SECOND
        i = int(pos)
        return self.rates[i] + (self.rates[i + 1] - self.rates[i]) * (pos - i)

    def frame(self, t: float) -> Frame:
        t = max(0., min(self.length, t))
        done = t >= self.duration
        step_id = self.phase(t)
        step = STEPS[step_id]
        seen = [e for e in self.events if e.at <= t]
        flagged = sum(e.kind == "flag" for e in seen)
        isolated = sum(e.kind == "safe" for e in seen)
        latest = next(e for e in reversed(seen) if e.kind in ("flag", "safe", "done", "info"))
        if not done and t - latest.at > 5:
            latest = next(e for e in reversed(seen) if e.kind == "phase")
        path = f"SIM:\\{self.zone}\\{step[1]}\\{self.filename(t)}"
        samples = HISTORY_SECONDS * SAMPLES_PER_SECOND
        graph = tuple(self.speed(t - i / SAMPLES_PER_SECOND) for i in range(samples, -1, -1))
        return Frame(
            self.number, t, self.duration, self.order.index(step_id),
            "Scan complete" if done else step[0],
            "Next simulation starts automatically" if done else path,
            self.count(t) / self.totals[-1], self.markers, int(self.count(t)), flagged,
            isolated, self.speed(t), graph, tuple(reversed(seen[-5:])), latest, done,
            self.tilt, self.period, self.zone)


class LoopManager:
    """Keep just the active plan. Never iterate through missed cycles after sleep."""

    def __init__(self, rng: Random | None = None):
        self.rng = rng if rng is not None else Random()
        self.scan = SimulationEngine(self.rng, 1)
        self.start = 0.0

    def sample(self, elapsed: float) -> Frame:
        age = elapsed - self.start
        if age >= self.scan.length:
            # Preserve sub-frame drift. A long suspend resumes with a fresh scan.
            excess = age - self.scan.length
            self.start = elapsed - (excess if excess < 1 else 0.0)
            self.scan = SimulationEngine(self.rng, self.scan.number + 1)
        return self.scan.frame(elapsed - self.start)
