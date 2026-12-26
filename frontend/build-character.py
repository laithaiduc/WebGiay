"""Prepare a clothed studio mannequin from MakeHuman CC0 system assets."""
from pathlib import Path
from collections import defaultdict
from math import sin, cos, sqrt
import json
import struct
import sys
import zipfile

SOURCE = Path(sys.argv[1]) if len(sys.argv)>1 else Path(".qa")
DEST = Path("static/closet/model")
def obj(text):
    vertices, uvs, groups = [], [], defaultdict(list)
    group = 'mesh'
    for line in text.splitlines():
        tok = line.split()
        if not tok:
            continue
        if tok[0]=='v':
            vertices.append([float(x) for x in tok[1:4]])
        if tok[0]=='vt':
            uvs.append([float(x) for x in tok[1:3]])
        if tok[0]=='g':
            group=tok[1]
        if tok[0]=='f':
            groups[group].append([tuple(int(c)-1 for c in item.split('/')[:2] if c) for item in tok[1:]])
    return vertices,uvs,groups

def avg(points):
    return [sum(c)/len(points) for c in zip(*points)]

base,uv,groups=obj((SOURCE/'base.obj').read_text('utf8'))
for target,weight in [('asian-male-young',.76),('caucasian-male-young',.24)]:
    for line in (SOURCE/(target+'.target')).read_text('utf8').splitlines():
        if not line or line.startswith('#'):
            continue
        i,*delta=line.split()
        for j,value in enumerate(delta):
            base[int(i)][j]+=weight*float(value)
joints={name[6:]:avg([base[p[0]] for face in faces for p in face])
        for name,faces in groups.items() if name.startswith('joint-')}

def bounds(pts):
    return [[round(min(c),3),round(max(c),3)] for c in zip(*pts)]

if '--stats' in sys.argv:
    print('size',bounds([base[v[0]] for f in groups['body'] for v in f]))
    for name,point in joints.items():
        if name.startswith('r-') or 'toe' in name or 'finger' in name:
            continue
        print(name,*[round(x,3) for x in point])
    sys.exit()

assets=zipfile.ZipFile(SOURCE/'mh.zip')
weights=defaultdict(lambda:[0.,0.,0.])
totals=defaultdict(float)
for bone,items in json.loads((SOURCE/'default_weights.mhw').read_text())["weights"].items():
    for i,k in items:
        totals[i]+=k
    slot=next((i for i,parts in enumerate([('upperarm',),('lowerarm',),('finger','wrist','metacarpal')]) if bone.startswith(parts)),None)
    if slot is None:
        continue
    for i,k in items:
        weights[i][slot]+=k
for i,values in weights.items():
    weights[i]=[k/totals[i] for k in values]

def combine(points,coefficients):
    return [sum(a*b for a,b in zip(c,coefficients)) for c in zip(*points)]

def attach(path):
    # MHClO stores barycentric reference triplets plus per-axis offsets.
    _,uvs,parts=obj(assets.read(path+'.obj').decode('utf8','replace'))
    scale=[1,1,1]
    coords=[]
    influences=[]
    started=False
    for line in assets.read(path+'.mhclo').decode('utf8','replace').splitlines():
        items=line.split()
        if not items or items[0].startswith('#'):
            continue
        if items[0].endswith('_scale'):
            axis='xyz'.index(items[0][0])
            scale[axis]=abs(base[int(items[1])][axis]-base[int(items[2])][axis])/float(items[3])
        if items[0]=='verts':
            started=True
            continue
        if not started:
            continue
        if not items[0].isdigit():
            break
        if len(items)==1:
            refs=[int(items[0])]
            coeff=[1]
            delta=[0]*3
        else:
            refs=list(map(int,items[:3]))
            coeff=list(map(float,items[3:6]))
            delta=list(map(float,items[6:9])) or [0]*3
        v=combine([base[k] for k in refs],coeff)
        coords.append([v[i]+scale[i]*delta[i] for i in range(3)])
        influences.append(combine([weights[k] for k in refs],coeff))
    return coords,uvs,[f for fs in parts.values() for f in fs],influences

