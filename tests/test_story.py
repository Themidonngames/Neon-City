"""Story tests, including the playable subclass and full mission."""

import unittest

from neon import world as w
from neon.model import Input
from neon.story import CACHE, ECHO, MIRA, NPCS, ZERO, Game


class StoryTests(unittest.TestCase):
    def setUp(self):
        self.game = Game()
        self.game.enemies = []

    def at(self, pos):
        self.game.player.x, self.game.player.y = pos

    def talk(self, npc):
        self.at(npc.pos)
        self.assertTrue(self.game.interact_story())
        self.assertEqual(self.game.dialogue.speaker, npc)

    def test_positions(self):
        for pos in [npc.pos for npc in NPCS] + [CACHE]:
            self.assertTrue(w.free(*pos, 16))
            path = w.route(w.START, pos)
            self.assertTrue(path)
            self.assertLess(w.distance(path[-1], pos), 60)

    def test_out_of_range(self):
        self.assertFalse(self.game.interact_story())

    def test_dialogue_freezes_game(self):
        self.talk(ECHO)
        before = self.game.player.pos, self.game.time, self.game.ammo
        self.game.update(.05, Input(dx=1, shoot=True))
        self.assertEqual(before, (self.game.player.pos, self.game.time,
                                  self.game.ammo))
        self.game.close_dialogue()
        self.assertIsNone(self.game.dialogue)
        self.assertEqual(self.game.stage, 'contact')

    def test_contact_requires_choice(self):
        self.at(ECHO.pos)
        self.game.update(.05, Input(interact=True))
        self.assertEqual(self.game.stage, 'contact')
        self.talk(ECHO)
        self.assertFalse(self.game.choose(99))
        self.game.choose(2)
        self.assertEqual(self.game.stage, 'contact')
        self.talk(ECHO)
        self.game.choose(0)
        self.assertEqual(self.game.stage, 'hack')
        self.assertEqual(self.game.echo_choice, 'truth')
        self.talk(ZERO)
        self.assertIn('веришь в людей', self.game.dialogue.lines[-1])

    def test_complete_primary_mission(self):
        self.talk(ECHO)
        self.game.choose(1)
        for pos in w.TERMINALS:
            self.at(pos)
            for _ in range(32):
                self.game.update(.05, Input(interact=True))
        self.assertEqual(self.game.stage, 'escape')
        self.game.enemies = []
        self.at(w.EXTRACTION)
        self.game.update(.05, Input(interact=True))
        self.assertEqual(self.game.status, 'won')
        self.assertEqual(self.game.credits, 550)

    def recover(self):
        self.at(CACHE)
        self.assertFalse(self.game.interact_story())
        self.talk(MIRA)
        self.game.choose(0)
        self.assertEqual(self.game.side_target(), CACHE)
        self.at(CACHE)
        self.assertTrue(self.game.interact_story())
        self.assertEqual(self.game.side_target(), MIRA.pos)
        self.assertFalse(self.game.interact_story())
        self.talk(MIRA)

    def test_cash_reward_once(self):
        self.recover()
        self.game.choose(0)
        self.assertEqual(self.game.credits, 150)
        self.assertIsNone(self.game.side_target())
        self.talk(MIRA)
        self.game.choose(0)
        self.assertEqual(self.game.credits, 150)

    def test_supply_reward(self):
        self.recover()
        self.game.player.hp = 25
        self.game.choose(1)
        self.assertEqual(self.game.reserve, 120)
        self.assertEqual(self.game.player.hp, 100)
        self.assertEqual(self.game.credits, 0)
        self.assertEqual(self.game.side_stage, 'complete')

    def test_refusal_and_restart(self):
        self.talk(MIRA)
        self.game.choose(1)
        self.assertEqual(self.game.side_stage, 'available')
        self.recover()
        self.game.close_dialogue()
        self.talk(MIRA)
        self.game.choose(0)
        new = Game()
        self.assertEqual(new.side_stage, 'available')
        self.assertEqual(new.credits, 0)
        self.assertIsNone(new.echo_choice)


if __name__ == '__main__':
    unittest.main()
