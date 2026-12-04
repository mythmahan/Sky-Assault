"""Enemy classes for SKY ASSAULT.

Movement is deliberately tied to the selected difficulty:
EASY = horizontal patrol only; MEDIUM = gentle variation; HARD = broad,
changing movement; IRAN MODE = fast, layered, unpredictable sci-fi patterns.
Enemy durability also scales by campaign level and enemy family.
"""
import math
import random
import pygame
from settings import WIDTH, HEIGHT

# Keep enemy sprites and their health bars below the top HUD and campaign info.
# The HUD occupies y=0..86 and the campaign status is drawn around y=105.
ENEMY_MIN_CENTER_Y = 165


class Enemy(pygame.sprite.Sprite):
    SIZE = (56, 56)
    BASE_HP = 1
    HP_EVERY_LEVELS = 4
    MAX_LEVEL_BONUS = 4

    def __init__(self, x, y, hp, speed, score, kind, mode="MEDIUM", level=1):
        super().__init__()
        self.pos = pygame.Vector2(x, y)
        self.level = max(1, int(level))
        # Every enemy family has its own durability progression.
        # Fractional armour growth means every campaign level has a distinct
        # durability profile, without suddenly making enemies bullet sponges.
        level_bonus = min(self.MAX_LEVEL_BONUS, (self.level - 1) * self.HP_PER_LEVEL)
        self.max_hp = max(1.0, float(hp) + level_bonus)
        self.hp = self.max_hp
        self.speed = float(speed)
        self.score = int(score)
        self.kind = kind
        self.mode = mode.upper()
        self.age = 0.0
        self.fire_timer = random.uniform(1.0, 2.2)
        self.phase = random.random() * math.tau
        self.base_y = float(y)
        self.direction = random.choice((-1, 1))
        self.lane_left = 38
        self.lane_right = WIDTH - 38
        self.lateral_speed = random.uniform(75, 125)
        self.next_change = random.uniform(0.7, 1.4)
        self.target_x = float(x)
        # Iran Mode uses a smooth decision/steering model rather than frame-by-frame
        # random jitter. Each craft periodically chooses a new tactical waypoint.
        self.ai_velocity = pygame.Vector2(random.uniform(-45, 45), random.uniform(-12, 12))
        self.ai_target = pygame.Vector2(
            random.uniform(90, WIDTH - 90),
            random.uniform(145, 300),
        )
        self.ai_decision_timer = random.uniform(0.35, 0.75)
        self.ai_dive_timer = random.uniform(1.2, 2.8)
        self.ai_dive_strength = 0.0
        self.hit_flash = 0.0
        self.image = pygame.Surface(self.SIZE, pygame.SRCALPHA)
        self.rect = self.image.get_rect(center=(round(x), round(y)))

    def update(self, dt, player, level):
        self.age += dt
        self.fire_timer -= dt
        self.hit_flash = max(0.0, self.hit_flash - dt)
        self.move(dt, player, level)
        self.pos.x = max(self.lane_left, min(self.lane_right, self.pos.x))
        # Keep every difficulty's aircraft inside the visible combat envelope.
        # Medium/Hard previously spawned above the screen and only oscillated
        # around that off-screen base_y, so they could remain invisible forever.
        # Include the sprite and its health bar below the HUD/status area.
        visible_top = ENEMY_MIN_CENTER_Y
        visible_bottom = HEIGHT * 0.64
        self.pos.y = max(visible_top, min(visible_bottom, self.pos.y))
        self.rect.center = (round(self.pos.x), round(self.pos.y))
        if self.pos.y > HEIGHT + 75 or self.pos.x < -90 or self.pos.x > WIDTH + 90:
            self.kill()

    def move(self, dt, player, level):
        self._move_laterally(dt, level)

    def _bounce_sweep(self, dt, speed_multiplier=1.0):
        """Clean left/right patrol. No vertical movement is added here."""
        self.pos.x += self.direction * self.lateral_speed * speed_multiplier * dt
        if self.pos.x <= self.lane_left:
            self.pos.x = self.lane_left
            self.direction = 1
        elif self.pos.x >= self.lane_right:
            self.pos.x = self.lane_right
            self.direction = -1

    def _move_laterally(self, dt, level, scale=1.0):
        mode = self.mode
        level_factor = min(1.55, 1.0 + max(0, level - 1) * 0.035)

        if mode == "EASY":
            # Strict horizontal movement: y never changes after spawning.
            self._bounce_sweep(dt, scale * level_factor)

        elif mode == "MEDIUM":
            # Still a readable horizontal sweep, with only a tiny vertical drift.
            self._bounce_sweep(dt, scale * level_factor)
            self.pos.y = self.base_y + math.sin(self.age * 1.35 + self.phase) * 10

        elif mode == "HARD":
            # Wider side-to-side arcs, irregular direction changes and vertical weaving.
            self.next_change -= dt
            if self.next_change <= 0:
                self.direction = random.choice((-1, 1))
                self.target_x = random.uniform(self.lane_left, self.lane_right)
                self.next_change = random.uniform(0.42, 0.92) / level_factor
            sweep = self.direction * self.lateral_speed * 0.72
            steering = max(-1.0, min(1.0, (self.target_x - self.pos.x) / max(95.0, 170.0 - level * 5.0)))
            self.pos.x += (sweep + steering * self.lateral_speed * 1.15) * scale * level_factor * dt
            hard_weave = 22 + min(10, level) * 0.8
            self.pos.y = self.base_y + math.sin(self.age * 2.8 + self.phase) * hard_weave
            if self.pos.x <= self.lane_left or self.pos.x >= self.lane_right:
                at_left = self.pos.x <= self.lane_left
                self.pos.x = max(self.lane_left, min(self.lane_right, self.pos.x))
                self.direction = 1 if at_left else -1
                # Redirect the next tactical waypoint away from the boundary;
                # otherwise steering can repeatedly drive into the same edge.
                self.target_x = self.width * (0.72 if at_left else 0.28) if hasattr(self, "width") else WIDTH * (0.72 if at_left else 0.28)

        else:  # IRAN MODE
            # AI-like tactical movement: choose changing waypoints, accelerate smoothly,
            # feint, reposition and occasionally dive. Randomness is decision-based,
            # not per-frame, so motion remains fluid and intentional.
            self.ai_decision_timer -= dt
            self.ai_dive_timer -= dt
            if self.ai_decision_timer <= 0:
                self.ai_target.x = random.uniform(self.lane_left + 12, self.lane_right - 12)
                # Keep enemies in the visible combat area; vary altitude as they maneuver.
                self.ai_target.y = random.uniform(ENEMY_MIN_CENTER_Y, min(390, HEIGHT * 0.58))
                self.ai_decision_timer = random.uniform(0.38, 0.88) / min(1.65, level_factor)
                # Occasionally reverse the target suddenly to create a believable feint.
                if random.random() < min(0.42, 0.16 + level * 0.018):
                    self.ai_target.x = max(self.lane_left + 12, min(self.lane_right - 12,
                        self.pos.x + random.choice((-1, 1)) * random.uniform(150, 300)))
            if self.ai_dive_timer <= 0:
                self.ai_dive_strength = random.uniform(45, 105)
                self.ai_dive_timer = random.uniform(1.8, 3.8) / min(1.4, level_factor)

            to_target = self.ai_target - self.pos
            if to_target.length_squared() > 1:
                desired_velocity = to_target.normalize() * (self.lateral_speed * 1.55 * scale * level_factor)
            else:
                desired_velocity = pygame.Vector2()
            # Smooth acceleration gives the craft weight and prevents twitchy movement.
            response = min(1.0, dt * (2.8 + level * 0.12))
            self.ai_velocity += (desired_velocity - self.ai_velocity) * response
            self.pos += self.ai_velocity * dt

            # Small, non-repeating evasive offsets layered over the waypoint path.
            evasive = math.sin(self.age * (2.1 + self.phase % 1.2) + self.phase) * 13
            self.pos.y += evasive * dt
            self.ai_dive_strength = max(0.0, self.ai_dive_strength - 42 * dt)
            self.pos.y += self.ai_dive_strength * dt
            if self.pos.x <= self.lane_left or self.pos.x >= self.lane_right:
                at_left = self.pos.x <= self.lane_left
                self.pos.x = max(self.lane_left, min(self.lane_right, self.pos.x))
                # Turn back into the playfield instead of accumulating outward
                # velocity against the position clamp.
                self.ai_target.x = WIDTH * (0.72 if at_left else 0.28)
                self.ai_velocity.x = abs(self.ai_velocity.x) if at_left else -abs(self.ai_velocity.x)
            self.pos.y = max(ENEMY_MIN_CENTER_Y, min(HEIGHT * 0.66, self.pos.y))

    def take_damage(self, amount=1):
        """Apply projectile damage and return True exactly when destroyed."""
        self.hp = max(0.0, self.hp - max(0.1, float(amount)))
        self.hit_flash = 0.12
        return self.hp <= 0

    # Kept for compatibility with any older game code calling damage().
    def damage(self, amount=1):
        return self.take_damage(amount)

    def draw(self, surface):
        if self.hit_flash > 0:
            flash = self.image.copy()
            flash.fill((115, 115, 115, 0), special_flags=pygame.BLEND_RGB_ADD)
            surface.blit(flash, self.rect)
        else:
            surface.blit(self.image, self.rect)
        # Always-visible compact health bar makes hits and enemy durability clear.
        bar_w = 38
        bar_h = 5
        x = self.rect.centerx - bar_w // 2
        y = self.rect.top - 9
        pygame.draw.rect(surface, (28, 31, 39), (x, y, bar_w, bar_h))
        ratio = max(0.0, self.hp / self.max_hp)
        color = (90, 235, 130) if ratio > 0.55 else (255, 190, 65) if ratio > 0.25 else (255, 75, 80)
        pygame.draw.rect(surface, color, (x, y, int(bar_w * ratio), bar_h))


