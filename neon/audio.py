"""Original synthesized sound effects and ambient loop."""

import math
import random
from array import array

import pygame as pg

RATE = 22050


class Audio:
    def __init__(self):
        self.enabled = False
        self.sounds = {}
        self.ambient = None
        self.muted = False
        try:
            if not pg.mixer.get_init():
                pg.mixer.init(RATE, -16, 1, 512)
            if pg.mixer.get_init() != (RATE, -16, 1):
                return
            self.enabled = True
            for name, f, end, duration in (
                ('shot', 170, 45, .11), ('enemy_shot', 340, 90, .10),
                ('dash', 120, 650, .18), ('hurt', 85, 35, .22),
                ('kill', 230, 80, .25), ('hack', 420, 840, .38),
                ('heal', 330, 660, .30), ('reload', 120, 180, .1),
                ('reload_done', 220, 320, .1), ('win', 330, 880, .7),
                ('dead', 120, 35, .6),
            ):
                self.sounds[name] = self.tone(f, end, duration, name)
            self.ambient = self.make_ambient()
            self.ambient.set_volume(.32)
            self.ambient.play(loops=-1)
        except (pg.error, ValueError):
            self.enabled = False

    @staticmethod
    def tone(f, end, duration, name):
        rng = random.Random(42)
        samples = array('h')
        phase = 0
        for i in range(int(RATE*duration)):
            t = i/RATE
            phase += math.tau*(f+(end-f)*t/duration)/RATE
            envelope = min(1, t/.006)*max(0, 1-t/duration)**1.7
            noise = .40 if name in ('shot', 'enemy_shot', 'dash') else .04
            v = math.sin(phase)*.6 + math.sin(phase*2)*.14
            v += rng.uniform(-noise, noise)
            samples.append(int(v*envelope*9500))
        return pg.mixer.Sound(buffer=samples.tobytes())

    @staticmethod
    def make_ambient():
        rng = random.Random(2187)
        samples = array('h')
        noise = 0.0
        for i in range(RATE*8):
            t = i/RATE
            edge = min(1, t*3, (8-t)*3)
            noise = .93*noise+.07*rng.uniform(-1, 1)
            pad = sum(math.sin(math.tau*f*t) for f in (55, 82.5, 110, 165))
            pulse = math.sin(math.tau*55*t)*math.exp(-7*(t % .5))
            samples.append(int(edge*(pad*520 + pulse*1600 + noise*2800)))
        return pg.mixer.Sound(buffer=samples.tobytes())

    def play(self, events):
        if self.enabled and not self.muted:
            for event in events:
                if event in self.sounds:
                    self.sounds[event].play()

    def toggle(self):
        self.muted = not self.muted
        if self.enabled:
            pg.mixer.stop()
            if not self.muted and self.ambient:
                self.ambient.play(loops=-1)
