"""Othello rules. Coordinates are zero-based (row, column), starting at A1."""

WHITE, BLACK = 1, 2
Move = tuple[int, int]


def validate_color(color: int) -> None:
    if color not in (WHITE, BLACK):
        raise ValueError(f"Unknown color {color}")


def notation(move: Move) -> str:
    row, col = move
    return f"{'ABCDEFGH'[col]}{row + 1}"
