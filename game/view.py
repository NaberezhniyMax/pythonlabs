"""Консольний інтерфейс: єдине місце з print() та input()."""

from collections.abc import Iterable, Mapping, Sequence

from .engine import Game
from .geometry import Point


# Розкладки: українська та російська літери -> латинська клавіша
KEY_LAYOUT: dict[str, str] = {
    "w": "w", "ц": "w",
    "a": "a", "ф": "a",
    "s": "s", "ы": "s", "і": "s",
    "d": "d", "в": "d",
    "q": "q", "й": "q",
    "f": "f", "а": "f",
    "p": "p", "з": "p",
}


class ConsoleView:
    """Усе, що бачить і вводить гравець. Двіжок про цей клас нічого не знає."""

    HELP: str = "W/A/S/D  рух | F  вогонь | P  пауза-меню"

    @staticmethod
    def format_time(seconds: float) -> str:
        return f"{seconds:.1f} с"

    def describe_record(self, entry: Mapping[str, float]) -> str:
        """Рядок про рекорди рівня для меню вибору."""
        parts: list[str] = []
        if "best_score" in entry:
            parts.append(f"рахунок {entry['best_score']}")
        if "best_time" in entry:
            parts.append(f"час {self.format_time(entry['best_time'])}")
        return "рекорд: " + ", ".join(parts) if parts else "ще не пройдено"

    def render(self, game: Game, title: str = "") -> None:
        field = game.field
        if title:
            print(f"\n{title}")
        for y in range(field.height):
            row = ""
            for x in range(field.width):
                # перший обʼєкт у списку — той, що видно зверху
                row += str(game.objects_at(Point(x, y))[0])
            print(row)

        player = game.player
        print(
            f"Ворогів: {len(game.enemies)} | "
            f"HP: {player.health}/{player.max_health} | "
            f"Очки: {player.score} | "
            f"Час: {self.format_time(game.elapsed)}"
        )

        effects: list[str] = []
        if game.waves_left:
            effects.append(f"хвиль попереду: {game.waves_left}")
        if player.instant_charges:
            effects.append(f"миттєві постріли: {player.instant_charges}")
        if player.is_immortal:
            effects.append(f"безсмертя: {player.immortal_turns}")
        if game.freeze_turns:
            effects.append(f"заморозка: {game.freeze_turns}")
        if effects:
            print("Бонуси: " + " | ".join(effects))

        print(self.HELP)

    def show_events(self, events: Iterable[str]) -> None:
        for message in events:
            print(message)

    def show_result(self, game: Game, new_score: bool, new_time: bool) -> None:
        print()
        if game.is_won:
            print("Перемога!")
        else:
            print("Ти програв")
        print(
            f"Очки: {game.player.score} | "
            f"Час: {self.format_time(game.elapsed)}"
        )
        if new_score:
            print("Новий найкращий рахунок!")
        if new_time:
            print(f"Новий рекорд часу: {self.format_time(game.elapsed)}!")

    def show_message(self, text: str) -> None:
        print(text)

    def ask_menu(self, title: str, options: Sequence[str]) -> int:
        """Показує нумероване меню. Повертає індекс обраного пункту (з 0)."""
        print(f"\n=== {title} ===")
        for number, text in enumerate(options, start=1):
            print(f"{number}. {text}")
        while True:
            raw = input("Обери номер: ").strip()
            try:
                choice = int(raw)
            except ValueError:
                choice = 0
            if 1 <= choice <= len(options):
                return choice - 1
            print("Введи номер зі списку.")

    def ask_command(self) -> str:
        raw = input("Твій хід: ").lower().strip()
        return KEY_LAYOUT.get(raw, raw)
