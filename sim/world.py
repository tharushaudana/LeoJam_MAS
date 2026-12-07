"""Physical environment of the Yala MAS: road-bound vehicle physics and animals.

The world only integrates physics and keeps records. Every decision (where to
go, where to park, when to leave, when to flee) is taken by an agent.

Vehicle model
  * A jeep is always ON a road: (edge, direction, arc length s, lateral offset q).
    q is measured to the jeep's own left; 0 = middle of the track.
  * Longitudinal motion: Intelligent Driver Model (accelerate, brake, keep a safe gap).
  * Sri Lankan traffic keeps LEFT. When two jeeps meet on the 7.2 m track both pull
    left and slow down. If parked jeeps leave less than two free lanes, the jeep
    further from the narrow point gives way and waits before it.
  * A jeep cannot move sideways while standing still, cannot pass through another
    jeep or an animal on the road, and needs a three-point turn (blocking the track)
    to turn around.
"""
import math
import random
from dataclasses import dataclass, field

from geometry import EDGE_BETWEEN, EDGES, GATE, HABITATS, NODES, ROAD_HALF, node_dist, node_route

SESSION = 3 * 3600            # 06:00 -> 09:00
DT = 0.5                      # physics step (s)

V_LIMIT = 6.9                 # 25 km/h park speed limit
V_RACE = 11.1                 # 40 km/h when racing to a radio call
V_PASS = 2.8                  # creeping past another vehicle
A_MAX, B_COMF = 1.3, 2.2      # IDM acceleration / comfortable braking
S0, T_HEAD = 2.5, 1.4         # IDM standstill gap / time headway
JEEP_L, JEEP_W = 4.5, 1.9
SH = 2.45                     # lateral position when pulled to the shoulder
CLEAR = JEEP_W + 0.35         # lateral distance needed to be side by side
UTURN_TIME = 22.0             # three-point turn on a dirt track
VIEW_RADIUS = 70.0
LOOK = 160.0                  # how far ahead a driver looks (m)

SPECIES = {
    # comfortable: jeeps it tolerates calmly (= Ranger's slot capacity)
    # road behaviour: walk out onto the road when appearing (road_first seconds), later step
    # onto it with chance road_p per decision (road_stay seconds), but only when no jeep is
    # within 35 m. Drivers stop about road_gap / 2 m away; a shy animal leaves the road if a
    # jeep still gets closer than `shy` m (elephants hold their ground).
    "leopard": {"comfortable": 3, "flee_at": 14.0, "gain": 0.3, "habitat": "rock", "rest": 14,
                "road_first": (150, 330), "road_p": 0.015, "road_stay": (60, 200), "road_gap": 40.0, "shy": 15.0, "keep": 25.0},
    "elephant": {"comfortable": 5, "flee_at": 18.0, "gain": 0.25, "habitat": "water", "rest": 12,
                 "road_first": (420, 840), "road_p": 0.03, "road_stay": (300, 600), "road_gap": 50.0, "shy": 0.0, "keep": 30.0},
    "sloth bear": {"comfortable": 2, "flee_at": 10.0, "gain": 0.35, "habitat": "water", "rest": 14,
                   "road_first": (90, 240), "road_p": 0.008, "road_stay": (45, 120), "road_gap": 34.0, "shy": 15.0, "keep": 25.0},
}
ANIMAL_SETUP = [("leopard_L1", "leopard", 600), ("leopard_L2", "leopard", 2400),
                ("leopard_L3", "leopard", 4800), ("elephant_E1", "elephant", 1500),
                ("elephant_E2", "elephant", 3600), ("bear_B1", "sloth bear", 6000)]


RANGER_POS = NODES[GATE][1:]      # Ranger Control sits at the Palatupana park office


def idm(v, v0, gap, dv):
    s_star = S0 + max(0.0, v * T_HEAD + v * dv / (2 * math.sqrt(A_MAX * B_COMF)))
    return A_MAX * (1 - (v / v0) ** 4 - (s_star / max(gap, 0.05)) ** 2)


