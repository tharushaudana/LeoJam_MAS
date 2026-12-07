# Mode 1: Free-for-all (the baseline)

**One line for the viva:** this is how Yala works today. Every driver is self-interested, a sighting is broadcast by phone to everyone, and nobody controls who goes where. No single driver wants a jam, but a jam *emerges*.

Slide numbers refer to `Asoka notes/Multi Agent Systems-2026.pptx`.

---

## 1. What happens (step by step)

1. **Roam.** 40 jeep agents drive the real Yala road network looking for animals for their tourists.
2. **Spot.** A jeep passes within about 130 m of an animal and notices it.
3. **Broadcast.** The finder phones **every** other driver: an `inform` message (`radio-call`) to all 39 jeeps (the red beam in the 3D view).
4. **Decide alone.** Each receiver decides for itself with a simple utility. *My tourists have not seen this species yet, and I can reach it in under 15 minutes, so I go.*
5. **Race.** Everyone who says yes drives there fast (a speeding trip) and parks anywhere: on the animal's side, the far side, or even the middle of the road.
6. **Jam.** Too many jeeps gather. The animal's stress rises above its comfort limit (leopard 3, elephant 5, sloth bear 2) and it **flees**.
7. **Waste.** Jeeps still on the way arrive at an empty spot (a wasted trip). The animal re-appears later somewhere quieter.

---

## 2. Agents in this mode

| Agent | Type | Behaviour |
|---|---|---|
| **JeepAgent** (x40) | Self-interested, goal-driven | Roams (proactive), reacts to sightings and calls (reactive), maximises its own tourists' satisfaction |
| **AnimalAgent** (x6) | Reactive | Stress rises with the crowd and with speeding jeeps; it flees past a limit and re-appears at the quietest suitable habitat |
| **RangerControlAgent** | Idle | Exists but does nothing: there is **no coordinator** in this mode |

**Agent characteristics shown** (slide 33):
- **Situatedness:** each agent is bound to the Yala road map.
- **Autonomy:** no one tells a driver what to do.
- **Reactive:** a jeep answers a call and an animal flees.
- **Proactive:** jeeps roam to search without being told.
- **Sociability:** drivers communicate, but they do not cooperate.

---

## 3. The three essential features of MAS (slide 118)

| Feature | Present? | Explanation |
|---|---|---|
| **Communication** (slides 119-124) | **Yes, but only broadcasting** | FIPA-ACL `inform` speech act sent to all drivers. Of the three modes on slide 120 (peer-to-peer, broadcasting, blackboard), only **broadcasting** is used, like a radio or phone tree. |
| **Coordination** (slides 125-129) | **No** | Nobody controls how many go. This is the "morning party" example on slide 125: without coordination everyone brings sandwiches. Here, *everyone brings a jeep to the same leopard*. Slide 126 says coordination prevents chaos, avoids wasted resources and satisfies global constraints. All three fail here. |
| **Negotiation** (slide 130) | **No** | No one relaxes anything. Every driver takes the best spot for themselves, so conflicts are never resolved. They only end when the animal leaves. |

**Key point:** *communication alone cannot guarantee the quality of a solution* (slide 125). This mode proves it. Drivers talk to each other, and the result is still chaos.

---

## 4. Complex-system behaviours you can show (slides 6-17, 111, 131)

| Concept | Where you see it |
|---|---|
| **Butterfly effect** (slides 11, 17, 131) | One small event (one driver's phone call) causes a big effect in a remote place: 15 to 30 jeeps converge, the leopard flees, and dozens of trips are wasted. The cascade panel traces it from the call through the responders to the flee. Interconnection (everyone has a phone) makes it *necessary*; distribution (jeeps scattered across the park) makes it *sufficient*. |
| **Emergent property** (slides 10-11, 16) | The **leopard jam** is a global property that no single agent intended or computed. Each decision is reasonable on its own (*my tourists want a leopard*), and together they produce a jam. |
| **Tragedy of the commons** (shared resource) | The animal's calm is a shared resource. Each driver takes a little more of it until it is gone, and the animal flees for everyone. |
| **Uncertainty / dynamic** (slides 6, 13) | Drivers race to an animal that may have left before they arrive, which shows up as wasted trips. |
| **Adaptation** (slide 12) | The animal adapts: after fleeing it re-appears at the *quietest* suitable habitat. |

---

## 5. Results (3-hour morning, 40 jeeps; `python app.py --headless`)

| KPI | Seed 7 | Seed 11 |
|---|---:|---:|
| Peak jeeps at one animal | 17 | 29 |
| Animals fled | 9 | 9 |
| Speeding trips | 125 | 157 |
| Wasted trips (animal gone) | 78 | 109 |
| Tourists who saw a leopard | 98% | 95% |
| Logged messages (each call reaches all 39 drivers) | 23 | 21 |

**How to read it:** very few messages, but the worst outcome for the animals and the park. This is cheap communication with zero coordination.

---

## 6. Why we keep this mode

It is the **control group**. The centralised and decentralised modes are judged by how much they improve on these numbers: fewer animals fleeing, no speeding and no wasted trips, while still giving tourists a leopard.

---

## 7. Likely viva questions

**Q: Is this even a MAS if there is no coordination?**
Yes. It has multiple autonomous, situated agents that communicate (slide 78: *a loosely coupled network of agents that interact*). It is a *competitive* MAS. It lacks two of the three essential features (coordination and negotiation), and that is exactly why it fails.

**Q: Where is the butterfly effect?**
A single `inform` from one jeep makes up to 30 other jeeps change their plans, and an animal kilometres away flees. You can follow it in the cascade panel or on the red phone beam.

**Q: Why not just ban phones?**
Removing communication does not create coordination. Tourists would then miss leopards. The other two modes keep communication but add coordination (the Contract-Net Protocol) and negotiation.

**Q: What is emergent here?**
The jam. There is no "jam" rule in the code. It comes only from many local decisions on a narrow road.
