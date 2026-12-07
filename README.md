# Танчики

Консольна гра-«танчики» на Python (пакет `game`).

## Запуск
Потрібен Python 3.12+; зовнішніх залежностей для гри немає.
```
python main.py
python -m game
python -m game --level 3 --seed 42            # одразу рівень 3, відтворювані вороги
python -m game --waves 2 3 --log game.log     # додаткові хвилі + журнал ходів
```
Аргументи: `--level N`, `--seed S`, `--waves РОЗМІР…`, `--log ФАЙЛ`.

## Перевірка типів
```
pip install -r requirements-dev.txt
mypy            # налаштування в mypy.ini (strict)
```

## Тести
```
pip install -r requirements-dev.txt
pytest                                     # усі тести
pytest --cov=game --cov-report=term-missing   # з покриттям (≈97 %)
```
Тести двіжка не використовують консоль і графіку; годинник і випадковість підміняються
(`FakeClock`, `seed`). Підготовлені рівні лежать у `tests/levels/`.

## Структура пакета
| Модуль | Відповідальність |
|---|---|
| `game/geometry.py` | `Point`, `Direction` |
| `game/mixins.py` | `Mortal`, `Dangerous`, `Movable`, `Collectable` |
| `game/objects.py` | елементи поля, предмети, куля, гравець, вороги |
| `game/field.py` | сітка клітинок |
| `game/level.py` | рівень, читання з файлів `game/levels/*.txt` |
| `game/engine.py` | `Game` — правила й стан гри (без print/input) |
| `game/records.py` | рекорди у JSON |
| `game/view.py` | консольний ввід/вивід |
| `game/app.py` | меню, пауза, цикл гри |
| `game/exceptions.py` | власні винятки |
| `game/behaviors.py` | фабрика поведінки ворогів (замикання) |
| `game/handlers.py` | фабрика обробників клавіш (замикання) |
| `game/waves.py` | генератор хвиль ворогів (`yield`) |
| `game/decorators.py` | `@requires_active_game`, `@timed`, `@log_moves` |
| `game/logs.py` | логер і контекстний менеджер `session_log` |
| `game/files.py` | контекстний менеджер `open_text` |
| `game/cli.py` | аргументи командного рядка й точка входу `main` |

## Винятки
`GameError` → `LevelFormatError`, `LevelNotFoundError`, `InvalidMoveError`, `GameStateError`, `RecordsError`.

## Формат файлу рівня
Перший рядок `name: Назва`, далі рядки карти (стіна `-`, `#` барикада, `T` гравець,
`Ж` ворог, `$ ! * @` — предмети, пробіл — порожньо).

## Додаткові можливості
- `Field` і `Level` — послідовності: `len`, `field[y]`, `field[a:b]`, `field[Point]`, `for`, `reversed`.
- Генератори: `Field.iter_points`, `Field.passable_neighbors`, `Field.find_all`, `enemy_waves`.
- Хвилі ворогів: `Game(..., wave_sizes=(2, 3))` або `config.WAVE_SIZES`.
- Журнал ходів: `App(log_path="game.log")` (ходи й час виконання).
