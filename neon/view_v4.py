"""Expanded city art and a full-screen tactical map."""

import math
import random

import pygame as pg

from . import world as w
from .story import NPCS, STASHES, VIK, MERCHANTS
from .view import WHITE, MUTED, tint
from .view_v3 import View as StoryView, SIZE, GREEN

MAP_RECT = pg.Rect(155, 78, 810, 540)


class View(StoryView):
    def __init__(self):
        super().__init__()
        self.overview = self.make_overview()
        scratch = pg.Surface((120, 120)).convert()
        self.glow(scratch, (60, 60), w.GOLD, 48)
        self.glow(scratch, (60, 60), w.GREEN, 22)
        self.glow(scratch, (60, 60), w.GOLD, 38)
        self.heavy_sprite = pg.Surface((80, 80), pg.SRCALPHA)
        pg.draw.polygon(self.heavy_sprite, (57, 48, 47),
                        [(14, 40), (25, 19), (52, 19), (64, 40),
                         (52, 61), (25, 61)])
        pg.draw.polygon(self.heavy_sprite, w.GOLD,
                        [(14, 40), (25, 19), (52, 19), (64, 40),
                         (52, 61), (25, 61)], 2)
        for y in (22, 58):
            pg.draw.rect(self.heavy_sprite, (89, 84, 83), (26, y-5, 25, 10))
            pg.draw.rect(self.heavy_sprite, w.GOLD, (26, y-5, 25, 10), 1)
        pg.draw.circle(self.heavy_sprite, w.GOLD, (48, 40), 7)
        pg.draw.rect(self.heavy_sprite, (131, 118, 101), (54, 37, 17, 6))

    def actor(self, actor, friendly, time):
        if friendly or not actor.heavy:
            return super().actor(actor, friendly, time)
        x, y = self.screen_pos(actor.pos)
        if not (-80 <= x <= SIZE[0] + 80 and -80 <= y <= SIZE[1] + 80):
            return
        self.glow(self.canvas, (x, y), w.GOLD, 38)
        rotated = pg.transform.rotate(self.heavy_sprite, -math.degrees(actor.angle))
        self.canvas.blit(rotated, rotated.get_rect(center=(x, y)))
        self.text(self.canvas, 'СТРАЖ', (x, y - 40), 12, w.GOLD, True)
        pg.draw.rect(self.canvas, (59, 39, 29), (x - 22, y - 29, 44, 4))
        pg.draw.rect(self.canvas, w.GOLD,
                     (x - 22, y - 29, int(44 * actor.hp / 120), 4))

    def build_city(self):
        city = super().build_city()
        rng = random.Random(404)
        # Distinct pavement details and signs are baked into the static map.
        for i, (name, color) in enumerate(w.DISTRICTS):
            ox, oy = (i % 2) * 1920, (i // 2) * 1280
            for _ in range(260):
                x = rng.randrange(ox + 25, ox + 1895)
                y = rng.randrange(oy + 25, oy + 1255)
                if not w.free(x, y, 24):
                    continue
                dark = tint(color, .22)
                if i == 2:
                    pg.draw.line(city, dark, (x, y), (x + 14, y + 9), 3)
                elif i == 3:
                    pg.draw.rect(city, dark, (x, y, 13, 5), 1)
                else:
                    pg.draw.line(city, dark, (x, y), (x + 10, y), 2)
            # Wayfinding lettering on the wide central avenues.
            for x, y in ((ox + 960, oy + 440), (ox + 960, oy + 880)):
                if i >= 2:
                    y += 0 if y == oy + 440 else 20
                self.text(city, name, (x, y), 22, tint(color, .50), True)
        # District boundaries, decorative only, never physical walls.
        for y in range(25, w.HEIGHT, 46):
            pg.draw.line(city, (51, 74, 84), (1920, y), (1920, y + 23), 2)
        for x in range(25, w.WIDTH, 46):
            pg.draw.line(city, (51, 74, 84), (x, 1300), (x + 23, 1300), 2)
        return city

    def make_overview(self):
        surface = pg.Surface(MAP_RECT.size).convert()
        scale = MAP_RECT.w / w.WIDTH
        for i, (name, color) in enumerate(w.DISTRICTS):
            x, y = (i % 2) * 405, (i // 2) * 270
            rect = pg.Rect(x, y, 405, 270)
            pg.draw.rect(surface, tint(color, .10), rect)
            pg.draw.rect(surface, tint(color, .40), rect, 1)
            self.text(surface, name, (x + 202, y + 13), 14, color, True)
        for block in w.BLOCKS:
            rect = pg.Rect(int(block.x * scale), int(block.y * scale),
                           int(block.w * scale), int(block.h * scale))
            pg.draw.rect(surface, (39, 49, 65), rect)
            pg.draw.rect(surface, tint(block.color, .55), rect, 1)
        return surface

    def rain_draw(self, dt):
        game = self.story_game
        if game is not None:
            for pos in game.relay_targets():
                if pos != VIK.pos:
                    self.marker(pos, 'РЕТРАНСЛЯТОР', w.GOLD, game.time)
            for i, pos in enumerate(STASHES):
                if i in game.stashes:
                    continue
                x, y = self.screen_pos(pos)
                if not (-30 <= x <= SIZE[0] + 30 and
                        -30 <= y <= SIZE[1] + 30):
                    continue
                self.glow(self.canvas, (x, y), w.GREEN, 22)
                rect = pg.Rect(x - 12, y - 9, 24, 18)
                pg.draw.rect(self.canvas, (32, 54, 46), rect, border_radius=2)
                pg.draw.rect(self.canvas, w.GREEN, rect, 1, border_radius=2)
                pg.draw.line(self.canvas, w.GREEN, (x - 3, y), (x + 3, y), 2)
                self.text(self.canvas, 'ТАЙНИК', (x, y - 23), 12, w.GREEN, True)
        super().rain_draw(dt)

    def hud(self, game, muted):
        super().hud(game, muted)
        self.panel(pg.Rect(18, 147, 290, 76))
        self.text(self.canvas, '03 / МЁРТВЫЙ ЭФИР', (30, 155), 14, w.GOLD)
        task = {'available': 'Найди Вика в доках',
                'search': f'Ретрансляторы: {len(game.relays)} / 2',
                'return': 'Вернись к Вику',
                'complete': 'Задание выполнено'}[game.relay_stage]
        self.text(self.canvas, task, (30, 177), 14, WHITE)
        self.text(self.canvas, f'Районы: {len(game.visited)}/4  |  Тайники: '
                  f'{len(game.stashes)}/{len(STASHES)}', (30, 199), 12, MUTED)
        self.panel(pg.Rect(18, 230, 290, 58))
        self.text(self.canvas, f'H: медпакеты {game.medpacks} | Броня: '
                  f'{"да" if game.armor else "нет"}', (30, 240), 14, WHITE)
        self.text(self.canvas, f'Энергия: {game.energy_regen}/с | Урон: '
                  f'{game.weapon_damage}', (30, 262), 12, MUTED)
        for pos in game.relay_targets():
            pg.draw.circle(self.canvas, w.GOLD,
                           (905 + int(pos[0] / 20), 41 + int(pos[1] / 20)), 4, 1)
        if game.relay_stage == 'available':
            pg.draw.circle(self.canvas, w.GOLD,
                           (905 + int(VIK.pos[0] / 20), 41 + int(VIK.pos[1] / 20)), 4, 1)
        self.text(self.canvas, 'TAB: карта города', (945, 223), 12, w.CYAN)

    def draw(self, game, dt, mode, muted, mouse):
        if mode == 'map':
            return self.draw_overview(game)
        return super().draw(game, dt, mode, muted, mouse)

    def draw_overview(self, game):
        s = self.canvas
        s.fill((8, 13, 24))
        self.text(s, 'NEON CITY  /  КАРТА ГОРОДА', (560, 29), 30, w.CYAN, True)
        s.blit(self.overview, MAP_RECT.topleft)
        scale = MAP_RECT.w / w.WIDTH

        def screen(pos):
            return (MAP_RECT.x + int(pos[0] * scale),
                    MAP_RECT.y + int(pos[1] * scale))

        for enemy in game.enemies:
            if enemy.hp > 0 and enemy.alert > 0:
                pg.draw.circle(s, w.PINK, screen(enemy.pos), 3)
        for npc in NPCS:
            x, y = screen(npc.pos)
            pg.draw.circle(s, npc.color, (x, y), 4)
            label = 'CR / ' + npc.name if npc in MERCHANTS else npc.name
            self.text(s, label, (x, y - 15), 12, npc.color, True)
        for label, pos in game.targets():
            x, y = screen(pos)
            pg.draw.rect(s, w.CYAN, (x - 5, y - 5, 10, 10), 2)
            self.text(s, label, (x, y + 13), 12, w.CYAN, True)
        target = game.side_target()
        if target is not None:
            pg.draw.circle(s, GREEN, screen(target), 7, 2)
        for pos in game.relay_targets():
            pg.draw.circle(s, w.GOLD, screen(pos), 7, 2)
        for pos in game.medkits:
            pg.draw.circle(s, GREEN, screen(pos), 2)
        pg.draw.circle(s, WHITE, screen(game.player.pos), 5)
        pg.draw.circle(s, WHITE, screen(game.player.pos), 10, 1)
        self.text(s, 'Белый — Рэйвен   /   Голубой — основная цель   /   '
                  'CR — торговцы   /   Жёлтый — Вик', (560, 644), 14, WHITE, True)
        self.text(s, 'TAB или ESC — вернуться к игре', (560, 683), 16, w.CYAN, True)
        return s
