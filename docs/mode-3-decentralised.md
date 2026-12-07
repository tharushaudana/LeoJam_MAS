# Mode 3: Decentralised (peer-to-peer sighting hosts)

**One line for the viva:** there is no ranger. The jeep that finds an animal becomes the **host** of that sighting. It runs its **own small Contract-Net** with jeeps nearby, **negotiates** queue places when spots run out, and **hands the role over** when it leaves. A shared **sightings board** lets every jeep avoid full sightings. Coordination happens with no central point of failure.

Slide numbers refer to `Asoka notes/Multi Agent Systems-2026.pptx`.

---

## 1. What happens (step by step)

1. **Spot and host.** The finder becomes the **host** of the sighting and posts it on the **sightings board** (blackboard): species, place, status `active`, host name. As a reward it takes the first spot itself.
2. **Local call for proposals.** The host sends a `cfp` only to **roaming jeeps within 3 km** (radio range), not the whole park.
3. **Bid.** Each nearby jeep decides for itself and replies `propose` (ETA, whether its tourists have seen the species, how long it has waited) or `refuse` (busy).
4. **Select.** After 15 seconds the host ranks the bids with the same fair rule as the ranger:
   1. the finder first;
   2. tourists who have not seen the species;
   3. jeeps within the distance limit;
   4. the nearest;
   5. the longest wait.
5. **Award.** The host sends `accept-proposal` with a named spot and time window. It never awards more spots than the animal's comfort limit (leopard 3, elephant 5, sloth bear 2).
6. **Negotiate.**
   - **Host relaxes:** if too few nearby jeeps bid, the host relaxes its distance limit from 10 to 15 minutes, so farther jeeps can still win.
   - **Counter-offer:** a losing jeep whose tourists have not seen the species gets a `propose` (`counter`): *"no spot now; queue place 2, about 9 min"*.
   - **Jeep decides:** it replies `accept-proposal` (`join-queue`) if the wait is 20 minutes or less, otherwise `reject-proposal`.
7. **Serve the queue.** When a viewer sends `inform` (`slot-done`) or a winner sends `failure`, the host gives the freed spot to the first jeep in the queue. The host re-offers free spots at most once a minute.
8. **Handover.** When the host drives away, it sends `inform` (`handover`) with the queue to a jeep still at the sighting, which becomes the new host. The board is updated.
9. **Adopt orphans.** If a host disappears without a handover (for example, it left the park), any jeep standing at that animal **adopts** the sighting.
10. **Animal leaves.** The animal sends `inform` (`fled`) to the current host, which sends `cancel` to every slot holder and marks the board `fled`.
11. **Use the board.** While roaming, every jeep reads the board and **avoids heading to full sightings**.

**Useful output:** the same per-jeep slot instructions as Mode 2, now signed by whichever jeep was host, plus the live sightings board (Allocations tab).

---

## 2. Agents in this mode

| Agent | Role |
|---|---|
| **JeepAgent** (x40) | **Peers.** Any jeep can be a **contractor** (bidder) or a **manager** (host). Slide 129: *"agents can act as both managers and contractors."* |
| **AnimalAgent** (x6) | Reactive. It tells the current host when it flees. |
| **RangerControlAgent** | **Idle.** No central decision maker. |

---

## 3. Architecture and coordination type

| Lecture term | Fits? | Reason |
|---|---|---|
| **Decentralised (Peer-to-Peer)** (slide 132) | **Yes** | *"Autonomous agents communicate and negotiate directly with one another without a central bottleneck... This is a real MAS solution."* |
| Orchestration / Hierarchical (slide 132) | No | There is no permanent master. The host role is **temporary**, **local** (one sighting) and **passes between peers**. |
| **Contracting / Contract-Net Protocol** (slide 129) | **Yes** | Each host is a short-lived manager running a local CNP. |
| **Blackboard** (slide 120) | **Yes** | The sightings board shares information, not control. It is *"accessible to many agents at once... any agent can get access to partial solutions."* |

---

## 4. The three essential features of MAS (slide 118)

| Feature | Present? | Explanation |
|---|---|---|
| **Communication** (slides 119-124) | **Yes, all three modes** | **Peer-to-peer:** host and bidder, handover. **Broadcasting:** `cfp`, but only within 3 km. **Blackboard:** the sightings board. FIPA-ACL speech acts with an ontology and a conversation id, as in Mode 2. |
| **Coordination** (slides 125-129) | **Yes, distributed** | It achieves the same goals as on slide 126 (no chaos, no waste, the global capacity limit is respected, the right jeep gets the spot) **without** a coordinator. Each sighting is coordinated locally by its host. |
| **Negotiation** (slide 130) | **Yes** | Slide 130: *"both parties relax their constraints."* The **host** relaxes from "a spot now" to "a queue place later", and its distance limit from 10 to 15 min. The **jeep** relaxes from "view now" to "wait up to 20 min". The conflict (more jeeps than spots) is resolved by consensus (`accept-proposal` / `reject-proposal`) instead of by racing. It is **cooperative** negotiation. |

