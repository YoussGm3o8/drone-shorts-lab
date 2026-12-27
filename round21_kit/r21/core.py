import bpy, math, numpy as np, os, time
from mathutils import Vector as V, Quaternion, Matrix, Euler
def reset(W=720,H=1280,spp=24,exposure=0.,look='AgX - Medium High Contrast',blur=.5,fps=30,threads=0):
    bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene; s.render.engine='CYCLES'; c=s.cycles; r=s.render; r.resolution_x,r.resolution_y=W,H; r.resolution_percentage=100; r.fps=fps; r.use_persistent_data=True; c.device='CPU'
    c.samples=spp; c.use_adaptive_sampling=True; c.adaptive_threshold=.06; c.adaptive_min_samples=max(4,spp//3); c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.denoising_input_passes='RGB_ALBEDO'; c.denoising_prefilter='ACCURATE'; c.denoising_quality='BALANCED'
    c.max_bounces=5; c.diffuse_bounces=2; c.glossy_bounces=3; c.transmission_bounces=6; c.transparent_max_bounces=96; c.volume_bounces=0; c.sample_clamp_indirect=3; c.sample_clamp_direct=0; c.caustics_reflective=c.caustics_refractive=False; c.blur_glossy=1.0; c.use_light_tree=False; c.debug_use_spatial_splits=False; c.pixel_filter_type='BLACKMAN_HARRIS'
    if blur: r.use_motion_blur=True; r.motion_blur_shutter=blur; r.motion_blur_position='CENTER'
    if threads: r.threads_mode='FIXED'; r.threads=threads
    v=s.view_settings; v.view_transform='AgX'; v.look=look; v.exposure=exposure; s.view_layers[0].use_pass_z=True; i=r.image_settings; i.media_type='MULTI_LAYER_IMAGE'; i.file_format='OPEN_EXR_MULTILAYER'; i.color_depth='16'; i.exr_codec='DWAA'
    cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); s.collection.objects.link(cam); s.camera=cam; cam.data.sensor_fit='VERTICAL'; cam.data.clip_start=.01; cam.data.clip_end=20000; cam.rotation_mode='QUATERNION'; return s
def look(eye,at,fov=40,focus=None,fstop=None,roll=0):
    """fov is top to bottom in degrees"""
    c=bpy.context.scene.camera; eye,at=V(eye),V(at); c.location=eye; q=(at-eye).to_track_quat('-Z','Y'); c.rotation_quaternion=q@Quaternion((0,0,1),math.radians(roll)); c.data.sensor_height=24; c.data.angle=math.radians(fov); d=c.data.dof
    d.use_dof=fstop is not None; d.focus_distance=(at-eye).length if focus is None else focus; d.aperture_fstop=fstop or 8; d.aperture_blades=7
def render(path,frame=None):
    s=bpy.context.scene; t=time.time()
    if frame is not None: s.frame_set(frame)
    s.render.filepath=path; bpy.ops.render.render(write_still=True); return time.time()-t

def bake_lut(look,f,n=48):
    """Blender's own film look as a table, so that the look can be put on after the render"""
    s=bpy.context.scene; v=s.view_settings; v.look=look; v.exposure=0; g=.18*2**np.linspace(-10,7,n); R,G,B=np.meshgrid(g,g,g,indexing='ij'); a=np.ones((n**3,4),np.float32); a[:,0],a[:,1],a[:,2]=R.ravel(),G.ravel(),B.ravel(); im=bpy.data.images.new('l',n*n,n,float_buffer=True); im.pixels.foreach_set(a.ravel()); i=s.render.image_settings; o=(i.media_type,i.file_format,i.color_depth); i.media_type='IMAGE'; i.file_format='PNG'; i.color_mode='RGB'; i.color_depth='16'; q=f[:-4]+f'_{os.getpid()}.png'; im.save_render(q,scene=s); os.replace(q,f); i.media_type,i.file_format,i.color_depth=o; bpy.data.images.remove(im)
