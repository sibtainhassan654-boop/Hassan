"""TEST B: the Deep Well of Nuremberg Castle, cut open. Units are metres, 0 = courtyard.
Sources for the sizes: see SOURCES.md. The rock layers are drawn as an illustration, not as a survey."""
import math, random, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
random.seed(4); np.random.seed(4)
A = args(); DEPTH, F = 50.0, 180
S = scene(A.w, A.h, A.samples, exposure=.25, bounces=4, blur=A.blur)

# ----- materials; every one exists twice: 'back' stays, 'front' can be cut away -----
c = hexc
def mats():
    return dict(
        stone=ashlar('stone', c('#b0917c'), c('#8a7767'), c('#6d6055')), tower=ashlar('tower', c('#a07c62'), c('#6d5d50'), c('#4e443c'), .8, .4, .8),
        wall=plain('plaster', c('#e0c791')), beam=plain('beam', c('#5e1717'), .6), roof=tiles('roof', c('#a4452a'), c('#7d3522')),
        cobble=ashlar('cobble', c('#857b70'), c('#6a625a'), c('#3f3a35'), .2, .16, .9), dark=plain('dark', c('#1c1511'), .5), white=plain('white', c('#e9e2d6')),
        glass=plain('glass', c('#ffb765'), .3, 1.1, 0), copper=plain('copper', c('#5f9c86')), wood=plain('wood', c('#5a3a22')), rockgray=plain('rockg', c('#8d7a68')), person=plain('person', c('#22304a'), .7), green=plain('green', c('#3c4a24'), .9, 0, .5))
back, front = mats(), mats(); cuts = [cutaway(m) for m in front.values()]
B = {(k, i): Builder(f'{k}{i}', (back, front)[i][k]) for k in back for i in (0, 1)}
def box(k, x0, x1, y0, y1, z0, z1):
    if y1 > 0: B[k, 0].box(x0, x1, max(0, y0), y1, z0, z1)
    if y0 < 0: B[k, 1].box(x0, x1, y0, min(0, y1), z0, z1)
def beam(k, a, b, w, d, n): B[k, int((a[1] + b[1]) / 2 < 0)].beam(a, b, w, d, n)

# ----- well house (sizes estimated from photographs; ground floor stone, dated 1563 on the wall; timber above) -----
X, Y, Z1, Z2, ZR, T = 4.2, 4.6, 5.2, 8.2, 12.6, .7
box('stone', -X, -X + T, -Y, Y, -.4, Z1); box('stone', X - T, X, -Y, Y, -.4, Z1); box('stone', -X + T, X - T, Y - T, Y, -.4, Z1); box('stone', -X + T, X - T, -Y, -Y + T, -.4, Z1)
box('wood', -X + T, X - T, -Y + T, Y - T, Z1 - .28, Z1)
box('wall', -X, -X + .25, -Y, Y, Z1, Z2); box('wall', X - .25, X, -Y, Y, Z1, Z2)
for y, s in ((-Y, 1), (Y - .25, 0)):
    B['wall', s].box(-X, X, y, y + .25, Z1, Z2)
    for yy, o in ((y, 1), (y + .25, -1)): p = [(-X, yy, Z2), (X, yy, Z2), (0, yy, ZR)]; B['wall', s].face(p if o > 0 else p[::-1])
for s in (-1, 1):  # roof, both halves separately
    for i, (a, b) in enumerate(((0, Y + .6), (-Y - .6, 0))):
        q = [(0, a, ZR + .25), (0, b, ZR + .25), (s * (X + .6), b, Z2 - .35), (s * (X + .6), a, Z2 - .35)]; lo = [(x, y, z - .22) for x, y, z in q]
        B['roof', i].hexa((lo + q) if s < 0 else (lo[::-1] + q[::-1]))
        beam('beam', (0, (a if i else b), ZR), (s * (X + .55), (a if i else b), Z2 - .42), .25, .08, (0, -1 if i else 1, 0))
