"""Рівень: назва й текстова карта з перевіркою."""

from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import overload

from . import config
from .exceptions import LevelFormatError
from .files import open_text
from .objects import GameObject


class Level:
    """Рівень: назва й карта з тексту (файл game/levels/*.txt або config.LEVELS).

    Карта перевіряється при створенні: однакова ширина рядків, відомі символи,
    стіни по периметру, один гравець і хоча б один ворог. Будь-яка проблема
    — це LevelFormatError.
    """

    def __init__(self, name: str, rows: Iterable[str]) -> None:
        self._name = name
        self._rows = tuple(rows)
        self._validate()

    # --- завантаження -----------------------------------------------------

    @classmethod
    def from_file(cls, path: str | Path) -> "Level":
        """Читає рівень із текстового файлу.

        Перший рядок — «name: Назва», далі рядки карти.
        Будь-яка помилка читання перетворюється на LevelFormatError.
        """
        path = Path(path)
        with open_text(path, error=LevelFormatError) as file:
            lines = file.read().splitlines()

        if not lines or not lines[0].startswith(config.LEVEL_NAME_PREFIX):
            raise LevelFormatError(
                f"{path.name}: перший рядок має бути «{config.LEVEL_NAME_PREFIX} …»"
            )
        name = lines[0][len(config.LEVEL_NAME_PREFIX):].strip() or path.stem
        return cls(name, lines[1:])

    @classmethod
    def load_all(
        cls,
        directory: str | Path | None = None,
        errors: list[LevelFormatError] | None = None,
    ) -> list["Level"]:
        """Усі рівні з теки (за замовчуванням game/levels), за порядком імен.

        Зіпсовані файли пропускаються: їхні помилки додаються до списку
        errors (якщо його передано). Якщо жодного рівня з файлів не вийшло,
        беруться вбудовані config.LEVELS.
        """
        folder = Path(directory) if directory is not None else config.LEVELS_DIR
        levels: list[Level] = []
        for path in sorted(folder.glob(config.LEVEL_FILE_MASK)):
            try:
                levels.append(cls.from_file(path))
            except LevelFormatError as error:
                if errors is not None:
                    errors.append(error)
        if not levels:
            levels = [cls(**data) for data in config.LEVELS]
        return levels

    # --- властивості ------------------------------------------------------

    @property
    def name(self) -> str:
        return self._name

    @property
    def rows(self) -> tuple[str, ...]:
        return self._rows

    @property
    def width(self) -> int:
        return len(self._rows[0])

    @property
    def height(self) -> int:
        return len(self._rows)

    def __len__(self) -> int:
        return len(self._rows)

    @overload
    def __getitem__(self, index: int) -> str: ...

    @overload
    def __getitem__(self, index: slice) -> tuple[str, ...]: ...

    def __getitem__(self, index: int | slice) -> str | tuple[str, ...]:
        """level[y] — рядок карти, level[a:b] — кортеж рядків."""
        return self._rows[index]

    def __iter__(self) -> Iterator[str]:
        return iter(self._rows)

    def _validate(self) -> None:
        rows = self._rows
        if not rows:
            raise LevelFormatError(f"Рівень «{self._name}» порожній")

        known = set(GameObject.by_symbol()) - {config.BULLET}
        width = len(rows[0])
        for y, row in enumerate(rows, start=1):
            if len(row) != width:
                raise LevelFormatError(
                    f"«{self._name}», рядок {y}: ширина {len(row)}, потрібно {width}"
                )
            for x, char in enumerate(row, start=1):
                if char not in known:
                    raise LevelFormatError(
                        f"«{self._name}», рядок {y}, колонка {x}: "
                        f"невідомий символ {char!r}"
                    )
            if row[0] != config.WALL or row[-1] != config.WALL:
                raise LevelFormatError(
                    f"«{self._name}», рядок {y}: немає стіни збоку"
                )

        if set(rows[0]) != {config.WALL} or set(rows[-1]) != {config.WALL}:
            raise LevelFormatError(f"«{self._name}»: верх і низ мають бути зі стін")

        text = "".join(rows)
        if text.count(config.PLAYER) != 1:
            raise LevelFormatError(f"«{self._name}»: має бути рівно один гравець")
        if text.count(config.ENEMY) < 1:
            raise LevelFormatError(f"«{self._name}»: потрібен хоча б один ворог")

    def __repr__(self) -> str:
        return f"Level({self._name!r}, {self.width}x{self.height})"
