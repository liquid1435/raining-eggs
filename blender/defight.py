"""v302 (user: pet textures flicker, like the old cake): Codex voxel pets have coplanar overlapping faces (a small detail
box lying exactly on a bigger box's face) -> z-fighting in Roblox. defight(obj) pushes every overlapped face a little
outward along its normal (one layer per face it lies on top of), so the smaller detail always wins.
Works on the mesh in its own (rest pose) coordinates; call it right after the FBX import."""
from collections import defaultdict
import bmesh


def _overlap(A, B):
    return all(min(A[k][1], B[k][1]) - max(A[k][0], B[k][0]) > 1e-4 for k in range(2))


def _layers(obj, frac):
    me = obj.data
    co = [v.co.copy() for v in me.vertices]
    ext = [max(c[i] for c in co) - min(c[i] for c in co) for i in range(3)]
    d = max(ext) * frac
    planes = defaultdict(list)
    for p in me.polygons:
        n = p.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        if abs(n[ax]) < 0.999:
            continue                               # only axis-aligned voxel faces
        planes[(ax, 1 if n[ax] > 0 else -1, round(p.center[ax], 3))].append(p)
    push = {}                                      # face index -> (axis, signed offset)
    for (ax, sg, _), ps in planes.items():
        if len(ps) < 2:
            continue
        oth = [i for i in range(3) if i != ax]
        boxes = []
        for p in ps:
            vs = [co[v] for v in p.vertices]
            boxes.append(tuple((min(v[i] for v in vs), max(v[i] for v in vs)) for i in oth))
        for a, p in enumerate(ps):
            layer = 0
            for b, q in enumerate(ps):
                if a != b and _overlap(boxes[a], boxes[b]) and (q.area > p.area + 1e-9 or (abs(q.area - p.area) <= 1e-9 and b < a)):
                    layer += 1
            if layer:
                push[p.index] = (ax, sg * d * layer)
    return push


def defight(obj, frac=0.006):
    """pass 1 finds the overlapped faces, they are cut loose from their neighbours (own vertices),
    pass 2 pushes each one by its own layer; repeated until no coplanar overlap is left."""
    total = 0
    for _ in range(4):
        me = obj.data
        lay = _layers(obj, frac)
        if not lay:
            break
        total += len(lay)
        bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
        faces = [(bm.faces[i], lay[i]) for i in lay]
        bmesh.ops.split_edges(bm, edges=list({e for f, _ in faces for e in f.edges}))   # every pushed face gets its own vertices
        for f, (ax, off) in faces:
            for v in f.verts:
                v.co[ax] += off
        bm.to_mesh(me); bm.free(); me.update()
    return total
