"""Negamax evaluates every position for the player about to move."""

import math
import time
from threading import Event

from src.ai.search import Search, SearchInfo
from src.engine import Move
from src.engine.board_bitboard import BoardBitboard, squares


def choose_move_negamax(
    board: BoardBitboard,
    color: int,
    depth: int = 4,
    use_ab: bool = True,
    eval_mode: str = "mixed",
    *,
    cancel: Event | None = None,
) -> tuple[Move | None, SearchInfo]:
    """Negate both the score and the search window when the turn changes."""
    start = time.perf_counter()
    search = Search("negamax", depth, use_ab, eval_mode, cancel)

    def visit(position, turn, remaining, alpha, beta):
        moves = position.legal_mask(turn)
        leaf = search.leaf(position, turn, turn, remaining, moves)
        if leaf is not None:
            return leaf, None
        if not moves:
            score, _ = visit(position, 3 - turn, remaining, -beta, -alpha)
            return -score, None

        value, best = -math.inf, None
        for move in squares(moves):
            search.info.nodes += 1
            child = position.after(move, turn)
            score, _ = visit(child, 3 - turn, remaining - 1, -beta, -alpha)
            if -score > value:
                value, best = -score, move
            if use_ab:
                alpha = max(alpha, value)
                if alpha >= beta:
                    break
        return value, best

    search.info.score, move = visit(board, color, depth, -math.inf, math.inf)
    search.info.ms = round(1000 * (time.perf_counter() - start))
    return move, search.info
