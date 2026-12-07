"""CLI і застосунок: замість консолі — скриптований FakeView."""

from collections.abc import Iterable, Sequence
from pathlib import Path

import pytest

from game import config
from game.app import App
from game.cli import parse_args
from game.engine import Game
from game.exceptions import GameError, LevelNotFoundError, RecordsError
from game.level import Level
from game.records import RecordStore
from game.view import ConsoleView


class FakeView(ConsoleView):
    """Відповідає за сценарієм і запамʼятовує, що йому показали."""

    def __init__(self, menu_choices: Iterable[int], commands: Iterable[str] = ()):
        self.menu_choices = iter(menu_choices)
        self.commands = iter(commands)
        self.messages: list[str] = []
        self.menus: list[str] = []

    def render(self, game: Game, title: str = "") -> None:
        pass

    def show_message(self, text: str) -> None:
        self.messages.append(text)

    def ask_menu(self, title: str, options: Sequence[str]) -> int:
        self.menus.append(title)
        return next(self.menu_choices)

    def ask_command(self) -> str:
        return next(self.commands)


@pytest.fixture
def records(tmp_path: Path) -> RecordStore:
    return RecordStore(tmp_path / "records.json")


# --- аргументи ----------------------------------------------------------------

def test_cli_defaults() -> None:
    args = parse_args([])
    assert (args.level, args.seed, args.waves, args.log) == (None, None, None, None)


def test_cli_parses_all_options() -> None:
    args = parse_args(
        ["--level", "3", "--seed", "42", "--waves", "2", "3", "--log", "g.log"]
    )
    assert (args.level, args.seed, args.waves, args.log) == (3, 42, [2, 3], "g.log")


