"""Musashi head/hair replacement V1 (editable Blender objects, real mesh).
Non-destructive to source. Blender 5.2.3 LTS, CC0 Blender Studio realistic head.
No rig or game integration; must visually QA the result.
"""
from pathlib import Path
from mathutils import Vector
import bpy,bmesh,math,random,json
rng=random.Random(111526)
ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'assets/characters/musashi/tripo_h25_v1/musashi_h25_original.glb'
HEAD_SRC=ROOT/'assets/source_candidates/blender_human_base_meshes/human-base-meshes-bundle-v1.4.1/human_base_meshes_bundle.blend'
OUT=ROOT/'assets/characters/musashi/face_hair_rebuild_v1'
OUT.mkdir(parents=True,exist_ok=True)
assert SRC.is_file() and HEAD_SRC.is_file()
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(SRC))
body=next(o for o in bpy.data.objects if o.type=='MESH')
body.name='Body_Robe_H25_OriginalTextured'
bm=bmesh.new();bm.from_mesh(body.data)
original=len(bm.verts)
delverts=[v for v in bm.verts if v.co.z>.851 and abs(v.co.x)<.083 and -.12 < v.co.y < .11]
bmesh.ops.delete(bm,geom=delverts,context='VERTS')
bm.to_mesh(body.data);bm.free();body.data.update()
print('CUT_ORIGINAL_HEAD',len(delverts),'of',original,flush=True)

def mat(name,color,metal=0,rough=.83):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(*color,1)
    bs.inputs['Roughness'].default_value=rough
    bs.inputs['Metallic'].default_value=metal
    return m
skin=mat('Skin - sculpt neutral warm realistic',(.44,.285,.212),rough=.82)
nodes=skin.node_tree.nodes;links=skin.node_tree.links
bs=nodes.get('Principled BSDF')
bs.inputs['Subsurface Weight'].default_value=.13
n=nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=185;n.inputs['Detail'].default_value=3.8
r=nodes.new('ShaderNodeValToRGB');r.color_ramp.elements[0].position=.20
r.color_ramp.elements[0].color=(.32,.205,.152,1)
r.color_ramp.elements[1].position=.77
r.color_ramp.elements[1].color=(.55,.357,.259,1)
links.new(n.outputs['Fac'],r.inputs['Fac'])
links.new(r.outputs['Color'],bs.inputs['Base Color'])
bump=nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.085;bump.inputs['Distance'].default_value=.00025
links.new(n.outputs['Fac'],bump.inputs['Height']);links.new(bump.outputs['Normal'],bs.inputs['Normal'])
geo=nodes.new('ShaderNodeNewGeometry')
sep=nodes.new('ShaderNodeSeparateXYZ');links.new(geo.outputs['Position'],sep.inputs['Vector'])
zmask=nodes.new('ShaderNodeMapRange');zmask.interpolation_type='SMOOTHSTEP'
zmask.inputs['From Min'].default_value=.864;zmask.inputs['From Max'].default_value=.916
zmask.inputs['To Min'].default_value=.65;zmask.inputs['To Max'].default_value=0
links.new(sep.outputs['Z'],zmask.inputs['Value'])
ymask=nodes.new('ShaderNodeMapRange');ymask.interpolation_type='SMOOTHSTEP'
ymask.inputs['From Min'].default_value=-.075;ymask.inputs['From Max'].default_value=-.030
ymask.inputs['To Min'].default_value=1;ymask.inputs['To Max'].default_value=0
links.new(sep.outputs['Y'],ymask.inputs['Value'])
mask=nodes.new('ShaderNodeMath');mask.operation='MULTIPLY'
links.new(zmask.outputs['Result'],mask.inputs[0]);links.new(ymask.outputs['Result'],mask.inputs[1])
mix=nodes.new('ShaderNodeMixRGB');mix.blend_type='MIX';mix.inputs[2].default_value=(.22,.15,.125,1)
links.new(mask.outputs['Value'],mix.inputs[0]);links.new(r.outputs['Color'],mix.inputs[1])
links.new(mix.outputs['Color'],bs.inputs['Base Color'])
hair_dark=mat('Black-brown natural hair',(.019,.014,.012),rough=.76)
hair_mid=mat('Black hair - aged umber secondary',(.041,.027,.021),rough=.64)
hair_light=mat('Hair fine highlights',(.067,.043,.031),rough=.52)
iris=mat('Brown irises',(.13,.081,.048),rough=.3)
white=mat('Warm eyes sclera',(.77,.71,.65),rough=.28)
brow=mat('Brows and lash charcoal',(.016,.011,.010),rough=.92)
tie=mat('Muted blood red hair binding',(.14,.025,.029),rough=.83)