def timber(P, w0, w1, n, gable):
    """Half-timbering on one side; P maps (along, height) to 3D."""
    for z in (Z1 + .12, Z1 + 1.0, Z2 - .1): beam('beam', P(w0, z), P(w1, z), .24, .07, n)
    L = w1 - w0; k = 6
    for i in range(k + 1): x = w0 + L * i / k; beam('beam', P(x, Z1), P(x, Z2), .22, .07, n)
    for i in (0, k - 1): a = w0 + L * i / k; b = a + L / k; beam('beam', P(a if i else b, Z1 + .1), P(b if i else a, Z2 - .1), .2, .07, n)
    if gable:
        for f, hw in ((.33, .67), (.66, .34)): z = Z2 + (ZR - Z2) * f; beam('beam', P(-X * hw, z), P(X * hw, z), .2, .07, n)
        beam('beam', P(0, Z2), P(0, ZR - .1), .22, .07, n)
        for s in (-1, 1):
            beam('beam', P(s * 2.7, Z2), P(s * .3, Z2 + 2.4), .2, .07, n); beam('beam', P(s * 1.4, Z2), P(s * 1.4, Z2 + 2.8), .2, .07, n)
timber(lambda u, z: (u, -Y, z), -X, X, (0, -1, 0), True)
for s in (-1, 1):
    for a, b in ((-Y, 0), (0, Y)): timber(lambda u, z, s=s: (s * X, u, z), a, b, (s, 0, 0), False)
def window(x, z, w, h, shutters=True):
    b = B['glass', 1]; b.box(x - w / 2, x + w / 2, -Y - .06, -Y, z, z + h)
    for q in (x - w / 2, x, x + w / 2): B['dark', 1].box(q - .035, q + .035, -Y - .1, -Y, z, z + h)
    for q in (z, z + h / 2, z + h): B['dark', 1].box(x - w / 2, x + w / 2, -Y - .1, -Y, q - .035, q + .035)
    if shutters:
        for s in (-1, 1):
            cx = x + s * (w / 2 + .32)
            for i, k in enumerate(('beam', 'white', 'beam')): B[k, 1].box(cx - .27, cx + .27, -Y - .13, -Y - .07, z + h * i / 3, z + h * (i + 1) / 3)
window(-1.5, Z1 + 1.15, 1, 1.05); window(1.5, Z1 + 1.15, 1, 1.05); window(1.1, 2.7, 1.25, 1.5, False)
B['dark', 1].box(.6, 1.75, -Y - .05, -Y, 0, 2.1); box('stone', -14, -X, -Y + .3, -Y + 1, -.4, 2.1)

# ----- Sinwell tower: 41 m high (Wikipedia), widths estimated from photographs -----
TX, TY = 13.5, 17; t = B['tower', 0]
t.lathe([(6.3, -.5), (5.7, 2.2), (5.35, 3), (5.05, 25), (5.9, 28.5), (6.0, 29.2)], TX, TY, n=64)
B['white', 0].lathe([(6.05, 29.2), (6.05, 31)], TX, TY, n=48); B['roof', 0].lathe([(6.7, 30.8), (3.4, 34)], TX, TY, n=48)
B['copper', 0].lathe([(3.3, 34), (3.3, 35.7)], TX, TY, n=8); B['roof', 0].lathe([(3.9, 35.5), (2.2, 37.6), (.15, 40.2)], TX, TY, n=8); B['copper', 0].lathe([(.12, 40.1), (.35, 40.4), (.05, 41)], TX, TY, n=8)
for i in range(12): a = math.radians(i * 30 + 9); B['glass', 0].beam((TX + 6.0 * math.cos(a), TY + 6.0 * math.sin(a), 29.6), (TX + 6.0 * math.cos(a), TY + 6.0 * math.sin(a), 30.6), .6, .1, (math.cos(a), math.sin(a), 0))
for i in range(26): a = random.random() * 6.28; r = 6 + random.random() * 1.6; h = .6 + random.random() * 1.3; B['rockgray', 0].lathe([(1.5, -.3), (1.3, h * .6), (.7, h), (0, h * 1.05)], TX + r * math.cos(a), TY + r * math.sin(a), n=7)

