"""Гра «Танчики» на класах.

Структура файлу:
  1. Двіжок (Point, GameObject та нащадки, Field, Level, Game) —
     нічого не друкує й не читає з клавіатури.
  2. Рекорди (RecordStore) — JSON-файл.
  3. Консольний інтерфейс (ConsoleView) — єдине місце з print() та input().
  4. Застосунок (App): головне меню, вибір рівня, пауза, цикл гри.
"""

import json
import random
import time
from functools import total_ordering
from pathlib import Path

import config


# ===========================================================================
# 1. ДВІЖОК
# ===========================================================================

# ---------------------------------------------------------------------------
# Координати й напрямки
# ---------------------------------------------------------------------------

@total_ordering
class Point:
    """Незмінна координата на полі.

    Через незмінність її можна класти в множини та ключі словників
    (__eq__ + __hash__). Порівняння (__lt__) — «по рядках»: спочатку y, потім x.
    """

    __slots__ = ("_x", "_y")

    def __init__(self, x, y):
        self._x = x
        self._y = y

    @property
    def x(self):
        return self._x

    @property
    def y(self):
        return self._y

    @staticmethod
    def manhattan(a, b):
        """Відстань по клітинках без діагоналей."""
        return abs(a.x - b.x) + abs(a.y - b.y)

    def distance_to(self, other):
        return Point.manhattan(self, other)

    def __add__(self, other):
        if not isinstance(other, Point):
            return NotImplemented
        return Point(self._x + other._x, self._y + other._y)

    def __eq__(self, other):
        if not isinstance(other, Point):
            return NotImplemented
        return (self._x, self._y) == (other._x, other._y)

    def __lt__(self, other):
        if not isinstance(other, Point):
            return NotImplemented
        return (self._y, self._x) < (other._y, other._x)

    def __hash__(self):
        return hash((self._x, self._y))

    def __iter__(self):
        # дозволяє розпаковку: x, y = point  або  x, _ = point
        yield self._x
        yield self._y

    def __repr__(self):
        return f"Point({self._x}, {self._y})"


class Direction:
    """Чотири напрямки руху (це теж Point, але як зсув)."""

    UP = Point(0, -1)
    DOWN = Point(0, 1)
    LEFT = Point(-1, 0)
    RIGHT = Point(1, 0)
    ALL = (UP, DOWN, LEFT, RIGHT)

    _BY_COMMAND = {"w": UP, "s": DOWN, "a": LEFT, "d": RIGHT}

    @classmethod
    def from_command(cls, command):
        """'w'/'a'/'s'/'d' -> напрямок, будь-що інше -> None."""
        return cls._BY_COMMAND.get(command)


# ---------------------------------------------------------------------------
# Міксини поведінки (кожен відповідає за одну здатність)
# ---------------------------------------------------------------------------

class Mortal:
    """Має здоровʼя й може загинути."""

    def __init__(self, *, health=1, **kwargs):
        super().__init__(**kwargs)
        if health < 1:
            raise ValueError("Початкове здоровʼя має бути не менше 1")
        self._max_health = health
        self._health = health

    @property
    def health(self):
        return self._health

    @health.setter
    def health(self, value):
        if not isinstance(value, int):
            raise TypeError("health має бути цілим числом")
        if value < 0:
            raise ValueError("health не може бути відʼємним")
        self._health = min(value, self._max_health)

    @property
    def max_health(self):
        return self._max_health

    @property
    def is_alive(self):
        return self._health > 0

    def take_damage(self, amount):
        """Віднімає здоровʼя. Повертає, скільки шкоди реально завдано."""
        before = self._health
        self.health = max(0, before - amount)
        return before - self._health


class Dangerous:
    """Вміє завдавати шкоди."""

    def __init__(self, *, damage=1, **kwargs):
        super().__init__(**kwargs)
        self._damage = damage

    @property
    def damage(self):
        return self._damage

    def hit(self, target):
        """Б'є ціль. Повертає реально завдану шкоду (0, якщо ціль невразлива)."""
        return target.take_damage(self._damage)


class Movable:
    """Вміє переміщатися (потребує атрибута position від GameObject)."""

    def move_to(self, point):
        self.position = point


