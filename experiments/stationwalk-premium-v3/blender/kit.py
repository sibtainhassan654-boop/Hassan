"""Stationwalk 3D kit for Blender (bpy, Cycles on the processor). Everything is procedural: no downloaded textures.
Reusable parts: scene(), light rigs, materials, Builder (geometry in metres), cutaway materials, camera paths, frame renderer."""
import bpy, json, math, os, resource, sys, time
import numpy as np
from mathutils import Vector

GOLD = (0.90, 0.53, 0.11, 1)
def hexc(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple((x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4) for x in c) + (1,)

# ---------- scene ----------
def scene(w=720, h=1280, samples=32, exposure=0.0, bounces=3, blur=0.0):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'; c = s.cycles
    c.device = 'CPU'; c.samples = samples; c.use_adaptive_sampling = True; c.adaptive_threshold = 0.03
    c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_prefilter = 'FAST'
    c.max_bounces = bounces; c.diffuse_bounces = bounces - 1; c.glossy_bounces = 2; c.transparent_max_bounces = 12
    c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 4
    s.render.use_persistent_data = True; s.render.fps = 30
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, 100
    s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Medium High Contrast'; s.view_settings.exposure = exposure
    s.render.image_settings.file_format = 'PNG'; s.render.image_settings.compression = 20
    if blur: s.render.use_motion_blur = True; s.render.motion_blur_shutter = blur
    s.world = bpy.data.worlds.new('w'); s.world.use_nodes = True
    return s

def sky(top, horizon, strength=1.0, below=None):
    """Simple gradient sky; returns the background node so the strength can be animated."""
    t = bpy.context.scene.world.node_tree; n, l = t.nodes, t.links; bg = n['Background']
    co, sep, r = n.new('ShaderNodeTexCoord'), n.new('ShaderNodeSeparateXYZ'), n.new('ShaderNodeValToRGB')
    l.new(co.outputs['Generated'], sep.inputs[0]); l.new(sep.outputs[2], r.inputs[0]); l.new(r.outputs[0], bg.inputs[0])
    e = r.color_ramp.elements; e[0].position, e[0].color = 0.0, below or horizon; e[1].position, e[1].color = 0.55, top
    m = e.new(0.03); m.color = horizon; r.color_ramp.interpolation = 'EASE'
    bg.inputs[1].default_value = strength; return bg

def sun(az, el, strength, color=(1, .82, .6), angle=1.5):
    d = bpy.data.lights.new('sun', 'SUN'); d.energy, d.color, d.angle = strength, color, math.radians(angle)
    o = bpy.data.objects.new('sun', d); bpy.context.collection.objects.link(o)
    a, e = math.radians(az), math.radians(el); v = Vector((math.cos(e) * math.sin(a), math.cos(e) * math.cos(a), math.sin(e)))
    o.rotation_euler = v.to_track_quat('Z', 'Y').to_euler(); return o
def lamp(pos, watts, color=(1, .55, .2), r=.15):
    d = bpy.data.lights.new('lamp', 'POINT'); d.energy, d.color, d.shadow_soft_size = watts, color, r
    o = bpy.data.objects.new('lamp', d); bpy.context.collection.objects.link(o); o.location = pos; return o

# ---------- materials ----------
class M:
    """Small helper around one node material."""
    def __init__(s, name):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.n, s.l = s.m.node_tree.nodes, s.m.node_tree.links
        s.b = s.n['Principled BSDF']; s.b.inputs['Specular IOR Level'].default_value = .25
    def node(s, kind, **k):
        x = s.n.new('ShaderNode' + kind)
        for a, v in k.items(): setattr(x, a, v)
        return x
    def link(s, a, b): s.l.new(a, b)
    def pos(s): return s.node('NewGeometry').outputs['Position']
    def noise(s, scale, detail=4, vec=None, stretch=None):
        x = s.node('TexNoise'); x.inputs['Scale'].default_value = scale; x.inputs['Detail'].default_value = detail; v = vec or s.pos()
        if stretch: mp = s.node('Mapping'); mp.inputs['Scale'].default_value = stretch; s.link(v, mp.inputs[0]); v = mp.outputs[0]
        s.link(v, x.inputs['Vector']); return x.outputs[0]
    def ramp(s, fac, stops):
        r = s.node('ValToRGB'); s.link(fac, r.inputs[0]); e = r.color_ramp.elements
        while len(e) < len(stops): e.new(.5)
        for q, (p, c) in zip(e, stops): q.position, q.color = p, c
        return r.outputs[0]
    def mix(s, f, a, b, mode='MIX'):
        x = s.node('Mix', data_type='RGBA', blend_type=mode)
        for i, v in ((0, f), (6, a), (7, b)):
            if hasattr(v, 'links'): s.link(v, x.inputs[i])
            else: x.inputs[i].default_value = v
        return x.outputs[2]
    def math(s, op, a, b=0.0):
        x = s.node('Math', operation=op)
        for i, v in enumerate((a, b)):
            if hasattr(v, 'links'): s.link(v, x.inputs[i])
            else: x.inputs[i].default_value = v
        return x.outputs[0]
    def bump(s, h, strength=.5, dist=.03):
        x = s.node('Bump'); x.inputs['Strength'].default_value = strength; x.inputs['Distance'].default_value = dist
        s.link(h, x.inputs['Height']); s.link(x.outputs[0], s.b.inputs['Normal'])
    def color(s, c): (s.link(c, s.b.inputs['Base Color']) if hasattr(c, 'links') else setattr(s.b.inputs['Base Color'], 'default_value', c))
    def rough(s, v): s.b.inputs['Roughness'].default_value = v
    def emit(s, c, k): s.b.inputs['Emission Color'].default_value = c; s.b.inputs['Emission Strength'].default_value = k

def plain(name, col, rough=.8, emit=0, var=.25):
    m = M(name); m.rough(rough)
    if var: m.color(m.mix(m.ramp(m.noise(1.7), [(.3, (0, 0, 0, 1)), (.7, (1, 1, 1, 1))]), tuple(x * (1 - var) for x in col[:3]) + (1,), col))
    else: m.color(col)
    if emit: m.emit(col, emit)
    return m
def ashlar(name, a, b, mortar, w=.9, h=.42, bump=.6, grime=.45):
    """Squared stone courses, drawn on the metre UVs of the Builder."""
    m = M(name); m.rough(.88); uv = m.node('TexCoord').outputs['UV']
    k = m.node('TexBrick'); m.link(uv, k.inputs['Vector']); k.offset = .43
    for i, v in dict(Scale=1, **{'Mortar Size': .018, 'Mortar Smooth': .4, 'Bias': 0, 'Brick Width': w, 'Row Height': h}).items(): k.inputs[i].default_value = v
    for i, v in dict(Color1=a, Color2=b, Mortar=mortar).items(): k.inputs[i].default_value = v
    big, fine = m.noise(.35, 3), m.noise(9, 3)
    c = m.mix(grime, k.outputs[0], m.ramp(big, [(.3, (.25, .23, .22, 1)), (.65, (1, 1, 1, 1))]), 'MULTIPLY')
    c = m.mix(.35, c, m.ramp(fine, [(.3, (.35, .33, .3, 1)), (.7, (1, 1, 1, 1))]), 'MULTIPLY'); m.color(c)
    m.bump(m.math('ADD', m.math('MULTIPLY', k.outputs[1], -1.0), m.math('MULTIPLY', fine, .55)), bump, .05); return m
def tiles(name, a, b):
    m = ashlar(name, a, b, tuple(x * .25 for x in a[:3]) + (1,), .22, .32, .8, .5); m.rough(.75); return m
def vcol_stone(name, bump=.55, tint=None):
    """Stone whose basic colour comes from the vertex colours (one shade per block)."""
    m = M(name); m.rough(.9); a = m.node('VertexColor', layer_name='Col').outputs[0]
    f, g = m.noise(5, 5), m.noise(.8, 2)
    c = m.mix(.55, a, m.ramp(f, [(.32, (.28, .26, .24, 1)), (.62, (1, 1, 1, 1))]), 'MULTIPLY')
    c = m.mix(.4, c, m.ramp(g, [(.35, (.45, .42, .4, 1)), (.6, (1, 1, 1, 1))]), 'MULTIPLY'); m.color(c if not tint else m.mix(.5, c, tint, 'MULTIPLY'))
    m.bump(f, bump, .06); return m

def cutaway(m, edge=.35, strength=5, squash=.55):
    """Makes a material dissolve in a growing ellipse round x=0,z=0. Returns the value to animate (radius in metres)."""
    out = next(x for x in m.n if x.type == 'OUTPUT_MATERIAL'); src = out.inputs[0].links[0].from_socket
    sp = m.node('SeparateXYZ'); m.link(m.pos(), sp.inputs[0]); z = m.math('MULTIPLY', sp.outputs[2], squash)
    y = m.math('MULTIPLY', sp.outputs[1], .5)
    d = m.math('SQRT', m.math('ADD', m.math('ADD', m.math('MULTIPLY', sp.outputs[0], sp.outputs[0]), m.math('MULTIPLY', y, y)), m.math('MULTIPLY', z, z)))
    d = m.math('ADD', d, m.math('MULTIPLY', m.noise(.9, 3), 1.6))
    v = m.node('Value'); v.name = 'cut'; v.outputs[0].default_value = 0
    k = m.math('SUBTRACT', d, v.outputs[0])
    em = m.node('Emission'); em.inputs[0].default_value = GOLD; em.inputs[1].default_value = strength
    a, b, t = m.node('MixShader'), m.node('MixShader'), m.node('BsdfTransparent')
    m.link(m.math('LESS_THAN', k, edge), a.inputs[0]); m.link(src, a.inputs[1]); m.link(em.outputs[0], a.inputs[2])
    m.link(m.math('LESS_THAN', k, 0.0), b.inputs[0]); m.link(a.outputs[0], b.inputs[1]); m.link(t.outputs[0], b.inputs[2]); m.link(b.outputs[0], out.inputs[0])
    return v.outputs[0]

# ---------- geometry ----------
class Builder:
    """Collects faces with metre UVs and block colours, and becomes one object."""
    def __init__(s, name, mat): s.name, s.mat, s.v, s.f, s.uv, s.c = name, mat, [], [], [], []
    def face(s, pts, uv=None, col=(1, 1, 1, 1)):
        i = len(s.v); s.v += [tuple(p) for p in pts]; s.f.append(tuple(range(i, i + len(pts))))
        if uv is None:
            p = [Vector(q) for q in pts]; n = (p[1] - p[0]).cross(p[2] - p[0])
            if n.length: n.normalize()
            if abs(n.z) > .85: uv = [(q.x, q.y) for q in p]
            else:
                h = Vector((-n.y, n.x, 0)).normalized(); up = n.cross(h); uv = [(q.dot(h), q.dot(up)) for q in p]
        s.uv += uv; s.c += [col] * len(pts)
    def hexa(s, p, col=(1, 1, 1, 1)):
        """8 corners: 4 below, 4 above, both counter-clockwise from above."""
        for q in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)): s.face([p[i] for i in q], col=col)
    def box(s, x0, x1, y0, y1, z0, z1, col=(1, 1, 1, 1)):
        s.hexa([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], col)
    def beam(s, a, b, w, d, n, col=(1, 1, 1, 1)):
        """A bar from a to b; w is seen, d is the depth along the normal n."""
        a, b, n = Vector(a), Vector(b), Vector(n).normalized(); t = (b - a).normalized(); u = t.cross(n) * w / 2; k = n * d
        s.hexa([a - u, a + u, a + u + k, a - u + k, b - u, b + u, b + u + k, b - u + k], col)
    def lathe(s, prof, cx=0, cy=0, a0=0, a1=360, n=48, col=(1, 1, 1, 1)):
        for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
            for i in range(n):
                p, q = [math.radians(a0 + (a1 - a0) * k / n) for k in (i, i + 1)]; R = max(r0, r1)
                P = lambda r, a, z: (cx + r * math.cos(a), cy + r * math.sin(a), z)
                s.face([P(r0, p, z0), P(r0, q, z0), P(r1, q, z1), P(r1, p, z1)], [(p * R, z0), (q * R, z0), (q * R, z1 + abs(r1 - r0)), (p * R, z1 + abs(r1 - r0))], col)
    def object(s, smooth=False, bevel=0, coll=None):
        me = bpy.data.meshes.new(s.name); me.from_pydata(s.v, [], s.f)
        u = me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv', np.array(s.uv, 'f').ravel())
        c = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER'); c.data.foreach_set('color', np.array(s.c, 'f').ravel())
        me.materials.append(s.mat.m if isinstance(s.mat, M) else s.mat); me.validate(); me.update()
        if smooth: me.shade_smooth()
        o = bpy.data.objects.new(s.name, me); (coll or bpy.context.collection).objects.link(o)
        if bevel: b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 2; b.limit_method = 'ANGLE'
        return o
