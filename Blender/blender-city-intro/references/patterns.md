# Patterns from the Thanjavur film

Working code from one finished 60-second film. Copy the pattern, not the numbers: every
coordinate and frame here belongs to Thanjavur. The whole script is at
https://github.com/skparidhi/got-intro-thanjavur/blob/main/examples/thanjavur/build.py

## A mesh builder: thousands of parts, one mesh per group

Adding a Blender object per box is slow and bloats the scene. Collect vertices, faces, a material index and a smooth flag per face, then make one mesh. `MATS` is one shared list of materials; the names at the top of the script (`GRANITE, LIGHT, ...`) are indices into it. Everything in the film except imported assets is built this way.

```python
class M:
    """Collect faces with material indices, then make one Blender mesh."""
    def __init__(self):
        self.v, self.f, self.m, self.s = [], [], [], []
    def _hexa(self, pts, mat):
        n = len(self.v)
        self.v.extend(pts)
        for q in ((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):
            self.f.append(tuple(n+k for k in q)); self.m.append(mat); self.s.append(False)
    def box(self, cx, cy, z, w, d, h, mat=GRANITE):
        self._hexa([(cx+i*w/2,cy+j*d/2,zz) for zz in (z,z+h) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))], mat)
    def frustum(self, cx, cy, z, w0, d0, w1, d1, h, mat=GRANITE):
        self._hexa([(cx+i*w/2,cy+j*d/2,zz) for zz,w,d in ((z,w0,d0),(z+h,w1,d1)) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))], mat)
    def rbox(self, cx, cy, z, w, d, h, angle, mat=GRANITE):
        c, s = math.cos(angle), math.sin(angle)
        self._hexa([(cx+c*i*w/2-s*j*d/2,cy+s*i*w/2+c*j*d/2,zz) for zz in (z,z+h) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))], mat)
    def rfrustum(self, cx, cy, z, w0, d0, w1, d1, h, angle, mat=GRANITE):
        c, s = math.cos(angle), math.sin(angle)
        self._hexa([(cx+c*i*w/2-s*j*d/2,cy+s*i*w/2+c*j*d/2,zz) for zz,w,d in ((z,w0,d0),(z+h,w1,d1)) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))], mat)
    def sbox(self, side, u, out, z, w, d, h, mat=GRANITE):
        # A box on one of four faces: u runs along the face, out is the distance of its centre from the axis.
        cx, cy, ww, dd = [(u,-out,w,d),(out,u,d,w),(-u,out,w,d),(-out,-u,d,w)][side]
        self.box(cx, cy, z, ww, dd, h, mat)
    def lathe(self, cx, cy, z, prof, n=32, mat=GRANITE, smooth=True, phase=0):
        prev = None
        for h, r in prof:
            ring = []
            for k in range(n):
                a = math.tau*k/n+phase
                ring.append(len(self.v)); self.v.append((cx+max(r,1e-4)*math.cos(a),cy+max(r,1e-4)*math.sin(a),z+h))
            if prev:
                for i in range(n):
                    j = (i+1)%n
                    self.f.append((prev[i],prev[j],ring[j],ring[i])); self.m.append(mat); self.s.append(smooth)
            prev = ring
    def poly(self, pts, z, mat):
        if sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(pts,pts[1:]+pts[:1])) < 0:
            pts = pts[::-1]
        n = len(self.v)
        self.v.extend((x,y,z) for x,y in pts)
        self.f.append(tuple(range(n,n+len(pts)))); self.m.append(mat); self.s.append(False)
    def line(self, pts, z, width, h, mat):
        for a, b in zip(pts, pts[1:]):
            L = math.hypot(b[0]-a[0], b[1]-a[1])
            if L > 1e-4:
                self.rbox((a[0]+b[0])/2, (a[1]+b[1])/2, z, L+width*.5, width, h, math.atan2(b[1]-a[1], b[0]-a[0]), mat)
    def vdisc(self, cx, cy, cz, axis, sign, r0, r1, thick, mat, n=32):
        """A disc or ring standing in a vertical plane, facing along +/-x or +/-y."""
        def pt(r, off, k):
            a = math.tau*k/n
            return (cx+r*math.cos(a), cy+sign*off, cz+r*math.sin(a)) if axis == 'y' else (cx+sign*off, cy+r*math.cos(a), cz+r*math.sin(a))
        base = len(self.v)
        for k in range(n):
            self.v.append(pt(r1, thick, k)); self.v.append(pt(r1, 0, k)); self.v.append(pt(max(r0,1e-4), thick, k))
        for k in range(n):
            a, b = base+3*k, base+3*((k+1)%n)
            self.f.append((a, b, b+1, a+1)); self.m.append(mat); self.s.append(True)
            if r0 > 0:
                self.f.append((a+2, b+2, b, a)); self.m.append(mat); self.s.append(False)
        if r0 <= 0:
            self.f.append(tuple(base+3*k for k in range(n))); self.m.append(mat); self.s.append(False)
    def band(self, cx, cy, z, r, width, h, mat=GOLD, n=96):
        self.lathe(cx, cy, z, [(0,r-width/2),(h,r-width/2),(h,r+width/2),(0,r+width/2)], n, mat, True)
    def gear(self, cx, cy, z, teeth, scale, thick, mat=BRONZE, phase=0, spokes=6):
        radius = teeth/10*scale
        rows = []
        for i in range(teeth):
            for offset, delta in [(-.5,-.1),(-.31,-.1),(-.18,.09),(.18,.09),(.31,-.1)]:
                a = math.tau*(i+offset)/teeth+phase
                row = []
                for r, zz in [(radius*.8,0),(radius+delta*scale,0),(radius+delta*scale,thick),(radius*.8,thick)]:
                    row.append(len(self.v)); self.v.append((cx+r*math.cos(a),cy+r*math.sin(a),z+zz))
                rows.append(row)
        for a, b in zip(rows, rows[1:]+rows[:1]):
            for k in range(4):
                n = (k+1)%4
                self.f.append((a[n],b[n],b[k],a[k])); self.m.append(mat); self.s.append(False)
        if spokes:
            for k in range(spokes):
                a = math.tau*k/spokes+phase
                self.rbox(cx+radius*.45*math.cos(a), cy+radius*.45*math.sin(a), z+thick*.2, radius*.75, radius*.1, thick*.6, a, mat)
            self.lathe(cx, cy, z, [(0,0),(0,radius*.24),(thick*1.5,radius*.24),(thick*1.5,radius*.12),(thick*2.6,radius*.12),(thick*2.6,0)], 24, GOLD)
    def obj(self, name, group, mats=None, at=(0,0,0)):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.v, [], self.f)
        for mat in (mats or MATS):
            mesh.materials.append(mat)
        mesh.polygons.foreach_set('material_index', self.m)
        mesh.polygons.foreach_set('use_smooth', self.s)
        mesh.update()
        o = bpy.data.objects.new(name, mesh)
        scene.collection.objects.link(o)
        o.location = at
        if LOOK and group in ('Architecture', 'Moving parts', 'Mechanism'):
            # chamfered edges catch the light (after the hard-surface guide in the Blender skills); hero models only
            bevel = o.modifiers.new('Edge bevel', 'BEVEL')
            bevel.width, bevel.segments, bevel.limit_method, bevel.angle_limit = .022, 2, 'ANGLE', math.radians(30)
            bevel.use_clamp_overlap = True
        return put(o, group)
```

