"""Play Othello, spectate a match or render a headless match preview."""

import argparse
import sys
from concurrent.futures import ThreadPoolExecutor
from copy import copy
from pathlib import Path
from threading import Event

import pygame

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from src.ai.minimax import choose_move_minimax
from src.ai.negamax import choose_move_negamax
from src.gui.game import Game, Settings
from src.gui.view import BOARD, CELL, CONTROLS, ROWS, SIZE, font, render


def search(game: Game, settings: Settings, cancel: Event):
    player = settings.player(game.turn)
    choose = choose_move_minimax if player.startswith("Minimax") else choose_move_negamax
    return choose(
        game.board,
        game.turn,
        depth=settings.depth,
        use_ab=player.endswith("AB"),
        eval_mode=settings.mode,
        cancel=cancel,
    )


class Match:
    """One cancellable search at a time. Discard old results on any state change."""

    def __init__(self):
        self.game = Game()
        self.settings = Settings()
        self.pending = None
        self.cancel = Event()
        self.ready_at = 0

    def stop_search(self):
        self.cancel.set()
        self.pending = None

    def control(self, action: str, step: int = 1):
        self.stop_search()
        if action == "new" or (action == "pause" and self.game.over):
            self.game = Game()
        elif action == "undo":
            self.game.undo(self.settings)
        elif action == "pause":
            self.game.paused = not self.game.paused
        elif action in ROWS:
            self.settings.change(action, step)
        self.ready_at = pygame.time.get_ticks() + 250

    def click(self, pos):
        for action, rect in CONTROLS.items():
            if rect.collidepoint(pos):
                self.control(action)
                return
        for action, rect in ROWS.items():
            if rect.collidepoint(pos):
                self.control(action, -1 if pos[0] < 850 else 1)
                return
        if not BOARD.collidepoint(pos) or self.game.over or self.game.paused:
            return
        row, col = (pos[1] - BOARD.y) // CELL, (pos[0] - BOARD.x) // CELL
        if self.settings.player(self.game.turn) != "Human":
            return
        if (row, col) in self.game.board.legal_moves(self.game.turn):
            self.game.play((row, col))
            self.ready_at = pygame.time.get_ticks() + 300

    def update(self, pool: ThreadPoolExecutor):
        if self.game.over or self.game.paused or self.settings.player(self.game.turn) == "Human":
            return
        if self.pending is None:
            self.cancel = Event()
            self.pending = pool.submit(search, copy(self.game), copy(self.settings), self.cancel)
        if self.pending.done() and pygame.time.get_ticks() >= self.ready_at:
            move, info = self.pending.result()
            self.pending = None
            self.game.play(move, info)
            self.ready_at = pygame.time.get_ticks() + 500


def run():
    pygame.display.set_caption("Othello AI")
    width, height = pygame.display.get_desktop_sizes()[0]
    scale = min(1.0, width / SIZE[0], (height - 90) / SIZE[1])
    window = pygame.display.set_mode(tuple(int(edge * scale) for edge in SIZE))
    screen = window if scale == 1 else pygame.Surface(SIZE)

    def logical(pos):
        return int(pos[0] / scale), int(pos[1] / scale)

    clock = pygame.time.Clock()
    match = Match()
    keys = {
        pygame.K_SPACE: "pause",
        pygame.K_r: "new",
        pygame.K_u: "undo",
        pygame.K_UP: "depth",
        pygame.K_DOWN: "depth",
    }
    with ThreadPoolExecutor(max_workers=1) as pool:
        try:
            while True:
                for event in pygame.event.get():
                    if event.type == pygame.QUIT or (
                        event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE
                    ):
                        return
                    if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                        match.click(logical(event.pos))
                    if event.type == pygame.KEYDOWN and event.key in keys:
                        match.control(keys[event.key], -1 if event.key == pygame.K_DOWN else 1)
                match.update(pool)
                render(screen, match.game, match.settings, logical(pygame.mouse.get_pos()))
                if screen is not window:
                    pygame.transform.smoothscale(screen, window.get_size(), window)
                pygame.display.flip()
                clock.tick(60)
        finally:
            match.stop_search()


def preview(path: Path):
    """Render a real game after 28 AI moves, without opening a desktop window."""
    screen = pygame.Surface(SIZE)
    game = Game()
    settings = Settings(black="Minimax + AB", white="Negamax + AB", depth=3)
    for _ in range(28):
        if game.over:
            break
        move, info = search(game, settings, Event())
        game.play(move, info)
    render(screen, game, settings)
    path.parent.mkdir(parents=True, exist_ok=True)
    pygame.image.save(screen, str(path))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", type=Path, help="Save a PNG of a midgame position and exit")
    args = parser.parse_args()
    pygame.font.init()
    try:
        if args.preview:
            preview(args.preview)
        else:
            pygame.display.init()
            run()
    finally:
        font.cache_clear()
        pygame.quit()


if __name__ == "__main__":
    main()
