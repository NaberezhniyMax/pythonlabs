"""Елементи поля: стіни, барикади, предмети, куля, гравець, вороги."""

from typing import TYPE_CHECKING, Any

from . import config
from .behaviors import Behavior, mixed_behavior
from .exceptions import InvalidMoveError
from .geometry import Direction, Point
from .mixins import Collectable, Dangerous, Mortal, Movable

if TYPE_CHECKING:
    from .engine import Game


class GameObject:
    """Спільний предок усього, що є на полі.

    Базова поведінка:
      * passable — чи можна ступити в клітинку;
      * on_player_touch — реакція на гравця (за замовчуванням нічого);
      * on_bullet_hit — реакція на кулю: True, якщо куля зупинилась.
    Нащадки перевизначають це, тож ніде немає перевірок «а який це тип».
    """

    symbol: str = "?"
    passable: bool = True

    _registry: dict[str, type["GameObject"]] = {}     # імʼя класу -> клас (заповнюється автоматично)
    _instances: int = 0     # лічильник створених обʼєктів (свій у кожного класу)

    def __init_subclass__(cls, **kwargs: Any) -> None:
        super().__init_subclass__(**kwargs)
        cls._instances = 0
        GameObject._registry[cls.__name__.lower()] = cls

    def __init__(self, position: Point) -> None:
        self.position = position
        type(self)._instances += 1

    # --- властивості ------------------------------------------------------

    @property
    def position(self) -> Point:
        return self._position

    @position.setter
    def position(self, value: Point) -> None:
        if not isinstance(value, Point):
            raise TypeError("position має бути Point")
        self._position = value

    # --- класові методи ---------------------------------------------------

    @classmethod
    def registry(cls) -> dict[str, type["GameObject"]]:
        """Усі відомі типи елементів: {'wall': Wall, ...}."""
        return dict(GameObject._registry)

    @classmethod
    def by_symbol(cls) -> dict[str, type["GameObject"]]:
        """Символ на карті рівня -> клас: {'#': Barricade, ...}."""
        return {
            kind.symbol: kind
            for kind in GameObject._registry.values()
            if kind.symbol != "?"
        }

    @classmethod
    def create(cls, kind: str, position: Point, **kwargs: Any) -> "GameObject":
        """Фабрика: GameObject.create('wall', Point(0, 0))."""
        return GameObject._registry[kind.lower()](position, **kwargs)

    @classmethod
    def created(cls) -> int:
        """Скільки обʼєктів саме цього класу створено."""
        return cls._instances

    # --- поведінка (перевизначається в нащадках) --------------------------

    def on_player_touch(self, game: "Game", player: "Player") -> None:
        """Гравець ступає в клітинку або вперся в обʼєкт."""

    def on_bullet_hit(self, game: "Game", bullet: "Bullet") -> bool:
        """Куля намагається увійти. True — куля зникає."""
        return not self.passable

    # --- системні методи --------------------------------------------------

    def __str__(self) -> str:
        return self.symbol

    def __repr__(self) -> str:
        return f"{type(self).__name__}({self._position!r})"


class Floor(GameObject):
    symbol = config.EMPTY_SYMBOL


class Wall(GameObject):
    symbol = config.WALL
    passable = False


class Barricade(Mortal, GameObject):
    """Перешкода, яку можна зруйнувати кулями."""

    symbol = config.BARRICADE
    passable = False

    def __init__(
        self, position: Point, health: int = config.BARRICADE_HEALTH
    ) -> None:
        super().__init__(position=position, health=health)

    def on_bullet_hit(self, game: "Game", bullet: "Bullet") -> bool:
        bullet.hit(self)
        if not self.is_alive:
            game.field.clear(self.position)
            game.emit("Барикаду зруйновано")
        return True


# ---------------------------------------------------------------------------
# Предмети, які підбирає гравець
# ---------------------------------------------------------------------------

class Pickup(Collectable, GameObject):
    """Базовий предмет: нащадки перевизначають apply(), підбір прибирає його з поля."""

    default_value: int = 1

    def __init__(self, position: Point, value: int | None = None) -> None:
        super().__init__(
            position=position,
            value=self.default_value if value is None else value,
        )

    def apply(self, game: "Game", player: "Player") -> None:
        raise NotImplementedError

    def on_player_touch(self, game: "Game", player: "Player") -> None:
        self.apply(game, player)
        game.field.clear(self.position)


class Prize(Pickup):
    """Приз: очки."""

    symbol = config.PRIZE
    default_value = config.PRIZE_VALUE

    def apply(self, game: "Game", player: "Player") -> None:
        player.score += self.value
        game.emit(f"Приз підібрано: +{self.value} очок")


class InstantShotBonus(Pickup):
    """Миттєві постріли: куля долітає до цілі за той самий хід."""

    symbol = config.INSTANT
    default_value = config.INSTANT_SHOT_CHARGES

    def apply(self, game: "Game", player: "Player") -> None:
        player.add_instant_charges(self.value)
        game.emit(f"Миттєві постріли: +{self.value}")


