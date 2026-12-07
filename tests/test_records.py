import json
from pathlib import Path

import pytest

from game.exceptions import RecordsError
from game.records import RecordStore


@pytest.fixture
def store(tmp_path: Path) -> RecordStore:
    return RecordStore(tmp_path / "records.json")


def test_new_store_is_empty(store: RecordStore) -> None:
    assert store.load_error is None
    assert store.get(0) == {}


def test_first_result_sets_both_records_on_win(store: RecordStore) -> None:
    assert store.submit(0, 15, 12.34, won=True) == (True, True)
    assert store.get(0) == {"best_score": 15, "best_time": 12.3}


def test_time_is_recorded_only_for_a_win(store: RecordStore) -> None:
    assert store.submit(0, 5, 3.0, won=False) == (True, False)
    assert "best_time" not in store.get(0)


@pytest.mark.parametrize(
    ("score", "seconds", "expected"),
    [
        (10, 20.0, (False, False)),    # ні кращий рахунок, ні кращий час
        (20, 25.0, (True, False)),     # кращий рахунок, повільніше
        (10, 15.0, (False, True)),     # той самий рахунок, швидше
        (30, 10.0, (True, True)),
    ],
)
def test_only_improvements_count_as_records(
    store: RecordStore, score: int, seconds: float, expected: tuple[bool, bool]
) -> None:
    store.submit(0, 10, 20.0, won=True)
    assert store.submit(0, score, seconds, won=True) == expected


def test_records_survive_a_restart(tmp_path: Path) -> None:
    path = tmp_path / "records.json"
    RecordStore(path).submit(2, 40, 9.9, won=True)
    assert RecordStore(path).get(2) == {"best_score": 40, "best_time": 9.9}


def test_get_returns_a_copy(store: RecordStore) -> None:
    store.submit(0, 5, 1.0, won=True)
    store.get(0)["best_score"] = 999
    assert store.get(0)["best_score"] == 5


def test_broken_json_does_not_crash_and_keeps_the_cause(tmp_path: Path) -> None:
    path = tmp_path / "records.json"
    path.write_text("{ не json", encoding="utf-8")
    store = RecordStore(path)
    assert store.get(0) == {}
    assert isinstance(store.load_error, RecordsError)
    assert isinstance(store.load_error.__cause__, json.JSONDecodeError)


def test_non_object_json_is_reported(tmp_path: Path) -> None:
    path = tmp_path / "records.json"
    path.write_text("[1, 2, 3]", encoding="utf-8")
    assert isinstance(RecordStore(path).load_error, RecordsError)


def test_invalid_entries_are_filtered_out(tmp_path: Path) -> None:
    path = tmp_path / "records.json"
    path.write_text(
        json.dumps({
            "0": {"best_score": 10, "best_time": "швидко", "junk": 1},
            "1": {"best_score": True},
            "2": "не обʼєкт",
        }),
        encoding="utf-8",
    )
    store = RecordStore(path)
    assert store.get(0) == {"best_score": 10}
    assert store.get(1) == {}
    assert store.get(2) == {}


def test_unwritable_location_raises_records_error_and_leaves_no_temp(
    tmp_path: Path,
) -> None:
    store = RecordStore(tmp_path / "missing_dir" / "records.json")
    with pytest.raises(RecordsError) as info:
        store.submit(0, 5, 1.0, won=True)
    assert isinstance(info.value.__cause__, OSError)
    assert not list(tmp_path.rglob("*.tmp"))
    assert store.get(0)["best_score"] == 5      # у памʼяті рекорд лишився
