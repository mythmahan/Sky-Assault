"""Pure targeting helpers shared by player and enemy weapons."""
from __future__ import annotations

import math


def target_is_active(target) -> bool:
    """Return whether a projectile target can still be tracked.

    Pygame Sprite.alive() means 'belongs to at least one sprite group'. The
    player is intentionally not in a group, so it needs an explicit marker.
    """
    if target is None:
        return False
    if getattr(target, "is_player_target", False):
        return True
    alive = getattr(target, "alive", None)
    return bool(alive()) if callable(alive) else True


def enemy_shot_direction(origin, predicted_target, cone_degrees, assist):
    """Return a normalized (x, y) direction, respecting a downward aim cone.

    Outside the configured cone an enemy fires straight down. Inside it, the
    aim correction is blended by ``assist`` (0..1).
    """
    ox, oy = float(origin[0]), float(origin[1])
    tx, ty = float(predicted_target[0]), float(predicted_target[1])
    dx, dy = tx - ox, ty - oy
    length = math.hypot(dx, dy)
    if length <= 1e-9:
        return 0.0, 1.0
    desired_x, desired_y = dx / length, dy / length
    angle = abs(math.degrees(math.atan2(desired_x, desired_y)))
    if angle > max(0.0, float(cone_degrees)):
        return 0.0, 1.0
    amount = max(0.0, min(1.0, float(assist)))
    x = desired_x * amount
    y = (1.0 - amount) + desired_y * amount
    blended_length = math.hypot(x, y)
    if blended_length <= 1e-9:
        return 0.0, 1.0
    return x / blended_length, y / blended_length
