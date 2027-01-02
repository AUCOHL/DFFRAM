# SPDX-License-Identifier: Apache-2.0
"""Shorten excessive detours on weak two-pin SKY130 HD read nets."""

import csv
from bisect import bisect_left, bisect_right
from heapq import heappop, heappush
from itertools import chain

from .antenna_jumpers import NET, WIDTH, WIRE, rectangle

# Nominal SKY130 LEF half enclosures (nm) for the detailed router's vias.
# The lower metal on L1M1 is local interconnect. No new path uses li1.
VIAS = {
    "L1M1_PR_MR": (0, (85, 85), (145, 115)),
    "M1M2_PR": (1, (160, 130), (130, 160)),
    "M1M2_PR_MR": (1, (130, 160), (130, 160)),
    "M2M3_PR": (2, (140, 185), (165, 165)),
    "M3M4_PR": (3, (190, 160), (165, 165)),
    "M4M5_PR": (4, (590, 590), (710, 710)),
}


def wires(text):
    for line in text.splitlines():
        match = WIRE.match(line)
        if not match:
            continue
        x, y = int(match["x"]), int(match["y"])
        u = x if match["x2"] in (None, "*") else int(match["x2"])
        v = y if match["y2"] in (None, "*") else int(match["y2"])
        yield match, (x, y), (u, v)


def wire_body(match):
    return match[0][match.start("layer") :]


