# Monke Labs: rebuilds a monster from the game's own parts as one smooth, textured model.
# Runs inside Blender (5.x). The game's parts (rest pose) come in as JSON; out comes a mesh with UVs,
# per-vertex groups (which joint a rigid piece rides on, or the skinned body), and baked textures.
import bpy, bmesh, json, math, lzma, struct, os, tempfile, urllib.request
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

NS = bpy.app.driver_namespace
TMP = os.path.join(tempfile.gettempdir(), 'monke_models'); os.makedirs(TMP, exist_ok=True)


def fetch(path):
    req = urllib.request.Request(NS['mon_base'] + path, headers={'User-Agent': 'blender'})
    with urllib.request.urlopen(req, timeout=90) as r:
        return r.read()


def lin(h):
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return tuple(out)


def ctx_view3d():
    win = bpy.context.window_manager.windows[0]
    area = next(a for a in win.screen.areas if a.type == 'VIEW_3D')
    region = next(r for r in area.regions if r.type == 'WINDOW')
    return win, area, region


def get_coll(name):
    cn = 'MON ' + name
    c = bpy.data.collections.get(cn)
    if c is None:
        c = bpy.data.collections.new(cn)
        bpy.context.scene.collection.children.link(c)
    for o in list(c.objects):
        d = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if isinstance(d, bpy.types.Mesh) and d.users == 0:
            bpy.data.meshes.remove(d)
    return c


def add_part(bm, p, fill=True):
    P = p['pos']
    n = len(P) // 3
    vs = [bm.verts.new((P[3 * i], P[3 * i + 1], P[3 * i + 2])) for i in range(n)]
    idx = p['idx'] or list(range(n))
    for t in range(0, len(idx) - 2, 3):
        a, b, c = idx[t], idx[t + 1], idx[t + 2]
        if a == b or b == c or a == c:
            continue
        try:
            bm.faces.new((vs[a], vs[b], vs[c]))
        except ValueError:
            pass
    bmesh.ops.remove_doubles(bm, verts=vs, dist=1e-6)
    if fill:
        live = [v for v in vs if v.is_valid]
        bnd = list({e for v in live for e in v.link_edges if e.is_boundary})
        if bnd:
            res = bmesh.ops.holes_fill(bm, edges=bnd, sides=4096)
            if res['faces']:
                bmesh.ops.triangulate(bm, faces=res['faces'])


def apply_mods(o):
    dg = bpy.context.evaluated_depsgraph_get()
    m2 = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    o.modifiers.clear()
    old = o.data
    o.data = m2
    bpy.data.meshes.remove(old)
    return o


