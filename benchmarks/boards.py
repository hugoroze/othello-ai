"""Time the same move generation and move application workload on both engines."""

import argparse
import csv
from pathlib import Path
from random import Random
from statistics import median
from time import perf_counter_ns

from src.engine import BLACK, Move
from src.engine.board_array import BoardArray
from src.engine.board_bitboard import BoardBitboard

Game = list[tuple[int, Move | None]]


def generate(count: int, seed: int) -> list[Game]:
    """Cross-check both implementations before measuring any timings."""
    rng = Random(seed)
    games = []
    for _ in range(count):
        array, bits, turn = BoardArray(), BoardBitboard(), BLACK
        game = []
        while True:
            moves = array.legal_moves(turn)
            if moves != bits.legal_moves(turn):
                raise AssertionError(f"Different legal moves after {game}")
            if not moves:
                if not array.legal_moves(3 - turn):
                    if bits.legal_mask(3 - turn):
                        raise AssertionError("Inconsistent terminal state")
                    break
                game.append((turn, None))
            else:
                move = rng.choice(moves)
                if set(array.apply_move(move, turn)) != set(bits.apply_move(move, turn)):
                    raise AssertionError(f"Different captures at {move} after {game}")
                game.append((turn, move))
            turn = 3 - turn
        games.append(game)
    return games


def replay(engine, games: list[Game]) -> float:
    """Return milliseconds for the whole corpus, including board construction."""
    start = perf_counter_ns()
    for game in games:
        board = engine()
        for turn, move in game:
            board.legal_moves(turn)
            if move is not None:
                board.apply_move(move, turn)
    return (perf_counter_ns() - start) / 1_000_000


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--games", type=int, default=128)
    parser.add_argument("--repeats", type=int, default=8)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output", type=Path, default=Path("results/boards.csv"))
    args = parser.parse_args()
    if min(args.games, args.repeats) < 1:
        parser.error("Games and repeats must be positive.")
    games = generate(args.games, args.seed)
    engines = {"array_ms": BoardArray, "bitboard_ms": BoardBitboard}
    for engine in engines.values():
        replay(engine, games)
    rows = []
    for i in range(args.repeats):
        order = list(engines) if i % 2 == 0 else list(reversed(engines))
        times = {name: replay(engines[name], games) for name in order}
        rows.append(
            dict(
                trial=i + 1,
                seed=args.seed,
                games=args.games,
                turns=sum(map(len, games)),
                first=order[0].removesuffix("_ms"),
                **times,
            )
        )
    args.output.parent.mkdir(exist_ok=True, parents=True)
    with args.output.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    array, bits = (median(row[field] for row in rows) for field in engines)
    print(f"Median: {array:.2f} ms array, {bits:.2f} ms bitboard ({array / bits:.2f}x)")


if __name__ == "__main__":
    main()
