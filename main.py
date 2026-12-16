# 32 Road Networks: Fastest Python Shortest Paths
# Multi-source Dijkstra per map; answer = reachable count + sum of distances.
#
# Speed notes (measured, see README):
# - Parse all ints with the C JSON scanner (_json.make_scanner) after turning
#   spaces/newlines into commas; importing json/heapq/os would compile those
#   Python modules on every run, so only C extensions are imported
#   (_json, _heapq, posix).
# - Adjacency as list of (v, w) tuples, tracking max edge weight while
#   building, then pick the solver that fits the map:
#     * dense small map (many parallel roads): collapse to a min-weight
#       matrix and run heap-free O(N^2) Dijkstra;
#     * all weights zero: plain reachability walk;
#     * small weights: bucket Dijkstra (dict of distance -> nodes, heap
#       only over distinct distances);
#     * otherwise: binary-heap Dijkstra with packed integer heap entries
#       (distance << 13 | node, valid since N <= 5000 < 8192).
from _heapq import heappush, heappop, heapify
import _json
import posix

INF = 1 << 62


class _Ctx:
    pass


def main():
    try:
        name = posix.listdir('/input')[0]
        with open('/input/' + name, 'rb') as f:
            data = f.read()
        out_path = '/output/' + (name[:-3] + '.out' if name.endswith('.in') else name + '.out')
    except (OSError, IndexError):
        # Local fallback (not used by the grader): stdin -> stdout.
        import sys
        data = sys.stdin.buffer.read()
        out_path = None
    if not data:
        return
    ctx = _Ctx()
    ctx.object_hook = None
    ctx.object_pairs_hook = None
    ctx.parse_int = int
    ctx.parse_float = float
    ctx.parse_constant = int
    ctx.strict = True
    ctx.memo = {}
    scan = _json.make_scanner(ctx)
    if data[-1] != 10:
        data += b'\n'
    # Numbers are separated by single spaces / LFs and the file ends with LF:
    # map both separators to commas, wrap as a JSON array and let the C
    # scanner produce every int at once. The trailing comma is closed with a
    # dummy 0 (never read: every index below is bounded by the map headers)
    # instead of slicing it off, which would copy the whole translated input.
    a = scan('[' + data.translate(_TBL).decode('ascii') + '0]', 0)[0]

    lines = []
    append_line = lines.append
    push = heappush
    pop = heappop
    p = 1
    for _ in range(a[0]):
        n = a[p]
        m = a[p + 1]
        s = a[p + 2]
        hubs = a[p + 3:p + 3 + s]
        e0 = p + 3 + s
        p = e0 + 3 * m
        if s == n:
            append_line('%d 0' % n)
            continue
        if m == 0:
            append_line('%d 0' % s)
            continue
        if n <= 200 and m * 8 > n * n * 7:
            # Dense map: many parallel roads. Collapse to min weight per
            # ordered pair, then heap-free Dijkstra.
            mat = [[INF] * n for _ in range(n)]
            for i in range(e0, p, 3):
                row = mat[a[i]]
                v = a[i + 1]
                w = a[i + 2]
                if w < row[v]:
                    row[v] = w
            dist = [INF] * n
            used = bytearray(n)
            for h in hubs:
                dist[h] = 0
            cnt = 0
            total = 0
            for _ in range(n):
                u = -1
                du = INF
                for i in range(n):
                    if not used[i] and dist[i] < du:
                        du = dist[i]
                        u = i
                if u < 0 or du >= INF:
                    break
                used[u] = 1
                cnt += 1
                total += du
                row = mat[u]
                for v in range(n):
                    nd = du + row[v]
                    if nd < dist[v]:
                        dist[v] = nd
            append_line('%d %d' % (cnt, total))
            continue
        adj = [[] for _ in range(n)]
        mx = 0
        for i in range(e0, p, 3):
            w = a[i + 2]
            if w > mx:
                mx = w
            adj[a[i]].append((a[i + 1], w))
        if mx == 0:
            seen = bytearray(n)
            stack = list(hubs)
            for h in hubs:
                seen[h] = 1
            cnt = 0
            while stack:
                u = stack.pop()
                cnt += 1
                for v, w in adj[u]:
                    if not seen[v]:
                        seen[v] = 1
                        stack.append(v)
            append_line('%d 0' % cnt)
            continue
        dist = [INF] * n
        settled = 0
        if mx <= 128 or (mx <= 2048 and m >= 5 * n):
            # Bucket Dijkstra: heap holds only distinct distances.
            buckets = {0: list(hubs)}
            for h in hubs:
                dist[h] = 0
            heap = [0]
            get = buckets.get
            while heap:
                d = pop(heap)
                cur = buckets.pop(d, None)
                if cur is None:
                    continue
                for u in cur:
                    if dist[u] != d:
                        continue
                    settled += 1
                    for v, w in adj[u]:
                        nd = d + w
                        if nd < dist[v]:
                            dist[v] = nd
                            if nd == d:
                                cur.append(v)
                            else:
                                b = get(nd)
                                if b is None:
                                    buckets[nd] = [v]
                                    push(heap, nd)
                                else:
                                    b.append(v)
                if settled == n:
                    break
        else:
            heap = list(hubs)
            for h in hubs:
                dist[h] = 0
            heapify(heap)
            while heap:
                x = pop(heap)
                d = x >> 13
                u = x & 8191
                if d != dist[u]:
                    continue
                settled += 1
                if settled == n:
                    break
                for v, w in adj[u]:
                    nd = d + w
                    if nd < dist[v]:
                        dist[v] = nd
                        push(heap, (nd << 13) | v)
        if settled == n:
            append_line('%d %d' % (n, sum(dist)))
        else:
            vals = [d for d in dist if d < INF]
            append_line('%d %d' % (len(vals), sum(vals)))
    out = ('\n'.join(lines) + '\n').encode('ascii')
    if out_path is None:
        import sys
        sys.stdout.buffer.write(out)
        return
    fd = posix.open(out_path, posix.O_WRONLY | posix.O_CREAT | posix.O_TRUNC, 0o644)
    posix.write(fd, out)
    posix._exit(0)


_TBL = bytes.maketrans(b' \n', b',,')

main()
