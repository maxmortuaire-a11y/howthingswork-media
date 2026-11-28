import bpy, bmesh, math, sys, json, os
import numpy as np
from mathutils import Vector, Euler
from bpy_extras.object_utils import world_to_camera_view
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from t3d import *

bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
scn.render.engine = 'CYCLES'; scn.cycles.device = 'CPU'; scn.cycles.samples = 4
scn.cycles.use_denoising = False; scn.cycles.max_bounces = 3; scn.render.use_persistent_data = True
scn.render.resolution_x, scn.render.resolution_y = 1080, 1920; scn.cycles.filter_width = 0.6; scn.cycles.max_bounces = 0; scn.render.film_transparent = True
scn.view_settings.view_transform = 'Standard'
world = bpy.data.worlds.new('w'); scn.world = world; world.color = (0.02, 0.025, 0.06)

def toon_group():
    ng = bpy.data.node_groups.new('Toon', 'ShaderNodeTree')
    ng.interface.new_socket(name='Color', in_out='INPUT', socket_type='NodeSocketColor')
    ng.interface.new_socket(name='Shiny', in_out='INPUT', socket_type='NodeSocketFloat')
    ng.interface.new_socket(name='Shader', in_out='OUTPUT', socket_type='NodeSocketShader')
    N, Lk = ng.nodes, ng.links
    gi = N.new('NodeGroupInput'); go = N.new('NodeGroupOutput'); geo = N.new('ShaderNodeNewGeometry')
    dot = N.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'
    dot.inputs[1].default_value = Vector((-0.45, -0.55, 0.7)).normalized()
    Lk.new(geo.outputs['Normal'], dot.inputs[0])
    ramp = N.new('ShaderNodeValToRGB'); cr = ramp.color_ramp; cr.interpolation = 'CONSTANT'
    cr.elements[0].position = 0.0; cr.elements[0].color = (0.38, 0.38, 0.42, 1)
    cr.elements[1].position = 0.18; cr.elements[1].color = (0.68, 0.68, 0.7, 1)
    e = cr.elements.new(0.55); e.color = (1, 1, 1, 1)
    Lk.new(dot.outputs['Value'], ramp.inputs['Fac'])
    mul = N.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs[0].default_value = 1
    Lk.new(gi.outputs['Color'], mul.inputs[6]); Lk.new(ramp.outputs['Color'], mul.inputs[7])
    gt = N.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.96
    Lk.new(dot.outputs['Value'], gt.inputs[0])
    sm = N.new('ShaderNodeMath'); sm.operation = 'MULTIPLY'; Lk.new(gt.outputs[0], sm.inputs[0]); Lk.new(gi.outputs['Shiny'], sm.inputs[1])
    hi = N.new('ShaderNodeMix'); hi.data_type = 'RGBA'; hi.inputs[7].default_value = (0.86, 0.9, 1, 1)
    Lk.new(sm.outputs[0], hi.inputs[0]); Lk.new(mul.outputs[2], hi.inputs[6])
    pos = N.new('ShaderNodeNewGeometry'); dist = N.new('ShaderNodeVectorMath'); dist.operation = 'DISTANCE'
    dist.inputs[1].default_value = (0, 0, 1.1); Lk.new(pos.outputs['Position'], dist.inputs[0])
    prox = N.new('ShaderNodeMapRange'); prox.inputs['From Min'].default_value = 1.1; prox.inputs['From Max'].default_value = 0.1
    Lk.new(dist.outputs['Value'], prox.inputs['Value'])
    gv = N.new('ShaderNodeValue'); gv.name = 'GlowV'; gv.outputs[0].default_value = 0
    gm = N.new('ShaderNodeMath'); gm.operation = 'MULTIPLY'; Lk.new(prox.outputs[0], gm.inputs[0]); Lk.new(gv.outputs[0], gm.inputs[1])
    gl = N.new('ShaderNodeMix'); gl.data_type = 'RGBA'; gl.blend_type = 'SCREEN'; gl.inputs[7].default_value = (1, 0.35, 0.05, 1)
    Lk.new(gm.outputs[0], gl.inputs[0]); Lk.new(hi.outputs[2], gl.inputs[6])
    em = N.new('ShaderNodeEmission'); Lk.new(gl.outputs[2], em.inputs['Color']); Lk.new(em.outputs[0], go.inputs['Shader'])
    return ng
