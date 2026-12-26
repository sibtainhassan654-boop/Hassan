"""Karachi comedy short. Usage: python scene.py OUTDIR WIDTH SAMPLES still t1 t2 ... | python scene.py OUTDIR WIDTH SAMPLES all"""
import bpy, bmesh, sys, os, random, time
from math import sin, cos, pi, radians as R
from mathutils import Vector
FPS=15; DUR=30.0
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
puddle=mat('puddle',(.05,.07,.09),.04)
for x,y,a in((-1.2,9.2,.7),(1.6,2,.9),(-2.0,-4,.6),(2.4,15,.8)):
    cone((x,y,.006),a,a,.008,puddle).scale=(1,.6,1)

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
    def pose(s,arm=((0,0),(0,0)),fore=(0,0),leg=(0,0),shin=(0,0),head=(0,0,0),lean=0,talk=0,brow=0):
        # arm[i]=(forward°, outward°)
        for i,x in enumerate((-1,1)):
            s.arm[i].rotation_euler=(R(arm[i][0]),R(-x*(arm[i][1]+7)*(1 if cos(R(arm[i][0]))>0 else -1)),0); s.fore[i].rotation_euler=(R(fore[i]),0,0)
            s.leg[i].rotation_euler=(R(leg[i]),0,0); s.shin[i].rotation_euler=(R(shin[i]),0,0); s.brow[i].rotation_euler=(0,R(x*brow),0)
        s.head.rotation_euler=[R(a) for a in head]; s.body.rotation_euler=(R(-lean),0,0)
        if hasattr(s,'mouth'): s.mouth.scale=(1.1,.4,.3+talk*.9)
def talk(t,a,b): return abs(sin(t*17)*sin(t*7.3+1))if a<=t<b else 0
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
thief=Char((.42,.24,.14),(.035,.035,.05),(.07,.1,.2),mask=True,shalwar=False,parent=bike,cap=(.03,.03,.04)); thief.root.location=(0,-.2,.03)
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
OFF1,ON,OFF2=6.6,25.0,28.2
def power(t):
    if t<OFF1: return 0.25 if OFF1-.35<t<OFF1-.22 or OFF1-.12<t<OFF1-.06 else 1
    if t<ON: return 0
    if t<OFF2: return .3 if ON+.08<t<ON+.18 else 1
    return 0
