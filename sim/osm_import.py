"""Convert raw OpenStreetMap data of Yala Block 1 into the simulation's road network.

Input : data/yala_block1_osm.json (Overpass API export, relation 18221780 + contents)
        data/yala_coast_osm.json   (coastline near Block 1)
Output: data/yala_network.json

Map data (c) OpenStreetMap contributors, ODbL 1.0. https://www.openstreetmap.org/copyright
"""
import json
import math
import pathlib
from collections import defaultdict

DATA = pathlib.Path(__file__).parent / "data"
DRIVABLE = {"track", "unclassified", "service", "tertiary", "secondary"}
MIN_SPUR = 120          # drop dead-end stubs shorter than this (m)

raw = json.loads((DATA / "yala_block1_osm.json").read_text(encoding="utf-8"))
els = raw["elements"]
boundary = next(e for e in els if e["type"] == "relation" and e["id"] == 18221780)
b = boundary["bounds"]
LAT0, LON0 = (b["minlat"] + b["maxlat"]) / 2, (b["minlon"] + b["maxlon"]) / 2
KX = 111320 * math.cos(math.radians(LAT0))
KY = 110540


def xy(lat, lon):
    return round((lon - LON0) * KX, 1), round((LAT0 - lat) * KY, 1)


def inside(pt, poly):
    x, y = pt
    c = False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


# ---------------------------------------------------------------- boundary rings
def stitch(members):
    """Join outer way pieces of a multipolygon into closed rings."""
    pieces = [[(p["lat"], p["lon"]) for p in m["geometry"]] for m in members
              if m.get("role") == "outer" and m.get("geometry")]
    rings = []
    while pieces:
        ring = pieces.pop(0)
        changed = True
        while ring[0] != ring[-1] and changed:
            changed = False
            for i, p in enumerate(pieces):
                if p[0] == ring[-1]:
                    ring += p[1:]
                elif p[-1] == ring[-1]:
                    ring += p[::-1][1:]
                elif p[-1] == ring[0]:
                    ring = p + ring[1:]
                elif p[0] == ring[0]:
                    ring = p[::-1] + ring[1:]
                else:
                    continue
                pieces.pop(i)
                changed = True
                break
        rings.append([xy(*p) for p in ring])
    return rings


boundary_rings = stitch(boundary["members"])
main_ring = max(boundary_rings, key=len)

# ---------------------------------------------------------------- road graph
ways = [e for e in els if e["type"] == "way" and e.get("tags", {}).get("highway") in DRIVABLE]
coord = {}
use = defaultdict(int)
for w in ways:
    for nid, g in zip(w["nodes"], w["geometry"]):
        coord[nid] = xy(g["lat"], g["lon"])
    for i, nid in enumerate(w["nodes"]):
        use[nid] += 1 if 0 < i < len(w["nodes"]) - 1 else 1
        if i in (0, len(w["nodes"]) - 1):
            use[nid] += 1          # way ends are always graph vertices

vertices = {n for n, c in use.items() if c >= 2}
segments = []                     # (n_from, n_to, [node ids], name)
for w in ways:
    ids = w["nodes"]
    start = 0
    for i in range(1, len(ids)):
        if ids[i] in vertices:
            if i > start:
                segments.append((ids[start], ids[i], ids[start:i + 1], w["tags"].get("name", "")))
            start = i


def seg_len(ids):
    return sum(math.dist(coord[a], coord[b]) for a, b in zip(ids, ids[1:]))


# keep the connected component that contains the Palatupana entrance
adj = defaultdict(set)
for a, z, ids, _ in segments:
    adj[a].add(z)
    adj[z].add(a)
named = {e["id"]: e["tags"]["name"] for e in els if e["type"] == "node" and "name" in e.get("tags", {})}
named_xy = {e["tags"]["name"]: xy(e["lat"], e["lon"]) for e in els
            if e["type"] == "node" and "name" in e.get("tags", {})}
gate_xy = named_xy["Palatupana Entrance"]
start = min(coord, key=lambda n: math.dist(coord[n], gate_xy) if n in adj else 1e18)
seen, stack = {start}, [start]
while stack:
    u = stack.pop()
    for v in adj[u]:
        if v not in seen:
            seen.add(v)
            stack.append(v)
