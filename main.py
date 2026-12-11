import os
import heapq
from itertools import accumulate


def solve(in_path, out_path):
    with open(in_path, "rb") as f:
        data = f.read()
    nums = list(map(int, data.split()))
    n, m, q = nums[0], nums[1], nums[2]

    answers = [-1] * q

    # Group queries by source; answer s == t immediately.
    by_source = {}
    setdefault = by_source.setdefault
    pos = 3 + 3 * m
    for i in range(q):
        s = nums[pos]
        t = nums[pos + 1]
        pos += 2
        if s == t:
            answers[i] = 0
        else:
            setdefault(s, []).append((i, t))

    if m == 0 or not by_source:
        with open(out_path, "w") as f:
            f.write("\n".join(map(str, answers)))
            f.write("\n")
        return

    # Stepped slices pull the edge columns out in C; max() is C too.
    us = nums[3: 3 + 3 * m: 3]
    vs = nums[4: 3 + 3 * m: 3]
    ws = nums[5: 3 + 3 * m: 3]
    maxw = max(ws)

    # Search strategy by field shape:
    # - small weights: Dial buckets over CSR adjacency;
    # - wide frontier, moderate weights: packed-integer heap over CSR;
    # - otherwise: tuple adjacency with a tuple heap (its unpacking
    #   loop beats CSR indexing on low-degree graphs).
    # Bidirectional search replaces the sweep for a source with only
    # a few targets on a big graph with few sources overall: two
    # small balls beat one wide sweep. With hundreds of sources the
    # graphs are small components where a plain sweep is already
    # cheap, so it is gated off there.
    dial = maxw <= 64
    packed_field = (
        not dial and maxw <= 1000000 and m >= 2 * n and 10000 <= n < 32768
    )
    bidir_groups = {}
    if not dial and 1000 <= n < 32768 and len(by_source) <= 20:
        for s, targets in by_source.items():
            if len({t for _, t in targets}) <= 8:
                bidir_groups[s] = targets

    start = to = wt = None
    rstart = rto = rwt = None
    if dial or packed_field or bidir_groups:
        deg = [0] * n
        for u in us:
            deg[u] += 1
        start = [0] + list(accumulate(deg))
        to = [0] * m
        wt = [0] * m
        cursor = start[:-1]
        for u, v, w in zip(us, vs, ws):
            ei = cursor[u]
            to[ei] = v
            wt[ei] = w
            cursor[u] = ei + 1
    if bidir_groups:
        rdeg = [0] * n
        for v in vs:
            rdeg[v] += 1
        rstart = [0] + list(accumulate(rdeg))
        rto = [0] * m
        rwt = [0] * m
        rcursor = rstart[:-1]
        for u, v, w in zip(us, vs, ws):
            ei = rcursor[v]
            rto[ei] = u
            rwt[ei] = w
            rcursor[v] = ei + 1

    adj = None
    if not dial and not packed_field and len(bidir_groups) < len(by_source):
        adj = [[] for _ in range(n)]
        for u, v, w in zip(us, vs, ws):
            adj[u].append((v, w))

    # Reuse dist arrays across runs via generation stamps, so a
    # many-run test does not pay for fresh lists per run. tmark stamps
    # a run's distinct targets for the early stop.
    dist = [0] * n
    vis = [0] * n
    tmark = [0] * n
    distb = [0] * n
    visb = [0] * n
    mark = 0

    heappush = heapq.heappush
    heappop = heapq.heappop

    def bidir(s, t):
        nonlocal mark
        mark += 1
        dist[s] = 0
        vis[s] = mark
        distb[t] = 0
        visb[t] = mark
        hf = [s]
        hb = [t]
        best = -1
        while hf and hb:
            while hf and (hf[0] >> 15) != dist[hf[0] & 32767]:
                heappop(hf)
            while hb and (hb[0] >> 15) != distb[hb[0] & 32767]:
                heappop(hb)
            if not hf or not hb:
                break
            tf = hf[0] >> 15
            tb = hb[0] >> 15
            if best >= 0 and tf + tb >= best:
                break
            if tf <= tb:
                code = heappop(hf)
                u = code & 32767
                du = code >> 15
                if visb[u] == mark:
                    cand = du + distb[u]
                    if best < 0 or cand < best:
                        best = cand
                for ei in range(start[u], start[u + 1]):
                    v = to[ei]
                    nd = du + wt[ei]
                    if vis[v] != mark or nd < dist[v]:
                        vis[v] = mark
                        dist[v] = nd
                        heappush(hf, (nd << 15) | v)
                        if visb[v] == mark:
                            cand = nd + distb[v]
                            if best < 0 or cand < best:
                                best = cand
            else:
                code = heappop(hb)
                u = code & 32767
                du = code >> 15
                if vis[u] == mark:
                    cand = du + dist[u]
                    if best < 0 or cand < best:
                        best = cand
                for ei in range(rstart[u], rstart[u + 1]):
                    v = rto[ei]
                    nd = du + rwt[ei]
                    if visb[v] != mark or nd < distb[v]:
                        visb[v] = mark
                        distb[v] = nd
                        heappush(hb, (nd << 15) | v)
                        if vis[v] == mark:
                            cand = nd + dist[v]
                            if best < 0 or cand < best:
                                best = cand
        return best

    def run_bidir_group(s, targets):
        found = {}
        for t in {t for _, t in targets}:
            found[t] = bidir(s, t)
        for i, t in targets:
            if found[t] >= 0:
                answers[i] = found[t]

    if dial:
        # Dial's algorithm: circular buckets of width C+1 (C = max edge
        # weight). Every queued distance lies in [cur, cur+C]; a bucket
        # holds bare node ids, live iff vis[u] == mark and dist[u] == cur.
        # Bucket index advances by rotation, no modulo in the hot loop.
        mod = maxw + 1
        for s, targets in by_source.items():
            if start[s] == start[s + 1]:
                continue  # nothing reachable from s: targets stay -1
            mark += 1
            remaining = 0
            for t in {t for _, t in targets}:
                tmark[t] = mark
                remaining += 1

            dist[s] = 0
            vis[s] = mark
            buckets = [[] for _ in range(mod)]
            buckets[0].append(s)
            pending = 1
            cur = 0
            bi = 0
            done = False
            while pending and not done:
                b = buckets[bi]
                while b:
                    u = b.pop()
                    pending -= 1
                    if vis[u] != mark or dist[u] != cur:
                        continue
                    if tmark[u] == mark:
                        tmark[u] = 0
                        remaining -= 1
                        if remaining == 0:
                            done = True
                            break
                    for ei in range(start[u], start[u + 1]):
                        v = to[ei]
                        w = wt[ei]
                        nd = cur + w
                        if vis[v] != mark or nd < dist[v]:
                            vis[v] = mark
                            dist[v] = nd
                            nb = bi + w
                            if nb >= mod:
                                nb -= mod
                            buckets[nb].append(v)
                            pending += 1
                if done:
                    break
                cur += 1
                bi += 1
                if bi == mod:
                    bi = 0
                while pending and not buckets[bi]:
                    cur += 1
                    bi += 1
                    if bi == mod:
                        bi = 0

            for i, t in targets:
                if vis[t] == mark:
                    answers[i] = dist[t]
    elif packed_field:
        # Packed-integer heap entries (d << 15) | v: on wide-frontier
        # graphs the single-int sift comparisons beat tuple comparisons,
        # and distances stay below 2^35 so keys are two-digit ints.
        for s, targets in by_source.items():
            if s in bidir_groups:
                run_bidir_group(s, targets)
                continue
            if start[s] == start[s + 1]:
                continue
            mark += 1
            remaining = 0
            for t in {t for _, t in targets}:
                tmark[t] = mark
                remaining += 1

            dist[s] = 0
            vis[s] = mark
            heap = [s]  # packed (0 << 15) | s
            while heap:
                code = heappop(heap)
                d = code >> 15
                u = code & 32767
                if d != dist[u]:
                    continue
                if tmark[u] == mark:
                    tmark[u] = 0
                    remaining -= 1
                    if remaining == 0:
                        break
                for ei in range(start[u], start[u + 1]):
                    v = to[ei]
                    nd = d + wt[ei]
                    if vis[v] != mark or nd < dist[v]:
                        vis[v] = mark
                        dist[v] = nd
                        heappush(heap, (nd << 15) | v)

            for i, t in targets:
                if vis[t] == mark:
                    answers[i] = dist[t]
    else:
        # On big sweeps (few sources) packed-integer heap entries win
        # even at large weights; on many-source fields of small graphs
        # the tuple heap's cheaper pushes win.
        packed_tuple = n < 32768 and len(by_source) <= 20
        for s, targets in by_source.items():
            if s in bidir_groups:
                run_bidir_group(s, targets)
                continue
            if not adj[s]:
                continue
            mark += 1
            remaining = 0
            for t in {t for _, t in targets}:
                tmark[t] = mark
                remaining += 1

            dist[s] = 0
            vis[s] = mark
            if packed_tuple:
                heap = [s]
                while heap:
                    code = heappop(heap)
                    d = code >> 15
                    u = code & 32767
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
                            heappush(heap, (nd << 15) | v)
            else:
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
                    answers[i] = dist[t]

    with open(out_path, "w") as f:
        f.write("\n".join(map(str, answers)))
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
