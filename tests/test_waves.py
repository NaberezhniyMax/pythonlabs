from collections.abc import Callable

import pytest

from game import config
from game.engine import Game
from game.objects import Floor
from game.waves import enemy_waves

WIDE = [
    "-------------",
    "-T          -",
    "-           -",
    "-          Ж-",
    "-------------",
]


def test_wave_spawns_when_field_is_cleared(
    build_game: Callable[..., Game]
) -> None:
    game = build_game(
        ["-------------", "-T         Ж-", "-           -", "-           -",
         "-------------"],
        wave_sizes=(2, 3),
    )
    assert game.waves_left == 2
    game.player.add_instant_charges(1)
    game.play_turn(fire=True)
    assert not game.is_won                    # попереду ще хвилі
    assert game.waves_left == 1
    assert len(game.enemies) == 2
    assert any("Нова хвиля" in m for m in game.pop_events())


def test_win_only_after_all_waves_are_beaten(
    build_game: Callable[..., Game]
) -> None:
    game = build_game(
        ["-------------", "-T         Ж-", "-------------"], wave_sizes=(1,)
    )
    game.player.add_instant_charges(2)
    game.freeze_enemies(100)
    game.play_turn(fire=True)
    assert game.waves_left == 0 and len(game.enemies) == 1 and not game.is_won
    game.play_turn(fire=True)
    assert game.is_won


def test_wave_enemies_spawn_on_free_floor_away_from_player(
    build_game: Callable[..., Game]
) -> None:
    game = build_game(WIDE, wave_sizes=(4,), seed=5)
    wave = next(enemy_waves(game, (4,)))
    positions = [e.position for e in wave]
    assert len(positions) == len(set(positions)) == 4
    for point in positions:
        assert isinstance(game.field[point], Floor)
        assert point != game.player.position
        assert point.distance_to(game.player.position) >= config.WAVE_MIN_DISTANCE


def test_enemy_waves_is_a_lazy_generator(build_game: Callable[..., Game]) -> None:
    game = build_game(WIDE, seed=1)
    waves = enemy_waves(game, (1, 2))
    assert iter(waves) is waves                # справжній генератор
    assert [len(w) for w in waves] == [1, 2]
    with pytest.raises(StopIteration):
        next(waves)


def test_wave_is_smaller_when_there_is_no_room(
    build_game: Callable[..., Game]
) -> None:
    game = build_game(["-----", "-T Ж-", "-----"], seed=1)
    wave = next(enemy_waves(game, (5,)))
    assert len(wave) < 5
