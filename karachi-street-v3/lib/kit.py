"""Modular Karachi mohalla: buildings, shops, dhaba, vehicles, street furniture, sky. Everything is original geometry."""
import bpy,bmesh,os,random,math
import numpy as np
from math import sin,cos,pi,radians as R
from mathutils import Vector as Ve,Matrix as Mx
from puppet import mat,cloth,nodes,col
TX=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'textures')
rnd=random.Random(5); U=rnd.uniform
STATIC=[]   # objects to be merged
def new(name,me,m=None,parent=None,static=True):
    o=bpy.data.objects.new(name,me); col().objects.link(o); o.parent=parent
    if m: me.materials.append(m)
    if static and parent is None: STATIC.append(o)
    return o
def box(c,s,m,parent=None,bev=0,rot=(0,0,0),static=True):
    x,y,z=[k/2 for k in s]; v=[(a*x,b*y,d*z) for a in(-1,1) for b in(-1,1) for d in(-1,1)]; f=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    me=bpy.data.meshes.new('box'); me.from_pydata(v,[],f)
    if bev:
        bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.bevel(bm,geom=bm.edges[:],offset=min(bev,min(s)*.45),segments=2,profile=.6,affect='EDGES'); bm.to_mesh(me); bm.free()
    o=new('box',me,m,parent,static); o.location=c; o.rotation_euler=rot
    if bev: me.shade_auto_smooth(use_auto_smooth=True,angle=.7) if hasattr(me,'shade_auto_smooth') else me.shade_smooth()
    return o
def cyl(c,r1,r2,h,m,parent=None,rot=(0,0,0),n=16,static=True):
    bm=bmesh.new(); bmesh.ops.create_cone(bm,cap_ends=True,segments=n,radius1=r1,radius2=max(1e-4,r2),depth=h); me=bpy.data.meshes.new('cyl'); bm.to_mesh(me); bm.free(); o=new('cyl',me,m,parent,static); o.location=c; o.rotation_euler=rot
    for p in me.polygons: p.use_smooth=len(p.vertices)==4
    return o
def ball(c,r,m,parent=None,s=(1,1,1),n=14,static=True):
    bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=n,v_segments=n//2+1,radius=r); me=bpy.data.meshes.new('ball'); bm.to_mesh(me); bm.free(); o=new('ball',me,m,parent,static); o.location=c; o.scale=s; me.shade_smooth(); return o
def tor(c,r,r2,m,parent=None,rot=(0,0,0),A=28,B=8,static=True):
    v=[((r+r2*cos(2*pi*j/B))*cos(2*pi*i/A),(r+r2*cos(2*pi*j/B))*sin(2*pi*i/A),r2*sin(2*pi*j/B)) for i in range(A) for j in range(B)]; f=[(i*B+j,((i+1)%A)*B+j,((i+1)%A)*B+(j+1)%B,i*B+(j+1)%B) for i in range(A) for j in range(B)]
    me=bpy.data.meshes.new('tor'); me.from_pydata(v,[],f); me.shade_smooth(); o=new('tor',me,m,parent,static); o.location=c; o.rotation_euler=rot; return o
def pipe(pts,r,m,parent=None,static=True,res=3):
    c=bpy.data.curves.new('p','CURVE'); c.dimensions='3D'; c.bevel_depth=r; c.bevel_resolution=res; sp=c.splines.new('POLY'); sp.points.add(len(pts)-1)
    for i,p in enumerate(pts): sp.points[i].co=(*p,1)
    o=bpy.data.objects.new('p',c); col().objects.link(o); c.materials.append(m); o.parent=parent; c.splines[0].use_smooth=True
    if static and parent is None: STATIC.append(o)
    return o
def bez(P,n=14):
    P=[Ve(p) for p in P]; out=[]
    for i in range(n+1):
        u=i/n; Q=P[:]
        while len(Q)>1: Q=[a.lerp(b,u) for a,b in zip(Q,Q[1:])]
        out.append(tuple(Q[0]))
    return out
def loft(sections,m,parent=None,static=True,cap=True,name='loft'):
    """sections: list of closed rings (same length) -> smooth body shell"""
    n=len(sections[0]); v=[p for s in sections for p in s]; f=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(len(sections)-1) for j in range(n)]
    if cap: f+=[tuple(range(n))[::-1],tuple((len(sections)-1)*n+j for j in range(n))]
    me=bpy.data.meshes.new(name); me.from_pydata(v,[],f); bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free(); me.shade_smooth(); return new(name,me,m,parent,static)