def components(faces):
    parent={}
    def find(i):
        parent.setdefault(i,i)
        while parent[i]!=i:
            parent[i]=parent[parent[i]]
            i=parent[i]
        return i
    for face in faces:
        for i,_ in face[1:]:
            parent[find(i)]=find(face[0][0])
    parts=defaultdict(list)
    for face in faces:
        parts[find(face[0][0])].append(face)
    return sorted(parts.values(),key=len,reverse=True)

def rz(p,a):
    x,y,z=p
    return [cos(a)*x-sin(a)*y,sin(a)*x+cos(a)*y,z]

def rx(p,a):
    x,y,z=p
    return [x,cos(a)*y-sin(a)*z,sin(a)*y+cos(a)*z]

def sub(a,b):
    return [x-y for x,y in zip(a,b)]

def add(a,b):
    return [x+y for x,y in zip(a,b)]

shoulder=joints['l-shoulder']
elbow=joints['l-elbow']
wrist=joints['l-hand']
elbow2=add(shoulder,rx(rz(sub(elbow,shoulder),-.45),.09))
def forearm(p):
    return rx(rz(p,-.72),.636)
wrist2=add(elbow2,forearm(sub(wrist,elbow)))

def pose(v,amount):
    x,y,z=v
    local=[abs(x),y,z]
    upper=add(shoulder,rx(rz(sub(local,shoulder),-.45),.09))
    lower=add(elbow2,forearm(sub(local,elbow)))
    hand=add(wrist2,rx(forearm(sub(local,wrist)),.32))
    mix=combine([local,upper,lower,hand],[1-sum(amount),*amount])
    # Relax the stance by bringing the ankles in slightly.
    if y<0 and abs(x)<2.75:
        mix[0]-=.48*min(1,-y/7.5)
    mix[0]*=1 if x>=0 else -1
    return mix

def suit(number):
    key='male_casualsuit0'+str(number)
    return attach('clothes/'+key+'/'+key)

if '--pieces' in sys.argv:
    print('joints',shoulder,elbow2,wrist2)
    for k in [1,2,4,6]:
        vv,tt,ff,ww=suit(k)
        print(k,len(vv),len(ff))
        for part in components(ff)[:9]:
            print(len(part), bounds([pose(vv[i],ww[i]) for face in part for i,t in face]))
    for k in ['eyes/low-poly/low-poly','hair/short01/short01','eyebrows/eyebrow005/eyebrow005']:
        vv,tt,ff,ww=attach(k)
        print(k,len(vv),bounds(vv))
    print('skin parts')
    for part in components(groups['body'])[:6]:
        print(len(part),bounds([base[i] for f in part for i,t in f]))
    for a in [5.5,5.8,6,6.2,6.5,7,7.5,8,8.35]:
        print(a,bounds([v for v in base[:13380] if abs(v[1]-a)<.05 and abs(v[0])<1.1]))
    sys.exit()

# Package just the visible anatomy and garment surfaces. Normals are averaged
# before splitting at UV seams, so the seams won't appear as lighting cracks.
DEST.mkdir(exist_ok=True,parents=True)
archive=bytearray()
doc={'asset':{'version':'2.0','generator':'TA Outfit Studio / MakeHuman CC0'},
     'scene':0,'scenes':[{'nodes':[]}],'meshes':[],'nodes':[],'bufferViews':[],'accessors':[]}
def attribute(values,fmt,kind):
    start=len(archive)
    for val in values:
        archive.extend(struct.pack('<'+fmt,*val))
    view=len(doc['bufferViews'])
    doc['bufferViews'].append(dict(buffer=0,byteOffset=start,byteLength=len(archive)-start))
    archive.extend(bytes(-len(archive)%4))
    record=dict(bufferView=view,count=len(values),componentType=5123 if fmt=='H' else 5126,type=kind)
    if kind=='VEC3':
        record.update(min=[min(c) for c in zip(*values)],max=[max(c) for c in zip(*values)])
    doc['accessors'].append(record)
    return len(doc['accessors'])-1

