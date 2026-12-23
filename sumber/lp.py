import bpy,math
from mathutils import Vector
import sys
bpy.ops.wm.read_factory_settings(use_empty=True)
U='/mnt/user-data/uploads/';S=bpy.context.scene
w=bpy.data.worlds.new('w');S.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.65,.75,.9,1)
s=bpy.data.objects.new('s',bpy.data.lights.new('s','SUN'));s.data.energy=3;s.rotation_euler=(.7,.2,.6);S.collection.objects.link(s)
KM=bpy.data.objects.new('k',bpy.data.cameras.new('k'));S.collection.objects.link(KM);S.camera=KM;KM.data.lens=50;KM.data.clip_end=1e5
S.render.engine='CYCLES';S.cycles.samples=12;S.cycles.device='CPU';S.cycles.use_denoising=False;S.render.resolution_x=520;S.render.resolution_y=340
n=0
for f in('d2ebba05-generic_passenger_car_pack.glb','generic_civil_service_vehicles_pack.glb'):
    b4=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=U+f);N=[o for o in bpy.data.objects if o not in b4];bpy.context.view_layer.update()
    M=[o for o in N if o.type=='MESH'];G=[]
    for o in M:
        P=[o.matrix_world@Vector(c) for c in o.bound_box];a=[min(p[i] for p in P) for i in range(3)];b=[max(p[i] for p in P) for i in range(3)]
import numpy as np
from shapely.geometry import MultiPoint
from mathutils import Matrix
bpy.context.view_layer.update()
A=[o for o in bpy.data.objects if o.type=='MESH' and 'Cylinder' not in o.name]
PK={'compact':('Compact Body','Wheel_C'),'coupe':('Coupe Body','Wheel_F'),'hatch':('Hatchback Body','Wheel_B'),'mpv':('minivan body','Wheel_D'),'jip':('Offroad Body','Wheel_G'),'pikap':('Pickup Body','Wheel_E'),'sedan':('Sedan Body','Wheel_A'),'sportk':('Sport body','Wheel_H'),'suv':('SUV Body','Wheel_E'),'wagon':('Wagon Body','Wheel_A')}
CV={'ambulans':'ambulance','bas':'citybus','bomba':'fire_truck','sampah':'garbage_truck','polis':'police_sedan','servis':'rdservtruck','sekolah':'school_bus','teksi':'taxi','tunda':'towtruck','van':'postvan'}
VV={}
def ctr(o):P=[o.matrix_world@Vector(c) for c in o.bound_box];return sum(P,Vector())/8
for k,(b,wh) in PK.items():
    B=[o for o in A if o.name.startswith(b)];c=ctr(B[0]);W=[o for o in A if o.name.startswith(wh) and (ctr(o)-c).length<2.6];VV[k]=(B,W)
for k,b in CV.items():VV[k]=([o for o in A if o.name.startswith(b+'_')],[])
FM={}
for k,(B,W) in VV.items():
    P=np.concatenate([np.array([(o.matrix_world@v.co)[:2] for v in o.data.vertices]) for o in B+W]);R=MultiPoint(P).minimum_rotated_rectangle;q=np.array(R.exterior.coords)[:4];e=q[1]-q[0];f=q[2]-q[1];L=e if np.hypot(*e)>np.hypot(*f) else f;a=math.atan2(L[1],L[0]);c=R.centroid
    FM[k]=(c.x,c.y,a,max(np.hypot(*e),np.hypot(*f)),min(np.hypot(*e),np.hypot(*f)))
if __name__=='__main__' and len(sys.argv)>1:
    from PIL import Image
    o_=Image.new('RGB',(520*4,340*10));
    for o in A:o.hide_render=True
    for o in bpy.data.objects:
        if 'Cylinder' in o.name:o.hide_render=True
    for n,(k_,(B,W)) in enumerate(VV.items()):
        x,y,a,l,w_=FM[k_];print('>>',k_,round(l,2),round(w_,2),len(W))
        for o in B+W:o.hide_render=False
        for j,d in enumerate((1,-1)):
            t=a+(.6 if d>0 else math.pi-.6);KM.location=(x+math.cos(t)*l*1.5,y+math.sin(t)*l*1.5,l*.5);KM.rotation_euler=(Vector((x,y,.8))-KM.location).to_track_quat('-Z','Y').to_euler();S.render.filepath='/home/claude/impot/q.png';bpy.ops.render.render(write_still=True);o_.paste(Image.open('q.png').convert('RGB'),(520*((n%2)*2+j),340*(n//2)))
        for o in B+W:o.hide_render=True
    o_.save('pek.png')
