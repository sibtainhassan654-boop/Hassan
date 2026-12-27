"""Karachi Ka Ek Aam Din V3. python episode.py ENV.blend OUT WIDTH SPP still t.. | all [stride]"""
import sys,os,time,json,math,random
H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H,H+'/lib']
import bpy,numpy as np; from mathutils import Vector as Ve,Matrix as Mx; from math import sin,cos,pi,radians as R
T0=time.time(); bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); SC=bpy.context.scene; KIT=json.loads(SC['kit']); O=bpy.data.objects
import puppet as P,characters as K,kit as G,timeline as Q
from timeline import AT,D,CUT,ON,OFF1,OFF2
OUT,W,SPP,MODE=sys.argv[2],int(sys.argv[3]),int(sys.argv[4]),sys.argv[5]
LIPS=json.load(open(H+'/voices/lips.json')); rnd=random.Random(3); G.rnd.seed(77)
C_=lambda n:{'root':O[KIT[n]['root']],**{k:([O[x] for x in v] if k=='wheels' else O.get(v) if isinstance(v,str) else v) for k,v in KIT[n].items() if k!='root'}}
bike=C_('bike'); HEADM=bpy.data.materials[KIT['bike']['head']]; TAILM=bpy.data.materials[KIT['bike']['tail']]; rick=C_('rick'); rick2=C_('rick2'); busO=O[KIT['bus']]; catO=O[KIT['cat']]
# ---------------------------------------------------------------- cast
B=K.hero(); T=K.thief(); X=dict(chacha=K.uncle(),chotu=K.chaiwala(),shop=K.shopkeeper(),k0=K.kid(0),k1=K.kid(1),k2=K.kid(2),w0=K.walker(0),w1=K.walker(1))
print('cast',round(time.time()-T0,1),flush=True)
# ---------------------------------------------------------------- props
def group(n): o=bpy.data.objects.new(n,None); P.col().objects.link(o); o.rotation_mode='QUATERNION'; return o
phone=group('phone'); G.box((0,0,0),(.075,.0085,.156),P.mat('phbody',(.02,.025,.035),.25,coat=.8),phone,bev=.004,static=False); G.box((-.02,-.0055,.05),(.022,.003,.03),P.mat('phcam',(.01,.01,.012),.15,coat=1),phone,bev=.002,static=False)
SCR={k:G.quad((0,.0046,0),.069,.146,G.img('phone_'+k,.15,emit=2.2),(R(90),0,R(180)),phone,static=False) for k in('low','call','talk')}
phL=G.lamp('AREA',(0,.055,.02),(.75,.85,1),1.6,.10,tag=None,parent=phone); phL.rotation_euler=(R(90),0,0)
wood=P.mat('batw',(.45,.28,.12),.5); bat=group('bat'); G.box((0,0,-.32),(.095,.035,.42),wood,bat,bev=.012,static=False); G.cyl((0,0,-.02),.014,.014,.22,P.mat('grip',(.3,.02,.02),.6),bat,static=False)
ball=G.ball((0,0,0),.036,P.mat('tball',(.62,.72,.08),.8,sheen=.8),static=False); G.STATIC.clear()
for i in range(3): G.box((-.25+i*.0,8.9+i*.0,.13+.22*i),(.42,.3,.22),P.mat('crate',(.5,.06,.04),.5),bev=.01)
G.merge()
cup=group('cup'); G.cyl((0,0,0),.036,.028,.085,P.mat('cup',(.62,.42,.25),.15,coat=1),cup,static=False,n=18)
spm=P.mat('spark',(1,.62,.2),.4,emit=60); sparks=[(G.ball((0,0,0),.012,spm,static=False,n=6),rnd.uniform(0,6.28),rnd.uniform(.3,1.5),rnd.uniform(.4,2.2),rnd.uniform(0,.22)) for _ in range(26)]; spL=G.lamp('POINT',(-3.6,.8,5.6),(1,.7,.35),0,.05,tag=None)
stm=P.mat('steam',(.8,.8,.8),1); stm.node_tree.nodes.clear(); nt=stm.node_tree; a_=nt.nodes.new('ShaderNodeBsdfTransparent'); b_=nt.nodes.new('ShaderNodeEmission'); b_.inputs[0].default_value=(.7,.65,.6,1); b_.inputs[1].default_value=.35; m_=nt.nodes.new('ShaderNodeMixShader'); lw=nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.35; mt=nt.nodes.new('ShaderNodeMath'); mt.operation='MULTIPLY_ADD'; mt.inputs[1].default_value=-.16; mt.inputs[2].default_value=.11; nt.links.new(lw.outputs[1],mt.inputs[0]); nt.links.new(mt.outputs[0],m_.inputs[0]); nt.links.new(a_.outputs[0],m_.inputs[1]); nt.links.new(b_.outputs[0],m_.inputs[2]); ou=nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(m_.outputs[0],ou.inputs[0])
steam=[G.ball((0,0,0),.10,stm,static=False,n=12) for _ in range(7)]
key=G.lamp('AREA',(0,0,0),(.62,.76,1),0,1.6,tag=None); rim=G.lamp('AREA',(0,0,0),(1,.55,.30),0,1.4,tag=None); warm=G.lamp('AREA',(0,0,0),(1,.72,.45),0,1.5,tag=None)
def sm(t,a,b): u=0 if t<=a else 1 if t>=b else (t-a)/(b-a); return u*u*(3-2*u)
def mix(a,b,u): return a+(b-a)*u
def ez(u): u=max(0,min(1,u)); return u*u*u*(u*(6*u-15)+10)
def back(u): u=max(0,min(1,u)); s=1.1; return 1+(s+1)*(u-1)**3+s*(u-1)**2
def nz(t,s): return sin(t*1.13+s*1.7)*.5+sin(t*2.31+s*3.1)*.3+sin(t*4.7+s*.7)*.2
# ---------------------------------------------------------------- acting: pose keys -> smooth, overshooting interpolation
KEYS=('hip','hiprot','waist','chest','neck','head','shrug')
def hang(s,q): sg=1 if q=='L' else -1; j=s.J['uarm.'+q]; return dict(p=(j[0]+sg*.075*s.sc/1.0,j[1]-.075,j[2]-.565*s.H/1.78),d=(sg*.10,-.22,-1),n=(-sg,-.12,0),pole=(sg*.5,.9,-.2))
def full(s,o):
    v={'hip':(0,0,-.012),'hiprot':(0,0,0),'waist':(0,0,0),'chest':(0,0,0),'neck':(4,0,0),'head':(-2,0,0),'shrug':(0,0),'cL':(.30,.28,.32,.36,.40),'cR':(.30,.28,.32,.36,.40)}
    for q in 'LR':
        for k,x in hang(s,q).items(): v[q+k]=x
    v.update(o); return {k:np.array(x,float) for k,x in v.items()}
class Act:
    def __init__(s,ch,keys): s.ch=ch; s.k=[(t,full(ch,o),d) for t,o,d in keys]
    def at(s,t):
        i=max([j for j,k in enumerate(s.k) if k[0]<=t] or [0]); cur=s.k[i]; 
        if i==0: return dict(cur[1])
        u=back((t-cur[0])/max(.01,cur[2])); prev=s.at_raw(i-1,cur[0]); return {k:prev[k]+(cur[1][k]-prev[k])*u for k in cur[1]}
    def at_raw(s,i,t):
        cur=s.k[i]
        if i==0: return cur[1]
        u=back((t-cur[0])/max(.01,cur[2]))
        if u>=.999 and t-cur[0]>=cur[2]: return cur[1]
        prev=s.at_raw(i-1,cur[0]); return {k:prev[k]+(cur[1][k]-prev[k])*u for k in cur[1]}
