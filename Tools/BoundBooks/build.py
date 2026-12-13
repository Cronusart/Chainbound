"""Build the eight reference OBJ pairs. Manual replacements: never regenerate over them."""
from pathlib import Path
import hashlib, json, re, sys
from atlas import Sheet, colors, P as palette64, ramps, stitch, png
root=Path(__file__).resolve().parents[2]/'Assets/Resources/BoundTome'
regions=['Edge ink','Board rim','Hinge welt','Binding stitches',
         'Head','Tail','Fore-edge','Endpaper',
         'Paper shadow','Paper glint','Headband','Rim glint',
         'Corner shade','Corner face','Corner highlight','Rivet',
         'Spine rib','Rib cap','Spine inset','Spine fastener',
         'Clasp strap','Clasp plate','Keyhole','Clasp glint',
         'Ribbon A','Ribbon B','Ribbon seam','Tassel cord',
         'Tassel bead','Tassel skirt','Tassel fringe','Bookmark charm',
         'Inlay shadow','Inlay face','Inlay glint','Wear',
         'Frame dark','Frame bright','Corner halo','Corner core']
# name, resource stem, board w/h, block w/h/depth, cut at outer corners,
# bands, corner, closure, hanging trim
specs=[
('Grand Tome','Tome',82,114,78,106,24,0,5,'step','lock','twin'),
('Field Notes','Field',68,94,65,88,10,4,2,'stud','strap','tab'),
('Oak Ledger','Oak',96,108,90,100,28,0,3,'rail','twin','cord'),
('Star Index','Star',78,124,74,116,18,7,4,'star','none','tassel'),
('Iron Vault','Iron',90,116,84,108,36,6,6,'plate','lock','chain'),
('Tide Atlas','Tide',102,96,96,90,20,8,3,'wave','none','twin'),
('Silk Almanac','Silk',72,108,68,100,14,0,0,'petal','ties','tassel'),
('Ember Codex','Ember',86,112,80,104,32,10,4,'flame','claw','ember')]
def write(name,data):
 p=root/name
 p.write_text(data)
 meta=Path(str(p)+'.meta')
 if meta.exists():return
 guid=hashlib.sha256(('chainbound/book/'+name).encode()).hexdigest()[:32]
 if p.suffix=='.obj':
  meta.write_text(re.sub(r'(?m)^guid: .*','guid: '+guid,(root/'TomeBody.obj.meta').read_text()))
 else:meta.write_text('fileFormatVersion: 2\nguid: '+guid+'\nTextScriptImporter:\n  externalObjects: {}\n')
def face(pts,slot):
 jobs.append((pts,sheet.project(pts,slot)))
def finish_part(name,part):
 global vs,ts,faces
 vs,ts,faces={},{},[]
 for pts,uv in part:
  f=[]
  for pos,tex in zip(pts,uv):
   i=vs.setdefault(pos,len(vs)+1)
   j=ts.setdefault(tex,len(ts)+1)
   f.append(f'{i}/{j}')
  faces.append('f '+' '.join(f))
 emit(name)
def stream(x,y,z,w,h,d,slot,wall):
 # Split long flexible fabric into strips with shared positions, continuous UVs.
 for j in range(0,h,3):
  box(x,y+j,z,w,min(3,h-j),d,slot,wall)
def box(x,y,z,w,h,d,top,wall=0,under=None,spine=False,edge=False):
 v=[(x+i*w,y+j*h,z+k*d) for i,j,k in [(0,0,0),(1,0,0),(1,1,0),(0,1,0),(0,0,1),(1,0,1),(1,1,1),(0,1,1)]]
 for side,ids in enumerate([(3,2,1,0),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)]):
  slot=[wall if under is None else under,5 if edge else wall,6 if edge else wall,4 if edge else wall,'spine' if spine else wall,top][side]
  face([v[i] for i in ids],slot)