class FixedWingAircraft(Enemy):
    """Enemy fighter aircraft: quick, narrow silhouette and agile handling."""
    BASE_HP = 1
    HP_PER_LEVEL = 0.25
    MAX_LEVEL_BONUS = 4.0

    def __init__(self, x, y, level=1, speed_scale=1.0, mode="MEDIUM"):
        super().__init__(x, y, self.BASE_HP, (118 + level * 8) * speed_scale,
                         100, "plane", mode, level)
        self.lateral_speed = random.uniform(105, 155) * speed_scale
        pygame.draw.polygon(self.image, (196, 61, 70), [(28, 53), (34, 20), (28, 5), (22, 20)])
        pygame.draw.polygon(self.image, (245, 139, 91), [(22, 25), (2, 39), (21, 35), (28, 45), (35, 35), (54, 39), (34, 25)])
        pygame.draw.polygon(self.image, (112, 38, 57), [(22, 43), (28, 54), (34, 43)])
        pygame.draw.ellipse(self.image, (40, 61, 82), (23, 18, 10, 15))
        pygame.draw.line(self.image, (255, 215, 130), (28, 7), (28, 13), 2)


class Helicopter(Enemy):
    """Armoured helicopter with a rotor, tail boom and skids."""
    BASE_HP = 2
    HP_PER_LEVEL = 0.45
    MAX_LEVEL_BONUS = 6.0

    def __init__(self, x, y, level=1, speed_scale=1.0, mode="MEDIUM"):
        super().__init__(x, y, self.BASE_HP, (83 + level * 5) * speed_scale,
                         160, "heli", mode, level)
        self.lateral_speed = random.uniform(65, 105) * speed_scale
        pygame.draw.line(self.image, (205, 220, 205), (28, 4), (28, 17), 3)
        pygame.draw.line(self.image, (205, 220, 205), (5, 7), (51, 7), 3)
        pygame.draw.ellipse(self.image, (67, 133, 100), (12, 19, 32, 22))
        pygame.draw.ellipse(self.image, (147, 195, 139), (21, 21, 15, 15))
        pygame.draw.rect(self.image, (42, 91, 75), (43, 26, 12, 5))
        pygame.draw.polygon(self.image, (74, 112, 89), [(51, 24), (55, 17), (56, 32)])
        pygame.draw.line(self.image, (205, 220, 205), (18, 43), (40, 43), 3)
        pygame.draw.line(self.image, (205, 220, 205), (21, 39), (18, 45), 2)
        pygame.draw.line(self.image, (205, 220, 205), (37, 39), (40, 45), 2)


