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
