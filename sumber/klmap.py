import json,math,random,base64,sys,numpy as np,collections as C,heapq
from shapely.geometry import LineString,Polygon,Point,box,MultiPolygon
from shapely.ops import unary_union
from shapely.strtree import STRtree
from shapely import affinity
import mapbox_earcut as earcut
random.seed(4)
LA0,LO0=3.1475,101.7050;KX=111320*math.cos(math.radians(LA0));KZ=110574
P=lambda lo,la:((lo-LO0)*KX,-(la-LA0)*KZ)
X0,Z1=P(101.688,3.132);X1,Z0=P(101.722,3.163);BB=box(X0,Z0,X1,Z1);print('luas',X1-X0,Z1-Z0)
F=json.load(__import__('gzip').open('peta.geojson.gz','rt'))['features']
LW={'motorway':3,'trunk':3,'primary':3,'secondary':2,'tertiary':2,'residential':1,'unclassified':1,'living_street':1}
RK={'motorway':6,'trunk':5,'primary':4,'secondary':3,'tertiary':2,'residential':1,'unclassified':1,'living_street':0}
nodes={};NP=[];ways=[]
def nid(p,ly):
    k=(round(p[0],1),round(p[1],1))
    if k not in nodes:nodes[k]=len(NP);NP.append(p)
    return nodes[k]
rivers=[];waters=[];parks=[];mono=[];ped=[]
def parts(g):return [g] if g.geom_type in('LineString','Polygon') else [q for q in getattr(g,'geoms',[]) if q.geom_type in('LineString','Polygon')]
for f in F:
    p=f['properties'];g=f['geometry']
    if g['type']=='Polygon':
        q=Polygon([P(*c) for c in g['coordinates'][0]]).buffer(0).intersection(BB)
        if 'leisure' in p:parks+=parts(q)
        elif p.get('natural')=='water':waters+=parts(q)
        continue
    L=LineString([P(*c) for c in g['coordinates']])
    if 'waterway' in p:rivers+=[(q,p.get('name','')) for q in parts(L.intersection(BB))];continue
    if p.get('railway') in('monorail','light_rail'):
        if p.get('tunnel')!='yes':mono+=[(q,p['railway']) for q in parts(L.simplify(.4).intersection(BB))]
        continue
    h=p.get('highway')
    if not h or p.get('tunnel') in('yes','building_passage'):continue
    if h=='pedestrian':ped+=parts(L.intersection(BB));continue
    b=h.replace('_link','');one=p.get('oneway')=='yes' or p.get('junction')=='roundabout' or h=='motorway'
    try:n=int(p.get('lanes','0').split(';')[0])
    except:n=0
    if not n:n=1 if '_link' in h else LW[b]*(1 if one else 2)
    if not one:n=max(n,2)
    w=max(n*3.25+.9,5.2 if one else 6.8)
    try:ly=int(p.get('layer','0'))
    except:ly=0
    br=p.get('bridge') not in(None,'no')
    co=[P(*c) for c in g['coordinates']]
    if p.get('oneway')=='-1':co=co[::-1];one=True
    ways.append(dict(co=co,w=w,n=n,one=one,r=RK[b]+(0 if '_link' not in h else -.5),nm=p.get('name') or p.get('ref') or '',br=br,ly=ly if br or ly>0 else 0,lk='_link' in h))
# potong sempadan, pecah di simpang
cnt=C.Counter()
for w in ways:
    seg=[];c=w['co'];run=[]
    for q in c:
        if X0<=q[0]<=X1 and Z0<=q[1]<=Z1:run.append(q)
        else:
            if len(run)>1:seg.append(run)
            run=[]
    if len(run)>1:seg.append(run)
    w['seg']=[[nid(q,0) for q in s] for s in seg]
    for s in w['seg']:
        for i in set(s):cnt[i]+=1
        cnt[s[0]]+=1;cnt[s[-1]]+=1
E=[]
for w in ways:
    for s in w['seg']:
        cur=[s[0]];l=0
        for a,b in zip(s,s[1:]):
            if a==b:continue
            l+=math.dist(NP[a],NP[b]);cur.append(b)
            if cnt[b]>1 or l>110:
                E.append(dict(n=cur,w=w));cur=[b];l=0
        if len(cur)>1:E.append(dict(n=cur,w=w))
