from pathlib import Path

import pytest

from game import config
from game.exceptions import LevelFormatError
from game.level import Level

GOOD = ["-----", "-T Ж-", "-----"]


def test_valid_level_exposes_size_and_sequence_protocol() -> None:
    level = Level("Тест", GOOD)
    assert (level.name, level.width, level.height) == ("Тест", 5, 3)
    assert len(level) == 3
    assert level[1] == "-T Ж-"
    assert level[0:2] == ("-----", "-T Ж-")
    assert list(level) == GOOD


@pytest.mark.parametrize(
    ("rows", "message"),
    [
        ([], "порожній"),
        (["-----", "-T Ж-", "----"], "ширина"),
        (["-----", "-T?Ж-", "-----"], "невідомий символ"),
        (["-----", "T  Ж-", "-----"], "немає стіни збоку"),
        (["--#--", "-T Ж-", "-----"], "верх і низ"),
        (["-----", "-  Ж-", "-----"], "рівно один гравець"),
        (["-----", "-TTЖ-", "-----"], "рівно один гравець"),
        (["-----", "-T  -", "-----"], "хоча б один ворог"),
    ],
    ids=["empty", "width", "symbol", "side-wall", "top", "no-player",
         "two-players", "no-enemy"],
)
def test_broken_maps_raise_level_format_error(
    rows: list[str], message: str
) -> None:
    with pytest.raises(LevelFormatError, match=message):
        Level("Тест", rows)


def write(path: Path, text: str) -> Path:
    path.write_text(text, encoding="utf-8")
    return path


def test_from_file_reads_name_and_rows(tmp_path: Path) -> None:
    path = write(tmp_path / "a.txt", "name: Мій рівень\n-----\n-T Ж-\n-----\n")
    level = Level.from_file(path)
    assert level.name == "Мій рівень"
    assert level.rows == ("-----", "-T Ж-", "-----")


def test_from_file_uses_file_name_when_title_is_empty(tmp_path: Path) -> None:
    path = write(tmp_path / "secret.txt", "name:\n-----\n-T Ж-\n-----\n")
    assert Level.from_file(path).name == "secret"


def test_missing_file_is_wrapped_and_keeps_cause(tmp_path: Path) -> None:
    with pytest.raises(LevelFormatError) as info:
        Level.from_file(tmp_path / "nope.txt")
    assert isinstance(info.value.__cause__, FileNotFoundError)


def test_undecodable_file_is_wrapped(tmp_path: Path) -> None:
    path = tmp_path / "bad.txt"
    path.write_bytes(b"name: \xff\xfe\n")
    with pytest.raises(LevelFormatError) as info:
        Level.from_file(path)
    assert isinstance(info.value.__cause__, UnicodeDecodeError)


def test_file_without_title_line_is_rejected(tmp_path: Path) -> None:
    path = write(tmp_path / "x.txt", "-----\n-T Ж-\n-----\n")
    with pytest.raises(LevelFormatError, match="name:"):
        Level.from_file(path)


def test_load_all_skips_broken_files_and_reports_them(tmp_path: Path) -> None:
    write(tmp_path / "1.txt", "name: Перший\n-----\n-T Ж-\n-----\n")
    write(tmp_path / "2.txt", "name: Зламаний\n-----\n-T?Ж-\n-----\n")
    write(tmp_path / "3.txt", "name: Третій\n-----\n-TЖ -\n-----\n")
    errors: list[LevelFormatError] = []
    levels = Level.load_all(tmp_path, errors)
    assert [lv.name for lv in levels] == ["Перший", "Третій"]
    assert len(errors) == 1 and "невідомий символ" in str(errors[0])


@pytest.mark.parametrize("make_dir", [True, False], ids=["empty", "missing"])
def test_load_all_falls_back_to_builtin_levels(
    tmp_path: Path, make_dir: bool
) -> None:
    folder = tmp_path / "levels"
    if make_dir:
        folder.mkdir()
    levels = Level.load_all(folder)
    assert [lv.name for lv in levels] == [d["name"] for d in config.LEVELS]


def test_shipped_level_files_are_valid() -> None:
    files = sorted(config.LEVELS_DIR.glob(config.LEVEL_FILE_MASK))
    assert files
    for path in files:
        assert Level.from_file(path).height >= 3