class Warship(Enemy):
    """Naval vessel with a broad hull, deck, bridge and gun turrets."""
    BASE_HP = 3
    HP_PER_LEVEL = 0.60
    MAX_LEVEL_BONUS = 8.0

    def __init__(self, x, y, level=1, speed_scale=1.0, mode="MEDIUM"):
        super().__init__(x, y, self.BASE_HP, (35 + level * 1.8) * speed_scale,
                         300, "ship", mode, level)
        self.lateral_speed = random.uniform(35, 65) * speed_scale
        pygame.draw.polygon(self.image, (76, 105, 132), [(28, 55), (5, 14), (51, 14)])
        pygame.draw.polygon(self.image, (145, 165, 178), [(28, 48), (12, 17), (44, 17)])
        pygame.draw.rect(self.image, (194, 203, 197), (18, 20, 20, 15))
        pygame.draw.rect(self.image, (94, 120, 139), (22, 11, 12, 12))
        pygame.draw.rect(self.image, (213, 194, 135), (24, 5, 8, 8))
        pygame.draw.line(self.image, (235, 220, 165), (28, 3), (28, 12), 2)
        pygame.draw.circle(self.image, (45, 70, 91), (14, 23), 4)
        pygame.draw.circle(self.image, (45, 70, 91), (42, 23), 4)


