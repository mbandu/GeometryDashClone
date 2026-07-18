"""Prism Rush: a colorful 10-stage one-button platformer."""
import math, random
from dataclasses import dataclass
import pygame

W,H,FPS,GROUND=1100,650,60,535
WHITE=(248,250,255); INK=(9,11,24)

@dataclass(frozen=True)
class Stage:
    name:str; sky:tuple; ground:tuple; accent:tuple; glow:tuple; speed:int; gap:float; fire:bool=False

STAGES=[
 Stage("First Light",(24,35,92),(34,53,115),(31,232,255),(113,255,210),300,1.35),
 Stage("Candy Circuit",(89,28,112),(133,37,118),(255,80,190),(255,218,73),320,1.25),
 Stage("Lava Leap",(86,19,31),(126,29,25),(255,91,38),(255,210,48),335,1.18,True),
 Stage("Aqua Pulse",(12,64,105),(16,101,125),(31,239,222),(88,170,255),350,1.12),
 Stage("Pixel Jungle",(17,73,51),(30,112,63),(116,255,83),(255,231,72),365,1.08),
 Stage("Solar Flare",(111,45,17),(155,69,20),(255,170,36),(255,68,70),380,1.02,True),
 Stage("Violet Void",(30,17,73),(58,25,102),(174,76,255),(46,233,255),395,.98),
 Stage("Cyber Storm",(12,29,55),(20,51,85),(45,255,149),(255,66,160),410,.94,True),
 Stage("Rainbow Rift",(68,21,74),(32,72,108),(255,220,55),(53,241,255),425,.90,True),
 Stage("Inferno Finale",(55,8,25),(96,16,34),(255,49,76),(255,194,38),445,.86,True)]
def mix(a,b,t): return tuple(int(x+(y-x)*t) for x,y in zip(a,b))
def label(surf,font,msg,color,pos,shadow=True):
    img=font.render(msg,True,color); r=img.get_rect(center=pos)
    if shadow: surf.blit(font.render(msg,True,INK),r.move(4,4))
    surf.blit(img,r)

class Hazard:
    def __init__(self,x,kind):
        self.x=float(x); self.kind=kind; self.phase=random.random()*math.tau
        self.w,self.h={"spike":(42,42),"double":(82,42),"block":(50,62),"fire":(44,44),"orb":(38,38)}[kind]
    @property
    def y(self):
        if self.kind=="fire": return GROUND-100-abs(math.sin(self.phase))*100
        if self.kind=="orb": return GROUND-125
        return GROUND-self.h
    @property
    def rect(self): return pygame.Rect(int(self.x+8),int(self.y+7),self.w-16,self.h-8)
    def update(self,dt,speed):
        self.x-=speed*dt
        if self.kind=="fire": self.phase+=dt*4
    def draw(self,surf,st):
        x,y=int(self.x),int(self.y)
        if self.kind in ("spike","double"):
            for i in range(2 if self.kind=="double" else 1):
                px=x+i*40
                pygame.draw.polygon(surf,INK,[(px-3,GROUND),(px+21,y-4),(px+45,GROUND)])
                pygame.draw.polygon(surf,st.accent,[(px+2,GROUND),(px+21,y+4),(px+40,GROUND)])
                pygame.draw.line(surf,WHITE,(px+21,y+8),(px+21,GROUND-8),3)
        elif self.kind=="block":
            pygame.draw.rect(surf,INK,(x-4,y-4,self.w+8,self.h+8))
            pygame.draw.rect(surf,st.accent,(x,y,self.w,self.h))
            pygame.draw.rect(surf,st.glow,(x+9,y+9,self.w-18,self.h-18),4)
        elif self.kind=="orb":
            pygame.draw.circle(surf,INK,(x+19,y+19),23)
            pygame.draw.circle(surf,st.glow,(x+19,y+19),18)
            pygame.draw.circle(surf,WHITE,(x+19,y+19),8)
        else:
            cx,cy=x+22,y+22
            for rad,col in ((31,(255,40,32)),(23,(255,110,24)),(14,(255,225,60)),(6,WHITE)):
                pygame.draw.circle(surf,col,(cx,cy),rad)
            for i in range(7):
                a=self.phase+i*math.tau/7
                pygame.draw.line(surf,(255,75,20),(cx,cy),(cx+int(math.cos(a)*36),cy+int(math.sin(a)*36)),7)