## One scale and one origin for everything

Pick a landmark as the origin and one scale (here 1 unit = 5 m) and convert every longitude and latitude through the same function. Mixed scales are the commonest cause of a route that misses its building.

```python
LON, LAT, S, RELIEF = 79.1314, 10.78258, .2, 1.8
KX, KY = 111195*math.cos(math.radians(LAT)), 111195

def conv(lon, lat, z=0):
    return ((lon-LON)*KX*S, (lat-LAT)*KY*S, z)
```

## A route that follows real roads and draws itself

Dijkstra over the OpenStreetMap highway graph, restricted to its largest connected piece so the path cannot strand on an island of roads. The route is a curve whose `bevel_factor_end` is keyed from 0 to 1. After routing, push every point out of each landmark's footprint and re-check until no segment is inside one, or the line will run through a building.

```python
def road_route(p, q):
    """Shortest path along mapped roads between two model points; a straight line if the map has no path."""
    import heapq
    if not hasattr(road_route, 'adj'):
        adj = {}
        for e in LINES:
            if e.get('tags', {}).get('highway') and 'geometry' in e:
                g = e['geometry']
                for a, b in zip(g, g[1:]):
                    ka, kb = (round(a['lon'],7), round(a['lat'],7)), (round(b['lon'],7), round(b['lat'],7))
                    pa = ((a['lon']-LON)*KX*S, (a['lat']-LAT)*KY*S); pb = ((b['lon']-LON)*KX*S, (b['lat']-LAT)*KY*S)
                    d = math.hypot(pb[0]-pa[0], pb[1]-pa[1])
                    adj.setdefault(ka, [pa, []])[1].append((kb, d)); adj.setdefault(kb, [pb, []])[1].append((ka, d))
        seen, best = set(), []
        for k in adj:
            if k in seen:
                continue
            comp, todo = [], [k]; seen.add(k)
            while todo:
                n = todo.pop(); comp.append(n)
                for o, _ in adj[n][1]:
                    if o not in seen:
                        seen.add(o); todo.append(o)
            if len(comp) > len(best):
                best = comp
        road_route.adj, road_route.main = adj, best
    adj, main = road_route.adj, road_route.main
    if not main:
        return [p, q]
    near = lambda pt: min(main, key=lambda k: math.hypot(adj[k][0][0]-pt[0], adj[k][0][1]-pt[1]))
    a, b = near(p), near(q)
    dist, prev, heap = {a: 0}, {}, [(0, a)]
    while heap:
        d, n = heapq.heappop(heap)
        if n == b:
            break
        if d > dist.get(n, 1e18):
            continue
        for o, w in adj[n][1]:
            if d+w < dist.get(o, 1e18):
                dist[o] = d+w; prev[o] = n; heapq.heappush(heap, (d+w, o))
    if b not in dist:
        return [p, q]
    path = [b]
    while path[-1] != a:
        path.append(prev[path[-1]])
    return [p]+[adj[k][0] for k in reversed(path)]+[q]

def along(poly, u):
    """Point at fraction u of a polyline's length."""
    lens = [math.hypot(b[0]-a[0], b[1]-a[1]) for a, b in zip(poly, poly[1:])]
    want = max(0, min(1, u))*sum(lens)
    for (a, b), L in zip(zip(poly, poly[1:]), lens):
        if want <= L and L > 0:
            f = want/L
            return (a[0]+(b[0]-a[0])*f, a[1]+(b[1]-a[1])*f)
        want -= L
    return poly[-1]

def route_line(name, poly, f0, f1):
    """A glowing line along the route that draws itself between two frames."""
    curve = bpy.data.curves.new(name, 'CURVE')
    curve.dimensions = '3D'
    curve.bevel_depth = .15
    curve.bevel_resolution = 2
    spline = curve.splines.new('POLY')
    spline.points.add(len(poly)-1)
    for pt, (x, y) in zip(spline.points, poly):
        pt.co = (x, y, .17, 1)
    curve.materials.append(ROUTE)
    o = bpy.data.objects.new(name, curve)
    scene.collection.objects.link(o); put(o, 'Route')
    curve.bevel_factor_end = 0; curve.keyframe_insert('bevel_factor_end', frame=f0)
    curve.bevel_factor_end = 1; curve.keyframe_insert('bevel_factor_end', frame=f1)
    return o
```

