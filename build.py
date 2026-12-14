"""Blender scene for the three body reel.
Usage: blender -b -P build.py -- <act1|act2> <still f1,f2,...|anim|save>
"""
import bpy, json, math, os, sys
from mathutils import Vector

ROOT = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[sys.argv.index("--") + 1:]
ACT, MODE = argv[0], argv[1]
STILLS = [int(x) for x in argv[2].split(",")] if MODE == "still" else []
D = json.load(open(os.path.join(ROOT, f"{ACT}.json")))
N = D["n_frames"]; SUB = D["sub"]; M = D["masses"]

P = {
    "act1": dict(colors=["a", "b", "c"], body_scale=[0.75, 0.75, 0.75], well_k=0.85, eps=0.5,
                 grid_size=30, grid_div=72, fade_r=(2.0, 9.5), cam=(0, -8.4, 6.2), lens=31,
                 target=(0, 0.5, -0.6), orbit_deg=18, head_s=1.4, long_strength=0.8, pull=None),
    "act2": dict(colors=["a", "b", "c"], body_scale=[0.9 * (m / 4) ** (1 / 3) for m in M], well_k=0.3,
                 eps=0.6, grid_size=60, grid_div=130, fade_r=(3.0, 15.0), cam=(0, -8.0, 6.4), lens=30,
                 target=(0.0, -0.3, -0.6), orbit_deg=-14, head_s=0.9, long_strength=0.45,
                 pull=(585, 719, 2.6, (0.8, 4.5, -0.4))),
}[ACT]
COL = {"a": (1.0, 0.55, 0.18), "b": (0.2, 0.85, 0.95), "c": (1.0, 0.28, 0.45)}

# ---------- reset ----------
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = D["fps"]; sc.frame_start = 0; sc.frame_end = N - 1
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
    try:
        sc.render.engine = eng; break
    except TypeError:
        pass
ee = sc.eevee
for attr, val in (("taa_render_samples", 48), ("use_motion_blur", False)):
    try: setattr(ee, attr, val)
    except Exception as e: print("eevee", attr, e)
try: sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.35
except Exception as e: print("motion blur", e)
sc.view_settings.view_transform = "AgX"
try: sc.view_settings.look = "AgX - Medium High Contrast"
except Exception as e: print("look", e)
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGB"

# ---------- world: deep navy with faint stars ----------
w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
nt = w.node_tree; nt.nodes.clear()
tc = nt.nodes.new("ShaderNodeTexCoord"); vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 260
lt = nt.nodes.new("ShaderNodeMath"); lt.operation = "LESS_THAN"; lt.inputs[1].default_value = 0.035
sep = nt.nodes.new("ShaderNodeSeparateColor"); gt = nt.nodes.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = 0.72
mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
mix.inputs[6].default_value = (0.004, 0.006, 0.016, 1); mix.inputs[7].default_value = (0.9, 0.92, 1.0, 1)
bg = nt.nodes.new("ShaderNodeBackground"); bg.inputs["Strength"].default_value = 1.0
out = nt.nodes.new("ShaderNodeOutputWorld")
L = nt.links.new
L(tc.outputs["Generated"], vor.inputs["Vector"]); L(vor.outputs["Distance"], lt.inputs[0])
L(vor.outputs["Color"], sep.inputs[0]); L(sep.outputs[0], gt.inputs[0])
L(lt.outputs[0], mul.inputs[0]); L(gt.outputs[0], mul.inputs[1]); L(mul.outputs[0], mix.inputs[0])
L(mix.outputs[2], bg.inputs["Color"]); L(bg.outputs[0], out.inputs[0])


def emission_mat(name, color, strength, fade=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    t = m.node_tree; t.nodes.clear()
    em = t.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*color, 1)
    o = t.nodes.new("ShaderNodeOutputMaterial")
    if fade:
        g = t.nodes.new("ShaderNodeNewGeometry"); ln = t.nodes.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"
        mr = t.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = fade[0]
        mr.inputs["From Max"].default_value = fade[1]; mr.inputs["To Min"].default_value = strength
        mr.inputs["To Max"].default_value = 0.0
        t.links.new(g.outputs["Position"], ln.inputs[0]); t.links.new(ln.outputs["Value"], mr.inputs["Value"])
        t.links.new(mr.outputs["Result"], em.inputs["Strength"])
    else:
        em.inputs["Strength"].default_value = strength
    t.links.new(em.outputs[0], o.inputs[0])
    return m


# ---------- bodies from Sculta ----------
bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, "bodies.glb"))
imported = [o for o in sc.objects if o.type == "MESH"]
for o in imported:
    if o.parent:
        mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
