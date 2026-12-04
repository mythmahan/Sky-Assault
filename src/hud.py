import pygame
from settings import WHITE, CYAN, GOLD, GREEN, RED


class HUD:
    def __init__(self, font, small):
        self.font, self.small = font, small

    @staticmethod
    def heart(surface, x, y, color):
        pygame.draw.rect(surface, color, (x + 2, y, 5, 5))
        pygame.draw.rect(surface, color, (x + 9, y, 5, 5))
        pygame.draw.rect(surface, color, (x, y + 4, 16, 5))
        pygame.draw.rect(surface, color, (x + 3, y + 9, 10, 4))
        pygame.draw.rect(surface, color, (x + 6, y + 13, 4, 3))

    def draw(self, surface, score, high, lives, fuel, level, paused=False, mode="MEDIUM", aim_assist="OFF", auto_aim="OFF"):
        w = surface.get_width()
        pygame.draw.rect(surface, (3, 12, 25), (0, 0, w, 86))
        pygame.draw.line(surface, (42, 180, 190), (0, 85), (w, 85), 2)
        labels = [
            (16, f"SCORE {score:07d}", CYAN),
            (220, f"HI {high:07d}", GOLD),
            (390, f"STAGE {level:02d}", WHITE),
            (535, mode.upper(), (255, 115, 190) if mode == "IRAN MODE" else WHITE),
        ]
        for x, label, color in labels:
            surface.blit(self.font.render(label, True, color), (x, 12))

        surface.blit(self.small.render("LIVES", True, WHITE), (16, 49))
        surface.blit(self.small.render(f"ASSIST: {aim_assist}", True, (135, 215, 235)), (390, 49))
        surface.blit(self.small.render(f"AUTO: {auto_aim}", True, (255, 175, 115)), (535, 49))
        for i in range(min(lives, 5)):
            self.heart(surface, 78 + i * 23, 47, (255, 75, 105))
        if lives > 5:
            surface.blit(self.small.render(f"+{lives - 5}", True, WHITE), (197, 48))

        # Fuel is intentionally large, labelled and numeric so it cannot be missed.
        surface.blit(self.font.render("FUEL", True, GOLD), (650, 43))
        pct = max(0, min(100, int(fuel)))
        bar = pygame.Rect(720, 47, 190, 17)
        pygame.draw.rect(surface, (30, 43, 58), bar)
        fill_color = GREEN if pct > 35 else GOLD if pct > 15 else RED
        if pct:
            pygame.draw.rect(surface, fill_color, (bar.x, bar.y, int(bar.width * pct / 100), bar.height))
        pygame.draw.rect(surface, WHITE, bar, 2)
        surface.blit(self.small.render(f"{pct:3d}%", True, WHITE), (918, 47))
        if paused:
            surface.blit(self.font.render("PAUSED", True, GOLD), (w // 2 - 42, 91))
