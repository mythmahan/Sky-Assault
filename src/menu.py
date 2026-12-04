import pygame
import webbrowser
from settings import WIDTH,HEIGHT,CYAN,WHITE,GOLD

class Menu:
    def __init__(self,font,big,small): self.font=font; self.big=big; self.small=small; self.selected=0; self.last_rects=[]; self.dev_rect=pygame.Rect(0,0,0,0)
    def button(self,surface,text,y,selected=False):
        rect=pygame.Rect(WIDTH//2-155,y,310,48); color=(15,62,82) if selected else (13,34,54)
        pygame.draw.rect(surface,color,rect,border_radius=8); pygame.draw.rect(surface,CYAN if selected else (50,100,120),rect,2,border_radius=8)
        label=self.font.render(text,True,GOLD if selected else WHITE); surface.blit(label,label.get_rect(center=rect.center)); return rect
    def title(self,surface,subtitle):
        title=self.big.render('SKY ASSAULT',True,CYAN); surface.blit(title,title.get_rect(center=(WIDTH//2,160)))
        pygame.draw.line(surface,(38,120,145),(WIDTH//2-180,195),(WIDTH//2+180,195),2)
        sub=self.small.render(subtitle,True,(150,190,205)); surface.blit(sub,sub.get_rect(center=(WIDTH//2,218)))
    def draw(self,surface,items,subtitle,start_y=275):
        self.title(surface,subtitle); rects=[]
        for i,item in enumerate(items): rects.append(self.button(surface,item,start_y+i*65,i==self.selected))
        hint=self.small.render('W / S or ↑ / ↓   •   ENTER to select   •   ESC to go back',True,(110,150,170)); surface.blit(hint,hint.get_rect(center=(WIDTH//2,HEIGHT-35)))
        # Compact developer credit in the lower-right corner of the main menu.
        if subtitle.startswith("8-BIT AIR RAID"):
            version = self.small.render("Version: 1.1.3", True, (255, 190, 92))
            prefix = self.small.render("Developed by : ", True, (175, 205, 220))
            name = self.small.render("MythMahan", True, (115, 211, 255))
            version_rect = version.get_rect(bottomright=(WIDTH - 24, HEIGHT - 48))
            surface.blit(version, version_rect)
            name_rect = name.get_rect(bottomright=(WIDTH - 24, HEIGHT - 25))
            prefix_rect = prefix.get_rect(midright=(name_rect.left, name_rect.centery))
            surface.blit(prefix, prefix_rect)
            surface.blit(name, name_rect)
            self.dev_rect = name_rect.inflate(8, 8)
            pygame.draw.line(surface, (48, 150, 195), name_rect.bottomleft, name_rect.bottomright, 1)
        return rects
    def input(self,event,items):
        if event.type==pygame.KEYDOWN:
            if event.key in (pygame.K_DOWN,pygame.K_s): self.selected=(self.selected+1)%len(items)
            if event.key in (pygame.K_UP,pygame.K_w): self.selected=(self.selected-1)%len(items)
            if event.key in (pygame.K_RETURN,pygame.K_SPACE): return self.selected
        if event.type==pygame.MOUSEBUTTONDOWN and event.button==1:
            for i,r in enumerate(self.last_rects):
                if r.collidepoint(event.pos): self.selected=i; return i
        return None