EMO={'n':{},'happy':{'mouth-corner-puller':.75,'eye-left-slit':.25,'eye-right-slit':.25,'eyebrows-left-up':.35,'eyebrows-right-up':.35},'joy':{'mouth-corner-puller':1.05,'mouth-open':.62,'eye-left-slit':.4,'eye-right-slit':.4,'eyebrows-left-up':.8,'eyebrows-right-up':.8,'mouth-upward-retraction':.3},
'fake':{'mouth-corner-puller':.85,'mouth-retraction':.45,'mouth-open':.10,'eyebrows-left-inner-up':.8,'eyebrows-right-inner-up':.8,'eyebrows-left-up':.3,'eyebrows-right-up':.3},'worry':{'eyebrows-left-inner-up':.95,'eyebrows-right-inner-up':.95,'mouth-depression':.35,'eye-left-opened-up':.35,'eye-right-opened-up':.35},
'fear':{'eyebrows-left-up':.7,'eyebrows-right-up':.7,'eyebrows-left-inner-up':.9,'eyebrows-right-inner-up':.9,'eye-left-opened-up':1,'eye-right-opened-up':1,'mouth-retraction':.6,'mouth-open':.12},'angry':{'eyebrows-left-down':1,'eyebrows-right-down':1,'eye-left-slit':.45,'eye-right-slit':.45,'nose-left-elevation':.4,'nose-right-elevation':.4,'mouth-compression':.3},
'shock':{'eyebrows-left-up':1.15,'eyebrows-right-up':1.15,'eye-left-opened-up':1.3,'eye-right-opened-up':1.3,'mouth-open':.45},'huh':{'eyebrows-left-up':1.1,'eyebrows-right-down':.6,'eye-left-opened-up':.5,'eye-right-slit':.4,'mouth-depression':.35},
'dead':{'eye-left-closure':.24,'eye-right-closure':.24,'eyebrows-left-up':.45,'mouth-compression':.22},'sad':{'eyebrows-left-inner-up':1.2,'eyebrows-right-inner-up':1.2,'eye-left-closure':.22,'eye-right-closure':.22,'mouth-depression':.55},'soft':{'eyebrows-left-inner-up':.8,'eyebrows-right-inner-up':.8,'mouth-corner-puller':.42,'eye-left-closure':.12,'eye-right-closure':.12},
'smug':{'mouth-corner-puller':.45,'eyebrows-left-up':.7,'eye-left-closure':.18,'eye-right-closure':.18},'cry':{'eyebrows-left-inner-up':1.3,'eyebrows-right-inner-up':1.3,'mouth-depression':.95,'eye-left-closure':.35,'eye-right-closure':.35,'mouth-elevation':.4},'panic':{'eyebrows-left-up':1.0,'eyebrows-right-up':1.0,'eyebrows-left-inner-up':.8,'eyebrows-right-inner-up':.8,'eye-left-opened-up':1.4,'eye-right-opened-up':1.4,'mouth-open':.35,'mouth-depression':.4}}
def emo(tr,t):
    i=max([j for j,k in enumerate(tr) if k[0]<=t] or [0]); a=EMO[tr[max(0,i-1)][1]]; b=EMO[tr[i][1]]; u=ez((t-tr[i][0])/(tr[i][2] if len(tr[i])>2 else .28)) if i else 1; return {k:a.get(k,0)*(1-u)+b.get(k,0)*u for k in set(a)|set(b)}
VIS={'A':{'mouth-open':.62,'mouth-part-later':.12},'E':{'mouth-open':.26,'mouth-retraction':.5,'mouth-corner-puller':.18},'O':{'mouth-open':.42,'mouth-pursing':.45,'mouth-protusion':.35},'U':{'mouth-open':.18,'mouth-pursing':.75,'mouth-protusion':.55},'M':{'mouth-compression':.75,'mouth-open':-.02},'F':{'mouth-open':.10,'mouth-compression':.35,'mouth-upward-retraction':.25},'L':{'mouth-open':.24,'mouth-retraction':.15},'S':{'mouth-open':.12,'mouth-retraction':.38},'K':{'mouth-open':.22}}
def speech(who,t):
    import script
    for k,v in script.L.items():
        if v[0]==who and AT[k]-.06<=t<AT[k]+D[k]+.05:
            L=LIPS[k]; i=int((t+.03-AT[k])*L['fps']); 
            if 0<=i<len(L['jaw']): return {c:L[c][i] for c in 'AEOUMFLSK'},L['jaw'][i]
    return None,0
def facefor(s,who,tr,t,seed=0,extra=None):
    f=emo(tr,t); v,j=speech(who,t); 
    if v:
        tot=min(1,sum(v.values())); 
        for k in('mouth-open','mouth-depression','mouth-compression','mouth-retraction'): 
            if k in f: f[k]*=1-.8*tot
        for c,w in v.items():
            for u,a in VIS[c].items(): f[u]=f.get(u,0)+a*w*(.45+.75*min(1.1,j) if u=='mouth-open' else .85)
        f['eyebrows-left-up']=f.get('eyebrows-left-up',0)+.22*j; f['eyebrows-right-up']=f.get('eyebrows-right-up',0)+.22*j
    f['eye-left-opened-up']=f.get('eye-left-opened-up',0)+.72; f['eye-right-opened-up']=f.get('eye-right-opened-up',0)+.72
    r=random.Random(seed*97+int((t+seed*.7)/2.7)); bt=(int((t+seed*.7)/2.7)+.15+.6*r.random())*2.7-seed*.7; d=(t-bt)/.17; bl=max(0,1-abs(d-.45)/.55) if 0<=d<=1 else 0
    for q in('left','right'): f[f'eye-{q}-closure']=max(f.get(f'eye-{q}-closure',0),bl); f[f'eye-{q}-opened-up']=f.get(f'eye-{q}-opened-up',0)*(1-bl); f[f'eye-{q}-slit']=f.get(f'eye-{q}-slit',0)*(1-bl)
    if extra: f.update(extra)
    return f,j
def apply(s,p,t,root,yaw,face,j=0,seed=0,look=None,feet=None,eye=(0,0),life=1,hands=None):
    v={k:np.array(x) for k,x in p.items()}; br=sin(t*1.9+seed); v['chest'][0]+=.9*br*life; v['shrug']=v['shrug']+.7*br*life; v['hip'][0]+=.006*nz(t*.7,seed)*life; v['hiprot'][1]+=.8*nz(t*.7,seed)*life
    v['head']+=np.array([1.5*nz(t*1.2,seed)-3.2*j,1.1*nz(t,seed+4),1.8*nz(t*.8,seed+8)])*life; v['neck'][0]+=1.5*j
    h={}
    for q in 'LR':
        w=np.array([.004*nz(t*1.3,seed+(q=='R')*3),.004*nz(t*1.1,seed+5),.004*br])*life; h['.'+q]=dict(rel=True,p=tuple(v[q+'p']+w),d=tuple(v[q+'d']),n=tuple(v[q+'n']),pole=tuple(v[q+'pole']))
    if hands: h.update(hands)
    M=Mx.Translation(Ve(root))@Mx.Rotation(R(yaw),4,'Z')
    if feet is None: feet={'.L':dict(p=(.115,-.03,0),yaw=9),'.R':dict(p=(-.115,.035,0),yaw=-13)}
    fw={}
    for q,f in feet.items():
        g=dict(f)
        if not g.pop('world',False): g['p']=tuple(M@Ve(f['p'])); g['yaw']=f.get('yaw',0)+yaw
        fw[q]=g
    a=dict(root=root,yaw=yaw,hip=v['hip'],hiprot=v['hiprot'],waist=v['waist'],chest=v['chest'],neck=v['neck'],head=v['head'],shrug=v['shrug'],feet=fw,hands=h,curl=(tuple(v['cL']),tuple(v['cR'])),face=face,look=look,eye=eye); s.pose(**a); return a
def gait(dist,step=.60,width=.075,lift=.075,heel=1.):
    """foot targets in root space for forward (-Y) travel; planted feet do not slide"""
    c=dist/(2*step); out={}
    for q,o,sg in(('.L',0,1),('.R',.5,-1)):
        u=(c+o)%1; st=.60
        if u<st: k=u/st; y=mix(-step*st*1.0,step*st*1.0,k); z=0; pt=mix(-16,0,min(1,k/.18)) if k<.18 else 34*max(0,(k-.62)/.38)**1.4
        else: k=(u-st)/(1-st); e=ez(k); y=mix(step*st,-step*st,e); z=lift*sin(pi*k); pt=mix(34,-16,ez(k*1.15))
        out[q]=dict(p=(sg*width,y,z),yaw=sg*6,pitch=pt*heel)
    ph=2*pi*c; return out,dict(hip=(.020*cos(ph-.9),0,-.030-.017*cos(2*ph+.5)),hiprot=(3,2.5*cos(ph-.9),7*cos(ph)),chest=(2,-1.5*cos(ph-.9),-9*cos(ph)),sw=cos(ph))
def ear(s,side):
    """world hand target that keeps the phone on the ear while the head moves"""
    sg=-1 if side=='.R' else 1; V=s.V; hz=s.eyeJ['.L'][2]-.012; hw=np.abs(V[(np.abs(V[:,2]-hz)<.015)&(np.arange(len(V))<13380),0]).max(); er=Ve((sg*hw,s.J['head'][1]-.004,hz-.012)); M=s.headM; Rm=M.to_3x3(); d=Rm@Ve((-sg*.10,.42,.90)); n=Rm@Ve((-sg,-.22,-.05)); return dict(p=tuple(M@er+Rm@Ve((sg*.034,-.028,-.050))),d=tuple(d),n=tuple(n),pole=tuple(s.root.to_3x3()@Ve((sg*.55,-.25,-1))))
