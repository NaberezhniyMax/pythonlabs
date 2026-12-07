"""Поведінка ворогів: фабрики-замикання, що повертають функцію вибору кроку."""

import random
from collections.abc import Callable, Sequence

from .geometry import Point

# Поведінка: (генератор випадковості, можливі кроки, клітинка гравця) -> крок
Behavior = Callable[[random.Random, Sequence[Point], Point], Point]


def mixed_behavior(randomness: float) -> Behavior:
    """Ворог із імовірністю `randomness` іде навмання, інакше — ближче до гравця.

    Повертає функцію choose(rng, candidates, target) -> Point;
    `randomness` запамʼятовується в замиканні.
    """
    if not 0.0 <= randomness <= 1.0:
        raise ValueError("randomness має бути від 0 до 1")

    def choose(
        rng: random.Random, candidates: Sequence[Point], target: Point
    ) -> Point:
        if rng.random() < randomness:
            return rng.choice(candidates)
        best = min(p.distance_to(target) for p in candidates)
        return rng.choice(
            [p for p in candidates if p.distance_to(target) == best]
        )

    return choose


# готові варіанти, зібрані фабрикою
wanderer = mixed_behavior(1.0)   # завжди блукає
chaser = mixed_behavior(0.0)     # завжди переслідує
