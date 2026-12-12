"""Blue-and-white charger turning on a banding wheel while a brush lays a cobalt ring.
Run: blender -b --factory-startup --python blender/dish.py -- <texture.png> <out_dir> [frame ...]
The dish really rotates in 3D; camera, lights and brush stay fixed."""
import bpy,sys,math
from mathutils import Vector
args=sys.argv[sys.argv.index('--')+1:]
TEX,OUT=args[0],args[1]
only=[int(a) for a in args[2:]]
N=int(__import__('os').environ.get('FRAMES','12'))   # frames in the cut
TURN=math.radians(float(__import__('os').environ.get('TURN','34')))  # dish rotation over the shot
R=1.0                      # dish radius (scene units)
RING=0.968*R               # the brush lays the lip line, which is the horizon arc from camera
S=bpy.context.scene
bpy.ops.wm.read_factory_settings(use_empty=True);S=bpy.context.scene
S.render.engine='CYCLES';S.cycles.device='GPU'
prefs=bpy.context.preferences.addons['cycles'].preferences
try:
    prefs.compute_device_type='METAL';prefs.get_devices()
    for d in prefs.devices:d.use=True
except Exception as e:print('cpu fallback',e);S.cycles.device='CPU'
S.cycles.samples=160;S.cycles.use_denoising=True
S.render.resolution_x,S.render.resolution_y=1920,1080
S.render.fps=24;S.frame_start,S.frame_end=1,N
S.render.use_motion_blur=True;S.render.motion_blur_shutter=.35
S.view_settings.view_transform='Standard'
S.render.image_settings.file_format='PNG'

def profile(r):
    """Height of the upper glazed surface at radius r: flat well, curved cavetto, everted rim."""
    x=r/R
    if x<.52:return .012*x*x
    if x<.80:
        u=(x-.52)/.28;return .0033+.105*(u*u*(3-2*u))
    return .1083+.035*(x-.80)/.20
# lathe mesh
import bmesh
bm=bmesh.new();RS,AS=96,256
rows=[]
for i in range(RS+1):
    r=R*i/RS;z=profile(r);row=[]
    for j in range(AS):
        a=2*math.pi*j/AS
        row.append(bm.verts.new((r*math.cos(a),r*math.sin(a),z)) if i else None)
    rows.append(row)
c=bm.verts.new((0,0,0))
for j in range(AS):bm.faces.new((c,rows[1][j],rows[1][(j+1)%AS]))
for i in range(1,RS):
    for j in range(AS):
        bm.faces.new((rows[i][j],rows[i+1][j],rows[i+1][(j+1)%AS],rows[i][(j+1)%AS]))
me=bpy.data.meshes.new('dish');bm.to_mesh(me);bm.free()
for p in me.polygons:p.use_smooth=True
dish=bpy.data.objects.new('dish',me);S.collection.objects.link(dish)
sol=dish.modifiers.new('t','SOLIDIFY');sol.thickness=.022;sol.offset=-1
# material: planar projection of the top-down painting + a ring that appears where the brush has passed
m=bpy.data.materials.new('glaze');m.use_nodes=True;nt=m.node_tree;nt.nodes.clear()
n=lambda t,**k:[setattr(x,a,b) for a,b in k.items()] and x if (x:=nt.nodes.new(t)) else x
def node(t):return nt.nodes.new(t)
out=node('ShaderNodeOutputMaterial');bsdf=node('ShaderNodeBsdfPrincipled')
geo=node('ShaderNodeTexCoord');mp=node('ShaderNodeMapping');img=node('ShaderNodeTexImage')
img.image=bpy.data.images.load(TEX);img.extension='EXTEND'
TEXFIT=float(__import__('os').environ.get('TEXFIT','0.5'))   # dish radius as fraction of texture width
mp.inputs['Scale'].default_value=(TEXFIT/R,TEXFIT/R,1);mp.inputs['Location'].default_value=(.5,.5,0)
nt.links.new(geo.outputs['Object'],mp.inputs['Vector']);nt.links.new(mp.outputs['Vector'],img.inputs['Vector'])
# ring mask in object space: radius band × angular progress
sep=node('ShaderNodeSeparateXYZ');nt.links.new(geo.outputs['Object'],sep.inputs[0])
def math_(op,a,b=None,c=None):
    x=node('ShaderNodeMath');x.operation=op
    for i,v in enumerate((a,b,c)):
        if v is None:continue
        if isinstance(v,(int,float)):x.inputs[i].default_value=v
        else:nt.links.new(v,x.inputs[i])
    return x.outputs[0]
