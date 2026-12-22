"""Compare exact Negamax searches with and without alpha-beta pruning."""

import argparse
import csv
from pathlib import Path

from benchmarks.tournament import openings
from src.ai.negamax import choose_move_negamax
from src.engine import BLACK, notation
from src.engine.board_bitboard import BoardBitboard


def compare(depth: int = 4) -> list[dict]:
    rows = []
    for line in openings(8, 42):
        board, turn = BoardBitboard(), BLACK
        for move in line:
            board.apply_move(move, turn)
            turn = 3 - turn
        best, full = choose_move_negamax(board, turn, depth, use_ab=False)
        pruned, ab = choose_move_negamax(board, turn, depth, use_ab=True)
        if best != pruned or full.score != ab.score:
            raise AssertionError(f"Pruning changed the result for {line}")
        rows.append(
            dict(
                opening=" ".join(map(notation, line)),
                depth=depth,
                move=notation(best),
                score=full.score,
                full_nodes=full.nodes,
                pruned_nodes=ab.nodes,
            )
        )
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("results/pruning.csv"))
    args = parser.parse_args()
    rows = compare()
    args.output.parent.mkdir(exist_ok=True, parents=True)
    with args.output.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    full = sum(row["full_nodes"] for row in rows)
    ab = sum(row["pruned_nodes"] for row in rows)
    print(f"{full:,} to {ab:,} nodes ({1 - ab / full:.1%} fewer)")
