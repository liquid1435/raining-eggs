# counts coplanar overlapping faces (same plane, same facing, overlapping centres) per Codex pet FBX
import bpy, json, sys, os
sys.path.insert(0, r'E:/rainingeggs/blender')
from defight import defight
from collections import defaultdict
man = json.load(open(os.environ['MAN'], encoding='utf-8'))
N = int(os.environ.get('NCHK', '8'))
for e in man[:N]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=os.path.join(e['folder'], e['files'][0]))
    tot = dup = 0
    if os.environ.get('FIX'):
        for o in [o for o in bpy.data.objects if o.type == 'MESH']: print('fixed', defight(o))
    for o in [o for o in bpy.data.objects if o.type == 'MESH']:
        me = o.data
        planes = defaultdict(list)
        for p in me.polygons:
            n = p.normal; c = p.center
            ax = max(range(3), key=lambda i: abs(n[i]))
            key = (ax, round(n[ax]), round(c[ax], 3))
            planes[key].append(p)
        for key, ps in planes.items():
            ax = key[0]; oth = [i for i in range(3) if i != ax]
            boxes = []
            for p in ps:
                vs = [me.vertices[v].co for v in p.vertices]
                boxes.append(tuple((min(v[i] for v in vs), max(v[i] for v in vs)) for i in oth))
            tot += len(ps)
            for a in range(len(boxes)):
                for b in range(a + 1, len(boxes)):
                    A, B = boxes[a], boxes[b]
                    if all(min(A[k][1], B[k][1]) - max(A[k][0], B[k][0]) > 1e-4 for k in range(2)):
                        dup += 1
    print('ZF', e['name'], 'faces', tot, 'overlapping pairs', dup)
