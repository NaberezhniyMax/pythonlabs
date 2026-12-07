import logging
from pathlib import Path

import pytest

from game.exceptions import GameError, LevelFormatError
from game.files import open_text
from game.logs import logger, session_log


def test_open_text_reads_and_writes_utf8(tmp_path: Path) -> None:
    path = tmp_path / "a.txt"
    with open_text(path, "w") as file:
        file.write("привіт")
    with open_text(path) as file:
        assert file.read() == "привіт"


def test_open_text_converts_os_errors_and_keeps_the_cause(tmp_path: Path) -> None:
    with pytest.raises(LevelFormatError) as info:
        with open_text(tmp_path / "none.txt", error=LevelFormatError):
            pass
    assert isinstance(info.value.__cause__, FileNotFoundError)
    assert "none.txt" in str(info.value)


def test_open_text_defaults_to_game_error(tmp_path: Path) -> None:
    with pytest.raises(GameError):
        with open_text(tmp_path / "none.txt"):
            pass


def test_open_text_closes_the_file(tmp_path: Path) -> None:
    path = tmp_path / "a.txt"
    path.write_text("x", encoding="utf-8")
    with open_text(path) as file:
        pass
    assert file.closed


def test_session_log_writes_only_inside_the_block(tmp_path: Path) -> None:
    path = tmp_path / "game.log"
    handlers_before = list(logger.handlers)
    level_before = logger.level
    with session_log(path):
        logger.info("усередині")
    logger.info("зовні")
    text = path.read_text(encoding="utf-8")
    assert "усередині" in text and "зовні" not in text
    assert logger.handlers == handlers_before
    assert logger.level == level_before


def test_session_log_cleans_up_even_on_error(tmp_path: Path) -> None:
    handlers_before = list(logger.handlers)
    with pytest.raises(RuntimeError):
        with session_log(tmp_path / "g.log", level=logging.INFO):
            raise RuntimeError
    assert logger.handlers == handlers_before


def test_session_log_reports_unopenable_file(tmp_path: Path) -> None:
    with pytest.raises(GameError) as info:
        with session_log(tmp_path / "no_dir" / "g.log"):
            pass
    assert isinstance(info.value.__cause__, OSError)
