#!/usr/bin/env python3
"""Unit tests for DependencyGraph and the CLI. Run: python3 -m unittest -v"""

import io
import random
import unittest
from contextlib import redirect_stderr, redirect_stdout

from dependency_graph import CircularDependencyError, DependencyGraph
import resolver


def assert_valid_order(test, spec, order):
    """Every package must appear after all of its dependencies."""
    position = {pkg: i for i, pkg in enumerate(order)}
    for pkg, deps in spec.items():
        for dep in deps:
            test.assertLess(position[dep], position[pkg], f"{dep} must come before {pkg}")


class TestInstallOrder(unittest.TestCase):
    def test_empty_graph(self):
        self.assertEqual(DependencyGraph().install_waves(), [])

    def test_single_package(self):
        g = DependencyGraph.from_dict({"a": []})
        self.assertEqual(g.install_order(), ["a"])

    def test_linear_chain(self):
        g = DependencyGraph.from_dict({"c": ["b"], "b": ["a"], "a": []})
        self.assertEqual(g.install_order(), ["a", "b", "c"])

    def test_diamond_installs_shared_dep_once(self):
        spec = {"A": ["B", "C"], "B": ["D"], "C": ["D"], "D": []}
        g = DependencyGraph.from_dict(spec)
        order = g.install_order()
        self.assertEqual(order.count("D"), 1)
        assert_valid_order(self, spec, order)
        self.assertEqual(g.install_waves(), [["D"], ["B", "C"], ["A"]])

    def test_disconnected_components(self):
        spec = {"x": ["y"], "y": [], "p": ["q"], "q": []}
        g = DependencyGraph.from_dict(spec)
        self.assertEqual(len(g.install_order()), 4)
        assert_valid_order(self, spec, g.install_order())

    def test_undeclared_dependency_is_added(self):
        g = DependencyGraph.from_dict({"app": ["lib"]})
        self.assertEqual(g.install_order(), ["lib", "app"])

    def test_random_dags_are_valid(self):
        rng = random.Random(20312)
        for _ in range(50):
            n = rng.randint(1, 60)
            # Only allow edges to lower-numbered nodes, so the graph is a DAG.
            spec = {f"p{i}": [f"p{j}" for j in range(i) if rng.random() < 0.1]
                    for i in range(n)}
            order = DependencyGraph.from_dict(spec).install_order()
            self.assertEqual(sorted(order), sorted(spec))
            assert_valid_order(self, spec, order)


class TestCycles(unittest.TestCase):
    def test_self_loop(self):
        g = DependencyGraph.from_dict({"a": ["a"]})
        self.assertEqual(g.find_cycle(), ["a", "a"])
        with self.assertRaises(CircularDependencyError):
            g.install_order()

    def test_three_cycle_reports_path(self):
        g = DependencyGraph.from_dict({"a": ["b"], "b": ["c"], "c": ["a"]})
        with self.assertRaises(CircularDependencyError) as ctx:
            g.install_waves()
        cycle = ctx.exception.cycle
        self.assertEqual(cycle[0], cycle[-1])
        self.assertEqual(set(cycle), {"a", "b", "c"})

    def test_cycle_not_involving_root(self):
        g = DependencyGraph.from_dict({"app": ["x"], "x": ["y"], "y": ["x"]})
        self.assertEqual(set(g.find_cycle()), {"x", "y"})

    def test_dag_has_no_cycle(self):
        g = DependencyGraph.from_dict({"A": ["B", "C"], "B": ["D"], "C": ["D"], "D": []})
        self.assertIsNone(g.find_cycle())

    def test_deep_chain_no_recursion_error(self):
        n = 50_000
        spec = {f"p{i}": [f"p{i-1}"] if i else [] for i in range(n)}
        spec["p0"] = [f"p{n-1}"]  # close the loop
        self.assertEqual(len(DependencyGraph.from_dict(spec).find_cycle()), n + 1)


class TestSubgraph(unittest.TestCase):
    def test_target_only_pulls_needed_packages(self):
        g = DependencyGraph.from_dict({"app": ["a", "b"], "a": ["c"], "b": [], "c": [], "z": []})
        self.assertEqual(g.subgraph_for("a").install_order(), ["c", "a"])

    def test_unknown_target(self):
        with self.assertRaises(KeyError):
            DependencyGraph.from_dict({"a": []}).subgraph_for("nope")


class TestCLI(unittest.TestCase):
    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = resolver.main(list(args))
        return code, out.getvalue(), err.getvalue()

    def test_good_spec(self):
        code, out, _ = self.run_cli("examples/diamond.json")
        self.assertEqual(code, 0)
        self.assertIn("Stage 2: install B, C", out)

    def test_cycle_spec(self):
        code, _, err = self.run_cli("examples/cycle.json")
        self.assertEqual(code, 1)
        self.assertIn("CircularDependencyError", err)

    def test_missing_file(self):
        code, _, _ = self.run_cli("examples/does_not_exist.json")
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
