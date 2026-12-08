"""Story and optional quests, independent of the renderer."""

from dataclasses import dataclass

from . import world as w
from .model import Game as CombatGame


@dataclass(frozen=True)
class NPC:
    name: str
    role: str
    pos: tuple
    color: tuple


ECHO = NPC('Эхо', 'НЕТРАННЕР', w.CONTACT, w.CYAN)
MIRA = NPC('Мира', 'УСТРОЙСТВА ПАМЯТИ', (145, 880), (102, 235, 169))
ZERO = NPC('Зеро', 'ИНФОРМАТОР', (1100, 910), w.PINK)
VIK = NPC('Вик', 'МЕХАНИК ДОКОВ', (235, 1760), w.GOLD)
NYX = NPC('Никс', 'ТОРГОВЕЦ', (2700, 2180), w.GREEN)
KIRA = NPC('Кира', 'ОРУЖЕЙНИК', (700, 880), w.GOLD)
SABLE = NPC('Сейбл', 'ПОДПОЛЬНЫЙ МЕДИК', (2600, 880), w.GREEN)
BOLT = NPC('Болт', 'КИБЕРИМПЛАНТЫ', (750, 2180), w.VIOLET)
MERCHANTS = (NYX, KIRA, SABLE, BOLT)
NPCS = (ECHO, MIRA, ZERO, VIK, *MERCHANTS)
RELAYS = ((520, 1540), (1520, 2380))
STASHES = ((1520, 660), (3470, 220), (520, 1980), (3470, 2380))
STASH_REWARD = 24
CACHE = (520, 1120)


@dataclass(frozen=True)
class Dialogue:
    speaker: NPC
    lines: tuple
    choices: tuple  # (label, action)


