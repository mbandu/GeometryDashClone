"""Prism Rush: a colorful 10-stage one-button platformer."""
import colorsys, json, math, random
from array import array
from dataclasses import dataclass
from pathlib import Path
import pygame

try:
    from PIL import Image, ImageSequence
except ImportError:
    Image=ImageSequence=None

W,H,FPS,GROUND=1100,650,60,535
WHITE=(248,250,255); INK=(9,11,24)
APP_DIR=Path(__file__).resolve().parent
PROFILE_FILE=APP_DIR/"player_profile.json"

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
def rgb(h,s,v): return tuple(int(c*255) for c in colorsys.hsv_to_rgb(h%1,s,v))
def random_theme(st):
    """Make a vivid random palette while preserving stage gameplay."""
    hue=random.random()
    return Stage(st.name,rgb(hue,.78,.34),rgb(hue+.08,.72,.48),
                 rgb(hue+.42,.82,1),rgb(hue+.16,.68,1),st.speed,st.gap,st.fire)
def tone(frequency,duration,volume=.25,wave="sine"):
    rate=44100; samples=array("h")
    for i in range(int(rate*duration)):
        phase=math.tau*frequency*i/rate
        value=math.sin(phase) if wave=="sine" else (1 if math.sin(phase)>0 else -1)
        envelope=min(1,i/(rate*.01),max(0,(duration-i/rate)/.06))
        samples.append(int(32767*volume*value*envelope))
    return pygame.mixer.Sound(buffer=samples)
def melody(notes,beat=.13,volume=.10):
    rate=44100; samples=array("h")
    for frequency in notes:
        for i in range(int(rate*beat)):
            t=i/rate; envelope=min(1,t/.012,max(0,(beat-t)/.035))
            value=math.sin(math.tau*frequency*t)+.28*math.sin(math.tau*frequency*2*t)
            samples.append(int(32767*volume*value*envelope))
    return pygame.mixer.Sound(buffer=samples)
def label(surf,font,msg,color,pos,shadow=True):
    img=font.render(msg,True,color); r=img.get_rect(center=pos)
    if shadow: surf.blit(font.render(msg,True,INK),r.move(4,4))
    surf.blit(img,r)

