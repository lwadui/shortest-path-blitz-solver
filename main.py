import os
import heapq


def solve(in_path, out_path):
    with open(in_path, "rb") as f:
        data = f.read()
    nums = list(map(int, data.split()))
    n, m, q = nums[0], nums[1], nums[2]

    answers = ["-1"] * q

    # Group queries by source; answer s == t immediately.
    by_source = {}
    pos = 3 + 3 * m
    for i in range(q):
        s = nums[pos]
        t = nums[pos + 1]
        pos += 2
        if s == t:
            answers[i] = "0"
        else:
            by_source.setdefault(s, []).append((i, t))

    if m == 0 or not by_source:
        with open(out_path, "w") as f:
            f.write("\n".join(answers))
            f.write("\n")
        return

    # Build adjacency list.
    adj = [[] for _ in range(n)]
    p = 3
    for _ in range(m):
        u = nums[p]
        v = nums[p + 1]
        w = nums[p + 2]
        p += 3
        adj[u].append((v, w))

    INF = 1 << 62
    heappush = heapq.heappush
    heappop = heapq.heappop

    # Reuse one dist array across sources via a generation stamp, so a
    # many-source test does not pay for a fresh [INF] * n per source.
    # tmark stamps this source's distinct targets for the early stop.
    dist = [0] * n
    vis = [0] * n
    tmark = [0] * n
    mark = 0

    for s, targets in by_source.items():
        if not adj[s]:
            continue  # no way out of s: every target stays -1
        mark += 1
        remaining = 0
        for _, t in targets:
            if tmark[t] != mark:
                tmark[t] = mark
                remaining += 1

        dist[s] = 0
        vis[s] = mark
        heap = [(0, s)]
        while heap:
            d, u = heappop(heap)
            if d != dist[u]:
                continue
            if tmark[u] == mark:
                tmark[u] = 0
                remaining -= 1
                if remaining == 0:
                    break
            for v, w in adj[u]:
                nd = d + w
                if vis[v] != mark or nd < dist[v]:
                    vis[v] = mark
                    dist[v] = nd
                    heappush(heap, (nd, v))

        for i, t in targets:
            if vis[t] == mark:
                answers[i] = str(dist[t])

    with open(out_path, "w") as f:
        f.write("\n".join(answers))
        f.write("\n")


def main():
    # The docker grader mounts the case at /input and collects /output;
    # the process driver passes stand-in directories through these
    # environment variables instead.
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    name = None
    for entry in os.listdir(in_dir):
        if entry.endswith(".in"):
            name = entry
            break
    case_id = name[:-3]
    solve(os.path.join(in_dir, name), os.path.join(out_dir, case_id + ".out"))


if __name__ == "__main__":
    main()
