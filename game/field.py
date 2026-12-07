"""Поле: сітка статичних клітинок."""

from collections.abc import Iterator
from typing import TypeVar, overload

from .geometry import Direction, Point
from .objects import Floor, GameObject, Wall

T = TypeVar("T", bound=GameObject)


class Field:
    """Сітка статичних клітинок (стіни, барикади, підлога, предмети)."""

    def __init__(self, width: int, height: int) -> None:
        if width < 3 or height < 3:
            raise ValueError("Поле має бути не менше 3×3")
        self._width = width
        self._height = height
        self._cells: list[list[GameObject]] = []
        for y in range(height):
            row: list[GameObject] = []
            for x in range(width):
                point = Point(x, y)
                border = x in (0, width - 1) or y in (0, height - 1)
                row.append(Wall(point) if border else Floor(point))
            self._cells.append(row)

    @property
    def width(self) -> int:
        return self._width

    @property
    def height(self) -> int:
        return self._height

    def clear(self, point: Point) -> None:
        """Замінює клітинку на порожню підлогу."""
        self[point] = Floor(point)

    def __len__(self) -> int:
        return self._width * self._height

    def __iter__(self) -> Iterator[GameObject]:
        for row in self._cells:
            yield from row

    def __contains__(self, point: object) -> bool:
        return (
            isinstance(point, Point)
            and 0 <= point.x < self._width
            and 0 <= point.y < self._height
        )

    @overload
    def __getitem__(self, key: Point) -> GameObject: ...

    @overload
    def __getitem__(self, key: int) -> tuple[GameObject, ...]: ...

    @overload
    def __getitem__(self, key: slice) -> list[tuple[GameObject, ...]]: ...

    def __getitem__(
        self, key: Point | int | slice
    ) -> GameObject | tuple[GameObject, ...] | list[tuple[GameObject, ...]]:
        """field[Point] — клітинка, field[y] — рядок (кортеж), field[a:b] — зріз рядків."""
        if isinstance(key, Point):
            if key not in self:
                raise IndexError(f"{key!r} поза полем")
            return self._cells[key.y][key.x]
        if isinstance(key, slice):
            return [tuple(row) for row in self._cells[key]]
        if isinstance(key, int):
            return tuple(self._cells[key])   # поза межами — IndexError
        raise TypeError(
            f"індекс поля має бути Point, int або slice, а не {type(key).__name__}"
        )

    def __reversed__(self) -> Iterator[GameObject]:
        for row in reversed(self._cells):
            yield from reversed(row)

    # --- генератори -------------------------------------------------------

    def iter_points(self) -> Iterator[Point]:
        """Усі координати поля по рядках (генератор)."""
        for y in range(self._height):
            for x in range(self._width):
                yield Point(x, y)

    def find_all(self, kind: type[T]) -> Iterator[T]:
        """Клітинки заданого типу (генераторний вираз): field.find_all(Wall)."""
        return (cell for cell in self if isinstance(cell, kind))

    def passable_neighbors(self, point: Point) -> Iterator[Point]:
        """Прохідні сусідні клітинки у порядку Direction.ALL (генератор)."""
        for direction in Direction.ALL:
            neighbor = point + direction
            if neighbor in self and self[neighbor].passable:
                yield neighbor

    def __setitem__(self, point: Point, cell: GameObject) -> None:
        if point not in self:
            raise IndexError(f"{point!r} поза полем")
        if cell.position != point:
            raise ValueError("Позиція клітинки не збігається з ключем")
        self._cells[point.y][point.x] = cell

    def __str__(self) -> str:
        return "\n".join(
            "".join(str(cell) for cell in row) for row in self._cells
        )

    def __repr__(self) -> str:
        return f"Field({self._width}x{self._height})"
