import bpy, math, sys
from mathutils import Vector
mode=(sys.argv[sys.argv.index('--')+1:] or ['logo'])[0] if '--' in sys.argv else 'logo'
if mode not in ('logo','globe','flyover'): raise ValueError('Choose logo, globe or flyover')
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
if mode=='logo':
    bpy.ops.object.text_add(rotation=(math.pi/2,0,0)); o=bpy.context.object; o.data.body='SIGNAL DESK'; o.data.align_x='CENTER'; o.data.extrude=.10
    o.rotation_euler.keyframe_insert(data_path='rotation_euler',frame=1); o.rotation_euler.z=2*math.pi; o.rotation_euler.keyframe_insert(data_path='rotation_euler',frame=96)
else:
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.4); o=bpy.context.object
    mat=bpy.data.materials.new('Ocean'); mat.diffuse_color=(.05,.35,.8,1); o.data.materials.append(mat)
    if mode=='flyover':
        for i in range(12):
            bpy.ops.mesh.primitive_cube_add(size=.5,location=(i%4-1.5,i//4-1,-1.4)); bpy.context.object.scale.z=1+i%3
bpy.ops.object.camera_add(location=(0,-7,3)); c=bpy.context.object; s.camera=c
c.rotation_euler=(-c.location).to_track_quat('-Z','Y').to_euler()
if mode=='flyover':
    for f,pos in [(1,(0,-7,3)),(96,(5,2,4))]:
        c.location=pos; c.rotation_euler=(-Vector(pos)).to_track_quat('-Z','Y').to_euler(); c.keyframe_insert(data_path='location',frame=f); c.keyframe_insert(data_path='rotation_euler',frame=f)
bpy.ops.object.light_add(type='AREA',location=(0,-4,5)); bpy.context.object.data.energy=1800
s.render.resolution_x=360; s.render.resolution_y=640; s.render.resolution_percentage=100; s.render.fps=24; s.frame_end=96
s.render.filepath='//preview/frame-'; s.render.image_settings.file_format='PNG'; bpy.ops.render.render(animation=True)