print('nod',len(NP),'sisi',len(E))
# ketinggian: jalan yang melintas atas jalan lain
adj=C.defaultdict(list)
for e in E:
    for a,b in zip(e['n'],e['n'][1:]):
        d=math.dist(NP[a],NP[b]);adj[a].append((b,d));adj[b].append((a,d))
lines=[LineString([NP[i] for i in e['n']]) for e in E];tree=STRtree(lines)
cross=[]
for i,e in enumerate(E):
    if not e['w']['br'] and e['w']['ly']<=0:continue
    for j in tree.query(lines[i]):
        o=E[j]
        if j==i or o['w']['ly']>=e['w']['ly'] or set(o['n'])&set(e['n']):continue
        q=lines[i].intersection(lines[j])
        if q.is_empty:continue
        for pt in([q] if q.geom_type=='Point' else getattr(q,'geoms',[])):
            if pt.geom_type=='Point':cross.append((i,j,(pt.x,pt.y)))
print('lintasan',len(cross))
Hn=np.zeros(len(NP));SL=.085
def at(k,pt):
    n=E[k]['n'];b=None
    for a,c in zip(n,n[1:]):
        A,B=NP[a],NP[c];l=math.dist(A,B) or 1;t=min(1,max(0,((pt[0]-A[0])*(B[0]-A[0])+(pt[1]-A[1])*(B[1]-A[1]))/l/l));d=math.dist(pt,(A[0]+(B[0]-A[0])*t,A[1]+(B[1]-A[1])*t))
        if b is None or d<b[0]:b=(d,a,c,t)
    return b
for it in range(4):
    need={}
    for i,j,pt in cross:
        _,a,c,t=at(j,pt);lo=Hn[a]*(1-t)+Hn[c]*t;_,a,c,t=at(i,pt);h=min(lo+6.3,19)
        for k in(a,c):need[k]=max(need.get(k,0),h)
    pq=[(-h,k) for k,h in need.items()];heapq.heapify(pq);H2=np.zeros(len(NP))
    for h,k in pq:H2[k]=max(H2[k],-h)
    while pq:
        h,k=heapq.heappop(pq);h=-h
        if h<H2[k]-1e-6:continue
        for b,d in adj[k]:
            v=h-d*SL
            if v>H2[b]+.01:H2[b]=v;heapq.heappush(pq,(-v,b))
    ch=np.abs(H2-Hn).max();Hn=H2;print('tinggi',it,round(ch,2),round(Hn.max(),1),(Hn>.5).sum())
for e in E:
    y=[Hn[i] for i in e['n']];e['y']=y;e['up']=max(y)>.35
# jalan aras tanah
g=[LineString([NP[i] for i in e['n']]).buffer(e['w']['w']/2,cap_style='round',quad_segs=4,join_style='round') for e in E if not e['up'] or min(e['y'])<.3]
road=unary_union(g).simplify(.12)
rv=[q.buffer(9 if 'Klang' in n else 6.5,cap_style='flat',quad_segs=4) for q,n in rivers];water=unary_union(rv+[q for q in waters if q.area>900]).intersection(BB)
water=water.difference(road.buffer(1.2)).simplify(.3)
pav=road.buffer(3.1,quad_segs=3).difference(road).difference(water).intersection(BB)
upl=unary_union([LineString([NP[i] for i in e['n']]).buffer(e['w']['w']/2+.6,cap_style='flat') for e in E if e['up']])
pav=pav.difference(upl) if False else pav
pedu=unary_union([q.buffer(5) for q in ped]).difference(road).difference(water).difference(pav)
pav=unary_union([pav,pedu]).simplify(.1)
grass=unary_union(parks).difference(road).difference(pav).difference(water).simplify(.4)
wood=box(X0,P(0,3.1525)[1],P(101.6915,0)[0],P(0,3.1365)[1]) # Taman Tasik dan kawasan Parlimen
wood=wood.difference(road.buffer(3.2)).difference(water)
nanas=Point(*P(101.7040,3.1522)).buffer(170).difference(road.buffer(3.5))
grass=unary_union([grass,wood,nanas]).difference(water).simplify(.4)
print('luas jalan',road.area/1e6,'pav',pav.area/1e6,'air',water.area/1e6)
# ---------- mercu tanda ----------
LM=[('W',3.15785,101.71165,.785,60),('L',3.15283,101.70383,0,46),('Z',3.14165,101.70065,0,46),('X',3.14210,101.71880,0,46),('D',3.14862,101.69447,-1.5,44),('J',3.14893,101.69560,2.4,26)]
lmk=[(t,)+P(lo,la)+(r,R) for t,la,lo,r,R in LM]
KEEP=unary_union([Point(x,z).buffer(R) for t,x,z,r,R in lmk]+[Point(*P(101.6933,3.1479)).buffer(62)])
# ---------- bangunan ----------
hard=unary_union([road.buffer(2.9),upl.buffer(2.5),water.buffer(2),KEEP,unary_union(parks),nanas]+[q.buffer(7) for q,_ in mono])
hp=[p for p in parts(hard)] if hard.geom_type!='Polygon' else [hard]
from shapely import prepared
hprep=prepared.prep(hard)
def zon(x,z):
    lo=LO0+x/KX;la=LA0-z/KZ
    if lo<101.6918 and la>3.1365:return 'taman'
    if 3.1578<la and 101.6985<lo<101.7095:return 'kgbaru'
    if 3.1395<la<3.1468 and 101.6935<lo<101.7003:return 'cina'
    if la>3.1492 and 101.6925<lo<101.6993:return 'chowkit'
    if la<3.1405 and lo>101.7045:return 'pudu'
    if 3.1440<la<3.1492 and 101.7045<lo<101.7128:return 'bb'
    if lo<101.6935 and la<3.1365:return 'brick'
    if la>3.1475 and lo>101.7045:return 'klcc'
    if 3.1385<la<3.1480 and lo>101.7120:return 'trx'
    return 'biasa'
