"""Геометрія: незмінна координата Point і чотири напрямки руху."""

from collections.abc import Iterator
from functools import lru_cache, total_ordering


@total_ordering
class Point:
    """Незмінна координата на полі.

    Через незмінність її можна класти в множини та ключі словників
    (__eq__ + __hash__). Порівняння (__lt__) — «по рядках»: спочатку y, потім x.
    """

    __slots__ = ("_x", "_y")

    def __init__(self, x: int, y: int) -> None:
        self._x = x
        self._y = y

    @property
    def x(self) -> int:
        return self._x

    @property
    def y(self) -> int:
        return self._y

    @staticmethod
    @lru_cache(maxsize=None)   # Point незмінний і хешований, тож кеш безпечний
    def manhattan(a: "Point", b: "Point") -> int:
        """Відстань по клітинках без діагоналей (результати кешуються)."""
        return abs(a.x - b.x) + abs(a.y - b.y)

    def distance_to(self, other: "Point") -> int:
        return Point.manhattan(self, other)

    def __add__(self, other: object) -> "Point":
        if not isinstance(other, Point):
            return NotImplemented
        return Point(self._x + other._x, self._y + other._y)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Point):
            return NotImplemented
        return (self._x, self._y) == (other._x, other._y)

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, Point):
            return NotImplemented
        return (self._y, self._x) < (other._y, other._x)

    def __hash__(self) -> int:
        return hash((self._x, self._y))

    def __iter__(self) -> Iterator[int]:
        # дозволяє розпаковку: x, y = point  або  x, _ = point
        yield self._x
        yield self._y

    def __repr__(self) -> str:
        return f"Point({self._x}, {self._y})"


class Direction:
    """Чотири напрямки руху (це теж Point, але як зсув)."""

    UP: Point = Point(0, -1)
    DOWN = Point(0, 1)
    LEFT = Point(-1, 0)
    RIGHT = Point(1, 0)
    ALL: tuple[Point, ...] = (UP, DOWN, LEFT, RIGHT)

    _BY_COMMAND: dict[str, Point] = {"w": UP, "s": DOWN, "a": LEFT, "d": RIGHT}

    @classmethod
    def commands(cls) -> dict[str, Point]:
        """Копія словника {'w': UP, ...}."""
        return dict(cls._BY_COMMAND)

    @classmethod
    def from_command(cls, command: str) -> Point | None:
        """'w'/'a'/'s'/'d' -> напрямок, будь-що інше -> None."""
        return cls._BY_COMMAND.get(command)
