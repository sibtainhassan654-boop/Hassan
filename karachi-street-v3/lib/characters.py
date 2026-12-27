"""Permanent cast. Each function returns a posed-ready Puppet; same seed and targets = same face in every episode."""
import bpy,bmesh,numpy as np
from math import sin,cos,pi
from mathutils import Vector as Ve,Matrix as Mx
import puppet as P
from puppet import mat,cloth,obj,sm,tube,Puppet,ORDER,BI,compact
def box(c,s,m,bev=0,rot=None):
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1); me=bpy.data.meshes.new('b'); bm.to_mesh(me); bm.free(); o=bpy.data.objects.new('b',me); P.col().objects.link(o); me.materials.append(m)
    M=Mx.LocRotScale(Ve(c),rot.to_quaternion() if rot else None,None); me.transform(Mx.Diagonal((*s,1))); o.matrix_world=M
    if bev: b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=3; me.shade_smooth()
    return o
# ---- fold functions: displacement in metres along the normal
def folds_top(amp=1.,hem=True):
    def f(p,n,s,W):
        q=s.sc; arm=W[:,[BI['uarm.L'],BI['uarm.R'],BI['farm.L'],BI['farm.R']]].sum(1); d=np.zeros(len(p))
        for sd in('.L','.R'):
            a,b,c=[np.array(s.J[k+sd]) for k in('uarm','farm','hand')]; u=(b-a)/np.linalg.norm(b-a); t=(p-a)@u; el=np.linalg.norm(b-a); m=(p[:,0]*(1 if sd=='.L' else -1)>.12)*arm
            d+=m*.0032*np.sin(t*150+3*np.sin(p[:,1]*45)+2*np.sin(p[:,2]*30))*np.exp(-((t-el)/.09)**2); d+=m*.0016*np.sin(t*95+2*np.sin(p[:,1]*30+1))
        th=np.arctan2(p[:,0],-p[:,1]); z=(s.J['hips'][2]+.06-p[:,2])/.5; dn=np.clip(z,0,1)
        if hem: d+=(1-arm)*dn**1.1*(.010*np.sin(th*7+1.3)+.007*np.sin(th*12+2+p[:,2]*3)+.004*np.sin(th*19))
        w=np.exp(-((p[:,2]-s.J['waist'][2])/.07)**2); d+=(1-arm)*w*.0028*np.sin(p[:,2]*170+2.5*np.sin(th*3)+th*2)
        d+=(1-arm)*.0022*np.sin(p[:,2]*40+p[:,0]*55*np.sign(p[:,0]))*np.clip((p[:,2]-s.J['waist'][2])/.3,0,1)
        return d*amp
    return f
def folds_leg(amp=1.,baggy=True):
    def f(p,n,s,W):
        kz=s.J['shin.L'][2]; az=s.J['foot.L'][2]; x=np.abs(p[:,0])-s.J['shin.L'][0]; th=np.arctan2(x,-p[:,1]); d=.0045*np.sin(p[:,2]*95+2*np.sin(th*2)+th)*np.exp(-((p[:,2]-kz)/.10)**2)+.006*np.sin(p[:,2]*105+1.8*np.sin(th*2+.6))*np.exp(-((p[:,2]-az-.06)/.10)**2)
        if baggy: d+=.005*np.sin(th*5+p[:,2]*6)*np.clip((p[:,2]-az)/.25,0,1)
        else: d+=.004*np.sin(p[:,2]*80+4*x/.05)*np.exp(-((p[:,2]-s.J['thigh.L'][2]+.03)/.07)**2)
        return d*amp
    return f
def w_skirt(p,W,s):
    """below the hips the kameez follows the average of both thighs, softly"""
    z0=s.J['thigh.L'][2]+.02; dn=np.clip((z0-p[:,2])/.42,0,1); arm=W[:,[BI[b] for b in ORDER if b.startswith(('uarm','farm','hand','finger','clav'))]].sum(1); k=np.where(arm>.4,0,np.clip((z0+.12-p[:,2])/.12,0,1))
    N=np.zeros_like(W); side=np.clip(p[:,0]/.11*.5+.5,0,1); t=.97*np.clip(dn*1.9,0,1)**.7; N[:,BI['thigh.L']]=t*side; N[:,BI['thigh.R']]=t*(1-side); N[:,BI['hips']]=1-t
    k=k[:,None]; return W*(1-k)+N*k
