"""Застосунок: головне меню, вибір рівня, пауза, цикл гри."""

from collections.abc import Sequence
from contextlib import AbstractContextManager, nullcontext
from pathlib import Path

from . import config
from .engine import Game
from .exceptions import GameError, LevelFormatError, LevelNotFoundError, RecordsError
from .handlers import build_key_handlers, skip_turn
from .level import Level
from .logs import session_log
from .records import RecordStore
from .view import ConsoleView


class App:
    """Звʼязує двіжок, рекорди та консоль: екрани й переходи між ними."""

    def __init__(
        self,
        view: ConsoleView | None = None,
        records: RecordStore | None = None,
        seed: int | None = None,
        wave_sizes: Sequence[int] = config.WAVE_SIZES,
        log_path: str | Path | None = None,
    ) -> None:
        self._view = view or ConsoleView()
        self._records = records or RecordStore()
        self._level_errors: list[LevelFormatError] = []
        self._levels = Level.load_all(errors=self._level_errors)
        self._seed = seed
        self._wave_sizes = tuple(wave_sizes)
        self._log_path = log_path
        self._handlers = build_key_handlers()

    def run(self, start_level: int | None = None) -> None:
        """Головне меню: Грати / Обрати рівень / Вийти.

        start_level (з 1) — одразу почати з цього рівня, а потім у меню.
        """
        if start_level is not None and not 1 <= start_level <= len(self._levels):
            raise LevelNotFoundError(
                f"Рівня {start_level} немає: доступні рівні від 1 до {len(self._levels)}"
            )
        self._show_startup_warnings()
        # журнал ходів пишеться у файл лише на час роботи застосунку
        log: AbstractContextManager[object] = (
            session_log(self._log_path) if self._log_path else nullcontext()
        )
        with log:
            if start_level is not None:
                self._play_levels(start_level - 1)
            while True:
                choice = self._view.ask_menu(
                    "ТАНЧИКИ", ["Грати", "Обрати рівень", "Вийти"]
                )
                if choice == 0:
                    self._play_levels(0)
                elif choice == 1:
                    index = self._choose_level()
                    if index is not None:
                        self._play_levels(index)
                else:
                    self._view.show_message("Гру завершено.")
                    return

    def _show_startup_warnings(self) -> None:
        """Повідомляє про зіпсовані рівні та файл рекордів (гра від цього не падає)."""
        for error in self._level_errors:
            self._view.show_message(f"Увага: рівень пропущено. {error}")
        load_error = self._records.load_error
        if load_error is not None:
            self._view.show_message(f"Увага: {load_error}. Рекорди почнуться з нуля.")

    def _choose_level(self) -> int | None:
        """Меню вибору рівня. Повертає індекс або None (назад)."""
        labels = [
            f"{level.name} ({self._view.describe_record(self._records.get(i))})"
            for i, level in enumerate(self._levels)
        ]
        labels.append("Назад")
        choice = self._view.ask_menu("Обери рівень", labels)
        return None if choice == len(self._levels) else choice

    def _play_levels(self, index: int | None) -> None:
        """Грає рівні один за одним, поки гравець не вийде в головне меню."""
        while index is not None:
            won = self._play(index)
            index = None if won is None else self._after_game(index, won)

    def _after_game(self, index: int, won: bool) -> int | None:
        """Меню після партії. Повертає індекс рівня для гри чи None (в меню)."""
        options: list[tuple[str, int | None]] = []
        if won and index + 1 < len(self._levels):
            options.append(("Наступний рівень", index + 1))
        options.append(("Зіграти ще раз", index))
        options.append(("У головне меню", None))
        choice = self._view.ask_menu("Що далі?", [text for text, _ in options])
        return options[choice][1]

    def _play(self, index: int) -> bool | None:
        """Одна партія. Повертає True/False (перемога/поразка) або None (вихід з паузи)."""
        view = self._view
        level = self._levels[index]
        title = f"Рівень {index + 1}: {level.name}"

        game = Game.from_level(level, seed=self._seed, wave_sizes=self._wave_sizes)
        with game:   # вихід з with зупиняє годинник за будь-яких обставин
            while True:
                view.render(game, title)
                command = view.ask_command()

                if command in ("p", "q"):
                    game.pause()
                    choice = view.ask_menu("Пауза", ["Продовжити", "Вийти"])
                    if choice == 1:
                        return None
                    game.resume()
                    continue

                # обробник — замикання; будь-яка інша клавіша = пропуск ходу
                handler = self._handlers.get(command, skip_turn)
                try:
                    handler(game)
                except GameError as error:
                    view.show_message(f"Хід неможливий: {error}")
                    continue
                view.show_events(game.pop_events())

                if game.is_over:
                    view.render(game, title)
                    new_score, new_time = self._submit_result(index, game)
                    view.show_result(game, new_score, new_time)
                    return game.is_won

    def _submit_result(self, index: int, game: Game) -> tuple[bool, bool]:
        """Записує рекорд; якщо файл недоступний — попереджає, а не падає."""
        try:
            return self._records.submit(
                index, game.player.score, game.elapsed, game.is_won
            )
        except RecordsError as error:
            self._view.show_message(f"Увага: {error}")
            return False, False
