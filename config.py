MAP_WIDTH = 33
MAP_HEIGHT = 10

PLAYER_START_X = 1
PLAYER_START_Y = 1
PLAYER_HEALTH = 3

PLAYER = "T"
ENEMY = "Ж"
WALL = "-"
EMPTY_SYMBOL = " "
BULLET = "."
PRIZE = "$"

PRIZE_VALUE = 10

ENEMY_HEALTH = 1
ENEMY_DAMAGE = 1
# Імовірність того, що ворог піде у випадковий бік (інакше — ближче до гравця)
ENEMY_RANDOMNESS = 0.65

ENEMY_POSITIONS = [
    (MAP_WIDTH - 3, MAP_HEIGHT - 3),
    (MAP_WIDTH - 3, 2),
    (2, MAP_HEIGHT - 3),
]

PRIZE_POSITIONS = [
    (10, 4),
    (16, 2),
    (20, 6),
]