HX=-3.1; HY=6.0
def update(t):
    # electricity
    p=power(t); emit('win',3*p); emit('bulb',20*p); emit('neonR',4*p); emit('neonG',3*p); emit('neonY',4*p)
    for l,e0 in lamps: l.data.energy=e0*p
    n=sm(t,6.5,7.1); ev=sm(t,0,30)
    for i,(a,b_) in enumerate(zip(DUSK,NIGHT)):
        el=sorted(ra.color_ramp.elements,key=lambda q:q.position)[i]; el.color=(*[mix(x,y,n) for x,y in zip(a,b_)],1)
    bg.inputs[1].default_value=mix(.75,1.0,n); sun.data.energy=mix(2.0,.9,n); sun.data.color=[mix(a,b_,n) for a,b_ in zip((1,.6,.35),(.45,.6,1))]
    fill.data.energy=150*n*(1-.6*p); rim.data.energy=260*n*(1-p)
    # hero
    wk=t<5.2; ph=t*7.2; sw=sin(ph)*(1-sm(t,4.7,5.2)); hy=HY-1.35*max(0,5-t); has=t<12.75 or t>=24.2
    hero.root.location=(HX,hy,abs(cos(ph))*.03*(1-sm(t,4.7,5.2))); rz=0
    A=[(-28*sw,0),(38,5)]; F=[15,105]; L=[21*sw,-21*sw]; K=[-22*max(0,-cos(ph))*(1-sm(t,4.7,5.2)),-22*max(0,cos(ph))*(1-sm(t,4.7,5.2))]; H=[-4,0,0]; ln=0; br=0; tk=talk(t,1.6,4.6)
    if t>=5.2: rz=-25*sm(t,5.2,5.7)
    if 6.6<=t<9.6:   # light goes: look up, hands out
        u=sm(t,6.9,7.4); A=[(30*u,60*u),(mix(38,30,u),60*u)]; F=[60*u,mix(105,60,u)]; H=[22*u,0,14*sin(t*3)*u]; br=-14; tk=talk(t,7.4,9.3)
    if 9.6<=t<12.75:
        rz=0; u=sm(t,11.0,11.4); q=sm(t,12.2,12.6); A=[(50*u,25*u),(mix(38,55,q),mix(5,38,q))]; F=[95*u,mix(105,35,q)]; H=[0,0,-38*u]; br=-18*u; ln=-6*u; tk=0
    if 12.75<=t<18.2:
        rz=0; u=sm(t,14.8,15.4); A=[(mix(50,70,sm(t,12.8,13.2)*(1-u)),20*(1-u)),(mix(55,5,sm(t,12.8,13.4)),0)]; F=[95*(1-u),20]; H=[-14*u,0,mix(-38,0,u)+10*sin(t*6)*sm(t,15.6,15.9)*(1-sm(t,17.2,17.6))]; br=-18; ln=6*u; tk=talk(t,15.6,17.4)
        if t>17.5: H[2]=-40*sm(t,17.5,18)
    if 18.2<=t<24.2:
        rz=0; H=[0,0,-40]; br=-10; A=[(8,4),(8,4)]; F=[20,20]
        if t>=21.6:
            u=sm(t,21.6,21.9); g=sin(t*11)*8*u; A=[(35*u,45*u),(35*u+g,45*u)]; F=[75*u-g,75*u+g]; H=[3+4*sin(t*9),0,-22]; br=16; tk=talk(t,21.6,23.9)
    if 24.2<=t<28.2:
        u=sm(t,25.1,25.35); j=abs(sin((t-25.1)*6.5))*u; hero.root.location.z=.28*j; A=[(165*u,18),(165*u,18)]; F=[15+20*j]*2; K=[-35*j]*2; L=[18*j]*2; H=[12*u,0,-20]; tk=u*.9; rz=0
    if t>=28.2:
        u=sm(t,28.35,28.9); A=[(165*(1-u),18*(1-u)),(165*(1-u),18*(1-u))]; F=[15,15]; H=[mix(12,-16,u),0,mix(-20,0,u)]; ln=9*u; br=-18; rz=0
    hero.root.rotation_euler=(0,0,R(rz)); hero.pose(A,F,L,K,H,ln,tk,br)
    phone.scale=(1,1,1) if t<12.75 else (0,0,0); phoneL.data.energy=(1.2 if t<OFF1 else 4) if t<12.75 else 0
    # bike + thief
    BX=HX+1.25
    if t<9.6: by=-40
    elif t<11.1: by=mix(-15,HY-.1,1-(1-min(1,(t-9.6)/1.45))**2)
    elif t<13.1: by=HY-.1
    elif t<17.0: by=HY-.1+9*(t-13.1)**2
    elif t<18.5: by=mix(HY+7.5,HY-.1,1-(1-min(1,(t-17.0)/1.45))**2)   # reverses back
    else: by=HY-.1
    jit=.006*sin(t*70); bike.location=(BX,by,jit); wob=0
    for q in bw: q.rotation_euler=(-by/.33,0,0)
    a=[(58,-2),(58,-2)]; f=[18,18]; h=[0,0,0]; b_=14; l2=14
    if 11.1<=t<13.1:
        h=[-3+4*sin(t*10)*(t<12.1),0,42]; u=sm(t,11.3,11.6); q=sm(t,12.3,12.6); a=[(mix(58,mix(62,70,q),u),mix(-2,34,u)),(58,-2)]; f=[mix(18,mix(60+15*sin(t*12),12,q),u),18]
    if 18.5<=t<25:
        h=[4*sin(t*9),0,40]; br2=-12; u=sm(t,18.5,18.8); s=6*sin(t*13)*u; a=[(mix(58,75,u)+s,mix(-2,18,u)),(mix(58,45,u),mix(-2,20,u))]; f=[mix(18,70,u)+s,mix(18,80,u)]; b_=-14; l2=mix(14,2,u)
        if t>=21.6: h=[-6,0,40]; a=[(50,5),(30,5)]; f=[50,50]
    if 25<=t<28.2: u=sm(t,25.1,25.35); a=[(160*u,22),(160*u,22)]; f=[20+18*sin(t*14)]*2; h=[10,0,12*sin(t*9)]; l2=-3
    if t>=28.2: u=sm(t,28.5,29); a=[(160*(1-u)+30*u,8),(160*(1-u)+30*u,8)]; f=[30,30]; h=[-16*u,0,40*sm(t,29,29.3)]; l2=12*u; b_=-16
    thief.pose(a,f,(78,78),(-92,-92),h,l2,0,b_)
    phone2.scale=(1,1,1) if 12.75<=t else (0,0,0); M  # thief keeps phone in left hand
    emit('screen',5 if t<18 else 2.5+2.5*(sin(t*9)>0))
    # extras
    out=6.6<=t<25 or t>=28.4; ch=25.1<t<28.2
    aa=(20*abs(sin(t*2)),0) if not ch else (160,20)
    uncle.pose([(30,5),aa if ch else (45,0)],[60,70 if not ch else 20],(85,85),(-88,-88),(18*(6.8<t<9.5),0,10*sin(t*1.3)),0,talk(t,7.6,9),0)
    boy.pose([aa,(50+10*sin(t*5),0)] if not ch else [aa,aa],[70,60] if not ch else [15,15],(0,0),(0,0),(0,0,12*sin(t)),0,0,0)
    aunty.pose([(60,8),(60,8)] if not ch else [(160,20)]*2,[40,40] if not ch else [10+20*sin(t*12)]*2,(0,0),(0,0),(-12,0,15*sin(t*.9)),0,talk(t,7.2,9),0)
    bus.location=(2.5,34-6.5*t if t<9.6 else -30-t,0); bus.rotation_euler=(0,0,R(180)); bus.location.z=.015*sin(t*25)
    for i,(c,wg) in enumerate(crows):
        c.location=(-3+i*1.7+sin(i*4)*1.5,16+((t*3+i*3)%30),9+i*.5+sin(t+i)*.3)
        c.rotation_euler=(0,0,0)
        for k,x in enumerate((-1,1)): wg[k].rotation_euler=(0,R(x*30*sin(t*11+i)),0)
    # camera cuts
    hh=.012*Vector((sin(t*1.7),0,sin(t*2.3+1)))
    if t<5.4: pos=Vector((HX+.95,hy-4.3,2.25)); tgt=Vector((HX+.75,hy+4,1.75)); lens=30
    elif t<9.6: u=sm(t,5.4,9.6); pos=Vector((HX+3.6,HY+4.0-.5*u,1.35)); tgt=Vector((HX-1.0,HY-.6,2.0+.35*u)); lens=26
    elif t<14.6: u=sm(t,9.6,11.2); pos=Vector((HX+.95,HY+mix(6.6,4.4,u),1.6)); tgt=Vector((HX+.62,HY,1.22)); lens=36
    elif t<18.5: pos=Vector((HX+.85,HY+4.5-.2*sm(t,14.6,17),1.55)); tgt=Vector((HX+.6,HY,1.22)); lens=36
    elif t<21.6: u=sm(t,18.5,21.6); pos=Vector((BX-.35,HY+3.0-.4*u,1.65)); tgt=Vector((BX-.12,HY-.2,1.42)); lens=38
    elif t<24.6: u=sm(t,21.6,24.6); pos=Vector((HX+.35,HY+2.5-.3*u,1.6)); tgt=Vector((HX+.05,HY,1.42)); lens=40
    else: u=sm(t,24.6,28.2); pos=Vector((HX+1.6,HY+5.6+.8*u,1.25)); tgt=Vector((HX+.6,HY,1.95)); lens=28
    fill.location=Vector((HX+3.4,HY+5.5,4.2)); fill.rotation_euler=(Vector((HX+.5,HY,1.2))-fill.location).to_track_quat('-Z','Y').to_euler()
    cam.location=pos+hh; cam.rotation_euler=(tgt-pos).to_track_quat('-Z','Y').to_euler(); cam.data.lens=lens
def shoot(t,path):
    update(t); S.render.filepath=path; bpy.ops.render.render(write_still=True)
def merge_static():
    anim=set()
    for ch in (hero,uncle,boy,aunty): anim.add(ch.root)
    anim|={bike,bus,*[c for c,_ in crows]}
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