def hold(s,q,ang,off=(.004,.031,.030)):
    """phone lies on the palm; ang = angle between phone's long axis and finger direction"""
    m=s.palm(q); sg=1 if q=='.L' else -1; x,y,z=[m.to_3x3().col[i] for i in range(3)]; lat=x*sg; up=(z*cos(R(ang))+lat*sin(R(ang))).normalized(); r=y.cross(up).normalized(); M=Mx((r,y,up)).transposed().to_4x4(); M.translation=m.translation+y*off[1]+z*off[2]+lat*off[0]; return M
def ride(s,b,t,feet=None,p=None,face=None,look=None,j=0,seed=5,hands=None):
    M=b['root'].matrix_basis.copy() if False else Mx.LocRotScale(b['root'].location,b['root'].rotation_euler,None); seat=Ve(b['seat']); st=M@Mx.Translation(b['steer'].location)@Mx.Rotation(b['steer'].rotation_euler.z,4,'Z')@Mx.Translation(-Ve(b['steer'].location)) if b['steer'] else M
    q0=dict(full(s,{'waist':(14,0,0),'chest':(6,0,0),'neck':(-6,0,0),'head':(-8,0,0),'hiprot':(-8,0,0)})); q0.update({k:np.array(v,float) for k,v in (p or {}).items()}); hz=seat.z+.095-s.J['hips'][2]; q0['hip']=np.array([0,seat.y-s.J['hips'][1]-.02,hz])
    h={}; R3=st.to_3x3()
    for q in('.L','.R'):
        sg=1 if q=='.L' else -1; g=st@Ve(b['grips'][q]); h[q]=dict(p=tuple(g+R3@Ve((0,.012,.030))),d=tuple(R3@Ve((-sg*.30,-.92,-.30))),n=tuple(R3@Ve((0,-.28,-1))),pole=tuple(R3@Ve((sg*1.0,.35,-.35))))
    f={q:dict(p=tuple(M@(Ve(b['pegs'][q])+Ve(((1 if q=='.L' else -1)*.02,.07,-.005)))),yaw=math.degrees(M.to_euler().z)+(8 if q=='.L' else -8),pitch=4,world=True,kneeout=.28) for q in('.L','.R')}; f.update(feet or {}); h.update(hands or {}); q0['cL']=q0['cR']=np.array((.55,1.0,1.05,1.05,1.05)) if not p or 'cL' not in p else q0['cL']
    if p and 'cR' in p: q0['cR']=np.array(p['cR'])
    if p and 'cL' in p: q0['cL']=np.array(p['cL'])
    return apply(s,q0,t,tuple(M.translation),math.degrees(M.to_euler().z),face or {},j,seed,look,f,hands=h)
# ---------------------------------------------------------------- blocking
BP=Ve((-.72,-.30,0)); BY=52; TP=Ve((.32,-.44,0)); TY=-56; PARK=Ve((1.35,.55,0)); STOP=Ve((.60,-.12,0)); MEET=(-.19,-.42,1.17)
VIEW=dict(d=(.96,-.18,.22),n=(-.10,.80,.60))
def lft(d): x,y,z=d; return (-x,y,z)
# phone looked at with right hand / left hand mirrored
RV=dict(Rp=(-.09,-.33,1.24),Rd=VIEW['d'],Rn=VIEW['n'],Rpole=(-.6,.5,-1),cR=(.42,-.16,-.13,-.10,-.05)); LV=dict(Lp=(.10,-.33,1.24),Ld=lft(VIEW['d']),Ln=lft(VIEW['n']),Lpole=(.6,.5,-1),cL=(.42,-.16,-.13,-.10,-.05))
OPENL=dict(Lp=(.36,-.30,1.10),Ld=(.55,-.75,.1),Ln=(-.25,-.1,1),cL=(.05,.12,.16,.2,.25)); OPENR=dict(Rp=(-.36,-.30,1.10),Rd=(-.55,-.75,.1),Rn=(.25,-.1,1),cR=(.05,.12,.16,.2,.25))
a=AT;d=D
BA=Act(B,[(0,dict(cR=(.45,.55,.62,.7,.8),cL=(.25,.2,.25,.3,.35)),.1),
 (OFF1+.05,dict(shrug=(9,9),head=(-10,0,8),cR=(.45,.55,.62,.7,.8),Lp=(.33,-.22,1.02),Ld=(.6,-.6,.2),Ln=(-.3,-.1,1),cL=(.05,.1,.12,.15,.2)),.25),
 (a['b2']-.1,dict(cR=(.45,.55,.62,.7,.8),head=(3,-6,4),chest=(3,0,0),**{**OPENL,'Lp':(.27,-.30,1.16)}),.35),(a['b2']+1.1,dict(cR=(.45,.55,.62,.7,.8),head=(1,5,-6),Lp=(.20,-.30,1.24),Ld=(-.2,-.45,.9),Ln=(-.35,-.95,0),cL=(.65,.12,.9,1,1)),.3),
 (a['b2']+1.75,dict(cR=(.45,.55,.62,.7,.8),head=(3,-4,3),**OPENL),.3),(CUT['A5']-.35,dict(cR=(.45,.55,.62,.7,.8),head=(0,4,-28),chest=(0,0,-14)),.35),
 (CUT['A5'],dict(shrug=(8,8),chest=(-5,0,4),head=(-2,0,8),cR=(.45,.55,.62,.7,.8),Lp=(.20,-.28,1.13),Ld=(.2,-.6,.75),Ln=(0,-1,.1),cL=(.1,.1,.12,.15,.2)),.3),
 (a['s1']+.7,dict(shrug=(11,11),chest=(-7,0,2),head=(-3,0,6),Lp=(.25,-.27,1.28),Ld=(.15,-.25,1),Ln=(0,-1,.1),cL=(.1,.06,.08,.1,.14),**{**RV,'Rp':(-.16,-.30,1.16)}),.4),
 (a['b3']-.05,dict(shrug=(6,6),chest=(2,0,2),head=(0,-7,6),Lp=(.33,-.28,1.22),Ld=(.5,-.5,.6),Ln=(-.1,-.7,.7),cL=(.05,.08,.1,.14,.2),Rp=(-.05,-.56,1.17),Rd=(.35,-.9,.1),Rn=(.15,.1,1),Rpole=(-.7,.6,-.8),cR=(.42,-.16,-.13,-.10,-.05)),.35),
 (a['b3']+1.0,dict(shrug=(10,7),chest=(1,0,4),head=(-2,8,8),Lp=(.37,-.24,1.30),Ld=(.6,-.35,.7),Ln=(0,-.7,.7),cL=(.05,.05,.07,.1,.15),Rp=(-.03,-.60,1.17),Rd=(.35,-.9,.1),Rn=(.15,.1,1),Rpole=(-.7,.6,-.8),cR=(.42,-.16,-.13,-.10,-.05)),.3),
 (Q.TAKE+.15,dict(shrug=(5,5),chest=(-3,0,0),head=(2,0,6),Lp=(.17,-.22,1.10),Ld=(-.5,-.6,.35),Ln=(-.2,.6,.6),Rp=(-.15,-.24,1.06),Rd=(.5,-.6,.35),Rn=(.2,.6,.6)),.4),
 (a['b4']-.12,dict(shrug=(13,13),chest=(-2,0,0),head=(-3,9,4),**OPENL,**OPENR),.32),(a['b4']+1.0,dict(shrug=(2,2),chest=(3,0,0),head=(5,-3,0),**{**OPENL,'Lp':(.34,-.30,1.04)},**{**OPENR,'Rp':(-.34,-.30,1.04)}),.35),
 (CUT['A9']+.32,dict(head=(-30,0,26),neck=(-10,0,6),chest=(-6,0,4)),.55),(a['s3']+.35,dict(head=(3,3,4)),.45),
 (Q.RING+1.35,dict(head=(6,4,4),chest=(3,0,0)),.4),(CUT['A12'],dict(head=(7,7,2),chest=(4,0,0)),.5),(a['s6']+.45,dict(head=(-2,-8,4),chest=(-3,0,0)),.4),
 (Q.GIVE-.45,dict(head=(8,0,2),chest=(4,0,0),Rp=(-.03,-.52,1.16),Rd=(.35,-.9,.05),Rn=(.15,.1,1),Rpole=(-.7,.6,-.8),cR=(.42,-.16,-.13,-.10,-.05)),.4),
 (Q.GIVE+.35,dict(head=(4,6,4),chest=(2,0,0),Lp=(.28,-.66,1.34),Ld=(.25,-.9,.28),Ln=(.15,-.2,-1),Lpole=(.9,.3,-.5),cL=(.2,.2,.24,.28,.32),**RV),.5),
 (ON+.10,dict(chest=(-8,0,0),head=(-16,0,0),shrug=(14,14),Lp=(.34,-.12,1.96),Ld=(.12,-.05,1),Ln=(-.3,-1,0),Lpole=(1,.2,0),cL=(.9,1.1,1.1,1.1,1.1),Rp=(-.34,-.12,1.96),Rd=(-.12,-.05,1),Rn=(.3,-1,0),Rpole=(-1,.2,0),cR=(.5,.55,.62,.7,.8)),.28),
 (OFF2+.10,dict(chest=(10,0,0),head=(16,0,0),shrug=(-3,-3),waist=(6,0,0),cR=(.5,.6,.65,.7,.8),Rp=(-.24,-.2,.92),Rd=(-.1,-.5,-.85),Rn=(.9,-.1,.2)),.5),
 (a['s8']-.2,dict(head=(0,0,22),chest=(0,0,8),**RV),.5),(a['b5']-.35,dict(head=(-2,-9,8),chest=(-2,-3,0),shrug=(3,3),Lp=(.13,-.21,1.10),Ld=(-.9,-.25,.15),Ln=(-.1,.95,.2),cL=(.3,.3,.35,.4,.45),**{**RV,'Rp':(-.12,-.27,1.10)}),.35),
 (CUT['A19'],dict(cR=(.45,.55,.62,.7,.8),cL=(.25,.2,.25,.3,.35)),.1)])
