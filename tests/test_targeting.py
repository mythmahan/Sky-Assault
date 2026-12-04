import math
import unittest

from src.targeting import enemy_shot_direction, target_is_active


class FakeSprite:
    def __init__(self, grouped):
        self.grouped = grouped

    def alive(self):
        return self.grouped


class TargetingTests(unittest.TestCase):
    def test_player_can_be_tracked_even_without_sprite_group(self):
        class Player:
            is_player_target = True

            def alive(self):
                return False

        self.assertTrue(target_is_active(Player()))

    def test_destroyed_group_sprite_is_not_tracked(self):
        self.assertFalse(target_is_active(FakeSprite(False)))
        self.assertTrue(target_is_active(FakeSprite(True)))

    def test_enemy_outside_cone_fires_straight_down(self):
        dx, dy = enemy_shot_direction((100, 100), (500, 300), 10, 1.0)
        self.assertAlmostEqual(dx, 0.0)
        self.assertAlmostEqual(dy, 1.0)

    def test_assist_strength_changes_aim_and_direction_is_normalized(self):
        weak = enemy_shot_direction((100, 100), (200, 300), 45, 0.2)
        strong = enemy_shot_direction((100, 100), (200, 300), 45, 0.9)
        self.assertGreater(strong[0], weak[0])
        self.assertAlmostEqual(math.hypot(*weak), 1.0, places=7)
        self.assertAlmostEqual(math.hypot(*strong), 1.0, places=7)

    def test_zero_distance_falls_back_safely(self):
        self.assertEqual(enemy_shot_direction((10, 10), (10, 10), 30, 1), (0.0, 1.0))


if __name__ == "__main__":
    unittest.main()
