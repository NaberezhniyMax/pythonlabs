import random
from collections.abc import Sequence
from typing import Any

import pytest

from game.behaviors import chaser, mixed_behavior, wanderer
from game.geometry import Direction, Point
from game.handlers import build_key_handlers, make_key_handler, skip_turn


class StubRng(random.Random):
    """Генератор, що повертає наперед задані значення."""

    def __init__(self, value: float) -> None:
        super().__init__(0)
        self.value = value

    def random(self) -> float:
        return self.value

    def choice(self, seq: Sequence[Any]) -> Any:
        return seq[0]


CANDIDATES = [Point(0, 0), Point(2, 0)]
TARGET = Point(3, 0)


def test_chaser_picks_the_closest_cell() -> None:
    assert chaser(StubRng(0.5), CANDIDATES, TARGET) == Point(2, 0)


def test_wanderer_ignores_distance() -> None:
    assert wanderer(StubRng(0.5), CANDIDATES, TARGET) == Point(0, 0)


@pytest.mark.parametrize(
    ("randomness", "roll", "expected"),
    [(0.65, 0.1, Point(0, 0)), (0.65, 0.9, Point(2, 0))],
    ids=["random-step", "chase-step"],
)
def test_mixed_behavior_remembers_its_randomness(
    randomness: float, roll: float, expected: Point
) -> None:
    choose = mixed_behavior(randomness)
    assert choose(StubRng(roll), CANDIDATES, TARGET) == expected


@pytest.mark.parametrize("bad", [-0.1, 1.5])
def test_mixed_behavior_validates_randomness(bad: float) -> None:
    with pytest.raises(ValueError):
        mixed_behavior(bad)


def test_behaviors_made_by_one_factory_are_independent() -> None:
    calm, wild = mixed_behavior(0.0), mixed_behavior(1.0)
    assert calm(StubRng(0.5), CANDIDATES, TARGET) != wild(
        StubRng(0.5), CANDIDATES, TARGET
    )


class RecordingGame:
    def __init__(self) -> None:
        self.calls: list[tuple[Point | None, bool]] = []

    def play_turn(self, direction: Point | None = None, fire: bool = False) -> None:
        self.calls.append((direction, fire))


def test_key_handler_remembers_direction_in_closure() -> None:
    game = RecordingGame()
    up, down = make_key_handler(Direction.UP), make_key_handler(Direction.DOWN)
    up(game)  # type: ignore[arg-type]
    down(game)  # type: ignore[arg-type]
    assert game.calls == [(Direction.UP, False), (Direction.DOWN, False)]


def test_build_key_handlers_covers_all_keys() -> None:
    handlers = build_key_handlers()
    assert set(handlers) == {"w", "a", "s", "d", "f"}
    game = RecordingGame()
    for key in handlers:
        handlers[key](game)  # type: ignore[arg-type]
    assert (None, True) in game.calls
    assert (Direction.LEFT, False) in game.calls


def test_skip_turn_does_nothing_but_pass() -> None:
    game = RecordingGame()
    skip_turn(game)  # type: ignore[arg-type]
    assert game.calls == [(None, False)]