BE=[(0,'happy'),(OFF1-.6,'happy'),(OFF1+.08,'shock',.12),(OFF1+.9,'worry'),(a['b2']-.25,'fake',.3),(CUT['A5']-.4,'huh',.2),(CUT['A5'],'shock',.2),(a['s1']+.5,'fear',.25),(a['b3']+.5,'worry',.3),(CUT['A7'],'worry'),(a['b4']-.3,'dead',.35),(a['b4']+1.1,'smug',.4),(CUT['A9']+.3,'dead',.3),(Q.RING,'shock',.2),(CUT['A11'],'worry'),(CUT['A12'],'sad',.5),(a['s6']+.3,'soft',.5),(Q.GIVE,'soft'),(ON+.08,'joy',.15),(OFF2+.1,'dead',.35),(a['s8'],'huh',.3),(a['b5']-.4,'dead',.4),(a['b5']+1.5,'smug',.4),(CUT['A19'],'happy')]
def REACH(p): return dict(Rp=p)
TA=Act(T,[(0,{},.1),(Q.GIVE-9,{},.1)])
STAND=[(CUT['A11']-.02,dict(head=(16,3,-4),chest=(6,0,0),**LV),.1),(a['s4']-.1,dict(head=(4,-4,-6),chest=(2,0,0),**LV),.4),(a['s4']+1.2,dict(head=(20,2,0),neck=(8,0,0),chest=(8,0,0),shrug=(-3,-3),**LV),.6),(a['s5']+1.2,dict(head=(10,-8,6),chest=(6,0,0),shrug=(2,2),Rp=(-.07,-.21,1.24),Rd=(.75,-.1,.62),Rn=(.1,.98,.1),cR=(.2,.22,.26,.3,.35),**LV),.6),(a['s5']+2.5,dict(head=(20,5,2),neck=(8,0,0),chest=(10,0,0),shrug=(3,3),Rp=(-.07,-.21,1.24),Rd=(.75,-.1,.62),Rn=(.1,.98,.1),cR=(.2,.22,.26,.3,.35),**LV),.6),
 (CUT['A13'],dict(head=(12,0,-3),chest=(4,0,0),**{**LV,'Lp':(-.02,-.36,1.27)}),.3),(Q.PICK-.12,dict(head=(12,0,-3),chest=(4,0,0),Rp=(-.10,-.40,1.24),Rd=(.6,-.1,.75),Rn=(.5,-.6,-.3),cR=(.5,.12,.9,1,1),**{**LV,'Lp':(-.02,-.36,1.27)}),.22),(Q.PICK+.18,dict(head=(9,3,-3),chest=(3,0,0),**{**LV,'Lp':(-.02,-.36,1.27)}),.3),(a['s6']-.05,dict(head=(-3,6,0),chest=(-3,0,0),shrug=(5,5),**{**LV,'Lp':(-.02,-.36,1.27)}),.3),(a['s6']+.95,dict(head=(3,-6,-22),chest=(0,0,-6),shrug=(8,8),**{**LV,'Lp':(-.02,-.36,1.25)}),.3),
 (CUT['A14'],dict(head=(8,4,0),chest=(3,0,0),Rp=(-.08,-.16,1.40),Rd=(.7,.1,.7),Rn=(.3,.9,.2),cR=(.3,.3,.4,.5,.6),**LV),.1),(a['s7']+.55,dict(head=(0,-5,0),chest=(3,0,0),**{**LV,'Lp':(.0,-.42,1.24)}),.4),(Q.GIVE-.55,dict(head=(5,3,0),chest=(7,0,0),Lp=(-.02,-.58,1.20),Ld=(-.45,-.88,.05),Ln=(-.1,.1,1),Lpole=(.8,.6,-.7),cL=(.42,-.16,-.13,-.10,-.05)),.45),(Q.GIVE+.2,dict(head=(2,-7,0),chest=(-1,0,0)),.5),(Q.GIVE+1.0,dict(head=(4,4,0),Rp=(-.07,-.21,1.24),Rd=(.75,-.1,.62),Rn=(.1,.98,.1),cR=(.2,.22,.26,.3,.35)),.4),
 (ON+.12,dict(chest=(-8,0,0),head=(-14,0,0),shrug=(14,14),Lp=(.36,-.12,2.02),Ld=(.12,-.05,1),Ln=(-.3,-1,0),Lpole=(1,.2,0),cL=(.1,.1,.12,.15,.2),Rp=(-.36,-.12,2.02),Rd=(-.12,-.05,1),Rn=(.3,-1,0),Rpole=(-1,.2,0),cR=(.1,.1,.12,.15,.2)),.28),(OFF2+.12,dict(chest=(11,0,0),head=(18,0,0),waist=(6,0,0),shrug=(-3,-3)),.5),
 (CUT['A17']+.28,dict(head=(0,0,34),chest=(0,0,14)),.3),(CUT['A17']+.62,dict(head=(8,0,-6),chest=(4,0,0),shrug=(6,6),Lp=(.30,-.34,1.05),Ld=(.3,-.9,-.1),Ln=(-.3,-.1,1),cL=(.05,.1,.12,.15,.2)),.22),(a['s8']+.25,dict(head=(-4,0,-14),chest=(-4,0,-6),shrug=(12,12),Lp=(.24,-.10,1.72),Ld=(-.75,.1,.6),Ln=(-.4,.2,-.9),Lpole=(1,.1,.2),cL=(.2,.3,.35,.4,.45),Rp=(-.24,-.10,1.72),Rd=(.75,.1,.6),Rn=(.4,.2,-.9),Rpole=(-1,.1,.2),cR=(.2,.3,.35,.4,.45)),.3),(a['s8']+1.1,dict(head=(-2,6,-26),chest=(2,0,-10),shrug=(9,9),**OPENL,**OPENR),.3)]
