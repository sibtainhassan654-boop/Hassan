"""Karachi comedy short. Usage: python scene.py OUTDIR WIDTH SAMPLES still t1 t2 ... | python scene.py OUTDIR WIDTH SAMPLES all"""
import bpy, bmesh, sys, os, random, time
from math import sin, cos, pi, radians as R
from mathutils import Vector
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import timeline as Q
from timeline import FPS,DUR,AT,D
OUT,W,SPP,MODE=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]
random.seed(7); T0=time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene; C=S.collection
FONT=bpy.data.fonts.load('/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf')

# ---------- materials ----------
M={}
def mat(name,col,rough=.7,metal=0,emit=0):
    if name in M: return M[name]
    m=bpy.data.materials.new(name); m.use_nodes=True
    b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=rough
    b.inputs['Metallic'].default_value=metal
    b.inputs['Emission Color'].default_value=(*col,1); b.inputs['Emission Strength'].default_value=emit
    if emit: m.cycles.emission_sampling='NONE'
    M[name]=m; return m
_ev={}
def emit(name,v):
    if _ev.get(name)==v: return
    _ev[name]=v
    b=next(n for n in M[name].node_tree.nodes if n.type=='BSDF_PRINCIPLED'); b.inputs['Emission Strength'].default_value=v
# ---------- primitives ----------
def finish(o,m,parent,smooth=False,bevel=0):
    if m: o.data.materials.append(m)
    if smooth: o.data.shade_smooth()
    if bevel:
        b=o.modifiers.new('b','BEVEL'); b.width=bevel; b.segments=3
    if parent: o.parent=parent
    return o
def box(loc,size,m,parent=None,bevel=0,rot=(0,0,0)):
    x,y,z=[s/2 for s in size]
    v=[(a*x,b*y,c*z) for a in(-1,1) for b in(-1,1) for c in(-1,1)]
    f=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    me=bpy.data.meshes.new('box'); me.from_pydata(v,[],f); o=bpy.data.objects.new('box',me); C.objects.link(o)
    o.location=loc; o.rotation_euler=rot; return finish(o,m,parent,False,bevel)
_cache={}
def _mesh(key,build):
    # building meshes with bmesh avoids the slow per-operator scene updates
    if key not in _cache:
        bm=bmesh.new(); build(bm); me=bpy.data.meshes.new(key[0]); bm.to_mesh(me); bm.free(); _cache[key]=me
    return _cache[key].copy()
def _obj(me,loc,rot=(0,0,0)):
    o=bpy.data.objects.new(me.name,me); C.objects.link(o); o.location=loc; o.rotation_euler=rot; return o
def ball(loc,r,m,parent=None,scale=(1,1,1)):
    o=_obj(_mesh(('ball',r),lambda bm:bmesh.ops.create_uvsphere(bm,u_segments=24,v_segments=14,radius=r)),loc)
    o.scale=scale; return finish(o,m,parent,True)
def cone(loc,r1,r2,h,m,parent=None,rot=(0,0,0),bevel=0,n=20):
    o=_obj(_mesh(('cone',r1,r2,h,n),lambda bm:bmesh.ops.create_cone(bm,cap_ends=True,segments=n,radius1=r1,radius2=r2,depth=h)),loc,rot)
    finish(o,m,parent,False,bevel)
    for p in o.data.polygons: p.use_smooth=len(p.vertices)==4
    return o
def tor(loc,r,r2,m,parent=None,rot=(0,0,0)):
    A,B=28,10; v=[((r+r2*cos(2*pi*j/B))*cos(2*pi*i/A),(r+r2*cos(2*pi*j/B))*sin(2*pi*i/A),r2*sin(2*pi*j/B)) for i in range(A) for j in range(B)]
    f=[(i*B+j,((i+1)%A)*B+j,((i+1)%A)*B+(j+1)%B,i*B+(j+1)%B) for i in range(A) for j in range(B)]
    me=bpy.data.meshes.new('tor'); me.from_pydata(v,[],f)
    return finish(_obj(me,loc,rot),m,parent,True)
def empty(loc=(0,0,0),parent=None):
    o=bpy.data.objects.new('e',None); C.objects.link(o); o.location=loc; o.parent=parent; return o
def text(s,loc,size,m,rot,parent=None):
    c=bpy.data.curves.new('t','FONT'); c.body=s; c.font=FONT; c.size=size; c.align_x='CENTER'; c.align_y='CENTER'; c.extrude=.015
    o=bpy.data.objects.new('t',c); C.objects.link(o); o.location=loc; o.rotation_euler=rot; o.data.materials.append(m); o.parent=parent; return o
def wire(a,b,sag,r=.014):
    c=bpy.data.curves.new('w','CURVE'); c.dimensions='3D'; c.bevel_depth=r; sp=c.splines.new('POLY'); n=14; sp.points.add(n-1)
    for i in range(n):
        u=i/(n-1); p=Vector(a).lerp(Vector(b),u); p.z-=sag*4*u*(1-u); sp.points[i].co=(*p,1)
    o=bpy.data.objects.new('w',c); C.objects.link(o); c.materials.append(mat('wire',(.015,.015,.02)))

# ---------- street ----------
asph=mat('asphalt',(.085,.085,.095),.85); conc=mat('conc',(.36,.33,.29)); white=mat('white',(.8,.8,.78)); black=mat('black',(.02,.02,.025),.5)
yel=mat('yellow',(.9,.55,.03)); chrome=mat('chrome',(.7,.7,.72),.25,1); red=mat('red',(.65,.03,.03),.35)
glass=mat('glass',(.03,.05,.08),.15)
mat('win',(1,.62,.25),emit=3); mat('bulb',(1,.75,.4),emit=20); mat('neonR',(1,.08,.06),emit=4); mat('neonG',(.1,1,.35),emit=3); mat('neonY',(1,.6,.05),emit=4)
box((0,0,-.05),(10.4,170,.1),asph)
nt=asph.node_tree; b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
nz=nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=9; rp=nt.nodes.new('ShaderNodeValToRGB')
rp.color_ramp.elements[0].color=(.055,.055,.065,1); rp.color_ramp.elements[1].color=(.15,.14,.14,1)
nt.links.new(nz.outputs[0],rp.inputs[0]); nt.links.new(rp.outputs[0],b.inputs['Base Color'])
for y in range(-60,70,5): box((0,y,.004),(.16,2.2,.012),white)
for sx in(-1,1):
    box((sx*6.6,0,.07),(2.8,170,.14),conc)
    for i,y in enumerate(range(-50,60)): box((sx*5.2,y,.09),(.22,.98,.2),yel if i%2 else black)