names=['GEO-body_male_realistic','GEO-body_male_realistic.eye.L','GEO-body_male_realistic.eye.R']
with bpy.data.libraries.load(str(HEAD_SRC),link=False) as (source,target):
    for n in names: assert n in source.objects,n
    target.objects=list(names)
for o in target.objects:
    bpy.context.collection.objects.link(o)
    oldx,oldy,oldz=o.location
    o.location=((oldx+2.264302)*.60-.003,oldy*.60,oldz*.60)
    o.scale=(.60,.60,.60)
    o.name='FACE_NEW_'+o.name.replace('GEO-body_male_realistic','CC0')
    o.data.materials.clear()
    o.data.materials.append(skin if 'eye.' not in o.name else white)
head=next(o for o in target.objects if o.name=='FACE_NEW_CC0')
head.name='FACE_NEW_CC0_RealisticHuman'
# Preserve the actual male face/nose/mouth/neck geometry instead of sculpt-practice head.
bm=bmesh.new();bm.from_mesh(head.data)
low=[v for v in bm.verts if v.co.z<1.32 or (v.co.z<1.52 and abs(v.co.x)>.088)]
bmesh.ops.delete(bm,geom=low,context='VERTS')
bm.to_mesh(head.data);bm.free();head.data.update()
# The downloaded human-base mesh has shoulders below the neck. Taper the
# retained lower section so it is tucked *inside* the Tripo robe, not a flat bib.
for v in head.data.vertices:
    if v.co.z<1.53:
        t=max(0,min(1,(v.co.z-1.29)/.24))
        factor=.38+.62*t
        v.co.x*=factor
        v.co.y*=factor
        v.co.z-=.075*(1-t)
head.data.update()
for poly in head.data.polygons:poly.use_smooth=True
bpy.context.view_layer.update()
def surface_hit(origin,direction):
    inv=head.matrix_world.inverted()
    yes,pos,normal,face=head.ray_cast(inv @ Vector(origin),inv.to_3x3() @ Vector(direction))
    return head.matrix_world @ pos if yes else None
def top_z(x,y):
    hit=surface_hit((x,y,1.2),(0,0,-1))
    return hit.z if hit else 1.001
def front_y(x,z):
    hit=surface_hit((x,-.3,z),(0,1,0))
    return hit.y if hit else -.055
# haircap from actual upper-cranium polygons, not a free-floating primitive.
cap=head.copy();cap.data=head.data.copy();cap.name='HAIR_00_ScalpSurface'
bpy.context.collection.objects.link(cap)
bm=bmesh.new();bm.from_mesh(cap.data)
transform=cap.matrix_world
deletefaces=[]
for f in bm.faces:
    center=transform@f.calc_center_median()
    if not(center.z>(.971+.005*abs(center.x)/.047) and (center.y>-.050 or center.z>.978)):deletefaces.append(f)
bmesh.ops.delete(bm,geom=deletefaces,context='FACES')
bm.to_mesh(cap.data);bm.free();cap.data.update()
cap.data.materials.clear();cap.data.materials.append(hair_dark)
sol=cap.modifiers.new('Natural hair scalp thickness','SOLIDIFY')
sol.thickness=.004
sol.offset=1.0
for poly in cap.data.polygons:poly.use_smooth=True
# Fine follicle roughness instead of an unnaturally glossy plastic hair cap.
hn=hair_dark.node_tree.nodes
hl=hair_dark.node_tree.links
hshader=hn.get('Principled BSDF')
grain=hn.new('ShaderNodeTexNoise')
grain.inputs['Scale'].default_value=420
grain.inputs['Detail'].default_value=4
bumph=hn.new('ShaderNodeBump')
bumph.inputs['Strength'].default_value=.18
bumph.inputs['Distance'].default_value=.00014
hl.new(grain.outputs['Fac'],bumph.inputs['Height'])
hl.new(bumph.outputs['Normal'],hshader.inputs['Normal'])

