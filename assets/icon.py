#!/usr/bin/env python3
"""Generate assets/icon.png - the plugin icon for Beautiful Desktop GPUI.

An original mark: a GPU-rendered window frame over a Taffy layout grid,
with an entity node wired into it. The grid is the layout GPUI lays out
every frame; the node is the entity that owns the state behind it.

Stdlib only (zlib + struct). Run from the repo root:

    python3 assets/icon.py
"""

from __future__ import annotations

import math
import struct
import zlib
from pathlib import Path
from typing import List, Tuple

SIZE = 512
BG = (16, 24, 38)        # deep blue-black field
INK = (226, 232, 240)    # window frame strokes
GRID = (58, 82, 112)     # the Taffy layout grid
ACCENT = (86, 156, 214)  # the entity node
EDGE = (117, 200, 160)   # the entity's connection to the scene


def image() -> List[List[Tuple[int, int, int]]]:
    px = [[BG for _ in range(SIZE)] for _ in range(SIZE)]

    def stroke(x: int, y: int, color=INK, width: int = 12) -> None:
        half = width // 2
        for dx in range(-half, half + 1):
            for dy in range(-half, half + 1):
                a, b = x + dx, y + dy
                if 0 <= a < SIZE and 0 <= b < SIZE:
                    px[b][a] = color

    def line(x0: int, y0: int, x1: int, y1: int, color=INK, width: int = 12) -> None:
        steps = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(steps + 1):
            x = round(x0 + (x1 - x0) * i / steps)
            y = round(y0 + (y1 - y0) * i / steps)
            stroke(x, y, color, width)

    def fill_rect(x0: int, y0: int, x1: int, y1: int, color) -> None:
        for y in range(max(0, y0), min(SIZE, y1 + 1)):
            for x in range(max(0, x0), min(SIZE, x1 + 1)):
                px[y][x] = color

    def fill_circle(cx: int, cy: int, radius: int, color) -> None:
        for y in range(max(0, cy - radius), min(SIZE, cy + radius + 1)):
            span = int(math.sqrt(max(0, radius * radius - (y - cy) ** 2)))
            for x in range(max(0, cx - span), min(SIZE, cx + span + 1)):
                px[y][x] = color

    def rounded_rect(x0: int, y0: int, x1: int, y1: int, radius: int, color, width: int = 14) -> None:
        for x in range(x0 + radius, x1 - radius + 1):
            for y in (x0, y1):
                stroke(x, y, color, width)
        for y in range(y0 + radius, y1 - radius + 1):
            for x in (x0, x1):
                stroke(x, y, color, width)
        corners = (
            (x0 + radius, y0 + radius, 180, 270),
            (x1 - radius, y0 + radius, 270, 360),
            (x1 - radius, y1 - radius, 0, 90),
            (x0 + radius, y1 - radius, 90, 180),
        )
        for cx, cy, start, end in corners:
            for angle in range(start, end + 1):
                rad = math.radians(angle)
                stroke(round(cx + radius * math.cos(rad)), round(cy + radius * math.sin(rad)), color, width)

    # The window frame: a rounded rectangle with a title bar.
    frame_x0, frame_y0, frame_x1, frame_y1 = 72, 96, 440, 400
    rounded_rect(frame_x0, frame_y0, frame_x1, frame_y1, 26, INK, width=16)
    line(frame_x0, frame_y0 + 52, frame_x1, frame_y0 + 52, INK, width=12)

    # The Taffy layout grid: rows and columns inside the frame.
    grid_x0, grid_y0, grid_x1, grid_y1 = 104, 176, 408, 368
    for i in range(1, 4):
        x = grid_x0 + (grid_x1 - grid_x0) * i // 4
        line(x, grid_y0, x, grid_y1, GRID, width=6)
    for i in range(1, 3):
        y = grid_y0 + (grid_y1 - grid_y0) * i // 3
        line(grid_x0, y, grid_x1, y, GRID, width=6)

    # The GPU scene: the rendered elements sit on a baseline under the grid.
    line(grid_x0, grid_y1, grid_x1, grid_y1, ACCENT, width=10)

    # The entity node: the state owner, wired into the scene.
    node_x, node_y = 256, 264
    line(node_x, node_y, node_x, grid_y1, EDGE, width=10)
    fill_circle(node_x, node_y, 34, ACCENT)
    fill_circle(node_x, node_y, 20, BG)

    # The composition root below the window: the app that owns the scene.
    line(frame_x0 + 48, 456, frame_x1 - 48, 456, EDGE, width=12)
    for offset in range(3):
        cx = frame_x0 + 96 + offset * 104
        fill_circle(cx, 456, 16, INK)
        fill_circle(cx, 456, 9, EDGE)

    return px


def write_png(path: Path, px) -> None:
    raw = bytearray()
    for row in px:
        raw.append(0)  # filter: none
        for r, g, b in row:
            raw.extend((r, g, b))

    def make(kind: bytes, data: bytes) -> bytes:
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

    ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + make(b"IHDR", ihdr)
        + make(b"IDAT", zlib.compress(bytes(raw), 9))
        + make(b"IEND", b"")
    )


if __name__ == "__main__":
    out = Path(__file__).resolve().parent / "icon.png"
    write_png(out, image())
    print("wrote %s (%dx%d)" % (out, SIZE, SIZE))
