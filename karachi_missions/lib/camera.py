"""Shot-based camera system.

Each shot is its own camera bound to a timeline marker, so cuts are exact.
A shot can move (keyed positions), track a target (an object, optionally
with an offset, or keyed points), animate focal length (dramatic zooms)
and shake (noise on the look-at target)."""
import math
import bpy
from mathutils import Vector
from . import core as C


class ShotList:
    def __init__(self, scene):
        self.scene = scene
        self.shots = []

    def shot(self, name, start, end, cam_keys, look=None, look_keys=None, lens=35,
             lens_keys=None, shake=0.0, follow=None, look_offset=(0, 0, 0), interp='BEZIER'):
        """cam_keys: [(frame, (x,y,z))]; look: object to track; look_keys: [(frame, (x,y,z))];
        follow: object whose position the camera copies (+offset, world space)."""
        cd = bpy.data.cameras.new(name)
        cd.lens = lens
        cd.clip_start = 0.05
        cd.clip_end = 400
        cam = bpy.data.objects.new(name, cd)
        C._collection('Cameras').objects.link(cam)
        tgt = C.empty(name + '_target', coll='Cameras')
        tgt.location = look_offset
        if look is not None:
            cons = tgt.constraints.new('COPY_LOCATION')
            cons.target = look
            if isinstance(look, bpy.types.Object) and look.type == 'ARMATURE':
                cons.subtarget = 'head'
                cons.head_tail = 0.0
            # offset via a child empty would be cleaner; keep it simple:
            cons.use_offset = True
        if look_keys:
            for f, p in look_keys:
                C.key_loc(tgt, f, p)
            C.set_interp(tgt, interp)
        if shake:
            ad = tgt.animation_data or tgt.animation_data_create()
            if not look_keys:
                C.key_loc(tgt, start, tgt.location[:])
            for fc in C.fcurves_of(tgt.animation_data.action):
                if fc.data_path == 'location':
                    mod = fc.modifiers.new('NOISE')
                    mod.scale = 3.0
                    mod.strength = shake
                    mod.phase = fc.array_index * 13 + start
        tr = cam.constraints.new('TRACK_TO')
        tr.target = tgt
        tr.track_axis = 'TRACK_NEGATIVE_Z'
        tr.up_axis = 'UP_Y'
        if follow is not None:
            cl = cam.constraints.new('COPY_LOCATION')
            cl.target = follow
            cl.use_offset = True
            cam.constraints.move(1, 0)
        for f, p in cam_keys:
            C.key_loc(cam, f, p)
        C.set_interp(cam, interp)
        if lens_keys:
            for f, l in lens_keys:
                cd.lens = l
                cd.keyframe_insert('lens', frame=f)
        m = self.scene.timeline_markers.new(name, frame=start)
        m.camera = cam
        self.shots.append((name, start, end, cam))
        if self.scene.camera is None:
            self.scene.camera = cam
        return cam, tgt
