"""Opening shot of the V5b segment (V4 frames 328–353): a blue-and-white dish turns on a banding wheel;
a brush comes down from above the frame and lays the rim line, which runs left from the brush tip.
Run: blender -b --factory-startup --python blender/qinghua.py -- <dish_tex.png> <out_dir> [frame ...]
The far rim is the film's line: its crest lands at 50.5 % of frame height with ~14 % sag at the frame edges."""
import bpy,sys,math,os,bmesh
from mathutils import Vector
args=sys.argv[sys.argv.index('--')+1:]
TEX,OUT=args[0],args[1];only=[int(a) for a in args[2:]]
N=25;CONTACT=7                     # frame 7 = timeline 334, the stick hit
R=1.0;RING=float(os.environ.get('RING','.944'));BR=math.radians(75.5)
TURN=math.radians(44)              # wheel rotation across the shot (counter-clockwise from above)
LENS,CAMD,CAMH=100,3.0,1.73
S=bpy.context.scene
bpy.ops.wm.read_factory_settings(use_empty=True);S=bpy.context.scene
S.render.engine='CYCLES'
try:
    pr=bpy.context.preferences.addons['cycles'].preferences;pr.compute_device_type='METAL';pr.get_devices()
    for d in pr.devices:d.use=True
    S.cycles.device='GPU'
except Exception as e:print('cpu',e)
S.cycles.samples=int(os.environ.get('SAMPLES','140'));S.cycles.use_denoising=True
S.render.resolution_x,S.render.resolution_y=1920,1080;S.render.fps=24;S.frame_start,S.frame_end=1,N
S.render.use_motion_blur=True;S.render.motion_blur_shutter=.45
S.view_settings.view_transform='AgX';S.view_settings.look='AgX - Medium High Contrast';S.view_settings.exposure=float(os.environ.get('EXPO','-0.2'))
S.render.image_settings.file_format='PNG';S.render.image_settings.color_depth='16'

def profile(r):
    x=r/R
    if x<.52:return .012*x*x
    if x<.80:u=(x-.52)/.28;return .0033+.105*(u*u*(3-2*u))
    return .1083+.035*(x-.80)/.20
bm=bmesh.new();RS,AS=110,320;rows=[]
for i in range(RS+1):
    r=R*i/RS;z=profile(r);rows.append([bm.verts.new((r*math.cos(2*math.pi*j/AS),r*math.sin(2*math.pi*j/AS),z)) if i else None for j in range(AS)])
c=bm.verts.new((0,0,0))
for j in range(AS):bm.faces.new((c,rows[1][j],rows[1][(j+1)%AS]))
for i in range(1,RS):
    for j in range(AS):bm.faces.new((rows[i][j],rows[i+1][j],rows[i+1][(j+1)%AS],rows[i][(j+1)%AS]))
me=bpy.data.meshes.new('dish');bm.to_mesh(me);bm.free()
for p in me.polygons:p.use_smooth=True
dish=bpy.data.objects.new('dish',me);S.collection.objects.link(dish)
sol=dish.modifiers.new('t','SOLIDIFY');sol.thickness=.024;sol.offset=-1
bev=dish.modifiers.new('b','BEVEL');bev.width=.006;bev.segments=3;bev.limit_method='ANGLE'

m=bpy.data.materials.new('glaze');m.use_nodes=True;nt=m.node_tree;nt.nodes.clear()
N_=lambda t:nt.nodes.new(t)
def L(a,b):nt.links.new(a,b)
def M(op,a,b=None,c=None):
    x=N_('ShaderNodeMath');x.operation=op
    for i,v in enumerate((a,b,c)):
        if v is None:continue
        if isinstance(v,(int,float)):x.inputs[i].default_value=v
        else:L(v,x.inputs[i])
    return x.outputs[0]
