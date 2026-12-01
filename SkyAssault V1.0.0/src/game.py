import json
import math
import os
import random
import pygame

from settings import WIDTH, HEIGHT, BG, CYAN, WHITE, GOLD, RED, get_save_file_path
from .player import Player
from .bullets import Bullet
from .enemies import make_enemy
from .explosions import Explosion
from .collision import bullet_hits
from .pickups import Pickup
from .hud import HUD
from .menu import Menu
from .audio import Audio
from .bosses import StageBoss

# These are arcade difficulty presets, not separate campaign stages.
MODES = {
    # EASY deliberately has no aiming correction and no homing projectiles.
    # Higher difficulty grants progressively stronger assistance to offset
    # faster, less predictable enemies.
    "EASY":       {"spawn": 1.55, "speed": 0.78, "fire": 1.45, "fuel": 0.48, "drop": 1.45,
                   "aim_cone": 0.0, "aim_assist": 0.0, "auto_aim": 0.0, "survival": 1.0},
    "MEDIUM":     {"spawn": 1.20, "speed": 1.00, "fire": 1.00, "fuel": 0.65, "drop": 1.00,
                   "aim_cone": 14.0, "aim_assist": 0.22, "auto_aim": 0.55, "survival": 1.25},
    "HARD":       {"spawn": 0.82, "speed": 1.28, "fire": 0.76, "fuel": 0.82, "drop": 0.82,
                   "aim_cone": 29.0, "aim_assist": 0.55, "auto_aim": 1.55, "survival": 1.75},
    "IRAN MODE":  {"spawn": 0.48, "speed": 1.72, "fire": 0.48, "fuel": 1.00, "drop": 0.72,
                   "aim_cone": 52.0, "aim_assist": 0.86, "auto_aim": 3.25, "survival": 2.5},
}


