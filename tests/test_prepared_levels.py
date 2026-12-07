"""Механіки на заздалегідь підготовлених рівнях (tests/levels/*.txt)."""

from collections.abc import Callable

import pytest

from game import config
from game.engine import Game
from game.geometry import Direction
from game.level import Level
from game.objects import Barricade, Floor, Prize


@pytest.fixture
def corridor(load_level: Callable[[str], Level]) -> Game:
    game = Game.from_level(load_level("corridor"), seed=0)
    game.freeze_enemies(1_000)
    return game


@pytest.fixture
def gate(load_level: Callable[[str], Level]) -> Game:
    game = Game.from_level(load_level("barricade_gate"), seed=0)
    game.freeze_enemies(1_000)
    game.player.add_instant_charges(3)
    return game


def test_prepared_levels_have_expected_names(
    load_level: Callable[[str], Level]
) -> None:
    assert load_level("corridor").name == "Коридор"
    assert load_level("barricade_gate").name == "Барикада"
    assert load_level("room").name == "Кімната"


def test_corridor_is_cleared_by_a_slow_bullet(corridor: Game) -> None:
    corridor.play_turn(fire=True)
    turns = 1
    while not corridor.is_over:
        corridor.play_turn()
        turns += 1
        assert turns < 30
    assert corridor.is_won and corridor.turn == 7


@pytest.mark.parametrize(("shots", "won"), [(2, False), (3, True)])
def test_gate_needs_three_shots(gate: Game, shots: int, won: bool) -> None:
    for _ in range(shots):
        gate.play_turn(fire=True)
    assert gate.is_won is won


def test_gate_contains_a_barricade_until_shot(gate: Game) -> None:
    assert sum(1 for _ in gate.field.find_all(Barricade)) == 1
    gate.play_turn(fire=True)
    gate.play_turn(fire=True)
    assert sum(1 for _ in gate.field.find_all(Barricade)) == 0


def test_room_has_a_prize_that_can_be_collected(
    load_level: Callable[[str], Level]
) -> None:
    game = Game.from_level(load_level("room"), seed=0)
    game.freeze_enemies(1_000)
    assert sum(1 for _ in game.field.find_all(Prize)) == 1
    prize = next(game.field.find_all(Prize))
    for direction in [Direction.DOWN] + [Direction.RIGHT] * 3:   # (1,1) → (4,2)
        game.play_turn(direction=direction)
    assert game.player.position == prize.position
    assert game.player.score == config.PRIZE_VALUE
    assert isinstance(game.field[prize.position], Floor)
