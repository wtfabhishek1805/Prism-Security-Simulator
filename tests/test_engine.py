from random import Random
import io
import unittest
import weakref
from contextlib import redirect_stdout
from unittest.mock import patch

import main
from prism.engine import LoopManager, SimulationEngine, clock


class SimulationTests(unittest.TestCase):
    def test_progress_and_fictional_counts(self):
        rng = Random(2027)
        for number in range(1, 24):
            engine = SimulationEngine(rng, number)
            last = 0
            phases = set()
            for n in range(engine.duration*4 + 1):
                f = engine.frame(n/4)
                phases.add(f.phase)
                self.assertLessEqual(last, f.progress)
                self.assertLessEqual(f.progress, 1)
                self.assertGreaterEqual(f.flagged, f.isolated)
                self.assertLessEqual(len(f.log), 5)
                self.assertEqual(len(f.graph), 49)
                self.assertEqual(f.rate, f.graph[-1])
                self.assertTrue(f.done or f.path.startswith("SIM:\\"))
                self.assertTrue(f.done or f.progress < 1)
                self.assertTrue(f.done or f.rate > 0)
                last = f.progress
            self.assertTrue(f.done)
            self.assertEqual(f.progress, 1)
            self.assertGreater(f.flagged, 0)
            self.assertEqual(f.flagged, f.isolated)
            self.assertEqual(f.notice.kind, "done")
            self.assertEqual(phases, {0, 1, 2, 3})

    def test_1000_automatic_restarts_and_release(self):
        loop = LoopManager(Random(312))
        plans = set()
        for number in range(1, 1001):
            plan = weakref.ref(loop.scan)
            plans.add((loop.scan.zone, loop.scan.duration, loop.scan.period))
            frame = loop.sample(loop.start+loop.scan.duration+1)
            self.assertTrue(frame.done)
            self.assertEqual(frame.cycle, number)
            new = loop.sample(loop.start+loop.scan.length)
            self.assertEqual(new.cycle, number+1)
            self.assertEqual(new.progress, 0)
            self.assertEqual(new.flagged, 0)
            self.assertIsNone(plan())
        self.assertGreater(len(plans), 990)

    def test_long_suspend_skips_missed_cycles_without_catching_up(self):
        loop = LoopManager(Random(82))
        f = loop.sample(10**9)
        self.assertEqual(f.cycle, 2)
        self.assertEqual(f.progress, 0)
        self.assertGreater(loop.sample(10**9+1).checked, 0)

    def test_time_and_unsupported_platform(self):
        self.assertEqual(clock(3841), "01:04:01")
        for platform in ("darwin", "linux", "freebsd"):
            out = io.StringIO()
            with patch.object(main.sys, "platform", platform), redirect_stdout(out):
                self.assertEqual(main.main(), 1)
            self.assertIn("unsupported", out.getvalue())
