"""Procedural arcade audio; silently degrades when an audio device is unavailable."""
import math, struct, pygame

class Audio:
    def __init__(self):
        self.enabled=True; self.music_enabled=True; self.sounds={}; self.music=None
        try:
            if not pygame.mixer.get_init(): pygame.mixer.init(frequency=22050,size=-16,channels=1,buffer=512)
            self.sounds={'shoot':self.tone(760,.055,.12),'enemy':self.tone(260,.12,.16),'boom':self.tone(95,.22,.22),'hit':self.tone(145,.18,.2),'menu':self.tone(520,.07,.1),'power':self.tone(950,.16,.15)}
            self.music=self.tone(110,1.2,.025); self.music.play(-1)
        except pygame.error: self.enabled=False
    def tone(self,freq,duration,volume):
        rate=22050; n=int(rate*duration); data=bytearray()
        for i in range(n):
            t=i/rate; envelope=min(1,i/(rate*.01))*max(0,1-i/n)
            sample=int(32767*volume*envelope*math.sin(2*math.pi*freq*t*(1-.35*t)))
            data.extend(struct.pack('<h',sample))
        return pygame.mixer.Sound(buffer=bytes(data))
    def play(self,name):
        if self.enabled and name in self.sounds:
            try: self.sounds[name].play()
            except pygame.error: pass
    def toggle_music(self):
        self.music_enabled=not self.music_enabled
        if self.music:
            if self.music_enabled: self.music.play(-1)
            else: self.music.stop()
    def toggle_sound(self): self.enabled=not self.enabled
