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
LD=lambda f:json.load(__import__('gzip').open('data/'+f+'.json.gz','rt'))['elements']
from shapely.ops import polygonize
def geoP(e):
    if e['type']=='way':
        g=e.get('geometry') or []
        if len(g)<4 or g[0]!=g[-1]:return None
        return Polygon([P(q['lon'],q['lat']) for q in g]).buffer(0)
    o=[];i=[]
    for m in e.get('members',[]):
        g=m.get('geometry') or []
        if len(g)>1:(i if m.get('role')=='inner' else o).append(LineString([P(q['lon'],q['lat']) for q in g]))
    f=lambda L:unary_union(list(polygonize(unary_union(L)))) if L else Polygon()
    return f(o).difference(f(i)).buffer(0) if o else None
F=[]
for e in LD('jalan'):
    g=e.get('geometry')
    if e['type']!='way' or not g or len(g)<2:continue
    F.append(dict(properties=e['tags'],geometry=dict(type='LineString',coordinates=[(q['lon'],q['lat']) for q in g])))
KWr=LD('kawasan');KW=[(e['tags'],geoP(e)) for e in KWr];KW=[(t,g) for t,g in KW if g is not None and not g.is_empty]
KWL=[(e['tags'],[P(q['lon'],q['lat']) for q in e['geometry']]) for e in KWr if e['type']=='way']
LW={'motorway':3,'trunk':3,'primary':3,'secondary':2,'tertiary':2,'residential':1,'unclassified':1,'living_street':1,'service':1}
RK={'motorway':6,'trunk':5,'primary':4,'secondary':3,'tertiary':2,'residential':1,'unclassified':1,'living_street':0,'service':0}
nodes={};NP=[];ways=[]
def nid(p,ly):
    k=(round(p[0],1),round(p[1],1))
    if k not in nodes:nodes[k]=len(NP);NP.append(p)
    return nodes[k]
