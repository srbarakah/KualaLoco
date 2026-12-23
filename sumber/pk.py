# kereta parkir di tempat letak kereta sebenar dan tepi jalan kecil, serta model ringkas
import json,math,random,base64,numpy as np
from shapely.geometry import Polygon,LineString,box
from shapely.strtree import STRtree
random.seed(8);LA0,LO0=3.1475,101.7050;KX=111320*math.cos(math.radians(LA0));KZ=110574
D=json.load(open('kl.json'));bb=D['bb'];B=[]
for c in D['ck']:
    for b in c['b']:
        if b[0]==17:continue
        v=b[3:] if b[0]>9 else b[2:];B.append(Polygon(list(zip(v[::2],v[1::2]))).buffer(0))
for o in D['lb']:
    if o['p'] and o['k'] not in('SB',):
        c,s=math.cos(o['r']),math.sin(o['r']);B.append(Polygon([(o['x']+a*c+b*s,o['z']-a*s+b*c) for a,b in o['p']]).buffer(0)) if len(o['p'])>2 else None
B=[b for b in B if not b.is_empty];bT=STRtree(B);R=[];RI=[]
for e in D['e']:
    p=e[8];R.append(LineString([(p[i],p[i+1]) for i in range(0,len(p),3)]).buffer(e[2]/2-.1,cap_style=2));RI.append(e)
rT=STRtree(R);W=[b for b in B]
KD=['hatch','sedan','hatch','mpv','suv','sedan','hatch','pikap','van','mpv'];out=[];ob=[];
grid={}
def cuba(x,z,h):
    if not(bb[0]+4<x<bb[2]-4 and bb[1]+4<z<bb[3]-4):return 0
    s,c=math.sin(h),math.cos(h);q=Polygon([(x+c*a+s*b,z-s*a+c*b) for a,b in((-1,-2.3),(1,-2.3),(1,2.3),(-1,2.3))])
    if any(B[j].intersects(q) for j in bT.query(q)) or any(R[j].intersects(q) for j in rT.query(q)):return 0
    k=(int(x//6),int(z//6))
    for i in(-1,0,1):
        for j in(-1,0,1):
            for o in grid.get((k[0]+i,k[1]+j),[]):
                if o.intersects(q):return 0
    grid.setdefault(k,[]).append(q);out.append([round(x,1),round(z,1),round((h+(math.pi if random.random()<.4 else 0))%(2*math.pi),2),random.randrange(10),random.randrange(9)]);return 1
A=0
for e in json.load(open('data2/jalan.json'))['elements']:
    t=e.get('tags',{});g=e.get('geometry')
    if not g or t.get('highway')!='service' or t.get('service')!='parking_aisle' or t.get('tunnel') or t.get('layer','0')!='0' or t.get('indoor')=='yes':continue
    L=LineString([((q['lon']-LO0)*KX,-(q['lat']-LA0)*KZ) for q in g]);A+=1;s=2
    while s<L.length-1.5:
        p=L.interpolate(s);q=L.interpolate(s+.4);h=math.atan2(q.x-p.x,q.y-p.y)
        for f in(1,-1):
            if random.random()<.62:cuba(p.x+math.cos(h)*5.2*f,p.y-math.sin(h)*5.2*f,h+math.pi/2)
        s+=2.75
a1=len(out)
for e in D['e']:
    if e[5]!=1 or e[7] or e[2]>9:continue
    p=e[8];L=LineString([(p[i],p[i+1]) for i in range(0,len(p),3)])
    if L.length<26:continue
    s=9
    while s<L.length-9:
        q=L.interpolate(s);r=L.interpolate(s+.4);h=math.atan2(r.x-q.x,r.y-q.y)
        for f in(1,-1):
            if random.random()<.3:cuba(q.x+math.cos(h)*(e[2]/2+1.15)*f,q.y-math.sin(h)*(e[2]/2+1.15)*f,h)
        s+=6.2
print('lorong parkir',A,'kereta',a1,'tepi jalan',len(out)-a1)
C=json.load(open('assets/cars.json'));dec=lambda s,t:np.frombuffer(base64.b64decode(s),t);enc=lambda a,t:base64.b64encode(np.asarray(a,t).tobytes()).decode();M={}
for k in('hatch','sedan','mpv','suv','pikap','van'):
    c=C[k];V=[];N=[];U=[];I=[];o=0
    def add(g,f=1,t=(0,0,0)):
        global V,N,U,I,o
        p=dec(g['p'],'<i2').reshape(-1,3)/7000*[f,1,f]+t;n=dec(g['n'],'i1').reshape(-1,3)/127*[f,1,f];u=dec(g['u'],'<u2').reshape(-1,2)
        V.append(p);N.append(n);U.append(u);I.append(dec(g['i'],'<u2').reshape(-1,3).astype(int)+o);o+=len(p)
    add(c['b'])
    for w in c['W']:add(c['w'],1 if w[0]>0 else -1,tuple(w))
    V_,N_,U_,I_=map(np.vstack,(V,N,U,I));M[k]=[]
    for cs in(.08,.15,.32):
        key=np.hstack([np.round(V_/cs),np.round(N_*(1.1 if cs<.1 else .7)),U_//(65536//(24 if cs<.1 else 10))]).astype(int);_,f,inv=np.unique(key,axis=0,return_index=True,return_inverse=True);inv=inv.ravel()
        J=inv[I_];ok=(J[:,0]!=J[:,1])&(J[:,1]!=J[:,2])&(J[:,0]!=J[:,2]);J=J[ok];_,q=np.unique(np.sort(J,1),axis=0,return_index=True);J=J[q]
        use=np.unique(J);mp=np.full(len(f),-1);mp[use]=range(len(use));f=f[use]
        M[k].append(dict(p=enc(np.round(V_[f]*7000),'<i2'),n=enc(np.round(N_[f]*127),'i1'),u=enc(U_[f],'<u2'),i=enc(mp[J].ravel(),'<u2')));print(k,cs,len(use),len(J))
json.dump(dict(pk=out,kd=KD,m=M),open('assets/parkir1.json','w'),separators=(',',':'))
import os;print(os.path.getsize('assets/parkir1.json')/1e6)