def tri_count(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def area_of(o):
    a = np.empty(len(o.data.polygons), np.float32)
    o.data.polygons.foreach_get('area', a)
    return float(a.sum())


def claw_mesh(bm, p, S):
    P = np.array(p['pos'], float).reshape(-1, 3)
    c0 = P.mean(0)
    A = P[np.argmax(np.linalg.norm(P - c0, axis=1))]
    dA = np.linalg.norm(P - A, axis=1)
    base = P[dA > 0.6 * dA.max()]
    B = base.mean(0)
    axis = A - B
    L = np.linalg.norm(axis)
    ax = axis / L
    r0 = max(np.linalg.norm(base - B, axis=1).max(), 0.004 * S)
    down = np.array([0.0, 0.0, -1.0])
    bend = down - ax * ax.dot(down)
    if np.linalg.norm(bend) < 0.2:
        fwd = np.array([0.0, -1.0, 0.0])
        bend = fwd - ax * ax.dot(fwd)
    bend /= np.linalg.norm(bend)
    rings, seg = 8, 8
    prev = None
    first = None
    for k in range(rings + 1):
        t = -0.12 + 1.12 * k / rings
        c = B + axis * t + bend * (0.22 * L * max(t, 0) ** 2)
        T = axis + bend * (0.44 * L * max(t, 0))
        T /= np.linalg.norm(T)
        Nn = bend - T * T.dot(bend)
        Nn /= np.linalg.norm(Nn)
        Bn = np.cross(T, Nn)
        rad = r0 * max(1 - max(t, 0), 0.0) ** 0.85 + 0.0004 * S
        if k == rings:
            tip = bm.verts.new(tuple(B + axis * 1.0 + bend * 0.22 * L))
            for j in range(seg):
                bm.faces.new((prev[j], prev[(j + 1) % seg], tip))
            break
        ring = [bm.verts.new(tuple(c + (Nn * math.cos(2 * math.pi * j / seg) * 1.0 + Bn * math.sin(2 * math.pi * j / seg) * 0.72) * rad)) for j in range(seg)]
        if prev is None:
            first = ring
        else:
            for j in range(seg):
                bm.faces.new((prev[j], prev[(j + 1) % seg], ring[(j + 1) % seg], ring[j]))
        prev = ring
    bm.faces.new(list(reversed(first)))
    return ax


ROLE_CH = {'fur': ('maskA', 0), 'skin': ('maskA', 1), 'mouth': ('maskA', 2), 'nail': ('maskA', 3),
           'chitin': ('maskB', 0), 'abd': ('maskB', 1), 'ear': ('maskB', 2), 'porc': ('maskB', 3),
           'pjoint': ('maskC', 0), 'pface': ('maskC', 1)}


def joint_dirs(joints):
    J = {j['n']: j for j in joints}
    kids = {}
    for j in joints:
        if j['p']:
            kids.setdefault(j['p'], []).append(j['n'])
    out = {}
    down = np.array([0.0, 0.0, -1.0])
    for j in joints:
        n = j['n']
        pos = np.array(j['pos'])
        d = None
        if n.startswith(('sh', 'el', 'th', 'kn', 'lg')):
            ks = [k for k in kids.get(n, []) if k.startswith(('el', 'ha', 'kn', 'an', 'lg'))]
            if ks:
                d = np.mean([np.array(J[k]['pos']) - pos for k in ks], axis=0)
        if n.startswith('ha'):
            par = J[j['p']]
            d = pos - np.array(par['pos'])
        if n.startswith('an'):
            d = np.array([0.0, -1.0, -0.25])
        if n.startswith('lg') and n.endswith('ta') and d is None:
            par = J[j['p']]
            d = pos - np.array(par['pos'])
        if d is None or np.linalg.norm(d) < 1e-6:
            d = down
        out[n] = d / np.linalg.norm(d)
    return out


def set_attrs(o, parts, gi, jdir, S, fixed_dir=None):
    me = o.data
    n = len(me.vertices)
    co = np.empty(n * 3, np.float32)
    me.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3)
    roles = sorted({p['r'] for p in parts})
    trees, allv, allf, fpart = {}, [], [], []
    for r in roles:
        verts, faces = [], []
        for pi, p in enumerate(parts):
            if p['r'] != r:
                continue
            P = p['pos']
            k = len(verts)
            nv = len(P) // 3
            verts += [(P[3 * i], P[3 * i + 1], P[3 * i + 2]) for i in range(nv)]
            idx = p['idx'] or list(range(nv))
            fs = [(k + idx[t], k + idx[t + 1], k + idx[t + 2]) for t in range(0, len(idx) - 2, 3)]
            faces += fs
            ka = len(allv)
            allv += [(P[3 * i], P[3 * i + 1], P[3 * i + 2]) for i in range(nv)]
            allf += [(ka + idx[t], ka + idx[t + 1], ka + idx[t + 2]) for t in range(0, len(idx) - 2, 3)]
            fpart += [pi] * len(fs)
        trees[r] = BVHTree.FromPolygons(verts, faces, epsilon=0.0)
    tall = BVHTree.FromPolygons(allv, allf, epsilon=0.0)
    D = np.full((n, len(roles)), 1e3)
    dirs = np.zeros((n, 3))
    for i in range(n):
        v = Vector(co[i])
        for ri, r in enumerate(roles):
            h = trees[r].find_nearest(v)
            if h[0] is not None:
                D[i, ri] = h[3]
        if fixed_dir is not None:
            dirs[i] = fixed_dir
        else:
            h = tall.find_nearest(v)
            dirs[i] = jdir.get(parts[fpart[h[2]]]['j'], (0, 0, -1)) if h[0] is not None else (0, 0, -1)
    tau = 0.006 * S
    W = np.exp(-(D - D.min(1, keepdims=True)) / tau)
    W /= W.sum(1, keepdims=True)
    cols = {'maskA': np.zeros((n, 4)), 'maskB': np.zeros((n, 4)), 'maskC': np.zeros((n, 4))}
    for ri, r in enumerate(roles):
        if r in ROLE_CH:
            a, c = ROLE_CH[r]
            cols[a][:, c] = W[:, ri]
    for nm, arr in cols.items():
        at = me.color_attributes.new(nm, 'FLOAT_COLOR', 'POINT')
        at.data.foreach_set('color', arr.astype(np.float32).ravel())
    fd = me.color_attributes.new('fdir', 'FLOAT_COLOR', 'POINT')
    fd.data.foreach_set('color', np.c_[dirs * 0.5 + 0.5, np.ones(n)].astype(np.float32).ravel())
    g = me.attributes.new('grp', 'INT', 'POINT')
    g.data.foreach_set('value', np.full(n, gi, np.int32))


def fill_smooth(o, iters=60, k_in=0.5, k_out=0.035):
    """Smooths a remeshed union, but mostly fills the valleys where parts meet: the body reads as one creature."""
    me = o.data
    n = len(me.vertices)
    co = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3).astype(np.float64)
    E = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get('vertices', E); E = E.reshape(-1, 2)
    a = np.concatenate([E[:, 0], E[:, 1]]); b = np.concatenate([E[:, 1], E[:, 0]])
    deg = np.maximum(np.bincount(a, minlength=n), 1).astype(np.float64)
    me.calc_loop_triangles()
    T = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', T); T = T.reshape(-1, 3)
    vn = None
    for it in range(iters):
        if it % 3 == 0:
            fn = np.cross(co[T[:, 1]] - co[T[:, 0]], co[T[:, 2]] - co[T[:, 0]])
            vn = np.zeros((n, 3))
            for j in range(3):
                for k in range(3):
                    vn[:, k] += np.bincount(T[:, j], weights=fn[:, k], minlength=n)
            vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)
        avg = np.stack([np.bincount(a, weights=co[b, k], minlength=n) for k in range(3)], 1) / deg[:, None]
        d = avg - co
        s_ = (d * vn).sum(1)
        co += d * np.where(s_ > 0, k_in, k_out)[:, None]
    me.vertices.foreach_set('co', co.astype(np.float32).ravel())
    me.update()


