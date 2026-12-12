"""16.25 s: a red oil-paper umbrella twirled about its shaft, seen from outside, backlit against a teal wall.
Built like a real one: 32 bamboo main ribs from the top hub to the rim, 32 stretchers from the runner to each rib,
paper laid flat between ribs, the edge thread tied off at every rib tip, a lacquered cap at the centre.
The far rim is the film's line: the script aims the camera so its crest lands at 50.5 % of frame height.
Run: blender -b --factory-startup --python blender/umbrella.py -- <out_dir> [frame ...]
env TEST=1 renders frame 0 small and fast; TILT, DIST, LENS, SAMPLES, SPIN (degrees over the shot) override."""
import bpy,bmesh,sys,math,os
from mathutils import Vector,Matrix
from bpy_extras.object_utils import world_to_camera_view
args=sys.argv[sys.argv.index('--')+1:]
OUT=args[0];only=[int(a) for a in args[1:]]
TEST=os.environ.get('TEST')=='1'
N=32;R=.52;HT=.16;P=1.25            # ribs, canopy radius, apex height above the rim, profile exponent
NF=12;SPIN=math.radians(float(os.environ.get('SPIN','22')))
TILT=math.radians(float(os.environ.get('TILT','66')))   # canopy axis leaned from vertical toward the camera
DIST=float(os.environ.get('DIST','2.8'));LENS=float(os.environ.get('LENS','200'))
LINE=.505

bpy.ops.wm.read_factory_settings(use_empty=True);S=bpy.context.scene
S.render.engine='CYCLES'
try:
    pr=bpy.context.preferences.addons['cycles'].preferences;pr.compute_device_type='METAL';pr.get_devices()
    for d in pr.devices:d.use=True
    S.cycles.device='GPU'
except Exception as e:print('cpu',e)
S.cycles.samples=int(os.environ.get('SAMPLES','24' if TEST else '160'));S.cycles.use_denoising=True
S.render.resolution_x,S.render.resolution_y=(640,360) if TEST else (1920,1080)
S.render.fps=24;S.frame_start,S.frame_end=0,NF-1
S.render.use_motion_blur=True;S.render.motion_blur_shutter=.30
S.view_settings.view_transform='AgX';S.view_settings.look='AgX - Base Contrast'
S.view_settings.exposure=float(os.environ.get('EXPO','0'))
S.render.image_settings.file_format='PNG';S.render.image_settings.color_depth='16'

def zprof(r):return HT*(1-(r/R)**P)
def rib_pt(r,ph):return Vector((r*math.cos(ph),r*math.sin(ph),zprof(r)))
def normal(r,ph):
    dz=-HT*P*(r/R)**(P-1)/R if r>0 else 0.
    return Vector((-dz*math.cos(ph),-dz*math.sin(ph),1)).normalized()
def mesh_obj(name,bm,mat,parent):
    me=bpy.data.meshes.new(name);bm.to_mesh(me);bm.free()
    for p in me.polygons:p.use_smooth=True
    ob=bpy.data.objects.new(name,me);S.collection.objects.link(ob);ob.data.materials.append(mat);ob.parent=parent;return ob
def strip(bm,pts,nors,w,t):
    """A rectangular bamboo strip swept along pts; nors gives the 'up' side of the strip."""
    rings=[]
    for i,(p,n) in enumerate(zip(pts,nors)):
        tan=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized();side=tan.cross(n).normalized()
        rings.append([bm.verts.new(p+side*sx*w/2+n*sy*t/2) for sx,sy in ((-1,-1),(1,-1),(1,1),(-1,1))])
    for a,b in zip(rings[:-1],rings[1:]):
        for k in range(4):bm.faces.new((a[k],b[k],b[(k+1)%4],a[(k+1)%4]))
    bm.faces.new(rings[0][::-1]);bm.faces.new(rings[-1])

# ---------- materials
def node_mat(name):
    m=bpy.data.materials.new(name);m.use_nodes=True;nt=m.node_tree;nt.nodes.clear()
    out=nt.nodes.new('ShaderNodeOutputMaterial');return m,nt,out