## Lettering in its own scene

Text parented to a moving camera smears under motion blur and low samples, and coplanar transparent titles punch holes in each other. Put all lettering in a second scene with a fixed camera, no motion blur and a transparent film, then lay it over the picture in the compositor. Give every title its own depth and switch it off (scale 0) outside its window.

```python
title_scene = bpy.data.scenes.new('Titles')
title_scene.render.engine = 'CYCLES'
title_scene.render.resolution_x, title_scene.render.resolution_y = scene.render.resolution_x, scene.render.resolution_y
title_scene.render.resolution_percentage = 100
title_scene.render.film_transparent = True
title_scene.render.use_motion_blur = False
title_scene.cycles.samples = 96 if mode=='final' else 48
title_scene.cycles.use_denoising = False
title_scene.cycles.device = scene.cycles.device
title_scene.frame_start, title_scene.frame_end = 1, 1440
title_scene.world = bpy.data.worlds.new('Title world')
title_scene.world.use_nodes = True
title_scene.world.node_tree.nodes.get('Background').inputs[0].default_value = (.01,.012,.02,1)
title_cam = bpy.data.objects.new('Title camera', bpy.data.cameras.new('Title camera'))
title_cam.data.lens = 35
title_scene.collection.objects.link(title_cam)
title_scene.camera = title_cam
try:
    tree = bpy.data.node_groups.new('Finish', 'CompositorNodeTree')
    scene.compositing_node_group = tree
    layers = tree.nodes.new('CompositorNodeRLayers'); glare = tree.nodes.new('CompositorNodeGlare'); final = tree.nodes.new('NodeGroupOutput')
    words = tree.nodes.new('CompositorNodeRLayers'); words.scene = title_scene
    over = tree.nodes.new('CompositorNodeAlphaOver')
    tree.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    glare.inputs['Type'].default_value = 'Bloom'
    glare.inputs['Threshold'].default_value = 2.0
    glare.inputs['Strength'].default_value = .28
    glare.inputs['Size'].default_value = .45
    tree.links.new(layers.outputs[0], glare.inputs[0])
    colour = [i for i in over.inputs if i.type == 'RGBA']
    back = over.inputs.get('Background') or colour[0]
    front = over.inputs.get('Foreground') or colour[1]
    tree.links.new(glare.outputs[0], back); tree.links.new(words.outputs[0], front)
    tree.links.new(over.outputs[0], final.inputs[0])
    print('Finish: bloom and title overlay, inputs', [i.name for i in over.inputs])
except Exception as error:
    print('Finish skipped:', error)

def lin(h):
    def f(c):
        c /= 255
        return c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4
    return tuple(f(int(h[i:i+2],16)) for i in (1,3,5))
```

