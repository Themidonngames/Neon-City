"""Story UI, NPC models and optional mission markers."""

import pygame as pg

from . import world as w
from .story import NPCS, ECHO, MIRA, CACHE, VIK, MERCHANTS
from .view import WHITE, MUTED
from .view_v2 import SIZE, View as CombatView

GREEN = (102, 235, 169)


class View(CombatView):
    def __init__(self):
        super().__init__()
        self.shake_enabled = False
        self.story_game = None
        self.dialogue_veil = pg.Surface(SIZE, pg.SRCALPHA)
        self.dialogue_veil.fill((5, 9, 20, 190))
        scratch = pg.Surface((120, 120)).convert()
        for npc in NPCS:
            self.glow(scratch, (60, 60), npc.color, 34)
        self.glow(scratch, (60, 60), GREEN, 48)

    def draw(self, game, dt, mode, muted, mouse):
        self.story_game = game
        if game.dialogue is not None:
            self.shake = 0.0
            dt = 0.0
        frame = super().draw(game, dt, mode, muted, mouse)
        if game.dialogue is not None and mode == 'playing':
            self.draw_dialogue(game.dialogue)
        return frame

    def rain_draw(self, dt):
        game = self.story_game
        if game is not None:
            for npc in NPCS:
                self.draw_npc(npc, game)
            if game.side_stage == 'search':
                self.marker(CACHE, 'МОДУЛЬ ПАМЯТИ', GREEN, game.time)
        super().rain_draw(dt)

    def draw_npc(self, npc, game):
        x, y = self.screen_pos(npc.pos)
        if not (-80 <= x <= SIZE[0] + 80 and -80 <= y <= SIZE[1] + 80):
            return
        s = self.canvas
        pg.draw.ellipse(s, (7, 11, 20), (x-15, y+7, 30, 12))
        self.glow(s, (x, y), npc.color, 34)
        pg.draw.polygon(s, (29, 38, 53), [
            (x-12, y-7), (x+12, y-7), (x+16, y+13), (x-16, y+13)
        ])
        pg.draw.line(s, npc.color, (x-11, y-5), (x-14, y+10), 2)
        pg.draw.line(s, npc.color, (x+11, y-5), (x+14, y+10), 2)
        pg.draw.circle(s, (135, 127, 145), (x, y-5), 8)
        pg.draw.line(s, npc.color, (x-6, y-6), (x+6, y-6), 2)
        if npc != ECHO or game.stage != 'contact':
            label = 'CR / ' + npc.name if npc in MERCHANTS else npc.name
            self.text(s, label, (x, y-29), 14, npc.color, True)
        if (game.side_target() == npc.pos
                or (game.side_stage == 'available' and npc == MIRA)
                or (npc == VIK and game.relay_stage in ('available', 'return'))):
            self.text(s, '!', (x, y-48), 22, GREEN, True)

    def hud(self, game, muted):
        super().hud(game, muted)
        s = self.canvas
        self.panel(pg.Rect(326, 108, 556, 58))
        task = {
            'available': 'Поговори с Мирой у мотеля (необязательно)',
            'search': 'Найди модуль в южном переулке',
            'return': 'Верни модуль Мире',
            'complete': 'Задание выполнено',
        }[game.side_stage]
        self.text(s, '02  /  ГОЛОСА ПРОШЛОГО', (340, 115), 12, GREEN)
        self.text(s, task, (340, 136), 16, WHITE)
        for npc in NPCS:
            x, y = int(npc.pos[0]/20)+905, int(npc.pos[1]/20)+41
            pg.draw.rect(s, npc.color, (x-2, y-2, 5, 5))
        target = game.side_target()
        if target is not None:
            x, y = int(target[0]/20)+905, int(target[1]/20)+41
            pg.draw.circle(s, GREEN, (x, y), 5, 1)
            sx, sy = self.screen_pos(target)
            if not (55 <= sx <= 1065 and 190 <= sy <= 535):
                dist = int(w.distance(game.player.pos, target)/10)
                label = 'МОДУЛЬ' if game.side_stage == 'search' else 'МИРА'
                self.text(s, f'◇ {label}  {dist} м',
                          (max(110, min(990, sx)), max(218, min(515, sy))),
                          14, GREEN, True)
        near = game.nearby()
        if near is not None:
            self.panel(pg.Rect(350, 550, 420, 45))
            if near == 'cache':
                label = 'ЗАБРАТЬ МОДУЛЬ'
            elif isinstance(near, str):
                label = ('ВКЛЮЧИТЬ РЕТРАНСЛЯТОР' if near.startswith('relay:')
                         else 'ОТКРЫТЬ ТАЙНИК')
            else:
                label = near.name.upper()
            self.text(s, f'НАЖМИ E  /  {label}', (560, 572), 14, GREEN, True)
        self.text(s, 'F4: тряска '+('ВКЛ' if self.shake_enabled else 'ВЫКЛ'),
                  (945, 205), 12, MUTED)

    def draw_dialogue(self, dialogue):
        s = self.canvas
        s.blit(self.dialogue_veil, (0, 0))
        self.panel(pg.Rect(120, 166, 880, 424))
        color = dialogue.speaker.color
        self.text(s, 'ЗАЩИЩЁННЫЙ КАНАЛ  //  ГОРОДСКАЯ СЕТЬ', (150, 188), 14, MUTED)
        self.text(s, dialogue.speaker.name.upper(), (150, 222), 30, color)
        self.text(s, dialogue.speaker.role, (150, 264), 14, MUTED)
        pg.draw.line(s, color, (150, 292), (970, 292), 1)
        for i, line in enumerate(dialogue.lines):
            self.text(s, line, (150, 309+i*26), 16, WHITE)
        for i, (label, _) in enumerate(dialogue.choices):
            rect = pg.Rect(150, 400+i*47, 820, 40)
            pg.draw.rect(s, (18, 30, 47), rect, border_radius=4)
            pg.draw.rect(s, color, rect, 1, border_radius=4)
            self.text(s, f'{i+1}  /  {label}', (166, rect.y+10), 16, WHITE)
        self.text(s, '1–3: выбрать реплику     ESC: закрыть разговор',
                  (560, 564), 12, MUTED, True)

    def menu(self, game, mode):
        super().menu(game, mode)
        if mode == 'won':
            label = ('Голоса прошлого: выполнено' if game.side_stage == 'complete'
                     else 'Голоса прошлого: не завершено')
            self.text(self.canvas, label, (560, 525), 16, GREEN, True)