segments = [s for s in segments if s[0] in seen and s[1] in seen and s[0] != s[1]]

# prune short dead-end spurs repeatedly (keep the gate)
while True:
    deg = defaultdict(int)
    for a, z, *_ in segments:
        deg[a] += 1
        deg[z] += 1
    drop = [s for s in segments if seg_len(s[2]) < MIN_SPUR and
            ((deg[s[0]] == 1 and s[0] != start) or (deg[s[1]] == 1 and s[1] != start))]
    if not drop:
        break
    segments = [s for s in segments if s not in drop]

# merge chains through degree-2 vertices so edges run junction to junction
def merge(segments):
    while True:
        deg = defaultdict(list)
        for i, (a, z, *_r) in enumerate(segments):
            deg[a].append(i)
            deg[z].append(i)
        mid = next((n for n, l in deg.items() if len(l) == 2 and n != start
                    and len(set(l)) == 2), None)
        if mid is None:
            return segments
        i, j = deg[mid]
        s1, s2 = segments[i], segments[j]
        ids1 = s1[2] if s1[1] == mid else s1[2][::-1]
        ids2 = s2[2] if s2[0] == mid else s2[2][::-1]
        new = (ids1[0], ids2[-1], ids1 + ids2[1:], s1[3] or s2[3])
        segments = [s for k, s in enumerate(segments) if k not in (i, j)] + [new]


segments = merge(segments)

junctions = sorted({s[0] for s in segments} | {s[1] for s in segments})
jindex = {n: i for i, n in enumerate(junctions)}


def junction_name(n):
    if n in named:
        return named[n]
    p = coord[n]
    best = min(named_xy.items(), key=lambda kv: math.dist(kv[1], p))
    return best[0] if math.dist(best[1], p) < 180 else ""


nodes = [{"id": i, "x": coord[n][0], "y": coord[n][1], "name": junction_name(n),
          "gate": n == start} for n, i in jindex.items()]
edges = []
for a, z, ids, name in segments:
    pts = [coord[n] for n in ids]
    edges.append({"a": jindex[a], "b": jindex[z], "pts": pts, "name": name,
                  "length": round(seg_len(ids), 1)})

# ---------------------------------------------------------------- landscape
def poly_of_way(w):
    return [xy(g["lat"], g["lon"]) for g in w["geometry"]]


water, rocks = [], []
for e in els:
    t = e.get("tags", {})
    if e["type"] == "way" and (t.get("natural") == "water" or "water" in t):
        water.append({"name": t.get("name", ""), "poly": poly_of_way(e)})
    elif e["type"] == "relation" and t.get("natural") == "water":
        for ring in stitch(e["members"]):
            if len(ring) > 3:
                water.append({"name": t.get("name", ""), "poly": ring})
    elif e["type"] == "way" and t.get("natural") == "bare_rock":
        rocks.append(poly_of_way(e))

places = [{"name": k, "x": v[0], "y": v[1]} for k, v in named_xy.items()
          if inside(v, main_ring)]

coast = []
cf = DATA / "yala_coast_osm.json"
if cf.exists():
    for e in json.loads(cf.read_text(encoding="utf-8"))["elements"]:
        if e["type"] == "way":
            coast.append(poly_of_way(e))

out = {
    "source": "OpenStreetMap contributors (ODbL), Overpass API, relation 18221780 "
              "'Yala National Park - Block 1'",
    "origin": {"lat": LAT0, "lon": LON0},
    "boundary": boundary_rings, "nodes": nodes, "edges": edges,
    "water": water, "rocks": rocks, "places": places, "coast": coast,
}
(DATA / "yala_network.json").write_text(json.dumps(out), encoding="utf-8")
total = sum(e["length"] for e in edges) / 1000
print(f"junctions={len(nodes)} roads={len(edges)} total={total:.1f} km "
      f"water={len(water)} rocks={len(rocks)} places={len(places)} coast={len(coast)}")
print("gate:", [n for n in nodes if n["gate"]])
print("named junctions:", sorted({n["name"] for n in nodes if n["name"]}))
