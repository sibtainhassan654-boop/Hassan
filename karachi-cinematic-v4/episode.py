"""Karachi Ka Aam Din V4 pilot. python episode.py ENV.blend OUT WIDTH SPP still t.. | all [stride]"""
import sys,os,time,json,math,random
H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H,H+'/lib']
import bpy,numpy as np; from mathutils import Vector as Ve,Matrix as Mx; from math import sin,cos,pi,radians as R
T0=time.time(); bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); SC=bpy.context.scene; KIT=json.loads(SC['kit']); O=bpy.data.objects
import puppet as P,cast as K,kit as G,timeline as Q
from timeline import AT,D,CUT,ON,OFF1,OFF2
OUT,W,SPP,MODE=sys.argv[2],int(sys.argv[3]),int(sys.argv[4]),sys.argv[5]
LIPS=json.load(open(H+'/voices/ep/lips.json')); rnd=random.Random(3); G.rnd.seed(77)
C_=lambda n:{'root':O[KIT[n]['root']],**{k:([O[x] for x in v] if k=='wheels' else O.get(v) if isinstance(v,str) else v) for k,v in KIT[n].items() if k!='root'}}
bike=C_('bike'); HEADM=bpy.data.materials[KIT['bike']['head']]; TAILM=bpy.data.materials[KIT['bike']['tail']]; rick=C_('rick'); rick2=C_('rick2'); busO=O[KIT['bus']]; catO=O[KIT['cat']]
# ---------------------------------------------------------------- cast
B=K.bilal(); T=K.shani(); C=K.chacha(); X=dict(chotu=K.chotu(),shop=K.dukandar(),k0=K.bacha(0),k1=K.bacha(1),w0=K.raahgeer(0),w1=K.raahgeer(1))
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
    for k,sp_,*_ in script.L:
        if sp_==who and AT[k]-.06<=t<AT[k]+D[k]+.05:
            L=LIPS[k]; i=int((t+.03-AT[k])*L['fps']); 
            if 0<=i<len(L['jaw']): return {c:L[c][i] for c in 'AEOUMFLSK'},L['jaw'][i]
    return None,0
EYEK=.6
def facefor(s,who,tr,t,seed=0,extra=None):
    f=emo(tr,t); v,j=speech(who,t); 
    if v:
        tot=min(1,sum(v.values())); 
        for k in('mouth-open','mouth-depression','mouth-compression','mouth-retraction'): 
            if k in f: f[k]*=1-.8*tot
        for c,w in v.items():
            for u,a in VIS[c].items(): f[u]=f.get(u,0)+a*w*(.45+.75*min(1.1,j) if u=='mouth-open' else .85)
        f['eyebrows-left-up']=f.get('eyebrows-left-up',0)+.22*j; f['eyebrows-right-up']=f.get('eyebrows-right-up',0)+.22*j
    f={u:x*(EYEK if 'opened' in u else .82 if 'mouth' not in u else 1) for u,x in f.items()}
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
def writepen(t,ca):
    """Chacha holds the pen between thumb and index finger; the hand is solved so that the nib touches the page"""
    R3=C.root.to_3x3(); tg=khata.matrix_world@Ve((PENAT[0]+.012*sin(t*2.1)+.004*sin(t*17),PENAT[1]+.005*sin(t*11),.001)); p=tg+R3@Ve((-.03,.05,.09))
    for _ in range(3):
        apply(*ca,hands={'.R':dict(p=tuple(p),d=tuple(R3@Ve(PEND)),n=tuple(R3@Ve(PENN)),pole=tuple(R3@Ve((-.9,.3,-.6))))}); W=lambda b:C.root@C.Po[b+'.R']; tp=lambda i:W(f'finger{i}-3').lerp(W(f'finger{i}-2'),-.55)
        g=tp(1).lerp(tp(2),.5); m=C.palm('.R').to_3x3(); bk=W('finger2-1')+m.col[0]*(-.016)*PENS-m.col[1]*.012; up=((bk-g).normalized()*.45+Ve((0,0,.9))+R3@Ve((-.25,.1,0))).normalized(); nib=g-up*.036; p=p+(tg-nib)
    q=up.to_track_quat('Z','Y').to_matrix().to_4x4(); q.translation=tg+up*.012; pen.matrix_world=q
PENAT=(.03,-.03); PEND=(.50,-.72,-.42); PENN=(.35,-.25,-.85); PENS=-1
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
SHIFT=Ve((-.63,3.05,0)); BP=Ve((-.72,-.30,0))+SHIFT; TP=Ve((.36,-.42,0))+SHIFT; TY=-56; PARK=Ve((1.38,.60,0))+SHIFT; STOP=Ve((.62,-.10,0))+SHIFT; MEET=tuple(Ve((-.17,-.42,1.17))+SHIFT); CP=Ve((-2.62,3.22,0))
FLAT=(.42,-.16,-.13,-.10,-.05); VIEW=dict(d=(.96,-.18,.22),n=(-.10,.80,.60)); lft=lambda d:(-d[0],d[1],d[2]); GRIP=(.45,.55,.62,.7,.8)
RV=dict(Rp=(-.09,-.33,1.22),Rd=VIEW['d'],Rn=VIEW['n'],Rpole=(-.6,.5,-1),cR=FLAT); LV=dict(Lp=(.10,-.33,1.24),Ld=lft(VIEW['d']),Ln=lft(VIEW['n']),Lpole=(.6,.5,-1),cL=FLAT)
OPENL=dict(Lp=(.33,-.30,1.08),Ld=(.55,-.75,.1),Ln=(-.25,-.1,1),cL=(.05,.12,.16,.2,.25)); OPENR=dict(Rp=(-.33,-.30,1.08),Rd=(-.55,-.75,.1),Rn=(.25,-.1,1),cR=(.05,.12,.16,.2,.25))
GIVEH=dict(Rp=(-.05,-.56,1.15),Rd=(.35,-.9,.1),Rn=(.15,.1,1),Rpole=(-.7,.6,-.8),cR=FLAT)
a=AT; d=D; E_=lambda k:AT[k]+D[k]
# ---------------------------------------------------------------- props of this episode
old=group('oldphone'); G.box((0,0,0),(.048,.018,.115),P.mat('oldb',(.05,.07,.13),.5,coat=.3),old,bev=.006,static=False); G.box((0,.0095,.026),(.034,.002,.03),P.mat('olds',(.25,.42,.16),.3,emit=.5),old,static=False)
for i in range(4):
    for j in range(3): G.box((-.012+.012*j,.0098,-.005-.012*i),(.009,.003,.007),P.mat('oldk',(.55,.56,.58),.5),old,static=False)
