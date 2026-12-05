"""Cheap pixel helpers: game-area crop and frame change measurement."""
from __future__ import annotations

import io
from dataclasses import dataclass

import numpy as np
from PIL import Image


def decode(jpeg: bytes) -> Image.Image:
    return Image.open(io.BytesIO(jpeg)).convert('RGB')


@dataclass(frozen=True)
class Box:
    left: int
    top: int
    right: int   # exclusive
    bottom: int  # exclusive

    @property
    def width(self) -> int:
        return self.right - self.left

    @property
    def height(self) -> int:
        return self.bottom - self.top


def game_area(img: Image.Image, tol: int = 6, min_frac: float = 0.04) -> Box:
    """Bounding box of the game canvas when the page around it is one flat colour.

    Many jam games draw a fixed-size canvas in the middle of a plain page. If the border pixels are
    not all close to one colour, or the box would be tiny, the whole frame is returned.
    """
    a = np.asarray(img, dtype=np.int16)
    h, w, _ = a.shape
    full = Box(0, 0, w, h)
    border = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
    bg = np.median(border, axis=0)
    if np.abs(border - bg).max() > tol * 3:  # JPEG noise allowance; a busy border means no flat page
        return full
    diff = np.abs(a - bg).max(axis=2) > tol * 3
    rows = np.where(diff.any(axis=1))[0]
    cols = np.where(diff.any(axis=0))[0]
    if rows.size == 0 or cols.size == 0:
        return full
    box = Box(int(cols[0]), int(rows[0]), int(cols[-1]) + 1, int(rows[-1]) + 1)
    if box.width * box.height < min_frac * w * h or box.width < 32 or box.height < 32:
        return full
    return box


def change(a: Image.Image, b: Image.Image, size: int = 256, level: int = 24) -> float:
    """Fraction of pixels that changed visibly between two frames, on small greyscale copies.

    A fraction (not a mean) so a small sprite moving on a big still screen still registers.
    """
    x = np.asarray(a.convert('L').resize((size, size)), dtype=np.int16)
    y = np.asarray(b.convert('L').resize((size, size)), dtype=np.int16)
    return float((np.abs(x - y) > level).mean())
