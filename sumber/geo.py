import sys;sys.argv=sys.argv[:1]
from lp import *
import json,base64
b64=lambda a,t:base64.b64encode(np.asarray(a).astype(t).tobytes()).decode()
FLIP={'mpv','sedan','suv','sampah','polis','sekolah','teksi'};N2={'compact':'kompak','tunda':'lori'}
def pecah(o):
    """bahagian bersambung ikut kedudukan"""
    me=o.data;co=np.array([v.co[:] for v in me.vertices]);_,inv=np.unique(np.round(co,3) if np.ptp(co)<50 else np.round(co,1),axis=0,return_inverse=True);inv=inv.ravel();p=list(range(inv.max()+1))
    def f(a):
        while p[a]!=a:p[a]=p[p[a]];a=p[a]
        return a
    for e in me.polygons:
        v=[f(inv[i]) for i in e.vertices]
        for x in v[1:]:p[f(x)]=f(v[0])
    return np.array([f(inv[e.vertices[0]]) for e in me.polygons])
def tris(o,T,slot):
    me=o.data;me.calc_loop_triangles();M=np.array(o.matrix_world);Q=np.linalg.inv(M[:3,:3]).T;co=np.array([v.co[:] for v in me.vertices])@M[:3,:3].T+M[:3,3];nl=np.array([c.vector[:] for c in me.corner_normals])@Q.T;nl/=np.linalg.norm(nl,axis=1,keepdims=True)+1e-9
    li=np.array([t.loops[:] for t in me.loop_triangles]);vi=np.array([t.vertices[:] for t in me.loop_triangles]);pg=np.array([t.polygon_index for t in me.loop_triangles]);uv=np.array([u.uv[:] for u in me.uv_layers[0].data])[li] if me.uv_layers else np.zeros((len(li),3,2))
    if np.linalg.det(M[:3,:3])<0:li=li[:,::-1];vi=vi[:,::-1];uv=uv[:,::-1]
    uv=uv.copy();uv[:,:,1]=1-uv[:,:,1];uv-=np.floor(uv.mean(1,keepdims=True)+1e-6);uv=np.clip(uv,.001,.999)
    if slot=='badan':uv=uv*[2/3,1]
    elif slot=='kaca':uv=np.zeros_like(uv)+[(1024+70)/1536,.04]
    elif slot=='optik':uv=uv*[1/3,.5]+[2/3,0]
    else:uv=uv*[1/3,.5]+[2/3,.5]
    c,up,fr,lf=T;d=co[vi]-c;P=np.stack([d@lf,d@up,d@fr],2);n=nl[li];return P,np.stack([n@lf,n@up,n@fr],2),uv,pg
def pak(p,n,u,cs=0):
    p,n,u=[a.reshape(-1,a.shape[-1]) for a in(p,n,u)];I=np.arange(len(p)).reshape(-1,3)
    if cs:
        key=np.c_[np.round(p/cs),np.round(n*(1.1 if cs<.1 else .7)),np.floor(u*(24 if cs<.1 else 10)),(u[:,0]>2/3)*2+(u[:,1]>.5)*(u[:,0]>2/3)].astype(int);_,f,iv=np.unique(key,axis=0,return_index=True,return_inverse=True);J=iv.ravel()[I];ok=(J[:,0]!=J[:,1])&(J[:,1]!=J[:,2])&(J[:,0]!=J[:,2]);J=J[ok];_,q=np.unique(np.sort(J,1),axis=0,return_index=True);I=J[q]
        p,n,u=p[f],n[f],u[f]
    q=np.c_[np.round(p*6000),np.round(n*127),np.round(u*65535)].astype(int)[I.ravel()];U,inv=np.unique(q,axis=0,return_inverse=True);assert len(U)<65536 and np.abs(U[:,:3]).max()<32767
    return dict(s=6000,p=b64(U[:,:3],'<i2'),n=b64(U[:,3:6],'i1'),u=b64(U[:,6:8],'<u2'),i=b64(inv.ravel(),'<u2')),len(I)