def collar(s,m,r=1.04,h=.03,open_=.42,base=-.016):
    """ban collar that opens at the front"""
    nz=s.J['neck'][2]+base; V=s.V[:13380]; b=V[(np.abs(V[:,2]-nz-.03)<.012)&(np.abs(V[:,0])<.14)&(V[:,1]<.2)]; b=b[np.abs(b[:,0])<np.percentile(np.abs(b[:,0]),88)]; cx=0; cy=(b[:,1].min()+b[:,1].max())/2; rx=np.abs(b[:,0]).max()*r; ry=np.ptp(b[:,1])/2*r
    v=[];f=[]; n=44
    for i in range(n+1):
        a=open_/2+(2*pi-open_)*i/n; dx,dy=sin(a),-cos(a); slope=.018*cos(a)
        for k,(rr,z) in enumerate(((1.13,-.006),(1.03,h),(.985,h),(1.05,-.01))): v.append((cx+dx*rx*rr,cy+dy*ry*rr,nz+z+.018-slope-.022*max(0,cos(a))**2))
    for i in range(n):
        for k in range(4): a=i*4+k; b_=i*4+(k+1)%4; f.append((a,b_,b_+4,a+4))
    f+= [(0,1,2,3),(n*4+3,n*4+2,n*4+1,n*4)]; o=obj(s.name+'_collar',v,f,m); s.bind(o,s.xferW(np.array(v))); b=o.modifiers.new('b','SUBSURF'); b.levels=0;b.render_levels=1; return o
def placket(s,g,m,mb,x0=.0,top=.0,bot=.26,w=.017,n=4):
    """front strip + buttons, laid on the garment surface"""
    from mathutils.bvhtree import BVHTree
    me=g.data; t=BVHTree.FromPolygons([v.co for v in me.vertices],[p.vertices for p in me.polygons]); z1=s.J['neck'][2]+top; vs=[];f=[]; N=26
    def y(x,z): h=t.ray_cast(Ve((x,-1,z)),Ve((0,1,0)),2); return h[0].y if h[0] else None
    rows=[]
    for i in range(N+1):
        z=z1-bot*i/N; r=[y(x0+k*w,z) for k in(-1,0,1)]
        if None in r: continue
        b=len(vs); vs+=[(x0-w,r[0]-.0022,z),(x0,r[1]-.0045,z),(x0+w,r[2]-.0022,z)]; rows.append(b)
    for a,b in zip(rows,rows[1:]): f+=[(a,b,b+1,a+1),(a+1,b+1,b+2,a+2)]
    o=obj(s.name+'_placket',vs,f,m); s.bind(o,s.xferW(np.array(vs)))
    for i in range(n):
        z=z1-bot*(.1+.24*i); yy=y(x0,z)
        if yy: q,fq=tube([(x0,yy-.003,z),(x0,yy-.0075,z)],[.0062,.0055],12); oo=obj(s.name+'_btn',q,fq,mb); s.bind(oo,s.xferW(q))
