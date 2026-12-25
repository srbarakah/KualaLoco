# Bina semula terowong: lantai, dinding, siling dan muka terowong sebagai satu bentuk bersambung bagi setiap kumpulan.
import json,math,base64,numpy as np,collections
from shapely.geometry import LineString,Polygon,Point,box,MultiPolygon
from shapely.ops import unary_union,polygonize
from shapely.strtree import STRtree
from shapely import prepared
from scipy.spatial import Delaunay
import mapbox_earcut as earcut
D=json.load(open('assets/kl5.json'));E=D['e'];BBX=box(*D['bb'])
segs=[];paritL=[]
for i,e in enumerate(E):
    p=e[8];P=[(p[k],p[k+1],p[k+2]) for k in range(0,len(p),3)]
    if min(q[2] for q in P)>-.3:continue
    w=e[2]/2+.35
    for A,B in zip(P,P[1:]):
        if min(A[2],B[2])<-.05 and math.dist(A[:2],B[:2])>.01:segs.append((A,B,w,i))
opn=[s for s in segs if max(s[0][2],s[1][2])>-4.95]
parit=unary_union([LineString([a[:2],b[:2]]).buffer(w,cap_style='flat') for a,b,w,i in opn])
def badan(S):
    # tampal baji di selekoh: bulatan pada nod yang disambung dua ruas atau lebih
    n=collections.defaultdict(list)
    for a,b,w,i in S:n[a[:2]].append(w);n[b[:2]].append(w)
    return unary_union([LineString([a[:2],b[:2]]).buffer(w,cap_style='flat') for a,b,w,i in S]+[Point(k).buffer(min(v),quad_segs=6) for k,v in n.items() if len(v)>1]).buffer(.35,join_style='mitre').buffer(-.35,join_style='mitre')
FL=badan(segs).intersection(BBX);OP=badan(opn).intersection(FL).buffer(0);
tr=STRtree([LineString([a[:2],b[:2]]) for a,b,w,i in segs])
def tinggi(x,z):
    P=Point(x,z);sw=0;sy=0;bd=(9e9,0)
    for j in tr.query(P.buffer(14)):
        a,b,w,i=segs[j];dx,dz=b[0]-a[0],b[1]-a[1];l=dx*dx+dz*dz or 1;t=min(1,max(0,((x-a[0])*dx+(z-a[1])*dz)/l));d=math.hypot(x-a[0]-dx*t,z-a[1]-dz*t);y=a[2]+(b[2]-a[2])*t
        if d-w<bd[0]:bd=(d-w,y)
        if d<w:k=(1-d/w)**2+1e-4;sw+=k;sy+=k*y
    return sy/sw if sw>.02 else bd[1]
polys=lambda g:[] if g.is_empty else [g] if g.geom_type=='Polygon' else [q for q in getattr(g,'geoms',[]) if q.geom_type=='Polygon']
def padat(r,s=2.2):
    c=list(r.coords);o=[]
    for A,B in zip(c,c[1:]):
        n=max(1,math.ceil(math.dist(A,B)/s))
        for k in range(n):o.append((A[0]+(B[0]-A[0])*k/n,A[1]+(B[1]-A[1])*k/n))
    return o
