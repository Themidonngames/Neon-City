"""Visual upgrade and rendering optimizations for Neon City Alpha 0.2.2."""

import math
import random

import pygame as pg

from . import world as w
from .view import SIZE, WHITE, MUTED, View as BaseView, tint


class View(BaseView):
    def __init__(self):
        super().__init__()
        self.current_game = None
        self.previous_pos = {}
        self.walk_phase = {}
        self.destroyed = set()
        self.waves = []
        self.flash = 0.0
        self.shake = 0.0
        self.effect_dt = 0.0
        self.rain_layer = pg.Surface(SIZE, pg.SRCALPHA)
        self.shake_buffer = pg.Surface(SIZE).convert()
        self.shake_enabled = True
        self.title_veil = pg.Surface(SIZE, pg.SRCALPHA)
        self.title_veil.fill((5, 8, 18, 188))
        self.sprite_cache = {}
        # Prepare all animation poses before the first gameplay frame.
        for stride in range(-5, 6):
            for flash in (False, True):
                self.sprite_cache[(True, stride, flash)] = self.make_sprite(
                    True, stride, flash
                )
        self.sprite_cache[(False, 0, False)] = self.make_sprite(False, 0, False)
        # Warm up light textures before play; the scratch surface is temporary.
        scratch = pg.Surface((180, 180)).convert()
        lights = {(b.color, 85) for b in w.BLOCKS}
        lights.update({(w.CYAN, 36), (w.PINK, 36), (w.AMBER, 48),
                       (w.CYAN, 48), ((75, 174, 135), 48),
                       ((89, 235, 155), 25), (w.CYAN, 12), (w.AMBER, 12)})
        for color, radius in lights:
            self.glow(scratch, (90, 90), color, radius)
        self.rain.extend(
            [self.rng.randrange(SIZE[0]), self.rng.randrange(SIZE[1]),
             self.rng.uniform(320, 650)]
            for _ in range(75)
        )

    def glow(self, s, pos, color, radius):
        """Skip invisible light sources."""
        x, y = pos
        width, height = s.get_size()
        if (x + radius < 0 or x - radius > width
                or y + radius < 0 or y - radius > height):
            return
        super().glow(s, pos, color, radius)

    def build_city(self):
        city = super().build_city()
        rng = random.Random(2202)
        for _ in range(16800):
            x = rng.randrange(15, w.WIDTH - 15)
            y = rng.randrange(15, w.HEIGHT - 15)
            if w.free(x, y, 12):
                color = rng.choice(((27, 33, 45), (34, 39, 51),
                                    (13, 19, 30)))
                pg.draw.line(city, color, (x, y), (x + 5, y), 1)

        for x in (520, 1080, 1520, 2430, 2970, 3470):
            for y in (440, 880, 1760, 2180):
                for offset in range(-48, 49, 16):
                    pg.draw.rect(city, (61, 65, 78),
                                 (x + offset, y - 18, 8, 36))

        for block in w.BLOCKS:
            r = pg.Rect(block.x, block.y, block.w, block.h)
            for x in range(r.left + 22, r.right - 45, 54):
                roof = pg.Rect(x, r.top + 17, 39, 13)
                pg.draw.rect(city, (9, 13, 23), roof.move(3, 4))
                pg.draw.rect(city, (49, 59, 73), roof, 2)
                for dx in range(5, 36, 6):
                    pg.draw.line(city, (73, 83, 96),
                                 (x + dx, roof.y + 3),
                                 (x + dx, roof.bottom - 3))
            for x in range(r.left + 34, r.right - 30, 66):
                y = r.bottom - 79
                pg.draw.rect(city, (11, 16, 25), (x, y, 28, 19))
                pg.draw.rect(city, (53, 65, 79), (x, y, 28, 19), 2)
                pg.draw.circle(city, tint(block.color, 0.65),
                               (x + 22, y + 6), 2)
            for x in (r.left + 10, r.right - 11):
                pg.draw.line(city, (61, 71, 84),
                             (x, r.top + 12), (x, r.bottom - 12), 2)
            for x in range(r.left + 25, r.right - 20, 45):
                y = r.bottom + 12
                if w.free(x, y, 8):
                    pg.draw.rect(city, (46, 50, 63), (x, y, 9, 4))
                    pg.draw.line(city, tint(block.color, 0.4),
                                 (x, y + 5), (x + 9, y + 5))
        return city

    def actor(self, actor, friendly, time):
        x, y = self.screen_pos(actor.pos)
        color = w.CYAN if friendly else w.PINK
        key = id(actor)
        phase = self.walk_phase.get(key, 0.0)
        previous = self.previous_pos.get(key, actor.pos)
        travel = w.distance(previous, actor.pos)
        phase += travel * 0.11
        self.previous_pos[key] = actor.pos
        self.walk_phase[key] = phase
        stride = int(math.sin(phase) * 5) if travel > 0.1 else 0

        if (x < -80 or x > SIZE[0] + 80
                or y < -80 or y > SIZE[1] + 80):
            return

        s = self.canvas
        pg.draw.ellipse(s, (8, 11, 20), (x - 18, y + 5, 36, 15))
        self.glow(s, (x, y), color, 36)
        sprite = self.sprite_cache[
            (True, stride, self.flash > 0) if friendly else (False, 0, False)
        ]
        rotated = pg.transform.rotate(sprite, -math.degrees(actor.angle))
        s.blit(rotated, rotated.get_rect(center=(x, y)))
        if not friendly and actor.alert > 0:
            pg.draw.rect(s, (49, 26, 42), (x - 17, y - 29, 34, 4))
            pg.draw.rect(s, color,
                         (x - 17, y - 29, int(34 * actor.hp / (120 if actor.heavy else 60)), 4))
        if friendly and self.flash > 0:
            muzzle = (x + math.cos(actor.angle) * 25,
                      y + math.sin(actor.angle) * 25)
            self.glow(s, muzzle, w.AMBER, 48)

    @staticmethod
    def make_sprite(friendly, stride, flash):
        color = w.CYAN if friendly else w.PINK
        sprite = pg.Surface((68, 68), pg.SRCALPHA)

        if friendly:
            for side in (-1, 1):
                foot = pg.Rect(16 + stride * side, 30 + side * 8, 13, 6)
                pg.draw.rect(sprite, (79, 91, 112), foot, border_radius=2)
            body = [(13, 23), (36, 19), (43, 26), (43, 42),
                    (36, 49), (13, 45), (20, 34)]
            pg.draw.polygon(sprite, (19, 27, 43), body)
            pg.draw.polygon(sprite, (73, 90, 114), body, 2)
            for sy in (24, 44):
                pg.draw.circle(sprite, (87, 105, 127), (35, sy), 5)
                pg.draw.line(sprite, color, (30, sy), (37, sy), 2)
            pg.draw.circle(sprite, (117, 130, 148), (37, 34), 8)
            pg.draw.rect(sprite, (9, 17, 29), (38, 28, 6, 12))
            pg.draw.line(sprite, color, (43, 29), (43, 39), 2)
            pg.draw.rect(sprite, (52, 66, 82), (40, 31, 16, 6))
            pg.draw.line(sprite, color, (48, 32), (55, 32), 1)
            if flash:
                pg.draw.polygon(sprite, (255, 237, 177),
                                [(55, 34), (64, 29), (61, 34), (64, 39)])
                pg.draw.circle(sprite, WHITE, (58, 34), 3)
        else:
            for sy in (20, 48):
                pg.draw.circle(sprite, (37, 42, 59), (34, sy), 8)
                pg.draw.circle(sprite, (105, 111, 130), (34, sy), 8, 2)
                pg.draw.circle(sprite, color, (34, sy), 3, 1)
            body = [(19, 34), (28, 23), (43, 23), (50, 34),
                    (43, 45), (28, 45)]
            pg.draw.polygon(sprite, (54, 59, 79), body)
            pg.draw.polygon(sprite, (116, 121, 142), body, 1)
            pg.draw.rect(sprite, (13, 16, 28), (39, 29, 10, 10))
            pg.draw.circle(sprite, color, (45, 34), 4)
            pg.draw.circle(sprite, WHITE, (46, 33), 1)
            pg.draw.rect(sprite, (93, 93, 115), (48, 32, 9, 4))

        return sprite

    def draw(self, game, dt, mode, muted, mouse):
        if game is not self.current_game:
            self.current_game = game
            self.previous_pos.clear()
            self.walk_phase.clear()
            self.destroyed.clear()
            self.waves.clear()
            self.flash = 0.0
            self.shake = 0.0
        self.effect_dt = dt if mode == 'playing' else 0.0
        if mode == 'playing':
            self.flash = max(0.0, self.flash - dt)
            self.shake = max(0.0, self.shake - dt * 30)
            if 'shot' in game.events:
                self.flash = 0.07
                self.shake = max(self.shake, 2.0)
            if 'hurt' in game.events:
                self.shake = max(self.shake, 5.0)
            for enemy in game.enemies:
                if enemy.hp <= 0 and id(enemy) not in self.destroyed:
                    self.destroyed.add(id(enemy))
                    self.waves.append([enemy.pos, 0.0])
                    if w.distance(enemy.pos, game.player.pos) < 500:
                        self.shake = max(self.shake, 7.0)
        return super().draw(game, dt, mode, muted, mouse)

    def rain_draw(self, dt):
        for wave in self.waves:
            wave[1] += self.effect_dt
            age = wave[1]
            if age < 0.4:
                pos = self.screen_pos(wave[0])
                radius = int(10 + age * 130)
                color = tint(w.AMBER, max(0.15, 1 - age / 0.4))
                pg.draw.circle(self.canvas, color, pos, radius, 2)
        self.waves = [wave for wave in self.waves if wave[1] < 0.4]
        if self.shake_enabled and self.shake > 0 and self.effect_dt > 0:
            amplitude = int(self.shake)
            dx = self.rng.randint(-amplitude, amplitude)
            dy = self.rng.randint(-amplitude, amplitude)
            self.shake_buffer.blit(self.canvas, (0, 0))
            self.canvas.fill((9, 12, 24))
            self.canvas.blit(self.shake_buffer, (dx, dy))
        self.rain_layer.fill((0, 0, 0, 0))
        for i, drop in enumerate(self.rain):
            x, y, speed = drop
            x -= dt * speed * 0.27
            y += dt * speed
            if y > SIZE[1] + 20 or x < -20:
                x = self.rng.randrange(SIZE[0] + 120)
                y = -20
            drop[:] = x, y, speed
            alpha = 75 if i % 4 == 0 else 35
            pg.draw.line(self.rain_layer, (145, 190, 225, alpha),
                         (int(x), int(y)), (int(x - 5), int(y + 17)))
        self.canvas.blit(self.rain_layer, (0, 0))

    def panel(self, rect):
        super().panel(rect)
        pg.draw.line(self.canvas, w.CYAN, rect.topleft,
                     (rect.x + min(24, rect.w), rect.y), 2)
        pg.draw.line(self.canvas, (86, 102, 123), rect.bottomright,
                     (rect.right - min(12, rect.w), rect.bottom), 2)

    def bar(self, x, y, width, value, color):
        super().bar(x, y, width, value, color)
        for offset in range(16, width, 16):
            pg.draw.line(self.canvas, (13, 19, 31),
                         (x + offset, y), (x + offset, y + 6))

    def menu(self, game, mode):
        if mode != 'title':
            super().menu(game, mode)
            pg.draw.rect(self.canvas, (9, 13, 24), (310, 582, 500, 35))
            self.text(self.canvas, 'ALPHA 0.4 / FOUR DISTRICTS',
                      (560, 597), 14, MUTED, True)
            return
        s = self.canvas
        s.blit(self.title_veil, (0, 0))
        self.panel(pg.Rect(160, 122, 800, 475))
        self.text(s, 'HELIX NETWORK  //  CONNECTION LOST',
                  (560, 158), 14, w.PINK, True)
        self.text(s, 'NEON CITY', (563, 235), 70, w.PINK, True)
        self.text(s, 'NEON CITY', (560, 231), 70, w.CYAN, True)
        self.text(s, 'GHOST PROTOCOL', (560, 292), 22, WHITE, True)
        pg.draw.line(s, (65, 81, 102), (275, 327), (845, 327))
        self.text(s, '2187 / СЕКТОР 09 / НИЖНИЙ ГОРОД',
                  (560, 360), 16, MUTED, True)
        self.text(s, 'У каждого воспоминания есть цена.',
                  (560, 402), 18, WHITE, True)
        button = pg.Rect(362, 449, 396, 52)
        pg.draw.rect(s, (16, 48, 59), button, border_radius=4)
        pg.draw.rect(s, w.CYAN, button, 1, border_radius=4)
        self.text(s, 'ENTER  /  НАЧАТЬ ОПЕРАЦИЮ',
                  button.center, 18, w.CYAN, True)
        self.text(s, 'WASD / ЛКМ / SHIFT / E / R',
                  (560, 536), 14, MUTED, True)
        self.text(s, 'ALPHA 0.4  //  ЗА ПРЕДЕЛАМИ СЕКТОРА',
                  (560, 568), 14, w.CYAN, True)