def shoes(s,kind='chappal',m=None,m2=None):
    for q in('.L','.R'):
        sg=1 if q=='.L' else -1; idx=np.nonzero(s.bones('foot'+q,'toe'+q)&(np.arange(len(s.V))<13380))[0]; V=s.V[idx]; low=V[V[:,2]<s.c.get('sole',.018)+.03]; c=low.mean(0); y0,y1=low[:,1].min()-.008,low[:,1].max()+.008; ys=np.linspace(y0,y1,15); L=[];
        for y in ys:
            b=low[np.abs(low[:,1]-y)<.022]; a0,a1=(b[:,0].min(),b[:,0].max()); e=min(1,min(y-y0,y1-y)/.03+.45); m_=(a0+a1)/2; L.append((m_-(m_-a0+.006)*e,m_+(a1-m_+.006)*e,y))
        ring=[(a,y) for a,b,y in L]+[(b,y) for a,b,y in L[::-1]]; n=len(ring); so=s.c.get('sole',.018); hh=so+(.012 if kind!='chappal' else .001); v=[(x,y,z) for z in(.0,hh) for x,y in ring]; f=[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]+[tuple(range(n))[::-1],tuple(range(n,2*n))]
        o=obj(s.name+'_sole'+q,v,f,m2 or mat('sole',(.09,.06,.04),.8)); bv=o.modifiers.new('b','BEVEL'); bv.width=.004; bv.segments=2; s.bind(o,s.xferW(np.array(v),idx))
        z=s.V[:,2]; y=s.V[:,1]; inq=s.bones('foot'+q,'toe'+q,'shin'+q); 
        if kind=='chappal':   # Peshawari-style crossed straps + heel strap
            yy0,yy1=y0,y1; ln=yy1-yy0; u=(y-yy0)/ln; mask=inq&((np.abs(u-.30)<.115)|((np.abs(u-.62)<.05)&(z>so+.03)))&(z>so+.002)
            s.shell('strap'+q,mask,m or mat('leather',(.16,.06,.025),.42,coat=.2),.0045,thick=.003,keys=False)
        else:
            mask=inq&(z<s.J['foot'+q][2]+.015); s.shell('shoe'+q,mask,m or mat('canvas',(.75,.73,.68),.7),lambda p,n:np.full(len(p),.0085),thick=.004,keys=False)
is_torso=lambda V,s: ~(s.bones('thigh','shin','foot','toe','hand','finger','head'))&(V[:,2]>s.J['thigh.L'][2]-.02)&(V[:,2]<s.J['neck'][2]+.028)
def sleeve(frac):
    """keep the forearm only down to a fraction of its length"""
    def f(V,s):
        ok=is_torso(V,s)
        for q in('.L','.R'):
            a,b=np.array(s.J['farm'+q]),np.array(s.J['hand'+q]); a0=np.array(s.J['uarm'+q]); d=b-a; t=((V-a)@d)/(d@d); fa=s.bones('farm'+q); ok&=~(fa&(t>frac)); 
            if frac<0: d2=a-a0; t2=((V-a0)@d2)/(d2@d2); ok&=~((s.bones('uarm'+q)&(t2>1+frac))|fa)
        return ok
    return f
def off_top(base,slv,belly=0):
    def f(V):
        x=np.abs(V[:,0]); return base+(slv-base)*sm(x,.17,.30)*1.0
    return f
def shalwar(s,m,base=.02,bag=.045,cuff=.012,vox=.009):
    def off(V):
        kz=s.J['shin.L'][2]; az=s.J['foot.L'][2]; hz=s.J['thigh.L'][2]; u=np.clip((V[:,2]-az)/(hz-az),0,1); b=cuff+(bag-cuff)*np.sin(np.clip(u*1.35,0,1)*pi*.5)**1.2; return b*(1-sm(V[:,2],kz+.02,kz+.12))+.004*sm(V[:,2],kz+.02,kz+.12)
    return s.garment('shalwar',lambda V,q:q.bones('hips','thigh','shin')&(V[:,2]<q.J['thigh.L'][2]-.22*q.sc)&(V[:,2]>q.J['foot.L'][2]+.015),m,off,vox=vox,fold=folds_leg())
def jeans(s,m,vox=.008):
    return s.garment('jeans',lambda V,q:q.bones('hips','thigh','shin','waist')&(V[:,2]<q.J['hips'][2]+.045)&(V[:,2]>q.J['foot.L'][2]-.005),m,lambda V:np.full(len(V),.0095)+.006*np.clip((s.J['shin.L'][2]-V[:,2])/.4,0,1),vox=vox,fold=folds_leg(.8,False),smooth=4)
def kameez(s,m,off=.013,slv=.017,frac=.9,length=.30,flare=.075,vox=.0085,fold=1.):
    return s.garment('kameez',sleeve(frac),m,off_top(off,slv),vox=vox,skirt=(s.J['hips'][2]+.10,s.J['shin.L'][2]+.02+(.30-length),flare),fold=folds_top(fold),weight=w_skirt)