class Collectable:
    """Предмет, який можна підібрати; value — його «сила» (очки, заряди, ходи)."""

    def __init__(self, *, value=1, **kwargs):
        super().__init__(**kwargs)
        self._value = value

    @property
    def value(self):
        return self._value

    def __lt__(self, other):
        if not isinstance(other, Collectable):
            return NotImplemented
        return self._value < other._value


# ---------------------------------------------------------------------------
# Базовий клас і елементи поля
# ---------------------------------------------------------------------------

class GameObject:
    """Спільний предок усього, що є на полі.

    Базова поведінка:
      * passable — чи можна ступити в клітинку;
      * on_player_touch — реакція на гравця (за замовчуванням нічого);
      * on_bullet_hit — реакція на кулю: True, якщо куля зупинилась.
    Нащадки перевизначають це, тож ніде немає перевірок «а який це тип».
    """

    symbol = "?"
    passable = True

    _registry = {}     # імʼя класу -> клас (заповнюється автоматично)
    _instances = 0     # лічильник створених обʼєктів (свій у кожного класу)

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        cls._instances = 0
        GameObject._registry[cls.__name__.lower()] = cls

    def __init__(self, position):
        self.position = position
        type(self)._instances += 1

    # --- властивості ------------------------------------------------------

    @property
    def position(self):
        return self._position

    @position.setter
    def position(self, value):
        if not isinstance(value, Point):
            raise TypeError("position має бути Point")
        self._position = value

    # --- класові методи ---------------------------------------------------

    @classmethod
    def registry(cls):
        """Усі відомі типи елементів: {'wall': Wall, ...}."""
        return dict(GameObject._registry)

    @classmethod
    def by_symbol(cls):
        """Символ на карті рівня -> клас: {'#': Barricade, ...}."""
        return {
            kind.symbol: kind
            for kind in GameObject._registry.values()
            if kind.symbol != "?"
        }

    @classmethod
    def create(cls, kind, position, **kwargs):
        """Фабрика: GameObject.create('wall', Point(0, 0))."""
        return GameObject._registry[kind.lower()](position, **kwargs)

    @classmethod
    def created(cls):
        """Скільки обʼєктів саме цього класу створено."""
        return cls._instances

    # --- поведінка (перевизначається в нащадках) --------------------------

    def on_player_touch(self, game, player):
        """Гравець ступає в клітинку або вперся в обʼєкт."""

    def on_bullet_hit(self, game, bullet):
        """Куля намагається увійти. True — куля зникає."""
        return not self.passable

    # --- системні методи --------------------------------------------------

    def __str__(self):
        return self.symbol

    def __repr__(self):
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

    def __init__(self, position, health=config.BARRICADE_HEALTH):
        super().__init__(position=position, health=health)

    def on_bullet_hit(self, game, bullet):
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

    default_value = 1

    def __init__(self, position, value=None):
        super().__init__(
            position=position,
            value=self.default_value if value is None else value,
        )

    def apply(self, game, player):
        raise NotImplementedError

    def on_player_touch(self, game, player):
        self.apply(game, player)
        game.field.clear(self.position)


class Prize(Pickup):
    """Приз: очки."""

    symbol = config.PRIZE
    default_value = config.PRIZE_VALUE

    def apply(self, game, player):
        player.score += self.value
        game.emit(f"Приз підібрано: +{self.value} очок")


class InstantShotBonus(Pickup):
    """Миттєві постріли: куля долітає до цілі за той самий хід."""

    symbol = config.INSTANT
    default_value = config.INSTANT_SHOT_CHARGES

    def apply(self, game, player):
        player.add_instant_charges(self.value)
        game.emit(f"Миттєві постріли: +{self.value}")


class FreezeBonus(Pickup):
    """Заморожує всіх ворогів на кілька ходів."""

    symbol = config.FREEZE
    default_value = config.FREEZE_TURNS

    def apply(self, game, player):
        game.freeze_enemies(self.value)
        game.emit(f"Вороги заморожені на {self.value} ходів")


class ImmortalityBonus(Pickup):
    """Гравець не отримує шкоди кілька ходів."""

    symbol = config.SHIELD
    default_value = config.IMMORTAL_TURNS

    def apply(self, game, player):
        player.make_immortal(self.value)
        game.emit(f"Безсмертя на {self.value} ходів")


