"""A tiny weighted-digraph toolkit: Dijkstra, Yen's k-shortest paths, reachability.

These are the core algorithms behind attack-path analysis. All pure standard library.
"""
from __future__ import annotations

import heapq
import itertools
from math import inf
from typing import Dict, FrozenSet, List, Optional, Set, Tuple


class Graph:
    def __init__(self) -> None:
        self.adj: Dict[str, List[Tuple[str, float, str]]] = {}
        self.weight: Dict[Tuple[str, str], float] = {}
        self.nodes: Set[str] = set()

    def add_node(self, n: str) -> None:
        self.nodes.add(n)
        self.adj.setdefault(n, [])

    def add_edge(self, u: str, v: str, w: float = 1.0, technique: str = "") -> None:
        self.add_node(u)
        self.add_node(v)
        self.adj[u].append((v, float(w), technique))
        if (u, v) not in self.weight or w < self.weight[(u, v)]:
            self.weight[(u, v)] = float(w)

    def path_cost(self, path: List[str]) -> float:
        return sum(self.weight[(path[i], path[i + 1])] for i in range(len(path) - 1))

    def dijkstra(self, src: str, dst: str,
                 banned_nodes: FrozenSet[str] = frozenset(),
                 banned_edges: FrozenSet[Tuple[str, str]] = frozenset()) -> Tuple[float, Optional[List[str]]]:
        """Shortest weighted path src→dst, optionally avoiding nodes/edges."""
        if src in banned_nodes:
            return (inf, None)
        dist = {src: 0.0}
        prev: Dict[str, str] = {}
        pq: List[Tuple[float, str]] = [(0.0, src)]
        done: Set[str] = set()
        while pq:
            d, u = heapq.heappop(pq)
            if u in done:
                continue
            done.add(u)
            if u == dst:
                break
            for v, w, _ in self.adj.get(u, []):
                if v in banned_nodes or (u, v) in banned_edges:
                    continue
                nd = d + w
                if nd < dist.get(v, inf):
                    dist[v] = nd
                    prev[v] = u
                    heapq.heappush(pq, (nd, v))
        if dst not in dist:
            return (inf, None)
        path = [dst]
        while path[-1] != src:
            path.append(prev[path[-1]])
        path.reverse()
        return (dist[dst], path)

    def yen(self, src: str, dst: str, k: int = 5) -> List[Tuple[float, List[str]]]:
        """Yen's algorithm: the k shortest *loopless* paths, cheapest first."""
        cost0, p0 = self.dijkstra(src, dst)
        if p0 is None:
            return []
        found: List[Tuple[float, List[str]]] = [(cost0, p0)]
        counter = itertools.count()
        candidates: List[Tuple[float, int, List[str]]] = []
        seen_cand: Set[tuple] = set()

        while len(found) < k:
            _, prev_path = found[-1]
            for i in range(len(prev_path) - 1):
                spur = prev_path[i]
                root = prev_path[:i + 1]
                banned_edges = set()
                for _, pth in found:
                    if len(pth) > i + 1 and pth[:i + 1] == root:
                        banned_edges.add((pth[i], pth[i + 1]))
                banned_nodes = set(root[:-1])
                _, spur_path = self.dijkstra(spur, dst, frozenset(banned_nodes), frozenset(banned_edges))
                if spur_path is None:
                    continue
                total_path = root[:-1] + spur_path
                key = tuple(total_path)
                if key in seen_cand or any(total_path == f[1] for f in found):
                    continue
                heapq.heappush(candidates, (self.path_cost(total_path), next(counter), total_path))
                seen_cand.add(key)
            chosen = None
            while candidates:
                c, _, pth = heapq.heappop(candidates)
                seen_cand.discard(tuple(pth))
                if all(pth != f[1] for f in found):
                    chosen = (c, pth)
                    break
            if chosen is None:
                break
            found.append(chosen)
        return found

    def reachable(self, src: str, banned_nodes: FrozenSet[str] = frozenset()) -> Set[str]:
        """All nodes reachable from src (BFS), optionally with some nodes removed."""
        if src in banned_nodes:
            return set()
        seen = {src}
        stack = [src]
        while stack:
            u = stack.pop()
            for v, _, _ in self.adj.get(u, []):
                if v not in seen and v not in banned_nodes:
                    seen.add(v)
                    stack.append(v)
        return seen
