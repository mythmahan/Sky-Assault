"""Collectible arcade power-ups: extra life hearts and fuel canisters."""
import math
import pygame
from settings import WIDTH, HEIGHT, GOLD, GREEN, RED, WHITE


class Pickup(pygame.sprite.Sprite):
    def __init__(self, x, y, kind):
        super().__init__()
        self.kind = kind
        self.pos = pygame.Vector2(x, y)
        self.age = 0.0
        self.image = pygame.Surface((34, 34), pygame.SRCALPHA)
        if kind == "heart":
            # Original pixel-art heart, deliberately drawn from simple shapes.
            pygame.draw.rect(self.image, (255, 70, 105), (7, 8, 8, 8))
            pygame.draw.rect(self.image, (255, 70, 105), (19, 8, 8, 8))
            pygame.draw.rect(self.image, (255, 70, 105), (5, 13, 24, 8))
            pygame.draw.rect(self.image, (255, 70, 105), (9, 21, 16, 5))
            pygame.draw.rect(self.image, (255, 70, 105), (13, 26, 8, 4))
            pygame.draw.rect(self.image, (255, 190, 205), (9, 10, 4, 4))
        else:
            pygame.draw.rect(self.image, (30, 95, 55), (8, 7, 18, 23))
            pygame.draw.rect(self.image, GREEN, (10, 9, 14, 19))
            pygame.draw.rect(self.image, WHITE, (13, 12, 8, 4))
            pygame.draw.rect(self.image, (30, 95, 55), (13, 4, 8, 5))
            pygame.draw.rect(self.image, GOLD, (14, 19, 6, 6))
        pygame.draw.rect(self.image, GOLD, (1, 1, 32, 32), 1)
        self.rect = self.image.get_rect(center=(x, y))

    def update(self, dt):
        self.age += dt
        self.pos.y += 105 * dt
        self.pos.x += math.sin(self.age * 3.2) * 18 * dt
        self.rect.center = (round(self.pos.x), round(self.pos.y))
        if self.rect.top > HEIGHT + 20:
            self.kill()

    def draw(self, surface):
        # A small blink makes collectibles stand out against the scrolling sea.
        if int(self.age * 8) % 2 == 0:
            surface.blit(self.image, self.rect)
