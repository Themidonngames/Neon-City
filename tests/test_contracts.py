"""Contract logic regression tests, no graphics required."""

import unittest

from neon import world as w
from neon.contracts import BROKER, DEFENSE, DELIVERY, WAVES, Game
from neon.model import Input


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.game = Game()
        self.game.enemies = []

    def at(self, pos):
        self.game.player.x, self.game.player.y = pos

    def test_positions(self):
        for pos in (BROKER.pos, DEFENSE, DELIVERY, *WAVES):
            self.assertTrue(w.free(*pos, 16))
            self.assertTrue(w.route(w.START, pos))

    def test_board_and_courier_reward_once(self):
        self.at(BROKER.pos)
        self.assertTrue(self.game.interact_story())
        self.assertTrue(self.game.choose(1))
        self.assertEqual(self.game.contract, 'courier')
        self.at(DELIVERY)
        self.game.update(.05, Input())
        self.assertEqual(self.game.credits, 180)
        self.assertTrue(self.game.contract_results['courier'])
        self.assertFalse(self.game.start_contract('courier'))
        self.game.update(.05, Input())
        self.assertEqual(self.game.credits, 180)

    def test_timeout_and_no_parallel_contract(self):
        self.assertTrue(self.game.start_contract('courier'))
        self.assertFalse(self.game.start_contract('defense'))
        self.game.contract_time = .02
        self.game.update(.05, Input())
        self.assertFalse(self.game.contract_results['courier'])
        self.assertEqual(self.game.credits, 0)

    def test_dialogue_freezes_timer(self):
        self.game.start_contract('courier')
        self.at(BROKER.pos)
        self.game.interact_story()
        self.game.update(.05, Input())
        self.assertEqual(self.game.contract_time, 35)

    def test_defense_approach_waves_and_reward(self):
        self.game.start_contract('defense')
        self.game.update(.05, Input())
        self.assertEqual(self.game.contract_time, 30)
        self.at(DEFENSE)
        self.game.update(.05, Input())
        self.assertEqual(self.game.contract_wave, 1)
        for _ in range(600):
            self.game.enemies.clear()
            self.game.bullets.clear()
            self.game.update(.05, Input())
        self.assertEqual(self.game.contract_wave, 3)
        self.assertTrue(self.game.contract_results['defense'])
        self.assertEqual(self.game.credits, 240)

    def test_leave_zone_fails(self):
        self.game.start_contract('defense')
        self.at(DEFENSE)
        self.game.update(.05, Input())
        self.at(BROKER.pos)
        self.game.update(.05, Input())
        self.assertFalse(self.game.contract_results['defense'])
        self.assertEqual(self.game.credits, 0)
