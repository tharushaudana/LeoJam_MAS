"""SPADE agents for the Yala leopard-jam MAS.

JeepAgent          a safari jeep (driver + tourists): perceives, decides, and in the
                   decentralised mode can host a sighting (local Contract-Net manager)
AnimalAgent        a sighting (leopard / elephant / sloth bear): stress, flee, road crossing
RangerControlAgent park office at Palatupana: central Contract-Net coordinator in the
                   centralised mode, idle otherwise

Three modes are compared on the same scenario:
  free   self-interested peer-to-peer: the finder phones every driver and all race there
  coord  centralised: the finder reports to Ranger Control, which allocates viewing spots
  peer   decentralised: the finder hosts the sighting itself, runs a local Contract-Net
         with nearby jeeps, negotiates a queue, and hands the role over when it leaves;
         a shared sightings board (blackboard) lets other jeeps avoid full sightings

Messages are FIPA-ACL: the performative, ontology and conversation id travel in the
SPADE message metadata / thread. Every message is also drawn in the 3D view.
"""
import json
import math

from spade.agent import Agent
from spade.behaviour import CyclicBehaviour, PeriodicBehaviour
from spade.message import Message
from spade.template import Template

from geometry import CORE, EDGES, HABITATS, NODES, node_dist, node_route
from world import SPECIES

DOMAIN = "localhost"
RANGER = f"ranger@{DOMAIN}"
ONTOLOGY = "yala-safari"
DECIDE_EVERY = 5.0            # simulated seconds between decisions
DETECT = 130.0                # how far a driver/tracker can spot an animal (m)
SPOT_PROB = 0.35              # chance to notice it during one decision

SLOT_MIN = 8                  # viewing slot length (min)
MAX_ETA = 600.0               # a reserved spot is not held empty for more than 10 min of driving
RELAXED_ETA = 900.0           # host's relaxed limit when too few nearby bids arrive
BID_WINDOW = 15.0             # simulated seconds to collect proposals
RADIO = 3000.0                # local radio range of a sighting host (m)
MAX_WAIT = 20 * 60            # longest queue wait a jeep accepts in a counter-offer (s)
ROUND_EVERY = 60.0            # a host re-offers free spots at most once a minute


def short(jid):
    return str(jid).split("@")[0]


def jid(name):
    return f"{name}@{DOMAIN}"


def ontology_template():
    """Only messages of this MAS's shared ontology reach the inboxes."""
    t = Template()
    t.set_metadata("ontology", ONTOLOGY)
    return t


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


