"""City geometry and navigation, independent of Pygame."""

import heapq
import math
from dataclasses import dataclass

WIDTH, HEIGHT = 3840, 2560
CELL = 40


@dataclass(frozen=True)
class Block:
    x: int
    y: int
    w: int
    h: int
    sign: str
    color: tuple

    def touches(self, x, y, radius=0):
        nx = max(self.x, min(x, self.x + self.w))
        ny = max(self.y, min(y, self.y + self.h))
        return (x - nx) ** 2 + (y - ny) ** 2 <= radius ** 2


CYAN = (53, 223, 236)
PINK = (244, 62, 153)
AMBER = (239, 177, 82)
BLOCKS = (
    Block(80, 80, 360, 280, 'KITSUNE / 24H', PINK),
    Block(600, 80, 400, 280, 'HELIX / LAB 07', CYAN),
    Block(1160, 80, 280, 280, 'VOID CLUB', PINK),
    Block(1600, 80, 240, 280, 'TRANSIT', AMBER),
    Block(80, 520, 360, 280, 'RAVEN MOTEL', CYAN),
    Block(600, 520, 400, 280, 'NIGHT MARKET', PINK),
    Block(1160, 520, 280, 280, 'DATA VAULT', CYAN),
    Block(1600, 520, 240, 280, 'SECURITY', AMBER),
    Block(80, 960, 360, 240, 'LOW CITY', PINK),
    Block(600, 960, 400, 240, 'SYNTH / MED', CYAN),
    Block(1160, 960, 280, 240, 'SECTOR 09', PINK),
    Block(1600, 960, 240, 240, 'METRO', CYAN),
)
# The original sector remains intact. New districts have distinct palettes.
GOLD = (220, 166, 75)
GREEN = (83, 208, 154)
VIOLET = (168, 112, 235)
BLOCKS += (
    Block(2010, 80, 340, 280, 'HELIX / HQ', CYAN),
    Block(2510, 80, 380, 280, 'GENESIS BANK', CYAN),
    Block(3050, 80, 340, 280, 'ORACLE', VIOLET),
    Block(3550, 80, 210, 280, 'SKYLINK', CYAN),
    Block(2010, 520, 340, 280, 'CLONE LAB', VIOLET),
    Block(2510, 520, 380, 280, 'NEXUS / R&D', CYAN),
    Block(3050, 520, 340, 280, 'HELIX ARCHIVE', CYAN),
    Block(3550, 520, 210, 280, 'SENTINEL', VIOLET),
    Block(2010, 960, 340, 240, 'CLOUD / 01', CYAN),
    Block(2510, 960, 380, 240, 'BLACK ICE', VIOLET),
    Block(3050, 960, 340, 240, 'CORE ACCESS', CYAN),
    Block(3550, 960, 210, 240, 'LIFT 04', CYAN),
    Block(80, 1400, 360, 280, 'DOCK / 01', GOLD),
    Block(600, 1400, 400, 280, 'CARGO 77', GOLD),
    Block(1160, 1400, 280, 280, 'POWER GRID', GREEN),
    Block(1600, 1400, 240, 280, 'FOUNDRY', GOLD),
    Block(80, 1840, 360, 260, 'FREIGHT', GOLD),
    Block(600, 1840, 400, 260, 'PUMP STATION', GREEN),
    Block(1160, 1840, 280, 260, 'OLD REACTOR', GOLD),
    Block(1600, 1840, 240, 260, 'WASTE / 09', GOLD),
    Block(80, 2260, 360, 220, 'DRY DOCK', GREEN),
    Block(600, 2260, 400, 220, 'WAREHOUSE', GOLD),
    Block(1160, 2260, 280, 220, 'RELAY SOUTH', GREEN),
    Block(1600, 2260, 240, 220, 'PORT GATE', GOLD),
    Block(2010, 1400, 340, 280, 'NO ID MOTEL', PINK),
    Block(2510, 1400, 380, 280, 'CHROME BAR', VIOLET),
    Block(3050, 1400, 340, 280, 'GHOST CLINIC', GREEN),
    Block(3550, 1400, 210, 280, 'EXCHANGE', PINK),
    Block(2010, 1840, 340, 260, 'SPARE PARTS', GREEN),
    Block(2510, 1840, 380, 260, 'MEMORY SHOP', PINK),
    Block(3050, 1840, 340, 260, 'ZERO TRACE', VIOLET),
    Block(3550, 1840, 210, 260, 'SMUGGLERS', PINK),
    Block(2010, 2260, 340, 220, 'RUST CLUB', PINK),
    Block(2510, 2260, 380, 220, 'FREE NET', GREEN),
    Block(3050, 2260, 340, 220, 'BORDER 12', VIOLET),
    Block(3550, 2260, 210, 220, 'LAST EXIT', GREEN),
)
DISTRICTS = (
    ('СЕКТОР 09', CYAN), ('КОРПОРАТИВНЫЙ КВАРТАЛ', VIOLET),
    ('ПРОМЫШЛЕННЫЕ ДОКИ', GOLD), ('ЧЁРНЫЙ РЫНОК', GREEN),
)


