"""Stylised human characters built on the CC0 MakeHuman base mesh: skin, eyes, hair, clothes, rig, IK posing, facial shapes."""
import bpy,bmesh,math,random
import numpy as np
from math import sin,cos,pi,radians as R
from mathutils import Vector as Ve,Matrix as Mx,Quaternion as Qu
from mathutils.kdtree import KDTree
import mh
C=None
def col(): return bpy.context.scene.collection
# ------------------------------------------------------------------ materials
def nodes(m):
    m.use_nodes=True; nt=m.node_tree; return nt,next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
def mat(name,c=(.5,.5,.5),rough=.6,metal=0,emit=0,ec=None,coat=0,sheen=0,sss=0,bump=None,spec=.5):
    if name in bpy.data.materials: return bpy.data.materials[name]
    m=bpy.data.materials.new(name); nt,b=nodes(m); I=b.inputs
    I['Base Color'].default_value=(*c,1); I['Roughness'].default_value=rough; I['Metallic'].default_value=metal; I['Specular IOR Level'].default_value=spec
    I['Coat Weight'].default_value=coat; I['Sheen Weight'].default_value=sheen; I['Subsurface Weight'].default_value=sss
    if emit: I['Emission Color'].default_value=(*(ec or c),1); I['Emission Strength'].default_value=emit; m.cycles.emission_sampling='NONE'
    if bump:
        sc,st=bump; n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=sc; n.inputs['Detail'].default_value=4; tc=nt.nodes.new('ShaderNodeTexCoord')
        bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=st; bp.inputs['Distance'].default_value=.01
        nt.links.new(tc.outputs['Object'],n.inputs[0]); nt.links.new(n.outputs[0],bp.inputs['Height']); nt.links.new(bp.outputs[0],b.inputs['Normal'])
    return m
def cloth(name,c,c2=None,weave=900,stripe=None):
    """woven fabric: two-tone thread noise, soft sheen, fine weave bump"""
    if name in bpy.data.materials: return bpy.data.materials[name]
    m=mat(name,c,.88,sheen=.35,spec=.25); nt,b=nodes(m); L=nt.links.new; N=nt.nodes.new
    tc=N('ShaderNodeTexCoord'); n=N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=7; n.inputs['Detail'].default_value=6; r=N('ShaderNodeValToRGB')
    c2=c2 or tuple(x*.72 for x in c); r.color_ramp.elements[0].color=(*c2,1); r.color_ramp.elements[1].color=(*c,1); r.color_ramp.elements[0].position=.32; r.color_ramp.elements[1].position=.62
    L(tc.outputs['Object'],n.inputs[0]); L(n.outputs[0],r.inputs[0]); L(r.outputs[0],b.inputs['Base Color'])
    v=N('ShaderNodeTexNoise'); v.inputs['Scale'].default_value=weave*.35; bp=N('ShaderNodeBump'); bp.inputs['Strength'].default_value=.25; bp.inputs['Distance'].default_value=.002
    L(tc.outputs['Object'],v.inputs[0]); L(v.outputs[0],bp.inputs['Height']); L(bp.outputs[0],b.inputs['Normal']); return m
def skinmat():
    if 'skin' in bpy.data.materials: return bpy.data.materials['skin']
    m=mat('skin',(.5,.3,.2),.5,spec=.38,sss=.12); nt,b=nodes(m); L=nt.links.new; N=nt.nodes.new
    b.inputs['Subsurface Radius'].default_value=(1,.35,.2); b.inputs['Subsurface Scale'].default_value=.012
    a=N('ShaderNodeVertexColor'); a.layer_name='skin'; tc=N('ShaderNodeTexCoord'); n=N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=26; n.inputs['Detail'].default_value=5
    mx=N('ShaderNodeMix'); mx.data_type='RGBA'; mx.blend_type='OVERLAY'; mx.inputs[0].default_value=.22; L(tc.outputs['Object'],n.inputs[0]); L(a.outputs[0],mx.inputs[6]); L(n.outputs[0],mx.inputs[7]); L(mx.outputs[2],b.inputs['Base Color'])
    p=N('ShaderNodeTexNoise'); p.inputs['Scale'].default_value=420; bp=N('ShaderNodeBump'); bp.inputs['Strength'].default_value=.12; bp.inputs['Distance'].default_value=.002; L(tc.outputs['Object'],p.inputs[0]); L(p.outputs[0],bp.inputs['Height']); L(bp.outputs[0],b.inputs['Normal'])
    return m