TOON = toon_group()

def mat(name, col, emit=0.0, rough=0.55, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != 'OUTPUT_MATERIAL': nt.nodes.remove(n)
    out = nt.nodes['Material Output']
    if emit:
        em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (*col, 1)
        em.inputs['Strength'].default_value = min(emit, 2.0) if emit < 20 else 3.0
        nt.links.new(em.outputs[0], out.inputs['Surface'])
    else:
        g = nt.nodes.new('ShaderNodeGroup'); g.node_tree = TOON
        g.inputs['Color'].default_value = (*col, 1); g.inputs['Shiny'].default_value = 1.0 if metal >= 0.3 else 0.0
        nt.links.new(g.outputs[0], out.inputs['Surface'])
    return m

def srgb(c): return tuple(((x / 255) ** 2.2) for x in c)
M = dict(red=mat('red', srgb((200, 60, 50))), dark=mat('dark', srgb((40, 30, 50))), steel=mat('steel', srgb((170, 178, 196)), rough=0.35, metal=0.6),
         iron=mat('iron', srgb((80, 86, 110)), rough=0.5, metal=0.4), org=mat('org', srgb((236, 116, 48))),
         white=mat('white', srgb((240, 240, 232)), rough=0.3), yel=mat('yel', srgb((250, 210, 60))),
         pipein=mat('pipein', srgb((60, 110, 170)), rough=0.4, metal=0.3), pipeex=mat('pipeex', srgb((130, 90, 70)), rough=0.6, metal=0.3),
         blue=mat('blue', srgb((90, 180, 255)), emit=1.0), purple=mat('purple', srgb((190, 120, 255)), emit=1.0),
         f1=mat('f1', srgb((255, 250, 210)), emit=1.3), f2=mat('f2', srgb((255, 190, 60)), emit=1.2), f3=mat('f3', srgb((240, 90, 30)), emit=1.1),
         smoke=mat('smoke', srgb((120, 118, 128)), rough=0.9), spk=mat('spk', srgb((255, 255, 200)), emit=30))

def put(obj, m, parent=None):
    obj.data.materials.clear(); obj.data.materials.append(m)
    if parent: obj.parent = parent
    return obj

def cyl(r, d, loc, m, axis='Z', verts=32, parent=None, r2=None):
    if r2 is None: bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=d, location=loc)
    else: bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r2, depth=d, location=loc)
    o = bpy.context.object
    if axis == 'Y': o.rotation_euler = (math.pi / 2, 0, 0)
    if axis == 'X': o.rotation_euler = (0, math.pi / 2, 0)
    bpy.ops.object.shade_smooth() if verts > 12 else None
    return put(o, m, parent)

def boxo(x0, x1, y0, y1, z0, z1, m, bevel=0.0, parent=None):
    bpy.ops.mesh.primitive_cube_add(location=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    o = bpy.context.object; o.scale = ((x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2)
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 3
    return put(o, m, parent)

def half_tube(r, z0, z1, m, thick, front=False, parent=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=r, depth=z1 - z0, location=(0, 0, (z0 + z1) / 2), end_fill_type='NOTHING')
    o = bpy.context.object
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if (v.co.y > 1e-4 if front else v.co.y < -1e-4)], context='VERTS')
    bm.to_mesh(o.data); bm.free()
    s = o.modifiers.new('s', 'SOLIDIFY'); s.thickness = thick; s.offset = 1
    bpy.ops.object.shade_smooth()
    return put(o, m, parent)

def curve_tube(pts, r, m, name):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 4
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts): sp.points[i].co = (*p, 1)
    o = bpy.data.objects.new(name, cu); scn.collection.objects.link(o); o.data.materials.append(m)
    return o

# ---- static engine (back halves) ----
half_tube(0.40, 0.25, SEAT, M['red'], 0.07)
for z in np.arange(0.36, 1.30, 0.13):
    half_tube(0.55, z, z + 0.035, M['red'], 0.02)
