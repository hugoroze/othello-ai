"""Antisymmetric board evaluations shared by Minimax and Negamax."""

from src.engine.board_bitboard import DIRECTIONS, FULL, BoardBitboard

MODES = ("absolute", "positional", "mobility", "mixed")

# Original positional weights inspired by Thomas Eberhart.
STABILITY = [
    [20, -10, 4, 3, 3, 4, -10, 20],
    [-10, -20, -2, -2, -2, -2, -20, -10],
    [4, -2, 0, 0, 0, 0, -2, 4],
    [3, -2, 0, 1, 1, 0, -2, 3],
    [3, -2, 0, 1, 1, 0, -2, 3],
    [4, -2, 0, 0, 0, 0, -2, 4],
    [-10, -20, -2, -2, -2, -2, -20, -10],
    [20, -10, 4, 3, 3, 4, -10, 20],
]
# Group equal weights so positional scoring needs only a few bit counts.
_VALUES = [v for row in STABILITY for v in row]
_MASKS = {
    v: sum(1 << i for i, weight in enumerate(_VALUES) if weight == v) for v in set(_VALUES) if v
}


def _difference(own: int, other: int) -> float:
    return 100 * (own - other) / (own + other) if own + other else 0.0


def _weights(mode: str, empties: int) -> tuple[float, float, float, float]:
    """Coefficients for discs, position, mobility and frontier exposure."""
    if mode == "absolute":
        return 1, 0, 0, 0
    if mode == "positional":
        return 0.2, 1, 0, 0
    if mode == "mobility":
        return 0.2, 0.3, 1, 0.3
    if mode != "mixed":
        raise ValueError(f"Unknown heuristic {mode}")
    if empties > 45:
        return 0, 2, 0.5, 0.5
    if empties > 14:
        return 0.1, 1.5, 1, 0.2
    return 3, 0.5, 0, 0


def evaluate(board: BoardBitboard, color: int, mode: str = "mixed", weights=None) -> float:
    own, other = board.sides(color)
    empty = FULL ^ (own | other)
    if weights is None:
        disc, pos, mob, front = _weights(mode, empty.bit_count())
    else:
        disc, pos, mob, front = (weights[k] for k in ("disc", "pos", "mob", "front"))

    score = disc * _difference(own.bit_count(), other.bit_count())
    if pos:
        score += pos * sum(
            weight * ((own & mask).bit_count() - (other & mask).bit_count())
            for weight, mask in _MASKS.items()
        )
    if mob:
        score += mob * _difference(
            board.legal_mask(color).bit_count(), board.legal_mask(3 - color).bit_count()
        )
    if front:
        neighbors = 0
        for shift in DIRECTIONS:
            neighbors |= shift(empty)
        score -= front * _difference((own & neighbors).bit_count(), (other & neighbors).bit_count())
    return score
