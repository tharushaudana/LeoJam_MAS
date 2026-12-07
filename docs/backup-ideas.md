# Project Ideas: Chosen Topic & Backups

## Chosen
**Multi-Agent Coordination of Safari Jeeps to Prevent Leopard Jams in Yala National Park**

- **Problem:** Yala had 380,000+ visitors in the first half of 2025, with about 550 licensed jeeps. Drivers phone each other the moment an animal is seen, so 15 or more jeeps crowd a single leopard. Animals are stressed and change their behaviour, and a leopard has been killed by a speeding jeep. Daily caps and zoning failed because of pushback from driver associations.
- **Agents:**
  - Jeep (self-interested)
  - Sighting: a leopard or elephant with a stress level, which flees if crowded
  - Ranger Control: coordinator with a sightings blackboard that allocates viewing slots via CNP
- **Output:** live viewing-slot instructions for each jeep. KPIs for the Department of Wildlife Conservation: maximum jeeps per sighting, disturbance, % of tourists who saw a leopard, and a safe daily jeep capacity.
- **Theory:** emergence (leopard jams), butterfly effect (one radio call → convergence → the animal flees → everyone loses), competitive vs cooperative MAS, Contract-Net, blackboard.

---

## Backup 1: Sharing Combine Harvesters in a Polonnaruwa Paddy Tract
- **Problem:** every farmer needs a harvester in the same short window. Rents rise at peak time (around Rs. 9,000/hr reported), and a delay causes grain to fall off and be lost.
- **Agents (≈22):** 15 Farmer fields, 5 Harvester owners, 1 Agrarian Service Centre (Govi Jana Seva) as coordinator, 1 Weather agent. The fields sit in 3 zones of 5.
- **Output:** a harvesting schedule (which harvester goes to which field, on which day, at what agreed price) and the grain loss avoided compared with first-come-first-served.
- **Theory:** CNP (farmers post jobs, harvesters bid), negotiation over the price per acre, blackboard job board, butterfly effect (rain in Zone A traps the harvesters, so Zone C loses grain), emergence (a "harvest wave" sweeps the region), adding or removing harvesters while it runs.

