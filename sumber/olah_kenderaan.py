import bpy,bmesh,json,base64,numpy as np,sys,math
b64=lambda a,t:base64.b64encode(np.asarray(a).astype(t).tobytes()).decode()
def muat(f):bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=f);return[o for o in bpy.data.objects if o.type=='MESH']
def gabung(L,geser=(0,0,0),sk=1):
    bpy.ops.object.select_all(action='DESELECT');N=[]
    for o in L:
        q=o.copy();q.data=o.data.copy();bpy.context.collection.objects.link(q);M=o.matrix_world.copy();q.parent=None;q.data.transform(M);q.matrix_world.identity();N.append(q)
        for u in list(q.data.uv_layers)[1:]:q.data.uv_layers.remove(u)
        if q.data.uv_layers:q.data.uv_layers[0].name='UV'
    for q in N:q.select_set(True)
    bpy.context.view_layer.objects.active=N[0]
    if len(N)>1:bpy.ops.object.join()
    o=bpy.context.view_layer.objects.active
    for v in o.data.vertices:v.co=[(v.co[i]-geser[i])*sk for i in range(3)]
    return o
def ringkas(o,n,ang=35):
    q=o.copy();q.data=o.data.copy();bpy.context.collection.objects.link(q)
    bm=bmesh.new();bm.from_mesh(q.data);bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=2e-5);bmesh.ops.triangulate(bm,faces=bm.faces);bmesh.ops.recalc_face_normals(bm,faces=bm.faces) if 0 else None;c=len(bm.faces)
    for f in bm.faces:f.smooth=True
    bm.to_mesh(q.data);bm.free();q.data.normals_split_custom_set([(0,0,0)]*len(q.data.loops))if 0 else None
    if q.data.has_custom_normals:
        bpy.context.view_layer.objects.active=q;bpy.ops.mesh.customdata_custom_splitnormals_clear()
    if n<c:m=q.modifiers.new('d','DECIMATE');m.ratio=n/c;m.use_collapse_triangulate=True
    d=bpy.context.evaluated_depsgraph_get();e=q.evaluated_get(d);me=bpy.data.meshes.new_from_object(e);me.set_sharp_from_angle(angle=math.radians(ang));me.calc_loop_triangles()
    co=np.array([v.co[:] for v in me.vertices]);nl=np.array([x.vector[:] for x in me.corner_normals]);li=np.array([t.loops[:] for t in me.loop_triangles]);vi=np.array([l.vertex_index for l in me.loops]);mi=np.array([t.material_index for t in me.loop_triangles]);uv=np.array([u.uv[:] for u in me.uv_layers[0].data]) if me.uv_layers else np.zeros((len(vi),2))
    names=[m.name if m else '' for m in me.materials];f=lambda a:np.c_[a[:,0],a[:,2],-a[:,1]]
    return f(co[vi[li.ravel()]]),f(nl[li.ravel()]),uv[li.ravel()],[names[i] for i in mi]
def pak(p,n,u=None,c=None,m=None):
    K=[np.round(p*6000),np.round(n*127)]
    if u is not None:K.append(np.round(np.clip(u,0,1)*65535))
    if c is not None:K+=[np.round(c),np.round(m)]
    U,inv=np.unique(np.concatenate(K,1).astype(int),axis=0,return_inverse=True);assert len(U)<65536,len(U);d=dict(s=6000,p=b64(U[:,:3],'<i2'),n=b64(U[:,3:6],'i1'),i=b64(inv.ravel(),'<u2'));k=6
    if u is not None:d['u']=b64(U[:,6:8],'<u2');k=8
    if c is not None:d['c']=b64(U[:,k:k+3],'u1');d['m']=b64(U[:,k+3:k+6],'u1')
    print(len(p)//3,len(U));return d
O={}
# ---- motor (CC BY, Split Studios) ----
L=muat('motor.glb');GZ=-.775;A=((-1.465,-.11),(1.525,-.11));ba=[o for o in L if 'Base' in o.name];gl=[o for o in L if 'Base' not in o.name]
j=gabung(ba);bm=bmesh.new();bm.from_mesh(j.data);bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5);lay=bm.faces.layers.int.new('k');seen=set()
for v in list(bm.verts):
    if v in seen:continue
    q=[v];seen.add(v);P=[]
    while q:
        a=q.pop();P.append(a)
        for e in a.link_edges:
            w=e.other_vert(a)
            if w not in seen:seen.add(w);q.append(w)
    X=np.array([a.co[:] for a in P]);k=0
    for i,(y,z) in enumerate(A):
        if np.hypot(X[:,1]-y,X[:,2]-z).max()<.675 and np.abs(X[:,0]).max()<.262 and len(P)!=1640:k=i+1
    for a in P:
        for f in a.link_faces:f[lay]=k