khata=group('khata'); G.box((0,0,-.008),(.235,.31,.014),P.mat('khatac',(.33,.05,.04),.7),khata,bev=.003,static=False)
KH={n:G.quad((0,0,.0005),.215,.283,G.img(n,.85),(0,0,0),khata,static=False) for n in('khata1','khata2')}
pen=group('pen'); G.cyl((0,0,.07),.0045,.0045,.14,P.mat('penb',(.02,.06,.35),.3,coat=.5),pen,static=False,n=10); G.cyl((0,0,-.006),.0008,.004,.012,P.mat('pent',(.6,.6,.6),.3,.9),pen,static=False,n=8)
cup2=group('cup2'); G.cyl((0,0,0),.036,.028,.085,P.mat('cup',(.62,.42,.25),.15,coat=1),cup2,static=False,n=18)
cst=group('cstool'); G.stool(0,0,cst); cst.location=(CP.x,CP.y,-.02)

board=group('board'); G.box((0,.02,0),(.98,.03,.62),P.mat('bdw',(.10,.05,.02),.8),board,static=False); G.quad((0,0,0),.94,.585,G.img('board',.6),(R(90),0,0),board,static=False); board.location=(-3.62,.70,2.95)
G.STATIC.clear() if hasattr(G,'STATIC') else None
# ---------------------------------------------------------------- acting keys (root space). few moves, long holds
BA=Act(B,[(0,dict(cR=GRIP,head=(0,0,4),**OPENL),.1),(a['b1']+1.5,dict(cR=GRIP,head=(-3,-4,-4),chest=(-2,0,0),Lp=(.26,-.30,1.16),Ld=(.2,-.7,.6),Ln=(-.2,-.8,.4),cL=(.1,.12,.16,.2,.25)),.4),(E_('b1')+.1,dict(cR=GRIP),.4),
 (CUT['Bs'],dict(cR=GRIP,Lp=(.27,-.30,1.24),Ld=(.1,-.2,1),Ln=(-.1,-1,.1),cL=(.08,.08,.1,.12,.18),head=(2,-5,0)),.1),(CUT['Bc'],dict(cR=GRIP,head=(4,3,0),shrug=(5,5)),.1),(a['b3']+2.0,dict(cR=GRIP,head=(-2,-6,6),shrug=(9,9),**OPENL),.35),
 (CUT['WA'],dict(cR=GRIP,head=(0,0,0)),.1),(Q.ARR-.2,dict(cR=GRIP,shrug=(9,9),chest=(-6,0,0),head=(-3,0,0),Lp=(.22,-.28,1.14),Ld=(.2,-.6,.75),Ln=(0,-1,.1),cL=(.1,.1,.12,.15,.2)),.25),
 (CUT['Bc2'],dict(cR=GRIP,shrug=(4,4),head=(2,0,0),Lp=(.24,-.30,1.28),Ld=(.1,-.1,1),Ln=(.0,-1,0),cL=(.9,.06,.9,1,1)),.1),(CUT['Bc3'],dict(cR=GRIP,shrug=(5,5),head=(4,4,4)),.1),(Q.HANG,dict(shrug=(3,3),head=(3,0,0),**{**RV,'Rp':(-.14,-.30,1.16)}),.35),
 (CUT['TK']-.05,dict(head=(2,0,0),**GIVEH),.3),(Q.TAKE+.12,dict(head=(2,3,2),shrug=(3,3)),.45),(CUT['Bd'],dict(head=(0,5,0),**OPENL,**OPENR),.1),(E_('b6')-.1,dict(head=(4,0,0)),.4),
 (CUT['Be'],dict(head=(0,0,0)),.1),(CUT['Bf'],dict(head=(0,0,0)),.1),(a['b8']-.35,dict(head=(-9,0,0),neck=(0,0,0)),.35),(E_('b8')+.2,dict(head=(3,0,0)),.4),(CUT['T3']+.25,dict(head=(-26,0,10),neck=(-8,0,4),chest=(-5,0,0)),.6),(E_('s6')-.6,dict(head=(3,0,0)),.5),
 (CUT['M3'],dict(head=(4,0,0)),.1),(CUT['P2'],dict(head=(6,0,0)),.1),(CUT['Bg'],dict(head=(7,5,0),chest=(3,0,0)),.1),(Q.GIVE-.5,dict(head=(6,0,0),**GIVEH),.4),(Q.GIVE+.4,dict(head=(5,3,0),**RV),.5),
 (CUT['W4'],dict(head=(4,0,0),**RV),.1),(CUT['Bh'],dict(head=(0,-6,0),**RV),.1),(a['b9']+.8,dict(head=(-2,6,0),**RV),.4),(CUT['Cl'],dict(head=(0,0,0)),.1)])
