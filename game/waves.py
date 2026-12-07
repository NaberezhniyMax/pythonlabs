"""Хвилі ворогів: ледачий генератор, що бачить поточний стан гри."""

from collections.abc import Iterator, Sequence
from typing import TYPE_CHECKING

from . import config
from .objects import Enemy, Floor

if TYPE_CHECKING:
    from .engine import Game


def enemy_waves(game: "Game", sizes: Sequence[int]) -> Iterator[list[Enemy]]:
    """Для кожного розміру в `sizes` віддає список нових ворогів (yield).

    Вільні клітинки рахуються в момент запиту наступної хвилі, тож хвиля
    не з'явиться на гравцеві, ворогах чи впритул до гравця.
    """
    for size in sizes:
        taken = {game.player.position, *(e.position for e in game.enemies)}
        free = [
            point
            for point in game.field.iter_points()
            if isinstance(game.field[point], Floor)
            and point not in taken
            and point.distance_to(game.player.position) >= config.WAVE_MIN_DISTANCE
        ]
        chosen = game.rng.sample(free, min(size, len(free)))
        yield [Enemy(point) for point in sorted(chosen)]