def rr(w,h,e=.7,n=20): return [(w*math.copysign(abs(cos(a))**e,cos(a)),h*math.copysign(abs(sin(a))**e,sin(a))) for a in [2*pi*i/n for i in range(n)]]
def img(name,rough=.6,emit=0,alpha=False,coat=0):
    k='img_'+name
    if k in bpy.data.materials: return bpy.data.materials[k]
    m=mat(k,(1,1,1),rough,coat=coat); nt,b=nodes(m); t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(f'{TX}/{name}.png'); nt.links.new(t.outputs[0],b.inputs['Base Color'])
    if emit is not None: nt.links.new(t.outputs[0],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=emit; m.cycles.emission_sampling='NONE'
    if alpha: nt.links.new(t.outputs[1],b.inputs['Alpha'])
    return m
def quad(c,w,h,m,rot=(R(90),0,0),parent=None,static=True):
    me=bpy.data.meshes.new('q'); me.from_pydata([(-w/2,-h/2,0),(w/2,-h/2,0),(w/2,h/2,0),(-w/2,h/2,0)],[],[(0,1,2,3)]); uv=me.uv_layers.new(name='uv'); 
    for i,p in enumerate(((0,0),(1,0),(1,1),(0,1))): uv.data[i].uv=p
    o=new('q',me,m,parent,static); o.location=c; o.rotation_euler=rot; return o
PH=os.path.join(TX,'polyhaven')
def surface(name,c,dirt=(.06,.045,.03),amt=.6,sc=1.,rough=.9,streak=.3,patch=None,tex=None,tsc=.5):
    """weathered plaster/concrete: world-space stains, rain streaks, peeling patches; uses a CC0 Poly Haven scan when downloaded"""
    if name in bpy.data.materials: return bpy.data.materials[name]
    m=mat(name,c,rough,spec=.25); nt,b=nodes(m); L=nt.links.new; N=nt.nodes.new; tc=N('ShaderNodeTexCoord'); mp=N('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(sc,sc,sc*streak); L(tc.outputs['Object'],mp.inputs[0])
    n=N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=1.7; n.inputs['Detail'].default_value=8; n.inputs['Roughness'].default_value=.62; L(mp.outputs[0],n.inputs[0]); r=N('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=.42; r.color_ramp.elements[1].position=.74; r.color_ramp.elements[0].color=(0,0,0,1); r.color_ramp.elements[1].color=(amt,amt,amt,1); L(n.outputs[0],r.inputs[0])
    mx=N('ShaderNodeMix'); mx.data_type='RGBA'; mx.inputs[6].default_value=(*c,1); mx.inputs[7].default_value=(*dirt,1); L(r.outputs[0],mx.inputs[0]); out=mx.outputs[2]
    if patch:
        n2=N('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value=.9; n2.inputs['Detail'].default_value=10; n2.inputs['Roughness'].default_value=.7; L(tc.outputs['Object'],n2.inputs[0]); r2=N('ShaderNodeValToRGB'); r2.color_ramp.elements[0].position=.63; r2.color_ramp.elements[1].position=.645; L(n2.outputs[0],r2.inputs[0]); m2=N('ShaderNodeMix'); m2.data_type='RGBA'; L(r2.outputs[0],m2.inputs[0]); L(out,m2.inputs[6]); m2.inputs[7].default_value=(*patch,1); out=m2.outputs[2]
    bp=N('ShaderNodeBump'); bp.inputs['Strength'].default_value=.35; bp.inputs['Distance'].default_value=.02
    f=lambda k:os.path.join(PH,f'{tex}_{k}.jpg')
    if tex and os.path.exists(f('diff')):
        mm=N('ShaderNodeMapping'); mm.inputs['Scale'].default_value=(tsc,)*3; L(tc.outputs['Object'],mm.inputs[0]); 
        t=N('ShaderNodeTexImage'); t.image=bpy.data.images.load(f('diff'),check_existing=True); t.projection='BOX'; t.projection_blend=.2; L(mm.outputs[0],t.inputs[0]); hs=N('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value=.55; hs.inputs['Value'].default_value=1.9; L(t.outputs[0],hs.inputs['Color']); mu=N('ShaderNodeMix'); mu.data_type='RGBA'; mu.blend_type='MULTIPLY'; mu.inputs[0].default_value=.75; L(out,mu.inputs[6]); L(hs.outputs[0],mu.inputs[7]); out=mu.outputs[2]; L(t.outputs[0],bp.inputs['Height'])
    else:
        n3=N('ShaderNodeTexNoise'); n3.inputs['Scale'].default_value=22; n3.inputs['Detail'].default_value=6; L(tc.outputs['Object'],n3.inputs[0]); L(n3.outputs[0],bp.inputs['Height'])
    L(out,b.inputs['Base Color']); L(bp.outputs[0],b.inputs['Normal']); return m
LAMPS=[]  # (light object, energy, group y, kind)
EMIT=[]   # (material, strength, y)
def lamp(kind,c,colr,e,size=.3,to=None,y=None,tag='grid',parent=None):
    l=bpy.data.lights.new('l',kind); l.color=colr; l.energy=e; o=bpy.data.objects.new('l',l); col().objects.link(o); o.location=c; o.parent=parent
    if kind=='AREA': l.size=size
    elif kind!='SUN': l.shadow_soft_size=size
    if to is not None: o.rotation_euler=(Ve(to)-Ve(c)).to_track_quat('-Z','Y').to_euler()
    if tag: LAMPS.append((o,e,c[1] if y is None else y,tag))
    return o
def glow(name,c,e,y):
    m=mat(name,c,.5,emit=e); 
    if not any(q[0] is m for q in EMIT): EMIT.append((m,e,y))
    return m
WARM=(1,.68,.36); COOL=(.78,.9,1)
def shop(sx,y,w,kind,sign,op=True,cool=False):
    """ground-floor bay; sx=-1 left side. facade plane x=sx*5"""
    fx=sx*5.0; rz=R(90) if sx<0 else R(-90); steel=mat('steel',(.55,.56,.58),.3,.9); frame=mat('frame',(.12,.11,.10),.5); yg=round(y)
    if op:
        d=2.6; wall=surface('shopwall',(.55,.62,.55),amt=.4); box((fx+sx*d,y,1.5),(.1,w,3),wall); box((fx+sx*d/2,y-w/2+.04,1.5),(d,.08,3),wall); box((fx+sx*d/2,y+w/2-.04,1.5),(d,.08,3),wall); box((fx+sx*d/2,y,.08),(d,w,.16),surface('shopfloor',(.4,.38,.35),amt=.5)); box((fx+sx*d/2,y,2.98),(d,w,.06),wall)
        quad((fx+sx*(d-.32),y,1.55),w-.3,2.5,img('tiles' if sign=='chai' else 'shelf',.5,emit=.0),(R(90),0,rz)); quad((fx+sx*1.2,y+(w/2-.1),1.5),2.1,2.3,img('tiles' if sign=='chai' else 'shelf',.5,emit=.0),(R(90),0,0)) ; quad((fx+sx*1.2,y-(w/2-.1),1.5),2.1,2.3,img('tiles' if sign=='chai' else 'shelf',.5,emit=.0),(R(90),0,R(180)))
        tm=glow(f'tube_{sx}_{yg}',COOL if cool else WARM,9,y); cyl((fx+sx*1.0,y,2.88),.022,.022,min(1.2,w*.4),tm,rot=(R(90),0,0)); lamp('AREA',(fx+sx*.9,y,2.82),COOL if cool else WARM,95,1.1,to=(fx-sx*.6,y,.2)); 
        box((fx+sx*.35,y-w*.12,.62),(.55,w*.62,.92),mat('counter'+kind,{'k':(.55,.12,.08),'m':(.08,.2,.4),'p':(.05,.35,.26),'b':(.5,.3,.05)}.get(kind,(.3,.3,.3)),.35,coat=.3),bev=.02); box((fx+sx*.35,y-w*.12,1.1),(.62,w*.66,.05),steel,bev=.01)
        for i in range(int(w*2.2)): cyl((fx+sx*.3,y-w*.4+i*.26,1.24),.075,.075,.22,mat('jar%d'%(i%5),[(.85,.3,.08),(.8,.65,.1),(.3,.55,.2),(.75,.2,.3),(.85,.8,.7)][i%5],.2,coat=.8),n=12)
        cyl((fx-sx*.02,y,3.02),.13,.13,w-.1,steel,rot=(R(90),0,0))
        if kind in('k','p'):   # hanging sachets of chips / supari
            for i in range(int(w*3)): 
                for q in range(4): box((fx-sx*.06,y-w*.45+i*.31,2.75-q*.2),(.03,.17,.18),mat('sach%d'%((i+q)%6),[(.8,.08,.08),(.05,.3,.7),(.9,.6,.05),(.1,.5,.2),(.85,.35,.05),(.5,.1,.5)][(i+q)%6],.25,.2,coat=.4),rot=(0,0,U(-.25,.25)))
    else:
        sh=surface('shutter%d'%rnd.randint(0,2),[(.18,.26,.3),(.3,.31,.3),(.13,.24,.2)][rnd.randint(0,2)],amt=.55,rough=.5); n=22
        for i in range(n): box((fx-sx*.01,y,.2+i*2.75/n),(.05,w-.25,2.75/n*.86),sh,bev=.01)
        for q in(-1,1): box((fx+sx*.5,y+q*(w/2-.06),1.5),(1,.12,3),surface('pillar',(.5,.47,.42)))
        box((fx-sx*.05,y,.32),(.05,.3,.05),steel)
    if sign: 
        ly=max(3.45,3.55); g=img(sign,.45,emit=.55); EMIT.append((g,.55,y)) if not any(q[0] is g for q in EMIT) else None
        box((fx-sx*.10,y,ly),(.12,w-.1,.86),frame,bev=.01); quad((fx-sx*.17,y,ly),w-.2,.78,g,(R(82),0,rz)); 
        for q in(-.28,.28): pipe([(fx-sx*.1,y+q*w,ly+.44),(fx-sx*.45,y+q*w,ly+.62),(fx-sx*.62,y+q*w,ly+.5)],.012,frame); ball((fx-sx*.63,y+q*w,ly+.45),.05,glow(f'spot{yg}{sx}',WARM,14,y))
COLS=[(.62,.47,.30),(.48,.55,.50),(.66,.57,.42),(.42,.50,.58),(.60,.38,.30),(.60,.60,.55),(.55,.50,.36)]
def building(sx,y0,w,floors,ci,shops):
    fx=sx*5.0; y=y0+w/2; H=3.95+floors*2.9; wall=surface(f'plaster{ci}',COLS[ci],amt=.62,patch=(.33,.27,.22),tex='painted_plaster_wall' ,tsc=.35); trim=surface('trim',(.56,.52,.45),amt=.6); iron=mat('iron',(.05,.05,.055),.45,.6); rz=R(90) if sx<0 else R(-90)
    box((fx+sx*3.2,y,3.95+(floors*2.9)/2),(6.4,w-.06,floors*2.9),wall); box((fx+sx*.1,y,3.98),(1.0,w,.16),trim,bev=.02); box((fx+sx*4.9,y,2),(3.4,w-.06,3.95),wall)
    for q,(sw,kind,sign,op) in enumerate(shops):
        yy=y0+w*(q+.5)/len(shops); shop(sx,yy,w/len(shops)-.12,kind,sign,op,cool=(q+ci)%2==0)
    for q in range(len(shops)+1): box((fx+sx*.05,y0+w*q/len(shops),1.97),(.34,.24,3.95),wall,bev=.015)
    nb=max(2,round(w/2.9))
    for f in range(floors):
        z=3.95+f*2.9
        style=(ci+f)%3
        for k in range(nb):
            wy=y0+w*(k+.5)/nb; lit=rnd.random()<.62; ww,wh=(1.25,1.35) if style!=1 else (1.0,1.9); wz=z+1.62 if style!=1 else z+1.2
            box((fx-sx*.03,wy,wz),(.16,ww+.2,wh+.2),trim,bev=.02); tint=[(1,.70,.38),(.95,.85,.62),(.7,.88,1)][rnd.randint(0,2)]; g=glow(f'win{rnd.randint(0,2)}_{round(y/6)}',tint,2.2,y) if lit else mat('glass',(.03,.04,.05),.08,coat=.5)
            box((fx-sx*.075,wy,wz),(.06,ww,wh),g)
            for q in(-.5,0,.5): box((fx-sx*.12,wy+q*ww*.98,wz),(.05,.05,wh+.05),mat('wood%d'%(ci%3),[(.22,.11,.05),(.07,.2,.17),(.3,.27,.22)][ci%3],.6))
            if lit and rnd.random()<.6: box((fx-sx*.115,wy+U(-.3,.3),wz+.1),(.02,ww*.42,wh*.94),cloth('curt%d'%rnd.randint(0,3),[(.45,.12,.10),(.12,.25,.3),(.5,.4,.2),(.3,.15,.3)][rnd.randint(0,3)]))
            for q in range(6): box((fx-sx*.17,wy-ww/2+ww*(q+.5)/6,wz),(.014,.014,wh),iron)
            box((fx-sx*.32,wy,wz+wh/2+.2),(.6,ww+.35,.06),trim,rot=(0,sx*R(-9),0))
            if style!=1 and rnd.random()<.45: ac(fx-sx*.42,wy+.1,wz-1.0,sx)
        if style==1 or (style==0 and f%2==0):   # balcony
            box((fx-sx*.5,y,z+.03),(1.1,w-.5,.13),trim,bev=.02); box((fx-sx*1.02,y,z+1.03),(.05,w-.5,.05),iron)
            for q in range(int((w-.5)/.16)): box((fx-sx*1.02,y-w/2+.27+q*.16,z+.55),(.016,.016,.95),iron)
            hang=rnd.random()
            if hang<.75:
                for q in range(int(w*1.0)):
                    if rnd.random()<.75: laundry(fx-sx*1.06,y-w/2+.6+q*.85,z+1.05,sx)
            for q in range(rnd.randint(1,3)): plant(fx-sx*.8,y+U(-w/2+.5,w/2-.5),z+.1)
        else:
            if rnd.random()<.7: pipe([(fx-sx*.1,y0+.5,z),(fx-sx*.1,y0+.5,z+2.9)],.05,mat('pvc',(.45,.45,.42),.6))
    box((fx+sx*.1,y,H+.45),(.2,w,.9),wall); tank(fx+sx*U(2,3.4),y+U(-1,1),H); 
    pipe([(fx+sx*1.2,y-1.4,H),(fx+sx*1.2,y-1.4,H+2.4)],.02,iron); 
    for q in range(5): pipe([(fx+sx*(1.2-.4+.03*q),y-1.4,H+2.4-q*.13),(fx+sx*(1.2+.4-.03*q),y-1.4,H+2.4-q*.13)],.008,iron)
    if rnd.random()<.8: o=cyl((fx+sx*.9,y+1.6,H+1.2),.02,.42,.16,mat('dish',(.6,.6,.58),.5),rot=(R(50),R(20),0),n=20)
def ac(x,y,z,sx):
    w=mat('acw',(.62,.62,.58),.5); box((x,y,z),(.42,.82,.58),w,bev=.03); tor((x-sx*.215,y-.1,z),.2,.012,mat('dark',(.02,.02,.022),.6),rot=(0,R(90),0)); cyl((x-sx*.2,y-.1,z),.19,.19,.03,mat('dark',(.02,.02,.022),.6),rot=(0,R(90),0)); pipe([(x,y+.3,z-.3),(x+sx*.1,y+.34,z-1.2)],.014,mat('dark',(.02,.02,.022),.6))
def laundry(x,y,z,sx):
    c=cloth('ln%d'%rnd.randint(0,6),[(.6,.08,.08),(.08,.2,.5),(.75,.6,.12),(.65,.63,.58),(.1,.4,.25),(.6,.25,.4),(.3,.35,.4)][rnd.randint(0,6)]); w,h=U(.45,.75),U(.6,1.0); v=[];f=[];a=U(0,6)
    for i in range(9):
        for j in range(7): u=j/6; v.append((-sx*(.02+.035*sin(i*1.4+a)*u+.02*u),(i/8-.5)*w*(1-.06*sin(u*pi)),-h*u))
    for i in range(8):
        for j in range(6): f.append((i*7+j,i*7+7+j,i*7+8+j,i*7+1+j))
    me=bpy.data.meshes.new('ln'); me.from_pydata(v,[],f); me.shade_smooth(); o=new('ln',me,c); o.location=(x,y,z)
def plant(x,y,z):
    cyl((x,y,z+.13),.10,.14,.26,mat('terra',(.38,.14,.07),.8),n=12); g=mat('leaf%d'%rnd.randint(0,1),[(.05,.2,.04),(.09,.26,.05)][rnd.randint(0,1)],.5)
    for i in range(16): a=U(0,6.28); ball((x+.1*cos(a),y+.1*sin(a),z+.36+U(-.06,.22)),.09,g,None,(1.5,.5,.35)).rotation_euler=(U(-1,1),U(-1,1),a)
def tank(x,y,z):
    c=mat('tank%d'%rnd.randint(0,1),[(.05,.17,.42),(.06,.06,.065)][rnd.randint(0,1)],.5); cyl((x,y,z+.95),.62,.62,1.2,c,n=24); cyl((x,y,z+1.65),.62,.2,.22,c,n=24); cyl((x,y,z+1.82),.21,.21,.12,c,n=16); 
    for q in range(4): tor((x,y,z+.5+q*.3),.625,.018,c)
    box((x,y,z+.17),(1.4,1.4,.34),surface('trim',(.56,.52,.45)))
def wires(poles):
    w=mat('wire',(.012,.012,.014),.6)
    for sx in(-1,1):
        for a,b in zip(poles,poles[1:]):
            for k in range(6):
                P=Ve((sx*(3.75+.16*(k%3)),a,6.1-.17*k)); Q=Ve((sx*(3.75+.16*(k%3)),b,6.1-.17*k)); s=U(.35,1.0); pipe([tuple(P.lerp(Q,i/14)-Ve((0,0,s*4*(i/14)*(1-i/14)))) for i in range(15)],.011,w,res=0)
        for a in poles:
            for k in range(5): Q=(sx*5.1,a+U(-3,3),U(4.4,7.2)); P=(sx*3.8,a,U(5.4,6.1)); pipe(bez([P,((P[0]+Q[0])/2,(P[1]+Q[1])/2,min(P[2],Q[2])-U(.2,.7)),Q],8),.009,w,res=0)
    for a in poles:
        for k in range(3): P=(-3.8,a,6-.15*k); Q=(3.8,a+U(-3,3),6-.1*k); pipe(bez([P,(U(-1,1),a,U(4.2,5.0)),Q],14),.010,w,res=0)
def pole(sx,y,light=True):
    c=surface('polec',(.36,.36,.35),amt=.5); x=sx*3.8; cyl((x,y,3.4),.13,.09,6.8,c,n=12); box((x,y,6.05),(1.1,.09,.09),c); box((x,y,5.5),(.9,.08,.08),c)
    for q in(-.4,-.15,.15,.4): cyl((x+q,y,6.16),.035,.025,.13,mat('ceram',(.35,.12,.06),.25,coat=.5),n=10)
    box((x-sx*.0,y-.2,2.2),(.3,.2,.45),mat('meter',(.30,.32,.33),.5,.4),bev=.02); w=mat('wire',(.012,.012,.014),.6)
    for q in range(3): tor((x-.02,y-.13,4.6+q*.1),.19+.03*q,.014,w,rot=(R(82+q*6),0,0))
    if light:
        pipe(bez([(x,y,6.3),(x-sx*.5,y,7.0),(x-sx*1.4,y,6.95)],8),.035,c); box((x-sx*1.55,y,6.93),(.5,.17,.09),mat('steel',(.55,.56,.58),.3,.9),bev=.03); g=glow(f'street{round(y)}',(1,.72,.40),26,y); box((x-sx*1.55,y,6.875),(.4,.12,.03),g); lamp('SPOT',(x-sx*1.55,y,6.8),(1,.70,.38),520,.12,to=(x-sx*1.9,y,0)).data.spot_size=R(130)
def road():
    a=surface('asphalt',(.075,.074,.078),(.028,.026,.024),.8,.55,.82,1,patch=(.105,.10,.095),tex='asphalt_02',tsc=.3); side=surface('pave',(.34,.31,.27),(.10,.08,.06),.75,.8,.9,1,tex='cobblestone_floor_08',tsc=.4)
    box((0,20,-.05),(7.6,130,.1),a)
    for sx in(-1,1):
        box((sx*4.55,20,.06),(1.7,130,.16),side)
        for i in range(-30,60): box((sx*3.68,i*1.02,.075),(.18,.98,.19),surface('kerbY',(.62,.42,.06),amt=.7) if i%2 else surface('kerbB',(.05,.05,.05),(.2,.17,.13),.6),bev=.025)
        box((sx*3.5,20,.004),(.26,130,.01),mat('drain',(.028,.026,.018),.12,spec=.6))
    puddles=[(1.7,-1.6,.75),(-2.5,3.6,.6),(2.4,5.2,.9),(.6,9,.55),(-1.4,-4.2,.6),(2.6,-6,.7),(-2.6,13,.8)]; wm=mat('water',(.022,.022,.02),.03,spec=.7)
    for x,y,r in puddles:
        ph=[U(0,6) for _ in range(4)]; n=36; v=[(0,0,0)]+[((r*(1+.2*sin(2*t+ph[0])+.14*sin(3*t+ph[1])+.06*sin(7*t+ph[2])))*cos(t)*1.0,(r*(1+.2*sin(2*t+ph[0])+.14*sin(3*t+ph[1])+.06*sin(7*t+ph[2])))*sin(t)*.62,0) for t in [2*pi*i/n for i in range(n)]]; me=bpy.data.meshes.new('pud'); me.from_pydata(v,[],[(0,1+i,1+(i+1)%n) for i in range(n)]); new('pud',me,wm).location=(x,y,.004)
    tor((1.7,-1.0,.012),.33,.03,mat('rust',(.18,.08,.035),.8)); cyl((1.7,-1.0,.012),.33,.33,.02,mat('rust',(.18,.08,.035),.8),n=26)
    lm=[mat('lit%d'%i,c,.7) for i,c in enumerate([(.6,.58,.52),(.55,.08,.06),(.08,.25,.5),(.65,.5,.1),(.35,.24,.13)])]
    for i in range(60): sx=rnd.choice([-1,1]); box((sx*(3.3-abs(rnd.gauss(0,.55))),U(-10,34),.02),(U(.06,.15),U(.05,.12),.012),rnd.choice(lm),rot=(U(-.4,.4),U(-.4,.4),U(0,6)))
def trash(x,y,n,r=.5,z=.14):
    ms=[mat('bagk',(.018,.018,.022),.28),mat('bagb',(.08,.22,.45),.32),mat('bagw',(.5,.5,.47),.38),mat('bagk',(.018,.018,.022),.28)]
    for i in range(n):
        a=U(0,6.28); q=r*rnd.random()**.6; rr_=U(.12,.22); o=ball((x+q*cos(a),y+q*sin(a),z+rr_*.6+.18*(1-q/r)*(i%2)),rr_,rnd.choice(ms),None,(U(.9,1.15),U(.9,1.15),U(.65,.85)),n=16)
        for v in o.data.vertices: v.co*=1+.09*sin(v.co.x*60+i)*sin(v.co.z*50)
    for i in range(3): box((x+U(-r,r),y+U(-r,r),z+.12),(U(.25,.4),U(.2,.35),U(.16,.26)),mat('cardb',(.36,.23,.12),.9),rot=(0,0,U(0,3)),bev=.006)
def dhaba(y=3.4):
    """tea stall that spills onto the left pavement"""
    st=mat('steel',(.55,.56,.58),.3,.9); wd=surface('woodd',(.24,.12,.055),(.05,.03,.02),.6,3,.7,.2); x=-4.35
    box((x,y-.55,.58),(.8,1.9,.88),surface('stall',(.10,.30,.32),(.06,.05,.04),.55,2,.55),bev=.02); box((x,y-.55,1.05),(.9,2.0,.05),st,bev=.01); quad((x+.41,y-.55,.62),1.8,.62,img('cart',.5),(R(90),0,R(90)))
    kettle(x+.05,y-.15,1.08,.17); kettle(x+.02,y-.72,1.08,.13); g=glow('flame',(.25,.45,1),6,99); EMIT[:]=[e for e in EMIT if e[0] is not g]
    for q in(-.15,-.72): tor((x+.04,y+q,1.09),.1,.012,g)
    for i in range(9): cyl((x+.2+.09*(i%3),y-1.35+.10*(i//3),1.13),.032,.026,.085,mat('cup',(.62,.42,.25),.15,coat=1),n=12)
    quad((-4.93,y+1.35,1.9),.62,.86,img('menu',.7,emit=0),(R(90),0,R(90)))
    tarp=cloth('tarp',(.50,.10,.05),(.33,.06,.03)); v=[];f=[]; nx,ny=8,16
    for i in range(nx+1):
        for j in range(ny+1): u=i/nx;w=j/ny; v.append((-4.95+1.75*u,y-1.9+3.9*w,2.80-.36*u-.10*sin(pi*w*3)**2*u-.09*sin(pi*u)))
    for i in range(nx):
        for j in range(ny): f.append((i*(ny+1)+j,(i+1)*(ny+1)+j,(i+1)*(ny+1)+j+1,i*(ny+1)+j+1))
    me=bpy.data.meshes.new('tarp'); me.from_pydata(v,[],f); me.shade_smooth(); new('tarp',me,tarp)
    for q in(-1.85,1.95): cyl((-3.25,y+q,1.35),.028,.028,2.5,mat('bamboo',(.42,.30,.14),.6),n=10)
    bl=glow('fairy',(1,.62,.22),18,y)
    for i in range(22): u=i/21; ball((-3.2,y-1.85+3.8*u,2.50-.16*sin(pi*((u*3)%1))),.022,bl,n=8)
    ball((-4.1,y-.4,2.35),.05,glow('dbulb',WARM,30,y)); pipe([(-4.1,y-.4,2.4),(-4.1,y-.4,2.75)],.006,mat('wire',(.012,.012,.014),.6)); lamp('POINT',(-4.0,y-.4,2.25),(1,.64,.32),120,.06)
    charpai(-4.2,y+2.9)
    for q,(a,b) in enumerate(((-3.9,y+.95),(-3.05,y+1.35),(-4.3,y+1.6))): stool(a,b)
    box((-3.75,y+1.35,.52),(.5,.5,.035),wd,bev=.01); [box((-3.75+a*.2,y+1.35+b*.2,.33),(.035,.035,.38),wd) for a in(-1,1) for b in(-1,1)]; cyl((-3.72,y+1.3,.58),.032,.026,.085,mat('cup',(.62,.42,.25),.15,coat=1),n=12)
def kettle(x,y,z,r):
    k=mat('kettle',(.62,.60,.56),.28,.95); ball((x,y,z+r*.85),r,k,None,(1,1,.85),n=22); cyl((x,y,z+r*1.6),r*.45,r*.3,r*.25,k); ball((x,y,z+r*1.85),r*.13,k); pipe(bez([(x+r*.7,y,z+r*.7),(x+r*1.4,y,z+r*.9),(x+r*1.6,y,z+r*1.6)],8),r*.13,k); pipe(bez([(x-r*.6,y,z+r*1.4),(x-r*.2,y,z+r*2.9),(x+r*.55,y,z+r*1.4)],10),r*.06,mat('dark',(.02,.02,.022),.6))
def stool(x,y,parent=None):
    w=mat('stool',(.45,.07,.05),.45,coat=.3); cyl((x,y,.56),.17,.17,.04,w,parent,n=20); [pipe([(x+.12*a,y+.12*b,.55),(x+.17*a,y+.17*b,.14)],.013,mat('steel',(.55,.56,.58),.3,.9),parent) for a in(-1,1) for b in(-1,1)]
def charpai(x,y):
    w=mat('cpw',(.30,.15,.06),.55); L,W_=1.85,.85; z=.56
    for a in(-1,1):
        pipe([(x+a*W_/2,y-L/2,z),(x+a*W_/2,y+L/2,z)],.03,w); pipe([(x-W_/2,y+a*L/2,z),(x+W_/2,y+a*L/2,z)],.03,w)
        for b in(-1,1): cyl((x+a*W_/2,y+b*L/2,.38),.03,.045,.5,w,n=12)
    r=mat('rope',(.62,.50,.30),.9)
    for i in range(22): u=i/21-.5; pipe([(x-W_/2,y+u*L,z+.01),(x,y+u*L,z-.035),(x+W_/2,y+u*L,z+.01)],.008,r,res=0)
    for i in range(10): u=i/9-.5; pipe([(x+u*W_,y-L/2,z+.005),(x+u*W_,y,z-.03),(x+u*W_,y+L/2,z+.005)],.008,r,res=0)
def thela(x,y,rz=0):
    """fruit cart"""
    p=bpy.data.objects.new('thela',None); col().objects.link(p); p.location=(x,y,0); p.rotation_euler=(0,0,rz); wd=surface('woodd',(.24,.12,.055)); 
    box((0,0,.82),(1.0,1.9,.08),wd,p); 
    for a in(-1,1): quad((a*.51,0,.80),1.9,.26,img('cart',.5),(R(90),0,R(90)*a),p); box((a*.5,0,.95),(.04,1.9,.2),wd,p)
    for a in(-1,1):
        for b in(-.6,.6): wheel(p,(a*.45,b,.30),.30,.035,8)
    for q,(c,r) in enumerate((((.75,.28,.02),.05),((.7,.06,.04),.045),((.75,.6,.08),.04),((.25,.45,.08),.055))):
        m=mat('fruit%d'%q,c,.38,coat=.3); yy=-.7+q*.46
        for l in range(4):
            k=5-l
            for i in range(k):
                for j in range(k-1): ball((-.36+l*r+i*r*2.02+.02,yy-.13+l*r+j*r*2.02,.90+l*r*1.5),r,m,p,n=10)
    for a in(-1,1):
        for b in(-.9,.9): cyl((a*.46,b,1.5),.015,.015,1.3,mat('bamboo',(.42,.30,.14),.6),p,n=8)
    c=cloth('umb',(.1,.3,.42),(.06,.2,.3)); v=[(-.62+1.24*i/8,-1.05+2.1*j/8,2.2+.16*sin(pi*i/8)-.03*sin(pi*j/8*4)**2) for i in range(9) for j in range(9)]; me=bpy.data.meshes.new('u'); me.from_pydata(v,[],[(i*9+j,i*9+9+j,i*9+10+j,i*9+1+j) for i in range(8) for j in range(8)]); me.shade_smooth(); new('u',me,c,p); return p
def wheel(parent,c,r,w,sp=16,rim=None,static=False):
    e=bpy.data.objects.new('wheel',None); col().objects.link(e); e.parent=parent; e.location=c; ty=mat('tyre',(.018,.018,.019),.75); st=rim or mat('chrome',(.72,.72,.74),.16,1)
    tor((0,0,0),r-w,w,ty,e,(0,R(90),0),A=40,B=10); 
    for i in range(36): a=2*pi*i/36; box((0,(r-.004)*cos(a),(r-.004)*sin(a)),(w*1.5,.014,.012),ty,e,rot=(a+pi/2,0,0))
    tor((0,0,0),r-w*1.95,w*.34,st,e,(0,R(90),0),A=36,B=8); cyl((0,0,0),w*1.0,w*1.0,.13,st,e,(0,R(90),0))
    for i in range(sp): a=2*pi*i/sp; s=(1 if i%2 else -1)*.035; pipe([(s,.02*cos(a),.02*sin(a)),(0,(r-w*2)*cos(a+.25),(r-w*2)*sin(a+.25))],.0022,st,e,res=0)
    return e
def motorbike():
    """70cc commuter, forward = -Y, wheelbase 1.2 m. returns dict of parts"""
    p=bpy.data.objects.new('bike',None); col().objects.link(p); red=mat('bikered',(.42,.012,.012),.22,coat=1); ch=mat('chrome',(.72,.72,.74),.16,1); bk=mat('bkblack',(.018,.018,.02),.42); al=mat('alloy',(.42,.42,.43),.38,.9); seat=mat('seat',(.022,.021,.022),.55,bump=(90,.2)); r=.29
    fw=wheel(p,(0,-.62,r),r,.045,20); rw=wheel(p,(0,.58,r),r,.05,20)
    # steering group so the bars can turn
    st=bpy.data.objects.new('steer',None); col().objects.link(st); st.parent=p; st.location=(0,-.40,.80)
    def sloc(v): return (v[0],v[1]+.40,v[2]-.80)
    fw.parent=st; fw.location=sloc((0,-.62,r))
    for x in(-.075,.075): pipe([sloc((x,-.62,r)),sloc((x,-.52,.55)),sloc((x*.9,-.41,.88))],.018,ch,st); cyl(sloc((x,-.555,.45)),.028,.028,.22,bk,st,rot=(R(-20),0,0))
    pipe([sloc(q) for q in bez([(-.34,-.27,1.02),(-.30,-.36,1.04),(-.12,-.40,.94),(0,-.40,.92),(.12,-.40,.94),(.30,-.36,1.04),(.34,-.27,1.02)],16)],.011,ch,st)
    for x in(-1,1):
        cyl(sloc((x*.335,-.285,1.02)),.018,.018,.12,bk,st,rot=(0,R(90),R(x*-22))); pipe([sloc((x*.28,-.38,1.04)),sloc((x*.36,-.35,1.03))],.005,ch,st)
        pipe([sloc((x*.22,-.37,1.03)),sloc((x*.27,-.37,1.2))],.005,ch,st); cyl(sloc((x*.29,-.37,1.24)),.05,.05,.014,bk,st,rot=(R(90),0,0),n=22); cyl(sloc((x*.29,-.361,1.24)),.044,.044,.004,mat('mirror',(.8,.82,.85),.02,1),st,rot=(R(90),0,0),n=22)
        ball(sloc((x*.17,-.47,.90)),.032,mat('amber',(.8,.28,.02),.2,coat=1),st,(1.2,1.2,.9)); pipe([sloc((x*.17,-.46,.9)),sloc((x*.08,-.42,.9))],.007,ch,st)
    ball(sloc((0,-.47,.90)),.092,bk,st,(1,.95,1),n=22); tor(sloc((0,-.535,.90)),.078,.010,ch,st,rot=(R(90),0,0)); hm=mat('headlens',(1,.93,.78),.1,emit=18); cyl(sloc((0,-.562,.90)),.073,.066,.02,hm,st,rot=(R(90),0,0),n=26)
    box(sloc((0,-.40,1.0)),(.12,.09,.05),bk,st,bev=.02); ball(sloc((0,-.385,1.022)),.036,mat('dial',(.7,.7,.66),.2,emit=.3),st,(1,1,.4))
    loft([[ (x,-.62+(.36+.012*y)*sin(a)*1.0,r+(.345+.012*y)*cos(a)) for x,y in rr(.062,1,.8,10)] for a in [R(-62)+R(118)*i/12 for i in range(13)]],red,st,cap=False).location=(0,.40,-.80)
    loft([[ (x,.58+(.365+.014*y)*sin(a),r+(.365+.014*y)*cos(a)) for x,y in rr(.075,1,.8,10)] for a in [R(-40)+R(135)*i/12 for i in range(13)]],red,p,cap=False)
    # tank: profile widths along length
    prof=[(-.36,.03,.045,.80),(-.33,.075,.075,.815),(-.26,.115,.10,.825),(-.15,.13,.108,.825),(-.04,.12,.095,.82),(.04,.085,.07,.81),(.09,.04,.045,.80)]
    loft([[(x,y,z+h) for x,h in rr(w,hh,.72,24)] for y,w,hh,z in prof],red,p); cyl((0,-.20,.94),.03,.03,.02,ch,p); 
    for x in(-1,1): box((x*.123,-.15,.84),(.012,.16,.05),mat('badge',(.85,.8,.7),.3,.4),p,bev=.004)
    loft([[(x*(.95+.05*cos(i)),y,z+h) for x,h in rr(w,.045,.55,20)] for i,(y,w,z) in enumerate([(.02,.07,.80),(.07,.115,.815),(.2,.13,.80),(.36,.128,.80),(.52,.12,.82),(.68,.115,.845),(.74,.08,.85)])],seat,p)
    for x in(-1,1): loft([[(x*(.085+.012*(i in(1,2,3))),yy,zz) for yy,zz in [(yc+a,zc+b) for a,b in rr(sy,sz,.8,16)]] for i,(yc,zc,sy,sz) in enumerate([(.14,.62,.10,.07),(.14,.62,.12,.085),(.14,.62,.10,.07)])],red,p)
    pipe([(0,-.40,.86),(0,-.30,.62),(0,-.12,.38),(0,.2,.36),(0,.24,.6),(0,.10,.76)],.02,bk,p); pipe([(0,-.38,.78),(0,.1,.74),(0,.62,.78)],.018,bk,p)
    box((0,-.02,.36),(.17,.34,.17),al,p,bev=.04); 
    for i in range(8): box((0,-.215-.021*i,.42+.004*i),(.145-.004*i,.010,.135),al,p)
    cyl((.095,.04,.34),.085,.085,.05,al,p,(0,R(90),0),n=24); cyl((-.095,.02,.35),.075,.075,.05,al,p,(0,R(90),0),n=24)
    pipe(bez([(.05,-.34,.40),(.12,-.44,.26),(.13,-.12,.20),(.14,.10,.22),(.155,.3,.25)],16),.018,ch,p); cyl((.16,.56,.285),.043,.036,.56,ch,p,(R(-86),0,0),n=20); cyl((.163,.845,.305),.02,.02,.04,bk,p,(R(-86),0,0))
    for x in(-1,1):
        pipe([(x*.10,.58,r),(x*.105,.42,.74)],.014,ch,p); 
        for i in range(8): u=.25+i*.075; tor((x*(.10+.005*u),.58-.16*u,r+(.74-r)*u),.026,.005,ch,p,rot=(R(20),0,0),A=14,B=6)
        pipe([(x*.09,.58,r),(x*.09,.06,.33)],.014,bk,p); pipe([(x*.08,.03,.28),(x*.24,.03,.27)],.009,ch,p); cyl((x*.235,.03,.27),.018,.018,.11,bk,p,(0,R(90),0)); pipe([(x*.09,.34,.36),(x*.22,.36,.34)],.008,bk,p); ball((x*.13,.80,.72),.03,mat('amber',(.8,.28,.02),.2,coat=1),p)
    pipe([(-.12,.5,.88),(-.13,.8,.92),(.13,.8,.92),(.12,.5,.88)],.010,ch,p); tl=mat('taillens',(.7,.01,.01),.2,emit=6); box((0,.845,.76),(.12,.035,.065),tl,p,bev=.012); quad((0,.868,.62),.19,.085,img('plate',.5),(R(90),0,R(180)),p,static=False); quad((0,-.70,.68),.17,.07,img('plate',.5),(R(90),0,0),p,static=False)
    kick=pipe([(-.10,.10,.28),(-.2,.16,.012)],.010,bk,p)
    for i in range(6): box((U(-.02,.02)*3,.862,.74-.0*i),(.004,.004,.004),bk,p)
    h=lamp('SPOT',(0,-.62,.90),(1,.90,.72),420,.05,tag=None,parent=p); h.data.spot_size=R(58); h.data.spot_blend=.6; h.rotation_euler=(R(84),0,R(180))
    return dict(root=p,steer=st,fw=fw,rw=rw,head=hm,tail=tl,light=h,grips={'.L':(.335,-.285,1.03),'.R':(-.335,-.285,1.03)},pegs={'.L':(.215,.03,.275),'.R':(-.215,.03,.275)},seat=(0,.22,.845))
def rickshaw():
    p=bpy.data.objects.new('rick',None); col().objects.link(p); g=mat('rkg',(.012,.20,.10),.25,coat=1); y=mat('rky',(.62,.38,.02),.35,coat=.4); bk=mat('bkblack',(.018,.018,.02),.42); ch=mat('chrome',(.72,.72,.74),.16,1); gl=mat('glass',(.03,.04,.05),.08,coat=.5)
    loft([[(x,yy,z+h) for x,h in rr(w,hh,.45,24)] for yy,w,hh,z in[(-1.28,.10,.12,.58),(-1.2,.24,.24,.62),(-1.02,.36,.32,.62),(-.8,.44,.30,.58),(-.62,.5,.12,.38)]],g,p); box((0,-.1,.34),(1.18,1.2,.10),g,p,bev=.03)
    loft([[(x,yy,z+h) for x,h in rr(w,hh,.4,24)] for yy,w,hh,z in[(.28,.62,.30,.60),(.5,.66,.33,.62),(1.0,.66,.33,.62),(1.18,.62,.29,.62),(1.24,.5,.2,.62)]],g,p); box((0,.42,.78),(1.05,.5,.14),mat('rseat',(.35,.03,.04),.4,coat=.3),p,bev=.05); box((0,.74,1.12),(1.05,.12,.6),mat('rseat',(.35,.03,.04),.4,coat=.3),p,bev=.05); box((0,-.45,.68),(.4,.34,.1),mat('rseat',(.35,.03,.04),.4),p,bev=.04)
    loft([[(x,yy,z+h) for x,h in rr(w,hh,.42,24)] for yy,w,hh,z in[(-.80,.44,.03,1.66),(-.72,.54,.07,1.69),(-.2,.63,.09,1.73),(.6,.65,.10,1.73),(1.1,.64,.09,1.68),(1.2,.6,.05,1.6)]],y,p); quad((0,1.235,1.22),1.1,.68,img('rick',.45),(R(90),0,R(180)),p,static=False); box((0,1.18,1.2),(1.22,.06,.82),y,p,bev=.03)
    for x in(-1,1):
        pipe([(x*.42,-.86,.88),(x*.5,-.74,1.66)],.022,g,p); pipe([(x*.62,.2,.8),(x*.62,.14,1.66)],.022,g,p); quad((x*.672,.72,.62),.86,.4,img('rick',.45),(R(90),0,R(90)*x),p,static=False); cyl((x*.2,-1.28,.66),.055,.055,.05,mat('rhead',(1,.93,.78),.1,emit=5),p,(R(90),0,0))
        pipe([(x*.44,-.84,1.2),(x*.6,-.9,1.24)],.008,ch,p); box((x*.63,-.9,1.24),(.1,.02,.13),bk,p,bev=.01)
        for q in range(5): ball((x*.655,-.3+q*.3,1.6),.016,mat('rled%d'%(q%2),[(1,.1,.05),(.1,.9,.3)][q%2],.3,emit=4),p,n=8)
    o=quad((0,-.80,1.28),.86,.68,gl,(R(80),0,0),p,static=False); pipe([(-.44,-.83,.95),(.44,-.83,.95)],.016,g,p); quad((0,-1.335,.5),.2,.09,img('plate',.5),(R(90),0,0),p,static=False)
    ws=[wheel(p,(0,-1.02,.23),.23,.045,8),wheel(p,(-.54,.86,.23),.23,.045,8),wheel(p,(.54,.86,.23),.23,.045,8)]; pipe([(-.3,-.66,1.0),(0,-.74,.98),(.3,-.66,1.0)],.012,bk,p); return dict(root=p,wheels=ws)
def bus():
    p=bpy.data.objects.new('bus',None); col().objects.link(p); a=mat('busr',(.45,.02,.03),.3,coat=.7); ch=mat('chrome',(.72,.72,.74),.16,1); gl=mat('busglass',(1,.72,.42),.2,emit=.9)
    box((0,0,1.55),(2.3,7.6,2.1),a,p,bev=.16); box((0,-.1,2.78),(2.36,7.5,.42),mat('busb',(.03,.11,.32),.3,coat=.6),p,bev=.1)
    for x in(-1,1):
        quad((x*1.165,0,1.0),7.0,.92,img('busside',.4),(R(90),0,R(90)*x),p,static=False); quad((x*1.19,0,2.78),4.0,.38,img('bustop',.4),(R(90),0,R(90)*x),p,static=False)
        for i in range(7): box((x*1.15,-2.9+i*.95,1.95),(.05,.78,.62),gl,p,bev=.03); box((x*1.2,-2.9+i*.95,1.6),(.03,.8,.03),ch,p)
        for yy in(-2.4,2.3): wheel(p,(x*1.0,yy,.46),.46,.12,0,ch)
        ball((x*.8,-3.8,.95),.14,mat('rhead',(1,.93,.78),.1,emit=5),p,(1,.4,1)); 
    box((0,-3.78,1.95),(2.0,.08,.95),gl,p,bev=.04); quad((0,-3.86,2.78),2.1,.4,img('bustop',.4),(R(90),0,0),p,static=False); quad((0,3.84,1.2),2.0,.9,img('rick',.4),(R(90),0,R(180)),p,static=False)
    for i in range(16): ball((-1.05+i*.14,-3.8,3.05),.03,mat('rled%d'%(i%2),[(1,.1,.05),(.1,.9,.3)][i%2],.3,emit=4),p,n=8)
    box((0,-3.9,.62),(2.3,.14,.22),ch,p,bev=.04); return p
def cat():
    p=bpy.data.objects.new('cat',None); col().objects.link(p); c=mat('catc',(.38,.18,.06),.9,sheen=.6); w=mat('catw',(.7,.66,.58),.9,sheen=.5)
    loft([[(x,yy,z+h) for x,h in rr(a,b,1,16)] for yy,a,b,z in[(-.02,.05,.07,.27),(.0,.075,.09,.2),(.05,.09,.11,.14),(.12,.10,.10,.11),(.18,.07,.07,.09),(.22,.03,.03,.08)]],c,p); ball((0,-.045,.35),.072,c,p,(1,.95,.88),n=20); ball((0,-.105,.33),.03,w,p,(1.1,.8,.7)); ball((0,-.03,.2),.05,w,p,(.9,.8,1.3))
    for x in(-1,1): cyl((x*.042,-.035,.415),.028,.003,.06,c,p,(0,R(x*14),0),n=8); ball((x*.028,-.103,.362),.014,mat('cateye',(.35,.5,.05),.1,emit=.6,coat=1),p); ball((x*.028,-.115,.362),.006,mat('dark',(.02,.02,.022),.6),p,(.5,.6,1.6)); cyl((x*.035,-.05,.09),.022,.018,.18,c,p,n=10)
    t=pipe(bez([(0,.2,.05),(.16,.3,.03),(.24,.12,.04),(.2,0,.05)],10),.018,c,p); return p
def dusk():
    """constant blue-hour sky: warm band at the far end of the street, thin pink cloud streaks. Never changes with the power."""
    w=bpy.data.worlds.new('w'); bpy.context.scene.world=w; w.use_nodes=True; nt=w.node_tree; nt.nodes.clear(); N=nt.nodes.new; L=nt.links.new
    tc=N('ShaderNodeTexCoord'); sp=N('ShaderNodeSeparateXYZ'); L(tc.outputs['Generated'],sp.inputs[0]); r=N('ShaderNodeValToRGB'); E=r.color_ramp.elements; E[0].position=0; E[0].color=(1.0,.36,.12,1); E[1].position=.8; E[1].color=(.035,.07,.20,1)
    for p_,c in((.07,(.95,.36,.17)),(.18,(.60,.27,.26)),(.36,(.21,.19,.33)),(.55,(.09,.13,.29))): E.new(p_).color=(*c,1)
    L(sp.outputs[2],r.inputs[0]); r2=N('ShaderNodeValToRGB'); F=r2.color_ramp.elements; F[0].position=0; F[0].color=(.21,.18,.27,1); F[1].position=.7; F[1].color=(.035,.07,.19,1); L(sp.outputs[2],r2.inputs[0])
    mr=N('ShaderNodeMapRange'); mr.inputs[1].default_value=-.5; mr.inputs[2].default_value=.8; L(sp.outputs[1],mr.inputs[0]); mx=N('ShaderNodeMix'); mx.data_type='RGBA'; L(mr.outputs[0],mx.inputs[0]); L(r2.outputs[0],mx.inputs[6]); L(r.outputs[0],mx.inputs[7])
    mp=N('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1.6,1.6,11); L(tc.outputs['Generated'],mp.inputs[0]); n=N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=1.6; n.inputs['Detail'].default_value=7; L(mp.outputs[0],n.inputs[0]); cr=N('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position=.52; cr.color_ramp.elements[1].position=.78; cr.color_ramp.elements[1].color=(.55,.55,.55,1); L(n.outputs[0],cr.inputs[0]); m2=N('ShaderNodeMix'); m2.data_type='RGBA'; m2.inputs[7].default_value=(.85,.40,.30,1); L(cr.outputs[0],m2.inputs[0]); L(mx.outputs[2],m2.inputs[6])
    bg=N('ShaderNodeBackground'); L(m2.outputs[2],bg.inputs[0]); lp=N('ShaderNodeLightPath'); mr2=N('ShaderNodeMapRange'); mr2.inputs[3].default_value=4.6; mr2.inputs[4].default_value=.85; L(lp.outputs[0],mr2.inputs[0]); L(mr2.outputs[0],bg.inputs[1]); o=N('ShaderNodeOutputWorld'); L(bg.outputs[0],o.inputs[0]); return bg
def merge():
    """join static meshes per material: hundreds of objects -> a few dozen"""
    bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); G={}
    for o in STATIC:
        me=o.data if o.type=='MESH' else bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(o.matrix_world); G.setdefault(o.data.materials[0].name,[]).append((o,me))
    for k,L_ in G.items():
        bm=bmesh.new(); 
        for o,me in L_: me.materials.clear(); bm.from_mesh(me)
        m=bpy.data.meshes.new('S_'+k); bm.to_mesh(m); bm.free(); m.materials.append(bpy.data.materials[k]); col().objects.link(bpy.data.objects.new('S_'+k,m))
        for o,me in L_: bpy.data.objects.remove(o)
    STATIC.clear()
def mergechild(root):
    """same for the rigid children of a moving prop (one level, wheels stay separate empties)"""
    bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); G={}
    for o in list(root.children):
        if o.type in('MESH','CURVE'):
            me=o.data if o.type=='MESH' else bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(o.matrix_basis); G.setdefault(o.data.materials[0].name,[]).append((o,me))
        elif o.type=='EMPTY': mergechild(o)
    for k,L_ in G.items():
        bm=bmesh.new(); 
        for o,me in L_: me.materials.clear(); bm.from_mesh(me)
        m=bpy.data.meshes.new('M_'+k); bm.to_mesh(m); bm.free(); m.materials.append(bpy.data.materials[k]); n=bpy.data.objects.new('M_'+k,m); col().objects.link(n); n.parent=root
        for o,me in L_: bpy.data.objects.remove(o)
def mohalla():
    road(); poles=[-9,0.9,11,21,31,41]
    L_=[(-14,9,3,0,[(0,'d','darzi',False),(0,'k','kiryana',True)]),(-5,6.2,4,2,[(0,'m','mobile',True),(0,'x','nai',False)]),(1.2,5.2,3,4,[(0,'b','chai',True)]),(6.4,8,4,3,[(0,'x','medical',True),(0,'k','kiryana',True)]),(14.4,7,3,5,[(0,'x','darzi',False),(0,'p','paan',True)]),(21.4,9,4,1,[(0,'b','biryani',True),(0,'x',None,False)]),(30.4,9,3,6,[(0,'m','mobile',True),(0,'x','nai',False)])]
    R_=[(-14,8,4,1,[(0,'b','biryani',True),(0,'x',None,False)]),(-6,7,3,5,[(0,'p','paan',True),(0,'x','medical',False)]),(1,8,4,0,[(0,'b','biryani',True),(0,'x','darzi',False)]),(9,6,3,6,[(0,'m','mobile',True)]),(15,9,4,2,[(0,'x','nai',False),(0,'k','sabzi',True)]),(24,8,3,3,[(0,'k','kiryana',True),(0,'x',None,False)]),(32,8,4,4,[(0,'x','medical',True)])]
    for sx,B in((-1,L_),(1,R_)):
        for y0,w,f,ci,sh in B: building(sx,y0,w,f,ci,sh)
    for sx in(-1,1):
        for y in poles: pole(sx,y+(1.6 if sx>0 else 0),light=(y in(-9,.9,11,21,31)))
    wires(poles); dhaba()
    quad((-4.9,-1.95,2.0),2.4,.62,img('gali',.9,None,True),(R(90),0,R(90))); quad((4.88,8.0,2.1),1.9,.76,img('crick',.9,None,True),(R(90),0,R(-90)))
    for sx,y,z,n in((-1,-3.4,1.9,'poster1'),(-1,-2.7,1.75,'poster2'),(1,7.2,1.8,'poster1'),(1,-.6,1.8,'load'),(1,14.2,1.7,'poster2'),(-1,14.9,1.8,'load')): quad((sx*4.86,y,z),.62 if n!='load' else .9,.86 if n!='load' else .58,img(n,.85),(R(90),R(U(-4,4)),R(90) if sx<0 else R(-90)))
    trash(4.4,8.4,8); trash(-4.45,-2.4,6); trash(4.5,17,7); trash(-4.4,20.5,7)
    # far end: cross street, mosque-like dome silhouettes avoided; apartment towers in haze
    hz=img('tower',1,emit=.55)
    for i in range(16): h=U(9,21); quad((-34+i*4.6+U(-1,1),74+(i%3)*3,h/2),U(4,6.5),h,hz,(R(90),0,0))

def bake(path):
    """build once, store as .blend with lamp/emitter tables so every render process loads it in seconds"""
    import json
    dusk(); mohalla(); D={}
    a=thela(3.0,3.6,.1); D['thela']=a.name
    for n,f in(('rick',rickshaw),('rick2',rickshaw),('bike',motorbike)):
        d=f(); D[n]={k:(v.name if hasattr(v,'name') else [w.name for w in v] if isinstance(v,list) and hasattr(v[0],'name') else v) for k,v in d.items()}
    b=bus(); D['bus']=b.name; c=cat(); D['cat']=c.name
    for o in [a,b,c]+[bpy.data.objects[D[n]['root']] for n in('rick','rick2','bike')]: mergechild(o)
    merge(); bpy.context.view_layer.update()
    D['lamps']=[(o.name,e,y,g) for o,e,y,g in LAMPS]; D['emit']=[(m.name,e,y) for m,e,y in EMIT]; bpy.context.scene['kit']=json.dumps(D); bpy.ops.wm.save_as_mainfile(filepath=path,compress=False,relative_remap=False)
if __name__=='__main__':
    import sys; bpy.ops.wm.read_factory_settings(use_empty=True); bake(sys.argv[1])
