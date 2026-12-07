import pytest

from game.geometry import Direction, Point


def test_point_is_immutable_and_hashable() -> None:
    point = Point(2, 3)
    with pytest.raises(AttributeError):
        point.x = 5  # type: ignore[misc]
    assert {Point(1, 1), Point(1, 1)} == {Point(1, 1)}


@pytest.mark.parametrize(
    ("a", "b", "expected"),
    [
        (Point(0, 0), Point(0, 0), 0),
        (Point(0, 0), Point(3, 4), 7),
        (Point(5, 1), Point(2, 3), 5),
    ],
)
def test_manhattan_distance(a: Point, b: Point, expected: int) -> None:
    assert a.distance_to(b) == expected
    assert Point.manhattan(a, b) == expected
    assert b.distance_to(a) == expected


def test_add_unpack_and_ordering() -> None:
    x, y = Point(1, 2) + Direction.RIGHT
    assert (x, y) == (2, 2)
    # порівняння «по рядках»: спочатку y, потім x
    assert Point(9, 0) < Point(0, 1)
    assert sorted([Point(2, 1), Point(1, 1), Point(5, 0)]) == [
        Point(5, 0), Point(1, 1), Point(2, 1),
    ]


def test_add_rejects_foreign_types() -> None:
    with pytest.raises(TypeError):
        Point(0, 0) + 5  # type: ignore[operator]


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ("w", Direction.UP),
        ("s", Direction.DOWN),
        ("a", Direction.LEFT),
        ("d", Direction.RIGHT),
        ("x", None),
        ("", None),
    ],
)
def test_direction_from_command(command: str, expected: Point | None) -> None:
    assert Direction.from_command(command) == expected


def test_commands_returns_a_copy() -> None:
    commands = Direction.commands()
    commands.clear()
    assert Direction.commands()
