# Mode 2: Centralised (Ranger Control orchestration)

**One line for the viva:** the finder no longer phones everyone. It reports to **Ranger Control**, a single coordinator agent that gives out a limited number of viewing slots using the **Contract-Net Protocol**. The jam disappears, but the system now depends on one central agent.

Slide numbers refer to `Asoka notes/Multi Agent Systems-2026.pptx`.

---

## 1. What happens (step by step)

1. **Roam.** The 40 jeep agents explore the park on their own, as before.
2. **Spot and report.** The finder sends one `inform` (`sighting`) **only to Ranger Control** (peer-to-peer). There is no phone broadcast.
3. **Call for proposals.** The ranger sends a `cfp` to every **roaming** jeep: *"8-minute viewing slot at the leopard, N spots free."*
4. **Bid.** Each jeep decides for itself:
   - it is free, so it replies with `propose`, giving its ETA, whether its tourists have already seen this species, and how long it has been in the park;
   - or it is busy, so it replies with `refuse`.
5. **Select.** After a 15-second bidding window the ranger ranks the bids with fixed criteria (slide 129, "the manager uses certain criteria"):
   1. the finder first (a reward for reporting);
   2. tourists who have **not** seen this species;
   3. jeeps within 10 minutes of driving;
   4. the nearest;
   5. the longest wait.
6. **Award.** Winners get `accept-proposal` with a named spot and a time window (for example *"spot 2, 07:14-07:22"*). The others get `reject-proposal`. The number of spots is **never more than the animal's comfort limit** (leopard 3, elephant 5, sloth bear 2).
7. **View and release.** The winner drives at normal speed, views for 8 minutes, and then sends `inform` (`slot-done`). The ranger opens a new round for the freed spot.
8. **Exceptions.**
   - If a winner can no longer come, it sends `failure` and the spot is re-offered.
   - If the animal leaves, the animal agent sends `inform` (`fled`) to the ranger, which sends `cancel` to every jeep holding a slot.
   - Every simulated minute the ranger re-offers any free spots (rotation).
9. **Park rule.** Jeeps slow down near animals. Jeeps without a slot drive past instead of stopping.

**Useful output:** the ranger's **slot allocations** (Allocations tab), a per-jeep instruction list such as *"J12 -> leopard at Gonagala, spot 2, view 07:14-07:22"*. The Department of Wildlife Conservation could use this list directly.

---

## 2. Agents in this mode

| Agent | Role |
|---|---|
| **RangerControlAgent** (x1) | **Manager / orchestrator.** It keeps the sightings board, runs every Contract-Net round, and decides every award. |
| **JeepAgent** (x40) | **Contractors.** They are still autonomous: each decides where to roam, whether to bid, and its own ETA. They never deal with each other. |
| **AnimalAgent** (x6) | Reactive, as before. It tells the ranger when it flees. |

---

## 3. Architecture and coordination type

| Lecture term | Fits? | Reason |
|---|---|---|
| **Orchestration (Centralised)** (slide 132) | **Yes** | *"A single master/supervisor agent identifies tasks and coordinates all sub-agents."* Every sighting goes through the ranger, and only the ranger awards slots. |
| Hierarchical (Supervisor-Worker) (slide 132) | No | The ranger does not break a job into sub-tasks for specialised workers, and it does not review the quality of their output. All jeeps are identical. |
| **Organisational coordination** (slide 128) | **Yes** | A master-slave structure: the ranger decides and the jeeps follow the award. |
| **Contracting / Contract-Net Protocol** (slide 129) | **Yes** | The manager advertises (`cfp`), contractors bid (`propose`), and the manager selects (`accept-proposal` / `reject-proposal`). |

**Nuance for the viva:** the ranger orchestrates only the **allocation of viewing slots**. The jeeps still roam, spot animals, and choose whether to bid on their own. So this is orchestrated coordination of autonomous agents, not a remote control.

---

## 4. The three essential features of MAS (slide 118)

