"""Neon Apex: ten-stage sprite-based arcade racing."""
import math, random
from pathlib import Path
from dataclasses import dataclass
import pygame
W,H,FPS=1000,700,60; L,R,LANES=205,795,4; LW=(R-L)/LANES
WHITE=(245,248,255); INK=(7,9,17); CYAN=(35,225,255); RED=(255,69,88); GOLD=(255,211,61); GREEN=(75,235,143)
NAMES=["Crimson Veloce","Azure Phantom","Golden Thunder","Emerald Rally","Pearl Spectre"]
@dataclass(frozen=True)
class Stage: name:str; goal:int; speed:float; cars:float; hazards:float; grass:tuple; road:tuple
@dataclass(frozen=True)
class Difficulty:
 speed:float; traffic_interval:float; hazard_interval:float
 rival_min:float; rival_max:float; max_rivals:int; score_multiplier:float

def difficulty_for(stage_index):
 """Return smoothly scaled gameplay values for a zero-based stage index."""
 if not 0 <= stage_index < len(STAGES):raise ValueError("stage index must be between 0 and 9")
 stage=STAGES[stage_index];progress=stage_index/(len(STAGES)-1);curve=progress**1.15
 return Difficulty(stage.speed*(1+.08*curve),max(.42,stage.cars*(1-.12*curve)),max(1.05,stage.hazards*(1-.10*curve)),1.5+1.1*curve,5.2+2.8*curve,4+int(curve*4),1+curve)
STAGES=[Stage("Rookie Run",900,7,1.25,2.8,(72,126,86),(45,49,58)),Stage("Coastal Chase",1100,7.6,1.15,2.6,(70,122,146),(48,51,62)),Stage("Sunset Sprint",1300,8.1,1.05,2.45,(143,82,75),(52,49,62)),Stage("Night Shift",1500,8.7,.98,2.3,(30,42,75),(37,39,50)),Stage("Desert Dash",1700,9.3,.9,2.15,(151,122,67),(58,51,48)),Stage("Rain Circuit",1900,9.8,.83,2,(42,72,83),(38,44,52)),Stage("Mountain Rush",2100,10.4,.76,1.85,(62,91,70),(42,44,49)),Stage("Neon Highway",2350,11,.7,1.7,(45,25,70),(35,34,48)),Stage("Thunder Road",2600,11.6,.64,1.55,(32,48,55),(35,38,44)),Stage("Apex Finale",3000,12.3,.58,1.42,(70,29,50),(32,32,42))]
def label(s,f,msg,c,p,shadow=True):
 im=f.render(msg,True,c);q=im.get_rect(center=p)
 if shadow:s.blit(f.render(msg,True,INK),q.move(3,3))
 s.blit(im,q)
def lx(n):return L+n*LW+(LW-58)/2
def load_cars():
 sheet=pygame.image.load(str(Path(__file__).parent/'assets'/'cars.png')).convert_alpha();sw,sh=sheet.get_size();out=[]
 for i in range(5):
  x=i*sw//5; cell=sheet.subsurface((x,0,(i+1)*sw//5-x,sh)).copy();box=cell.get_bounding_rect(min_alpha=20);cell=cell.subsurface(box).copy();out.append(pygame.transform.smoothscale(cell,(58,104)))
 return out
def load_obstacles():
 sheet=pygame.image.load(str(Path(__file__).parent/'assets'/'obstacles.png')).convert_alpha();sw,sh=sheet.get_size();out=[]
 for i in range(4):
  x=i*sw//4;cell=sheet.subsurface((x,0,(i+1)*sw//4-x,sh)).copy();box=cell.get_bounding_rect(min_alpha=20);cell=cell.subsurface(box).copy();out.append(pygame.transform.smoothscale(cell,(58,58)))
 return out
class Car:
 def __init__(self,lane,y,model,speed=0,player=False):self.x=float(lx(lane));self.y=float(y);self.lane=lane;self.model=model;self.speed=speed;self.player=player
 @property
 def rect(self):return pygame.Rect(int(self.x+8),int(self.y+5),42,94)
 def draw(self,s,sprites):
  s.blit(sprites[self.model],(int(self.x),int(self.y)))
  if self.player:pygame.draw.rect(s,CYAN,(int(self.x-3),int(self.y-3),64,110),2,border_radius=15)
class Hazard:
 def __init__(self,lane):self.x=lx(lane)+5;self.y=-60.;self.kind=random.randrange(4)
 @property
 def rect(self):return pygame.Rect(int(self.x),int(self.y),48,48)
 def draw(self,s,sprites):
  s.blit(sprites[self.kind],(int(self.x-5),int(self.y-5)))
