"""Рекорди: найкращий рахунок і час кожного рівня (JSON-файл)."""

import json
import os
from pathlib import Path

from . import config
from .exceptions import RecordsError
from .files import open_text

# Рекорд одного рівня: {"best_score": ..., "best_time": ...} (ключів може не бути)
LevelRecord = dict[str, float]


class RecordStore:
    """Найкращий рахунок і найкращий час проходження кожного рівня (JSON-файл).

    Зіпсований чи відсутній файл не валить гру: рекорди починаються з нуля,
    а причина лишається в load_error, щоб застосунок міг попередити гравця.
    """

    _KEYS: tuple[str, ...] = ("best_score", "best_time")

    def __init__(self, path: str | Path | None = None) -> None:
        default = Path(__file__).resolve().parent.parent / config.RECORDS_FILE
        self._path = Path(path) if path is not None else default
        self.load_error: RecordsError | None = None
        try:
            self._data = self._load()
        except RecordsError as error:
            self._data = {}
            self.load_error = error

    def _load(self) -> dict[str, LevelRecord]:
        """Читає файл. Немає файлу — порожні рекорди; зіпсований — RecordsError."""
        if not self._path.exists():
            return {}
        try:
            with open_text(self._path, error=RecordsError) as file:
                raw = json.load(file)
        except ValueError as error:
            raise RecordsError(
                f"Файл рекордів {self._path.name} не прочитано: {error}"
            ) from error
        if not isinstance(raw, dict):
            raise RecordsError(
                f"Файл рекордів {self._path.name}: очікувався обʼєкт JSON"
            )

        data: dict[str, LevelRecord] = {}
        for level, entry in raw.items():
            if isinstance(entry, dict):
                data[str(level)] = {
                    key: value
                    for key, value in entry.items()
                    if key in self._KEYS
                    and isinstance(value, (int, float))
                    and not isinstance(value, bool)
                }
        return data

    def _save(self) -> None:
        """Атомарний запис: спершу тимчасовий файл, потім підміна."""
        temp = self._path.with_name(self._path.name + ".tmp")
        try:
            with open_text(temp, "w", error=RecordsError) as file:
                json.dump(self._data, file, ensure_ascii=False, indent=2)
            os.replace(temp, self._path)
        except OSError as error:
            raise RecordsError(
                f"Не вдалося записати рекорди в {self._path.name}: {error}"
            ) from error
        finally:
            # якщо щось пішло не так, тимчасовий файл не лишається на диску
            if temp.exists():
                temp.unlink(missing_ok=True)

    def get(self, level_index: int) -> LevelRecord:
        """{'best_score': int, 'best_time': float} (ключів може не бути)."""
        return dict(self._data.get(str(level_index), {}))

    def submit(
        self, level_index: int, score: int, seconds: float, won: bool
    ) -> tuple[bool, bool]:
        """Записує результат партії.

        Рахунок рахується завжди, час — лише за перемогу.
        Повертає (новий_рекорд_рахунку, новий_рекорд_часу).
        Якщо файл не вдалося записати — RecordsError (рекорд у памʼяті зберігається).
        """
        entry = self._data.setdefault(str(level_index), {})

        new_score = score > entry.get("best_score", -1)
        if new_score:
            entry["best_score"] = score

        new_time = won and seconds < entry.get("best_time", float("inf"))
        if new_time:
            entry["best_time"] = round(seconds, 1)

        if new_score or new_time:
            self._save()
        return new_score, new_time