class SkyAssault:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("SKY ASSAULT | 8-BIT AIR RAID")
        self.fullscreen = False
        self.display = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)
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
        self.state = "menu"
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
        self.explosions = pygame.sprite.Group()
        self.pickups = pygame.sprite.Group()
        self.stars = [(random.randrange(WIDTH), random.randrange(HEIGHT), random.choice((1, 1, 2))) for _ in range(115)]
        self.wave_offset = 0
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
        return 1.0 + (self.level - 1) * 0.075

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
        self.wave_offset = (self.wave_offset + 95 * dt) % 80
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
        # Classic scrolling sea lanes and blocky islands; each campaign stage
        # receives a distinct environmental palette.
        for y in range(95, HEIGHT, 80):
            yy = int((y + self.wave_offset) % HEIGHT)
            pygame.draw.line(self.screen, palette[1], (0, yy), (WIDTH, yy), 1)
        for x, y, radius in self.stars:
            yy = (y + self.wave_offset * (0.25 + radius * 0.3)) % HEIGHT
            pygame.draw.rect(self.screen, (45, 105, 125), (x, int(yy), radius + 1, radius + 1))
        for k in range(3):
            iy = int((k * 310 + self.wave_offset * 0.8 + 180) % (HEIGHT + 170)) - 80
            ix = 120 + (k * 277) % 700
            pygame.draw.rect(self.screen, tuple(max(0, c - 12) for c in palette[2]), (ix - 48, iy - 15, 96, 34))
            pygame.draw.rect(self.screen, palette[2], (ix - 31, iy - 11, 63, 25))
            highlight = tuple(min(255, c + 35) for c in palette[2])
            pygame.draw.rect(self.screen, highlight, (ix + 3, iy - 5, 12, 10))
        # Mode-specific retro tint for the sci-fi challenge.
        if self.mode == "IRAN MODE":
            pygame.draw.line(self.screen, (76, 24, 93), (0, 100), (WIDTH, 100), 2)

    def find_aim_target(self, profile):
        """Return the nearest enemy inside the difficulty's forward aim cone."""
        cone = profile["aim_cone"]
        if cone <= 0.0:  # Explicitly guarantee zero aim assistance in EASY.
            return None

        candidates = list(self.enemies) + list(self.bosses)
        best_target = None
        best_distance = float("inf")
        for target in candidates:
            if not target.alive():
                continue
            dx = target.pos.x - self.player.pos.x
            dy = target.pos.y - self.player.pos.y
            if dy >= -1:
                continue  # Do not lock onto targets behind or beside the plane.
            angle = abs(math.degrees(math.atan2(dx, -dy)))
            if angle <= cone:
                distance_sq = dx * dx + dy * dy
                if distance_sq < best_distance:
                    best_distance = distance_sq
                    best_target = target
        return best_target

    def fire_player(self):
        if self.shot_timer > 0:
            return
        x, y = self.player.pos
        offsets = [0] if self.player.weapon == 1 else [-13, 13] if self.player.weapon == 2 else [-20, 0, 20]
        # Triple-shot is also a stronger weapon tier, so later-stage armour
        # remains beatable without making the basic cannon overpowered.
        shot_damage = 2 if self.player.weapon >= 3 else 1
        profile = MODES[self.mode]
        target = self.find_aim_target(profile)
        base_direction = pygame.Vector2(0, -1)
        if target is not None and profile["aim_assist"] > 0:
            desired = target.pos - self.player.pos
            if desired.length_squared() > 0:
                correction = base_direction.angle_to(desired)
                base_direction = base_direction.rotate(correction * profile["aim_assist"])

        for dx in offsets:
            # Aim assist adjusts the launch direction; auto-aim then provides
            # continuous, difficulty-scaled homing while the target survives.
            direction = base_direction
            self.player_bullets.add(Bullet(
                x + dx, y - 28,
                direction.x * 690, direction.y * 690,
                True, shot_damage,
                target=target,
                homing_turn=profile["auto_aim"] if target is not None else 0.0,
            ))
        self.shot_timer = 0.19 if self.player.weapon == 1 else 0.13
        self.audio.play("shoot")

    def enemy_fire(self, enemy):
        direction = pygame.Vector2(self.player.pos.x - enemy.pos.x, self.player.pos.y - enemy.pos.y)
        if direction.length_squared():
            direction = direction.normalize()
        speed = 220 * MODES[self.mode]["speed"]
        self.enemy_bullets.add(Bullet(enemy.pos.x, enemy.pos.y + 15, direction.x * speed, direction.y * speed + 100, False))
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
                self.enemies.add(make_enemy(self.level, speed_scale=cfg["speed"], mode=self.mode))
                interval = max(0.24, cfg["spawn"] - self.level * 0.055)
                self.spawn_timer = interval * random.uniform(0.78, 1.18)
        else:
            # Ten handcrafted campaign stages. Each stage has a kill objective
            # followed by its own named boss encounter.
            if self.level_kills < self.level_quota and not self.bosses:
                self.spawn_timer -= dt
                if self.spawn_timer <= 0:
                    stage_speed = cfg["speed"] * level_scale
                    self.enemies.add(make_enemy(self.level, speed_scale=stage_speed, mode=self.mode))
                    interval = max(0.34, (cfg["spawn"] - self.level * 0.045) / min(1.7, level_scale))
                    self.spawn_timer = interval * random.uniform(0.82, 1.16)
            elif self.level_kills >= self.level_quota and not self.enemies and not self.bosses:
                self.begin_boss()

        # Survival scoring rewards staying alive and evading the enemy waves,
        # even when the player chooses not to destroy every enemy.
        self.survival_timer += dt
        while self.survival_timer >= 5.0:
            self.survival_timer -= 5.0
            points = int(round(50 * cfg["survival"] * level_scale))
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
            if bullet.rect.colliderect(self.player.rect):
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
        """Convert display coordinates to the fixed 960x720 game canvas."""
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
        # Menu hitboxes are defined in logical 960x720 coordinates.
        if event.type == pygame.MOUSEBUTTONDOWN:
            event = pygame.event.Event(event.type, {**event.dict, "pos": self.to_logical_mouse_pos(event.pos)})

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

    def draw(self, dt):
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
            aim_labels = {
                "EASY": ("OFF", "OFF"),
                "MEDIUM": ("LIGHT", "LIGHT"),
                "HARD": ("STRONG", "STRONG"),
                "IRAN MODE": ("MAX", "MAX"),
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
        # Fit the 4:3 arcade canvas inside the current window/display, preserving
        # aspect ratio and centering it rather than stretching the game art.
        display_w, display_h = self.display.get_size()
        scale = min(display_w / WIDTH, display_h / HEIGHT)
        scaled_size = (max(1, int(WIDTH * scale)), max(1, int(HEIGHT * scale)))
        if self.scaled_frame_size != scaled_size:
            self.scaled_frame = pygame.Surface(scaled_size).convert()
            self.scaled_frame_size = scaled_size
        pygame.transform.scale(self.screen, scaled_size, self.scaled_frame)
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