boxo(-0.7, 0.7, 0.22, 0.5, -0.62, 0.32, M['red'], 0.06)
boxo(-0.72, 0.72, -0.4, 0.52, -0.70, -0.58, M['red'], 0.04)
head = boxo(-0.62, 0.62, 0.0, 0.5, SEAT, 1.92, M['red'], 0.05)
cutters = []
for path in ([(-1.2, 0, 1.75), (-1.0, 0, 1.75), (-0.17, 0, 1.40), (-0.17, 0, 1.30)], [(0.17, 0, 1.30), (0.17, 0, 1.40), (1.0, 0, 1.75), (1.2, 0, 1.75)]):
    c = curve_tube(path, 0.11, M['dark'], 'cut'); bpy.context.view_layer.objects.active = c
    for o in bpy.context.selected_objects: o.select_set(False)
    c.select_set(True); bpy.ops.object.convert(target='MESH'); cutters.append(c)
for c in cutters:
    bm_ = head.modifiers.new('bool', 'BOOLEAN'); bm_.object = c; bm_.operation = 'DIFFERENCE'; bm_.solver = 'EXACT'
    c.hide_render = True
curve_tube([(-2.9, 0, 1.75), (-1.0, 0, 1.75), (-0.62, 0, 1.59)], 0.14, M['pipein'], 'inpipe')
curve_tube([(0.62, 0, 1.59), (1.0, 0, 1.75), (2.9, 0, 1.75)], 0.14, M['pipeex'], 'expipe')
for x in (-0.5, 0.5):
    cyl(0.04, 0.05, (x, -0.0, 1.95), M['steel'], verts=12)
# spark plug
cyl(0.065, 0.42, (0, 0, 2.12), M['white']); cyl(0.1, 0.1, (0, 0, 1.94), M['steel'], verts=6)
cyl(0.02, 0.05, (0, 0, SEAT - 0.02), M['steel'], verts=8)
# front shell
shell = bpy.data.objects.new('shell', None); scn.collection.objects.link(shell)
half_tube(0.40, 0.25, SEAT, M['red'], 0.07, front=True, parent=shell)
for z in np.arange(0.36, 1.30, 0.13): half_tube(0.55, z, z + 0.035, M['red'], 0.02, front=True, parent=shell)
boxo(-0.62, 0.62, -0.5, 0.0, SEAT, 1.92, M['red'], 0.05, parent=shell)
boxo(-0.7, 0.7, -0.4, 0.22, -0.58, 0.32, M['red'], 0.06, parent=shell)

# ---- moving parts ----
crank = bpy.data.objects.new('crank', None); scn.collection.objects.link(crank)
cyl(0.09, 0.62, (0, 0, 0), M['iron'], 'Y', parent=crank)
for y in (-0.11, 0.11): cyl(0.3, 0.06, (0, y, -0.07), M['org'], 'Y', parent=crank)
cyl(0.075, 0.28, (0, 0, RC), M['steel'], 'Y', parent=crank)
rod = bpy.data.objects.new('rod', None); scn.collection.objects.link(rod)
boxo(-0.05, 0.05, -0.04, 0.04, 0, LROD, M['steel'], 0.01, parent=rod)
cyl(0.1, 0.13, (0, 0, 0), M['steel'], 'Y', parent=rod)
piston = bpy.data.objects.new('piston', None); scn.collection.objects.link(piston)
cyl(0.355, PH, (0, 0, -PH / 2), M['steel'], parent=piston)
for dz in (0.05, 0.09): cyl(0.358, 0.018, (0, 0, -dz), M['dark'], parent=piston)
cyl(0.05, 0.5, (0, 0, -POFF), M['iron'], 'Y', parent=piston)
valves = []
for vx in (-0.17, 0.17):
    v = bpy.data.objects.new('valve', None); scn.collection.objects.link(v); v.location = (vx, 0, SEAT)
    cyl(0.025, 0.95, (0, 0, 0.48), M['steel'], parent=v); cyl(0.13, 0.06, (0, 0, -0.03), M['steel'], r2=0.03, parent=v)
    cyl(0.07, 0.02, (0, 0, 0.88), M['steel'], parent=v)
    valves.append(v)
    cu = bpy.data.curves.new('spr', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.012
    sp = cu.splines.new('POLY'); n = 60; sp.points.add(n - 1)
    for i in range(n):
        a = i / n * 7 * 2 * math.pi; sp.points[i].co = (vx + 0.06 * math.cos(a), 0.06 * math.sin(a), 1.92 + 0.3 * i / n, 1)
    so = bpy.data.objects.new('spr', cu); scn.collection.objects.link(so); cu.materials.append(M['yel'])
    v['spring'] = so.name

def pool(n, m):
    out = []
    for i in range(n):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1, location=(0, 0, -10))
        o = bpy.context.object; put(o, m); o.scale = (0, 0, 0); out.append(o)
    return out
