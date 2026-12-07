"""Власні винятки гри: усі успадковують GameError, тож їх легко ловити разом."""


class GameError(Exception):
    """Базова помилка гри."""


class LevelFormatError(GameError):
    """Файл або карта рівня зіпсовані: невідомий символ, немає гравця тощо."""


class LevelNotFoundError(GameError):
    """Запитаного рівня не існує (наприклад, --level 99)."""


class InvalidMoveError(GameError):
    """Недопустимий хід: невідомий напрямок або клітинка поза полем."""


class GameStateError(GameError):
    """Дія неможлива в поточному стані гри (партія завершена чи на паузі)."""


class RecordsError(GameError):
    """Файл рекордів неможливо прочитати чи записати."""
