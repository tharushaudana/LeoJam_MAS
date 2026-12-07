"""Entry point: embedded XMPP server + SPADE agents + 3D web dashboard.

    python app.py                 -> open http://localhost:8765
    python app.py --headless      -> runs all three modes and prints the KPI comparison
"""
import argparse
import asyncio
import json
import pathlib

import spade
from aiohttp import web

from agents import DOMAIN, AnimalAgent, JeepAgent, RangerControlAgent
from geometry import EDGES, NET, NODES
from world import DT, World

PASSWORD = "yala-pass"
STATIC = pathlib.Path(__file__).parent / "static"
FRAME = 0.05                         # real seconds between physics frames


class Simulation:
    def __init__(self):
        self.world = World()
        self.jeep_agents = {}
        self.paused = False

    async def ensure_jeeps(self, n):
        """Agents can join at any time (open, loosely coupled MAS)."""
        for i in range(1, n + 1):
            name = f"jeep{i:02d}"
            if name not in self.jeep_agents:
                ag = JeepAgent(f"{name}@{DOMAIN}", PASSWORD, self.world)
                await ag.start()
                self.jeep_agents[name] = ag

    async def start(self, n_jeeps):
        await RangerControlAgent(f"ranger@{DOMAIN}", PASSWORD, self.world).start()
        for name in self.world.animals:
            await AnimalAgent(f"{name.lower()}@{DOMAIN}", PASSWORD, self.world, name).start()
        await self.ensure_jeeps(n_jeeps)

    async def reset(self, mode, n_jeeps, seed=None):
        await self.ensure_jeeps(n_jeeps)
        scale = self.world.time_scale
        self.world.reset(mode, n_jeeps, seed)
        self.world.time_scale = scale

    async def clock(self):
        carry = 0.0
        while True:
            await asyncio.sleep(FRAME)
            if self.paused:
                continue
            carry += FRAME * self.world.time_scale
            steps = 0
            while carry >= DT and steps < 400:
                self.world.step(DT)
                carry -= DT
                steps += 1
            carry = min(carry, DT * 4)

    def trigger_call(self, animal=None):
        """Scenario: make a leopard visible next to the nearest roaming jeep's route."""
        w = self.world
        cand = [a for a in w.animals.values() if a.species == "leopard"]
        a = next((x for x in cand if x.name == animal), None) or \
            min(cand, key=lambda x: (x.visible, x.appear_t))
        if not a.visible:
            a.state, a.known, a.stress, a.hidden_until, a.appear_t = "VISIBLE", False, 0.0, 0, 0
            a.fx = a.fy = 0.0
            a.off = a.rest_off
            w.update_pose(a)
        a.known = False
        roaming = [j for j in w.active_jeeps() if j.state == "ROAM"] or w.active_jeeps()
        if roaming:
            j = min(roaming, key=lambda j: (j.x - a.x) ** 2 + (j.y - a.y) ** 2)
            j.force_spot = a.name              # this driver gets the first phone call
            w.beam(a.name, [j.name], "phone")  # tracker beside the animal phones the driver
            w.log("tracker", j.name, "inform", f"{a.species} {w.place(a)}")
            w.event("call", f"Tracker phones {j.name}: {a.species} {w.place(a)}")
        else:
            w.event("scenario", f"{a.name} appears {w.place(a)}")
        return a.name


def sea_polygon():
    """Chain the OSM coastline ways (land on the left) and close the polygon over the sea."""
    ways = [list(map(tuple, w)) for w in NET["coast"] if len(w) > 1]
    starts = {w[0]: w for w in ways}
    ends = {w[-1] for w in ways}
    head = next((w for w in ways if w[0] not in ends), None)
    if head is None:
        return []
    line, cur = list(head), head
    while cur[-1] in starts and len(line) < 100000:
        cur = starts.pop(cur[-1])
        if cur is head:
            break
        line += cur[1:]
    far = 30000
    (x0, y0), (x1, y1) = line[0], line[-1]
    return [[round(x), round(y)] for x, y in line + [(far, y1), (far, far), (x0, far)]]


def static_payload():
    return {
        "edges": [[[round(x), round(y)] for x, y in e.pts[::2] + [e.pts[-1]]] for e in EDGES],
        "nodes": [{"x": v[1], "y": v[2], "name": v[0]} for v in NODES.values()],
        "water": [w["poly"] for w in NET["water"]],
        "rocks": NET["rocks"], "boundary": NET["boundary"], "sea": sea_polygon(),
        "places": NET["places"], "source": NET["source"],
    }


def make_app(sim):
    app = web.Application()
    static_json = json.dumps(static_payload())

    async def index(_):
        return web.FileResponse(STATIC / "index.html")

    async def static_data(_):
        return web.Response(text=static_json, content_type="application/json")

    async def state(_):
        return web.json_response(sim.world.snapshot())

    async def reset(req):
        q = req.query
        seed = int(q["seed"]) if q.get("seed") else None
        await sim.reset(q.get("mode", "free"), int(q.get("jeeps", 20)), seed)
        return web.json_response({"ok": True})

    async def speed(req):
        sim.world.time_scale = float(req.query.get("x", 30))
        sim.paused = req.query.get("pause") == "1"
        return web.json_response({"ok": True})

    async def call(req):
        return web.json_response({"animal": sim.trigger_call(req.query.get("animal"))})

    app.router.add_get("/", index)
    app.router.add_get("/api/static", static_data)
    app.router.add_get("/api/state", state)
    app.router.add_post("/api/reset", reset)
    app.router.add_post("/api/speed", speed)
    app.router.add_post("/api/call", call)
    app.router.add_static("/static", STATIC)
    return app


async def main(args):
    sim = Simulation()
    await sim.start(args.jeeps)
    if args.headless:
        sim.world.time_scale = args.scale
        clock = asyncio.create_task(sim.clock())
        modes = args.modes.split(",")
        for mode in modes:
            await sim.reset(mode, args.jeeps, seed=args.seed)
            while sim.world.running:
                await asyncio.sleep(0.5)
        clock.cancel()
        r = sim.world.results
        names = {"free": "free-for-all", "coord": "centralised", "peer": "decentralised"}
        print(f"{'KPI':<20}" + "".join(f"{names[m]:>15}" for m in modes))
        for k in r[modes[0]]:
            print(f"{k:<20}" + "".join(f"{r[m][k]:>15}" for m in modes))
        return

    await sim.reset("free", args.jeeps, seed=args.seed)
    runner = web.AppRunner(make_app(sim))
    await runner.setup()
    await web.TCPSite(runner, "localhost", args.port).start()
    print(f"Yala MAS running -> http://localhost:{args.port}")
    await sim.clock()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--headless", action="store_true")
    p.add_argument("--jeeps", type=int, default=40)
    p.add_argument("--seed", type=int, default=5)
    p.add_argument("--scale", type=float, default=120)
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--modes", default="free,coord,peer", help="modes to run headless")
    spade.run(main(p.parse_args()), embedded_xmpp_server=True)