# ------------------------------------------------------------------ bodies
@dataclass
class Jeep:
    name: str
    enter_t: float
    edge: int = 0
    dir: int = 1
    s: float = 0.0
    q: float = 0.0
    v: float = 0.0
    route: list = field(default_factory=list)
    state: str = "OUTSIDE"        # OUTSIDE ROAM GOING VIEWING DONE
    target: str | None = None
    spot: dict | None = None
    stop: tuple | None = None     # (edge, s, d) where to stop
    parked: bool = False
    arrived: bool = False         # event flag for the agent
    pending_uturn: bool = False
    uturn: float = 0.0
    speeding: bool = False
    slot: float = 0.0             # viewing time (s)
    view_until: float = 0.0
    watch: dict = field(default_factory=dict)   # animal -> seconds watched
    seen: set = field(default_factory=set)
    stuck: float = 0.0
    replan: bool = False
    cascade: str | None = None
    force_spot: str | None = None     # scenario: a tracker phones this driver
    ut_wait: float = 0.0
    reverse_t: float = 0.0
    tilt: float = 0.0             # parked at an angle (free-for-all packing)
    squeeze_t: float = 0.0       # squeezing past an oncoming queue on the verge
    prog: tuple = (0.0, 0.0, 0.0)  # (x, y, t) last place where the jeep made progress
    x: float = 0.0
    y: float = 0.0
    yaw: float = 0.0

    @property
    def d(self):                  # lateral offset in the edge frame
        return self.q * self.dir

    @property
    def on_road(self):
        return self.state in ("ROAM", "GOING", "VIEWING")


@dataclass
class Animal:
    name: str
    species: str
    appear_t: float
    hab: int = 0
    edge: int = 0
    s: float = 0.0
    side: int = 1
    off: float = 18.0             # lateral offset from the road centre (edge frame)
    state: str = "HIDDEN"         # HIDDEN VISIBLE FLEEING ONROAD
    stress: float = 0.0
    known: bool = False
    hidden_until: float = 0.0
    flee_t: float = 0.0
    fx: float = 0.0
    fy: float = 0.0
    x: float = 0.0
    y: float = 0.0
    yaw: float = 0.0
    spots: list = field(default_factory=list)
    cascade: str | None = None
    next_hab: int | None = None
    road_until: float = 0.0       # elephants: stays on the road until this time

    @property
    def visible(self):
        return self.state in ("VISIBLE", "ONROAD")

    @property
    def rest_off(self):
        return self.side * (ROAD_HALF + SPECIES[self.species]["rest"])