def jaring(g,s=5):
    # jubin ikut grid mutlak supaya sempadan tepat dan tiada lubang
    T=[]
    for q in polys(g):
        if q.area<.02:continue
        x0,z0,x1,z1=q.bounds
        for i in range(int(x0//s),int(x1//s)+1):
            for j in range(int(z0//s),int(z1//s)+1):
                for t in polys(q.intersection(box(i*s,j*s,i*s+s,j*s+s))):
                    if t.area<1e-4:continue
                    R=[np.array(r.coords)[:-1] for r in[t.exterior,*t.interiors]];v=np.vstack(R)
                    for a,b,c in earcut.triangulate_float64(v,np.cumsum([len(r) for r in R]).astype(np.uint32)).reshape(-1,3):T.append((v[a],v[b],v[c]))
    return T
out=[];PAL={}
comp=[q for q in polys(FL) if q.area>20]
print('kumpulan',len(comp),'luas',round(FL.area),'terbuka',round(OP.area))
OPp=prepared.prep(OP);WARNA=dict(kon=(.70,.68,.63),konG=(.60,.585,.54),pan=(.80,.80,.76),kerb=(.36,.36,.35),jal=(.86,.62,.10),sil=(.42,.41,.39),top=(.80,.78,.73),kun=(.95,.70,.06),hit=(.05,.05,.055))
for q in comp:
    op=OP.intersection(q);cv=q.difference(op.buffer(1e-6)).buffer(0)
    G={k:dict(p=[],n=[],c=[],u=[]) for k in('la','lt','da','dt','gl')}   # lantai terbuka/tertutup, dinding terbuka/tertutup, lampu
    def segi(B,a,b,c,d,col,n=None,uv=None):
        A_,B_,C_=map(np.array,(a,b,c));m=np.cross(B_-A_,np.array(c)-A_)
        if np.linalg.norm(m)<1e-9:m=np.cross(C_-A_,np.array(d)-A_)
        L=np.linalg.norm(m) or 1;m=m/L
        if n is not None and np.dot(m,n)<0:a,b,c,d=d,c,b,a;m=-m;uv=uv[::-1] if uv else None
        uv=uv or [(0,0)]*4
        for k in range(4):B['p']+=list((a,b,c,d)[k]);B['n']+=list(m);B['c']+=list(col);B['u']+=list(uv[k])
    for g,k in((op,'la'),(cv,'lt')):
        B=G[k]
        for t in jaring(g.buffer(.02),5 if k=='la' else 15):
            y=[tinggi(*v) for v in t];a,b,c=[np.array((v[0],h+.02,v[1])) for v,h in zip(t,y)];n=np.cross(b-a,c-a)
            if n[1]<0:b,c=c,b;n=-n
            n=n/np.linalg.norm(n)
            for v in(a,b,c):B['p']+=list(v);B['n']+=list(n);B['c']+=[1,1,1];B['u']+=[v[0]/8.5,v[2]/8.5]
    # siling
    for t in jaring(cv.buffer(.03),15):
        y=[tinggi(*v)+4.75 for v in t];a,b,c=[(v[0],h,v[1]) for v,h in zip(t,y)];segi(G['dt'],a,b,c,c,WARNA['sil'],np.array((0,-1,0)))
    # dinding ikut sempadan keseluruhan
    for r in[q.exterior,*q.interiors]:
        c=padat(r.simplify(.06),5);s=0
        for A,B in zip(c,c[1:]+c[:1]):
            l=math.dist(A,B)
            if l<.02:continue
            mx,mz=(A[0]+B[0])/2,(A[1]+B[1])/2;nx,nz=(B[1]-A[1])/l,-(B[0]-A[0])/l
            if not q.contains(Point(mx+nx*.12,mz+nz*.12)):nx,nz=-nx,-nz
            ya,yb,ym=tinggi(*A),tinggi(*B),tinggi(mx,mz)
            if ym>-.055:continue
            N=np.array((nx,0,nz));tb=OPp.contains(Point(mx+nx*.3,mz+nz*.3))
            w=lambda V,h,o=0:(V[0]+nx*o,h,V[1]+nz*o)
            if tb:
                D_=G['da'];segi(D_,w(A,ya-.05),w(B,yb-.05),w(B,.17),w(A,.17),WARNA['konG'],N)
                segi(D_,w(A,ya,.1),w(B,yb,.1),w(B,min(.16,yb+.32),.1),w(A,min(.16,ya+.32),.1),WARNA['kerb'],N);segi(D_,w(A,min(.16,ya+.32),.1),w(B,min(.16,yb+.32),.1),w(B,min(.16,yb+.32)),w(A,min(.16,ya+.32)),WARNA['kerb'],np.array((0,1,0)))
                if ym<-.45:
                    segi(D_,w(A,0),w(B,0),w(B,1.05),w(A,1.05),WARNA['kon'],N);segi(D_,w(A,0,-.3),w(B,0,-.3),w(B,1.05,-.3),w(A,1.05,-.3),WARNA['kon'],-N);segi(D_,w(A,1.05),w(B,1.05),w(B,1.05,-.3),w(A,1.05,-.3),WARNA['top'],np.array((0,1,0)))
            else:
                D_=G['dt']
                for h0,h1,cl in((-.05,.3,'kerb'),(.3,1.0,'pan'),(1.0,1.22,'jal'),(1.22,3.3,'pan'),(3.3,4.76,'kon')):segi(D_,w(A,ya+h0),w(B,yb+h0),w(B,yb+h1),w(A,ya+h1),WARNA[cl],N)
                s+=l
                if s>5:
                    s=0;T_=((B[0]-A[0])/l,(B[1]-A[1])/l);segi(D_,(A[0]+nx*.012,ya+.3,A[1]+nz*.012),(A[0]+T_[0]*.07+nx*.012,ya+.3,A[1]+T_[1]*.07+nz*.012),(A[0]+T_[0]*.07+nx*.012,ya+3.3,A[1]+T_[1]*.07+nz*.012),(A[0]+nx*.012,ya+3.3,A[1]+nz*.012),(.42,.42,.40),N)
    # muka terowong: rasuk di sempadan terbuka dengan tertutup
    mk=op.boundary.intersection(cv.buffer(.02)).difference(q.boundary.buffer(.05)) if not cv.is_empty else LineString()
    for L in([mk] if mk.geom_type=='LineString' else getattr(mk,'geoms',[])):
        if L.geom_type!='LineString' or L.length<.4:continue
        c=[L.interpolate(k/ max(1,round(L.length/.9)),normalized=True).coords[0] for k in range(max(1,round(L.length/.9))+1)]
        for k,(A,B) in enumerate(zip(c,c[1:])):
            l=math.dist(A,B)
            if l<.01:continue
            nx,nz=(B[1]-A[1])/l,-(B[0]-A[0])/l;mx,mz=(A[0]+B[0])/2,(A[1]+B[1])/2
            if not OPp.contains(Point(mx+nx*.3,mz+nz*.3)):nx,nz=-nx,-nz
            N=np.array((nx,0,nz));y=max(-1.6,tinggi(mx,mz)+4.7);y=min(y,-.35);w=lambda V,h,o=0:(V[0]+nx*o,h,V[1]+nz*o)
            segi(G['da'],w(A,y+.4,.25),w(B,y+.4,.25),w(B,1.1,.25),w(A,1.1,.25),WARNA['kon'],N)
            segi(G['da'],w(A,y,.25),w(B,y,.25),w(B,y+.4,.25),w(A,y+.4,.25),WARNA['kun' if k%2 else 'hit'],N)
            segi(G['da'],w(A,y,.25),w(B,y,.25),w(B,y,-.4),w(A,y,-.4),WARNA['konG'],np.array((0,-1,0)))
            segi(G['da'],w(A,1.1,.25),w(B,1.1,.25),w(B,1.1,-.15),w(A,1.1,-.15),WARNA['top'],np.array((0,1,0)));segi(G['da'],w(A,0,-.15),w(B,0,-.15),w(B,1.1,-.15),w(A,1.1,-.15),WARNA['kon'],-N)
            segi(G['dt'],w(A,y,-.01),w(B,y,-.01),w(B,y+1.2,-.01),w(A,y+1.2,-.01),WARNA['sil'],-N)
    # lampu siling ikut jalan
    cvp=prepared.prep(cv.buffer(-.5)) if not cv.is_empty else None;ed=collections.defaultdict(list)
    for a,b,w,i in segs:
        if q.contains(Point((a[0]+b[0])/2,(a[1]+b[1])/2)):ed[i].append((a,b,w))
    if cvp:
        for i,S in ed.items():
            s=2.
            for a,b,w in S:
                l=math.dist(a[:2],b[:2]);tx,tz=(b[0]-a[0])/l,(b[1]-a[1])/l
                while s<l:
                    x,z=a[0]+tx*s,a[1]+tz*s
                    for f in(-.5,.5):
                        X,Z=x+tz*w*f,z-tx*w*f
                        if cvp.contains(Point(X,Z)) and cvp.contains(Point(X+tx*3,Z+tz*3)):
                            y=tinggi(X,Z)+4.70;h=.13
                            segi(G['gl'],(X-tz*h,y,Z+tx*h),(X+tx*3-tz*h,y,Z+tz*3+tx*h),(X+tx*3+tz*h,y,Z+tz*3-tx*h),(X+tz*h,y,Z-tx*h),(1,.93,.78),np.array((0,-1,0)))
                    s+=6.
                s-=l
    x0,z0,x1,z1=q.bounds;cx,cz=round((x0+x1)/2,1),round((z0+z1)/2,1);o={'x':cx,'z':cz}
    for k,B in G.items():
        if not B['p']:continue
        v=np.array(B['p'],np.float64).reshape(-1,3)-[cx,0,cz];assert np.abs(v).max()<650
        o[k]=[base64.b64encode(np.round(v*50).astype('<i2').tobytes()).decode(),base64.b64encode(bytes(PAL.setdefault(tuple(round(float(z)*255) for z in B['c'][j:j+3]),len(PAL)) for j in range(0,len(B['c']),3))).decode()]
    out.append(o)
# ================= JEJAMBAT =================
US=[];nodU=collections.defaultdict(list)
for i,e in enumerate(E):
    p=e[8];P=[(p[k],p[k+1],p[k+2]) for k in range(0,len(p),3)]
    if min(q[2] for q in P)<-.3 or max(q[2] for q in P)<=.35:continue
    w=e[2]/2+.35
    for A,B in zip(P,P[1:]):
        l=math.dist(A[:2],B[:2])
        if l<.02:continue
        n=max(1,math.ceil(l/14))
        for k in range(n):
            a=tuple(A[j]+(B[j]-A[j])*k/n for j in range(3));b=tuple(A[j]+(B[j]-A[j])*(k+1)/n for j in range(3));US.append((a,b,w,i))
UL=[LineString([a[:2],b[:2]]) for a,b,w,i in US];UT=STRtree(UL);UB=[L.buffer(US[j][2],cap_style='flat') for j,L in enumerate(UL)]
def pd(j,x,z):
    a,b,w,i=US[j];dx,dz=b[0]-a[0],b[1]-a[1];l=dx*dx+dz*dz;t=min(1,max(0,((x-a[0])*dx+(z-a[1])*dz)/l));return math.hypot(x-a[0]-dx*t,z-a[1]-dz*t),a[2]+(b[2]-a[2])*t
ky=lambda a:(round(a[0],2),round(a[1],2),round(a[2],2))
for j,(a,b,w,i) in enumerate(US):nodU[ky(a)].append(j);nodU[ky(b)].append(j)
JB=collections.defaultdict(lambda:{k:dict(p=[],c=[],n=[],u=[]) for k in('la','da')})
def ubin(x,z):return JB[(int(x//420),int(z//420))]
def yy(js,x,z):
    b=(9e9,0)
    for j in js:
        d,y=pd(j,x,z)
        if d-US[j][2]<b[0]-1e-6:b=(d-US[j][2],y,j)
    return b
sk=[];np_=0
for j,(a,b,w,i) in enumerate(US):
    if max(a[2],b[2])<.05:continue
    mx,mz=(a[0]+b[0])/2,(a[1]+b[1])/2;C=[]
    for k in UT.query(UL[j].buffer(w+16)):
        if k==j:C.append(k);continue
        # beza aras di titik paling hampir
        q=[(pd(k,*p[:2]),p[2]) for p in(a,b,(mx,mz,(a[2]+b[2])/2))];(d,y),y0=min(q,key=lambda v:v[0][0])
        if abs(y-y0)<1.7:C.append(k)
    n=collections.Counter()
    for k in C:n[ky(US[k][0])]+=1;n[ky(US[k][1])]+=1
    js=[Point(p[:2]).buffer(min(US[k][2] for k in C if p in(ky(US[k][0]),ky(US[k][1]))),quad_segs=5) for p,m in n.items() if m>1 and math.dist(p[:2],(mx,mz))<w+22]
    U=unary_union([UB[k] for k in C]+js).buffer(.8,join_style='mitre').buffer(-.8,join_style='mitre')
    zn=UB[j].buffer(2.2);run=[]
    def tutup(R):
        global np_
        for (A,ya),(B,yb),(nx,nz) in R:
            G=ubin(mx,mz);D_=G['da'];N=np.array((nx,0,nz));wq=lambda V,h,o=0:(V[0]+nx*o,h,V[1]+nz*o);ym=(ya+yb)/2;l=math.dist(A,B)
            if l<.03:continue
            np_+=1;X,Z=(A[0]+B[0])/2,(A[1]+B[1])/2
            bw=any(pd(k,X-nx*.4,Z-nz*.4)[0]<US[k][2] and pd(k,X-nx*.4,Z-nz*.4)[1]<ym-2 for k in UT.query(Point(X,Z).buffer(16)) if k not in C)
            lo=(lambda y:y-1.05) if ym>2.4 or bw and ym>1.3 else (lambda y:-.1)
            segi(D_,wq(A,lo(ya)),wq(B,lo(yb)),wq(B,yb),wq(A,ya),WARNA['konG'],-N)
            if ym>.42:
                H=.92;segi(D_,wq(A,ya,.28),wq(B,yb,.28),wq(B,yb+H,.2),wq(A,ya+H,.2),WARNA['kon'],N);segi(D_,wq(A,ya),wq(B,yb),wq(B,yb+H),wq(A,ya+H),WARNA['kon'],-N);segi(D_,wq(A,ya+H),wq(B,yb+H),wq(B,yb+H,.2),wq(A,ya+H,.2),WARNA['top'],np.array((0,1,0)))
    gp=U.difference(unary_union([UB[k].buffer(.0) for k in C])).intersection(zn)
    for q in polys(gp):
        if q.area<.02:continue
        for t in jaring(q,8):
            m_=(sum(v[0] for v in t)/3,sum(v[1] for v in t)/3)
            if yy(C,*m_)[2]!=j:continue
            Y=[(v[0],yy(C,*v)[1]+.02,v[1]) for v in t];A,Q,C_=map(np.array,Y)
            if np.cross(Q-A,C_-A)[1]<0:Y=[Y[0],Y[2],Y[1]]
            for v in Y:ubin(mx,mz)['la']['p']+=list(v);ubin(mx,mz)['la']['c']+=[1,1,1]
    R=[]
    for q in polys(U):
        for r in[q.exterior,*q.interiors]:
            if not r.intersects(zn):continue
            c=padat(r.simplify(.06),5)
            for A,B in zip(c,c[1:]+c[:1]):
                X,Z=(A[0]+B[0])/2,(A[1]+B[1])/2
                if math.dist((X,Z),(mx,mz))>math.dist(a[:2],b[:2])/2+w+4:continue
                nb=yy(C,X,Z)
                if nb[2]!=j:continue
                l=math.dist(A,B)
                if l<.03:continue
                nx,nz=(B[1]-A[1])/l,-(B[0]-A[0])/l
                if not q.contains(Point(X+nx*.08,Z+nz*.08)):nx,nz=-nx,-nz
                # hujung rata: sempadan melintang jalan di mana jalan bersambung ke tanah
                tx,tz=(b[0]-a[0]),(b[1]-a[1]);L_=math.hypot(tx,tz)
                if abs(nx*tx+nz*tz)/L_>.8 and nb[1]<.5:continue
                R.append(((A,yy(C,*A)[1]),(B,yy(C,*B)[1]),(nx,nz)))
    tutup(R)
ju=[]
for (i,j),G in JB.items():
    cx,cz=i*420+210,j*420+210;o={'x':cx,'z':cz}
    for k,B in G.items():
        if not B['p']:continue
        v=np.array(B['p']).reshape(-1,3)-[cx,0,cz];assert np.abs(v).max()<650
        o[k]=[base64.b64encode(np.round(v*50).astype('<i2').tobytes()).decode(),base64.b64encode(bytes(PAL.setdefault(tuple(round(float(z)*255) for z in B['c'][m:m+3]),len(PAL)) for m in range(0,len(B['c']),3))).decode()]
    ju.append(o)
out+=ju;print('tembok jejambat',np_,'kumpulan',len(ju))
# potong tanah dan bebendul mengikut lubang sebenar
O2=OP.buffer(.02);baki=parit.difference(OP).buffer(-.03).buffer(.03);CS=D['cs'];ub=0
def tri(g):
    V,I=[],[]
    for q in polys(g):
        if q.area<.02:continue
        R=[np.array(r.coords)[:-1] for r in[q.exterior,*q.interiors]];R=[r for r in R if len(r)>2];v=np.vstack(R);ix=earcut.triangulate_float64(v,np.cumsum([len(r) for r in R]).astype(np.uint32)).reshape(-1,3).astype(int)
        a=v[ix[:,1]]-v[ix[:,0]];b=v[ix[:,2]]-v[ix[:,0]];cr=a[:,0]*b[:,1]-a[:,1]*b[:,0];ix[cr>0]=ix[cr>0][:,[0,2,1]];I+=(ix+len(V)).tolist();V+=v.tolist()
    return V,I
b64=lambda a,t:base64.b64encode(np.asarray(a,dtype=t).tobytes()).decode()
# lengkungkan bucu simpang dan perubahan lebar jalan
def baca(c,k):
    v=np.frombuffer(base64.b64decode(c[k][0]),'<i2').reshape(-1,2)/100+[c['x'],c['z']];ib=base64.b64decode(c[k][1]);I=np.frombuffer(ib,'<u2' if len(v)<65535 else '<u4').reshape(-1,3)
    T=[Polygon(v[t]) for t in I];return unary_union([t.buffer(.004,join_style='mitre') for t in T if t.area>1e-5]).simplify(.02)
GR=[{k:baca(c,k) for k in'rpgqaehw' if k in c} for c in D['ck']]
R0=unary_union([g['r'] for g in GR if 'r' in g]).buffer(.02).buffer(-.02)
BG=[]
for c in D['ck']:
    for b in c['b']:
        q=Polygon([(b[k],b[k+1]) for k in range(2 if b[0]<10 else 3,len(b)-1,2)]) if len(b)>8 else None
        if q is not None and q.is_valid:BG.append(q)
WT=unary_union([g['w'] for g in GR if 'w' in g]);larang=unary_union(BG).buffer(1.1).union(WT.buffer(.8)).union(O2.buffer(1.2))
X=R0.buffer(5,quad_segs=5).buffer(-5,quad_segs=5).difference(R0).difference(larang);XP=[]
for q in polys(X):
    q=q.buffer(-.04,join_style='mitre').buffer(.06,join_style='mitre').simplify(.05)
    if q.is_empty or q.area<.12 or q.area>13:continue
    m=q.minimum_rotated_rectangle;cc=list(m.exterior.coords);L_=max(math.dist(cc[0],cc[1]),math.dist(cc[1],cc[2]))
    if L_<13:XP+=polys(q)
R1=unary_union([R0]+XP);YB=R1.difference(R1.buffer(-.7,quad_segs=3).buffer(.7,quad_segs=3)).buffer(-.02,join_style='mitre').buffer(.02,join_style='mitre');YB=unary_union([q.simplify(.05) for q in polys(YB) if .03<q.area<3])
R1=R1.difference(YB).buffer(0).simplify(.06);XU=unary_union(XP);print('bucu dilengkung',len(XP),round(XU.area),'m2')
kerb=R1.boundary.difference(O2.buffer(.12))
if 1:
    for c,g in zip(D['ck'],GR):
        bx=box(c['x']-CS/2,c['z']-CS/2,c['x']+CS/2,c['z']+CS/2).intersection(BBX);bb_=bx.buffer(1);Ho=O2.intersection(bb_);Xb=XU.intersection(bb_);Y=YB.intersection(bx);Bk=baki.intersection(bx);N={}
        for k in'rpgqaeh':
            a=g.get(k,Polygon())
            sent=k=='r' or not Ho.is_empty or(k=='p' and not Y.is_empty)or(k=='q' and not Bk.is_empty)or(not Xb.is_empty and Xb.intersects(a))
            if not sent:continue
            if k=='r':a=R1.intersection(bx)
            elif k in g and not Xb.is_empty:a=a.difference(Xb)
            if k=='p':a=a.union(Y)
            if k=='q':a=a.union(Bk)
            if not Ho.is_empty:a=a.difference(Ho)
            a=a.simplify(.03);V,I=tri(a)
            if I:c[k]=[b64(np.round((np.array(V)-[c['x'],c['z']])*100),'<i2'),b64(np.array(I).ravel(),'<u2' if len(V)<65535 else '<u4')];ub+=1
            elif k in c:del c[k]
        K=[];kg=kerb.intersection(bx)
        for q in([kg] if kg.geom_type=='LineString' else getattr(kg,'geoms',[])):
            if q.geom_type=='LineString' and q.length>.3:K.append(b64(np.round((np.array(q.coords)-[c['x'],c['z']])*100),'<i2'))
        c['k']=K;t=[]
        TL=Ho.buffer(.8).union(Xb.buffer(.5))
        for j in range(0,len(c['t']),4):
            if not TL.contains(Point(c['t'][j],c['t'][j+1])):t+=c['t'][j:j+4]
        c['t']=t
print('lapisan tanah dipotong',ub)
D['ob']=[[round(v,1) for p in q.simplify(.15).exterior.coords[:-1] for v in p] for q in polys(OP) if q.area>5]
json.dump(D,open('assets/kl6.json','w'),separators=(',',':'));s=json.dumps({'pal':[list(k) for k in PAL],'g':out},separators=(',',':'));open('assets/trw.json','w').write(s);print('MB',len(s)/1e6)