class FreezeBonus(Pickup):
    """Заморожує всіх ворогів на кілька ходів."""

    symbol = config.FREEZE
    default_value = config.FREEZE_TURNS

    def apply(self, game: "Game", player: "Player") -> None:
        game.freeze_enemies(self.value)
        game.emit(f"Вороги заморожені на {self.value} ходів")


class ImmortalityBonus(Pickup):
    """Гравець не отримує шкоди кілька ходів."""

    symbol = config.SHIELD
    default_value = config.IMMORTAL_TURNS

    def apply(self, game: "Game", player: "Player") -> None:
        player.make_immortal(self.value)
        game.emit(f"Безсмертя на {self.value} ходів")


# ---------------------------------------------------------------------------
# Рухомі обʼєкти
# ---------------------------------------------------------------------------

class Bullet(Movable, Dangerous, GameObject):
    symbol = config.BULLET

    def __init__(self, position: Point, direction: Point, damage: int = 1) -> None:
        super().__init__(position=position, damage=damage)
        self.direction = direction

    def advance(self, game: "Game") -> bool:
        """Один крок кулі. True — летить далі, False — зникла."""
        target = self.position + self.direction
        if target not in game.field:
            return False
        for obj in game.objects_at(target):
            if obj.on_bullet_hit(game, self):
                return False
        self.move_to(target)
        return True


class Player(Mortal, Movable, GameObject):
    symbol = config.PLAYER
    passable = False

    def __init__(self, position: Point, health: int = config.PLAYER_HEALTH) -> None:
        super().__init__(position=position, health=health)
        self._score = 0
        self._direction = Direction.RIGHT
        self._immortal_turns = 0
        self._instant_charges = 0

    @property
    def score(self) -> int:
        return self._score

    @score.setter
    def score(self, value: int) -> None:
        if not isinstance(value, int) or value < 0:
            raise ValueError("score має бути цілим числом ≥ 0")
        self._score = value

    @property
    def direction(self) -> Point:
        return self._direction

    @direction.setter
    def direction(self, value: Point) -> None:
        if value not in Direction.ALL:
            raise InvalidMoveError("direction має бути одним із Direction.ALL")
        self._direction = value

    # --- бонуси -----------------------------------------------------------

    @property
    def is_immortal(self) -> bool:
        return self._immortal_turns > 0

    @property
    def immortal_turns(self) -> int:
        return self._immortal_turns

    @property
    def instant_charges(self) -> int:
        return self._instant_charges

    def make_immortal(self, turns: int) -> None:
        self._immortal_turns = max(self._immortal_turns, turns)

    def add_instant_charges(self, count: int) -> None:
        self._instant_charges += count

    def use_instant_charge(self) -> bool:
        """Витрачає заряд, якщо він є. True — наступний постріл миттєвий."""
        if self._instant_charges > 0:
            self._instant_charges -= 1
            return True
        return False

    def tick(self) -> None:
        """Кінець ходу: бонуси з таймером добігають кінця."""
        if self._immortal_turns > 0:
            self._immortal_turns -= 1

    def take_damage(self, amount: int) -> int:
        if self.is_immortal:
            return 0
        return super().take_damage(amount)

    def on_bullet_hit(self, game: "Game", bullet: "Bullet") -> bool:
        return False  # власні кулі гравця в нього не влучають


class Enemy(Mortal, Dangerous, Movable, GameObject):
    symbol = config.ENEMY
    passable = False
    randomness: float = config.ENEMY_RANDOMNESS
    kill_score: int = config.ENEMY_KILL_SCORE

    def __init__(self, position: Point, health: int = config.ENEMY_HEALTH,
                 damage: int = config.ENEMY_DAMAGE,
                 behavior: Behavior | None = None) -> None:
        super().__init__(position=position, health=health, damage=damage)
        # поведінка — функція вибору кроку (фабрика замикань з behaviors.py)
        self._behavior = behavior or mixed_behavior(self.randomness)

    def on_player_touch(self, game: "Game", player: "Player") -> None:
        dealt = self.hit(player)
        if dealt:
            game.emit(f"Ти врізався у ворога: -{dealt} HP")
        else:
            game.emit("Ти врізався у ворога, але невразливий")

    def on_bullet_hit(self, game: "Game", bullet: "Bullet") -> bool:
        bullet.hit(self)
        if not self.is_alive:
            game.player.score += self.kill_score
            game.emit(f"Ворога знищено: +{self.kill_score} очок")
        return True

    def act(self, game: "Game") -> None:
        """Хід ворога: крок або атака, якщо вибрав клітинку гравця."""
        occupied = {e.position for e in game.enemies if e is not self}
        candidates = [
            point
            for point in game.field.passable_neighbors(self.position)
            if point not in occupied
        ]
        if not candidates:
            return

        player_position = game.player.position
        target = self._behavior(game.rng, candidates, player_position)

        if target == player_position:
            dealt = self.hit(game.player)
            if dealt:
                game.emit(f"Ворог атакує: -{dealt} HP")
            else:
                game.emit("Ворог атакує, але ти невразливий")
        else:
            self.move_to(target)