class Game:
 def __init__(self):
  pygame.init();pygame.display.set_caption("Neon Apex - 10 Stage Racing");self.screen=pygame.display.set_mode((W,H));self.clock=pygame.time.Clock();self.sprites=load_cars();self.obstacle_sprites=load_obstacles();self.big=pygame.font.SysFont("arialblack",56);self.title=pygame.font.SysFont("arialblack",32);self.font=pygame.font.SysFont("arial",22,bold=True);self.small=pygame.font.SysFont("consolas",16,bold=True);self.state="menu";self.selected=0;self.stage=0;self.best=1;self.particles=[];self.reset()
 def reset(self):self.player=Car(1,H-145,self.selected,player=True);self.rivals=[];self.blocks=[];self.distance=0.;self.health=100;self.score=0;self.passed=0;self.offset=0.;self.ct=.5;self.ht=2.;self.inv=0.;self.count=3.
 def start(self,n=0):self.stage=n;self.reset();self.state="play"
 def spawn(self):
  d=difficulty_for(self.stage)
  if len(self.rivals)>=d.max_rivals:return
  free=[i for i in range(LANES) if all(not(c.lane==i and c.y<170) for c in self.rivals)]
  if free:self.rivals.append(Car(random.choice(free),-115,random.choice([i for i in range(5) if i!=self.selected]),random.uniform(d.rival_min,d.rival_max)))
 def crash(self,q):
  if self.inv:return
  self.health-=25;self.inv=1.5;self.score=max(0,self.score-150)
  for _ in range(20):self.particles.append([q.centerx,q.centery,random.uniform(-5,5),random.uniform(-5,3),random.uniform(.3,.8),random.choice((RED,GOLD,WHITE))])
  if self.health<=0:self.state="dead"
 def update(self,dt):
  if self.count>0:self.count-=dt;return
  st=STAGES[self.stage];d=difficulty_for(self.stage);k=pygame.key.get_pressed();turn=330*dt
  if k[pygame.K_LEFT]or k[pygame.K_a]:self.player.x-=turn
  if k[pygame.K_RIGHT]or k[pygame.K_d]:self.player.x+=turn
  self.player.x=max(L+8,min(R-66,self.player.x));self.offset=(self.offset+d.speed*12*dt)%80;self.distance+=d.speed*5.7*dt;self.score+=int(d.speed*dt*6*d.score_multiplier);self.inv=max(0,self.inv-dt);self.ct-=dt;self.ht-=dt
  if self.ct<=0:self.spawn();self.ct=d.traffic_interval*random.uniform(.72,1.25)
  if self.ht<=0:
   busy={c.lane for c in self.rivals if c.y<160};free=[i for i in range(LANES) if i not in busy]
   if free:self.blocks.append(Hazard(random.choice(free)))
   self.ht=d.hazard_interval*random.uniform(.8,1.25)
  for c in self.rivals[:]:
   c.y+=max(2.5,d.speed+4.5-c.speed)*11.25*dt
   if c.rect.colliderect(self.player.rect):self.crash(c.rect)
   if c.y>H+110:self.rivals.remove(c);self.passed+=1;self.score+=100
  for b in self.blocks[:]:
   b.y+=d.speed*13*dt
   if b.rect.colliderect(self.player.rect):self.crash(b.rect)
   if b.y>H+70:self.blocks.remove(b)
  for p in self.particles[:]:
   p[0]+=p[2];p[1]+=p[3];p[3]+=.18;p[4]-=dt
   if p[4]<=0:self.particles.remove(p)
  if self.distance>=st.goal:self.best=max(self.best,min(10,self.stage+2));self.state="victory" if self.stage==9 else "clear"
 def world(self):
  st=STAGES[self.stage];self.screen.fill(st.grass);pygame.draw.rect(self.screen,(205,205,195),(L-14,0,R-L+28,H));pygame.draw.rect(self.screen,st.road,(L,0,R-L,H))
  for side in (L-13,R+1):
   for y in range(-40,H+40,40):pygame.draw.rect(self.screen,RED if((y+int(self.offset))//40)%2 else WHITE,(side,(y+int(self.offset))%760-40,13,40))
  for lane in range(1,LANES):
   x=int(L+lane*LW)
   for y in range(-80,H+80,80):pygame.draw.rect(self.screen,(205,207,205),(x-3,(y+int(self.offset))%800-80,6,42),border_radius=3)
  for b in self.blocks:b.draw(self.screen,self.obstacle_sprites)
  for c in self.rivals:c.draw(self.screen,self.sprites)
  if not(self.inv and int(self.inv*12)%2):self.player.draw(self.screen,self.sprites)
  for p in self.particles:pygame.draw.circle(self.screen,p[5],(int(p[0]),int(p[1])),max(1,int(p[4]*6)))
  self.hud()
 def hud(self):
  st=STAGES[self.stage];p=min(1,self.distance/st.goal);v=pygame.Surface((190,195),pygame.SRCALPHA);v.fill((5,8,16,215));self.screen.blit(v,(8,12));self.screen.blit(self.font.render(f"STAGE {self.stage+1}/10",True,CYAN),(20,22));self.screen.blit(self.small.render(st.name.upper(),True,WHITE),(20,55));self.screen.blit(self.small.render(f"SCORE  {self.score:06}",True,WHITE),(20,88));self.screen.blit(self.small.render(f"PASSED {self.passed:03}",True,WHITE),(20,116));pygame.draw.rect(self.screen,(40,45,55),(20,150,165,15),border_radius=7);pygame.draw.rect(self.screen,GREEN if self.health>50 else RED,(20,150,int(165*self.health/100),15),border_radius=7);self.screen.blit(self.small.render("CAR HEALTH",True,WHITE),(20,174));pygame.draw.rect(self.screen,INK,(R+23,35,160,23),border_radius=11);pygame.draw.rect(self.screen,CYAN,(R+23,35,int(160*p),23),border_radius=11);label(self.screen,self.small,f"{int(p*100):3}%",WHITE,(R+103,47),False);label(self.screen,self.title,f"{int(difficulty_for(self.stage).speed*18)}",WHITE,(890,615));label(self.screen,self.small,"MPH",CYAN,(890,651),False)
  if self.count>0:label(self.screen,self.big,str(max(1,math.ceil(self.count))) if self.count>.45 else "GO!",GOLD,(W//2,H//2))
 def garage(self):
  self.screen.fill((10,14,25));pygame.draw.circle(self.screen,(20,45,61),(W//2,350),300);label(self.screen,self.big,"NEON APEX",CYAN,(W//2,75));label(self.screen,self.font,"CHOOSE YOUR CAR",WHITE,(W//2,125),False)
  for i,car in enumerate(self.sprites):
   z=1.45 if i==self.selected else .92;im=pygame.transform.smoothscale(car,(int(58*z),int(104*z)));x=175+i*163;q=im.get_rect(center=(x,295));self.screen.blit(im,q)
   if i==self.selected:pygame.draw.rect(self.screen,CYAN,q.inflate(24,24),3,border_radius=18)
  label(self.screen,self.title,NAMES[self.selected],GOLD,(W//2,435));label(self.screen,self.small,"<  LEFT / RIGHT TO BROWSE  >",WHITE,(W//2,495),False);pygame.draw.rect(self.screen,CYAN,(350,535,300,58),border_radius=12);label(self.screen,self.font,"ENTER TO RACE",INK,(W//2,564),False);label(self.screen,self.small,"A / D ALSO SELECT  •  ESC TO QUIT",(185,198,215),(W//2,625),False)
 def overlay(self,a,b,c):v=pygame.Surface((W,H),pygame.SRCALPHA);v.fill((4,6,15,205));self.screen.blit(v,(0,0));label(self.screen,self.big,a,c,(W//2,250));label(self.screen,self.font,b,WHITE,(W//2,330),False)
 def event(self,e):
  if e.type==pygame.QUIT:return False
  if e.type==pygame.KEYDOWN:
   if e.key==pygame.K_ESCAPE:
    if self.state=="menu":return False
    self.state="menu"
   elif self.state=="menu":
    if e.key in (pygame.K_LEFT,pygame.K_a):self.selected=(self.selected-1)%5
    elif e.key in (pygame.K_RIGHT,pygame.K_d):self.selected=(self.selected+1)%5
    elif e.key in (pygame.K_RETURN,pygame.K_SPACE):self.start()
   elif self.state=="play" and e.key==pygame.K_p:self.state="paused"
   elif self.state=="paused" and e.key==pygame.K_p:self.state="play"
   elif self.state=="dead" and e.key in (pygame.K_r,pygame.K_RETURN):self.start(self.stage)
   elif self.state=="clear" and e.key in (pygame.K_RETURN,pygame.K_SPACE):self.start(self.stage+1)
   elif self.state=="victory" and e.key in (pygame.K_RETURN,pygame.K_SPACE):self.state="menu"
  return True
 def run(self):
  run=True
  while run:
   dt=min(self.clock.tick(FPS)/1000,.04)
   for e in pygame.event.get():run=self.event(e) and run
   if self.state=="play":self.update(dt)
   if self.state=="menu":self.garage()
   else:
    self.world()
    if self.state=="paused":self.overlay("PAUSED","Press P to continue",GOLD)
    elif self.state=="dead":self.overlay("WRECKED!","Press R to retry",RED)
    elif self.state=="clear":self.overlay("STAGE CLEAR!","Press ENTER for the next race",GREEN)
    elif self.state=="victory":self.overlay("APEX CHAMPION!","All 10 stages conquered — press ENTER",GOLD)
   pygame.display.flip()
  pygame.quit()
if __name__=="__main__":Game().run()