def curves(name, paths, material, width, resolution=2):
    d=bpy.data.curves.new(name,'CURVE');d.dimensions='3D';d.resolution_u=5;d.bevel_depth=width
    d.bevel_resolution=resolution;d.use_fill_caps=False
    for points,thickness in paths:
        spl=d.splines.new('BEZIER');spl.bezier_points.add(len(points)-1)
        for i,v in enumerate(points):
            bp=spl.bezier_points[i];bp.co=v;bp.handle_left_type='AUTO';bp.handle_right_type='AUTO'
            bp.radius=max(.045,thickness[i])
    ob=bpy.data.objects.new(name,d);bpy.context.collection.objects.link(ob)
    ob.data.materials.append(material)
    return ob

# Swept hair roots from frontal hairline to the tied-up crown and rear knot.
for layer, count, width, material in [
    ('dark locks',68,.00042,hair_dark),
    ('middle strands',145,.00024,hair_mid),
    ('specular strands',120,.00014,hair_light)]:
    paths=[]
    for i in range(count):
        x=rng.uniform(-.049,.048)
        yf=rng.uniform(-.054,-.026)
        side=1 if x>=0 else -1
        jitter=rng.uniform(-.007,.007)
        z0=.985-.013*(abs(x)/.050)**1.5+rng.uniform(-.002,.003)
        xtie=x*.36+rng.uniform(-.01,.01)
        points=[
            (x,front_y(x,z0)-.002,z0),
            (x+side*.004,-.037,max(z0+.003,top_z(x,-.037)+.003)),
            (x+side*.006,-.004,top_z(x,-.004)+.004),
            (xtie,.029,top_z(xtie,.029)+.005),
            (xtie*.5,.056+jitter*.3,1.015+rng.uniform(-.002,.005))]
        radii=[.35,1.0,1.05,.83,.22]
        paths.append((points,radii))
    curves('HAIR_01_Crown_swept_'+layer,paths,material,width)

# Thick roots + loose ponytail sweep backwards. Back direction is +Y.
for label,count,width,material in [
    ('base',90,.00062,hair_dark),
    ('interior',190,.00027,hair_mid),
    ('fibers',140,.00013,hair_light)]:
    paths=[]
    for i in range(count):
        phi=rng.uniform(0,math.tau)
        spread=rng.uniform(.004,.027)
        x0=math.cos(phi)*spread
        z0=1.015+math.sin(phi)*spread*.5
        end_y=rng.uniform(.15,.262)
        end_x=x0*2+rng.uniform(-.06,.06)
        end_z=rng.uniform(.956,1.039)
        points=[
          (x0,.054,z0),
          (x0*.6,.085,z0+.009),
          (end_x*.6,.146,z0+.005),
          (end_x*.9,end_y-.022,(end_z+z0)*.5),
          (end_x,end_y,end_z)]
        paths.append((points,[.65,1.1,.95,.65,.07]))
    curves('HAIR_02_Ponytail_'+label,paths,material,width)

# Sculpted tapered locks provide volume beneath the fine ponytail fibers.
def ponytail_clump(name,start,end,material,phase):
    verts=[];faces=[]
    steps=14;rings=9
    for j in range(steps):
        t=j/(steps-1)
        x=start[0]*(1-t)+end[0]*t+math.sin(math.pi*t)*.009*math.sin(phase)
        y=start[1]*(1-t)+end[1]*t
        z=start[2]*(1-t)+end[2]*t+.008*math.sin(math.pi*t)
        radius=(.001+.006*math.sin(math.pi*t)**.65)*(1-.3*t)
        for k in range(rings):
            a=math.tau*k/rings
            verts.append((x+math.cos(a)*radius,y,z+math.sin(a)*radius*.65))
    for j in range(steps-1):
        for k in range(rings):
            a=j*rings+k; b=j*rings+(k+1)%rings
            faces.append((a,b,b+rings,a+rings))
    me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update()
    ob=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(ob)
    me.materials.append(material)
    for f in me.polygons:f.use_smooth=True
for i in range(33):
    angle=math.tau*i/33
    x0=.013*math.cos(angle)
    z0=1.016+.012*math.sin(angle)
    yend=rng.uniform(.16,.24)
    xend=x0*2+rng.uniform(-.045,.045)
    zend=rng.uniform(.96,1.035)
    ponytail_clump('HAIR_02B_BodyLock_%02d'%i,(x0,.060,z0),(xend,yend,zend),hair_dark if i%3 else hair_mid,angle)