def district(pos):
    return DISTRICTS[int(pos[0] >= 1920) + 2 * int(pos[1] >= 1280)]


START = (235, 880)
CONTACT = (380, 880)
TERMINALS = ((520, 220), (2970, 660), (1080, 1980))
EXTRACTION = (3650, 2180)
SPAWNS = ((520, 440), (1080, 440), (1520, 440), (1080, 880),
          (1520, 180), (520, 1080), (1780, 880),
          (2430, 440), (2970, 440), (3470, 880), (2970, 1090),
          (520, 1760), (1080, 1760), (1520, 2180), (520, 2380),
          (2430, 1760), (2970, 1760), (3470, 2180), (2970, 2370))
MEDKITS = ((520, 880), (1080, 220), (1520, 1100),
           (2430, 880), (3470, 440), (520, 2180), (1080, 2380),
           (2430, 2180), (3470, 1760))


def distance(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


_BLOCK_BOUNDS = tuple(
    (block.x, block.y, block.x + block.w, block.y + block.h)
    for block in BLOCKS
)


# Spatial index: only inspect buildings near the query, even on a larger map.
_BUCKET = 240
_BUCKETS = {}
for bounds in _BLOCK_BOUNDS:
    left, top, right, bottom = bounds
    for bx in range(left // _BUCKET, right // _BUCKET + 1):
        for by in range(top // _BUCKET, bottom // _BUCKET + 1):
            _BUCKETS.setdefault((bx, by), []).append(bounds)
# Expanded buckets cover every collision query with radius <= 40.
_NEAR = {
    (bx, by): tuple({bounds for ix in range(bx - 1, bx + 2)
                    for iy in range(by - 1, by + 2)
                    for bounds in _BUCKETS.get((ix, iy), ())})
    for bx in range(WIDTH // _BUCKET + 1)
    for by in range(HEIGHT // _BUCKET + 1)
}


def free(x, y, radius=14):
    """Check collisions using optimized building bounds."""
    if not (radius < x < WIDTH - radius
            and radius < y < HEIGHT - radius):
        return False
    radius_sq = radius * radius
    bounds = (_NEAR.get((int(x // _BUCKET), int(y // _BUCKET)), ())
              if radius <= 40 else _BLOCK_BOUNDS)
    for left, top, right, bottom in bounds:
        if (x < left - radius or x > right + radius
                or y < top - radius or y > bottom + radius):
            continue
        dx = max(left - x, 0, x - right)
        dy = max(top - y, 0, y - bottom)
        if dx * dx + dy * dy <= radius_sq:
            return False
    return True


def move(pos, dx, dy, radius=14):
    """Substep movement to avoid tunnelling even during a dash."""
    x, y = pos
    steps = max(1, math.ceil(max(abs(dx), abs(dy)) / 8))
    for _ in range(steps):
        if free(x + dx / steps, y, radius):
            x += dx / steps
        if free(x, y + dy / steps, radius):
            y += dy / steps
    return x, y


def visible(a, b):
    length = distance(a, b)
    steps = max(1, math.ceil(length / 8))
    return all(free(a[0] + (b[0] - a[0]) * i / steps,
                    a[1] + (b[1] - a[1]) * i / steps, 1)
               for i in range(steps + 1))


NAV = {(x, y) for x in range(WIDTH // CELL)
       for y in range(HEIGHT // CELL)
       if free(x * CELL + CELL / 2, y * CELL + CELL / 2, 20)}


def route(start, target):
    """A* over a coarse grid; return world-space waypoints."""
    def cell(p):
        return int(p[0] // CELL), int(p[1] // CELL)

    def nearest(p):
        c = cell(p)
        if c in NAV:
            return c
        return min(NAV, key=lambda n: distance(n, c))

    first, last = nearest(start), nearest(target)
    queue = [(0, first)]
    came = {first: None}
    cost = {first: 0}
    while queue:
        _, current = heapq.heappop(queue)
        if current == last:
            break
        x, y = current
        for nxt in ((x+1, y), (x-1, y), (x, y+1), (x, y-1)):
            if nxt not in NAV or cost[current] + 1 >= cost.get(nxt, math.inf):
                continue
            cost[nxt] = cost[current] + 1
            came[nxt] = current
            h = abs(nxt[0]-last[0]) + abs(nxt[1]-last[1])
            heapq.heappush(queue, (cost[nxt] + h, nxt))
    if last not in came:
        return []
    path = []
    node = last
    while node is not None:
        path.append((node[0] * CELL + CELL/2, node[1] * CELL + CELL/2))
        node = came[node]
    return list(reversed(path))