# ------------------------------------------------------------------ world
class World:
    def __init__(self):
        self.results, self.epoch = {}, 0
        self.time_scale = 30.0
        # the only road that leaves Palatupana Entrance into the park
        self.gate_edge, self.gate_dir = next(v for k, v in EDGE_BETWEEN.items() if k[0] == GATE)
        self.reset("free", 40, seed=7)

    # ............................................................ setup
    def reset(self, mode, n_jeeps, seed=None):
        self.epoch += 1
        self.mode = mode
        self.rng = random.Random(seed if seed is not None else random.randrange(10**6))
        self.t, self.running = 0.0, True
        self.jeeps = {}
        for i in range(n_jeeps):
            name = f"jeep{i + 1:02d}"
            self.jeeps[name] = Jeep(name=name, enter_t=i * 45.0)
        habs = list(range(len(HABITATS)))
        self.rng.shuffle(habs)
        self.animals = {}
        for name, sp, t0 in ANIMAL_SETUP:
            a = Animal(name, sp, appear_t=t0)
            want = SPECIES[sp]["habitat"]
            hab = next(h for h in habs if HABITATS[h]["kind"] == want)
            habs.remove(hab)
            self.place_animal(a, hab)
            self.animals[name] = a
        self.messages, self.instructions, self.blackboard = [], [], {}
        self.events = []          # timeline of notable events
        self.beams = []           # message passing for the 3D view (ids keep growing)
        self.beam_seq = getattr(self, "beam_seq", 0)
        self.cascades = {}        # butterfly-effect chains, one per first report
        self.crowded_flag, self.jam_t = {}, {}
        self.kpi = {"peak_crowd": 0, "flee_events": 0, "crowded_s": 0.0,
                    "speeding_trips": 0, "wasted_trips": 0, "jam_s": 0.0,
                    "blocked_s": 0.0, "messages": 0, "views": 0, "uturns": 0}

    def place_animal(self, a, hab):
        h = HABITATS[hab]
        a.hab, a.edge, a.s, a.side = hab, h["edge"], h["s"], h["side"]
        a.off, a.fx, a.fy = a.rest_off, 0.0, 0.0
        e = EDGES[a.edge]
        a.spots = []
        # cooperative modes follow the park rule (keep well back, one neat line); in the
        # free-for-all drivers pack in closer and tighter, filling every lane
        free = self.mode == "free"
        keep = SPECIES[a.species]["keep"] * (0.55 if free else 1.0)
        step = 5.5 if free else 7.0
        for k in (0, 1, -1, 2, -2, 3, -3, 4, -4, 5, -5, 6, -6, 7, -7, 8, -8, 9, -9, 10, -10, 11, -11):
            s = a.s + step * k
            if 6 < s < e.length - 6:
                for sid, side, d in (("A", "animal", a.side * SH), ("B", "far", -a.side * SH),
                                     ("C", "centre", 0.0)):
                    gap = math.hypot(step * k, a.rest_off - d)
                    if gap < keep or gap > VIEW_RADIUS - 5:   # not too close, still in view
                        continue
                    a.spots.append({"id": f"{sid}{k:+d}", "edge": a.edge, "s": s, "d": d,
                                    "side": side, "taken": None})
        self.update_pose(a)

    # ............................................................ helpers
    def log(self, sender, receiver, performative, text):
        self.kpi["messages"] += 1
        self.messages.append({"t": self.clock(), "from": sender, "to": receiver,
                              "perf": performative, "text": text})
        del self.messages[:-300]

    def beam(self, sender, receivers, performative):
        """Record a message for the 3D view (sender/receivers are agent names)."""
        self.beam_seq += 1
        self.beams.append({"id": self.beam_seq, "t": self.t, "from": sender,
                           "to": receivers, "perf": performative})
        del self.beams[:-400]

    def event(self, kind, text, cascade=None):
        self.events.append({"t": self.clock(), "kind": kind, "text": text, "cid": cascade})
        del self.events[:-200]

    def open_cascade(self, origin, animal, kind):
        cid = f"C{len(self.cascades) + 1}"
        self.cascades[cid] = {"id": cid, "kind": kind, "origin": origin, "animal": animal.name,
                              "species": animal.species, "place": self.place(animal),
                              "t": self.clock(), "responders": [], "speeding": 0,
                              "peak_crowd": 0, "fled": None, "wasted": 0, "jam_s": 0.0,
                              "calls": 0}
        animal.cascade = cid
        return cid

    def clock(self, t=None):
        t = self.t if t is None else t
        m = int(t // 60)
        return f"{6 + m // 60:02d}:{m % 60:02d}"

    def place(self, a):
        return HABITATS[a.hab]["place"]

    def update_pose(self, a):
        x, y, yaw = EDGES[a.edge].pose(a.s, a.off)
        a.x, a.y = x + a.fx, y + a.fy
        a.yaw = yaw + (math.pi / 2 if a.state == "ONROAD" else 0)

    def quiet_habitat(self, a):
        """The free habitat of the animal's kind with the fewest jeeps around it."""
        want = SPECIES[a.species]["habitat"]
        taken = {b.hab for b in self.animals.values() if b is not a and b.state != "HIDDEN"}

        def jeeps_near(h):
            hx, hy, _ = EDGES[HABITATS[h]["edge"]].pose(HABITATS[h]["s"])
            return sum(1 for j in self.jeeps.values() if j.on_road
                       and abs(j.x - hx) < 800 and abs(j.y - hy) < 800)

        options = [h for h, hb in enumerate(HABITATS) if hb["kind"] == want and h not in taken]
        return min(options, key=lambda h: (jeeps_near(h), self.rng.random())) if options else None

    def nearest_jeep(self, a):
        return min((math.hypot(j.x - a.x, j.y - a.y) for j in self.jeeps.values() if j.on_road),
                   default=1e9)

    def crowd(self, a):
        """Jeeps standing still within viewing distance of the animal."""
        if not a.visible:
            return 0
        return sum(1 for j in self.jeeps.values() if j.on_road and j.v < 0.8
                   and math.hypot(j.x - a.x, j.y - a.y) < VIEW_RADIUS)

    def active_jeeps(self):
        return [j for j in self.jeeps.values() if j.on_road]

    # ............................................................ routing
    def _options(self, j):
        """(metres, node, uturn) for leaving the current road forwards or after a U-turn."""
        e = EDGES[j.edge]
        fwd = (e.length - j.s) if j.dir == 1 else j.s
        opts = [(fwd, e.end_node(j.dir), False)]
        if j.v < 3.0 or j.parked:
            opts.append((e.length - fwd + 90.0, e.start_node(j.dir), True))
        return opts

    def plan_to_node(self, j, node, allow_uturn=True):
        best = None
        for cost, n, ut in self._options(j):
            if ut and not allow_uturn:
                continue
            c = cost + node_dist(n, node)
            if best is None or c < best[0]:
                best = (c, n, ut)
        c, n, ut = best
        j.route = node_route(n, node) if n != node else []
        j.pending_uturn = ut
        self._normalise(j)
        return c

    def plan_to_point(self, j, edge, s, d, allow_uturn=True):
        """Route that ends stopped at (edge, s) with lateral offset d. Returns metres."""
        tgt = EDGES[edge]
        best = None
        if edge == j.edge:
            ahead = (s - j.s) * j.dir
            if ahead > 2:
                best = (ahead, [], False)
            elif allow_uturn and (j.v < 3.0 or j.parked):
                best = (-ahead + 90.0, [], True)
        for cost, n, ut in self._options(j):
            if ut and not allow_uturn:
                continue
            for entry, direction, tail in ((tgt.a, 1, s), (tgt.b, -1, tgt.length - s)):
                c = cost + node_dist(n, entry) + tail
                if best is None or c < best[0]:
                    r = node_route(n, entry) if n != entry else []
                    best = (c, r + [(edge, direction)], ut)
        c, route, ut = best
        j.route, j.pending_uturn, j.stop = route, ut, (edge, s, d)
        self._normalise(j)
        return c

    def _normalise(self, j):
        """A route that goes back along the road it is on needs a turn first."""
        if not j.pending_uturn and j.route and j.route[0] == (j.edge, -j.dir):
            j.route.pop(0)
            j.pending_uturn = True

    def route_remaining(self, j):
        e = EDGES[j.edge]
        rem = (e.length - j.s) if j.dir == 1 else j.s
        return rem + sum(EDGES[i].length for i, _ in j.route)

    def eta(self, j, edge, s):
        """Seconds to reach a point at the park speed limit (does not change the jeep)."""
        saved = (j.route, j.pending_uturn, j.stop)
        metres = self.plan_to_point(j, edge, s, 0.0)
        j.route, j.pending_uturn, j.stop = saved
        return metres / V_LIMIT

    # ............................................................ spots
    def capacity(self, a):
        """Free viewing places left at an animal (its comfort limit minus reserved spots)."""
        taken = sum(1 for s in a.spots if s["side"] == "animal" and s["taken"])
        return SPECIES[a.species]["comfortable"] - taken

    def free_spot_nearest(self, a):
        """Free-for-all: grab whatever free place is closest to the animal, any lane."""
        free = [sp for sp in a.spots if sp["taken"] is None]
        return min(free, key=lambda sp: math.hypot(sp["s"] - a.s, sp["d"] - a.rest_off),
                   default=None)

    def free_spot(self, a, sides=("animal",)):
        for side in sides:
            for sp in a.spots:
                if sp["side"] == side and sp["taken"] is None:
                    return sp
        return None

    def release(self, j):
        if j.spot:
            j.spot["taken"] = None
        j.spot, j.stop, j.parked, j.tilt = None, None, False, 0.0

    # ............................................................ step
    def step(self, dt=DT):
        if not self.running:
            return
        self.t += dt
        self._enter()
        self._animals(dt)
        ents = self._entities()
        for j in self.jeeps.values():
            if j.on_road:
                self._drive(j, dt, ents)
        self._kpis(dt)
        if self.t >= SESSION:
            self.finish()

    def _enter(self):
        e = EDGES[self.gate_edge]
        s0 = 0.0 if self.gate_dir == 1 else e.length
        for j in self.jeeps.values():
            if j.state == "OUTSIDE" and self.t >= j.enter_t:
                busy = any(o.on_road and o.edge == self.gate_edge and abs(o.s - s0) < 14
                           for o in self.jeeps.values())
                if not busy:
                    j.state, j.edge, j.dir, j.s, j.q, j.v = \
                        "ROAM", self.gate_edge, self.gate_dir, s0, 0.0, 4.0
                    self._pose(j)
                break

    def _animals(self, dt):
        for a in self.animals.values():
            if a.state == "HIDDEN" and self.t >= max(a.appear_t, a.hidden_until):
                a.state, a.known, a.stress, a.fx, a.fy = "VISIBLE", False, 0.0, 0.0, 0.0
                a.off = a.rest_off
                # walks out of the jungle onto the middle of a quiet road and stays a while
                hab = self.quiet_habitat(a)
                if hab is not None and hab != a.hab:
                    self.place_animal(a, hab)
                a.state, a.off = "ONROAD", a.side * (ROAD_HALF + 45.0)
                a.road_until = self.t + self.rng.randint(*SPECIES[a.species]["road_first"])
                self.event("road", f"{a.name} walks out of the jungle onto the road "
                                   f"{self.place(a)}: traffic stops")
            elif a.state == "FLEEING":
                # run away from the road, into the jungle (about 4 m/s)
                lx, ly, _ = EDGES[a.edge].pose(a.s, a.side)
                cx, cy, _ = EDGES[a.edge].pose(a.s, 0)
                a.fx += (lx - cx) * 4.0 * dt
                a.fy += (ly - cy) * 4.0 * dt
                a.flee_t -= dt
                if a.flee_t <= 0:
                    a.state = "HIDDEN"
            elif a.state == "ONROAD":
                a.off -= max(-1.2 * dt, min(1.2 * dt, a.off))     # walks at about 4 km/h
            elif a.state == "VISIBLE":
                a.off += (a.rest_off - a.off) * min(1.0, 0.12 * dt)
            self.update_pose(a)

    def _entities(self):
        """Everything physically on each road: jeeps and animals standing on the track."""
        ents = {}
        for j in self.jeeps.values():
            if j.on_road:
                ents.setdefault(j.edge, []).append(
                    {"s": j.s, "d": j.d, "v": j.v * j.dir, "still": j.v < 0.3,
                     "all": j.uturn > 0 or (j.pending_uturn and j.v < 0.3),
                     "who": j.name, "len": JEEP_L, "dir": j.dir, "parked": j.parked})
        for a in self.animals.values():
            if a.state == "ONROAD" and abs(a.off) < ROAD_HALF + 2.5:
                ents.setdefault(a.edge, []).append(
                    {"s": a.s, "d": 0.0, "v": 0.0, "still": True, "all": True,
                     "who": a.name, "len": SPECIES[a.species]["road_gap"], "dir": 0,
                     "parked": True})    # drivers stop well back (about 20-27 m)
        return ents

    # ............................................................ driving
    def _ahead(self, j, ents):
        """Things ahead along the route: (along, entity, my lateral in that edge frame, dir)."""
        found, base = [], 0.0
        segs = [(j.edge, j.dir)] + j.route[:3]
        for k, (ei, di) in enumerate(segs):
            if k and ei == segs[k - 1][0]:
                break
            e = EDGES[ei]
            for o in ents.get(ei, []):
                if o["who"] == j.name:
                    continue
                if k == 0:
                    along = (o["s"] - j.s) * j.dir
                    if along <= 0:
                        continue
                else:
                    along = base + (o["s"] if di == 1 else e.length - o["s"])
                found.append((along, o, j.q * di, k))
            base += ((e.length - j.s) if j.dir == 1 else j.s) if k == 0 else e.length
            if base > LOOK:
                break
        return found

    def _free_lanes(self, edge, s, ents, me):
        free = []
        for lane in (-SH, 0.0, SH):
            if all(not (o["who"] != me and o["still"]
                        and abs(o["s"] - s) < (o["len"] + JEEP_L) / 2 + 0.8
                        and (o["all"] or abs(o["d"] - lane) < CLEAR))
                   for o in ents.get(edge, [])):
                free.append(lane)
        return free

    def _drive(self, j, dt, ents):
        e = EDGES[j.edge]
        if j.parked:
            j.v, j.prog = 0.0, (j.x, j.y, self.t)     # waiting on purpose is not being stuck
            self._pose(j)
            return

        # ---- three-point turn
        if j.uturn > 0:
            j.uturn -= dt
            if j.uturn <= 0:
                j.dir, j.q, j.pending_uturn = -j.dir, 0.0, False
                self.kpi["uturns"] += 1
            self._pose(j)
            return
        if j.pending_uturn:
            j.v = max(0.0, j.v - B_COMF * dt)
            room = all(abs(o["s"] - j.s) > 6.2 for o in ents.get(j.edge, []) if o["who"] != j.name)
            if j.v < 0.2 and room:
                j.v, j.uturn, j.ut_wait = 0.0, UTURN_TIME, 0.0
            elif j.v < 0.2 and self._wait_turn(j, dt) > 40:
                # no room to turn: give up and drive on, the agent finds another way
                j.pending_uturn, j.route, j.ut_wait, j.replan = False, [], 0.0, True
            else:
                self._advance(j, j.v * dt)
            self._pose(j)
            return

        v0 = V_RACE if (j.speeding and j.state == "GOING") else V_LIMIT
        if self.mode in ("coord", "peer"):
            # shared park rule in both cooperative modes: slow down near animals
            for a in self.animals.values():
                if a.visible and abs(a.x - j.x) < 120 and abs(a.y - j.y) < 120:
                    v0 = min(v0, 4.0)
        ahead = self._ahead(j, ents)

        # ---- oncoming traffic and narrow points on this road
        def facing(o, k):
            di = j.dir if k == 0 else j.route[k - 1][1]
            return not o["parked"] and o["dir"] == -di
        oncoming = [(al, o) for al, o, _, k in ahead if k <= 1 and al < 120 and facing(o, k)]
        yield_at = None
        target_q = 0.0

        # ---- gridlock guard: no real progress for 3 minutes (whatever the cause:
        # nose to nose queues, turning attempts, backing up) -> squeeze past on the verge
        px, py, pt = j.prog
        if (j.x - px) ** 2 + (j.y - py) ** 2 > 15 ** 2:
            j.prog = (j.x, j.y, self.t)
        elif self.t - pt > 180:
            j.squeeze_t, j.prog = 40.0, (j.x, j.y, self.t)

        # ---- deadlock: nose to nose with a jeep while I am out of my lane -> reverse
        if j.squeeze_t <= 0 and (j.reverse_t > 0 or (45 < j.stuck < 90 and j.q < 1.5 and oncoming
                               and min(al for al, _ in oncoming) < 10)):
            if j.reverse_t <= 0:
                j.reverse_t = 14.0
            behind = min([(j.s - o["s"]) * j.dir for o in ents.get(j.edge, [])
                          if o["who"] != j.name and (j.s - o["s"]) * j.dir > 0
                          and abs(o["d"] - j.d) < CLEAR] + [1e9])
            j.reverse_t -= dt
            if behind > JEEP_L + 1.5:
                back = min(1.0 * dt, behind - JEEP_L - 1.5)
                j.s = min(max(j.s - back * j.dir, 0.0), e.length)
                j.q += max(-0.3 * dt, min(0.3 * dt, SH - j.q))   # back into my lane
                j.v, j.stuck = 0.0, 0.0
                self._pose(j)
                return
            j.reverse_t = 0.0      # a queue behind me: no room to back up, keep waiting
        # stuck nose to nose for a long time: squeeze past on the verge at walking pace
        if j.stuck > 90:
            j.squeeze_t = 25.0
        squeeze = j.squeeze_t > 0
        j.squeeze_t = max(0.0, j.squeeze_t - dt)
        if oncoming:
            al_o, o = min(oncoming, key=lambda t: t[0])
            target_q = SH                              # keep left (Sri Lanka)
            for al, ob, _, k in sorted(ahead, key=lambda t: t[0]):
                if k or al >= al_o or not ob["still"]:
                    continue
                if len(self._free_lanes(j.edge, ob["s"], ents, j.name)) < 2:
                    mine, theirs = al, al_o - al
                    if (mine, j.name) > (theirs, o["who"]) and mine > 14:
                        yield_at = mine - 12          # give way before the narrow point
                    break
            v0 = min(v0, V_PASS + 1.5)
        # overtake only parked or turning vehicles (never a queue), through a free lane
        blockers = [(al, o) for al, o, myd, k in ahead
                    if k == 0 and al < 35 and o["still"] and (o["parked"] or o["all"]) and
                    (o["all"] or abs(o["d"] - myd) < CLEAR)]
        if blockers and not oncoming:
            al_b, ob = min(blockers, key=lambda t: t[0])
            heading_there = j.stop and j.stop[0] == j.edge and abs(j.stop[1] - ob["s"]) < 8
            lanes = [lane * j.dir for lane in self._free_lanes(j.edge, ob["s"], ents, j.name)]
            if lanes and not heading_there:
                target_q = min(lanes, key=lambda lq: (abs(lq - j.q), -lq))
                v0 = min(v0, V_PASS)
        # parking manoeuvre
        stop_along = None
        if j.stop:
            se, ss, sd = j.stop
            base = 0.0
            for k, (ei, di) in enumerate([(j.edge, j.dir)] + j.route):
                el = EDGES[ei].length
                if ei == se:
                    along = (ss - j.s) * j.dir if k == 0 else base + (ss if di == 1 else el - ss)
                    if k > 0 or along > -1.0:
                        stop_along = along
                        if along < 40:
                            target_q = sd * di
                    break
                base += ((el - j.s) if j.dir == 1 else j.s) if k == 0 else el

        # ---- lateral movement: needs forward motion, except the final parking creep
        if abs(target_q - j.q) > 0.01:
            side_free = all(not (abs(o["s"] - j.s) < (o["len"] + JEEP_L) / 2 + 0.3
                                 and abs(o["d"] - target_q * j.dir) < CLEAR)
                            for o in ents.get(j.edge, []) if o["who"] != j.name)
            if side_free:
                rate = min(0.8, 0.3 * j.v)
                if stop_along is not None and stop_along < 6:
                    rate = max(rate, 0.35)
                if oncoming and min(al for al, _ in oncoming) < 15:
                    rate = max(rate, 0.3)             # inch and steer to make room
                j.q += max(-rate * dt, min(rate * dt, target_q - j.q))

        # ---- longitudinal: IDM against everything that blocks my lane
        acc = idm(j.v, v0, 1e6, 0)
        hard = 1e9
        for al, o, myd, k in ahead:
            if not (o["all"] or abs(o["d"] - myd) < CLEAR):
                continue
            if k <= 1 and (al >= 8 or squeeze) and facing(o, k) and not o["all"]:
                continue                               # both keep left and pass slowly
            if squeeze and o["all"] and o["who"].startswith("jeep"):
                continue                               # edge past a jeep that is turning
            gap = al - (o["len"] + JEEP_L) / 2
            di = j.dir if k == 0 else j.route[k - 1][1]
            acc = min(acc, idm(j.v, v0, gap, j.v - o["v"] * di))
            hard = min(hard, gap - 0.4)
        if squeeze:
            yield_at, v0 = None, min(v0, 1.0)
            acc = min(acc, idm(j.v, v0, 1e6, 0))
        if yield_at is not None:
            acc = min(acc, idm(j.v, v0, yield_at, j.v))
            hard = min(hard, yield_at)
        if stop_along is not None:
            acc = min(acc, idm(j.v, v0, stop_along + S0 - 0.3, j.v))
            hard = min(hard, max(0.0, stop_along))
        if not j.route and not j.stop:
            rem = (e.length - j.s) if j.dir == 1 else j.s
            acc = min(acc, idm(j.v, v0, rem + S0 - 1, j.v))
            hard = min(hard, rem)

        j.v = max(0.0, min(v0 * 1.05, j.v + acc * dt))
        ds = min(j.v * dt, max(0.0, hard))
        j.v = min(j.v, ds / dt)
        self._advance(j, ds)

        # ---- arrived at the parking spot
        if j.stop and j.stop[0] == j.edge:
            rest = (j.stop[1] - j.s) * j.dir
            if rest < 1.2 and j.v < 0.7 and abs(j.q - j.stop[2] * j.dir) < 0.3:
                j.v, j.parked, j.arrived = 0.0, True, True
                if self.mode == "free":                  # nosed in at an angle, towards the animal
                    j.tilt = self.rng.choice((-1, 1)) * self.rng.uniform(0.25, 0.6)
        # ---- stuck for long: tell the agent to re-plan
        if j.v < 0.1 and not j.parked:
            j.stuck += dt
            if j.stuck > 150:
                j.replan, j.stuck = True, 0.0
        else:
            j.stuck = 0.0
        self._pose(j)

    @staticmethod
    def _wait_turn(j, dt):
        j.ut_wait += dt
        return j.ut_wait

    def _advance(self, j, ds):
        while ds > 1e-6:
            e = EDGES[j.edge]
            room = (e.length - j.s) if j.dir == 1 else j.s
            if ds < room:
                j.s += ds * j.dir
                return
            j.s = e.length if j.dir == 1 else 0.0
            ds -= room
            if not j.route:
                j.v = 0.0
                return
            if j.route[0] == (j.edge, -j.dir):     # road doubles back: turn around
                j.route.pop(0)
                j.v, j.pending_uturn = 0.0, True
                return
            j.edge, j.dir = j.route.pop(0)
            j.s = 0.0 if j.dir == 1 else EDGES[j.edge].length

    def _pose(self, j):
        x, y, yaw = EDGES[j.edge].pose(j.s, j.d)
        j.x, j.y = x, y
        heading = yaw if j.dir == 1 else yaw + math.pi
        if j.uturn > 0:
            heading += math.pi * (1 - j.uturn / UTURN_TIME)
        if j.parked:
            heading += j.tilt
        j.yaw = heading

    # ............................................................ KPIs
    def _kpis(self, dt):
        for a in self.animals.values():
            if a.visible:
                c = self.crowd(a)
                self.kpi["peak_crowd"] = max(self.kpi["peak_crowd"], c)
                over = c > SPECIES[a.species]["comfortable"]
                if over:
                    self.kpi["crowded_s"] += dt
                cas = self.cascades.get(a.cascade)
                if cas:
                    cas["peak_crowd"] = max(cas["peak_crowd"], c)
                if over and not self.crowded_flag.get(a.name) and                         self.t - self.jam_t.get(a.name, -1e9) > 300:   # one alert per jam
                    self.jam_t[a.name] = self.t
                    self.event("jam", f"JAM forming: {c} jeeps around {a.species} {a.name} "
                                      f"(comfortable {SPECIES[a.species]['comfortable']})", a.cascade)
                self.crowded_flag[a.name] = over
        for j in self.jeeps.values():
            if not j.on_road:
                continue
            if not j.parked and j.v < 0.2 and j.uturn <= 0 and not j.pending_uturn:
                self.kpi["jam_s"] += dt
                cas = self.cascades.get(j.cascade)
                if cas:
                    cas["jam_s"] += dt
            if j.v < 0.8:
                for a in self.animals.values():
                    if a.visible and abs(j.x - a.x) < VIEW_RADIUS and \
                            math.hypot(j.x - a.x, j.y - a.y) < VIEW_RADIUS:
                        j.watch[a.name] = j.watch.get(a.name, 0.0) + dt
                        if j.watch[a.name] >= 180 and a.species not in j.seen:
                            j.seen.add(a.species)
                            self.kpi["views"] += 1
        blocked = any(sp["side"] == "centre" and sp["taken"]
                      for a in self.animals.values() for sp in a.spots)
        if blocked or any(a.state == "ONROAD" for a in self.animals.values()):
            self.kpi["blocked_s"] += dt

    def finish(self):
        self.running = False
        for j in self.jeeps.values():
            if j.state != "OUTSIDE":
                j.state = "DONE"
        self.results[self.mode] = self.summary()

    def summary(self):
        entered = [j for j in self.jeeps.values() if j.state != "OUTSIDE"]
        n = max(1, len(entered))
        k = self.kpi
        return {
            "jeeps": len(self.jeeps), "peak_crowd": k["peak_crowd"],
            "flee_events": k["flee_events"], "crowded_min": round(k["crowded_s"] / 60),
            "speeding_trips": k["speeding_trips"], "wasted_trips": k["wasted_trips"],
            "jam_min": round(k["jam_s"] / 60), "road_blocked_min": round(k["blocked_s"] / 60),
            "uturns": k["uturns"], "messages": k["messages"],
            "leopard_seen_pct": round(100 * sum("leopard" in j.seen for j in entered) / n),
            "any_seen_pct": round(100 * sum(bool(j.seen) for j in entered) / n),
        }

    # ............................................................ UI
    def snapshot(self):
        return {
            "epoch": self.epoch, "mode": self.mode, "t": round(self.t, 1), "clock": self.clock(), "session": SESSION,
            "running": self.running, "scale": self.time_scale,
            "jeeps": [{"n": j.name, "x": round(j.x, 2), "y": round(j.y, 2),
                       "yaw": round(j.yaw, 3), "st": j.state, "v": round(j.v, 1),
                       "sp": j.speeding and j.state == "GOING", "pk": j.parked,
                       "tg": j.target, "ut": j.uturn > 0}
                      for j in self.jeeps.values() if j.on_road],
            "animals": [{"n": a.name, "sp": a.species, "x": round(a.x, 1), "y": round(a.y, 1),
                         "yaw": round(a.yaw, 2), "st": a.state, "stress": round(a.stress, 1),
                         "flee_at": SPECIES[a.species]["flee_at"],
                         "ok": SPECIES[a.species]["comfortable"], "crowd": self.crowd(a),
                         "place": self.place(a)}
                        for a in self.animals.values()],
            "kpi": self.summary(), "results": self.results,
            "messages": self.messages[-60:], "instructions": self.instructions[-14:],
            "events": self.events[-40:], "beams": self.beams[-120:],
            "cascades": [dict(c, jam_min=round(c["jam_s"] / 60)) for c in
                         list(self.cascades.values())[-6:]],
            "ranger": {"x": RANGER_POS[0], "y": RANGER_POS[1]},
            "board": [{"animal": n, "species": b["species"], "place": b["place"],
                       "status": b["status"], "host": b.get("host"), "since": b.get("since"),
                       "used": SPECIES[b["species"]]["comfortable"] - self.capacity(self.animals[n]),
                       "ok": SPECIES[b["species"]]["comfortable"]}
                      for n, b in self.blackboard.items()],
        }
