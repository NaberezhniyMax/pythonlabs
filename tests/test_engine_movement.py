"""Рух, зіткнення й предмети. Без консолі й без графіки."""

from collections.abc import Callable

import pytest

from game import config
from game.behaviors import chaser
from game.engine import Game
from game.exceptions import GameStateError, InvalidMoveError
from game.geometry import Direction, Point
from game.objects import Barricade, Floor

from .conftest import OPEN_ROWS, FakeClock


@pytest.mark.parametrize(
    ("direction", "expected"),
    [
        (Direction.UP, Point(3, 1)),
        (Direction.DOWN, Point(3, 3)),
        (Direction.LEFT, Point(2, 2)),
        (Direction.RIGHT, Point(4, 2)),
    ],
    ids=["up", "down", "left", "right"],
)
def test_player_moves_one_cell(
    open_game: Game, direction: Point, expected: Point
) -> None:
    open_game.play_turn(direction=direction)
    assert open_game.player.position == expected
    assert open_game.player.direction == direction


@pytest.mark.parametrize(
    ("rows", "direction"),
    [
        (["-----", "-TЖ -", "-----"], Direction.UP),
        (["-----", "-TЖ -", "-----"], Direction.DOWN),
        (["-----", "-TЖ -", "-----"], Direction.LEFT),
        (["-----", "-T#Ж-", "-----"], Direction.RIGHT),
    ],
    ids=["wall-up", "wall-down", "wall-left", "barricade"],
)
def test_obstacles_block_the_player(
    build_game: Callable[..., Game], rows: list[str], direction: Point
) -> None:
    game = build_game(rows, freeze=True)
    game.play_turn(direction=direction)
    assert game.player.position == Point(1, 1)
    assert game.player.direction == direction   # повернувся, хоч і не пішов


def test_skipping_a_turn_advances_the_turn_counter(open_game: Game) -> None:
    open_game.play_turn()
    open_game.play_turn()
    assert open_game.turn == 2
    assert open_game.player.position == Point(3, 2)


def test_unknown_direction_is_invalid_move(open_game: Game) -> None:
    with pytest.raises(InvalidMoveError):
        open_game.play_turn(direction=Point(1, 1))
    assert open_game.turn == 0


# --- предмети -------------------------------------------------------------

def pickup_rows(symbol: str) -> list[str]:
    return ["-------", f"-T{symbol}   -", "-     -", "-    Ж-", "-------"]


def test_prize_adds_score_and_disappears(
    build_game: Callable[..., Game]
) -> None:
    game = build_game(pickup_rows("$"), freeze=True)
    game.play_turn(direction=Direction.RIGHT)
    assert game.player.score == config.PRIZE_VALUE
    assert game.player.position == Point(2, 1)
    assert isinstance(game.field[Point(2, 1)], Floor)
    assert any("Приз" in message for message in game.pop_events())


def test_instant_shot_bonus_gives_charges(
    build_game: Callable[..., Game]
) -> None:
    game = build_game(pickup_rows("!"), freeze=True)
    game.play_turn(direction=Direction.RIGHT)
    assert game.player.instant_charges == config.INSTANT_SHOT_CHARGES


def test_freeze_bonus_freezes_enemies(build_game: Callable[..., Game]) -> None:
    game = build_game(pickup_rows("*"))
    game.play_turn(direction=Direction.RIGHT)
    # на цьому ж ході один «заморожений» хід ворогів уже витрачено
    assert game.freeze_turns == config.FREEZE_TURNS - 1


def test_immortality_bonus_and_its_expiry(
    build_game: Callable[..., Game]
) -> None:
    game = build_game(pickup_rows("@"), freeze=True)
    game.play_turn(direction=Direction.RIGHT)
    assert game.player.is_immortal
    assert game.player.immortal_turns == config.IMMORTAL_TURNS - 1
    for _ in range(config.IMMORTAL_TURNS):
        game.play_turn()
    assert not game.player.is_immortal


# --- зіткнення з ворогом ----------------------------------------------------