# ----- neighbours, simplified -----
def house(x0, x1, y0, y1, h, r, k='stone'):
    B[k, 0].box(x0, x1, y0, y1, -.4, h); m = (y0 + y1) / 2
    for a, b in ((y0 - .5, m), (y1 + .5, m)):
        q = [(x0 - .4, a, h - .3), (x1 + .4, a, h - .3), (x1 + .4, b, h + r), (x0 - .4, b, h + r)]; B['roof', 0].face(q if a < b else q[::-1])
    for x, s in ((x0, -1), (x1, 1)): q = [(x, y0, h), (x, m, h + r), (x, y1, h)]; B[k, 0].face(q if s < 0 else q[::-1])
house(-42, -10, 22, 34, 6.5, 8); house(-46, -32, 2, 20, 6, 6, 'wall'); house(24, 60, 30, 42, 5.5, 6.5); house(-14, 6, 40, 52, 8, 9, 'wall')
for x in range(-39, -11, 4): B['glass', 0].box(x, x + .9, 21.9, 22, 3, 4.4)
for x in (30, 36, 42, 48): B['glass', 0].box(x, x + .9, 29.9, 30, 2.4, 3.8)
box('stone', 19, 20, -40, 26, -.4, 1.1)

# ----- ground: cobbles in front and behind -----
W, D = 90, 90; B['cobble', 1].face([(-W, -D, 0), (W, -D, 0), (W, 0, 0), (-W, 0, 0)])
R = lambda z: 1.1 + (.85 - 1.1) * (-z / DEPTH)   # 2.2 m at the top, 1.7 m below
arc = [(math.cos(math.pi * i / 40), math.sin(math.pi * i / 40)) for i in range(40, -1, -1)]
pts = [(-W, 0)] + [(R(0) * a, R(0) * b) for a, b in arc] + [(W, 0)]
for (x0, y0), (x1, y1) in zip(pts, pts[1:]): B['cobble', 0].face([(x0, y0, 0), (x1, y1, 0), (x1, D, 0), (x0, D, 0)])

# ----- the rock: one cut face with the half shaft -----
rock = M('rock'); rock.rough(.92); P = rock.pos(); sp = rock.node('SeparateXYZ'); rock.link(P, sp.inputs[0])
wob = rock.noise(.07, 3, stretch=(1, 1, .3)); z = rock.math('ADD', sp.outputs[2], rock.math('MULTIPLY', wob, 5)); band = rock.math('DIVIDE', z, -75.0)
base = rock.ramp(band, [(0, c('#b98062')), (.13, c('#cf9470')), (.16, c('#8d5b49')), (.19, c('#dcb088')), (.36, c('#cfa27a')), (.385, c('#8a6351')), (.41, c('#e6c89c')), (.6, c('#d6b48c')), (.625, c('#96705a')), (.65, c('#caa37a')), (1, c('#96755a'))])
thin = rock.noise(1.0, 3, stretch=(.16, .16, 2.2)); fine = rock.noise(5, 5); veins = rock.noise(.5, 3); grain = rock.noise(28, 2)
vo = rock.node('TexVoronoi', feature='DISTANCE_TO_EDGE'); vo.inputs['Scale'].default_value = .55; wv = rock.mix(.25, P, rock.node('TexNoise').outputs[1]); mp = rock.node('Mapping'); mp.inputs['Scale'].default_value = (.7, .7, 1.7); rock.link(wv, mp.inputs[0]); rock.link(mp.outputs[0], vo.inputs['Vector'])
crack = rock.ramp(vo.outputs[0], [(0, (.35, .3, .28, 1)), (.03, (1, 1, 1, 1))])
col = rock.mix(.55, base, rock.ramp(thin, [(.3, (.5, .45, .42, 1)), (.55, (1, 1, 1, 1))]), 'MULTIPLY'); col = rock.mix(.55, col, rock.ramp(fine, [(.32, (.4, .37, .35, 1)), (.6, (1, 1, 1, 1))]), 'MULTIPLY')
col = rock.mix(.5, col, rock.ramp(grain, [(.35, (.5, .47, .45, 1)), (.6, (1, 1, 1, 1))]), 'MULTIPLY'); col = rock.mix(.55, col, crack, 'MULTIPLY')
rock.color(rock.mix(.4, col, rock.ramp(veins, [(.4, (.6, .55, .52, 1)), (.6, (1, 1, 1, 1))]), 'MULTIPLY')); rock.bump(rock.math('ADD', rock.math('ADD', fine, rock.math('MULTIPLY', thin, 1.2)), rock.math('ADD', rock.math('MULTIPLY', grain, .35), rock.math('MULTIPLY', crack, .4))), 1.0, .12)
r = Builder('rock', rock); zs = np.concatenate([np.linspace(0, -DEPTH, 401)]); N = {}
def rr(i, k):  # rough hewn wall, still seamless
    if (i, k) not in N: N[i, k] = 0 if i in (0, 40) else (random.random() - .5) * .035 + .02 * math.sin(zs[k] * 11 + i * .3) + .02 * math.sin(i * .9 + zs[k] * 1.3)
    return R(zs[k]) + N[i, k]