MX={'taman':[(5,.10,'h'),(6,.04,'o')],'kgbaru':[(5,.72,'h'),(0,.14,'s'),(3,.14,'t')],'cina':[(0,.86,'s'),(2,.07,'o'),(4,.07,'f')],'chowkit':[(0,.72,'s'),(2,.1,'o'),(3,.1,'t'),(4,.08,'f')],'pudu':[(0,.58,'s'),(4,.2,'f'),(3,.16,'t'),(2,.06,'o')],'bb':[(0,.44,'s'),(6,.2,'m'),(2,.16,'o'),(1,.12,'g'),(3,.08,'t')],'brick':[(0,.4,'s'),(3,.24,'t'),(4,.14,'f'),(2,.14,'o')],'klcc':[(1,.38,'g'),(2,.26,'o'),(3,.26,'t'),(6,.06,'m'),(0,.04,'s')],'trx':[(1,.26,'g'),(3,.28,'t'),(2,.18,'o'),(6,.08,'m'),(0,.2,'s')],'biasa':[(0,.2,'s'),(2,.28,'o'),(3,.27,'t'),(1,.14,'g'),(4,.11,'f')]}
DM={0:lambda:(7.2,15+random.random()*7,random.choice([7.4,10.8,10.8,14.2])),1:lambda:(random.uniform(26,40),random.uniform(24,36),60+150*random.random()**1.8),2:lambda:(random.uniform(26,46),random.uniform(20,32),24+95*random.random()**1.9),3:lambda:(random.uniform(24,34),random.uniform(20,28),44+105*random.random()**1.7),4:lambda:(random.uniform(34,52),random.uniform(12,15),random.uniform(16,48)),5:lambda:(random.uniform(9,13),random.uniform(9,13),random.uniform(4,7)),6:lambda:(random.uniform(45,75),random.uniform(36,56),random.uniform(20,34))}
class Grid:
    def __init__(s,c=40):s.c=c;s.d=C.defaultdict(list)
    def cells(s,b):return [(i,j) for i in range(int(b[0]//s.c),int(b[2]//s.c)+1) for j in range(int(b[1]//s.c),int(b[3]//s.c)+1)]
    def add(s,p):
        for k in s.cells(p.bounds):s.d[k].append(p)
    def hit(s,p):
        for k in s.cells(p.bounds):
            for q in s.d[k]:
                if q.intersects(p):return True
        return False
G=Grid();BL=[]
order=sorted([e for e in E if not e['up'] and e['w']['r']<5.5],key=lambda e:(-e['w']['r'],random.random()))
def rect(x,z,dx,dz,w,d):return Polygon([(x-dx*w/2,z-dz*w/2),(x+dx*w/2,z+dz*w/2),(x+dx*w/2-dz*d,z+dz*w/2+dx*d),(x-dx*w/2-dz*d,z-dz*w/2+dx*d)])
def cuba(x,z,dx,dz,st):
    w,d,h=DM[st]()
    if st==0:
        for n in range(random.randint(4,11),0,-1):
            r=rect(x+dx*(n-1)*3.6,z+dz*(n-1)*3.6,dx,dz,n*7.2-.05,d)
            if BB.contains(r) and not hprep.intersects(affinity.scale(r,.99,.97)) and not G.hit(affinity.scale(r,.985,.95)):return r,h,n*7.2
        return None
    for k in(1,.8,.62):
        if st==0 and k<1:d*=k;ww=w
        else:ww=w*k;d=d*(k if k<1 else 1)
        if d<9 or ww<6:return None
        r=rect(x,z,dx,dz,ww-.05,d);sh=affinity.scale(r,.985,.985)
        if BB.contains(r) and not hprep.intersects(sh) and not G.hit(affinity.scale(r,.96,.96)):return r,h*(1 if k==1 else .85),ww
    return None
for pas in range(2):
  for e in order:
    for s in(1,-1):
        L=LineString([NP[i] for i in e['n']]);l=L.length
        if l<9:continue
        off=e['w']['w']/2+3.3;t=4+random.random()*3;blk=0;st=None
        while t<l-3:
            p=L.interpolate(t);q=L.interpolate(min(l,t+1));dx,dz=q.x-p.x,q.y-p.y;m=math.hypot(dx,dz) or 1;dx/=m;dz/=m
            if s<0:dx,dz=-dx,-dz
            zn=zon(p.x,p.y)
            if not blk:
                r=random.random();st=None
                for a,pr,_ in MX[zn]:
                    r-=pr
                    if r<0:st=a;break
                blk=1
            if st is None or(pas and st in(1,6)):t+=12;blk=0;continue
            set_=0 if st==0 else random.uniform(1,5)+pas*0
            # depan bangunan menghadap jalan: kiri jalan ialah (dz,-dx)
            fx,fz=p.x-dz*(off+set_)*1,p.y+dx*(off+set_)*1
            g_=cuba(fx,fz,dx,dz,st)
            if g_ is None and st not in(0,5):
                g_=cuba(fx,fz,dx,dz,0 if zn in('cina','chowkit','pudu','bb','brick','biasa') else 5 if zn in('kgbaru','taman') else 2 if random.random()<.3 else 0);
                if g_:st2=0 if zn not in('kgbaru','taman') and abs(g_[2]/7.2-round(g_[2]/7.2))<1e-6 else 5 if g_[1]<7.5 else 2
            else:st2=st
            blk-=1
            if g_:
                r,h,w=g_;G.add(r);BL.append((r,h,st2));t+=w+(random.uniform(2,6) if st2==0 else random.uniform(3,9))
            else:t+=6
# isi bahagian dalam blok
blkp=BB.difference(road.buffer(3.2)).difference(water.buffer(2)).difference(grass);bpp=prepared.prep(blkp)
for _ in range(26000):
    x,z=random.uniform(X0+20,X1-20),random.uniform(Z0+20,Z1-20)
    if not bpp.contains(Point(x,z)):continue
    zn=zon(x,z);k=tree.nearest(Point(x,z));L=lines[k]
    if L.distance(Point(x,z))>170:continue
    t=L.project(Point(x,z));p=L.interpolate(max(0,t-1));q=L.interpolate(min(L.length,t+1));dx,dz=q.x-p.x,q.y-p.y;m=math.hypot(dx,dz) or 1
    st=random.choices([1,2,3,4,5,6],{'klcc':[5,4,5,0,0,1],'trx':[4,3,5,1,0,1],'bb':[2,3,4,1,0,2],'taman':[0,.4,0,0,1,.2],'kgbaru':[0,.2,.8,.6,6,0],'cina':[0,2,1,3,0,1],'chowkit':[0,2,2,3,0,1],'pudu':[0,1,3,5,0,1]}.get(zn,[1,3,4,3,0,1]))[0]
    if zn=='taman' and random.random()<.8:continue
    g_=cuba(x,z,dx/m,dz/m,st)
    if g_ and not G.hit(g_[0].buffer(9)):G.add(g_[0]);BL.append((g_[0],max(9,g_[1]*(random.random()**1.3*.8+.2)) if st in(1,2,3) else g_[1],st))
print('bangunan',len(BL),C.Counter(b[2] for b in BL))
# ---------- pokok ----------
TR=[]
for e in E:
    if e['up'] or e['w']['r']<1.4:continue
    L=LineString([NP[i] for i in e['n']]);t=8
    while t<L.length-6:
        p=L.interpolate(t);q=L.interpolate(t+.5);dx,dz=q.x-p.x,q.y-p.y;m=math.hypot(dx,dz) or 1
        for s in(1,-1):
            x,z=p.x-dz/m*s*(e['w']['w']/2+2.3),p.y+dx/m*s*(e['w']['w']/2+2.3);pt=Point(x,z)
            if random.random()<(.62 if zon(x,z) in('klcc','trx','taman','biasa') else .25):TR.append((x,z,random.choice([0,0,1,1,2]),random.uniform(.9,1.5)))
        t+=random.uniform(12,17)
rp=prepared.prep(road.buffer(1.4));wp=prepared.prep(water.buffer(.5));TR=[t for t in TR if not rp.contains(Point(t[0],t[1])) and not wp.contains(Point(t[0],t[1])) and not G.hit(Point(t[0],t[1]).buffer(1.2))]
kp=prepared.prep(unary_union([Point(x,z).buffer(R*.8) for t,x,z,r,R in lmk]))
for q in parts(grass):
    b=q.bounds;n=int(q.area/(70 if q.centroid.x<P(101.6925,0)[0] or q.distance(nanas)<5 else 170));pp=prepared.prep(q)
    for _ in range(n):
        x,z=random.uniform(b[0],b[2]),random.uniform(b[1],b[3])
        if pp.contains(Point(x,z)) and not kp.contains(Point(x,z)) and not G.hit(Point(x,z).buffer(2)):TR.append((x,z,random.choice([0,0,1,1,3]),random.uniform(1.1,1.9)))
print('pokok',len(TR))
# ---------- petak 200 m ----------
CS=200;nx=math.ceil((X1-X0)/CS);nz=math.ceil((Z1-Z0)/CS)
def tri(poly):
    V=[];I=[]
    for q in parts(poly):
        if q.geom_type!='Polygon' or q.area<.25:continue
        rings=[np.array(r.coords)[:-1] for r in[q.exterior,*q.interiors]];rings=[r for r in rings if len(r)>2];v=np.vstack(rings);ix=earcut.triangulate_float64(v,np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1,3)
        a=v[ix[:,1]]-v[ix[:,0]];b=v[ix[:,2]]-v[ix[:,0]];cr=a[:,0]*b[:,1]-a[:,1]*b[:,0];ix[cr>0]=ix[cr>0][:,[0,2,1]]
        I+=(ix+len(V)).tolist();V+=v.tolist()
    return V,I
b64=lambda a,t:base64.b64encode(np.asarray(a,dtype=t).tobytes()).decode()
CK=[];tot=0
kerb=road.boundary;blk0=BB.difference(unary_union([road,pav,water,grass])).simplify(.1)
for j in range(nz):
    for i in range(nx):
        ox,oz=X0+i*CS,Z0+j*CS;bx=box(ox,oz,min(X1,ox+CS),min(Z1,oz+CS));c={'x':round(ox+CS/2,2),'z':round(oz+CS/2,2)}
        for k,g_ in(('r',road),('p',pav),('g',grass),('w',water),('q',blk0)):
            V,I=tri(g_.intersection(bx))
            if I:
                tot+=len(I);a=(np.array(V)-[ox+CS/2,oz+CS/2])*100;c[k]=[b64(np.round(a),'<i2'),b64(np.array(I).ravel(),'<u2' if len(V)<65535 else '<u4')]
        ln=[]
        kg=kerb.intersection(bx)
        for q in([kg] if kg.geom_type=='LineString' else getattr(kg,'geoms',[])):
            if q.geom_type=='LineString' and q.length>.3:
                a=np.round((np.array(q.coords)-[ox+CS/2,oz+CS/2])*100).astype(int);ln.append(b64(a,'<i2'))
        c['k']=ln
        wl=water.boundary.intersection(bx);c['wl']=[b64(np.round((np.array(q.coords)-[ox+CS/2,oz+CS/2])*100),'<i2') for q in([wl] if wl.geom_type=='LineString' else getattr(wl,'geoms',[])) if q.geom_type=='LineString' and q.length>.5]
        c['b']=[];c['t']=[];c['e']=[];CK.append(c)
ci=lambda x,z:min(nz-1,max(0,int((z-Z0)//CS)))*nx+min(nx-1,max(0,int((x-X0)//CS)))
LMK=[('W',360,46),('D',300,13),('J',240,14),('Z',220,24),('L',230,30),('X',190,40)]
_lm={}
for t,x,z,*_ in lmk:_lm[t]=(x,z)
def cap(p,h,s):
    if s in(1,2,3):h=9+(h-9)*(1 if hash((round(p.x),round(p.y)))%10<3 else .5)
    for t,R_,c in LMK:
        d=math.hypot(p.x-_lm[t][0],p.y-_lm[t][1])
        if d<R_:h=min(h,c*(.55+.45*d/R_)*(.7+.3*((round(p.x)*7+round(p.y)*13)%10)/9))
    return max(7 if s!=5 else 3.2,h)
_kr=LineString([_lm['W'],(790,-1290)]).buffer(48);BL=[(r,cap(r.centroid,h,s),s) for r,h,s in BL if not r.intersects(_kr)]
for r,h,s in BL:
    p=r.centroid;CK[ci(p.x,p.y)]['b'].append([s,round(h,1)]+[round(v,1) for q in list(r.exterior.coords)[:4] for v in q])
for x,z,k,s in TR:CK[ci(x,z)]['t']+=[round(x,1),round(z,1),k,round(s,2)]
# graf dipadatkan: hanya nod hujung
NM=[''];ni={'':0};EO=[];use={}
def nn(i):
    if i not in use:use[i]=len(use)
    return use[i]
for k,e in enumerate(E):
    w=e['w'];nm=w['nm']
    if nm not in ni:ni[nm]=len(NM);NM.append(nm)
    L=LineString([NP[i] for i in e['n']]);pts=[];
    for i,y in zip(e['n'],e['y']):pts+=[round(NP[i][0],1),round(NP[i][1],1),round(float(y),2)]
    EO.append([nn(e['n'][0]),nn(e['n'][-1]),round(w['w'],2),w['n'],int(w['one']),w['r'],ni[nm],int(e['up']),pts]);m=L.interpolate(.5,normalized=True);CK[ci(m.x,m.y)]['e'].append(k)
out=dict(bb=[round(v,1) for v in(X0,Z0,X1,Z1)],cs=CS,nx=nx,nz=nz,ck=CK,names=NM,e=EO,nn=len(use),mono=[[int(k=='monorail'),[round(v,1) for c in q.coords for v in c]] for q,k in mono],lm=[[t,round(x,1),round(z,1),r,R] for t,x,z,r,R in lmk],river=[[round(v,1) for c in q.simplify(2).coords for v in c] for q,_ in rivers],park=[[round(v,1) for c in q.simplify(4).exterior.coords for v in c] for q in parts(grass) if q.area>900])
s=json.dumps(out,separators=(',',':'));open('../assets/kl.json','w').write(s);print('MB',len(s)/1e6,'segi tiga',tot,'petak',nx,nz)
# gambar semakan
from PIL import Image,ImageDraw
sc=.42;im=Image.new('RGB',(int((X1-X0)*sc),int((Z1-Z0)*sc)),'#c9c4b6');d=ImageDraw.Draw(im);t=lambda q:[((x-X0)*sc,(z-Z0)*sc) for x,z in q]
for g_,c in((grass,'#8fb573'),(pav,'#ded9cc'),(water,'#4a8fb0'),(road,'#55585e')):
    for q in parts(g_):
        d.polygon(t(q.exterior.coords),fill=c)
        for r in q.interiors:pass
for q in parts(road):
    for r in q.interiors:
        d.polygon(t(r.coords),fill='#c9c4b6')
for q in parts(grass):d.polygon(t(q.exterior.coords),fill='#8fb573')
for q in parts(water):d.polygon(t(q.exterior.coords),fill='#4a8fb0')
CO=['#c8683c','#4a7fa8','#e8e8e4','#e8d8b0','#c8b8d8','#a86a4a','#d850a0']
for r,h,s in BL:d.polygon(t(r.exterior.coords),fill=CO[s],outline='#333')
for e in E:
    if e['up']:
        for a,b,ya in zip(e['n'],e['n'][1:],e['y']):d.line(t([NP[a],NP[b]]),fill=(255,int(max(0,200-ya*14)),40),width=max(2,int(e['w']['w']*sc)))
for q,_ in mono:d.line(t(q.coords),fill='#d020d0',width=2)
for tt,x,z,r,R in lmk:d.ellipse([(x-X0-R)*sc,(z-Z0-R)*sc,(x-X0+R)*sc,(z-Z0+R)*sc],outline='red',width=3);d.text(((x-X0)*sc,(z-Z0)*sc),tt,fill='red')
im.save('peta.png')