def person(b, x, y, z=0, h=1.75, col=(1, 1, 1, 1), n=14):
    """A plain figure, only to show the scale."""
    k = h / 1.75
    b.lathe([(.0, z), (.17 * k, z + .02), (.15 * k, z + .8 * k), (.23 * k, z + 1.05 * k), (.24 * k, z + 1.38 * k), (.08 * k, z + 1.5 * k)], x, y, n=n, col=col)
    b.lathe([(.0, z + 1.48 * k), (.09 * k, z + 1.52 * k), (.115 * k, z + 1.63 * k), (.08 * k, z + 1.72 * k), (0, z + 1.75 * k)], x, y, n=n, col=col)

# ---------- movement ----------
def ease(t, a, b):
    x = min(1, max(0, (t - a) / (b - a))); return x * x * x * (x * (6 * x - 15) + 10)
def path(keys):
    """Smooth curve through (time, v1, v2, ...) without overshoot (monotone cubic)."""
    K = np.array(keys, float); T, V = K[:, 0], K[:, 1:]; h = np.diff(T)[:, None]; d = np.diff(V, axis=0) / h; m = np.zeros_like(V)
    for i in range(1, len(T) - 1):
        same = d[i - 1] * d[i] > 0; w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
        with np.errstate(all='ignore'): m[i] = np.where(same, (w1 + w2) / (w1 / d[i - 1] + w2 / d[i]), 0)
    m[0], m[-1] = d[0] * .6, d[-1] * .25
    def f(t):
        t = min(T[-1], max(T[0], t)); i = min(len(T) - 2, int(np.searchsorted(T, t, 'right')) - 1); H = T[i + 1] - T[i]; s = (t - T[i]) / H
        return (2*s**3 - 3*s**2 + 1) * V[i] + (s**3 - 2*s**2 + s) * H * m[i] + (3*s**2 - 2*s**3) * V[i + 1] + (s**3 - s**2) * H * m[i + 1]
    return f
