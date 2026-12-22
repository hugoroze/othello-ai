# Othello AI

Play against a search algorithm, watch two engines compete, or reproduce the experiments behind their decisions. Built in Python with Pygame.

[Play locally](#play-locally) · [Benchmark methods](docs/experiments.md) · [Game records](docs/results/) · [Tests](tests/)

![Othello AI after 28 moves. The board highlights legal moves, and the sidebar shows the score and search statistics.](docs/game.png)

## What I measured

I implemented the rules twice, using an 8 × 8 array as a reference and two 64-bit masks for the search engine. That made it possible to check every move against an independent implementation before comparing performance.

| Experiment | Result |
| --- | --- |
| [Replay 128 games](docs/results/boards.csv) | **3.82× faster** with bitboards on the test machine. Median time fell from 662.88 ms to 173.69 ms. |
| [Search eight positions at depth 4](docs/results/pruning.csv) | Alpha-beta visited **78.4% fewer nodes** with the same move and score on every position. |
| [Compare four strategies](docs/experiments.md#heuristic-tournament) | Mixed evaluation won **66 of 96 games** across both depths. |

## Play locally

Use Python 3.10–3.12. The desktop game needs only Pygame.

```bash
git clone https://github.com/hugoroze/othello-ai.git
cd othello-ai
python -m venv .venv
```

Activate the environment with `.venv\Scripts\Activate.ps1` in PowerShell or `source .venv/bin/activate` on macOS and Linux. Then run

```bash
python -m pip install -r requirements.txt
python -m src.gui.main
```

You play Black against Negamax with alpha-beta pruning by default. Click a green dot to place a disc. A dot on a disc marks the last move. The game passes automatically if one side has no legal move.

| Control | Action |
| --- | --- |
| Black and White arrows | Choose Human, Minimax or Negamax for each side. **AB** enables alpha-beta pruning. |
| Heuristic arrows | Select the shared evaluation strategy. |
| Depth arrows or ↑ / ↓ | Adjust how many placements the AI looks ahead. Start at 3 or 4. Deep searches can take a long time. |
| Space | Pause or resume. Replay after a game ends. |
| U | Undo to the last human decision. In AI vs AI, rewind one move and pause. |
| R / Esc | Start a new game with the same settings / quit. |

## Which strategy wins?

I ran **192 games** across eight starting positions and two search depths. Every pair of heuristics played each opening twice with colors reversed. Each player used Negamax with alpha-beta pruning.

![Wins, draws and losses for four strategies at depths three and four](docs/tournament.png)

Mixed evaluation led at both depths. The positional strategy moved from third to second as depth increased. These results describe the sampled openings and fixed move order. [See the evaluation weights, limitations and reproduction commands](docs/experiments.md).

## Explore the code

- [Board engines](src/engine/) implement legal moves, captures and board updates.
- [Search](src/ai/) compares Minimax and Negamax with optional alpha-beta pruning. Both handle forced passes and terminal scores.
- [Desktop UI](src/gui/) keeps input responsive while a worker searches. Changing settings cancels pending moves.
- [Benchmarks](benchmarks/) generate paired timings, game transcripts and tournament standings.

## Run the checks

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
ruff check src tests benchmarks
ruff format --check src tests benchmarks
```

The tests cover illegal moves, edge wrapping, passes, game endings, agreement between algorithms and the desktop event loop. They also replay the published tournaments with the array engine. No display is required.