## Camera: per-frame positions, smoothed, with shake added afterwards

Write an eye and an aim point for every frame into two dictionaries, smooth both with a Gaussian, and aim the camera with a TRACK_TO constraint at an empty (Euler angles flip and lose the subject). Smoothing removes anything sharp, so an impact shake has to be added after it.

```python
    def smooth_path(path, sigma):
        frames = sorted(path)
        w = [math.exp(-.5*(k/sigma)**2) for k in range(-3*sigma, 3*sigma+1)]
        out = {}
        for f in frames:
            acc, tot = [0,0,0], 0
            for k, wk in zip(range(-3*sigma, 3*sigma+1), w):
                g = path[min(frames[-1], max(frames[0], f+k))]
                acc = [acc[d]+g[d]*wk for d in range(3)]; tot += wk
            out[f] = tuple(v/tot for v in acc)
        return out
    eyes, aims = smooth_path(eyes, 7), smooth_path(aims, 7)
    for f, d in shake.items():                         # the shock of the hit, added after smoothing so it stays sharp
        eyes[f] = tuple(eyes[f][k]+d[k] for k in range(3))
        aims[f] = tuple(aims[f][k]+d[k]*.4-d[(k+1)%3]*.6 for k in range(3))
```

## Gears that really mesh

Pitch circles must touch (centre distance = sum of pitch radii), the tooth pitch must be equal (same module), and the speeds are in the ratio of the tooth counts with opposite signs. That is not enough: each gear must also show a gap exactly where its partner shows a tooth. A ring gear with teeth every 7.5 degrees does not have a tooth pointing at a pinion placed at 70 degrees, so the pinion needs this phase correction.

