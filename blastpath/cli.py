"""Command-line entrypoint: `blastpath`."""
from __future__ import annotations

import argparse
import json
import sys
from typing import Optional, Sequence

from .engine import Report, analyze
from .model import load_model

_V = {"SECURE": "🟢", "MEDIUM": "🟠", "HIGH": "🔴", "CRITICAL": "🚨"}


def _render(rep: Report) -> str:
    out = [f"\n💥 blastpath — Attack Path Analysis",
           f"{_V[rep.verdict]} {rep.verdict}  (risk {rep.risk_score}/100)\n"]
    if not rep.paths:
        out.append("🟢 No attacker path from any entry point to a crown jewel. \n")
        return "\n".join(out)

    out.append("🎯 Top attack paths (easiest first):")
    for n, p in enumerate(rep.paths, 1):
        out.append(f"  {n}. [difficulty {p.difficulty:g}]")
        for j, s in enumerate(p.steps):
            if j == 0:
                out.append(f"       🌐 {s.label}")
            else:
                tip = "🏆 " if s.node == p.jewel else ""
                out.append(f"          └─[{s.technique}]→ {tip}{s.label}")
    out.append("")

    crit = [c for c in rep.chokepoints if c.critical]
    out.append("🔑 Chokepoints (fix these to break attack paths):")
    if crit:
        for c in crit:
            out.append(f"  🚨 {c.label} — on {c.on_paths} path(s); removing it cuts ALL attack paths.")
    for c in rep.chokepoints[:4]:
        if not c.critical:
            out.append(f"  • {c.label} — on {c.on_paths} attack path(s).")
    out.append("")

    out.append("💣 Blast radius:")
    for v in rep.blast_radius.values():
        jew = (" → " + ", ".join(v["jewels"])) if v["jewels"] else ""
        out.append(f"  From {v['label']}: {v['nodes_reachable']} nodes, "
                   f"{v['crown_jewels']} crown jewel(s) reachable{jew}")
    out.append("")
    return "\n".join(out)


def main(argv: Optional[Sequence[str]] = None) -> int:
    p = argparse.ArgumentParser(
        prog="blastpath",
        description="Attack-path & blast-radius analysis from an environment model (JSON).")
    p.add_argument("model", help="environment model .json")
    p.add_argument("--json", action="store_true")
    p.add_argument("--paths", type=int, default=6, help="max attack paths to compute")
    args = p.parse_args(argv)

    try:
        with open(args.model, encoding="utf-8") as f:
            model = load_model(f.read())
    except (FileNotFoundError, json.JSONDecodeError, KeyError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 3

    rep = analyze(model, k=args.paths)
    print(json.dumps(rep.to_dict(), indent=2, ensure_ascii=False) if args.json else _render(rep))
    return {"SECURE": 0, "MEDIUM": 1, "HIGH": 2, "CRITICAL": 2}[rep.verdict]


if __name__ == "__main__":
    sys.exit(main())
