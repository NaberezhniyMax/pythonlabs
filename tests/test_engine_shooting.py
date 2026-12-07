"""Постріли, барикади, умови виграшу й програшу."""

from collections.abc import Callable

import pytest

from game import config
from game.behaviors import chaser
from game.engine import Game
from game.exceptions import GameStateError
from game.geometry import Direction, Point
from game.objects import Barricade, Floor

CORRIDOR = ["----------", "-T      Ж-", "----------"]


def test_bullet_flies_one_cell_per_turn_and_kills_enemy(
    build_game: Callable[..., Game]
) -> None:
    game = build_game(CORRIDOR, freeze=True)
    game.play_turn(fire=True)
    assert game.bullets and game.bullets[0].position == Point(2, 1)
    turns = 1
    while not game.is_over and turns < 20:
        game.play_turn()
        turns += 1
    assert game.is_won
    assert game.player.score == config.ENEMY_KILL_SCORE
    assert game.bullets == ()
    assert any("знищено" in message for message in game.pop_events())


def test_bullet_disappears_on_a_wall(build_game: Callable[..., Game]) -> None:
    game = build_game(["-----", "-T Ж-", "-----"], freeze=True)
    game.play_turn(direction=Direction.UP)       # повернувся до стіни
    game.play_turn(fire=True)
    for _ in range(3):
        game.play_turn()
    assert game.bullets == ()
    assert not game.is_over


def test_instant_shot_hits_in_the_same_turn(
    build_game: Callable[..., Game]
) -> None:
    game = build_game(CORRIDOR, freeze=True)
    game.player.add_instant_charges(1)
    game.play_turn(fire=True)
    assert game.is_won and game.turn == 1
    assert game.player.instant_charges == 0
    assert any("Миттєвий" in message for message in game.pop_events())


@pytest.mark.parametrize(("shots", "won"), [(1, False), (2, False), (3, True)])
def test_barricade_takes_two_hits_before_the_enemy_is_reachable(
    build_game: Callable[..., Game], shots: int, won: bool
) -> None:
    game = build_game(["----------", "-T #    Ж-", "----------"], freeze=True)
    game.player.add_instant_charges(3)
    for _ in range(shots):
        game.play_turn(fire=True)
    assert game.is_won is won
    if shots == 1:
        assert isinstance(game.field[Point(3, 1)], Barricade)
    if shots == 2:
        assert isinstance(game.field[Point(3, 1)], Floor)


def test_bullet_hurts_barricade_and_emits_event(
    build_game: Callable[..., Game]
) -> None:
    game = build_game(["----------", "-T #    Ж-", "----------"], freeze=True)
    game.player.add_instant_charges(2)
    game.play_turn(fire=True)
    game.play_turn(fire=True)
    assert "Барикаду зруйновано" in game.pop_events()


# --- виграш і програш -------------------------------------------------------

def test_game_is_not_over_while_enemies_live(open_game: Game) -> None:
    assert not open_game.is_over
    assert not open_game.is_won and not open_game.is_lost


def test_player_dies_and_game_is_lost(build_game: Callable[..., Game]) -> None:
    game = build_game(["-----", "-TЖ -", "-----"], behavior=chaser)
    for _ in range(config.PLAYER_HEALTH):
        game.play_turn()
    assert game.is_lost and game.is_over and not game.is_won
    assert game.player.health == 0


def test_finished_game_refuses_turns_and_stops_the_clock(
    build_game: Callable[..., Game], clock: Callable[[], float]
) -> None:
    game = build_game(CORRIDOR, freeze=True)
    game.player.add_instant_charges(1)
    game.play_turn(fire=True)
    assert game.is_won
    finished_at = game.elapsed
    with pytest.raises(GameStateError, match="завершено"):
        game.play_turn()
    assert game.elapsed == finished_at


def test_immortal_player_cannot_lose_to_attacks(
    build_game: Callable[..., Game]
) -> None:
    game = build_game(["-----", "-TЖ -", "-----"], behavior=chaser)
    game.player.make_immortal(50)
    for _ in range(10):
        game.play_turn()
    assert game.player.health == config.PLAYER_HEALTH
    assert not game.is_over


def test_win_requires_every_enemy_dead(build_game: Callable[..., Game]) -> None:
    game = build_game(["-------", "-TЖ  Ж-", "-------"], freeze=True)
    game.player.add_instant_charges(2)
    game.play_turn(fire=True)
    assert not game.is_won and len(game.enemies) == 1
    game.play_turn(fire=True)
    assert game.is_won