@pytest.mark.parametrize(
    "argv",
    [["--level", "0"], ["--level", "abc"], ["--waves", "0"], ["--seed", "x"]],
)
def test_cli_rejects_bad_values(
    argv: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    with pytest.raises(SystemExit) as info:
        parse_args(argv)
    assert info.value.code == 2
    assert "error" in capsys.readouterr().err


# --- застосунок -----------------------------------------------------------------

def test_menu_exit(records: RecordStore) -> None:
    view = FakeView(menu_choices=[2])
    App(view=view, records=records).run()
    assert view.messages == ["Гру завершено."]


def test_pause_and_quit_returns_to_the_main_menu(records: RecordStore) -> None:
    # «Грати» → пауза → «Вийти» → головне меню → «Вийти»
    view = FakeView(menu_choices=[0, 1, 2], commands=["p"])
    App(view=view, records=records).run()
    assert view.menus == ["ТАНЧИКИ", "Пауза", "ТАНЧИКИ"]


def test_pause_then_continue_then_quit(records: RecordStore) -> None:
    view = FakeView(menu_choices=[0, 0, 1, 2], commands=["p", "w", "p"])
    App(view=view, records=records).run()
    assert view.menus.count("Пауза") == 2


def test_start_level_goes_straight_into_the_game(records: RecordStore) -> None:
    view = FakeView(menu_choices=[1, 2], commands=["q"])
    App(view=view, records=records).run(start_level=2)
    assert view.menus[0] == "Пауза"


@pytest.mark.parametrize("bad", [0, 99])
def test_start_level_out_of_range(records: RecordStore, bad: int) -> None:
    app = App(view=FakeView([]), records=records)
    with pytest.raises(LevelNotFoundError):
        app.run(start_level=bad)


def test_broken_level_files_are_reported_but_do_not_stop_the_game(
    tmp_path: Path, records: RecordStore, monkeypatch: pytest.MonkeyPatch
) -> None:
    levels = tmp_path / "levels"
    levels.mkdir()
    (levels / "bad.txt").write_text("name: X\n-----\n-T?Ж-\n-----\n", encoding="utf-8")
    monkeypatch.setattr(config, "LEVELS_DIR", levels)
    view = FakeView(menu_choices=[2])
    App(view=view, records=records).run()
    assert view.messages[0].startswith("Увага: рівень пропущено")
    assert view.messages[-1] == "Гру завершено."


def test_broken_records_file_is_reported(tmp_path: Path) -> None:
    path = tmp_path / "records.json"
    path.write_text("{ зіпсовано", encoding="utf-8")
    view = FakeView(menu_choices=[2])
    App(view=view, records=RecordStore(path)).run()
    assert "Рекорди почнуться з нуля" in view.messages[0]


def test_unwritable_records_do_not_crash_the_result_screen(
    tmp_path: Path,
) -> None:
    class FailingStore(RecordStore):
        def submit(
            self, level_index: int, score: int, seconds: float, won: bool
        ) -> tuple[bool, bool]:
            raise RecordsError("диск повний")

    view = FakeView(menu_choices=[])
    app = App(view=view, records=FailingStore(tmp_path / "r.json"))
    game = Game.from_level(Level.load_all()[0], seed=0)
    assert app._submit_result(0, game) == (False, False)
    assert view.messages == ["Увага: диск повний"]


def test_game_errors_inside_a_turn_are_shown_not_raised(
    records: RecordStore,
) -> None:
    # обробник клавіші кидає GameError — App має показати повідомлення й жити далі
    view = FakeView(menu_choices=[1, 2], commands=["w", "q"])
    app = App(view=view, records=records)
    app._handlers["w"] = lambda game: (_ for _ in ()).throw(GameError("зась"))
    app.run(start_level=1)
    assert "Хід неможливий: зась" in view.messages


# --- повна партія через App ----------------------------------------------------

@pytest.fixture
def tiny_levels(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Два рівні, де ворог стоїть впритул: одного пострілу досить для перемоги."""
    levels = tmp_path / "levels"
    levels.mkdir()
    for number in (1, 2):
        (levels / f"{number}.txt").write_text(
            f"name: Міні {number}\n----\n-TЖ-\n----\n", encoding="utf-8"
        )
    monkeypatch.setattr(config, "LEVELS_DIR", levels)
    return levels


def test_winning_a_level_saves_the_record_and_offers_the_next_one(
    tiny_levels: Path, records: RecordStore
) -> None:
    # Грати → (постріл = перемога) → «Наступний рівень» → постріл
    # → «У головне меню» → «Вийти»
    view = FakeView(menu_choices=[0, 0, 1, 2], commands=["f", "f"])
    App(view=view, records=records).run()
    assert records.get(0)["best_score"] == config.ENEMY_KILL_SCORE
    assert records.get(1)["best_score"] == config.ENEMY_KILL_SCORE
    assert view.menus == ["ТАНЧИКИ", "Що далі?", "Що далі?", "ТАНЧИКИ"]


def test_play_again_option_after_a_win(
    tiny_levels: Path, records: RecordStore
) -> None:
    # на останньому рівні «Наступного» немає: 0 = «Зіграти ще раз», 1 = у меню
    view = FakeView(menu_choices=[1, 2], commands=["f"])
    App(view=view, records=records).run(start_level=2)
    assert view.menus == ["Що далі?", "ТАНЧИКИ"]


def test_level_choice_menu_lists_records(
    tiny_levels: Path, records: RecordStore
) -> None:
    records.submit(0, 5, 2.5, won=True)
    view = FakeView(menu_choices=[1, 2, 2])      # Обрати рівень → Назад → Вийти
    app = App(view=view, records=records)
    app.run()
    assert view.menus == ["ТАНЧИКИ", "Обери рівень", "ТАНЧИКИ"]


# --- точка входу ------------------------------------------------------------------

def test_main_reports_unknown_level_and_exits_with_code_1(
    capsys: pytest.CaptureFixture[str], tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from game.cli import main

    monkeypatch.setattr(config, "RECORDS_FILE", str(tmp_path / "r.json"))
    with pytest.raises(SystemExit) as info:
        main(["--level", "99"])
    assert info.value.code == 1
    assert "Рівня 99 немає" in capsys.readouterr().err


def test_main_survives_end_of_input(
    capsys: pytest.CaptureFixture[str], tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from game.cli import main

    def eof(prompt: str = "") -> str:
        raise EOFError

    monkeypatch.setattr(config, "RECORDS_FILE", str(tmp_path / "r.json"))
    monkeypatch.setattr("builtins.input", eof)
    main(["--seed", "1"])
    assert "Гру завершено." in capsys.readouterr().out


def test_python_dash_m_game_runs_end_to_end(tmp_path: Path) -> None:
    import subprocess
    import sys

    root = Path(__file__).resolve().parent.parent
    result = subprocess.run(
        [sys.executable, "-m", "game", "--level", "99"],
        cwd=root, capture_output=True, text=True, input="",
    )
    assert result.returncode == 1
    assert "Рівня 99 немає" in result.stderr
