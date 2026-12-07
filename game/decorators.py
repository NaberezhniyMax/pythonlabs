"""Декоратори методів двіжка: перевірка стану, вимір часу, журнал ходів."""

import functools
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING, Concatenate, ParamSpec, TypeVar

from .exceptions import GameError, GameStateError
from .logs import logger

if TYPE_CHECKING:
    from .engine import Game

P = ParamSpec("P")
R = TypeVar("R")


def requires_active_game(
    method: Callable[Concatenate["Game", P], R],
) -> Callable[Concatenate["Game", P], R]:
    """Перевіряє стан гри перед дією: не завершена й не на паузі."""

    @functools.wraps(method)
    def wrapper(self: "Game", /, *args: P.args, **kwargs: P.kwargs) -> R:
        if self.is_over:
            raise GameStateError("Партію завершено: ходити вже не можна")
        if self.paused:
            raise GameStateError("Гра на паузі: спершу продовж її")
        return method(self, *args, **kwargs)

    return wrapper


@dataclass
class TimingStats:
    """Статистика виконання: останній виклик, сумарний час, кількість викликів."""

    last: float = 0.0
    total: float = 0.0
    calls: int = 0


def timed(label: str | None = None) -> Callable[[Callable[P, R]], Callable[P, R]]:
    """Міряє час виконання. Статистика доступна як `функція.stats` (TimingStats)."""

    def decorator(func: Callable[P, R]) -> Callable[P, R]:
        name = label or func.__qualname__
        stats = TimingStats()

        @functools.wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            start = time.perf_counter()
            try:
                return func(*args, **kwargs)
            finally:
                stats.last = time.perf_counter() - start
                stats.total += stats.last
                stats.calls += 1
                logger.debug("%s: %.6f с", name, stats.last)

        setattr(wrapper, "stats", stats)
        return wrapper

    return decorator


def log_moves(
    method: Callable[Concatenate["Game", P], R],
) -> Callable[Concatenate["Game", P], R]:
    """Пише в журнал кожен хід і стан гри після нього (або причину відмови)."""

    @functools.wraps(method)
    def wrapper(self: "Game", /, *args: P.args, **kwargs: P.kwargs) -> R:
        arguments = ", ".join(
            [repr(a) for a in args] + [f"{k}={v!r}" for k, v in kwargs.items()]
        )
        try:
            result = method(self, *args, **kwargs)
        except GameError as error:
            logger.warning(
                "%s(%s) відхилено: %s", method.__name__, arguments, error
            )
            raise
        logger.info(
            "%s(%s): хід %d, HP %d, ворогів %d",
            method.__name__, arguments,
            self.turn, self.player.health, len(self.enemies),
        )
        return result

    return wrapper
