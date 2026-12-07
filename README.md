# 🐆 LeoJam MAS

### Multi-Agent Coordination of Safari Jeeps to Prevent Leopard Jams in Yala National Park

A **multi-agent system** in which safari jeeps, wild animals and a park ranger office act as independent agents on the **real road network of Yala National Park (Block 1)**. It compares the way safaris run today (drivers phone each other and race to every sighting) with a **Ranger Control agent** that hands out viewing slots through the **Contract-Net Protocol**.

Built with **[SPADE](https://github.com/javipalanca/spade)** (Smart Python Agent Development Environment, XMPP-based, FIPA-ACL messages).

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![SPADE](https://img.shields.io/badge/Agents-SPADE%204.2.1-2E7D32)
![FIPA-ACL](https://img.shields.io/badge/Messages-FIPA--ACL-8B4513)
![Three.js](https://img.shields.io/badge/3D-Three.js-000000?logo=threedotjs)
![OSM](https://img.shields.io/badge/Map-OpenStreetMap-7EBC6F?logo=openstreetmap&logoColor=white)

![Contract-Net round on the real Yala map](screenshots/07-coord-cnp.png)

---

## Why this problem?

Yala is Sri Lanka's most visited national park and has one of the highest leopard densities in the world. On a busy day hundreds of safari jeeps enter through Palatupana. When one driver spots a leopard, a phone call spreads the news and dozens of jeeps race to the same spot, speeding on dirt tracks, double-parking and blocking the road. The result is the well-known **"leopard jam"**: the animal is stressed and leaves, most tourists arrive too late, and the tracks stay blocked for everyone else.

<table>
<tr>
<td colspan="3"><img src="screenshots/problem/dailymirror-overcrowded.jpg" alt="Jeeps crowding a leopard on a Yala track"><br><sub>"Yala National Park overcrowded again", <i>Daily Mirror</i> (Sri Lanka)</sub></td>
</tr>
<tr>
<td width="33%"><img src="screenshots/problem/dailyft-yala-debacle.jpg" alt="Jeeps blocking a leopard"><br><sub><a href="https://www.ft.lk/columns/The-Yala-debacle-and-the-need-for-accountability/4-741543">"The Yala debacle and the need for accountability"</a>, <i>Daily FT</i></sub></td>
<td width="33%"><img src="screenshots/problem/dailyft-wnps.jpg" alt="A leopard crossing between jeeps"><br><sub>"WNPS encourages wildlife photographers to look at Yala through a different lens", <i>Daily FT</i></sub></td>
<td width="33%"><img src="screenshots/problem/dailyft-unethical-behaviour.jpg" alt="Ranger directing a jeep jam"><br><sub>"Unethical behaviour at natural attractions: Who's to blame?", <i>Daily FT</i></sub></td>
</tr>
</table>

Further reading:
[Mongabay (2026): In Sri Lanka, animals pay the price for overcrowding and speeding jeeps](https://news.mongabay.com/2026/04/in-sri-lanka-animals-pay-the-price-for-overcrowding-and-speeding-jeeps/) ·
[CSF report: Spotting the Problem, Yala (2025)](https://www.csf-asia.org/wp-content/uploads/2025/02/CSF-Report-Spotting-the-Problem_Yala_20250219.pdf) ·
[SLTDA visitor management report (2025)](https://sltda.gov.lk/storage/common_media/Final%20Report%20VM%20Sri%20Lanka%20-%20Final%20Dec%202025%20-%20Vol%201.pdf) ·
[Ceylon Journal of Science 53(2)](https://reference-global.com/article/10.4038/cjs.v53i2.8289).
Photos belong to their publishers and are shown here for academic illustration only.

Each driver acts rationally for their own tourists, yet together they produce a bad outcome for all. This is a natural multi-agent problem: the jam is an **emergent** property, and a single phone call triggers a **butterfly effect** across the park. The system asks: *can coordination between the same self-interested agents give every tourist a sighting while keeping the animal calm?*

## Features

| | |
|---|---|
| **Real park map** | Boundary, 268 safari tracks (188 km), 192 junctions, waterholes, rock outcrops and coastline from OpenStreetMap |
| **Three agent types** | 40 JeepAgents (10-80), 6 AnimalAgents, 1 RangerControlAgent, all running in SPADE with their own behaviours |
| **FIPA-ACL messaging** | `inform`, `cfp`, `propose`, `refuse`, `accept-proposal`, `reject-proposal`, `cancel`, `failure` with ontology and conversation ids |
| **Two modes, same scenario** | *Free-for-all* (phone broadcast, no coordinator) vs *Coordinated* (Ranger Control and Contract-Net) with the same random seed |
| **Contract-Net Protocol** | The ranger opens a call for proposals, jeeps bid with ETA and history, the ranger awards shoulder parking spots and time slots |
| **Butterfly-effect tracing** | Every sighting becomes a cause-and-effect chain: phone call → jeeps racing → crowd → animal flees → wasted trips → jam minutes |
| **Road-bound physics** | Intelligent Driver Model, keep-left traffic, pulling aside for oncoming jeeps, three-point turns, reversing out of deadlocks |
| **Animal behaviour** | Stress grows with the crowd and with speeding jeeps; over the limit the animal flees and hides; elephants block the road |
| **Live 3D view** | Zoomable Three.js scene with message beams between agents, follow-a-jeep camera and a performance mode for low-end PCs |
| **KPI comparison** | Peak crowd, animals fled, speeding, wasted trips, jam minutes, % of tourists who saw a leopard |

## Screenshots

<table>
<tr>
<td width="50%"><b>Jeeps entering at the real Palatupana gate</b><br><img src="screenshots/01-gate-entry.png" alt="Gate"></td>
<td width="50%"><b>Butterfly effect: one phone call reaches every driver</b><br><img src="screenshots/03-phone-call-broadcast.png" alt="Phone call"></td>
</tr>
<tr>
<td width="50%"><b>Free-for-all: a leopard jam forms (red badge, over the limit)</b><br><img src="screenshots/04-free-leopard-jam.png" alt="Leopard jam"></td>
<td width="50%"><b>Free-for-all: cause-and-effect chains in the panel</b><br><img src="screenshots/05-free-butterfly-chain.png" alt="Butterfly chain"></td>
</tr>
<tr>
<td width="50%"><b>Coordinated: the sighting is reported only to Ranger Control</b><br><img src="screenshots/06-coord-report-to-ranger.png" alt="Report"></td>
<td width="50%"><b>Coordinated: every animal at or under its comfort limit</b><br><img src="screenshots/02-overview.png" alt="Overview"></td>
</tr>
<tr>
<td width="50%"><b>Coordinated: jeeps parked on the shoulder within the limit</b><br><img src="screenshots/08-coord-shoulder-viewing.png" alt="Viewing"></td>
<td width="50%"><b>Ranger Control instructions (system output)</b><br><img src="screenshots/09-ranger-instructions.png" alt="Ranger"></td>
</tr>
<tr>
<td width="50%"><b>FIPA-ACL message space</b><br><img src="screenshots/10-acl-messages.png" alt="Messages"></td>
<td width="50%"><b>Free-for-all vs Coordinated on the same scenario</b><br><img src="screenshots/11-compare.png" alt="Compare"></td>
</tr>
</table>

## Results

Three-hour morning session (06:00-09:00), 40 jeeps, same scenario in both modes (`python app.py --headless`):

| KPI | Seed 7: Free | Seed 7: Coordinated | Seed 11: Free | Seed 11: Coordinated |
|---|---:|---:|---:|---:|
| Peak jeeps at one animal | 17 | **7** | 29 | **7** |
| Animals fled | 9 | **0** | 9 | **0** |
| Crowded minutes | 136 | **63** | 90 | **54** |
| Speeding trips | 125 | **0** | 157 | **0** |
| Wasted trips (animal gone on arrival) | 78 | **0** | 109 | **0** |
| Jeep-minutes stuck in traffic | 1148 | **743** | 570 | **541** |
| Tourists who saw a leopard | 98% | **100%** | 95% | **100%** |
| Tourists who saw any animal | 100% | 100% | 100% | 100% |
| ACL messages | 23 | 11 173 | 21 | 9 973 |

Coordination costs messages (about 10 000 instead of 20) but removes speeding, wasted trips and fleeing animals, and still gives every tourist a leopard. The peak of 7 jeeps in coordinated mode includes passing traffic held up near the animal; only 3 jeeps are parked there at any time.

The **Compare** tab in the screenshot comes from a live browser run, so its numbers differ slightly: there, coordinated mode had more crowded minutes and stuck minutes, because animals stay in place instead of fleeing and through-traffic keeps passing them. Fleeing, speeding and wasted trips drop to (almost) zero in every run.

The behaviour parameters (animal stress limits, driver rules, slot length) are modelling assumptions, not field measurements.

## Architecture

```
        ┌────────────────────────────────────────────┐
Browser │  3D view (Three.js) + panels  (static/)     │
        └──────────────────────┬─────────────────────┘
                               │ JSON API  /api/state  /api/reset  /api/call
        ┌──────────────────────▼─────────────────────┐
        │  aiohttp server + simulation clock (app.py)│
        └──────────────────────┬─────────────────────┘
                               │
  ┌────────────────────────────▼──────────────────────────────┐
  │  SPADE agents (agents.py)  ◀── XMPP / FIPA-ACL ──▶         │
  │   JeepAgent ×40   AnimalAgent ×6   RangerControlAgent ×1   │
  └────────────────────────────┬──────────────────────────────┘
                               │ perceive / act
  ┌────────────────────────────▼──────────────────────────────┐
  │  Environment (world.py): roads, physics, animals, KPIs     │
  │  Real map (geometry.py + data/yala_network.json from OSM)  │
  └───────────────────────────────────────────────────────────┘
```

| Agent | Count | Goal and behaviour |
|---|---:|---|
| **JeepAgent** | 10-80 | Driver and tourists. Perceives animals within 130 m, decides every 5 s. Free mode: phones all drivers and races to any sighting. Coordinated mode: reports to the ranger and bids for viewing slots |
| **AnimalAgent** | 6 | Leopard ×3 (rests on rock outcrops), elephant ×2 and sloth bear (at waterholes). Stress rises with crowd size and noisy speeding jeeps; flees and hides at the quietest habitat; elephants walk onto the road |
| **RangerControlAgent** | 1 | Palatupana office. Keeps a sightings blackboard, runs Contract-Net rounds, awards shoulder spots within each species' comfort limit, cancels slots when an animal leaves |

### Contract-Net round (coordinated mode)

```
JeepAgent (finder) ── inform(sighting) ──────────▶ RangerControl
RangerControl ─────── cfp(animal, 8-min slot) ───▶ all roaming jeeps
JeepAgent ─────────── propose(eta, seen, waited) ▶ RangerControl      (or refuse: busy)
RangerControl ─────── accept-proposal(spot A+0, 07:12-07:20) ▶ winners
RangerControl ─────── reject-proposal ───────────▶ the rest (bid again next round)
JeepAgent ─────────── inform(slot-done) ─────────▶ RangerControl  → next round
AnimalAgent ───────── inform(fled) ──────────────▶ RangerControl  → cancel to holders
```

Award order: the jeep that reported the animal, then tourists who have not seen it yet, then the nearest (no spot is held empty for more than 10 minutes of driving), then the longest wait.

## MAS theory shown

| Concept (lecture) | Where it appears |
|---|---|
| **Communication**: FIPA-ACL, speech acts | Every message has a performative, ontology and conversation id; see the message space |
| **Peer-to-peer, broadcast, blackboard** | Jeep → ranger reports; free-mode phone broadcast; ranger's sightings blackboard |
| **Coordination** | Ranger Control allocates spots and time slots; compare with the uncoordinated mode |
| **Contract-Net Protocol** | `cfp` → `propose`/`refuse` → `accept-proposal`/`reject-proposal` → `inform`/`failure` |
| **Negotiation** | Jeeps bid with ETA, viewing history and waiting time; losers re-bid in later rounds |
| **Butterfly effect** | One phone call → dozens of speeding jeeps → animal flees → wasted trips and jams far away |
| **Emergent property** | The leopard jam: no agent plans it, it appears from many local decisions |
| **Competitive vs cooperative MAS** | Free-for-all (self-interested racing) vs coordinated (shared goal) |
| **Loosely coupled / open system** | Jeeps join through the gate during the session; agents can be added at any time |
| **Adaptation** | Animals relocate after fleeing; the ranger cancels and re-offers slots; drivers re-plan around jams |
| **PEAS / BDI** | Jeeps perceive (sensors 130 m), hold beliefs (sightings), desires (see a leopard) and intentions (route, slot) |

The full concept map with slide references is in [`docs/mas-theory-concepts.md`](docs/mas-theory-concepts.md).

## Real-world data

| Data | Source |
|---|---|
| Park boundary | OpenStreetMap relation **18221780** "Yala National Park - Block 1" |
| Road network | 268 safari tracks (`highway=track` etc.), 192 junctions, about 188 km |
| Place names | OSM named nodes: Palatupana Entrance, Thalgasmankada Junction, Katagamuwa Junction, ... |
| Waterholes and lagoons | 151 OSM water bodies |
| Rock outcrops | 246 OSM `natural=bare_rock` (leopard resting places) |
| Coastline | OSM `natural=coastline` |

Raw exports are in `sim/data/`; `sim/osm_import.py` converts them into `sim/data/yala_network.json`. Map data © OpenStreetMap contributors, ODbL 1.0.

## Getting started

Requires **Python 3.12** (Windows commands shown; use `source .venv/bin/activate` on Linux/macOS).

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r sim/requirements.txt
```

Run it:

```bash
cd sim
python app.py              # 3D view at http://localhost:8765
python app.py --headless   # runs both modes and prints the KPI table
python app.py --jeeps 60 --seed 11 --port 8765
```

SPADE starts its own embedded XMPP server, so nothing else needs installing.

### Demo in three steps

1. Press **Free-for-all**, then **Phone call**: a tracker phones one driver, who phones every other driver. Watch the red lines, the jeeps turning red (speeding) and the leopard's badge turning red.
2. Press **Coordinated** with *same scenario* on, then **Phone call** again: the finder reports only to Ranger Control, which sends yellow `cfp` lines and green `accept-proposal` lines to a few jeeps.
3. Open the **Compare** tab after both sessions end (use 120× speed to finish quickly).

## Project structure

```
sim/
├── app.py           aiohttp server, simulation clock, JSON API, headless mode
├── agents.py        SPADE agents: JeepAgent, AnimalAgent, RangerControlAgent
├── world.py         Environment: road physics, animals, KPIs, butterfly chains
├── geometry.py      Road graph, routing, habitats from the real map
├── osm_import.py    OpenStreetMap export → yala_network.json
├── data/            OSM exports and the converted network
└── static/          3D front end (Three.js, works offline)
docs/
└── mas-theory-concepts.md
screenshots/
```

## Future work

- Live GPS feeds from real jeeps and a mobile app for drivers
- Ranger rules learned from historical sighting data
- Other parks with the same problem (Wilpattu, Udawalawe, Minneriya elephant gathering)

---

## Module

**CM 3630 - Multi-Agent Systems** · Level 3, Semester 1
