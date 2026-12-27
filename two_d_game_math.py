"""Optional, offline math for existing 2D game skills. No automatic hooks.

Positions use pixels, time uses seconds, and positive Y points down.
Run examples with: python -m doctest two_d_game_math.py
"""
from math import floor, isfinite


def jump_parameters(height, apex_time):
    """Return (positive jump speed, gravity) for an ideal ballistic arc.

    Pass speed to Body.jump and gravity to Body.step. Discrete integration
    means actual height depends on the timestep; tune at your fixed step.

    >>> jump_parameters(80, 0.4)
    (400.0, 1000.0)
    """
    if not all(isfinite(v) and v > 0 for v in (height, apex_time)):
        raise ValueError('height and apex_time must be finite and positive')
    speed = 2 * height / apex_time
    return speed, speed / apex_time


def dead_zone_target(camera, target, half_width, half_height):
    """Return the minimum-shift camera center; extents are world pixels.

    Apply the result through the existing camera follow and bounds logic.

    >>> dead_zone_target((0, 0), (12, -8), 5, 10)
    (7, 0)
    """
    if not all(isfinite(v) and v >= 0 for v in (half_width, half_height)):
        raise ValueError('dead-zone extents must be finite and nonnegative')
    cx, cy = camera
    tx, ty = target
    return (min(max(cx, tx - half_width), tx + half_width),
            min(max(cy, ty - half_height), ty + half_height))


def world_to_tile(point, tile_size):
    """Map a world point to integer TileMap indices; floor negatives too.

    >>> world_to_tile((-0.1, 32), 16)
    (-1, 2)
    """
    if not isfinite(tile_size) or tile_size <= 0:
        raise ValueError('tile_size must be finite and positive')
    x, y = point
    return floor(x / tile_size), floor(y / tile_size)


def fit_viewport(logical_size, screen_size):
    """Return (scale, x_offset, y_offset) for a centered letterboxed HUD.

    For hit testing use (screen_point - offset) / scale on each axis;
    discard taps outside the logical rectangle before testing buttons.

    >>> fit_viewport((320, 180), (800, 600))
    (2.5, 0.0, 75.0)
    """
    w, h = logical_size
    sw, sh = screen_size
    if not all(isfinite(v) and v > 0 for v in (w, h, sw, sh)):
        raise ValueError('viewport dimensions must be finite and positive')
    scale = min(sw / w, sh / h)
    return scale, (sw - w * scale) / 2, (sh - h * scale) / 2
