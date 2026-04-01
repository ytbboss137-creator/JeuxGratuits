import sys, os, math, random, array

# ─── PYGAME IMPORT ─────────────────────────────────────────────────────────────
try:
    import pygame
except ImportError:
    print("Installe pygame : pip install pygame")
    sys.exit(1)

pygame.init()

# ─── AUDIO : init robuste ──────────────────────────────────────────────────────
_AUDIO = False
for _freq in [44100, 22050]:
    try:
        pygame.mixer.pre_init(_freq, -16, 1, 512)
        pygame.mixer.init()
        _AUDIO = True
        break
    except Exception:
        pass

SR = 44100

def _make_sound(samples, vol=0.5):
    if not _AUDIO:
        return None
    try:
        data = array.array('h')
        for s in samples:
            v = int(max(-1.0, min(1.0, s)) * vol * 32767)
            data.append(v); data.append(v)
        return pygame.sndarray.make_sound(data)
    except Exception:
        return None

def _sine(freq, dur, vol=0.5, decay=True):
    n = int(SR * dur)
    return _make_sound([math.sin(2*math.pi*freq*i/SR)*(1-i/n if decay else 1) for i in range(n)], vol)

def _square(freq, dur, vol=0.4, decay=True):
    n = int(SR * dur)
    return _make_sound([(1.0 if math.sin(2*math.pi*freq*i/SR)>0 else -1.0)*(1-i/n if decay else 1) for i in range(n)], vol)

def _noise(dur, vol=0.5, decay=True):
    n = int(SR * dur)
    return _make_sound([random.uniform(-1,1)*(1-i/n if decay else 1) for i in range(n)], vol)

def _sweep(f0, f1, dur, vol=0.5):
    n = int(SR * dur); phase = 0.0; out = []
    for i in range(n):
        phase += 2*math.pi*(f0+(f1-f0)*i/n)/SR
        out.append(math.sin(phase)*(1-i/n))
    return _make_sound(out, vol)

def _chord(freqs, dur, vol=0.4):
    n = int(SR * dur)
    return _make_sound([sum(math.sin(2*math.pi*f*i/SR) for f in freqs)/len(freqs)*(1-i/n) for i in range(n)], vol)

SND = {
    "shoot"   : _square(880,  0.07, 0.35),
    "hit"     : _sine(330,    0.12, 0.40),
    "explode" : _noise(0.35,  0.55),
    "select"  : _sine(1320,   0.06, 0.30),
    "powerup" : _sweep(600,   1800, 0.30, 0.45),
    "levelup" : _chord([523,659,784], 0.6, 0.45),
    "gameover": _sweep(400,   80,   0.70, 0.50),
    "shield"  : _sweep(200,   800,  0.20, 0.40),
    "boss"    : _chord([110,138,165], 0.8, 0.50),
}

_master_vol = 0.7

def play(name):
    snd = SND.get(name)
    if snd:
        try:
            snd.set_volume(_master_vol)
            snd.play()
        except Exception:
            pass

def set_master_volume(v):
    global _master_vol
    _master_vol = max(0.0, min(1.0, v))

# ─── CONSTANTES ────────────────────────────────────────────────────────────────
W, H   = 1280, 720
FPS    = 60
TITLE  = "SPACE DEFENDER"
CR     = "c MLN 2026  --  All Rights Reserved"

BG     = (4,4,24)
WHITE  = (255,255,255)
GREY   = (100,100,130)
CYAN   = (0,255,255)
BLUE   = (30,144,255)
PINK   = (255,0,128)
GREEN  = (57,255,20)
YELLOW = (255,220,0)
ORANGE = (255,110,0)
RED    = (255,50,50)
PURPLE = (160,32,240)
DKBLUE = (10,10,50)
BLACK  = (0,0,0)

screen = pygame.display.set_mode((W,H), pygame.RESIZABLE)
pygame.display.set_caption(TITLE)
clock  = pygame.time.Clock()

fXL = pygame.font.SysFont("consolas", 88, bold=True)
fLG = pygame.font.SysFont("consolas", 52, bold=True)
fMD = pygame.font.SysFont("consolas", 30, bold=True)
fSM = pygame.font.SysFont("consolas", 22)
fXS = pygame.font.SysFont("consolas", 15)

# ─── ETOILES ───────────────────────────────────────────────────────────────────
class Star:
    def __init__(self, y=None):
        self.x = random.randint(0,W)
        self.y = random.randint(0,H) if y is None else float(y)
        self.sp= random.uniform(0.4,3.0)
        self.r = random.uniform(0.5,2.2)
        self.b = random.randint(120,255)
    def update(self, sm=1.0):
        self.y += self.sp*sm
        if self.y > H: self.x=random.randint(0,W); self.y=0.0
    def draw(self, surf):
        c=self.b
        pygame.draw.circle(surf,(c,c,c),(int(self.x),int(self.y)),int(self.r))

STARS = [Star() for _ in range(250)]

# ─── PARTICULES ────────────────────────────────────────────────────────────────
PARTS = []

