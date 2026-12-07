"""Road network of Yala National Park Block 1, loaded from OpenStreetMap.

data/yala_network.json is produced by osm_import.py from an Overpass API export
(relation 18221780). Map data (c) OpenStreetMap contributors, ODbL 1.0.

Coordinates are metres: x to the east, y to the south, origin at the centre of Block 1.
"""
import bisect
import heapq
import json
import math
import pathlib
import random

ROAD_HALF = 3.6            # 7.2 m dirt track: two jeeps can just pass each other

NET = json.loads((pathlib.Path(__file__).parent / "data" / "yala_network.json")
                 .read_text(encoding="utf-8"))
NODES = {n["id"]: (n["name"], n["x"], n["y"]) for n in NET["nodes"]}
GATE = next(n["id"] for n in NET["nodes"] if n["gate"])


class Edge:
    def __init__(self, idx, a, b, pts, name):
        self.idx, self.a, self.b, self.name = idx, a, b, name
        self.pts = [tuple(pts[0])]
        for p in pts[1:]:
            if math.dist(p, self.pts[-1]) > 0.3:
                self.pts.append(tuple(p))
        if len(self.pts) == 1:
            self.pts.append((self.pts[0][0] + 0.5, self.pts[0][1]))
        self.cum = [0.0]
        for p, q in zip(self.pts, self.pts[1:]):
            self.cum.append(self.cum[-1] + math.dist(p, q))
        self.length = self.cum[-1]

    def end_node(self, direction):
        return self.b if direction == 1 else self.a

    def start_node(self, direction):
        return self.a if direction == 1 else self.b

    def pose(self, s, d=0.0):
        """Point at arc length s from a, shifted d metres to the LEFT of a->b.
        Returns x, y and the heading of a->b."""
        s = min(max(s, 0.0), self.length)
        i = min(max(bisect.bisect_right(self.cum, s) - 1, 0), len(self.pts) - 2)
        (px, py), (qx, qy) = self.pts[i], self.pts[i + 1]
        seg = self.cum[i + 1] - self.cum[i] or 1e-9
        f = (s - self.cum[i]) / seg
        tx, ty = (qx - px) / seg, (qy - py) / seg
        lx, ly = ty, -tx                    # left normal (y axis points south)
        return px + (qx - px) * f + lx * d, py + (qy - py) * f + ly * d, math.atan2(ty, tx)


EDGES = [Edge(i, e["a"], e["b"], e["pts"], e["name"]) for i, e in enumerate(NET["edges"])
         if e["a"] != e["b"]]
for i, e in enumerate(EDGES):
    e.idx = i

# between two junctions keep the shortest road for routing
EDGE_BETWEEN = {}
for e in EDGES:
    for key, d in (((e.a, e.b), 1), ((e.b, e.a), -1)):
        if key not in EDGE_BETWEEN or EDGES[EDGE_BETWEEN[key][0]].length > e.length:
            EDGE_BETWEEN[key] = (e.idx, d)
ADJ = {n: [] for n in NODES}
for (u, v), (idx, _) in EDGE_BETWEEN.items():
    ADJ[u].append((v, EDGES[idx].length))


def dijkstra(src):
    best, prev, pq = {src: 0.0}, {}, [(0.0, src)]
    while pq:
        d, u = heapq.heappop(pq)
        if d > best[u]:
            continue
        for v, w in ADJ[u]:
            if d + w < best.get(v, 1e18):
                best[v], prev[v] = d + w, u
                heapq.heappush(pq, (d + w, v))
    return best, prev


ALL_PAIRS = {n: dijkstra(n) for n in NODES}


def node_route(src, dst):
    """Route between junctions as a list of (edge_idx, direction)."""
    _, prev = ALL_PAIRS[src]
    nodes, cur = [dst], dst
    while cur != src:
        cur = prev[cur]
        nodes.append(cur)
    nodes.reverse()
    return [EDGE_BETWEEN[(u, v)] for u, v in zip(nodes, nodes[1:])]


def node_dist(src, dst):
    return ALL_PAIRS[src][0].get(dst, 1e9)


def nearest_point_on_edge(e, x, y):
    """(s, distance) of the closest road point to (x, y)."""
    best = (0.0, 1e18)
    for i, (p, q) in enumerate(zip(e.pts, e.pts[1:])):
        vx, vy = q[0] - p[0], q[1] - p[1]
        L2 = vx * vx + vy * vy or 1e-9
        t = max(0.0, min(1.0, ((x - p[0]) * vx + (y - p[1]) * vy) / L2))
        cx, cy = p[0] + vx * t, p[1] + vy * t
        d = math.hypot(x - cx, y - cy)
        if d < best[1]:
            best = (e.cum[i] + t * math.sqrt(L2), d)
    return best


# --------------------------------------------------------------- habitats
# Places beside real roads, derived from the real landscape:
#   leopards rest on rock outcrops, elephants and bears stay near water / scrub.
def _centroid(poly):
    return sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly)


def _habitats():
    rng = random.Random(42)
    out = []
    feats = [("rock", _centroid(r)) for r in NET["rocks"] if len(r) > 2]
    feats += [("water", _centroid(w["poly"])) for w in NET["water"] if len(w["poly"]) > 2]
    rng.shuffle(feats)
    used = []
    for kind, (fx, fy) in feats:
        best = None
        for e in EDGES:
            if e.length < 120:
                continue
            s, d = nearest_point_on_edge(e, fx, fy)
            if 25 < s < e.length - 25 and d < 160 and (best is None or d < best[2]):
                best = (e, s, d)
        if not best:
            continue
        e, s, d = best
        x, y, _ = e.pose(s)
        if any(math.dist((x, y), u) < 400 for u in used):
            continue
        # which side of the road the feature is on
        lx, ly, _ = e.pose(s, 1.0)
        side = 1 if math.dist((lx, ly), (fx, fy)) < math.dist((x, y), (fx, fy)) else -1
        used.append((x, y))
        near = min(NET["places"], key=lambda p: math.dist((p["x"], p["y"]), (x, y)))
        out.append({"edge": e.idx, "s": round(s, 1), "side": side, "kind": kind,
                    "place": f"near {near['name']}"})
    return out


HABITATS = _habitats()
# most safari traffic and the densest leopard population are in the core of Block 1,
# the area reachable within ~9 km of the Palatupana entrance
CORE = {n for n in NODES if node_dist(GATE, n) < 9000}
HABITATS = [h for h in HABITATS
            if node_dist(GATE, EDGES[h["edge"]].a) < 9000] or HABITATS
