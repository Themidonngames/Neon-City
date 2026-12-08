"""Bounded frame-time diagnostics; no disk I/O during gameplay."""

from collections import deque
from math import ceil
from pathlib import Path


class FrameStats:
    def __init__(self):
        self.recent = deque(maxlen=180)
        self.slow = deque(maxlen=2000)
        self.count = 0
        self.slow_count = 0
        self.longest = 0.0

    def record(self, interval, update, render, present, wait, shake):
        """Record seconds for one completed gameplay frame."""
        ms = interval * 1000
        self.recent.append(ms)
        self.count += 1
        self.longest = max(self.longest, ms)
        if ms >= 25:
            self.slow_count += 1
            self.slow.append((self.count, ms, update * 1000,
                              render * 1000, present * 1000,
                              wait * 1000, int(shake)))

    def summary(self):
        if not self.recent:
            return 0.0, 0.0, 0.0
        ordered = sorted(self.recent)
        fps = len(ordered) * 1000 / max(sum(ordered), 0.001)
        p99 = ordered[ceil(len(ordered) * 0.99) - 1]
        return fps, p99, ordered[-1]

    def save(self, path):
        fps, p99, recent_max = self.summary()
        lines = [
            'Neon City Alpha 0.2.2 | Gameplay diagnostics',
            f'Frames: {self.count}; slow >=25 ms: {self.slow_count}',
            f'Longest frame: {self.longest:.2f} ms',
            f'Last up to 180 frames: FPS={fps:.1f}, '
            f'P99={p99:.2f} ms, max={recent_max:.2f} ms',
            'Slow frames (last 2000):',
            'frame,interval_ms,update_ms,render_ms,present_ms,wait_ms,shake_on',
        ]
        lines.extend(','.join(f'{v:.2f}' if isinstance(v, float) else str(v)
                              for v in row) for row in self.slow)
        Path(path).write_text('\n'.join(lines) + '\n', encoding='utf-8')