BE=[(0,'happy'),(E_('b1'),'fake',.3),(CUT['Bs'],'fake'),(CUT['Bc'],'worry'),(a['b3']+1.9,'fake',.3),(CUT['WA'],'huh'),(Q.ARR,'shock',.15),(CUT['Bc2'],'fake'),(CUT['Bc3'],'worry'),(CUT['TK'],'worry'),(CUT['Bd'],'dead'),(CUT['T3'],'dead'),(CUT['Bg'],'sad'),(CUT['GV'],'soft'),(CUT['Bh'],'dead')]
SA=Act(T,[(0,LV,.1),(CUT['P2'],dict(head=(0,0,0),chest=(-3,0,0),**{**LV,'Lp':(.08,-.52,1.06)}),.1),(CUT['Su'],dict(head=(12,3,0),chest=(4,0,0),cL=GRIP,**{k:v for k,v in LV.items() if k!='cL'}),.1),(E_('a2')+.1,dict(head=(3,-4,0),cL=GRIP,shrug=(3,3)),.4),(CUT['Sv'],dict(head=(8,5,0),chest=(4,0,0),cL=GRIP,shrug=(2,2)),.1),
 (a['s9']+.3,dict(head=(6,-5,8),chest=(5,0,4),cL=GRIP,shrug=(3,3),Rp=(-.085,-.235,1.545),Rd=(.50,.05,.86),Rn=(.25,.95,.1),Rpole=(-1,-.2,-.6),cR=(.5,.35,.6,.8,.9)),.45),(E_('s9')+.15,dict(head=(9,0,0),neck=(6,0,0),chest=(6,0,0),cL=GRIP),.5),(a['s10']+1.6,dict(head=(14,4,0),neck=(7,0,0),chest=(7,0,0),cL=GRIP),.6),
 (CUT['GV'],dict(head=(6,0,0),chest=(3,0,0),**LV),.1),(Q.GIVE-.5,dict(head=(5,3,0),chest=(6,0,0),Lp=(-.02,-.58,1.18),Ld=(-.45,-.88,.05),Ln=(-.1,.1,1),Lpole=(.8,.6,-.7),cL=FLAT),.42),(Q.GIVE+.25,dict(head=(2,-5,0)),.5),
 (CUT['W3'],dict(head=(0,0,0)),.1),(a['s12']-.1,dict(head=(-3,0,0),Rp=(-.36,.10,1.10),Rd=(-.5,.7,.3),Rn=(.3,.2,.9),Rpole=(-1,.6,-.4),cR=(.9,.08,.9,1,1)),.3),(E_('s12')+.3,dict(head=(0,0,0)),.4),
 (CUT['W4'],dict(head=(0,0,0)),.1),(a['s13']-.05,dict(head=(-3,0,0),shrug=(10,10),Lp=(.22,-.08,1.74),Ld=(-.75,.1,.6),Ln=(-.4,.2,-.9),Lpole=(1,.1,.2),cL=(.2,.3,.35,.4,.45),Rp=(-.22,-.08,1.74),Rd=(.75,.1,.6),Rn=(.4,.2,-.9),Rpole=(-1,.1,.2),cR=(.2,.3,.35,.4,.45)),.28),(a['s13']+2.0,dict(head=(-2,0,0),shrug=(6,6),**OPENL,**OPENR),.3),
 (CUT['Sn'],dict(head=(4,0,0),chest=(2,0,0),cR=GRIP),.1),(a['s14']+1.6,dict(head=(-2,-5,3),cR=GRIP,**OPENL),.4)])
SE=[(0,'angry'),(E_('s1'),'angry'),(CUT['Sm'],'huh'),(CUT['TK'],'smug'),(CUT['Sl'],'smug'),(CUT['Ss'],'shock',.1),(E_('s2')+.15,'dead',.4),(CUT['Sq'],'angry'),(CUT['Sr'],'huh'),(CUT['T3'],'dead'),(CUT['St'],'huh'),(CUT['M3'],'dead'),(CUT['Su'],'huh'),(E_('a2'),'worry',.5),(CUT['Sv'],'sad'),(a['s9']+.2,'fake',.3),(E_('s9')+.1,'sad',.6),(CUT['GV'],'soft'),(CUT['W3'],'happy'),(CUT['W4'],'dead'),(a['s13']-.3,'shock',.12),(a['s13']+.1,'panic',.2),(CUT['Sn'],'fake')]
SIT=dict(waist=(8,0,0),chest=(7,0,0),neck=(2,0,0),head=(-5,0,0),Rp=(-.17,-.33,.98),Rd=(.55,-.6,.35),Rn=(.45,.75,.25),cR=(.5,.6,.65,.7,.75),Lp=(.19,-.36,.73),Ld=(0,-.9,-.25),Ln=(0,0,-1),cL=(.2,.2,.25,.3,.35))
CB=lambda **k:{**SIT,**k}
WRITE=dict(waist=(10,0,0),chest=(12,0,0),neck=(8,0,0),head=(14,0,0),Lp=(.10,-.36,.90),Ld=(-.65,-.70,.05),Ln=(-.05,.1,1),cL=FLAT,Rp=(-.03,-.41,1.02),Rd=(.35,-.75,-.45),Rn=(.75,.1,-.5),cR=(.75,.62,.8,.95,1.0))
CA=Act(C,[(0,CB(),.1),(CUT['Cc'],CB(head=(-3,0,0)),.1),(CUT['Cc3'],CB(head=(-16,0,0)),.1),(a['c3']+.8,CB(head=(-3,0,0)),.6),(CUT['WA'],CB(),.1),(CUT['Cd'],CB(head=(-3,0,0)),.1),(a['c4']+2.2,CB(head=(-5,5,0)),.5),
 (CUT['M3'],CB(),.1),(Q.CUP,CB(Lp=(.24,-.58,1.20),Ld=(.35,-.9,.25),Ln=(-.85,-.1,.4),cL=(.5,.6,.65,.7,.75),chest=(12,0,0)),.45),(CUT['Bg']-.1,CB(),.1),(CUT['Ce'],CB(head=(0,0,0)),.1),(CUT['Ce']+.45,CB(head=(13,0,0),neck=(6,0,0)),.6),(CUT['GV'],CB(),.1),
 (CUT['Cl'],CB(head=(-4,0,0)),.1),(CUT['Sn'],CB(),.1),(CUT['Cw'],WRITE,.1),(E_('c10')-2.9,{**WRITE,'head':(2,4,0),'neck':(3,0,0)},.4),(E_('c10')-2.1,WRITE,.35)])