# ---------------------------------------------------------------------------
# Рухомі обʼєкти
# ---------------------------------------------------------------------------

class Bullet(Movable, Dangerous, GameObject):
    symbol = config.BULLET

    def __init__(self, position, direction, damage=1):
        super().__init__(position=position, damage=damage)
        self.direction = direction

    def advance(self, game):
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

    def __init__(self, position, health=config.PLAYER_HEALTH):
        super().__init__(position=position, health=health)
        self._score = 0
        self._direction = Direction.RIGHT
        self._immortal_turns = 0
        self._instant_charges = 0

    @property
    def score(self):
        return self._score

    @score.setter
    def score(self, value):
        if not isinstance(value, int) or value < 0:
            raise ValueError("score має бути цілим числом ≥ 0")
        self._score = value

    @property
    def direction(self):
        return self._direction

    @direction.setter
    def direction(self, value):
        if value not in Direction.ALL:
            raise ValueError("direction має бути одним із Direction.ALL")
        self._direction = value

    # --- бонуси -----------------------------------------------------------

    @property
    def is_immortal(self):
        return self._immortal_turns > 0

    @property
    def immortal_turns(self):
        return self._immortal_turns

    @property
    def instant_charges(self):
        return self._instant_charges

    def make_immortal(self, turns):
        self._immortal_turns = max(self._immortal_turns, turns)

    def add_instant_charges(self, count):
        self._instant_charges += count

    def use_instant_charge(self):
        """Витрачає заряд, якщо він є. True — наступний постріл миттєвий."""
        if self._instant_charges > 0:
            self._instant_charges -= 1
            return True
        return False

    def tick(self):
        """Кінець ходу: бонуси з таймером добігають кінця."""
        if self._immortal_turns > 0:
            self._immortal_turns -= 1

    def take_damage(self, amount):
        if self.is_immortal:
            return 0
        return super().take_damage(amount)

    def on_bullet_hit(self, game, bullet):
        return False  # власні кулі гравця в нього не влучають


class Enemy(Mortal, Dangerous, Movable, GameObject):
    symbol = config.ENEMY
    passable = False
    randomness = config.ENEMY_RANDOMNESS
    kill_score = config.ENEMY_KILL_SCORE

    def __init__(self, position, health=config.ENEMY_HEALTH,
                 damage=config.ENEMY_DAMAGE):
        super().__init__(position=position, health=health, damage=damage)

    def on_player_touch(self, game, player):
        dealt = self.hit(player)
        if dealt:
            game.emit(f"Ти врізався у ворога: -{dealt} HP")
        else:
            game.emit("Ти врізався у ворога, але невразливий")

    def on_bullet_hit(self, game, bullet):
        bullet.hit(self)
        if not self.is_alive:
            game.player.score += self.kill_score
            game.emit(f"Ворога знищено: +{self.kill_score} очок")
        return True

    def act(self, game):
        """Хід ворога: крок або атака, якщо вибрав клітинку гравця."""
        occupied = {e.position for e in game.enemies if e is not self}
        candidates = []
        for direction in Direction.ALL:
            point = self.position + direction
            if point not in game.field or not game.field[point].passable:
                continue
            if point in occupied:
                continue
            candidates.append(point)

        if not candidates:
            return

        player_position = game.player.position
        if game.rng.random() < self.randomness:
            target = game.rng.choice(candidates)
        else:
            best = min(p.distance_to(player_position) for p in candidates)
            target = game.rng.choice(
                [p for p in candidates if p.distance_to(player_position) == best]
            )

        if target == player_position:
            dealt = self.hit(game.player)
            if dealt:
                game.emit(f"Ворог атакує: -{dealt} HP")
            else:
                game.emit("Ворог атакує, але ти невразливий")
        else:
            self.move_to(target)


# ---------------------------------------------------------------------------
# Поле
# ---------------------------------------------------------------------------

