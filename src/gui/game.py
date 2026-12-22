"""Match state independent of Pygame. Only the UI thread commits moves."""

from dataclasses import dataclass, field

from src.ai.heuristics import MODES
from src.ai.search import SearchInfo
from src.engine import BLACK, WHITE, Move
from src.engine.board_bitboard import BoardBitboard

PLAYERS = ("Human", "Negamax + AB", "Minimax + AB", "Negamax", "Minimax")
NAMES = {BLACK: "Black", WHITE: "White"}


@dataclass
class Settings:
    black: str = "Human"
    white: str = "Negamax + AB"
    depth: int = 4
    mode: str = "mixed"

    def player(self, color: int) -> str:
        return self.black if color == BLACK else self.white

    def change(self, field_name: str, step: int = 1) -> None:
        if field_name == "depth":
            self.depth = min(20, max(1, self.depth + step))
        else:
            options = MODES if field_name == "mode" else PLAYERS
            current = getattr(self, field_name)
            setattr(self, field_name, options[(options.index(current) + step) % len(options)])


@dataclass
class Record:
    before: BoardBitboard
    turn: int
    move: Move
    search: SearchInfo | None


@dataclass
class Game:
    board: BoardBitboard = field(default_factory=BoardBitboard)
    turn: int = BLACK
    history: list[Record] = field(default_factory=list)
    paused: bool = False
    over: bool = False
    passed: int | None = None

    @property
    def status(self) -> str:
        if self.over:
            diff = self.board.black.bit_count() - self.board.white.bit_count()
            return "Draw" if diff == 0 else "Black wins" if diff > 0 else "White wins"
        if self.paused:
            return "Game paused"
        return f"{NAMES[self.turn]} to move"

    def play(self, move: Move, info: SearchInfo | None = None) -> None:
        if self.over or self.paused:
            raise ValueError("The game is not running.")
        after = self.board.after(move, self.turn)
        self.history.append(Record(self.board, self.turn, move, info))
        self.board = after
        self.turn = 3 - self.turn
        self.passed = None
        if not self.board.legal_mask(self.turn):
            if self.board.legal_mask(3 - self.turn):
                self.passed = self.turn
                self.turn = 3 - self.turn
            else:
                self.over = True

    def undo(self, settings: Settings) -> None:
        """Return to the last human decision or pause one ply back in spectator mode."""
        if not self.history:
            return
        watching = "Human" not in (settings.black, settings.white)
        while self.history:
            record = self.history.pop()
            self.board, self.turn = record.before, record.turn
            if watching or settings.player(self.turn) == "Human":
                break
        self.over = False
        self.passed = None
        self.paused = watching