CE=[(0,'n'),(CUT['Cc'],'dead'),(CUT['Cc3'],'dead'),(CUT['Cd'],'dead'),(CUT['Ce'],'sad'),(CUT['W3'],'dead'),(CUT['Cl'],'dead'),(CUT['Cw'],'dead')]
KIDPOS=[(1.1,11.2),(-.3,13.2)]
YAWB=dict(W0=10,Bm=10,Bs=-34,Cc=-10,Cc2=-34,WD=10,Cc3=10,Bc=14); LATE=t_dis=CUT['P2']-.02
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
def crowd(t,sh):
    vis=set(); wide=sh in('W0','Bm','Bs','WD','WA','T3','M3','GV','W3','W4','Bh','Bc','Sn')
    if wide: vis|={'k0','k1','w0','w1'}
    if t<Q.STEAL-.01: vis|={'chotu'}
    if sh in('WD','W4','W3'): vis|={'shop'}
    if t>=Q.STEAL-.01: vis|={'chotu'}
    groan=OFF1+.4<t<OFF1+2.2; f0=EMO['worry'] if groan else {}
    for n,s in X.items():
        s.hide(n not in vis); s.vis=n in vis
        if n not in vis: continue
        r=dict(f0)
        if n[0]=='k':
            i=int(n[1]); x,y=KIDPOS[i]; run=sin(t*3+i*2); o=dict(chest=(8,0,6*run),Lp=(.16,-.24-.05*run,.62*s.H/1.72),Ld=(-.2,-.8,.3),Ln=(-.3,0,1),Rp=(-.16,-.24+.05*run,.62*s.H/1.72),Rd=(.2,-.8,.3),Rn=(.3,0,1))
            if groan or power(t,3)==0: o=dict(head=(-12,0,0))
            apply(s,full(s,o),t,(x+.15*run*(power(t,3)>0),y,0),[10,190][i],r,0,i)
        elif n[0]=='w':
            i=int(n[1]); v=[.95,1.05][i]; x=[2.1,1.75][i]; tt_=(t+[2,9][i])%16; ys=[16.5,3.9][i]+(-1 if i==0 else 1)*v*tt_; yaw=0 if i==0 else 180
            if ys<3.2: s.hide(True); s.vis=False; continue
            ft,g=gait(v*tt_,.60); o={**{k:g[k] for k in('hip','hiprot','chest')},'Lp':tuple(np.array(hang(s,'L')['p'])+[0,.16*g['sw'],.03]),'Rp':tuple(np.array(hang(s,'R')['p'])+[0,-.16*g['sw'],.03])}; apply(s,full(s,o),t,(x,ys,0),yaw,r,0,i,feet=ft)
        elif n=='chotu':
            if t>=Q.STEAL-.01: continue
            pour=.5+.5*sin(t*1.7); o=dict(chest=(10,0,0),head=(8,0,-10),Rp=(-.20,-.40,1.18+.16*pour),Rd=(.3,-.9,.1),Rn=(.8,0,-.3),Lp=(.14,-.42,1.12-.04*pour),Ld=(-.3,-.9,.1),Ln=(-.6,0,.8),cL=(.5,.6,.7,.8,.9),cR=(.5,.6,.7,.8,.9))
            if groan: o=dict(head=(-16,0,10),chest=(-4,0,0))
            apply(s,full(s,o),t,(-5.05,2.75,.16),72,r,0,6)
        elif n=='shop': apply(s,full(s,dict(Lp=(.22,-.42,1.13),Ld=(-.3,-.9,0),Ln=(0,0,-1),Rp=(-.22,-.42,1.13),Rd=(.3,-.9,0),Rn=(0,0,-1),chest=(10,0,0),head=(-6,8*sin(t*.9),0))),t,(5.95,2.8,.16),-90,r,0,7)