def spawn_particles(x, y, color, count=18, speed=5):
    for _ in range(count):
        a = random.uniform(0, 6.283)
        sp= random.uniform(1, speed)
        PARTS.append({"x":float(x),"y":float(y),"vx":math.cos(a)*sp,"vy":math.sin(a)*sp,
                       "life":random.randint(22,55),"ml":55,"color":color,"size":random.uniform(2,6)})

def update_draw_particles(surf):
    for p in PARTS[:]:
        p["x"]+=p["vx"]; p["y"]+=p["vy"]; p["vy"]+=0.06; p["life"]-=1
        if p["life"]<=0: PARTS.remove(p); continue
        a=p["life"]/p["ml"]; r,g,b=p["color"]
        pygame.draw.circle(surf,(int(r*a),int(g*a),int(b*a)),(int(p["x"]),int(p["y"])),max(1,int(p["size"]*a)))

# ─── DESSIN ────────────────────────────────────────────────────────────────────
def draw_player_ship(surf, x, y, w, h, color=CYAN):
    cx=x+w//2
    pts=[(cx,y),(x+w,y+h*0.65),(x+w*0.75,y+h*0.55),(cx,y+h),(x+w*0.25,y+h*0.55),(x,y+h*0.65)]
    pygame.draw.polygon(surf,color,pts)
    pygame.draw.polygon(surf,WHITE,pts,1)
    pygame.draw.ellipse(surf,YELLOW,(x+w*0.35,y+h*0.12,w*0.30,h*0.22))
    for rx in [x+w*0.18, x+w*0.68]:
        pygame.draw.rect(surf,ORANGE,(rx,y+h*0.72,w*0.14,h*0.16))
        fh=random.randint(6,18)
        pygame.draw.polygon(surf,YELLOW,[(rx,y+h*0.88),(rx+w*0.07,y+h*0.88+fh),(rx+w*0.14,y+h*0.88)])