def principled(name,col,rough,spec=.5,coat=0.):
    m,nt,out=node_mat(name);b=nt.nodes.new('ShaderNodeBsdfPrincipled')
    b.inputs['Base Color'].default_value=(*col,1);b.inputs['Roughness'].default_value=rough
    if 'Coat Weight' in b.inputs:b.inputs['Coat Weight'].default_value=coat
    nt.links.new(b.outputs[0],out.inputs[0]);return m
paper,nt,out=node_mat('oiled paper')
tc=nt.nodes.new('ShaderNodeTexCoord');noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=180;noise.inputs['Detail'].default_value=8
fib=nt.nodes.new('ShaderNodeTexNoise');fib.inputs['Scale'].default_value=24;fib.inputs['Detail'].default_value=4
nt.links.new(tc.outputs['Object'],noise.inputs['Vector']);nt.links.new(tc.outputs['Object'],fib.inputs['Vector'])
mixv=nt.nodes.new('ShaderNodeMath');mixv.operation='MULTIPLY_ADD';mixv.inputs[1].default_value=.34;mixv.inputs[2].default_value=.83
add=nt.nodes.new('ShaderNodeMath');add.operation='ADD';nt.links.new(noise.outputs['Fac'],add.inputs[0]);nt.links.new(fib.outputs['Fac'],add.inputs[1])
cl=nt.nodes.new('ShaderNodeTexNoise');cl.inputs['Scale'].default_value=16;cl.inputs['Detail'].default_value=6;cl.inputs['Roughness'].default_value=.62
nt.links.new(tc.outputs['Object'],cl.inputs['Vector'])
mp=nt.nodes.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(1,1,1);nt.links.new(tc.outputs['Object'],mp.inputs['Vector'])
fw=nt.nodes.new('ShaderNodeTexWave');fw.inputs['Scale'].default_value=260;fw.inputs['Distortion'].default_value=14;fw.inputs['Detail'].default_value=6
nt.links.new(mp.outputs[0],fw.inputs['Vector'])
add2=nt.nodes.new('ShaderNodeMath');add2.operation='ADD';nt.links.new(add.outputs[0],add2.inputs[0]);nt.links.new(cl.outputs['Fac'],add2.inputs[1])
add3=nt.nodes.new('ShaderNodeMath');add3.operation='MULTIPLY_ADD';add3.inputs[2].default_value=0;nt.links.new(fw.outputs['Fac'],add3.inputs[0]);add3.inputs[1].default_value=.6
add4=nt.nodes.new('ShaderNodeMath');add4.operation='ADD';nt.links.new(add2.outputs[0],add4.inputs[0]);nt.links.new(add3.outputs[0],add4.inputs[1])
half=nt.nodes.new('ShaderNodeMath');half.operation='MULTIPLY';half.inputs[1].default_value=.62;nt.links.new(add4.outputs[0],half.inputs[0])
sep=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(tc.outputs['Object'],sep.inputs[0])
rr=nt.nodes.new('ShaderNodeMath');rr.operation='HYPOT' if 'HYPOT' in [e.identifier for e in rr.bl_rna.properties['operation'].enum_items] else 'ADD'
nt.links.new(sep.outputs[0],rr.inputs[0]);nt.links.new(sep.outputs[1],rr.inputs[1])
band=nt.nodes.new('ShaderNodeMapRange');band.inputs['From Min'].default_value=R-.020;band.inputs['From Max'].default_value=R-.013
band.inputs['To Min'].default_value=1.0;band.inputs['To Max'].default_value=.62;nt.links.new(rr.outputs[0],band.inputs['Value'])
nt.links.new(half.outputs[0],mixv.inputs[0])
tint=nt.nodes.new('ShaderNodeMixRGB');tint.blend_type='MULTIPLY';tint.inputs['Fac'].default_value=1
tint.inputs['Color1'].default_value=(.46,.032,.020,1);nt.links.new(mixv.outputs[0],tint.inputs['Color2'])
tran=nt.nodes.new('ShaderNodeBsdfTranslucent')
tt=nt.nodes.new('ShaderNodeMixRGB');tt.blend_type='MULTIPLY';tt.inputs['Fac'].default_value=1;tt.inputs['Color1'].default_value=(.80,.075,.032,1)
nt.links.new(mixv.outputs[0],tt.inputs['Color2'])
tb=nt.nodes.new('ShaderNodeMath');tb.operation='MULTIPLY';nt.links.new(band.outputs[0],tb.inputs[0]);tb.inputs[1].default_value=1
tt2=nt.nodes.new('ShaderNodeMixRGB');tt2.blend_type='MULTIPLY';tt2.inputs['Fac'].default_value=1;nt.links.new(tt.outputs[0],tt2.inputs['Color1']);nt.links.new(tb.outputs[0],tt2.inputs['Color2'])
nt.links.new(tt2.outputs[0],tran.inputs['Color'])
wr=nt.nodes.new('ShaderNodeTexNoise');wr.inputs['Scale'].default_value=95;wr.inputs['Detail'].default_value=10;nt.links.new(tc.outputs['Object'],wr.inputs['Vector'])
bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.12;bp.inputs['Distance'].default_value=.0006;nt.links.new(wr.outputs['Fac'],bp.inputs['Height'])
diff=nt.nodes.new('ShaderNodeBsdfDiffuse');nt.links.new(tint.outputs[0],diff.inputs['Color'])
mix=nt.nodes.new('ShaderNodeMixShader');mix.inputs['Fac'].default_value=.68
nt.links.new(diff.outputs[0],mix.inputs[1]);nt.links.new(tran.outputs[0],mix.inputs[2])
gl=nt.nodes.new('ShaderNodeBsdfGlossy');gl.inputs['Roughness'].default_value=.32
for node in (diff,tran,gl):nt.links.new(bp.outputs[0],node.inputs['Normal'])
lw=nt.nodes.new('ShaderNodeLayerWeight');lw.inputs['Blend'].default_value=.18
mix2=nt.nodes.new('ShaderNodeMixShader');nt.links.new(lw.outputs['Fresnel'],mix2.inputs['Fac'])
nt.links.new(mix.outputs[0],mix2.inputs[1]);nt.links.new(gl.outputs[0],mix2.inputs[2]);nt.links.new(mix2.outputs[0],out.inputs[0])
paper.use_backface_culling=False
bamboo=principled('bamboo',(.075,.042,.022),.55)
thread=principled('thread',(.20,.055,.035),.8)
lacquer=principled('lacquer',(.16,.018,.012),.25,coat=.6)
wallm,nt,out=node_mat('teal plaster')
b=nt.nodes.new('ShaderNodeBsdfPrincipled');b.inputs['Roughness'].default_value=.92
wn=nt.nodes.new('ShaderNodeTexNoise');wn.inputs['Scale'].default_value=2.2;wn.inputs['Detail'].default_value=12;wn.inputs['Roughness'].default_value=.68
ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.32;ramp.color_ramp.elements[1].position=.72;ramp.color_ramp.elements[0].color=(.024,.100,.094,1);ramp.color_ramp.elements[1].color=(.050,.165,.152,1)
nt.links.new(wn.outputs['Fac'],ramp.inputs[0]);nt.links.new(ramp.outputs[0],b.inputs['Base Color'])
bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.18;nt.links.new(wn.outputs['Fac'],bump.inputs['Height']);nt.links.new(bump.outputs[0],b.inputs['Normal'])
nt.links.new(b.outputs[0],out.inputs[0])

