import json
import math
import os
import random
import webbrowser
import pygame

from settings import WIDTH, HEIGHT, BG, CYAN, WHITE, GOLD, RED, get_save_file_path
from .player import Player
from .bullets import Bullet
from .enemies import make_enemy
from .explosions import Explosion
from .collision import bullet_hits, swept_bullet_hits_rect
from .pickups import Pickup
from .hud import HUD
from .menu import Menu
from .ai_engine import GameAIEngine
from .audio import Audio
from .bosses import StageBoss
from .targeting import enemy_shot_direction

# These are arcade difficulty presets, not separate campaign stages.
MODES = {
    # Player help decreases with difficulty; enemy targeting increases.
    # assist is the fraction of the angular correction applied at launch.
    # auto is projectile steering strength in radians per second.
    "EASY":       {"spawn": 1.55, "speed": 0.78, "fire": 1.45, "fuel": 0.48, "drop": 1.45,
                   "player_cone": 55.0, "player_assist": 0.90, "player_auto": 2.40,
                   "enemy_cone": 8.0, "enemy_assist": 0.08, "enemy_auto": 0.0, "survival": 1.0},
    "MEDIUM":     {"spawn": 1.20, "speed": 1.00, "fire": 1.00, "fuel": 0.65, "drop": 1.00,
                   "player_cone": 35.0, "player_assist": 0.55, "player_auto": 1.20,
                   "enemy_cone": 18.0, "enemy_assist": 0.38, "enemy_auto": 0.65, "survival": 1.25},
    "HARD":       {"spawn": 0.82, "speed": 1.28, "fire": 0.76, "fuel": 0.82, "drop": 0.82,
                   "player_cone": 18.0, "player_assist": 0.25, "player_auto": 0.45,
                   "enemy_cone": 32.0, "enemy_assist": 0.72, "enemy_auto": 1.45, "survival": 1.75},
    "IRAN MODE":  {"spawn": 0.48, "speed": 1.72, "fire": 0.48, "fuel": 1.00, "drop": 0.72,
                   "player_cone": 8.0, "player_assist": 0.08, "player_auto": 0.12,
                   "enemy_cone": 55.0, "enemy_assist": 0.96, "enemy_auto": 2.80, "survival": 2.5},
}


# Hard caps keep crowded waves readable and avoid unbounded sprite/update cost.
ENEMY_ALIVE_CAP = {"EASY": 5, "MEDIUM": 7, "HARD": 9, "IRAN MODE": 11}


