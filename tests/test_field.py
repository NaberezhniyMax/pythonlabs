import pytest

from game.field import Field
from game.geometry import Point
from game.objects import Barricade, Floor, Wall


@pytest.fixture
def field() -> Field:
    return Field(5, 4)


def test_border_is_wall_and_inside_is_floor(field: Field) -> None:
    assert isinstance(field[Point(0, 0)], Wall)
    assert isinstance(field[Point(4, 3)], Wall)
    assert isinstance(field[Point(2, 2)], Floor)


@pytest.mark.parametrize(("width", "height"), [(2, 5), (5, 2), (0, 0)])
def test_too_small_field_is_rejected(width: int, height: int) -> None:
    with pytest.raises(ValueError):
        Field(width, height)


def test_sequence_protocol(field: Field) -> None:
    assert len(field) == 20
    assert sum(1 for _ in field) == 20
    assert Point(1, 1) in field
    assert Point(5, 0) not in field
    assert Point(-1, 0) not in field
    assert len(list(reversed(field))) == 20


def test_indexing_by_row_and_slice(field: Field) -> None:
    row = field[1]
    assert len(row) == 5 and isinstance(row[0], Wall)
    rows = field[1:3]
    assert len(rows) == 2 and all(len(r) == 5 for r in rows)
    assert field[-1] == field[3]
    assert len(field[::2]) == 2


def test_indexing_errors(field: Field) -> None:
    with pytest.raises(IndexError):
        field[Point(10, 10)]
    with pytest.raises(IndexError):
        field[10]
    with pytest.raises(TypeError):
        field["a"]  # type: ignore[call-overload]


def test_setitem_validates_position(field: Field) -> None:
    field[Point(2, 2)] = Barricade(Point(2, 2))
    assert isinstance(field[Point(2, 2)], Barricade)
    with pytest.raises(ValueError):
        field[Point(1, 1)] = Barricade(Point(2, 2))
    with pytest.raises(IndexError):
        field[Point(9, 9)] = Barricade(Point(9, 9))


def test_clear_replaces_with_floor(field: Field) -> None:
    field[Point(2, 2)] = Barricade(Point(2, 2))
    field.clear(Point(2, 2))
    assert isinstance(field[Point(2, 2)], Floor)


def test_iter_points_is_lazy_generator_in_row_order(field: Field) -> None:
    points = field.iter_points()
    assert next(points) == Point(0, 0)
    assert next(points) == Point(1, 0)
    assert len(list(field.iter_points())) == 20


def test_find_all_filters_by_type(field: Field) -> None:
    assert sum(1 for _ in field.find_all(Wall)) == 14
    assert sum(1 for _ in field.find_all(Floor)) == 6


def test_passable_neighbors_skip_walls_and_obstacles(field: Field) -> None:
    field[Point(2, 1)] = Barricade(Point(2, 1))
    assert set(field.passable_neighbors(Point(1, 1))) == {Point(1, 2)}
    assert set(field.passable_neighbors(Point(2, 2))) == {
        Point(1, 2), Point(3, 2),
    }