```python
        o = s.obj(f'Drive gear {n+1}', 'Mechanism', at=(VX+9.3*math.cos(a),9.3*math.sin(a),TOP+.04))
        # Mesh: the gear shows a gap to the ring gear exactly where the ring gear's nearest tooth is. The ring's teeth
        # sit every 7.5 degrees, so most drive positions fall between two teeth and need this phase correction.
        step = math.tau/48
        o.rotation_euler.z = a+math.pi-math.pi/14-(round(a/step)*step-a)*48/14
```

## A rigged, animated asset on an NLA strip

Import the glTF, drop anything stray that ships in the file, and drive the animation with the NLA strip the importer made: `repeat` loops a cycle, and `extrapolation = 'HOLD'` freezes the last pose (here the stretched flight pose) for a leap. Set `frame_start` so the pose you want falls on the frame you want. In Blender 5 an action holds one slot per animated object; clear `animation_data.action` on every object so only the NLA drives them.

```python
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(Path('data/tiger/scene.gltf').resolve()))
    fresh = [o for o in bpy.data.objects if o not in before]
    for o in [o for o in fresh if o.type == 'MESH' and len(o.data.vertices) < 100]:
        fresh.remove(o); bpy.data.objects.remove(o)        # a stray sphere that ships in the file
    for o in fresh:
        put(o, 'Moving parts')
    root = empty('Tiger')                  # on the ground under the body centre
    tilt = empty('Tiger tilt', root); tilt.location = (0, 0, CZ)
    squash = empty('Tiger squash', tilt)
    top = next(o for o in fresh if o.parent is None)
    top.parent = squash; top.location = (-CX, 0, -CZ); top.scale = tuple(v*K for v in top.scale)
    for o in fresh:
        if not o.animation_data:
            continue
        o.animation_data.action = None
        for track in o.animation_data.nla_tracks:
            track.mute = track.name != 'Run'
            if track.name == 'Run':
                strip = track.strips[0]
                span = strip.action_frame_end-strip.action_frame_start
                strip.frame_start = TAKEOFF-9.2-5*span      # so the stretched flight pose falls on the take-off frame
                strip.scale = 1
                strip.repeat = (TAKEOFF-strip.frame_start)/span
                strip.extrapolation = 'HOLD'             # the stretched flight pose holds through the leap
                print('Tiger run strip', o.name, strip.frame_start, strip.frame_end, strip.action_frame_start, strip.action_frame_end)
```

## A master render that can resume

A 1080p master takes many hours and the kit's runner deletes its temporary frames if anything fails. Keep finished frames in the output folder, keyed by a hash of every input, and hard-link them back on a restart. Hard links cost no extra disk.

```python
kept = None
if mode == 'final' and not only:
    # A master takes many hours. Finished frames are kept under output/ (outside the project's inputs), keyed by this
    # script, the data files and the sample count, so an interrupted master restarts where it stopped.
    import hashlib, shutil
    mark = hashlib.sha256(Path(__file__).read_bytes())
    for item in [Path('city.json'), Path('mix.wav')]+sorted(Path('data').rglob('*')):
        if item.is_file():
            mark.update(f'{item.as_posix()}:{item.stat().st_size}'.encode())
    mark.update(str(FINAL_SAMPLES).encode())
    kept = Path('output')/f'master-frames-{mark.hexdigest()[:12]}'
    kept.mkdir(parents=True, exist_ok=True)
    print('Master frames kept in', kept, 'already there:', len(list(kept.glob('*.png'))))
for frame in (only or range(int(first),int(last)+1)):
    target = folder/f'{frame:04d}.png'
    if kept and (kept/target.name).is_file() and (kept/target.name).stat().st_size > 20000:
        try:
            os.link(kept/target.name, target)
        except OSError:
            shutil.copyfile(kept/target.name, target)
        continue
    scene.frame_set(frame)
    scene.render.filepath = str(target)
    bpy.ops.render.render(write_still=True)
    if kept:
        try:
            os.link(target, kept/target.name)
        except OSError:
            part = kept/(target.name+'.part')
            shutil.copyfile(target, part); part.replace(kept/target.name)
```
