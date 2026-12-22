"""One 64-bit mask per side, with A1 at bit 0 and H8 at bit 63."""

from dataclasses import dataclass

from src.engine import WHITE, Move, validate_color

FULL = (1 << 64) - 1
LEFT = 0x0101010101010101
RIGHT = LEFT << 7


def shift_n(bits: int) -> int:
    return bits >> 8


def shift_s(bits: int) -> int:
    return (bits << 8) & FULL


def shift_e(bits: int) -> int:
    return (bits & ~RIGHT) << 1


def shift_w(bits: int) -> int:
    return (bits & ~LEFT) >> 1


def shift_ne(bits: int) -> int:
    return (bits & ~RIGHT) >> 7


def shift_nw(bits: int) -> int:
    return (bits & ~LEFT) >> 9


def shift_se(bits: int) -> int:
    return ((bits & ~RIGHT) << 9) & FULL


def shift_sw(bits: int) -> int:
    return ((bits & ~LEFT) << 7) & FULL


DIRECTIONS = (shift_n, shift_s, shift_e, shift_w, shift_ne, shift_nw, shift_se, shift_sw)


def squares(bits: int) -> list[Move]:
    """Visit set bits in row-major order for deterministic tie breaking."""
    moves = []
    while bits:
        moves.append(divmod((bits & -bits).bit_length() - 1, 8))
        bits &= bits - 1
    return moves


@dataclass(slots=True)
class BoardBitboard:
    white: int = (1 << 27) | (1 << 36)
    black: int = (1 << 28) | (1 << 35)

    def sides(self, color: int) -> tuple[int, int]:
        validate_color(color)
        return (self.white, self.black) if color == WHITE else (self.black, self.white)

    def legal_mask(self, color: int) -> int:
        """Extend lines of opponents from friendly discs to the first empty square.

        Inspired by Cameron Browne's Line Cap Moves in Bitboard Methods for Games (2014).
        """
        own, other = self.sides(color)
        empty = FULL ^ (own | other)
        moves = 0
        for shift in DIRECTIONS:
            run = other & shift(own)
            while run:
                following = shift(run)
                moves |= empty & following
                run = other & following
        return moves

    def legal_moves(self, color: int) -> list[Move]:
        return squares(self.legal_mask(color))

    def apply_move(self, move: Move, color: int) -> list[Move]:
        """Validate before mutation, then return every flipped square."""
        own, other = self.sides(color)
        row, col = move
        if not (0 <= row < 8 and 0 <= col < 8):
            raise ValueError(f"Out of bounds: {move}")
        bit = 1 << (row * 8 + col)
        if bit & (own | other):
            raise ValueError(f"Occupied square: {move}")

        flips = 0
        for shift in DIRECTIONS:
            cursor = shift(bit)
            line = 0
            while cursor & other:
                line |= cursor
                cursor = shift(cursor)
            if cursor & own:
                flips |= line
        if not flips:
            raise ValueError(f"No capture at {move}")
        own |= bit | flips
        other &= ~flips
        self.white, self.black = (own, other) if color == WHITE else (other, own)
        return squares(flips)

    def after(self, move: Move, color: int) -> "BoardBitboard":
        child = BoardBitboard(self.white, self.black)
        child.apply_move(move, color)
        return child
