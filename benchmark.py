#!/usr/bin/env python3
"""Bootstrap experiment: my Kahn's algorithm vs. Python's graphlib.TopologicalSorter.

Generates random DAGs with about 5 dependencies per package, times both
implementations, and checks that the time grows roughly linearly in V + E.
"""

import random
import time
from graphlib import TopologicalSorter

from dependency_graph import DependencyGraph


def random_dag(n, avg_deps=5, seed=0):
    rng = random.Random(seed)
    spec = {}
    for i in range(n):
        k = min(i, avg_deps)
        # Depend only on lower-numbered packages, so there is no cycle.
        spec[f"p{i}"] = [f"p{j}" for j in rng.sample(range(i), k)] if k else []
    return spec


def best_of(fn, repeats=3):
    best = float("inf")
    for _ in range(repeats):
        start = time.perf_counter()
        fn()
        best = min(best, time.perf_counter() - start)
    return best


def main():
    print(f"{'packages':>10} {'edges':>10} {'mine (s)':>10} {'graphlib (s)':>13} {'ratio':>7}")
    for n in [1_000, 10_000, 50_000, 100_000, 200_000]:
        spec = random_dag(n)
        edges = sum(len(d) for d in spec.values())
        # Both timings include building the graph from the same dict.
        mine = best_of(lambda: DependencyGraph.from_dict(spec).install_order())
        theirs = best_of(lambda: list(TopologicalSorter(spec).static_order()))
        print(f"{n:>10,} {edges:>10,} {mine:>10.4f} {theirs:>13.4f} {mine/theirs:>7.2f}")


if __name__ == "__main__":
    main()