def garment_edges(points,polys):
    # Follow the open edges of each garment so ribbing follows the actual cut.
    border=set()
    for face in polys:
        for (a,_),(b,_) in zip(face,face[1:]+face[:1]):
            if (b,a) in border:
                border.remove((b,a))
            else:
                border.add((a,b))
    links=dict(border)
    loops=[]
    while links:
        k=min(links)
        loop=[]
        while k in links:
            loop.append([round(c,4) for c in points[k]])
            k=links.pop(k)
        if len(loop)>8:
            loops.append(loop)
    return loops

def mesh(name,points,tex,polys):
    cache={}
    ids=[]
    normals=defaultdict(lambda:[0.,0.,0.])
    for poly in polys:
        for j in range(1,len(poly)-1):
            vs=(poly[0],poly[j],poly[j+1])
            a,b,c=[points[k] for k,t in vs]
            x,y,z=sub(b,a)
            u,v,w=sub(c,a)
            cross=[y*w-z*v,z*u-x*w,x*v-y*u]
            for k,t in vs:
                ids.append([cache.setdefault((k,t),len(cache))])
                normals[k]=add(normals[k],cross)
    for k,vec in normals.items():
        length=sqrt(sum(value*value for value in vec)) or 1
        normals[k]=[value/length for value in vec]
    verts=[points[k] for k,t in cache]
    print(name,len(verts),bounds(verts))
    attrs=dict(POSITION=attribute(verts,'3f','VEC3'),
               NORMAL=attribute([normals[k] for k,t in cache],'3f','VEC3'),
               TEXCOORD_0=attribute([tex[t] for k,t in cache],'2f','VEC2'))
    primitive=dict(attributes=attrs,indices=attribute(ids,'H','SCALAR'))
    doc['scenes'][0]['nodes'].append(len(doc['nodes']))
    doc['nodes'].append(dict(name=name,mesh=len(doc['meshes'])))
    record=dict(name=name,primitives=[primitive])
    if name in ('tee','jersey','hood','short','jogger','jeans'):
        record['extras']={'edges':garment_edges(points,polys)}
    doc['meshes'].append(record)

def select_skin(poly):
    v=avg([base[k] for k,t in poly])
    x,y,z=v
    if y>5.3 and abs(x)<1.09:
        if abs(x)>.705 and y<5.78:
            return 'shoulders'
        return 'head'
    if abs(x)>1.35 and y>1.1 and sum(avg([weights[k] for k,t in poly]))>.09:
        p=avg([relaxed[k] for k,t in poly])
        if p[1]<.47:return 'hands'
        if p[1]<3.98:return 'arms'
        return 'shoulders'
    if -7.42<y<-2.2:
        return 'calves'

relaxed=[pose(v,weights[k]) for k,v in enumerate(base)]
# Hide the lower shin inside the sock, including at the back of the ankle.
for i,(x,y,z) in enumerate(relaxed):
    if y < -5.63:
        center=1.36 if x>0 else -1.36
        taper=1-.56*min(1,(-y-5.63)/.61)
        relaxed[i]=[center+(x-center)*taper,y,z*taper]
skin=defaultdict(list)
for poly in groups['body']:
    part=select_skin(poly)
    if part:skin[part].append(poly)
for key,polys in skin.items():
    mesh(key,relaxed,uv,polys)
for key,path in [('eyes','eyes/high-poly/high-poly'),('brows','eyebrows/eyebrow005/eyebrow005'),
                 ('hair','hair/short01/short01'),('lashes','eyelashes/eyelashes01/eyelashes01')]:
    verts,tex,faces,_=attach(path)
    mesh(key,verts,tex,faces)

