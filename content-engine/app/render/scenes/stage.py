"""The stage around every scene: a soft backdrop, drifting tiles, the mosaic wipe between scenes, previews and a progress bar.

None of this depends on what a scene teaches. It gives every scene the same finish, so the templates only draw the lesson.
"""

import math
import random

import numpy as np
from manim import Circle, LEFT, LaggedStart, ManimColor, RIGHT, Rectangle, RoundedRectangle, VGroup, config, interpolate_color

from .kit import BLUE, CORAL, FG, MINT, TILES, YELLOW

WALL_SEED = 7  # the wipe that ends a scene and the one that opens the next are the same pattern, so the cut between them is invisible
WALL_COLUMNS, WALL_ROWS, WALL_TILE = 14, 8, 1.3
SLOTS = [(-6.5, 3.3), (6.5, 3.1), (-6.6, -3.1), (6.4, -3.2), (-3.4, -3.65), (3.6, 3.75), (-6.0, 0.3), (6.2, -0.1), (0.3, -3.7)]
PROGRESS_Y, PROGRESS_WIDTH, PROGRESS_GAP = -3.62, 5.6, 0.14


def backdrop() -> VGroup:
    """A soft gradient, cool at the top and warm at the bottom, with a glow in three corners. It is drawn as vector bands and
    circles, never as an image: an image makes every camera move many times slower to render. It is far larger than the frame
    so a camera move never shows its edge."""
    width, height, bands = config.frame_width * 2.4, config.frame_height * 2.4, 48
    shapes = VGroup(*[
        Rectangle(width=width, height=height / bands * 1.02, stroke_width=0, fill_opacity=1,
                  fill_color=interpolate_color(ManimColor("#f5f8ff"), ManimColor("#fcf7e6"), k / (bands - 1)))
        .move_to([0, height / 2 - (k + 0.5) * height / bands, 0])
        for k in range(bands)])
    for cx, cy, colour, strength in ((-0.4, 0.38, YELLOW, 0.34), (0.44, -0.46, MINT, 0.30), (0.42, 0.40, BLUE, 0.12)):
        for ring in range(8):  # circles that add up toward the middle read as a soft glow
            shapes.add(Circle(radius=6.0 - ring * 0.7, stroke_width=0, fill_color=colour, fill_opacity=strength / 8)
                       .move_to([cx * config.frame_width, cy * config.frame_height, 0]))
    shapes.set_z_index(-50)
    return shapes


def drifters(seed: int) -> list:
    """Soft rounded tiles in the four brand colours that drift slowly near the edges, the mosaic of the logo."""
    rnd = random.Random(seed)
    tiles = []
    for i, (x, y) in enumerate(SLOTS):
        size = rnd.uniform(0.55, 1.5)
        tile = RoundedRectangle(corner_radius=size * 0.28, width=size, height=size, stroke_width=0,
                                fill_color=TILES[(i + seed) % 4], fill_opacity=rnd.uniform(0.10, 0.18))
        tile.rotate(rnd.uniform(-0.6, 0.6)).move_to([x + rnd.uniform(-0.3, 0.3), y + rnd.uniform(-0.25, 0.25), 0]).set_z_index(-40)
        home, amp = tile.get_center().copy(), rnd.uniform(0.12, 0.3)
        speed, phase, spin, clock = rnd.uniform(0.35, 0.7), rnd.uniform(0, math.tau), rnd.uniform(-0.12, 0.12), [0.0]

        def drift(mob, dt, home=home, amp=amp, speed=speed, phase=phase, spin=spin, clock=clock):
            clock[0] += dt
            mob.move_to(home + np.array([math.sin(clock[0] * speed + phase) * amp, math.cos(clock[0] * speed * 0.8 + phase) * amp, 0.0]))
            mob.rotate(spin * dt)

        tile.add_updater(drift)
        tiles.append(tile)
    return tiles


def wall(centre, covered: bool) -> list:
    """A grid of coloured tiles that covers the whole frame (`covered`) or sits ready to grow, ordered along a diagonal."""
    tiles = []
    for row in range(WALL_ROWS):
        for col in range(WALL_COLUMNS):
            at = [centre[0] + (col - (WALL_COLUMNS - 1) / 2) * WALL_TILE, centre[1] + (row - (WALL_ROWS - 1) / 2) * WALL_TILE, 0]
            tile = RoundedRectangle(corner_radius=0.22, width=WALL_TILE * 1.03, height=WALL_TILE * 1.03, stroke_width=0,
                                    fill_color=TILES[(row * 3 + col * 2 + WALL_SEED) % 4], fill_opacity=1).move_to(at).set_z_index(100)
            if not covered:
                tile.scale(0.02)
            tiles.append((at[0] - at[1], tile))
    return [tile for _, tile in sorted(tiles, key=lambda pair: pair[0])]


def wipe_away(tiles: list, run_time: float):
    """The opening of a scene: the tiles shrink away along the diagonal and show the lesson underneath."""
    return LaggedStart(*[t.animate.scale(0.02).rotate(0.5) for t in tiles], lag_ratio=0.012, run_time=run_time)


def wipe_over(tiles: list, run_time: float):
    """The end of a scene: the tiles grow until they cover the frame, exactly like the next scene's opening."""
    return LaggedStart(*[t.animate.scale(1 / 0.02) for t in tiles], lag_ratio=0.012, run_time=run_time)


def ghost(group, strength: float = 0.1):
    """A very faint copy of a part that is not shown yet, so the frame is never empty and the picture's layout is already there."""
    faint = group.copy()
    for piece in faint.family_members_with_points():
        piece.set_fill(opacity=piece.get_fill_opacity() * strength)
        piece.set_stroke(opacity=piece.get_stroke_opacity() * strength)
    return faint


def progress_bar(index: int, total: int, hold: float):
    """One segment per scene along the bottom: finished ones filled, the current one filling as the scene plays."""
    seg = (PROGRESS_WIDTH - PROGRESS_GAP * (total - 1)) / total
    segments = VGroup(*[
        RoundedRectangle(corner_radius=0.05, width=seg, height=0.1, stroke_width=0, fill_color=BLUE if k < index else FG,
                         fill_opacity=0.85 if k < index else 0.12)
        for k in range(total)]).arrange(RIGHT, buff=PROGRESS_GAP).move_to([0, PROGRESS_Y, 0]).set_z_index(5)
    current = segments[index]
    fill = RoundedRectangle(corner_radius=0.05, width=seg, height=0.1, stroke_width=0, fill_color=CORAL, fill_opacity=1)
    fill.move_to(current).set_z_index(6)
    clock = [0.0]

    def grow(mob, dt):
        clock[0] += dt
        mob.stretch_to_fit_width(max(0.02, seg * min(1.0, clock[0] / hold)), about_edge=LEFT)

    fill.add_updater(grow)
    return segments, fill
