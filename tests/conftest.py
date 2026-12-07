"""Спільні фікстури: годинник, збирач гри з карти й підготовлені рівні."""

from collections.abc import Callable, Sequence
from pathlib import Path

import pytest

from game.engine import Game
from game.field import Field
from game.geometry import Point
from game.level import Level
from game.objects import Enemy, GameObject, Player

LEVELS_DIR = Path(__file__).parent / "levels"

# Мала відкрита карта: гравець посередині, ворог у кутку
OPEN_ROWS = [
    "-------",
    "-     -",
    "-  T  -",
    "-    Ж-",
    "-------",
]


class FakeClock:
    """Годинник, яким керує тест: ніяких реальних затримок."""

    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def build_game(clock: FakeClock) -> Callable[..., Game]:
    """Фабрика: build_game(rows, seed=0, behavior=None, wave_sizes=()) -> Game.

    Збирає гру з текстової карти без консолі. `behavior` підміняє поведінку
    всіх ворогів (наприклад, chaser), `freeze=True` одразу заморожує їх.
    """

    def factory(
        rows: Sequence[str],
        *,
        seed: int = 0,
        behavior: Callable[..., Point] | None = None,
        wave_sizes: Sequence[int] = (),
        freeze: bool = False,
    ) -> Game:
        level = Level("тест", rows)
        symbols = GameObject.by_symbol()
        field = Field(level.width, level.height)
        player: Player | None = None
        enemies: list[Enemy] = []
        for y, row in enumerate(level.rows):
            for x, char in enumerate(row):
                point = Point(x, y)
                if char == "T":
                    player = Player(point)
                elif char == "Ж":
                    enemies.append(Enemy(point, behavior=behavior))
                else:
                    field[point] = symbols[char](point)
        assert player is not None
        game = Game(field, player, enemies, seed=seed, clock=clock,
                    wave_sizes=wave_sizes)
        if freeze:
            game.freeze_enemies(10_000)
        return game

    return factory


@pytest.fixture
def open_game(build_game: Callable[..., Game]) -> Game:
    """Відкрита карта, вороги заморожені — рух гравця легко передбачити."""
    return build_game(OPEN_ROWS, freeze=True)


@pytest.fixture
def load_level() -> Callable[[str], Level]:
    """Підготовлений рівень із tests/levels/<імʼя>.txt."""

    def loader(name: str) -> Level:
        return Level.from_file(LEVELS_DIR / f"{name}.txt")

    return loader