bs=[]
for k in range(3):
    b2=bm.copy();l2=b2.faces.layers.int['k'];bmesh.ops.delete(b2,geom=[f for f in b2.faces if f[l2]!=k],context='FACES');me=bpy.data.meshes.new(f'b{k}');b2.to_mesh(me);b2.free()
    for m in j.data.materials:me.materials.append(m)
    o=bpy.data.objects.new(f'b{k}',me);bpy.context.collection.objects.link(o)
    g=(0,0,GZ) if k==0 else (0,A[k-1][0],A[k-1][1])
    for v in me.vertices:v.co=[(v.co[i]-g[i])*.5 for i in range(3)]
    bs.append(o);print('motor',k,len(me.polygons))
def bt(o,n):p,q,u,_=ringkas(o,n);u=u.copy();u[:,1]=1-u[:,1];return pak(p,q,u)
g=gabung(gl,(0,0,GZ),.5);p,q,u,mm=ringkas(g,1300);C={'Blue':(90,190,255)};e=dict(p=b64(np.round(p*6000),'<i2'),c=b64(np.repeat([C.get(x,(255,40,20)) for x in mm],3,0),'u1'))
O['motor']=dict(b=[bt(bs[0],22000),bt(bs[0],6000),bt(bs[0],1600)],w=[bt(bs[1],5000),bt(bs[1],1400),bt(bs[1],420)],w2=[bt(bs[2],5000),bt(bs[2],1400),bt(bs[2],420)],e=e,r=.3325,W=[[0,.3325,.7325],[0,.3325,-.7625,1]])
# ---- kereta sport (CC BY, Khronos / Unity Fan / Darmstadt Graphics) ----
L=muat('/home/claude/khronosgroup/gltf-sample-assets/Models/CarConcept/GLB/CarConcept.glb')
bd=[o for o in L if (o.name.startswith('Body') and 'Interior' not in o.name and 'Wipers' not in o.name) or o.name in('Engine',)];wp=[o for o in L if o.name=='BodyWindshieldWipers'];pl=[o for o in L if o.name=='License Plate'];wh=[o for o in L if o.name.startswith('WheelRearL') and 'Pad' not in o.name or o.name=='Mesh_93'];print(len(bd),len(wh))
def mt(n):
    k={'Paint 1':((255,255,255),(1,.28,.15)),'Paint 2':((26,26,28),(0,.25,.3)),'Glass':((10,13,16),(0,.04,.25)),'Mechanical':((14,14,15),(0,.7,.1)),'Hardware':((95,95,98),(0,.4,.8)),'Mirror':((200,205,210),(0,.03,1)),'Brakelight':((225,16,14),(0,.15,0)),'Signallight':((235,125,20),(0,.15,0)),'Headlight':((240,246,255),(0,.12,0)),'Disc':((120,122,126),(0,.35,.9)),'Tire':((18,18,19),(0,.85,0)),'Rim2':((205,208,212),(0,.12,1)),'Rim1':((16,16,18),(0,.3,.3)),'License':((235,235,235),(0,.6,0))}
    for a,b in k.items():
        if n.startswith(a):return b
    return((14,14,15),(0,.6,0))
def ct(o,n,ang=40):p,q,_,mm=ringkas(o,n,ang);z=[mt(x) for x in mm];return pak(p,q,None,np.repeat(np.array([a[0] for a in z],float),3,0),np.repeat(np.array([a[1] for a in z],float)*255,3,0))
print(sorted({m.name for o in bd+wh for m in o.data.materials}))
B=gabung(bd,(0,-.24,0));w=gabung(wh,(.985,1.315,.385));O['kupe']=dict(v=2,b=[ct(B,30000),ct(B,9000),ct(B,3000),ct(B,1000)],w=[ct(w,5000),ct(w,1500),ct(w,480),ct(w,160)],r=.385,W=[[s*.985,.385,z] for z in(1.24,-1.555) for s in(1,-1)],pr=[.255,-2.17])
json.dump(O,open('kend2.json','w'),separators=(',',':'));import os;print(os.path.getsize('kend2.json')/1e6)