class Field:
    """Сітка статичних клітинок (стіни, барикади, підлога, предмети)."""

    def __init__(self, width, height):
        if width < 3 or height < 3:
            raise ValueError("Поле має бути не менше 3×3")
        self._width = width
        self._height = height
        self._cells = []
        for y in range(height):
            row = []
            for x in range(width):
                point = Point(x, y)
                border = x in (0, width - 1) or y in (0, height - 1)
                row.append(Wall(point) if border else Floor(point))
            self._cells.append(row)

    @property
    def width(self):
        return self._width

    @property
    def height(self):
        return self._height

    def clear(self, point):
        """Замінює клітинку на порожню підлогу."""
        self[point] = Floor(point)

    def __len__(self):
        return self._width * self._height

    def __iter__(self):
        for row in self._cells:
            yield from row

    def __contains__(self, point):
        return (
            isinstance(point, Point)
            and 0 <= point.x < self._width
            and 0 <= point.y < self._height
        )

    def __getitem__(self, point):
        if point not in self:
            raise IndexError(f"{point!r} поза полем")
        return self._cells[point.y][point.x]

    def __setitem__(self, point, cell):
        if point not in self:
            raise IndexError(f"{point!r} поза полем")
        if cell.position != point:
            raise ValueError("Позиція клітинки не збігається з ключем")
        self._cells[point.y][point.x] = cell

    def __str__(self):
        return "\n".join(
            "".join(str(cell) for cell in row) for row in self._cells
        )

    def __repr__(self):
        return f"Field({self._width}x{self._height})"


# ---------------------------------------------------------------------------
# Рівень
# ---------------------------------------------------------------------------

class Level:
    """Рівень: назва й карта з тексту (див. LEVELS у config.py).

    Карта перевіряється при створенні: однакова ширина рядків, відомі символи,
    стіни по периметру, один гравець і хоча б один ворог.
    """

    def __init__(self, name, rows):
        self._name = name
        self._rows = tuple(rows)
        self._validate()

    @classmethod
    def load_all(cls):
        """Усі рівні з config.LEVELS."""
        return [cls(**data) for data in config.LEVELS]

    @property
    def name(self):
        return self._name

    @property
    def rows(self):
        return self._rows

    @property
    def width(self):
        return len(self._rows[0])

    @property
    def height(self):
        return len(self._rows)

    def _validate(self):
        rows = self._rows
        if not rows:
            raise ValueError(f"Рівень «{self._name}» порожній")

        known = set(GameObject.by_symbol()) - {config.BULLET}
        width = len(rows[0])
        for y, row in enumerate(rows, start=1):
            if len(row) != width:
                raise ValueError(
                    f"«{self._name}», рядок {y}: ширина {len(row)}, потрібно {width}"
                )
            for x, char in enumerate(row, start=1):
                if char not in known:
                    raise ValueError(
                        f"«{self._name}», рядок {y}, колонка {x}: "
                        f"невідомий символ {char!r}"
                    )
            if row[0] != config.WALL or row[-1] != config.WALL:
                raise ValueError(f"«{self._name}», рядок {y}: немає стіни збоку")

        if set(rows[0]) != {config.WALL} or set(rows[-1]) != {config.WALL}:
            raise ValueError(f"«{self._name}»: верх і низ мають бути зі стін")

        text = "".join(rows)
        if text.count(config.PLAYER) != 1:
            raise ValueError(f"«{self._name}»: має бути рівно один гравець")
        if text.count(config.ENEMY) < 1:
            raise ValueError(f"«{self._name}»: потрібен хоча б один ворог")

    def __repr__(self):
        return f"Level({self._name!r}, {self.width}x{self.height})"


# ---------------------------------------------------------------------------
# Гра
# ---------------------------------------------------------------------------

