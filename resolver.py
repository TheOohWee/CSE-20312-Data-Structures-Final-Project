#!/usr/bin/env python3
"""Command line package dependency resolver.

Usage:
    python3 resolver.py examples/webapp.json
    python3 resolver.py examples/webapp.json --target api-server
    python3 resolver.py examples/webapp.json --flat
    python3 resolver.py examples/cycle.json
"""

import argparse
import json
import sys

from dependency_graph import CircularDependencyError, DependencyGraph


def load_spec(path):
    """Read a JSON file of the form {"package": ["dep1", "dep2"], ...}."""
    with open(path) as f:
        spec = json.load(f)
    if not isinstance(spec, dict) or not all(
        isinstance(v, list) for v in spec.values()
    ):
        raise ValueError("Spec must map each package name to a list of dependencies")
    return spec


def main(argv=None):
    parser = argparse.ArgumentParser(description="Resolve package install order.")
    parser.add_argument("spec", help="JSON dependency file")
    parser.add_argument("--target", help="only resolve what this package needs")
    parser.add_argument("--flat", action="store_true",
                        help="print one package per step instead of parallel waves")
    args = parser.parse_args(argv)

    try:
        graph = DependencyGraph.from_dict(load_spec(args.spec))
        if args.target:
            print(f"Resolving dependencies for target: {args.target}")
            graph = graph.subgraph_for(args.target)
        waves = graph.install_waves()
    except CircularDependencyError as e:
        print(f"CircularDependencyError: {e}", file=sys.stderr)
        return 1
    except (OSError, ValueError, KeyError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 2

    if args.flat:
        for i, pkg in enumerate(graph.install_order(), 1):
            print(f"Step {i}: install {pkg}")
    else:
        for i, wave in enumerate(waves, 1):
            note = "  (can run in parallel)" if len(wave) > 1 else ""
            print(f"Stage {i}: install {', '.join(wave)}{note}")
    print(f"Success: {len(graph)} packages in {len(waves)} stages.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