# Intentional large strands draping at cheeks and left and right temples.
for label,count,width,material in [
    ('major',5,.00043,hair_dark),('thin',20,.00020,hair_mid)]:
    paths=[]
    for i in range(count):
        side=rng.choice([-1,1])
        x0=side*rng.uniform(.033,.053)
        z0=rng.uniform(.978,.993)
        zlast=rng.uniform(.912,.947)
        points=[
          (x0,front_y(x0,z0)-.002,z0),
          (x0+side*.009,-.061,z0-.012),
          (x0+side*rng.uniform(-.003,.012),-.077,rng.uniform(.929,.949)),
          (x0+side*rng.uniform(-.004,.013),-.073,zlast)]
        paths.append((points,[1,.92,.6,.045]))
    curves('HAIR_03_Face_fringe_'+label,paths,material,width)

# Uneven loose flyaways, concentrated around a high knot rather than rigid radial spikes.
paths=[]
for i in range(48):
    x0=rng.uniform(-.03,.03);y0=rng.uniform(.02,.072)
    z0=rng.uniform(.993,1.025)
    side=rng.choice([-1,1])
    spread=rng.uniform(.018,.065)
    rise=rng.uniform(-.008,.037)
    end_y=rng.uniform(.06,.16)
    points=[
      (x0,y0,z0),(x0+side*spread*.26,y0+.025,z0+rise*.75),
      (x0+side*spread*.7,end_y-.021,z0+rise),
      (x0+side*spread,end_y,z0+rise-rng.uniform(.014,.05))]
    paths.append((points,[.65,.9,.52,.03]))
curves('HAIR_04_Messy_flyaways',paths,hair_mid,.00020)

# Tiny cloth ring ties around natural hair knot.
paths=[]
for turn in range(4):
    points=[]
    for j in range(11):
        a=math.tau*j/10
        points.append((.015*math.sin(a),.055+turn*.0025,1.015+.013*math.cos(a)))
    paths.append((points,[1]*len(points)))
curves('HAIR_05_Worn_red_hair_tie',paths,tie,.0018)

# Eye details are actual geometry. Imported eye geometry itself is otherwise white.
def orb(name,loc,dimensions,material):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20,ring_count=12,radius=1,location=loc)
    o=bpy.context.object
    o.name=name
    o.scale=dimensions
    o.data.materials.clear()
    o.data.materials.append(material)
    for f in o.data.polygons:f.use_smooth=True
    return o
for side,x in [('left',-.0232),('right',.0173)]:
    orb('FACE_04_Iris_'+side,(x,-.0790,.9442),(.0041,.00115,.0043),iris)
    orb('FACE_05_Pupil_'+side,(x,-.0801,.9440),(.00235,.0007,.00245),brow)
    orb('FACE_06_Catchlight_'+side,(x-.001,-.0808,.9450),(.0007,.0003,.0007),white)

# Brow hairs using the true CC0 eye alignment, not painted fake eyes.
for side in [-1,1]:
    paths=[]
    for i in range(48):
        t=rng.random()
        x=side*(.013+.027*t)
        z=.956+.006*t + rng.uniform(-.0008,.0008)
        y=front_y(x,z)-.0012
        ex=x+side*rng.uniform(.001,.004)
        paths.append(([(x,y,z),(ex,y-.001,z+.0003),(ex+side*.001,y-.001,z-.0016)],[.3,.8,.02]))
    curves('FACE_02_Eyebrow_'+('R' if side==1 else 'L'),paths,brow,.00017)

# Brow planes: tapered skin-following geometry for the angular ronin expression.
for side in (-1,1):
    vs=[]; fs=[]; N=20
    for j in range(N):
        t=j/(N-1)
        x=side*(.011+.032*t)
        z=.954+.006*t + .001*math.sin(t*math.pi)
        yy=front_y(x,z)-.0017
        width=(.0012+.0019*math.sin(math.pi*t)**.9)
        vs.extend([(x,yy,z-width*.50),(x,yy,z+width*.50)])
    for j in range(N-1):
        k=2*j;fs.append((k,k+1,k+3,k+2))
    me=bpy.data.meshes.new('brow shape');me.from_pydata(vs,[],fs);me.update()
    ob=bpy.data.objects.new('FACE_07_AngularBrow_'+str(side),me)
    bpy.context.collection.objects.link(ob)
    me.materials.append(brow)
    mod=ob.modifiers.new('Brow shape thin body','SOLIDIFY');mod.thickness=.00055

