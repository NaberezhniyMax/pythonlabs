"""Журнал гри: логер «game» і контекстний менеджер, що пише його у файл."""

import logging
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from .exceptions import GameError

logger = logging.getLogger("game")


@contextmanager
def session_log(
    path: str | Path, level: int = logging.DEBUG
) -> Iterator[logging.Logger]:
    """Тимчасово пише журнал гри у файл; після блоку with файл закривається.

        with session_log("game.log"):
            ...  # усе, що логує гра, потрапляє у файл
    """
    try:
        handler = logging.FileHandler(path, encoding="utf-8")
    except OSError as error:
        raise GameError(f"Не вдалося відкрити журнал {path}: {error}") from error
    handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)s %(message)s")
    )
    previous_level = logger.level
    logger.setLevel(level)
    logger.addHandler(handler)
    try:
        yield logger
    finally:
        logger.removeHandler(handler)
        logger.setLevel(previous_level)
        handler.close()
