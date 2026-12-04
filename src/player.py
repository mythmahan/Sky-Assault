import pygame
from settings import WIDTH, HEIGHT, CYAN, WHITE, GOLD


class Player(pygame.sprite.Sprite):
    def __init__(self):
        super().__init__()
        self.is_player_target = True
        self.pos = pygame.Vector2(WIDTH / 2, HEIGHT - 115)
        self.vel = pygame.Vector2()
        self.speed = 390
        self.lives = 3
        self.invulnerable = 0
        self.weapon = 1
        self.weapon_timer = 0
        # Chunky, original 8-bit inspired fighter sprite.
        self.image = pygame.Surface((48, 56), pygame.SRCALPHA)
        pygame.draw.rect(self.image, (205, 220, 225), (19, 7, 10, 39))
        pygame.draw.rect(self.image, (30, 150, 190), (21, 3, 6, 40))
        pygame.draw.rect(self.image, CYAN, (22, 7, 4, 25))
        pygame.draw.rect(self.image, (190, 205, 210), (2, 29, 44, 9))
        pygame.draw.rect(self.image, (75, 115, 135), (7, 25, 34, 8))
        pygame.draw.rect(self.image, (235, 240, 220), (17, 39, 14, 7))
        pygame.draw.rect(self.image, GOLD, (21, 47, 6, 8))
        pygame.draw.rect(self.image, (255, 130, 65), (22, 51, 4, 5))
        self.rect = self.image.get_rect(center=self.pos)

    def update(self, dt, keys):
        direction = pygame.Vector2(
            int(keys[pygame.K_d] or keys[pygame.K_RIGHT]) - int(keys[pygame.K_a] or keys[pygame.K_LEFT]),
            int(keys[pygame.K_s] or keys[pygame.K_DOWN]) - int(keys[pygame.K_w] or keys[pygame.K_UP]),
        )
        if direction.length_squared():
            direction = direction.normalize()
        self.vel += (direction * self.speed - self.vel) * min(1, dt * 10)
        self.pos += self.vel * dt
        self.pos.x = max(27, min(WIDTH - 27, self.pos.x))
        self.pos.y = max(105, min(HEIGHT - 32, self.pos.y))
        self.rect.center = (round(self.pos.x), round(self.pos.y))
        self.invulnerable = max(0, self.invulnerable - dt)
        self.weapon_timer = max(0, self.weapon_timer - dt)
        if self.weapon_timer == 0:
            self.weapon = 1

    def hit(self):
        if self.invulnerable > 0:
            return False
        self.lives -= 1
        self.invulnerable = 1.6
        return True

    def draw(self, surface):
        if self.invulnerable and int(self.invulnerable * 12) % 2:
            return
        surface.blit(self.image, self.rect)
