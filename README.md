# Shortest Path Blitz Solver

![Competition](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6.svg)
![Rank](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/lwadui/shortest-path-blitz-solver/rank.svg)
![Reward](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/lwadui/shortest-path-blitz-solver/reward.svg)

Entry for the make.fun bounty [Shortest Path Blitz: Fastest Solver Wins](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6).

## Task

Given a directed graph with non-negative integer edge weights (up to 10^12)
and Q queries (s, t), output the exact shortest-path weight from s to t for
each query, or -1 when t is unreachable from s. Answers can exceed 2^53, so
all arithmetic is exact integer arithmetic.

## Approach

- Parse the whole input as bytes and convert with a single fast integer pass.
- Group queries by source; `s == t` is answered 0 immediately and an
  edgeless input (M = 0) is answered without building a graph.
- Run one binary-heap Dijkstra per distinct source over a list-of-lists
  adjacency structure, stopping as soon as every distinct target of that
  source has been settled. Repeated query pairs share the same run.
- Reuse a single distance array across sources via a generation stamp, so
  many-source cases never pay for a fresh N-entry list per source.

The program is `main.py` (Python 3.13, standard library only). It reads the
single case file in `/input` and writes answers to `/output/<id>.out`.

## License

MIT — see [LICENSE](LICENSE).
