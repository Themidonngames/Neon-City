"""Regression tests for frame diagnostics and route throttling."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from neon import world as w
from neon.model import Actor, Game
from neon.performance import FrameStats


class PerformanceTests(unittest.TestCase):
    def test_empty_route_respects_cooldown(self):
        game = Game()
        enemy = Actor(520, 440, 60, home=(520, 440))
        with patch.object(w, 'visible', return_value=False), \
                patch.object(w, 'route', return_value=[]) as route:
            for _ in range(30):
                game._enemy(enemy, 1 / 60)
            self.assertEqual(route.call_count, 1)
            for _ in range(20):
                game._enemy(enemy, 1 / 60)
            self.assertEqual(route.call_count, 2)

    def test_frame_summary_and_log(self):
        stats = FrameStats()
        for _ in range(179):
            stats.record(.016, .001, .003, .001, .010, False)
        stats.record(.080, .050, .010, .001, .010, True)
        fps, p99, peak = stats.summary()
        self.assertAlmostEqual(fps, 180 / (179 * .016 + .080))
        self.assertEqual(p99, 16)
        self.assertEqual(peak, 80)
        self.assertEqual(stats.slow_count, 1)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'log.txt'
            stats.save(path)
            self.assertIn('80.00', path.read_text())

    def test_bounded_history(self):
        stats = FrameStats()
        for _ in range(2500):
            stats.record(.030, 0, 0, 0, 0, False)
        self.assertEqual(len(stats.recent), 180)
        self.assertEqual(len(stats.slow), 2000)
        self.assertEqual(stats.slow_count, 2500)
