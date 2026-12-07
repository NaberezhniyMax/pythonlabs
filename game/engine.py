"""Двіжок: стан і правила гри. Нічого не друкує й не читає з клавіатури."""

import random
import time
from collections.abc import Callable, Iterable, Sequence
from types import TracebackType

from . import config
from .decorators import log_moves, requires_active_game, timed
from .exceptions import InvalidMoveError, LevelFormatError
from .field import Field
from .geometry import Direction, Point
from .level import Level
from .objects import Bullet, Enemy, GameObject, Player
from .waves import enemy_waves


class Game:
    """Стан і правила гри. Нічого не друкує: повідомлення лежать у подіях."""

    def __init__(
        self,
        field: Field,
        player: Player,
        enemies: Iterable[Enemy] = (),
        seed: int | None = None,
        clock: Callable[[], float] = time.monotonic,
        wave_sizes: Sequence[int] = (),
    ) -> None:
        self._field = field
        self._player = player
        self._enemies: list[Enemy] = []
        self._bullets: list[Bullet] = []
        self._events: list[str] = []
        self._turn = 0
        self._freeze_turns = 0
        self.__rng = random.Random(seed)   # приватний (name mangling)
        self._waves_left = len(wave_sizes)
        self._waves = enemy_waves(self, tuple(wave_sizes))   # ледачий генератор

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
    def from_level(
        cls,
        level: Level,
        seed: int | None = None,
        clock: Callable[[], float] = time.monotonic,
        wave_sizes: Sequence[int] = (),
    ) -> "Game":
        """Будує гру з карти рівня."""
        symbols = GameObject.by_symbol()
        field = Field(level.width, level.height)
        player: Player | None = None
        enemies: list[Enemy] = []
        for y, row in enumerate(level.rows):
            for x, char in enumerate(row):
                point = Point(x, y)
                if char == config.PLAYER:
                    player = Player(point)
                elif char == config.ENEMY:
                    enemies.append(Enemy(point))
                else:
                    field[point] = symbols[char](point)
        if player is None:
            raise LevelFormatError(f"«{level.name}»: на карті немає гравця")
        return cls(field, player, enemies, seed, clock, wave_sizes)

    # --- доступ до стану --------------------------------------------------

    @property
    def field(self) -> Field:
        return self._field

    @property
    def player(self) -> Player:
        return self._player

    @property
    def enemies(self) -> tuple[Enemy, ...]:
        return tuple(self._enemies)

    @property
    def bullets(self) -> tuple[Bullet, ...]:
        return tuple(self._bullets)

    @property
    def turn(self) -> int:
        return self._turn

    @property
    def freeze_turns(self) -> int:
        return self._freeze_turns

    @property
    def rng(self) -> random.Random:
        return self.__rng

    @property
    def waves_left(self) -> int:
        """Скільки додаткових хвиль ворогів ще не з'явилось."""
        return self._waves_left

    @property
    def is_won(self) -> bool:
        return (
            self._player.is_alive
            and not self._enemies
            and self._waves_left == 0
        )

    @property
    def is_lost(self) -> bool:
        return not self._player.is_alive

    @property
    def is_over(self) -> bool:
        return self.is_won or self.is_lost

    @property
    def paused(self) -> bool:
        return self._paused

    @property
    def elapsed(self) -> float:
        """Секунди активної гри (без пауз і без часу після кінця партії)."""
        if self._running:
            return self._elapsed + (self._clock() - self._started)
        return self._elapsed

    # --- годинник і пауза -------------------------------------------------

    def _start_clock(self) -> None:
        if not self._running:
            self._started = self._clock()
            self._running = True

    def _stop_clock(self) -> None:
        if self._running:
            self._elapsed += self._clock() - self._started
            self._running = False

    def __enter__(self) -> "Game":
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        """Вихід з with зупиняє годинник, навіть якщо всередині була помилка."""
        self._stop_clock()

    def pause(self) -> None:
        if not self.is_over:
            self._paused = True
            self._stop_clock()

    def resume(self) -> None:
        if self._paused:
            self._paused = False
            self._start_clock()

    # --- події (замість print) -------------------------------------------

    def emit(self, message: str) -> None:
        self._events.append(message)

    def pop_events(self) -> list[str]:
        events, self._events = self._events, []
        return events

    # --- запити -----------------------------------------------------------

    def objects_at(self, point: Point) -> list[GameObject]:
        """Усе, що є в клітинці, за пріоритетом показу: гравець, вороги, кулі, клітинка."""
        result: list[GameObject] = []
        if self._player.position == point:
            result.append(self._player)
        result += [
            e for e in self._enemies if e.is_alive and e.position == point
        ]
        result += [b for b in self._bullets if b.position == point]
        result.append(self._field[point])
        return result

    # --- дії --------------------------------------------------------------

    def freeze_enemies(self, turns: int) -> None:
        self._freeze_turns = max(self._freeze_turns, turns)

    @log_moves
    @timed("play_turn")
    @requires_active_game
    def play_turn(
        self, direction: Point | None = None, fire: bool = False
    ) -> None:
        """Один хід: дія гравця, кулі, вороги.

        direction — Direction.* (рух), fire=True — постріл,
        без аргументів — гравець пропускає хід.
        Винятки: GameStateError (гра закінчена чи на паузі — перевіряє декоратор),
        InvalidMoveError (недопустимий напрямок).
        """
        if direction is not None and direction not in Direction.ALL:
            raise InvalidMoveError(f"Недопустимий напрямок: {direction!r}")

        if direction is not None:
            self._move_player(direction)
        elif fire:
            self._fire()

        self._move_bullets()

        if not self.is_over:
            self._move_enemies()
            self._spawn_next_wave()

        self._player.tick()
        self._turn += 1
        if self.is_over:
            self._stop_clock()

    def _move_player(self, direction: Point) -> None:
        player = self._player
        player.direction = direction
        target = player.position + direction
        if target not in self._field:
            raise InvalidMoveError(f"Хід за межі поля: {target!r}")

        objects = self.objects_at(target)
        blocked = any(not obj.passable for obj in objects)
        for obj in objects:
            obj.on_player_touch(self, player)
        if not blocked:
            player.move_to(target)

    def _fire(self) -> None:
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

    def _remove_dead_enemies(self) -> None:
        self._enemies = [e for e in self._enemies if e.is_alive]

    def _move_bullets(self) -> None:
        self._bullets = [b for b in self._bullets if b.advance(self)]
        self._remove_dead_enemies()

    def _spawn_next_wave(self) -> None:
        """Коли поле зачищене, а хвилі лишились, з'являється наступна."""
        if self._enemies or self._waves_left == 0:
            return
        wave = next(self._waves, [])
        self._waves_left -= 1
        self._enemies.extend(wave)
        self.emit(f"Нова хвиля: ворогів {len(wave)}")

    def _move_enemies(self) -> None:
        if self._freeze_turns > 0:
            self._freeze_turns -= 1
            return
        for enemy in self._enemies:
            enemy.act(self)
            if not self._player.is_alive:
                break

    def __repr__(self) -> str:
        return (
            f"Game(turn={self._turn}, enemies={len(self._enemies)}, "
            f"player={self._player!r})"
        )
