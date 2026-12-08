"""Contract markers and HUD for Alpha 0.6."""

import math

import pygame as pg

from . import world as w
from .contracts import BROKER, DEFENSE, LABELS
from .view import WHITE, MUTED
from .view_v4 import MAP_RECT, SIZE, View as CityView


class View(CityView):
    def rain_draw(self, dt):
        game = self.story_game
        if game is not None:
            self.draw_npc(BROKER, game)
            target = game.contract_target()
            if target is not None:
                self.marker(target, LABELS[game.contract].upper(), w.VIOLET,
                            game.time)
                if game.contract == 'defense':
                    pg.draw.circle(self.canvas, w.VIOLET,
                                   self.screen_pos(DEFENSE), 230, 2)
        super().rain_draw(dt)

    def hud(self, game, muted):
        super().hud(game, muted)
        self.panel(pg.Rect(18, 296, 290, 76))
        self.text(self.canvas, '04 / КОНТРАКТЫ', (30, 305), 14, w.VIOLET)
        target = game.contract_target()
        if target is None:
            completed = sum(game.contract_results.values())
            label = f'Фикс: выполнено {completed}/2'
            detail = 'Найди Фикса в Секторе 09'
        else:
            label = LABELS[game.contract]
            if game.contract_phase == 'approach':
                detail = 'Войди в зону обороны'
            else:
                detail = f'Осталось: {math.ceil(game.contract_time)} сек.'
                if game.contract == 'defense':
                    detail += f' | Волна {game.contract_wave}/3'
            x, y = self.screen_pos(target)
            if not (55 <= x <= 1065 and 190 <= y <= 535):
                distance = int(w.distance(game.player.pos, target) / 10)
                self.text(self.canvas, f'◇ {label} {distance} м',
                          (max(110, min(990, x)), max(218, min(515, y))),
                          14, w.VIOLET, True)
            pg.draw.circle(self.canvas, w.VIOLET,
                           (905 + int(target[0] / 20),
                            41 + int(target[1] / 20)), 5, 1)
        self.text(self.canvas, label, (30, 326), 14, WHITE)
        self.text(self.canvas, detail, (30, 347), 12, MUTED)

    def draw_overview(self, game):
        surface = super().draw_overview(game)
        scale = MAP_RECT.w / w.WIDTH

        def screen(pos):
            return (MAP_RECT.x + int(pos[0] * scale),
                    MAP_RECT.y + int(pos[1] * scale))

        x, y = screen(BROKER.pos)
        pg.draw.circle(surface, w.VIOLET, (x, y), 5)
        self.text(surface, BROKER.name, (x, y - 15), 12, w.VIOLET, True)
        target = game.contract_target()
        if target is not None:
            x, y = screen(target)
            pg.draw.circle(surface, w.VIOLET, (x, y), 8, 2)
            self.text(surface, LABELS[game.contract], (x, y - 15),
                      12, w.VIOLET, True)
        self.text(surface, 'Фиолетовый — Фикс и активный контракт',
                  (560, 663), 12, w.VIOLET, True)
        return surface