## Backup 2: Collecting Tea Smallholders' Green Leaf for Factories
- **Problem:** smallholders produce about 75% of Sri Lanka's tea. Leaf supply and factory capacity are out of balance, which leads to unhealthy competition for poor leaf. Leaf quality must stay above 70%, and power or fuel cuts stop factories from accepting leaf.
- **Agents:** Leaf collection point (quality decays), Collector lorry, Tea factory (capacity, price per kg), Tea Small Holdings Development Authority (coordinator).
- **Output:** a daily plan (which lorry collects which point, and which factory receives the leaf at what price).
- **Theory:** butterfly effect (one factory's generator fails → leaf is diverted → other factories overflow → leaf rots), emergent race to the bottom on quality.
- **Caveat:** the topic sits close to the "Colombo Tea Auction" idea.

## Backup 3: Private Bus Racing on an Intercity Route (decision-support framing)
- **Problem:** private buses compete for passengers and race each other; 186 deaths in 2016 were linked to this. Timekeepers are stationed at the start, middle and end of a route.
- **Agents:** Bus (self-interested), Bus Halt (passengers build up), Timekeeper (coordinator), optional NTC regulator.
- **Output:** holding and dispatch instructions for each bus ("hold 3 min at Kadawatha"), and the number of buses the route needs.
- **Theory:** competitive vs cooperative MAS, emergent bus bunching, butterfly effect (a 2-minute delay at a level crossing → a 20-minute gap 30 km later).
- **Caveat:** the operational output is thin and the idea can feel like a game.

## Backup 4: 1990 Suwa Seriya Ambulance Dispatch & Repositioning
- **Problem:** about 297 ambulances, with a national average response of around 15 minutes against a target under 10. Coverage gaps exist (one ambulance came from 13 km away), and about 40% of calls are pranks.
- **Agents:** Call/Incident, Ambulance, Hospital ED, Dispatch centre.
- **Output:** which ambulance goes to which call, and orders to reposition idle ambulances.
- **Theory:** CNP with bids by arrival time, trust (filtering prank calls).
- **Caveat:** close to the hospital-related ideas.

## Backup 5: Dambulla Economic Centre Vegetable Glut
- **Problem:** farmers plant without coordination, prices crash at peak season and produce is dumped (brinjal fell to Rs. 10/kg in 2018). Middlemen keep retail prices high.
- **Agents:** Farmer lorry (freshness decays), Wholesale trader, Retail buyer, Economic centre market manager.
- **Theory:** negotiation with constraint relaxation (the farmer's lowest price drops as stock decays), price board as blackboard, butterfly effect (a landslide in Nuwara Eliya → a carrot price spike in Colombo).
- **Caveat:** a market/auction system, similar to a friend's project and the tea auction idea.

## Also researched (overlap with taken ideas)
- CEB rooftop-solar curtailment after the 2025/2026 blackouts: close to "solar microgrid".
- Drought drinking-water bowser dispatch (Disaster Management Centre / NWSDB): close to "disaster/flood relief".
- Moving near-expiry blood units between hospitals (NBTS): close to the health ideas.
- Colombo garbage trucks and the Karadiyana dump: mostly old news.

---

# Round 2 backups (decentralised + negotiation-based)
Researched on 2026-12-08 to meet the lecturer's preference for **peer-to-peer** designs (slide 132) with **real negotiation** where both sides relax their constraints (slide 130). Negotiation numbers are illustrative simulation settings; check the linked sources before quoting any figure.

## Backup 6 (top pick): Negotiating Container Pickup Slots at Colombo Port
- **Problem:** repeated clearance jams in 2025 (800-1,000 trucks stranded in January; 13,000 containers congested in December). Clearing agents pay Rs 15,000-20,000 per container per day in demurrage, while night-time gate capacity sits idle.
  - https://www.sundaytimes.lk/250119/news/multiple-factors-combine-to-clog-cargo-in-colombos-port-585097.html
  - https://adaderana.lk/news/104863/nearly-1000-containers-stranded-at-colombo-port-due-to-clearance-delays
  - https://www.ft.lk/front-page/13-000-containers-remain-congested-across-all-terminals-at-Colombo-port/44-786037
- **Agents (about 55):** Clearing agent (about 15, self-interested, demurrage pressure), Haulier truck (about 35, competing), Terminal or Customs-yard gate (4, run by different operators, cooperating and subcontracting overflow), optional Port Monitor (display only).
- **Negotiation:**
  - *Clearing agent and haulier, over the trip price:* the agent offers Rs 18,000 and the haulier asks Rs 26,000. Each side concedes about Rs 1,500 per round and they settle near Rs 22,000.
  - *Haulier and gate, over the time slot:* the haulier asks for 10:00, the gate counters with 02:00 plus a fee waiver. Both relax towards 18:00.
  - All of it is peer-to-peer. Gates broadcast their spare capacity.
- **KPIs (baseline first-come-first-served vs negotiated):** peak roadside queue, truck turnaround, total demurrage, night gate use, containers cleared per day, fairness of waiting times.
- **Phenomena:** emergent queue vs an emergent 24-hour load spread; butterfly effect (one scanner fault → reroute → another terminal overloads → an unrelated importer pays demurrage); self-organisation across gates; adaptation as demurrage grows; competitive hauliers vs cooperative gates.
- **Examiner risk:** "Customs capacity is the real cause." Answer: the system uses idle off-peak capacity and shows how much inspection capacity is really needed (decision support).

## Backup 7: Three-wheeler Stands vs App Drivers Bargaining over Pickup Rights
- **Problem:** since December 2025, stand drivers have blocked and attacked PickMe and Uber drivers at Fort, Kandy, Ella and the airport. Police have warned of criminal action.
  - https://www.sundaytimes.lk/260104/news/dispute-between-tuk-tuks-and-app-based-vehicles-takes-nasty-turn-amidst-regulatory-vacuum-626470.html
  - https://www.police.lk/?p=19567
  - https://www.ft.lk/ft_view__editorial/Tensions-between-traditional-tuk-tuks-and-ride-hailing-apps/58-786591
- **Agents:** Stand association (3-4), App driver (about 30), Passenger (about 60).
- **Negotiation:** the stand moves from "no app pickups within 200 m" to a 30%, then 50% quota. The app driver moves from Rs 0 to a Rs 50, then Rs 80 pickup fee as blockade idle time grows. Each stand bargains directly with nearby drivers; no regulator decides.
- **KPIs:** passenger wait, average fare, driver idle time, blockade incidents.
- **Phenomena:** emergent "turf zones" in the baseline (passengers walk to the zone edge) vs a self-organised mixed queue.
- **Examiner risk:** "Isn't this taxi dispatch?" No. There is no dispatcher; it is conflict resolution by bargaining (slide 130). Very relatable.

## Backup 8: Shrimp Farms Negotiating Stocking and Draining Times (Puttalam)
- **Problem:** farms share intake and drainage canals, so one infected drain-off spreads white spot disease to its neighbours. The NAQDA zonal crop calendar is often not followed.
  - https://www.alr-journal.org/articles/alr/full_html/2025/01/alr240037.html
  - https://pmc.ncbi.nlm.nih.gov/articles/PMC2935178
- **Agents:** Farm (20-30), Canal segment (3-4, with a limit on drained water), NAQDA officer (advice only).
- **Negotiation:** neighbouring farms bargain over stocking dates and drain slots. A delays 3 days per round in exchange for B's first drain slot or a share of B's water-exchange quota.
- **KPIs:** farms infected, harvest tonnage, crops lost, average delay.
- **Phenomena:** butterfly effect (a disease wave crawls down the canal on the map); a self-organised zone-by-zone calendar.
- **Examiner risk:** "Just water sharing?" No. It negotiates timing to contain disease, not water volume. Closest classmate idea: village tank cascades.

## Backup 9: Bus Operators Swapping Profitable and Rural/Night Trips
- **Problem:** night and rural routes lose money, and SLTB night service has vanished on some routes.
  - https://www.dailymirror.lk/opinion/What-happens-to-our-bus-services-at-night/172-315589
  - https://ntc.gov.lk/Services/nisi_seriya.php
- **Agents:** Operator (10-15), Village (8-10), NTC subsidy pool (answers price queries only).
- **Negotiation:** a village asks for 4 trips and the operator offers 1, then 2, then 3, while the village relaxes its times and adds a fare guarantee. Operators trade trip bundles peer-to-peer.
- **Phenomena:** emergent coverage; an operator breaks down and the trade chains re-form (far from equilibrium).
- **KPIs:** unserved villages, night trips run, operator profit, subsidy spent.

## Backup 10: Teachers and Schools Negotiating Hardship Postings
- **Problem:** a shortage of 30,000-42,000 teachers, with rural gaps and transfers reportedly frozen.
  - https://www.adaderana.lk/news/109706/shortage-of-42000-teachers-must-be-addressed-urgently-pm-harini-
  - https://english.newsfirst.lk/2025/01/07/sri-lanka-faces-teacher-shortage-of-nearly-30-000-across-the-country
- **Agents:** Teacher (about 40), School/principal (about 20).
- **Negotiation:** term length vs quarters and allowance, with both sides relaxing each round; A↔B↔C swap chains form peer-to-peer.
- **Phenomena:** swap cycles self-organising across the map. **KPIs:** unfilled rural slots, satisfaction, transfers achieved, fairness.

## Backup 11: School Vans Negotiating Fees and Route Pooling with Parents
- **Problem:** van fees rose twice in 2026 after fuel price hikes, and some parents are leaving the service.
  - https://www.adaderana.lk/news.php?nid=119523
  - https://themorning.lk/education-continuity-amid-rising-costs
- **Agents:** Van (about 12), Parent (about 60), School (optional, 4).
- **Negotiation:** the parent and van bargain fee vs earlier pickup or a shared stop; vans swap children and share the fuel saving.
- **Phenomena:** routes untangle into clusters (self-organisation); a fuel shock ripples into dropouts (butterfly effect).
- **Examiner risk:** "Just vehicle routing?" The routes come from bargaining, not a solver.

## Backup 12: Students Forming Groups to Bargain with Boarding Landlords
- **Problem:** thousands of university students lack hostel places, and private boarding costs up to Rs 35,000 a month.
  - https://www.sundaytimes.lk/241117/education/sabaragamuwa-uni-students-face-housing-medical-challenges-577950.html
- **Agents:** Student (about 80), Landlord (about 15).
- **Negotiation:** students form groups of 2-4, then bargain rent per head against lease length; the landlord concedes as vacancy cost grows.
- **Phenomena:** coalitions form and break at intake; a rent level emerges around each campus.
- **Caveat:** campus-themed, like the library and lab-booking ideas.

## Ranking (round 2)
1. Colombo Port pickup slots: unusual, strongly decentralised, three-party negotiation.
2. Three-wheeler stands vs app drivers: current national conflict, instantly relatable.
3. Shrimp stocking and draining: the most visual butterfly effect.