class Game:
    """Стан і правила гри. Нічого не друкує: повідомлення лежать у подіях."""

    def __init__(self, field, player, enemies=(), seed=None, clock=time.monotonic):
        self._field = field
        self._player = player
        self._enemies = []
        self._bullets = []
        self._events = []
        self._turn = 0
        self._freeze_turns = 0
        self.__rng = random.Random(seed)   # приватний (name mangling)

        # годинник: ідеться, лише поки гра триває й не на паузі
        self._clock = clock
        self._elapsed = 0.0
        self._started = 0.0
        self._running = False
        self._paused = False
        self._start_clock()

        # відкидаємо ворогів у стінах, на гравці та один на одному
        taken = {player.position}
        for enemy in enemies:
            if enemy.position in taken or not field[enemy.position].passable:
                continue
            self._enemies.append(enemy)
            taken.add(enemy.position)

    @classmethod
    def from_level(cls, level, seed=None, clock=time.monotonic):
        """Будує гру з карти рівня."""
        symbols = GameObject.by_symbol()
        field = Field(level.width, level.height)
        player = None
        enemies = []
        for y, row in enumerate(level.rows):
            for x, char in enumerate(row):
                point = Point(x, y)
                if char == config.PLAYER:
                    player = Player(point)
                elif char == config.ENEMY:
                    enemies.append(Enemy(point))
                else:
                    field[point] = symbols[char](point)
        return cls(field, player, enemies, seed, clock)

    # --- доступ до стану --------------------------------------------------

    @property
    def field(self):
        return self._field

    @property
    def player(self):
        return self._player

    @property
    def enemies(self):
        return tuple(self._enemies)

    @property
    def bullets(self):
        return tuple(self._bullets)

    @property
    def turn(self):
        return self._turn

    @property
    def freeze_turns(self):
        return self._freeze_turns

    @property
    def rng(self):
        return self.__rng

    @property
    def is_won(self):
        return self._player.is_alive and not self._enemies

    @property
    def is_lost(self):
        return not self._player.is_alive

    @property
    def is_over(self):
        return self.is_won or self.is_lost

    @property
    def paused(self):
        return self._paused

    @property
    def elapsed(self):
        """Секунди активної гри (без пауз і без часу після кінця партії)."""
        if self._running:
            return self._elapsed + (self._clock() - self._started)
        return self._elapsed

    # --- годинник і пауза -------------------------------------------------

    def _start_clock(self):
        if not self._running:
            self._started = self._clock()
            self._running = True

    def _stop_clock(self):
        if self._running:
            self._elapsed += self._clock() - self._started
            self._running = False

    def pause(self):
        if not self.is_over:
            self._paused = True
            self._stop_clock()

    def resume(self):
        if self._paused:
            self._paused = False
            self._start_clock()

    # --- події (замість print) -------------------------------------------

    def emit(self, message):
        self._events.append(message)

    def pop_events(self):
        events, self._events = self._events, []
        return events

    # --- запити -----------------------------------------------------------

    def objects_at(self, point):
        """Усе, що є в клітинці, за пріоритетом показу: гравець, вороги, кулі, клітинка."""
        result = []
        if self._player.position == point:
            result.append(self._player)
        result += [
            e for e in self._enemies if e.is_alive and e.position == point
        ]
        result += [b for b in self._bullets if b.position == point]
        result.append(self._field[point])
        return result

    # --- дії --------------------------------------------------------------

    def freeze_enemies(self, turns):
        self._freeze_turns = max(self._freeze_turns, turns)

    def play_turn(self, direction=None, fire=False):
        """Один хід: дія гравця, кулі, вороги.

        direction — Direction.* (рух), fire=True — постріл,
        без аргументів — гравець пропускає хід.
        """
        if self.is_over or self._paused:
            return

        if direction is not None:
            self._move_player(direction)
        elif fire:
            self._fire()

        self._move_bullets()

        if not self.is_over:
            self._move_enemies()

        self._player.tick()
        self._turn += 1
        if self.is_over:
            self._stop_clock()

    def _move_player(self, direction):
        player = self._player
        player.direction = direction
        target = player.position + direction
        if target not in self._field:
            return

        objects = self.objects_at(target)
        blocked = any(not obj.passable for obj in objects)
        for obj in objects:
            obj.on_player_touch(self, player)
        if not blocked:
            player.move_to(target)

    def _fire(self):
        player = self._player
        bullet = Bullet(player.position, player.direction)
        if player.use_instant_charge():
            # миттєвий постріл: куля летить до першої перешкоди за один хід
            while bullet.advance(self):
                pass
            self.emit("Миттєвий постріл!")
            self._remove_dead_enemies()
        else:
            self._bullets.append(bullet)

    def _remove_dead_enemies(self):
        self._enemies = [e for e in self._enemies if e.is_alive]

    def _move_bullets(self):
        self._bullets = [b for b in self._bullets if b.advance(self)]
        self._remove_dead_enemies()

    def _move_enemies(self):
        if self._freeze_turns > 0:
            self._freeze_turns -= 1
            return
        for enemy in self._enemies:
            enemy.act(self)
            if not self._player.is_alive:
                break

    def __repr__(self):
        return (
            f"Game(turn={self._turn}, enemies={len(self._enemies)}, "
            f"player={self._player!r})"
        )