BLUE = pool(60, M['blue']); SMOKE = pool(40, M['smoke'])
FLAME = pool(12, M['f1']) + pool(12, M['f2']) + pool(14, M['f3'])
SPK = pool(1, M['spk'])[0]

# lights
bpy.ops.object.light_add(type='SUN', rotation=(math.radians(50), math.radians(-25), math.radians(-30))); bpy.context.object.data.energy = 3.2
bpy.ops.object.light_add(type='AREA', location=(-3, -4, 3)); fl = bpy.context.object; fl.data.energy = 300; fl.data.size = 4
fl.rotation_euler = (Vector((0, 0, 0.8)) - fl.location).to_track_quat('-Z', 'Y').to_euler()
bpy.ops.object.light_add(type='POINT', location=(2, 3, 2.5)); bpy.context.object.data.energy = 250; bpy.context.object.data.color = (0.5, 0.6, 1)
bpy.ops.object.light_add(type='POINT', location=(0, -0.1, 1.3)); fire = bpy.context.object; fire.data.color = (1, 0.55, 0.2); fire.data.shadow_soft_size = 0.2
bpy.ops.object.camera_add(); cam = bpy.context.object; scn.camera = cam; cam.data.clip_start = 0.01
bpy.ops.object.light_add(type='POINT', location=(0, 0, 0)); clight = bpy.context.object; clight.parent = cam; clight.location = (0.05, 0.05, -0.05); clight.data.shadow_soft_size = 0.05

rng = np.random.default_rng(5)
PR = rng.random((80, 4))

# ---- camera ----
EXC = [(0.66, 0, 1.61), (1.0, 0, 1.75), (2.9, 0, 1.75)]
def path_ahead(path, s, k=0.12): return along(path, s), along(path, min(1.0, s + k))