def draw_ufo(surf, x, y, w, h, color):
    pygame.draw.ellipse(surf,color,(x,y+h*0.3,w,h*0.48))
    pygame.draw.ellipse(surf,color,(x+w*0.18,y,w*0.64,h*0.52))
    pygame.draw.ellipse(surf,WHITE,(x+w*0.24,y+h*0.06,w*0.52,h*0.32),1)
    for i,lx in enumerate([x+w*0.18,x+w//2,x+w*0.82]):
        bc=YELLOW if (pygame.time.get_ticks()//280+i)%2==0 else ORANGE
        pygame.draw.circle(surf,bc,(int(lx),int(y+h*0.64)),4)

def draw_boss(surf, x, y, w, h, color, t):
    pts=[(x+w//2,y+h),(x+w,y+h*0.28),(x+w*0.82,y),(x+w*0.18,y),(x,y+h*0.28)]
    pygame.draw.polygon(surf,color,pts)
    pygame.draw.polygon(surf,WHITE,pts,2)
    er=16+int(math.sin(t*0.05)*4)
    pygame.draw.circle(surf,RED,(x+w//2,int(y+h*0.38)),er)
    pygame.draw.circle(surf,WHITE,(x+w//2,int(y+h*0.38)),er-6)
    pygame.draw.circle(surf,BLACK,(x+w//2,int(y+h*0.38)),er-11)
    for cx2 in [x+int(w*0.12),x+int(w*0.82)]:
        pygame.draw.rect(surf,ORANGE,(cx2-6,int(y+h*0.65),12,26))
        if (pygame.time.get_ticks()//120)%2==0:
            pygame.draw.circle(surf,YELLOW,(cx2,int(y+h*0.65)),7)
    aura=pygame.Surface((w+40,h+40),pygame.SRCALPHA)
    aa=int(40+20*math.sin(t*0.07))
    pygame.draw.ellipse(aura,(*color,aa),(0,0,w+40,h+40))
    surf.blit(aura,(x-20,y-20))

# ─── LEVEL DATA ────────────────────────────────────────────────────────────────
LDATA = {
    1:  {"bg":(4,4,24),   "ss":1.0, "label":"SECTEUR ALPHA",   "w":[1.0,0.0,0.0,0.0]},
    2:  {"bg":(4,8,24),   "ss":1.1, "label":"CEINTURE BETA",   "w":[0.7,0.2,0.1,0.0]},
    3:  {"bg":(8,4,28),   "ss":1.2, "label":"ZONE GAMMA",      "w":[0.6,0.2,0.2,0.0]},
    4:  {"bg":(10,4,30),  "ss":1.3, "label":"FRONT DELTA",     "w":[0.5,0.25,0.25,0.0]},
    5:  {"bg":(14,4,28),  "ss":1.5, "label":"BOSS EN FURIE!",  "w":[0.4,0.2,0.2,0.2]},
    6:  {"bg":(20,4,26),  "ss":1.6, "label":"NEBULEUSE ROUGE", "w":[0.35,0.25,0.25,0.15]},
    7:  {"bg":(24,6,24),  "ss":1.8, "label":"CHAOS TOTAL",     "w":[0.3,0.25,0.3,0.15]},
    8:  {"bg":(26,10,20), "ss":2.0, "label":"ENFER SPATIAL",   "w":[0.25,0.3,0.3,0.15]},
    9:  {"bg":(28,14,14), "ss":2.2, "label":"ZONE INTERDITE",  "w":[0.2,0.3,0.3,0.2]},
    10: {"bg":(30,6,6),   "ss":2.5, "label":"JUGEMENT FINAL",  "w":[0.15,0.25,0.3,0.3]},
}
def get_ld(lvl): return LDATA.get(min(lvl,10), LDATA[10])

EDATA = {
    "basic": {"hp":1, "spd":2.2, "color":PINK,   "score":10,  "size":(46,38), "fire":110},
    "tank":  {"hp":4, "spd":1.3, "color":ORANGE,  "score":35,  "size":(60,52), "fire":80},
    "fast":  {"hp":1, "spd":5.0, "color":GREEN,   "score":25,  "size":(34,28), "fire":160},
    "boss":  {"hp":25,"spd":1.2, "color":PURPLE,  "score":600, "size":(110,88),"fire":38},
}

# ─── CLASSES ───────────────────────────────────────────────────────────────────
class Player:
    def __init__(self):
        self.w,self.h=56,64
        self.x=float(W//2-28); self.y=float(H-120)
        self.spd=7; self.hp=3; self.maxhp=3
        self.invincible=0; self.shield=0
        self.rapid_fire=0; self.triple_shot=0
        self.score_mult=1; self.shoot_cd=0
        self.trail=[]

    def update(self, keys):
        self.trail.append((self.x,self.y))
        if len(self.trail)>7: self.trail.pop(0)
        dx=dy=0
        if keys[pygame.K_LEFT]  or keys[pygame.K_q]: dx-=1
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]: dx+=1
        if keys[pygame.K_UP]    or keys[pygame.K_z]: dy-=1
        if keys[pygame.K_DOWN]  or keys[pygame.K_s]: dy+=1
        if dx and dy: dx*=0.707; dy*=0.707
        self.x=max(0.0,min(W-self.w, self.x+dx*self.spd))
        self.y=max(H/2,  min(H-self.h-8, self.y+dy*self.spd))
        for attr in ("invincible","shield","rapid_fire","triple_shot","shoot_cd"):
            v=getattr(self,attr)
            if v>0: setattr(self,attr,v-1)

    def shoot(self):
        if self.shoot_cd>0: return []
        self.shoot_cd=7 if self.rapid_fire else 16
        cx,cy=self.x+self.w//2, self.y+4
        play("shoot")
        if self.triple_shot:
            return [Bullet(cx,cy,a,True,"player") for a in (-0.22,0,0.22)]
        return [Bullet(cx,cy,0,True,"player")]

    def take_hit(self):
        if self.invincible: return False
        if self.shield:
            self.shield=0; self.invincible=70
            play("shield"); spawn_particles(self.x+self.w//2,self.y+self.h//2,BLUE,12)
            return False
        self.hp-=1; self.invincible=90
        play("hit"); spawn_particles(self.x+self.w//2,self.y+self.h//2,ORANGE,22)
        return self.hp<=0

    def draw(self, surf):
        for i,(tx,ty) in enumerate(self.trail):
            s=pygame.Surface((self.w,self.h),pygame.SRCALPHA)
            a=int(60*(i/max(1,len(self.trail))))
            draw_player_ship(s,0,0,self.w,self.h,(*BLUE,a))
            surf.blit(s,(tx,ty))
        if self.invincible>0 and self.invincible%8<4: return
        draw_player_ship(surf,int(self.x),int(self.y),self.w,self.h,CYAN)
        if self.shield>0:
            s2=pygame.Surface((self.w+30,self.h+30),pygame.SRCALPHA)
            aa=int(50*(self.shield/300))
            pygame.draw.ellipse(s2,(*BLUE,aa),(0,0,self.w+30,self.h+30))
            pygame.draw.ellipse(s2,(*BLUE,180),(0,0,self.w+30,self.h+30),2)
            surf.blit(s2,(int(self.x)-15,int(self.y)-15))

    def rect(self):
        return pygame.Rect(int(self.x)+8,int(self.y)+8,self.w-16,self.h-12)


class Bullet:
    SPEEDS={"player":15,"basic":4,"tank":3.5,"fast":5.5,"boss":6}
    COLORS={"player":GREEN,"basic":RED,"tank":ORANGE,"fast":PINK,"boss":PURPLE}
    def __init__(self, x, y, angle=0, player=True, owner="player"):
        self.x,self.y=float(x),float(y); self.player=player; self.owner=owner
        spd=self.SPEEDS.get(owner,5)
        self.vx=math.sin(angle)*spd
        self.vy=-math.cos(angle)*spd if player else spd*0.8
        self.color=self.COLORS.get(owner,RED)
        self.w,self.h=(5,20) if player else (6,14); self.alive=True
    def update(self):
        self.x+=self.vx; self.y+=self.vy
        if self.y<-30 or self.y>H+30 or self.x<-20 or self.x>W+20: self.alive=False
    def draw(self, surf):
        rx,ry=int(self.x-self.w//2),int(self.y-self.h//2)
        gs=pygame.Surface((self.w+10,self.h+10),pygame.SRCALPHA)
        r,g,b=self.color
        pygame.draw.rect(gs,(r,g,b,55),(0,0,self.w+10,self.h+10),border_radius=4)
        surf.blit(gs,(rx-5,ry-5))
        pygame.draw.rect(surf,self.color,(rx,ry,self.w,self.h),border_radius=3)
    def get_rect(self):
        return pygame.Rect(int(self.x-self.w//2),int(self.y-self.h//2),self.w,self.h)


class Enemy:
    def __init__(self, etype, x, level, wave):
        d=EDATA[etype]; self.etype=etype
        self.hp=d["hp"]+level//2+wave//4; self.maxhp=self.hp
        self.spd=d["spd"]+level*0.12+wave*0.04
        self.color=d["color"]; self.score=d["score"]+level*6+wave*2
        self.w,self.h=d["size"]
        self.fire_rate=max(25,d["fire"]-level*4-wave*2)
        self.fire_timer=random.randint(0,self.fire_rate)
        self.x=float(x); self.y=float(-self.h-20)
        self.osc=random.uniform(0,6.28)
        self.osc_spd=0.08 if etype=="fast" else 0.03
        self.osc_amp=3.0  if etype=="fast" else 1.0
        self.flash=0; self.dir=random.choice([-1,1]); self.tick=0; self.alive=True

    def update(self):
        self.tick+=1; self.osc+=self.osc_spd
        if self.etype=="boss":
            self.x+=self.dir*self.spd
            if self.x<20 or self.x>W-self.w-20: self.dir*=-1
            if self.y<70: self.y+=0.8
        else:
            self.y+=self.spd; self.x+=math.sin(self.osc)*self.osc_amp*2
        if self.flash>0: self.flash-=1
        if self.y>H+60: self.alive=False

    def try_shoot(self):
        self.fire_timer-=1
        if self.fire_timer>0: return []
        self.fire_timer=self.fire_rate
        cx,cy=self.x+self.w//2, self.y+self.h
        if self.etype=="boss":
            return [Bullet(cx,cy,a,False,"boss") for a in (-0.35,0,0.35)]
        return [Bullet(cx,cy,random.uniform(-0.1,0.1),False,self.etype)]

    def hit(self, dmg=1):
        self.hp-=dmg; self.flash=7
        if self.hp<=0: self.alive=False; return True
        return False

    def draw(self, surf):
        col=WHITE if self.flash>0 else self.color
        if self.etype=="boss":
            draw_boss(surf,int(self.x),int(self.y),self.w,self.h,col,self.tick)
        else:
            draw_ufo(surf,int(self.x),int(self.y),self.w,self.h,col)
        if self.maxhp>1:
            fi=int(self.w*self.hp/self.maxhp)
            pygame.draw.rect(surf,RED,  (int(self.x),int(self.y)-10,self.w,6),border_radius=3)
            pygame.draw.rect(surf,GREEN,(int(self.x),int(self.y)-10,fi,6),border_radius=3)

    def get_rect(self):
        return pygame.Rect(int(self.x)+4,int(self.y)+4,self.w-8,self.h-8)


PU_DATA={"shield":(BLUE,"SHIELD"),"rapid":(GREEN,"RAPID"),"triple":(YELLOW,"x3 SHOT"),
          "life":(RED,"+LIFE"),"bomb":(ORANGE,"BOMB!"),"mult":(PURPLE,"x2 SCORE")}

class PowerUp:
    def __init__(self, x, y):
        self.type=random.choice(list(PU_DATA))
        self.x,self.y=float(x),float(y); self.w=self.h=36
        self.spd=1.8; self.pulse=random.uniform(0,6.28); self.alive=True
        self.color,self.label=PU_DATA[self.type]
    def update(self):
        self.y+=self.spd; self.pulse+=0.09
        if self.y>H+50: self.alive=False
    def draw(self, surf):
        s=2+math.sin(self.pulse)*2
        rx,ry=int(self.x-s),int(self.y-s); rw,rh=int(self.w+s*2),int(self.h+s*2)
        pygame.draw.rect(surf,self.color,(rx,ry,rw,rh),border_radius=9)
        pygame.draw.rect(surf,WHITE,(rx,ry,rw,rh),2,border_radius=9)
        t=fXS.render(self.label,True,BLACK)
        surf.blit(t,(rx+rw//2-t.get_width()//2,ry+rh//2-t.get_height()//2))
    def get_rect(self): return pygame.Rect(int(self.x),int(self.y),self.w,self.h)


class Explosion:
    def __init__(self,x,y,sz=60): self.x,self.y=x,y; self.sz=sz; self.life=self.ml=35
    def update(self): self.life-=1
    def draw(self, surf):
        a=self.life/self.ml; r=int(self.sz*(1-a)+8)
        pygame.draw.circle(surf,(int(255*a),int(90*a),0),(int(self.x),int(self.y)),r)
        if r>10: pygame.draw.circle(surf,WHITE,(int(self.x),int(self.y)),r//2,2)


FLOATERS=[]
def add_floater(x,y,text,color=YELLOW):
    FLOATERS.append({"x":float(x),"y":float(y),"text":str(text),"color":color,"life":55,"ml":55})
def draw_floaters(surf):
    for f in FLOATERS[:]:
        a=f["life"]/f["ml"]
        t=fSM.render(f["text"],True,f["color"]); t.set_alpha(int(255*a))
        surf.blit(t,(int(f["x"])-t.get_width()//2,int(f["y"]-(55-f["life"])*1.1)))
        f["life"]-=1
        if f["life"]<=0: FLOATERS.remove(f)

# ─── GAME STATE ────────────────────────────────────────────────────────────────
class GS:
    def __init__(self, hs=0):
        self.player=Player()
        self.bullets=[]; self.ebullets=[]; self.enemies=[]
        self.powerups=[]; self.explosions=[]
        self.score=0; self.highscore=hs
        self.level=1; self.wave=0; self.waves_per_level=3
        self.wave_timer=0; self.combo=0; self.combo_timer=0
        self.running=True; self.pause=False
        self.level_anim=0; self.star_speed=1.0

    def spawn_wave(self):
        self.wave+=1
        ld=get_ld(self.level)
        is_boss_wave=(self.wave>=self.waves_per_level)
        base_count=5+self.level*2+self.wave*2
        types=[]
        if is_boss_wave:
            types.append("boss"); base_count=min(base_count,6)
        wts=ld["w"]
        for _ in range(base_count):
            pool=["basic","tank","fast"]
            pw=wts[:3]
            et=random.choices(pool, weights=pw)[0]
            types.append(et)
        for i,et in enumerate(types):
            x=random.randint(20,W-EDATA[et]["size"][0]-20)
            e=Enemy(et,x,self.level,self.wave); e.y=float(-e.h-i*55)
            self.enemies.append(e)
        play("boss" if is_boss_wave else "levelup")

    def next_level(self):
        self.level+=1; self.wave=0
        self.level_anim=180
        self.star_speed=get_ld(self.level)["ss"]
        play("levelup")
        if self.level%2==0 and self.player.hp<self.player.maxhp:
            self.player.hp+=1
            add_floater(W//2,H//2+60,"+1 VIE BONUS !",RED)


def update_game(gs, keys):
    if gs.pause: return
    p=gs.player; p.update(keys)
    if keys[pygame.K_SPACE] or keys[pygame.K_z]:
        gs.bullets.extend(p.shoot())
    if gs.level_anim>0:
        gs.level_anim-=1; return
    gs.wave_timer+=1
    if len(gs.enemies)==0 and gs.wave_timer>80:
        gs.wave_timer=0
        if gs.wave>=gs.waves_per_level: gs.next_level()
        else: gs.spawn_wave()
        return
    for e in gs.enemies[:]:
        e.update(); gs.ebullets.extend(e.try_shoot())
        if not e.alive: gs.enemies.remove(e)
    for b in gs.bullets[:]:
        b.update()
        if not b.alive: gs.bullets.remove(b); continue
        for e in gs.enemies[:]:
            if b.get_rect().colliderect(e.get_rect()):
                b.alive=False; killed=e.hit()
                spawn_particles(e.x+e.w//2,e.y+e.h//2,e.color,8 if not killed else 28)
                if killed:
                    gs.explosions.append(Explosion(e.x+e.w//2,e.y+e.h//2,110 if e.etype=="boss" else 55))
                    play("explode")
                    pts=e.score*p.score_mult; gs.combo+=1; gs.combo_timer=100
                    if gs.combo>2: pts=int(pts*(1+gs.combo*0.08))
                    gs.score+=pts; gs.highscore=max(gs.highscore,gs.score)
                    add_floater(e.x+e.w//2,e.y,f"+{pts}",YELLOW)
                    if random.random()<0.20: gs.powerups.append(PowerUp(e.x+e.w//2-18,e.y+e.h//2))
                    gs.enemies.remove(e)
                else: play("hit")
                break
    if gs.combo_timer>0: gs.combo_timer-=1
    else: gs.combo=0
    pr=p.rect()
    for b in gs.ebullets[:]:
        b.update()
        if not b.alive: gs.ebullets.remove(b); continue
        if b.get_rect().colliderect(pr):
            b.alive=False
            if p.take_hit(): play("gameover"); gs.running=False; return
    for e in gs.enemies[:]:
        if pr.colliderect(e.get_rect()):
            spawn_particles(e.x+e.w//2,e.y+e.h//2,e.color,20)
            gs.explosions.append(Explosion(e.x+e.w//2,e.y+e.h//2,60))
            play("explode"); e.alive=False; gs.enemies.remove(e)
            if p.take_hit(): play("gameover"); gs.running=False; return
    for pu in gs.powerups[:]:
        pu.update()
        if not pu.alive: gs.powerups.remove(pu); continue
        if pr.colliderect(pu.get_rect()):
            _apply_pu(pu.type,p,gs); play("powerup")
            spawn_particles(pu.x+18,pu.y+18,pu.color,14)
            add_floater(pu.x+18,pu.y,pu.label,pu.color)
            gs.powerups.remove(pu)
    for ex in gs.explosions[:]:
        ex.update()
        if ex.life<=0: gs.explosions.remove(ex)

def _apply_pu(t,p,gs):
    if t=="shield":  p.shield=300
    elif t=="rapid": p.rapid_fire=300
    elif t=="triple":p.triple_shot=300
    elif t=="life":  p.hp=min(p.maxhp,p.hp+1)
    elif t=="mult":  p.score_mult=2
    elif t=="bomb":
        for e in gs.enemies[:]:
            gs.explosions.append(Explosion(e.x+e.w//2,e.y+e.h//2,65))
            spawn_particles(e.x+e.w//2,e.y+e.h//2,e.color,14)
            gs.score+=e.score
        gs.enemies.clear(); play("explode")

def draw_hud(surf, gs):
    p=gs.player
    surf.blit(fMD.render(f"SCORE  {gs.score:08d}",True,CYAN),(18,12))
    surf.blit(fSM.render(f"BEST   {max(gs.score,gs.highscore):08d}",True,GREY),(18,48))
    lv=fMD.render(f"LEVEL {gs.level}   VAGUE {gs.wave}/{gs.waves_per_level}",True,YELLOW)
    surf.blit(lv,(W//2-lv.get_width()//2,12))
    for i in range(p.maxhp):
        c=RED if i<p.hp else (55,55,70)
        _draw_heart(surf,W-170+i*50,16,c)
    if p.shield>0:
        bx=W-220; by=56
        pygame.draw.rect(surf,DKBLUE,(bx,by,200,12),border_radius=6)
        pygame.draw.rect(surf,BLUE,(bx,by,int(200*p.shield/300),12),border_radius=6)
        pygame.draw.rect(surf,WHITE,(bx,by,200,12),1,border_radius=6)
        surf.blit(fXS.render("SHIELD",True,BLUE),(bx,by+14))
    buffs=[]
    if p.rapid_fire:  buffs.append((f"RAPID {p.rapid_fire//60+1}s",GREEN))
    if p.triple_shot: buffs.append((f"x3 SHOT {p.triple_shot//60+1}s",YELLOW))
    if p.score_mult>1:buffs.append(("x2 SCORE",PURPLE))
    for i,(tx,tc) in enumerate(buffs):
        surf.blit(fXS.render(">> "+tx,True,tc),(18,H-90+i*18))
    if gs.combo>2:
        ct=fMD.render(f"COMBO x{gs.combo}!",True,PINK)
        surf.blit(ct,(W//2-ct.get_width()//2,58))
    surf.blit(fXS.render(CR,True,(70,70,100)),(W//2-fXS.size(CR)[0]//2,H-18))

def _draw_heart(surf,x,y,color):
    pygame.draw.circle(surf,color,(x+10,y+10),8)
    pygame.draw.circle(surf,color,(x+24,y+10),8)
    pygame.draw.polygon(surf,color,[(x+2,y+16),(x+18,y+36),(x+34,y+16)])

def draw_level_anim(surf, gs):
    if gs.level_anim<=0: return
    ld=get_ld(gs.level)
    a=min(1.0,gs.level_anim/40)
    ov=pygame.Surface((W,H),pygame.SRCALPHA); ov.fill((0,0,0,int(130*a))); surf.blit(ov,(0,0))
    t1=fLG.render(f"LEVEL  {gs.level}",True,CYAN)
    t2=fMD.render(ld["label"],True,YELLOW)
    t1.set_alpha(int(255*a)); t2.set_alpha(int(255*a))
    surf.blit(t1,(W//2-t1.get_width()//2,H//2-70))
    surf.blit(t2,(W//2-t2.get_width()//2,H//2+10))

def draw_game(surf, gs):
    ld=get_ld(gs.level); bg=ld["bg"]
    surf.fill(bg)
    for gx in range(0,W,80): pygame.draw.line(surf,(bg[0]+8,bg[1]+8,bg[2]+18),(gx,0),(gx,H),1)
    for gy in range(0,H,80): pygame.draw.line(surf,(bg[0]+8,bg[1]+8,bg[2]+18),(0,gy),(W,gy),1)
    for s in STARS: s.update(gs.star_speed); s.draw(surf)
    for ex in gs.explosions: ex.draw(surf)
    update_draw_particles(surf)
    for e in gs.enemies:   e.draw(surf)
    for b in gs.bullets:   b.draw(surf)
    for b in gs.ebullets:  b.draw(surf)
    for pu in gs.powerups: pu.draw(surf)
    gs.player.draw(surf)
    draw_hud(surf,gs)
    draw_floaters(surf)
    draw_level_anim(surf,gs)
    if gs.pause:
        ov=pygame.Surface((W,H),pygame.SRCALPHA); ov.fill((0,0,0,140)); surf.blit(ov,(0,0))
        pt=fLG.render("PAUSE",True,CYAN)
        surf.blit(pt,(W//2-pt.get_width()//2,H//2-30))
        surf.blit(fSM.render("P pour reprendre",True,WHITE),(W//2-130,H//2+30))

# ─── MENUS ─────────────────────────────────────────────────────────────────────
_mt=0
def draw_menu_bg(surf):
    global _mt; _mt+=1
    surf.fill(BG)
    for gx in range(0,W,80): pygame.draw.line(surf,(12,12,38),(gx,0),(gx,H),1)
    for gy in range(0,H,80): pygame.draw.line(surf,(12,12,38),(0,gy),(W,gy),1)
    for s in STARS: s.update(1.2); s.draw(surf)
    p=abs(math.sin(_mt*0.035))*12
    t1=fXL.render("SPACE",True,CYAN); t2=fXL.render("DEFENDER",True,PINK)
    surf.blit(t1,(W//2-t1.get_width()//2,int(72-p*0.3)))
    surf.blit(t2,(W//2-t2.get_width()//2,int(162-p*0.3)))
    pygame.draw.line(surf,BLUE,(W//2-340,270),(W//2+340,270),2)
    surf.blit(fXS.render(CR,True,(70,70,105)),(W//2-fXS.size(CR)[0]//2,H-20))

class Btn:
    def __init__(self,x,y,w,h,label,color=BLUE):
        self.r=pygame.Rect(x,y,w,h); self.label=label; self.color=color; self.hov=False
    def check(self,pos): self.hov=self.r.collidepoint(pos)
    def clicked(self,pos): return self.r.collidepoint(pos)
    def draw(self,surf):
        r=self.r.inflate(int(self.r.w*0.04),int(self.r.h*0.04)) if self.hov else self.r
        if self.hov:
            gw=pygame.Surface((r.w+20,r.h+20),pygame.SRCALPHA)
            pygame.draw.rect(gw,(*self.color,45),(10,10,r.w,r.h),border_radius=12)
            surf.blit(gw,(r.x-10,r.y-10))
        bg=pygame.Surface((r.w,r.h),pygame.SRCALPHA)
        bg.fill((20,20,55,200) if not self.hov else (*self.color,50))
        surf.blit(bg,(r.x,r.y))
        pygame.draw.rect(surf,self.color,r,2,border_radius=12)
        t=fMD.render(self.label,True,WHITE if self.hov else self.color)
        surf.blit(t,(r.x+r.w//2-t.get_width()//2,r.y+r.h//2-t.get_height()//2))

def menu_screen(hs=0):
    bw,bh=340,64; bx=W//2-bw//2
    btns=[Btn(bx,350,bw,bh,">>  JOUER",GREEN),Btn(bx,432,bw,bh,"  PARAMETRES",BLUE),Btn(bx,514,bw,bh,"X  QUITTER",PINK)]
    while True:
        mp=pygame.mouse.get_pos()
        for b in btns: b.check(mp)
        for ev in pygame.event.get():
            if ev.type==pygame.QUIT: pygame.quit(); sys.exit()
            if ev.type==pygame.MOUSEBUTTONDOWN and ev.button==1:
                if btns[0].clicked(mp): play("select"); return "play"
                if btns[1].clicked(mp): play("select"); return "settings"
                if btns[2].clicked(mp): pygame.quit(); sys.exit()
            if ev.type==pygame.KEYDOWN:
                if ev.key in(pygame.K_RETURN,pygame.K_SPACE): play("select"); return "play"
                if ev.key==pygame.K_ESCAPE: pygame.quit(); sys.exit()
        draw_menu_bg(screen)
        hs_t=fSM.render(f"MEILLEUR SCORE :  {hs:08d}",True,YELLOW)
        screen.blit(hs_t,(W//2-hs_t.get_width()//2,288))
        for b in btns: b.draw(screen)
        pygame.display.flip(); clock.tick(FPS)

def settings_screen():
    bw,bh=340,60; bx=W//2-bw//2
    btn_back=Btn(bx,560,bw,bh,"<- RETOUR",GREY)
    btn_vp=Btn(W//2+40,345,110,50,"+ VOL",GREEN)
    btn_vm=Btn(W//2-150,345,110,50,"- VOL",PINK)
    while True:
        mp=pygame.mouse.get_pos(); btn_back.check(mp); btn_vp.check(mp); btn_vm.check(mp)
        for ev in pygame.event.get():
            if ev.type==pygame.QUIT: pygame.quit(); sys.exit()
            if ev.type==pygame.MOUSEBUTTONDOWN and ev.button==1:
                if btn_back.clicked(mp): play("select"); return
                if btn_vp.clicked(mp):  set_master_volume(_master_vol+0.1); play("select")
                if btn_vm.clicked(mp):  set_master_volume(_master_vol-0.1); play("select")
            if ev.type==pygame.KEYDOWN and ev.key==pygame.K_ESCAPE: return
        draw_menu_bg(screen)
        pn=pygame.Surface((600,340),pygame.SRCALPHA); pn.fill((10,10,44,215))
        screen.blit(pn,(W//2-300,240))
        pygame.draw.rect(screen,BLUE,(W//2-300,240,600,340),2,border_radius=10)
        screen.blit(fLG.render("PARAMETRES",True,CYAN),(W//2-fLG.size("PARAMETRES")[0]//2,258))
        vt=fMD.render(f"VOLUME  :  {int(_master_vol*100)} %",True,WHITE)
        screen.blit(vt,(W//2-vt.get_width()//2,308))
        bx2=W//2-185; by2=358
        pygame.draw.rect(screen,GREY,(bx2,by2,370,16),border_radius=8)
        pygame.draw.rect(screen,GREEN,(bx2,by2,int(370*_master_vol),16),border_radius=8)
        pygame.draw.rect(screen,WHITE,(bx2,by2,370,16),1,border_radius=8)
        btn_vm.draw(screen); btn_vp.draw(screen)
        ctrls=["ZQSD / fleches  :  Se deplacer","ESPACE          :  Tirer","P               :  Pause"]
        for i,c in enumerate(ctrls):
            screen.blit(fSM.render(c,True,YELLOW),(W//2-fSM.size(c)[0]//2,420+i*30))
        btn_back.draw(screen)
        pygame.display.flip(); clock.tick(FPS)

def gameover_screen(score, hs):
    hs=max(score,hs); bw,bh=320,60; bx=W//2-bw//2
    btn_r=Btn(bx,455,bw,bh,"REJOUER",GREEN); btn_m=Btn(bx,535,bw,bh,"MENU",BLUE)
    while True:
        mp=pygame.mouse.get_pos(); btn_r.check(mp); btn_m.check(mp)
        for ev in pygame.event.get():
            if ev.type==pygame.QUIT: pygame.quit(); sys.exit()
            if ev.type==pygame.MOUSEBUTTONDOWN and ev.button==1:
                if btn_r.clicked(mp): play("select"); return "retry",hs
                if btn_m.clicked(mp): play("select"); return "menu",hs
            if ev.type==pygame.KEYDOWN:
                if ev.key==pygame.K_r: return "retry",hs
                if ev.key==pygame.K_ESCAPE: return "menu",hs
        draw_menu_bg(screen)
        ov=pygame.Surface((700,370),pygame.SRCALPHA); ov.fill((35,0,0,210))
        screen.blit(ov,(W//2-350,195))
        pygame.draw.rect(screen,RED,(W//2-350,195,700,370),2,border_radius=10)
        go=fLG.render("GAME  OVER",True,RED); screen.blit(go,(W//2-go.get_width()//2,210))
        screen.blit(fMD.render(f"SCORE  :  {score:08d}",True,YELLOW),(W//2-180,295))
        screen.blit(fMD.render(f"RECORD :  {hs:08d}",True,CYAN),(W//2-180,342))
        if score>=hs:
            nr=fSM.render("* NOUVEAU RECORD ! *",True,GREEN)
            screen.blit(nr,(W//2-nr.get_width()//2,392))
        btn_r.draw(screen); btn_m.draw(screen)
        pygame.display.flip(); clock.tick(FPS)

# ─── RUN GAME ──────────────────────────────────────────────────────────────────
def run_game(hs=0):
    PARTS.clear(); FLOATERS.clear()
    gs=GS(hs); gs.star_speed=get_ld(1)["ss"]
    # Annonce level 1 au démarrage
    gs.level_anim=120
    gs.spawn_wave()
    while True:
        keys=pygame.key.get_pressed()
        for ev in pygame.event.get():
            if ev.type==pygame.QUIT: pygame.quit(); sys.exit()
            if ev.type==pygame.KEYDOWN:
                if ev.key==pygame.K_p: gs.pause=not gs.pause; play("select")
                if ev.key==pygame.K_ESCAPE: return "menu",gs.highscore
        if not gs.running:
            return "gameover",gs.highscore,gs.score
        update_game(gs,keys)
        draw_game(screen,gs)
        pygame.display.flip(); clock.tick(FPS)

def main():
    highscore=0
    while True:
        action=menu_screen(highscore)
        if action=="play":
            result=run_game(highscore)
            if result[0]=="gameover":
                _,hs,score=result; highscore=max(highscore,hs)
                action2,highscore=gameover_screen(score,highscore)
                if action2=="retry": continue
            else:
                _,hs=result; highscore=max(highscore,hs)
        elif action=="settings":
            settings_screen()

if __name__=="__main__":
    main()