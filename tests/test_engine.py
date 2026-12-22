import pytest

from benchmarks.boards import generate
from src.engine import BLACK, WHITE
from src.engine.board_array import BoardArray
from src.engine.board_bitboard import BoardBitboard


@pytest.mark.parametrize("engine", [BoardArray, BoardBitboard])
def test_opening(engine):
    board = engine()
    assert board.legal_moves(BLACK) == [(2, 3), (3, 2), (4, 5), (5, 4)]
    assert board.apply_move((2, 3), BLACK) == [(3, 3)]
    assert board.legal_moves(WHITE) == [(2, 2), (2, 4), (4, 2)]


@pytest.mark.parametrize("engine", [BoardArray, BoardBitboard])
@pytest.mark.parametrize(
    ("square", "color"),
    [
        ((0, 0), BLACK),
        ((3, 3), WHITE),
        ((2, 3), WHITE),
        ((2, 3), 0),
        ((-1, 2), BLACK),
        ((1, 11), BLACK),
    ],
)
def test_bad_move_is_atomic(engine, square, color):
    board = engine()
    with pytest.raises(ValueError):
        board.apply_move(square, color)
    if isinstance(board, BoardArray):
        assert board.board == engine().board
    else:
        assert board == engine()


def test_no_row_wraparound():
    # H1 and A2 are consecutive bits but not neighbours.
    board = BoardBitboard(white=1 << 8, black=1 << 7)
    assert board.legal_moves(BLACK) == []


def test_all_eight_directions():
    center = 27
    rays = (-9, -8, -7, -1, 1, 7, 8, 9)
    board = BoardBitboard(
        white=sum(1 << (center + d) for d in rays), black=sum(1 << (center + 2 * d) for d in rays)
    )
    assert len(board.apply_move((3, 3), BLACK)) == 8
    assert board.white == 0 and board.black.bit_count() == 17


def test_seeded_games_match_the_array_reference():
    games = generate(16, 42)
    assert any(move is None for game in games for _, move in game)
    for game in games:
        array, bits = BoardArray(), BoardBitboard()
        for turn, move in game:
            if move is not None:
                array.apply_move(move, turn)
                bits.apply_move(move, turn)
        for turn, mask in [(WHITE, bits.white), (BLACK, bits.black)]:
            assert mask == sum(
                1 << (r * 8 + c)
                for r, row in enumerate(array.board)
                for c, v in enumerate(row)
                if v == turn
            )
            assert not bits.legal_mask(turn)


def test_opening_tree_counts():
    def count(board, turn, depth):
        if depth == 0:
            return 1
        return sum(
            count(board.after(move, turn), 3 - turn, depth - 1) for move in board.legal_moves(turn)
        )

    assert [count(BoardBitboard(), BLACK, d) for d in range(1, 6)] == [4, 12, 56, 244, 1396]