def cam_at(t):
    lens = 35
    if t < 3.6:
        e = ease(t / 3.6); a = math.radians(-250 + 160 * e)
        R = lerp(7.5, 5.4, e); pos = (R * math.cos(a), R * math.sin(a), lerp(3.4, 1.6, e)); tgt = (0, 0, 1.05)
    elif t < 6:
        pos = lerp3((0, -5.4, 1.6), (0.35, -4.6, 1.4), ease((t - 3.6) / 2.4)); tgt = (0, 0, 1.05)
    elif t < 6.9:
        e = ease((t - 6) / 0.9); pos = lerp3((0.35, -4.6, 1.4), (-3.8, -1.0, 2.2), e); tgt = lerp3((0, 0, 1.0), (-2.9, 0, 1.75), e)
    elif t < 8.3:
        cp = IN_PATH + [(0.0, -0.05, 1.0)]; s = ease((t - 6.9) / 1.4)
        a0 = lerp3((-3.8, -1.0, 2.2), along(cp, 0), min(1, (t - 6.9) / 0.3)); pos, tgt = path_ahead(cp, s)
        if t < 7.2: pos = a0
        lens = 18
    elif t < 9.6:
        e = ease((t - 8.3) / 1.3); pos = lerp3((0.0, -0.05, 1.0), (0.8, -3.6, 1.1), e); tgt = (0, 0, 0.95); lens = lerp(18, 35, e)
    elif t < 11:
        pos = lerp3((0.8, -3.6, 1.1), (0.5, -3.3, 1.2), ease((t - 9.6) / 1.4)); tgt = (0, 0, 0.95)
    elif t < 14.2:
        e = ease((t - 11) / 0.7); pos = lerp3((0.5, -3.3, 1.2), (0.0, -0.06, 1.30), e); tgt = lerp3((0, 0, 0.95), (0.0, 0.08, 0.2), e)
        lens = lerp(35, 16, e)
    elif t < 15:
        e = ease((t - 14.2) / 0.8); pos = lerp3((0.0, -0.06, 1.30), (0.34, -0.45, 1.27), e); tgt = lerp3((0.0, 0.08, 0.2), (0, 0, 1.33), e)
        lens = lerp(16, 30, e)
    elif t < 15.75:
        pos = lerp3((0.34, -0.45, 1.27), (0.26, -0.36, 1.28), ease((t - 15) / 0.75)); tgt = (0, 0, 1.33); lens = 30
    elif t < 16.6:
        e = ease((t - 15.75) / 0.85); pos = lerp3((0.26, -0.36, 1.28), (0.3, -4.8, 1.0), e); tgt = lerp3((0, 0, 1.33), (0, 0, 0.95), e)
        lens = lerp(30, 35, e)
    elif t < 20:
        e = ease((t - 16.6) / 3.4); a = math.radians(lerp(-86, -55, e)); R = 4.8
        pos = (R * math.cos(a), R * math.sin(a), lerp(1.0, 1.5, e)); tgt = (0, 0, 0.95)
    elif t < 21.0:
        a = math.radians(-55); p0 = (4.8 * math.cos(a), 4.8 * math.sin(a), 1.5)
        e = ease(t - 20); pos = lerp3(p0, (1.2, -1.3, 1.9), e); tgt = lerp3((0, 0, 0.95), (0.4, 0, 1.5), e)
    elif t < 21.4:
        e = ease((t - 21) / 0.4); pos = lerp3((1.2, -1.3, 1.9), EXC[0], e); tgt = lerp3((0.4, 0, 1.5), (1.0, 0, 1.75), e); lens = lerp(35, 18, e)
    elif t < 23.2:
        s = ease((t - 21.4) / 1.8); pos, tgt = path_ahead(EXC, s * 0.97); lens = 18
        if s > 0.9: tgt = (3.5, 0, 1.75)
    else:
        e = ease((t - 23.2) / 1.3); pos = lerp3(along(EXC, 0.97), (3.8, -1.8, 2.3), e); tgt = lerp3((3.5, 0, 1.75), (0, 0, 1.05), ease((t - 23.2) / 0.45)); lens = lerp(18, 35, e)
    if t >= 24.5:
        p0 = (3.8, -1.8, 2.3); a0 = math.atan2(p0[1], p0[0]); R0 = math.hypot(p0[0], p0[1])
        e = ease((t - 24.5) / 5.8); a = lerp(a0, math.radians(-160), e); R = lerp(R0, 5.4, e)
        pos = (R * math.cos(a), R * math.sin(a), lerp(2.3, 1.5, e)); tgt = (0, 0, 1.05); lens = 35
    # shake
    amp = 0
    if 15.72 <= t < 16.8: amp = 0.07 * (1 - (t - 15.72) / 1.08)
    if t >= 24.5: amp = 0.035 * rpm(t) / 6500 * (2 if power(t) else 1)
    if amp:
        r = np.random.default_rng(int(t * 1000)).uniform(-amp, amp, 3); pos = tuple(p + q for p, q in zip(pos, r))
    return pos, tgt, lens