woods=[];aisle=[];foot=[];pedA=[];rels=[];rivers=[];waters=[];parks=[];mono=[];ped=[]
def parts(g):return [g] if g.geom_type in('LineString','Polygon') else [q for q in getattr(g,'geoms',[]) if q.geom_type in('LineString','Polygon')]
for f in F:
    p=f['properties'];g=f['geometry']
    L=LineString([P(*c) for c in g['coordinates']])
    if p.get('railway') in('monorail','light_rail'):
        if p.get('tunnel')!='yes':mono+=[(q,p['railway']) for q in parts(L.simplify(.4).intersection(BB))]
        continue
    h=p.get('highway');tn=p.get('tunnel')=='yes'
    if p.get('railway')=='rail' and not tn and p.get('bridge') in(None,'no'):rels+=parts(L.simplify(.3).intersection(BB));continue
    try:ly0=int(p.get('layer','0'))
    except:ly0=0
    if h in('footway','path','steps','cycleway'):
        if p.get('tunnel') is None and ly0==0 and p.get('bridge') is None and p.get('indoor')!='yes' and not p.get('level'):foot.append(L)
        continue
    if h=='service' and p.get('service')=='parking_aisle' and not tn and ly0==0 and p.get('indoor')!='yes':aisle.append(L)
    if h=='pedestrian' and p.get('area')=='yes':
        if not tn and ly0==0 and len(g['coordinates'])>3:pedA.append(Polygon([P(*c) for c in g['coordinates']]).buffer(0))
        continue
    if h!='pedestrian' and (h or '').replace('_link','') not in LW:continue
    if h=='pedestrian' and (tn or ly0!=0):continue
    if h=='service' and (tn or p.get('service')=='parking_aisle' or (ly0!=0 and p.get('bridge') is None) or p.get('indoor')=='yes' or L.length<9 or (p.get('service')=='driveway' and L.length<22)):continue
    if h=='pedestrian':ped+=parts(L.intersection(BB));continue
    b=h.replace('_link','');one=p.get('oneway')=='yes' or p.get('junction')=='roundabout' or h=='motorway'
    try:n=int(p.get('lanes','0').split(';')[0])
    except:n=0
    if not n:n=1 if '_link' in h else LW[b]*(1 if one else 2)
    if not one:n=max(n,2)
    w=max(n*3.25+.9,5.2 if one else 6.8)
    if h=='service':n=1;w=4.4 if one or p.get('service') else 5.4
    try:ly=int(p.get('layer','0'))
    except:ly=0
    br=p.get('bridge') not in(None,'no')
    co=[P(*c) for c in g['coordinates']]
    if p.get('oneway')=='-1':co=co[::-1];one=True
    if tn:
        d=[]
        for a_,b_ in zip(co,co[1:]):
            k_=max(1,int(math.dist(a_,b_)//9));d+=[(a_[0]+(b_[0]-a_[0])*i/k_,a_[1]+(b_[1]-a_[1])*i/k_) for i in range(k_)]
        co=d+[co[-1]]
    ways.append(dict(tn=tn,sv=h=='service',co=co,w=w,n=n,one=one,r=RK[b]+(0 if '_link' not in h else -.5),nm=p.get('name') or p.get('ref') or '',br=br,ly=-1 if tn else ly if br or ly>0 else 0,lk='_link' in h))
for t,g in KW:
    q=g.intersection(BB)
    if t.get('natural')=='water' or t.get('waterway')=='riverbank':waters+=parts(q)
    elif t.get('leisure') in('park','garden','pitch','playground','golf_course','stadium') or t.get('landuse') in('grass','forest','meadow','recreation_ground','cemetery','greenfield','greenery','village_green','flowerbed') or t.get('natural') in('wood','scrub','shrubbery','grassland'):
        parks+=[z for z in parts(q) if z.geom_type=='Polygon' and z.area>12]
        if t.get('landuse')=='forest' or t.get('natural')in('wood','scrub'):woods+=parts(q)
wu=unary_union(waters)
for t,c in KWL:
    if t.get('waterway') in('river','stream') and t.get('tunnel') is None and len(c)>1:
        for q in parts(LineString(c).intersection(BB)):
            if q.length>3 and q.buffer(2).intersection(wu).area<q.buffer(2).area*.4:rivers.append((q,t.get('name','') if t['waterway']=='river' else 'x'))
RD=lambda c:(round(c[0],1),round(c[1],1))
ek=set(RD(c) for w in ways if w['tn'] for c in(w['co'][0],w['co'][-1]))
for _ in range(3):
    ad=set()
    for w in ways:
        if not w['tn'] and not w.get('dn') and not w['sv'] and any(RD(c) in ek for c in(w['co'][0],w['co'][-1])):
            co=w['co'];d=[]
            for a_,b_ in zip(co,co[1:]):
                k_=max(1,int(math.dist(a_,b_)//9));d+=[(a_[0]+(b_[0]-a_[0])*i/k_,a_[1]+(b_[1]-a_[1])*i/k_) for i in range(k_)]
            w['co']=d+[co[-1]];w['dn']=1
            for c in(co[0],co[-1]):ad.add(RD(c))
    ek|=ad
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
        if j==i or o['w']['ly']>=e['w']['ly'] or o['w']['tn'] or set(o['n'])&set(e['n']):continue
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
# terowong: turun dari simpang aras tanah, paling dalam 5.8 m
def _dj(src):
    D={k:0 for k in src};q=[(0,k) for k in D];heapq.heapify(q)
    while q:
        d,k=heapq.heappop(q)
        if d>D[k]:continue
        for b,l in adj[k]:
            if d+l<D.get(b,1e9) and d+l<900:D[b]=d+l;heapq.heappush(q,(d+l,b))
    return D
tnN=set(i for e in E if e['w']['tn'] for i in e['n']);dg=C.Counter()
for e in E:
    if not e['w']['tn']:dg[e['n'][0]]+=1;dg[e['n'][-1]]+=1
GJ=[k for k in range(len(NP)) if dg[k]>2 or Hn[k]>.05]
Dj=_dj(GJ);Dt=_dj(tnN);SD=.12
for k in range(len(NP)):
    if Hn[k]<.05 and k in Dt:
        y=min(5.8,SD*Dj.get(k,1e9),max(0,5.8-SD*Dt[k]))
        if y>.12:Hn[k]=-y
_dn=set(k for k in range(len(NP)) if Hn[k]<-.1);_sn=set()
for k in list(_dn):
    if k in _sn:continue
    st=[k];_sn.add(k);cp=[]
    while st:
        q=st.pop();cp.append(q)
        for b,_ in adj[q]:
            if b in _dn and b not in _sn:_sn.add(b);st.append(b)
    if min(Hn[q] for q in cp)>-4.9:
        for q in cp:Hn[q]=0
_z=[k for k in range(len(NP)) if Hn[k]>-.1 and any(Hn[b]<-.1 for b,_ in adj[k])]
_D=_dj(_z)
for k in range(len(NP)):
    if Hn[k]<-.1:Hn[k]=max(Hn[k],-.135*_D.get(k,1e9))
def _ats(e,f,pt):
    n=e['n'];b=None
    for a,c in zip(n,n[1:]):
        A,B=NP[a],NP[c];l=math.dist(A,B) or 1;t=min(1,max(0,((pt[0]-A[0])*(B[0]-A[0])+(pt[1]-A[1])*(B[1]-A[1]))/l/l));d=math.dist(pt,(A[0]+(B[0]-A[0])*t,A[1]+(B[1]-A[1])*t))
        if b is None or d<b[0]:b=(d,Hn[a]*(1-t)+Hn[c]*t)
    return b
_w=C.defaultdict(float)
for e in E:
    for i in e['n']:_w[i]=max(_w[i],e['w']['w'])
for it in range(5):
    ch=0
    for k in range(len(NP)):
        if Hn[k]<.1:continue
        p=NP[k]
        for j in tree.query(Point(p).buffer(_w[k]/2+4)):
            e=E[j]
            if k in e['n'] or max(Hn[i] for i in e['n'])<.1:continue
            d,y=_ats(e,None,p)
            if d<(_w[k]+e['w']['w'])/2-.3 and Hn[k]+.04<y<Hn[k]+2.6:
                ch+=1;Hn[k]=y
    pq=[(-Hn[k],k) for k in range(len(NP)) if Hn[k]>.1];heapq.heapify(pq)
    while pq:
        h,k=heapq.heappop(pq);h=-h
        if h<Hn[k]-1e-6:continue
        for b,d in adj[k]:
            v=h-d*.095
            if v>Hn[b]+.01 and Hn[b]>-.1:Hn[b]=v;heapq.heappush(pq,(-v,b))
    print('samakan',it,ch)
    if not ch:break
print('terowong nod',len(tnN),'dalam',round(Hn.min(),1),(Hn<-4.9).sum())
for e in E:
    y=[Hn[i] for i in e['n']];e['y']=y;e['up']=max(y)>.35 or min(y)<-.3;e['dn']=min(y)<-.3
# jalan aras tanah
g=[LineString([NP[i] for i in e['n']]).buffer(e['w']['w']/2,cap_style='round',quad_segs=4,join_style='round') for e in E if not e['up'] or (min(e['y'])<.3 and not e['dn'])]
paritL=[]
for e in E:
    if not e['dn']:continue
    run=[]
    for i,y in zip(e['n'],list(e['y'])+[0]):
        if y>-.05:run.append(NP[i])
        else:
            if len(run)>1:g.append(LineString(run).buffer(e['w']['w']/2,cap_style='flat'))
            run=[]
    if len(run)>1:g.append(LineString(run).buffer(e['w']['w']/2,cap_style='flat'))
    for a,b,ya,yb in zip(e['n'],e['n'][1:],e['y'],e['y'][1:]):
        if min(ya,yb)<-.05 and max(ya,yb)>-4.95:paritL.append(LineString([NP[a],NP[b]]).buffer(e['w']['w']/2+.35,cap_style='flat'))
parit=unary_union(paritL)
rendahL=[]
for e in E:
    if e['up'] and not e['dn']:
        for a,b,ya,yb in zip(e['n'],e['n'][1:],e['y'],e['y'][1:]):
            if min(ya,yb)<1 and max(ya,yb)>.04:rendahL.append(LineString([NP[a],NP[b]]).buffer(e['w']['w']/2+.32,cap_style='flat'))
rendah=unary_union(rendahL)
road=unary_union(g).difference(parit).simplify(.12)
rv=[q.buffer(9 if 'Klang' in n else 6.5,cap_style='flat',quad_segs=4) for q,n in rivers];water=unary_union(rv+[q for q in waters if q.area>60]).intersection(BB)
water=water.difference(road.buffer(1.2)).difference(parit).simplify(.3)
mainr=unary_union([LineString([NP[i] for i in e['n']]).buffer(e['w']['w']/2) for e in E if not e['w']['sv'] and not e['up']])
pav=unary_union([mainr.buffer(3.1,quad_segs=3),road.buffer(.5,quad_segs=2)]).difference(road).difference(water).intersection(BB)
upl=unary_union([LineString([NP[i] for i in e['n']]).buffer(e['w']['w']/2+.6,cap_style='flat') for e in E if e['up']])
pav=pav.difference(upl) if False else pav
pedu=unary_union([q.buffer(4) for q in ped]+pedA+[q.buffer(1.1,cap_style='flat',quad_segs=2) for q in foot]).intersection(BB).difference(road).difference(water).difference(pav)
pav=unary_union([pav,pedu]).difference(parit).difference(rendah).simplify(.08)
grass=unary_union(parks).difference(road).difference(pav).difference(water).simplify(.4)
nanas=Point(*P(101.7038,3.1522)).buffer(150).difference(road.buffer(1.5)).difference(pav)
grass=unary_union([grass,nanas]).difference(water).difference(parit).difference(rendah).simplify(.4)
print('luas jalan',road.area/1e6,'pav',pav.area/1e6,'air',water.area/1e6)
# ---------- mercu tanda ----------
lmk=[('W',755,-1152,.707,75),('L',-138,-593,0,40),('Z',-478,646,-.4,46),('X',1522,629,.47,40),('D',-1157,-122,-1.77,20),('J',-1032,-155,-1.89,40)]
# ---------- bangunan ----------
from shapely import prepared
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
def num(v):
    try:return float(str(v).split(';')[0].split()[0].replace('m','').replace(',','.'))
    except:return 0
woodu=unary_union(woods+[nanas])
passR=unary_union([LineString([NP[i] for i in e['n']]).buffer(e['w']['w']/2+.5,cap_style='flat') for e in E if not e['w']['tn']])
mainL=[LineString([NP[i] for i in e['n']]) for e in E if e['w']['r']>=1 and not e['w']['tn']];mainT=STRtree(mainL)
# mercu tanda terkenal: guna tapak sebenar, model khas dalam L6.js
# mercu tanda terkenal: guna tapak sebenar, model khas dalam L6.js
LBI={28271276:('PV','Jalan Bukit Bintang'),1322901688:('TS','Jalan Imbi'),23064354:('SG','Jalan Tuanku Abdul Rahman'),585264338:('MN','Jalan Perdana'),624207709:('RS','Jalan Sultan Hishamuddin'),624207710:('RS','Jalan Sultan Hishamuddin'),899613220:('KH','Jalan Sultan Hishamuddin'),131640851:('DB','Jalan Sultan Hishamuddin'),23768012:('CM','Jalan Hang Kasturi'),190885803:('L1','Jalan Bukit Bintang'),190885797:('F8','Jalan Bukit Bintang'),28271256:('SW','Jalan Sultan Ismail'),28271270:('LY','Jalan Imbi'),1770441:('SM',None),39907518:('SN',None),659878360:('IA','Jalan Lembah'),863227716:('TM','Jalan Tun Razak'),1113555095:('LL','Jalan Hang Tuah'),23034336:('SU',(1000,-820)),801337963:('SA',(-1300,-110)),1058016980:('QC','Jalan Sultan Ismail')}
LBX={122007489,122007485,546544619,546544618,625734761,585291290,131746462}
NMR=C.defaultdict(list)
for e in E:
    if e['w']['nm']:NMR[e['w']['nm']].append(LineString([NP[i] for i in e['n']]))
LB=[];LBP=[];LBid=set(LBI)|LBX;_g={}
for e in LD('bangunan'):
    if e['id'] in LBid:
        g=geoP(e);_g[e['id']]=max(g.geoms,key=lambda q:q.area) if g.geom_type=='MultiPolygon' else g
def loc(o,q):
    c,s=math.cos(o['r']),math.sin(o['r']);return [[round((x-o['x'])*c-(z-o['z'])*s,2),round((x-o['x'])*s+(z-o['z'])*c,2)] for x,z in q]
def lbmk(k,g,fr):
    c=g.centroid if k not in('SM',) else g.minimum_rotated_rectangle.centroid;ob=list(g.minimum_rotated_rectangle.exterior.coords);best=None
    for a,b in zip(ob,ob[1:]):
        m=((a[0]+b[0])/2,(a[1]+b[1])/2);n=(m[0]-c.x,m[1]-c.y);l=math.hypot(*n) or 1;M=Point(m[0]+n[0]/l*3,m[1]+n[1]/l*3)
        if isinstance(fr,tuple):d=M.distance(Point(fr))
        elif fr in NMR:d=min(q.distance(M) for q in NMR[fr])
        else:d=mainL[mainT.nearest(M)].distance(M)-math.dist(a,b)*.1
        if best is None or d<best[0]:best=(d,math.atan2(n[0],n[1]))
    q=g.simplify(.5);o=dict(k=k,x=round(c.x,2),z=round(c.y,2),r=round(best[1],4));o['p']=loc(o,list(q.exterior.coords)[:-1]);return o
for i,(k,fr) in LBI.items():
    if i not in _g:print('LB TIADA',i);continue
    g=_g[i]
    if k not in('SM','SA'):
        q=g.difference(upl.buffer(.4)).difference(passR.buffer(-.3) if k in('PV','TS','LL','TM','QC','SW') else Polygon())
        g=max(parts(q),key=lambda z:z.area)
    if fr is not None and not isinstance(fr,tuple) and fr not in NMR:print('jalan tiada',k,fr)
    o=lbmk(k,g,fr);LBP.append(_g[i])
    if k=='TS':o['q']=[loc(o,list(_g[j].simplify(.6).exterior.coords)[:-1]) for j in(546544619,546544618)]
    if k in('PV','SU'):o['f']=loc(o,[dict(PV=(888,-92),SU=(850,-1015))[k]])[0]
    if k=='MN':o['m']=loc(o,[(-1466,649)])[0]
    if i==624207709:o['t']=[loc(o,[(x,z)])[0]+[r] for x,z,r in[(-1266,760.5,4.4),(-1297.5,798.5,4.6),(-1304,823,8),(-1313.5,855,8.4),(-1320,889,8),(-1331,909.7,4.6),(-1326,954.3,4.6),(-1306.5,960.8,4.4)]]
    if k=='SM':
        a=_g[131746462].minimum_rotated_rectangle;v=list(a.exterior.coords);v=loc(o,v);L1=math.dist(v[0],v[1]);L2=math.dist(v[1],v[2]);u=(v[0],v[1]) if L1>L2 else (v[1],v[2]);l=max(L1,L2);ca=loc(o,[(a.centroid.x,a.centroid.y)])[0]
        ux,uz=(u[1][0]-u[0][0])/l,(u[1][1]-u[0][1])/l;o['a']=dict(x=ca[0],z=ca[1],ux=ux,uz=uz,nx=uz,nz=-ux,l=l,w=min(L1,L2),n=9)
    LB.append(o)
gm=unary_union([_g[625734761],_g[585291290]]);o=dict(k='MB',x=round(gm.centroid.x,2),z=round(gm.centroid.y,2),r=0,p=[]);o['q']=[loc(o,list(_g[j].minimum_rotated_rectangle.exterior.coords)[:4]) for j in(625734761,585291290)];LB.append(o);LBP.append(gm)
_s=[(308,-1541),(317,-1544),(335,-1523),(383,-1465),(414,-1476),(445,-1488),(466,-1454),(475,-1423)]
LB.append(dict(k='SB',x=383,z=-1465,r=0,y=13.5,p=[[x-383,z+1465] for x,z in _s]))
_q=[LineString([P(*c) for c in f['geometry']['coordinates']]) for f in F if f['properties'].get('name')=='Jalan Petaling']
if _q:
    pts=[c for l in _q for c in l.coords];pts=[c for c in pts if abs(c[0]+818)<90 and abs(c[1]-401)<230];a=min(pts,key=lambda c:c[1]);b=max(pts,key=lambda c:c[1]);print('petaling',a,b)
    for u,v in((a,b),(b,a)):
        r=math.atan2(u[0]-v[0],u[1]-v[1]);LB.append(dict(k='PS',x=round(u[0],2),z=round(u[1],2),r=round(r,4),w=5.2,p=[]))
LBU=unary_union(LBP);LBpr=prepared.prep(LBU.buffer(.5));print('mercu terkenal',[o['k'] for o in LB])
raw=[]
for e in LD('bangunan'):
    g=geoP(e)
    if g is None or g.is_empty:continue
    if g.geom_type=='MultiPolygon':g=max(g.geoms,key=lambda q:q.area)
    if g.geom_type!='Polygon' or g.area<14 or not BB.contains(g.centroid):continue
    if e['id'] in LBid:continue
    _t=e['tags']
    if LBpr.intersects(g) and num(_t.get('height'))<60 and num(_t.get('building:levels'))<18 and g.intersection(LBU).area>g.area*.5:continue
    if LBpr.contains(g.representative_point()) and ('building:part' in _t or _t.get('building') in('roof','yes') or not _t.get('height')) and 'Residence' not in _t.get('name','') and 'Tower' not in _t.get('name',''):continue
    raw.append((e['tags'],g))
NEAR=lambda c,x,z,r:math.hypot(c.x-x,c.y-z)<r
ZT=dict(kgbaru=(2,2.4),cina=(3,3.4),chowkit=(3,4),pudu=(3,4),bb=(3,5),taman=(2,3))
R_=[]
for t,g in raw:
    c=g.centroid;n=t.get('name','');h=num(t.get('height'));isp='building:part' in t and 'building' not in t
    if NEAR(c,755,-1152,95) and (isp or 'Berkembar' in n or n.startswith('Tower ')):continue
    if NEAR(c,-138,-593,45) or (NEAR(c,-478,646,60) and (h>120 or 'Merdeka' in n)) or n=='The Exchange 106' or NEAR(c,-1032,-155,42):continue
    if NEAR(c,-1170,-124,95) and isp or (NEAR(c,-1170,-124,110) and g.area<60):continue
    if isp and num(t.get('min_height'))==0 and h==0 and not num(t.get('building:levels')):continue
    R_.append([t,g,isp])
pt=[(i,g) for i,(t,g,p) in enumerate(R_) if p];ptT=STRtree([g for _,g in pt]);drop=set()
for i,(t,g,p) in enumerate(R_):
    if p:continue
    q=[pt[j][1] for j in ptT.query(g) if num(R_[pt[j][0]][0].get('min_height'))<3 and pt[j][1].representative_point().within(g)]
    if q and unary_union(q).intersection(g).area>g.area*.55:drop.add(i)
# buang tapak bertindih sama
BL=[];BP_=[];cntB=C.Counter()
def tinggi(t,g,z):
    h=num(t.get('height'));lv=num(t.get('building:levels'))
    if h:return h
    if lv:return lv*(3.1 if lv>12 else 3.4)+.8
    b=t.get('building') or 'yes';A=g.area;rn=random.random()
    if b in('house','detached','bungalow','semidetached_house'):return 5.6 if rn<.6 else 3.4
    if b=='terrace':return 7.4
    if b in('apartments','residential','dormitory'):return random.choice([17,20.6,34,48]) if A>350 else 13.6
    if b=='hotel':return random.uniform(28,62) if A>400 else 17
    if b=='office':return random.uniform(30,75) if A>700 else 17
    if b in('shed','garage','service','hut','kiosk','toilets','guardhouse'):return 3.3
    if b in('school','mosque','church','temple','public','civic','university','college'):return 10.6
    if b in('parking',):return 14
    if b in('retail',) and A>2500:return 19
    if b=='construction':return 12
    if A<60:return 3.4 if rn<.6 else 6.8
    if z in ZT and A<900:lo,hi=ZT[z];return round(random.uniform(lo,hi))*3.4+.6
    if A<420:return round(random.uniform(2,4))*3.4+.6
    if A<1500:return round(random.uniform(3,7))*3.4
    return round(random.uniform(4,9))*3.4
def gaya(t,g,h,z):
    b=t.get('building') or t.get('building:part') or 'yes';A=g.area
    if 'Sultan Abdul Samad' in t.get('name',''):return 8
    if b.startswith('yes;roof') or b in('roof','carport','canopy'):return 7
    if b in('house','detached','bungalow','semidetached_house') or (z in('kgbaru','taman') and h<8 and A<260 and b=='yes'):return 5
    if b in('apartments','residential','dormitory'):return 3 if h>22 else 4
    if (t.get('shop')=='mall' or b in('retail','mall','supermarket')) and A>2200:return 6
    if h<=18.5 and A<1300 and b not in('school','hospital','train_station','parking','office'):return 0
    r=(int(g.centroid.x*7)+int(g.centroid.y*13))%10
    if b=='hotel':return 2 if r<5 else 3
    if b=='parking':return 9
    if h>70:return 1 if r<5 else 3 if r<8 else 2
    if h>30:return [1,1,2,2,2,3,3,3,2,1][r] if b in('commercial','office','yes') else 3
    return 2 if r<8 else 9
ce0=lambda q:abs(q.centroid.x)+abs(q.centroid.y)
BP_+=[q for q in LBP];used=[];nbT=STRtree([g for t,g,p in R_]);mainP=prepared.prep(mainr);allT=[]
for i,(t,g,p) in sorted(enumerate(R_),key=lambda q:-q[1][1].area):
    if i in drop:continue
    c=g.centroid;z=zon(c.x,c.y);h=tinggi(t,g,z);h0=num(t.get('min_height')) or num(t.get('building:min_level'))*3.4;s=gaya(t,g,h,z)
    ly=num(t.get('layer'))
    if s==7:
        h0=(5.3 if mainP.intersects(g) else 3.4) if not h0 else h0;h=max(h0+.3,min(h if num(t.get('height')) else h0+.35,h0+1.2))
    elif not h0 and (ly>=1 or t.get('building')=='bridge'):h0=5.6;h=max(h,h0+3.4)
    if h<=h0:continue
    q=g
    if h0<4.5 and s!=7:
        q=g.difference(passR)
        if h>2:q=q.difference(upl.buffer(.2))
        q=q.difference(parit).difference(LBU)
        if q.area<g.area*.97:q=q.buffer(-.4,join_style='mitre').buffer(.4,join_style='mitre')
    if s==7:q=g.difference(upl.buffer(.5)) if upl.intersects(g) else g
    for q in parts(q):
        if q.geom_type!='Polygon' or q.area<14:continue
        q=q.simplify(.45 if q.area<900 else .8)
        if q.geom_type!='Polygon' or q.is_empty or q.area<14:continue
        A=q.area;ob=q.minimum_rotated_rectangle
        if ob.geom_type!='Polygon':continue
        oc=list(ob.exterior.coords)[:4];a_=math.dist(oc[0],oc[1]);b_=math.dist(oc[1],oc[2]);rect=A/ob.area
        s_=s
        dp=min(a_,b_);jr=sum(1 for j in nbT.query(q.buffer(.7)) if j!=i and R_[j][1].distance(q)<.7 and R_[j][1].area<1500)
        kd=s==0 and dp<=34 and A<2600 and (jr>=1 or max(a_,b_)>2.4*dp or t.get('building') in('terrace','retail'))
        if s==0 and not kd:s_=[9,2,4,9][(int(ce0(q)*7))%4]
        if kd and h0==0 and h>=6 and rect>.86 and min(a_,b_)>4.2 and max(a_,b_)<140 or s==5 and rect>.8 and min(a_,b_)>4 and h0==0 or s in(1,2,3) and rect>.94 and h0==0 and min(a_,b_)>9 and not p and h>16:
            best=None
            for k in range(4):
                m=((oc[k][0]+oc[(k+1)%4][0])/2,(oc[k][1]+oc[(k+1)%4][1])/2);n_=(m[0]-c.x,m[1]-c.y);l=math.hypot(*n_) or 1;M=Point(m[0]+n_[0]/l*2,m[1]+n_[1]/l*2)
                j=mainT.nearest(M);dd=min(60,mainL[j].distance(M));L_=math.dist(oc[k],oc[(k+1)%4]);sc_=dd-min(L_,40)*.22
                if best is None or sc_<best[0]:best=(sc_,k)
            k=best[1];pp=[oc[(k+i_)%4] for i_ in range(4)]
            rec=[s_,round(h,1)]+[round(v,1) for w_ in pp for v in w_];cntB['kotak',s_]+=1
        else:
            if s_==5 or (s_==0 and h<5):s_=9
            cc=list(q.exterior.coords)[:-1]
            if sum((x2-x1)*(y2+y1) for (x1,y1),(x2,y2) in zip(cc,cc[1:]+cc[:1]))>0:cc=cc[::-1]
            rec=[10+s_,round(h,1),round(h0,1)]+[round(v,1) for w_ in cc for v in w_];cntB['poli',s_]+=1
        ce=q.representative_point();BL.append((ce.x,ce.y,rec))
        if h0<14:BP_.append(q)
print('bangunan',len(BL),cntB,'buang',len(drop))
bT=STRtree(BP_)
def bhit(x,z,r):
    q=Point(x,z).buffer(r)
    return any(BP_[j].intersects(q) for j in bT.query(q))
# pokok, lintasan, lampu isyarat dan tempat sebenar
RT=[];ZB=[];SG=[];TMP=[];PL=C.defaultdict(list);eT=STRtree(lines)
for e in LD('tempat'):
    t=e['tags'];q=e.get('center',e);x,z=P(q['lon'],q['lat'])
    if not BB.contains(Point(x,z)):continue
    if t.get('natural')=='tree':
        if not bhit(x,z,.5):RT.append((x,z,2 if 'palm' in (t.get('genus','')+t.get('species','')+t.get('leaf_type','')).lower() else random.choice([0,0,1]),random.uniform(.9,1.35)))
    elif t.get('highway') in('crossing','traffic_signals'):
        j=eT.nearest(Point(x,z));j=int(j)
        if lines[j].distance(Point(x,z))<1.2 and not E[j]['up'] and not E[j]['w']['sv']:
            if t['highway']=='crossing' and t.get('crossing') not in('unmarked','no'):ZB.append([j,round(lines[j].project(Point(x,z)),1)])
            if t['highway']=='traffic_signals' or t.get('crossing')=='traffic_signals':SG.append([j,round(lines[j].project(Point(x,z)),1)])
    if t.get('name'):PL[t['name']].append((x,z,t))
print('lintasan',len(ZB),'isyarat',len(SG),'pokok sebenar',len(RT))
for n,k in [('KLCC','Suria KLCC'),('Pavilion','Pavilion Kuala Lumpur'),('Dataran Merdeka','Dataran Merdeka'),('Petaling Street','Jalan Petaling'),('Central Market','Pasar Seni'),('Masjid Jamek','Masjid Jamek Kuala Lumpur'),('Menara KL','Menara Kuala Lumpur'),('Merdeka 118',(-478,646)),('Jalan Alor','Jalan Alor'),('TRX','The Exchange TRX'),('Berjaya Times Square','Berjaya Times Square'),('Bukit Bintang','Lot 10'),('Sungei Wang','Sungei Wang Plaza'),('Low Yat','Plaza Low Yat'),('LaLaport BBCC','LaLaport Bukit Bintang City Centre'),('Sogo','Sogo'),('Quill City Mall','Quill City Mall'),('Masjid Negara','Masjid Negara'),('Muzium Kesenian Islam','Muzium Kesenian Islam Malaysia'),('Muzium Negara','Muzium Negara'),('Kampung Baru','Masjid Jamek Kampung Baru'),('Pintasan Saloma','Pintasan Saloma'),('Chow Kit',P(101.6983,3.1625)),('Pasar Pudu','Pasar Pudu'),('LRT Pudu','AG10 SP10 Pudu'),('LRT Hang Tuah','AG9 SP9 Hang Tuah'),('LRT Dang Wangi','KJ12 Dang Wangi'),('LRT Ampang Park','KJ9 Ampang Park'),('Stesen Kereta Api KL',P(101.6935,3.1396)),('Hospital Tung Shin','Hospital Tung Shin'),('Dayabumi',(-1215,280)),('Stadium Merdeka',(-468,908)),('Menara Maybank',(-622,19))]:
    q=k if isinstance(k,tuple) else (PL.get(k) or [None])[0]
    if q is None:print('TIADA',n);continue
    TMP.append([n,round(q[0],1),round(q[1],1)])
print('tempat',len(TMP))
# pokok tepi jalan
TR=[]
for e in E:
    if e['up'] or e['w']['sv'] or e['w']['r']<1:continue
    L=LineString([NP[i] for i in e['n']]);t=8
    while t<L.length-6:
        p=L.interpolate(t);q=L.interpolate(t+.5);dx,dz=q.x-p.x,q.y-p.y;m=math.hypot(dx,dz) or 1
        for s in(1,-1):
            x,z=p.x-dz/m*s*(e['w']['w']/2+2.3),p.y+dx/m*s*(e['w']['w']/2+2.3);pt=Point(x,z)
            if random.random()<.3:TR.append((x,z,random.choice([0,0,1,1,2]),random.uniform(.9,1.5)))
        t+=random.uniform(12,17)
rp=prepared.prep(road.buffer(1.4));wp=prepared.prep(water.buffer(.5));TR=[t for t in TR if not rp.contains(Point(t[0],t[1])) and not wp.contains(Point(t[0],t[1])) and not bhit(t[0],t[1],1.2)]
TR+=RT
_b0=BB.difference(unary_union([road.buffer(2),pav,water,grass,parit]+[L.buffer(9) for L in aisle]+[g.buffer(7,quad_segs=2) for g in BP_]+[g for t,g in KW if t.get('landuse') in('commercial','retail','construction','brownfield','railway')]))
rmB=_b0
padang=prepared.prep(unary_union([g for t,g in KW if t.get('leisure') in('pitch','stadium','playground')]+[Point(-1262,-126).buffer(85)]))
kp=prepared.prep(unary_union([Point(x,z).buffer(R*.8) for t,x,z,r,R in lmk]))
for q in parts(grass)+[q for q in parts(rmB) if q.geom_type=='Polygon' and q.area>40]:
    b=q.bounds;n=int(q.area/(60 if q.distance(woodu)<1 else 420));pp=prepared.prep(q)
    for _ in range(n):
        x,z=random.uniform(b[0],b[2]),random.uniform(b[1],b[3])
        if not padang.contains(Point(x,z)) and pp.contains(Point(x,z)) and not kp.contains(Point(x,z)) and not bhit(x,z,2):TR.append((x,z,random.choice([0,0,1,1,3]),random.uniform(1.1,1.9)))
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
kerb=road.boundary;blk0=BB.difference(unary_union([road,pav,water,grass,parit,rendah]))
_lk=unary_union([L.buffer(8.5,quad_segs=2) for L in aisle]+[LineString([NP[i] for i in e['n']]).buffer(e['w']['w']/2+1.5,quad_segs=2) for e in E if e['w']['sv'] and not e['up']]).buffer(1).buffer(-1)
_tn=unary_union([g for t,g in KW if t.get('landuse') in('construction','brownfield','railway')])
_kb=unary_union([unary_union([g for g in BP_]).buffer(6.5,quad_segs=2)]+[g for t,g in KW if t.get('landuse') in('commercial','retail')]).buffer(3,quad_segs=2).buffer(-3,quad_segs=2)
tarA=blk0.intersection(_lk).simplify(.4);r1=blk0.difference(_lk);tanA=r1.intersection(_tn).simplify(.4);r1=r1.difference(_tn);pvA=r1.intersection(_kb).simplify(.4);rmA=r1.difference(_kb).simplify(.4)
print('lot tar',round(tarA.area),'tanah',round(tanA.area),'turap',round(pvA.area),'rumput',round(rmA.area))
for j in range(nz):
    for i in range(nx):
        ox,oz=X0+i*CS,Z0+j*CS;bx=box(ox,oz,min(X1,ox+CS),min(Z1,oz+CS));c={'x':round(ox+CS/2,2),'z':round(oz+CS/2,2)}
        for k,g_ in(('r',road),('p',pav),('g',grass),('w',water),('q',pvA),('a',tarA),('e',tanA),('h',rmA)):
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
        c['b']=[];c['t']=[];c['ed']=[];CK.append(c)
ci=lambda x,z:min(nz-1,max(0,int((z-Z0)//CS)))*nx+min(nx-1,max(0,int((x-X0)//CS)))
for b_ in BL:CK[ci(b_[0],b_[1])]['b'].append(b_[2])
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
    EO.append([nn(e['n'][0]),nn(e['n'][-1]),round(w['w'],2),w['n'],int(w['one']),w['r'],ni[nm],(2 if e['w']['tn'] else 1 if e['up'] else 0),pts]);m=L.interpolate(.5,normalized=True);CK[ci(m.x,m.y)]['ed'].append(k)
out=dict(bb=[round(v,1) for v in(X0,Z0,X1,Z1)],cs=CS,nx=nx,nz=nz,ck=CK,names=NM,e=EO,nn=len(use),rel=[[round(v,1) for c in q.coords for v in c] for q in rels],tm=TMP,lb=LB,zb=ZB,sg=SG,mono=[[int(k=='monorail'),[round(v,1) for c in q.coords for v in c]] for q,k in mono],lm=[[t,round(x,1),round(z,1),r,R] for t,x,z,r,R in lmk],river=[[round(v,1) for c in q.simplify(2).coords for v in c] for q,_ in rivers],park=[[round(v,1) for c in q.simplify(4).exterior.coords for v in c] for q in parts(grass) if q.area>900])
s=json.dumps(out,separators=(',',':'));open('../assets/kl4.json','w').write(s);print('MB',len(s)/1e6,'segi tiga',tot,'petak',nx,nz)
# gambar semakan
from PIL import Image,ImageDraw
sc=.6;im=Image.new('RGB',(int((X1-X0)*sc),int((Z1-Z0)*sc)),'#c9c4b6');d=ImageDraw.Draw(im);t=lambda q:[((x-X0)*sc,(z-Z0)*sc) for x,z in q]
for g_,c in((grass,'#8fb573'),(pav,'#ded9cc'),(water,'#4a8fb0'),(road,'#55585e')):
    for q in parts(g_):
        d.polygon(t(q.exterior.coords),fill=c)
        for r in q.interiors:pass
for q in parts(road):
    for r in q.interiors:
        d.polygon(t(r.coords),fill='#c9c4b6')
for q in parts(grass):d.polygon(t(q.exterior.coords),fill='#8fb573')
for q in parts(water):d.polygon(t(q.exterior.coords),fill='#4a8fb0')
CO=['#c8683c','#4a7fa8','#e8e8e4','#e8d8b0','#c8b8d8','#a86a4a','#d850a0','#999999','#a8573a','#bbbbaa']
for x_,z_,b_ in BL:
    c=b_[3:] if b_[0]>9 else b_[2:];d.polygon(t(list(zip(c[::2],c[1::2]))),fill=CO[b_[0]%10],outline='#333')
for e in E:
    if e['up']:
        for a,b,ya in zip(e['n'],e['n'][1:],e['y']):d.line(t([NP[a],NP[b]]),fill=(255,int(max(0,200-ya*14)),40) if ya>=0 else '#4030ff',width=max(2,int(e['w']['w']*sc)))
for q,_ in mono:d.line(t(q.coords),fill='#d020d0',width=2)
for tt,x,z,r,R in lmk:d.ellipse([(x-X0-R)*sc,(z-Z0-R)*sc,(x-X0+R)*sc,(z-Z0+R)*sc],outline='red',width=3);d.text(((x-X0)*sc,(z-Z0)*sc),tt,fill='red')
im.save('peta.png')
