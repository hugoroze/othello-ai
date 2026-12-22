# Reproducing the Othello experiments

Run the commands below from the repository root. The [reference CSVs](results/) stay under `docs/results/`. New measurements go to the ignored `results/` folder.

## Board representation

The [array engine](../src/engine/board_array.py) scans squares and follows each of eight directions. The [bitboard engine](../src/engine/board_bitboard.py) keeps one integer mask per color. A1 is bit 0 and H8 is bit 63. Edge masks prevent a horizontal shift from wrapping onto the next row.

```bash
python -m benchmarks.boards --games 128 --repeats 8 --seed 42
```

The benchmark uses a seeded random player to generate 128 games. Before timing, it compares move lists and captured squares on both engines. It then warms up both implementations, replays the **same 7,736 turns** eight times per engine and alternates which one runs first.

| Engine | Median per 128 games |
| --- | ---: |
| 2D array | 662.88 ms |
| Bitboard | 173.69 ms |

[All eight paired trials](results/boards.csv) ran on Windows with Python 3.12.1 and an AMD Ryzen 5 5600H. The 3.82× ratio divides the two medians. The timed section includes board construction, move generation and application. It excludes random selection, validation against the second engine, AI search and rendering. Timings depend on hardware and system load.

## Alpha-beta pruning

```bash
python -m benchmarks.pruning
```

The [pruning experiment](results/pruning.csv) searches the same eight positions twice with Negamax at depth 4 and mixed evaluation. A node counts one child created by playing a move. The root and passes do not add nodes. The experiment checks that both the score and the selected move agree before recording each row.

| Search | Child nodes across eight openings |
| --- | ---: |
| Full tree | 22,466 |
| Alpha-beta | 4,853 |

This is a 78.4% reduction in nodes. The amount saved depends on move ordering. Both versions use row-major order and keep the first move on equal scores.

Minimax scores leaves for the root player. Negamax scores them for the current player and negates the score on return. A pass changes sides without consuming depth. When neither side can play, a win scores 10,000 plus the disc margin, a loss has the opposite sign and a draw scores zero.

## Heuristic tournament

```bash
python -m benchmarks.tournament --openings 8 --seed 42 --depth 3 --jobs 4 --output results/depth3.csv
python -m benchmarks.tournament --openings 8 --seed 42 --depth 4 --jobs 4 --output results/depth4.csv
python -m benchmarks.chart --input results --output results/tournament.png
```

The tournament samples eight distinct boards after six random placements. For each of six pairs of strategies it plays both colors on every opening. This yields 96 games per depth, 48 per strategy. All players use the same search algorithm and depth within a game.

[Depth 3 records](results/depth3.csv) · [Depth 4 records](results/depth4.csv)

Each record contains the opening, the rest of the game in board coordinates and the final disc totals. `--` represents a forced pass. [Replay tests](../tests/test_results.py) check every placement with the array engine, verify the final counts and ensure that each pairing is present.

### Evaluation weights

The [heuristics](../src/ai/heuristics.py) combine four terms. Disc count and mobility use the percentage difference between the two sides. Position is a weighted sum that rewards corners. Frontier exposure penalizes discs bordering empty squares.

| Mode | Discs | Position | Mobility | Frontier |
| --- | ---: | ---: | ---: | ---: |
| Absolute | 1 | 0 | 0 | 0 |
| Positional | 0.2 | 1 | 0 | 0 |
| Mobility | 0.2 | 0.3 | 1 | 0.3 |
| Mixed, 46–60 empty squares | 0 | 2 | 0.5 | 0.5 |
| Mixed, 15–45 empty squares | 0.1 | 1.5 | 1 | 0.2 |
| Mixed, 0–14 empty squares | 3 | 0.5 | 0 | 0 |

Mixed evaluation won 32 games at depth 3 and 34 at depth 4. Positional evaluation won 24 and 32 respectively. Two extra wins separated them at depth 4. The eight openings are a small sample, and deterministic games sharing an opening are related. More seeds and different move orderings would help assess how stable that ranking is.

## Recreate the preview

```bash
python -m src.gui.main --preview results/game.png
```

The preview runs Minimax against Negamax for 28 moves with alpha-beta pruning and mixed evaluation at depth 3. The displayed search time and installed fonts can vary by machine.

[Back to Othello AI](../README.md)
