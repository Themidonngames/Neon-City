"""Regression tests for the expanded map, quests and trading."""

import random
import unittest

from neon import world as w
from neon.model import Input
from neon.story import Game, NPCS, NYX, RELAYS, STASHES, VIK


class DistrictTests(unittest.TestCase):
    def setUp(self):
        self.game = Game()
        self.game.enemies = []

    def at(self, pos):
        self.game.player.x, self.game.player.y = pos

    def talk(self, npc, choice=0):
        self.at(npc.pos)
        self.assertTrue(self.game.interact_story())
        self.assertEqual(self.game.dialogue.speaker, npc)
        self.assertTrue(self.game.choose(choice))

    def test_map_scale_and_all_points(self):
        self.assertEqual((w.WIDTH, w.HEIGHT), (3840, 2560))
        self.assertEqual(len(w.BLOCKS), 48)
        points = (*RELAYS, *STASHES, *w.TERMINALS, w.EXTRACTION,
                  *w.SPAWNS, *w.MEDKITS, *(npc.pos for npc in NPCS))
        for pos in points:
            with self.subTest(pos=pos):
                self.assertTrue(w.free(*pos, 16))
                path = w.route(w.START, pos)
                self.assertTrue(path)
                self.assertLess(w.distance(path[-1], pos), 60)
                # Follow the path with the same collision routine as gameplay.
                previous = w.START
                for target in (*path, pos):
                    previous = w.move(previous, target[0] - previous[0],
                                      target[1] - previous[1], 16)
                    self.assertLess(w.distance(previous, target), 1)

    def test_spatial_index_matches_reference(self):
        rng = random.Random(404)
        for i in range(12000):
            x, y = rng.uniform(-20, w.WIDTH + 20), rng.uniform(-20, w.HEIGHT + 20)
            r = (0, 1, 2, 14, 16, 20, 40, 60)[i % 8]
            expected = (r < x < w.WIDTH - r and r < y < w.HEIGHT - r
                        and not any(b.touches(x, y, r) for b in w.BLOCKS))
            self.assertEqual(w.free(x, y, r), expected)

    def test_relay_mission_and_reward_once(self):
        self.at(RELAYS[0])
        self.assertFalse(self.game.interact_story())
        self.talk(VIK, 1)
        self.assertEqual(self.game.relay_stage, 'available')
        self.talk(VIK)
        self.assertEqual(self.game.relay_targets(), list(RELAYS))
        for pos in RELAYS:
            self.at(pos)
            self.assertTrue(self.game.interact_story())
            self.assertFalse(self.game.interact_story())
        self.assertEqual(self.game.relay_targets(), [VIK.pos])
        self.talk(VIK)
        self.assertEqual((self.game.credits, self.game.reserve), (180, 120))
        self.talk(VIK)
        self.assertEqual((self.game.credits, self.game.reserve), (180, 120))
        self.assertEqual(self.game.relay_targets(), [])

    def test_stashes_once_each(self):
        for pos in STASHES:
            self.at(pos)
            self.assertTrue(self.game.interact_story())
            self.assertFalse(self.game.interact_story())
        self.assertEqual(self.game.credits, 120)
        self.assertEqual(self.game.reserve, 180)
        self.assertEqual(len(self.game.stashes), 4)

    def test_trading_and_insufficient_funds(self):
        self.talk(NYX)
        self.assertEqual(self.game.reserve, 84)
        self.game.credits = 110
        self.talk(NYX)
        self.assertEqual((self.game.credits, self.game.reserve), (50, 120))
        self.talk(NYX, 1)
        self.assertEqual(self.game.credits, 50)
        self.game.player.hp = 25
        self.talk(NYX, 1)
        self.assertEqual((self.game.credits, self.game.player.hp), (0, 100))
        self.game.player.hp = 25
        self.talk(NYX, 1)
        self.assertEqual(self.game.player.hp, 25)

    def test_district_discovery_and_restart(self):
        for pos in ((2430, 440), (520, 1760), (2430, 1760)):
            self.at(pos)
            self.game.update(.01, Input())
        self.assertEqual(self.game.visited, {0, 1, 2, 3})
        fresh = Game()
        self.assertEqual(fresh.visited, {0})
        self.assertEqual(fresh.relay_stage, 'available')
        self.assertFalse(fresh.stashes)

    def test_reinforcements_in_new_district(self):
        self.game.stage = 'hack'
        for pos in w.TERMINALS:
            self.at(pos)
            for _ in range(32):
                self.game.update(.05, Input(interact=True))
        self.assertEqual(self.game.stage, 'escape')
        self.assertEqual(len(self.game.enemies), 2)
        for enemy in self.game.enemies:
            self.assertTrue(w.free(*enemy.pos, 16))
            self.assertEqual(w.district(enemy.home)[0], 'ЧЁРНЫЙ РЫНОК')

    def test_heavy_guard_fires_spread_and_rewards(self):
        from neon.model import Actor, Bullet

        heavy = Actor(620, 440, 120, home=(620, 440), heavy=True)
        self.at((520, 440))
        self.game.enemies = [heavy]
        self.game._enemy(heavy, .01)
        self.assertEqual(len(self.game.bullets), 3)
        self.assertEqual(len({b.vy for b in self.game.bullets}), 3)
        self.game.bullets.clear()
        for i in range(4):
            self.game.bullets.append(Bullet(610, 440, 820, 0, True))
            self.game._bullets(.01)
            self.assertEqual(heavy.hp, 120 - (i + 1) * 30)
        self.assertEqual(self.game.credits, 100)
        self.assertEqual(self.game.reserve, 96)
