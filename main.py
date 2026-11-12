
import config
import random


keyboard_layout = {
    "w": "w",
    "ц": "w",
    "W": "w",
    "Ц": "w",
    "a": "a",
    "ф": "a",
    "A": "a",
    "Ф": "a",
    "s": "s",
    "ы": "s",
    "і": "s",
    "S": "s",
    "Ы": "s",
    "І": "s",
    "d": "d",
    "в": "d",
    "D": "d",
    "В": "d",
    "q": "q",
    "й": "q",
    "Q": "q",
    "Й": "q",
    "f": "f",
    "а": "f",
    "F": "f",
    "А": "f",
}


def create_map():
    game_map = []

    for y in range(config.MAP_HEIGHT):
        row = []

        for x in range(config.MAP_WIDTH):
            if (
                x == 0 or y == 0
                or x == config.MAP_WIDTH - 1
                or y == config.MAP_HEIGHT - 1
            ):
                row.append(config.WALL)
            else:
                row.append(config.EMPTY_SYMBOL)

        game_map.append(row)

    return game_map


def draw_map(game_map, player_x, player_y, bullets, enemies):
    for y in range(config.MAP_HEIGHT):
        row = ""

        for x in range(config.MAP_WIDTH):
            if x == player_x and y == player_y:
                row += config.PLAYER
            elif any(
                enemy["x"] == x and enemy["y"] == y
                for enemy in enemies
            ):
                row += config.ENEMY
            elif any(
                bullet["x"] == x and bullet["y"] == y
                for bullet in bullets
            ):
                row += config.BULLET
            else:
                row += game_map[y][x]

        print(row)


def move_player(game_map, player_x, player_y, command, enemies):
    new_x = player_x
    new_y = player_y

    if command == "w":
        new_y -= 1
    elif command == "s":
        new_y += 1
    elif command == "a":
        new_x -= 1
    elif command == "d":
        new_x += 1

    if not (0 <= new_x < config.MAP_WIDTH and 0 <= new_y < config.MAP_HEIGHT):
        return player_x, player_y

    if game_map[new_y][new_x] == config.WALL:
        return player_x, player_y

    for enemy in enemies:
        if enemy["x"] == new_x and enemy["y"] == new_y:
            return player_x, player_y

    return new_x, new_y


def move_bullets(game_map, bullets, enemies):
    active_bullets = []

    for bullet in bullets:
        new_x = bullet["x"] + bullet["dx"]
        new_y = bullet["y"] + bullet["dy"]

        if not (0 <= new_x < config.MAP_WIDTH and 0 <= new_y < config.MAP_HEIGHT):
            continue

        # Столкновение со стеной
        if game_map[new_y][new_x] == config.WALL:
            continue

        # Проверяем попадание в любого врага
        hit_enemy = None

        for enemy in enemies:
            if enemy["x"] == new_x and enemy["y"] == new_y:
                hit_enemy = enemy
                break

        if hit_enemy is not None:
            enemies.remove(hit_enemy)
            print("Ворога знищено")
            continue

        bullet["x"] = new_x
        bullet["y"] = new_y
        active_bullets.append(bullet)

    return active_bullets, enemies


def move_enemy(game_map, enemy, player_x, player_y, occupied):
    enemy_x = enemy["x"]
    enemy_y = enemy["y"]

    # Возможные направления: вверх, вниз, влево, вправо
    directions = [
        (0, -1),
        (0, 1),
        (-1, 0),
        (1, 0)
    ]

    possible_moves = []

    for dx, dy in directions:
        new_x = enemy_x + dx
        new_y = enemy_y + dy

        if not (0 <= new_x < config.MAP_WIDTH and 0 <= new_y < config.MAP_HEIGHT):
            continue

        if game_map[new_y][new_x] == config.WALL:
            continue

        if (new_x, new_y) in occupied:
            continue

        possible_moves.append((new_x, new_y))

    if not possible_moves:
        return enemy_x, enemy_y


    if random.random() < 0.65:
        return random.choice(possible_moves)

    distances = []

    for x, y in possible_moves:
        distance = abs(player_x - x) + abs(player_y - y)
        distances.append((distance, x, y))

    best_distance = min(move[0] for move in distances)

    best_moves = [
        (x, y)
        for distance, x, y in distances
        if distance == best_distance
    ]

    return random.choice(best_moves)


def move_enemies(game_map, enemies, player_x, player_y):
    for enemy in enemies:
        occupied = {
            (other["x"], other["y"])
            for other in enemies
            if other is not enemy
        }

        new_x, new_y = move_enemy(
            game_map, enemy, player_x, player_y, occupied
        )

        enemy["x"] = new_x
        enemy["y"] = new_y

        if new_x == player_x and new_y == player_y:
            return True

    return False


def main():
    game_map = create_map()

    player_x = config.PLAYER_START_X
    player_y = config.PLAYER_START_Y

    direction_x = 1
    direction_y = 0

    bullets = []

    enemies = [
        {"x": config.MAP_WIDTH - 3, "y": config.MAP_HEIGHT - 3},
        {"x": config.MAP_WIDTH - 3, "y": 2},
        {"x": 2, "y": config.MAP_HEIGHT - 3}
    ]

    unique_enemies = []
    occupied = {(player_x, player_y)}

    for enemy in enemies:
        position = (enemy["x"], enemy["y"])

        if (
            position not in occupied
            and game_map[enemy["y"]][enemy["x"]] != config.WALL
        ):
            unique_enemies.append(enemy)
            occupied.add(position)

    enemies = unique_enemies

    while True:
        draw_map(
            game_map, player_x, player_y, bullets, enemies
        )

        print(f"Врагов осталось: {len(enemies)}")
        print("W/A/S/D  рух | F  вогонь | Q  вихід")

        command = input("Твій хід: ").lower().strip()
        command = keyboard_layout.get(command, command)

        if command == "q":
            print("Гру завершено.")
            break

        # Движение и запоминание направления танка
        if command in ("w", "a", "s", "d"):
            if command == "w":
                direction_x, direction_y = 0, -1
            elif command == "s":
                direction_x, direction_y = 0, 1
            elif command == "a":
                direction_x, direction_y = -1, 0
            elif command == "d":
                direction_x, direction_y = 1, 0

            player_x, player_y = move_player(
                game_map, player_x, player_y, command, enemies
            )

        # Стрельба
        elif command == "f":
            bullets.append({
                "x": player_x,
                "y": player_y,
                "dx": direction_x,
                "dy": direction_y
            })

        bullets, enemies = move_bullets(
            game_map, bullets, enemies
        )

        if not enemies:
            draw_map(
                game_map, player_x, player_y, bullets, enemies
            )
            print("Перемога")
            break

        # Каждый враг делает свой ход
        player_caught = move_enemies(
            game_map, enemies, player_x, player_y
        )

        if player_caught:
            draw_map(
                game_map, player_x, player_y, bullets, enemies
            )
            print("Ти програв")
            break


if __name__ == "__main__":
    main()
