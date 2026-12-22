"""Replay every published game with the independent array implementation."""

import csv
from collections import Counter
from pathlib import Path

import pytest

from benchmarks.pruning import compare
from benchmarks.tournament import openings, play, standings
from src.ai.heuristics import MODES
from src.engine import BLACK, WHITE, notation
from src.engine.board_array import BoardArray

RESULTS = Path(__file__).resolve().parents[1] / "docs" / "results"


@pytest.mark.parametrize("depth", [3, 4])
def test_recorded_games(depth):
    with (RESULTS / f"depth{depth}.csv").open(encoding="utf-8") as stream:
        games = list(csv.DictReader(stream))
    lines = [" ".join(map(notation, line)) for line in openings(8, 42)]
    expected = Counter((b, w, line) for b in MODES for w in MODES if b != w for line in lines)
    assert Counter((g["black"], g["white"], g["opening"]) for g in games) == expected
    for g in games:
        assert int(g["depth"]) == depth
        board, turn = BoardArray(), BLACK
        for token in (g["opening"] + " " + g["moves"]).split():
            if token == "--":
                assert not board.legal_moves(turn) and board.legal_moves(3 - turn)
            else:
                board.apply_move((int(token[1]) - 1, ord(token[0]) - 65), turn)
            turn = 3 - turn
        assert not board.legal_moves(BLACK) and not board.legal_moves(WHITE)
        for side, color in [("black", BLACK), ("white", WHITE)]:
            assert sum(row.count(color) for row in board.board) == int(g[side + "_discs"])
    assert all(sum(counts) == 48 for counts in standings(games).values())


def test_search_reproduces_recorded_game():
    with (RESULTS / "depth3.csv").open(encoding="utf-8") as stream:
        expected = next(csv.DictReader(stream))
    actual = play(("absolute", "positional", openings(1, 42)[0], 3))
    assert {key: str(value) for key, value in actual.items()} == expected


def test_pruning_experiment():
    with (RESULTS / "pruning.csv").open(encoding="utf-8") as stream:
        expected = list(csv.DictReader(stream))
    for row, recorded in zip(compare(), expected, strict=True):
        assert row["score"] == pytest.approx(float(recorded["score"]))
        for field in ("opening", "move", "full_nodes", "pruned_nodes"):
            assert str(row[field]) == recorded[field]