| Feature | Present? | Explanation |
|---|---|---|
| **Communication** (slides 119-124) | **Yes, rich** | FIPA-ACL speech acts: `inform`, `cfp`, `propose`, `refuse`, `accept-proposal`, `reject-proposal`, `failure`, `cancel`. Each message carries a performative, an **ontology** (`yala-safari`) and a **conversation id** (the thread), and agents filter messages with SPADE templates. Modes used (slide 120): **peer-to-peer** (jeep to ranger), **broadcasting** (`cfp` to all roaming jeeps), and a **blackboard** (the ranger's sightings board). |
| **Coordination** (slides 125-129) | **Yes, strong** | It does everything slide 126 lists. **Prevents chaos:** no racing. **Avoids waste:** no wasted trips. **Satisfies a global constraint:** never more than 3 jeeps parked at a leopard. **Matches the correct agent to the correct task:** unseen tourists first, nearest next. **Synchronises behaviour:** jeeps take turns through timed slots. |
| **Negotiation** (slide 130) | **Weak** | Contract-Net bidding is one round: offer, bid, decide. Nobody **relaxes** a constraint. If a jeep loses, it simply waits for the next round. This gap is one reason Mode 3 exists. |

---

## 5. Complex-system behaviours (slides 6-17, 131)

| Concept | Where you see it |
|---|---|
| **Butterfly effect, controlled** (slide 131) | The same sighting still spreads across the park, but coordination *directs the water* (slide 131). The flood (the jam) becomes a controlled flow of 3 jeeps at a time. |
| **Emergent property** | A **fair rotation** emerges: over the morning, almost every tourist sees a leopard, although no jeep plans for that. |
| **Far from equilibrium / adaptation** (slide 12) | When an animal flees or a jeep fails, the ranger cancels the slots or re-offers the spot, and the system settles into a new valid allocation. |
| **Loss of robustness** (slides 85, 128) | Slide 128 warns that organisational coordination *"does not scale well and may involve bottlenecks and central points of failure."* If the ranger is down, nobody gets a slot. |

---

## 6. Results (3-hour morning, 40 jeeps; `python app.py --headless`)

| KPI | Seed 7: Free | Seed 7: **Centralised** | Seed 11: Free | Seed 11: **Centralised** |
|---|---:|---:|---:|---:|
| Peak jeeps at one animal | 17 | **7** | 29 | **7** |
| Animals fled | 9 | **0** | 9 | **0** |
| Crowded minutes | 136 | **63** | 90 | **54** |
| Speeding trips | 125 | **0** | 157 | **0** |
| Wasted trips | 78 | **0** | 109 | **0** |
| Jeep-minutes stuck in traffic | 1148 | **743** | 570 | **541** |
| Tourists who saw a leopard | 98% | **100%** | 95% | **100%** |
| Logged ACL messages | 23 | 11 173 | 21 | 9 973 |

**How to read it:**
- Coordination costs messages (about 10 000 instead of about 20), but it removes fleeing, speeding and wasted trips.
- Every tourist still sees a leopard.
- The peak of 7 includes passing traffic slowed near the animal. Only 3 jeeps are **parked** there at any time.

---

## 7. Strengths and weaknesses

| Strengths | Weaknesses |
|---|---|
| Simple to explain and to audit: one agent decides everything | **Single point of failure** (slide 128) |
| Global view, so it is easy to satisfy the global constraint | **Bottleneck:** every report and every decision goes through one agent |
| Fair, rule-based allocation | **Heavy messaging:** `cfp` to every roaming jeep, even jeeps far away |
| Produces a clean allocation list for park staff | **Unrealistic knowledge:** one office would need live data on every jeep |
| | **Little negotiation:** losers cannot bargain; they only wait |

These weaknesses lead to **Mode 3 (Decentralised, peer-to-peer)**, which slide 132 calls *"a real MAS solution"*.

---

## 8. Likely viva questions

**Q: Is this orchestration or hierarchical?**
Orchestration (slide 132). There is one master agent and no task decomposition. It does not review output quality and does not use specialised workers.

**Q: Where is the Contract-Net Protocol?**
`cfp`, then `propose` / `refuse`, then `accept-proposal` / `reject-proposal`. The ranger is the manager and the jeeps are contractors (slide 129). `failure` and `slot-done` close the contract.

**Q: Why does the finder get the first slot?**
As an incentive. Without a reward, a self-interested driver would prefer to phone friends rather than report.

**Q: If the ranger controls everything, are the jeeps still agents?**
Yes. They are autonomous and situated. They roam, spot animals, compute their own ETA, and decide whether to bid. The ranger only controls a shared, scarce resource: the viewing spots.

**Q: What if the ranger crashes?**
Then nobody gets slots. That is the central point of failure on slide 128, and it is why we built the decentralised mode.

**Q: Is there negotiation here?**
Only weakly. Contract-Net bidding is a single round without constraint relaxation. Real negotiation (slide 130), where both parties relax their constraints, is added in Mode 3.