TA=Act(T,STAND)
TE=[(0,'angry'),(a['s1']+1.2,'angry'),(CUT['A7'],'smug'),(a['s2']-.35,'shock',.12),(a['s2']+1.6,'angry',.25),(CUT['A9'],'angry'),(CUT['A9']+.5,'huh',.4),(a['s3'],'dead',.3),(Q.RING,'huh',.2),(CUT['A11'],'huh'),(a['s4']+1.0,'worry',.5),(a['s5']+.9,'sad',.7),(a['s5']+2.4,'cry',.7),(CUT['A13'],'sad'),(a['a1']+.6,'soft',.4),(a['s6']+.75,'shock',.15),(a['s6']+1.35,'fake',.3),(CUT['A14'],'soft'),(ON+.1,'joy',.15),(OFF2+.12,'dead',.3),(CUT['A17']+.6,'shock',.12),(a['s8']+.2,'panic',.2)]
KIDPOS=[(-.25,8.3),(.5,13.2),(-1.9,10.2)]
BEZ={'e':(0,0)}
def crowd(t,sh):
    on=power(t,3)>0; vis=set()
    if sh in('A1','A2','A5','A9','A13','A14','A15','A17','A19'): vis|={'k0','k1','k2','w0','w1'}
    if sh in('A1','A2','A3','A4','A15'): vis|={'chacha','chotu'}
    if sh in('A2','A15','A6','A17'): vis|={'shop'}
    if t>=ON-.02: vis|={'chotu'}
    cheer=ON+.15<t<OFF2+.05; groan=OFF1+.1<t<OFF1+1.6 or OFF2+.1<t<OFF2+1.5
    UPH=lambda s,k: dict(Lp=(.30,-.08,s.H*1.12+.05*sin(t*13+k)),Ld=(.1,0,1),Ln=(-.2,-1,0),Lpole=(1,.2,0),Rp=(-.30,-.08,s.H*1.12+.05*sin(t*13+k+1)),Rd=(-.1,0,1),Rn=(.2,-1,0),Rpole=(-1,.2,0),head=(-14,0,0))
    if t>CUT['A17']-.1: vis-={'k0'}
    for n,s in X.items():
        s.hide(n not in vis); s.vis=n in vis
        if n not in vis: continue
        f=EMO['joy'] if cheer else EMO['worry'] if groan else EMO['happy' if n[0]=='k' else 'n']; r=dict(f)
        if n[0]=='k':
            i=int(n[1]); x,y=KIDPOS[i]; x=x if t<CUT['A17']-.1 else [-.2,1.7,-2.2][i]; k=s.H/1.72; o={}
            swing=ez((t-1.25)/.22)-ez((t-1.9)/.6) if t<3 else 0; pl=t<OFF1
            if cheer: j=abs(sin(t*8+i)); apply(s,full(s,UPH(s,i)),t,(x,y,.22*j),0,r,0,i,feet={'.L':dict(p=(.08,0,0),pitch=30*j),'.R':dict(p=(-.08,0,0),pitch=30*j)} ); continue
            if i==0:
                w=-1+2*swing; o=dict(Rp=(-.02+.20*w*k,-.30*k,.62*k+.20*k*abs(w)),Rd=(.3,-.8,-.2),Rn=(.5,.2,-.6),Lp=(.05+.20*w*k,-.30*k,.70*k+.20*k*abs(w)),Ld=(-.4,-.8,-.2),Ln=(-.5,.2,-.6),cL=(.6,1,1,1,1),cR=(.6,1,1,1,1),chest=(16,0,30*w),waist=(8,0,12*w)) if pl else dict(head=(-14,0,0),Rp=(-.2,-.05,.55*k),cR=(.6,1,1,1,1))
                apply(s,full(s,o),t,(x,y,0),200 if pl else 180,r,0,i,feet={'.L':dict(p=(.14,-.05,0),yaw=20),'.R':dict(p=(-.14,.05,0),yaw=-20)}); m=s.palm('.R'); A=math.atan2(w,1)*1.2 if pl else 0; bat.matrix_world=Mx.Translation(m.translation)@Mx.Rotation(R(-60*w if pl else 8),4,'Y')@Mx.Rotation(R(25 if pl else 0),4,'X')
            else:
                run=(t*1.6)%1; o=UPH(s,i) if (i==1 and t<.6) else dict(chest=(10,0,0),Lp=(.16,-.24,.62*k),Ld=(-.2,-.8,.3),Ln=(-.3,0,1),Rp=(-.16,-.24,.62*k),Rd=(.2,-.8,.3),Rn=(.3,0,1)); 
                if not pl: o=dict(head=(-12,0,0),chest=(4,0,0))
                apply(s,full(s,o),t,(x,y,0),[0,4,-40][i],r,0,i)
        elif n[0]=='w':
            i=int(n[1]); v=[.95,1.05][i]; y0=[19,2.4][i]; x=[3.05,-2.15][i]; ys=y0+(-1 if i==0 else 1)*v*t; yaw=0 if i==0 else 180; 
            if t>OFF1+.2 and sh not in('A1','A2'): ys=[15.5,8.5][i]+(-1 if i==0 else 1)*v*(t%6.); 
            ft,g=gait(v*t,.60); 
            if cheer: apply(s,full(s,UPH(s,i)),t,(x,ys,0),yaw,r,0,i); continue
            o={**{k:g[k] for k in('hip','hiprot','chest')},'Lp':tuple(np.array(hang(s,'L')['p'])+[0,.16*g['sw'],.03]),'Rp':tuple(np.array(hang(s,'R')['p'])+[0,-.16*g['sw'],.03])}; apply(s,full(s,o),t,(x,ys,0),yaw,r,0,i,feet=ft)
        elif n=='chacha':
            f2,j=facefor(s,'chacha',[(0,'n'),(OFF1+.1,'dead',.3),(a['c1']+1.2,'smug',.4),(ON+.1,'joy'),(OFF2+.2,'dead')],t,4); st=Ve((-3.05,4.75-1.30,0)); hz=.56+.115-s.J['hips'][2]; sip=sm(t,a['c1']+1.45,a['c1']+1.9)
            o=dict(hip=(0,.02,hz),waist=(8,0,0),chest=(8,0,0),neck=(2,0,0),head=(-6-14*sip,3,0),Rp=(-.17,-.34,.98),Rd=(.55,-.6,.35),Rn=(.45,.75,.25),cR=(.5,.6,.65,.7,.75),Lp=(.19,-.38,.72),Ld=(.0,-.9,-.25),Ln=(0,0,-1),cL=(.2,.2,.25,.3,.35)); 
            if sh=='A3': o['head']=(-2-14*sip,5*sin(t*2.1),-12+14*sm(t,a['c1']+.4,a['c1']+.9))
            if cheer: o.update(Lp=(.30,-.1,1.62),Ld=(.1,0,1),Ln=(-.2,-1,0),Lpole=(1,.2,0))
            cf={'.L':dict(p=(.15,-.42,0),yaw=8,kneeout=.4),'.R':dict(p=(-.17,-.36,0),yaw=-14,kneeout=.4)}; ca=(s,full(s,o),t,tuple(st),28,f2,j,4); apply(*ca,feet=cf)
            if sip>0 and not cheer:
                m0=s.palm('.R').translation; mo=s.headM@Ve(s.mouth); R3=s.root.to_3x3(); tg=mo+R3@Ve((-.055,-.085,-.045)); w=ez(sip); apply(*ca,feet=cf,hands={'.R':dict(p=tuple(m0.lerp(tg,w)),d=tuple(R3@Ve((.55,-.6,.35)).lerp(Ve((.75,-.35,.35)),w)),n=tuple(R3@Ve((.45,.75,.25))),pole=tuple(R3@Ve((-.8,.1,-.9))))})
            m=s.palm('.R'); tp=m.translation+m.to_3x3().col[1]*.036+m.to_3x3().col[2]*.015; cup.matrix_world=Mx.Translation(tp)@Mx.Rotation(R(-28*sip),4,'X')
        elif n=='chotu':
            if t>=ON-.02: continue  # already on Shani's bike
            pour=.5+.5*sin(t*1.7); o=dict(chest=(10,0,0),head=(8,0,-10),Rp=(-.20,-.40,1.18+.16*pour),Rd=(.3,-.9,.1),Rn=(.8,0,-.3),Lp=(.14,-.42,1.12-.04*pour),Ld=(-.3,-.9,.1),Ln=(-.6,0,.8),cL=(.5,.6,.7,.8,.9),cR=(.5,.6,.7,.8,.9)); 
            if groan: o=dict(head=(-16,0,10),chest=(-4,0,0),shrug=(8,8),**OPENL,**OPENR)
            if cheer: o=UPH(s,2)
            apply(s,full(s,o),t,(-5.05,2.75,.16),72,r,0,6)
        elif n=='shop': apply(s,full(s,UPH(s,1) if cheer else dict(Lp=(.22,-.42,1.13),Ld=(-.3,-.9,0),Ln=(0,0,-1),Rp=(-.22,-.42,1.13),Rd=(.3,-.9,0),Rn=(0,0,-1),chest=(10,0,0),head=(-6,8*sin(t*.9),0))),t,(5.95,2.8,.16),-90,r,0,7)
def power(t,y):
    d1=OFF1+max(0,(36-y))*.0115; d2=OFF2+max(0,(36-y))*.007; o1=ON+max(0,y+6)*.012
    if t<d1:
        u=d1-t; return .35 if .30<u<.36 or .12<u<.17 else 1
    if t<o1: return 0
    if t<d2: return .45 if .06<t-o1<.12 else 1
    return 0
