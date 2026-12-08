#!/usr/bin/env python3
"""DependencyGraph: the core data structure for the package resolver.

Model
-----
Each package is a vertex. If package A depends on package B, we store a
directed edge B -> A ("B must be installed before A"). With edges pointing
from prerequisite to dependent, a package's in-degree equals the number of
prerequisites it is still waiting on, which is exactly what Kahn's algorithm
needs.

Storage is an adjacency list (dict of sets), so memory is O(V + E).
"""

from collections import deque


class CircularDependencyError(Exception):
    """Raised when the dependency graph contains a cycle."""

    def __init__(self, cycle):
        self.cycle = cycle
        super().__init__("Cycle detected: " + " -> ".join(cycle))


class DependencyGraph:
    def __init__(self):
        # prerequisite -> set of packages that depend on it
        self.dependents = {}
        # package -> set of packages it depends on
        self.prereqs = {}

    # ------------------------------------------------------------------
    # Building the graph
    # ------------------------------------------------------------------
    def add_package(self, name):
        """Add a vertex if it is not already present. O(1)."""
        if name not in self.prereqs:
            self.prereqs[name] = set()
            self.dependents[name] = set()

    def add_dependency(self, package, requires):
        """Record that `package` requires `requires`. O(1)."""
        self.add_package(package)
        self.add_package(requires)
        self.prereqs[package].add(requires)
        self.dependents[requires].add(package)

    @classmethod
    def from_dict(cls, spec):
        """Build from {"app": ["db", "api"], "db": [], ...}."""
        graph = cls()
        for package, requirements in spec.items():
            graph.add_package(package)
            for req in requirements:
                graph.add_dependency(package, req)
        return graph

    def __len__(self):
        return len(self.prereqs)

    # ------------------------------------------------------------------
    # Restricting to one target
    # ------------------------------------------------------------------
    def subgraph_for(self, target):
        """Return a new graph with only `target` and everything it needs.

        Uses BFS over prerequisite edges: O(V + E) in the worst case.
        """
        if target not in self.prereqs:
            raise KeyError(f"Unknown package: {target}")
        sub = DependencyGraph()
        sub.add_package(target)
        queue = deque([target])
        seen = {target}
        while queue:
            pkg = queue.popleft()
            for req in self.prereqs[pkg]:
                sub.add_dependency(pkg, req)
                if req not in seen:
                    seen.add(req)
                    queue.append(req)
        return sub

    # ------------------------------------------------------------------
    # Cycle detection: DFS with three colors
    # ------------------------------------------------------------------
    def find_cycle(self):
        """Return a list like ["a", "b", "c", "a"] if a cycle exists, else None.

        WHITE = unvisited, GRAY = on the current DFS path, BLACK = finished.
        Reaching a GRAY vertex again means we found a back edge, i.e. a cycle.
        Implemented iteratively (explicit stack) so large graphs do not hit
        Python's recursion limit. O(V + E).
        """
        WHITE, GRAY, BLACK = 0, 1, 2
        color = {pkg: WHITE for pkg in self.prereqs}
        parent = {}

        for start in sorted(self.prereqs):
            if color[start] != WHITE:
                continue
            # Each stack entry: (vertex, iterator over its prerequisites)
            stack = [(start, iter(sorted(self.prereqs[start])))]
            color[start] = GRAY
            while stack:
                pkg, children = stack[-1]
                child = next(children, None)
                if child is None:
                    color[pkg] = BLACK
                    stack.pop()
                elif color[child] == WHITE:
                    color[child] = GRAY
                    parent[child] = pkg
                    stack.append((child, iter(sorted(self.prereqs[child]))))
                elif color[child] == GRAY:
                    # Walk parents back from pkg to child to rebuild the cycle.
                    path = [pkg]
                    while path[-1] != child:
                        path.append(parent[path[-1]])
                    path.reverse()          # child ... pkg  (each needs the next)
                    return path + [child]
        return None

    # ------------------------------------------------------------------
    # Kahn's algorithm
    # ------------------------------------------------------------------
    def install_order(self):
        """Return one valid install order as a flat list. O(V + E)."""
        return [pkg for wave in self.install_waves() for pkg in wave]

    def install_waves(self):
        """Return a list of waves; every package in a wave can install in parallel.

        Kahn's algorithm, processed level by level:
          1. in_degree[p] = number of prerequisites p still waits on
          2. the first wave is every package with in-degree 0
          3. "installing" a wave decrements the in-degree of its dependents;
             any that hit 0 form the next wave
          4. if we finish with packages left over, there is a cycle
        Each vertex and edge is touched once: O(V + E).
        """
        in_degree = {pkg: len(reqs) for pkg, reqs in self.prereqs.items()}
        current = sorted(pkg for pkg, d in in_degree.items() if d == 0)
        waves = []
        placed = 0

        while current:
            waves.append(current)
            placed += len(current)
            nxt = []
            for pkg in current:
                for dep in self.dependents[pkg]:
                    in_degree[dep] -= 1
                    if in_degree[dep] == 0:
                        nxt.append(dep)
            current = sorted(nxt)   # sorted only so output is deterministic

        if placed != len(self.prereqs):
            raise CircularDependencyError(self.find_cycle())
        return waves