# ===========================================================================
# 2. РЕКОРДИ
# ===========================================================================

class RecordStore:
    """Найкращий рахунок і найкращий час проходження кожного рівня (JSON-файл).

    Зіпсований чи відсутній файл не валить гру: рекорди просто починаються з нуля.
    """

    _KEYS = ("best_score", "best_time")

    def __init__(self, path=None):
        default = Path(__file__).with_name(config.RECORDS_FILE)
        self._path = Path(path) if path is not None else default
        self._data = self._load()

    def _load(self):
        try:
            with open(self._path, encoding="utf-8") as file:
                raw = json.load(file)
        except (OSError, ValueError):
            return {}
        if not isinstance(raw, dict):
            return {}

        data = {}
        for level, entry in raw.items():
            if isinstance(entry, dict):
                data[str(level)] = {
                    key: value
                    for key, value in entry.items()
                    if key in self._KEYS
                    and isinstance(value, (int, float))
                    and not isinstance(value, bool)
                }
        return data

    def _save(self):
        try:
            with open(self._path, "w", encoding="utf-8") as file:
                json.dump(self._data, file, ensure_ascii=False, indent=2)
        except OSError:
            pass  # не вдалося записати — гра від цього не страждає

    def get(self, level_index):
        """{'best_score': int, 'best_time': float} (ключів може не бути)."""
        return dict(self._data.get(str(level_index), {}))

    def submit(self, level_index, score, seconds, won):
        """Записує результат партії.

        Рахунок рахується завжди, час — лише за перемогу.
        Повертає (новий_рекорд_рахунку, новий_рекорд_часу).
        """
        entry = self._data.setdefault(str(level_index), {})

        new_score = score > entry.get("best_score", -1)
        if new_score:
            entry["best_score"] = score

        new_time = won and seconds < entry.get("best_time", float("inf"))
        if new_time:
            entry["best_time"] = round(seconds, 1)

        if new_score or new_time:
            self._save()
        return new_score, new_time


# ===========================================================================
# 3. ВИВІД ТА ВВІД У КОНСОЛІ
# ===========================================================================

# Розкладки: українська та російська літери -> латинська клавіша
KEY_LAYOUT = {
    "w": "w", "ц": "w",
    "a": "a", "ф": "a",
    "s": "s", "ы": "s", "і": "s",
    "d": "d", "в": "d",
    "q": "q", "й": "q",
    "f": "f", "а": "f",
    "p": "p", "з": "p",
}


class ConsoleView:
    """Усе, що бачить і вводить гравець. Двіжок про цей клас нічого не знає."""

    HELP = "W/A/S/D  рух | F  вогонь | P  пауза-меню"

    @staticmethod
    def format_time(seconds):
        return f"{seconds:.1f} с"

    def describe_record(self, entry):
        """Рядок про рекорди рівня для меню вибору."""
        parts = []
        if "best_score" in entry:
            parts.append(f"рахунок {entry['best_score']}")
        if "best_time" in entry:
            parts.append(f"час {self.format_time(entry['best_time'])}")
        return "рекорд: " + ", ".join(parts) if parts else "ще не пройдено"

    def render(self, game, title=""):
        field = game.field
        if title:
            print(f"\n{title}")
        for y in range(field.height):
            row = ""
            for x in range(field.width):
                # перший обʼєкт у списку — той, що видно зверху
                row += str(game.objects_at(Point(x, y))[0])
            print(row)

        player = game.player
        print(
            f"Ворогів: {len(game.enemies)} | "
            f"HP: {player.health}/{player.max_health} | "
            f"Очки: {player.score} | "
            f"Час: {self.format_time(game.elapsed)}"
        )

        effects = []
        if player.instant_charges:
            effects.append(f"миттєві постріли: {player.instant_charges}")
        if player.is_immortal:
            effects.append(f"безсмертя: {player.immortal_turns}")
        if game.freeze_turns:
            effects.append(f"заморозка: {game.freeze_turns}")
        if effects:
            print("Бонуси: " + " | ".join(effects))

        print(self.HELP)

    def show_events(self, events):
        for message in events:
            print(message)

    def show_result(self, game, new_score, new_time):
        print()
        if game.is_won:
            print("Перемога!")
        else:
            print("Ти програв")
        print(
            f"Очки: {game.player.score} | "
            f"Час: {self.format_time(game.elapsed)}"
        )
        if new_score:
            print("Новий найкращий рахунок!")
        if new_time:
            print(f"Новий рекорд часу: {self.format_time(game.elapsed)}!")

    def show_message(self, text):
        print(text)

    def ask_menu(self, title, options):
        """Показує нумероване меню. Повертає індекс обраного пункту (з 0)."""
        print(f"\n=== {title} ===")
        for number, text in enumerate(options, start=1):
            print(f"{number}. {text}")
        while True:
            raw = input("Обери номер: ").strip()
            try:
                choice = int(raw)
            except ValueError:
                choice = 0
            if 1 <= choice <= len(options):
                return choice - 1
            print("Введи номер зі списку.")

    def ask_command(self):
        raw = input("Твій хід: ").lower().strip()
        return KEY_LAYOUT.get(raw, raw)


