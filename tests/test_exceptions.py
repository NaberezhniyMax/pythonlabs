import pytest

from game.exceptions import (
    GameError,
    GameStateError,
    InvalidMoveError,
    LevelFormatError,
    LevelNotFoundError,
    RecordsError,
)


@pytest.mark.parametrize(
    "error",
    [GameStateError, InvalidMoveError, LevelFormatError,
     LevelNotFoundError, RecordsError],
)
def test_all_game_errors_share_one_base(error: type[GameError]) -> None:
    assert issubclass(error, GameError)
    with pytest.raises(GameError):
        raise error("щось не так")


def test_raise_from_preserves_the_original_cause() -> None:
    def parse() -> None:
        try:
            int("не число")
        except ValueError as exc:
            raise LevelFormatError("зламаний рівень") from exc

    with pytest.raises(LevelFormatError) as info:
        parse()
    assert isinstance(info.value.__cause__, ValueError)