# ---------- the umbrella, built in its own frame: +Z is the shaft axis, the rim lies at z=0
rig=bpy.data.objects.new('rig',None);S.collection.objects.link(rig)
spin=bpy.data.objects.new('spin',None);S.collection.objects.link(spin);spin.parent=rig
PH=[2*math.pi*i/N for i in range(N)]
M_,K=56,10
bm=bmesh.new();centre=bm.verts.new(rib_pt(0,0)+Vector((0,0,.001)));rows=[]
for j in range(1,M_+1):
    r=R*j/M_;row=[]
    for i in range(N):
        a,bb=rib_pt(r,PH[i]),rib_pt(r,PH[(i+1)%N])
        for k in range(K):
            s=k/K;p=a.lerp(bb,s);ph=PH[i]+s*2*math.pi/N
            
            row.append(bm.verts.new(p))
    rows.append(row)
A=N*K
for k in range(A):bm.faces.new((centre,rows[0][k],rows[0][(k+1)%A]))
for j in range(M_-1):
    for k in range(A):bm.faces.new((rows[j][k],rows[j+1][k],rows[j+1][(k+1)%A],rows[j][(k+1)%A]))
mesh_obj('paper',bm,paper,spin)

bm=bmesh.new()
for ph in PH:
    rs=[R*(.025+.982*q/40) for q in range(41)]
    pts=[rib_pt(r,ph)-normal(r,ph)*.0027 for r in rs];nors=[normal(r,ph) for r in rs]
    strip(bm,pts,nors,.0062,.0042)