# ===========================================================================
# 4. ЗАСТОСУНОК: МЕНЮ, ПАУЗА, ЦИКЛ ГРИ
# ===========================================================================

class App:
    """Звʼязує двіжок, рекорди та консоль: екрани й переходи між ними."""

    def __init__(self, view=None, records=None, seed=None):
        self._view = view or ConsoleView()
        self._records = records or RecordStore()
        self._levels = Level.load_all()
        self._seed = seed

    def run(self):
        """Головне меню: Грати / Обрати рівень / Вийти."""
        while True:
            choice = self._view.ask_menu(
                "ТАНЧИКИ", ["Грати", "Обрати рівень", "Вийти"]
            )
            if choice == 0:
                self._play_levels(0)
            elif choice == 1:
                index = self._choose_level()
                if index is not None:
                    self._play_levels(index)
            else:
                self._view.show_message("Гру завершено.")
                return

    def _choose_level(self):
        """Меню вибору рівня. Повертає індекс або None (назад)."""
        labels = [
            f"{level.name} ({self._view.describe_record(self._records.get(i))})"
            for i, level in enumerate(self._levels)
        ]
        labels.append("Назад")
        choice = self._view.ask_menu("Обери рівень", labels)
        return None if choice == len(self._levels) else choice

    def _play_levels(self, index):
        """Грає рівні один за одним, поки гравець не вийде в головне меню."""
        while index is not None:
            won = self._play(index)
            index = None if won is None else self._after_game(index, won)

    def _after_game(self, index, won):
        """Меню після партії. Повертає індекс рівня для гри чи None (в меню)."""
        options = []
        if won and index + 1 < len(self._levels):
            options.append(("Наступний рівень", index + 1))
        options.append(("Зіграти ще раз", index))
        options.append(("У головне меню", None))
        choice = self._view.ask_menu("Що далі?", [text for text, _ in options])
        return options[choice][1]

    def _play(self, index):
        """Одна партія. Повертає True/False (перемога/поразка) або None (вихід з паузи)."""
        view = self._view
        level = self._levels[index]
        game = Game.from_level(level, seed=self._seed)
        title = f"Рівень {index + 1}: {level.name}"

        while True:
            view.render(game, title)
            command = view.ask_command()

            if command in ("p", "q"):
                game.pause()
                choice = view.ask_menu("Пауза", ["Продовжити", "Вийти"])
                if choice == 1:
                    return None
                game.resume()
                continue

            # будь-яка інша клавіша = пропуск ходу
            game.play_turn(
                direction=Direction.from_command(command),
                fire=(command == "f"),
            )
            view.show_events(game.pop_events())

            if game.is_over:
                view.render(game, title)
                new_score, new_time = self._records.submit(
                    index, game.player.score, game.elapsed, game.is_won
                )
                view.show_result(game, new_score, new_time)
                return game.is_won


def main():
    try:
        App().run()
    except (EOFError, KeyboardInterrupt):
        print("\nГру завершено.")


if __name__ == "__main__":
    main()
