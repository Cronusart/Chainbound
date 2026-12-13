"""Pixel-locked UV packing and reference texture compiler. Positions are in binding ticks."""
from pathlib import Path
import json, math, struct, zlib
P=Path(__file__).with_name('resurrect64.hex').read_text().split()
assert len(set(P))==64
# leather, hardware, ribbon, inlay: darkest to lightest, all palette indices.
ramps={
 'Tome':((0,49,19,54,55),(24,21,23,63,9),(35,39,41,42,43),28),
 'Field':((0,35,36,37,38),(24,20,22,23,63),(10,21,22,23,28),32),
 'Oak':((0,10,20,21,22),(24,20,21,23,63),(35,29,30,31,32),28),
 'Star':((0,44,45,46,52),(44,45,51,52,53),(39,40,41,42,43),43),
 'Iron':((0,34,35,2,7),(0,2,6,7,8),(10,14,15,12,13),18),
 'Tide':((0,35,39,40,41),(35,36,37,38,8),(10,20,12,13,63),43),
 'Silk':((0,49,55,56,57),(10,21,22,23,63),(49,54,56,57,53),63),
 'Ember':((0,49,10,20,12),(49,10,21,22,23),(10,14,15,12,13),18)}
stitch={'Tome':'hinge','Field':'perimeter','Silk':'perimeter','Tide':'hinge'}
def colors(stem):
 l,m,t,g=ramps[stem]
 return [P[k] for k in [0,l[1],l[1],m[3],63,4,63,63,3,8,t[2],l[3],
 m[1],m[2],m[3],g,l[2],m[2],m[1],m[3],l[1],m[2],0,m[4],
 t[2],l[3],t[1],m[2],g,t[2],t[3],m[2],m[1],m[2],m[4],l[3],l[1],m[2],t[2],g]]
def chunk(kind,data):
 return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data))
def png(pixels):
 palette=[bytes.fromhex(c) for c in P]
 raw=b''.join(b'\0'+b''.join(palette[i] for i in row) for row in pixels)
 return (b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',1024,1024,8,2,0,0,0))+
         chunk(b'sRGB',b'\0')+chunk(b'IDAT',zlib.compress(raw,9))+chunk(b'IEND',b''))
