# MAS Theory Concepts to Showcase (CM 3630 – Prof. Asoka Karunananda)

Source: `Asoka notes/Multi Agent Systems-2026.pptx` (175 slides). Slide numbers are in brackets.
Goal: every concept below should be **visible** in the running SPADE system: in logs, a message space or dashboard, or a scripted demo scenario.

---

## 1. The Three Essential Features of MAS (core of the marks) [118]
> "Butterfly effect, emergent properties, self-organisation, adaptation… are all results of THREE essential features: **Communication, Coordination, Negotiation**."

| Concept | What the lecture says | How to show it in SPADE |
|---|---|---|
| **Communication** [119–124] | ACL is based on **Speech Act Theory**: messages are actions (request, inform, promise). It covers the right message, to the right agent, at the right time, in the right way. A message has an **envelope** (transport) and a **body** (content) [102]. | Use `Message` with `metadata={"performative": "request"/"inform"/"propose"/"accept-proposal"/"refuse"...}` (FIPA ACL). Use `Template` to filter on performative. Add an `ontology` metadata field. |
| **Three communication modes** [120–121] | **Peer-to-peer** (private, sync/async), **Broadcasting** (one to many), **Blackboard** (shared space, asynchronous, partial solutions visible to all) | P2P: direct `send()`. Broadcast: loop over contacts/presence roster. Blackboard: a `BlackboardAgent` holding shared state that others post to and read. |
| **Coordination** [125–129] | Communication alone doesn't guarantee quality. Coordination prevents chaos, avoids wasted resources, satisfies global constraints, matches the correct agent to the correct task, and synchronises behaviours. In the "morning party" example, without it everyone brings sandwiches and nobody brings bananas. | A **Coordinator/Message agent** [109]. Show a run *with* and *without* the coordinator (duplicate or missing resources vs. balanced allocation). |
| – Organisational (hierarchical) [128] | Master-slave structure. Needs alternative bypass paths. Bottleneck and single point of failure. | A supervisor → worker hierarchy, plus a bypass route when the supervisor goes down. |
| – Contracting / **Contract-Net Protocol** [129] | A manager advertises (CFP), contractors bid, the manager selects. A contractor may subcontract. Trust is an issue. | Implement **CNP**: `cfp` → `propose`/`refuse` → `accept-proposal`/`reject-proposal` → `inform`. Show subcontracting if possible. |
| **Negotiation** [130] | Bargaining where both parties **relax constraints**. It resolves conflicts and reaches consensus. It can be cooperative or competitive. | Multi-round bargaining with a **constraint-relaxation strategy**: bids that become increasingly attractive each round (e.g. price concessions). Log every round. |

---

## 2. Complex-System Phenomena (emergent behaviours to *demonstrate*) [6–17, 111, 131]

Features of complex systems: **Interconnected, Distributed, Dynamic, Uncertain** [6, 13]. These four features produce the following benefits. Each benefit should appear as a scripted demo scenario.

| Phenomenon | Definition from notes | Demo idea |
|---|---|---|
| **Butterfly effect** [11, 17, 131] | A small disturbance in one location produces a big change in a remote location. *Interconnection is necessary; distribution makes it sufficient.* | Inject one small event (e.g. a price change or a permit notification [111]) and trace the message cascade to a distant agent whose outcome changes. In [131], communication carries the "water", coordination directs it and negotiation finds the downstream tanks. |
| **Emergent property** [10–11, 16, 111] | Global properties arise from interaction and exist in no individual agent (NaCl, the taste of a curry, intelligence from neurons). Example: an oil price rise creates an opportunity for EV dealers. | Show a system-level outcome (a consensus plan, clusters, a schedule) that no single agent computed. |
| **Self-organisation** [12, 141] | The system restructures itself without central control (antibodies, clusters reorganising). | Agents form, leave or re-form groups when new agents or data arrive. |
| **Adaptation / Resilience** [12, 89] | The system resists and adapts to disturbance. | Change the environment at runtime and show the agents changing their strategy. |
| **Far from equilibrium** [12, 90] | After a disturbance it stabilises at a **different** equilibrium (the river finds a new path after a landslide). | Kill or disturb an agent. The system settles into a new valid configuration rather than the old one. |
| **Irreversibility / Evolution** [12, 142, 154] | The system co-evolves with its environment, so you can't un-bake a cake. Out-of-date elements drop out. | Agents expire or leave (energy or "tax" depletion), and new ones take their place. The state history shows the process cannot be reversed. |
| **Multiple ways to a goal / Opportunity** [11, 13] | Uncertainty creates opportunities, and the same goal can be reached by different paths. | Different runs or seeds reach the goal via different routes. |
| **1+1 > 2 (synergy)** [9, 79] | Collective performance is greater than the sum of individual performance. | Compare the metrics of a single agent with the team. |
| **Loosely coupled / Robustness** [9, 78–79, 85] | Agents join and leave at any time. Removing parts doesn't stop the system (a meeting starts with 7 of 10 people). There is no single point of failure. | Add or remove agents at runtime; the system keeps working. |