EYE={'*eyes/@-eye-scale-incr':2.0}
def hero():
    s=Puppet('Bilal',dict(seed=11,hairline=.98,height=1.72,headk=1.62,skin=(.47,.262,.152),stubble=.22,brow=1.15,tache=0,blush=.55,weight={'averageweight':.8,'minweight':.2},targets={**EYE,'head/head-oval':.45,'head/head-fat-incr':.12,'nose/nose-scale-horiz-incr':.15,'nose/nose-hump-incr':.22,'nose/nose-volume-incr':.25,'chin/chin-width-decr':.35,'mouth/mouth-scale-horiz-incr':.35,'mouth/mouth-lowerlip-volume-incr':.3,'ears/l-ear-scale-incr':.45,'ears/r-ear-scale-incr':.45,'eyebrows/eyebrows-trans-up':.35},race={'caucasian':.55,'african':.1,'asian':.35}))
    teal=cloth('kameez_teal',(.035,.235,.255),(.02,.15,.17)); white=cloth('shalwar_white',(.68,.65,.58),(.5,.47,.41)); g=kameez(s,teal,frac=.42); shalwar(s,white); cm=cloth('trim_teal',(.02,.13,.15)); collar(s,cm); placket(s,g,cm,mat('button',(.75,.68,.5),.3,coat=.6)); shoes(s); s.add_hair('quiff',.052,1100,.0066); return s
def thief():
    s=Puppet('Shani',dict(seed=23,height=1.78,headk=1.56,skin=(.37,.195,.112),stubble=.6,brow=1.5,browz=-.03,tache=1.05,blush=.35,haircol=(.012,.009,.008),weight={'averageweight':.55,'maxweight':.45},muscle={'averagemuscle':.6,'maxmuscle':.4},targets={**EYE,'head/head-square':.45,'head/head-fat-incr':.3,'nose/nose-scale-horiz-incr':.45,'nose/nose-scale-vert-incr':.25,'nose/nose-hump-incr':.5,'chin/chin-width-incr':.4,'chin/chin-prominent-incr':.3,'mouth/mouth-scale-horiz-incr':.3,'eyebrows/eyebrows-trans-down':.25},race={'caucasian':.6,'african':.25,'asian':.15}))
    tee=cloth('tee_black',(.045,.045,.052),(.025,.025,.03)); den=cloth('denim',(.045,.085,.19),(.02,.04,.10)); s.garment('tee',sleeve(-.22),tee,off_top(.013,.02),skirt=(s.J['hips'][2]+.10,s.J['thigh.L'][2]-.02,.012),fold=folds_top(1.,False)); jeans(s,den); shoes(s,'sneaker'); s.add_hair('short',.045,900,.0062)
    thief_gear(s); return s