cols=[(.72,.5,.3),(.55,.62,.55),(.75,.62,.42),(.45,.55,.65),(.7,.38,.3),(.68,.66,.58)]
def building(sx,y,w,floors,ci):
    d=8; h=3.4+floors*2.7; x=sx*(8+d/2); fx=sx*8
    box((x,y,h/2),(d,w-.25,h),mat(f'b{ci}',cols[ci]))
    trim=mat('trim',(.78,.74,.65))
    n=max(2,int(w//2.6))
    for f in range(floors):
        z=3.4+f*2.7
        box((fx-sx*.45,y,z),(1.0,w-.6,.12),trim)
        box((fx-sx*.92,y,z+.5),(.05,w-.6,.06),black)
        for k in range(int((w-.6)/.35)): box((fx-sx*.92,y-w/2+.4+k*.35,z+.28),(.03,.03,.5),black)
        for k in range(n):
            wy=y-w/2+w*(k+.5)/n
            box((fx-sx*.02,wy,z+1.35),(.1,1.25,1.35),trim)
            box((fx-sx*.06,wy,z+1.35),(.1,1.05,1.15),M['win'] if random.random()<.72 else glass)
            box((fx-sx*.13,wy,z+1.35),(.04,.05,1.15),trim)
            r=random.random()
            if r<.3: box((fx-sx*.3,wy+.95,z+1.6),(.45,.65,.45),white,bevel=.04); 
            elif r<.6:
                for q in range(3): box((fx-sx*.96,wy-.4+q*.42,z+.25),(.03,.34,.55),mat(f'cl{(q+k+f)%5}',[(.8,.1,.15),(.1,.35,.75),(.9,.7,.1),(.1,.55,.3),(.85,.4,.6)][(q+k+f)%5]))
    for k in range(n):
        wy=y-w/2+w*(k+.5)/n
        box((fx-sx*.03,wy,1.35),(.12,w/n-.5,2.3),mat('shutter',(.22,.3,.34),.4,.5))
        for q in range(8): box((fx-sx*.1,wy,.4+q*.27),(.04,w/n-.55,.03),black)
    cone((x-sx*2,y+w*.2,h+.75),.75,.7,1.5,mat('tank',(.08,.22,.5)))
    box((x-sx*3.9,y,h+.25),(.2,w-.3,.5),trim)
for sx in(-1,1):
    y=-52; i=0 if sx<0 else 3
    while y<62:
        w=random.choice([7,8,9,10]); building(sx,y+w/2,w,random.choice([2,3,3,4]),i%6); y+=w; i+=1
# signboards (face the street)
def sign(sx,y,s,bg,fg,w,z=3.0):
    box((sx*7.0,y,z),(.12,w,.8),bg,bevel=.02)
    text(s,(sx*(7.0)-sx*.09,y,z),.52,fg,(R(90),0,R(90) if sx<0 else R(-90)))
    for q in(-1,1): box((sx*7.5,y+q*w*.4,z),(1,.05,.05),black)
def blade(sx,y,s,bg,fg,z=4.6):
    box((sx*6.3,y,z),(1.5,.12,.75),bg,bevel=.02)
    text(s,(sx*6.3,y-.08,z),.36,fg,(R(90),0,0)); text(s,(sx*6.3,y+.08,z),.36,fg,(R(90),0,R(180)))
navy=mat('navy',(.02,.05,.2)); green=mat('green',(.02,.25,.1)); maroon=mat('maroon',(.25,.01,.02))
sign(-1,5,'CHAI DHABA',maroon,M['neonY'],4.2); sign(-1,13,'BURNS BIRYANI',green,M['neonY'],4.6); sign(-1,-4,'MOBILE SHOP',navy,M['neonG'],4.4)
sign(1,6,'BUN KABAB',maroon,M['neonY'],4); sign(1,-6,'PAAN HOUSE',green,M['neonR'],4)
blade(-1,10,'CHAI',maroon,M['neonY']); blade(1,14,'BIRYANI',green,M['neonY']); blade(-1,19,'NIHARI',navy,M['neonR']); blade(1,0,'KABAB',maroon,M['neonY']); blade(-1,-1,'MOBILE',navy,M['neonG']); blade(-1,-9,'PAAN',green,M['neonY']); blade(1,-12,'CHAI',navy,M['neonR'])
# poles, wires, lamps
grey=mat('pole',(.25,.25,.26),.5); lamps=[]
def light(kind,loc,col,e,size=.3,parent=None):
    l=bpy.data.lights.new('l',kind); l.color=col; l.energy=e
    if kind!='SUN': l.shadow_soft_size=size
    o=bpy.data.objects.new('l',l); C.objects.link(o); o.location=loc; o.parent=parent; return o
for i,y in enumerate(range(-46,62,12)):
    for sx in(-1,1):
        cone((sx*5.6,y,3.3),.09,.07,6.6,grey); box((sx*5.6,y,6.2),(1.5,.08,.08),grey)
        box((sx*4.9,y,6.5),(1.5,.07,.07),grey); ball((sx*4.2,y,6.42),.16,M['bulb'],scale=(1.6,.8,.5))
        for k in range(5): wire((sx*(5+k*.3),y,6.25+(k%2)*.1),(sx*(5+k*.3),y+12,6.25+(k%2)*.1),.35+.18*k)
        if -24<y<32: lamps.append((light('POINT',(sx*4.2,y,6.1),(1,.62,.3),260),260))
    for k in range(3): wire((-5.4,y,6.1),(5.4,y+random.uniform(-5,8),6+random.random()*.5),.5+.3*k)
    box((-5.6,y+.2,4.4),(.5,.3,.7),grey,bevel=.03)
    tor((-5.6,y-.1,5.2),.28,.03,black,rot=(R(90),0,0)); tor((-5.55,y-.12,5.1),.33,.025,black,rot=(R(80),0,0))
lamps.append((light('POINT',(-6.2,5,2.7),(1,.6,.25),130),130)); ball((-6.2,5,2.75),.09,M['bulb'])

# ---------- Karachi grime ----------
def grime(m,amt,streak=.25,sc=1.1,col=(.07,.05,.03)):
    """Multiply dirty vertical streaks into a material, in world space."""
    nt=m.node_tree; b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'); base=tuple(b.inputs['Base Color'].default_value)
    tc=nt.nodes.new('ShaderNodeTexCoord'); mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(sc,sc,sc*streak)
    nz=nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Detail'].default_value=5; rp=nt.nodes.new('ShaderNodeValToRGB')
    rp.color_ramp.elements[0].position=.36; rp.color_ramp.elements[1].position=.66
    rp.color_ramp.elements[0].color=base; rp.color_ramp.elements[1].color=(*[x*(1-amt)+y*amt for x,y in zip(base,col)],1)
    nt.links.new(tc.outputs['Object'],mp.inputs[0]); nt.links.new(mp.outputs[0],nz.inputs[0]); nt.links.new(nz.outputs[0],rp.inputs[0]); nt.links.new(rp.outputs[0],b.inputs['Base Color'])
for k in list(M):
    if k in('b0','b1','b2','b3','b4','b5'): grime(M[k],.55)
    if k in('trim','shutter'): grime(M[k],.6)
grime(conc,.8,1,1.6); grime(yel,.6,1,3); grime(white,.45,1,3)
rust=mat('rust',(.22,.09,.03),.9); bagk=mat('bagk',(.02,.02,.025),.25); bagb=mat('bagb',(.1,.3,.6),.3); bagw=mat('bagw',(.7,.7,.66),.35); bagg=mat('bagg',(.12,.4,.2),.3); bagp=mat('bagp',(.75,.25,.4),.3)
card=mat('card',(.42,.27,.13),.9); paper=mat('paper',(.72,.68,.58),.9); peel=mat('peel',(.85,.6,.05),.6); botl=mat('botl',(.15,.5,.35),.15); mud=mat('mud',(.09,.065,.035),.95)
sew=mat('sewage',(.075,.07,.018),.2); foam=mat('foam',(.33,.32,.2),.5)
nt=sew.node_tree; b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'); b.inputs['Specular IOR Level'].default_value=.22; nz=nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=5; bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.12
nt.links.new(nz.outputs[0],bp.inputs['Height']); nt.links.new(bp.outputs[0],b.inputs['Normal'])
U=random.uniform
def blob(x,y,r,m,z=.008,sx=1,sy=1,n=26):
    ph=[U(0,6) for _ in range(3)]; v=[(0,0,0)]
    for i in range(n):
        a=2*pi*i/n; q=r*(1+.16*sin(2*a+ph[0])+.12*sin(3*a+ph[1])+.07*sin(5*a+ph[2])); v.append((q*cos(a)*sx,q*sin(a)*sy,0))
    me=bpy.data.meshes.new('blob'); me.from_pydata(v,[],[(0,1+i,1+(i+1)%n) for i in range(n)]); return finish(_obj(me,(x,y,z)),m,None)
def bag(x,y,z,r):
    m=random.choice([bagk,bagk,bagb,bagw,bagw,bagg,bagp]); o=ball((x,y,z+r*.62),r,m,None,(U(.8,1.15),U(.8,1.15),U(.6,.85))); 
    for v in o.data.vertices: v.co*=1+U(-.07,.07)
    cone((x+U(-.04,.04),y,z+r*1.25),r*.1,r*.34,r*.45,m,None,(U(-.3,.3),U(-.3,.3),0),n=8)
def litter(x,y,z=.012):
    k=random.random()
    if k<.4: box((x,y,z+.02),(U(.1,.24),U(.1,.2),.015),random.choice([paper,bagw,card]),None,0,(U(-.4,.4),U(-.4,.4),U(0,6)))
    elif k<.6: cone((x,y,z+.045),.045,.04,.24,botl,None,(R(90),0,U(0,6)),n=10)
    elif k<.75: cone((x,y,z+.05),.05,.04,.13,random.choice([paper,red]),None,(R(90),0,U(0,6)),n=10)
    elif k<.87:
        for q in range(3): box((x+.05*cos(q*2.1),y+.05*sin(q*2.1),z+.02),(.13,.04,.012),peel,None,0,(0,U(-.3,.3),q*2.1))
    else: ball((x,y,z+.06),U(.06,.1),random.choice([bagw,bagb,bagk]),None,(1.2,1,.6))
def heap(x,y,r,n,z=0):
    blob(x,y,r*1.25,mud,z+.01); ball((x,y,z-.05),r*.8,mud,None,(1,1,.42))
    for i in range(n):
        a=U(0,2*pi); q=r*random.random()**.6; h=.32*r*(1-(q/r)**2); px,py=x+q*cos(a),y+q*sin(a)
        if random.random()<.68: bag(px,py,z+h,U(.13,.27))
        else: box((px,py,z+h+.14),(U(.25,.45),U(.2,.4),U(.18,.32)),card,None,.01,(U(-.5,.5),U(-.5,.5),U(0,6)))
    for i in range(n): a=U(0,2*pi); q=U(r*.7,r*1.6); litter(x+q*cos(a),y+q*sin(a),z)
for hx,hy_,hr,hn in((-4.75,1.2,.85,20),(-4.7,-3.2,1.0,22),(-4.6,10.6,.9,22),(-6.4,-1.2,.8,14),(4.7,5.5,1.1,22),(4.6,-3.5,1.0,20),(-4.7,-10,1.1,18),(4.7,12,1.0,18),(4.5,19,1.1,16),(-4.7,22,1.1,16),(4.6,-13,1.1,14)): heap(hx,hy_,hr,hn,.14 if abs(hx)>5.4 else 0)
for i in range(230): 
    lx=random.choice([-1,1])*(5.1-abs(random.gauss(0,1.5))); litter(lx,U(-28,34))
# overturned skip
sk_=empty((-4.6,19,.45)); sk_.rotation_euler=(R(8),R(68),R(20)); sg=mat('skip',(.04,.24,.13),.6); grime(sg,.7)
for p_,s_ in(((0,0,-.5),(1.5,1.1,.05)),((.75,0,0),(.05,1.1,1)),((-.75,0,0),(.05,1.1,1)),((0,.55,0),(1.5,.05,1)),((0,-.55,0),(1.5,.05,1))): box(p_,s_,sg,sk_)
# sewage along the kerbs and overflowing manholes
for sx in(-1,1):
    for y in range(-30,40,2): blob(sx*(4.75+U(-.2,.15)),y+U(-.5,.5),U(.75,1.15),sew,.007+U(0,.002),.55,1.4)
for i in range(16): blob(U(-3.5,3.8),U(-22,30),U(.3,.9),random.choice([mud,black,sew]),.005,1,U(.5,1.4))
MH=[(-.45,2.3),(-.75,10.0)]; bub=[]; drops=[]
for mx,my in MH:
    blob(mx,my,1.35,sew,.011); blob(mx+.9,my-1.5,.9,sew,.0105,.7,1.6); blob(mx-.2,my+1.3,.8,sew,.0103,.6,1.5)
    tor((mx,my,.03),.42,.05,rust); cone((mx+.75,my+.45,.09),.4,.4,.05,rust,None,(R(14),R(9),0))
    for i in range(7): litter(mx+U(-1.1,1.1),my+U(-1.1,1.1),.012)
    for i in range(6): bub.append((ball((mx+U(-.27,.27),my+U(-.27,.27),.03),U(.14,.24),sew),U(0,6),U(5,9)))
    for i in range(24): drops.append((ball((mx,my,0),U(.03,.075),foam if i%4==0 else sew),mx,my,U(0,6.28),U(.1,.65),U(0,1),U(.35,.95)))
    for i in range(12): a=U(0,6.28); ball((mx+.5*cos(a),my+.5*sin(a),.012),U(.03,.08),foam,None,(1,1,.3))
# the classic warning: a stick with a red rag in the open manhole
rag=empty((-1.07,10.02,1.45)); cone((.1,.06,-.7),.03,.025,1.6,mat('stick',(.25,.13,.05)),rag,(R(4),R(-8),0)); box((-.2,0,-.08),(.4,.015,.28),red,rag,rot=(R(8),R(12),0))
# leaking wall pipes
for py in(8.2,-1.8): cone((-7.75,py,1.0),.09,.09,.6,rust,None,(0,R(90),0)); cone((-7.42,py,.57),.045,.075,.86,sew,None,(0,R(6),0),n=8); blob(-6.7,py,.75,sew,.15,1.5,.8)
# wall chalking and posters
for y,t_ in((1.6,'YAHAN KACHRA'),(-2.6,'MANA HAI'),(11.6,'AMIL BABA'),(16,'TO-LET')): text(t_,(-7.83,y,2.75),.36,random.choice([red,black]),(R(90),0,R(90)))
text('KACHRA PHENKNA MANA HAI',(-7.8,7.0,.9),.27,red,(R(90),0,R(90)))
for i in range(26): sx=random.choice([-1,1]); box((sx*7.86,U(-14,24),U(1.1,2.1)),(.02,U(.35,.6),U(.5,.8)),random.choice([paper,bagp,bagb,peel]),None,0,(U(-.12,.12),0,0))
# stray cat on the heap
cat=empty((-4.45,1.0,.42)); cat.rotation_euler=(0,0,R(-35)); cc=mat('cat',(.55,.27,.07),.9)
ball((0,0,.14),.14,cc,cat,(.8,1.15,1)); ball((0,.13,.33),.1,cc,cat)
for x in(-1,1): cone((x*.055,.13,.43),.035,.004,.08,cc,cat,n=8); ball((x*.038,.215,.35),.018,M['neonG'],cat); cone((x*.05,.12,.03),.03,.03,.16,cc,cat)
tail=empty((0,-.14,.1),cat); cone((0,-.13,.12),.03,.02,.36,cc,tail,(R(45),0,0))
flies=[(ball((0,0,0),.017,black),*p_,U(0,6),U(4,8)) for p_ in((-4.7,1.2,.9),(-4.6,10.6,.95),(-.6,9.9,.6),(-.4,2.3,.5)) for _ in range(6)]

# ---------- characters ----------
class Char:
    def __init__(s,skin,shirt,trouser,hair=(.02,.015,.01),mask=False,tache=True,parent=None,shalwar=True,cap=None,belly=1):
        k=str(id(s)); sk=mat('sk'+k,skin,.55); sh=mat('sh'+k,shirt,.8); tr=mat('tr'+k,trouser,.8); hr=mat('hr'+k,hair,.6); shoe=mat('shoe',(.05,.025,.015),.4)
        s.root=empty(parent=parent); s.hip=empty((0,0,.86),s.root)
        s.body=empty((0,0,0),s.hip)
        if shalwar: cone((0,0,.12),.27*belly,.2,.86,sh,s.body,bevel=.05).scale=(1,1,1)
        else: cone((0,0,.24),.2*belly,.21,.62,sh,s.body,bevel=.05).scale=(1,.75,1)
        ball((0,0,.52),.21,sh,s.body,(1.12,.9,.55)); cone((0,0,.64),.075,.075,.14,sk,s.body)
        if shalwar:
            box((0,.212,.38),(.05,.02,.3),white,s.body)
        s.head=empty((0,0,.7),s.body); h=s.head
        ball((0,0,.2),.235,sk,h,(.95,.95,1.08)); ball((0,-.035,.26),.245,hr,h,(1,.96,.98))
        ball((0,.23,.17),.042,sk,h,(1,1.1,1.2))
        for x in(-1,1):
            ball((x*.235,0,.18),.05,sk,h,(.5,.9,1.2))
            ball((x*.085,.185,.235),.052,white,h,(1,.6,1.15)); ball((x*.083,.219,.232),.025,black,h,(1,.6,1.1))
        s.brow=[box((x*.09,.215,.315),(.1,.035,.024),hr,h,.008) for x in(-1,1)]
        if mask: 
            ball((0,.012,.115),.236,mat('mask',(.5,.04,.05)),h,(1,1,.62)); cone((0,-.23,.1),.02,.09,.2,M['mask'],h,(R(60),0,0))
        else:
            if tache:
                for x in(-1,1): ball((x*.05,.222,.115),.045,hr,h,(1.25,.45,.42))
            s.mouth=ball((0,.212,.06),.04,mat('mouth',(.18,.01,.015)),h,(1.1,.4,.3))
        s.brow0=[tuple(b_.location) for b_ in s.brow]
        if not mask:
            s.arc=[]
            for sg_ in(1,-1):
                cu=bpy.data.curves.new('arc','CURVE'); cu.dimensions='3D'; cu.bevel_depth=.011; sp_=cu.splines.new('POLY'); sp_.points.add(8)
                for i in range(9): u_=(i-4)/4; sp_.points[i].co=(u_*.075,.222-.02*u_*u_,.055+sg_*(.034*u_*u_-.017),1)
                o=bpy.data.objects.new('arc',cu); C.objects.link(o); cu.materials.append(mat('mouth',(.18,.01,.015))); o.parent=h; s.arc.append(o)
        s.lid=[ball((x*.085,.187,.247),.057,sk,h,(1,.66,1.15)) for x in(-1,1)]
        tm=mat('tear',(.55,.8,1),.05,0,.35); s.tear=[ball((x*.1,.22,.17),.022,tm,h,(.8,.6,1.5)) for x in(-1,1)]
        if cap:
            cm=mat('cap'+k,cap); ball((0,-.02,.3),.25,cm,h,(1.02,1.02,.72)); box((0,.27,.32),(.3,.22,.025),cm,h,.01)
        s.arm=[];s.fore=[];s.leg=[];s.shin=[];s.hand=[]
        for x in(-1,1):
            a=empty((x*.25,0,.52),s.body); cone((0,0,-.14),.062,.078,.32,sh,a,bevel=.02); ball((0,0,0),.082,sh,a)
            f=empty((0,0,-.29),a); cone((0,0,-.12),.05,.062,.27,sh if shalwar else sk,f,bevel=.015); ball((0,0,0),.063,sh,f); s.hand.append(ball((0,0,-.29),.068,sk,f,(.8,1,1.15)))
            s.arm.append(a); s.fore.append(f)
            l=empty((x*.11,0,0),s.hip); cone((0,0,-.2),.085,.115,.44,tr,l,bevel=.02)
            q=empty((0,0,-.4),l); ball((0,0,0),.09,tr,q); cone((0,0,-.19),.07 if not shalwar else .075,.09,.38,tr,q); box((0,.06,-.41),(.13,.3,.1),shoe,q,.04)
            s.leg.append(l); s.shin.append(q)
    def pose(s,arm=((0,0),(0,0)),fore=(0,0),leg=(0,0),shin=(0,0),head=(0,0,0),lean=0,talk=0,brow=0,mood=0,tear=-1,lid=0):
        # arm[i]=(forward°, outward°)
        for i,x in enumerate((-1,1)):
            s.arm[i].rotation_euler=(R(arm[i][0]),R(-x*(arm[i][1]+7)*(1 if cos(R(arm[i][0]))>0 else -1)),0); s.fore[i].rotation_euler=(R(fore[i]),0,0)
            s.leg[i].rotation_euler=(R(leg[i]),0,0); s.shin[i].rotation_euler=(R(shin[i]),0,0); s.brow[i].rotation_euler=(0,R(x*brow),0)
            bx,by_,bz=s.brow0[i]; s.brow[i].location=(bx,by_,bz+.012*abs(mood)); s.lid[i].location=(x*.085,.187-.022*(1-min(1,lid*2.5)),.247+.055*(1-lid)); s.lid[i].scale=(1,.66,1.15) if lid>.04 else (0,0,0)
            q=(tear+i*.5)%1; s.tear[i].location=(x*(.1+.03*q),.218-.03*q,.18-.13*q); s.tear[i].scale=(.8,.6,1.5) if tear>=0 else (0,0,0)
        s.head.rotation_euler=[R(a) for a in head]; s.body.rotation_euler=(R(-lean),0,0)
        if hasattr(s,'mouth'): s.mouth.scale=(1.1,.4,.3+talk*.9) if talk>.12 or not mood else (0,0,0); s.arc[0].scale=(1,1,1) if mood>0 and talk<=.12 else (0,0,0); s.arc[1].scale=(1,1,1) if mood<0 and talk<=.12 else (0,0,0)
def talk(t,k):
    a=AT[k]; b=a+D[k]
    return VOX(k,t-a) if a<=t<b else 0
_env={}
def VOX(k,u):
    # mouth follows the loudness of the recorded line when it exists
    f=os.path.join(Q.HERE,'voices',k+'.env')
    if k not in _env: _env[k]=[float(x) for x in open(f).read().split()] if os.path.exists(f) else None
    if _env[k]: return _env[k][min(len(_env[k])-1,int(u*30))]
    return abs(sin(u*17)*sin(u*7.3+1))
def _old(t,a,b): return abs(sin(t*17)*sin(t*7.3+1))if a<=t<b else 0
hero=Char((.48,.27,.16),(.16,.42,.62),(.75,.72,.62))
# phone in right hand
phone=empty((0,.05,-.33),hero.fore[1]); box((0,0,0),(.1,.022,.2),black,phone,.01); mat('screen',(.5,.8,1),emit=5); box((0,-.013,0),(.085,.004,.17),M['screen'],phone)
phoneL=light('POINT',(0,-.12,.05),(.6,.8,1),1.2,.05,phone)
# extras at the dhaba
wood=mat('wood',(.22,.1,.04)); steel=chrome
uncle=Char((.42,.24,.14),(.7,.68,.6),(.7,.68,.6),(.5,.5,.5),belly=1.35); boy=Char((.5,.3,.18),(.5,.2,.1),(.15,.15,.18),shalwar=False,tache=False)
uncle.root.location=(-6.2,3.7,-.22); uncle.root.rotation_euler=(0,0,R(-80)); boy.root.location=(-6.4,6.6,.14); boy.root.rotation_euler=(0,0,R(-95))
box((-6.35,3.7,.42),(.7,1.3,.1),wood,bevel=.02)
for a in(-.3,.3):
    for bb in(-.6,.6): box((-6.35+a,3.7+bb,.27),(.07,.07,.4),wood)
box((-6.9,5.4,.62),(.8,1.8,.95),mat('counter',(.1,.4,.45)),bevel=.03)
for q in range(3): cone((-6.75,4.9+q*.45,1.22),.15,.11,.26,steel)
box((-6.0,5,2.95),(2.2,4.6,.06),mat('awning',(.75,.12,.05)),rot=(0,R(-10),0))
for q in range(5): box((-6.0,3.2+q*.9,2.99),(2.2,.42,.05),white,rot=(0,R(-10),0))
aunty=Char((.5,.3,.18),(.75,.15,.4),(.75,.15,.4),tache=False); aunty.root.location=(-7.45,9.5,3.46); aunty.root.rotation_euler=(0,0,R(-60))

# ---------- vehicles ----------
def wheel(loc,r,w,parent):
    e=empty(loc,parent); tor((0,0,0),r-w,w,black,e,(0,R(90),0)); tor((0,0,0),r*.72,.018,chrome,e,(0,R(90),0)); cone((0,0,0),.05,.05,.12,chrome,e,(0,R(90),0))
    for k in range(5): box((0,0,0),(.012,.012,r*1.5),chrome,e,rot=(R(36*k),0,0))
    return e
bike=empty(); bw=[wheel((0,.68,.33),.33,.06,bike),wheel((0,-.62,.33),.33,.065,bike)]
ball((0,.2,.8),.2,red,bike,(.75,1.35,.7)); box((0,-.32,.8),(.26,.8,.12),black,bike,.05); box((0,0,.48),(.2,.36,.3),chrome,bike,.05); box((0,-.62,.7),(.16,.4,.05),red,bike,.02)
cone((.17,-.45,.33),.045,.06,.8,chrome,bike,(R(84),0,0))
for x in(-.09,.09): cone((x,.57,.64),.022,.022,.74,chrome,bike,(R(18),0,0)); 
box((0,.04,.6),(.06,1.1,.05),black,bike,rot=(R(8),0,0)); cone((0,.42,1.03),.018,.018,.72,chrome,bike,(0,R(90),0))
mat('head',(1,.95,.8),emit=12); mat('tail',(1,.03,.02),emit=5)
ball((0,.53,.88),.11,chrome,bike); ball((0,.6,.88),.09,M['head'],bike,(1,.5,1)); box((0,-.83,.76),(.12,.04,.07),M['tail'],bike)
hl=light('SPOT',(0,.7,.88),(1,.93,.75),260,.08,bike); hl.data.spot_size=R(60); hl.rotation_euler=(R(82),0,0)
def mk(p): return Char((.42,.24,.14),(.035,.035,.05),(.07,.1,.2),mask=True,shalwar=False,parent=p,cap=(.03,.03,.04))
thief=mk(bike); thief.root.location=(0,-.2,.03); robber2=mk(None)   # riding and standing versions
sneaky=Char((.5,.3,.18),(.5,.2,.1),(.15,.15,.18),shalwar=False,tache=False,parent=bike); sneaky.root.location=(0,-.2,.03)  # chai boy who steals the bike
phone3=empty((0,.05,-.33),robber2.fore[0]); box((0,0,0),(.1,.022,.2),black,phone3,.01); box((0,-.013,0),(.085,.004,.17),M['screen'],phone3); p3L=light('POINT',(0,-.12,.05),(.6,.8,1),0,.05,phone3)
phone2=empty((0,.05,-.33),thief.fore[0]); box((0,0,0),(.1,.022,.2),black,phone2,.01); box((0,-.013,0),(.085,.004,.17),M['screen'],phone2)
def rickshaw(loc,rz):
    r=empty(loc); r.rotation_euler=(0,0,rz); g=mat('rk',(.02,.35,.16),.35); ye=mat('rk2',(.9,.6,.04),.4)
    box((0,-.35,.62),(1.25,1.5,.6),g,r,.12); box((0,.75,.62),(.8,.9,.55),g,r,.15); box((0,-.2,1.78),(1.3,1.95,.12),ye,r,.05)
    box((0,-1.05,1.3),(1.25,.08,.95),ye,r,.03); box((0,.78,1.35),(1.02,.05,.75),glass,r,.03,rot=(R(12),0,0))
    for x in(-.6,.6): box((x,.72,1.3),(.05,.05,.95),g,r); box((x,-.98,1.3),(.05,.05,.95),g,r)
    box((0,-.6,.95),(1.1,.4,.16),red,r,.05); wheel((0,1.05,.28),.28,.07,r); wheel((-.6,-.6,.28),.28,.07,r); wheel((.6,-.6,.28),.28,.07,r)
    ball((0,1.22,.75),.12,chrome,r); text('CHAL YAAR',(0,-1.11,1.35),.2,red,(R(90),0,0),r)
    return r
rickshaw((4.1,1.5,0),R(180)); rickshaw((-4.3,15,0),0); rickshaw((4.2,-9,0),R(180))
bus=empty(); bm=mat('bus',(.75,.09,.04),.35)
box((0,0,1.55),(2.2,6.2,2.0),bm,bus,.15); box((0,0,2.75),(2.3,6.0,.5),mat('busy',(.95,.6,.05),.4),bus,.12); box((0,3.1,1.95),(1.95,.08,.85),glass,bus,.03)
for q in range(9):
    for x in(-1.12,1.12): cone((x,-2.6+q*.65,1.0),.2,.2,.04,mat(f'fl{q%3}',[(.95,.65,.05),(.05,.5,.6),(.9,.9,.85)][q%3]),bus,(0,R(90),0))
    if q<7:
        for x in(-1.1,1.1): box((x,-2.4+q*.8,2.0),(.05,.6,.65),glass,bus,.02)
for q in range(7): cone((-.9+q*.3,3.13,1.3),.12,.12,.05,mat(f'fl{q%3}',(1,1,1)),bus,(R(90),0,0),n=8)
text('KARACHI EXPRESS',(0,3.03,2.77),.22,navy,(R(90),0,R(180)),bus)
for x in(-.8,.8): ball((x,3.12,.85),.15,M['head'],bus,(1,.4,1))
for x in(-.95,.95):
    for y in(-2,2): wheel((x,y,.45),.45,.13,bus)
crows=[]
for i in range(5):
    c=empty(); ball((0,0,0),.12,black,c,(.7,1.7,.7)); w=[box((x*.28,0,.02),(.5,.2,.02),black,None) for x in(-1,1)]
    for q in w: q.parent=c
    crows.append((c,w))

# ---------- world, camera, render ----------
w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True; nt=w.node_tree; nt.nodes.clear()
tc=nt.nodes.new('ShaderNodeTexCoord'); sp=nt.nodes.new('ShaderNodeSeparateXYZ'); ra=nt.nodes.new('ShaderNodeValToRGB'); bg=nt.nodes.new('ShaderNodeBackground'); ou=nt.nodes.new('ShaderNodeOutputWorld')
nt.links.new(tc.outputs['Generated'],sp.inputs[0]); nt.links.new(sp.outputs[2],ra.inputs[0]); nt.links.new(ra.outputs[0],bg.inputs[0]); nt.links.new(bg.outputs[0],ou.inputs[0])
e=ra.color_ramp.elements; e[0].position=0; e[1].position=.75; e.new(.12); e.new(.35)
DUSK=[(1,.38,.12),(.95,.36,.24),(.38,.24,.48),(.08,.12,.35)]; NIGHT=[(.22,.28,.5),(.15,.22,.45),(.08,.14,.34),(.03,.06,.2)]
sun=light('SUN',(0,0,20),(1,.6,.35),2); sun.rotation_euler=(R(58),0,R(-35)); sun.data.angle=R(6)
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); C.objects.link(cam); S.camera=cam; cam.data.sensor_fit='VERTICAL'; cam.data.sensor_height=36
S.render.engine='CYCLES'; S.cycles.samples=SPP; S.cycles.use_denoising=True; S.cycles.max_bounces=3; S.cycles.diffuse_bounces=2; S.cycles.glossy_bounces=2; S.cycles.sample_clamp_indirect=3
S.cycles.use_adaptive_sampling=False; S.render.use_persistent_data=True; S.render.resolution_x=W; S.render.resolution_y=W*16//9; S.render.image_settings.file_format='PNG'
S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'; S.view_settings.exposure=.35

fill=light('AREA',(0,0,0),(.55,.7,1),0); fill.data.size=2.5
rim=light('POINT',(-5.5,1.5,4),(.5,.65,1),0,.5)
def sm(t,a,b):
    u=min(1,max(0,(t-a)/(b-a))); return u*u*(3-2*u)
def mix(a,b,u): return a+(b-a)*u
OFF1,ON,OFF2=Q.OFF1,Q.ON,Q.OFF2
def power(t):
    if t<OFF1: return .25 if OFF1-.35<t<OFF1-.22 or OFF1-.12<t<OFF1-.06 else 1
    if t<ON: return 0
    if t<OFF2: return .3 if ON+.08<t<ON+.18 else 1
    return 0
HX=-3.1; HY=6.0; BX=HX+1.25; PX=HX+2.1
Z=(0,0,0); I1=(1,1,1)
def update(t):
    p=power(t); emit('win',3*p); emit('bulb',20*p); emit('neonR',4*p); emit('neonG',3*p); emit('neonY',4*p)
    for l,e0 in lamps: l.data.energy=e0*p
    n=sm(t,OFF1-.1,OFF1+.5); bl=1-.93*sm(t,OFF2,OFF2+.1)*(1-sm(t,OFF2+.75,OFF2+1.15))   # near-black moment hides the bike theft
    for i,(x_,y_) in enumerate(zip(DUSK,NIGHT)):
        el=sorted(ra.color_ramp.elements,key=lambda q:q.position)[i]; el.color=(*[mix(x,y,n) for x,y in zip(x_,y_)],1)
    bg.inputs[1].default_value=mix(.75,1.0,n)*bl; sun.data.energy=mix(2.0,.9,n)*bl; sun.data.color=[mix(x,y,n) for x,y in zip((1,.6,.35),(.45,.6,1))]
    fill.data.energy=150*n*(1-.6*p)*bl; rim.data.energy=260*n*(1-p)*bl
    # ---- hero ----
    ST=Q.STOP; w_=1-sm(t,ST-.5,ST); ph=t*7.2; sw=sin(ph)*w_; hy=HY-1.35*max(0,ST-.2-t); x=HX; z=abs(cos(ph))*.03*w_; rz=0
    A=[(-28*sw,0),(38,5)]; F=[15,105]; L=[21*sw,-21*sw]; K=[-22*max(0,-cos(ph))*w_,-22*max(0,cos(ph))*w_]; H=[-4,0,0]; ln=0; br=0; md=1; tr=-1; ld=0
    tk=max(talk(t,k) for k in('h1','h2','h3','h4','h5','h6'))
    if t>=ST: rz=-25*sm(t,ST,ST+.5)
    if OFF1<=t<Q.CC:
        u=sm(t,OFF1+.3,OFF1+.8); A=[(30*u,60*u),(mix(38,30,u),60*u)]; F=[60*u,mix(105,60,u)]; H=[22*u,0,14*sin(t*3)*u]; br=-14; md=-1
        v=sm(t,AT['u1']-.1,AT['u1']+.3); H=[22*(1-v),0,mix(H[2],70,v)]; A=[(30*(1-v),60*(1-v)+3),(mix(30,38,v),60*(1-v)+3)]; F[1]=mix(60,105,v); F[0]=mix(60,15,v)
    if Q.CC<=t<Q.SN+.05:
        u=sm(t,Q.CC+1.4,Q.CC+1.8); q=sm(t,Q.SN-.5,Q.SN-.1); A=[(50*u,25*u),(mix(38,55,q),mix(5,38,q))]; F=[95*u,mix(105,35,q)]; H=[0,0,-38*u]; br=-18*u; ln=-6*u; md=-1; rz=0
    if Q.SN+.05<=t<Q.EE:
        u=sm(t,Q.DD,Q.DD+.5); A=[(mix(50,70,sm(t,Q.SN,Q.SN+.4))*(1-u)+4,20*(1-u)),(mix(55,5,sm(t,Q.SN,Q.SN+.5)),0)]; F=[95*(1-u)+8,20]; H=[-15*u,0,mix(-38,0,u)]; br=mix(-22,22,u); ln=8*u; md=-1; rz=0
        if t>Q.DD: tr=((t-Q.DD)*.8)%1; ld=.35; v=sm(t,Q.RV-1.0,Q.RV-.6); A[0]=(4+100*0+0,4); H[0]+=2*sin(t*13)*(t<AT['h3']+D['h3'])   # sob
        if t>Q.RV+.4: tr=-1; ld=0; u=sm(t,Q.RV+.4,Q.RV+.8); H=[0,0,-40*u]; br=-10
    if Q.EE<=t<Q.GG:
        rz=0; H=[0,0,-40]; br=-10; A=[(8,4),(8,4)]; F=[20,20]; md=-1
        if t>=Q.FF: g=sin(t*11)*8; A=[(35,45),(35+g,45)]; F=[75-g,75+g]; H=[3+4*sin(t*9),0,-22]; br=16
    if Q.GG<=t<ON-.05:   # face to face with the robber
        rz=-52; H=[-4,0,-12]; br=17; A=[(8,4),(8,4)]; F=[18,18]; md=-1; ld=.15
        u=sm(t,AT['t5']+.5,AT['t5']+1.1); A[1]=(8+45*u,4); F[1]=18+25*u
        if t>AT['h5']-.1: md=1; tr=((t-AT['h5'])*.7)%1; ld=.2; A[1]=(38,4); F[1]=95
        u=sm(t,Q.HUG,Q.HUG+.45); 
        if u: rz=mix(-52,-82,u); x=HX+.14*u; A=[(mix(8,72,u),mix(4,16,u)),(mix(38,66,u),mix(4,10,u))]; F=[mix(18,38,u),mix(95,44,u)]; H=[-6*u,0,mix(-12,34,u)]; ld=mix(.2,.75,u); br=17
    if ON-.05<=t<OFF2:
        u=sm(t,ON+.1,ON+.35); j=abs(sin((t-ON-.1)*6.5))*u; z=.28*j; A=[(165*u,18),(165*u,18)]; F=[15+20*j]*2; K=[-35*j]*2; L=[18*j]*2; H=[12*u,0,-20]; tk=u*.9; rz=0; br=6; md=1
    if t>=OFF2:
        u=sm(t,OFF2+.15,OFF2+.7); A=[(165*(1-u)+4,18*(1-u)),(165*(1-u)+4,18*(1-u))]; F=[15,15]; H=[mix(12,-6,u),0,mix(-20,-30,u)]; ln=5*u; br=10; rz=0; md=-1
        if t>=AT['h6']-.15: v=sm(t,AT['h6']-.15,AT['h6']+.2); A=[(35*v,45*v),(35*v,40*v)]; F=[15+60*v]*2; H=[2+4*sin(t*8)*v,0,mix(-30,-8,v)]; br=12*v; md=1; ln=0
    hero.root.location=(x,hy,z); hero.root.rotation_euler=(0,0,R(rz)); hero.pose(A,F,L,K,H,ln,tk,br,md,tr,ld)
    has=t<Q.SN+.05 or t>=AT['t5']+1.15; phone.scale=I1 if has else Z; phoneL.data.energy=(1.2 if t<OFF1 else 3) if has else 0
    # ---- bike ----
    ar=Q.CC+1.5; go=Q.SN+.4
    if t<Q.CC: by=-40
    elif t<ar: by=mix(-15,HY-.1,1-(1-(t-Q.CC)/1.5)**2)
    elif t<go: by=HY-.1
    elif t<Q.RV: by=HY-.1+9*(t-go)**2
    elif t<Q.EE: by=mix(HY+7.5,HY-.1,1-(1-min(1,(t-Q.RV)/1.5))**2)
    else: by=HY-.1
    stolen=t>OFF2+.45; parked=t>=Q.GG; bx=PX if parked else BX; brz=0
    if parked: by=HY-.6
    if stolen: brz=180; k=t-OFF2-.45; by=HY-2.2-2.2*k-.35*k*k; bx=PX-.1
    bike.location=(bx,by,.006*sin(t*70)*(not parked or stolen)); bike.rotation_euler=(0,0 if not parked or stolen else R(9),R(brz))
    for q in bw: q.rotation_euler=(-by/.33*(-1 if stolen else 1),0,0)
    emit('head',12 if not parked or stolen else 0); hl.data.energy=260 if not parked or stolen else 0
    a=[(58,-2),(58,-2)]; f=[18,18]; h=[0,0,0]; b_=14; l2=14; ttalk=max(talk(t,k) for k in('t1','t2','t3','t4','t5','t6'))
    if ar<=t<go:
        h=[-3+9*ttalk,0,42]; u=sm(t,ar+.1,ar+.4); q=sm(t,Q.SN-.4,Q.SN-.1); a=[(mix(58,mix(62,70,q),u),mix(-2,34,u)),(58,-2)]; f=[mix(18,mix(60+15*sin(t*12),12,q),u),18]
    if t>=Q.EE:
        u=sm(t,Q.EE,Q.EE+.3); g=7*sin(t*13)*u; h=[8*ttalk-2,0,40]; a=[(mix(58,75,u)+g,mix(-2,18,u)),(mix(58,45,u),mix(-2,20,u))]; f=[mix(18,70,u)+g,mix(18,80,u)]; b_=-14; l2=mix(14,2,u)
    thief.pose(a,f,(78,78),(-92,-92),h,l2,0,b_); thief.root.scale=I1 if not parked else Z
    sneaky.root.scale=I1 if stolen else Z; sneaky.pose([(58,-2)]*2,[18,18],(78,78),(-92,-92),(0,0,0),18,0,0,1)
    phone2.scale=I1 if Q.SN<=t and not parked else Z; emit('screen',5 if t<Q.EE else 2.5+2.5*(sin(t*9)>0))
    # ---- robber on foot ----
    robber2.root.scale=I1 if parked else Z
    if parked:
        rx=HX+1.0; rr=20 if t<Q.HH else 52; a=[(48,6),(6,3)]; f=[72,14]; h=[-13,0,6]; b_=-8; l2=2; ld=0; tr=-1; z=0; L=(0,0);K=(0,0)
        e4=AT['t4']-.2
        if t>AT['t3']: b_=19; ld=.2
        if t>e4: u=sm(t,e4,e4+.4); h=[mix(-13,7,u),0,mix(6,2,u)]; tr=((t-e4)*.75)%1; ld=.4; h[0]+=1.5*sin(t*12)
        if t>=Q.HH: u=sm(t,AT['t5']+.3,AT['t5']+.9); a=[(mix(48,66,u),mix(6,-8,u)),(6,3)]; f=[mix(72,16,u),14]; h=[-4,0,8]
        if t>AT['t5']+1.4: u=sm(t,AT['t5']+1.4,AT['t5']+1.9); a=[(mix(66,8,u),3),(6,3)]; f=[mix(16,20,u),14]
        u=sm(t,Q.HUG,Q.HUG+.45)
        if u: rr=mix(52,82,u); rx=HX+mix(1.0,.6,u); a=[(mix(8,66,u),mix(3,14,u)),(mix(6,74,u),mix(3,12,u))]; f=[mix(20,42,u),mix(14,40,u)]; h=[-6*u,0,mix(8,36,u)]; ld=mix(.4,.8,u)
        if t>=ON-.05: u=sm(t,ON+.1,ON+.35); j=abs(sin((t-ON)*6.5+.8))*u; rr=0; rx=HX+1.05; z=.26*j; a=[(160*u,20)]*2; f=[20+18*sin(t*14)]*2; h=[10,0,12*sin(t*9)]; ld=0; tr=-1; b_=8; K=[-35*j]*2; L=[18*j]*2
        if t>=OFF2:
            u=sm(t,OFF2+.15,OFF2+.7); z=0; K=L=(0,0); a=[(160*(1-u)+5,8)]*2; f=[20,20]; h=[0,0,0]; b_=0; v=sm(t,AT['t6']-.5,AT['t6']-.1); h=[0,0,-62*v]; b_=20*v
            if t>AT['t6']: v=sm(t,AT['t6'],AT['t6']+.25); a=[(150*v,14),(150*v,14)]; f=[75*v+15]*2; h=[4*sin(t*14),0,mix(-62,-20,v)+22*sin(t*5)]
            if t>AT['h6']: h=[-2,0,40]; ld=.2; tr=((t-AT['h6'])*.8)%1
        robber2.root.location=(rx,HY+.02,z); robber2.root.rotation_euler=(0,0,R(rr)); robber2.pose(a,f,L,K,h,l2,0,b_,-1,tr,ld)
    ph3=parked and t<AT['t5']+1.15; phone3.scale=I1 if ph3 else Z; p3L.data.energy=5*(.5+.5*(sin(t*9)>0)) if ph3 else 0
    # ---- dhaba crowd ----
    ch=ON+.1<t<OFF2; ut=talk(t,'u1'); aa=(20*abs(sin(t*2)),0) if not ch else (160,20); us=sm(t,AT['u1']-.2,AT['u1']+.1)*(t<Q.CC)
    uncle.pose([(30,5),aa if ch else (45+45*us,10*us)],[60,20 if ch else 70-25*us+12*sin(t*9)*us],(85,85),(-88,-88),(4*sin(t*7)*us,0,mix(10*sin(t*1.3),20,us)),0,ut,8*us,1)
    boy.root.scale=Z if t>OFF2+.45 else I1
    boy.pose([aa,(50+10*sin(t*5),0)] if not ch else [aa,aa],[70,60] if not ch else [15,15],(0,0),(0,0),(0,0,12*sin(t)),0,0,0,1)
    aunty.pose([(60,8),(60,8)] if not ch else [(160,20)]*2,[40,40] if not ch else [10+20*sin(t*12)]*2,(0,0),(0,0),(-12,0,15*sin(t*.9)),0,0,0,1)
    bus.location=(2.5,34-6.5*t if t<Q.CC else -30-t,.015*sin(t*25)); bus.rotation_euler=(0,0,R(180))
    for i,(c,wg) in enumerate(crows):
        c.location=(-3+i*1.7+sin(i*4)*1.5,16+((t*3+i*3)%30),9+i*.5+sin(t+i)*.3)
        for k,x_ in enumerate((-1,1)): wg[k].rotation_euler=(0,R(x_*30*sin(t*11+i)),0)
    # ---- filth in motion ----
    for o,p0,sp_ in bub: v=.45+.55*abs(sin(t*sp_*.5+p0)); o.scale=(v,v,v*1.1)
    for o,mx,my,an,sp_,p0,hh_ in drops: u=(t*1.7+p0)%1; o.location=(mx+cos(an)*sp_*u,my+sin(an)*sp_*u,.05+hh_*4*u*(1-u))
    for o,fx,fy,fz,p0,sp_ in flies: o.location=(fx+.45*sin(t*sp_+p0),fy+.4*cos(t*sp_*.83+p0*2),fz+.22*sin(t*sp_*1.4+p0*3))
    tail.rotation_euler=(0,R(30*sin(t*3)),0); rag.rotation_euler=(0,R(2*sin(t*4)),R(9*sin(t*2.6))); rag.scale=I1 if t<Q.B else Z
    # ---- cameras ----
    hh=.012*Vector((sin(t*1.7),0,sin(t*2.3+1)))
    if t<2.0: pos=Vector((-.1-.1*t,12.3-.1*t,.62)); tgt=Vector((-1.25,8.6,.72)); lens=27
    elif t<Q.B: pos=Vector((HX+.95,hy-4.3,2.25)); tgt=Vector((HX+.75,hy+4,1.75-.25)); lens=30
    elif t<Q.CC: u=sm(t,Q.B,Q.CC); pos=Vector((HX+3.6,HY+4.0-.5*u,1.35)); tgt=Vector((HX-1.0,HY-.6,1.9+.2*u)); lens=26
    elif t<Q.DD: u=sm(t,Q.CC,ar); pos=Vector((HX+.95,HY+mix(6.6,4.4,u),1.6)); tgt=Vector((HX+.62,HY,1.18)); lens=36
    elif t<Q.RV: u=sm(t,Q.DD,Q.RV); pos=Vector((HX+.45,HY+2.7-.75*u,1.6)); tgt=Vector((HX+.03,HY,1.5)); lens=42
    elif t<Q.EE: pos=Vector((HX+.85,HY+4.4,1.6)); tgt=Vector((HX+.6,HY,1.2)); lens=36
    elif t<Q.FF: u=sm(t,Q.EE,Q.FF); pos=Vector((BX-.35,HY+3.0-.4*u,1.65)); tgt=Vector((BX-.12,HY-.2,1.42)); lens=38
    elif t<Q.GG: u=sm(t,Q.FF,Q.GG); pos=Vector((HX+.35,HY+2.5-.3*u,1.6)); tgt=Vector((HX+.05,HY,1.42)); lens=40
    elif t<Q.HH: u=sm(t,Q.GG,Q.HH); pos=Vector((HX+.45,HY+2.6-.9*u,1.55)); tgt=Vector((HX+.95,HY,1.45+.06*u)); lens=42
    elif t<ON-.05: u=sm(t,Q.HH,ON); pos=Vector((HX+.75,HY+4.0-.7*u,1.55)); tgt=Vector((HX+.5,HY,1.28)); lens=38
    else: u=sm(t,ON,OFF2); v=sm(t,OFF2+.5,AT['h6']); pos=Vector((HX+1.6,HY+5.6+.8*u-1.5*v,1.3+.35*v)); tgt=Vector((HX+.75,HY,mix(1.95,1.35,v))); lens=mix(28,33,v)
    fill.location=Vector((HX+3.4,HY+5.5,4.2)); fill.rotation_euler=(Vector((HX+.5,HY,1.2))-fill.location).to_track_quat('-Z','Y').to_euler()
    cam.location=pos+hh; cam.rotation_euler=(tgt-pos).to_track_quat('-Z','Y').to_euler(); cam.data.lens=lens
def shoot(t,path):
    update(t); S.render.filepath=path; bpy.ops.render.render(write_still=True)
def merge_static():
    anim=set()
    for ch in (hero,uncle,boy,aunty): anim.add(ch.root)
    anim|={robber2.root,cat,rag,*[x[0] for x in bub+drops+flies],bike,bus,*[c for c,_ in crows]}
    def moving(o):
        while o:
            if o in anim: return True
            o=o.parent
        return False
    bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); groups={}
    for o in [o for o in bpy.data.objects if o.type in('MESH','CURVE','FONT') and not moving(o)]:
        ev=o.evaluated_get(dg); me=bpy.data.meshes.new_from_object(ev); me.transform(o.matrix_world); mt=o.data.materials[0]
        groups.setdefault(mt.name,(mt,[]))[1].append(me); me.materials.clear(); bpy.data.objects.remove(o)
    for mt,ms in groups.values():
        bm=bmesh.new()
        for me in ms: bm.from_mesh(me); bpy.data.meshes.remove(me)
        me=bpy.data.meshes.new('static'); bm.to_mesh(me); bm.free(); me.materials.append(mt); C.objects.link(bpy.data.objects.new('static',me))
merge_static()
print('BUILD',round(time.time()-T0,1),len(bpy.data.objects),flush=True)
if MODE=='still':
    for a in sys.argv[5:]:
        t0=time.time(); shoot(float(a),f'{OUT}/s_{float(a):05.2f}.png'); print('T',a,round(time.time()-t0,1),flush=True)
else:
    # coarse-to-fine order; claim files let several processes share the work
    n=int(DUR*FPS); order=[]
    for st,off in((8,0),(8,4),(4,2),(2,1)): order+=range(off,n,st)
    for f in order:
        p=f'{OUT}/f_{f:04d}.png'
        try: os.close(os.open(p+'.claim',os.O_CREAT|os.O_EXCL))
        except FileExistsError: continue
        shoot(f/FPS,p)
