"""python Tools/BoundBooks/validate.py; use Blender -b -t 1 --python-exit-code 1 -P ... for OBJ import."""
import json, re, math
from pathlib import Path
try:
 import bpy
except ImportError:bpy=None
root=Path(__file__).resolve().parents[2]/'Assets/Resources/BoundTome'
catalog=json.loads((root/'BookStyles.json').read_text())
styles=catalog['styles']
ids={s['id'] for s in styles}
assert all(re.fullmatch('[A-Za-z][A-Za-z0-9_]*',s['id']) for s in styles)
assert len(ids)==len(styles)>=8
approved=Path(__file__).with_name('resurrect64.hex').read_text().split()
assert len(set(approved))==64 and catalog['palette']==approved
assert len({(a['cluster'],a['cover']) for a in catalog['assignments']})==len(catalog['assignments'])
for a in catalog['assignments']:
 assert a['cluster'] in ('mainnet-beta','devnet') and re.fullmatch('[1-9A-HJ-NP-Za-km-z]{32,44}',a['cover']) and a['style'] in ids
guids=set()
def guid(file):
 return re.search('^guid: (.*)',file.read_text(),re.M)[1]
if bpy:bpy.ops.wm.read_factory_settings(use_empty=True)
for s in styles:
 W,H,A,B,D=[s[k] for k in ('width','height','pageWidth','pageHeight','depth')]
 assert 0<A<=W and 0<B<=H and 0<D and len(s['colors'])==40
 assert all(re.fullmatch('[a-fA-F0-9]{6}',v) for v in [s['leather'],*s['colors']])
 assert s['cut']<=W-A+(H-B)/2, 'Page block protrudes beyond cut'
 layout=json.loads((root/(s['id']+'Layout.json')).read_text())['regions']
 assert all(v in approved for v in [s['leather'],*s['colors']])
 assert len(set(r['name'] for r in layout))==len(layout)
 for n,r in enumerate(layout):
  x,y,w,h,b=[r[k] for k in ['x','y','w','h','bleed']]
  assert min(x-b,y-b)>=0 and max(x+w+b,y+h+b)<=1024
  for prev in layout[:n]:
   xx,yy,ww,hh,bb=[prev[k] for k in ['x','y','w','h','bleed']]
   assert xx+ww+bb<=x-b or x+w+b<=xx-b or yy+hh+bb<=y-b or y+h+b<=yy-b
 if not bpy:
  from PIL import Image
  image=Image.open(root/(s['id']+'Trim.png'))
  assert image.size==(1024,1024) and image.mode=='RGB'
  assert all(bytes(c).hex() in approved for _,c in image.getcolors(16777216))
  for r in layout:
   x,y,w,h,b=[r[k] for k in ['x','y','w','h','bleed']]
   if r['density']==4 and r['name'] not in ('Front','Back','Spine'):
    assert len(image.crop((x,y,x+w,y+h)).getcolors(65))>=2,r
   for j in range(-b,h+b):
    for i in range(-b,w+b):
     if 0<=i<w and 0<=j<h:continue
     assert image.getpixel((x+i,y+j))==image.getpixel((x+max(0,min(i,w-1)),y+max(0,min(j,h-1))))
 allpoints=[];regions=set();count=0
 for part in ('Board','Body'):
  file=root/(s['id']+part+'.obj')
  meta=file.with_suffix('.obj.meta')
  assert guid(meta) not in guids
  guids.add(guid(meta))
  for token in ('globalScale: 1','swapUVChannels: 0','generateSecondaryUV: 0','isReadable: 1','name: 0',guid(root/'TomeTrim.mat.meta')):
   assert token in meta.read_text(),(file,token)
  points=[];uv=[];faces=[]
  for line in file.read_text().splitlines():
   if not line.strip():continue
   k,*vals=line.split()
   if k=='usemtl':assert vals==['0']
   if k=='v':
    pos=tuple(float(t)*16 for t in vals)
    assert all(math.isfinite(t) and abs(t-round(t))<1e-4 for t in pos)
    points.append(pos)
   elif k=='vt':uv.append((round(1024*float(vals[0]),3),round(1024*(1-float(vals[1])),3)))
   elif k=='f':
    pts=[];tex=[];zones=set()
    for token in vals:
     i,j=map(int,token.split('/')[:2])
     assert i>0 and j>0
     x,y,z=points[i-1];u,v=uv[j-1]
     pts.append((x,y,z));tex.append((u,v))
     hits=[r for r in layout if r['x']<=u<=r['x']+r['w'] and r['y']<=v<=r['y']+r['h']]
     assert len(hits)==1,(file,u,v)
     r=hits[0];name=r['name']
     if name in ('Front','Back','Spine'):
      assert u=={'Front':8+4*x,'Back':432+4*(W-x),'Spine':856+4*z}[name]
      assert v==8+4*(H/2-y)
     zones.add(name)
    assert len(zones)==1 and len(set(pts))==len(pts)>=3 and len(set(tex))>=3
    for i in range(len(pts)):
     expected=math.dist(pts[i],pts[i-1])*r['density']
     assert abs(math.dist(tex[i],tex[i-1])-expected)<=.51,(file,name,tex,pts,expected)
    regions.update(zones);faces.append(pts)
  assert len(faces)>0 and sum(len(face) for face in faces)<65000
  if part=='Board':
   assert min(x for x,y,z in points if z==0)==0
   assert max(x for x,y,z in points if z==0)==W
  else:
   assert min(z for x,y,z in points)==-3 and max(z for x,y,z in points)==D
  if bpy:
   bpy.ops.wm.obj_import(filepath=str(file),forward_axis='NEGATIVE_Z',up_axis='Y')
   ob=next(o for o in bpy.context.scene.objects if o.type=="MESH");mesh=ob.data
   assert len(mesh.polygons)==len(faces) and len(mesh.uv_layers)==1,(file,len(mesh.polygons),len(faces),len(mesh.uv_layers))
   assert not mesh.validate(verbose=True)
   assert all(poly.area>0 for poly in mesh.polygons)
   assert len(mesh.materials)==1
   assert sorted(round(x*16,3) for x in ob.dimensions)==sorted(max(c)-min(c) for c in zip(*points))
   bpy.data.objects.remove(ob,do_unlink=True)
  count+=len(faces)
  allpoints.extend((x,y,z+(D if part=='Board' else 0)) for x,y,z in points)
 assert {'Front','Back','Spine'}.issubset(regions)
 ext=[int(max(c)-min(c)) for c in zip(*allpoints)]
 print(s['id'],count,'faces; closed ticks',ext,'units',[x/16 for x in ext])
 print('  mapped islands',len(regions))
print('Validated',len(styles),'styles. Blender import:',bool(bpy))
