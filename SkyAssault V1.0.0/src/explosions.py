import math, random, pygame

class Explosion(pygame.sprite.Sprite):
    def __init__(self, pos, scale=1):
        super().__init__(); self.pos = pygame.Vector2(pos); self.age = 0; self.life = .48 + .12*scale
        self.parts = [(random.uniform(-1,1), random.uniform(-1,1), random.uniform(35,130)*scale, random.uniform(2,5)*scale) for _ in range(13)]
        self.image = pygame.Surface((100,100), pygame.SRCALPHA); self.rect = self.image.get_rect(center=pos)
    def update(self, dt):
        self.age += dt
        if self.age >= self.life: self.kill()
    def draw(self, surface):
        t = self.age / self.life; center = self.pos
        radius = (8 + 34*t)
        pygame.draw.circle(surface, (255,180,65, max(0, int(180*(1-t)))), center, int(radius), 2)
        for dx,dy,speed,size in self.parts:
            x,y = center.x+dx*speed*self.age, center.y+dy*speed*self.age
            col = (255, int(210*(1-t)), 65) if t < .55 else (255, int(110*(1-t)), 45)
            pygame.draw.circle(surface, col, (int(x),int(y)), max(1,int(size*(1-t))))