out=N_('ShaderNodeOutputMaterial');bs=N_('ShaderNodeBsdfPrincipled');tc=N_('ShaderNodeTexCoord');mp=N_('ShaderNodeMapping');img=N_('ShaderNodeTexImage')
img.image=bpy.data.images.load(TEX);img.extension='EXTEND';img.interpolation='Cubic'
TF=float(os.environ.get('TEXFIT','.478'))
mp.inputs['Scale'].default_value=(TF/R,TF/R,1);mp.inputs['Location'].default_value=(.5,.5,0)
L(tc.outputs['Object'],mp.inputs['Vector']);L(mp.outputs['Vector'],img.inputs['Vector'])
sep=N_('ShaderNodeSeparateXYZ');L(tc.outputs['Object'],sep.inputs[0])
rad=M('SQRT',M('ADD',M('MULTIPLY',sep.outputs[0],sep.outputs[0]),M('MULTIPLY',sep.outputs[1],sep.outputs[1])))
ang=M('ARCTAN2',sep.outputs[1],sep.outputs[0])
# hand-painted edge: the band width wanders a little along the rim
nz=N_('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=9;nz.inputs['Detail'].default_value=3;L(tc.outputs['Object'],nz.inputs['Vector'])
hw0=M('MULTIPLY',M('ADD',.62,M('MULTIPLY',nz.outputs['Fac'],.75)),.019)
prog=N_('ShaderNodeValue');prog.label='painted'   # radians laid since contact
START=BR-TURN*(CONTACT-1)/(N-1)                   # object angle under the tip at contact
d=M('WRAP',M('SUBTRACT',START,ang),2*math.pi,0)   # painted object angles run downward from START
wet=M('MULTIPLY',M('LESS_THAN',d,prog.outputs[0]),M('GREATER_THAN',prog.outputs[0],.0005))
# d runs from 0 at the touch-down point to `painted` under the tip: taper only the touch-down end
hw=M('MULTIPLY',hw0,M('SQRT',M('MINIMUM',1,M('MAXIMUM',.10,M('DIVIDE',d,.05)))))
band=M('MINIMUM',1,M('MAXIMUM',0,M('DIVIDE',M('SUBTRACT',hw,M('ABSOLUTE',M('SUBTRACT',rad,RING))),.0055)))
line=M('MULTIPLY',band,wet)
fresh=M('MAXIMUM',0,M('SUBTRACT',1,M('DIVIDE',M('SUBTRACT',prog.outputs[0],d),.35)))   # 1 at the tip, fades over ~20°
# brush streaks run along the stroke: noise sampled in (angle, radius) space
cmb=N_('ShaderNodeCombineXYZ');L(M('MULTIPLY',ang,26),cmb.inputs[0]);L(M('MULTIPLY',rad,520),cmb.inputs[1])
stk=N_('ShaderNodeTexNoise');stk.inputs['Scale'].default_value=1.0;stk.inputs['Detail'].default_value=4;L(cmb.outputs[0],stk.inputs['Vector'])
ink=N_('ShaderNodeMix');ink.data_type='RGBA';L(stk.outputs['Fac'],ink.inputs[0]);ink.inputs[6].default_value=(.002,.006,.05,1);ink.inputs[7].default_value=(.010,.028,.20,1)
mix=N_('ShaderNodeMix');mix.data_type='RGBA';mix.blend_type='MIX'
L(line,mix.inputs[0]);L(img.outputs['Color'],mix.inputs[6]);L(ink.outputs[2],mix.inputs[7])
# glaze: faintly blue-white, slightly uneven, glassy coat
hsv=N_('ShaderNodeHueSaturation');hsv.inputs['Saturation'].default_value=1.04;hsv.inputs['Value'].default_value=.93;L(mix.outputs[2],hsv.inputs['Color'])
L(hsv.outputs[0],bs.inputs['Base Color'])
bs.inputs['Roughness'].default_value=.18;bs.inputs['Coat Weight'].default_value=.7;bs.inputs['Coat Roughness'].default_value=.02
bs.inputs['Coat Tint'].default_value=(.93,.96,1,1)
bs.inputs['Subsurface Weight'].default_value=.07;bs.inputs['Subsurface Radius'].default_value=(.03,.03,.04);bs.inputs['Subsurface Scale'].default_value=.05
wavy=N_('ShaderNodeTexNoise');wavy.inputs['Scale'].default_value=34;wavy.inputs['Detail'].default_value=2;L(tc.outputs['Object'],wavy.inputs['Vector'])
bump=N_('ShaderNodeBump');bump.inputs['Strength'].default_value=.035;L(wavy.outputs['Fac'],bump.inputs['Height']);L(bump.outputs[0],bs.inputs['Coat Normal'])
# the fresh line sits on the glaze: wetter (lower roughness) near the tip
# wet pigment sits on the glaze: it kills the coat's mirror and reads dark even at a grazing angle
L(M('MULTIPLY',M('SUBTRACT',1,line),.45),bs.inputs['Coat Weight'])
L(M('ADD',.5,M('MULTIPLY',line,M('ADD',-.45,M('MULTIPLY',fresh,.15)))),bs.inputs['Specular IOR Level'])
L(M('ADD',.18,M('MULTIPLY',line,M('SUBTRACT',.20,M('MULTIPLY',fresh,.12)))),bs.inputs['Roughness'])
L(bs.outputs[0],out.inputs[0]);dish.data.materials.append(m)

def mat(name,col,rough,spec=.5):
    x=bpy.data.materials.new(name);x.use_nodes=True;q=next(y for y in x.node_tree.nodes if y.type=='BSDF_PRINCIPLED')
    q.inputs['Base Color'].default_value=(*col,1);q.inputs['Roughness'].default_value=rough;return x,q
wheel_m,_=mat('wheel',(.025,.02,.018),.55)
bpy.ops.mesh.primitive_cylinder_add(vertices=160,radius=.66,depth=.07,location=(0,0,-.06));wh=bpy.context.object;wh.data.materials.append(wheel_m)

# ---- brush: goat-hair tuft loaded with cobalt, horn ferrule, bamboo shaft
tip0=Vector((RING*math.cos(BR),RING*math.sin(BR),profile(RING)+.002))
axis=Vector((.22,-.08,1)).normalized()
LT=.17
bm=bmesh.new();ring=[];K=48;STEPS=40
for i in range(STEPS+1):
    s=i/STEPS;r=.021*(s**.62)*(1-.36*s**2.6)+.0004
    ring.append([bm.verts.new((r*math.cos(2*math.pi*k/K),r*math.sin(2*math.pi*k/K),s*LT)) for k in range(K)])
tipv=bm.verts.new((0,0,-.002))
for k in range(K):bm.faces.new((tipv,ring[0][(k+1)%K],ring[0][k]))
for i in range(STEPS):
    for k in range(K):bm.faces.new((ring[i][k],ring[i][(k+1)%K],ring[i+1][(k+1)%K],ring[i+1][k]))
me=bpy.data.meshes.new('tuft');bm.to_mesh(me);bm.free()
for p in me.polygons:p.use_smooth=True
tuft=bpy.data.objects.new('tuft',me);S.collection.objects.link(tuft)
# shape key: the pressed tip curls along the direction the glaze is travelling
tuft.shape_key_add(name='Basis');kb=tuft.shape_key_add(name='press')
trav=Vector((-math.sin(BR),math.cos(BR),0))      # surface velocity at the tip (world)
# express the curl in tuft-local space: local Z is the brush axis
q=axis.to_track_quat('Z','Y');qi=q.inverted();tl=qi@trav;tl.z=0;tl.normalize()
for v,b in zip(tuft.data.vertices,kb.data):
    z=v.co.z;w=max(0,1-z/(.62*LT))**2.2
    b.co=v.co+tl*(.034*w)+Vector((0,0,.012*w))+Vector((v.co.x,v.co.y,0))*(.45*w)
hm=bpy.data.materials.new('hair');hm.use_nodes=True;ht=hm.node_tree;hb=next(n for n in ht.nodes if n.type=='BSDF_PRINCIPLED')
htc=ht.nodes.new('ShaderNodeTexCoord');hsx=ht.nodes.new('ShaderNodeSeparateXYZ');ht.links.new(htc.outputs['Object'],hsx.inputs[0])
cr=ht.nodes.new('ShaderNodeMapRange');cr.inputs['From Min'].default_value=.07;cr.inputs['From Max'].default_value=.115;ht.links.new(hsx.outputs[2],cr.inputs['Value'])
hmx=ht.nodes.new('ShaderNodeMix');hmx.data_type='RGBA';ht.links.new(cr.outputs[0],hmx.inputs[0])
hmx.inputs[6].default_value=(.004,.008,.05,1);hmx.inputs[7].default_value=(.62,.57,.47,1);ht.links.new(hmx.outputs[2],hb.inputs['Base Color'])
rr=ht.nodes.new('ShaderNodeMapRange');rr.inputs['To Min'].default_value=.12;rr.inputs['To Max'].default_value=.6;ht.links.new(cr.outputs[0],rr.inputs['Value']);ht.links.new(rr.outputs[0],hb.inputs['Roughness'])
wv=ht.nodes.new('ShaderNodeTexWave');wv.wave_type='BANDS';wv.bands_direction='X';wv.inputs['Scale'].default_value=180;wv.inputs['Distortion'].default_value=6
hbump=ht.nodes.new('ShaderNodeBump');hbump.inputs['Strength'].default_value=.25;ht.links.new(htc.outputs['Object'],wv.inputs['Vector']);ht.links.new(wv.outputs['Fac'],hbump.inputs['Height']);ht.links.new(hbump.outputs[0],hb.inputs['Normal'])
tuft.data.materials.append(hm)
fer_m,_=mat('ferrule',(.022,.012,.008),.22)
bam_m,bq=mat('bamboo',(.52,.36,.17),.38)
bt=bam_m.node_tree;bn=bt.nodes.new('ShaderNodeTexNoise');bn.inputs['Scale'].default_value=60;bmp=bt.nodes.new('ShaderNodeMapping');bmp.inputs['Scale'].default_value=(1,1,.04)
btc=bt.nodes.new('ShaderNodeTexCoord');bt.links.new(btc.outputs['Object'],bmp.inputs['Vector']);bt.links.new(bmp.outputs[0],bn.inputs['Vector'])
bcr=bt.nodes.new('ShaderNodeValToRGB');bcr.color_ramp.elements[0].color=(.40,.26,.11,1);bcr.color_ramp.elements[1].color=(.62,.45,.22,1)
bt.links.new(bn.outputs['Fac'],bcr.inputs[0]);bt.links.new(bcr.outputs[0],bq.inputs['Base Color'])
def seg(a,b,r0,r1,material,parent,verts=48):
    Lg=(b-a).length;bpy.ops.mesh.primitive_cone_add(vertices=verts,radius1=r0,radius2=r1,depth=Lg,location=(0,0,(a.z+b.z)/2))
    o=bpy.context.object;o.location=Vector((0,0,(a.z+b.z)/2));o.data.materials.append(material);o.parent=parent
    for p in o.data.polygons:p.use_smooth=True
    return o
rig=bpy.data.objects.new('brush',None);S.collection.objects.link(rig)
tuft.parent=rig
seg(Vector((0,0,LT-.006)),Vector((0,0,LT+.034)),.0158,.0152,fer_m,rig)
seg(Vector((0,0,LT+.034)),Vector((0,0,LT+3.0)),.0128,.0118,bam_m,rig)
for zz in (LT+.55,LT+1.25,LT+1.95):
    bpy.ops.mesh.primitive_torus_add(major_radius=.0128,minor_radius=.0016,location=(0,0,zz));t=bpy.context.object;t.data.materials.append(bam_m);t.parent=rig
rig.rotation_euler=q.to_euler()

# ---- camera
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam'));S.collection.objects.link(cam);S.camera=cam
cam.data.lens=LENS;cam.data.sensor_width=36;cam.data.sensor_fit='HORIZONTAL'
AIMZ=float(os.environ.get('AIMZ',str(profile(R))))
cam.location=(0,-CAMD,CAMH);cam.rotation_euler=(Vector((0,R,AIMZ))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.dof.use_dof=True;cam.data.dof.focus_distance=(tip0-cam.location).length;cam.data.dof.aperture_fstop=float(os.environ.get('FSTOP','3.2'))
cam.data.shift_y=float(os.environ.get('SHIFTY','0'))
# ---- light and backdrop
def area(loc,size,power,col,aim=(0,.4,0)):
    Lg=bpy.data.lights.new('a','AREA');Lg.size=size;Lg.energy=power;Lg.color=col
    o=bpy.data.objects.new('a',Lg);S.collection.objects.link(o);o.location=loc
    o.rotation_euler=(Vector(aim)-Vector(loc)).to_track_quat('-Z','Y').to_euler();return o
area((-2.4,-1.0,2.6),2.6,float(os.environ.get('KEY','190')),(1,.975,.95),(0,.2,0))        # soft key from front-left above
area((.3,4.6,3.4),2.2,float(os.environ.get('BACK','70')),(.86,.92,1),(0,.95,.14))          # big source behind: specular line along the far rim
area((2.6,-.6,.9),1.2,30,(1,.85,.7),(0,.3,.1))              # warm kicker
w=bpy.data.worlds.new('w');S.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.0012,.0016,.0035,1)
# camera-facing backdrop: deep indigo with a low glow riding just above the rim
bpy.ops.mesh.primitive_plane_add(size=1);bd=bpy.context.object
dist=11.0;fwd=(Vector((0,R,AIMZ))-cam.location).normalized()
bd.location=cam.location+fwd*dist;bd.rotation_euler=fwd.to_track_quat('Z','Y').to_euler()
hh=dist*(36*9/16/2)/LENS*1.3;bd.scale=(hh*16/9*2,hh*2,1)
bm_=bpy.data.materials.new('sky');bm_.use_nodes=True;st=bm_.node_tree;st.nodes.clear()
so=st.nodes.new('ShaderNodeOutputMaterial');se=st.nodes.new('ShaderNodeEmission');stc=st.nodes.new('ShaderNodeTexCoord');ss=st.nodes.new('ShaderNodeSeparateXYZ')
st.links.new(stc.outputs['UV'],ss.inputs[0])
def SM(op,a,b=None):
    x=st.nodes.new('ShaderNodeMath');x.operation=op
    for i,v in enumerate((a,b)):
        if v is None:continue
        if isinstance(v,(int,float)):x.inputs[i].default_value=v
        else:st.links.new(v,x.inputs[i])
    return x.outputs[0]
vv=SM('SUBTRACT',ss.outputs[1],.47);uu=SM('SUBTRACT',ss.outputs[0],.5)
glow=SM('EXPONENT',SM('MULTIPLY',-1,SM('ADD',SM('DIVIDE',SM('MULTIPLY',vv,vv),.010),SM('DIVIDE',SM('MULTIPLY',uu,uu),.30))))
mixc=st.nodes.new('ShaderNodeMix');mixc.data_type='RGBA';st.links.new(glow,mixc.inputs[0])
mixc.inputs[6].default_value=(.0030,.0042,.0105,1);mixc.inputs[7].default_value=(.022,.037,.080,1)
st.links.new(mixc.outputs[2],se.inputs['Color']);se.inputs['Strength'].default_value=1;st.links.new(se.outputs[0],so.inputs[0]);bd.data.materials.append(bm_)
bd.visible_shadow=False;bd.visible_diffuse=False

# ---- animation
def key(obj,path,f,val,idx=None):
    if idx is None:setattr(obj,path,val);obj.keyframe_insert(path,frame=f)
    else:getattr(obj,path)[idx]=val;obj.keyframe_insert(path,index=idx,frame=f)
for f in range(1,N+1):
    t=(f-1)/(N-1)
    for o in (dish,wh):o.rotation_euler=(0,0,TURN*t);o.keyframe_insert('rotation_euler',frame=f)
    laid=max(0,TURN*(f-CONTACT)/(N-1))
    prog.outputs[0].default_value=laid;prog.outputs[0].keyframe_insert('default_value',frame=f)
    # brush: comes down from above the frame and lands on the stick hit, then presses in and holds
    if f<CONTACT:s=(f-1)/(CONTACT-1);lift=.62*(1-s)**2.1
    else:lift=-.016*min(1,(f-CONTACT+1)/2.5)
    jit=Vector((.0012*math.sin(f*2.1),.0008*math.sin(f*1.3+1),.0006*math.sin(f*2.9)))*(f>=CONTACT)
    rig.location=tip0+axis*lift+jit;rig.keyframe_insert('location',frame=f)
    kb.value=min(1,max(0,(f-CONTACT+1)/3.0));kb.keyframe_insert('value',frame=f)
for idb in (dish,wh,rig,nt,tuft.data.shape_keys):
    ad=getattr(idb,'animation_data',None)
    if ad and ad.action:
        for layer in getattr(ad.action,'layers',[]):
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for fc in bag.fcurves:
                        for kp in fc.keyframe_points:kp.interpolation='LINEAR'
os.makedirs(OUT,exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.dirname(os.path.abspath(__file__)),'qinghua.blend'))
if os.environ.get('PROBE'):
    from bpy_extras.object_utils import world_to_camera_view as w2c
    for deg in (60,75.5,90,105,120):
        a=math.radians(deg);p=w2c(S,cam,Vector((R*math.cos(a),R*math.sin(a),profile(R))));print('rim',deg,round(p.x,3),round(1-p.y,3))
    p=w2c(S,cam,tip0);print('tip',round(p.x,3),round(1-p.y,3))
    sys.exit(0)
for f in (only or range(1,N+1)):
    S.frame_set(f);S.render.filepath=os.path.join(OUT,f'{f:03d}.png');bpy.ops.render.render(write_still=True)