def update(t):
    sc = scene_of(t); th = theta(t); p = th % 720
    cp, pin, top = geom(th)
    crank.rotation_euler = (0, math.radians(th), 0)
    piston.location = (0, 0, top)
    rod.location = (cp[0], -0.0, cp[1])
    rod.rotation_euler = (0, math.atan2(0 - cp[0], pin - cp[1]), 0)
    li, le = lifts(p)
    for v, lf in zip(valves, (li, le)):
        v.location.z = SEAT - 0.11 * lf
    shell.location.y = -6 * ease((t - 3.2) / 1.0) if t < 6 else -50
    zt, zb = SEAT - 0.03, top + 0.03
    def inchamber(i, jitter=0.02):
        r = 0.32 * math.sqrt(PR[i, 0]); a = PR[i, 1] * 2 * math.pi
        return (r * math.cos(a) + jitter * math.sin(t * 6 + i), r * math.sin(a), zb + PR[i, 2] * max(0.01, zt - zb))
    # blue mix
    nb = 0
    if 0 < p < 360: nb = int(60 * min(p, 180) / 180)
    comp = (p - 180) / 180 if 180 <= p < 360 else 0
    for i, o in enumerate(BLUE):
        if i < nb:
            o.location = inchamber(i); s = 0.022 + 0.01 * comp; o.scale = (s, s, s)
            o.data.materials[0] = M['purple'] if comp > 0.5 else M['blue']
        elif li > 0.05 and i < nb + 30:
            q = along(IN_PATH, (PR[i, 3] + t * 0.5) % 1); o.location = (q[0], (PR[i, 0] - 0.5) * 0.16, q[2] + (PR[i, 1] - 0.5) * 0.16)
            o.scale = (0.022,) * 3
        else: o.scale = (0, 0, 0)
    # flames
    pw = power(t); k = (p - 360) / 180 if pw else 1
    for i, o in enumerate(FLAME):
        if pw:
            o.location = inchamber(i, 0.05); s = (0.05 + 0.1 * PR[i, 3]) * (1 - 0.7 * k) * (0.8 + 0.3 * math.sin(t * 40 + i))
            o.scale = (s, s, s)
        else: o.scale = (0, 0, 0)
    fire.location = (0, -0.1, (zt + zb) / 2)
    TOON.nodes['GlowV'].outputs[0].default_value = min(1.0, (0.9 * (1 - k) ** 2 if pw else 0) + (0.5 if spark(t) else 0) + 0.2 * comp)
    fire.data.energy = (400 * (1 - k) ** 2 if pw else 0) + (150 if spark(t) else 0) + (40 * comp if 0 < comp else 0)
    # smoke
    ns = int(40 * (1 - (p - 540) / 180)) if 540 <= p < 720 else 0
    for i, o in enumerate(SMOKE):
        if i < ns:
            o.location = inchamber(i, 0.04); o.scale = (0.035,) * 3
        elif le > 0.05:
            q = along(EX_PATH, (PR[i, 3] + t * 0.6) % 1); s = 0.03 + 0.03 * PR[i, 2]
            o.location = (q[0], (PR[i, 0] - 0.5) * 0.18, q[2] + (PR[i, 1] - 0.5) * 0.18); o.scale = (s, s, s)
            o.data.materials[0] = M['f2'] if (sc == 5 and i % 4 == 0) else M['smoke']
        else: o.scale = (0, 0, 0)
    SPK.location = (0, 0, SEAT - 0.06); SPK.scale = (0.05,) * 3 if spark(t) else (0, 0, 0)
    pos, tgt, lens = cam_at(t)
    clight.data.energy = 12 if (6.95 <= t < 8.4 or 21.0 <= t < 23.3) else 0
    cam.location = pos; cam.data.lens = lens
    d = Vector(tgt) - Vector(pos)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y' if abs(d.normalized().z) > 0.97 else 'Y').to_euler()
    if 11.7 <= t < 14.2: cam.rotation_euler.rotate_axis('Z', math.radians(50 * ease((t - 11.7) / 2.5)))
    return top

if __name__ == '__main__':
    if sys.argv[-1] == 'test': fl = [60, 150, 222, 375, 474, 660, 840]; f0 = 'test'
    else: f0, f1 = int(sys.argv[-2]), int(sys.argv[-1]); fl = range(f0, f1)
    OUTDIR = os.environ.get('OUTDIR', 'frames2'); os.makedirs(OUTDIR, exist_ok=True); labels = {}
    for f in fl:
        t = f / 30; top = update(t)
        bpy.context.view_layer.update()
        if 4.0 <= t < 6:
            lab = {}
            for lt, name, anc, off in LABELS:
                a = anc if anc else (0.25, -0.3, top - 0.12)
                v = world_to_camera_view(scn, cam, Vector(a)); lab[name] = [v.x * 270, (1 - v.y) * 480]
            labels[f] = lab
        scn.render.filepath = f'{OUTDIR}/f{f:04d}.png'
        bpy.ops.render.render(write_still=True)
    json.dump(labels, open(f'labels_{f0}.json', 'w'))
