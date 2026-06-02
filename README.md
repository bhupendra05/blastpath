# blastpath 💥🗺️

**Stop staring at 10,000 findings. See the *paths*.** `blastpath` models your environment as a directed graph and computes how an attacker actually chains weaknesses — from an internet entry point to your crown jewels — then tells you the **one chokepoint** that breaks every route. Pure-Python graph engine, zero dependencies.

[![Python](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org)
[![Dependencies](https://img.shields.io/badge/dependencies-0-brightgreen.svg)](pyproject.toml)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

```text
$ blastpath env.json

💥 blastpath — Attack Path Analysis
🔴 HIGH  (risk 68/100)

🎯 Top attack paths (easiest first):
  1. [difficulty 6]
       🌐 Internet
          └─[Exploit public-facing app (T1190)]→ Web Server web01
          └─[Steal service-account creds]→ App Service Account
          └─[Valid accounts (T1078)]→ 🏆 Customer Database

🔑 Chokepoints (fix these to break attack paths):
  🚨 App Service Account — on 4 path(s); removing it cuts ALL attack paths.

💣 Blast radius:
  From Internet: 7 nodes, 2 crown jewel(s) reachable → Customer Database, Backup Store
```

## Why this is different

A scanner gives you a *list*. An attacker thinks in *graphs* — chaining a web exploit → stolen credential → lateral move → crown jewel. `blastpath` does the same:

- 🎯 **Attack paths** — the *k* cheapest routes (by attacker difficulty) from any entry to any crown jewel, via **Yen's k-shortest-paths algorithm**.
- 🔑 **Chokepoints** — the nodes that, if removed, **disconnect every path** (reachability cut analysis). Fix one thing, kill many paths.
- 💣 **Blast radius** — from any compromised node, what's reachable and which crown jewels fall.
- 📊 A risk score + verdict for the whole environment.

## The model

You describe the environment once as JSON — nodes (hosts, identities, assets) and **attacker-transition edges** with a technique and a difficulty weight:

```json
{
  "nodes": [
    {"id": "internet", "type": "entry"},
    {"id": "db01", "label": "Customer DB", "crown_jewel": true}
  ],
  "edges": [
    {"from": "internet", "to": "web01", "technique": "Exploit public app (T1190)", "weight": 3},
    {"from": "web01", "to": "appsvc", "technique": "Steal creds", "weight": 2},
    {"from": "appsvc", "to": "db01", "technique": "Valid accounts (T1078)", "weight": 1}
  ]
}
```

Feed it from your asset inventory, IaC, CMDB, or a BloodHound-style collector — `blastpath` is the **analysis engine**.

## Usage

```bash
blastpath env.json            # ranked report
blastpath env.json --json     # for dashboards / pipelines
blastpath env.json --paths 10
```

Exit code: `0` no path to crown jewels · `1` medium · `2` high/critical — gate a release on it.

## Under the hood (`blastpath/graph.py`)
Dijkstra · **Yen's k-shortest loopless paths** · BFS reachability · node-removal cut analysis — all from scratch, standard library only. Runs **100% offline**.

## Install
```bash
pip install blastpath
```

## License
MIT