---

## 3. Agent-Level Concepts (what each agent should exhibit) [33–76]

- **Agent characteristics** [33]: *situatedness* (bound to an environment and an owner), *autonomy* (initiates, executes and terminates by itself), *low resource use*, *adaptivity* (reactive, proactive, learning), *sociability*.
- **Reactive vs Proactive** [33–34]: `CyclicBehaviour` waiting for messages (reactive) vs `PeriodicBehaviour`/`TimeoutBehaviour` acting with no prompt (proactive).
- **Agent = Architecture + Program; agent function f(percept sequence) → action** [41, 69]: log percepts and the chosen action.
- **Agent program types** [71–75]: aim to include a mix of
  - Simple reflex (if-then rules)
  - Model-based (keeps internal world state)
  - Goal-based
  - **Utility-based** (weighs how worthwhile an action is, as in the ambulance example)
  - Learning agent (bonus)
- **Rational agent and performance measure** [53–58]: define an objective performance metric per agent.
- **PEAS specification** [61–63]: include a PEAS table for every agent type in the report.
- **Task environment** [64–66]: classify yours (observable, deterministic, episodic, dynamic, discrete, multi-agent; cooperative vs competitive).
- **BDI architecture** [116–117]: Beliefs (knowledge/ontology), Desires (goals), Intentions (plans), with an interpreter and a plan library. SPADE has a BDI extension (`spade_bdi`, AgentSpeak) to use if wanted.

---

## 4. MAS Structure & Design [78–132]

- **MAS definition** [78]: a loosely coupled network of agents solving problems beyond any individual's capacity.
- **Flavour** [80]: **Cooperative** (common goal) vs **Self-interested/Competitive** (individual goals). Showing both, or explicitly picking one, is good.
- **MAS vs conventional software** [89–90]: distributed vs centralised, messaging and negotiation vs algorithms, emergent vs predictable, adaptive vs stable.
- **Design architectures** [107–117] (state which one you used):
  - **Request / Resource / Coordinator (Message) agent** [109–112]: the request agents and resource agents, plus a message agent that initialises agents, manages profiles, suspends unethical agents, gives rewards and maintains a **message space** that displays all message passing.
  - **Ontology-based design** [113–115]: a shared **common ontology** plus a **personal ontology** for each agent. Don't flood agents with unnecessary messages.
- **Implementation architectures** [132]: Orchestration (centralised), Hierarchical (supervisor-worker), **Decentralised P2P (the "real MAS")**, or Hybrid.
- **Agent platform services** [93]: initialisation, naming, lifecycle management (start, suspend, restart, terminate), resource management, monitoring, location and communication. SPADE provides these through its XMPP server, JIDs, presence and web interface.
- **Standards** [97–102]: **FIPA** (ACL, agent management, message transport) and KQML performatives (`tell`, `ask-if`, `advertise`, `reply`) [123]. MASIF covers mobility.
- **Advantages to argue** [85–87]: no single point of failure, legacy wrapping (an agent wraps an ML model, DB or RAG system), distributed expertise, parallelism, reliability, extensibility, robustness, maintainability, responsiveness.
- **More agents ≠ better** [88]: justify your agent count.

---

## 5. Suggested "Showcase Checklist" for the SPADE system

- [ ] FIPA performatives + `Template` filtering (Communication)
- [ ] P2P, Broadcast **and** Blackboard modes all used
- [ ] Coordinator/Message agent + a live **message space** (SPADE web UI or a custom dashboard/log)
- [ ] Contract-Net Protocol (Coordination by contracting)
- [ ] Multi-round negotiation with constraint relaxation
- [ ] Scripted **Butterfly-effect** scenario: a small trigger causes a remote, large change
- [ ] Scripted **Emergence** scenario: a global outcome no agent planned
- [ ] Self-organisation / far-from-equilibrium: kill or add agents at runtime and show recovery to a *new* state
- [ ] Reactive + proactive behaviours; at least one utility-based agent
- [ ] Shared ontology + personal ontologies
- [ ] PEAS table + task-environment classification in the report
- [ ] Baseline comparison (single agent or no coordinator vs full MAS) to show 1+1 > 2

## 6. Example domains from the lecture (all fit the checklist)
Trip planning via message passing [1, 108], car purchase via Request/Resource/Message [110], online marketplace (Daraz) [111–112], central AC control (ontology) [114], dynamic data clustering with record/cluster agents and club/shareholder/tax models [134–155], transport and logistics cross-docking [157–158], and multi-hospital patient coordination [174].
