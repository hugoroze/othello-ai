"""Fixed logical layout for the desktop game and its reproducible preview."""

from functools import lru_cache

import pygame
from pygame import Rect, Surface, draw, gfxdraw

from src.engine import BLACK, WHITE, notation
from src.gui.game import NAMES, Game, Settings

SIZE = (1060, 736)
CELL = 72
BOARD = Rect(60, 112, 8 * CELL, 8 * CELL)
PAPER = "#F5F5EF"
INK = "#162E29"
MUTED = "#536B62"
FOREST = "#125346"
ACCENT = "#D6F28A"
BORDER = "#D8E0D9"
SNOW = "#FFFFFF"
CONTROLS = {
    "undo": Rect(674, 22, 92, 42),
    "new": Rect(778, 22, 126, 42),
    "pause": Rect(916, 22, 112, 42),
}
ROWS = {
    name: Rect(688, 284 + i * 53, 340, 50)
    for i, name in enumerate(("black", "white", "mode", "depth"))
}


@lru_cache(maxsize=32)
def font(size: int, bold: bool = False):
    return pygame.font.SysFont(
        "segoeui,dejavusans,arial" if bold else "arial,dejavusans", size, bold
    )


def text(surface, label, size, x, y, color=INK, bold=False, align="midleft"):
    image = font(size, bold).render(str(label), True, color)
    surface.blit(image, image.get_rect(**{align: (x, y)}))


def rounded(surface, rect, color, radius=12, outline=None):
    draw.rect(surface, color, rect, border_radius=radius)
    if outline:
        draw.rect(surface, outline, rect, 1, border_radius=radius)


def circle(surface, x, y, radius, color):
    c = pygame.Color(color)
    gfxdraw.filled_circle(surface, x, y, radius, c)
    gfxdraw.aacircle(surface, x, y, radius, c)


