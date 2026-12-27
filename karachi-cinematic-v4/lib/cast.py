"""V4 recurring cast: photographic CC0 skin on natural-size faces + faceted low-poly clothes."""
from characters import *
import puppet,math
EY={'*eyes/@-eye-scale-incr':.35}; LP=.028
def glasses(s):
    m=mat('frame',(.02,.015,.012),.35,coat=.4); e=s.eyeJ; ed=np.linalg.norm(e['.L']-e['.R']); y=min(e['.L'][1],e['.R'][1])-.42*ed; parts=[]
    def rod(ps,r): v,f=tube(ps,r,6); parts.append((v,f))
    for q,sg in(('.L',1),('.R',-1)):
        c=e[q]; pts=[(c[0]+.40*ed*math.copysign(abs(cos(a))**.7,cos(a)),y+.03*ed*cos(a)**2,c[2]-.08*ed+.30*ed*math.copysign(abs(sin(a))**.7,sin(a))) for a in np.linspace(0,2*pi,25)]; rod(pts,.0022)
        rod([(c[0]+sg*.40*ed,y+.02,c[2]+.02*ed),(sg*np.abs(s.V[(np.abs(s.V[:,2]-c[2])<.02)&(np.arange(len(s.V))<13380),0]).max()*1.0,s.J['head'][1]-.01,c[2]+.03*ed)],.0019)
    rod([(e['.L'][0]-.40*ed,y,e['.L'][2]),(0,y-.004,e['.L'][2]+.04*ed),(e['.R'][0]+.40*ed,y,e['.R'][2])],.0022)
    V=[];F=[];b=0
    for v,f in parts: V.append(v); F+=[[i+b for i in q] for q in f]; b+=len(v)
    V=np.concatenate(V); o=obj(s.name+'_glasses',V,F,m); s.bind(o,np.eye(len(ORDER))[np.full(len(V),BI['head'])]); return o
def chacha():
    s=Puppet('Chacha',dict(photo='chacha',lowpoly=LP,finebrow=1,seed=31,height=1.68,headk=1.34,age={'old':1},haircol=(.62,.60,.56),brow=1.5,tache=.75,beard=.75,hairline=1.5,weight={'maxweight':.5,'averageweight':.5},muscle={'averagemuscle':1},race={'caucasian':.55,'asian':.30,'african':.15},targets={**EY,'head/head-oval':.6,'nose/nose-scale-vert-incr':.5,'nose/nose-hump-incr':.55,'nose/nose-volume-incr':.35,'ears/l-ear-scale-incr':.6,'ears/r-ear-scale-incr':.6}))
    a=cloth('ch_k',(.60,.55,.44)); kameez(s,a,frac=.9,vox=.011,fold=1.6); shalwar(s,a); collar(s,a); shoes(s)
    w=cloth('waistcoat',(.13,.10,.075)); s.garment('waistcoat',lambda V,q:is_torso(V,q)&~q.bones('uarm','farm')&(np.abs(V[:,0])<q.J['uarm.L'][0]*.95)&(V[:,2]<q.J['neck'][2]-.02),w,.040,vox=.011,skirt=(s.J['hips'][2]+.12,s.J['thigh.L'][2]+.02,.02),fold=folds_top(.6,False),weight=w_skirt)
    s.add_hair('short',.028,700,.004); eL=s.eyeJ['.L']; ed=np.linalg.norm(eL-s.eyeJ['.R']); s.wrap('topi',cloth('topi',(.72,.7,.64)),lambda a:eL[2]+1.55*ed,lambda a:eL[2]+ed*(1.0+.05*cos(a)),.010,rows=5,relax=5,dome=True,bone='head',keys=False); glasses(s); return s
def bilal():
    s=Puppet('Bilal',dict(photo='bilal',lowpoly=LP,finebrow=1,seed=11,height=1.74,headk=1.34,hairline=1.1,brow=1.35,race={'caucasian':.6,'asian':.25,'african':.15},weight={'averageweight':.7,'minweight':.3},targets={**EY,'head/head-oval':.5,'nose/nose-hump-incr':.35,'nose/nose-volume-incr':.25,'ears/l-ear-scale-incr':.5,'ears/r-ear-scale-incr':.5}))
    teal=cloth('kameez_teal',(.035,.235,.255)); g=kameez(s,teal,frac=.42,fold=1.6); shalwar(s,cloth('shalwar_white',(.68,.65,.58))); cm=cloth('trim_teal',(.02,.13,.15)); collar(s,cm); placket(s,g,cm,mat('button',(.75,.68,.5),.3,coat=.6)); shoes(s); s.add_hair('side',.036,1500,.0036); return s
def shani():
    s=Puppet('Shani',dict(photo='shani',lowpoly=LP,finebrow=1,seed=23,height=1.80,headk=1.32,brow=1.8,browz=-.03,tache=.7,haircol=(.012,.009,.008),race={'caucasian':.6,'african':.2,'asian':.2},weight={'averageweight':.5,'maxweight':.5},muscle={'averagemuscle':.5,'maxmuscle':.5},targets={**EY,'head/head-square':.5,'nose/nose-scale-horiz-incr':.4,'nose/nose-hump-incr':.5,'chin/chin-width-incr':.4,'chin/chin-prominent-incr':.3}))
    s.garment('tee',sleeve(-.22),cloth('tee_black',(.045,.045,.052)),off_top(.013,.02),skirt=(s.J['hips'][2]+.10,s.J['thigh.L'][2]-.02,.012),fold=folds_top(1.5,False)); jeans(s,cloth('denim',(.045,.085,.19))); shoes(s,'sneaker'); s.add_hair('short',.034,1300,.0036); thief_gear(s); s.mode(False); return s
# ---------- background people: same photographic skin set, own head shapes
def bg(name,photo,seed,**k):
    k.setdefault('targets',{}); k['targets']={**EY,**k['targets']}; k.setdefault('headk',1.30); return extra(name,seed,photo=photo,lowpoly=.05,finebrow=1,sub=0,nh=260,**k)
def chotu(): return bg('Chotu','chotu',41,height=1.60,c1=(.72,.33,.06),c2=(.09,.09,.10),top='tee',hair='short',hairL=.04,weight={'minweight':.6,'averageweight':.4},targets={'head/head-triangular':.4,'ears/l-ear-scale-incr':.6,'ears/r-ear-scale-incr':.6})
def dukandar(): return bg('Dukandar','shani',51,age={'young':.4,'old':.6},c1=(.36,.42,.5),c2=(.34,.4,.48),tache=.9,weight={'maxweight':.5,'averageweight':.5},brow=1.4)
def bacha(i): return bg('Bacha%d'%i,'chotu',70+i,height=[1.16,1.24,1.08][i%3],headk=1.12,age={'child':1},c1=[(.55,.05,.05),(.06,.32,.12),(.7,.55,.08)][i%3],c2=[(.1,.1,.13),(.14,.17,.28),(.2,.16,.1)][i%3],top='tee',hair='short',hairL=.03,sneaker=0,vox=.012)
def raahgeer(i): return bg('Raahgeer%d'%i,['bilal','shani'][i%2],80+i,height=1.66+.03*i,**[dict(c1=(.5,.42,.3),c2=(.5,.42,.3),tache=.8),dict(c1=(.14,.2,.32),c2=(.6,.57,.5))][i%2])