def thief_gear(s):
    V,N=s.V,s.N; ed=np.linalg.norm(s.eyeJ['.L']-s.eyeJ['.R']); eL=s.eyeJ['.L']; rag=cloth('bandana',(.50,.035,.03),(.33,.02,.02)); hb=s.bones('head','neck')&(np.arange(len(V))<13380)
    ear=np.abs(V[:,0])>np.abs(V[hb&(V[:,2]>eL[2]),0]).max()*.9
    # pulled up over the nose (robber mode) / hanging round the neck (soft mode)
    nzz=s.J['neck'][2]; s.mask=s.wrap('mask',rag,lambda a:eL[2]-ed*(.50+.12*min(1,abs(a)/1.4)-.10*np.exp(-(a/.25)**2)),lambda a:nzz+.03+.045*min(1,abs(a)/1.6)-.035*np.exp(-(a/.5)**2),.009,rows=12,relax=9,wav=lambda a,u:.0022*sin(a*11+u*7)*(1-u)+.0015*sin(u*22+a*3))
    nz=s.J['neck'][2]; v=[];f=[]; n=56;k=10; b=V[:13380][(np.abs(V[:13380,2]-nz-.03)<.015)&(np.abs(V[:13380,0])<.1)]; cy=(b[:,1].min()+b[:,1].max())/2; ry=np.ptp(b[:,1])/2; rx=min(.085,np.abs(b[:,0]).max())
    for i in range(n):
        a=2*pi*i/n
        for j in range(k):
            t=2*pi*j/k; fr=max(0,cos(a)); rr=.017+.0035*sin(a*7)+.012*fr; v.append(((rx*1.12+rr*cos(t))*sin(a),cy-(ry*1.15+.01*fr+rr*cos(t))*cos(a),nz+.028-.045*fr+.012*cos(a)*-1+rr*(1.25+.9*fr)*sin(t)+.0015*sin(a*9+t*2)))
    for i in range(n):
        for j in range(k): f.append((i*k+j,((i+1)%n)*k+j,((i+1)%n)*k+(j+1)%k,i*k+(j+1)%k))
    s.scarf=obj(s.name+'_scarf',v,f,rag); s.bind(s.scarf,s.xferW(np.array(v)))
    # knit cap shell + brim worn backwards
    capm=cloth('cap',(.05,.055,.07),(.03,.03,.04)); s.wrap('cap',capm,lambda a:eL[2]+1.25*ed,lambda a:eL[2]+ed*(.50+.24*cos(a)),.013,rows=6,relax=5,dome=True,thick=.004,bone='head',keys=False)
    cyb=V[hb&(V[:,2]>eL[2]),1].max(); w=1.05*ed; vb=[];fb=[]; nn=18
    for i in range(nn+1):
        a=-1+2*i/nn; x=a*w*1.05; 
        for j in range(5): u=j/4; vb.append((x*(1-.12*u*u),cyb-.022-.03*a*a*1.6+.075*u*math_sqrt(1-a*a*.92),eL[2]+.30*ed-.012*a*a-.02*u))
    for i in range(nn):
        for j in range(4): fb.append((i*5+j,(i+1)*5+j,(i+1)*5+j+1,i*5+j+1))
    br=obj(s.name+'_brim',vb,fb,capm); t=br.modifiers.new('t','SOLIDIFY'); t.thickness=.005; s.bind(br,np.eye(len(ORDER))[np.full(len(vb),BI['head'])]); s.mode(True)
def math_sqrt(x): return max(0,x)**.5
def _mode(s,up): s.mask.hide_render=not up; s.scarf.hide_render=up
Puppet.mode=_mode
# ------------------------------------------------------------------ supporting cast (lighter meshes)
def extra(name,seed,height=1.68,headk=1.5,skin=(.42,.235,.14),age={'young':1},gender='male',top='kameez',c1=(.55,.5,.4),c2=(.55,.5,.42),hair='short',haircol=(.02,.014,.01),hairL=.045,targets=None,weight={'averageweight':1},vox=.013,sub=1,nh=420,**k):
    s=Puppet(name,dict(seed=seed,height=height,headk=headk,skin=skin,age=age,gender=gender,haircol=haircol,weight=weight,subdiv=sub,targets={'*eyes/@-eye-scale-incr':1.7,**(targets or {})},**k)); cn='c%02d_'%seed
    a=cloth(cn+'top',c1); b=cloth(cn+'bot',c2)
    if top=='kameez': g=kameez(s,a,frac=k.get('sleeve',.9),vox=vox,flare=.07); shalwar(s,b,vox=vox*1.05); collar(s,a); shoes(s)
    elif top=='vest': s.garment('vest',lambda V,q:is_torso(V,q)&~q.bones('uarm','farm')&(np.abs(V[:,0])<q.J['uarm.L'][0]*.86),a,.011,vox=vox*.8,fold=folds_top(.8,False)); 
    else: s.garment('tee',sleeve(-.25),a,off_top(.012,.022),vox=vox*.9,skirt=(s.J['hips'][2]+.08,s.J['thigh.L'][2]-.03,.012),fold=folds_top(.9,False)); jeans(s,b,vox=vox); shoes(s,'sneaker' if k.get('sneaker',1) else 'chappal')
    if hair: s.add_hair(hair,hairL,nh,.0095)
    return s