def slab(z,d,front):
 # Convex octagon split into quads. Side strip at the fore-edge is a trapezoid.
 b=W-cut
 top='front' if front else 1
 base=1 if front else 'back'
 if not cut:
  box(0,-Y,z,W,H,d,top,1,base);return
 # three quads spanning the width, with matched edges
 for lo,hi,a,b in [(-Y,-Y+cut,W-cut,W),(-Y+cut,Y-cut,W,W),(Y-cut,Y,W,W-cut)]:
  v=[(0,lo),(a,lo),(b,hi),(0,hi)]
  face([(x,y,z+d) for x,y in v],top)
  face([(x,y,z) for x,y in reversed(v)],base)
  for k in range(4):
   if (k==0 and lo!=-Y) or (k==2 and hi!=Y):continue
   p,q=v[k],v[(k+1)%4]
   face([(*p,z),(*q,z),(*q,z+d),(*p,z+d)],1)
def bookmark(x,style):
 z=D//2
 if style in ('cord','chain','ember','tassel'):
  sheet.group=("Pendant" if style!="tassel" else "Tassel",z+1)
  stream(x,-Y-11,z,2,17,1,27,0)
  if style=='chain':
   for j in range(3): box(x-1,-Y-4*j-2,z+1,4,2,1,28)
  box(x-2,-Y-12,z+1,6,5,2,28,12)
  if style=='tassel':
   stream(x-3,-Y-20,z,8,7,2,29,26)
   for j in range(4): stream(x-3+2*j,-Y-23+j%2,z+1,1,9,2,30,26)
  else:
   for j,w in enumerate([3,7,9,7,3]):box(x+1-w//2,-Y-22+j*2,z,w,2,2,31 if j%2 else 32)
   box(x,-Y-19,z+2,2,4,1,39)
 else:
  for i in range(2 if style=='twin' else 1):
   a=x+12*i; y=-Y-9+i*3
   sheet.group=("Ribbon "+("B" if i else "A"),z+1)
   stream(a,y,z,8,16,1,24+i,26)
   for k in range(3):
    for side in [0,1]:box(a+(8-k-1 if side else 0),y-3+k,z,1,3-k,1,24+i,26)
   stream(a+1,y,z+1,1,9,1,26,26)
def corners(kind):
 for left in (True,False):
  for high in (True,False):
   sheet.group=("Corner "+("upper" if high else "lower")+(" left" if left else " right"),4)
   def tile(x,y,w,h,slot,z=3):
    a=7+x if left else W-x-w
    y0=Y-y-h if high else -Y+y
    # outer bevel must not float over clipped board
    if not left and x+y<cut:a-=cut-x-y
    box(a,y0,z,w,h,1,slot,12)
   if kind=='stud':
    tile(3,3,5,5,13);tile(4,4,2,2,15,4)
   elif kind=='rail':
    tile(0,1,21,4,13);tile(1,5,4,11,12);tile(2,3,2,3,15,4)
   elif kind=='petal':
    for i in range(3):tile(2+i*3,2+i*3,4,4,13)
    tile(2,8,3,3,33);tile(8,2,3,3,33)
   elif kind in ('star','flame','wave'):
    for j in range(4):tile(2+j*3,12-j*3,4,3,13)
    if kind=='wave':
     tile(4,7,4,4,14,4);tile(9,10,3,3,15,4)
    else:
     tile(5,5,8,8,38,4);tile(8,2,2,14,39,5);tile(3,8,12,2,39,5)
   else:
    for j in range(4):tile(0,j*4,16-j*4,4,13)
    tile(3,4,4,4,15,4);tile(3,4,2,2,14,5)
   if kind=='plate':
    tile(0,14,4,7,12);tile(10,4,3,3,15,4)
def clasp(kind):
 if kind=='none':return
 for y in ([-23,23] if kind in ('twin','ties') else [0]):
  sheet.group=('Clasp' if not y else ('Upper clasp' if y>0 else 'Lower clasp'),4)
  if kind=='ties':
   box(W-7,y-2,3,13,4,1,24,26);box(W-3,y-5,4,3,10,1,25);continue
  box(W-10,y-5,3,14,10,1,20)
  if kind=='strap':
   box(W-8,y-2,4,4,4,1,15);continue
  box(W-8,y-7,4,11,14,2,21,12)
  box(W-7,y+5,6,9,1,1,23)
  if kind=='claw':
   for j in range(3):box(W-12+j%2*2,y-6+j*5,6,9,3,1,39,38)
  else:
   box(W-5,y,6,4,3,1,22);box(W-4,y-4,6,2,4,1,22)
def emit(name):
 rows=['o '+name]+['v %g %g %g'%tuple(i/16 for i in p) for p in vs]
 rows+=['vt %.9f %.9f'%(u/1024,1-v/1024) for u,v in ts]
 # Remove both copies of internal shared faces; keep one of coincident exteriors.
 clean={}
 for row in faces:
  ring=[int(t.split('/')[0]) for t in row.split()[1:]]
  start=ring.index(min(ring))
  key=tuple(sorted(ring))
  order=ring[start:]+ring[:start]
  if key in clean and clean[key][0]!=order:del clean[key]
  else:clean[key]=(order,row)
 write(name+'.obj','\n'.join(rows+['usemtl 0']+[item[1] for item in clean.values()])+'\n')
def build():
 global jobs,sheet
 sheet=Sheet(stem,W,H,D,regions)
 jobs=[]
 slab(-3,3,False)
 # A recessed rectangular page block fits under clipped corners.
 box(0,-P,0,A,B,D,7,8,8,edge=True)
 for z in range(2,D,4):
  box(1,-P-1,z,A-2,1,1,8,8)
  box(A,-P+2,z,1,B-4,1,9,8)
 box(-4,-Y,0,5,H,D,2,1,spine=True)
 if stem=='Oak':
  for i in range(3):box(-5,-Y+2,2+i*9,1,H-4,1,18,18)
 for y in bands:
  box(-6,y-3,0,7,6,D,16,16)
  box(-7,y,0,8,1,D,17,17)
 if stem=='Silk':
  for j in range(9):box(-5,-Y+5+12*j,1,1,2,D-2,3,3)
 bookmark(A//3,trim)
 body=jobs
 jobs=[]
 sheet.group=None
 slab(0,3,True)
 box(0,-P,-1,A,B,1,7,8,7)
 box(3,-Y+1,3,2,H-2,1,2,1)
 for y in bands:
  sheet.group=("Hinge band "+str(y),4)
  box(-5,y-3,3,11,6,1,16,2)
  box(-5,y,4,11,1,1,17,18)
  box(2,y-1,5,2,2,1,19)
 corners(corner)
 clasp(lock)
 for y in [-Y+10,Y-11]:
  sheet.group=("Head ornament" if y>0 else "Tail ornament",4)
  box(W//2-10,y,3,20,1,1,33)
  box(W//2-2,y-2,4,5,5,1,32)
  box(W//2-1,y-1,5,3,3,1,34)
 sheet.group=None
 for j in range(8):
  box(14+(13*j)%(W-29),Y-5-j%3 if j%2 else -Y+3+j%3,3,1+j%3,1,1,35)
 sheet.finish()
 finish_part(stem+'Body',body)
 finish_part(stem+'Board',jobs)
 name=stem+'Trim.png'
 (root/name).write_bytes(png(sheet.pixels))
 meta=root/(name+'.meta')
 if not meta.exists():
  guid=hashlib.sha256(('chainbound/book/'+name).encode()).hexdigest()[:32]
  meta.write_text(re.sub(r'(?m)^guid: .*','guid: '+guid,(root/'TomeTrim.png.meta').read_text()))
 write(stem+'Layout.json',json.dumps({'regions':sheet.layout},separators=(',',':'))+'\n')
if __name__=='__main__':
 if sys.argv[1:]!=['--reference-only']:sys.exit('Use --reference-only in a clean checkout; overwrites the eight stock pairs.')
 styles=[]
 for title,stem,W,H,A,B,D,cut,n,corner,lock,trim in specs:
  Y=H//2;P=B//2
  bands=[round(-Y+9+i*(H-18)/(n-1)) for i in range(n)]
  build()
  styles.append(dict(id=stem,title=title,width=W,height=H,pageWidth=A,pageHeight=B,depth=D,
    cut=cut,bands=bands,corner=corner,clasp=lock,bookmark=trim,seam=stitch.get(stem,'none'),leather=palette64[ramps[stem][0][2]],colors=colors(stem)))
 catalog=root/'BookStyles.json'
 existing=json.loads(catalog.read_text()) if catalog.exists() else {}
 extras=[s for s in existing.get('styles',[]) if s['id'] not in {x['id'] for x in styles}]
 write('BookStyles.json',json.dumps(dict(styles=styles+extras,palette=palette64,assignments=existing.get('assignments',[])),indent=2)+'\n')