def shapes(text):
    for m, a, b in wires(text):
        layer = int(m["layer"][-1])
        via = m["via"]
        if m["layer"] == "li1" and via == "RECT":
            continue
        if via == "RECT":
            dx, dy, du, dv = map(int, m.string[m.end() :].split()[1:5])
            yield layer, (a[0] + dx, a[1] + dy, a[0] + du, a[1] + dv)
        elif via:
            if via.startswith("via"):
                # Multi-cut PDN intersections. Include the full via array.
                lower = int(via[3]) - 1
                lo = hi = (950, 950)
            else:
                lower, lo, hi = VIAS[via]
            if lower:
                yield lower, rectangle(a, a, *lo)
            yield lower + 1, rectangle(a, a, *hi)
        elif m["layer"] != "li1":
            yield layer, rectangle(a, b, int(m["width"] or WIDTH[m["layer"]]) // 2)


def length(text):
    return sum(abs(x - u) + abs(y - v) for _, (x, y), (u, v) in wires(text))


def route_metrics(design):
    """Recount routed signal wires and single-cut vias, excluding power grids."""
    nets = design[design.index("\nNETS ") : design.index("\nEND NETS")]
    dbu = vias = 0
    for m, (x, y), (u, v) in wires(nets):
        if m["via"] and m["via"] != "RECT":
            if m["via"] not in VIAS:
                raise ValueError(f"Unsupported signal via {m['via']}")
            vias += 1
        dbu += abs(x - u) + abs(y - v)
    return {
        "route__vias": vias,
        "route__vias__singlecut": vias,
        "route__vias__multicut": 0,
        "route__wirelength": dbu // 1000,
    }


def path_between(start, end, obstacles, *, margin, bottom, via_cost):
    """Search the local met1–4 track intersections, charging for turns and vias."""

    def grid(a, b, pitches):
        low, high = min(a, b) - margin, max(a, b) + margin
        ticks = {a, b}
        for pitch in pitches:
            ticks.update(range((low // pitch) * pitch + pitch // 2, high, pitch))
        return sorted(ticks)

    xs = grid(start[0], end[0], (460, 920))
    ys = grid(start[1], end[1], (340, 680))
    width = len(xs)
    plane = width * len(ys)
    # Planes 1..4 hold wire blockages. Planes 5..7 hold via blockages.
    blocked = bytearray(8 * plane)

    def mark(index, box, dx, dy):
        x, y, u, v = box
        left, right = bisect_right(xs, x - dx), bisect_left(xs, u + dx)
        low, high = bisect_right(ys, y - dy), bisect_left(ys, v + dy)
        fill = b"\1" * (right - left)
        for row in range(low, high):
            base = plane * index + row * width
            blocked[base + left : base + right] = fill

    for layer, box in obstacles:
        if (
            layer > 4
            or box[2] < xs[0] - 800
            or box[0] > xs[-1] + 800
            or box[3] < ys[0] - 800
            or box[1] > ys[-1] + 800
        ):
            continue
        space = 140 if layer < 3 else 300
        mark(layer, box, space * 3 // 2, space * 3 // 2)
        for lower in (layer - 1, layer):
            if bottom <= lower < 4:
                dx, dy = VIAS[f"M{lower}M{lower + 1}_PR"][1 + layer - lower]
                mark(4 + lower, box, space + dx, space + dy)

    def key(x, y, layer):
        return xs.index(x) + ys.index(y) * width + layer * plane

    def point(vertex):
        return xs[vertex % width], ys[vertex % plane // width], vertex // plane

    source, target = key(*start), key(*end)
    if blocked[source] or blocked[target]:
        return []
    distance = {source: 0}
    prev = {source: source}
    queue = [(0, 0, source)]
    while queue:
        _, cost, i = heappop(queue)
        if cost != distance[i]:
            continue
        if i == target:
            # Retain endpoints, turns and both landings of each via.
            path = []
            last = None
            while True:
                step = i - prev[i]
                if last != step:
                    path.append(point(i))
                if i == source:
                    return path[::-1]
                last, i = step, prev[i]
        x, y, layer = point(i)
        for step in (1, -1, width, -width, plane, -plane):
            j = i + step
            if not bottom * plane <= j < 5 * plane or blocked[j]:
                continue
            u, v, k = point(j)
            if abs(step) == plane:
                if blocked[min(i, j) + 4 * plane] or abs(i - prev[i]) == plane:
                    continue
                delta = via_cost
            else:
                if layer != k or (x != u and y != v):
                    continue
                delta = abs(x - u) + abs(y - v)
            score = cost + delta + (240 if step != i - prev[i] else 0)
            if j in distance and score >= distance[j]:
                continue
            distance[j], prev[j] = score, i
            estimate = abs(u - end[0]) + abs(v - end[1]) + via_cost * abs(k - end[2])
            heappush(queue, (score + estimate, score, j))
    return []


def segments(path):
    rows = []
    for (x, y, layer), (u, v, k) in zip(path, path[1:]):
        if k != layer:
            low = min(layer, k)
            rows.append(f"met{low} ( {x} {y} ) M{low}M{low + 1}_PR")
        else:
            x, u = sorted((x, u))
            y, v = sorted((y, v))
            rows.append(
                f'met{layer} ( {x} {y} ) ( {"*" if x == u else u} {"*" if y == v else v} )'
            )
    return "\n      NEW ".join(rows)


def pin_access(wire):
    """Trace the original metal-1 stubs from both li1 contacts to metal 2."""
    contacts = []
    links = {}
    vias = {}
    for m, a, b in wires(wire):
        if m["via"] == "L1M1_PR_MR":
            contacts.append(a)
        if m["layer"] == "met1":
            if m["via"] == "M1M2_PR":
                vias[a] = m
            elif not m["via"]:
                links.setdefault(a, []).append((b, m))
                links.setdefault(b, []).append((a, m))
    if len(set(contacts)) != 2 or len(contacts) != 2:
        raise ValueError("Expected two read pair contacts")
    keep = set()
    anchors = []
    for p in sorted(contacts):
        while p not in vias:
            options = [
                (other, m) for other, m in links.get(p, ()) if m.string not in keep
            ]
            if len(options) != 1:
                raise ValueError(f"Expected one met1 connection from {p} to met2")
            p, m = options[0]
            keep.add(m.string)
        keep.add(vias[p].string)
        anchors.append((*p, 2))
    stubs = [f"li1 ( {x} {y} ) L1M1_PR_MR" for x, y in contacts]
    stubs.extend(wire_body(m) for m, _, _ in wires(wire) if m.string in keep)
    return sorted(contacts), anchors, stubs


def exchange(design, name, pair):
    """Give the pair the short crossing, then reroute a stronger registered output."""
    ((x, y), (u, v)), (source, sink), stubs = pin_access(pair)
    start = design.index("\nNETS ")
    end = design.index("\nEND NETS", start)
    nets = design[start:end]
    candidates = []
    for m in NET.finditer(nets):
        if not m[1].startswith("ARRAY.Do") or ".OUT Q )" not in m[0]:
            continue
        for wire, a, b in wires(m[0]):
            if (
                wire["layer"] == "met3"
                and not wire["via"]
                and a[0] < x < u < b[0]
                and a[1] == b[1]
                and min(y, v) - 8000 <= a[1] <= max(y, v) + 8000
                and not wire["start_ext"]
                and not wire["end_ext"]
            ):
                candidates.append((m[1], wire, a, b, m[0].replace(wire.string, "")))

    for output, wire, a, b, retained in candidates:
        power = design[design.index("SPECIALNETS ") : design.index("END SPECIALNETS")]
        obstacles = list(shapes(power))
        # Retain the port wires outside the chosen crossing as blockages
        # for the read pair. The port can reuse its own tracks afterwards.
        for m in NET.finditer(nets):
            if m[1] not in (output, name):
                obstacles.extend(shapes(m[0]))
        path = path_between(
            source,
            sink,
            chain(obstacles, shapes(retained)),
            margin=6500,
            bottom=2,
            via_cost=1400,
        )
        if not path:
            continue
        short = (
            "+ ROUTED " + segments(path) + "\n      NEW " + "\n      NEW ".join(stubs)
        )
        if length(short) >= length(pair):
            continue
        obstacles.extend(shapes(short))
        # Limit the search to the congested part of a long port connection.
        left = (max(a[0], x - 24000), a[1], 3)
        right = (min(b[0], u + 24000), a[1], 3)
        alternate = path_between(
            left, right, obstacles, margin=65000, bottom=1, via_cost=4000
        )
        if not alternate:
            continue
        if (left[0] != a[0] and alternate[1][1:] != left[1:]) or (
            right[0] != b[0] and alternate[-2][1:] != right[1:]
        ):
            continue
        alternate[0], alternate[-1] = (*a, 3), (*b, 3)
        new = segments(alternate)
        old = wire_body(wire)

        def replace(m):
            if m[1] == name:
                return m[0].split("+ ROUTED")[0] + short + " ;"
            if m[1] == output:
                if m[0].count(old) != 1:
                    raise ValueError(f"Ambiguous port wire on {output}")
                return m[0].replace(old, new)
            return m[0]

        return design[:start] + NET.sub(replace, nets) + design[end:], (
            name,
            length(pair),
            length(short),
            output,
            b[0] - a[0],
            length("+ ROUTED " + new),
        )
    raise ValueError(f"No legal alternative for the long read pair {name}")


def shorten_pairs(design, directory):
    # On SKY130 HD, the 1x AOI drivers start missing the 0.75 ns slew
    # constraint on long detours. Check actual electrical limits after RCX.
    rows = []
    for m in NET.finditer(design, design.index("\nNETS ")):
        if ".pair_n" in m[1] and length(m[0]) > 64000:
            design, row = exchange(design, m[1], m[0])
            rows.append(row)
    if rows:
        with (directory / "detours.csv").open("w", newline="") as out:
            writer = csv.writer(out, lineterminator="\n")
            writer.writerow(
                [
                    "pair",
                    "old_dbu",
                    "new_dbu",
                    "output",
                    "old_segment_dbu",
                    "new_segment_dbu",
                ]
            )
            writer.writerows(rows)
    return design, len(rows)