@lru_cache(maxsize=8)
def disc(color: int, radius: int) -> Surface:
    """Render a small bevel and directional shading once per disc size."""
    scale = 4
    radius *= scale
    d = radius + 5 * scale
    image = Surface((d * 2, d * 2), pygame.SRCALPHA)
    dark = color == BLACK
    draw.circle(image, (0, 20, 14, 55), (d, d + 3 * scale), radius + scale)
    draw.circle(image, "#071412" if dark else "#B9BEB3", (d, d + 2 * scale), radius)
    draw.circle(image, "#101918" if dark else "#E1E3D8", (d, d), radius)
    top = pygame.Color("#41484B" if dark else "#FFFFFF")
    bottom = pygame.Color("#0E1215" if dark else "#E7E8DE")
    for row in range(-radius + 1, radius):
        width = int(((radius - 1) ** 2 - row**2) ** 0.5)
        shade = top.lerp(bottom, (row + radius) / (radius * 2))
        draw.line(image, shade, (d - width, d + row), (d + width, d + row))
    return pygame.transform.smoothscale(image, (2 * d // scale, 2 * d // scale))


def piece(screen, color, x, y, radius):
    image = disc(color, radius)
    screen.blit(image, image.get_rect(center=(x, y)))


def header(screen, game, mouse):
    for i in range(4):
        circle(
            screen, 42 + (i % 2) * 18, 34 + (i // 2) * 18, 7, FOREST if i in (0, 3) else "#9DC650"
        )
    text(screen, "Othello", 30, 82, 41, bold=True)
    text(screen, "AI", 30, 90 + font(30, True).size("Othello")[0], 41, FOREST, True)
    for name, box in CONTROLS.items():
        active = name == "pause"
        hover = box.collidepoint(mouse)
        color = SNOW if active else INK
        fill = ("#18705B" if hover else FOREST) if active else ("#E4ECE4" if hover else PAPER)
        rounded(screen, box, fill, 12, None if active else BORDER)
        label = {
            "undo": "Undo",
            "new": "New game",
            "pause": "Replay" if game.over else "Resume" if game.paused else "Pause",
        }[name]
        if active and not game.paused and not game.over:
            for x in (box.x + 23, box.x + 30):
                draw.rect(screen, color, (x, box.y + 14, 4, 14), border_radius=2)
            text(screen, label, 16, box.x + 46, box.centery - 1, color, True)
        else:
            text(screen, label, 16, box.centerx, box.centery - 1, color, True, "center")


def draw_board(screen, game, settings, mouse):
    rounded(screen, Rect(32, 84, 632, 632), "#103F36", 20)
    label = "#B3D3C4"
    for i in range(8):
        text(screen, "ABCDEFGH"[i], 13, BOARD.x + i * CELL + 36, 98, label, True, "center")
        text(screen, i + 1, 13, 46, BOARD.y + i * CELL + 36, label, True, "center")
    legal = game.board.legal_mask(game.turn) if not game.over and not game.paused else 0
    latest = game.history[-1].move if game.history else None
    for row in range(8):
        for col in range(8):
            bit = 1 << (8 * row + col)
            cell = Rect(BOARD.x + col * CELL, BOARD.y + row * CELL, CELL, CELL)
            x, y = cell.center
            fill = "#217F66" if (row + col) % 2 == 0 else "#22846B"
            if (row, col) == latest:
                fill = "#499873"
            draw.rect(screen, fill, cell.inflate(-2, -2))
            if bit & (game.board.black | game.board.white):
                color = BLACK if game.board.black & bit else WHITE
                piece(screen, color, x, y, 29)
                if (row, col) == latest:
                    circle(screen, x, y, 5, ACCENT if color == BLACK else FOREST)
            elif bit & legal:
                if cell.collidepoint(mouse) and settings.player(game.turn) == "Human":
                    draw.rect(screen, "#50A17A", cell.inflate(-2, -2))
                    draw.circle(screen, ACCENT, (x, y), 27, 2)
                circle(screen, x, y, 6, ACCENT)
    for i in (2, 6):
        for j in (2, 6):
            circle(screen, BOARD.x + i * CELL, BOARD.y + j * CELL, 4, "#103F36")


def sidebar(screen, game, settings, mouse):
    text(screen, game.status, 26, 688, 106, bold=True)
    text(
        screen,
        f"Move {len(game.history) + (not game.over):02d}",
        15,
        1028,
        108,
        MUTED,
        True,
        "midright",
    )
    for x, color, mask in [(688, BLACK, game.board.black), (864, WHITE, game.board.white)]:
        active = game.turn == color and not game.over
        rounded(
            screen,
            Rect(x, 140, 164, 92),
            FOREST if active else SNOW,
            16,
            None if active else BORDER,
        )
        piece(screen, color, x + 36, 186, 20)
        text(screen, NAMES[color], 14, x + 70, 164, ACCENT if active else MUTED, True)
        text(screen, f"{mask.bit_count():02d}", 31, x + 68, 199, SNOW if active else INK, True)
    text(screen, "Match settings", 19, 688, 262, bold=True)
    for (name, box), label in zip(
        ROWS.items(), ("Black", "White", "Heuristic", "Depth"), strict=True
    ):
        if box.collidepoint(mouse):
            rounded(screen, box, "#E4ECE4", 8)
        text(screen, label, 16, 694, box.centery, MUTED)
        value = getattr(settings, name)
        if name == "mode":
            value = value.title()
        text(screen, value, 16, 898, box.centery, INK, True, "center")
        for cx, sign in [(794, -1), (1009, 1)]:
            cy = box.centery
            draw.lines(
                screen,
                FOREST,
                False,
                [(cx - 3 * sign, cy - 5), (cx + 2 * sign, cy), (cx - 3 * sign, cy + 5)],
                2,
            )
        draw.line(screen, BORDER, box.bottomleft, box.bottomright)
    if game.over:
        text(screen, "Search time", 19, 688, 522, bold=True)
        for i, side in enumerate((BLACK, WHITE)):
            times = [r.search.ms for r in game.history if r.turn == side and r.search]
            summary = (
                f"{sum(times):,} ms total  /  {sum(times) / len(times):.0f} ms avg"
                if times
                else "Human"
            )
            text(screen, NAMES[side], 16, 688, 560 + 32 * i, bold=True)
            text(screen, summary, 16, 1028, 560 + 32 * i, MUTED, False, "midright")
    else:
        search_panel(screen, game)
    history_panel(screen, game)


def search_panel(screen, game):
    text(screen, "Last search", 19, 688, 522, bold=True)
    record = next((r for r in reversed(game.history) if r.search), None)
    info = record.search if record else None
    if record:
        text(
            screen,
            f"{NAMES[record.turn]}   {notation(record.move)}",
            15,
            1028,
            522,
            FOREST,
            True,
            "midright",
        )
    rounded(screen, Rect(688, 550, 340, 78), SNOW, 12, BORDER)
    metrics = [
        ("Nodes", f"{info.nodes:,}" if info else "–"),
        ("Time", f"{info.ms} ms" if info else "–"),
        ("Score", f"{info.score:+.1f}" if info else "–"),
    ]
    for i, (name, value) in enumerate(metrics):
        cx = 745 + 113 * i
        text(screen, name, 14, cx, 570, MUTED, False, "center")
        text(screen, value, 17, cx, 600, INK, True, "center")


def history_panel(screen, game):
    text(screen, "Recent moves", 17, 688, 652, bold=True)
    if game.passed:
        text(screen, NAMES[game.passed] + " passed", 14, 1028, 652, FOREST, True, "midright")
    if not game.history:
        text(screen, "Select a marked square to play.", 16, 688, 692, MUTED)
    for i, item in enumerate(game.history[-5:]):
        x = 688 + i * 69
        rounded(screen, Rect(x, 675, 63, 36), SNOW, 9, BORDER)
        piece(screen, item.turn, x + 15, 693, 8)
        text(screen, notation(item.move), 14, x + 29, 693, INK, True)


def render(screen: Surface, game: Game, settings: Settings, mouse=(-1, -1)):
    screen.fill(PAPER)
    header(screen, game, mouse)
    draw_board(screen, game, settings, mouse)
    sidebar(screen, game, settings, mouse)
