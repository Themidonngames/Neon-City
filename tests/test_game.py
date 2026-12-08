"""Logic regression tests; run with python -m unittest discover -s tests -v."""

import unittest

from neon import world as w
from neon.model import Actor, Bullet, Game, Input


class GameTests(unittest.TestCase):
    def setUp(self):
        self.game = Game()
        self.game.enemies = []

    def tick(self, seconds, controls=None):
        for _ in range(round(seconds*60)):
            self.game.update(1/60, controls or Input())

    def at(self, pos):
        self.game.player.x, self.game.player.y = pos

    def test_map_targets_reachable(self):
        for p in (w.CONTACT, *w.TERMINALS, w.EXTRACTION, *w.SPAWNS, *w.MEDKITS):
            self.assertTrue(w.free(*p, 16), p)
            path = w.route(w.START, p)
            self.assertTrue(path, p)
            self.assertLess(w.distance(path[-1], p), 60)

    def test_wall_collision(self):
        end = w.move((520, 200), -300, 0)
        self.assertGreater(end[0], 454)
        self.assertTrue(w.free(*end))

    def test_normalized_motion(self):
        self.at((480, 880))
        self.tick(.2, Input(dx=1, dy=1))
        self.assertAlmostEqual(w.distance((480,880), self.game.player.pos), 45)

    def test_dash(self):
        self.at((520, 880))
        self.game.update(1/60, Input(dx=1, dash=True))
        self.assertLess(self.game.energy, 70)
        self.assertGreater(self.game.invulnerable, 0)
        self.assertGreater(self.game.player.x, 530)

    def test_reload_and_ammo(self):
        self.at((520, 440))
        self.tick(.1, Input(aim=(800,440), shoot=True))
        self.assertEqual(self.game.ammo, 11)
        self.tick(1.1, Input(reload=True))
        self.assertEqual(self.game.ammo, 12)
        self.assertEqual(self.game.reserve, 83)

    def test_kill_and_reward(self):
        self.at((520, 440))
        e = Actor(620, 440, 60, cooldown=999, home=(620,440))
        self.game.enemies = [e]
        self.tick(.7, Input(aim=e.pos, shoot=True))
        self.assertLessEqual(e.hp, 0)
        self.assertEqual(self.game.kills, 1)
        self.assertEqual(self.game.credits, 50)

    def test_enemy_bullet_and_death(self):
        self.at((520, 440))
        self.game.player.hp = 12
        self.game.bullets.append(Bullet(500,440,330,0,False))
        self.tick(.2)
        self.assertEqual(self.game.status, 'dead')
        self.assertEqual(self.game.player.hp, 0)

    def test_bullet_blocked_by_wall(self):
        self.at((520, 200))
        self.game.bullets.append(Bullet(500,200,-820,0,True))
        self.tick(.2)
        self.assertEqual(self.game.bullets, [])

    def test_heal(self):
        self.game.player.hp = 50
        self.at(w.MEDKITS[0])
        self.tick(.1)
        self.assertEqual(self.game.player.hp, 90)
        self.assertNotIn(w.MEDKITS[0], self.game.medkits)

    def test_full_mission_and_hack_interrupt(self):
        self.at(w.CONTACT)
        self.tick(.1, Input(interact=True))
        self.assertEqual(self.game.stage, 'hack')
        self.at(w.TERMINALS[0])
        self.tick(.8, Input(interact=True))
        self.tick(.1)
        self.assertEqual(self.game.hack_progress, 0)
        for pos in w.TERMINALS:
            self.at(pos)
            self.tick(1.6, Input(interact=True))
        self.assertEqual(self.game.stage, 'escape')
        self.assertEqual(len(self.game.enemies), 2)
        self.game.enemies = []
        self.at(w.EXTRACTION)
        self.tick(.1, Input(interact=True))
        self.assertEqual(self.game.status, 'won')
        self.assertEqual(self.game.credits, 550)

    def test_real_navigation(self):
        self.game = Game()
        for _ in range(600):
            self.game.update(1/60, Input())
        for e in self.game.enemies:
            self.assertTrue(w.free(*e.pos, 16))
        self.assertGreater(self.game.time, 9.9)


if __name__ == '__main__':
    unittest.main()