class Sheet:
 def __init__(self,stem,W,H,D,labels):
  self.stem=stem
  self.labels=labels
  self.group=None
  self.patches={}
  self.pixels=[bytearray(1024) for _ in range(1024)]
  self.layout=[]
  self.shelves=[]
  self.bases={'Front':(8,8,W*4,H*4),'Back':(432,8,W*4,H*4),'Spine':(856,8,D*4,H*4)}
  for name,(x,y,w,h) in self.bases.items():
   self.layout.append(dict(name=name,x=x,y=y,w=w,h=h,density=4,bleed=8))
   self.cover(name,x,y,w,h)
 def cover(self,name,x,y,w,h):
  l,m,t,g=ramps[self.stem]
  for j in range(h):
   for i in range(w):
    a,b=i//4,j//4
    edge=min(a,b,(w-1-i)//4,(h-1-j)//4)
    c=l[2]
    if edge<1:c=l[0]
    elif edge==1:c=l[3] if i<8 or j<8 else l[1]
    elif edge==2:c=l[1]
    elif name=='Spine':
     if (a+int(math.sin(b*.18)))%7==0 and b%19<12:c=l[1]
     if a%11==2 and b%15<8:c=l[3]
    elif edge<=7 and (a*11+b*23)%89<3:c=l[3]
    if name=='Front':
     mode=stitch.get(self.stem,'none')
     if mode=='hinge' and 28<=i<36 and 72<=j<h-72:
      if j%24<14:c=m[3] if i<32 else l[1]
     if mode=='perimeter':
      # Four runs with reinforced diagonal turns.
      dx=min(i,w-1-i);dy=min(j,h-1-j)
      if dx>=32 and dy>=24:
       run=min(dx-32,dy-24)
       if run<6 and (i if dy-24<dx-32 else j)%20<13:c=m[3] if run<4 else l[1]
       if dx<41 and dy<33:c=m[3] if (dx+dy)%12<7 else l[1]
    self.pixels[y+j][x+i]=c
 def alloc(self,w,h):
  for row in self.shelves:
   if h<=row[2] and row[0]+w+4<=1024:
    x=row[0];row[0]+=w+4;return x+2,row[1]+2
  y=max([512]+[r[1]+r[2]+4 for r in self.shelves])
  if y+h+4>1024 or w+4>1024:raise ValueError((self.stem,w,h,y))
  self.shelves.append([w+4,y,h])
  return 2,y+2
 def project(self,points,slot):
  xs,ys,zs=zip(*points)
  if isinstance(slot,str):
   x,y,w,h=self.bases[slot.capitalize()]
   return [(x+{'front':a*4,'back':w-a*4,'spine':d*4}[slot],y+h//2-b*4) for a,b,d in points]
  # Preserve a whole relief's XY outline across its constituent raised pieces.
  if len(set(zs))==1:
   plane='face' if self.group and zs[0]>=self.group[1] else 'reverse'
   coords=[(a,-b) for a,b,d in points]
  elif len(set(ys))==1:
   plane='horizontal';coords=[(a,d) for a,b,d in points]
  elif len(set(xs))==1:
   plane='vertical';coords=[(d,-b) for a,b,d in points]
  else:
   plane='bevel';coords=[(math.hypot(a-xs[0],b-ys[0]),d) for a,b,d in points]
  u,v=zip(*coords)
  w=max(u)-min(u);h=max(v)-min(v)
  if plane=='face':
   name=self.group[0]
  else:
   name=self.labels[slot]+' / '+plane+' '+str(w)+'x'+str(h)
  if name not in self.patches:self.patches[name]=[]
  # Shared repeated surfaces are translated, never resized.
  if plane!='face':coords=[(a-min(u),b-min(v)) for a,b in coords]
  result=[]
  self.patches[name].append((coords,slot,result))
  return result
 def finish(self):
  entries=[]
  for name,parts in self.patches.items():
   xs,ys=zip(*(pt for coords,_,_ in parts for pt in coords))
   w,h=max(xs)-min(xs),max(ys)-min(ys)
   density=4 if "/" not in name else (2 if max(w,h)<=42 or name.startswith(("Head ", "Tail ", "Fore-edge ")) else 1)
   entries.append((name,parts,min(xs),min(ys),round(w*density),round(h*density),density))
  for name,parts,x0,y0,w,h,k in sorted(entries,key=lambda p:(-p[5],-p[4],p[0])):
   x,y=self.alloc(w,h)
   self.layout.append(dict(name=name,x=x,y=y,w=w,h=h,density=k,bleed=2))
   for coords,slot,out in parts:
    out.extend([(x+round((a-x0)*k),y+round((b-y0)*k)) for a,b in coords])
    xx,yy=zip(*out)
    self.paint(name,slot,min(xx),min(yy),max(xx)-min(xx),max(yy)-min(yy),x,y,w,h,k)
  for r in self.layout:
   x,y,w,h,b=[r[t] for t in ('x','y','w','h','bleed')]
   for j in range(-b,h+b):
    row=self.pixels[y+j];ref=self.pixels[y+max(0,min(j,h-1))]
    if j<0 or j>=h:row[x:x+w]=ref[x:x+w]
    row[x-b:x]=bytes([row[x]])*b
    row[x+w:x+w+b]=bytes([row[x+w-1]])*b
 def paint(self,name,slot,x,y,w,h,X,Y,W,H,k):
  l,m,t,g=ramps[self.stem]
  base=P.index(colors(self.stem)[slot])
  for j in range(h):
   for i in range(w):
    a,b=x+i-X,y+j-Y
    edge=min(i,j,w-i-1,h-j-1)
    c=base
    if slot in (4,5,6,7,8,9):
     across,along=(b,a) if slot!=6 else (a,b)
     if slot in (4,5,6):
      c=[63,63,4,63,63,8,4,63,63,63,4,8][across//2%12]
      if (along//3+across*3)%37<3:c=3
    elif slot in (24,25,26,27,29,30):
     ramp=l if slot==25 else (m if slot==27 else t)
     c=ramp[1 if i<2 or i>=w-3 else 3 if i<4 or (a//3+b//12)%7==1 else 2]
     if slot in (24,25) and abs(a-W//2)+abs(b-H*2//3) in (7,8,9):c=m[3]
     if slot in (29,30):c=ramp[1+(a//2+b//11)%3]
    elif slot in (13,14,15,17,18,19,21,23,28,31,32,33,34):
     c=m[2]
     if edge<2:c=m[0]
     elif i<4 or j<4:c=m[4]
     elif i>=w-5 or j>=h-5:c=m[1]
     elif (a//2+b//2)%24<3:c=m[3]
     elif (a//2+b//2)%24==6:c=m[1]
     if slot in (15,19,28,34):c=g if edge>1 else m[1]
     if slot==21:
      dx,dy=min(i,w-1-i),min(j,h-1-j)
      if 6<=dx<=10 and 6<=dy<=10:c=m[4] if dx+dy<17 else m[0]
      if abs(abs(i-w//2)+abs(j-h//2)-16)<2:c=m[1]
    elif slot in (1,2,16,20):
     c=l[0] if edge<1 else l[3] if j<3 or i<3 else l[1] if j>=h-3 or i>=w-3 else l[2]
     if slot==20 and min(j,h-j-1) in [5,6] and i%9<5:c=m[3]
    elif slot==22:c=0 if j>1 else m[1]
    elif slot in (38,39):c=g if slot==39 else t[1]
    self.pixels[y+j][x+i]=c
