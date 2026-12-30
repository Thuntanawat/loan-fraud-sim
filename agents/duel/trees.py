"""Small gradient-boosted trees in plain Python.

They correct a linear risk score where signs only mean something together, for example a slightly
altered document in a file that is otherwise too tidy. Retrained now and then on recent audits.
"""
import math
import random


def _sigmoid(z):
    return 1 / (1 + math.exp(-min(30.0, max(-30.0, z))))


def cuts_of(rows, most=8):
    """Up to `most` cut points per feature. An absent feature counts as 0."""
    values = {}
    for f in rows:
        for k, v in f.items():
            if v:
                values.setdefault(k, []).append(v)
    cuts = {}
    for k, v in values.items():
        if len(v) < 20:
            continue
        zeros = len(rows) - len(v)
        if zeros > len(rows) / most:        # mostly absent: spend the cuts on the present values
            seen = sorted(set(v))
            v.sort()
            c = {v[len(v) * i // most] for i in range(1, most)} if len(seen) > 1 else set()
            c |= {min(x for x in seen if x > 0) if seen[-1] > 0 else 0.0}
        else:
            v.sort()
            c = {v[len(v) * i // most] for i in range(1, most)}
        cuts[k] = sorted(c)
    return cuts


def fit(rows, y, w, start, seed, trees=40, depth=3, rate=.12, sample=.5, l2=5.0, least=15, cuts=8):
    """Trees that improve on the log-odds in `start`. Returns nested lists [feature, cut, below, above] or numbers."""
    rng = random.Random(seed)
    cuts, slot, size = cuts_of(rows, cuts), {}, 0
    for k in sorted(cuts):
        slot[k] = size
        size += len(cuts[k]) + 1
    keys = sorted(slot, key=slot.get)
    where = []
    for f in rows:                         # the bin each feature falls in, absent ones included as 0
        line = []
        for k in keys:
            v, n = f.get(k, 0.0), 0
            for c in cuts[k]:
                if v < c:
                    break
                n += 1
            line.append(slot[k] + n)
        where.append(line)
    # The commonest bin of each feature is left out of the sums and found by subtraction.
    often = []
    for j in range(len(keys)):
        n = {}
        for line in where:
            n[line[j]] = n.get(line[j], 0) + 1
        often.append(max(sorted(n), key=n.get))
    short = [[b for b, c in zip(line, often) if b != c] for line in where]
    z, forest = list(start), []
    for _ in range(trees):
        p = [_sigmoid(x) for x in z]
        g = [(a - b) * c for a, b, c in zip(y, p, w)]
        h = [a * (1 - a) * c for a, c in zip(p, w)]

        def grow(ids, left):
            sg, sh = sum(g[i] for i in ids), sum(h[i] for i in ids)
            leaf = rate * max(-2.0, min(2.0, sg / (sh + l2)))
            if not left or len(ids) < 2 * least:
                return leaf
            bg, bh, bn = [0.0] * size, [0.0] * size, [0] * size
            for i in ids:
                a, b = g[i], h[i]
                for s in short[i]:
                    bg[s] += a
                    bh[s] += b
                    bn[s] += 1
            best = (1e-3 + sg * sg / (sh + l2), None)
            for j, k in enumerate(keys):
                lo, hi, c = slot[k], slot[k] + len(cuts[k]) + 1, often[j]
                bg[c], bh[c], bn[c] = sg - sum(bg[lo:hi]) + bg[c], sh - sum(bh[lo:hi]) + bh[c], len(ids) - sum(bn[lo:hi]) + bn[c]
                a = b = n = 0
                for s in range(lo, hi - 1):
                    a, b, n = a + bg[s], b + bh[s], n + bn[s]
                    if n >= least and len(ids) - n >= least:
                        gain = a * a / (b + l2) + (sg - a) ** 2 / (sh - b + l2)
                        if gain > best[0]:
                            best = (gain, (j, s))
            if best[1] is None:
                return leaf
            j, s = best[1]
            below = [i for i in ids if where[i][j] <= s]
            above = [i for i in ids if where[i][j] > s]
            return [keys[j], cuts[keys[j]][s - slot[keys[j]]], grow(below, left - 1), grow(above, left - 1)]
        tree = grow([i for i in range(len(rows)) if rng.random() < sample], depth)
        forest.append(tree)
        for i, f in enumerate(rows):
            z[i] += value(tree, f)
    return forest


def value(tree, f):
    while isinstance(tree, list):
        tree = tree[2] if f.get(tree[0], 0.0) < tree[1] else tree[3]
    return tree


def total(forest, f):
    return sum(value(t, f) for t in forest)