def photomat(name):
    n_='photo_'+name
    if n_ in bpy.data.materials: return bpy.data.materials[n_]
    import os
    m=mat(n_,(.5,.3,.2),.66,spec=.25); nt,b=nodes(m); L=nt.links.new; N=nt.nodes.new
    b.inputs['Subsurface Radius'].default_value=(1,.35,.2); b.inputs['Subsurface Scale'].default_value=.006
    im=N('ShaderNodeTexImage'); im.image=bpy.data.images.load(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','textures','skins',name+'.jpg')); im.image.pack()
    L(im.outputs[0],b.inputs['Base Color']); bp=N('ShaderNodeBump'); bp.inputs['Strength'].default_value=.35; bp.inputs['Distance'].default_value=.003; L(im.outputs[0],bp.inputs['Height']); L(bp.outputs[0],b.inputs['Normal']); return m
def eyemat():
    if 'eye' in bpy.data.materials: return bpy.data.materials['eye']
    m=mat('eye',(.8,.78,.74),.22,coat=1); nt,b=nodes(m); L=nt.links.new; N=nt.nodes.new; b.inputs['Coat Roughness'].default_value=.03
    a=N('ShaderNodeVertexColor'); a.layer_name='eye'; L(a.outputs[0],b.inputs['Base Color']); return m
# ------------------------------------------------------------------ mesh helpers
def obj(name,v,f,m=None,smooth=True):
    me=bpy.data.meshes.new(name); me.from_pydata([tuple(x) for x in v],[],[tuple(x) for x in f]); o=bpy.data.objects.new(name,me); col().objects.link(o)
    for q in (m if isinstance(m,(list,tuple)) else [m] if m else []): me.materials.append(q)
    if smooth: me.shade_smooth()
    return o
def sm(x,a,b): u=np.clip((x-a)/(b-a),0,1); return u*u*(3-2*u)
def compact(V,faces):
    ids=sorted({i for f in faces for i in f}); mp={k:i for i,k in enumerate(ids)}; return np.array(ids),V[ids],[[mp[i] for i in f] for f in faces]
def normals(V,F):
    n=np.zeros_like(V)
    for f in F: k=np.cross(V[f[2]]-V[f[0]],V[f[3 if len(f)>3 else 1]]-V[f[1]]) if len(f)>3 else np.cross(V[f[1]]-V[f[0]],V[f[2]]-V[f[0]]); n[f]+=k
    return n/np.maximum(1e-12,np.linalg.norm(n,axis=1))[:,None]
def tube(path,rad,sides=6,cap=True):
    """tapered tube along path (list of 3-vectors)"""
    P=[Ve(p) for p in path]; V=[];F=[]; up=Ve((0,0,1)); n=len(P)
    for i,p in enumerate(P):
        d=(P[min(n-1,i+1)]-P[max(0,i-1)]).normalized(); s=d.cross(up if abs(d.z)<.95 else Ve((1,0,0))).normalized(); t=s.cross(d)
        r=rad[i] if hasattr(rad,'__len__') else rad
        for k in range(sides): a=2*pi*k/sides; V.append(p+(s*cos(a)+t*sin(a))*r)
    for i in range(n-1):
        for k in range(sides): a=i*sides+k; b=i*sides+(k+1)%sides; F.append((a,b,b+sides,a+sides))
    if cap: F.append(tuple(range(sides))[::-1]); F.append(tuple((n-1)*sides+k for k in range(sides)))
    return np.array([tuple(v) for v in V]),F
# ------------------------------------------------------------------ reduced skeleton
FING=[f'finger{i}-{j}' for i in range(1,6) for j in range(1,4)]
def reduce_bone(b):
    s=b[-2:] if b[-2:] in('.L','.R') else ''; n=b[:-2] if s else b
    if n in('root','spine05','pelvis','genitals'): return 'hips'
    if n in('spine04','spine03'): return 'waist'
    if n in('spine02','spine01','breast'): return 'chest'
    if n.startswith('neck'): return 'neck'
    if n in('clavicle','shoulder01'): return 'clav'+s
    if n.startswith('upperarm'): return 'uarm'+s
    if n.startswith('lowerarm'): return 'farm'+s
    if n=='wrist' or n.startswith('metacarpal'): return 'hand'+s
    if n.startswith('finger'): return n+s
    if n.startswith('upperleg'): return 'thigh'+s
    if n.startswith('lowerleg'): return 'shin'+s
    if n.startswith('foot'): return 'foot'+s
    if n.startswith('toe'): return 'toe'+s
    return 'head'
SK={'hips':(None,'spine05'),'waist':('hips','spine04'),'chest':('waist','spine02'),'neck':('chest','neck01'),'head':('neck','head')}
for s in('.L','.R'):
    SK.update({'clav'+s:('chest','clavicle'+s),'uarm'+s:('clav'+s,'upperarm01'+s),'farm'+s:('uarm'+s,'lowerarm01'+s),'hand'+s:('farm'+s,'wrist'+s),'thigh'+s:('hips','upperleg01'+s),'shin'+s:('thigh'+s,'lowerleg01'+s),'foot'+s:('shin'+s,'foot'+s),'toe'+s:('foot'+s,'toe3-1'+s)})
    for i in range(1,6):
        for j in range(1,4): SK[f'finger{i}-{j}{s}']=(('hand'+s) if j==1 else f'finger{i}-{j-1}{s}',f'finger{i}-{j}{s}')
ORDER=list(SK); BI={b:i for i,b in enumerate(ORDER)}
def basis(d,p):
    d=Ve(d).normalized(); p=Ve(p); p=p-d*p.dot(d); p=p.normalized() if p.length>1e-6 else d.orthogonal().normalized(); return Mx((d,p,d.cross(p))).transposed()
class Puppet:
    """cfg keys: gender, age, race, muscle, weight, targets{path:w}, height, headk, skin(rgb), hair, top, bottom ... see characters.py"""
    def __init__(s,name,cfg):
        s.name=name; s.c=cfg; B=mh.base(); rnd=random.Random(cfg.get('seed',1)); s.rnd=rnd
        V=B['V']+mh.macro(cfg.get('gender','male'),cfg.get('age',{'young':1}),cfg.get('race',{'caucasian':.65,'african':.15,'asian':.2}),cfg.get('muscle',{'averagemuscle':1}),cfg.get('weight',{'averageweight':1}))
        T=dict(cfg.get('targets',{}))
        for t,w in T.items():
            if t.startswith('*'): 
                for q in('l','r'): V=V+w*mh.target(t[1:].replace('@',q))
            else: V=V+w*mh.target(t)
        units={u:mh.target('expression/units/caucasian/'+u) for u in mh.UNITS}
        # --- stylise: large head, larger hands, whole-body height
        jn=lambda n,k='head': mh.joint(V,B['R'][n][k])
        nk=jn('neck01'); hd=jn('head'); k=cfg.get('headk',1.3); piv=np.array([0,hd[1]+.01,nk[2]+.02])
        h=sm(V[:,2],nk[2]+.015,hd[2]+.0)*(np.abs(V[:,0])<.2); fac=1+(k-1)*h
        V=piv+(V-piv)*fac[:,None]; units={u:d*fac[:,None] for u,d in units.items()}
        for q in('.L','.R'):
            w0=jn('wrist'+q); hw=np.zeros(len(V))
            for b,ws in B['W'].items():
                if b.endswith(q) and (b.startswith(('finger','metacarpal','wrist'))):
                    for i,w in ws: hw[i]+=w
            hk=cfg.get('handk',1.13); jm=np.zeros(len(V),bool)
            for f,g in zip(B['F'],B['G']):
                if g.startswith('joint-'+('l' if q=='.L' else 'r')+'-finger') or g.startswith('joint-'+('l' if q=='.L' else 'r')+'-hand'): jm[f]=True
            hw=np.where(jm,1,np.clip(hw,0,1)); V=w0+(V-w0)*(1+(hk-1)*hw)[:,None]
        ground=V[:13380,2].min(); H=cfg.get('height',1.74); sc=H/(V[:13380,2].max()-ground); V=(V-[0,0,ground])*sc+[0,0,cfg.get('sole',.018)]; units={u:d*sc for u,d in units.items()}
        s.V=V; s.units=units; s.sc=sc; s.H=H
        s.J={b:mh.joint(V,B['R'][m]['head']) for b,(p,m) in SK.items()}; s.eyeJ={q:mh.joint(V,B['R']['eye'+q]['head']) for q in('.L','.R')}
        Wm=np.zeros((len(V),len(ORDER)))
        for b,ws in B['W'].items():
            j=BI[reduce_bone(b)]
            for i,w in ws: Wm[i,j]+=w
        s.W=Wm/np.maximum(1e-9,Wm.sum(1))[:,None]; s.dom=s.W.argmax(1)
        s.G=B['G']; s.F=B['F']; s.kd=None
        s.build_rig(); s.build_body(); s.build_eyes()
        s.att=[]   # (object, bone, rest matrix)
        s.props={}
    def faces(s,*g): g=set(g); return [f for f,q in zip(s.F,s.G) if q in g]
    def bones(s,*pre): return np.array([o.startswith(tuple(pre)) for o in ORDER])[s.dom]
    # ---- rig
    def build_rig(s):
        a=bpy.data.armatures.new(s.name+'_rig'); s.rig=bpy.data.objects.new(s.name,a); col().objects.link(s.rig); bpy.context.view_layer.objects.active=s.rig; bpy.ops.object.mode_set(mode='EDIT')
        for b,(p,_) in SK.items():
            e=a.edit_bones.new(b); e.head=s.J[b]; e.tail=Ve(s.J[b])+Ve((0,0,.06)); e.roll=0
            if p: e.parent=a.edit_bones[p]
        bpy.ops.object.mode_set(mode='OBJECT'); s.rest={b:a.bones[b].matrix_local.copy() for b in ORDER}; s.restI={b:m.inverted() for b,m in s.rest.items()}
        s.rig.hide_render=True
        s.lim={}
        for q in('.L','.R'):
            sh,el,wr=[Ve(s.J[k+q]) for k in('uarm','farm','hand')]; hp,kn,an=[Ve(s.J[k+q]) for k in('thigh','shin','foot')]
            mid=Ve(s.J['finger3-1'+q]); f2=Ve(s.J['finger2-1'+q]); f5=Ve(s.J['finger5-1'+q]); fd=(mid-wr).normalized(); lat=(f2-f5).normalized(); pn=fd.cross(lat).normalized()*(1 if q=='.L' else -1)
            bend=(el-(sh+wr)/2); bend=bend if bend.length>.004 else Ve((0,.1,-.05)); kb=Ve((0,-1,0))
            s.lim[q]=dict(a=(el-sh).length,b=(wr-el).length,u=basis(el-sh,bend).inverted(),f=basis(wr-el,bend).inverted(),h=basis(fd,pn).inverted(),
                la=(kn-hp).length,lb=(an-kn).length,t=basis(kn-hp,kb).inverted(),s=basis(an-kn,kb).inverted(),lat=lat,fd=fd,pn=pn,palm=wr+fd*(mid-wr).length*.75)
    def bind(s,o,W):
        for j,b in enumerate(ORDER):
            idx=np.nonzero(W[:,j]>.002)[0]
            if len(idx)==0: continue
            g=o.vertex_groups.new(name=b)
            q=np.round(W[idx,j],2)
            for val in np.unique(q): g.add(idx[q==val].tolist(),float(val),'REPLACE')
        m=o.modifiers.new('rig','ARMATURE'); m.object=s.rig; o.parent=s.rig; return o
    def near(s,P,src=None,k=4):
        """inverse-distance weights/shape lookup from base-mesh vertices"""
        key='all' if src is None else id(src)
        if s.kd is None: s.kd={}
        if key not in s.kd:
            idx=np.arange(13380) if src is None else src; t=KDTree(len(idx))
            for i in idx: t.insert(s.V[i],int(i))
            t.balance(); s.kd[key]=(t,src)
        t=s.kd[key][0]; I=np.zeros((len(P),k),int); D=np.zeros((len(P),k))
        for n,p in enumerate(P):
            for m,(c_,i,d) in enumerate(t.find_n(p,k)): I[n,m]=i; D[n,m]=1/(d+1e-4)**2
        return I,D/D.sum(1)[:,None]
    def xferW(s,P,src=None,k=4): I,D=s.near(P,src,k); return (s.W[I]*D[:,:,None]).sum(1)
    # ---- skin, teeth, lashes, brows, moustache in one mesh so every facial shape moves them together
    def build_body(s):
        c=s.c; V=s.V; keep=c.get('bare',('head','neck','hand','finger','farm','foot','toe'))
        vis=s.bones(*keep)|(s.bones('chest','clav')&(V[:,2]>s.J['neck'][2]-c.get('neckline',.05)*s.sc)); body=[f for f in s.faces('body') if all(vis[i] for i in f)]
        parts=[('skin',body)]
        mats=[photomat(c['photo']) if c.get('photo') else skinmat(),mat('teeth',(.86,.82,.72),.25,coat=.5),mat('tongue',(.5,.13,.11),.4),mat('lash',(.012,.01,.01),.6),s.hairmat()]
        F=[];M=[]
        def add(fs,mi): F.extend(fs); M.extend([mi]*len(fs))
        add(body,0); add(s.faces('helper-upper-teeth','helper-lower-teeth'),1); add(s.faces('helper-tongue'),2)
        add([f for f in s.faces('helper-l-eyelashes-2','helper-r-eyelashes-2')],3)
        ftm={id(f):t for f,t in zip(mh.base()['F'],mh.base()['FT'])}; uvs=[mh.base()['UV'][i] for f in F for i in ftm[id(f)]]
        ids,P,FF=compact(V,F); U={u:d[ids] for u,d in s.units.items()}; W=s.W[ids]
        N=normals(V,s.faces('body')); s.N=N
        # colour paint
        tone=np.array(c.get('skin',(.42,.235,.14))); colr=np.tile(tone,(len(V),1))
        eL,eR=s.eyeJ['.L'],s.eyeJ['.R']; ed=np.linalg.norm(eL-eR); mid=(eL+eR)/2
        lipd=sum(np.linalg.norm(mh.target('mouth/'+t),axis=1) for t in('mouth-lowerlip-volume-incr','mouth-upperlip-volume-incr')); lip=np.clip(lipd/lipd.max()*2.2,0,1); s.lip=lip
        lv=np.nonzero(lip>.6)[0]; s.mouth=V[lv].mean(0); s.mouthw=np.ptp(V[lv,0]); s.lipfront=V[lv,1].min()
        g=lambda p,r: np.exp(-(np.linalg.norm(V-np.array(p),axis=1)/r)**2)
        hdv=V[:,2]>s.J['head'][2]-.05
        nose=np.array([0,V[(np.abs(V[:,0])<.01)&(np.arange(len(V))<13380)&hdv,1].min(),(mid[2]+s.mouth[2])/2]); s.nose=nose
        red=(g(nose+[0,.005,-.01],.3*ed)+sum(g([x*ed*.72,mid[1]-.0,mid[2]-.62*ed],.42*ed) for x in(-1,1)))*c.get('blush',.5); red=np.clip(red,0,1)[:,None]
        colr=colr*(1-red*.38)+np.array([.62,.2,.13])*red*.38
        ear=np.clip((np.abs(V[:,0])-np.abs(V[hdv,0]).max()*.9)/.01,0,1)*hdv; colr=colr*(1-ear[:,None]*.25)+np.array([.55,.18,.12])*ear[:,None]*.25
        under=sum(g([p[0],p[1]-.012,p[2]-.3*ed],.22*ed) for p in(eL,eR))[:,None]; colr*=1-.2*np.clip(under,0,1)
        st=c.get('stubble',.0)
        if st:
            z=V[:,2]; jawm=sm(-z,-(s.mouth[2]+.35*ed),-(s.mouth[2]-.05*ed))*sm(z,s.mouth[2]-1.25*ed,s.mouth[2]-.75*ed)*sm(-V[:,1],-(mid[1]+1.5*ed),-(mid[1]+1.1*ed)); jawm*=(1-np.clip(lip*1.6,0,1)); colr=colr*(1-st*jawm[:,None])+np.array([.06,.045,.04])*st*jawm[:,None]
        lc=np.array(c.get('lips',(.36,.13,.1))); colr=colr*(1-lip[:,None]*.8)+lc*lip[:,None]*.8
        inside=(np.abs(V[:,0])<s.mouthw*.62)&(np.abs(V[:,2]-s.mouth[2])<.05)&(V[:,1]>s.lipfront+.016*s.sc*1.2)&(V[:,1]<s.lipfront+.1)&(N[:,1]>-.2)&hdv; colr[inside]=(.13,.025,.02)
        palm=s.bones('hand','finger'); colr[palm]*=1.06
        # extra hair geometry bound to the face
        ex=[];
        def bindhair(v,f,mi):
            nonlocal P,W
            v=np.asarray(v); I,D=s.near(v); b0=len(P)
            for u in U: U[u]=np.concatenate([U[u],(s.units[u][I]*D[:,:,None]).sum(1)])
            P=np.concatenate([P,v]); W=np.concatenate([W,(s.W[I]*D[:,:,None]).sum(1)]); FF.extend([[i+b0 for i in q] for q in f]); M.extend([mi]*len(f)); ex.append(len(v))
        s._skinC=colr
        for v,f in s.brows()+s.tache()+s.beard(): bindhair(v,f,4)
        o=obj(s.name+'_body',P,FF,mats); o.data.polygons.foreach_set('material_index',M)
        uv=o.data.uv_layers.new(name='uv'); q=np.zeros((len(o.data.loops),2)); q[:len(uvs)]=uvs; uv.data.foreach_set('uv',q.ravel())
        ca=o.data.color_attributes.new('skin','FLOAT_COLOR','POINT'); cc=np.ones((len(P),4)); cc[:len(ids),:3]=colr[ids]; ca.data.foreach_set('color',cc.ravel())
        o.shape_key_add(name='Basis'); s.keys={}
        for u,d in U.items():
            kb=o.shape_key_add(name=u); kb.data.foreach_set('co',(P+d).ravel()); kb.slider_max=2; kb.slider_min=-1; s.keys[u]=[kb]
        s.bind(o,W); sb=o.modifiers.new('ss','SUBSURF'); sb.levels=0; sb.render_levels=c.get('subdiv',1); s.body=o
    def hairmat(s):
        h=s.c.get('haircol',(.018,.012,.009)); n='hair_%.3f_%.3f_%.3f'%h; return mat(n,h,.42,spec=.55,sheen=.15)
    def clump(s,p,n,d,L,r,droop=0,curl=0,segs=4,sides=5):
        p=Ve(p);n=Ve(n);d=Ve(d); path=[];
        for i in range(segs+1):
            u=i/segs; path.append(p+n*(.25*L*sin(u*pi*.8))*(1-droop)+d*L*u+Ve((0,0,-1))*droop*L*u*u)
        return tube(path,[r*(.75+.5*sin(pi*min(1,u*1.3)))*(1-.93*(i/segs)**1.7) for i in range(segs+1) for u in[i/segs]],sides)
    def brows(s):
        c=s.c; out=[]; fine=c.get('finebrow',0); rg=random.Random(5); ed=np.linalg.norm(s.eyeJ['.L']-s.eyeJ['.R']); thick=c.get('brow',1.0)
        for q,sg in(('left',1),('right',-1)):
            d=np.linalg.norm(s.units[f'eyebrows-{q}-up'],axis=1); d[13380:]=0; e=s.eyeJ['.L' if sg>0 else '.R']; w=d**3
            z0=(s.V[:,2]*w).sum()/w.sum(); n=110 if fine else 17
            for i in range(n):
                u=i/(n-1); j_=rg.uniform(-1,1); x=e[0]+sg*ed*((-.33+.66*u) if fine else (-.36+.86*u)); z=z0+ed*(c.get('browz',.0)+.07*sin(pi*min(1,u*1.05))-.1*u*u+(.055*j_*(1-.6*u) if fine else 0))
                near=np.nonzero((np.abs(s.V[:13380,0]-x)<.012)&(np.abs(s.V[:13380,2]-z)<.012)&(s.V[:13380,1]<e[1]+.03))[0]
                if len(near)==0: continue
                k=near[np.argmin((s.V[near,0]-x)**2+(s.V[near,2]-z)**2)]; y=s.V[near,1].min()
                a=(.55*(1-u)-.12) if fine else .85*(1-u)-.25; dirv=Ve((sg*cos(a),.25*u,sin(a)*.8)).normalized()
                out.append(s.clump((x,y-.0005,z),(0,-1,0),dirv,ed*(.12 if fine else .25)*(1-.3*u),ed*(.0095 if fine else .052)*thick*(1-.45*u),0,segs=3))
        return out
    def surf(s,x,z,ymax=None):
        a=np.arange(13380); m=a[(np.abs(s.V[a,0]-x)<.014)&(np.abs(s.V[a,2]-z)<.014)&(s.V[a,1]<s.mouth[1]+.06)]
        if len(m)==0: return None
        d=(s.V[m,0]-x)**2+(s.V[m,2]-z)**2; k=m[np.argsort(d)[:4]]; return s.V[k,1].min()
    def tache(s):
        t=s.c.get('tache',0); out=[]
        if not t: return out
        w=s.mouthw; top=s.nose[2]; z0=s.mouth[2]+.36*w
        for sg in(-1,1):
            n=15
            for i in range(n):
                for row in range(2):
                    u=i/(n-1); x=sg*w*(.03+.5*u); z=z0+w*(.1-.05*row-.11*u*u); y=s.surf(x,z)
                    if y is None: continue
                    out.append(s.clump((x,y-.004,z),(0,-1,0),Ve((sg*(.8+.3*u),-.05+.2*u,-.32-.25*u)).normalized(),w*.18*t,w*.05*t,0,segs=3))
        return out
    def beard(s):
        b=s.c.get('beard',0); out=[]
        if not b: return out
        ed=np.linalg.norm(s.eyeJ['.L']-s.eyeJ['.R']); a=np.arange(13380); V=s.V; m=a[(V[a,2]<s.mouth[2]+.25*ed)&(V[a,2]>s.J['head'][2]-.6*ed)&(V[a,1]<s.eyeJ['.L'][1]+1.25*ed)&(s.lip[a]<.12)&(s.N[a,2]<.45)&(s.N[a,1]<.35)&(V[a,2]<s.mouth[2]-.12*ed+ .3*np.abs(V[a,0]))&(np.linalg.norm(V[a]-s.mouth,axis=1)>.0)]
        for k in m[::max(1,len(m)//260)]:
            if V[k,1]>s.lipfront+.02 and abs(V[k,0])<s.mouthw*.4 and s.N[k,1]>-.1 and V[k,2]>s.mouth[2]-.3*ed: continue
            out.append(s.clump(V[k],s.N[k],Ve((V[k,0]*1.5,-.15,-1)).normalized(),.04*b,.0065,.25,segs=3,sides=4))
        return out
    # ---- eyes: separate spheres with painted iris, parallel catchlights come from the light rig
    def build_eyes(s):
        s.eyes={}; hv={'.L':(14598,14670),'.R':(14670,14742)}; irisc=np.array(s.c.get('iris',(.09,.035,.012)))
        for q in('.L','.R'):
            a,b=hv[q]; P=s.V[a:b]; ctr=(P.min(0)+P.max(0))/2; r=np.ptp(P[:,0])/2*1.0
            v=[];f=[];cl=[]; nr,ns=30,36
            for i in range(nr+1):
                th=pi*(i/nr)**1.25
                for j in range(ns):
                    ph=2*pi*j/ns; rr=r*(1+.055*math.exp(-(th/.42)**4)); v.append((rr*sin(th)*cos(ph),-rr*cos(th),rr*sin(th)*sin(ph)))
                    t=th; k=.8+.2*sin(ph*18+sin(ph*7)*2)
                    if t<.215: cc=(.004,.004,.005)
                    elif t<.47: u=(t-.215)/.255; cc=irisc*(1.0+2.6*u*(1-u)*4*.5)*k*(1-.75*max(0,u-.78)/.22)+np.array([.02,.008,.0])*sin(ph)*-1
                    elif t<.51: cc=np.array([.06,.04,.03])
                    else: cc=np.array([.8,.77,.73])*(1-.16*min(1,max(0,t-.8)))+np.array([.05,-.03,-.03])*min(1,max(0,t-.9))
                    cl.append((*np.clip(cc,0,1),1))
            for i in range(nr):
                for j in range(ns): f.append((i*ns+j,(i+1)*ns+j,(i+1)*ns+(j+1)%ns,i*ns+(j+1)%ns))
            o=obj(s.name+'_eye'+q,v,f,eyemat()); ca=o.data.color_attributes.new('eye','FLOAT_COLOR','POINT'); ca.data.foreach_set('color',np.array(cl).ravel()); o.rotation_mode='QUATERNION'; s.eyes[q]=(o,Ve(ctr))
    # ---- hair
    def add_hair(s,style='quiff',L=.05,n=620,r=.0085):
        V,N=s.V,s.N; eL=s.eyeJ['.L']; ed=np.linalg.norm(eL-s.eyeJ['.R']); a=np.arange(13380); hz=V[a,2].max(); cz=eL[2]+.55*ed; cy=s.J['head'][1]+.35*ed
        hl=s.c.get('hairline',1.12)
        def isscalp(P):
            x,y,z=P[:,0],P[:,1],P[:,2]; fr=y-(eL[1]-.25*ed); front=eL[2]+hl*ed-.12*ed*np.clip(np.abs(x)/ed,0,1.4)**2
            side=np.where(y<s.J['head'][1]+.35*ed,eL[2]+.15*ed,eL[2]-.75*ed); lim=np.where(np.abs(N[P_idx,1])*0+y<eL[1]+.95*ed,front,side); return z>lim
        P_idx=a; m=isscalp(V[a])&s.bones('head')[a]&~((np.abs(V[a,0])>np.abs(V[a,0][V[a,2]>eL[2]]).max()*.93)&(V[a,2]<eL[2]+.35*ed)); sc=a[m]
        # under-cap
        ss=set(sc.tolist()); fs=[f for f in s.faces('body') if all(i in ss for i in f)]; ids,P,FF=compact(V,fs); o=obj(s.name+'_scalp',P+N[ids]*.004,FF,s.hairmat()); s.bind(o,np.eye(len(ORDER))[np.full(len(P),BI['head'])]); sb=o.modifiers.new('ss','SUBSURF'); sb.levels=0; sb.render_levels=1
        AV=[];AF=[];b0=0; ctr=np.array([0,cy,cz]); pts=[]
        tri=[f for f in fs]; areas=np.array([np.linalg.norm(np.cross(V[f[1]]-V[f[0]],V[f[2]]-V[f[0]])) for f in tri]); pr=areas/areas.sum(); rg=np.random.default_rng(s.c.get('seed',1))
        for fi in rg.choice(len(tri),n,p=pr):
            f=tri[fi]; u,v=rg.random(2); k=len(f); p=(V[f[0]]*(1-u)+V[f[1]]*u)*(1-v)+(V[f[3%k]]*(1-u)+V[f[2]]*u)*v; nn=N[f].mean(0); nn/=np.linalg.norm(nn)
            top=np.clip((p[2]-(eL[2]+.7*ed))/(hz-eL[2]-.7*ed),0,1); frt=np.clip((s.J['head'][1]+.4*ed-p[1])/(1.4*ed),0,1); l=L*rg.uniform(.75,1.15); dro=.0; rr=r*rg.uniform(.75,1.2)
            if style=='quiff': d=np.array([p[0]*2.2+.35,-.55*frt+.55*(1-frt),.95*top*frt+.12*top]); l*=(.55+.95*top*(.45+.9*frt)); d=d if top>.12 else np.array([p[0]*.8,.75,-.65])
            elif style=='side': d=np.array([.9 if top>.15 else p[0]*2,.1,.2*top-.3*(1-top)]); l*=.6+.5*top
            elif style=='messy': d=rg.normal(0,.55,3)+np.array([0,-.35*frt,.25*top]); l*=.8+.4*top
            elif style=='short': d=np.array([p[0],.75,-.6+.5*top]); l*=.62; rr*=.72
            elif style=='long': d=np.array([p[0]*3,.35,-1.]); l*=1.8; dro=.25
            d=d-nn*np.dot(d,nn)*.8; d/=np.linalg.norm(d)+1e-9; v_,f_=s.clump(p+nn*.001,nn,d,l,rr,dro); AV.append(v_); AF+= [[i+b0 for i in q] for q in f_]; b0+=len(v_)
        P=np.concatenate(AV); o=obj(s.name+'_hair',P,AF,s.hairmat()); s.bind(o,np.eye(len(ORDER))[np.full(len(P),BI['head'])]); return o
    # ---- clothing: inflate the CC0 body, fuse with voxel remesh, sculpt folds procedurally, copy skin weights
    def garment(s,name,pred,m,off=.012,vox=.0085,fold=None,skirt=None,thick=True,weight=None,smooth=6):
        V=s.V; tf=s.faces('helper-tights'); ids0=np.array(sorted({i for f in tf for i in f})); N=normals(V,tf); offv=off(V) if callable(off) else np.full(len(V),off)
        VV=V+N*offv[:,None]*s.sc
        ok=pred(V,s); fs=[f for f in tf if sum(ok[i] for i in f)>=len(f)-1]
        ids,P,FF=compact(VV,fs)
        me=bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in P],[],FF); bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.holes_fill(bm,edges=[e for e in bm.edges if e.is_boundary],sides=0); bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4]); bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
        if skirt:
            z1,z0,fl=skirt; tv=V[ids0]; rings=26; seg=72; prev=None
            tb=~(s.bones('uarm','farm','hand','finger')[ids0]); tv=tv[tb]
            for i in range(rings+1):
                u=i/rings; z=z1+(z0-z1)*u; band=tv[np.abs(tv[:,2]-max(z,s.J['thigh.L'][2]-.02))<.035]; cx=0; cyy=(band[:,1].min()+band[:,1].max())/2; rx=np.abs(band[:,0]).max(); ry=np.ptp(band[:,1])/2; g=.016*s.sc+fl*max(0,u-.12)**1.15
                vs=[]
                for j in range(seg):
                    a=2*pi*j/seg; ca,sa=cos(a),sin(a); e=.82; vs.append(bm.verts.new((cx+(rx+g)*math.copysign(abs(ca)**e,ca),cyy+(ry+g*1.05)*math.copysign(abs(sa)**e,sa),z)))
                if prev:
                    for j in range(seg): bm.faces.new((prev[j],prev[(j+1)%seg],vs[(j+1)%seg],vs[j]))
                else: bm.faces.new(vs)
                prev=vs
            bm.faces.new(prev[::-1])
            bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
        bm.to_mesh(me); bm.free(); o=bpy.data.objects.new(name,me); col().objects.link(o)
        r=o.modifiers.new('r','REMESH'); r.mode='VOXEL'; r.voxel_size=vox*s.sc; r.use_smooth_shade=True; r.adaptivity=0; q=o.modifiers.new('s','SMOOTH'); q.factor=.5; q.iterations=smooth
        lp=s.c.get('lowpoly',0)
        if lp: dc=o.modifiers.new('d','DECIMATE'); dc.ratio=lp
        dg=bpy.context.evaluated_depsgraph_get(); m2=bpy.data.meshes.new_from_object(o.evaluated_get(dg)); bpy.data.objects.remove(o); o=bpy.data.objects.new(s.name+'_'+name,m2); col().objects.link(o); m2.materials.clear(); m2.materials.append(m)
        P=np.zeros(len(m2.vertices)*3); m2.vertices.foreach_get('co',P); P=P.reshape(-1,3); Nn=np.zeros(len(P)*3); m2.vertices.foreach_get('normal',Nn); Nn=Nn.reshape(-1,3)
        W=s.xferW(P)
        if fold: P2=P+Nn*fold(P,Nn,s,W)[:,None]; m2.vertices.foreach_set('co',P2.ravel()); m2.update()
        if weight: W=weight(P,W,s)
        (m2.shade_flat if lp else m2.shade_smooth)(); s.bind(o,W); s.parts=getattr(s,'parts',[])+[o]; return o
    def shell(s,name,mask,m,off,sub=1,thick=0,keys=True,bone=None):
        """thin layer copied from body faces (caps, bandanas, shoes); keeps facial shapes"""
        fs=[f for f in s.faces('body') if all(mask[i] for i in f)]; ids,P,FF=compact(s.V,fs); offv=off(P,s.N[ids]) if callable(off) else off; P=P+s.N[ids]*(offv[:,None] if hasattr(offv,'shape') else offv)
        o=obj(s.name+'_'+name,P,FF,m)
        if keys:
            o.shape_key_add(name='Basis')
            for u,d in s.units.items():
                if np.abs(d[ids]).max()<1e-4: continue
                kb=o.shape_key_add(name=u); kb.data.foreach_set('co',(P+d[ids]).ravel()); kb.slider_max=2; kb.slider_min=-1; s.keys[u].append(kb)
        s.bind(o,s.W[ids] if not bone else np.eye(len(ORDER))[np.full(len(P),BI[bone])])
        if thick: t=o.modifiers.new('t','SOLIDIFY'); t.thickness=thick; t.offset=1
        if sub: b=o.modifiers.new('ss','SUBSURF'); b.levels=0; b.render_levels=sub
        return o
    def wrap(s,name,m,ztop,zbot,off,a0=-pi,a1=pi,rows=10,n=64,relax=6,cy=None,dome=False,thick=.003,bone=None,wav=None,keys=True):
        """clean-edged fabric layer: rays from the head axis, relaxed so it drapes over nose/ears instead of copying them. angle 0 = face"""
        from mathutils.bvhtree import BVHTree
        hb=set(np.nonzero(s.bones('head','neck')&(np.arange(len(s.V))<13380))[0].tolist()); fs=[f for f in s.faces('body') if all(i in hb for i in f)]; t=BVHTree.FromPolygons([tuple(p) for p in s.V],fs)
        cy=s.J['head'][1]+.02*s.sc if cy is None else cy; closed=abs(a1-a0-2*pi)<1e-6; cols=n if closed else n+1; A=[a0+(a1-a0)*j/n for j in range(cols)]; Z=np.zeros((rows+1,cols));Rr=np.zeros((rows+1,cols))
        for i in range(rows+1):
            for j,a in enumerate(A):
                z=zbot(a)+(ztop(a)-zbot(a))*i/rows; c_=Ve((0,cy,z)); d=Ve((sin(a),-cos(a),0)); h=t.ray_cast(c_+d*.4,-d,.4); Z[i,j]=z; Rr[i,j]=max(.03,(h[0]-c_).length if h[0] else .05)
        base=Rr.copy()
        for _ in range(relax):
            q=Rr.copy()
            if closed: q=(np.roll(Rr,1,1)+np.roll(Rr,-1,1)+2*Rr)/4
            else: q[:,1:-1]=(Rr[:,:-2]+Rr[:,2:]+2*Rr[:,1:-1])/4
            q[1:-1]=(q[:-2]+q[2:]+2*q[1:-1])/4; Rr=np.maximum(q,base*.0+np.minimum(base,q+.05)); 
        v=[];f=[]
        for i in range(rows+1):
            for j,a in enumerate(A): rr=Rr[i,j]+off+(wav(a,i/rows) if wav else 0); v.append((sin(a)*rr,cy-cos(a)*rr,Z[i,j]))
        for i in range(rows):
            for j in range(n if closed else cols-1): f.append((i*cols+j,i*cols+(j+1)%cols,(i+1)*cols+(j+1)%cols,(i+1)*cols+j))
        if dome:
            zt=max(Z[-1]); tip=V_top=s.V[:13380,2].max()+off*1.1; b0=len(v); K=7
            for k in range(1,K):
                u=k/K
                for j,a in enumerate(A): rr=(Rr[-1,j]+off)*cos(u*pi/2)**.75; v.append((sin(a)*rr,cy-cos(a)*rr,Z[-1,j]+(tip-Z[-1,j])*sin(u*pi/2)))
            for k in range(K-1):
                o0=(rows+k)*cols
                for j in range(n): f.append((o0+j,o0+(j+1)%cols,o0+cols+(j+1)%cols,o0+cols+j))
            v.append((0,cy,tip)); o0=(rows+K-1)*cols
            for j in range(n): f.append((o0+j,o0+(j+1)%cols,len(v)-1))
        P=np.array(v); o=obj(s.name+'_'+name,P,f,m)
        if keys:
            I,D=s.near(P); o.shape_key_add(name='Basis')
            for u,d in s.units.items():
                e=(d[I]*D[:,:,None]).sum(1)
                if np.abs(e).max()<1e-4: continue
                kb=o.shape_key_add(name=u); kb.data.foreach_set('co',(P+e*.8).ravel()); kb.slider_max=2; kb.slider_min=-1; s.keys[u].append(kb)
        s.bind(o,s.xferW(P) if not bone else np.eye(len(ORDER))[np.full(len(P),BI[bone])])
        if thick: q=o.modifiers.new('t','SOLIDIFY'); q.thickness=thick; q.offset=1
        q=o.modifiers.new('ss','SUBSURF'); q.levels=0; q.render_levels=1; return o
    def attach(s,o,bone,W=None):
        """rigid object given in rest-pose armature space"""
        o.rotation_mode='QUATERNION'; s.att.append((o,bone,(W or o.matrix_world).copy())); return o
    # ------------------------------------------------------------------ posing
    def pose(s,root=(0,0,0),yaw=0,hip=(0,0,0),hiprot=(0,0,0),waist=(0,0,0),chest=(0,0,0),neck=(0,0,0),head=(0,0,0),shrug=(0,0),feet=None,hands=None,curl=((.25,)*5,(.25,)*5),face=None,look=None,eye=(0,0),spread=(0,0),toe=(0,0)):
        """angles in degrees as (pitch forward, roll to own left, yaw to own left). feet/hands: per side dict in WORLD space.
        hands side: dict(p=palm centre, d=finger direction, n=palm normal, pole=elbow hint) or dict(rel=...) in root space"""
        rootM=Mx.Translation(Ve(root))@Mx.Rotation(R(yaw),4,'Z'); inv=rootM.inverted(); s.root=rootM
        def E(a): return (Mx.Rotation(R(a[2]),3,'Z')@Mx.Rotation(R(a[1]),3,'Y')@Mx.Rotation(R(a[0]),3,'X'))
        Rm={};Po={}
        def fk(b,rot):
            p=SK[b][0]
            if p is None: Rm[b]=rot; Po[b]=Ve(s.J[b])+Ve(hip)
            else: Rm[b]=Rm[p]@rot; Po[b]=Po[p]+Rm[p]@(Ve(s.J[b])-Ve(s.J[p]))
        I=Mx.Identity(3)
        fk('hips',E(hiprot)); fk('waist',E(waist)); fk('chest',E(chest)); fk('neck',E(neck)); fk('head',E(head))
        for si,q in enumerate(('.L','.R')):
            sg=1 if si==0 else -1; L=s.lim[q]
            # leg
            fk('thigh'+q,I); A=Po['thigh'+q]; ft=(feet or {}).get(q) or {}
            fr=Ve(s.J['foot'+q]); rest=Ve((fr.x,fr.y,0))
            tw=inv@Ve(ft['p']) if 'p' in ft else rest; fy=ft.get('yaw',0)-(yaw if 'p' in ft else 0); fp=ft.get('pitch',0); Rf=Mx.Rotation(R(fy),3,'Z')@Mx.Rotation(R(fp),3,'X')@Mx.Rotation(R(ft.get('roll',0)),3,'Y')
            # p is the point on the ground under the ankle; heel/toe pivot keeps contact while the foot rolls
            pv=Ve((0,-.13*s.sc,0)) if fp>0 else Ve((0,.05*s.sc,0)); T=tw+Mx.Rotation(R(fy),3,'Z')@pv+Rf@(Ve((0,0,fr.z))-pv)
            D=T-A; d=min(D.length,(L['la']+L['lb'])*.9985); D=D.normalized(); pole=Mx.Rotation(R(fy*.6),3,'Z')@Ve((sg*ft.get('kneeout',.12),-1,0)); x=(L['la']**2-L['lb']**2+d*d)/(2*d); h=math.sqrt(max(0,L['la']**2-x*x)); pp=(pole-D*pole.dot(D)).normalized(); K=A+D*x+pp*h; An=A+D*d
            Rm['thigh'+q]=basis(K-A,pp)@L['t']; Rm['shin'+q]=basis(An-K,pp)@L['s']; Po['shin'+q]=K; Rm['foot'+q]=Rf; Po['foot'+q]=An
            Rm['toe'+q]=Rf@Mx.Rotation(R(-max(0,fp)*.8-toe[si]),3,'X'); Po['toe'+q]=An+Rf@(Ve(s.J['toe'+q])-fr)
            # arm
            hd=(hands or {}).get(q) or {}
            fk('clav'+q,E((0,-sg*shrug[si],0))); fk('uarm'+q,I); A=Po['uarm'+q]
            world=not hd.get('rel',False); f=(lambda v:inv@Ve(v)) if world else (lambda v:Ve(v)); fr3=(lambda v:inv.to_3x3()@Ve(v)) if world else (lambda v:Ve(v))
            fd=fr3(hd.get('d',(sg*.12,-.18,-1))).normalized(); pn=fr3(hd.get('n',(-sg,-.1,0))); Rh=basis(fd,pn)@L['h']
            wrest=Ve(s.J['hand'+q]); pal=L['palm']-wrest
            tp=f(hd['p']) if 'p' in hd else Ve((s.J['uarm'+q][0]+sg*.09*s.sc,s.J['uarm'+q][1]-.05,s.J['uarm'+q][2]-.545*s.sc)); T=tp-Rh@pal
            pole=fr3(hd['pole']) if 'pole' in hd else Ve((sg*.45,.9,-.25)); D=T-A; d=max(.12,min(D.length,(L['a']+L['b'])*.9985)); D=D.normalized(); x=(L['a']**2-L['b']**2+d*d)/(2*d); h=math.sqrt(max(0,L['a']**2-x*x)); pp=(pole-D*pole.dot(D)).normalized(); K=A+D*x+pp*h; Wr=A+D*d
            Rm['uarm'+q]=basis(K-A,pp)@L['u']; Rm['farm'+q]=basis(Wr-K,pp)@L['f']; Po['farm'+q]=K; Rm['hand'+q]=Rh; Po['hand'+q]=Wr
            ax=L['lat']
            for i in range(1,6):
                cu=curl[si][i-1]
                for j in range(1,4):
                    b=f'finger{i}-{j}{q}'
                    if i==1: rot=Mx.Rotation(cu*(.30 if j==1 else .55 if j==2 else .75)*sg,3,L['pn'])@Mx.Rotation(-cu*(.55 if j==1 else .25)*sg,3,ax)
                    else: rot=Mx.Rotation(-sg*cu*(1.15 if j==1 else 1.35 if j==2 else .9),3,ax)@(Mx.Rotation(R((i-3)*spread[si])*sg,3,L['pn']) if j==1 else I)
                    fk(b,rot)
        s.Rm,s.Po=Rm,Po; s.rig.matrix_world=rootM; pm={}
        for b in ORDER:
            m=Mx.Translation(Po[b])@(Rm[b]@s.rest[b].to_3x3()).to_4x4(); pm[b]=m; p=SK[b][0]
            s.rig.pose.bones[b].matrix_basis=(s.restI[b] @ m) if p is None else (s.restI[p]@s.rest[b]).inverted()@pm[p].inverted()@m
        # eyes
        hM=rootM@Mx.Translation(Po['head'])@Rm['head'].to_4x4()@Mx.Translation(-Ve(s.J['head'])); s.headM=hM; hi=hM.inverted()
        for q,(o,ctr) in s.eyes.items():
            if look is not None:
                v=hi@Ve(look)-ctr; ay=math.atan2(v.x,-v.y); ax_=math.atan2(v.z,math.hypot(v.x,v.y)); ay=max(-.6,min(.6,ay)); ax_=max(-.23,min(.30,ax_))
            else: ay=R(eye[0]); ax_=R(eye[1])
            o.matrix_world=hM@Mx.Translation(ctr)@(Mx.Rotation(ay,3,'Z')@Mx.Rotation(-ax_,3,'X')).to_4x4()
        s.gaze=(ay,ax_)
        for o,b,m in s.att: o.matrix_world=rootM@Mx.Translation(Po[b])@Rm[b].to_4x4()@Mx.Translation(-Ve(s.J[b]))@m
        fd_=dict(face or {})
        for q_ in('left','right'): k_=f'eye-{q_}-closure'; fd_[k_]=min(1,max(fd_.get(k_,0),fd_.get(k_,0)*.8+max(0,-ax_-.05)*1.3))
        s.face(fd_)
    def bone(s,b): return s.root@Mx.Translation(s.Po[b])@s.Rm[b].to_4x4()
    def palm(s,q):
        """world matrix at the palm centre: X=towards index finger, Y=palm normal, Z=finger direction"""
        L=s.lim[q]; Rw=s.root.to_3x3()@s.Rm['hand'+q]; p=s.root@(s.Po['hand'+q]+s.Rm['hand'+q]@(L['palm']-Ve(s.J['hand'+q]))); z=Rw@L['fd']; y=Rw@L['pn']; x=y.cross(z); m=Mx((x,y,z)).transposed().to_4x4(); m.translation=p; return m
    def face(s,F):
        for u,ks in s.keys.items():
            v=F.get(u,0)
            for k in ks:
                if abs(k.value-v)>1e-4: k.value=v
    def hide(s,h):
        for o in [s.body,*[e[0] for e in s.eyes.values()],*[a[0] for a in s.att],*s.rig.children]: o.hide_render=h
