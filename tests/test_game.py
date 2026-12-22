import os
from concurrent.futures import ThreadPoolExecutor

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"

import pygame
import pytest

from src.engine import BLACK, WHITE
from src.engine.board_bitboard import BoardBitboard
from src.gui.game import Game
from src.gui.main import Match, run
from src.gui.view import BOARD, CELL, CONTROLS, ROWS


def test_window_loop(monkeypatch):
    pygame.display.init()
    pygame.font.init()
    frames = iter([[], [pygame.event.Event(pygame.QUIT)]])
    monkeypatch.setattr(pygame.event, "get", lambda: next(frames))
    try:
        run()
    finally:
        pygame.display.quit()


def test_undo_after_ai_reply():
    match = Match()
    match.settings.depth = 1
    match.click((BOARD.left + 3 * CELL + 8, BOARD.top + 2 * CELL + 8))
    assert match.game.turn == WHITE
    with ThreadPoolExecutor(max_workers=1) as pool:
        match.update(pool)
        match.pending.result(timeout=3)
        match.ready_at = 0
        match.update(pool)
    assert match.game.turn == BLACK and len(match.game.history) == 2
    match.click(CONTROLS["undo"].center)
    assert match.game.board == BoardBitboard() and not match.game.history


@pytest.mark.parametrize("action", ["pause", "new", "undo", "mode"])
def test_discard_pending_search(action):
    match = Match()
    match.settings.depth = 6
    match.game.play((2, 3))
    match.ready_at = pygame.time.get_ticks() + 10000
    with ThreadPoolExecutor(max_workers=1) as pool:
        match.update(pool)
        cancel = match.cancel
        match.click((ROWS if action == "mode" else CONTROLS)[action].center)
    assert cancel.is_set() and match.pending is None
    if action == "pause":
        assert match.game.paused
    if action in ("new", "undo"):
        assert not match.game.history
    if action == "mode":
        assert match.settings.mode == "absolute"


def test_game_pass_and_end():
    game = Game()
    passed = False
    while not game.over:
        game.play(game.board.legal_moves(game.turn)[0])
        if game.passed:
            passed = True
            assert game.turn == game.history[-1].turn
    assert passed and not game.board.legal_mask(BLACK) and not game.board.legal_mask(WHITE)
    with pytest.raises(ValueError):
        game.play((0, 0))
