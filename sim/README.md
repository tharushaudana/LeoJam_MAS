# Yala Leopard-Jam MAS: Simulation

Multi-Agent Coordination of Safari Jeeps to Prevent Leopard Jams in Yala National Park (Block 1).

## Run
```
cd assignment/sim
../.venv/Scripts/python app.py              # open http://localhost:8765
../.venv/Scripts/python app.py --headless   # free-for-all vs centralised vs decentralised KPI table
```
SPADE 4.2.1 starts its own XMPP server (no setup needed).

## Real-world data (evidence)
| Data | Source |
|---|---|
| Park boundary | OpenStreetMap relation **18221780** "Yala National Park - Block 1" |
| Road network | 268 safari tracks (`highway=track` etc.), 192 junctions, about 188 km |
| Junction / place names | OSM named nodes (Palatupana Entrance, Thalgasmankada Junction, Katagamuwa Junction, …) |
| Waterholes / lagoons | 151 OSM water bodies |
| Rock outcrops | 246 OSM `natural=bare_rock` |
| Coastline | OSM `natural=coastline` |

Raw exports are in `data/` (`yala_block1_osm.json`, `yala_coast_osm.json`); `osm_import.py` converts them into
`data/yala_network.json`. Map data © OpenStreetMap contributors, ODbL 1.0.

Animal habitats come from that data: leopards rest at real rock outcrops, and elephants and sloth bears stay at real waterholes, beside the nearest road.

## Agents (SPADE)
| Agent | Count | Role |
|---|---|---|
| JeepAgent | 10-80 | Driver and tourists: perceive, phone others (free-for-all), bid for slots (centralised), host sightings with local Contract-Net, queue and handover (decentralised) |
| AnimalAgent | 6 | Leopard ×3, elephant ×2, sloth bear: stress model, flee, re-appear at the quietest habitat, elephants block roads |
| RangerControlAgent | 1 | Palatupana office (centralised mode only): sightings board, park-wide Contract-Net allocation of shoulder viewing spots |

## Physics (world.py)
- Jeeps are always on a road: (road, direction, distance along, lateral offset). They never cut through the jungle or an animal.
- Intelligent Driver Model for acceleration, braking and safe gaps. Park speed limit 25 km/h; racing jeeps reach 40 km/h.
- Keep left (Sri Lanka). Oncoming jeeps pull to their shoulder and pass slowly. At a narrow point, the jeep further away gives way.
- No sideways movement while stopped. Three-point turns block the track. A jeep stuck nose to nose reverses back into its lane.
- Free-for-all drivers double-park in the middle of the track, so the road blocks and a real "leopard jam" emerges.