rad=math_('SQRT',math_('ADD',math_('MULTIPLY',sep.outputs[0],sep.outputs[0]),math_('MULTIPLY',sep.outputs[1],sep.outputs[1])))
band=math_('MINIMUM',1,math_('MAXIMUM',0,math_('DIVIDE',math_('SUBTRACT',.030,math_('ABSOLUTE',math_('SUBTRACT',rad,RING))),.006)))
ang=math_('ARCTAN2',sep.outputs[1],sep.outputs[0])          # −π..π in dish space
prog=node('ShaderNodeValue');prog.label='progress'            # dish angle already painted, radians
# brush sits at world angle BR; dish point at object angle a is under the brush when a+rot=BR
BR=math.radians(113)
PRE=math.radians(24)                                          # line already laid at the cut-in
# the dish turns counter-clockwise, so painted object angles run from BR+PRE down to BR-turned
d=math_('WRAP',math_('SUBTRACT',BR+PRE,ang),2*math.pi,0)
wet=math_('LESS_THAN',d,prog.outputs[0])
fresh=math_('MULTIPLY',wet,math_('ADD',.72,math_('MULTIPLY',math_('DIVIDE',d,math_('MAXIMUM',prog.outputs[0],.001)),.28)))
ringa=math_('MULTIPLY',band,fresh)
mix=node('ShaderNodeMix');mix.data_type='RGBA'
nt.links.new(ringa,mix.inputs[0]);nt.links.new(img.outputs['Color'],mix.inputs[6]);mix.inputs[7].default_value=(.010,.028,.26,1)
nt.links.new(mix.outputs[2],bsdf.inputs['Base Color'])
bsdf.inputs['Roughness'].default_value=.07;bsdf.inputs['Coat Weight'].default_value=1;bsdf.inputs['Coat Roughness'].default_value=.03
bsdf.inputs['Subsurface Weight'].default_value=.08;bsdf.inputs['Subsurface Radius'].default_value=(.02,.02,.02)
nt.links.new(bsdf.outputs[0],out.inputs[0]);dish.data.materials.append(m)
# wheel head under the dish
bpy.ops.mesh.primitive_cylinder_add(vertices=128,radius=.62,depth=.06,location=(0,0,-.055));wheel=bpy.context.object
wm=bpy.data.materials.new('wheel');wm.use_nodes=True;b=next(x for x in wm.node_tree.nodes if x.type=='BSDF_PRINCIPLED')
b.inputs['Base Color'].default_value=(.05,.04,.035,1);b.inputs['Roughness'].default_value=.6;wheel.data.materials.append(wm)
# brush: bamboo shaft + ferrule + hair, tip resting on the ring at world angle BR
tip=Vector((RING*math.cos(BR),RING*math.sin(BR),profile(RING)+.004))
lean=Vector((-.36,-.22,1)).normalized()            # shaft leans toward far-left, exits the top of frame
def mat(name,col,rough):
    x=bpy.data.materials.new(name);x.use_nodes=True;q=next(y for y in x.node_tree.nodes if y.type=='BSDF_PRINCIPLED')
    q.inputs['Base Color'].default_value=(*col,1);q.inputs['Roughness'].default_value=rough;return x
def seg(a,b,r0,r1,material):
    L=(b-a).length
    bpy.ops.mesh.primitive_cone_add(vertices=48,radius1=r0,radius2=r1,depth=L,location=(a+b)/2)
    o=bpy.context.object;o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler();o.data.materials.append(material)
    for p in o.data.polygons:p.use_smooth=True
    return o
