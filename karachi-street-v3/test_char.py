import sys,os,time; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'lib'))
import bpy; from mathutils import Vector as Ve
T=time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); import puppet as P, characters as K
SC=bpy.context.scene; out=sys.argv[1]; who=sys.argv[2]; view=sys.argv[3:]
s=getattr(K,who)(); print('built',round(time.time()-T,1))
def L(k,loc,e,size=1,c=(1,1,1),to=(0,0,1.2)):
    l=bpy.data.lights.new('l',k); l.energy=e; l.color=c; o=bpy.data.objects.new('l',l); SC.collection.objects.link(o); o.location=loc; o.rotation_euler=(Ve(to)-Ve(loc)).to_track_quat('-Z','Y').to_euler(); 
    if k=='AREA': l.size=size
L('AREA',(-1.6,-2.2,2.6),110,1.2,(1,.85,.7)); L('AREA',(2.2,-1.5,1.8),35,2,(.6,.75,1)); L('AREA',(.8,2,2.6),130,1,(.7,.8,1))
w=bpy.data.worlds.new('w'); SC.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.35,.4,.5,1); w.node_tree.nodes['Background'].inputs[1].default_value=.5
bpy.ops.mesh.primitive_plane_add(size=20); bpy.context.object.data.materials.append(P.mat('fl',(.25,.25,.27),.8))
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); SC.collection.objects.link(cam); SC.camera=cam; SC.render.engine='CYCLES'; SC.cycles.samples=12; SC.cycles.use_denoising=True; SC.render.resolution_x=400; SC.render.resolution_y=640; SC.view_settings.view_transform='AgX'; SC.view_settings.look='AgX - Medium High Contrast'
hz=s.J['head'][2]+.12
V={'full':((-1.1,-3.6,1.2),(0,0,.95),50),'face':((-.25,-1.15,hz+.02),(0,0,hz),60),'side':((-1.2,-.35,hz),(0,0,hz-.03),60),'back':((1.4,3.2,1.5),(0,0,.95),50)}
POSE={'rest':{},'smile':dict(face={'mouth-corner-puller':.8,'mouth-open':.15,'eyebrows-left-up':.4,'eyebrows-right-up':.4}),'shock':dict(face={'mouth-open':.9,'eye-left-opened-up':1,'eye-right-opened-up':1,'eyebrows-left-up':1,'eyebrows-right-up':1}),'sad':dict(face={'mouth-depression':.8,'eyebrows-left-inner-up':1,'eyebrows-right-inner-up':1,'eye-left-closure':.3,'eye-right-closure':.3},head=(8,6,0)),
 'phone':dict(yaw=-20,head=(6,0,10),hands={'.R':dict(p=(-.13,-.30,1.22),d=(.25,-.1,1),n=(.35,.6,.25),pole=(-.5,.5,-1))},curl=((.25,.2,.3,.35,.4),(.5,.55,.6,.65,.7)),feet={'.L':dict(p=(.13,-.12,0),yaw=10),'.R':dict(p=(-.13,.1,0),yaw=-15)})}
for v in view:
    a,b=v.split(':'); s.pose(**POSE[b]); c=V[a]; cam.location=c[0]; cam.rotation_euler=(Ve(c[1])-Ve(c[0])).to_track_quat('-Z','Y').to_euler(); cam.data.lens=c[2]; SC.render.filepath=f'{out}/{who}_{a}_{b}.png'; t=time.time(); bpy.ops.render.render(write_still=True); print(v,round(time.time()-t,1),flush=True)
