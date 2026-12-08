"""Optional combat and courier contracts."""

from . import world as w
from .model import Actor
from .story import Dialogue, Game as StoryGame, NPC

BROKER = NPC('Фикс', 'КОНТРАКТЫ', (900, 880), w.VIOLET)
DEFENSE = (900, 440)
DELIVERY = (2600, 440)
WAVES = ((520, 440), (1080, 440), (1280, 440))
REWARDS = {'defense': 240, 'courier': 180}
LABELS = {'defense': 'Оборона', 'courier': 'Курьер'}


class Game(StoryGame):
    """Keep the old story and offer two optional, single-attempt jobs."""

    def __init__(self):
        super().__init__()
        self.contract = None
        self.contract_phase = None
        self.contract_time = 0.0
        self.contract_results = {}
        self.contract_wave = 0

    def nearby(self):
        if (w.distance(self.player.pos, BROKER.pos) <= 58
                and w.visible(self.player.pos, BROKER.pos)):
            return BROKER
        return super().nearby()

    def interact_story(self):
        if self.status != 'playing' or self.dialogue is not None:
            return False
        if self.nearby() != BROKER:
            return super().interact_story()
        self.events = []
        if self.contract:
            self.dialogue = Dialogue(BROKER, (
                'Сначала закончи действующий контракт.',
                'Заказ отмечен на карте TAB.',
            ), (('Понял.', 'close'),))
            return True
        choices = []
        for kind, label in (('defense', 'Оборона: 30 сек. — 240 CR'),
                            ('courier', 'Доставка: 35 сек. — 180 CR')):
            if kind not in self.contract_results:
                choices.append((label, 'contract:' + kind))
        choices.append(('Уйти.', 'close'))
        self.dialogue = Dialogue(BROKER, (
            'Оборона: удержи отмеченную зону под атаками дронов.',
            'Курьер: доставь пакет в корпоративный квартал за 35 секунд.',
            'Каждый заказ можно выполнить один раз за операцию.',
        ), tuple(choices))
        return True

    def choose(self, index):
        if self.dialogue is not None and 0 <= index < len(self.dialogue.choices):
            action = self.dialogue.choices[index][1]
            if action.startswith('contract:'):
                kind = action.split(':', 1)[1]
                self.close_dialogue()
                return self.start_contract(kind)
        return super().choose(index)

    def start_contract(self, kind):
        if (self.status != 'playing' or self.contract is not None
                or kind not in REWARDS or kind in self.contract_results):
            return False
        self.contract = kind
        self.contract_phase = 'approach' if kind == 'defense' else 'active'
        self.contract_time = 30.0 if kind == 'defense' else 35.0
        self.contract_wave = 0
        self.notify('Контракт принят. Следуй к фиолетовой метке.')
        return True

    def contract_target(self):
        return {'defense': DEFENSE, 'courier': DELIVERY}.get(self.contract)

    def finish_contract(self, success):
        kind = self.contract
        if kind is None:
            return
        self.contract_results[kind] = success
        if success:
            self.credits += REWARDS[kind]
            self.events.append('hack')
            self.notify(f'{LABELS[kind]}: выполнено! +{REWARDS[kind]} CR.')
        else:
            self.notify(f'{LABELS[kind]}: контракт провален.')
        self.contract = None
        self.contract_phase = None
        self.contract_time = 0.0

    def update(self, dt, controls):
        if self.dialogue is not None or self.status != 'playing':
            return super().update(dt, controls)
        super().update(dt, controls)
        if self.status != 'playing' or not self.contract:
            return
        dt = max(0.0, min(dt, .05))
        distance = w.distance(self.player.pos, self.contract_target())
        if self.contract == 'courier':
            self.contract_time = max(0.0, self.contract_time - dt)
            if self.contract_time <= 1e-8:
                self.finish_contract(False)
            elif distance <= 45:
                self.finish_contract(True)
            return
        if self.contract_phase == 'approach':
            if distance > 75:
                return
            self.contract_phase = 'active'
            self.notify('Оборона началась. Не покидай зону 230 px!')
        if distance > 230:
            self.finish_contract(False)
            return
        while (self.contract_wave < len(WAVES)
               and self.contract_time <= 30 - 10 * self.contract_wave):
            pos = WAVES[self.contract_wave]
            self.enemies.append(Actor(*pos, 60, home=pos, alert=6, cooldown=.7))
            self.contract_wave += 1
        self.contract_time = max(0.0, self.contract_time - dt)
        if self.contract_time <= 1e-8:
            self.finish_contract(True)
