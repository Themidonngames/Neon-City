"""Procedural neon city art, camera, HUD and menus."""

import math
import random
from collections import OrderedDict

import pygame as pg

from . import world as w

SIZE = (1120, 720)
INK = (9, 12, 24)
WHITE = (218, 234, 247)
MUTED = (119, 145, 169)


def tint(color, factor):
    return tuple(int(c*factor) for c in color)


def point(x, y):
    return int(x), int(y)


class View:
    def __init__(self):
        # Pygame's default font is a Cyrillic-capable fallback on typical builds.
        font_path = pg.font.match_font('dejavusans,arial,notosans,liberationsans')
        self.fonts = {size: pg.font.Font(font_path, size)
                      for size in (12, 14, 16, 18, 22, 30, 48, 70)}
        self.text_cache = OrderedDict()
        self.panel_cache = {}
        self.canvas = pg.Surface(SIZE).convert()
        self.map = self.build_city()
        self.glow_cache = {}
        self.rng = random.Random(71)
        self.rain = [[self.rng.randrange(SIZE[0]), self.rng.randrange(SIZE[1]),
                      self.rng.uniform(380, 720)] for _ in range(165)]
        self.camera = (0, 0)
        self.minimap = self.make_minimap()
        self.vignette = pg.Surface(SIZE, pg.SRCALPHA)
        for i in range(75, 0, -1):
            pg.draw.rect(self.vignette, (0, 0, 10, int((76-i)*1.6)),
                         (75-i, 75-i, SIZE[0]-2*(75-i), SIZE[1]-2*(75-i)), 1)

    def text(self, surface, message, pos, size=16, color=WHITE, center=False):
        key = (str(message), size, color)
        image = self.text_cache.get(key)
        if image is None:
            image = self.fonts[size].render(key[0], True, color)
            self.text_cache[key] = image
            if len(self.text_cache) > 512:
                self.text_cache.popitem(last=False)
        else:
            self.text_cache.move_to_end(key)
        rect = image.get_rect(center=pos) if center else image.get_rect(topleft=pos)
        surface.blit(image, rect)

    def build_city(self):
        s = pg.Surface((w.WIDTH, w.HEIGHT)).convert()
        s.fill((18, 23, 36))
        rng = random.Random(2187)
        for y in range(0, w.HEIGHT, 40):
            for x in range(0, w.WIDTH, 40):
                pg.draw.rect(s, (23, 29, 42), (x, y, 40, 40), 1)
                if rng.random() < .35:
                    pg.draw.line(s, (35, 40, 52), (x+3, y+5), (x+20, y+5))
        for x in (520, 1080, 1520, 1920, 2430, 2970, 3470):
            for y in range(20, w.HEIGHT, 62):
                pg.draw.line(s, (61, 58, 68), (x, y), (x, y+25), 2)
        for y in (440, 880, 1300, 1760, 2180):
            for x in range(20, w.WIDTH, 62):
                pg.draw.line(s, (61, 58, 68), (x, y), (x+25, y), 2)
        for b in w.BLOCKS:
            r = pg.Rect(b.x, b.y, b.w, b.h)
            pg.draw.rect(s, (7, 9, 17), r.inflate(28, 28), border_radius=3)
            pg.draw.rect(s, (41, 46, 61), r.inflate(16, 16), 2)
            # Reflections on the pavement beneath each sign.
            for j in range(17):
                alpha = max(.08, .42-j*.019)
                yy = r.bottom+9+j*3
                xx = r.centerx-75+rng.randrange(-15, 16)
                pg.draw.line(s, tint(b.color, alpha), (xx, yy),
                             (xx+rng.randrange(40, 145), yy), 1)
            pg.draw.rect(s, (12, 15, 27), r)
            pg.draw.rect(s, (38, 45, 59), r.inflate(-8, -8), 3)
            pg.draw.rect(s, (22, 26, 40), (r.x+14, r.y+14, r.w-28, r.h-55))
            for xx in range(r.x+24, r.right-30, 34):
                pg.draw.line(s, (31, 37, 50), (xx, r.y+20), (xx, r.bottom-48))
            for j in range(3):
                vx = r.x+24+j*min(65, (r.w-65)//3)
                vy = r.y+35+(j%2)*62
                pg.draw.rect(s, (8, 12, 21), (vx, vy, 44, 37))
                pg.draw.rect(s, (63, 72, 86), (vx, vy, 44, 37), 2)
                for k in range(5):
                    pg.draw.line(s, (45, 54, 68), (vx+5, vy+6+k*5),
                                 (vx+39, vy+6+k*5))
            for xx in range(r.x+17, r.right-16, 23):
                pg.draw.rect(s, tint(b.color, rng.choice((.25, .48, .8))),
                             (xx, r.bottom-25, 12, 7))
            pg.draw.rect(s, (8, 11, 20), (r.centerx-92, r.bottom-50, 184, 27))
            for width in (7, 3, 1):
                pg.draw.rect(s, tint(b.color, {7:.15, 3:.4, 1:1}[width]),
                             (r.centerx-92, r.bottom-50, 184, 27), width)
            self.text(s, b.sign, (r.centerx, r.bottom-37), 14, b.color, True)
            pg.draw.line(s, tint(b.color, .8), r.topleft, r.topright, 2)
            pg.draw.line(s, tint(b.color, .42), r.topleft, r.bottomleft, 2)
        for x in range(24, w.WIDTH-20, 38):
            pg.draw.rect(s, (45, 52, 70), (x, 13, 23, 8))
            pg.draw.rect(s, (45, 52, 70), (x, w.HEIGHT-21, 23, 8))
        return s

    def make_minimap(self):
        s = pg.Surface((192, 128)).convert()
        s.fill((18, 25, 39))
        for b in w.BLOCKS:
            pg.draw.rect(s, (45, 54, 74), (b.x//20, b.y//20, b.w//20, b.h//20))
        return s

    def glow(self, s, pos, color, radius):
        key = (color, radius)
        if key not in self.glow_cache:
            g = pg.Surface((radius*2, radius*2), pg.SRCALPHA)
            for r in range(radius, 0, -2):
                a = int(65*(1-r/radius)**1.6)
                pg.draw.circle(g, (*color, a), (radius, radius), r)
            self.glow_cache[key] = g
        s.blit(self.glow_cache[key], (int(pos[0])-radius, int(pos[1])-radius))

    def screen_pos(self, pos):
        return point(pos[0]-self.camera[0], pos[1]-self.camera[1])

    def actor(self, actor, friendly, time):
        s = self.canvas
        x, y = self.screen_pos(actor.pos)
        color = w.CYAN if friendly else w.PINK
        pg.draw.ellipse(s, (8, 10, 17), (x-17, y+6, 34, 13))
        self.glow(s, (x, y), color, 34)
        if friendly:
            pg.draw.circle(s, (27, 38, 58), (x, y), 13)
            pg.draw.circle(s, color, (x, y), 13, 2)
            pg.draw.circle(s, (102, 126, 149), (x, y), 6)
            for a in (-1.6, 1.6):
                theta = actor.angle+a
                pg.draw.circle(s, (79, 105, 127),
                               point(x+math.cos(theta)*11, y+math.sin(theta)*11), 4)
        else:
            pg.draw.polygon(s, (44, 34, 53), [(x-16,y), (x-8,y-10),
                            (x+8,y-10), (x+16,y), (x+8,y+10), (x-8,y+10)])
            pg.draw.line(s, color, (x-11, y), (x+11, y), 2)
            pg.draw.circle(s, WHITE, (x, y), 3)
            for xx in (x-15, x+15):
                pg.draw.circle(s, (89, 84, 105), (xx, y), 5, 2)
            if actor.alert > 0:
                pg.draw.rect(s, (50, 22, 39), (x-15, y-24, 30, 3))
                pg.draw.rect(s, color, (x-15, y-24, int(30*actor.hp/60), 3))
        end = point(x+math.cos(actor.angle)*22, y+math.sin(actor.angle)*22)
        pg.draw.line(s, (84, 102, 125), (x, y), end, 5)
        pg.draw.line(s, color, (x, y), end, 2)

    def marker(self, pos, label, color, time, active=True):
        s = self.canvas
        x, y = self.screen_pos(pos)
        self.glow(s, (x, y), color, 48)
        pg.draw.circle(s, tint(color, .35), (x, y), 27, 1)
        pg.draw.circle(s, color, (x, y), int(19+4*math.sin(time*4)), 2)
        pg.draw.rect(s, (14, 23, 38), (x-9, y-9, 18, 18), border_radius=3)
        pg.draw.rect(s, color, (x-9, y-9, 18, 18), 2, border_radius=3)
        pg.draw.line(s, color, (x-5,y-3), (x+5,y-3), 2)
        pg.draw.line(s, color, (x-5,y+2), (x+2,y+2), 1)
        if active:
            self.text(s, label, (x, y-39), 14, color, True)

    def rain_draw(self, dt):
        overlay = pg.Surface(SIZE, pg.SRCALPHA)
        for drop in self.rain:
            x, y, speed = drop
            x -= dt*speed*.27
            y += dt*speed
            if y > SIZE[1]+20 or x < -20:
                x = self.rng.randrange(SIZE[0]+120)
                y = -20
            drop[:] = x, y, speed
            pg.draw.line(overlay, (132, 175, 215, 52), point(x, y),
                         point(x-5, y+18), 1)
        self.canvas.blit(overlay, (0, 0))

    def draw(self, game, dt, mode, muted, mouse):
        p = game.player
        self.camera = (int(max(0, min(w.WIDTH-SIZE[0], p.x-SIZE[0]/2))),
                       int(max(0, min(w.HEIGHT-SIZE[1], p.y-SIZE[1]/2))))
        s = self.canvas
        s.blit(self.map, (-self.camera[0], -self.camera[1]))
        for b in w.BLOCKS:
            self.glow(s, self.screen_pos((b.x+b.w/2, b.y+b.h-15)), b.color, 85)
        for pos in game.medkits:
            x, y = self.screen_pos(pos)
            self.glow(s, (x,y), (89, 235, 155), 25)
            pg.draw.rect(s, (23, 63, 57), (x-9,y-9,18,18), border_radius=3)
            pg.draw.line(s, (104, 247, 177), (x-5,y),(x+5,y),3)
            pg.draw.line(s, (104, 247, 177), (x,y-5),(x,y+5),3)
        for i, pos in enumerate(w.TERMINALS):
            if i in game.hacked:
                self.marker(pos, '', (75, 174, 135), game.time, False)
        for label, pos in game.targets():
            self.marker(pos, label, w.CYAN if game.stage != 'escape' else w.AMBER,
                        game.time)
        for e in game.enemies:
            if e.hp > 0:
                self.actor(e, False, game.time)
            else:
                x, y = self.screen_pos(e.pos)
                pg.draw.circle(s, (42, 37, 46), (x,y), 9)
                pg.draw.line(s, (85, 42, 52), (x-6,y-4),(x+6,y+4),2)
        for b in game.bullets:
            color = w.CYAN if b.friendly else w.AMBER
            a = self.screen_pos((b.x-b.vx*.023, b.y-b.vy*.023))
            end = self.screen_pos((b.x,b.y))
            self.glow(s, end, color, 12)
            pg.draw.line(s, color, a, end, 3)
            pg.draw.circle(s, WHITE, end, 2)
        for part in game.particles:
            pg.draw.circle(s, part.color, self.screen_pos((part.x, part.y)),
                           max(1, int(part.life*5)))
        self.actor(p, True, game.time)
        if game.invulnerable > 0:
            pg.draw.circle(s, w.CYAN, self.screen_pos(p.pos), 19, 1)
        self.rain_draw(dt)
        s.blit(self.vignette, (0, 0))
        if mode in ('playing', 'paused'):
            self.hud(game, muted)
        if mode == 'playing':
            x, y = mouse
            pg.draw.circle(s, WHITE, (x,y), 8, 1)
            for dx, dy in ((1,0),(-1,0),(0,1),(0,-1)):
                pg.draw.line(s, w.CYAN, (x+dx*11,y+dy*11),(x+dx*16,y+dy*16),1)
        else:
            self.menu(game, mode)
        return s

    def panel(self, rect):
        panel = self.panel_cache.get(rect.size)
        if panel is None:
            panel = pg.Surface(rect.size, pg.SRCALPHA)
            panel.fill((8, 13, 25, 230))
            self.panel_cache[rect.size] = panel
        self.canvas.blit(panel, rect.topleft)
        pg.draw.rect(self.canvas, (49, 75, 94), rect, 1)

    def bar(self, x, y, width, value, color):
        pg.draw.rect(self.canvas, (33, 40, 58), (x, y, width, 7))
        pg.draw.rect(self.canvas, color, (x, y, int(width*max(0,min(1,value))), 7))

    def hud(self, game, muted):
        s = self.canvas
        self.panel(pg.Rect(18,18,290,122))
        self.text(s, 'R A V E N  /  2187', (30,28), 16, w.CYAN)
        self.text(s, f'HP  {game.player.hp:03} / 100', (30,53), 14)
        self.bar(30,75,264,game.player.hp/100,w.PINK)
        self.text(s, f'РЫВОК  {int(game.energy):03}%', (30,88), 12, MUTED)
        self.bar(30,110,264,game.energy/100,w.CYAN)
        self.panel(pg.Rect(326,18,556,83))
        self.text(s, '01  /  ПРОТОКОЛ ФАНТОМ', (340,28), 14, w.CYAN)
        task = {'contact':'Встреться с Эхо у мотеля',
                'hack':f'Взломай узлы Helix  •  {len(game.hacked)} / 3',
                'escape':'Доставь данные к точке эвакуации'}[game.stage]
        self.text(s, task, (340,51), 18)
        self.text(s, f'Кредиты: {game.credits}     Дроны: {game.kills}',
                  (340,77), 12, MUTED)
        self.panel(pg.Rect(900,18,202,156))
        self.text(s, w.district(game.player.pos)[0], (910,23), 12, w.CYAN)
        m = self.minimap.copy()
        for e in game.enemies:
            if e.hp>0 and e.alert>0:
                pg.draw.circle(m,w.PINK,point(e.x/20,e.y/20),2)
        for _, pos in game.targets():
            pg.draw.circle(m,w.AMBER,point(pos[0]/20,pos[1]/20),3,1)
        pg.draw.circle(m,WHITE,point(game.player.x/20,game.player.y/20),3)
        s.blit(m,(905,41))
        self.panel(pg.Rect(18,632,290,70))
        self.text(s, f'MK-12  /  УРОН {game.weapon_damage}', (30,642), 12, MUTED)
        self.text(s, f'{game.ammo:02} / {game.reserve:03}', (30,661), 30, WHITE)
        if game.reload_time>0:
            self.text(s,'ПЕРЕЗАРЯДКА',(174,669),12,w.AMBER)
        self.panel(pg.Rect(326,660,776,42))
        self.text(s, 'WASD / стрелки • ЛКМ огонь • R перезарядка • Shift рывок • E действие • Tab карта • Esc пауза',
                  (337,674), 12, MUTED)
        self.text(s, 'M: звук '+('ВЫКЛ' if muted else 'ВКЛ'), (980,184), 12, MUTED)
        if game.notice_time>0:
            self.panel(pg.Rect(326,605,776,43))
            self.text(s, game.notice, (339,618), 16, WHITE)
        if game.targets():
            label, pos = min(game.targets(), key=lambda t:w.distance(t[1], game.player.pos))
            dist = w.distance(pos,game.player.pos)
            if dist < 58:
                self.panel(pg.Rect(350,550,420,45))
                self.text(s, 'УДЕРЖИВАЙ E  /  '+label, (560,565), 14, w.CYAN, True)
                if game.hack_progress:
                    self.bar(365,582,390,game.hack_progress/1.5,w.CYAN)
            else:
                x, y = self.screen_pos(pos)
                xx, yy = max(55,min(1065,x)), max(190,min(535,y))
                if (x,y)!=(xx,yy):
                    self.text(s, f'◆ {label}  {int(dist/10)} м', (xx,yy), 14, w.AMBER, True)

    def menu(self, game, mode):
        s = self.canvas
        veil = pg.Surface(SIZE, pg.SRCALPHA)
        veil.fill((6, 8, 19, 213))
        s.blit(veil,(0,0))
        pg.draw.line(s,w.CYAN,(150,150),(970,150),2)
        pg.draw.line(s,w.PINK,(150,569),(970,569),2)
        if mode == 'title':
            self.text(s,'N E O N  C I T Y',(562,228),70,w.PINK,True)
            self.text(s,'N E O N  C I T Y',(560,225),70,w.CYAN,True)
            self.text(s,'G H O S T   P R O T O C O L',(560,286),22,WHITE,True)
            lines = ['2187. Город торгует твоими воспоминаниями.',
                     'Сегодня ночью ты украдёшь его секрет.',
                     'ENTER — начать операцию',
                     'WASD / стрелки  •  мышь + ЛКМ  •  Shift  •  E  •  R']
        elif mode == 'paused':
            self.text(s,'ПАУЗА',(560,238),48,w.CYAN,True)
            lines = ['Операция приостановлена.', '',
                     'ESC / ENTER — продолжить', 'Q — главное меню    M — звук']
        else:
            won = mode == 'won'
            self.text(s,'ДАННЫЕ ДОСТАВЛЕНЫ' if won else 'СИГНАЛ ПОТЕРЯН',
                      (560,228),48,w.CYAN if won else w.PINK,True)
            lines = [('Эхо: Это только начало, Рэйвен.' if won else
                      'Helix заглушила твой сигнал.'),
                     f'Узлы: {len(game.hacked)}/3   •   Дроны: {game.kills}   •   Кредиты: {game.credits}',
                     f'Время: {int(game.time)//60:02}:{int(game.time)%60:02}   •   ENTER — заново',
                     'Q — главное меню']
        for i,line in enumerate(lines):
            self.text(s,line,(560,342+i*43),18 if i<3 else 14,
                      w.CYAN if i==2 else WHITE,True)
        self.text(s,'ALPHA 0.5  /  08.12.2026  /  SECTOR 09',(560,597),14,MUTED,True)