class SkyAssault:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("SKY ASSAULT | 8-BIT AIR RAID")
        # Use the square pixel-art cover as the application/window icon.
        assets_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "images")
        logo_path = os.path.join(assets_dir, "sky_assault_logo.png")
        app_icon_path = os.path.join(assets_dir, "sky_assault_app_icon.png")
        self.fullscreen = False
        self.display = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)
        try:
            app_icon = pygame.image.load(app_icon_path).convert_alpha()
            pygame.display.set_icon(pygame.transform.smoothscale(app_icon, (64, 64)))
        except (pygame.error, OSError):
            pass
        # Render at a fixed arcade resolution, then scale to the window/display.
        # This keeps gameplay proportions and UI layout consistent at any size.
        self.screen = pygame.Surface((WIDTH, HEIGHT)).convert()
        self.scaled_frame = None
        self.scaled_frame_size = None
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("menlo", 19, bold=True)
        self.small = pygame.font.SysFont("menlo", 13)
        self.big = pygame.font.SysFont("menlo", 52, bold=True)
        self.menu = Menu(self.font, self.big, self.small)
        self.hud = HUD(self.font, self.small)
        self.audio = Audio()
        self.state = "intro"
        self.intro_elapsed = 0.0
        self.intro_duration = 6.5
        self.intro_start_rect = pygame.Rect(WIDTH - 184, HEIGHT - 91, 154, 52)
        self.intro_github_rect = pygame.Rect(30, HEIGHT - 54, 300, 24)
        try:
            self.intro_logo = pygame.image.load(logo_path).convert()
        except (pygame.error, OSError):
            self.intro_logo = None
        self.intro_particles = [(random.randrange(WIDTH), random.randrange(HEIGHT), random.choice((2, 3, 4)), random.uniform(18, 75)) for _ in range(90)]
        self.mode = "MEDIUM"
        self.game_mode = "ARCADE"
        self.selected_game_mode = "ARCADE"
        self.level_kills = 0
        self.level_quota = 9
        self.bosses = pygame.sprite.Group()
        self.level_transition_timer = 0.0
        self.level_names = ["COASTAL PATROL", "ISLAND SIEGE", "CARRIER STRIKE", "NIGHT RAID", "STORM FRONT", "PHANTOM ZONE", "ABYSSAL WAR", "SOLAR ASSAULT", "VOID SECTOR", "FINAL DEFENCE"]
        self.score = 0
        self.high = self.load_high()
        self.level = 1
        self.fuel = 100.0
        self.elapsed = 0
        self.survival_timer = 0.0
        self.survival_bonus_total = 0
        self.spawn_timer = 0
        self.shot_timer = 0
        self.player = None
        self.player_bullets = pygame.sprite.Group()
        self.enemy_bullets = pygame.sprite.Group()
        self.enemies = pygame.sprite.Group()
        # Shared tactical director: spacing, spawn placement and HUD-safe bounds.
        self.ai_engine = GameAIEngine(WIDTH, HEIGHT, hud_top=165)
        self.explosions = pygame.sprite.Group()
        self.pickups = pygame.sprite.Group()
        self.stars = [(random.randrange(WIDTH), random.randrange(HEIGHT), random.choice((1, 1, 2)), random.random() * math.tau) for _ in range(115)]
        self.bg_time = 0.0
        # Procedural scenery is generated once, then smoothly parallax-scrolled.
        # A tall field and varied shapes avoid the obvious short repeating loop.
        self.bg_clouds = [
            (random.randrange(-100, WIDTH + 100), random.randrange(-HEIGHT, HEIGHT * 2),
             random.randrange(75, 190), random.randrange(20, 58), random.uniform(5.0, 15.0),
             random.uniform(0.0, math.tau)) for _ in range(24)
        ]
        self.bg_islands = [
            (random.randrange(35, WIDTH - 35), random.randrange(-HEIGHT, HEIGHT * 2),
             random.uniform(0.65, 1.55), random.uniform(10.0, 22.0), random.uniform(0.0, math.tau))
            for _ in range(11)
        ]
        self.wave_offset = 0.0
        self.message = ""
        self.message_timer = 0
        self.pause_rects = []
        self.mode_rects = []

    def load_high(self):
        try:
            with open(get_save_file_path(), encoding="utf8") as f:
                return int(json.load(f).get("high_score", 0))
        except (OSError, ValueError, TypeError):
            return 0

    def save_high(self):
        try:
            save_path = get_save_file_path()
            os.makedirs(os.path.dirname(save_path) or ".", exist_ok=True)
            with open(save_path, "w", encoding="utf8") as f:
                json.dump({"high_score": self.high}, f)
        except OSError:
            pass

    def new_game(self, game_mode=None):
        self.score = 0
        if game_mode is not None:
            self.game_mode = game_mode
        self.menu.selected = 0
        self.level = 1
        self.level_kills = 0
        self.level_quota = 9
        self.level_transition_timer = 0.0
        self.bosses.empty()
        self.fuel = 100.0
        self.elapsed = 0
        self.survival_timer = 0.0
        self.survival_bonus_total = 0
        self.spawn_timer = 0.6
        self.shot_timer = 0
        self.player = Player()
        self.player_bullets.empty()
        self.enemy_bullets.empty()
        self.enemies.empty()
        self.explosions.empty()
        self.pickups.empty()
        self.state = "playing"

    def level_name(self):
        return self.level_names[min(9, max(0, self.level - 1))]

    def level_difficulty_scale(self):
        return min(1.70, 1.0 + (self.level - 1) * 0.065)

    def fire_boss(self, boss):
        direction = pygame.Vector2(self.player.pos.x - boss.pos.x, self.player.pos.y - boss.pos.y)
        if direction.length_squared() == 0:
            direction = pygame.Vector2(0, 1)
        direction = direction.normalize()
        speed = 250 + self.level * 17
        spread = 0.16 if self.mode == "EASY" else 0.23 if self.mode == "MEDIUM" else 0.31
        pattern = boss.level % 3
        angles = (-spread, 0, spread) if pattern == 1 else (-spread * 1.6, -spread * 0.5, spread * 0.5, spread * 1.6) if pattern == 2 else (-spread * 2, -spread, 0, spread, spread * 2)
        for angle in angles:
            shot = direction.rotate_rad(angle)
            self.enemy_bullets.add(Bullet(boss.pos.x, boss.pos.y + 38, shot.x * speed, shot.y * speed, False))
        if pattern in (0, 2):
            self.enemy_bullets.add(Bullet(boss.pos.x - 55, boss.pos.y + 22, -85 - self.level * 4, 270 + self.level * 5, False))
            self.enemy_bullets.add(Bullet(boss.pos.x + 55, boss.pos.y + 22, 85 + self.level * 4, 270 + self.level * 5, False))
        self.audio.play("enemy")

    def begin_boss(self):
        self.bosses.empty()
        self.bosses.add(StageBoss(self.level, self.mode))
        self.message = f"WARNING: {self.bosses.sprites()[0].name} APPROACHING!"
        self.message_timer = 2.8
        self.audio.play("boom")

    def advance_level(self):
        self.level_transition_timer = 0.0
        if self.level >= 10:
            self.state = "victory"
            self.high = max(self.high, self.score)
            self.save_high()
            self.audio.play("power")
            return
        self.level += 1
        self.level_kills = 0
        self.level_quota = 7 + self.level * 2
        self.spawn_timer = 0.8
        self.enemies.empty()
        self.bosses.empty()
        self.player_bullets.empty()
        self.enemy_bullets.empty()
        self.fuel = min(100.0, self.fuel + 14)
        self.player.lives = min(5, self.player.lives + 1)
        self.state = "playing"
        self.message = f"STAGE {self.level:02d}: {self.level_name()}"
        self.message_timer = 2.5

    def background(self, dt):
        # Use elapsed time rather than frame-count movement so motion remains
        # consistent at different frame rates and during brief slowdowns.
        self.bg_time += dt
        self.wave_offset = (self.wave_offset + 24.0 * dt) % 100000.0
        stage_palettes = [
            ((7, 18, 35), (12, 48, 66), (35, 112, 78)),
            ((8, 24, 42), (18, 65, 79), (48, 125, 83)),
            ((9, 20, 39), (24, 58, 88), (57, 118, 91)),
            ((14, 17, 39), (42, 42, 87), (65, 92, 111)),
            ((12, 27, 45), (34, 73, 92), (91, 112, 82)),
            ((18, 16, 43), (55, 39, 93), (76, 90, 119)),
            ((5, 23, 38), (11, 76, 91), (43, 111, 106)),
            ((31, 18, 31), (93, 52, 48), (119, 99, 65)),
            ((13, 12, 34), (48, 31, 85), (78, 70, 126)),
            ((25, 9, 29), (90, 25, 66), (145, 55, 92)),
        ]
        palette = stage_palettes[self.level - 1] if self.game_mode == "LEVEL" else (BG, (12, 48, 66), (35, 112, 78))
        self.screen.fill(palette[0])

        # Soft atmospheric cloud banks: each drifts at its own speed and has
        # subtle horizontal movement, creating depth without a video-like loop.
        cloud_color = tuple(min(255, int(c * 1.22)) for c in palette[1])
        for x, base_y, width, height, speed, phase in self.bg_clouds:
            y = ((base_y + self.bg_time * speed) % (HEIGHT * 3)) - HEIGHT
            sway = math.sin(self.bg_time * 0.16 + phase) * 13.0
            cloud_rect = pygame.Rect(0, 0, width, height)
            cloud_rect.center = (int(x + sway), int(y))
            pygame.draw.ellipse(self.screen, cloud_color, cloud_rect)
            # A second, offset lobe softens the silhouette.
            lobe = cloud_rect.inflate(-int(width * 0.30), -int(height * 0.12))
            lobe.centerx += int(width * 0.24)
            pygame.draw.ellipse(self.screen, palette[1], lobe)

        # Ocean currents are long, gently undulating lines, not hard horizontal
        # bands. Their phases differ so the surface never looks like a looped clip.
        for row in range(15):
            base_y = row * 57 + 18
            points = []
            for x in range(-20, WIDTH + 31, 30):
                phase = row * 0.73 + x * 0.008
                y = base_y + math.sin(self.bg_time * 0.42 + phase) * 5.0
                y += math.sin(self.bg_time * 0.19 + phase * 1.7) * 2.2
                points.append((x, int(y)))
            shade = tuple(min(255, int(c * (0.72 + (row % 3) * 0.08))) for c in palette[1])
            pygame.draw.lines(self.screen, shade, False, points, 1)

        # Islands have different sizes and irregular coastlines. The long
        # scrolling field delays visual repetition and uses a separate speed.
        for x, base_y, scale, drift, phase in self.bg_islands:
            y = ((base_y + self.bg_time * drift) % (HEIGHT * 3)) - HEIGHT
            sway = math.sin(self.bg_time * 0.11 + phase) * 7.0
            cx, cy = int(x + sway), int(y)
            points = [
                (cx - int(38 * scale), cy - int(5 * scale)),
                (cx - int(25 * scale), cy - int(15 * scale)),
                (cx - int(7 * scale), cy - int(12 * scale)),
                (cx + int(8 * scale), cy - int(19 * scale)),
                (cx + int(30 * scale), cy - int(8 * scale)),
                (cx + int(39 * scale), cy + int(4 * scale)),
                (cx + int(18 * scale), cy + int(13 * scale)),
                (cx - int(12 * scale), cy + int(10 * scale)),
                (cx - int(34 * scale), cy + int(8 * scale)),
            ]
            pygame.draw.polygon(self.screen, palette[2], points)
            shore = tuple(min(255, c + 22) for c in palette[2])
            pygame.draw.lines(self.screen, shore, True, points[:5], 1)

        # Slow star drift and restrained twinkle add a distant depth layer.
        for x, y, radius, phase in self.stars:
            yy = (y + self.bg_time * (7.0 + radius * 4.0)) % HEIGHT
            twinkle = 0.72 + 0.28 * math.sin(self.bg_time * 1.7 + phase)
            color = tuple(int(c * twinkle) for c in (75, 145, 165))
            pygame.draw.circle(self.screen, color, (x, int(yy)), radius)

        if self.mode == "IRAN MODE":
            pulse = int(55 + 18 * math.sin(self.bg_time * 1.3))
            pygame.draw.line(self.screen, (pulse, 24, 93), (0, 100), (WIDTH, 100), 1)

    def alive_enemy_limit(self):
        """Scale the concurrent enemy budget gradually with campaign progress."""
        base = ENEMY_ALIVE_CAP.get(self.mode, 7)
        return min(base + 3, base + (max(1, self.level) - 1) // 3)

    def can_spawn_enemy(self):
        return len(self.enemies) < self.alive_enemy_limit()

    def targeting_stage_factor(self):
        # Arcade score levels and campaign stages both progress from 1 to 10.
        return max(0.38, 1.0 - (min(10, self.level) - 1) * 0.062)

    def find_aim_target(self, cone):
        """Find the nearest live enemy inside the forward targeting cone."""
        if cone <= 0:
            return None
        candidates = list(self.enemies) + list(self.bosses)
        best, best_distance = None, float("inf")
        for target in candidates:
            if not target.alive():
                continue
            delta = target.pos - self.player.pos
            if delta.y >= -1:
                continue
            angle = abs(math.degrees(math.atan2(delta.x, -delta.y)))
            if angle <= cone:
                distance = delta.length_squared()
                if distance < best_distance:
                    best, best_distance = target, distance
        return best

    def fire_player(self):
        if self.shot_timer > 0:
            return
        x, y = self.player.pos
        offsets = [0] if self.player.weapon == 1 else [-13, 13] if self.player.weapon == 2 else [-20, 0, 20]
        shot_damage = 2 if self.player.weapon >= 3 else 1
        cfg = MODES[self.mode]
        stage_factor = self.targeting_stage_factor()
        # Player assistance fades as the current level gets harder.
        cone = cfg["player_cone"] * stage_factor
        assist = cfg["player_assist"] * stage_factor
        auto = cfg["player_auto"] * stage_factor
        target = self.find_aim_target(cone)
        base_direction = pygame.Vector2(0, -1)
        if target is not None and assist > 0:
            desired = target.pos - self.player.pos
            if desired.length_squared() > 0:
                correction = base_direction.angle_to(desired)
                base_direction = base_direction.rotate(correction * assist)

        for dx in offsets:
            self.player_bullets.add(Bullet(
                x + dx, y - 28, base_direction.x * 690, base_direction.y * 690,
                True, shot_damage, target=target,
                homing_turn=auto if target is not None else 0.0,
            ))
        self.shot_timer = 0.19 if self.player.weapon == 1 else 0.13
        self.audio.play("shoot")

    def enemy_fire(self, enemy):
        cfg = MODES[self.mode]
        stage_factor = min(1.75, 1.0 + (min(10, self.level) - 1) * 0.075)
        speed = 220 * cfg["speed"]
        # Enemy aim assist predicts the player's position at projectile arrival.
        travel_time = max(0.0, min(0.70, (self.player.pos.y - enemy.pos.y) / max(140.0, speed)))
        predicted = self.player.pos + self.player.vel * travel_time
        predicted.x = max(20, min(WIDTH - 20, predicted.x))
        predicted.y = max(90, min(HEIGHT - 20, predicted.y))
        origin = (enemy.pos.x, enemy.pos.y + 15)
        assist = min(1.0, cfg["enemy_assist"] * stage_factor)
        # The configured cone now has a real gameplay effect: enemies outside
        # their difficulty-specific firing arc shoot downward rather than
        # snapping toward the player across the whole screen.
        raw_delta = predicted - pygame.Vector2(*origin)
        raw_angle = abs(math.degrees(math.atan2(raw_delta.x, raw_delta.y)))
        within_cone = raw_delta.length_squared() > 0 and raw_angle <= cfg["enemy_cone"]
        dx, dy = enemy_shot_direction(origin, predicted, cfg["enemy_cone"], assist)
        direction = pygame.Vector2(dx, dy)
        auto = min(3.2, cfg["enemy_auto"] * stage_factor) if within_cone else 0.0
        self.enemy_bullets.add(Bullet(
            enemy.pos.x, enemy.pos.y + 15, direction.x * speed, direction.y * speed,
            False, 1, target=self.player if auto > 0 else None, homing_turn=auto
        ))
        self.audio.play("enemy")

    def damage_player(self):
        if self.player.hit():
            self.audio.play("hit")
            self.explosions.add(Explosion(self.player.pos, 0.8))
            if self.player.lives <= 0:
                self.finish()

    def finish(self):
        self.state = "gameover"
        self.high = max(self.high, self.score)
        self.save_high()
        self.audio.play("boom")

    def maybe_drop_pickup(self, enemy):
        multiplier = MODES[self.mode]["drop"]
        roll = random.random()
        if roll < 0.045 * multiplier:
            self.pickups.add(Pickup(enemy.pos.x, enemy.pos.y, "heart"))
        elif roll < 0.22 * multiplier:
            self.pickups.add(Pickup(enemy.pos.x, enemy.pos.y, "fuel"))

    def update(self, dt):
        if self.state == "intro":
            self.intro_elapsed = min(self.intro_duration, self.intro_elapsed + dt)
            particles = []
            for x, y, size, speed in self.intro_particles:
                y += speed * dt
                if y > HEIGHT + 6:
                    y = -6
                    x = random.randrange(WIDTH)
                particles.append((x, y, size, speed))
            self.intro_particles = particles
            return
        if self.state == "levelcomplete":
            self.level_transition_timer -= dt
            if self.level_transition_timer <= 0:
                self.advance_level()
            return
        if self.state != "playing":
            return
        cfg = MODES[self.mode]
        keys = pygame.key.get_pressed()
        self.player.update(dt, keys)
        self.elapsed += dt
        self.fuel = max(0, self.fuel - dt * cfg["fuel"])
        self.shot_timer = max(0, self.shot_timer - dt)
        if keys[pygame.K_SPACE]:
            self.fire_player()

        if self.game_mode == "ARCADE":
            self.level = 1 + self.score // 1200
        level_scale = self.level_difficulty_scale() if self.game_mode == "LEVEL" else 1.0
        if self.game_mode == "ARCADE":
            self.spawn_timer -= dt
            if self.spawn_timer <= 0:
                if self.can_spawn_enemy():
                    spawn_pos = self.ai_engine.spawn_position(self.enemies, self.mode)
                    if spawn_pos is not None:
                        self.enemies.add(make_enemy(self.level, speed_scale=cfg["speed"], mode=self.mode, spawn_pos=spawn_pos))
                interval = max(0.30, cfg["spawn"] - min(0.42, self.level * 0.035))
                self.spawn_timer = interval * random.uniform(0.82, 1.18)
        else:
            # Ten handcrafted campaign stages. Each stage has a kill objective
            # followed by its own named boss encounter.
            if self.level_kills < self.level_quota and not self.bosses:
                self.spawn_timer -= dt
                if self.spawn_timer <= 0:
                    if self.can_spawn_enemy():
                        stage_speed = cfg["speed"] * level_scale
                        spawn_pos = self.ai_engine.spawn_position(self.enemies, self.mode)
                        if spawn_pos is not None:
                            self.enemies.add(make_enemy(self.level, speed_scale=stage_speed, mode=self.mode, spawn_pos=spawn_pos))
                    interval = max(0.38, (cfg["spawn"] - min(0.38, self.level * 0.032)) / min(1.55, level_scale))
                    self.spawn_timer = interval * random.uniform(0.86, 1.16)
            elif self.level_kills >= self.level_quota and not self.enemies and not self.bosses:
                self.begin_boss()

        # Survival scoring rewards staying alive and evading the enemy waves,
        # even when the player chooses not to destroy every enemy.
        self.survival_timer += dt
        while self.survival_timer >= 5.0:
            self.survival_timer -= 5.0
            mode_factor = 1.0 if self.game_mode == "ARCADE" else 0.85
            points = max(10, int(round(35 * cfg["survival"] * level_scale * mode_factor)))
            self.score += points
            self.survival_bonus_total += points
            self.message = f"SURVIVAL BONUS +{points}"
            self.message_timer = 1.35

        self.player_bullets.update(dt)
        self.enemy_bullets.update(dt)
        self.explosions.update(dt)
        self.pickups.update(dt)

        for enemy in list(self.enemies):
            enemy.update(dt, self.player, self.level)

        # Coordinate all individual enemy brains together so aircraft avoid
        # overlapping/crossing through one another after their own movement.
        self.ai_engine.coordinate(self.enemies, self.mode, dt)

        for enemy in list(self.enemies):
            if enemy.fire_timer <= 0 and 70 < enemy.pos.y < HEIGHT - 150:
                self.enemy_fire(enemy)
                enemy.fire_timer = random.uniform(1.5, 2.5) * cfg["fire"] / min(2.2, 1 + self.level * 0.12)

        for boss in list(self.bosses):
            boss.update(dt, self.player)
            if boss.fire_timer <= 0:
                self.fire_boss(boss)
                boss.fire_timer = max(0.42, random.uniform(1.0, 1.45) * cfg["fire"] / min(1.8, 1 + self.level * 0.045))

        for enemy, destroyed in bullet_hits(self.player_bullets, self.enemies):
            if destroyed:
                self.score += enemy.score
                self.explosions.add(Explosion(enemy.pos, 1.0 if enemy.kind == "ship" else 0.7))
                self.audio.play("boom")
                self.maybe_drop_pickup(enemy)
                if self.game_mode == "LEVEL":
                    self.level_kills += 1
                if self.score and self.score % 600 < enemy.score:
                    self.player.weapon = 3
                    self.player.weapon_timer = 9
                    self.audio.play("power")
                    self.message = "TRIPLE SHOT!"
                    self.message_timer = 1.5

        for boss, destroyed in bullet_hits(self.player_bullets, self.bosses):
            if destroyed:
                self.score += 1200 + self.level * 350
                self.explosions.add(Explosion(boss.pos, 2.0))
                self.audio.play("boom")
                self.bosses.empty()
                self.enemy_bullets.empty()
                self.state = "levelcomplete"
                self.level_transition_timer = 3.0
                self.message = f"BOSS DESTROYED! STAGE {self.level} CLEAR"
                self.message_timer = 3.0

        for bullet in list(self.enemy_bullets):
            if swept_bullet_hits_rect(bullet, self.player.rect, padding=1):
                bullet.kill()
                self.damage_player()

        for enemy in list(self.enemies):
            if enemy.rect.colliderect(self.player.rect):
                enemy.kill()
                self.damage_player()
                self.explosions.add(Explosion(enemy.pos))
        for boss in list(self.bosses):
            if boss.rect.colliderect(self.player.rect):
                self.damage_player()

        for pickup in list(self.pickup_collisions()):
            if pickup.kind == "heart":
                if self.player.lives < 5:
                    self.player.lives += 1
                    self.message = "EXTRA HEART! +1 LIFE"
                else:
                    self.score += 150
                    self.message = "HEART BONUS! +150"
            else:
                self.fuel = min(100, self.fuel + 28)
                self.message = "FUEL REFILLED!"
            pickup.kill()
            self.message_timer = 1.6
            self.audio.play("power")

        if self.fuel <= 0:
            self.finish()
        if self.message_timer > 0:
            self.message_timer -= dt

    def pickup_collisions(self):
        return [p for p in self.pickups if p.rect.colliderect(self.player.rect)]

    def overlay(self, title, lines):
        shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        shade.fill((2, 8, 18, 205))
        self.screen.blit(shade, (0, 0))
        title_surface = self.big.render(title, True, CYAN)
        self.screen.blit(title_surface, title_surface.get_rect(center=(WIDTH // 2, 190)))
        for i, line in enumerate(lines):
            txt = self.font.render(line, True, GOLD if i == 0 else WHITE)
            self.screen.blit(txt, txt.get_rect(center=(WIDTH // 2, 270 + i * 42)))

    def toggle_fullscreen(self):
        """Toggle native fullscreen without changing the game's logical resolution."""
        self.fullscreen = not self.fullscreen
        if self.fullscreen:
            self.display = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            self.display = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)

    def to_logical_mouse_pos(self, pos):
        """Convert display coordinates to the fixed 1280x720 game canvas."""
        display_w, display_h = self.display.get_size()
        scale = min(display_w / WIDTH, display_h / HEIGHT)
        rendered_w, rendered_h = WIDTH * scale, HEIGHT * scale
        offset_x, offset_y = (display_w - rendered_w) / 2, (display_h - rendered_h) / 2
        return (int((pos[0] - offset_x) / scale), int((pos[1] - offset_y) / scale))

    def handle(self, event):
        # F11 or Alt+Enter works from menus and during gameplay.
        if event.type == pygame.KEYDOWN and (
            event.key == pygame.K_F11 or
            (event.key == pygame.K_RETURN and event.mod & pygame.KMOD_ALT)
        ):
            self.toggle_fullscreen()
            return
        # Menu hitboxes are defined in logical 1280x720 coordinates.
        if event.type == pygame.MOUSEBUTTONDOWN:
            event = pygame.event.Event(event.type, {**event.dict, "pos": self.to_logical_mouse_pos(event.pos)})

        if self.state == "menu" and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.menu.dev_rect.collidepoint(event.pos):
                webbrowser.open("https://github.com/mythmahan")
                return

        if self.state == "intro":
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self.intro_elapsed >= self.intro_duration and self.intro_start_rect.collidepoint(event.pos):
                    self.state = "menu"
                    self.menu.selected = 0
                elif self.intro_github_rect.collidepoint(event.pos):
                    webbrowser.open("https://github.com/mythmahan")
            elif event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                if self.intro_elapsed >= self.intro_duration:
                    self.state = "menu"
                    self.menu.selected = 0
            return

        if self.state == "levelcomplete":
            return
        if self.state == "playing":
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                self.menu.selected = 0
                self.state = "pause"
            return

        if self.state == "pause":
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                self.state = "playing"
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_r:
                self.new_game()
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_m:
                self.state = "menu"
            elif event.type == pygame.MOUSEBUTTONDOWN:
                for i, rect in enumerate(self.pause_rects):
                    if rect.collidepoint(event.pos):
                        self.pause_action(i)
            elif event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                self.pause_action(self.menu.selected)
            elif event.type == pygame.KEYDOWN and event.key in (pygame.K_UP, pygame.K_w, pygame.K_DOWN, pygame.K_s):
                step = 1 if event.key in (pygame.K_DOWN, pygame.K_s) else -1
                self.menu.selected = (self.menu.selected + step) % 3
            return

        if self.state == "difficulty":
            options = ["EASY", "MEDIUM", "HARD", "IRAN MODE", "BACK"]
            result = self.menu.input(event, options)
            if result is not None:
                self.audio.play("menu")
                if result < 4:
                    self.mode = options[result]
                    self.new_game(self.selected_game_mode)
                else:
                    self.state = "menu"
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                self.state = "menu"
            return

        items = {
            "menu": ["ARCADE MODE", "LEVEL MODE (10 STAGES)", "SELECT DIFFICULTY", "INSTRUCTIONS", "SETTINGS", "EXIT"],
            "instructions": ["BACK"],
            "settings": ["MUSIC: ON" if self.audio.music_enabled else "MUSIC: OFF", "SOUND: ON" if self.audio.enabled else "SOUND: OFF", "BACK"],
            "gameover": ["PLAY AGAIN", "MAIN MENU", "EXIT"],
            "victory": ["PLAY CAMPAIGN AGAIN", "MAIN MENU", "EXIT"],
        }[self.state]
        result = self.menu.input(event, items)
        if result is None:
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE and self.state in ("instructions", "settings"):
                self.state = "menu"
            return
        self.audio.play("menu")
        if self.state == "menu":
            if result == 0:
                self.selected_game_mode = "ARCADE"
                self.menu.selected = 0
                self.state = "difficulty"
            elif result == 1:
                self.selected_game_mode = "LEVEL"
                self.menu.selected = 0
                self.state = "difficulty"
            elif result == 2:
                self.menu.selected = 1
                self.state = "difficulty"
            elif result == 3:
                self.menu.selected = 0
                self.state = "instructions"
            elif result == 4:
                self.menu.selected = 0
                self.state = "settings"
            else:
                pygame.event.post(pygame.event.Event(pygame.QUIT))
        elif self.state == "instructions":
            self.state = "menu"
        elif self.state == "settings":
            if result == 0:
                self.audio.toggle_music()
            elif result == 1:
                self.audio.toggle_sound()
            else:
                self.state = "menu"
        elif self.state in ("gameover", "victory"):
            if result == 0:
                self.new_game("LEVEL" if self.state == "victory" else self.game_mode)
            elif result == 1:
                self.state = "menu"
            else:
                pygame.event.post(pygame.event.Event(pygame.QUIT))

    def pause_action(self, index):
        if index == 0:
            self.state = "playing"
        elif index == 1:
            self.new_game()
        else:
            self.state = "menu"

    def retro_finish(self):
        # Subtle CRT scanlines and a thin arcade cabinet frame.
        for y in range(0, HEIGHT, 4):
            pygame.draw.line(self.screen, (3, 8, 15), (0, y), (WIDTH, y), 1)
        pygame.draw.rect(self.screen, (22, 92, 112), (3, 3, WIDTH - 6, HEIGHT - 6), 2)

    def draw_intro(self):
        """Wide 16:9 pixel-art title screen; square cover is used as a contained emblem."""
        t = self.intro_elapsed
        self.screen.fill((4, 10, 29))
        # Full-width layered sky, horizon and ocean establish a landscape composition.
        for y in range(0, HEIGHT, 4):
            shade = max(0, 22 - y // 42)
            pygame.draw.rect(self.screen, (4, 13 + shade, 38 + shade), (0, y, WIDTH, 4))
        horizon = 470
        pygame.draw.rect(self.screen, (8, 39, 78), (0, horizon, WIDTH, HEIGHT-horizon))
        for i in range(24):
            x = (i * 83 + int(t * (18 + i % 4) * 4)) % (WIDTH + 100) - 50
            y = horizon + 18 + (i * 17) % 205
            pygame.draw.line(self.screen, (18, 83, 133), (x, y), (x + 25 + i % 35, y), 2)
        # Pixel mountains along the horizon, deliberately spanning the 16:9 canvas.
        for i in range(-1, 13):
            x = i * 120
            peak = horizon - 25 - ((i * 37) % 70)
            pygame.draw.polygon(self.screen, (15, 47, 86), [(x-65,horizon),(x,peak),(x+78,horizon)])
            pygame.draw.line(self.screen, (49, 112, 165), (x, peak), (x+24, peak+22), 3)
        # Starfield and animated tracer pixels.
        for x, y, size, speed in self.intro_particles:
            twinkle = int(90 + 100 * (0.5 + 0.5 * math.sin(t * 3 + x * 0.03)))
            pygame.draw.rect(self.screen, (twinkle // 2, min(220, twinkle), 255), (int(x), int(y), size, size))
        for i in range(5):
            sx = (WIDTH + 150 - int((t * (150 + i*25)) % (WIDTH + 300)))
            sy = 110 + i * 58
            pygame.draw.line(self.screen, (255, 112, 54), (sx, sy), (sx-65, sy+19), 3)
            pygame.draw.rect(self.screen, (255, 220, 126), (sx-4, sy-2, 6, 6))
        # A large but clearly bounded square emblem sits left of the information panel.
        emblem_box = pygame.Rect(118, 100, 430, 430)
        pygame.draw.rect(self.screen, (7, 24, 53), emblem_box.inflate(16, 16))
        pygame.draw.rect(self.screen, (48, 167, 224), emblem_box.inflate(16, 16), 3)
        if self.intro_logo:
            logo = pygame.transform.scale(self.intro_logo, (430, 430))
            self.screen.blit(logo, emblem_box)
        else:
            title = self.big.render("SKY ASSAULT", True, CYAN)
            self.screen.blit(title, title.get_rect(center=emblem_box.center))
        # Right-hand arcade briefing panel makes the screen landscape, not a square splash.
        panel = pygame.Rect(640, 150, 520, 340)
        pygame.draw.rect(self.screen, (5, 20, 43), panel)
        pygame.draw.rect(self.screen, (34, 123, 177), panel, 2)
        heading = self.big.render("AIR RAID", True, (116, 211, 255))
        self.screen.blit(heading, (680, 190))
        sub = self.font.render("PIXEL ARCADE COMBAT", True, (255, 180, 91))
        self.screen.blit(sub, (684, 258))
        # Developer credits occupy the exact briefing-copy area shown in the
        # user's screenshot. The developer name is an interactive GitHub link.
        credit_label = self.small.render("Developed by :", True, (181, 211, 238))
        credit_name = self.small.render("MythMahan", True, (116, 211, 255))
        self.screen.blit(credit_label, (684, 322))
        name_x = 684 + credit_label.get_width() + 8
        self.screen.blit(credit_name, (name_x, 322))
        self.intro_github_rect = credit_name.get_rect(topleft=(name_x, 322)).inflate(10, 8)
        pygame.draw.line(self.screen, (75, 181, 225),
                         (name_x, 322 + credit_name.get_height() + 2),
                         (name_x + credit_name.get_width(), 322 + credit_name.get_height() + 2), 1)
        version_label = self.small.render("Version: 1.1.3", True, (255, 190, 112))
        self.screen.blit(version_label, (684, 358))
        # Small animated fighter silhouette on the right.
        jet_x = 900 + int(math.sin(t * 1.8) * 34)
        jet_y = 440 + int(math.sin(t * 2.7) * 8)
        pygame.draw.polygon(self.screen, (174, 202, 230), [(jet_x,jet_y-28),(jet_x-15,jet_y+18),(jet_x,jet_y+10),(jet_x+15,jet_y+18)])
        pygame.draw.polygon(self.screen, (75, 135, 190), [(jet_x-8,jet_y),(jet_x-65,jet_y+24),(jet_x-13,jet_y+20)])
        pygame.draw.polygon(self.screen, (75, 135, 190), [(jet_x+8,jet_y),(jet_x+65,jet_y+24),(jet_x+13,jet_y+20)])
        # Keep the intro's lower edge clear; credits are in the right-hand panel.
        bar = pygame.Rect(WIDTH // 2 - 190, HEIGHT - 62, 380, 9)
        pygame.draw.rect(self.screen, (18, 40, 67), bar)
        progress = min(1.0, t / self.intro_duration)
        pygame.draw.rect(self.screen, (48, 190, 235), (bar.x, bar.y, int(bar.width * progress), bar.height))
        pygame.draw.rect(self.screen, (70, 145, 190), bar, 1)
        if t >= self.intro_duration:
            self.intro_start_rect = pygame.Rect(WIDTH - 174, HEIGHT - 104, 144, 48)
            mx, my = self.to_logical_mouse_pos(pygame.mouse.get_pos())
            hover = self.intro_start_rect.collidepoint((mx, my))
            pygame.draw.rect(self.screen, (24, 105, 145) if hover else (12, 57, 91), self.intro_start_rect)
            pygame.draw.rect(self.screen, (89, 221, 255), self.intro_start_rect, 2)
            label = self.font.render("START  >", True, (240, 249, 255))
            self.screen.blit(label, label.get_rect(center=self.intro_start_rect.center))
        else:
            loading = self.small.render("INITIALIZING FLIGHT SYSTEMS...", True, (117, 184, 218))
            self.screen.blit(loading, loading.get_rect(center=(WIDTH // 2, HEIGHT - 34)))
        for y in range(0, HEIGHT, 5):
            pygame.draw.line(self.screen, (2, 7, 18), (0, y), (WIDTH, y), 1)

    def draw(self, dt):
        if self.state == "intro":
            self.draw_intro()
        else:
            self.background(dt)
            if self.state in ("playing", "pause", "gameover") and self.player:
                self.player_bullets.draw(self.screen)
                self.enemy_bullets.draw(self.screen)
                for enemy in self.enemies:
                    enemy.draw(self.screen)
                for boss in self.bosses:
                    boss.draw(self.screen)
                for pickup in self.pickups:
                    pickup.draw(self.screen)
                for explosion in self.explosions:
                    explosion.draw(self.screen)
                self.player.draw(self.screen)
                # HUD labels describe PLAYER assistance (which falls with difficulty).
                aim_labels = {
                    "EASY": ("MAX", "MAX"),
                    "MEDIUM": ("MED", "MED"),
                    "HARD": ("LOW", "LOW"),
                    "IRAN MODE": ("MIN", "MIN"),
                }
                aim_assist_label, auto_aim_label = aim_labels[self.mode]
                self.hud.draw(self.screen, self.score, self.high, self.player.lives, self.fuel,
                              self.level, self.state == "pause", self.mode,
                              aim_assist_label, auto_aim_label)
                if self.game_mode == "LEVEL":
                    stage_label = self.small.render(f"CAMPAIGN: {self.level_name()}  •  TARGETS {self.level_kills}/{self.level_quota}", True, GOLD)
                    self.screen.blit(stage_label, stage_label.get_rect(center=(WIDTH // 2, 105)))
                if self.bosses:
                    boss_label = self.font.render(f"BOSS: {self.bosses.sprites()[0].name}", True, (255, 115, 130))
                    self.screen.blit(boss_label, boss_label.get_rect(center=(WIDTH // 2, 126)))
                if self.message_timer > 0:
                    label = self.font.render(self.message, True, GOLD)
                    self.screen.blit(label, label.get_rect(center=(WIDTH // 2, 115)))

            if self.state == "menu":
                self.menu.last_rects = self.menu.draw(self.screen, ["ARCADE MODE", "LEVEL MODE (10 STAGES)", "SELECT DIFFICULTY", "INSTRUCTIONS", "SETTINGS", "EXIT"], "8-BIT AIR RAID  •  DEFEND THE ARCHIPELAGO")
                tagline = self.small.render(f"DIFFICULTY: {self.mode}     •     CHOOSE ARCADE OR 10-STAGE CAMPAIGN", True, GOLD)
                self.screen.blit(tagline, tagline.get_rect(center=(WIDTH // 2, 640)))
            elif self.state == "difficulty":
                options = ["EASY", "MEDIUM", "HARD", "IRAN MODE", "BACK"]
                self.menu.last_rects = self.menu.draw(self.screen, options, "CHOOSE YOUR SORTIE DIFFICULTY")
                descriptions = ["RELAXED FLIGHT", "CLASSIC ARCADE BALANCE", "FAST ENEMIES • FEWER SUPPLIES", "SCI-FI NIGHTMARE • ELITE WAVES"]
                chosen = max(0, min(3, self.menu.selected))
                color = (255, 115, 190) if chosen == 3 else (145, 185, 200)
                label = self.small.render(descriptions[chosen], True, color)
                self.screen.blit(label, label.get_rect(center=(WIDTH // 2, 625)))
            elif self.state == "instructions":
                self.menu.title(self.screen, "FLIGHT MANUAL")
                lines = ["MOVE  W A S D  /  ARROW KEYS", "FIRE  SPACE     PAUSE  ESC     FULLSCREEN  F11 / ALT+ENTER", "ARCADE: SURVIVE ENDLESSLY AND CHASE A HIGH SCORE.", "LEVEL MODE: CLEAR 10 STAGES AND DEFEAT EACH STAGE BOSS.", "SURVIVE FOR 5 SECONDS TO EARN A SURVIVAL SCORE BONUS.", "EASY HAS NO AIM ASSIST OR AUTO AIM; BOTH SCALE UP BY DIFFICULTY.", "Collect RED HEARTS for a life and GREEN FUEL CANS for fuel.", "Destroy fixed-wing aircraft, helicopters and warships."]
                for i, line in enumerate(lines):
                    label = self.font.render(line, True, WHITE)
                    self.screen.blit(label, label.get_rect(center=(WIDTH // 2, 285 + i * 42)))
                back_rect = self.menu.button(self.screen, "BACK", 610, True)
                self.menu.last_rects = [back_rect]
            elif self.state == "settings":
                self.menu.last_rects = self.menu.draw(self.screen, ["MUSIC: " + ("ON" if self.audio.music_enabled else "OFF"), "SOUND: " + ("ON" if self.audio.enabled else "OFF"), "BACK"], "AUDIO OPTIONS")
            elif self.state == "pause":
                self.overlay("PAUSED", ["FLIGHT SUSPENDED", "WASD / ARROWS MOVE  •  SPACE FIRE", "ESC RESUME  •  R RESTART  •  M MENU"])
                self.pause_rects = self.menu.draw(self.screen, ["RESUME", "RESTART", "MAIN MENU"], "PAUSE MENU", start_y=390)
            elif self.state == "gameover":
                self.overlay("MISSION OVER", [f"FINAL SCORE  {self.score:07d}", f"HIGH SCORE  {self.high:07d}", f"MODE: {self.mode}  •  STAGE {self.level}"])
                self.menu.last_rects = self.menu.draw(self.screen, ["PLAY AGAIN", "MAIN MENU", "EXIT"], "REGROUP AND RETURN TO THE SKIES", start_y=390)
            elif self.state == "levelcomplete":
                self.overlay("BOSS DEFEATED!", [f"STAGE {self.level:02d} COMPLETE", self.level_name(), "NEXT STAGE INCOMING..."])
            elif self.state == "victory":
                self.overlay("CAMPAIGN CLEARED!", ["ALL 10 STAGES COMPLETE", f"FINAL SCORE  {self.score:07d}", f"HIGH SCORE  {self.high:07d}"])
                self.menu.last_rects = self.menu.draw(self.screen, ["PLAY CAMPAIGN AGAIN", "MAIN MENU", "EXIT"], "YOU ARE THE ACE OF THE ARCHIPELAGO", start_y=390)

            self.retro_finish()
        # Fit the 16:9 arcade canvas inside the current window/display, preserving
        # aspect ratio and centering it rather than stretching the game art.
        display_w, display_h = self.display.get_size()
        scale = min(display_w / WIDTH, display_h / HEIGHT)
        scaled_size = (max(1, int(WIDTH * scale)), max(1, int(HEIGHT * scale)))
        if self.scaled_frame_size != scaled_size:
            self.scaled_frame = pygame.Surface(scaled_size).convert()
            self.scaled_frame_size = scaled_size
        pygame.transform.smoothscale(self.screen, scaled_size, self.scaled_frame)
        self.display.fill((0, 0, 0))
        self.display.blit(self.scaled_frame, ((display_w - scaled_size[0]) // 2,
                                              (display_h - scaled_size[1]) // 2))
        pygame.display.flip()

    def run(self):
        running = True
        while running:
            dt = min(self.clock.tick(60) / 1000, 0.04)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.VIDEORESIZE and not self.fullscreen:
                    self.display = pygame.display.set_mode(event.size, pygame.RESIZABLE)
                else:
                    self.handle(event)
            self.update(dt)
            self.draw(dt)
        self.save_high()
        pygame.quit()
