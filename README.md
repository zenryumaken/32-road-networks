# 32-road-networks

[![make.fun · u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5](https://make.fun/badge/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5.svg)](https://make.fun/bounty/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5)
[![rank](https://make.fun/badge/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5/zenryumaken/32-road-networks/rank.svg)](https://make.fun/bounty/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5)
[![reward](https://make.fun/badge/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5/zenryumaken/32-road-networks/reward.svg)](https://make.fun/bounty/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5)

# 32 Road Networks: Fastest Python Shortest Paths

Entry for the Make.fun bounty `u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5`
(free entry, $2, top 3 paid, deadline 20 Dec 2026 08:00 WIB).

## Task

`main.py` (Python 3.13, standard library only, run as `python3 -P -s main.py`)
reads the single file in `/input/<id>.in` and writes `/output/<id>.out`.
Input: `T` maps (1–32); each map has `N M S` (N ≤ 5000, M ≤ 25000, S ≤ 10),
S hub indices, then M directed roads `u v w` (0 ≤ w ≤ 1,000,000; self-loops
and parallel roads allowed). For each map the answer line is the number of
nodes reachable from any hub and the sum of their shortest distances.

## Approach

- **Parsing:** every integer is parsed at once by the C JSON scanner
  (`_json.make_scanner`) after mapping spaces/newlines to commas with
  `bytes.translate`. Only C extensions are imported (`_json`, `_heapq`,
  `posix`): importing `json`, `heapq` or `os` would compile those Python
  modules again on every run in the read-only sandbox.
- **Adjacency:** list of `(v, w)` tuples per node, tracking the maximum
  edge weight during the build, then the solver is chosen per map:
  - dense small maps (many parallel roads): collapse to a min-weight
    matrix, heap-free O(N²) Dijkstra;
  - all-zero weights: plain reachability walk;
  - small weights: bucket Dijkstra (dict of distance → nodes, heap only
    over distinct distances);
  - otherwise: binary-heap Dijkstra with packed integer heap entries
    (`distance << 13 | node`).
- Output is written with `posix.write` and the process exits via
  `posix._exit` to skip interpreter shutdown work. A stdin/stdout fallback
  exists only for local testing; the grader path uses `/input` → `/output`.

## Verification

Checked against the kit's three public examples (exact match), fuzzed
against a naive reference Dijkstra on random graphs (disconnected,
multi-source, zero/small/large weights, dense parallel roads, self-loops),
and timed on synthetic hidden-test-sized inputs (30k–80k roads per test,
including a largest-size 5000-node / 25000-road / 10-hub map), all well
under the 0.75 s limit. See the submission report for numbers.
