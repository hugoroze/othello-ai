"""Pair each heuristic against every other one with both colors."""

import argparse
import csv
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations
from pathlib import Path
from random import Random

from src.ai.heuristics import MODES
from src.ai.negamax import choose_move_negamax
from src.engine import BLACK, Move, notation
from src.engine.board_bitboard import BoardBitboard


def openings(count: int, seed: int) -> list[tuple[Move, ...]]:
    """Generate distinct positions after six random placements from the initial board."""
    rng = Random(seed)
    seen = set()
    result = []
    for _ in range(count * 50):
        board, turn = BoardBitboard(), BLACK
        line = []
        for _ in range(6):
            moves = board.legal_moves(turn)
            if not moves:
                break
            move = rng.choice(moves)
            line.append(move)
            board.apply_move(move, turn)
            turn = 3 - turn
        key = board.white, board.black
        if len(line) == 6 and key not in seen and board.legal_mask(turn):
            seen.add(key)
            result.append(tuple(line))
        if len(result) == count:
            return result
    raise ValueError("Could not sample that many distinct openings.")


def play(match: tuple[str, str, tuple[Move, ...], int]) -> dict:
    black, white, opening, depth = match
    board, turn = BoardBitboard(), BLACK
    for move in opening:
        board.apply_move(move, turn)
        turn = 3 - turn
    history = []
    while board.legal_mask(turn) or board.legal_mask(3 - turn):
        if board.legal_mask(turn):
            mode = black if turn == BLACK else white
            move, _ = choose_move_negamax(board, turn, depth, eval_mode=mode)
            board.apply_move(move, turn)
            history.append(notation(move))
        else:
            history.append("--")
        turn = 3 - turn
    return dict(
        black=black,
        white=white,
        depth=depth,
        opening=" ".join(map(notation, opening)),
        black_discs=board.black.bit_count(),
        white_discs=board.white.bit_count(),
        moves=" ".join(history),
    )


def standings(games: list[dict]) -> dict[str, list[int]]:
    """Count wins, draws and losses from the actual disc totals."""
    results = {mode: [0, 0, 0] for mode in MODES}
    for game in games:
        delta = int(game["black_discs"]) - int(game["white_discs"])
        outcome = 0 if delta > 0 else 2 if delta < 0 else 1
        results[game["black"]][outcome] += 1
        results[game["white"]][2 - outcome] += 1
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--depth", type=int, default=3)
    parser.add_argument("--openings", type=int, default=8)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--output", type=Path, default=Path("results/games.csv"))
    args = parser.parse_args()
    if min(args.depth, args.openings, args.jobs) < 1:
        parser.error("Depth, openings and jobs must all be positive.")
    lines = openings(args.openings, args.seed)
    matches = [
        (black, white, line, args.depth)
        for line in lines
        for a, b in combinations(MODES, 2)
        for black, white in [(a, b), (b, a)]
    ]
    games = []
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        for i, game in enumerate(pool.map(play, matches), 1):
            games.append(game)
            if i % 12 == 0:
                print(f"{i}/{len(matches)} games", flush=True)
    args.output.parent.mkdir(exist_ok=True, parents=True)
    with args.output.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=games[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(games)
    print("               W   D   L")
    for mode, (wins, draws, losses) in standings(games).items():
        print(f"{mode:<12} {wins:3} {draws:3} {losses:3}")


if __name__ == "__main__":
    main()
