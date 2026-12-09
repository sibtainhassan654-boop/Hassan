"""Render settings: PS2-era look. Renders at half resolution (540x960) with the
fast Workbench engine (flat studio light, hard shadows, cavity outlines) on a
transparent background; post.py adds the sky, haze and upscales to 1080x1920.
Set engine='EEVEE' for a softer, slower look."""
import math
import bpy


def setup(scene, frame_end, engine='WORKBENCH', res=(540, 960), fps=30, exposure=0.55, studio='Default'):
    scene.frame_start = 1
    scene.frame_end = frame_end
    scene.render.fps = fps
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    if engine == 'EEVEE':
        scene.render.engine = 'BLENDER_EEVEE'
        scene.eevee.taa_render_samples = 8
        sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
        sun.data.energy = 4.0
        sun.rotation_euler = (math.radians(50), math.radians(10), math.radians(-35))
        scene.collection.objects.link(sun)
        world = scene.world or bpy.data.worlds.new('w')
        scene.world = world
        world.color = (0.55, 0.6, 0.65)
    else:
        scene.render.engine = 'BLENDER_WORKBENCH'
        sh = scene.display.shading
        sh.light = 'STUDIO'
        sh.studio_light = studio
        sh.color_type = 'TEXTURE'
        sh.show_shadows = True
        sh.shadow_intensity = 0.45
        sh.show_cavity = True
        sh.cavity_type = 'WORLD'
        sh.cavity_ridge_factor = 0.6
        sh.cavity_valley_factor = 1.0
        sh.show_object_outline = False
        sh.show_specular_highlight = False
        scene.display.light_direction = (0.45, -0.35, 0.82)
        scene.display.shadow_shift = 0.05
        scene.display.render_aa = 'FXAA'
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'None'
    scene.view_settings.exposure = exposure
