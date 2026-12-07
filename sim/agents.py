"""SPADE agents for the Yala leopard-jam MAS.

JeepAgent          a safari jeep (driver + tourists): self-interested, perceives, decides
AnimalAgent        a sighting (leopard / elephant / sloth bear): stress, flee, road crossing
RangerControlAgent coordinator at the Palatupana park office: sightings blackboard and
                   Contract-Net allocation of viewing spots

Messages are FIPA-ACL: the performative, ontology and conversation id travel in the
SPADE message metadata / thread. Every message is also drawn in the 3D view.
"""
import json

from spade.agent import Agent
from spade.behaviour import CyclicBehaviour, PeriodicBehaviour
from spade.message import Message

from geometry import CORE, EDGES, HABITATS, node_dist, node_route
from world import SPECIES

DOMAIN = "localhost"
RANGER = f"ranger@{DOMAIN}"
ONTOLOGY = "yala-safari"
DECIDE_EVERY = 5.0            # simulated seconds between decisions
DETECT = 130.0                # how far a driver/tracker can spot an animal (m)
SPOT_PROB = 0.35              # chance to notice it during one decision


def short(jid):
    return str(jid).split("@")[0]


async def send(beh, world, to, perf, content, thread=None, log=True, beam=True):
    """Send one FIPA-ACL message; record it in the message space and the 3D beams."""
    msg = Message(to=to)
    msg.set_metadata("performative", perf)
    msg.set_metadata("ontology", ONTOLOGY)
    msg.set_metadata("epoch", str(world.epoch))
    msg.body = json.dumps(content)
    if thread:
        msg.thread = thread
    await beh.send(msg)
    me = short(beh.agent.jid)
    if log:
        world.log(me, short(to), perf, content.get("say", ""))
    if beam:
        world.beam(me, [short(to)], perf)


def unpack(msg, world):
    if msg.get_metadata("epoch") != str(world.epoch):
        return None                                   # from an earlier run
    return msg.get_metadata("performative"), json.loads(msg.body or "{}")


