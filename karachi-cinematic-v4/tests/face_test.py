"""Phase 2: original CC0-skinned Chacha speaks, blinks, turns his head and reacts. args: OUT part parts [preview times]"""
import sys,os,time,math,wave; H=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0]=[H,H+'/lib']
import bpy; from mathutils import Vector as Ve
bpy.ops.wm.read_factory_settings(use_empty=True); import puppet as P,cast as K,lipsync
OUT,part,parts=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); W=OUT+'/../cast/chacha1_%s.wav'; SC=bpy.context.scene
s=K.chacha(); FPS=30
def dur(k):
    with wave.open(W%k) as w: return w.getnframes()/w.getframerate()
LN={'c1':(.7,'Beta do chai ke paise'),'c4':(5.0,'Dono ka rona khatam ho gaya ho toh meri chai ke paise de do')}
TR={k:lipsync.track(W%k,t) for k,(a,t) in LN.items()}; END=LN['c4'][0]+dur('c4')+1.6; N=int(END*FPS); print('N',N)
VIS={'A':{'mouth-open':.62,'mouth-part-later':.12},'E':{'mouth-open':.26,'mouth-retraction':.5},'O':{'mouth-open':.42,'mouth-pursing':.45,'mouth-protusion':.35},'U':{'mouth-open':.18,'mouth-pursing':.75,'mouth-protusion':.55},'M':{'mouth-compression':.75},'F':{'mouth-open':.10,'mouth-compression':.35},'L':{'mouth-open':.24},'S':{'mouth-open':.12,'mouth-retraction':.38},'K':{'mouth-open':.22}}
ez=lambda x:(lambda u:u*u*(3-2*u))(max(0,min(1,x))); key=lambda t,a,d=.35:ez((t-a)/d); sin=math.sin
def frame(t):
    f={'eye-left-closure':.16,'eye-right-closure':.16,'eyebrows-left-down':.25,'eyebrows-right-down':.25}; jaw=0
    for k,(a,_) in LN.items():
        i=int((t-a)*60); T=TR[k]
        if 0<=i<len(T['jaw']):
            jaw=T['jaw'][i]
            for c,v in VIS.items():
                for u,x in v.items(): f[u]=f.get(u,0)+x*T[c][i]*((.35+.65*min(1.1,jaw)) if u=='mouth-open' else .7)
    turn=key(t,2.7,.55)-key(t,4.3,.5); tired=key(t,3.2,.3)-key(t,4.2,.3); end=key(t,LN['c4'][0]+dur('c4')+.35,.3)
    f['eyebrows-left-up']=.75*tired+.25*jaw+.9*end; f['eyebrows-right-up']=.2*jaw
    for b in(.45,2.62,3.9,4.95,7.3,END-.75):
        d=(t-b)/.18
        if 0<=d<=1:
            c=max(0,1-abs(d-.4)/.5)
            for q in('left','right'): f[f'eye-{q}-closure']=max(f[f'eye-{q}-closure'],c)
    br=sin(t*2*math.pi/3.6); look=(-.35+1.3*turn,-2.0,1.52+.05*sin(t*.9))
    s.pose(chest=(3+.8*br,0,4*turn),neck=(1,0,10*turn),head=(2+3*jaw*.5+4*tired,3*turn+1.2*sin(t*.8)+5*end,-6+20*turn),shrug=(.8*br,.8*br),face=f,look=look)
def L(k,loc,e,size,c,to=(0,0,1.45)):
    l=bpy.data.lights.new('l',k); l.energy=e; l.color=c; l.size=size; o=bpy.data.objects.new('l',l); SC.collection.objects.link(o); o.location=loc; o.rotation_euler=(Ve(to)-Ve(loc)).to_track_quat('-Z','Y').to_euler()
L('AREA',(-1.5,-1.8,2.3),62,.8,(1,.86,.70)); L('AREA',(1.9,-1.2,1.6),14,1.5,(.6,.75,1)); L('AREA',(.9,1.0,2.4),60,.8,(1,.7,.45))
w=bpy.data.worlds.new('w'); SC.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.3,.35,.45,1); w.node_tree.nodes['Background'].inputs[1].default_value=.35
bpy.ops.mesh.primitive_plane_add(size=8,location=(0,1.5,1),rotation=(math.pi/2,0,0)); bpy.context.object.data.materials.append(P.mat('wall',(.16,.30,.28),.8,bump=(6,.4)))
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); SC.collection.objects.link(cam); SC.camera=cam; cam.data.lens=92; hz=s.J['head'][2]+.06
SC.render.engine='CYCLES'; SC.cycles.samples=8; SC.cycles.use_denoising=True; SC.cycles.max_bounces=3; SC.render.use_persistent_data=True; SC.render.threads_mode='FIXED'; SC.render.threads=2; SC.render.resolution_x=540; SC.render.resolution_y=960; SC.view_settings.view_transform='AgX'; SC.view_settings.look='AgX - Medium High Contrast'
F=[int(float(x)*FPS) for x in sys.argv[4:]] or [i for i in range(N) if i%parts==part]
for i in F:
    p=f'{OUT}/f_{i:04d}.png'
    if os.path.exists(p) and not sys.argv[4:]: continue
    t=i/FPS; frame(t); u=t/END; loc=Ve((-.28,-1.62+.22*u,hz-.03)); cam.location=loc; cam.rotation_euler=(Ve((0,0,hz-.02))-loc).to_track_quat('-Z','Y').to_euler(); SC.render.filepath=p; q=time.time(); bpy.ops.render.render(write_still=True); print(i,round(time.time()-q,1),flush=True)