def rank_bids(bids, discoverer, max_eta):
    """Award order shared by the ranger and by sighting hosts: the finder first, then
    tourists who have not seen the species, then bids within the distance limit, then the
    nearest, then the longest wait."""
    return sorted(bids.items(), key=lambda kv: (
        kv[0] != discoverer, kv[1]["seen"], kv[1]["eta"] > max_eta,
        kv[1]["eta"], -kv[1]["waited"]))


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
    def __init__(self, jid_, password, world):
        super().__init__(jid_, password)
        self.world = world
        self.hosting = {}          # animal -> host record (decentralised mode)
        self.rounds = {}           # conversation id -> animal, for rounds this jeep hosts
        self.round_no = 0
        self.epoch = None

    @property
    def body(self):
        return self.world.jeeps.get(short(self.jid))

    async def setup(self):
        self.add_behaviour(self.Drive(self.world))
        self.add_behaviour(self.Inbox(), ontology_template())

    # ------------------------------------------------------------ helpers
    def roam(self, allow_uturn=False):
        """Pick the next place to explore: a junction 1-4 km ahead in the core area,
        preferring ones that do not need turning back. In the decentralised mode the
        shared sightings board is read so that full sightings are avoided."""
        w, me = self.world, self.body
        here = EDGES[me.edge].end_node(me.dir)
        near = [n for n in CORE if 1000 < node_dist(here, n) < 4000 and n != here]
        if w.mode == "peer":
            full = [w.animals[n] for n, b in w.blackboard.items()
                    if b["status"] == "active" and w.capacity(w.animals[n]) <= 0]
            near = [n for n in near if all(
                math.hypot(NODES[n][1] - a.x, NODES[n][2] - a.y) > 400 for a in full)] or near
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

    # ------------------------------------------------------------ decentralised hosting
    def start_hosting(self, a, discoverer, queue=()):
        w, me = self.world, self.body
        self.hosting[a.name] = {"round": None, "deadline": 0.0, "bids": {}, "queue": list(queue),
                                "last_round": -1e9, "discoverer": discoverer}
        w.blackboard[a.name] = {"species": a.species, "place": w.place(a), "status": "active",
                                "host": me.name, "since": w.clock()}

    async def award(self, beh, a, jeep, rid, by):
        """Reserve a shoulder spot for `jeep` and tell it (accept-proposal)."""
        w = self.world
        spot = w.free_spot(a, ("animal",))
        if spot is None:
            return False
        spot["taken"] = jeep
        eta = w.eta(w.jeeps[jeep], a.edge, a.s)
        start, end = w.t + eta, w.t + eta + SLOT_MIN * 60
        await send(beh, w, jid(jeep), "accept-proposal",
                   {"animal": a.name, "spot": spot["id"], "slot": SLOT_MIN,
                    "say": f"spot {spot['id']} {w.clock(start)}-{w.clock(end)}"}, thread=rid)
        w.instructions.append(f"{w.clock()}  {by}: {jeep.upper()} -> {a.species} {w.place(a)}, "
                              f"spot {spot['id']}, view {w.clock(start)}-{w.clock(end)}")
        cas = w.cascades.get(a.cascade)
        if cas:
            cas["responders"].append(jeep)
        return True

    async def serve_queue(self, beh, a):
        """Queued jeeps (who accepted a counter-offer earlier) get freed spots first."""
        w, me, rec = self.world, self.body, self.hosting[a.name]
        while rec["queue"] and w.capacity(a) > 0:
            name = rec["queue"].pop(0)
            j = w.jeeps.get(name)
            if j and j.on_road and j.state == "ROAM" and a.species not in j.seen:
                await self.award(beh, a, name, f"queue-{a.name}", f"{me.name} (host)")

    async def host_round(self, beh, a):
        """Local Contract-Net: call for proposals to roaming jeeps within radio range."""
        w, me, rec = self.world, self.body, self.hosting[a.name]
        await self.serve_queue(beh, a)
        if rec["round"] or w.capacity(a) <= 0 or w.t - rec["last_round"] < ROUND_EVERY:
            return
        near = [j.name for j in w.active_jeeps()
                if j.state == "ROAM" and j.name != me.name and j.name not in rec["queue"]
                and math.hypot(j.x - a.x, j.y - a.y) < RADIO]
        rec["last_round"] = w.t
        if not near:
            return
        self.round_no += 1
        rid = f"p2p-{w.epoch}-{me.name}-{self.round_no}"
        rec.update(round=rid, deadline=w.t + BID_WINDOW, bids={})
        self.rounds[rid] = a.name
        for other in near:
            await send(beh, w, jid(other), "cfp", {"animal": a.name, "slot": SLOT_MIN, "say": ""},
                       thread=rid, log=False, beam=False)
        w.beam(me.name, near, "cfp")
        w.log(me.name, f"{len(near)} nearby jeeps", "cfp",
              f"{SLOT_MIN}-min slot at {a.species} {w.place(a)} ({w.capacity(a)} free)")
        cas = w.cascades.get(a.cascade)
        if cas:
            cas["calls"] += len(near)

    async def host_award(self, beh, a):
        """Close the round: award what fits, counter-offer a queue place to the rest."""
        w, me, rec = self.world, self.body, self.hosting[a.name]
        rid, bids = rec["round"], rec["bids"]
        rec["round"] = None
        self.rounds.pop(rid, None)
        if not a.visible or not bids:
            return
        free = w.capacity(a)
        within = sum(1 for b in bids.values() if b["eta"] <= MAX_ETA)
        limit = MAX_ETA
        if within < free and len(bids) > within:          # negotiation: host relaxes its limit
            limit = RELAXED_ETA
            w.log(me.name, "nearby jeeps", "inform",
                  f"few bids: distance limit relaxed to {RELAXED_ETA / 60:.0f} min")
        winners, losers = 0, []
        for jeep, bid in rank_bids(bids, rec["discoverer"], limit):
            ok = (bid["eta"] <= limit or jeep == rec["discoverer"]) and w.capacity(a) > 0
            if ok and await self.award(beh, a, jeep, rid, f"{me.name} (host)"):
                winners += 1
            elif not bid["seen"]:                  # no point queueing tourists who saw it
                losers.append((jeep, bid))
        holders = [j for j in w.jeeps.values() if j.spot and j.target == a.name]
        for k, (jeep, bid) in enumerate(losers):
            # counter-offer: a place in the queue with an estimated wait (constraint relaxation)
            left = [max(0.0, (j.view_until if j.state == "VIEWING" else w.t + SLOT_MIN * 60) - w.t)
                    for j in holders] or [SLOT_MIN * 60]
            wait = sorted(left)[min(k, len(left) - 1)] + (k // max(1, len(left))) * SLOT_MIN * 60
            await send(beh, w, jid(jeep), "propose",
                       {"event": "counter", "animal": a.name, "wait": round(wait),
                        "say": f"no spot now; queue place {len(rec['queue']) + k + 1}, "
                               f"about {wait / 60:.0f} min"}, thread=rid)
        if winners:
            w.event("award", f"{me.name} (host) awarded {winners} of {len(bids)} bids for "
                             f"{a.species} {w.place(a)}", a.cascade)

    async def step_down(self, beh, a, fled=False):
        """Leave the host role: hand it over to a jeep at the sighting (self-organisation),
        or cancel everything if the animal has gone."""
        w, me = self.world, self.body
        rec = self.hosting.pop(a.name)
        if rec["round"]:
            self.rounds.pop(rec["round"], None)
        board = w.blackboard.get(a.name)
        if fled or not a.visible:
            for j in w.jeeps.values():
                if j.target == a.name and j.state in ("GOING", "VIEWING") and j.name != me.name:
                    await send(beh, w, jid(j.name), "cancel",
                               {"animal": a.name, "say": "animal left, slot cancelled"})
            if board:
                board.update(status="fled", host=None)
            return
        cands = [j for j in w.jeeps.values() if j.name != me.name and j.on_road
                 and j.target == a.name and j.state in ("VIEWING", "GOING")]
        cands.sort(key=lambda j: (j.state != "VIEWING", -(j.view_until or 0)))
        queued = [n for n in rec["queue"] if w.jeeps[n].on_road]
        successor = cands[0].name if cands else (queued.pop(0) if queued else None)
        if successor is None:
            if board:
                board["host"] = None
            w.event("report", f"{me.name} leaves {a.species} {w.place(a)} with nobody to host it", a.cascade)
            return
        await send(beh, w, jid(successor), "inform",
                   {"event": "handover", "animal": a.name, "queue": queued,
                    "discoverer": rec["discoverer"],
                    "say": f"you host {a.species} now ({len(queued)} queued)"})
        if board:
            board["host"] = successor
        w.event("handover", f"{me.name} hands the {a.species} sighting over to {successor}", a.cascade)

    async def host_duties(self, beh):
        w, me = self.world, self.body
        for name in list(self.hosting):
            a, rec = w.animals[name], self.hosting[name]
            near = math.hypot(me.x - a.x, me.y - a.y) < 400
            if not a.visible or (me.target != name and not near):
                await self.step_down(beh, a)
                continue
            if rec["round"] and w.t >= rec["deadline"]:
                await self.host_award(beh, a)
            await self.host_round(beh, a)

    async def adopt_orphans(self, beh):
        """A sighting whose host vanished is adopted by a jeep standing at it."""
        w, me = self.world, self.body
        for name, b in w.blackboard.items():
            if b["status"] != "active" or name in self.hosting:
                continue
            a = w.animals[name]
            host = w.jeeps.get(b["host"]) if b["host"] else None
            if host is not None and host.on_road:
                continue
            if a.visible and math.hypot(me.x - a.x, me.y - a.y) < DETECT:
                self.start_hosting(a, discoverer=None)
                w.event("handover", f"{me.name} takes over the orphaned {a.species} sighting "
                                    f"{w.place(a)}", a.cascade)

    # ------------------------------------------------------------ perceive -> decide
    class Drive(Decide):
        async def on_decide(self):
            ag, w, me = self.agent, self.world, self.agent.body
            if ag.epoch != w.epoch:                  # new run: forget old roles
                ag.epoch, ag.hosting, ag.rounds = w.epoch, {}, {}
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
                    spot = w.free_spot_nearest(a)
                    ag.go_to(a, spot, w.rng.randint(15, 25), speeding=False)

            if w.mode == "peer":
                await ag.host_duties(self)
                await ag.adopt_orphans(self)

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
                # free-for-all: nobody tells the drivers on the way that the animal has
                # gone, so they only find out when they reach the spot
                if not a.visible and (w.mode != "free" or me.arrived or not me.stop):
                    me.arrived = False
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
                    say = {"event": "slot-done", "animal": target, "say": f"finished viewing {target}"}
                    if w.mode == "coord":
                        await send(self, w, RANGER, "inform", say)
                    elif w.mode == "peer":
                        host = w.blackboard.get(target, {}).get("host")
                        if host and host != me.name:
                            await send(self, w, jid(host), "inform", say)

    async def discovered(self, beh, a):
        w, me = self.world, self.body
        if w.mode == "free":
            # Self-interested: phone every other driver, then go there as well
            cid = w.open_cascade(me.name, a, "phone call")
            me.cascade = cid
            receivers = [j.name for j in w.active_jeeps() if j.name != me.name]
            for other in receivers:
                await send(beh, w, jid(other), "inform",
                           {"event": "radio-call", "animal": a.name, "cid": cid,
                            "say": f"{a.species} {w.place(a)}"}, log=False, beam=False)
            w.beam(me.name, receivers, "phone")
            w.cascades[cid]["calls"] = len(receivers)
            w.log(me.name, f"ALL {len(receivers)} drivers (phone)", "inform",
                  f"{a.species} spotted {w.place(a)}!")
            w.event("call", f"{me.name} phones {len(receivers)} drivers: "
                            f"{a.species} {w.place(a)}", cid)
            if me.state == "ROAM":
                spot = w.free_spot_nearest(a)
                self.go_to(a, spot, w.rng.randint(15, 25), speeding=False)
        elif w.mode == "coord":
            # Centralised: report only to Ranger Control
            cid = w.open_cascade(me.name, a, "report to ranger")
            w.event("report", f"{me.name} reports {a.species} {w.place(a)} to Ranger Control", cid)
            await send(beh, w, RANGER, "inform",
                       {"event": "sighting", "animal": a.name, "discoverer": me.name,
                        "say": f"{a.species} spotted {w.place(a)}"})
        else:
            # Decentralised: the finder hosts the sighting and offers spots to nearby jeeps
            cid = w.open_cascade(me.name, a, "local host")
            self.start_hosting(a, discoverer=me.name)
            w.event("report", f"{me.name} hosts the {a.species} sighting {w.place(a)} "
                              f"and posts it on the sightings board", cid)
            if me.state == "ROAM" and a.species not in me.seen:
                me.cascade = cid
                await self.award(beh, a, me.name, f"self-{a.name}", f"{me.name} (host)")
            await self.host_round(beh, a)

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
            sender = short(msg.sender)

            if perf == "inform" and c.get("event") == "radio-call":
                # utility: tourists pay for a leopard; worth racing if not too far
                if me.state == "ROAM" and a and a.visible and a.species not in me.seen \
                        and w.eta(me, a.edge, a.s) < 900:
                    me.cascade = c["cid"]
                    w.cascades[c["cid"]]["responders"].append(me.name)
                    spot = w.free_spot_nearest(a)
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

            elif perf == "propose" and msg.thread in ag.rounds:
                # a bid for a round this jeep hosts
                rec = ag.hosting.get(ag.rounds[msg.thread])
                if rec and rec["round"] == msg.thread:
                    rec["bids"][sender] = c

            elif perf == "propose" and c.get("event") == "counter":
                # the host offers a queue place instead of a spot: accept if worth the wait
                worth = a and a.visible and a.species not in me.seen and c["wait"] <= MAX_WAIT
                if worth and me.state == "ROAM":
                    await send(self, w, str(msg.sender), "accept-proposal",
                               {"event": "join-queue", "animal": a.name,
                                "say": f"I will wait about {c['wait'] / 60:.0f} min"},
                               thread=msg.thread)
                else:
                    await send(self, w, str(msg.sender), "reject-proposal",
                               {"event": "decline-queue", "animal": c.get("animal"),
                                "say": "too long to wait"}, thread=msg.thread,
                               log=False, beam=False)

            elif perf == "accept-proposal" and c.get("event") == "join-queue":
                rec = ag.hosting.get(c["animal"])
                if rec and sender not in rec["queue"]:
                    rec["queue"].append(sender)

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

            elif perf == "inform" and c.get("event") == "handover":
                if a and a.visible and a.name not in ag.hosting:
                    ag.start_hosting(a, c.get("discoverer"), queue=c.get("queue", []))

            elif perf == "inform" and c.get("event") == "fled":
                if a and a.name in ag.hosting:
                    await ag.step_down(self, a, fled=True)

            elif (perf == "failure" or c.get("event") == "slot-done") and a and a.name in ag.hosting:
                if perf == "failure":
                    for sp in a.spots:
                        if sp["id"] == c.get("spot") and sp["taken"] == sender:
                            sp["taken"] = None
                await ag.serve_queue(self, a)

            elif perf == "cancel":
                if me.target == c.get("animal") and me.state in ("GOING", "VIEWING"):
                    ag.leave()


# ======================================================================== ANIMAL
class AnimalAgent(Agent):
    """Reactive animal. Stress grows with jeeps standing around it and with speeding
    jeeps nearby. Past its limit it flees into the jungle and re-appears later at the
    quietest suitable habitat (adaptive). Elephants sometimes stand on the road."""

    def __init__(self, jid_, password, world, animal_name):
        super().__init__(jid_, password)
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
                say = {"event": "fled", "animal": a.name,
                       "say": f"stressed by {crowd} jeeps, fled into the jungle"}
                if w.mode == "coord":
                    await send(self, w, RANGER, "inform", say)
                elif w.mode == "peer" and w.blackboard.get(a.name, {}).get("host"):
                    await send(self, w, jid(w.blackboard[a.name]["host"]), "inform", say)
            else:
                # animals step onto the track now and then (elephants stand there most of the
                # time, a leopard crosses or walks along it in front of the jeeps)
                # a wild animal only steps out where no jeep is close, and keeps its distance
                if a.state == "VISIBLE" and w.rng.random() < sp["road_p"]                         and w.nearest_jeep(a) > 35:
                    a.state, a.road_until = "ONROAD", w.t + w.rng.randint(*sp["road_stay"])
                    w.event("road", f"{a.name} is on the road {w.place(a)}: traffic stops")
                elif a.state == "ONROAD" and (
                        (w.t >= a.road_until and w.rng.random() < 0.08)
                        or w.nearest_jeep(a) < sp["shy"]):
                    a.state = "VISIBLE"


# ======================================================================== RANGER
class RangerControlAgent(Agent):
    """Central coordinator (centralised mode only). Keeps the sightings blackboard and
    gives out viewing spots on the animal's side of the road with the Contract-Net
    Protocol (cfp -> propose/refuse -> accept/reject). Idle in the other two modes."""

    def __init__(self, jid_, password, world):
        super().__init__(jid_, password)
        self.world, self.rounds, self.round_no, self.last_rotation = world, {}, 0, None

    async def setup(self):
        self.add_behaviour(self.Control(), ontology_template())

    async def open_round(self, beh, name, discoverer=None):
        w = self.world
        a = w.animals[name]
        if not a.visible or w.capacity(a) <= 0 or \
                any(r["animal"] == name for r in self.rounds.values()):
            return
        roaming = [j.name for j in w.active_jeeps() if j.state == "ROAM"]
        if not roaming:
            return
        self.round_no += 1
        rid = f"cnp-{w.epoch}-{self.round_no}"
        self.rounds[rid] = {"animal": name, "deadline": w.t + BID_WINDOW, "bids": {},
                            "discoverer": discoverer}
        for jeep in roaming:
            await send(beh, w, jid(jeep), "cfp",
                       {"animal": name, "slot": SLOT_MIN, "say": ""},
                       thread=rid, log=False, beam=False)
        w.beam("ranger", roaming, "cfp")
        w.log("ranger", f"{len(roaming)} jeeps", "cfp",
              f"{SLOT_MIN}-min viewing slot at {a.species} {w.place(a)} "
              f"({w.capacity(a)} free)")
        w.blackboard[name] = {"species": a.species, "place": w.place(a), "status": "active",
                              "host": "ranger", "since": w.clock()}

    async def award(self, beh, rid):
        w = self.world
        r = self.rounds.pop(rid)
        a = w.animals[r["animal"]]
        if not a.visible:
            return
        ranked = rank_bids(r["bids"], r["discoverer"], MAX_ETA)
        winners, losers = 0, []
        for jeep, bid in ranked:
            spot = w.free_spot(a, ("animal",))
            too_far = bid["eta"] > MAX_ETA and jeep != r["discoverer"]
            if spot is None or w.capacity(a) <= 0 or too_far:
                losers.append(jeep)
                continue
            spot["taken"] = jeep
            winners += 1
            start = w.t + bid["eta"]
            end = start + SLOT_MIN * 60
            await send(beh, w, jid(jeep), "accept-proposal",
                       {"animal": a.name, "spot": spot["id"], "slot": SLOT_MIN,
                        "say": f"spot {spot['id']} {w.clock(start)}-{w.clock(end)}"},
                       thread=rid)
            w.instructions.append(f"{w.clock()}  ranger: {jeep.upper()} -> {a.species} {w.place(a)}, "
                                  f"spot {spot['id']}, view {w.clock(start)}-{w.clock(end)}")
            cas = w.cascades.get(a.cascade)
            if cas:
                cas["responders"].append(jeep)
        for jeep in losers:
            await send(beh, w, jid(jeep), "reject-proposal",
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
                                await send(self, w, jid(sp["taken"]), "cancel",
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