def uncle():
    s=extra('Chacha',31,1.66,1.6,(.44,.255,.16),{'old':.75,'young':.25},c1=(.62,.58,.48),c2=(.6,.56,.47),haircol=(.42,.41,.39),weight={'maxweight':.6,'averageweight':.4},targets={'head/head-round':.5,'nose/nose-scale-vert-incr':.35,'nose/nose-volume-incr':.6},tache=1.35,brow=1.7,beard=0,hairline=1.35,vox=.01)
    cap=cloth('topi',(.72,.7,.64)); eL=s.eyeJ['.L']; ed=np.linalg.norm(eL-s.eyeJ['.R']); s.wrap('topi',cap,lambda a:eL[2]+1.45*ed,lambda a:eL[2]+ed*(.93+.05*cos(a)),.012,rows=5,relax=5,dome=True,bone='head',keys=False)
    w=cloth('waistcoat',(.10,.085,.07)); s.garment('waistcoat',lambda V,q:is_torso(V,q)&~q.bones('uarm','farm')&(np.abs(V[:,0])<q.J['uarm.L'][0]*.95)&(V[:,2]<q.J['neck'][2]-.02),w,.030,vox=.011,skirt=(s.J['hips'][2]+.12,s.J['thigh.L'][2]+.02,.02),fold=folds_top(.6,False),weight=w_skirt); return s
def chaiwala(): return extra('Chotu',41,1.6,1.62,(.40,.215,.125),c1=(.72,.33,.06),c2=(.09,.09,.10),top='tee',hair='messy',hairL=.05,targets={'head/head-triangular':.4,'mouth/mouth-scale-horiz-incr':.5,'ears/l-ear-scale-incr':.8,'ears/r-ear-scale-incr':.8},weight={'minweight':.6,'averageweight':.4},vox=.01,nh=700)
def shopkeeper(): return extra('Dukandar',51,1.7,1.52,(.45,.26,.16),{'young':.6,'old':.4},c1=(.36,.42,.5),c2=(.34,.4,.48),tache=1.1,stubble=.85,weight={'maxweight':.45,'averageweight':.55},vox=.013)
def rickshawala(): return extra('Rickshawala',61,1.68,1.5,(.36,.19,.11),{'young':.55,'old':.45},c1=(.42,.38,.29),c2=(.4,.36,.28),tache=1.2,stubble=.5,vox=.014)
def kid(i): return extra('Bacha%d'%i,70+i,[1.16,1.24,1.08][i%3],1.22,[(.45,.26,.16),(.38,.2,.12),(.5,.29,.18)][i%3],{'child':1},c1=[(.55,.05,.05),(.06,.32,.12),(.7,.55,.08)][i%3],c2=[(.1,.1,.13),(.14,.17,.28),(.2,.16,.1)][i%3],top='tee',hair='messy',hairL=.038,vox=.011,sneaker=0,targets={'*eyes/@-eye-scale-incr':.8},nh=420)
def walker(i):
    P_=[dict(c1=(.5,.42,.3),c2=(.5,.42,.3),tache=1),dict(c1=(.14,.2,.32),c2=(.6,.57,.5)),dict(top='tee',c1=(.55,.53,.5),c2=(.06,.08,.15)),dict(c1=(.2,.27,.18),c2=(.2,.27,.18),stubble=.8)][i%4]; return extra('Rahgeer%d'%i,80+i,1.64+.03*(i%4),1.45,[(.42,.24,.14),(.35,.19,.11),(.47,.28,.17),(.4,.22,.13)][i%4],vox=.016,sub=0,nh=260,**P_)
def ammi():
    s=Puppet('Ammi',dict(seed=91,height=1.6,headk=1.55,skin=(.50,.30,.19),gender='female',age={'young':.45,'old':.55},haircol=(.05,.04,.035),brow=.75,lips=(.42,.12,.11),targets={'*eyes/@-eye-scale-incr':1.6,'head/head-round':.6},weight={'averageweight':.6,'maxweight':.4})); a=cloth('ammi_k',(.45,.12,.22)); kameez(s,a,frac=.9,vox=.011); s.add_hair('side',.05,500,.008)
    d=cloth('dupatta',(.62,.42,.5),(.5,.3,.4)); eL=s.eyeJ['.L']; ed=np.linalg.norm(eL-s.eyeJ['.R']); nz=s.J['neck'][2]; o=s.wrap('dupatta',d,lambda a:eL[2]+1.5*ed,lambda a:nz-.02+(eL[2]+1.02*ed-nz)*(1/(1+np.exp((abs(a)-.95)*14))),.03,rows=18,relax=7,n=72,dome=True,thick=.003,keys=False,wav=lambda a,u:.006*sin(a*7+u*4)*(1-u)+.02*(1-u)); return s
