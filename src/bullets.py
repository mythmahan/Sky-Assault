import math
import pygame
from settings import CYAN, RED, WIDTH, HEIGHT
from .targeting import target_is_active

class Bullet(pygame.sprite.Sprite):
    def __init__(self, x, y, vx=0, vy=-600, friendly=True, damage=1,
                 target=None, homing_turn=0.0):
        super().__init__()
        self.friendly, self.damage = friendly, damage
        self.pos = pygame.Vector2(x, y)
        self.previous_pos = self.pos.copy()
        self.vel = pygame.Vector2(vx, vy)
        self.target = target
        # Radians per second. Zero means a perfectly straight projectile.
        self.homing_turn = max(0.0, float(homing_turn))
        self.image = pygame.Surface((6, 18), pygame.SRCALPHA)
        color = CYAN if friendly else RED
        pygame.draw.rect(self.image, color, (1, 1, 4, 15), border_radius=2)
        pygame.draw.rect(self.image, (255, 255, 255), (2, 1, 2, 6), border_radius=1)
        self.rect = self.image.get_rect(center=(round(x), round(y)))

    def update(self, dt):
        # Auto-aim works for either side: player projectiles track enemies,
        # while enemy projectiles track the player at higher difficulties.
        target_alive = target_is_active(self.target)
        if (target_alive and self.homing_turn > 0 and self.vel.length_squared() > 0):
            desired = self.target.pos - self.pos
            if desired.length_squared() > 0:
                delta = math.radians(self.vel.angle_to(desired))
                max_turn = self.homing_turn * dt
                delta = max(-max_turn, min(max_turn, delta))
                speed = self.vel.length()
                self.vel = self.vel.rotate_rad(delta).normalize() * speed

        self.previous_pos = self.pos.copy()
        self.pos += self.vel * dt
        self.rect.center = (round(self.pos.x), round(self.pos.y))
        if (self.rect.bottom < -30 or self.rect.top > HEIGHT + 30
                or self.rect.right < -30 or self.rect.left > WIDTH + 30):
            self.kill()