class Game:
    def __init__(self):
        pygame.init(); pygame.display.set_caption("Prism Rush - 10 Stage Dash")
        self.screen=pygame.display.set_mode((W,H)); self.clock=pygame.time.Clock()
        self.big=pygame.font.SysFont("arialblack",60); self.title=pygame.font.SysFont("arialblack",34)
        self.font=pygame.font.SysFont("consolas",20,bold=True); self.small=pygame.font.SysFont("consolas",15,bold=True)
        self.state="menu"; self.stage=0; self.choice=0; self.unlocked=1; self.attempt=0; self.offset=0
        self.particles=[]; self.reset()
    def reset(self):
        self.y=GROUND-46; self.vy=0.; self.angle=0.; self.grounded=True; self.time=0.; self.timer=1.5
        self.hazards=[]; self.trail=[]; self.dead=.0; self.flash=0.
    def start(self,n):
        self.stage=n; self.choice=n; self.attempt+=1; self.reset(); self.state="play"
    @property
    def player_rect(self): return pygame.Rect(212,int(self.y)+7,32,32)
    def jump(self):
        if self.state=="play" and self.grounded:
            self.vy=-650; self.grounded=False
            for _ in range(10): self.particles.append([228,GROUND-5,random.uniform(-100,30),random.uniform(-110,-25),.45,STAGES[self.stage].glow,5])
    def spawn(self):
        st=STAGES[self.stage]; kinds=["spike","spike","block","double"]+(["fire","fire"] if st.fire else [])
        kind=random.choice(kinds); x=W+60; self.hazards.append(Hazard(x,kind))
        if self.stage>=3 and random.random()<.28: self.hazards.append(Hazard(x+145,"spike" if kind!="spike" else "block"))
        if self.stage>=6 and random.random()<.16: self.hazards.append(Hazard(x+265,"orb"))
        self.timer=st.gap*random.uniform(.9,1.3)
    def explode(self):
        if self.state!="play": return
        self.state="dead"; self.dead=.85; self.flash=.3; st=STAGES[self.stage]
        for _ in range(55):
            a=random.random()*math.tau; v=random.uniform(80,420)
            self.particles.append([228,self.y+23,math.cos(a)*v,math.sin(a)*v,random.uniform(.45,1),random.choice((st.accent,st.glow,WHITE)),random.randint(3,8)])
    def update(self,dt):
        st=STAGES[self.stage]; self.offset=(self.offset+st.speed*dt*.22)%180
        if self.state=="play":
            self.time+=dt; self.timer-=dt
            if self.timer<=0:self.spawn()
            self.vy+=1720*dt; self.y+=self.vy*dt
            if self.y>=GROUND-46:self.y=GROUND-46;self.vy=0;self.grounded=True;self.angle=round(self.angle/90)*90
            else:self.angle=(self.angle+390*dt)%360
            self.trail.append([210,self.y+23,.42]);self.trail=self.trail[-18:]
            for h in self.hazards[:]:
                h.update(dt,st.speed)
                if h.x < -120:self.hazards.remove(h)
                elif h.rect.colliderect(self.player_rect):
                    if h.kind=="orb" and self.vy>-150:self.vy=-760;self.grounded=False;self.hazards.remove(h)
                    else:self.explode()
            if self.time>=60:
                self.unlocked=max(self.unlocked,min(10,self.stage+2))
                self.state="clear" if self.stage<9 else "victory"
        elif self.state=="dead":
            self.dead-=dt
            if self.dead<=0:self.start(self.stage)
        for p in self.particles[:]:
            p[0]+=p[2]*dt;p[1]+=p[3]*dt;p[3]+=420*dt;p[4]-=dt
            if p[4]<=0:self.particles.remove(p)
        for t in self.trail:t[0]-=st.speed*dt;t[2]-=dt
        self.trail=[t for t in self.trail if t[2]>0];self.flash=max(0,self.flash-dt)
    def background(self):
        st=STAGES[self.stage if self.state!="menu" else self.choice];self.screen.fill(st.sky)
        for row in range(3):
            base=380+row*48;spacing=150+row*30;off=int(self.offset*(row+1)*.32);pts=[(-100,GROUND)]
            for x in range(-100,W+220,spacing):pts.extend([(x-off,base),(x+spacing//2-off,base-80+row*15)])
            pts.append((W+150,GROUND));pygame.draw.polygon(self.screen,mix(st.sky,st.ground,.35+row*.18),pts)
        for x in range(-100,W+200,180):
            px=x-int(self.offset);pygame.draw.circle(self.screen,mix(st.sky,st.glow,.28),(px,170),54,5)
            pygame.draw.line(self.screen,mix(st.sky,st.glow,.35),(px,116),(px,GROUND),3)
        pygame.draw.rect(self.screen,st.ground,(0,GROUND,W,H-GROUND));pygame.draw.line(self.screen,WHITE,(0,GROUND),(W,GROUND),4)
        pygame.draw.line(self.screen,st.accent,(0,GROUND+8),(W,GROUND+8),5);off=int(self.offset*2)%64
        for x in range(-64,W+64,64):pygame.draw.line(self.screen,mix(st.ground,st.glow,.33),(x-off,GROUND),(x-off-70,H),2)
        for y in range(GROUND+28,H,28):pygame.draw.line(self.screen,mix(st.ground,st.accent,.25),(0,y),(W,y),2)
    def player(self):
        st=STAGES[self.stage]
        for x,y,life in self.trail:
            z=max(2,int(18*life/.42));pygame.draw.rect(self.screen,st.glow,(int(x),int(y-z/2),z,z),border_radius=3)
        cube=pygame.Surface((54,54),pygame.SRCALPHA);pygame.draw.rect(cube,INK,(2,2,50,50),border_radius=7)
        pygame.draw.rect(cube,st.accent,(6,6,42,42),border_radius=5);pygame.draw.rect(cube,st.glow,(13,13,28,28),5,border_radius=3)
        pygame.draw.rect(cube,WHITE,(17,18,7,9));pygame.draw.rect(cube,WHITE,(31,18,7,9));pygame.draw.rect(cube,INK,(18,34,20,5),border_radius=2)
        rot=pygame.transform.rotate(cube,-self.angle);self.screen.blit(rot,rot.get_rect(center=(228,int(self.y)+23)))
    def hud(self):
        st=STAGES[self.stage];p=min(1,self.time/60)
        pygame.draw.rect(self.screen,INK,(225,22,650,24),border_radius=12);pygame.draw.rect(self.screen,st.accent,(230,27,int(640*p),14),border_radius=7)
        self.screen.blit(self.small.render(f"STAGE {self.stage+1}/10  {st.name.upper()}",True,WHITE),(18,24))
        self.screen.blit(self.small.render(f"{int(p*100):02}%",True,WHITE),(890,26));self.screen.blit(self.small.render(f"ATTEMPT {self.attempt}",True,WHITE),(18,57))
    def menu(self):
        self.background();veil=pygame.Surface((W,H),pygame.SRCALPHA);veil.fill((5,7,20,150));self.screen.blit(veil,(0,0));st=STAGES[self.choice]
        label(self.screen,self.big,"PRISM RUSH",st.accent,(W//2,125));label(self.screen,self.title,"TEN STAGE DASH",WHITE,(W//2,185))
        pygame.draw.rect(self.screen,INK,(310,245,480,90),border_radius=16);label(self.screen,self.title,f"{self.choice+1:02}. {st.name}",st.glow,(W//2,275),False)
        label(self.screen,self.small,"UNLOCKED" if self.choice<self.unlocked else "LOCKED",WHITE,(W//2,315),False)
        label(self.screen,self.font,"< LEFT / RIGHT >  SELECT STAGE",WHITE,(W//2,385),False);label(self.screen,self.font,"ENTER TO PLAY",st.accent,(W//2,430),False)
        label(self.screen,self.small,"SPACE / UP / CLICK = JUMP     P = PAUSE     ESC = MENU",WHITE,(W//2,492),False)
        label(self.screen,self.small,"Survive each 60-second stage. Dodge spikes, blocks, and fireballs!",st.glow,(W//2,550),False)
    def overlay(self,head,sub,color):
        v=pygame.Surface((W,H),pygame.SRCALPHA);v.fill((4,6,18,190));self.screen.blit(v,(0,0))
        label(self.screen,self.big,head,color,(W//2,265));label(self.screen,self.font,sub,WHITE,(W//2,345),False)
    def draw(self):
        if self.state=="menu":self.menu();return
        self.background();st=STAGES[self.stage]
        for h in self.hazards:h.draw(self.screen,st)
        if self.state!="dead":self.player()
        for p in self.particles:pygame.draw.circle(self.screen,p[5],(int(p[0]),int(p[1])),p[6])
        self.hud()
        if self.state=="paused":self.overlay("PAUSED","Press P to keep dashing",st.glow)
        elif self.state=="clear":self.overlay("STAGE CLEAR!","Press ENTER for the next stage",st.glow)
        elif self.state=="victory":self.overlay("PRISM MASTER!","All ten stages complete — press ENTER",(255,218,67))
        if self.flash:
            f=pygame.Surface((W,H),pygame.SRCALPHA);f.fill((255,255,255,int(180*self.flash/.3)));self.screen.blit(f,(0,0))
    def event(self,e):
        if e.type==pygame.QUIT:return False
        if e.type==pygame.KEYDOWN:
            if e.key==pygame.K_ESCAPE:
                if self.state=="menu":return False
                self.state="menu"
            elif self.state=="menu":
                if e.key in (pygame.K_LEFT,pygame.K_a):self.choice=(self.choice-1)%10
                elif e.key in (pygame.K_RIGHT,pygame.K_d):self.choice=(self.choice+1)%10
                elif e.key in (pygame.K_RETURN,pygame.K_SPACE) and self.choice<self.unlocked:self.start(self.choice)
            elif self.state=="play":
                if e.key in (pygame.K_SPACE,pygame.K_UP,pygame.K_w):self.jump()
                elif e.key==pygame.K_p:self.state="paused"
            elif self.state=="paused" and e.key==pygame.K_p:self.state="play"
            elif self.state=="clear" and e.key in (pygame.K_RETURN,pygame.K_SPACE):self.start(self.stage+1)
            elif self.state=="victory" and e.key in (pygame.K_RETURN,pygame.K_SPACE):self.state="menu"
        elif e.type==pygame.MOUSEBUTTONDOWN and e.button==1:self.jump()
        return True
    def run(self):
        running=True
        while running:
            dt=min(self.clock.tick(FPS)/1000,.035)
            for e in pygame.event.get():running=self.event(e) and running
            if self.state in ("play","dead"):self.update(dt)
            self.draw();pygame.display.flip()
        pygame.quit()
if __name__=="__main__":Game().run()
