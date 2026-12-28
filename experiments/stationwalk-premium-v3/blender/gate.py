"""TEST C: Porta Praetoria, Regensburg. What stands today, and a simplified reconstruction of the Roman double gate.
Sure (de.wikipedia, foundations found in 1971): two passages, two half-round towers, east tower and one passage survive, tower about 11 m.
Assumed: total height, upper floors, battlements, block sizes. View from the Danube side, so east is on the left. Metres."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
A = args(); F = 180; S = scene(A.w, A.h, A.samples, exposure=.15, bounces=4, blur=0); rng = np.random.default_rng(7); c = hexc
R, TX, PX, PW, HS, TOP = 3.5, 8.4, 2.25, 1.75, 4.25, 18.6   # tower radius, tower centre, passage centre, half width, spring height, tower top
old = lambda p: tuple(np.array((.33, .27, .215)) * rng.uniform(.5, 1.35) * np.array((1, rng.uniform(.95, 1.03), rng.uniform(.88, 1.02)))) + (1,)
new = lambda p: tuple(np.array((.62, .51, .385)) * rng.uniform(.82, 1.12) * np.array((1, rng.uniform(.97, 1.02), rng.uniform(.92, 1.03)))) + (1,)
flat = lambda x0: (lambda u, z, d: (x0 + u, d, z))
def tower(cx):  # u runs along the half circle, from left to right
    L = math.pi * R
    def at(u, z, d):
        a = math.pi + math.pi * u / L; k = 1 + (u < 0 or u > L) * 0; return (cx + (R - d) * math.cos(a) * k, (R - d) * math.sin(a), z)
    return at, L
rag = lambda x, z: .9 * math.sin(x * 1.9 + z * .7) + .6 * math.sin(z * 2.3 + x)
gap = lambda u, z: math.sin(u * 2.1 + z * 1.3) * math.sin(z * 1.7 - u * .8) > .88   # stones that are lost today and filled with plaster
stay_tower = lambda u, z, p: z < 11.3 + .25 * rag(p[0], z) and not (gap(u, z) and 1 < z < 7.5)
stay_wall = lambda u, z, p: p[0] < -TX - R + .1 and z < 5.6 - max(0, -p[0] - 12.5) * 1.6 + .8 * rag(p[0], z)
stay_mid = lambda u, z, p: p[0] > -.7 and z < 6.7 + .5 * rag(p[0], z)
stay_right = lambda u, z, p: 11.6 < p[0] < 14.4 and z < 2.7
KEEP, GONE = Blocks(), Blocks()
def build(kind, at, *a, stay, **k):
    st = np.random.RandomState(3 + len(KEEP.p) + len(GONE.p)); q = st.get_state()
    st.set_state(q); getattr(KEEP, kind)(at, *a, keep=stay, color=old, **({'rnd': st} if kind == 'surface' else {}), **k)
    st.set_state(q); getattr(GONE, kind)(at, *a, keep=lambda u, z, p: not stay(u, z, p), color=new, **({'rnd': st} if kind == 'surface' else {}), **k)
never = lambda u, z, p: False
for cx, st in ((-TX, stay_tower), (TX, never)):
    at, L = tower(cx); W1 = [(L * f, .52, 9.9, 7.6) for f in (.2, .5, .8)]; W2 = [(L * f, .52, 14.6, 12.6) for f in (.2, .5, .8)]
    build('surface', at, 0, L, 0, 6.6, stay=st, length=1.2, course=.6)
    build('surface', lambda u, z, d, at=at: at(u, z, d - .16), 0, L, 6.6, 7.1, stay=st, length=1.4, course=.5)
    build('surface', at, 0, L, 7.1, 11.5, stay=st, length=.95, course=.55, arches=W1)
    build('surface', lambda u, z, d, at=at: at(u, z, d - .16), 0, L, 11.5, 12, stay=st, length=1.4, course=.5)
    build('surface', at, 0, L, 12, 16.4, stay=st, length=.95, course=.55, arches=W2)
    build('surface', lambda u, z, d, at=at: at(u, z, d - .2), 0, L, 16.4, 16.9, stay=st, length=1.4, course=.5)
    build('surface', at, 0, L, 16.9, TOP, stay=st, length=1, course=.57, holes=[(L * (i + .3) / 5, L * (i + .7) / 5, 17.75, 99) for i in range(5)])
    for w in W1 + W2: build('ring', at, *w[:3], stay=st, thick=.36, n=7)
G = flat(0); gw = TX - R; AR = [(-PX, PW, HS, 0), (PX, PW, HS, 0)]; GA = [(x, .62, 9.7, 7.7) for x in (-3.1, -1.05, 1.05, 3.1)]
build('surface', G, -gw, gw, 0, 6.9, stay=stay_mid, arches=AR, length=1.0, course=.575)
for a in AR: build('ring', G, *a[:3], stay=(lambda u, z, p: p[0] > 0), thick=.62, n=13, proud=.1)
build('surface', lambda u, z, d: (u, d - .16, z), -gw, gw, 6.9, 7.3, stay=never, length=1.4, course=.4)
build('surface', G, -gw, gw, 7.3, 11.6, stay=never, arches=GA, length=.95, course=.55)
for a in GA: build('ring', G, *a[:3], stay=never, thick=.38, n=7)
build('surface', lambda u, z, d: (u, d - .18, z), -gw, gw, 11.6, 12.1, stay=never, length=1.4, course=.5)
build('surface', G, -gw, gw, 12.1, 13.7, stay=never, length=1, course=.53, holes=[(-gw + 2 * gw * (i + .3) / 6, -gw + 2 * gw * (i + .7) / 6, 12.9, 99) for i in range(6)])
for s, st in ((-1, stay_wall), (1, stay_right)):
    x0, x1 = (-26, -TX - R) if s < 0 else (TX + R, 26)
    build('surface', G, x0, x1, 0, 8, stay=st, length=1.25, course=.6); build('surface', G, x0, x1, 8, 9.2, stay=never, length=1.2, course=.6, holes=[(x0 + 2.4 * i + .7, x0 + 2.4 * i + 1.7, 8.6, 99) for i in range(7)])
km = vcol_stone('old', .8); gm = vcol_stone('new', .45); gl = gm.node('Attribute', attribute_name='glow').outputs['Fac']; gm.b.inputs['Emission Color'].default_value = GOLD; gm.link(gm.math('MULTIPLY', gl, 2.2), gm.b.inputs['Emission Strength'])
KEEP.object('today', km, .07); GONE.object('gone', gm); print('BLOCKS', len(KEEP.p), 'today', len(GONE.p), 'rebuilt')
z = GONE.c[:, 0, 2]; x = GONE.c[:, 0, 0]; T0 = 2.0 + z / TOP * 1.55 + np.abs(x) * .012 + rng.uniform(0, .16, len(z)); out = np.array([(math.cos(a) * 1.2, -2.6 - 2 * b, 3 + 2 * b) for a, b in zip(rng.uniform(0, 6.28, len(z)), rng.uniform(0, 1, len(z)))])
E0 = 4.75 + (1 - z / TOP) * .55 + rng.uniform(0, .1, len(z))
def pose(t):
    up = np.clip((t - T0) / .5, 0, 1); dn = 1 - np.clip((t - E0) / .32, 0, 1); e = np.minimum(1 - (1 - up) ** 3, dn * dn * (3 - 2 * dn)); GONE.pose(e, out)

# ----- the house of today (Bischofshof), simplified after photographs; it dissolves and comes back -----
pl, yl, rf, gb, dk = plain('plaster', c('#e9e4d8'), .9, 0, .1), plain('frame', c('#b59a4a')), tiles('roof', c('#8d3f2c'), c('#6b3024')), plain('pane', c('#26313d'), .15, 0, 0), plain('dark', c('#241a12'), .8, 0, .2)
wv = [wipe(m) for m in (pl, yl, rf, gb)]; P, Y, Q, W = Builder('plaster', pl), Builder('frames', yl), Builder('roof', rf), Builder('panes', gb)
P.box(-26, -TX, .32, 9, 0, 13); P.box(-TX, .2, .32, 9, 0, 13); P.box(.2, 26, .32, 9, 6.4, 13); P.box(PX + PW, 26, .32, 9, 0, 6.4); P.box(.2, PX - PW, .32, 9, 0, 6.4); P.box(PX - PW, PX + PW, 1.6, 9, 0, 6.4)
P.lathe([(R - .3, 0), (R - .3, 11.6), (R - .05, 11.7), (R - .05, 15.4)], -TX, .3, 180, 360, 40); P.box(-TX - R + .05, -TX + R - .05, .3, 8, 11.7, 15.4)
Y.lathe([(R + .12, 11.5), (R + .12, 11.72), (R - .1, 11.75)], -TX, .2, 180, 360, 40); Q.lathe([(R + .45, 15.3), (.05, 20.4)], -TX, .4, 180, 360, 40); Q.lathe([(R + .45, 15.3), (.05, 20.4)], -TX, .4, 0, 180, 20)
for a, b, e in ((-26, 26, 13),): Q.face([(a, -.2, e - .4), (b, -.2, e - .4), (b, 4.6, e + 3.6), (a, 4.6, e + 3.6)]); Q.face([(b, 9.4, e - .4), (a, 9.4, e - .4), (a, 4.6, e + 3.6), (b, 4.6, e + 3.6)])
for xx in (-24, -20.5, -17, -13.5, -1.7, 2.2, 6.1, 10, 13.9, 17.8, 21.7):
    for zz in (8.3,) + ((4.6,) if xx > 4 or xx < -16 else ()): Y.box(xx - .72, xx + .72, .22, .34, zz - .12, zz + 2.1); W.box(xx - .55, xx + .55, .18, .3, zz, zz + 1.95); Y.box(xx - .035, xx + .035, .14, .3, zz, zz + 1.95); Y.box(xx - .55, xx + .55, .14, .3, zz + 1.25, zz + 1.33)
for a in (225, 292): q = math.radians(a); n = (math.cos(q), math.sin(q), 0); o = Vector((-TX + (R - .12) * n[0], .3 + (R - .12) * n[1], 0)); Y.beam(o + Vector((0, 0, 12.5)), o + Vector((0, 0, 14.6)), 1.25, .14, n); W.beam(o + Vector((0, 0, 12.65)), o + Vector((0, 0, 14.45)), .95, .19, n)
for q in (P, Y, Q, W): q.object()

# ----- dark inside of the Roman gate, grows with the stones; a wooden floor would be guesswork -----
cv = wipe(dk, .01, 0); K = Builder('inside', dk); bk = ashlar('back', (.52, .42, .32, 1), (.44, .36, .27, 1), (.2, .17, .13, 1), 1.1, .55); cb = wipe(bk, .01, 0); KB = Builder('back', bk)
for a, b, z0, z1 in ((-gw - .4, -PX - PW - .05, 0, 11.5), (-PX + PW + .05, PX - PW - .05, 0, 11.5), (PX + PW + .05, gw + .4, 0, 11.5), (-gw, gw, 6.4, 7.2)): K.box(a, b, .85, 7, z0, z1)
K.box(-gw, gw, 2.4, 7, 7.2, 11.5)
for cx in (-TX, TX): K.lathe([(R - 1.9, 0), (R - 1.9, 16.5), (0, 16.5)], cx, .1, 180, 360, 24); KB.box(cx - R + .2, cx + R - .2, 1.2, 7, 0, 16.4)
K.object(); KB.object()

# ----- gold construction lines of the complete gate -----
gd = plain('line', GOLD, .4, 3.2, 0); lv = wipe(gd, .01, 0, 0); g = Builder('lines', gd); w = .07
def poly(p):
    for a, b in zip(p, p[1:]):
        if (Vector(a) - Vector(b)).length > .01: g.beam(a, b, w, w, (0, -1, 0) if abs(b[2] - a[2]) < .01 or abs(b[0] - a[0]) < 3 else (0, 0, 1))
for cx in (-TX, TX):
    for zz in (.1, 6.6, 11.5, 16.4, TOP): poly([(cx + (R + .25) * math.cos(math.radians(a)), (R + .25) * math.sin(math.radians(a)), zz) for a in range(180, 361, 9)])
    for a in (180, 225, 270, 315, 360): q = math.radians(a); g.beam((cx + (R + .25) * math.cos(q), (R + .25) * math.sin(q), 0), (cx + (R + .25) * math.cos(q), (R + .25) * math.sin(q), TOP), w, w, (math.cos(q + .001), math.sin(q + .001), 0))
for zz in (6.9, 11.6, 13.7): poly([(-gw, -.25, zz), (gw, -.25, zz)])
for a in AR: poly([(a[0] - PW, -.25, 0)] + [(a[0] + PW * math.cos(t), -.25, HS + PW * math.sin(t)) for t in np.linspace(math.pi, 0, 17)] + [(a[0] + PW, -.25, 0)])
for a in GA: poly([(a[0] - .62, -.25, 7.7)] + [(a[0] + .62 * math.cos(t), -.25, 9.7 + .62 * math.sin(t)) for t in np.linspace(math.pi, 0, 11)] + [(a[0] + .62, -.25, 7.7)])
g.object()

# ----- street, people for the scale -----
st = ashlar('street', c('#7f7a73'), c('#66615b'), c('#3b3733'), .24, .18, .8); gp = st.node('VectorMath', operation='LENGTH'); st.link(st.pos(), gp.inputs[0]); fd = st.node('MapRange'); st.link(gp.outputs['Value'], fd.inputs[0]); fd.inputs[1].default_value, fd.inputs[2].default_value = 40, 150
st.b.inputs['Emission Color'].default_value = c('#c6cfd8'); hv = st.node('Value'); st.link(st.math('MULTIPLY', fd.outputs[0], hv.outputs[0]), st.b.inputs['Emission Strength'])
st.color(st.mix(fd.outputs[0], st.b.inputs['Base Color'].links[0].from_socket, (0, 0, 0, 1)))
gr = Builder('street', st); gr.face([(-150, -150, 0), (150, -150, 0), (150, 150, 0), (-150, 150, 0)]); gr.object()
now = [plain('jacket', c('#2c4668'), .8), plain('coat', c('#7a2f2a'), .8)]; pv = [wipe(m, .02, 2, 0) for m in now]
for m, x, y in ((now[0], 3.4, -4.4), (now[1], 4.3, -4.8)): b = Builder('p', m); person(b, x, y); b.object(True)
rm = [plain('tunic', c('#8c2f22'), .8), plain('metal', c('#b9b2a4'), .35), plain('shield', c('#a02c1c'), .6)]; rv = [wipe(m, .02, 2, 0) for m in rm]
tn, mt, sh = [Builder(n, m) for n, m in zip(('tunic', 'metal', 'shield'), rm)]
skin = plain('skin', c('#a9765a'), .7, 0, 0); rv.append(wipe(skin, .02, 2, 0)); sk = Builder('skin', skin)
for x in (-4.6, 4.6):  # two plain guards beside the passages
    y = -2.6
    for q in (-.1, .1): sk.lathe([(.065, 0), (.075, .35), (.09, .62)], x + q, y, n=10)
    tn.lathe([(.27, .5), (.21, .95), (.24, 1.0)], x, y, n=14); mt.lathe([(.23, .95), (.26, 1.3), (.2, 1.45), (.07, 1.5)], x, y, n=14); sk.lathe([(.06, 1.46), (.1, 1.55), (.1, 1.64)], x, y, n=12)
    mt.lathe([(.145, 1.6), (.13, 1.71), (.07, 1.8), (0, 1.82)], x, y, n=14); tn.box(x - .02, x + .02, y - .15, y + .15, 1.8, 1.92)
    s_ = 1 if x > 0 else -1; sh.lathe([(.8, .32), (.8, 1.3)], x - s_ * .42, y + .5, 247, 293, 10); mt.lathe([(.86, .75), (.86, .9)], x - s_ * .42, y + .5, 266, 274, 3); mt.beam((x + s_ * .36, y - .1, 0), (x + s_ * .36, y - .1, 2.15), .035, .035, (0, -1, 0))
sk.object(True)
for b in (tn, mt, sh): b.object(True)

# ----- light: plain day now, low golden sun for the Roman gate -----
su = sun(222, 36, 3.4, (1, .93, .82), 1.2); bg = sky(c('#2c5488'), c('#c6cfd8'), .95, c('#c6cfd8')); inn = [lamp((x, 3.5, 2.8), 0, (1, .55, .22), .3) for x in (-PX, PX)] + [lamp((s * TX, -2.2, 8.9), 0, (1, .55, .22), .2) for s in (-1, 1)] + [lamp((x, 1.6, 9), 0, (1, .55, .22), .2) for x in (-2, 2)] + [lamp((s * TX, -2.2, 13.9), 0, (1, .55, .22), .2) for s in (-1, 1)]
rom = lambda t: ease(t, 1.6, 3.2) * (1 - ease(t, 4.8, 5.6))
animate(su.data, 'energy', lambda t: 3.4 + 2.6 * rom(t), F); animate(su.data, 'color', lambda t: (1, .93 - .19 * rom(t), .82 - .36 * rom(t)), F); animate(bg.inputs[1], 'default_value', lambda t: .95 - .55 * rom(t), F)
animate(hv.outputs[0], 'default_value', lambda t: .95 - .55 * rom(t), F)
e0 = su.rotation_euler.copy(); q = Vector((math.cos(math.radians(19)) * math.sin(math.radians(238)), math.cos(math.radians(19)) * math.cos(math.radians(238)), math.sin(math.radians(19)))).to_track_quat('Z', 'Y'); q0 = e0.to_quaternion()
animate(su, 'rotation_euler', lambda t: q0.slerp(q, rom(t)).to_euler('XYZ', e0), F)
for l in inn: animate(l.data, 'energy', lambda t: 130 * ease(t, 3.2, 3.9) * (1 - ease(t, 4.7, 5.1)), F)
mod = lambda t: 24 - 25.5 * ease(t, .95, 1.75) + 25.5 * ease(t, 5.0, 5.75)
for v in wv: animate(v, 'default_value', mod, F)
for v in (cv, cb): animate(v, 'default_value', lambda t: -1 + 19.5 * min(1, max(0, (t - 2.35) / 1.6)) - 19.5 * ease(t, 4.7, 5.2), F)
animate(lv, 'default_value', lambda t: -1 + 21 * ease(t, 1.15, 2.2) - 21 * ease(t, 3.3, 4.0), F)
for v in pv: animate(v, 'default_value', lambda t: 3 - 4 * ease(t, .9, 1.3) + 4 * ease(t, 5.3, 5.7), F)
for v in rv: animate(v, 'default_value', lambda t: -1 + 4 * ease(t, 3.3, 3.8) - 4 * ease(t, 4.7, 5.0), F)
cam = [(0, -14.5, -26, 1.9, -5.9, 0, 8.6, 56), (1.0, -13, -29, 2.2, -5, 0, 8.6, 54), (2.4, -9, -43, 3.0, -.9, 0, 9.6, 51), (4.6, 6, -47, 3.4, 0, 0, 9.9, 50), (5.3, 2.5, -43, 3, -1.8, 0, 9.4, 50), (6, -6, -33, 2.3, -4.8, 0, 8.8, 53)]
camera(cam, F)
if A.glb:  # the finished gate for the Three.js comparison
    pose(4.4); S.frame_set(132); import json as j
    me = GONE.me; k = KEEP.me; j.dump(dict(new=[round(float(v), 3) for v in np.round(GONE.p, 3).ravel()], newc=np.round(np.array(GONE.col)[:, :3], 3).tolist(), old=[round(float(v), 3) for v in KEEP.p.ravel()], oldc=np.round(np.array(KEEP.col)[:, :3], 3).tolist()), open(A.glb, 'w')); sys.exit()
bpy.app.handlers.frame_change_pre.append(lambda s, d=None: pose(s.frame_current / 30))
if A.track: track(A.track, F, dict(tower=(-TX - 1, -R, 11.4), arch=(PX, -.3, 6.2), top=(TX, 0, TOP), base=(0, -4, 0)))
else: render(A.out, F, A.only)
