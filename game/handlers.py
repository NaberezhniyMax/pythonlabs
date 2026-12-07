"""Обробники клавіш: фабрика замикань «команда → дія над грою»."""

from collections.abc import Callable
from typing import TYPE_CHECKING

from .geometry import Direction, Point

if TYPE_CHECKING:
    from .engine import Game

KeyHandler = Callable[["Game"], None]


def make_key_handler(
    direction: Point | None = None, fire: bool = False
) -> KeyHandler:
    """Створює обробник, що памʼятає напрямок чи вогонь у замиканні."""

    def handler(game: "Game") -> None:
        game.play_turn(direction=direction, fire=fire)

    handler.__name__ = "fire" if fire else "move" if direction else "skip"
    return handler


def build_key_handlers() -> dict[str, KeyHandler]:
    """Словник «латинська клавіша → обробник» для w/a/s/d та f."""
    handlers = {
        key: make_key_handler(direction=direction)
        for key, direction in Direction.commands().items()
    }
    handlers["f"] = make_key_handler(fire=True)
    return handlers


skip_turn = make_key_handler()   # будь-яка інша клавіша = пропуск ходу