for num,name in [(6,'tee'),(2,'hood'),(4,'jersey')]:
    verts,tex,faces,w=suit(num)
    top,legs=sorted(components(faces),key=lambda fs:min(verts[k][1] for f in fs for k,t in f),reverse=True)
    points=[pose(v,a) for v,a in zip(verts,w)]
    for i,(x,y,z) in enumerate(points):
        width=1.036 if name=='tee' else 1.08 if name=='hood' else 1.015
        if name=='hood' and abs(x)>2.02:
            # A wider sleeve around the elbow tapers towards the wrist.
            width=1.02
            z*=1.09
        if y<2.5 and abs(x)<2.1:
            width=max(width,1.11)
        drape=.026*sin(9*x+1.7*y)*min(1,max(0,(5-y)/2))
        if abs(x)<1.96:
            drape+=.045*sin(7*y+2*x)*max(0,1-abs(y-1.8)/1.25)
            if name=='hood' and y<1.4 and z<0:
                z-=.09
        points[i]=[x*width,y-(.17 if name=='hood' else 0),z*width+drape]
    mesh(name,points,tex,top)
    if num==6:
        jeans=[pose(v,a) for v,a in zip(verts,w)]
        for k,(x,y,z) in enumerate(jeans):
            s=1 if x>0 else -1
            f=max(0,min(1,(-y-3)/4.45))
            wrinkle=(.035*sin(y*15+x*4)+.022*cos(y*21-z*3))*f
            jeans[k]=[x-(x-s*1.36)*.15*f+wrinkle,y+.38*f,z-(z-.12)*.16*f+wrinkle]
        mesh('jeans',jeans,tex,legs)
        jog=[]
        for x,y,z in jeans:
            factor=1.09-.31*max(0,min(1,(-y-4.05)/2.9))
            center=(1 if x>0 else -1)*min(1.36,max(.88,1.-y*.055))
            jog.append([center+(x-center)*factor,y+.21*max(0,-y/7),.115+(z-.115)*factor])
        mesh('jogger',jog,tex,legs)
        short=[]
        for x,y,z in jeans:
            f=max(0,min(1,(-y-1.15)/1.9))
            short.append([x+(x-(1 if x>0 else -1)*1.18)*.085*f,max(-3.08,y),z*(1+.08*f)])
        mesh('short',short,tex,[p for p in legs if max(jeans[k][1] for k,t in p)>-3.08])

doc['buffers']=[dict(byteLength=len(archive))]
header=json.dumps(doc,separators=(',',':')).encode()
header+=b' '*(-len(header)%4)
with (DEST/'studio.glb').open('wb') as out:
    out.write(struct.pack('<4sIIII',b'glTF',2,28+len(header)+len(archive),len(header),0x4E4F534A))
    out.write(header)
    out.write(struct.pack('<II',len(archive),0x004E4942))
    out.write(archive)

# Transcode source UV maps into browser-ready webp textures.
from PIL import Image
import io
for name,path,limit in [
        ('skin','skins/young_asian_male/young_lightskinned_male_diffuse3.png',2048),
        ('eyes','eyes/materials/brown_eye.png',512),
        ('hair','hair/short01/short01_diffuse.png',1024),
        ('brows','eyebrows/eyebrow005/eyebrow005.png',512),
        ('lashes','eyelashes/eyelashes01/eyelashes01.png',256),
        ('casual','clothes/male_casualsuit06/male_casualsuit06_diffuse.png',1536),
        ('drape','clothes/male_casualsuit06/male_casualsuit06_ao.png',1024),
        ('folds','clothes/male_casualsuit02/male_casualsuit02_ao.png',1024),
        ('cotton','clothes/male_casualsuit06/male_casualsuit06_normal.png',1024)]:
    with Image.open(io.BytesIO(assets.read(path))) as source:
        source.thumbnail((limit,limit))
        source.save(DEST/(name+'.webp'),quality=90)
