"""Lightweight tactical AI director for SKY ASSAULT.

This is deterministic steering/coordination logic, not a machine-learning model.
It coordinates enemy spacing, spawn placement, HUD-safe bounds and crowd control
across every difficulty so individual movement patterns do not fight each other.
"""
from __future__ import annotations

import math
import random


class GameAIEngine:
    """Shared enemy-coordination layer applied after individual enemy steering."""

    MODE_GAPS = {
        "EASY": 66.0,
        "MEDIUM": 70.0,
        "HARD": 74.0,
        "IRAN MODE": 78.0,
    }

    def __init__(self, width, height, hud_top=165):
        self.width = float(width)
        self.height = float(height)
        self.hud_top = float(hud_top)
        self.side_margin = 42.0
        self.bottom_limit = self.height * 0.64

    def spawn_position(self, enemies, mode="MEDIUM", attempts=28):
        """Find a visible spawn lane with enough room; return None if overcrowded."""
        gap = self.MODE_GAPS.get(mode.upper(), 70.0) * 1.15
        min_y = self.hud_top + 38.0
        max_y = min(self.height * 0.43, self.bottom_limit - 45.0)
        existing = [e for e in enemies if getattr(e, "alive", lambda: True)()]
        # Score several candidate lanes and choose the safest, rather than
        # accepting the first merely-valid random point. This reduces crowded
        # entrances and avoids repeatedly favouring the same side of the screen.
        best = None
        best_score = -1.0
        for _ in range(max(1, attempts)):
            x = random.uniform(self.side_margin + 65, self.width - self.side_margin - 65)
            y = random.uniform(min_y, max_y)
            nearest = min((math.hypot(x - e.pos.x, y - e.pos.y) for e in existing), default=self.width)
            if nearest < gap:
                continue
            center_bias = min(x - self.side_margin, self.width - self.side_margin - x)
            score = nearest + min(center_bias, 180.0) * 0.12 + random.uniform(0, 8)
            if score > best_score:
                best, best_score = (round(x), round(y)), score
        return best

    def coordinate(self, enemies, mode="MEDIUM", dt=1 / 60):
        """Resolve overlaps and near-future crowding while preserving movement style."""
        active = [e for e in enemies if getattr(e, "alive", lambda: True)()]
        if len(active) < 2:
            self._clamp_all(active)
            return

        mode = mode.upper()
        min_gap = self.MODE_GAPS.get(mode, 70.0)
        # Several inexpensive solver passes make the result stable even when
        # three or more enemies enter the same area in one frame.
        for _ in range(24):
            for i, first in enumerate(active):
                for second in active[i + 1:]:
                    dx = second.pos.x - first.pos.x
                    dy = second.pos.y - first.pos.y
                    distance_sq = dx * dx + dy * dy
                    if distance_sq >= min_gap * min_gap:
                        continue
                    if distance_sq < 0.001:
                        # Stable fallback direction avoids divide-by-zero and jitter.
                        angle = ((id(first) ^ id(second)) % 6283) / 1000.0
                        dx, dy = math.cos(angle), math.sin(angle)
                        distance = 1.0
                    else:
                        distance = math.sqrt(distance_sq)
                        dx, dy = dx / distance, dy / distance
                    overlap = min_gap - distance
                    # Symmetric separation: neither aircraft gets all the shove.
                    push = overlap * 0.50
                    first.pos.x -= dx * push
                    first.pos.y -= dy * push
                    second.pos.x += dx * push
                    second.pos.y += dy * push
            self._clamp_all(active)

        self._clamp_all(active)

    def _clamp_all(self, enemies):
        """Keep craft in the combat area and actively turn them away from edges.

        Merely clamping position caused a common failure mode: a craft whose
        steering target remained beyond an edge kept pushing against the clamp
        and appeared frozen. This method also repairs its steering state.
        """
        edge_buffer = 54.0
        for enemy in enemies:
            enemy.pos.x = max(self.side_margin, min(self.width - self.side_margin, enemy.pos.x))
            enemy.pos.y = max(self.hud_top, min(self.bottom_limit, enemy.pos.y))

            near_left = enemy.pos.x <= self.side_margin + edge_buffer
            near_right = enemy.pos.x >= self.width - self.side_margin - edge_buffer
            if near_left or near_right:
                inward = 1 if near_left else -1
                if hasattr(enemy, "direction"):
                    enemy.direction = inward
                if hasattr(enemy, "target_x"):
                    enemy.target_x = (self.width * 0.72 if near_left else self.width * 0.28)
                if hasattr(enemy, "ai_target"):
                    enemy.ai_target.x = (self.width * 0.72 if near_left else self.width * 0.28)
                if hasattr(enemy, "ai_velocity"):
                    # Remove outward momentum immediately, then add a small
                    # inward bias so the next steering update cannot pin it.
                    # Enforce a minimum inward speed without adding acceleration
                    # every frame (which would otherwise create runaway velocity).
                    if enemy.ai_velocity.x * inward < 38.0:
                        enemy.ai_velocity.x = inward * 38.0

            if hasattr(enemy, "rect"):
                enemy.rect.center = (round(enemy.pos.x), round(enemy.pos.y))
            if hasattr(enemy, "ai_target"):
                enemy.ai_target.x = max(self.side_margin + 8, min(self.width - self.side_margin - 8, enemy.ai_target.x))
                enemy.ai_target.y = max(self.hud_top, min(self.bottom_limit, enemy.ai_target.y))
            if hasattr(enemy, "base_y"):
                enemy.base_y = max(self.hud_top, min(self.bottom_limit, enemy.base_y))
