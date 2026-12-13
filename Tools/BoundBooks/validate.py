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
assert len(ids)==len(styles)>=8 and len(set(catalog['regions']))==40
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
   elif k=='vt':uv.append((round(1024*float(vals[0]),3),round(512*(1-float(vals[1])),3)))
   elif k=='f':
    pts=[];tex=[];zones=set()
    for token in vals:
     i,j=map(int,token.split('/')[:2])
     assert i>0 and j>0
     x,y,z=points[i-1];u,v=uv[j-1]
     pts.append((x,y,z));tex.append((u,v))
     if u<850:
      if part=='Board':zone='front';want=16+328*x/W
      elif u<=704:zone='back';want=704-328*x/W
      else:zone='spine';want=736+96*z/D
      assert abs(u-want)<.002 and abs(v-(256-456*y/H))<.002
      assert 28<=v<=484 and (16<=u<=344 or 376<=u<=704 or 736<=u<=832)
     else:
      col=int((u-856)//40);row=int((v-16)//48)
      assert 0<=col<4 and 0<=row<10 and 0<=u-860-40*col<=32 and 0<=v-20-48*row<=40
      zone=4*row+col
     zones.add(zone)
    assert len(zones)==1 and len(set(pts))==len(pts)>=3 and len(set(tex))>=3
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
 assert {'front','back','spine',4,5,6}.issubset(regions)
 ext=[int(max(c)-min(c)) for c in zip(*allpoints)]
 print(s['id'],count,'faces; closed ticks',ext,'units',[x/16 for x in ext])
 print('  used slots',sorted(k for k in regions if isinstance(k,int)))
print('Validated',len(styles),'styles. Blender import:',bool(bpy))
