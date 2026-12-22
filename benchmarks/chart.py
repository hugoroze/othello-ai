"""Draw the tournament summary directly from the two game logs."""

import argparse
import csv
from pathlib import Path

import pygame

from benchmarks.tournament import standings
from src.gui.view import FOREST, INK, MUTED, PAPER, SNOW, rounded, text


def chart(source: Path, output: Path) -> None:
    pygame.font.init()
    canvas = pygame.Surface((1060, 414))
    canvas.fill(PAPER)
    text(canvas, "Heuristic tournament", 28, 34, 41, INK, True)
    text(
        canvas,
        "48 games per strategy at each depth. Both colors played from each opening.",
        17,
        34,
        79,
        MUTED,
    )
    colors = [FOREST, "#B8D970", "#D0D9D3"]
    for i, label in enumerate(["Wins", "Draws", "Losses"]):
        x = 720 + i * 106
        rounded(canvas, pygame.Rect(x, 34, 16, 16), colors[i], 4)
        text(canvas, label, 15, x + 22, 41, INK, True)

    for x, depth in [(34, 3), (550, 4)]:
        with (source / f"depth{depth}.csv").open(encoding="utf-8") as file:
            table = standings(list(csv.DictReader(file)))
        if any(sum(row) != 48 for row in table.values()):
            raise ValueError("Chart expects eight openings per pairing.")
        rounded(canvas, pygame.Rect(x, 112, 476, 271), SNOW, 14)
        text(canvas, f"Depth {depth}", 20, x + 20, 142, INK, True)
        for i, col in enumerate(("W", "D", "L")):
            text(canvas, col, 14, x + 371 + 35 * i, 143, MUTED, True, "center")
        for i, name in enumerate(("mixed", "positional", "mobility", "absolute")):
            y = 195 + 49 * i
            text(canvas, name.title(), 16, x + 20, y, INK, True)
            left = x + 116
            for j, (count, color) in enumerate(zip(table[name], colors, strict=True)):
                if count:
                    draw_width = count * 4.75
                    pygame.draw.rect(
                        canvas,
                        color,
                        (round(left), y - 11, round(left + draw_width) - round(left), 22),
                    )
                    left += draw_width
                text(canvas, count, 16, x + 371 + 35 * j, y, INK, j == 0, "center")
    output.parent.mkdir(exist_ok=True, parents=True)
    pygame.image.save(canvas, str(output))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path("docs/results"))
    parser.add_argument("--output", type=Path, default=Path("results/tournament.png"))
    args = parser.parse_args()
    chart(args.input, args.output)