mesh_obj('ribs',bm,bamboo,spin)

ZRUN=HT-.31
bm=bmesh.new()
for ph in PH:
    p0=Vector((.021*math.cos(ph),.021*math.sin(ph),ZRUN+.02));rs=.45*R
    p1=rib_pt(rs,ph)-normal(rs,ph)*.0085
    pts=[p0.lerp(p1,q/16) for q in range(17)];d=(p1-p0).normalized();up=d.cross(Vector((-math.sin(ph),math.cos(ph),0))).normalized()
    if up.z<0:up=-up
    strip(bm,pts,[up]*17,.0062,.0040)
mesh_obj('stretchers',bm,bamboo,spin)

def cyl(name,r,z0,z1,mat,seg=48):
    bm=bmesh.new();bmesh.ops.create_cone(bm,cap_ends=True,segments=seg,radius1=r,radius2=r,depth=z1-z0)
    bmesh.ops.translate(bm,verts=bm.verts,vec=(0,0,(z0+z1)/2));return mesh_obj(name,bm,mat,spin)
cyl('shaft',.0095,-.80,HT+.004,bamboo)
cyl('runner',.021,ZRUN-.035,ZRUN+.03,bamboo)
cyl('hub',.023,HT-.035,HT-.002,bamboo)
cyl('cap',.026,HT-.004,HT+.022,lacquer)
bm=bmesh.new();bmesh.ops.create_uvsphere(bm,u_segments=32,v_segments=16,radius=.02);bmesh.ops.scale(bm,vec=(1,1,.55),verts=bm.verts)
bmesh.ops.translate(bm,verts=bm.verts,vec=(0,0,HT+.024));mesh_obj('knob',bm,lacquer,spin)
bm=bmesh.new()
for ph in PH:
    q=bm.verts[:] if False else None
    bmesh.ops.create_uvsphere(bm,u_segments=12,v_segments=8,radius=.0034)
bm.verts.ensure_lookup_table()
for idx,ph in enumerate(PH):
    vs=bm.verts[idx*(12*7+2):(idx+1)*(12*7+2)]
    bmesh.ops.translate(bm,verts=vs,vec=rib_pt(R*1.004,ph)-normal(R,ph)*.002)
mesh_obj('tip knots',bm,thread,spin)
cv=bpy.data.curves.new('edge thread','CURVE');cv.dimensions='3D';cv.bevel_depth=.0011;sp=cv.splines.new('POLY')
sp.points.add(N);[setattr(sp.points[i],'co',(*(rib_pt(R*.998,PH[i%N])-normal(R,PH[i%N])*.0004),1)) for i in range(N+1)]
eo=bpy.data.objects.new('edge thread',cv);S.collection.objects.link(eo);eo.parent=spin;cv.materials.append(thread)