# Asymmetrically side-swept front locks cover the unnaturally straight scalp edge.
sweep=[]
for i in range(110):
    u=rng.random()
    x0=rng.uniform(-.045,-.013)
    xend=rng.uniform(.012,.051)
    zbase=.991+rng.uniform(-.004,.003)
    zfinish=rng.uniform(.947,.978)
    points=[
        (x0,front_y(x0,zbase)-.002,zbase),
        (x0+.007,front_y(x0+.007,.984)-.003,.984),
        ((x0+xend)*.5,front_y((x0+xend)*.5,.974)-.003,.976),
        (xend,front_y(xend,zfinish)-.003,zfinish)]
    sweep.append((points,[.55,1,.88,.035]))
curves('HAIR_06_Angled_forehead_fringe',sweep,hair_dark,.00032)

# Slight moustache and chin stubble detail with soft short fibers.
paths=[]
for i in range(290):
    x=rng.uniform(-.028,.028);z=rng.uniform(.884,.913)
    if z>.897 and abs(x)<.01:continue
    # Approx. surface of lower face around nose/mouth in new head.
    y=front_y(x,z)-.0008
    if abs(x)<.027 and .896<z<.905:continue
    length=rng.uniform(.00035,.0022)
    paths.append(([(x,y,z),(x+rng.uniform(-.001,.001),y-.0005,z-length)],[.45,.03]))
curves('FACE_03_Fine_stubble',paths,hair_mid,.000095,1)

# Output scene.
world=bpy.data.worlds.new('Studio dark grey')
bpy.context.scene.world=world;world.use_nodes=True
world.node_tree.nodes['Background'].inputs['Color'].default_value=(.095,.105,.12,1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value=.58
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.003))
floor=bpy.context.object;floor.name='QA_Ground'
floor.data.materials.append(mat('Charcoal Studio Floor',(.08,.09,.10),rough=.95))
def area(name,loc,power,size):
    d=bpy.data.lights.new(name,'AREA');o=bpy.data.objects.new(name,d);bpy.context.collection.objects.link(o)
    o.location=loc;d.energy=power;d.shape='DISK';d.size=size
    o.rotation_euler=(Vector((0,0,.65))-o.location).to_track_quat('-Z','Y').to_euler()
area('Key left softbox',(-1.7,-1.5,2.1),66,2.0)
area('Face fill softbox',(1.25,-1.4,1.4),43,2.5)
area('Rim edge',(0,1.7,2.0),70,2.1)
camd=bpy.data.cameras.new('QA orthographic')
cam=bpy.data.objects.new('QA orthographic',camd);bpy.context.collection.objects.link(cam)
scene=bpy.context.scene
scene.camera=cam;camd.type='ORTHO'
scene.render.engine='BLENDER_EEVEE'
scene.render.resolution_percentage=100
scene.view_settings.view_transform='AgX'
scene.render.image_settings.file_format='PNG'
# Render every view from ONE editable model.
views=[
  ('01_front', (0,-2.1,.61),.0,1.25,750,1050),
  ('02_side',(2.2,0,.61),.0,1.25,750,1050),
  ('03_back',(0,2.1,.61),.0,1.25,750,1050),
  ('04_three_quarter',(1.5,-1.65,.65),.0,1.25,750,1050),
  ('05_face',(0,-1,.955),.945,.31,850,850),
  ('06_face_three_quarter',(.66,-.72,.955),.945,.31,850,850)]
for name,pos,tar,scale,w,h in views:
    target=Vector((0,0,.53 if tar==.0 else tar))
    cam.location=pos;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    camd.ortho_scale=scale
    scene.render.resolution_x=w;scene.render.resolution_y=h
    scene.render.filepath=str(OUT/(name+'.png'))
    bpy.ops.render.render(write_still=True)
    print('REBUILD_VIEW_OK',name,flush=True)
scene.render.filepath=str(OUT/'04_three_quarter.png')
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'musashi_face_hair_rebuild_v1.blend'))
print('REBUILD_COMPLETE',str(OUT),flush=True)

