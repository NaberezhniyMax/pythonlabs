import logging
from collections.abc import Callable
from dataclasses import dataclass

import pytest

from game.decorators import TimingStats, log_moves, requires_active_game, timed
from game.engine import Game
from game.exceptions import GameStateError, InvalidMoveError
from game.geometry import Direction, Point


@dataclass
class FakeGame:
    is_over: bool = False
    paused: bool = False

    @requires_active_game
    def act(self, value: int) -> int:
        """Подвоює значення."""
        return value * 2


@pytest.mark.parametrize(
    ("state", "message"),
    [
        ({"is_over": True}, "завершено"),
        ({"paused": True}, "паузі"),
    ],
)
def test_requires_active_game_blocks_inactive_states(
    state: dict[str, bool], message: str
) -> None:
    with pytest.raises(GameStateError, match=message):
        FakeGame(**state).act(2)


def test_requires_active_game_passes_arguments_and_result() -> None:
    assert FakeGame().act(21) == 42


def test_decorators_keep_function_metadata() -> None:
    assert FakeGame.act.__name__ == "act"
    assert FakeGame.act.__doc__ == "Подвоює значення."
    assert Game.play_turn.__name__ == "play_turn"


def test_timed_collects_statistics() -> None:
    @timed("додавання")
    def add(a: int, b: int) -> int:
        return a + b

    assert add(1, 2) == 3
    assert add(b=5, a=5) == 10
    stats = getattr(add, "stats")
    assert isinstance(stats, TimingStats)
    assert stats.calls == 2
    assert stats.last >= 0 and stats.total >= stats.last


def test_timed_counts_calls_that_raise() -> None:
    @timed()
    def boom() -> None:
        raise ValueError

    with pytest.raises(ValueError):
        boom()
    assert getattr(boom, "stats").calls == 1


def test_timed_is_applied_to_play_turn(open_game: Game) -> None:
    stats: TimingStats = getattr(Game.play_turn, "stats")
    before = stats.calls
    open_game.play_turn()
    assert stats.calls == before + 1


def test_log_moves_writes_turn_state(
    open_game: Game, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.INFO, logger="game"):
        open_game.play_turn(direction=Direction.UP)
    assert any(
        "play_turn" in r.message and "хід 1" in r.message for r in caplog.records
    )


def test_log_moves_logs_rejected_moves_and_reraises(
    open_game: Game, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.WARNING, logger="game"):
        with pytest.raises(InvalidMoveError):
            open_game.play_turn(direction=Point(5, 5))
    assert any("відхилено" in r.message for r in caplog.records)


def test_log_moves_can_wrap_any_method() -> None:
    @dataclass
    class Dummy:
        turn: int = 3

        @property
        def player(self) -> "Dummy":
            return self

        @property
        def health(self) -> int:
            return 9

        @property
        def enemies(self) -> tuple[()]:
            return ()

        def step(self) -> str:
            return "ok"

    wrapped: Callable[[Dummy], str] = log_moves(Dummy.step)  # type: ignore[arg-type]
    assert wrapped(Dummy()) == "ok"