def carve(o, eyes, S):
    if not eyes:
        return
    me = o.data
    n = len(me.vertices)
    co = np.empty(n * 3, np.float32)
    me.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3)
    nr = np.empty(n * 3, np.float32)
    me.vertices.foreach_get('normal', nr)
    nr = nr.reshape(-1, 3)
    dent = np.zeros(n)
    for e in eyes:
        c = np.array(e['c'])
        r = e['r']
        R = max(r * 2.5, 0.014 * S)
        depth = min(r * 1.15, 0.03 * S)
        d = np.linalg.norm(co - c, axis=1)
        m = d < R
        f = np.zeros(n)
        f[m] = (1 - (d[m] / R) ** 2) ** 2 * depth
        dent = np.maximum(dent, f)
    co -= nr * dent[:, None]
    me.vertices.foreach_set('co', co.astype(np.float32).ravel())
    me.update()


def build(name, tris_body=16000):
    data = json.loads(fetch('mon_%s.json' % name))
    NS['mon_data_' + name] = data
    S = data['S']
    coll = get_coll(name)
    jdir = joint_dirs(data['joints'])
    groups = {}
    for p in data['parts']:
        groups.setdefault(p['g'], []).append(p)
    order = sorted(groups, key=lambda g: (0 if g == 'body' else 1 if g == 'jaw' else 2, g))
    objs = []
    body_area = None
    centred = ('body', 'jaw', 'rig:hips', 'rig:spine', 'rig:chest', 'rig:neck', 'rig:head', 'rig:abd', 'rig:base', 'rig:jaw',
               'ball:neck', 'ball:hips')
    for gi, g in enumerate(order):
        parts = groups[g]
        kind = g.split(':')[0]
        roles = {p['r'] for p in parts}
        bm = bmesh.new()
        fixed = None
        if kind == 'claw':
            axs = [claw_mesh(bm, p, S) for p in parts]
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
            fixed = np.mean(axs, axis=0)
            mode = 'none'
        elif roles == {'ear'}:
            for p in parts:
                add_part(bm, p, fill=False)
            mode = 'membrane'
        elif kind == 'ball' or (len(parts) == 1 and kind == 'rig' and name == 'porcelain' and False):
            for p in parts:
                add_part(bm, p)
            mode = 'smooth'
        else:
            for p in parts:
                if not p.get('mo'):
                    add_part(bm, p)
            mode = 'union'
        me = bpy.data.meshes.new('%s_%s' % (name, g))
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new(me.name, me)
        coll.objects.link(o)
        if mode == 'union':
            sd = o.modifiers.new('sub', 'SUBSURF'); sd.levels = 1; sd.render_levels = 1
            r = o.modifiers.new('rm', 'REMESH'); r.mode = 'VOXEL'; r.adaptivity = 0.0
            r.voxel_size = (0.0042 if g == 'body' else 0.003) * S
            sm = o.modifiers.new('sm', 'CORRECTIVE_SMOOTH'); sm.smooth_type = 'SIMPLE'; sm.use_only_smooth = True
            sm.iterations = 4; sm.factor = 0.5
            apply_mods(o)
            fill_smooth(o, iters=70 if g == 'body' else 30)
        elif mode == 'membrane':
            sd = o.modifiers.new('sub', 'SUBSURF'); sd.levels = 2; sd.render_levels = 2
            so = o.modifiers.new('so', 'SOLIDIFY'); so.thickness = 0.004 * S; so.offset = 0.0
            apply_mods(o)
        elif mode == 'smooth':
            sd = o.modifiers.new('sub', 'SUBSURF'); sd.levels = 2; sd.render_levels = 2
            apply_mods(o)
        if g in ('body', 'jaw'):
            carve(o, data['eyes'], S)
        # how many triangles: the body gets tris_body, everything else the same density
        if g == 'body':
            body_area = area_of(o)
        if kind == 'claw':
            target = tri_count(o)
        else:
            dens = tris_body / body_area if body_area else tris_body / (2.6 * S * S)
            target = int(max(160, min(tris_body, area_of(o) * dens * (1.4 if g == 'jaw' else 1.0))))
        t0 = tri_count(o)
        if t0 > target:
            d = o.modifiers.new('dec', 'DECIMATE'); d.decimate_type = 'COLLAPSE'; d.ratio = target / t0
            if g in centred:
                d.use_symmetry = True; d.symmetry_axis = 'X'
        o.modifiers.new('tri', 'TRIANGULATE')
        apply_mods(o)
        for poly in o.data.polygons:
            poly.use_smooth = True
        set_attrs(o, parts, gi, jdir, S, fixed_dir=fixed)
        objs.append(o)
    # one object for the whole monster
    for ob in bpy.context.view_layer.objects:
        ob.select_set(False)
    win, area, region = ctx_view3d()
    with bpy.context.temp_override(window=win, area=area, region=region, active_object=objs[0], object=objs[0],
                                   selected_objects=objs, selected_editable_objects=objs):
        bpy.ops.object.join()
    mon = objs[0]
    mon.name = 'MON_' + name
    mon.data.name = 'MON_' + name
    mon['groups'] = json.dumps(order)
    # UVs: the head gets more texture than the rest
    head = next((j for j in data['joints'] if j['n'] == 'head'), None)
    hp = np.array(head['pos']) if head else None
    me = mon.data
    nv = len(me.vertices)
    grp = np.empty(nv, np.int32)
    me.attributes['grp'].data.foreach_get('value', grp)
    headish = {i for i, g in enumerate(order) if g in ('body', 'jaw', 'rig:head', 'rig:jaw')}
    bm = bmesh.new()
    bm.from_mesh(me)
    sel_head = []
    for f in bm.faces:
        c = f.calc_center_median()
        is_head = hp is not None and grp[f.verts[0].index] in headish and (Vector(c) - Vector(hp)).length < 0.24 * S
        sel_head.append(is_head)
    bm.free()
    bpy.context.view_layer.objects.active = mon
    mon.select_set(True)
    with bpy.context.temp_override(window=win, area=area, region=region, active_object=mon, object=mon,
                                   selected_objects=[mon], selected_editable_objects=[mon]):
        bpy.ops.object.mode_set(mode='OBJECT')
        for f, h in zip(me.polygons, sel_head):
            f.select = h
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_mode(type='FACE')
        if any(sel_head):
            bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=0.0, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
        bpy.ops.mesh.select_all(action='INVERT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=0.0, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.select_all(action='SELECT')
        bpy.ops.uv.average_islands_scale()
        bpy.ops.object.mode_set(mode='OBJECT')
        uvd = me.uv_layers.active.data
        for f, h in zip(me.polygons, sel_head):
            if h:
                for li in f.loop_indices:
                    uvd[li].uv = uvd[li].uv * 1.7
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.select_all(action='SELECT')
        bpy.ops.uv.pack_islands(rotate=True, scale=True, margin=0.004, shape_method='CONCAVE')
        bpy.ops.object.mode_set(mode='OBJECT')
    for o in coll.objects:
        o.hide_set(o != mon)
    return {'name': name, 'tris': len(me.polygons), 'verts': nv, 'groups': order}


# ---------- the bake material ----------
class NB:
    def __init__(s, mat):
        mat.use_nodes = True
        s.nt = mat.node_tree
        s.nt.nodes.clear()

    def node(s, t, **kw):
        n = s.nt.nodes.new(t)
        for k, v in kw.items():
            setattr(n, k, v)
        return n

    def link(s, a, b):
        s.nt.links.new(a, b)

    def _in(s, sock, x):
        if x is None:
            return
        if isinstance(x, (int, float)):
            sock.default_value = x
        elif isinstance(x, (tuple, list)):
            sock.default_value = x
        else:
            s.link(x, sock)

    def m(s, op, a, b=None, c=None):
        n = s.node('ShaderNodeMath', operation=op)
        for i, x in enumerate((a, b, c)):
            s._in(n.inputs[i], x)
        return n.outputs[0]

    def v(s, op, a, b=None, c=None, sc=None):
        n = s.node('ShaderNodeVectorMath', operation=op)
        for i, x in enumerate((a, b, c)):
            s._in(n.inputs[i], x)
        if sc is not None:
            s._in(n.inputs[3], sc)
        return n.outputs[1] if op in ('DOT_PRODUCT', 'LENGTH', 'DISTANCE') else n.outputs[0]

    def xyz(s, a, b, c):
        n = s.node('ShaderNodeCombineXYZ')
        for i, x in enumerate((a, b, c)):
            s._in(n.inputs[i], x)
        return n.outputs[0]

    def sep(s, vec):
        n = s.node('ShaderNodeSeparateXYZ')
        s.link(vec, n.inputs[0])
        return n.outputs

    def noise(s, vec, scale=1.0, detail=2.0, rough=0.5, dist=0.0):
        n = s.node('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value = scale
        n.inputs['Detail'].default_value = detail
        n.inputs['Roughness'].default_value = rough
        n.inputs['Distortion'].default_value = dist
        s.link(vec, n.inputs['Vector'])
        return n.outputs['Fac']

    def edge(s, vec, scale):
        n = s.node('ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE')
        n.inputs['Scale'].default_value = scale
        s.link(vec, n.inputs['Vector'])
        return n.outputs['Distance']

    def mr(s, val, a, b, c=0.0, d=1.0, interp='SMOOTHSTEP'):
        n = s.node('ShaderNodeMapRange', interpolation_type=interp)
        n.clamp = True
        s._in(n.inputs['Value'], val)
        n.inputs['From Min'].default_value = a
        n.inputs['From Max'].default_value = b
        n.inputs['To Min'].default_value = c
        n.inputs['To Max'].default_value = d
        return n.outputs['Result']

    def lerp(s, a, b, t):      # floats
        return s.m('ADD', a, s.m('MULTIPLY', s.m('SUBTRACT', b, a), t))

    def col(s, c, f):          # constant colour times a float socket
        return s.v('SCALE', tuple(c), sc=f)


def sphere_uv(B, p, Q):
    comps = [B.m('ADD', B.v('DOT_PRODUCT', p, tuple(r[:3])), r[3]) for r in Q]
    q = B.v('NORMALIZE', B.xyz(*comps))
    x, y, z = B.sep(q)
    theta = B.m('ARCCOSINE', y)
    phi = B.m('ARCTAN2', z, B.m('MULTIPLY', x, -1.0))
    u = B.m('FRACT', B.m('ADD', B.m('DIVIDE', phi, 2 * math.pi), 1.0))
    vv = B.m('SUBTRACT', 1.0, B.m('DIVIDE', theta, math.pi))
    return B.xyz(u, vv, 0.0)


def bake_material(name):
    data = NS['mon_data_' + name]
    S = data['S']
    pal = data['pal']
    mat = bpy.data.materials.get('BAKE_' + name) or bpy.data.materials.new('BAKE_' + name)
    B = NB(mat)
    p = B.node('ShaderNodeTexCoord').outputs['Object']
    ats = {}
    for nm in ('maskA', 'maskB', 'maskC', 'fdir'):
        a = B.node('ShaderNodeAttribute', attribute_name=nm, attribute_type='GEOMETRY')
        ats[nm] = a
    mA = B.sep(ats['maskA'].outputs['Vector'])
    mB = B.sep(ats['maskB'].outputs['Vector'])
    mC = B.sep(ats['maskC'].outputs['Vector'])
    M = {'fur': mA[0], 'skin': mA[1], 'mouth': mA[2], 'nail': ats['maskA'].outputs['Alpha'],
         'chitin': mB[0], 'abd': mB[1], 'ear': mB[2], 'porc': ats['maskB'].outputs['Alpha'], 'pjoint': mC[0], 'pface': mC[1]}
    d = B.v('NORMALIZE', B.v('MULTIPLY_ADD', ats['fdir'].outputs['Vector'], (2.0, 2.0, 2.0), (-1.0, -1.0, -1.0)))
    along = B.v('DOT_PRODUCT', p, d)
    perp = B.v('SUBTRACT', p, B.v('SCALE', d, sc=along))
    ao = B.node('ShaderNodeAmbientOcclusion')
    ao.samples = 16
    ao.inputs['Distance'].default_value = 0.1 * S
    AO = ao.outputs['AO']
    mott = B.noise(p, 9.0, 4.0, 0.55)
    roles = {}   # role: (albedo vec, roughness, height, aoMin)
    if 'fur' in pal:
        s1 = B.noise(B.v('ADD', B.v('SCALE', perp, sc=170.0), B.v('SCALE', d, sc=B.m('MULTIPLY', along, 17.0))), 1.0, 3.0, 0.6)
        s2 = B.noise(B.v('ADD', B.v('SCALE', perp, sc=420.0), B.v('SCALE', d, sc=B.m('MULTIPLY', along, 40.0))), 1.0, 1.5, 0.5)
        st = B.m('ADD', B.m('MULTIPLY', B.m('SUBTRACT', B.m('ADD', B.m('MULTIPLY', s1, 0.62), B.m('MULTIPLY', s2, 0.38)), 0.5), 2.4), 0.5)
        st = B.m('MINIMUM', B.m('MAXIMUM', st, 0.0), 1.0)
        clump = B.noise(p, 7.0, 2.0, 0.5)
        f = B.m('MULTIPLY', B.m('ADD', 0.5, B.m('MULTIPLY', st, 0.75)), B.m('ADD', 0.8, B.m('MULTIPLY', clump, 0.4)))
        roles['fur'] = (B.col(lin(pal['fur']), f), B.m('ADD', 0.84, B.m('MULTIPLY', st, 0.1)), B.m('ADD', st, B.m('MULTIPLY', clump, 0.35)), 0.3)
    # skin: wrinkles running across the limbs and the face, fine pores, blotches (no cells: real hide creases)
    wr1 = B.noise(B.v('ADD', B.v('SCALE', perp, sc=24.0), B.v('SCALE', d, sc=B.m('MULTIPLY', along, 190.0))), 1.0, 2.0, 0.5, 0.6)
    cr = B.mr(B.m('SUBTRACT', 1.0, B.m('ABSOLUTE', B.m('SUBTRACT', B.m('MULTIPLY', wr1, 2.0), 1.0))), 0.8, 0.97)
    wr2 = B.noise(B.v('ADD', B.v('SCALE', perp, sc=70.0), B.v('SCALE', d, sc=B.m('MULTIPLY', along, 420.0))), 1.0, 1.0, 0.5, 0.4)
    cr2 = B.mr(B.m('SUBTRACT', 1.0, B.m('ABSOLUTE', B.m('SUBTRACT', B.m('MULTIPLY', wr2, 2.0), 1.0))), 0.84, 0.98)
    pores = B.mr(B.noise(p, 520.0, 0.0, 0.5), 0.6, 0.72)
    blot = B.noise(p, 5.0, 3.0, 0.6)
    skin_f = B.m('MULTIPLY', B.m('MULTIPLY', B.m('ADD', 0.8, B.m('MULTIPLY', blot, 0.4)), B.m('SUBTRACT', 1.0, B.m('MULTIPLY', cr, 0.38))),
                 B.m('MULTIPLY', B.m('SUBTRACT', 1.0, B.m('MULTIPLY', cr2, 0.16)), B.m('SUBTRACT', 1.0, B.m('MULTIPLY', pores, 0.12))))
    skin_h = B.m('ADD', B.m('ADD', B.m('MULTIPLY', B.m('SUBTRACT', 1.0, cr), 0.8), B.m('MULTIPLY', B.m('SUBTRACT', 1.0, cr2), 0.3)),
                 B.m('ADD', B.m('MULTIPLY', B.m('SUBTRACT', 1.0, pores), 0.2), B.m('MULTIPLY', blot, 0.2)))
    # mange: bald patches where the fur has fallen out (the starved and sick ones)
    if pal.get('mange'):
        mg = B.m('MULTIPLY', B.mr(B.noise(B.v('ADD', p, (7.3, 2.1, 5.5)), 2.4, 3.0, 0.55), 0.56, 0.63), pal['mange'])
        f0 = M['fur']
        M['fur'] = B.m('MULTIPLY', f0, B.m('SUBTRACT', 1.0, mg))
        M['skin'] = B.m('ADD', M['skin'], B.m('MULTIPLY', f0, mg))
    rs = pal.get('rough_skin', 0.5)
    if 'skin' in pal:
        veins = None
        alb = B.col(lin(pal['skin']), skin_f)
        if name == 'listener':      # thin bluish veins under wet white skin
            vn = B.m('SUBTRACT', 1.0, B.mr(B.edge(B.v('SCALE', p, sc=1.0), 14.0), 0.0, 0.012))
            vn = B.m('MULTIPLY', vn, B.mr(B.noise(p, 4.0, 2.0, 0.5), 0.45, 0.6))
            alb = B.v('ADD', B.v('SCALE', alb, sc=B.m('SUBTRACT', 1.0, B.m('MULTIPLY', vn, 0.45))), B.col((0.18, 0.2, 0.34), B.m('MULTIPLY', vn, 0.45)))
        roles['skin'] = (alb, B.m('ADD', rs, B.m('MULTIPLY', cr, 0.12)), skin_h, 0.5)
    roles['mouth'] = (B.col(lin(pal.get('mouth', '1c0709')), B.m('ADD', 0.7, B.m('MULTIPLY', mott, 0.6))), 0.35, B.m('MULTIPLY', mott, 0.1), 0.4)
    if 'nail' in pal:
        roles['nail'] = (B.col(lin(pal['nail']), B.m('ADD', 0.8, B.m('MULTIPLY', B.noise(p, 60.0, 2.0, 0.5), 0.4))), 0.3, 0.0, 0.6)
    if 'chitin' in pal:
        band = B.m('ADD', 0.5, B.m('MULTIPLY', B.m('SINE', B.m('MULTIPLY', along, 90.0)), 0.5))
        plate = B.mr(band, 0.0, 0.14)
        cf = B.m('MULTIPLY', B.m('ADD', 0.75, B.m('MULTIPLY', B.noise(p, 25.0, 3.0, 0.5), 0.5)), B.m('ADD', 0.55, B.m('MULTIPLY', plate, 0.45)))
        roles['chitin'] = (B.col(lin(pal['chitin']), cf), B.m('ADD', 0.22, B.m('MULTIPLY', B.m('SUBTRACT', 1.0, plate), 0.2)), B.m('MULTIPLY', plate, 0.6), 0.45)
    imgs = {}
    for key, fn in (('abd', 'weav.png'), ('pface', 'porcFace.png')):
        if key in data['proj']:
            path = os.path.join(TMP, fn)
            open(path, 'wb').write(fetch(fn))
            im = bpy.data.images.load(path, check_existing=False)
            tex = B.node('ShaderNodeTexImage', image=im, interpolation='Cubic')
            B.link(sphere_uv(B, p, data['proj'][key]), tex.inputs['Vector'])
            imgs[key] = tex.outputs['Color']
    if 'abd' in imgs:
        roles['abd'] = (imgs['abd'], 0.32, B.m('MULTIPLY', mott, 0.2), 0.5)
    if 'ear' in pal:
        vein = B.m('SUBTRACT', 1.0, B.mr(B.edge(p, 26.0), 0.0, 0.02))
        ea = B.v('ADD', B.v('SCALE', B.col(lin(pal['ear']), B.m('ADD', 0.85, B.m('MULTIPLY', mott, 0.25))), sc=B.m('SUBTRACT', 1.0, B.m('MULTIPLY', vein, 0.5))),
                 B.col((0.45, 0.12, 0.14), B.m('MULTIPLY', vein, 0.5)))
        roles['ear'] = (ea, 0.35, B.m('MULTIPLY', vein, 0.3), 0.6)
    if 'porc' in pal:
        gate1 = B.mr(B.noise(p, 3.0, 2.0, 0.5), 0.47, 0.53)
        gate2 = B.mr(B.noise(B.v('ADD', p, (3.1, 1.7, 0.4)), 5.0, 2.0, 0.5), 0.5, 0.56)
        c1 = B.m('MULTIPLY', B.m('SUBTRACT', 1.0, B.mr(B.edge(p, 5.0), 0.0, 0.006)), gate1)
        c2 = B.m('MULTIPLY', B.m('SUBTRACT', 1.0, B.mr(B.edge(p, 13.0), 0.0, 0.0035)), gate2)
        crack = B.m('MAXIMUM', c1, B.m('MULTIPLY', c2, 0.7))
        grime = B.noise(p, 5.0, 3.0, 0.55)
        pf = B.m('MULTIPLY', B.m('SUBTRACT', 1.0, B.m('MULTIPLY', grime, 0.1)), B.m('SUBTRACT', 1.0, B.m('MULTIPLY', crack, 0.82)))
        roles['porc'] = (B.col(lin(pal['porc']), pf), B.m('ADD', 0.1, B.m('MULTIPLY', crack, 0.5)), B.m('SUBTRACT', 1.0, crack), 0.55)
        roles['pjoint'] = (B.col(lin(pal['pjoint']), pf), B.m('ADD', 0.28, B.m('MULTIPLY', crack, 0.3)), B.m('SUBTRACT', 1.0, crack), 0.5)
        if 'pface' in imgs:
            roles['pface'] = (imgs['pface'], 0.12, 1.0, 0.6)
    amp = {'fur': 1.0, 'skin': 0.7, 'chitin': 0.6, 'porc': 0.5, 'pjoint': 0.5, 'ear': 0.3}
    alb = rough = hgt = aomin = None
    for r, (a, rg, h, am) in roles.items():
        w = M[r]
        ta = B.v('SCALE', a, sc=w)
        tr = B.m('MULTIPLY', rg, w)
        th = B.m('MULTIPLY', B.m('MULTIPLY', h, amp.get(r, 0.1)), w)
        tm = B.m('MULTIPLY', am, w)
        alb = ta if alb is None else B.v('ADD', alb, ta)
        rough = tr if rough is None else B.m('ADD', rough, tr)
        hgt = th if hgt is None else B.m('ADD', hgt, th)
        aomin = tm if aomin is None else B.m('ADD', aomin, tm)
    aof = B.m('ADD', aomin, B.m('MULTIPLY', B.m('SUBTRACT', 1.0, aomin), AO))
    albedo = B.v('SCALE', alb, sc=aof)
    mode = B.node('ShaderNodeValue', name='MODE', label='MODE')
    mode.outputs[0].default_value = 0.0
    rr = B.xyz(rough, rough, rough)
    emit_col = B.v('ADD', B.v('SCALE', albedo, sc=B.m('SUBTRACT', 1.0, mode.outputs[0])), B.v('SCALE', rr, sc=mode.outputs[0]))
    em = B.node('ShaderNodeEmission', name='EMIT')
    B.link(emit_col, em.inputs['Color'])
    bump = B.node('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 1.0
    bump.inputs['Distance'].default_value = 0.0018
    B.link(hgt, bump.inputs['Height'])
    dif = B.node('ShaderNodeBsdfDiffuse', name='DIFF')
    B.link(bump.outputs['Normal'], dif.inputs['Normal'])
    out = B.node('ShaderNodeOutputMaterial', name='OUT')
    B.link(em.outputs[0], out.inputs['Surface'])
    tgt = B.node('ShaderNodeTexImage', name='TGT')
    B.nt.nodes.active = tgt
    return mat


def bake(name, size=1024, samples=32):
    mon = bpy.data.objects['MON_' + name]
    mat = bake_material(name)
    me = mon.data
    me.materials.clear()
    me.materials.append(mat)
    nt = mat.node_tree
    ims = {}
    for k, sz, cs in (('A', size, 'sRGB'), ('N', size, 'Non-Color'), ('R', size // 2, 'Non-Color')):
        nm = '%s_%s' % (name, k)
        old = bpy.data.images.get(nm)
        if old:
            bpy.data.images.remove(old)
        im = bpy.data.images.new(nm, sz, sz, alpha=False, float_buffer=False)
        im.colorspace_settings.name = cs
        ims[k] = im
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'GPU'
    bk = sc.render.bake
    bk.margin = 8
    bk.margin_type = 'EXTEND'
    bk.use_clear = True
    bk.target = 'IMAGE_TEXTURES'
    for ob in bpy.context.view_layer.objects:
        ob.select_set(False)
    mon.hide_set(False)
    mon.select_set(True)
    bpy.context.view_layer.objects.active = mon
    tgt = nt.nodes['TGT']
    nt.nodes.active = tgt
    out, em, dif, mode = nt.nodes['OUT'], nt.nodes['EMIT'], nt.nodes['DIFF'], nt.nodes['MODE']
    win, area, region = ctx_view3d()
    kw = dict(window=win, area=area, region=region, active_object=mon, object=mon, selected_objects=[mon], selected_editable_objects=[mon])
    with bpy.context.temp_override(**kw):
        tgt.image = ims['A']; mode.outputs[0].default_value = 0.0; sc.cycles.samples = samples
        nt.links.new(em.outputs[0], out.inputs['Surface'])
        bpy.ops.object.bake(type='EMIT')
        tgt.image = ims['R']; mode.outputs[0].default_value = 1.0; sc.cycles.samples = 4
        bpy.ops.object.bake(type='EMIT')
        tgt.image = ims['N']; sc.cycles.samples = 8
        nt.links.new(dif.outputs[0], out.inputs['Surface'])
        bpy.ops.object.bake(type='NORMAL', normal_space='TANGENT')
    # a preview material with the baked maps, so the model looks right in the viewport
    pv = bpy.data.materials.get('PREVIEW_' + name) or bpy.data.materials.new('PREVIEW_' + name)
    pv.use_nodes = True
    t = pv.node_tree
    t.nodes.clear()
    bsdf = t.nodes.new('ShaderNodeBsdfPrincipled')
    o2 = t.nodes.new('ShaderNodeOutputMaterial')
    t.links.new(bsdf.outputs[0], o2.inputs['Surface'])
    ia = t.nodes.new('ShaderNodeTexImage'); ia.image = ims['A']
    t.links.new(ia.outputs['Color'], bsdf.inputs['Base Color'])
    ir = t.nodes.new('ShaderNodeTexImage'); ir.image = ims['R']
    t.links.new(ir.outputs['Color'], bsdf.inputs['Roughness'])
    inn = t.nodes.new('ShaderNodeTexImage'); inn.image = ims['N']
    nm = t.nodes.new('ShaderNodeNormalMap')
    t.links.new(inn.outputs['Color'], nm.inputs['Color'])
    t.links.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
    me.materials.clear()
    me.materials.append(pv)
    return {k: list(v.size) for k, v in ims.items()}


def export(name, qa=90, qn=92, qr=88):
    mon = bpy.data.objects['MON_' + name]
    me = mon.data
    nl, nv = len(me.loops), len(me.vertices)
    lv = np.empty(nl, np.int32); me.loops.foreach_get('vertex_index', lv)
    uv = np.empty(nl * 2, np.float32); me.uv_layers.active.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
    co = np.empty(nv * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    no = np.empty(nv * 3, np.float32); me.vertices.foreach_get('normal', no); no = no.reshape(-1, 3)
    grp = np.empty(nv, np.int32); me.attributes['grp'].data.foreach_get('value', grp)
    q = np.clip(np.round(uv * 65535), 0, 65535).astype(np.int64)
    key = lv.astype(np.int64) * (1 << 32) + q[:, 0] * 65536 + q[:, 1]
    uk, first, inv = np.unique(key, return_index=True, return_inverse=True)
    vi = lv[first]
    pos = np.stack([co[vi, 0], co[vi, 2], -co[vi, 1]], 1).astype(np.float32)
    nrm = np.stack([no[vi, 0], no[vi, 2], -no[vi, 1]], 1)
    nrm = np.clip(np.round(nrm * 32767), -32767, 32767).astype(np.int16)
    uvs = q[first].astype(np.uint16)
    g = grp[vi].astype(np.uint8)
    ls = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_start', ls)
    tri = inv.reshape(-1)[ls[:, None] + np.arange(3)[None, :]].astype(np.uint32)
    groups = json.loads(mon['groups'])
    hdr = json.dumps({'name': name, 'groups': groups, 'nv': int(len(pos)), 'nt': int(len(tri))}).encode()
    mesh = struct.pack('<4sI', b'MNKM', len(hdr)) + hdr + pos.tobytes() + nrm.tobytes() + uvs.tobytes() + g.tobytes() + tri.tobytes()
    mz = lzma.compress(mesh, preset=6)
    blobs = [mz]
    for k, qq in (('A', qa), ('N', qn), ('R', qr)):
        im = bpy.data.images['%s_%s' % (name, k)]
        path = os.path.join(TMP, '%s_%s.jpg' % (name, k))
        im.filepath_raw = path
        im.file_format = 'JPEG'
        try:
            im.save(filepath=path, quality=qq)
        except TypeError:
            im.save()
        blobs.append(open(path, 'rb').read())
    head = struct.pack('<4sI', b'MNKP', len(blobs)) + b''.join(struct.pack('<I', len(b)) for b in blobs)
    payload = head + b''.join(blobs)
    NS['mon_payload'] = payload
    return {'bytes': len(payload), 'parts': [len(b) for b in blobs], 'nv': int(len(pos)), 'nt': int(len(tri))}


def send_chunk(i, size=450000):
    pl = NS['mon_payload']
    tot = -(-len(pl) // size)
    return NS['xfer_frame'](pl[i * size:(i + 1) * size], i, tot)