---

## 5. Complex-system behaviours (slides 6-17, 85, 131, 141)

| Concept | Where you see it |
|---|---|
| **Self-organisation** (slides 12, 141) | Nobody assigns hosts. A host appears when an animal is found, **passes the role on** when it leaves, and orphaned sightings are **adopted**. The structure reorganises itself. |
| **No single point of failure / robustness** (slides 85, 128) | If one host leaves, another takes over. Losing one jeep never stops the system, unlike the ranger in Mode 2. |
| **Loosely coupled** (slide 78) | Jeeps join and leave the park at any time. Connections (host to bidder) last only for one sighting. |
| **Emergent property** (slides 10-11) | A park-wide fair rotation and the absence of jams emerge from many **local** agreements. No agent has the global picture. |
| **Butterfly effect, directed** (slide 131) | *Communication carries the water, coordination directs it, negotiation finds the lower-stream tanks.* The sighting spreads, the host directs only 3 jeeps to it, and negotiation sends the rest to a queue or elsewhere (by reading the board). |
| **Adaptation** (slide 12) | Host relaxation, re-routing away from full sightings, and the animal re-appearing at quiet habitats. |

---

## 6. Results (3-hour morning, 40 jeeps, seed 7; `python app.py --headless`)

| KPI | Free | Centralised | **Decentralised** |
|---|---:|---:|---:|
| Peak jeeps at one animal | 17 | 7 | **7** |
| Animals fled | 9 | 0 | **0** |
| Crowded minutes | 136 | 63 | **46** |
| Speeding trips | 125 | 0 | **0** |
| Wasted trips | 78 | 0 | **0** |
| Jeep-minutes stuck in traffic | 1148 | 743 | **582** |
| Tourists who saw a leopard | 98% | 100% | **100%** |
| Logged ACL messages | 23 | 11 173 | **7 634** |

Protocol activity in the same run:
- 269 local `cfp` rounds and 260 awards
- 77 handovers and 3 orphan adoptions
- 62 jeeps joined a queue after a counter-offer
- 1 distance relaxation

**How to read it:**
- The decentralised mode keeps every benefit of central control: no fleeing, no speeding, no wasted trips, and every tourist sees a leopard.
- It needs **about a third fewer messages**, because `cfp` goes only to nearby jeeps.
- It has **fewer crowded and stuck minutes**, because jeeps read the board and avoid full sightings.

*(The centralised and free numbers come from the earlier comparison run. Re-run all three modes together before submitting so that every column uses the same code.)*

---

## 7. Strengths and honest limits

| Strengths | Limits |
|---|---|
| No central point of failure, so it self-heals through handover and adoption | A host must stay close to the animal; if it leaves with nobody there, the sighting waits for adoption |
| Scales: messages stay local (3 km) | Within one round, negotiation is **one step** (offer, counter, accept/reject), not long multi-round bargaining |
| Real negotiation with constraint relaxation | Duplicate reports are prevented by a shared "already known" flag in the simulation; in reality two drivers could report at the same moment (a tie-break rule on the board would settle it) |
| Realistic: drivers only know their surroundings and the board | |

---

## 8. Likely viva questions

**Q: Where is the decentralisation if a host decides?**
The host is any jeep, only for one sighting, only while it is there, and the role moves between peers. There is no permanent master, and the system keeps working if any agent leaves. Slide 129: agents act as both managers and contractors.

**Q: Where exactly is negotiation?**
When there are more bidders than spots, the host counter-offers a queue place with an estimated wait. The jeep accepts if the wait is 20 minutes or less, otherwise it rejects. The host also relaxes its distance limit when too few nearby jeeps bid. Both parties relax constraints (slide 130).

**Q: What stops two hosts from giving out 6 spots for one leopard?**
The spots belong to the animal, not the host. A host claims a spot in the shared environment before sending the award, so the total can never exceed the comfort limit.

**Q: What if the host leaves?**
It hands over to a jeep still viewing or going there, or to the first jeep in the queue. If it vanishes, a jeep at the animal adopts the sighting from the board.

**Q: Why is the blackboard not a central controller?**
It only stores information (what, where, who hosts). It never decides anything. Each jeep reads it and decides for itself (slide 120).

**Q: Which mode is best?**
Mode 3. It gives the same protection for the animals as central control, with fewer messages, no single point of failure, and real negotiation. Slide 132 calls peer-to-peer "a real MAS solution".
