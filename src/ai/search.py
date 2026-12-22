"""Shared accounting and leaf values for both search algorithms."""

from concurrent.futures import CancelledError
from dataclasses import dataclass
from threading import Event

from src.ai.heuristics import MODES, evaluate
from src.engine.board_bitboard import BoardBitboard


@dataclass
class SearchInfo:
    nodes: int = 0
    ms: int = 0
    score: float = 0.0
    depth: int = 0
    algo: str = ""


class Search:
    def __init__(self, algo: str, depth: int, use_ab: bool, mode: str, cancel: Event | None):
        if depth < 1:
            raise ValueError("Depth must be at least one.")
        if mode not in MODES:
            raise ValueError(f"Unknown heuristic {mode}")
        self.info = SearchInfo(depth=depth, algo=algo + ("-ab" if use_ab else ""))
        self.mode = mode
        self.cancel = cancel

    def leaf(
        self, board: BoardBitboard, turn: int, perspective: int, depth: int, moves: int
    ) -> float | None:
        """Terminal wins outrank all heuristics, even with empty squares left."""
        if self.cancel is not None and self.cancel.is_set():
            raise CancelledError
        if not moves and not board.legal_mask(3 - turn):
            own, other = board.sides(perspective)
            difference = own.bit_count() - other.bit_count()
            if difference == 0:
                return 0.0
            return difference + (10_000 if difference > 0 else -10_000)
        if depth == 0:
            return evaluate(board, perspective, self.mode)
        return None
