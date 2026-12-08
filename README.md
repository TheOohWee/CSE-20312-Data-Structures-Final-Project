# Package Dependency Resolver

CSE 20312 Data Structures Final Project, Amir Tomashpayev

I picked Package Dependency Resolver, because after studying Kahn's topological sort in class, it was interesting for me, how it could be used and how package managers like npm and pip work under the hood! 

Project: A command line tool that reads a JSON file of packages and their dependencies and prints a valid install order, grouped into stages that can run in parallel. It detects circular dependencies and reports the exact cycle. It models what tools like `pip`, `npm`, and `make` do internally.

I learned OOP this semester in Software Systems, so I wrote all functions under one `DependencyGraph` classs, which was also pretty fun!

## Screenshot
When running without flags:

<img width="1998" height="756" alt="image" src="https://github.com/user-attachments/assets/8e213db6-b0ca-41c3-a3e2-d34372fd3480" />

We can also use flags such as -help --target and -spec:

<img width="1486" height="298" alt="image" src="https://github.com/user-attachments/assets/4705d0d7-eece-43ae-92f3-6d209b5d151f" />

<img width="1462" height="590" alt="image" src="https://github.com/user-attachments/assets/02fd48e9-8b78-49ba-a5d2-02e4f8e6fada" />


## Usage

Use it with the examples:

```
python3 resolver.py examples/webapp.json               # 1. install order
python3 resolver.py examples/webapp.json --target auth # 2. only what auth needs
python3 resolver.py examples/diamond.json --flat       # 3. one package per step
python3 resolver.py examples/cycle.json                # 4. reports the cycle, exit code 1
```

## Design

| Piece | DS / Algorithm | Cost |
|---|---|---|
| Graph storage | Adjacency list, edge is `B -> A` | O(V + E) memory |
| What order do we install packages in? | Kahn's algorithm | O(V + E) |
| Is there a cycle and where? | DFS with white/gray/black coloring | O(V + E) |
| What does this one package need? | BFS over prerequisite edges to extract the needed subgraph | O(V + E) |

## Files

* `dependency_graph.py`: 	the data structure and all three algorithms
* `resolver.py`: the command line tool 
* `test_dependency_graph.py`: unit tests (`python3 -m unittest -v`)
* `benchmark.py`: bootstrap experiment comparing my sort against `graphlib.TopologicalSorter`
* `examples/`: sample inputs for the demo (realistic web app, diamond, cycle)

## Bootstrap project

Extends the HW10B topological sort work: I benchmarked my Kahn implementation against Python's standard library `graphlib.TopologicalSorter` on random DAGs up to 200,000 packages and about 1,000,000 edges. Both scale linearly; mine runs within about 1.0x to 1.5x of the standard library, including graph construction.

## Use of AI

<!-- TODO Amir: edit this so it accurately describes how you used AI. -->
I used Claude to help design and write the initial implementation of the `DependencyGraph` class and the benchmark script. I reviewed and ran all of the code, added unit tests, and I can explain how each part works.

The only thing I didn't like AI do was command line parsing. I don't like argparse, but as long as it works, and I understand it, it is fine.
