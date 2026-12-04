"""Ten original stage bosses for SKY ASSAULT's level campaign."""
import math
import pygame
from settings import WIDTH

BOSSES = [
    ("CORAL STRIKER", (224, 92, 83)),
    ("TIDAL FORTRESS", (93, 164, 196)),
    ("IRON KRAKEN", (155, 164, 177)),
    ("NIGHT HAWK", (137, 108, 190)),
    ("STORM CARRIER", (216, 170, 82)),
    ("PHANTOM WING", (100, 206, 184)),
    ("ABYSSAL DREADNOUGHT", (90, 125, 172)),
    ("SOLAR DESTROYER", (222, 117, 65)),
    ("VOID COMMANDER", (188, 87, 190)),
    ("OMEGA OVERLORD", (255, 75, 120)),
]


class StageBoss(pygame.sprite.Sprite):
    def __init__(self, level, difficulty="MEDIUM"):
        super().__init__()
        self.level = max(1, min(10, int(level)))
        self.name, self.color = BOSSES[self.level - 1]
        self.mode = difficulty
        self.pos = pygame.Vector2(WIDTH / 2, -95)
        self.target_y = 145
        self.age = 0.0
        self.direction = 1
        self.fire_timer = 1.1
        self.hit_flash = 0.0
        mode_scale = {"EASY": 0.78, "MEDIUM": 1.0, "HARD": 1.22, "IRAN MODE": 1.5}.get(difficulty, 1.0)
        self.max_hp = int((34 + level * 13) * mode_scale)
        self.hp = self.max_hp
        self.speed = (90 + level * 8) * mode_scale
        self.image = pygame.Surface((190, 112), pygame.SRCALPHA)
        self._draw_sprite()
        self.rect = self.image.get_rect(center=(int(self.pos.x), int(self.pos.y)))

    def _draw_sprite(self):
        c = self.color
        dark = tuple(max(0, v // 2) for v in c)
        # Broad retro boss craft with layered armour, cockpit and gun pods.
        pygame.draw.polygon(self.image, dark, [(95, 4), (132, 35), (185, 78), (145, 88), (118, 75), (95, 105), (72, 75), (45, 88), (5, 78), (58, 35)])
        pygame.draw.polygon(self.image, c, [(95, 12), (122, 42), (174, 73), (139, 77), (111, 63), (95, 91), (79, 63), (51, 77), (16, 73), (68, 42)])
        pygame.draw.polygon(self.image, (232, 238, 241), [(95, 18), (108, 49), (95, 61), (82, 49)])
        pygame.draw.ellipse(self.image, (28, 38, 63), (83, 34, 24, 24))
        pygame.draw.line(self.image, (255, 220, 125), (95, 7), (95, 22), 3)
        for x in (24, 155):
            pygame.draw.rect(self.image, (42, 48, 65), (x, 65, 15, 21), border_radius=3)
            pygame.draw.circle(self.image, (255, 95, 85), (x + 7, 84), 5)

    def update(self, dt, player=None):
        self.age += dt
        self.fire_timer -= dt
        self.hit_flash = max(0.0, self.hit_flash - dt)
        if self.pos.y < self.target_y:
            self.pos.y = min(self.target_y, self.pos.y + 150 * dt)
        else:
            if self.mode == "EASY":
                self.pos.x += self.direction * self.speed * 0.65 * dt
            elif self.mode == "MEDIUM":
                self.pos.x += self.direction * self.speed * dt
                self.pos.y = self.target_y + math.sin(self.age * 1.15) * 9
            elif self.mode == "HARD":
                self.pos.x += (self.direction * self.speed + math.sin(self.age * 2.4) * 100) * dt
                self.pos.y = self.target_y + math.sin(self.age * 2.2) * 28
            else:
                self.pos.x += (self.direction * self.speed + math.sin(self.age * 4.1) * 190) * dt
                self.pos.y = self.target_y + math.sin(self.age * 3.4) * 42 + math.sin(self.age * 6.2) * 12
            if self.pos.x < 115:
                self.pos.x, self.direction = 115, 1
            elif self.pos.x > WIDTH - 115:
                self.pos.x, self.direction = WIDTH - 115, -1
        self.rect.center = (round(self.pos.x), round(self.pos.y))

    def take_damage(self, amount=1):
        self.hp = max(0, self.hp - max(0.1, float(amount)))
        self.hit_flash = 0.1
        return self.hp <= 0

    def draw(self, surface):
        if self.hit_flash:
            img = self.image.copy()
            img.fill((100, 100, 100, 0), special_flags=pygame.BLEND_RGB_ADD)
            surface.blit(img, self.rect)
        else:
            surface.blit(self.image, self.rect)
        w = 250
        x = (surface.get_width() - w) // 2
        y = 94
        pygame.draw.rect(surface, (28, 20, 32), (x, y, w, 10))
        color = (255, 75, 85) if self.hp / self.max_hp < 0.3 else (255, 180, 75)
        pygame.draw.rect(surface, color, (x, y, int(w * self.hp / self.max_hp), 10))
        pygame.draw.rect(surface, (240, 240, 245), (x, y, w, 10), 1)
