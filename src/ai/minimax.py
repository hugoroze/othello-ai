"""Minimax with a fixed root-player perspective."""

import math
import time
from threading import Event

from src.ai.search import Search, SearchInfo
from src.engine import Move
from src.engine.board_bitboard import BoardBitboard, squares


def choose_move_minimax(
    board: BoardBitboard,
    color: int,
    depth: int = 4,
    use_ab: bool = False,
    eval_mode: str = "mixed",
    *,
    cancel: Event | None = None,
) -> tuple[Move | None, SearchInfo]:
    """Return a move and root score. A forced pass consumes no search depth."""
    start = time.perf_counter()
    search = Search("minimax", depth, use_ab, eval_mode, cancel)

    def visit(position, turn, remaining, alpha, beta):
        moves = position.legal_mask(turn)
        leaf = search.leaf(position, turn, color, remaining, moves)
        if leaf is not None:
            return leaf, None
        if not moves:
            score, _ = visit(position, 3 - turn, remaining, alpha, beta)
            return score, None

        maximize = turn == color
        value = -math.inf if maximize else math.inf
        best = None
        for move in squares(moves):
            search.info.nodes += 1
            child = position.after(move, turn)
            score, _ = visit(child, 3 - turn, remaining - 1, alpha, beta)
            if (maximize and score > value) or (not maximize and score < value):
                value, best = score, move
            if use_ab:
                if maximize:
                    alpha = max(alpha, value)
                else:
                    beta = min(beta, value)
                if alpha >= beta:
                    break
        return value, best

    search.info.score, move = visit(board, color, depth, -math.inf, math.inf)
    search.info.ms = round(1000 * (time.perf_counter() - start))
    return move, search.info
