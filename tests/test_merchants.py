"""Tests for the Alpha 0.5 equipment economy."""

import unittest

from neon import world as w
from neon.model import Actor, Bullet, Input
from neon.story import BOLT, KIRA, MERCHANTS, SABLE, Game


class MerchantTests(unittest.TestCase):
    def setUp(self):
        self.game = Game()
        self.game.enemies = []

    def buy(self, merchant, index=0):
        self.game.player.x, self.game.player.y = merchant.pos
        self.assertTrue(self.game.interact_story())
        self.assertEqual(self.game.dialogue.speaker, merchant)
        self.assertTrue(self.game.choose(index))

    def test_one_merchant_per_district(self):
        self.assertEqual(len({w.district(n.pos)[0] for n in MERCHANTS}), 4)
        for merchant in MERCHANTS:
            self.assertTrue(w.free(*merchant.pos, 16))

    def test_weapon_and_duplicate_purchase(self):
        self.game.credits = 320
        self.buy(KIRA)
        self.assertEqual((self.game.credits, self.game.weapon_damage), (160, 45))
        self.buy(KIRA)
        self.assertEqual(self.game.credits, 160)
        self.game.shoot(self.game.player, 0, True)
        self.assertEqual(self.game.bullets[-1].damage, 45)
        enemy = Actor(740, 880, 60)
        self.game.enemies = [enemy]
        self.game._bullets(.03)
        self.assertEqual(enemy.hp, 15)

    def test_insufficient_funds_and_ammo(self):
        self.game.credits = 35
        self.buy(KIRA)
        self.assertEqual(self.game.weapon_damage, 30)
        self.assertEqual(self.game.credits, 35)
        self.buy(KIRA, 1)
        self.assertEqual((self.game.credits, self.game.reserve), (0, 108))

    def test_armor_reduces_damage(self):
        self.game.credits = 140
        self.buy(SABLE)
        self.assertTrue(self.game.armor)
        x, y = self.game.player.pos
        self.game.bullets = [Bullet(x, y, 0, 0, False)]
        self.game._bullets(.01)
        self.assertEqual(self.game.player.hp, 92)

    def test_implant_increases_regeneration(self):
        self.game.credits = 180
        self.buy(BOLT)
        self.game.energy = 0
        self.game.update(.05, Input())
        self.assertAlmostEqual(self.game.energy, 1.8)
        self.assertEqual(self.game.credits, 0)

    def test_medpack_consumption_and_no_waste(self):
        self.game.credits = 35
        self.buy(SABLE, 1)
        self.assertFalse(self.game.use_medpack())
        self.assertEqual(self.game.medpacks, 1)
        self.game.player.hp = 50
        self.assertTrue(self.game.use_medpack())
        self.assertEqual((self.game.player.hp, self.game.medpacks), (90, 0))
        self.assertFalse(self.game.use_medpack())

    def test_restart_resets_equipment(self):
        fresh = Game()
        self.assertEqual((fresh.weapon_damage, fresh.armor, fresh.energy_regen,
                          fresh.medpacks), (30, False, 24, 0))