def place(o,m): o.matrix_world=m
def tiltcup(m,s,q,tilt=0): p=s.palm(q); return Mx.Translation(p.translation+p.to_3x3().col[1]*.036+p.to_3x3().col[2]*.015)@Mx.Rotation(R(tilt),4,'X')
def eyes(s): return s.headM@((Ve(s.eyeJ['.L'])+Ve(s.eyeJ['.R']))/2)
def update(t):
    sh=Q.shot(t); u0=t-CUT[sh]; L_=Q.end(sh)-CUT[sh]; U=u0/L_; crowd(t,sh); lit=power(t,3)
    for o,e,y,g in KIT['lamps']: v=power(t,y); O[o].data.energy=e*v; O[o].hide_render=v<=0
    for m,e,y in KIT['emit']: sete(m,e*power(t,y))
    arr=Q.ARR; b=bike; br=b['root']; lean=0; steer=0; gone=t>=Q.STEAL-.01; on_foot=t>=LATE; k=max(0,t-Q.STEAL-.35)
    if t<Q.BIKE-.02: pos=Ve((1.2,60,0))
    elif t<arr: u=(t-Q.BIKE)/(arr-Q.BIKE); pos=Ve((mix(1.0,STOP.x,ez(u)),mix(24,STOP.y,1-(1-u)**2),0)); lean=6*sin(pi*u)*(u>.4); steer=10*sin(pi*u)*(u>.6)
    elif not on_foot: pos=STOP.copy(); lean=mix(0,5,sm(t,arr-.1,arr+.25)); steer=-14*sm(t,arr,arr+.4)
    elif not gone: pos=PARK.copy(); lean=7; steer=-24
    else: pos=PARK+Ve((-1.50*sm(k,.0,1.5),.45+.80*k+.13*k*k,0)); lean=2.5*sin(k*3)
    br.location=pos+Ve((0,0,.0022*sin(t*83) if (not on_foot or k>0) else 0)); br.rotation_euler=(R(1.2*max(0,1-abs(t-arr)/.22)) if not gone else 0,R(lean),R(180 if gone else 0)); b['steer'].rotation_euler=(0,0,R(steer))
    for w in(b['fw'],b['rw']): w.rotation_euler=(-pos.y/.29 if not gone else pos.y/.29,0,0)
    lt=(Q.BIKE-.02<=t<LATE) or k>0; b['light'].data.energy=(900 if t<arr+.2 or k>0 else 220) if lt else 0; b['light'].hide_render=not lt; sete(KIT['bike']['head'],(26 if t<arr+.2 or gone else 8) if lt else 0); sete(KIT['bike']['tail'],14 if k>0 else 3 if lt else .15)
    ry=26-2.4*(t%14) if sh in('W0','Bm') else 13.6; rick['root'].location=(2.6 if sh not in('W0','Bm') else 1.35,ry if sh in('W0','Bm') else 13.6,0); rick['root'].rotation_euler=(0,0,0); rick2['root'].location=(-2.75,21.5,0); rick2['root'].rotation_euler=(0,0,0)
    for w in rick['wheels']: w.rotation_euler=(-ry/.23,0,0)
    busO.location=(14-3.2*(t%9),48,0); busO.rotation_euler=(0,0,R(-90)); catO.location=(-3.3,2.35,.14); catO.rotation_euler=(0,0,R(-25+8*nz(t,3)))
    # ----- where everybody looks (previous frame independent: heads are posed twice)
    ce=CP+Ve((.10,-.12,1.18)); be=BP+Ve((0,-.06,1.60)); se=(TP+Ve((0,0,1.66))) if on_foot else STOP+Ve((-.05,.15,1.50))
    # ----- Chacha
    fc,j=facefor(C,'chacha',CE,t,4); hz=.56+.10-C.J['hips'][2]; p=CA.at(t); p=dict(p); p['hip']=np.array((0,.02,hz)); cyaw=44; hands={}
    sip=0
    for x0,x1 in((CUT['W0']+.2,1.6),(CUT['Bs'],1.4),(CUT['WD'],1.2),(CUT['TK'],1.1),(CUT['T3']+.2,1.4),(CUT['GV']+.3,1.5),(CUT['Bh'],1.5)): sip=max(sip,sm(t,x0,x0+.45)*(1-sm(t,x0+x1-.4,x0+x1)))
    clook=be if t<CUT['WA'] or sh in('Bh',) else se
    if sh in('Cc3',) and t<a['c3']+.8: clook=Ve((-3.0,.4,5))
    if sh=='Cl': clook=Ve((-1.4,-1.5,1.9)) if not(ON+.1<t<ON+.7 or OFF2+.05<t<OFF2+.5) else Ve((-3.4,1.5,3.4))
    if sh=='Ce': clook=se if u0<.5 else CP+Ve((.4,-.6,.6))
    if sh=='Cx': clook=se
    if sh=='Cw': clook=khata.matrix_world.translation if not(E_('c10')-2.8<t<E_('c10')-2.0) else se
    if sh=='Cc3' and t>=a['c3']+.8: clook=be
    if sh=='Cc3' or sh=='Cl': cyaw=26
    cf={'.L':dict(p=(.15,-.42,0),yaw=8,kneeout=.4),'.R':dict(p=(-.17,-.36,0),yaw=-14,kneeout=.4)}; ca=(C,p,t,(CP.x,CP.y,0),cyaw,fc,j,4,clook,cf); apply(*ca)
    if sip>0:
        m0=C.palm('.R').translation; mo=C.headM@Ve(C.mouth); R3=C.root.to_3x3(); tg=mo+R3@Ve((-.05,-.075,-.04)); apply(*ca,hands={'.R':dict(p=tuple(m0.lerp(tg,ez(sip))),d=tuple(R3@Ve((.60,-.55,.35))),n=tuple(R3@Ve((.45,.75,.25))),pole=tuple(R3@Ve((-.8,.1,-.9))))})
    writing=sh in('Cw','KH'); place(cup,tiltcup(cup,C,'.R',-28*sip) if not writing else Mx.Translation((-3.72,4.6,.58)))
    # ----- Bilal
    fc,j=facefor(B,'bilal',BE,t,1); bp=BA.at(t); atear=t<Q.HANG+.05; yaw=YAWB.get(sh,52 if t>=CUT['WA'] else 10); look=None
    if sh in('Bs','Cc2') or (sh=='Bm' and t>E_('b1')): look=ce
    elif sh=='WA': look=Ve((.4,pos.y,1.4)) if t<arr else se
    elif sh in('Bc2','Bc3') and t<Q.HANG: look=se if (t>E_('b4')-.7 and sh=='Bc2') or sh=='Bc3' and t<a['b5'] else None
    elif t>=CUT['WA']: look=se
    if sh=='T3' and CUT['T3']+.4<t<E_('s6')-.5: look=Ve((-3.6,2.6,6.6))
    if sh in('M3','Cd'): look=ce; yaw=20
    if sh=='Bf': look=None
    if sh=='GV' and Q.GIVE-.5<t<Q.GIVE+.4: look=Ve(MEET)
    if sh in('Cl','Cx'): look=None
    if sh=='W4': yaw=46
    if sh=='Bh': yaw=34
    eb=(3*sin(t*1.1),1.5*sin(t*.8)-2) if look is None else (0,0); ar=dict(t=t,root=tuple(BP),yaw=yaw,face=fc,j=j,seed=1,look=look,eye=eb); apply(B,bp,**ar)
    if atear: apply(B,bp,**ar,hands={'.R':ear(B,'.R')})
    # ----- Shani
    fc,j=facefor(T,'shani',SE,t,2); Tv=t>=Q.BIKE-.02; T.hide(not Tv); T.mode(t<LATE); be2=eyes(B)
    if Tv and not on_foot:
        ft={}; hd={}; lk=be2; ta=ez((t-Q.TAKE)/.5)
        if t>arr-.25: w=sm(t,arr-.25,arr+.1); ft['.L']=dict(p=(pos.x+mix(.24,.34,w),pos.y+mix(.10,.02,w),mix(.26,0,w)),yaw=16,world=True,kneeout=.45,pitch=0)
        tl=sm(t,arr+.05,arr+.45); p=dict(waist=(14-10*tl,0,-8*tl),chest=(6-4*tl,0,-14*tl),neck=(-6,0,-8*tl),head=(-8+6*tl,3*tl,-20*tl),hiprot=(-8,0,0)); RT=Mx.LocRotScale(br.location,br.rotation_euler,None); R3=RT.to_3x3(); mt=Ve(MEET); G0=RT@Ve((-.33,-.27,1.06))
        ask=sm(t,a['s1']+.15,a['s1']+.55)
        if ask>0 and t<=Q.TAKE+.02:
            hd['.R']=dict(p=tuple(G0.lerp(mt+Ve((.05,-.01,-.045)),ask)),d=tuple(Ve((-.2,-.92,-.3)).lerp(Ve((-.92,-.25,.12)),ask)),n=tuple(Ve((0,-.2,-1)).lerp(Ve((.05,-.1,1)),ask) if ask>.5 else Ve((-.5,-.8,-.5+ask))),pole=(-.3,.8,-.7)); p['cR']=tuple(mix(1.0,f_,ask) for f_ in FLAT)
        if t>Q.TAKE+.02:
            u=sm(t,Q.TAKE+.02,Q.TAKE+.6); pv=RT@Ve((-.20,-.20,1.30)); p['cR']=FLAT; dn=1 if t>=CUT['Sl'] else 0
            hd['.R']=dict(p=tuple(mt.lerp(pv,u)),d=tuple(Ve((-.92,-.25,.12)).lerp(R3@Ve(VIEW['d']),u)),n=tuple(Ve((.05,-.1,1)).lerp(R3@Ve(VIEW['n']),u)),pole=(-.7,.5,-1))
            lk=pv+Ve((0,0,.02)); p['head']=(mix(-2,13,dn),2,mix(-20,-4,dn)); p['chest']=(4,0,mix(-14,-4,dn)); p['neck']=(0,0,mix(-8,-2,dn))
            if sh=='Ss':
                up=sm(t,E_('s2')+.10,E_('s2')+.55); p['head']=(mix(12,1,up),3*up,mix(-4,-24,up)); lk=be2 if t>E_('s2')+.05 else lk
            if sh in('Sq','Sr','St','Bd','Be','Bf'): p['head']=(1,0 if sh!='Sr' else 7,-22); lk=be2; p['chest']=(4,0,-12)
            if sh=='T3':
                up=sm(t,CUT['T3']+.35,CUT['T3']+.95)*(1-sm(t,E_('s6')-.5,E_('s6')-.05)); p['head']=(-2-22*up,0,-20); p['neck']=(-2-7*up,0,-8); lk=Ve((-3.6,2.6,6.6)) if up>.3 else be2
            if sh in('St','M3','Cd'): lk=ce; p['head']=(3,0,-26); p['neck']=(0,0,-12)
            if sh=='M3' and t>E_('c5')+.1: lk=CP+Ve((.35,-.35,1.0)); p['head']=(9,0,-26)
        ride(T,b,t,ft,p,fc,lk,j,2,hd)
    elif Tv:
        root=TP.copy(); yaw=TY; p=SA.at(t); lk=be2; talk=Q.PICK+.15<t<E_('s9')+.35; hh={}
        if sh in('P2',) or (sh=='Su' and t<Q.PICK+.1): lk=phone.matrix_world.translation
        elif sh in('Su','Sv'): lk=Ve((-1.2,-1.2,1.35)) if not(a['s8']-.05<t<a['s8']+.6) else be2
        if sh=='Sv' and t>E_('s9')+.3: lk=Ve((-.9,-.6,.75)) if t<a['s10']+1.5 else phone.matrix_world.translation
        if sh=='GV' and Q.GIVE-.5<t<Q.GIVE+.2: lk=Ve(MEET)
        if sh=='W3': lk=ce; yaw=-66
        if sh=='Cx': lk=ce
        if sh=='W4': kk=sm(t,Q.TURN,Q.TURN+.4)*(1-sm(t,a['s13']+1.9,a['s13']+2.3)); yaw=mix(-50,95,kk); lk=PARK+Ve((0,.2,.5)) if kk>.5 else be2
        if sh=='Bh': yaw=-56
        if sh=='Sn': yaw=-14; lk=Ve((-.9,-2.5,1.7)) if t<a['s14']+1.0 else None
        aa=dict(t=t,root=tuple(root),yaw=yaw,face=fc,j=j,seed=2,look=lk); apply(T,p,**aa)
        if talk: w=sm(t,Q.PICK+.15,Q.PICK+.55)*(1-sm(t,E_('s9')+.02,E_('s9')+.35)); e=ear(T,'.L'); c0=T.palm('.L'); hh['.L']=e if w>=.999 else {**e,'p':tuple(c0.translation.lerp(Ve(e['p']),w)),'d':tuple(c0.to_3x3().col[2].lerp(Ve(e['d']),w)),'n':tuple(c0.to_3x3().col[1].lerp(Ve(e['n']),w))}
        if sh=='Sn': hh['.R']=ear(T,'.R')
        if hh: apply(T,p,**aa,hands=hh)
        T_w=w if talk else 0
    if gone and k<9: X['chotu'].hide(False); ride(X['chotu'],b,t,None,dict(head=(-6,0,0) if k>.2 else (0,0,-38)),EMO['happy'],None,0,6)
    if gone and k>=9: X['chotu'].hide(True)
    # ----- things in hands
    if atear: phone.matrix_world=hold(B,'.R',14,(.004,.019,.030)); sc='talk'
    elif t<Q.TAKE: phone.matrix_world=hold(B,'.R',62); sc='low'
    elif not on_foot: phone.matrix_world=hold(T,'.R',62); sc='low'
    elif t<Q.GIVE: q0=hold(T,'.L',62); q1=hold(T,'.L',14,(.004,.019,.030)); phone.matrix_world=q0.lerp(q1,T_w); sc='call' if t<Q.PICK else 'talk' if t<E_('s9')+.1 else 'low'
    else: phone.matrix_world=hold(B,'.R',62); sc='low'
    for n,o in SCR.items(): o.hide_render=n!=sc
    phL.data.energy=(.42 if lit==0 else .15)*(.05 if atear or (on_foot and Q.PICK<t<E_('s9')+.3) else 1); 
    old.matrix_world=hold(T,'.R',14,(.004,.024,.025)) if sh=='Sn' else Mx.Translation((0,0,-5))
    show2=Q.CUP-.2<t<LATE; place(cup2,tiltcup(cup2,C,'.L') if show2 else Mx.Translation((0,0,-5)))
    if sh=='Cw': m=C.palm('.L'); y=m.to_3x3().col[1]; z=(C.root.to_3x3()@Ve((0,-.35,0))).normalized(); z=(z-y*z.dot(y)).normalized(); khata.matrix_world=Mx.Translation(m.translation+y*.028+z*.03)@Mx((z.cross(y)*-1,-z,y)).transposed().to_4x4() if False else Mx.Translation(m.translation+y*.046)@Mx(((-z).cross(y),-z,y)).transposed().to_4x4(); writepen(t,ca)
    elif sh=='KH': khata.matrix_world=Mx.Translation((-2.6,2.7,.78)); v=min(1,u0/1.5); pen.matrix_world=Mx.Translation((-2.6+.030-.095*v+.004*sin(t*23),2.7-.075+.003*sin(t*19),.792))@Mx.Rotation(R(48),4,'Y')@Mx.Rotation(R(40),4,'X')
    else: khata.matrix_world=pen.matrix_world=Mx.Translation((0,0,-5))
    KH['khata1'].hide_render=sh=='KH'; KH['khata2'].hide_render=sh!='KH'
    ball.hide_render=True; bat.hide_render=True
    on_=0
    for o,an,sp,vz,dl in sparks:
        q=[t-x-dl*.6 for x in(OFF1-.30,OFF1+.36,ON+.1,OFF2+.3) if 0<=t-x-dl*.6<.75]; o.hide_render=not q
        if q: kk=q[-1]; o.location=(-3.8+cos(an)*sp*kk*.8,.9+sin(an)*sp*kk*.8,5.7+vz*kk*.8-4.9*kk*kk); o.scale=(1-kk,)*3
    spL.data.energy=0; spL.hide_render=True
    for i,o in enumerate(steam): u=((t*.45+i/7)%1); o.hide_render=sh not in('W0','WD','Cc','Cc2','Cd'); o.location=(-4.2+.10*sin(t*1.3+i*2)*u*2,3.0+.08*sin(t+i),1.38+.85*u); o.scale=(.4+1.3*u,.4+1.3*u,.6+1.5*u)
    # ----- cameras: mostly locked off like the reference; every angle stays on the -Y side
    hh_=Ve((.004*nz(t*1.2,11),0,.004*nz(t*1.4,17))); eb,ec=eyes(B),eyes(C); es=eyes(T) if Tv else eb; dark=power(t,3)<=0; kE=0;kP=(0,0,0);kT=eb;rE=0;rP=(0,0,9);wE=0
    def cu(e,side,dist,mm,dz=0.,aim=-.05,fs=2.4,ax=0.,push=0.):
        nonlocal kE,kP,kT,rE,rP,wE
        q=e+Ve((side,-dist+push*U,dz)); lens(q+hh_,e+Ve((ax,0,aim)),mm,fs,e); kT=e; kP=e+Ve((1.1 if side>=0 else -1.1,-1.2,.75)); kE=9; rP=e+Ve((-1.0 if side>=0 else 1.0,1.1,.55)); rE=9; wE=11
    if sh in('W0','WD'): lens(Ve((-1.05,-1.75+.10*U,1.35))+hh_,(-1.95,3.0,1.58),31,7,BP+Ve((0,0,1.4))); kE=16; kP=(-.6,-.8,2.8); kT=(-1.7,3,1.2); wE=26
    elif sh=='Bm': lens(eb+Ve((.42,-2.05,-.06))+hh_,eb+Ve((-.30,0,-.22)),40,3.2,eb); kE=10; kP=eb+Ve((1.2,-1.3,.8)); wE=18
    elif sh in('Cc','Cc2'): cu(ec,.52,1.45,60,.02,-.10)
    elif sh=='Bs': cu(eb,-.55,1.40,56,.0,-.12)
    elif sh=='BD': lens(Ve((-3.30,-.95,2.80)),(-3.62,.70,2.97),35,6); kT=(-3.62,.7,2.95); kE=5; kP=(-2.7,-.9,3.6); wE=12; 
    elif sh=='Cc3': cu(ec,.18,1.25,66,-.02,-.07)
    elif sh=='Bc': cu(eb,.30,1.30,60,.0,-.09)
    elif sh=='WA': lens(Ve((-1.75,.35,1.50))+hh_,Ve((mix(-.35,-.62,sm(t,arr-.6,arr)),3.2,mix(1.18,1.22,U))),33,4,(-.1,2.9,1.3)); kE=17; kP=(-1.0,.6,2.5); kT=(-.4,2.9,1.3); rE=8; rP=(1.4,4.4,2.4)
    elif sh in('Bc2','Bc3'): cu(eb,.46,1.38,58,.0,-.09)
    elif sh in('Sm','Sq','Sr'): cu(es,-.42,[1.42,1.36,1.18][('Sm','Sq','Sr').index(sh)],60,.02,-.08)
    elif sh in('TK','GV'): lens(Ve((-.78,.30,1.42))+hh_,(-.78 if sh=='TK' else -.82,2.7,1.32),31,4,MEET); kE=16; kP=(-.9,.4,2.5); kT=(-.8,2.7,1.3); rE=8; rP=(1.2,4.2,2.2)
    elif sh in('Sl','Ss'): cu(es,-.36,1.40,58,.0,-.11,push=.10)
    elif sh in('PH','P2'): m=phone.matrix_world; c_=m.translation; n_=m.to_3x3().col[1]; up=m.to_3x3().col[2]; ps=c_+n_*(.29-.02*U); lens(ps,c_,33,5,c_); f_=(c_-ps).normalized(); r_=f_.cross(up).normalized(); cam.rotation_euler=Mx((r_,r_.cross(f_),-f_)).transposed().to_euler(); kE=5; kT=c_; kP=c_+Ve((-.6,-1.3,.9))
    elif sh in('Bd','Be','Bf'): cu(eb,.40,[1.38,1.34,1.12][('Bd','Be','Bf').index(sh)],58,.0,-.08)
    elif sh=='T3': lens(Ve((-1.05,-1.30,1.42))+hh_*.5,(-1.18,3.0,1.62),29,6,(-.8,2.8,1.4)); kE=22; kP=(-1.2,-.4,3.0); kT=(-1.2,3,1.2); rE=10; rP=(1.4,4.6,2.6)
    elif sh=='Cd': cu(ec,.34,1.30,60,.0,-.09,push=.08)
    elif sh=='St': cu(es,-.50,1.42,58,.0,-.09)
    elif sh=='M3': lens(Ve((-1.28,-1.00,1.36))+hh_*.5,(-1.27,3.0,1.24),29,6,CP+Ve((0,0,1.1))); kE=21; kP=(-1.2,0,2.9); kT=(-1.2,3,1.2); rE=10; rP=(1.4,4.6,2.6)
    elif sh=='Su': cu(es,-.34,1.32,60,.0,-.08)
    elif sh=='Sv': cu(es,-.30,1.36,60,.0,-.07,push=.30)
    elif sh=='Bg': cu(eb,.44,1.30,60,.0,-.08)
    elif sh=='Ce': cu(ec,.40,1.30,60,.0,-.08)
    elif sh=='W3': lens(Ve((-1.02,-1.05,1.55))+hh_*.5,(-1.02,3.4,1.30),29,7,(-.9,2.9,1.4)); kE=22; kP=(-1.1,-.2,3.0); kT=(-1.1,3,1.2); rE=10; rP=(1.4,4.6,2.6)
    elif sh=='Cx': cu(ec,.16,.92,68,.0,-.045)
    elif sh=='W4': lens(Ve((-.55,-.15,1.50))+hh_,(-.42,3.2,1.42),33,5,TP+Ve((0,0,1.5))); kE=18; kP=(-.8,.1,2.7); kT=(-.4,2.7,1.4); rE=9; rP=(1.6,4.2,2.4)
    elif sh=='Bh': cu(eb,.34,1.22,60,.0,-.08,push=.10)
    elif sh=='Cl': cu(ec,.12,1.12,60,-.02,-.05)
    elif sh=='Sn': cu(es,-.12,1.55,52,.0,-.16)
    elif sh=='Cw': cu(ec,.62,1.55,46,.22,-.24)
    else: lens((-2.6,2.655,1.27),(-2.6,2.70,.79),44,8); cam.rotation_euler=(R(5),0,0); kE=6; kT=(-2.6,2.7,.8); kP=(-2.1,1.9,1.7)
    area(key,kP,kT,kE*(1.75 if dark else .35)); area(rim,rP,kT,rE*(1 if dark else .5)); area(warm,kP,kT,wE*(0 if dark else 1)*power(t,3) if wE else 0)
    SC.view_settings.exposure=.80 if dark else .30
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); SC.collection.objects.link(cam); SC.camera=cam; cam.data.sensor_fit='VERTICAL'; cam.data.sensor_height=36*16/9*.62; cam.data.clip_start=.02
cam.data.sensor_height=43
SC.render.engine='CYCLES'; c=SC.cycles; c.samples=SPP; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.use_adaptive_sampling=False; c.max_bounces=3; c.diffuse_bounces=2; c.glossy_bounces=2; c.transmission_bounces=0; c.transparent_max_bounces=6; c.sample_clamp_indirect=3; c.sample_clamp_direct=12; c.caustics_reflective=c.caustics_refractive=False
SC.render.use_persistent_data=True; SC.render.resolution_x=W; SC.render.resolution_y=W*16//9; SC.render.image_settings.file_format='PNG'; SC.view_settings.view_transform='AgX'; SC.view_settings.look='AgX - Medium High Contrast'; SC.render.use_motion_blur=False
for s in(B,T,C,*X.values()): s.pose()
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