class Hazard:
    def __init__(self,x,kind):
        self.x=float(x); self.kind=kind; self.phase=random.random()*math.tau; self.ground_y=GROUND
        self.w,self.h={"spike":(42,42),"double":(82,42),"block":(50,62),"fire":(44,44),"orb":(38,38)}[kind]
    @property
    def y(self):
        if self.kind=="fire": return self.ground_y-100-abs(math.sin(self.phase))*100
        if self.kind=="orb": return self.ground_y-125
        return self.ground_y-self.h
    @property
    def rect(self): return pygame.Rect(int(self.x+8),int(self.y+7),self.w-16,self.h-8)
    def update(self,dt,speed):
        self.x-=speed*dt
        if self.kind=="fire": self.phase+=dt*4
    def draw(self,surf,st):
        x,y=int(self.x),int(self.y);ground=int(self.ground_y)
        if self.kind in ("spike","double"):
            for i in range(2 if self.kind=="double" else 1):
                px=x+i*40
                pygame.draw.polygon(surf,INK,[(px-3,ground),(px+21,y-4),(px+45,ground)])
                pygame.draw.polygon(surf,st.accent,[(px+2,ground),(px+21,y+4),(px+40,ground)])
                pygame.draw.line(surf,WHITE,(px+21,y+8),(px+21,ground-8),3)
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
        pygame.mixer.pre_init(44100,-16,1,512); pygame.init(); pygame.display.set_caption("Prism Rush - 10 Stage Dash")
        self.screen=pygame.display.set_mode((W,H)); self.clock=pygame.time.Clock()
        self.big=pygame.font.SysFont("arialblack",60); self.title=pygame.font.SysFont("arialblack",34)
        self.font=pygame.font.SysFont("consolas",20,bold=True); self.small=pygame.font.SysFont("consolas",15,bold=True)
        self.state="menu"; self.stage=0; self.choice=0; self.unlocked=1; self.attempt=0; self.offset=0
        self.themes=[random_theme(st) for st in STAGES]; self.audio=pygame.mixer.get_init() is not None
        self.sounds={}
        if self.audio:
            self.sounds={"jump":tone(610,.13,.23),"orb":tone(880,.18,.24),
                         "boom":tone(72,.48,.42,"square"),"clear":melody((523,659,784,1047),.16,.17),
                         "music":melody((220,277,330,440,330,277,247,370)*2,.17,.075)}
            self.sounds["music"].play(loops=-1)
        self.custom_cube=None; self.custom_cube_path=""; self.video_frames=[]; self.video_durations=[]
        self.video_index=0; self.video_clock=0.; self.video_path=""
        self.load_profile()
        self.particles=[]; self.reset()
    def load_profile(self):
        try:
            data=json.loads(PROFILE_FILE.read_text(encoding="utf-8")) if PROFILE_FILE.exists() else {}
            if data.get("cube"):self.set_cube_picture(data["cube"],save=False)
            if data.get("background"):self.set_video_background(data["background"],save=False)
        except (OSError,ValueError,pygame.error):
            pass
    def save_profile(self):
        try:
            PROFILE_FILE.write_text(json.dumps({"cube":self.custom_cube_path,
                                                 "background":self.video_path},indent=2),encoding="utf-8")
        except OSError:
            pass
    def pick_file(self,title,filetypes):
        try:
            import tkinter as tk
            from tkinter import filedialog
            root=tk.Tk();root.withdraw();root.attributes("-topmost",True)
            path=filedialog.askopenfilename(title=title,filetypes=filetypes)
            root.destroy();return path
        except Exception:
            return ""
    def choose_cube_picture(self):
        path=self.pick_file("Choose your cube picture",[("Pictures","*.png *.jpg *.jpeg *.webp"),("All files","*.*")])
        if path:
            try:self.set_cube_picture(path)
            except (OSError,pygame.error,ValueError):pass
    def set_cube_picture(self,path,save=True):
        image=pygame.image.load(path).convert_alpha(); side=min(image.get_size())
        crop=pygame.Rect((image.get_width()-side)//2,(image.get_height()-side)//2,side,side)
        self.custom_cube=pygame.transform.smoothscale(image.subsurface(crop).copy(),(32,32))
        self.custom_cube_path=str(Path(path).resolve())
        if save:self.save_profile()
    def choose_video_background(self):
        path=self.pick_file("Choose an animated background",[("Animated GIF","*.gif"),("All files","*.*")])
        if path:
            try:self.set_video_background(path)
            except (OSError,pygame.error,ValueError,RuntimeError):pass
    def set_video_background(self,path,save=True):
        if Image is None:raise RuntimeError("Pillow is required for animated backgrounds")
        frames=[];durations=[]
        with Image.open(path) as animation:
            for source in list(ImageSequence.Iterator(animation))[:120]:
                frame=source.convert("RGBA")
                surface=pygame.image.frombytes(frame.tobytes(),frame.size,"RGBA")
                frames.append(pygame.transform.smoothscale(surface,(W//2,H//2)))
                durations.append(max(.025,float(source.info.get("duration",80))/1000))
        if not frames:raise ValueError("The animation contains no frames")
        self.video_frames,self.video_durations=frames,durations
        self.video_index=0;self.video_clock=0.;self.video_path=str(Path(path).resolve())
        if save:self.save_profile()
    def clear_custom_media(self):
        self.custom_cube=None;self.custom_cube_path="";self.video_frames=[];self.video_durations=[]
        self.video_path="";self.save_profile()
    def reset(self):
        self.y=GROUND-46; self.vy=0.; self.angle=0.; self.grounded=True; self.time=0.; self.timer=1.5
        self.hazards=[]; self.trail=[]; self.flames=[]; self.dead=.0; self.flash=0.
        self.visual=random_theme(STAGES[self.stage]);self.track_scroll=0.;self.y=self.track_y(228)-46
    def start(self,n):
        self.stage=n; self.choice=n; self.attempt+=1; self.reset(); self.state="play"
    @property
    def player_rect(self): return pygame.Rect(212,int(self.y)+7,32,32)
    def jump(self):
        if self.state=="play" and self.grounded:
            self.vy=-650; self.grounded=False
            if self.audio:self.sounds["jump"].play()
            for _ in range(14): self.particles.append([228,self.track_y(228)-5,random.uniform(-130,30),random.uniform(-130,-25),.5,self.visual.glow,random.randint(3,7)])
    def spawn(self):
        st=STAGES[self.stage]; kinds=["spike","spike","block","double"]+(["fire","fire"] if st.fire else [])
        kind=random.choice(kinds); x=W+60; self.hazards.append(Hazard(x,kind))
        if self.stage>=3 and random.random()<.28: self.hazards.append(Hazard(x+145,"spike" if kind!="spike" else "block"))
        if self.stage>=6 and random.random()<.16: self.hazards.append(Hazard(x+265,"orb"))
        self.timer=st.gap*random.uniform(.9,1.3)
    def track_y(self,x):
        """Height of the smooth scrolling course at a screen x-coordinate."""
        world=self.track_scroll+x
        segment=360.;index=int(world//segment);phase=(world%segment)/segment
        levels=(0,-62,-24,-92,-38,12,-70,-12)
        a=levels[index%len(levels)];b=levels[(index+1)%len(levels)]
        ease=phase*phase*(3-2*phase)
        stage_num=self.stage if self.state!="menu" else self.choice
        stage_scale=.55+stage_num*.055
        rolling=math.sin(world/145+stage_num*.7)*13+math.sin(world/310)*10
        return max(365,min(565,GROUND+(a+(b-a)*ease+rolling)*stage_scale))
    def explode(self):
        if self.state!="play": return
        self.state="dead"; self.dead=1.; self.flash=.42; st=self.visual
        if self.audio:self.sounds["boom"].play()
        for _ in range(90):
            a=random.random()*math.tau; v=random.uniform(90,560)
            color=random.choice((st.accent,st.glow,WHITE,(255,55,18),(255,190,28)))
            self.particles.append([228,self.y+23,math.cos(a)*v,math.sin(a)*v,random.uniform(.5,1.25),color,random.randint(3,11)])
    def update(self,dt):
        st=STAGES[self.stage]; self.offset=(self.offset+st.speed*dt*.22)%180
        if self.state=="play":
            self.time+=dt; self.timer-=dt; self.track_scroll+=st.speed*dt
            if self.timer<=0:self.spawn()
            self.vy+=1720*dt;self.y+=self.vy*dt;self.grounded=False
            player_ground=self.track_y(228)
            if self.y>=player_ground-46:self.y=player_ground-46;self.vy=0;self.grounded=True;self.angle=round(self.angle/90)*90
            else:self.angle=(self.angle+390*dt)%360
            self.trail.append([210,self.y+23,.42]);self.trail=self.trail[-18:]
            for _ in range(2):
                self.flames.append([204+random.uniform(-4,3),self.y+23+random.uniform(-9,9),
                                    random.uniform(-180,-90),random.uniform(-35,35),random.uniform(.18,.42),
                                    random.choice(((255,45,15),(255,130,20),(255,235,75)))])
            for h in self.hazards[:]:
                h.update(dt,st.speed);h.ground_y=self.track_y(h.x+h.w/2)
                if h.x < -120:self.hazards.remove(h)
                elif h.rect.colliderect(self.player_rect):
                    if h.kind=="orb" and self.vy>-150:
                        self.vy=-760;self.grounded=False;self.hazards.remove(h)
                        if self.audio:self.sounds["orb"].play()
                    else:self.explode()
            if self.time>=60:
                self.unlocked=max(self.unlocked,min(10,self.stage+2))
                self.state="clear" if self.stage<9 else "victory"
                if self.audio:self.sounds["clear"].play()
        elif self.state=="dead":
            self.dead-=dt
            if self.dead<=0:self.start(self.stage)
        for p in self.particles[:]:
            p[0]+=p[2]*dt;p[1]+=p[3]*dt;p[3]+=420*dt;p[4]-=dt
            if p[4]<=0:self.particles.remove(p)
        for f in self.flames[:]:
            f[0]+=f[2]*dt;f[1]+=f[3]*dt;f[4]-=dt
            if f[4]<=0:self.flames.remove(f)
        for t in self.trail:t[0]-=st.speed*dt;t[2]-=dt
        self.trail=[t for t in self.trail if t[2]>0];self.flash=max(0,self.flash-dt)
    def scenery(self,st):
        """Draw stage-specific animated structures, hills, oceans, and vehicles."""
        stage=self.stage if self.state!="menu" else self.choice
        now=pygame.time.get_ticks()/1000
        scene=stage%4
        if scene==0:  # Neon city structures
            for i,x in enumerate(range(-30,W+100,105)):
                height=90+(i*37+stage*19)%155;px=x-int(self.offset*.55)%105
                color=mix(st.sky,st.accent,.28+(i%3)*.08)
                pygame.draw.rect(self.screen,color,(px,GROUND-height,78,height))
                pygame.draw.rect(self.screen,st.glow,(px+8,GROUND-height+10,62,5))
                for wy in range(GROUND-height+25,GROUND-15,22):
                    for wx in range(px+10,px+65,18):
                        if (wx+wy+i)%3:pygame.draw.rect(self.screen,mix(st.glow,WHITE,.25),(wx,wy,7,9),border_radius=2)
                if i%3==0:pygame.draw.line(self.screen,st.accent,(px+39,GROUND-height),(px+39,GROUND-height-38),3)
        elif scene==1:  # Ocean, waves, islands, and boats
            horizon=365
            pygame.draw.rect(self.screen,mix(st.sky,(20,135,210),.62),(0,horizon,W,GROUND-horizon))
            for row in range(5):
                y=horizon+18+row*30
                points=[]
                for x in range(-20,W+25,20):
                    points.append((x,y+int(math.sin(x*.025+now*2.2+row)*7)))
                pygame.draw.lines(self.screen,mix(st.glow,WHITE,.22),False,points,3)
            for i in range(3):
                bx=(W+180-(now*(35+i*13)+i*370)%(W+360))-120
                by=horizon+48+i*35
                pygame.draw.polygon(self.screen,INK,[(bx,by),(bx+72,by),(bx+58,by+22),(bx+12,by+22)])
                pygame.draw.polygon(self.screen,st.accent,[(bx+30,by),(bx+30,by-35),(bx+60,by)])
                pygame.draw.line(self.screen,WHITE,(bx+30,by-37),(bx+30,by),3)
        elif scene==2:  # Rolling hills and wind turbines
            for layer in range(3):
                color=mix(st.ground,st.glow,.12+layer*.1);base=GROUND-15-layer*42
                points=[(-80,GROUND)]
                for x in range(-80,W+160,120):
                    y=base-int(35*math.sin((x+self.offset*(layer+1))*.012+layer))
                    points.append((x,y))
                points.extend([(W+80,GROUND),(-80,GROUND)]);pygame.draw.polygon(self.screen,color,points)
            for i in range(4):
                tx=100+i*310-int(self.offset*.18)%310;ty=350+(i%2)*35
                pygame.draw.line(self.screen,WHITE,(tx,ty),(tx,GROUND-35),5)
                for blade in range(3):
                    a=now*1.7+blade*math.tau/3
                    pygame.draw.line(self.screen,st.glow,(tx,ty),(tx+int(math.cos(a)*45),ty+int(math.sin(a)*45)),6)
                pygame.draw.circle(self.screen,st.accent,(tx,ty),8)
        else:  # Animated hover-vehicle highway
            pygame.draw.line(self.screen,mix(st.glow,WHITE,.35),(0,385),(W,385),5)
            pygame.draw.line(self.screen,mix(st.accent,WHITE,.25),(0,445),(W,445),4)
            for lane in range(2):
                for i in range(4):
                    direction=1 if lane==0 else -1
                    vx=(i*320+direction*now*(90+stage*7))%(W+260)-130
                    if direction<0:vx=W-vx
                    vy=350+lane*65
                    pygame.draw.ellipse(self.screen,INK,(vx,vy,105,34))
                    pygame.draw.ellipse(self.screen,st.accent if i%2 else st.glow,(vx+5,vy+4,95,24))
                    pygame.draw.rect(self.screen,mix(st.sky,WHITE,.45),(vx+30,vy-5,45,15),border_radius=8)
                    pygame.draw.circle(self.screen,WHITE,(int(vx+18),vy+31),4)
                    pygame.draw.circle(self.screen,WHITE,(int(vx+87),vy+31),4)
    def background(self):
        st=self.visual if self.state!="menu" else self.themes[self.choice];self.screen.fill(st.sky)
        if self.video_frames:
            self.video_clock+=self.clock.get_time()/1000
            while self.video_clock>=self.video_durations[self.video_index]:
                self.video_clock-=self.video_durations[self.video_index]
                self.video_index=(self.video_index+1)%len(self.video_frames)
            frame=pygame.transform.smoothscale(self.video_frames[self.video_index],(W,H))
            self.screen.blit(frame,(0,0))
            tint=pygame.Surface((W,H),pygame.SRCALPHA);tint.fill((*st.sky,105));self.screen.blit(tint,(0,0))
        for row in range(3):
            base=380+row*48;spacing=150+row*30;off=int(self.offset*(row+1)*.32);pts=[(-100,GROUND)]
            for x in range(-100,W+220,spacing):pts.extend([(x-off,base),(x+spacing//2-off,base-80+row*15)])
            pts.append((W+150,GROUND));pygame.draw.polygon(self.screen,mix(st.sky,st.ground,.35+row*.18),pts)
        self.scenery(st)
        for x in range(-100,W+200,180):
            px=x-int(self.offset);pygame.draw.circle(self.screen,mix(st.sky,st.glow,.28),(px,170),54,5)
            pygame.draw.line(self.screen,mix(st.sky,st.glow,.35),(px,116),(px,GROUND),3)
        course=[(x,int(self.track_y(x))) for x in range(-20,W+41,20)]
        pygame.draw.polygon(self.screen,st.ground,course+[(W+40,H),(-20,H)])
        pygame.draw.lines(self.screen,INK,False,[(x,y-3) for x,y in course],10)
        pygame.draw.lines(self.screen,WHITE,False,course,4)
        pygame.draw.lines(self.screen,st.accent,False,[(x,y+8) for x,y in course],5)
        off=int(self.offset*2)%64
        for x in range(-64,W+64,64):
            px=x-off;top=int(self.track_y(px))+12
            pygame.draw.line(self.screen,mix(st.ground,st.glow,.38),(px,top),(px-70,H),2)
        for y in range(575,H,25):pygame.draw.line(self.screen,mix(st.ground,st.accent,.3),(0,y),(W,y),2)
    def player(self):
        st=self.visual
        for x,y,vx,vy,life,color in self.flames:
            radius=max(2,int(13*life/.42))
            pygame.draw.circle(self.screen,color,(int(x),int(y)),radius)
        for x,y,life in self.trail:
            z=max(2,int(18*life/.42));pygame.draw.rect(self.screen,st.glow,(int(x),int(y-z/2),z,z),border_radius=3)
        cube=pygame.Surface((54,54),pygame.SRCALPHA);pygame.draw.rect(cube,INK,(2,2,50,50),border_radius=7)
        pygame.draw.rect(cube,st.accent,(6,6,42,42),border_radius=5);pygame.draw.rect(cube,st.glow,(13,13,28,28),5,border_radius=3)
        if self.custom_cube:
            cube.blit(self.custom_cube,(11,11));pygame.draw.rect(cube,WHITE,(10,10,34,34),2,border_radius=4)
        else:
            pygame.draw.rect(cube,WHITE,(17,18,7,9));pygame.draw.rect(cube,WHITE,(31,18,7,9));pygame.draw.rect(cube,INK,(18,34,20,5),border_radius=2)
        rot=pygame.transform.rotate(cube,-self.angle);self.screen.blit(rot,rot.get_rect(center=(228,int(self.y)+23)))
    def hud(self):
        st=self.visual;p=min(1,self.time/60)
        pygame.draw.rect(self.screen,INK,(225,22,650,24),border_radius=12);pygame.draw.rect(self.screen,st.accent,(230,27,int(640*p),14),border_radius=7)
        self.screen.blit(self.small.render(f"STAGE {self.stage+1}/10  {st.name.upper()}",True,WHITE),(18,24))
        self.screen.blit(self.small.render(f"{int(p*100):02}%",True,WHITE),(890,26));self.screen.blit(self.small.render(f"ATTEMPT {self.attempt}",True,WHITE),(18,57))
        self.screen.blit(self.small.render("AUDIO ON" if self.audio else "AUDIO OFF",True,st.glow),(965,57))
    def menu(self):
        self.background();veil=pygame.Surface((W,H),pygame.SRCALPHA);veil.fill((5,7,20,150));self.screen.blit(veil,(0,0));st=self.themes[self.choice]
        label(self.screen,self.big,"PRISM RUSH",st.accent,(W//2,125));label(self.screen,self.title,"TEN STAGE DASH",WHITE,(W//2,185))
        pygame.draw.rect(self.screen,INK,(310,245,480,90),border_radius=16);label(self.screen,self.title,f"{self.choice+1:02}. {st.name}",st.glow,(W//2,275),False)
        label(self.screen,self.small,"UNLOCKED" if self.choice<self.unlocked else "LOCKED",WHITE,(W//2,315),False)
        label(self.screen,self.font,"< LEFT / RIGHT >  SELECT STAGE",WHITE,(W//2,385),False);label(self.screen,self.font,"ENTER TO PLAY",st.accent,(W//2,430),False)
        label(self.screen,self.small,"C = CUBE PICTURE     B = ANIMATED BACKGROUND     X = RESET MEDIA",WHITE,(W//2,485),False)
        media=f"CUBE: {'CUSTOM' if self.custom_cube else 'DEFAULT'}   •   BACKGROUND: {'ANIMATED GIF' if self.video_frames else 'NEON MOTION'}"
        label(self.screen,self.small,media,st.glow,(W//2,520),False)
        label(self.screen,self.small,"SPACE/UP/CLICK = JUMP   P = PAUSE   M = AUDIO   ESC = MENU",WHITE,(W//2,555),False)
        label(self.screen,self.small,"Survive each colorful 60-second stage!",st.glow,(W//2,590),False)
    def overlay(self,head,sub,color):
        v=pygame.Surface((W,H),pygame.SRCALPHA);v.fill((4,6,18,190));self.screen.blit(v,(0,0))
        label(self.screen,self.big,head,color,(W//2,265));label(self.screen,self.font,sub,WHITE,(W//2,345),False)
    def draw(self):
        if self.state=="menu":self.menu();return
        self.background();st=self.visual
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
            if e.key==pygame.K_c and self.state=="menu":
                self.choose_cube_picture()
            elif e.key==pygame.K_b and self.state=="menu":
                self.choose_video_background()
            elif e.key==pygame.K_x and self.state=="menu":
                self.clear_custom_media()
            elif e.key==pygame.K_m and self.sounds:
                self.audio=not self.audio
                if self.audio:self.sounds["music"].play(loops=-1)
                else:pygame.mixer.stop()
            elif e.key==pygame.K_ESCAPE:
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
