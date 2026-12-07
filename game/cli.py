"""Командний рядок: python -m game --level 3 --seed 42 --waves 2 3 --log game.log"""

import argparse
import sys
from collections.abc import Sequence

from .app import App
from .exceptions import GameError


def _positive_int(text: str) -> int:
    try:
        value = int(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"«{text}» — не ціле число") from None
    if value < 1:
        raise argparse.ArgumentTypeError("число має бути не менше 1")
    return value


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="game", description="Консольна гра «Танчики»."
    )
    parser.add_argument(
        "--level", type=_positive_int, metavar="N",
        help="почати одразу з рівня N (нумерація з 1)",
    )
    parser.add_argument(
        "--seed", type=int, metavar="S",
        help="зерно випадковості: однакова поведінка ворогів у кожній партії",
    )
    parser.add_argument(
        "--waves", type=_positive_int, nargs="+", metavar="РОЗМІР",
        help="додаткові хвилі ворогів: --waves 2 3 — дві хвилі по 2 і 3 вороги",
    )
    parser.add_argument(
        "--log", metavar="ФАЙЛ", help="писати журнал ходів у файл",
    )
    return parser


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    return build_parser().parse_args(argv)


def main(argv: Sequence[str] | None = None) -> None:
    """Точка входу: розбирає аргументи й запускає застосунок."""
    args = parse_args(argv)
    try:
        app = App(seed=args.seed, wave_sizes=args.waves or (), log_path=args.log)
        app.run(start_level=args.level)
    except (EOFError, KeyboardInterrupt):
        print("\nГру завершено.")
    except GameError as error:
        print(f"\nГра зупинена через помилку: {error}", file=sys.stderr)
        sys.exit(1)