def camera(keys, frames, fps=30, focus=None):
    """keys: (seconds, x, y, z, target x, y, z, vertical angle)."""
    d = bpy.data.cameras.new('cam'); o = bpy.data.objects.new('cam', d); bpy.context.collection.objects.link(o); s = bpy.context.scene; s.camera = o
    d.sensor_fit = 'VERTICAL'; d.clip_end = 2000; d.clip_start = .05; f = path(keys); s.frame_start, s.frame_end = 0, frames - 1; last = None
    for i in range(-1, frames + 1):
        p = f(i / fps); o.location = p[:3]; e = (Vector(p[3:6]) - Vector(p[:3])).to_track_quat('-Z', 'Y').to_euler('XYZ', last) if last else (Vector(p[3:6]) - Vector(p[:3])).to_track_quat('-Z', 'Y').to_euler('XYZ')
        o.rotation_euler = last = e; d.angle_y = math.radians(p[6]) if hasattr(d, 'angle_y') else 0
        o.keyframe_insert('location', frame=i); o.keyframe_insert('rotation_euler', frame=i); d.keyframe_insert('lens', frame=i)
    return o
def animate(target, prop, fn, frames, fps=30, index=-1):
    for i in range(-1, frames + 1):
        v = fn(i / fps); setattr(target, prop, v); target.keyframe_insert(prop, frame=i)