for o in list(sc.objects):
    if o.type != "MESH":
        bpy.data.objects.remove(o)
bpy.ops.object.select_all(action="DESELECT")
for o in imported: o.select_set(True)
bpy.context.view_layer.objects.active = imported[0]
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
print("imported:", sorted(o.name for o in imported))

bodies = []
for i in range(3):
    key = P["colors"][i]; s = P["body_scale"][i]
    e = bpy.data.objects.new(f"body{i}", None); sc.collection.objects.link(e)
    for part in ("core", "shell", "ring"):
        o = next(o for o in imported if o.name.startswith(f"{key}_{part}"))
        if i > 0 and any(b for b in bodies if o.parent is not None):
            pass
        o.parent = e; o.location = (0, 0, 0); o.scale = (s, s, s)
        for slot in o.material_slots:
            mt = slot.material
            if not mt or not mt.use_nodes: continue
            bsdf = next((n for n in mt.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if not bsdf: continue
            if part == "core": bsdf.inputs["Emission Strength"].default_value = 3.0
            if part == "ring": bsdf.inputs["Emission Strength"].default_value = 2.5
            if part == "shell":
                bsdf.inputs["Alpha"].default_value = 0.22; bsdf.inputs["Roughness"].default_value = 0.08
                bsdf.inputs["Emission Color"].default_value = (*COL[key], 1)
                bsdf.inputs["Emission Strength"].default_value = 0.35
                for a, v in (("surface_render_method", "BLENDED"), ("blend_method", "BLEND")):
                    try: setattr(mt, a, v)
                    except Exception: pass
        if part == "shell":
            o.rotation_euler = (0, 0, 0); o.keyframe_insert("rotation_euler", frame=0)
            o.rotation_euler = (0.6, 0.3, 2.4); o.keyframe_insert("rotation_euler", frame=N - 1)
        if part == "ring":
            o.rotation_euler = (0, 0, 0); o.keyframe_insert("rotation_euler", frame=0)
            o.rotation_euler = (0, 0, 3.0 * (1 if i % 2 else -1)); o.keyframe_insert("rotation_euler", frame=N - 1)
        for fc in (o.animation_data.action.fcurves if o.animation_data and o.animation_data.action and hasattr(o.animation_data.action, "fcurves") else []):
            for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
    # positions, one key per frame
    for f, pos in enumerate(D["frames"]):
        e.location = (pos[i][0], pos[i][1], 0.0)
        e.keyframe_insert("location", frame=f)
    bodies.append(e)

# make every keyframe linear (works for legacy and layered actions)
def linearize(idb):
    ad = idb.animation_data
    if not ad or not ad.action: return
    act = ad.action
    curves = []
    if hasattr(act, "fcurves") and len(act.fcurves): curves = list(act.fcurves)
    else:
        for layer in getattr(act, "layers", []):
            for strip in layer.strips:
                for cb in strip.channelbags: curves += list(cb.fcurves)
    for fc in curves:
        for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
for o in list(sc.objects): linearize(o)

# ---------- trails ----------
def trail(i, name, depth, strength, window_frames):
    cd = bpy.data.curves.new(name, "CURVE"); cd.dimensions = "3D"
    sp = cd.splines.new("POLY"); pts = D["trail"]; sp.points.add(len(pts) - 1)
    flat = []
    for p in pts: flat += [p[i][0], p[i][1], 0.0, 1.0]
    sp.points.foreach_set("co", flat)
    cd.bevel_depth = depth; cd.bevel_resolution = 3; cd.use_fill_caps = True
    cd.bevel_factor_mapping_start = "RESOLUTION"; cd.bevel_factor_mapping_end = "RESOLUTION"
    ob = bpy.data.objects.new(name, cd); sc.collection.objects.link(ob)
    ob.data.materials.append(emission_mat(name + "_m", COL[P["colors"][i]], strength))
    for f in range(N):
        end = f / (N - 1)
        cd.bevel_factor_end = max(end, 1e-4); cd.keyframe_insert("bevel_factor_end", frame=f)
        if window_frames:
            cd.bevel_factor_start = max(0.0, end - window_frames / (N - 1)); cd.keyframe_insert("bevel_factor_start", frame=f)
    linearize(cd)
    return ob

for i in range(3):
    trail(i, f"long{i}", 0.010, P["long_strength"], None)
    trail(i, f"head{i}", 0.024, 2.6, int(P["head_s"] * D["fps"]))

# ---------- gravity-well grid ----------
bpy.ops.mesh.primitive_grid_add(x_subdivisions=P["grid_div"], y_subdivisions=P["grid_div"], size=P["grid_size"], location=(0, 0, -0.9))
grid = bpy.context.active_object; grid.name = "grid"
ng = bpy.data.node_groups.new("well", "GeometryNodeTree")
ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
n = ng.nodes; Lg = ng.links.new
gi = n.new("NodeGroupInput"); go = n.new("NodeGroupOutput")
posn = n.new("GeometryNodeInputPosition")
total = None
for i, e in enumerate(bodies):
    oi = n.new("GeometryNodeObjectInfo"); oi.inputs["Object"].default_value = e; oi.transform_space = "ORIGINAL"
    dist = n.new("ShaderNodeVectorMath"); dist.operation = "DISTANCE"
    Lg(posn.outputs["Position"], dist.inputs[0]); Lg(oi.outputs["Location"], dist.inputs[1])
    sq = n.new("ShaderNodeMath"); sq.operation = "MULTIPLY"; Lg(dist.outputs["Value"], sq.inputs[0]); Lg(dist.outputs["Value"], sq.inputs[1])
    ad = n.new("ShaderNodeMath"); ad.operation = "ADD"; ad.inputs[1].default_value = P["eps"] ** 2; Lg(sq.outputs[0], ad.inputs[0])
    rt = n.new("ShaderNodeMath"); rt.operation = "SQRT"; Lg(ad.outputs[0], rt.inputs[0])
    dv = n.new("ShaderNodeMath"); dv.operation = "DIVIDE"; dv.inputs[0].default_value = -P["well_k"] * M[i]; Lg(rt.outputs[0], dv.inputs[1])
    if total is None: total = dv
    else:
        s2 = n.new("ShaderNodeMath"); s2.operation = "ADD"; Lg(total.outputs[0], s2.inputs[0]); Lg(dv.outputs[0], s2.inputs[1]); total = s2
cz = n.new("ShaderNodeCombineXYZ"); Lg(total.outputs[0], cz.inputs["Z"])
setp = n.new("GeometryNodeSetPosition"); Lg(gi.outputs[0], setp.inputs["Geometry"]); Lg(cz.outputs[0], setp.inputs["Offset"])
Lg(setp.outputs[0], go.inputs[0])
md = grid.modifiers.new("well", "NODES"); md.node_group = ng
wf = grid.modifiers.new("wire", "WIREFRAME"); wf.thickness = 0.009; wf.use_replace = True
grid.data.materials.append(emission_mat("grid_m", (0.18, 0.36, 1.0), 0.45, fade=P["fade_r"]))

# ---------- camera ----------
rig = bpy.data.objects.new("rig", None); sc.collection.objects.link(rig)
tgt = bpy.data.objects.new("target", None); sc.collection.objects.link(tgt); tgt.location = P["target"]
cam_d = bpy.data.cameras.new("cam"); cam_d.lens = P["lens"]
cam_d.dof.use_dof = True; cam_d.dof.focus_object = tgt; cam_d.dof.aperture_fstop = 2.8
cam = bpy.data.objects.new("cam", cam_d); sc.collection.objects.link(cam); sc.camera = cam
cam.parent = rig; cam.location = P["cam"]
tr = cam.constraints.new("TRACK_TO"); tr.target = tgt; tr.track_axis = "TRACK_NEGATIVE_Z"; tr.up_axis = "UP_Y"
rig.rotation_euler = (0, 0, 0); rig.keyframe_insert("rotation_euler", frame=0)
rig.rotation_euler = (0, 0, math.radians(P["orbit_deg"])); rig.keyframe_insert("rotation_euler", frame=N - 1)
linearize(rig)
if P["pull"]:
    f0, f1, k, t1 = P["pull"]
    rig.scale = (1, 1, 1); rig.keyframe_insert("scale", frame=f0); rig.scale = (k, k, k); rig.keyframe_insert("scale", frame=f1)
    tgt.keyframe_insert("location", frame=f0); tgt.location = t1; tgt.keyframe_insert("location", frame=f1)

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, f"{ACT}.blend"))
if MODE == "still":
    os.makedirs(os.path.join(ROOT, "stills"), exist_ok=True)
    for f in STILLS:
        sc.frame_set(f); sc.render.filepath = os.path.join(ROOT, "stills", f"{ACT}_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
elif MODE == "anim":
    sc.render.filepath = os.path.join(ROOT, "frames", ACT, "f_")
    bpy.ops.render.render(animation=True)
print("DONE", ACT, MODE)