class Game(CombatGame):
    """Keep the combat simulation intact and add narrative interactions."""

    def __init__(self):
        super().__init__()
        self.dialogue = None
        self.medpacks = 0
        self.side_stage = 'available'
        self.side_reward = None
        self.echo_choice = None
        self.relay_stage = 'available'
        self.relays = set()
        self.stashes = set()
        self.visited = {0}
        self.notice = 'Подойди к Эхо у мотеля и нажми E для разговора.'

    def nearby(self):
        """Find one nearby interaction; never interact through a wall."""
        candidates = [(npc.pos, npc) for npc in NPCS]
        if self.side_stage == 'search':
            candidates.append((CACHE, 'cache'))
        if self.relay_stage == 'search':
            candidates.extend((pos, f'relay:{i}') for i, pos in enumerate(RELAYS)
                              if i not in self.relays)
        candidates.extend((pos, f'stash:{i}') for i, pos in enumerate(STASHES)
                          if i not in self.stashes)
        for pos, target in sorted(
            candidates, key=lambda item: w.distance(item[0], self.player.pos)
        ):
            if (w.distance(pos, self.player.pos) <= 58
                    and w.visible(pos, self.player.pos)):
                return target
        return None

    def interact_story(self):
        if self.status != 'playing' or self.dialogue:
            return False
        target = self.nearby()
        if target is None:
            return False
        self.events = []
        if target == 'cache':
            self.side_stage = 'return'
            self.notify('Модуль найден. Вернись к Мире у мотеля.')
            return True
        if isinstance(target, str) and target.startswith('relay:'):
            index = int(target.split(':')[1])
            self.relays.add(index)
            self.events.append('hack')
            self.burst(RELAYS[index], w.GOLD, 18)
            if len(self.relays) == len(RELAYS):
                self.relay_stage = 'return'
                self.notify('Оба ретранслятора включены. Вернись к Вику.')
            else:
                self.notify('Ретранслятор включён. Найди второй.')
            return True
        if isinstance(target, str) and target.startswith('stash:'):
            index = int(target.split(':')[1])
            self.stashes.add(index)
            self.reserve += STASH_REWARD
            self.credits += 30
            self.events.append('hack')
            self.notify('Тайник: +24 патрона, +30 кредитов.')
            return True
        if target == VIK:
            if self.relay_stage == 'available':
                self.dialogue = Dialogue(VIK, (
                    'Helix заглушила связь рабочих. Два ретранслятора обесточены.',
                    'Включи их в доках, пока патрули не заметили тебя.',
                    'Заплачу 180 кредитов и дам 36 патронов.',
                ), (('Восстановлю связь.', 'relay_accept'), ('Не сейчас.', 'close')))
            elif self.relay_stage == 'search':
                self.dialogue = Dialogue(VIK, (
                    f'Работает {len(self.relays)} из 2. Жёлтые метки на карте.',
                ), (('Понял.', 'close'),))
            elif self.relay_stage == 'return':
                self.dialogue = Dialogue(VIK, (
                    'Слышишь? Рабочие снова могут говорить друг с другом.',
                    'Держи обещанную награду.',
                ), (('Забрать награду.', 'relay_reward'),))
            else:
                self.dialogue = Dialogue(VIK, ('Связь держится. Спасибо, Рэйвен.',),
                                         (('Удачи.', 'close'),))
        elif target in (KIRA, SABLE, BOLT):
            self.open_shop(target)
        elif target == NYX:
            self.dialogue = Dialogue(NYX, (
                'На чёрном рынке нет вопросов. Только цены.',
                f'На твоём счёте: {self.credits} кредитов.',
                'Патроны или медицинские наниты?',
            ), (('36 патронов — 60 кредитов.', 'buy_ammo'),
                ('Лечение до 100 HP — 50 кредитов.', 'buy_heal'),
                ('До встречи.', 'close')))
        elif target == ECHO:
            if self.stage == 'contact':
                self.dialogue = Dialogue(ECHO, (
                    'Helix стирает память людей, которые слишком много знают.',
                    'Три узла сети хранят ключ к архиву. Взломай их.',
                    'После этого доставь данные к выходу на чёрном рынке.',
                ), (('Я помогу. Люди должны знать правду.', 'echo_truth'),
                    ('Я здесь ради денег. Принимаю работу.', 'echo_money'),
                    ('Мне нужно подготовиться.', 'close')))
            else:
                self.dialogue = Dialogue(ECHO, (
                    'Связь нестабильна. Следуй за метками на карте.',
                    'Не забудь: для взлома нужно удерживать E.',
                ), (('Понял.', 'close'),))
        elif target == MIRA:
            if self.side_stage == 'available':
                self.dialogue = Dialogue(MIRA, (
                    'В моём модуле — голос моей сестры. Helix забрала его.',
                    'Курьер спрятал модуль в южном переулке.',
                    'Верни его, Рэйвен. Я заплачу или поделюсь припасами.',
                ), (('Я найду модуль.', 'accept'),
                    ('Не сейчас.', 'close')))
            elif self.side_stage == 'search':
                self.dialogue = Dialogue(MIRA, (
                    'Ищи в южном переулке, западнее клиники SYNTH / MED.',
                    'Зелёный маркер на мини-карте укажет место.',
                ), (('Отправляюсь.', 'close'),))
            elif self.side_stage == 'return':
                self.dialogue = Dialogue(MIRA, (
                    'Это её голос... Спасибо, Рэйвен.',
                    'Как мне отплатить тебе?',
                ), (('150 кредитов.', 'reward_cash'),
                    ('36 патронов и лечение до 100 HP.', 'reward_supply')))
            else:
                self.dialogue = Dialogue(MIRA, (
                    'Теперь у меня снова есть часть прошлого. Спасибо.',
                ), (('Береги себя.', 'close'),))
        else:
            self.dialogue = Dialogue(ZERO, (
                'Дроны теряют тебя за стенами. Не стой на открытом месте.',
                'Helix собирает не только данные. Ищи правду в архиве.',
                ('Эхо говорила, что ты веришь в людей.'
                 if self.echo_choice == 'truth' else
                 'В этом городе даже доверие имеет цену.'),
            ), (('Спасибо за информацию.', 'close'),))
        return True

    def choose(self, index):
        if self.dialogue is None or not 0 <= index < len(self.dialogue.choices):
            return False
        action = self.dialogue.choices[index][1]
        self.dialogue = None
        self.events = []
        if action.startswith('echo_') and self.stage == 'contact':
            self.echo_choice = action.removeprefix('echo_')
            self.stage = 'hack'
            self.events.append('hack')
            self.notify('Эхо: Взломай три узла Helix. Удерживай E.')
        elif action == 'accept' and self.side_stage == 'available':
            self.side_stage = 'search'
            self.notify('Голоса прошлого: найди модуль в южном переулке.')
        elif action.startswith('reward_') and self.side_stage == 'return':
            self.side_reward = action.removeprefix('reward_')
            self.side_stage = 'complete'
            if self.side_reward == 'cash':
                self.credits += 150
            else:
                self.reserve += 36
                self.player.hp = 100
            self.events.append('heal' if self.side_reward == 'supply' else 'hack')
            self.notify('Голоса прошлого: задание выполнено.')
        elif action == 'relay_accept' and self.relay_stage == 'available':
            self.relay_stage = 'search'
            self.notify('Мёртвый эфир: включи два ретранслятора в доках.')
        elif action == 'relay_reward' and self.relay_stage == 'return':
            self.relay_stage = 'complete'
            self.credits += 180
            self.reserve += 36
            self.events.append('hack')
            self.notify('Мёртвый эфир: выполнено. +180 кредитов, +36 патронов.')
        elif action.startswith('shop_'):
            self.purchase(action)
        elif action == 'buy_ammo':
            if self.credits >= 60:
                self.credits -= 60
                self.reserve += 36
                self.events.append('hack')
                self.notify('Куплено: 36 патронов.')
            else:
                self.notify('Недостаточно кредитов.')
        elif action == 'buy_heal':
            if self.player.hp >= 100:
                self.notify('Здоровье уже полное.')
            elif self.credits >= 50:
                self.credits -= 50
                self.player.hp = 100
                self.events.append('heal')
                self.notify('Здоровье восстановлено.')
            else:
                self.notify('Недостаточно кредитов.')
        return True

    def open_shop(self, merchant):
        stock = {
            KIRA: (('Модификация MK-12: урон 45', 'shop_weapon', 160,
                    self.weapon_damage > 30),
                   ('24 патрона', 'shop_ammo', 35, False)),
            SABLE: (('Подкожная броня: урон по тебе 8', 'shop_armor', 140,
                     self.armor),
                    ('Переносной медпакет +40 HP', 'shop_medpack', 35, False)),
            BOLT: (('Имплант: восстановление энергии +50%', 'shop_implant',
                    180, self.energy_regen > 24),
                   ('Переносной медпакет +40 HP', 'shop_medpack', 35, False)),
        }[merchant]
        choices = tuple((f'{label} — {"установлено" if owned else str(price) + " CR"}', action)
                        for label, action, price, owned in stock)
        self.dialogue = Dialogue(merchant, (
            f'Баланс: {self.credits} CR. Покупки действуют до конца операции.',
            f'Урон: {self.weapon_damage} | Броня: {"да" if self.armor else "нет"} | '
            f'Медпакеты: {self.medpacks}',
            'Клавиша H использует медпакет вне диалога.',
        ), (*choices, ('Уйти.', 'close')))

    def purchase(self, action):
        prices = {'shop_weapon': 160, 'shop_ammo': 35, 'shop_armor': 140,
                  'shop_medpack': 35, 'shop_implant': 180}
        if action not in prices:
            return False
        owned = ((action == 'shop_weapon' and self.weapon_damage > 30)
                 or (action == 'shop_armor' and self.armor)
                 or (action == 'shop_implant' and self.energy_regen > 24))
        if owned:
            self.notify('Улучшение уже установлено.')
            return False
        if self.credits < prices[action]:
            self.notify('Недостаточно кредитов.')
            return False
        self.credits -= prices[action]
        if action == 'shop_weapon':
            self.weapon_damage = 45
        elif action == 'shop_ammo':
            self.reserve += 24
        elif action == 'shop_armor':
            self.armor = True
        elif action == 'shop_implant':
            self.energy_regen = 36
        elif action == 'shop_medpack':
            self.medpacks += 1
        self.events.append('hack')
        self.notify('Покупка совершена.')
        return True

    def use_medpack(self):
        if self.status != 'playing' or self.dialogue is not None:
            return False
        self.events = []
        if not self.medpacks or self.player.hp >= 100:
            self.notify('Нет медпакетов или здоровье уже полное.')
            return False
        self.medpacks -= 1
        self.player.hp = min(100, self.player.hp + 40)
        self.events.append('heal')
        self.notify('Медпакет использован: до +40 HP.')
        return True

    def close_dialogue(self):
        self.dialogue = None
        self.events = []

    def update(self, dt, controls):
        if self.dialogue is not None:
            self.events = []
            return
        super().update(dt, controls)
        district_id = int(self.player.x >= 1920) + 2 * int(self.player.y >= 1280)
        if district_id not in self.visited:
            self.visited.add(district_id)
            self.notify(f'Новый район: {w.DISTRICTS[district_id][0]}.')

    def _mission(self, dt, interact):
        # Contact now requires an explicit dialogue choice, not held E.
        if self.stage != 'contact':
            super()._mission(dt, interact)

    def side_target(self):
        if self.side_stage == 'search':
            return CACHE
        if self.side_stage == 'return':
            return MIRA.pos
        return None

    def relay_targets(self):
        if self.relay_stage == 'search':
            return [pos for i, pos in enumerate(RELAYS) if i not in self.relays]
        if self.relay_stage == 'return':
            return [VIK.pos]
        return []