# ---------- rendering ----------
def project(points):
    """Where 3D points are in the picture (0..1 from the left and from the top)."""
    from bpy_extras.object_utils import world_to_camera_view as w
    s = bpy.context.scene; r = {}
    for k, p in points.items(): q = w(s, s.camera, Vector(p)); r[k] = [round(q.x, 4), round(1 - q.y, 4), round(q.z, 2)]
    return r
def track(file, frames, points, extra=None):
    s, out = bpy.context.scene, []
    for i in range(frames): s.frame_set(i); out.append(dict(project(points(i) if callable(points) else points), **(extra(i) if extra else {})))
    json.dump(out, open(file, 'w'))
def render(folder, frames, only=None):
    """Numbered frames; what is there already is skipped, so an interruption costs nothing. Timings go to stats.json."""
    os.makedirs(folder, exist_ok=True); s = bpy.context.scene; f = os.path.join(folder, 'stats.json'); st = json.load(open(f)) if os.path.exists(f) else {}
    for i in (only if only is not None else range(frames)):
        p = os.path.join(folder, f'{i:04d}.png')
        if os.path.exists(p) and only is None: continue
        s.frame_set(i); s.render.filepath = p; t = time.time(); bpy.ops.render.render(write_still=True)
        st[str(i)] = round(time.time() - t, 2); st['peak_ram_mb'] = max(st.get('peak_ram_mb', 0), resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024)
        json.dump(st, open(f, 'w')); print('FRAME', i, st[str(i)], 's', st['peak_ram_mb'], 'MB', flush=True)
def args():
    import argparse
    a = argparse.ArgumentParser(); a.add_argument('out'); a.add_argument('--only'); a.add_argument('--size', default='720x1280'); a.add_argument('--samples', type=int, default=32)
    a.add_argument('--track'); a.add_argument('--glb'); a.add_argument('--blur', type=float, default=.35); x = a.parse_args(sys.argv[1:])
    x.w, x.h = map(int, x.size.split('x')); x.only = [int(q) for q in x.only.split(',')] if x.only else None; return x
