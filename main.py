"""Гра «Танчики» на класах.

Структура файлу:
  1. Двіжок (Point, GameObject та нащадки, Field, Game) — нічого не друкує.
  2. Вивід у консоль (ConsoleView) — єдине місце з print() та input().
  3. main() — звʼязує двіжок і вивід.
"""

import random
from functools import total_ordering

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
        self.health = max(0, self._health - amount)


class Dangerous:
    """Вміє завдавати шкоди."""

    def __init__(self, *, damage=1, **kwargs):
        super().__init__(**kwargs)
        self._damage = damage

    @property
    def damage(self):
        return self._damage

    def hit(self, target):
        target.take_damage(self._damage)
        return self._damage


class Movable:
    """Вміє переміщатися (потребує атрибута position від GameObject)."""

    def move_to(self, point):
        self.position = point


class Collectable:
    """Можна підібрати: дає гравцеві очки."""

    def __init__(self, *, value=1, **kwargs):
        super().__init__(**kwargs)
        self._value = value

    @property
    def value(self):
        return self._value

    def collect(self, collector):
        collector.score += self._value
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


class Prize(Collectable, GameObject):
    symbol = config.PRIZE

    def __init__(self, position, value=config.PRIZE_VALUE):
        super().__init__(position=position, value=value)

    def on_player_touch(self, game, player):
        gained = self.collect(player)
        game.field.clear(self.position)
        game.emit(f"Приз підібрано: +{gained} очок")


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

    def on_bullet_hit(self, game, bullet):
        return False  # власні кулі гравця в нього не влучають


class Enemy(Mortal, Dangerous, Movable, GameObject):
    symbol = config.ENEMY
    passable = False
    randomness = config.ENEMY_RANDOMNESS

    def __init__(self, position, health=config.ENEMY_HEALTH,
                 damage=config.ENEMY_DAMAGE):
        super().__init__(position=position, health=health, damage=damage)

    def on_player_touch(self, game, player):
        self.hit(player)
        game.emit(f"Ти врізався у ворога: -{self.damage} HP")

    def on_bullet_hit(self, game, bullet):
        bullet.hit(self)
        if not self.is_alive:
            game.emit("Ворога знищено")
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
            self.hit(game.player)
            game.emit(f"Ворог атакує: -{self.damage} HP")
        else:
            self.move_to(target)


# ---------------------------------------------------------------------------
# Поле
# ---------------------------------------------------------------------------

class Field:
    """Сітка статичних клітинок (стіни, підлога, призи)."""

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
# Гра
# ---------------------------------------------------------------------------

class Game:
    """Стан і правила гри. Нічого не друкує: повідомлення лежать у подіях."""

    def __init__(self, field, player, enemies=(), seed=None):
        self._field = field
        self._player = player
        self._enemies = []
        self._bullets = []
        self._events = []
        self._turn = 0
        self.__rng = random.Random(seed)   # приватний (name mangling)

        # відкидаємо ворогів у стінах, на гравці та один на одному
        taken = {player.position}
        for enemy in enemies:
            if enemy.position in taken or not field[enemy.position].passable:
                continue
            self._enemies.append(enemy)
            taken.add(enemy.position)

    @classmethod
    def from_config(cls, seed=None):
        """Створює стандартний рівень за значеннями з config.py."""
        field = Field(config.MAP_WIDTH, config.MAP_HEIGHT)
        player = Player(Point(config.PLAYER_START_X, config.PLAYER_START_Y))
        enemies = [Enemy(Point(x, y)) for x, y in config.ENEMY_POSITIONS]
        for x, y in config.PRIZE_POSITIONS:
            point = Point(x, y)
            field[point] = Prize(point)
        return cls(field, player, enemies, seed)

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

    # --- хід --------------------------------------------------------------

    def play_turn(self, direction=None, fire=False):
        """Один хід: дія гравця, кулі, вороги.

        direction — Direction.* (рух), fire=True — постріл,
        без аргументів — гравець пропускає хід.
        """
        if self.is_over:
            return

        if direction is not None:
            self._move_player(direction)
        elif fire:
            self._fire()

        self._move_bullets()

        if not self.is_over:
            self._move_enemies()

        self._turn += 1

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
        self._bullets.append(
            Bullet(self._player.position, self._player.direction)
        )

    def _move_bullets(self):
        self._bullets = [b for b in self._bullets if b.advance(self)]
        self._enemies = [e for e in self._enemies if e.is_alive]

    def _move_enemies(self):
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
# 2. ВИВІД
# ===========================================================================

# Розкладки: українська та російська літери -> латинська клавіша
KEY_LAYOUT = {
    "w": "w", "ц": "w",
    "a": "a", "ф": "a",
    "s": "s", "ы": "s", "і": "s",
    "d": "d", "в": "d",
    "q": "q", "й": "q",
    "f": "f", "а": "f",
}


class ConsoleView:
    HELP = "W/A/S/D  рух | F  вогонь | Q  вихід"

    def render(self, game):
        field = game.field
        for y in range(field.height):
            row = ""
            for x in range(field.width):
                # перший обʼєкт у списку — той, що видно зверху
                row += str(game.objects_at(Point(x, y))[0])
            print(row)

        player = game.player
        print(
            f"Ворогів залишилось: {len(game.enemies)} | "
            f"HP: {player.health}/{player.max_health} | "
            f"Очки: {player.score}"
        )
        print(self.HELP)

    def show_events(self, events):
        for message in events:
            print(message)

    def show_result(self, game):
        if game.is_won:
            print(f"Перемога! Очки: {game.player.score}")
        else:
            print("Ти програв")

    def show_message(self, text):
        print(text)

    def ask_command(self):
        raw = input("Твій хід: ").lower().strip()
        return KEY_LAYOUT.get(raw, raw)


# ===========================================================================
# 3. ЗАПУСК
# ===========================================================================
def main():
    game = Game.from_config()
    view = ConsoleView()

    while True:
        view.render(game)
        command = view.ask_command()

        if command == "q":
            view.show_message("Гру завершено.")
            break

        # будь-яка інша клавіша = пропуск ходу (як і в першій версії)
        game.play_turn(
            direction=Direction.from_command(command),
            fire=(command == "f"),
        )
        view.show_events(game.pop_events())

        if game.is_over:
            view.render(game)
            view.show_result(game)
            break


if __name__ == "__main__":
    main()