O={}
for k,(B,W) in VV.items():
    if k in('jip','sportk'):continue
    kn=N2.get(k,k);x,y,a,L,wd=FM[k];s=-1 if k in FLIP else 1;f=np.array([math.cos(a)*s,math.sin(a)*s,0]);T=(np.array([x,y,0]),np.array([0,0,1.]),f,np.array([-f[1],f[0],0]))
    for pas in(0,1):
        body=[];Wh=[]
        for o in B:
            m=o.data.materials[0].name.lower();civ=k in CV;slot='kaca' if('glass' in m and not civ) else 'badan' if 'glass' in m else 'optik' if 'optic' in m else 'pelekat' if 'decal' in m else 'badan'
            if k=='van' and slot=='pelekat':continue
            P,N,U,pg=tris(o,T,slot)
            if slot=='pelekat':P=P+N*.012
            if civ and len(P)>4000:
                lab=pecah(o)[pg];ids=np.unique(lab);bx={i:(P[lab==i].reshape(-1,3).min(0),P[lab==i].reshape(-1,3).max(0)) for i in ids};cand=[]
                for i,(mn,mx) in bx.items():
                    h=mx[1]-mn[1];d=mx[2]-mn[2]
                    if .5<h<1.25 and mn[0]*mx[0]>0 and abs(h-d)<.06 and mn[1]<.06 and mx[0]-mn[0]<.9 and abs(mx[0]+mn[0])>1.1:cand.append(((mn+mx)/2,h/2))
                C=[]
                for c,r in sorted(cand,key=lambda t:-abs(t[0][0])):
                    if not any(np.hypot(c[1]-q[1],c[2]-q[2])<.2 and np.sign(c[0])==np.sign(q[0]) for q,_ in C):C.append((c,r))
                used=np.zeros(len(P),bool)
                for c,r in C:
                    sel=np.zeros(len(P),bool)
                    for i,(mn,mx) in bx.items():
                        if mn[0]*mx[0]>0 and np.sign(mn[0])==np.sign(c[0]) and min(abs(mn[0]),abs(mx[0]))>.35 and max(np.hypot(p1-c[1],p2-c[2]) for p1 in(mn[1],mx[1]) for p2 in(mn[2],mx[2]))<r*1.45 and np.hypot(P[lab==i].reshape(-1,3)[:,1]-c[1],P[lab==i].reshape(-1,3)[:,2]-c[2]).max()<r*1.03:sel|=lab==i
                    sel&=~used;used|=sel
                    if sel.any():q=P[sel].reshape(-1,3);Wh.append(((q.min(0)+q.max(0))/2,r,P[sel],N[sel],U[sel]))
                P,N,U=P[~used],N[~used],U[~used]
            body.append((P,N,U))
        for o in W:
            P,N,U,_=tris(o,T,'badan' if 'Body' in o.name else 'roda');q=P.reshape(-1,3);c=(q.min(0)+q.max(0))/2
            for t in Wh:
                if np.hypot(t[0][0]-c[0],t[0][2]-c[2])<.35:t[2:]=[np.concatenate(z) for z in zip(t[2:],(P,N,U))];t[1]=max(t[1],(q[:,1].max()-q[:,1].min())/2);t[0]=c if len(P)>200 else t[0];break
            else:Wh.append([c,(q[:,1].max()-q[:,1].min())/2,P,N,U])
        if W:Wh=[t for t in Wh if t[1]>.2]
        X_=np.array([t[0] for t in Wh]);print('   ',k,pas,X_[:,[0,2]].round(2).tolist()) if k in CV else 0
        if pas==0 and all((X_[(X_[:,2]>0)==g][:,0]>0).sum()==(X_[(X_[:,2]>0)==g][:,0]<0).sum()>0 for g in(True,False)):
            zz=np.array([t[0] for t in Wh]);F_=zz[zz[:,2]>0].mean(0);R_=zz[zz[:,2]<0].mean(0);A2=a+(0 if s>0 else math.pi)-math.atan2(F_[0]-R_[0],F_[2]-R_[2])*-1;m=(F_+R_)/2;o0=T[0]+T[3]*m[0]+T[2]*m[2];f=np.array([math.cos(A2),math.sin(A2),0]);T=(np.array([o0[0],o0[1],0]),np.array([0,0,1.]),f,np.array([-f[1],f[0],0]))
    P,N,U=[np.concatenate(z) for z in zip(*body)];zc=(P[:,:,2].min()+P[:,:,2].max())/2;sy=1.15 if k=='bas' else 1
    Wh=sorted(Wh,key=lambda t:(-round(t[0][2],1),-t[0][0]));zs=sorted({round(t[0][2],1) for t in Wh},reverse=True)
    print('   ',k,[(np.round(c,2).tolist(),round(float(r),2)) for c,r in cand] if k in CV and len(Wh)<4 else '')
    r=max(t[1] for t in Wh);depan=[t for t in Wh if t[0][0]>0][0];blk=[t for t in Wh if t[0][0]>0][-1]
    def rel(t):return t[2]-np.array([t[0][0],t[0][1],t[0][2]]),t[3],t[4]
    P=P-[0,0,zc];P=P*[1,sy,1];b=[pak(P,N,U)];b+=[pak(P,N,U,c) for c in(.055,.13,.34)]
    w1=rel(depan);w=[pak(*w1)]+[pak(*w1,c) for c in(.05,.10,.2)];e=dict(v=3,b=[q[0] for q in b],w=[q[0] for q in w],r=round(depan[1],3),W=[[round(float(t[0][0]),3),round(float(t[0][1]),3),round(float(t[0][2]-zc),3)]+([1] if t[0][2]<zs[0]-.5 and k in CV else []) for t in Wh])
    if k in CV:w2=rel(blk);e['w2']=[pak(*w2)[0]]+[pak(*w2,c)[0] for c in(.05,.10,.2)]
    # plat: cari permukaan rata di depan dan belakang
    from mathutils.bvhtree import BVHTree
    bv=BVHTree.FromPolygons([tuple(v) for v in P.reshape(-1,3)],[(i*3,i*3+1,i*3+2) for i in range(len(P))]);q=P.reshape(-1,3);e['dim']=[round(float(np.abs(q[:,0]).max()),3),round(float(q[:,1].max()),3)]
    def kena(x,y,d):h=bv.ray_cast(Vector((x,y,d*20)),Vector((0,0,-d)));return h[0].z*d if h[0] else -99
    for nm,d,lo,hi in(('pf',1,.32,.75),('pb',-1,.42,1.05)):
        best=None
        for yy in np.arange(lo,hi,.02):
            z=[kena(x,yy+dy,d) for x in(-.2,0,.2) for dy in(-.045,0,.045)];mx=max(z);sc=np.ptp(z)+max(0,(max(kena(0,t,d) for t in np.arange(lo,hi,.05))-mx))*.35
            if best is None or sc<best[0]:best=(sc,yy,mx)
        e[nm]=[round(float(best[1]),3),round(float(best[2]*d),3)]
    if kn=='polis':yy=.73;e['pb']=[yy,round(-max(kena(x,yy+dy,-1) for x in(-.2,0,.2) for dy in(-.045,.045)),3)]
    lens=[o for o in B if o.data.materials[0].name in('police_glass_0','firetruck_glass_0')]
    if lens:
        z=tris(lens[0],T,'badan')[0].reshape(-1,3)-[0,0,zc];e['lb']=[[round(float(v),3) for v in z.min(0)],[round(float(v),3) for v in z.max(0)]]
    O[kn]=e;print('>>',kn,[z[1] for z in b],[z[1] for z in w],'roda',[(t[0].round(2).tolist(),round(t[1],2),len(t[2])) for t in Wh],e['pf'],e['pb'],e.get('lb'))
json.dump(O,open('cars3.json','w'),separators=(',',':'));import os;print('>>',os.path.getsize('cars3.json')/1e6)
