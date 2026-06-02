"""Tests for the graph algorithms and the attack-path engine."""
import os

from blastpath import analyze, load_model
from blastpath.graph import Graph

SAMPLE = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "examples", "sample_env.json"))


# ── graph algorithms ──────────────────────────────────────────────────────────
def test_dijkstra_picks_cheapest():
    g = Graph()
    g.add_edge("a", "b", 1); g.add_edge("b", "c", 1); g.add_edge("a", "c", 5)
    cost, path = g.dijkstra("a", "c")
    assert cost == 2 and path == ["a", "b", "c"]


def test_yen_finds_multiple_paths():
    g = Graph()
    g.add_edge("a", "b", 1); g.add_edge("b", "d", 1)
    g.add_edge("a", "c", 1); g.add_edge("c", "d", 1)
    paths = g.yen("a", "d", k=3)
    costs = sorted(c for c, _ in paths)
    assert len(paths) >= 2 and costs[0] == 2
    # all paths are loopless and distinct
    assert len({tuple(p) for _, p in paths}) == len(paths)


def test_reachable_respects_removal():
    g = Graph()
    g.add_edge("a", "b", 1); g.add_edge("b", "c", 1)
    assert g.reachable("a") == {"a", "b", "c"}
    assert "c" not in g.reachable("a", frozenset({"b"}))


# ── engine ────────────────────────────────────────────────────────────────────
def _model():
    with open(SAMPLE, encoding="utf-8") as f:
        return load_model(f.read())


def test_finds_attack_paths_to_crown_jewels():
    rep = analyze(_model())
    assert rep.paths and rep.verdict in ("MEDIUM", "HIGH", "CRITICAL")
    jewels = {"db01", "backups"}
    assert all(p.steps[-1].node in jewels for p in rep.paths)
    # easiest route should be the cheapest one first
    assert rep.paths[0].difficulty <= rep.paths[-1].difficulty


def test_identifies_critical_chokepoint():
    rep = analyze(_model())
    crit = [c.node for c in rep.chokepoints if c.critical]
    # every route from the internet must pass through the app service account
    assert "appsvc" in crit


def test_blast_radius_reaches_both_jewels():
    rep = analyze(_model())
    assert rep.blast_radius["internet"]["crown_jewels"] == 2


def test_no_jewel_is_secure():
    m = load_model('{"nodes":[{"id":"internet","type":"entry"},{"id":"x"}],'
                   '"edges":[{"from":"internet","to":"x"}]}')
    rep = analyze(m)
    assert rep.verdict == "SECURE" and rep.paths == []


def test_json_serializable():
    import json
    json.dumps(analyze(_model()).to_dict())