for k in range(400):
    a, b = zs[k], zs[k + 1]
    for i in range(40): r.face([(rr(i, k + 1) * arc[i][0], rr(i, k + 1) * arc[i][1], b), (rr(i + 1, k + 1) * arc[i + 1][0], rr(i + 1, k + 1) * arc[i + 1][1], b), (rr(i + 1, k) * arc[i + 1][0], rr(i + 1, k) * arc[i + 1][1], a), (rr(i, k) * arc[i][0], rr(i, k) * arc[i][1], a)])
    r.face([(-W, 0, b), (-R(b), 0, b), (-R(a), 0, a), (-W, 0, a)]); r.face([(R(b), 0, b), (W, 0, b), (W, 0, a), (R(a), 0, a)])
r.face([(-W, 0, -120), (W, 0, -120), (W, 0, -DEPTH), (-W, 0, -DEPTH)]); r.object()
wm = M('water'); wm.color(c('#0a2230')); wm.rough(.04); wm.b.inputs['Specular IOR Level'].default_value = .8; wm.bump(wm.noise(2.2, 2), .12, .05)
w = Builder('water', wm); w.face([(-R(-50), 0, -DEPTH + .02)] + [(R(-50) * 1.1 * a, R(-50) * 1.1 * b, -DEPTH + .02) for a, b in arc[::-1]]); w.object()

# ----- gold depth marks every 10 m: rings on the shaft and ticks on the cut face -----
gm = plain('gold', GOLD, .4, 1.3, 0); g = Builder('gold', gm)
for d in range(10, 51, 10):
    zz = -d + (.12 if d == 50 else 0)
    for i in range(40): (a, b), (e, f), q = arc[i], arc[i + 1], R(zz) - .06; g.face([(q * a, q * b, zz - .05), (q * e, q * f, zz - .05), (q * e, q * f, zz + .05), (q * a, q * b, zz + .05)])
    g.box(R(zz), R(zz) + 2.6, -.05, .0, zz - .05, zz + .05)
go = g.object()

# ----- inside the house: curb, winch, rope, lantern, one person for the scale -----
b = B['stone', 0]
b.lathe([(1.12, -.1), (1.12, .95), (1.55, .95), (1.55, 0)][::-1], a0=0, a1=180, n=32)
for s in (-1, 1): b.box(min(s * 1.12, s * 1.55), max(s * 1.12, s * 1.55), 0, .02, 0, .95); B['wood', 0].box(s * 1.35 - .1, s * 1.35 + .1, 0, .22, .95, 2.7)
B['wood', 0].beam((-1.7, .12, 2.55), (1.7, .12, 2.55), .24, .24, (0, 1, 0)); person(B['person', 0], 2.35, .7)
for x, y in ((-8.5, -12), (-7.7, -12.4)): person(B['person', 1], x, y)
for q in B.values():
    if q.f: q.object()
