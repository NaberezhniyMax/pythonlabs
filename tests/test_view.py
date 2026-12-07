"""Консольний вигляд перевіряємо окремо: input() підмінено, print() перехоплено."""

from collections.abc import Callable, Iterator

import pytest

from game.engine import Game
from game.view import ConsoleView


def feed(monkeypatch: pytest.MonkeyPatch, answers: list[str]) -> None:
    iterator: Iterator[str] = iter(answers)
    monkeypatch.setattr("builtins.input", lambda prompt="": next(iterator))


@pytest.mark.parametrize(
    ("typed", "expected"),
    [("w", "w"), ("Ц", "w"), ("ф", "a"), ("ы", "s"), ("в", "d"),
     ("а", "f"), ("з", "p"), ("й", "q"), ("  F ", "f"), ("zzz", "zzz")],
)
def test_ask_command_understands_ukrainian_and_russian_layouts(
    monkeypatch: pytest.MonkeyPatch, typed: str, expected: str
) -> None:
    feed(monkeypatch, [typed])
    assert ConsoleView().ask_command() == expected


def test_ask_menu_survives_bad_input(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    feed(monkeypatch, ["abc", "", "0", "7", "2"])
    assert ConsoleView().ask_menu("Меню", ["Раз", "Два", "Три"]) == 1
    output = capsys.readouterr().out
    assert output.count("Введи номер зі списку.") == 4
    assert "1. Раз" in output


def test_render_draws_field_and_status(
    open_game: Game, capsys: pytest.CaptureFixture[str]
) -> None:
    ConsoleView().render(open_game, "Заголовок")
    lines = capsys.readouterr().out.splitlines()
    assert "Заголовок" in lines
    assert "-  T  -" in lines and "-    Ж-" in lines
    assert any(line.startswith("Ворогів: 1 | HP: 3/3") for line in lines)


def test_render_shows_active_bonuses(
    open_game: Game, capsys: pytest.CaptureFixture[str]
) -> None:
    open_game.player.add_instant_charges(2)
    open_game.player.make_immortal(4)
    ConsoleView().render(open_game)
    out = capsys.readouterr().out
    assert "миттєві постріли: 2" in out and "безсмертя: 4" in out
    assert "заморозка" in out        # open_game заморожений


@pytest.mark.parametrize(
    ("entry", "expected"),
    [({}, "ще не пройдено"),
     ({"best_score": 10}, "рекорд: рахунок 10"),
     ({"best_score": 10, "best_time": 3.5}, "рекорд: рахунок 10, час 3.5 с")],
)
def test_describe_record(entry: dict[str, float], expected: str) -> None:
    assert ConsoleView().describe_record(entry) == expected


def test_show_result_for_win_and_loss(
    build_game: Callable[..., Game], capsys: pytest.CaptureFixture[str]
) -> None:
    game = build_game(["----", "-TЖ-", "----"], freeze=True)
    game.play_turn(fire=True)
    ConsoleView().show_result(game, new_score=True, new_time=True)
    out = capsys.readouterr().out
    assert "Перемога!" in out and "Новий найкращий рахунок!" in out
    assert "Новий рекорд часу" in out

    lost = build_game(["----", "-TЖ-", "----"], freeze=True)
    lost.player.take_damage(3)
    ConsoleView().show_result(lost, new_score=False, new_time=False)
    assert "Ти програв" in capsys.readouterr().out


def test_show_events_and_message(capsys: pytest.CaptureFixture[str]) -> None:
    view = ConsoleView()
    view.show_events(["раз", "два"])
    view.show_message("три")
    assert capsys.readouterr().out.splitlines() == ["раз", "два", "три"]
