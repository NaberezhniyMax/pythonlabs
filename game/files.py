"""Робота з файлами: усе лише через with, помилки — у наші винятки."""

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import TextIO, cast

from .exceptions import GameError


@contextmanager
def open_text(
    path: str | Path,
    mode: str = "r",
    *,
    error: type[GameError] = GameError,
) -> Iterator[TextIO]:
    """open() у кодуванні UTF-8, де OSError/UnicodeError стає винятком `error`.

        with open_text(path, error=LevelFormatError) as file:
            text = file.read()
    """
    try:
        with open(path, mode, encoding="utf-8") as file:
            yield cast(TextIO, file)
    except (OSError, UnicodeError) as exc:
        raise error(f"{getattr(path, 'name', path)}: {exc}") from exc