def genset(t,y): return .75*(.86+.14*sin(t*31))*sm(t,OFF1+7.5,OFF1+7.9) if 8.5<y<14.6 else 0
VS={}
def sete(m,v):
    if abs(VS.get(m,-1)-v)>1e-3: VS[m]=v; next(n for n in bpy.data.materials[m].node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs['Emission Strength'].default_value=v
def lens(pos,tgt,mm,fs=2.8,focus=None,roll=0):
    pos=Ve(pos);tgt=Ve(tgt); cam.location=pos; q=(tgt-pos).to_track_quat('-Z','Y'); cam.rotation_euler=(q.to_matrix()@Mx.Rotation(R(roll),3,'Z')).to_euler(); cam.data.lens=mm; cam.data.dof.use_dof=True; cam.data.dof.aperture_fstop=fs; cam.data.dof.focus_distance=((Ve(focus) if focus is not None else tgt)-pos).length
def area(o,p,to,e): o.location=p; o.rotation_euler=(Ve(to)-Ve(p)).to_track_quat('-Z','Y').to_euler(); o.data.energy=e; o.hide_render=e<=0
def update(t):
    sh=Q.shot(t); crowd(t,sh)
    for o,e,y,g in KIT['lamps']:
        v=max(power(t,y),genset(t,y) if O[o].location.x>0 and O[o].location.z<3 else 0); O[o].data.energy=e*v; O[o].hide_render=v<=0
    for m,e,y in KIT['emit']: sete(m,e*max(power(t,y),genset(t,y) if m.startswith('tube_1') else 0))
    # ----- vehicles
    A5=CUT['A5']; arr=Q.ARR; stolen=t>=ON-.02; away=t>OFF2+.35; parked=t>=CUT['A11']-.02 and not stolen; b=bike; br=b['root']; lean=0; steer=0
    if t<A5-1.2: pos=Ve((1.15,60,0)); br.hide_render=True
    elif t<arr:
        u=(t-(A5-1.2))/(arr-A5+1.2); s_=1-(1-u)**2.0; pos=Ve((mix(1.35,STOP.x,ez(u)),mix(27,STOP.y,s_),0)); lean=6*sin(pi*u)*(u>.4); steer=10*sin(pi*u)*(u>.6)
    elif not parked and not stolen: pos=STOP.copy(); lean=mix(0,5,sm(t,arr-.1,arr+.25)); steer=-14*sm(t,arr,arr+.4)
    elif parked: pos=PARK.copy(); lean=7; steer=-24
    else: k=max(0,t-OFF2-.35); pos=Ve((mix(1.35,-.02,sm(k,.1,1.3)),.9+.55*k+.50*k*k,0)); lean=2.5*sin(k*3)
    yaw=180 if stolen else 0; br.location=pos+Ve((0,0,.0022*sin(t*83) if not parked and (away or not stolen) else 0)); br.rotation_euler=(R(1.2*max(0,1-abs(t-arr)/.22)) if not stolen else 0,R(lean),R(yaw)); b['steer'].rotation_euler=(0,0,R(steer))
    for w in(b['fw'],b['rw']): w.rotation_euler=(-pos.y/.29 if not stolen else pos.y/.29,0,0)
    lit=not parked and t>A5-1.2 and (away or not stolen); b['light'].data.energy=900 if lit and not(arr+.2<t<CUT['A11']) else 260 if lit else 0; b['light'].hide_render=not lit; sete(KIT['bike']['head'],(26 if t<arr+.2 or stolen else 9) if lit else 0); sete(KIT['bike']['tail'],14 if stolen else 3 if lit else .15)
    rick['root'].location=(2.55,15.5-1.9*min(t,3.2),0) if sh in('A1','A2') else (2.65,10.6,0); rick['root'].rotation_euler=(0,0,0); rick2['root'].location=(-2.75,18.5,0); rick2['root'].rotation_euler=(0,0,0)
    for r_ in(rick,): 
        for w in r_['wheels']: w.rotation_euler=(-r_['root'].location.y/.23,0,0)
    busO.location=(26-5.5*t if sh in('A1','A2') else 9-3.2*(t%9),45,0); busO.rotation_euler=(0,0,R(-90)); catO.location=(-3.35,-.55,.14) if sh!='A3' else (-3.62,2.35,.14); catO.rotation_euler=(0,0,R(-25+8*nz(t,3)))
    # ----- Bilal
    fc,j=facefor(B,'bilal',BE,t,1); bp=BA.at(t); foot=None; root=BP.copy(); yaw=BY; look=None; T_eye=T.headM@Ve(T.eyeJ['.L']) if hasattr(T,'headM') else Ve((.3,-.4,1.65))
    walk=sh in('A1','A19'); atear=t<a['s1']+.6 or sh=='A19'; side='.R'; hd=None
    if walk:
        k=t if sh=='A1' else t-CUT['A19']; v=1.02 if sh=='A1' else .92*sm(t,CUT['A19'],CUT['A19']+.2); y0=2.55 if sh=='A1' else BP.y+.35; dist=1.02*k if sh=='A1' else .92*k; root=Ve((-.55,y0-dist,0)); yaw=0; foot,g=gait(dist+.1,.585)
        for q in('hip','hiprot','chest'): bp[q]=bp[q]*0+np.array(g[q])
        bp['Lp']=np.array(hang(B,'L')['p'])+[.02,.19*g['sw'],.03+.02*abs(g['sw'])]; bp['Ld']=np.array((.1,-.3-.3*g['sw'],-1)); dk=sm(t,1.72,1.86)*(1-sm(t,2.05,2.4)) if sh=='A1' else 0; bp['head']=np.array((-3+15*dk,-7*dk+3,2+4*sin(t*2)+10*dk)); bp['waist']=np.array((9*dk,-7*dk,0)); bp['shrug']=bp['shrug']+8*dk; look=None
    elif sh in('A2','A3','A4'): root=Ve((-.55,-.55,0)); yaw=[0,0,12][('A2','A3','A4').index(sh)]
    if sh=='A15': root=Ve((-.55,-.30,0)); yaw=8
    if t>=CUT['A17'] and sh in('A17','A18'): yaw=30 if sh=='A17' else 34
    if ON+.12<t<OFF2+.05: jj=abs(sin((t-ON-.12)*6.6)); root.z=.20*jj; foot={'.L':dict(p=(.11,-.02,0),yaw=8,pitch=32*jj),'.R':dict(p=(-.11,.03,0),yaw=-10,pitch=32*jj)}
    if sh in('A6','A7','A8','A9','A11','A12','A13','A14'): look=T_eye
    if sh=='A5': look=Ve((.6,pos.y,1.4)) if t<arr else T_eye
    if sh=='A9' and CUT['A9']+.3<t<a['s3']+.3: look=Ve((-2.2,3,7))
    if sh=='A12': look=T_eye
    if sh=='A14' and t>Q.GIVE-.5: look=Ve(MEET) if t<Q.GIVE+.5 else T_eye
    if sh=='A17': look=Ve((1.4,3,1)) if t>CUT['A17']+.35 else None
    if sh=='A18': look=Ve((.35,-.6,1.72))
    if walk or sh=='A4': eyeB=(4*sin(t*1.3)+(16*(t>1.6)*(t<2.2) if sh=='A1' else 0),2*sin(t*.9)-2)
    else: eyeB=(0,0)
    if sh=='A1' and 1.55<t<2.25: look=Ve((-.05,root.y-1.3,1.6))
    ar=dict(t=t,root=tuple(root),yaw=yaw,face=fc,j=j,seed=1,look=look,feet=foot,eye=eyeB); apply(B,bp,**ar)
    if atear: apply(B,bp,**ar,hands={side:ear(B,side)})
    # ----- Shani
    fc,j=facefor(T,'shani',TE,t,2); sh5=A5-1.2<t; Tv=sh5 and (t<OFF2+20); T.hide(not Tv); T.mode(t<CUT['A11']-.02)
    if t<CUT['A11']-.02:
        ft={}; p={}; hd={}; lk=B.headM@Ve(B.eyeJ['.L'])
        if t>arr-.25: w=sm(t,arr-.25,arr+.1); ft['.L']=dict(p=(pos.x+mix(.24,.34,w),pos.y+mix(.10,.02,w),mix(.26,0,w)),yaw=16,world=True,kneeout=.45,pitch=0)
        tl=sm(t,arr+.05,arr+.45); p=dict(waist=(14-10*tl,0,-8*tl),chest=(6-6*tl,0,-16*tl),neck=(-6,0,-10*tl),head=(-8+6*tl,4*tl,-26*tl),hiprot=(-8,0,0)); RT=Mx.LocRotScale(br.location,br.rotation_euler,None)
        ask=sm(t,a['s1']+.15,a['s1']+.5)*(1-sm(t,Q.TAKE+.05,Q.TAKE+.5)); bk=ez((t-(a['s1']+.9))/.12)*(1-ez((t-(a['s1']+1.05))/.12)); 
        def rel(v): return tuple(RT@Ve(v))
        def rot(v): return tuple(RT.to_3x3()@Ve(v))
        gr=ride.__globals__; G0=RT@Ve((-.33,-.27,1.06)); mt=Ve(MEET)
        if ask>0:
            tgt=G0.lerp(mt+Ve((.05,-.01,-.045+.05*bk)),ask); hd['.R']=dict(p=tuple(tgt),d=tuple((Ve((-.2,-.92,-.3)).lerp(Ve((-.92,-.25,.12+.5*bk)),ask))),n=tuple(Ve((0,-.2,-1)).lerp(Ve((.05,-.1,1)),ask) if ask>.5 else Ve((-.5,-.8,-.5+ask))),pole=(-.3,.8,-.7)); p['cR']=tuple(mix(1.0,.18+.5*bk+.35*sm(t,Q.TAKE-.1,Q.TAKE+.1),ask) for _ in range(5))
        if t>Q.TAKE+.1:
            u=sm(t,Q.TAKE+.1,Q.TAKE+.7); pv=RT@Ve((-.20,-.20,1.33)); hd['.R']=dict(p=tuple(mt.lerp(pv,u)),d=tuple(Ve((-.92,-.25,.12)).lerp(RT.to_3x3()@Ve(VIEW['d']),u)) if u>.35 else (-.55,-.6,.4),n=tuple(Ve((.05,-.1,1)).lerp(RT.to_3x3()@Ve(VIEW['n']),u)),pole=(-.7,.5,-1)); p['cR']=(.42,-.16,-.13,-.10,-.05); dn=sm(t,CUT['A7']-.1,CUT['A7']+.1)
            p['head']=(mix(-2,15,dn),2,mix(-26,-4,dn)); p['chest']=(3,0,mix(-16,-4,dn)); p['neck']=(0,0,mix(-10,-2,dn)); lk=phone.matrix_world.translation
            if t>a['s2']-.4: k=ez((t-a['s2']+.4)/.15); p['head']=(15-22*k*(1-sm(t,a['s2']+.3,a['s2']+.6)),2+6*sin(t*9)*(t<a['s2']+.6),-4-26*sm(t,a['s2']+1.35,a['s2']+1.6)); p['shrug']=(9*k,9*k)
            if t>a['s2']+1.3: lk=B.headM@Ve(B.eyeJ['.L']); k=sm(t,a['s2']+1.35,a['s2']+1.65); sk=.03*sin(t*16)*k*(t<a['s2']+D['s2']); hd['.R']['p']=tuple(pv+Ve((-.10*k,-.06*k,-.05*k+sk)))
            if sh=='A9':
                up=sm(t,CUT['A9']+.55,CUT['A9']+1.05)*(1-sm(t,a['s3']+.2,a['s3']+.6)); p['head']=(-4-26*up,0,-22+6*up); p['neck']=(-2-8*up,0,-8); p['chest']=(0,0,-14); lk=Ve((-2.2,3,7)) if up>.3 else B.headM@Ve(B.eyeJ['.L']); hd['.R']['p']=tuple(RT@Ve((-.15,-.30,1.22)))
        ride(T,b,t,ft,p,fc,lk,j,2,hd)
    elif Tv:
        root=TP.copy(); yaw=TY; foot=None; p=TA.at(t); lk=B.headM@Ve(B.eyeJ['.L']); scr=phone.matrix_world.translation
        if sh=='A11': lk=scr if not(a['s4']-.05<t<a['s4']+1.1) else lk
        if a['s5']+1.1<t<a['s5']+2.3: lk=Ve((-.6,-3,1.2))
        if sh=='A13': lk=scr if t<a['s6']+.7 else B.headM@Ve(B.eyeJ['.L'])
        if sh=='A14': lk=Ve(MEET) if Q.GIVE-.5<t<Q.GIVE+.2 else lk
        if sh=='A15': root=Ve((.42,-.30,0)); yaw=-8; lk=None
        if ON+.12<t<OFF2+.05: jj=abs(sin((t-ON-.12)*6.6+.7)); root.z=.20*jj; foot={'.L':dict(p=(.11,-.02,0),yaw=8,pitch=32*jj),'.R':dict(p=(-.11,.03,0),yaw=-10,pitch=32*jj)}
        if sh in('A17','A18'): root=Ve((.42,-.30,0)); k=sm(t,CUT['A17']+.2,CUT['A17']+.6); yaw=mix(-8,64,k)-60*sm(t,a['s8']+.9,a['s8']+1.3); lk=PARK+Ve((0,0,.4)) if CUT['A17']+.3<t<a['s8']+.5 else Ve((1.4,9,1)) if t<a['s8']+1.0 else B.headM@Ve(B.eyeJ['.L']); foot={'.L':dict(p=(.12,-.03,0),yaw=9),'.R':dict(p=(-.12,.05,0),yaw=-13)}
        if sh=='A19':
            k=t-CUT['A19']; ds=3.1*k; root=Ve((.95,1.2+ds,0)); yaw=180; foot,g=gait(ds,1.0,.07,.16,1.25); lk=None; sw=g['sw']
            for q in('hip','hiprot','chest'): p[q]=np.array(g[q])
            p['waist']=np.array((14,0,0)); p['hip'][2]-=.03; p.update(Lp=np.array((.24,-.10+.30*sw,1.18+.10*abs(sw))),Ld=np.array((-.1,-.6,.6)),Ln=np.array((-1,0,0)),Rp=np.array((-.24,-.10-.30*sw,1.18+.10*abs(sw))),Rd=np.array((.1,-.6,.6)),Rn=np.array((1,0,0)),cL=np.array((.8,)*5),cR=np.array((.8,)*5))
        hh=None
        if Q.GIVE-.55<t<Q.GIVE+.05: hh=None
        apply(T,p,t,tuple(root),yaw,fc,j,2,lk,foot,hands=hh)
    if stolen: Ch=X['chotu']; ride(Ch,b,t,None,dict(head=(-6,0,0) if away else (0,0,-38)),EMO['joy'],None,0,6)
    # ----- phone hand-offs: the phone is always held by a real palm
    if t<a['s1']+.6 or sh=='A19': phone.matrix_world=hold(B,'.R',14,(.004,.019,.030)); sc='talk'
    elif t<Q.TAKE: phone.matrix_world=hold(B,'.R',62); sc='low'
    elif t<CUT['A11']-.02: phone.matrix_world=hold(T,'.R',62); sc='low' if t<Q.RING else 'call'
    elif t<Q.GIVE: phone.matrix_world=hold(T,'.L',62); sc='call' if t<Q.PICK else 'talk'
    else: phone.matrix_world=hold(B,'.R',62); sc='talk'
    for k,o in SCR.items(): o.hide_render=k!=sc
    phL.data.energy=((.30 if t>Q.GIVE else .62 if t>=CUT['A11'] else .95) if power(t,0)==0 else .5)*(.22 if sc=='talk' and (t<a['s1']+.6 or sh=='A19') else 1)*(1 if sc!='call' else .8+.4*(sin(t*9)>0)) 
    # ----- ball, sparks, steam
    bx=Ve((-.2,7.7,.55)); u=(t-1.38)/.52
    if t<1.38: v=(t-.75)/.63; ball.location=Ve((.45,12.8,1.3)).lerp(bx,max(0,v)); ball.hide_render=v<0
    else: tg=Ve((-.16,-1.2,2.05)); ball.location=bx.lerp(tg,u)+Ve((0,0,1.1*4*u*(1-u)*.35)); ball.hide_render=u>1.25 or t>3
    on_=0
    for o,an,sp,vz,dl in sparks:
        tb=[.55,1.05,2.2,OFF1-.35,OFF1-.02,ON+.02,OFF2]; q=[t-x-dl*.6 for x in tb if 0<=t-x-dl*.6<.75]; o.hide_render=not q
        if q: k=q[-1]; o.location=(-3.7+cos(an)*sp*k*.8,.75+sin(an)*sp*k*.8,5.7+vz*k*.8-4.9*k*k); o.scale=(1-k,)*3
    fl=[t-x for x in(.55,1.05,2.2,OFF1-.35,OFF1-.02,ON+.02,OFF2) if 0<=t-x<.16]; spL.data.energy=900*(1-fl[-1]/.16)*(.4+.6*(sin(t*200)>0)) if fl else 0; spL.hide_render=not fl
    for i,o in enumerate(steam): u=((t*.45+i/7)%1); o.hide_render=sh not in('A1','A2','A3','A4','A15'); o.location=(-4.2+.10*sin(t*1.3+i*2)*u*2,3.0+.08*sin(t+i),1.38+.85*u); o.scale=(.4+1.3*u,.4+1.3*u,.6+1.5*u)
    # ----- cinematography. all dialogue angles stay on the -Y side of the actors, so screen direction never flips
    hs=.6; hx,hz_=.010*nz(t*1.4,11),.008*nz(t*1.6,17); hh_=Ve((hx,0,hz_)); bh=B.headM@Ve((0,B.eyeJ['.L'][1],B.eyeJ['.L'][2]-.03)); th=T.headM@Ve((0,T.eyeJ['.L'][1],T.eyeJ['.L'][2]-.03)) if Tv else bh; off=power(t,-1)<=0; kE=0;kT=bh;kP=(0,0,0); rE=0; wE=0
    if sh=='A1': r0=Ve((-.55,2.55-1.02*t,0)); u=ez(t/3.1); lens(r0+Ve((.42-.22*u,-1.95+.25*u,1.46))+hh_,r0+Ve((.16,.2,1.44)),33,2.4,bh); wE=26; kP=bh+Ve((1.3,-1.5,.8))
    elif sh=='A2': u=ez((t-CUT['A2'])/1.8); lens(Ve((.55,-5.6+.5*u,1.25+.55*u))+hh_,(-.25,4,2.55+.35*u),27,8,(-.5,-.3,1.4)); kE=16; kP=(.9,-3,2.6)
    elif sh=='A3': c=X['chacha'].headM@Ve((0,X['chacha'].eyeJ['.L'][1],X['chacha'].eyeJ['.L'][2]-.12)); u=ez((t-CUT['A3'])/2.4); lens(c+Ve((.95-.10*u,-1.62+.22*u,.06))+hh_,c+Ve((.06,0,-.10)),44,2.2,c); kE=13; kP=c+Ve((1.2,-1.2,.9)); kT=c; rE=7; rP=c+Ve((-1.0,.9,.5))
    elif sh=='A4': u=ez((t-CUT['A4'])/3); lens(bh+Ve((.34,-1.30+.16*u,.03))+hh_,bh+Ve((.10,0,-.07)),48,2.0,bh); kE=12; kP=bh+Ve((1.0,-1.3,.7)); rE=45*sm(t,A5-.9,A5-.1); rP=bh+Ve((.9,2.2,.3))
    elif sh=='A5': u=ez((t-A5)/2.4); lens(BP+Ve((-.42+.06*u,-1.75,1.62))+hh_,Ve((pos.x*.62,mix(pos.y,-.1,u),mix(1.0,1.24,u))),mix(30,36,u),3.2,(.6,max(-.1,pos.y),1.3)); kE=17; kP=(-.3,-2.4,2.3); kT=(.6,-.1,1.4)
    elif sh=='A6': u=ez((t-CUT['A6'])/2.4); lens(Ve((1.02,-1.22,1.66))+hh_,bh+Ve((.20,.0,-.15)),36,2.4,bh); kE=15; kP=(.7,-2.2,2.1); rE=10; rP=(-1.9,.9,2.2)
    elif sh=='A7': u=ez((t-CUT['A7'])/3); lens(th+Ve((-.42,-1.28+.24*u,-.02))+hh_,th+Ve((-.02,0,-.15)),44,2.0,th); kE=10; kP=th+Ve((-1.3,-1.2,.7)); rE=13; rP=th+Ve((1.0,1.2,.6))
    elif sh=='A8': u=ez((t-CUT['A8'])/2.4); lens(bh+Ve((.46,-1.34+.10*u,.0))+hh_,bh+Ve((.03,0,-.12)),44,2.0,bh); kE=14; kP=bh+Ve((1.2,-1.3,.7)); rE=13; rP=bh+Ve((-1.0,1.2,.6))
    elif sh=='A9': u=ez((t-CUT['A9'])/2.8); lens(Ve((-.02,-3.15+.15*u,1.22))+hh_*.5,(-.02,0,1.40+.10*sin(pi*u)),35,4,(-.1,-.3,1.4)); kE=20; kP=(.0,-3.2,2.9); kT=(0,-.3,1.2)
    elif sh=='A10': m=phone.matrix_world; c=m.translation; n_=m.to_3x3().col[1]; upv=m.to_3x3().col[2]; u=(t-CUT['A10'])/1.35; ps=c+n_*(.265-.03*u)-upv*.045+Ve((-.03,0,0)); lens(ps+hh_*.2,c,33,4,c); f_=(c-ps).normalized(); r_=f_.cross(upv).normalized(); cam.rotation_euler=Mx((r_,r_.cross(f_),-f_)).transposed().to_euler(); kE=6; kP=(-.4,-2,2.2); kT=c
    elif sh=='A11': u=ez((t-CUT['A11'])/4.7); lens(th+Ve((-.36,-1.42+.42*u,-.05))+hh_,th+Ve((-.03,0,-.11+.03*u)),50,1.8,th); kE=12; kP=th+Ve((-1.2,-1.2,.8)); rE=15; rP=th+Ve((1.1,1.2,.5))
    elif sh=='A12': u=ez((t-CUT['A12'])/1.9); lens(bh+Ve((.42,-1.18+.12*u,-.02))+hh_,bh+Ve((.03,0,-.07)),52,1.8,bh); kE=12; kP=bh+Ve((1.1,-1.2,.8)); rE=14; rP=bh+Ve((-1.1,1.2,.5))
    elif sh=='A13': u=ez((t-CUT['A13'])/4); c=(bh+th)/2; lens(Ve((-.10,c.y-2.12+.25*u,1.55))+hh_,Ve((-.10,c.y,c.z-.16)),34,3.2,th); kE=16; kP=(-.2,-2.3,2.4); rE=12; rP=(1.8,1.2,2.2); kT=c
    elif sh=='A14': u=ez((t-CUT['A14'])/4); lens(Ve((-1.18+.10*u,-1.55,1.62))+hh_,Ve((mix(.10,-.02,u),-.40,1.36)),38,2.8,Ve((.1,-.4,1.4))); kE=17; kP=(-.6,-2.4,2.3); rE=12; rP=(1.6,1.2,2.2); kT=(0,-.4,1.4)
    elif sh=='A15': u=ez((t-ON)/2.4); lens(Ve((.2,-3.0-.6*u,.78+.10*u))+hh_*1.6,(-.05,2,mix(1.75,2.05,u)),27,6,(-.1,-.3,1.4)); wE=30 if not off else 0; kE=0 if not off else 14; kP=(0,-3.2,2.6); kT=(0,-.3,1.3)
    elif sh=='A17': u=ez((t-CUT['A17'])/2.6); lens(Ve((-.05,-3.25+.35*u,1.45))+hh_,Ve((.20,.6,1.22)),30,4,(.4,-.3,1.4)); kE=20; kP=(-.4,-3,2.7); kT=(.2,-.3,1.3)
    elif sh=='A18': u=ez((t-CUT['A18'])/2.6); lens(bh+Ve((.32,-1.28+.26*u,.0))+hh_*.6,bh+Ve((.03,0,-.10)),48,2.0,bh); kE=14; kP=bh+Ve((1.1,-1.3,.7)); rE=14; rP=bh+Ve((-1.0,1.2,.6))
    else: r0=Ve((-.55,B.root.translation.y,0)); lens(r0+Ve((.42,-1.95,1.46))+hh_,r0+Ve((.22,.2,1.40)),31,2.8,bh); kE=14; kP=bh+Ve((1.2,-1.5,.8)); rE=12; rP=bh+Ve((-1.0,1.2,.6))
    dim=1 if off else 0; area(key,kP,kT,kE*(1.45 if off else .0)); area(rim,rP if rE else (0,0,9),kT,rE*(1 if off else 0) if sh!='A4' else rE); area(warm,kP if wE else (0,0,9),kT,wE*(1-dim))
    SC.view_settings.exposure=.72 if off else .22
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); SC.collection.objects.link(cam); SC.camera=cam; cam.data.sensor_fit='VERTICAL'; cam.data.sensor_height=36*16/9*.62; cam.data.clip_start=.02
cam.data.sensor_height=43
SC.render.engine='CYCLES'; c=SC.cycles; c.samples=SPP; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.use_adaptive_sampling=False; c.max_bounces=3; c.diffuse_bounces=2; c.glossy_bounces=2; c.transmission_bounces=0; c.transparent_max_bounces=6; c.sample_clamp_indirect=3; c.sample_clamp_direct=12; c.caustics_reflective=c.caustics_refractive=False
SC.render.use_persistent_data=True; SC.render.resolution_x=W; SC.render.resolution_y=W*16//9; SC.render.image_settings.file_format='PNG'; SC.view_settings.view_transform='AgX'; SC.view_settings.look='AgX - Medium High Contrast'; SC.render.use_motion_blur=False
for s in(B,T,*X.values()): s.pose()
for o in(bat,cup): o.location=(0,0,-5)
print('ready',round(time.time()-T0,1),flush=True)
def shoot(t,p,f=0): update(t); c.seed=f; SC.render.filepath=p; bpy.ops.render.render(write_still=True)
if MODE=='still':
    for x in sys.argv[6:]: t0=time.time(); shoot(float(x),f'{OUT}/s_{float(x):05.2f}.png'); print('T',x,Q.shot(float(x)),round(time.time()-t0,1),flush=True)
else:
    order=[]; 
    for st,off in((8,0),(8,4),(4,2),(2,1)): order+=range(off,Q.N,st)
    if len(sys.argv)>6: order=[f for r in sys.argv[6:] for f in range(*map(int,r.split('-')))]
    for f in order:
        p=f'{OUT}/f_{f:04d}.png'
        try: os.close(os.open(p+'.claim',os.O_CREAT|os.O_EXCL))
        except FileExistsError: continue
        shoot(f/Q.FPS,p,f)