hair=mat('hair',(.006,.012,.07),.55);bamboo=mat('bamboo',(.55,.36,.14),.35);ferr=mat('ferrule',(.12,.07,.04),.3)
parts=[seg(tip,tip+lean*.09,.002,.026,hair),seg(tip+lean*.09,tip+lean*.17,.026,.020,hair),
       seg(tip+lean*.17,tip+lean*.23,.0215,.0215,ferr),seg(tip+lean*.23,tip+lean*2.4,.019,.0175,bamboo)]
# camera: low over the near rim so the far rim is the horizon arc at half height
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam'));S.collection.objects.link(cam);S.camera=cam
cam.data.lens=float(__import__('os').environ.get('LENS','62'));cam.data.sensor_width=36
CY=float(__import__('os').environ.get('CAMY','-2.55'));CZ=float(__import__('os').environ.get('CAMZ','.78'))
AIMY=float(__import__('os').environ.get('AIMY','.72'));AIMZ=float(__import__('os').environ.get('AIMZ','.17'))
cam.location=(0,CY,CZ)
cam.rotation_euler=(Vector((0,AIMY,AIMZ))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.dof.use_dof=True;cam.data.dof.focus_distance=(tip-cam.location).length;cam.data.dof.aperture_fstop=5.6
# light: big soft window from upper left-back, small warm kicker; dark warm world
def area(loc,size,power,col):
    L=bpy.data.lights.new('a','AREA');L.size=size;L.energy=power;L.color=col
    o=bpy.data.objects.new('a',L);S.collection.objects.link(o);o.location=loc
    o.rotation_euler=(Vector((0,.2,0))-Vector(loc)).to_track_quat('-Z','Y').to_euler();return o
area((-2.6,2.2,2.4),2.6,900,(1,.97,.93));area((2.8,-1.0,1.2),1.2,120,(1,.82,.62))
w=bpy.data.worlds.new('w');S.world=w;w.use_nodes=True
w.node_tree.nodes['Background'].inputs[0].default_value=(.030,.022,.017,1)
# backdrop far behind, slightly graded so the upper half is not flat
BG=__import__('os').environ.get('BACKDROP')
bpy.ops.mesh.primitive_plane_add(size=1,location=(0,7,2.2),rotation=(math.radians(90),0,0))
wall=bpy.context.object;wall.scale=(16,9,1)
if BG:
    wmat=bpy.data.materials.new('workshop');wmat.use_nodes=True;t=wmat.node_tree;t.nodes.clear()
    o=t.nodes.new('ShaderNodeOutputMaterial');e=t.nodes.new('ShaderNodeEmission');i=t.nodes.new('ShaderNodeTexImage')
    i.image=bpy.data.images.load(BG);e.inputs['Strength'].default_value=.5;i.extension='EXTEND'
    t.links.new(i.outputs['Color'],e.inputs['Color']);t.links.new(e.outputs[0],o.inputs[0]);wall.data.materials.append(wmat)
else:wall.data.materials.append(mat('wall',(.085,.055,.038),.9))
# animation: constant wheel speed; the ring has already been laid for a third of a turn at the cut-in
for f in (1,N):
    t=(f-1)/(N-1)
    for o in (dish,wheel):
        o.rotation_euler=(0,0,TURN*t);o.keyframe_insert('rotation_euler',frame=f)
    prog.outputs[0].default_value=PRE+TURN*t;prog.outputs[0].keyframe_insert('default_value',frame=f)
def linear(idb):
    ad=idb.animation_data
    if not ad or not ad.action:return
    act=ad.action
    curves=list(getattr(act,'fcurves',[]))
    for layer in getattr(act,'layers',[]):
        for strip in layer.strips:
            for bag in strip.channelbags:curves+=list(bag.fcurves)
    for fc in curves:
        for kp in fc.keyframe_points:kp.interpolation='LINEAR'
for idb in (dish,wheel,nt):linear(idb)
import os
os.makedirs(OUT,exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.dirname(os.path.abspath(__file__)),'dish.blend'))
for f in (only or range(1,N+1)):
    S.frame_set(f);S.render.filepath=os.path.join(OUT,f'{f:03d}.png');bpy.ops.render.render(write_still=True)