class Decide(PeriodicBehaviour):
    """Calls on_decide once every DECIDE_EVERY simulated seconds."""

    def __init__(self, world):
        super().__init__(period=0.05)
        self.world, self.last = world, None

    async def run(self):
        w = self.world
        key = (w.epoch, int(w.t // DECIDE_EVERY))
        if w.running and key != self.last:
            self.last = key
            await self.on_decide()


# ======================================================================== JEEP
class JeepAgent(Agent):
    def __init__(self, jid, password, world):
        super().__init__(jid, password)
        self.world = world

    @property
    def body(self):
        return self.world.jeeps.get(short(self.jid))

    async def setup(self):
        self.add_behaviour(self.Drive(self.world))
        self.add_behaviour(self.Inbox())

    # ------------------------------------------------------------ helpers
    def roam(self, allow_uturn=False):
        """Pick the next place to explore: a junction 1-4 km ahead in the core area,
        preferring ones that do not need turning back."""
        w, me = self.world, self.body
        here = EDGES[me.edge].end_node(me.dir)
        near = [n for n in CORE if 1000 < node_dist(here, n) < 4000 and n != here]
        ahead = [n for n in near if node_route(here, n)[0] != (me.edge, -me.dir)]
        w.plan_to_node(me, w.rng.choice(ahead or near or list(CORE)), allow_uturn=allow_uturn)

    def go_to(self, animal, spot, minutes, speeding):
        w, me = self.world, self.body
        w.release(me)
        me.state, me.target, me.speeding = "GOING", animal.name, speeding
        me.slot, me.arrived = minutes * 60, False
        if spot:
            spot["taken"] = me.name
            me.spot = spot
            w.plan_to_point(me, spot["edge"], spot["s"], spot["d"])
        else:                                     # no space left: queue on the track
            w.plan_to_point(me, animal.edge, animal.s, 0.0)
        if speeding:
            w.kpi["speeding_trips"] += 1
            cas = w.cascades.get(me.cascade)
            if cas:
                cas["speeding"] += 1

    def leave(self):
        w, me = self.world, self.body
        w.release(me)
        me.state, me.target, me.speeding, me.cascade = "ROAM", None, False, None
        self.roam(allow_uturn=False)          # drive on; turning in a crowd blocks everyone

    # ------------------------------------------------------------ perceive -> decide
    class Drive(Decide):
        async def on_decide(self):
            ag, w, me = self.agent, self.world, self.agent.body
            if me is None or not me.on_road:
                return
            # scenario hook: a tracker phones this driver about an animal
            if me.force_spot:
                a = w.animals[me.force_spot]
                me.force_spot = None
                a.known = True
                await ag.discovered(self, a)
            # sensors: look for animals nobody has reported yet
            for a in w.animals.values():
                if not a.visible:
                    continue
                dist = ((me.x - a.x) ** 2 + (me.y - a.y) ** 2) ** 0.5
                if dist < DETECT and not a.known and w.rng.random() < SPOT_PROB:
                    a.known = True
                    await ag.discovered(self, a)
                # free-for-all: drivers stop at any animal they happen to pass
                elif (w.mode == "free" and a.known and dist < 90 and me.state == "ROAM"
                      and a.species not in me.seen):
                    spot = w.free_spot(a, ("animal", "far", "centre"))
                    ag.go_to(a, spot, w.rng.randint(15, 25), speeding=False)

            if me.replan:                        # stuck for long: try another way
                me.replan = False
                if me.state == "GOING" and me.stop:
                    w.plan_to_point(me, *me.stop, allow_uturn=True)
                elif me.state == "ROAM":
                    ag.roam(allow_uturn=True)       # stuck behind a jam: turn back

            if me.state == "ROAM":
                if w.route_remaining(me) < 250 and not me.pending_uturn:
                    ag.roam()
            elif me.state == "GOING":
                a = w.animals[me.target]
                if not a.visible:
                    w.kpi["wasted_trips"] += 1
                    cas = w.cascades.get(me.cascade) or w.cascades.get(a.cascade)
                    if cas:
                        cas["wasted"] += 1
                    ag.leave()
                elif me.arrived:
                    me.arrived = False
                    me.state, me.view_until = "VIEWING", w.t + me.slot
                elif me.watch.get(a.name, 0) > me.slot:   # watched from the queue long enough
                    ag.leave()
            elif me.state == "VIEWING":
                a = w.animals[me.target]
                if w.t >= me.view_until or not a.visible:
                    target = me.target
                    ag.leave()
                    if w.mode == "coord":
                        await send(self, w, RANGER, "inform",
                                   {"event": "slot-done", "animal": target,
                                    "say": f"finished viewing {target}"})

    async def discovered(self, beh, a):
        w, me = self.world, self.body
        if w.mode == "free":
            # Self-interested: phone every other driver, then go there as well
            cid = w.open_cascade(me.name, a, "phone call")
            me.cascade = cid
            receivers = [j.name for j in w.active_jeeps() if j.name != me.name]
            for other in receivers:
                await send(beh, w, f"{other}@{DOMAIN}", "inform",
                           {"event": "radio-call", "animal": a.name, "cid": cid,
                            "say": f"{a.species} {w.place(a)}"}, log=False, beam=False)
            w.beam(me.name, receivers, "phone")
            w.cascades[cid]["calls"] = len(receivers)
            w.log(me.name, f"ALL {len(receivers)} drivers (phone)", "inform",
                  f"{a.species} spotted {w.place(a)}!")
            w.event("call", f"{me.name} phones {len(receivers)} drivers: "
                            f"{a.species} {w.place(a)}", cid)
            if me.state == "ROAM":
                spot = w.free_spot(a, ("animal", "far", "centre"))
                self.go_to(a, spot, w.rng.randint(15, 25), speeding=False)
        else:
            # Cooperative: report only to Ranger Control
            cid = w.open_cascade(me.name, a, "report to ranger")
            w.event("report", f"{me.name} reports {a.species} {w.place(a)} to Ranger Control", cid)
            await send(beh, w, RANGER, "inform",
                       {"event": "sighting", "animal": a.name, "discoverer": me.name,
                        "say": f"{a.species} spotted {w.place(a)}"})

    # ------------------------------------------------------------ messages
    class Inbox(CyclicBehaviour):
        async def run(self):
            msg = await self.receive(timeout=1)
            if not msg:
                return
            ag, w = self.agent, self.agent.world
            parsed, me = unpack(msg, w), ag.body
            if not parsed or me is None or not me.on_road:
                return
            perf, c = parsed
            a = w.animals.get(c.get("animal", ""))

            if perf == "inform" and c.get("event") == "radio-call":
                # utility: tourists pay for a leopard; worth racing if not too far
                if me.state == "ROAM" and a and a.visible and a.species not in me.seen \
                        and w.eta(me, a.edge, a.s) < 900:
                    me.cascade = c["cid"]
                    w.cascades[c["cid"]]["responders"].append(me.name)
                    spot = w.free_spot(a, ("animal", "far", "centre"))
                    ag.go_to(a, spot, w.rng.randint(15, 25), speeding=True)

            elif perf == "cfp":
                if me.state == "ROAM" and a and a.visible:
                    eta = w.eta(me, a.edge, a.s)
                    bid = {"eta": round(eta), "seen": a.species in me.seen,
                           "waited": round(w.t - me.enter_t)}
                    await send(self, w, str(msg.sender), "propose",
                               {**bid, "animal": a.name,
                                "say": f"ETA {eta / 60:.0f} min, seen={bid['seen']}"},
                               thread=msg.thread)
                else:
                    await send(self, w, str(msg.sender), "refuse",
                               {"animal": c.get("animal"), "say": f"busy ({me.state.lower()})"},
                               thread=msg.thread, log=False, beam=False)

            elif perf == "accept-proposal":
                spot = next((s for s in a.spots if s["id"] == c["spot"]), None) if a else None
                if me.state == "ROAM" and a and a.visible and spot:
                    me.cascade = a.cascade
                    ag.go_to(a, spot, c["slot"], speeding=False)
                else:
                    if spot and spot["taken"] == me.name:
                        spot["taken"] = None
                    await send(self, w, str(msg.sender), "failure",
                               {"animal": c.get("animal"), "spot": c.get("spot"),
                                "say": "cannot take the slot any more"}, thread=msg.thread)

            elif perf == "cancel":
                if me.target == c.get("animal") and me.state in ("GOING", "VIEWING"):
                    ag.leave()


# ======================================================================== ANIMAL
class AnimalAgent(Agent):
    """Reactive animal. Stress grows with jeeps standing around it and with speeding
    jeeps nearby. Past its limit it flees into the jungle and re-appears later at the
    quietest suitable habitat (adaptive). Elephants sometimes stand on the road."""

    def __init__(self, jid, password, world, animal_name):
        super().__init__(jid, password)
        self.world, self.animal_name = world, animal_name

    async def setup(self):
        self.add_behaviour(self.Live(self.world))

    class Live(Decide):
        async def on_decide(self):
            w = self.world
            a = w.animals[self.agent.animal_name]
            sp = SPECIES[a.species]
            if a.state == "HIDDEN" and a.next_hab is not None:
                w.place_animal(a, a.next_hab)
                a.next_hab = None
                return
            if not a.visible:
                return
            crowd = w.crowd(a)
            noisy = sum(1 for j in w.active_jeeps() if j.v > 8.0
                        and abs(j.x - a.x) < 60 and abs(j.y - a.y) < 60)
            over = crowd - sp["comfortable"]
            minutes = DECIDE_EVERY / 60
            if over > 0 or noisy:
                a.stress += (max(0, over) * sp["gain"] + noisy * 0.5) * minutes
            else:
                a.stress = max(0.0, a.stress - 0.6 * minutes)

            if a.stress >= sp["flee_at"]:
                a.state, a.flee_t = "FLEEING", 25.0
                a.hidden_until = w.t + w.rng.randint(35, 55) * 60
                w.kpi["flee_events"] += 1
                cas = w.cascades.get(a.cascade)
                if cas:
                    cas["fled"] = w.clock()
                w.event("flee", f"{a.name} FLED from {crowd} jeeps {w.place(a)}", a.cascade)
                # re-appear later at the quietest suitable habitat
                want = sp["habitat"]
                taken = {b.hab for b in w.animals.values()}

                def jeeps_near(h):
                    hx, hy, _ = EDGES[HABITATS[h]["edge"]].pose(HABITATS[h]["s"])
                    return sum(1 for j in w.active_jeeps()
                               if abs(j.x - hx) < 800 and abs(j.y - hy) < 800)

                options = [h for h, hb in enumerate(HABITATS)
                           if hb["kind"] == want and h not in taken]
                a.next_hab = min(options, key=lambda h: (jeeps_near(h), w.rng.random()))
                await send(self, w, RANGER, "inform",
                           {"event": "fled", "animal": a.name,
                            "say": f"stressed by {crowd} jeeps, fled into the jungle"})
            elif a.species == "elephant":
                if a.state == "VISIBLE" and w.rng.random() < 0.006:
                    a.state = "ONROAD"
                    w.event("road", f"{a.name} is standing on the road {w.place(a)}: traffic stops")
                elif a.state == "ONROAD" and w.rng.random() < 0.08:
                    a.state = "VISIBLE"


# ======================================================================== RANGER
class RangerControlAgent(Agent):
    """Coordinator. Keeps the sightings blackboard and gives out viewing spots on the
    animal's side of the road with the Contract-Net Protocol (cfp -> propose/refuse ->
    accept/reject). Passive in free-for-all mode (the baseline without coordination)."""

    SLOT_MIN = 8
    MAX_ETA = 600.0                # a spot is never held empty for more than 10 min of driving
    BID_WINDOW = 15.0              # simulated seconds to collect proposals

    def __init__(self, jid, password, world):
        super().__init__(jid, password)
        self.world, self.rounds, self.round_no, self.last_rotation = world, {}, 0, None

    async def setup(self):
        self.add_behaviour(self.Control())

    def capacity(self, a):
        taken = [s for s in a.spots if s["side"] == "animal" and s["taken"]]
        return SPECIES[a.species]["comfortable"] - len(taken)

    async def open_round(self, beh, name, discoverer=None):
        w = self.world
        a = w.animals[name]
        if not a.visible or self.capacity(a) <= 0 or \
                any(r["animal"] == name for r in self.rounds.values()):
            return
        roaming = [j.name for j in w.active_jeeps() if j.state == "ROAM"]
        if not roaming:
            return
        self.round_no += 1
        rid = f"cnp-{w.epoch}-{self.round_no}"
        self.rounds[rid] = {"animal": name, "deadline": w.t + self.BID_WINDOW, "bids": {},
                            "discoverer": discoverer}
        for jeep in roaming:
            await send(beh, w, f"{jeep}@{DOMAIN}", "cfp",
                       {"animal": name, "slot": self.SLOT_MIN, "say": ""},
                       thread=rid, log=False, beam=False)
        w.beam("ranger", roaming, "cfp")
        w.log("ranger", f"{len(roaming)} jeeps", "cfp",
              f"{self.SLOT_MIN}-min viewing slot at {a.species} {w.place(a)} "
              f"({self.capacity(a)} free)")
        w.blackboard[name] = {"species": a.species, "place": w.place(a), "status": "active"}

    async def award(self, beh, rid):
        w = self.world
        r = self.rounds.pop(rid)
        a = w.animals[r["animal"]]
        if not a.visible:
            return
        # fairness and efficiency: reward the reporter, then tourists who have not seen it,
        # then the nearest (a reserved spot stays empty while its jeep drives there),
        # then the longest wait. Bids too far away are rejected and can bid again later.
        ranked = sorted(r["bids"].items(), key=lambda kv: (
            kv[0] != r["discoverer"], kv[1]["seen"], kv[1]["eta"] > self.MAX_ETA,
            kv[1]["eta"], -kv[1]["waited"]))
        winners, losers = 0, []
        for jeep, bid in ranked:
            spot = w.free_spot(a, ("animal",))
            too_far = bid["eta"] > self.MAX_ETA and jeep != r["discoverer"]
            if spot is None or self.capacity(a) <= 0 or too_far:
                losers.append(jeep)
                continue
            spot["taken"] = jeep
            winners += 1
            start = w.t + bid["eta"]
            end = start + self.SLOT_MIN * 60
            await send(beh, w, f"{jeep}@{DOMAIN}", "accept-proposal",
                       {"animal": a.name, "spot": spot["id"], "slot": self.SLOT_MIN,
                        "say": f"spot {spot['id']} {w.clock(start)}-{w.clock(end)}"},
                       thread=rid)
            w.instructions.append(f"{w.clock()}  {jeep.upper()} -> {a.species} {w.place(a)}, "
                                  f"shoulder spot {spot['id']}, view {w.clock(start)}-{w.clock(end)}")
            cas = w.cascades.get(a.cascade)
            if cas:
                cas["responders"].append(jeep)
        for jeep in losers:
            await send(beh, w, f"{jeep}@{DOMAIN}", "reject-proposal",
                       {"animal": a.name, "say": "no free slot now"}, thread=rid,
                       log=False, beam=False)
        if winners:
            w.event("award", f"Ranger awarded {winners} of {len(ranked)} bids for "
                             f"{a.species} {w.place(a)}", a.cascade)

    class Control(CyclicBehaviour):
        async def run(self):
            ag, w = self.agent, self.agent.world
            msg = await self.receive(timeout=0.05)
            if msg and w.mode == "coord":
                parsed = unpack(msg, w)
                if parsed:
                    perf, c = parsed
                    name = c.get("animal")
                    a = w.animals.get(name)
                    if perf == "inform" and c.get("event") == "sighting":
                        await ag.open_round(self, name, c.get("discoverer"))
                    elif perf == "inform" and c.get("event") == "fled":
                        w.blackboard.get(name, {})["status"] = "fled"
                        for sp in a.spots:
                            if sp["taken"]:
                                await send(self, w, f"{sp['taken']}@{DOMAIN}", "cancel",
                                           {"animal": name, "say": "animal left, slot cancelled"})
                    elif perf == "failure" or c.get("event") == "slot-done":
                        if perf == "failure" and a:
                            for sp in a.spots:
                                if sp["id"] == c.get("spot") and sp["taken"] == short(msg.sender):
                                    sp["taken"] = None
                        if a:
                            await ag.open_round(self, name)
                    elif perf == "propose" and msg.thread in ag.rounds:
                        ag.rounds[msg.thread]["bids"][short(msg.sender)] = c
            for rid in [r for r, v in ag.rounds.items() if v["deadline"] <= w.t]:
                await ag.award(self, rid)
            # rotation: every simulated minute re-offer free spots at known animals
            minute = (w.epoch, int(w.t // 60))
            if w.mode == "coord" and w.running and minute != ag.last_rotation:
                ag.last_rotation = minute
                for name, a in w.animals.items():
                    if a.visible and a.known:
                        await ag.open_round(self, name)