drop = path([(0, 0.6), (2.5, 1.4), (3.2, 4), (5.35, 48.6), (6, 49.4)]); depth = lambda s: float(drop(s)[0])
lm = plain('lantern', (1, .5, .14, 1), .4, 14, 0); lb = Builder('lantern', lm); lb.lathe([(0, -.16), (.1, -.13), (.1, .13), (0, .16)], n=12); lo = lb.object()
cg = Builder('cage', back['dark']); cg.lathe([(0, .14), (.15, .14), (.04, .26), (0, .27)], n=12); cg.lathe([(0, -.2), (.14, -.2), (.14, -.15), (0, -.15)], n=12)
for i in range(4): a = math.pi / 2 * i + .4; cg.beam((.125 * math.cos(a), .125 * math.sin(a), -.18), (.125 * math.cos(a), .125 * math.sin(a), .17), .018, .018, (math.cos(a), math.sin(a), 0))
cg.object().parent = lo
rb = Builder('rope', back['dark']); rb.box(-.02, .02, -.02, .02, 0, 1); ro = rb.object()
li = lamp((0, .3, 0), 240, (1, .56, .22), .12)
animate(lo, 'location', lambda s: (0, .32, -depth(s)), F); animate(li, 'location', lambda s: (0, .32, -depth(s)), F)
ro.location = (0, .32, 2.5); animate(ro, 'scale', lambda s: (1, 1, -(2.5 + depth(s))), F)

# ----- light: evening sun first, darker when the ground opens -----
su = sun(216, 24, 4.2, (1, .80, .60)); bg = sky(c('#1d3a68'), c('#c9b3a6'), .9, c('#1a2740')); room = lamp((-1.5, 2.6, 3.9), 90, (1, .66, .34), .3)
animate(su.data, 'energy', lambda s: 4.2 - 2.9 * ease(s, 1.5, 3.2) - 1.1 * ease(s, 3.2, 4.2), F); animate(bg.inputs[1], 'default_value', lambda s: .9 - .5 * ease(s, 1.5, 3.2) - .22 * ease(s, 3.2, 4.2), F)
animate(li.data, 'energy', lambda s: 300 - 120 * ease(s, 4.8, 5.4), F)
for k in range(9):  # the whole shaft glows while the picture is wide
    q = lamp((0, .1, -3 - k * 5.5), 0, (1, .60, .27), .2); animate(q.data, 'energy', lambda s, k=k: 270 * ease(s, 2.0 + k * .07, 2.5 + k * .07) * (1 - .93 * ease(s, 3.5, 4.3)), F)
for v in cuts: animate(v, 'default_value', lambda s: 170 * ease(s, 1.05, 3.1) ** 1.9 - .1, F)

fill = lamp((-2, -4, 0), 0, (.55, .72, 1), .8); animate(fill, 'location', lambda s: (-2.2, -4.2, 2.5 - depth(s)), F); animate(fill.data, 'energy', lambda s: 170 * ease(s, 3.4, 4.3), F)
cam = [(0, -13.5, -31, 3.0, 4.2, 0, 11.5, 56), (1.1, -9, -38, 5, 3.6, 0, 9, 56), (2.65, 1.5, -100, -6, 1.5, 0, -5.5, 56), (3.15, 1.2, -88, -9, .8, 0, -10, 56), (4.05, .5, -7.5, -20, 0, 0, -24.5, 58), (4.7, .3, -4.2, -33, 0, .2, -37.5, 60), (5.4, .15, -3.3, -44.6, 0, .3, -48.6, 60), (6, .1, -3.0, -45.6, 0, .3, -49.2, 58)]
camera(cam, F)
if A.track: track(A.track, F, lambda i: dict(lantern=(0, .3, -depth(i / 30)), top=(TX, TY, 41), foot=(TX, TY, 0), ground=(0, 0, 0), **{f'm{d}': (R(-d) + 2.7, 0, -d) for d in range(10, 51, 10)}), lambda i: dict(depth=round(depth(i / 30), 2)))
if not A.track: render(A.out, F, A.only)