# the hand lifts the canopy toward the camera: shaft axis leaned TILT from vertical, about world X
rig.rotation_euler=(TILT,0,0)                 # local +Z now points toward -Y (the camera) and up
bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'
for f in range(-1,NF+1):                     # one key past each end so motion blur sees the turn at frames 0 and NF-1
    spin.rotation_euler=(0,0,SPIN*(f/(NF-1)-.5));spin.keyframe_insert('rotation_euler',frame=f)

# ---------- wall, light, world
bpy.ops.mesh.primitive_plane_add(size=1,location=(0,1.35,.3),rotation=(math.radians(90),0,0))
wall=bpy.context.object;wall.scale=(9,6,1);wall.data.materials.append(wallm);wall.visible_shadow=False
sun=bpy.data.lights.new('sun','SUN');sun.energy=float(os.environ.get('SUNE','7.5'));sun.angle=math.radians(7)
so=bpy.data.objects.new('sun',sun);S.collection.objects.link(so)
L=Vector((0.,-.95,-.31)).normalized()       # light travels toward the camera and down: it comes through the canopy from inside
so.rotation_euler=L.to_track_quat('-Z','Y').to_euler()
w=bpy.data.worlds.new('w');S.world=w;w.use_nodes=True;bg=w.node_tree.nodes['Background']
bg.inputs['Color'].default_value=(.42,.52,.60,1);bg.inputs['Strength'].default_value=float(os.environ.get('SKY','0.9'))

# ---------- camera: aim so the far rim's crest sits on the line
cam=bpy.data.cameras.new('cam');cam.lens=LENS;cam.sensor_width=36;co=bpy.data.objects.new('cam',cam);S.collection.objects.link(co);S.camera=co
CAMZ=float(os.environ.get('CAMZ','0.55'))
def aim(tz):
    co.location=(0,-DIST,CAMZ);d=Vector((0,0,tz))-co.location
    co.rotation_euler=d.to_track_quat('-Z','Y').to_euler();bpy.context.view_layer.update()
def rim_view():
    S.frame_set(0);bpy.context.view_layer.update();mw=spin.matrix_world
    pts=[]
    for i in range(N):
        a,b=mw@rib_pt(R,PH[i]),mw@rib_pt(R,PH[(i+1)%N])
        for q in range(8):pts.append(world_to_camera_view(S,co,a.lerp(b,q/8)))
    return pts
lo,hi=-.6,.9
for _ in range(40):
    mid=(lo+hi)/2;aim(mid);top=max(1-p.y for p in rim_view() if 0<=p.x<=1) if True else 0
    crest=min(1-p.y for p in rim_view() if 0<=p.x<=1)
    if crest>LINE:hi=mid           # crest too low on screen -> aim lower so it rises
    else:lo=mid
aim((lo+hi)/2);pts=rim_view()
crest=min(1-p.y for p in pts if 0<=p.x<=1)
def at(x):
    c=[p for p in pts if abs(p.x-x)<.02];return min(1-p.y for p in c) if c else None
ctr=world_to_camera_view(S,co,spin.matrix_world@rib_pt(0,0))
cam.dof.use_dof=True;cam.dof.aperture_fstop=float(os.environ.get('FSTOP','11'))
cam.dof.focus_distance=(co.location-Vector((0,R*math.cos(TILT),R*math.sin(TILT)))).length   # the far rim's crest
print(f'CAMERA crest {crest:.3f}  rim at edges {at(.01)} {at(.99)}  centre of canopy at y={1-ctr.y:.2f}',flush=True)

S.render.filepath=os.path.join(OUT,'###')
os.makedirs(OUT,exist_ok=True)
frames=[0] if TEST and not only else (only or range(NF))
for f in frames:
    S.frame_set(f);S.render.filepath=os.path.join(OUT,f'{f:03d}');bpy.ops.render.render(write_still=True);print('frame',f,flush=True)
