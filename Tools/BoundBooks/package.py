"""Build a standalone offline viewer from the actual exported OBJs. No dependencies."""
import json,sys,base64
from pathlib import Path
here=Path(__file__).resolve().parent
root=here.parents[1]/'Assets/Resources/BoundTome'
data=json.loads((root/'BookStyles.json').read_text())
data['mesh']={}
for s in data['styles']:
 triangles=data['mesh'][s['id']]=[]
 s['patches']=json.loads((root/(s['id']+'Layout.json')).read_text())['regions']
 s['texture']=base64.b64encode((root/(s['id']+'Trim.png')).read_bytes()).decode()
 for board,part in enumerate(['Body','Board']):
  vertices=[];uv=[]
  for row in (root/(s['id']+part+'.obj')).read_text().splitlines():
   if not row.strip():continue
   k,*vals=row.split()
   if k=='v': vertices.append([round(16*float(v),4) for v in vals])
   if k=='vt':uv.append([round(float(vals[0])*1024,3),round(1024*(1-float(vals[1])),3)])
   if k=='f':
    indices=[tuple(int(v)-1 for v in pair.split('/')[:2]) for pair in vals]
    for j in range(1,len(indices)-1):
     tri=[indices[0],indices[j],indices[j+1]]
     triangles.append([[vertices[u] for u,v in tri],[uv[v] for u,v in tri],board])
out=Path(sys.argv[1]) if len(sys.argv)>1 else Path('Bindery.html')
out.write_text((here/'studio.html').read_text().replace('__BOOK_DATA__',json.dumps(data,separators=(',',':')).replace('<','\\u003c')))
