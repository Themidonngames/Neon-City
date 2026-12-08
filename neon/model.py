"""Deterministic gameplay simulation, with no display dependency."""

import math
import random
from dataclasses import dataclass, field

from . import world as w


def unit(x, y):
    length = math.hypot(x, y)
    return (x / length, y / length) if length else (0.0, 0.0)


@dataclass
class Input:
    dx: float = 0
    dy: float = 0
    aim: tuple = (1, 0)
    shoot: bool = False
    interact: bool = False
    dash: bool = False
    reload: bool = False


@dataclass
class Actor:
    x: float
    y: float
    hp: int
    cooldown: float = 0
    angle: float = 0
    alert: float = 0
    path: list = field(default_factory=list)
    rethink: float = 0
    home: tuple = (0, 0)
    patrol: int = 0
    heavy: bool = False

    @property
    def pos(self):
        return self.x, self.y


@dataclass
class Bullet:
    x: float
    y: float
    vx: float
    vy: float
    friendly: bool
    life: float = 1.25
    damage: int = 30


@dataclass
class Particle:
    x: float
    y: float
    vx: float
    vy: float
    life: float
    color: tuple


class Game:
    def __init__(self):
        self.rng = random.Random(2187)
        self.player = Actor(*w.START, 100)
        self.enemies = [Actor(*p, 60, cooldown=self.rng.uniform(.3, 1),
                              home=p, patrol=i % 2)
                        for i, p in enumerate(w.SPAWNS)]
        # Armored sentinels in the newly opened corporate and industrial zones.
        for enemy in self.enemies:
            if enemy.home in ((2970, 440), (1080, 1760), (3470, 2180)):
                enemy.heavy = True
                enemy.hp = 120
        self.bullets = []
        self.particles = []
        self.medkits = list(w.MEDKITS)
        self.stage = 'contact'
        self.hacked = set()
        self.hack_index = None
        self.hack_progress = 0.0
        self.ammo = 12
        self.reserve = 84
        self.reload_time = 0.0
        self.energy = 100.0
        self.dash_time = 0.0
        self.dash_dir = (0, 0)
        self.invulnerable = 0.0
        self.kills = 0
        self.credits = 0
        self.weapon_damage = 30
        self.armor = False
        self.energy_regen = 24
        self.time = 0.0
        self.events = []
        self.notice = 'Найди Эхо у мотеля. Удерживай E рядом с целью.'
        self.notice_time = 8.0
        self.status = 'playing'

    def notify(self, message):
        self.notice = message
        self.notice_time = 5.0

    def burst(self, pos, color, count=10):
        for _ in range(count):
            a = self.rng.uniform(0, math.tau)
            speed = self.rng.uniform(25, 155)
            self.particles.append(Particle(*pos, math.cos(a)*speed,
                                           math.sin(a)*speed,
                                           self.rng.uniform(.15, .55), color))

    def shoot(self, actor, angle, friendly):
        speed = 820 if friendly else 330
        dx, dy = math.cos(angle), math.sin(angle)
        self.bullets.append(Bullet(actor.x + dx*16, actor.y + dy*16,
                                   dx*speed, dy*speed, friendly,
                                   damage=self.weapon_damage if friendly else 12))
        self.burst((actor.x+dx*18, actor.y+dy*18),
                   w.CYAN if friendly else w.AMBER, 4)
        self.events.append('shot' if friendly else 'enemy_shot')

    def targets(self):
        if self.stage == 'contact':
            return [('ЭХО', w.CONTACT)]
        if self.stage == 'hack':
            return [(f'УЗЕЛ {i+1}', p) for i, p in enumerate(w.TERMINALS)
                    if i not in self.hacked]
        if self.stage == 'escape':
            return [('ЭВАКУАЦИЯ', w.EXTRACTION)]
        return []

    def update(self, dt, controls):
        self.events = []
        if self.status != 'playing':
            return
        dt = max(0.0, min(dt, .05))
        self.time += dt
        self.notice_time = max(0, self.notice_time-dt)
        p = self.player
        p.cooldown = max(0, p.cooldown-dt)
        self.invulnerable = max(0, self.invulnerable-dt)
        self.energy = min(100, self.energy+self.energy_regen*dt)
        dx, dy = unit(controls.dx, controls.dy)
        p.angle = math.atan2(controls.aim[1]-p.y, controls.aim[0]-p.x)
        if controls.dash and self.energy >= 38 and self.dash_time <= 0:
            self.energy -= 38
            self.dash_time = .17
            self.invulnerable = .23
            self.dash_dir = (dx, dy) if dx or dy else (
                math.cos(p.angle), math.sin(p.angle))
            self.events.append('dash')
        if self.dash_time > 0:
            self.dash_time -= dt
            dx, dy = self.dash_dir
            speed = 640
            self.burst(p.pos, w.CYAN, 2)
        else:
            speed = 225
        p.x, p.y = w.move(p.pos, dx*speed*dt, dy*speed*dt)
        if self.reload_time > 0:
            self.reload_time -= dt
            if self.reload_time <= 0:
                loaded = min(12-self.ammo, self.reserve)
                self.ammo += loaded
                self.reserve -= loaded
                self.events.append('reload_done')
        if (controls.reload or (controls.shoot and self.ammo == 0)):
            if self.reload_time <= 0 and self.ammo < 12 and self.reserve:
                self.reload_time = .95
                self.events.append('reload')
        if (controls.shoot and p.cooldown <= 0 and self.ammo > 0
                and self.reload_time <= 0):
            self.ammo -= 1
            p.cooldown = .19
            self.shoot(p, p.angle, True)
        self._mission(dt, controls.interact)
        if self.status != 'playing':
            return
        for enemy in self.enemies:
            if (enemy.hp > 0 and (enemy.alert > 0
                                  or w.distance(enemy.pos, p.pos) < 1100)):
                self._enemy(enemy, dt)
        self._bullets(dt)
        for kit in self.medkits[:]:
            if p.hp < 100 and w.distance(p.pos, kit) < 27 and p.hp > 0:
                p.hp = min(100, p.hp+40)
                self.medkits.remove(kit)
                self.events.append('heal')
                self.notify('Медпакет: восстановлено до 40 HP.')
        for part in self.particles:
            part.x += part.vx*dt
            part.y += part.vy*dt
            part.life -= dt
        self.particles = [part for part in self.particles if part.life > 0]
        if p.hp <= 0:
            self.status = 'dead'
            self.events.append('dead')

    def _mission(self, dt, interact):
        p = self.player
        if self.stage == 'contact':
            if interact and w.distance(p.pos, w.CONTACT) < 62:
                self.stage = 'hack'
                self.events.append('hack')
                self.notify('Эхо: Взломай три узла Helix. Не дай дронам убить тебя.')
        elif self.stage == 'hack':
            near = next((i for i, pos in enumerate(w.TERMINALS)
                         if i not in self.hacked and w.distance(p.pos, pos)<58),
                        None)
            if near is None or near != self.hack_index or not interact:
                self.hack_progress = 0
            self.hack_index = near
            if near is not None and interact:
                self.hack_progress += dt
                if self.hack_progress >= 1.5:
                    self.hacked.add(near)
                    self.hack_progress = 0
                    self.hack_index = None
                    self.credits += 100
                    self.reserve += 18
                    self.events.append('hack')
                    self.burst(w.TERMINALS[near], w.CYAN, 25)
                    self.notify(f'Узел взломан: {len(self.hacked)}/3. +18 патронов.')
                    if len(self.hacked) == 3:
                        self.stage = 'escape'
                        self.notify('Данные у тебя. Беги к точке эвакуации!')
                        for pos in ((3470, 2380), (3650, 1760)):
                            self.enemies.append(Actor(*pos, 60, home=pos,
                                                      alert=6, cooldown=.7))
        elif self.stage == 'escape':
            if interact and w.distance(p.pos, w.EXTRACTION)<65:
                self.stage = 'complete'
                self.status = 'won'
                self.credits += 250
                self.events.append('win')

    def _enemy(self, e, dt):
        p = self.player
        dist = w.distance(e.pos, p.pos)
        line = dist < 550 and w.visible(e.pos, p.pos)
        e.cooldown -= dt
        e.rethink -= dt
        e.alert = max(0, e.alert-dt)
        if line and dist < 340:
            e.alert = 5.0
        if e.alert > 0:
            target = p.pos
            if line:
                e.angle = math.atan2(p.y-e.y, p.x-e.x)
                if dist < 310 and e.cooldown <= 0:
                    if e.heavy:
                        for spread in (-.20, 0, .20):
                            self.shoot(e, e.angle + spread, False)
                        e.cooldown = self.rng.uniform(1.8, 2.2)
                    else:
                        self.shoot(e, e.angle+self.rng.uniform(-.075, .075), False)
                        e.cooldown = self.rng.uniform(1.0, 1.5)
                if dist < 170:
                    return
                e.path = []
        else:
            target = (e.home[0], max(40, min(w.HEIGHT-40,
                      e.home[1]+(100 if e.patrol else -100))))
            if w.distance(e.pos, target) < 22:
                e.patrol = 1-e.patrol
                return
        if not w.visible(e.pos, target):
            if e.rethink <= 0:
                e.path = w.route(e.pos, target)
                e.rethink = .65
            while e.path and w.distance(e.pos, e.path[0]) < 12:
                e.path.pop(0)
            if e.path:
                target = e.path[0]
        else:
            e.path = []
        dx, dy = unit(target[0]-e.x, target[1]-e.y)
        if not line or e.alert <= 0:
            e.angle = math.atan2(dy, dx)
        speed = (78 if e.heavy else 115) if e.alert > 0 else 47
        e.x, e.y = w.move(e.pos, dx*speed*dt, dy*speed*dt, 16)

    def _bullets(self, dt):
        survivors = []
        for b in self.bullets:
            b.life -= dt
            if b.life <= 0:
                continue
            steps = max(1, math.ceil(math.hypot(b.vx, b.vy)*dt/6))
            alive = True
            for _ in range(steps):
                b.x += b.vx*dt/steps
                b.y += b.vy*dt/steps
                if not w.free(b.x, b.y, 2):
                    alive = False
                    self.burst((b.x, b.y), w.AMBER, 3)
                    break
                if b.friendly:
                    hit = next((e for e in self.enemies if e.hp > 0
                                and w.distance(e.pos, (b.x, b.y))<19), None)
                    if hit:
                        hit.hp -= b.damage
                        hit.alert = 6
                        self.burst(hit.pos, w.PINK)
                        if hit.hp <= 0:
                            self.kills += 1
                            self.credits += 100 if hit.heavy else 50
                            self.reserve += 12 if hit.heavy else 6
                            self.events.append('kill')
                            self.burst(hit.pos, w.AMBER, 25)
                        alive = False
                        break
                elif w.distance(self.player.pos, (b.x, b.y))<15:
                    if self.invulnerable <= 0:
                        self.player.hp = max(0, self.player.hp-(8 if self.armor else 12))
                        self.invulnerable = .35
                        self.events.append('hurt')
                        self.burst(self.player.pos, w.PINK)
                    alive = False
                    break
            if alive:
                survivors.append(b)
        self.bullets = survivors
