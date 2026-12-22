from concurrent.futures import CancelledError
from threading import Event

import pytest

from benchmarks.tournament import openings
from src.ai.heuristics import MODES, evaluate
from src.ai.minimax import choose_move_minimax
from src.ai.negamax import choose_move_negamax
from src.engine import BLACK, WHITE
from src.engine.board_bitboard import FULL, BoardBitboard


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("depth", [1, 2, 3])
def test_algorithms_agree(mode, depth):
    for line in openings(3, 42):
        board, turn = BoardBitboard(), BLACK
        for move in line:
            board.apply_move(move, turn)
            turn = 3 - turn
        before = BoardBitboard(board.white, board.black)
        assert evaluate(board, BLACK, mode) == -evaluate(board, WHITE, mode)
        expected, base = choose_move_minimax(board, turn, depth, False, mode)
        for search in [choose_move_negamax, choose_move_minimax]:
            for prune in [False, True]:
                move, info = search(board, turn, depth, prune, mode)
                assert move == expected and info.score == pytest.approx(base.score)
                assert info.nodes <= base.nodes
        assert board == before


@pytest.mark.parametrize("search", [choose_move_minimax, choose_move_negamax])
def test_root_pass_does_not_return_opponents_move(search):
    # White can play A1 and flip B1. Black has no move.
    board = BoardBitboard(white=FULL ^ 3, black=2)
    move, info = search(board, BLACK, 1)
    assert move is None and info.score == -10064 and info.nodes == 1
    assert search(board, WHITE, 1)[0] == (0, 0)


@pytest.mark.parametrize("search", [choose_move_minimax, choose_move_negamax])
def test_terminal_and_cancellation(search):
    assert search(BoardBitboard(white=1, black=1 << 63), WHITE)[1].score == 0
    assert search(BoardBitboard(white=1, black=0), BLACK)[1].score == -10001
    with pytest.raises(ValueError):
        search(BoardBitboard(), BLACK, 0)
    cancel = Event()
    cancel.set()
    with pytest.raises(CancelledError):
        search(BoardBitboard(), BLACK, cancel=cancel)
