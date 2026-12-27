import sys,os,time,json; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'lib'))
import bpy; from mathutils import Vector as Ve; from math import radians as R
T=time.time(); bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); SC=bpy.context.scene; D=json.loads(SC['kit']); O=bpy.data.objects
O[D['rick']['root']].location=(2.6,9.5,0); O[D['rick2']['root']].location=(-2.7,17,0); O[D['bus']].location=(0,44,0); O[D['bus']].rotation_euler=(0,0,R(90)); O[D['bike']['root']].location=(.6,0,0); O[D['cat']].location=(-2.9,.6,0)
print('load',round(time.time()-T,1),len(O),flush=True)
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); SC.collection.objects.link(cam); SC.camera=cam; SC.render.engine='CYCLES'; C=SC.cycles; C.samples=int(os.environ.get('SPP',6)); C.use_denoising=True; C.max_bounces=3; C.diffuse_bounces=2; C.glossy_bounces=2; C.transmission_bounces=0; C.transparent_max_bounces=4; C.sample_clamp_indirect=3; C.use_adaptive_sampling=False; SC.render.use_persistent_data=True; C.debug_use_spatial_splits=False
SC.render.resolution_x=432; SC.render.resolution_y=768; SC.view_settings.look='AgX - Medium High Contrast'
V={'a':((.3,-6.5,1.6),(-.4,4,2.2),28,1),'b':((.3,-6.5,1.6),(-.4,4,2.2),28,0),'c':((-1.6,-1.8,1.15),(.7,0,.6),40,1),'d':((.4,.8,1.5),(-4.4,3.4,1.5),26,1),'e':((-1.6,3.5,1.7),(3.8,7,1.4),26,1)}
for v in sys.argv[3:]:
    p,t,l,on=V[v[0]]; cam.location=(p[0]+.01*len(v),p[1],p[2]); cam.rotation_euler=(Ve(t)-Ve(p)).to_track_quat('-Z','Y').to_euler(); cam.data.lens=l
    for o,e,y,g in D['lamps']: O[o].data.energy=e*on; O[o].hide_render=not on
    for m,e,y in D['emit']:
        i=next(n for n in bpy.data.materials[m].node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs['Emission Strength']
        if i.default_value!=e*on: i.default_value=e*on
    SC.render.filepath=f'{sys.argv[2]}/env_{v}.png'; t0=time.time(); bpy.ops.render.render(write_still=True); print(v,round(time.time()-t0,1),flush=True)