def test_bumping_into_enemy_hurts_player_but_does_not_move_him(
    build_game: Callable[..., Game]
) -> None:
    game = build_game(["-----", "-TЖ -", "-----"], freeze=True)
    game.play_turn(direction=Direction.RIGHT)
    assert game.player.health == config.PLAYER_HEALTH - config.ENEMY_DAMAGE
    assert game.player.position == Point(1, 1)
    assert any("врізався" in message for message in game.pop_events())


def test_immortal_player_ignores_collision_damage(
    build_game: Callable[..., Game]
) -> None:
    game = build_game(["-----", "-TЖ -", "-----"], freeze=True)
    game.player.make_immortal(5)
    game.play_turn(direction=Direction.RIGHT)
    assert game.player.health == config.PLAYER_HEALTH
    assert any("невразливий" in message for message in game.pop_events())


def test_adjacent_chasing_enemy_attacks(
    build_game: Callable[..., Game]
) -> None:
    game = build_game(["-----", "-TЖ -", "-----"], behavior=chaser)
    game.play_turn()
    assert game.player.health == config.PLAYER_HEALTH - config.ENEMY_DAMAGE
    assert any("атакує" in message for message in game.pop_events())


def test_chasing_enemy_approaches_the_player(
    build_game: Callable[..., Game]
) -> None:
    game = build_game(["-------", "-T   Ж-", "-------"], behavior=chaser)
    before = game.enemies[0].position.distance_to(game.player.position)
    game.play_turn()
    after = game.enemies[0].position.distance_to(game.player.position)
    assert after == before - 1


def test_enemies_never_overlap(build_game: Callable[..., Game]) -> None:
    rows = ["---------", "-T      -", "-  ЖЖЖ  -", "-       -", "---------"]
    game = build_game(rows, seed=3)
    for _ in range(40):
        if game.is_over:
            break
        game.play_turn()
        positions = [e.position for e in game.enemies]
        assert len(positions) == len(set(positions))
        assert game.player.position not in positions


# --- заморозка, детермінізм, годинник ----------------------------------------

def test_frozen_enemies_stand_still(build_game: Callable[..., Game]) -> None:
    game = build_game(OPEN_ROWS)
    game.freeze_enemies(3)
    start = [e.position for e in game.enemies]
    for _ in range(3):
        game.play_turn()
    assert [e.position for e in game.enemies] == start
    assert game.freeze_turns == 0


def test_same_seed_gives_the_same_game(build_game: Callable[..., Game]) -> None:
    def run(seed: int) -> list[Point]:
        game = build_game(OPEN_ROWS, seed=seed)
        for _ in range(15):
            if game.is_over:
                break
            game.play_turn()
        return [e.position for e in game.enemies]

    assert run(11) == run(11)


def test_clock_counts_only_active_time(
    build_game: Callable[..., Game], clock: FakeClock
) -> None:
    game = build_game(OPEN_ROWS, freeze=True)
    clock.advance(5)
    assert game.elapsed == 5
    game.pause()
    clock.advance(10)
    assert game.elapsed == 5
    game.resume()
    clock.advance(2)
    assert game.elapsed == 7


def test_paused_game_refuses_turns(open_game: Game) -> None:
    open_game.pause()
    assert open_game.paused
    with pytest.raises(GameStateError, match="паузі"):
        open_game.play_turn()
    open_game.resume()
    open_game.play_turn()
    assert open_game.turn == 1


def test_context_manager_stops_the_clock(
    build_game: Callable[..., Game], clock: FakeClock
) -> None:
    game = build_game(OPEN_ROWS, freeze=True)
    with pytest.raises(RuntimeError):
        with game:
            clock.advance(3)
            raise RuntimeError("щось пішло не так")
    clock.advance(100)
    assert game.elapsed == 3


def test_barricade_object_is_not_passable() -> None:
    barricade = Barricade(Point(1, 1))
    assert not barricade.passable
    assert barricade.health == config.BARRICADE_HEALTH