def make_enemy(level, speed_scale=1.0, mode="MEDIUM", spawn_pos=None):
    """Create one of the three enemy families with level-scaled durability."""
    # Keep spawns away from extreme edges and avoid placing a new craft directly
    # on top of the player at the lower part of the screen.
    x = random.randint(82, WIDTH - 82)
    if mode.upper() == "EASY":
        # Easy enemies enter in the upper half and then patrol strictly sideways.
        y = random.randint(165, 250)
        pool = ["plane"] * 7 + ["heli"] * 2 + ["ship"]
    elif mode.upper() == "MEDIUM":
        # Spawn fully on-screen; movement is lateral with a small vertical weave.
        y = random.randint(165, 245)
        pool = ["plane"] * 5 + ["heli"] * 3 + ["ship"] * 2
    elif mode.upper() == "HARD":
        # Hard mode should increase agility, not hide enemies above the viewport.
        y = random.randint(165, 240)
        pool = ["plane"] * 4 + ["heli"] * 3 + ["ship"] * 3
    else:
        # Iran Mode enemies enter already on-screen instead of spending several
        # seconds hidden above the top edge while their vertical weave continues.
        y = random.randint(170, 250)
        pool = ["plane"] * 3 + ["heli"] * 3 + ["ship"] * 4
    if spawn_pos is not None:
        x, y = spawn_pos
    classes = {"plane": FixedWingAircraft, "heli": Helicopter, "ship": Warship}
    return classes[random.choice(pool)](x, y, level, speed_scale, mode)


# Backwards-compatible name for older code and extensions.
EnemyPlane = FixedWingAircraft
