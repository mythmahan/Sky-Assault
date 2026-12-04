import math
import random
import unittest

from src.ai_engine import GameAIEngine


class Vector:
    def __init__(self, x, y):
        self.x, self.y = float(x), float(y)


class Rect:
    def __init__(self):
        self.center = (0, 0)


class DummyEnemy:
    def __init__(self, x, y):
        self.pos = Vector(x, y)
        self.rect = Rect()
        self.ai_target = Vector(x, y)
        self.base_y = y
        self.direction = -1
        self.target_x = x
        self.ai_velocity = Vector(-100, 0)

    def alive(self):
        return True


class GameAIEngineTests(unittest.TestCase):
    def setUp(self):
        self.engine = GameAIEngine(1280, 720, hud_top=165)

    def test_separates_cluster_in_every_difficulty(self):
        for mode, gap in self.engine.MODE_GAPS.items():
            enemies = [DummyEnemy(600 + i * 2, 220 + i * 2) for i in range(8)]
            self.engine.coordinate(enemies, mode, 1 / 60)
            for i, first in enumerate(enemies):
                for second in enemies[i + 1:]:
                    distance = math.hypot(first.pos.x - second.pos.x, first.pos.y - second.pos.y)
                    self.assertGreaterEqual(distance + 0.1, gap)

    def test_enemies_stay_inside_combat_bounds(self):
        enemies = [DummyEnemy(0, 0), DummyEnemy(1280, 720)]
        self.engine.coordinate(enemies, "IRAN MODE", 1 / 60)
        for enemy in enemies:
            self.assertGreaterEqual(enemy.pos.x, 42)
            self.assertLessEqual(enemy.pos.x, 1238)
            self.assertGreaterEqual(enemy.pos.y, 165)
            self.assertLessEqual(enemy.pos.y, 460.8)
            self.assertEqual(enemy.rect.center, (round(enemy.pos.x), round(enemy.pos.y)))

    def test_edge_stuck_enemies_are_steered_back_inward(self):
        left = DummyEnemy(42, 220)
        right = DummyEnemy(1238, 220)
        self.engine.coordinate([left, right], "IRAN MODE", 1 / 60)
        self.assertEqual(left.direction, 1)
        self.assertEqual(right.direction, -1)
        self.assertGreater(left.ai_target.x, 640)
        self.assertLess(right.ai_target.x, 640)
        self.assertGreater(left.ai_velocity.x, -100)
        self.assertLess(right.ai_velocity.x, 100)

    def test_edge_recovery_does_not_accumulate_unbounded_velocity(self):
        enemy = DummyEnemy(42, 220)
        enemy.ai_velocity.x = 120.0
        for _ in range(300):
            self.engine._clamp_all([enemy])
        self.assertAlmostEqual(enemy.ai_velocity.x, 120.0)

    def test_long_run_randomized_movement_stays_finite_and_in_bounds(self):
        rng = random.Random(20261204)
        for mode in self.engine.MODE_GAPS:
            enemies = [DummyEnemy(rng.uniform(42, 1238), rng.uniform(165, 460)) for _ in range(11)]
            for _ in range(500):
                for enemy in enemies:
                    enemy.pos.x += rng.uniform(-18, 18)
                    enemy.pos.y += rng.uniform(-8, 8)
                    enemy.ai_velocity.x += rng.uniform(-3, 3)
                self.engine.coordinate(enemies, mode, 1 / 60)
                for enemy in enemies:
                    self.assertTrue(math.isfinite(enemy.pos.x))
                    self.assertTrue(math.isfinite(enemy.pos.y))
                    self.assertGreaterEqual(enemy.pos.x, 42)
                    self.assertLessEqual(enemy.pos.x, 1238)
                    self.assertGreaterEqual(enemy.pos.y, 165)
                    self.assertLessEqual(enemy.pos.y, 460.8)

    def test_spawn_is_clear_of_existing_enemies(self):
        enemies = [DummyEnemy(640, 220)]
        spawn = self.engine.spawn_position(enemies, "HARD")
        self.assertIsNotNone(spawn)
        self.assertGreaterEqual(math.hypot(spawn[0] - 640, spawn[1] - 220), 74 * 1.15)
        self.assertGreaterEqual(spawn[1], 203)


if __name__ == "__main__":
    unittest.main()
