"""Міксини поведінки: кожен відповідає за одну здатність обʼєкта."""

from typing import Any

from .geometry import Point


class Mortal:
    """Має здоровʼя й може загинути."""

    def __init__(self, *, health: int = 1, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        if health < 1:
            raise ValueError("Початкове здоровʼя має бути не менше 1")
        self._max_health = health
        self._health = health

    @property
    def health(self) -> int:
        return self._health

    @health.setter
    def health(self, value: int) -> None:
        if not isinstance(value, int):
            raise TypeError("health має бути цілим числом")
        if value < 0:
            raise ValueError("health не може бути відʼємним")
        self._health = min(value, self._max_health)

    @property
    def max_health(self) -> int:
        return self._max_health

    @property
    def is_alive(self) -> bool:
        return self._health > 0

    def take_damage(self, amount: int) -> int:
        """Віднімає здоровʼя. Повертає, скільки шкоди реально завдано."""
        before = self._health
        self.health = max(0, before - amount)
        return before - self._health


class Dangerous:
    """Вміє завдавати шкоди."""

    def __init__(self, *, damage: int = 1, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self._damage = damage

    @property
    def damage(self) -> int:
        return self._damage

    def hit(self, target: "Mortal") -> int:
        """Б'є ціль. Повертає реально завдану шкоду (0, якщо ціль невразлива)."""
        return target.take_damage(self._damage)


class Movable:
    """Вміє переміщатися (потребує атрибута position від GameObject)."""

    position: Point

    def move_to(self, point: Point) -> None:
        self.position = point


class Collectable:
    """Предмет, який можна підібрати; value — його «сила» (очки, заряди, ходи)."""

    def __init__(self, *, value: int = 1, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self._value = value

    @property
    def value(self) -> int:
        return self._value

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, Collectable):
            return NotImplemented
        return self._value < other._value
