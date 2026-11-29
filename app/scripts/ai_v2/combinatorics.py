"""COMBINATORICS archetypes (Tổ hợp – đếm, nguyên lý Dirichlet, trồng cây) for the v2 AI exams.

Inspired by TIMO / HKIMO grade-2 contest content. Every answer is obtained by brute-force
enumeration of the actual objects (draws, routes, outfits, arrangements, ...) and the
explanations list the cases systematically so a 7-8 year old can follow them.
"""
from __future__ import annotations

import itertools
import math
from functools import lru_cache

from build_ai_exams import (  # noqa: F401
    BuildError, INK, PALETTE, join_vi, line, make, numeric, place, place_last, poly, shape,
    sorted_options, svg_doc, text,
)

RED, BLUE, GREEN, YELLOW, ORANGE, PURPLE, PINK = PALETTE
BLACK, WHITE = "#374151", "#ffffff"


def _num(ans, t, mistakes, unit=None, lo=1, step=1):
    fmt = (lambda v: f"{v} {unit}") if unit else str
    return numeric(ans, t, mistakes=mistakes, lo=lo, step=step, fmt=fmt)


def _group_lines(items, key, show, limit=None):
    """Group enumerated objects by key(item) and describe each group on one line."""
    groups = {}
    for it in items:
        groups.setdefault(key(it), []).append(it)
    out = []
    for k, grp in groups.items():
        shown = grp if limit is None else grp[:limit]
        out.append(f"{k}: " + "; ".join(show(g) for g in shown) + f" ({len(grp)} cách)")
    return out


# ------------------------------------------------------------------ 1. Dirichlet: bốc trong túi tối

def _item_icon(kind, cx, cy, fill):
    if kind == "sock":
        pts = [(-7, -15), (5, -15), (5, 4), (14, 8), (14, 15), (-7, 15)]
        return poly([(cx + x, cy + y) for x, y in pts], fill)
    if kind == "pencil":
        body = f'<rect x="{cx - 5:.1f}" y="{cy - 16:.1f}" width="10" height="22" fill="{fill}" stroke="{INK}" stroke-width="2"/>'
        return body + poly([(cx - 5, cy + 6), (cx + 5, cy + 6), (cx, cy + 16)], "#fde68a")
    return shape("circle", cx, cy, 13, fill)


def _bag_svg(colors, icon):
    gap = 36
    maxc = max(c[3] for c in colors)
    w = maxc * gap + 40
    h = len(colors) * gap + 24
    x0 = (600 - w) / 2
    body = [f'<rect x="{x0:.1f}" y="12" width="{w}" height="{h}" rx="18" fill="#e5e7eb" stroke="{INK}" stroke-width="3"/>']
    for i, (_, _, hx, n) in enumerate(colors):
        for j in range(n):
            body.append(_item_icon(icon, x0 + 20 + gap / 2 + j * gap, 12 + 12 + gap / 2 + i * gap, hx))
    return svg_doc(600, h + 26, "".join(body))


def tc_draw_sure(p, t):
    """Bốc trong bóng tối: ít nhất bao nhiêu lần để chắc chắn đạt yêu cầu (vét cạn mọi cách bốc)."""
    colors, mode, k = p["colors"], p["mode"], p.get("k", 1)
    item, cont, who = p["item_vi"], p["cont_vi"], p["who"]
    counts = [c[3] for c in colors]
    m = len(colors)
    tgt = p.get("target", 0)

    def ok(d):
        if mode == "same":
            return max(d) >= k
        if mode == "color":
            return d[tgt] >= k
        return min(d) >= 1

    ans, worst = None, None
    for n in range(1, sum(counts) + 1):
        bad = [d for d in itertools.product(*[range(c + 1) for c in counts]) if sum(d) == n and not ok(d)]
        if not bad:
            ans = n
            break
        worst = max(bad, key=lambda d: [d[i] for i in range(m)])
    if ans is None or worst is None or sum(worst) != ans - 1:
        raise BuildError("draw_sure")
    if mode == "same":
        goal_vi, goal_en = f"có {k} {item} cùng màu", f"{k} of the same colour"
        mistakes = [k, (k - 1) * m, m, sum(counts), ans + 1]
    elif mode == "color":
        goal_vi = f"có {k} {item} màu {colors[tgt][0]}"
        goal_en = f"{k} {colors[tgt][1]} one" + ("s" if k > 1 else "")
        mistakes = [k, sum(counts) - counts[tgt], sum(counts), ans + 1]
    else:
        goal_vi, goal_en = f"có đủ cả {m} màu", f"at least one of every colour"
        mistakes = [m, ans - 1, sum(counts), max(counts) + 1]
    have = join_vi([f"{c[3]} {item} {c[0]}" for c in colors])
    have_en = ", ".join(f"{c[3]} {c[1]}" for c in colors)
    got = join_vi([f"{n} {item} {c[0]}" for n, c in zip(worst, colors) if n])
    opts, idx = _num(ans, t, mistakes)
    expl = [
        f"Nghĩ đến trường hợp xui nhất: {who} lấy ra {got}. Như vậy đã lấy {ans - 1} {item} mà vẫn chưa {goal_vi}.",
        f"Lấy thêm 1 {item} nữa thì dù {item} đó màu gì cũng chắc chắn {goal_vi}.",
        f"Vậy {who} phải lấy ít nhất {ans - 1} + 1 = {ans} {item}.",
        "Mẹo: muốn \"chắc chắn\" thì phải tính trường hợp xui xẻo nhất rồi cộng thêm 1.",
    ]
    vi = (f"{p['intro_vi']} Trong {cont} có {have}. Không nhìn vào {cont}, {who} phải lấy ra ít nhất bao nhiêu "
          f"{item} để chắc chắn {goal_vi}?")
    en = (f"{p['intro_en']} It holds {have_en} {p['item_en']}. Without looking, how many must {who} take out "
          f"to be sure to get {goal_en}?")
    return make("logic", vi, en, opts, idx, expl, _bag_svg(colors, p.get("icon", "ball")))


# ------------------------------------------------------------------ 2. Dirichlet: chia vào hộp

@lru_cache(maxsize=None)
def _min_max(n, k):
    """Smallest possible size of the fullest box when n things go into k boxes (enumerated)."""
    best = n
    for bars in itertools.combinations(range(n + k - 1), k - 1):
        prev, big = -1, 0
        for b in bars + (n + k - 1,):
            big = max(big, b - prev - 1)
            prev = b
        best = min(best, big)
    return best


def tc_pigeon_share(p, t):
    """Nguyên lý Dirichlet: chia N vật vào k ngăn."""
    k, mode = p["k"], p["mode"]
    box, thing = p["box_vi"], p["thing_vi"]
    if mode == "atleast":
        N = p["N"]
        ans = _min_max(N, k)
        q, r = divmod(N, k)
        spread = [q + 1] * r + [q] * (k - r)
        opts, idx = _num(ans, t, [N // k if N % k else ans - 1, k, N - k, ans + 1])
        expl = [
            f"Chia thật đều để {box} nhiều nhất có ít nhất có thể: {' + '.join(map(str, spread))} = {N}.",
            f"Nếu {box} nào cũng chỉ có nhiều nhất {ans - 1} {thing} thì cả {k} {box} có nhiều nhất "
            f"{k} × {ans - 1} = {k * (ans - 1)} {thing}, chưa đủ {N}.",
            f"Vậy chắc chắn có một {box} có ít nhất {ans} {thing}.",
        ]
        vi, en = p["vi"].format(N=N, k=k), p["en"].format(N=N, k=k)
    else:
        m = p["m"]
        ans = next(n for n in range(1, 100) if _min_max(n, k) >= m)
        opts, idx = _num(ans, t, [k * (m - 1), k * m, m * k + 1, k + m])
        expl = [
            f"Trường hợp xui nhất: mỗi {box} trong {k} {box} đều có {m - 1} {thing}, "
            f"tức là {k} × {m - 1} = {k * (m - 1)} {thing} mà chưa có {box} nào đủ {m}.",
            f"Thêm 1 {thing} nữa thì {thing} đó rơi vào {box} nào cũng làm {box} ấy đủ {m}.",
            f"Vậy cần ít nhất {k * (m - 1)} + 1 = {ans} {thing}.",
        ]
        vi, en = p["vi"].format(m=m, k=k), p["en"].format(m=m, k=k)
    return make("logic", vi, en, opts, idx, expl)


# ------------------------------------------------------------------ 3. Trồng cây khép kín / không ở hai đầu

def _square_svg(s):
    x0, y0, a = 220, 22, 160
    body = [f'<rect x="{x0}" y="{y0}" width="{a}" height="{a}" fill="#dcfce7" stroke="{INK}" stroke-width="3"/>']
    for x, y in [(x0, y0), (x0 + a, y0), (x0, y0 + a), (x0 + a, y0 + a)]:
        body.append(f'<circle cx="{x}" cy="{y}" r="7" fill="#92400e" stroke="{INK}" stroke-width="2"/>')
    body.append(text(x0 + a / 2, y0 + a + 22, f"{s} m", size=18))
    body.append(text(x0 + a + 34, y0 + a / 2, f"{s} m", size=18))
    return svg_doc(600, a + 60, "".join(body))


def tc_trees_loop(p, t):
    """Trồng cây quanh hồ tròn / giữa hai nhà (không ở đầu) / cọc rào quanh vườn vuông."""
    mode, g = p["mode"], p["g"]
    svg = None
    if mode == "circle":
        L = p["L"]
        if L % g:
            raise BuildError("trees circle")
        spots = sorted({x % L for x in range(0, L + 1, g)})
        ans = len(spots)
        opts, idx = _num(ans, t, [ans + 1, ans - 1, ans + 2], unit=p["unit_vi"])
        expl = [
            f"Đi một vòng quanh {p['place_vi']} dài {L} m, cứ {g} m một {p['unit_vi']}: {L} : {g} = {L // g} khoảng.",
            f"Vì đường đi khép kín, {p['unit_vi']} cuối cùng trùng với {p['unit_vi']} đầu tiên, nên số {p['unit_vi']} bằng số khoảng: {ans} {p['unit_vi']}.",
            "Mẹo: đường khép kín (vòng tròn) thì số cây = số khoảng cách.",
        ]
    elif mode == "between":
        L = p["L"]
        if L % g:
            raise BuildError("trees between")
        spots = [x for x in range(0, L + 1, g) if 0 < x < L]
        ans = len(spots)
        opts, idx = _num(ans, t, [ans + 1, ans + 2, ans - 1], unit=p["unit_vi"])
        expl = [
            f"Từ đầu này đến đầu kia dài {L} m, chia thành {L} : {g} = {L // g} khoảng, mỗi khoảng {g} m.",
            f"Các {p['unit_vi']} đứng ở những chỗ cách đầu thứ nhất: {', '.join(f'{x} m' for x in spots)}.",
            f"Hai đầu không có {p['unit_vi']} nên số {p['unit_vi']} ít hơn số khoảng 1: {L // g} − 1 = {ans}.",
        ]
    else:
        s = p["s"]
        if s % g:
            raise BuildError("trees square")
        pts = set()
        for v in range(0, s + 1, g):
            pts |= {(v, 0), (v, s), (0, v), (s, v)}
        ans = len(pts)
        per = s // g + 1
        opts, idx = _num(ans, t, [4 * per, 4 * per - 1, 4 * (s // g) - 4, per], unit=p["unit_vi"])
        expl = [
            f"Mỗi cạnh dài {s} m có {s} : {g} = {s // g} khoảng, nên mỗi cạnh có {s // g} + 1 = {per} {p['unit_vi']} (tính cả 2 góc).",
            f"4 cạnh: {per} × 4 = {4 * per}, nhưng mỗi {p['unit_vi']} ở góc bị đếm 2 lần (thuộc 2 cạnh), nên bớt đi 4: {4 * per} − 4 = {ans}.",
            f"Cách khác: hàng rào khép kín dài {s} × 4 = {4 * s} m, số {p['unit_vi']} = số khoảng = {4 * s} : {g} = {ans}.",
        ]
        svg = _square_svg(s)
    return make("measurement", p["vi"], p["en"], opts, idx, expl, svg)


# ------------------------------------------------------------------ 4. Cưa gỗ, cắt dây

def tc_saw_log(p, t):
    """Số lần cưa = số đoạn − 1."""
    mode, m = p["mode"], p["m"]
    if mode == "time":
        P = p["P"]
        pieces, cuts = 1, 0
        while pieces < P:
            pieces, cuts = pieces + 1, cuts + 1
        ans = cuts * m
        opts, idx = _num(ans, t, [P * m, (P + 1) * m, ans - m], unit=p["unit_vi"], step=m)
        expl = [
            f"Mỗi lần cưa thì khúc gỗ có thêm 1 đoạn: 1 lần → 2 đoạn, 2 lần → 3 đoạn, … nên muốn có {P} đoạn cần cưa {P} − 1 = {cuts} lần.",
            f"Thời gian: {cuts} × {m} = {ans} {p['unit_vi']}.",
            f"Chú ý: không phải {P} × {m} = {P * m}, vì đoạn cuối cùng không cần cưa.",
        ]
    elif mode == "pieces":
        T = p["T"]
        if T % m:
            raise BuildError("saw pieces")
        pieces, used = 1, 0
        while used < T:
            used += m
            pieces += 1
        ans = pieces
        opts, idx = _num(ans, t, [T // m, T // m + 2, T // m - 1], unit="đoạn")
        expl = [
            f"Số lần cắt: {T} : {m} = {T // m} lần.",
            f"Mỗi lần cắt có thêm 1 đoạn, ban đầu có 1 đoạn nên sau {T // m} lần cắt có {T // m} + 1 = {ans} đoạn.",
            "Mẹo: số đoạn luôn nhiều hơn số lần cắt 1.",
        ]
    else:
        L, d = p["L"], p["d"]
        if L % d:
            raise BuildError("saw rope")
        left, cuts = L, 0
        while left > d:
            left -= d
            cuts += 1
        ans = cuts * m
        opts, idx = _num(ans, t, [(L // d) * m, (L // d + 1) * m, L // d], unit=p["unit_vi"], step=m)
        expl = [
            f"Sợi dài {L} cm cắt thành các đoạn {d} cm thì được {L} : {d} = {L // d} đoạn.",
            f"Được {L // d} đoạn thì chỉ cần cắt {L // d} − 1 = {cuts} lần (đoạn cuối tự có, không phải cắt).",
            f"Thời gian: {cuts} × {m} = {ans} {p['unit_vi']}.",
        ]
    return make("measurement", p["vi"], p["en"], opts, idx, expl)


# ------------------------------------------------------------------ 5. Đi cầu thang giữa các tầng

def tc_floors(p, t):
    """Đếm số đoạn cầu thang giữa các tầng (tầng 1 → tầng 4 chỉ có 3 đoạn)."""
    mode = p["mode"]
    if mode == "steps":
        S, a, c = p["S"], p["a"], p["c"]
        flights = sum(1 for _ in range(a, c))
        ans = flights * S
        opts, idx = _num(ans, t, [c * S, (c - a + 1) * S, ans + 1], unit="bậc", step=S)
        expl = [
            f"Từ tầng {a} lên tầng {c}, bạn đi qua các đoạn: " + ", ".join(f"tầng {f} → {f + 1}" for f in range(a, c)) + f", tức là {flights} đoạn cầu thang.",
            f"Mỗi đoạn có {S} bậc: {flights} × {S} = {ans} bậc.",
            f"Chú ý: lên đến tầng {c} chỉ có {c} − {a} = {flights} đoạn, không phải {c} đoạn.",
        ]
    elif mode == "time":
        b, T, c = p["b"], p["T"], p["c"]
        f1 = b - 1
        if T % f1:
            raise BuildError("floors time")
        per = T // f1
        ans = sum(per for _ in range(1, c))
        opts, idx = _num(ans, t, [T * c // b if T * c % b == 0 else ans + per, c * per, ans - per], unit="giây", step=per)
        expl = [
            f"Từ tầng 1 lên tầng {b} chỉ có {b} − 1 = {f1} đoạn cầu thang, nên mỗi đoạn đi hết {T} : {f1} = {per} giây.",
            f"Từ tầng 1 lên tầng {c} có {c} − 1 = {c - 1} đoạn.",
            f"Thời gian: {c - 1} × {per} = {ans} giây.",
        ]
    else:
        X, Y, a, b, c = p["X"], p["Y"], p["a"], p["b"], p["c"]
        up = sum(X for _ in range(a, b))
        down = sum(Y for _ in range(c, b))
        ans = up + down
        opts, idx = _num(ans, t, [(b - a + 1) * X + (b - c + 1) * Y, b * X + b * Y, up + (b - c) * X, ans + 1], unit="giây")
        expl = [
            f"Đi lên từ tầng {a} đến tầng {b}: {b} − {a} = {b - a} tầng, hết {b - a} × {X} = {up} giây.",
            f"Đi xuống từ tầng {b} đến tầng {c}: {b} − {c} = {b - c} tầng, hết {b - c} × {Y} = {down} giây.",
            f"Tổng cộng: {up} + {down} = {ans} giây.",
        ]
    return make("measurement", p["vi"], p["en"], opts, idx, expl)


# ------------------------------------------------------------------ 6. Chọn trang phục / thực đơn

def _shirt(cx, cy, fill):
    pts = [(-12, -26), (12, -26), (34, -12), (26, 0), (18, -6), (18, 26), (-18, 26), (-18, -6), (-26, 0), (-34, -12)]
    return poly([(cx + x, cy + y) for x, y in pts], fill)


def _bottom(kind, cx, cy, fill):
    if kind == "skirt":
        pts = [(-16, -20), (16, -20), (28, 20), (-28, 20)]
    else:
        pts = [(-20, -20), (20, -20), (23, 20), (4, 20), (0, -2), (-4, 20), (-23, 20)]
    return poly([(cx + x, cy + y) for x, y in pts], fill)


def _clothes_svg(groups, bottom_kind):
    body = []
    for row, (_, _, items) in enumerate(groups):
        n = len(items)
        for i, (_, _, hx) in enumerate(items):
            cx = 300 + (i - (n - 1) / 2) * 90
            cy = 45 + row * 90
            body.append(_shirt(cx, cy, hx) if row == 0 else _bottom(bottom_kind, cx, cy, hx))
    return svg_doc(600, 45 + 90 * (len(groups) - 1) + 50, "".join(body))


def tc_outfits(p, t):
    """Quy tắc nhân: áo × quần (có thể có một luật cấm)."""
    groups = p["groups"]
    forbid = [set(f) for f in p.get("forbid", [])]
    same_bad = p.get("no_same_color", False)
    combos = []
    for combo in itertools.product(*[g[2] for g in groups]):
        names = [c[0] for c in combo]
        if any(f <= set(names) for f in forbid):
            continue
        if same_bad and len({c[2] for c in combo}) < len(combo):
            continue
        combos.append(combo)
    ans = len(combos)
    sizes = [len(g[2]) for g in groups]
    total = math.prod(sizes)
    opts, idx = _num(ans, t, [total, sum(sizes), total - 1 if total != ans else total + 2, ans + 1])
    lines = _group_lines(combos, key=lambda c: c[0][0].capitalize(),
                         show=lambda c: " + ".join(x[0] for x in c[1:]))
    expl = [f"Chọn {groups[0][0]} trước, rồi xem mỗi {groups[0][0]} đi được với những gì:", *lines]
    if ans != total:
        expl.append(f"Nếu không có điều kiện thì có {' × '.join(map(str, sizes))} = {total} cách; bỏ đi {total - ans} cách bị cấm, còn {ans} cách.")
    else:
        expl.append(f"Tổng cộng: {' × '.join(map(str, sizes))} = {ans} cách.")
    svg = _clothes_svg(groups, p["svg"]) if p.get("svg") else None
    return make("logic", p["vi"], p["en"], opts, idx, expl, svg)


# ------------------------------------------------------------------ 7. Đếm đường đi trên bản đồ

def _paths(edges, s, e):
    adj = {}
    for i, (u, v, _) in enumerate(edges):
        adj.setdefault(u, []).append((v, i))
        adj.setdefault(v, []).append((u, i))
    out = []

    def dfs(node, seen, route):
        if node == e:
            out.append(list(route))
            return
        for nb, i in adj.get(node, []):
            if nb not in seen:
                route.append((node, nb, i))
                dfs(nb, seen | {nb}, route)
                route.pop()

    dfs(s, {s}, [])
    return out


def _road_seqs(edges, path):
    return list(itertools.product(*[[(i, k) for k in range(edges[i][2])] for _, _, i in path]))


def _map_svg(towns, edges):
    body = []
    for u, v, c in edges:
        x1, y1 = towns[u][0], towns[u][1]
        x2, y2 = towns[v][0], towns[v][1]
        L = math.hypot(x2 - x1, y2 - y1)
        nx, ny = -(y2 - y1) / L, (x2 - x1) / L
        for k in range(c):
            off = (k - (c - 1) / 2) * 30 * 2
            mx, my = (x1 + x2) / 2 + nx * off, (y1 + y2) / 2 + ny * off
            body.append(f'<path d="M {x1:.1f},{y1:.1f} Q {mx:.1f},{my:.1f} {x2:.1f},{y2:.1f}" fill="none" '
                        f'stroke="#a16207" stroke-width="4" stroke-linecap="round"/>')
    for name, (x, y, fill) in towns.items():
        body.append(f'<circle cx="{x}" cy="{y}" r="24" fill="{fill}" stroke="{INK}" stroke-width="3"/>')
        body.append(text(x, y + 1, name, size=20))
    h = max(y for x, y, _ in towns.values()) + 40
    return svg_doc(600, h, "".join(body))


def tc_routes(p, t):
    """Đếm số cách đi giữa các địa điểm (quy tắc nhân + cộng), có thể đi rồi về không lặp đường."""
    towns, edges, s, e = p["towns"], p["edges"], p["start"], p["end"]
    paths = _paths(edges, s, e)
    name = lambda path: " → ".join([path[0][0]] + [st[1] for st in path])  # noqa: E731
    if p["mode"] == "oneway":
        rows, ans = [], 0
        for path in paths:
            n = len(_road_seqs(edges, path))
            ans += n
            cs = [edges[i][2] for _, _, i in path]
            rows.append(f"Đi {name(path)}: " + (f"{' × '.join(map(str, cs))} = {n} cách." if len(cs) > 1 else f"{n} cách."))
        direct = [path for path in paths if len(path) == 1]
        long_only = ans - sum(len(_road_seqs(edges, q)) for q in direct)
        mistakes = [sum(c for _, _, c in edges), long_only, ans + 1, ans - 1]
        expl = ["Chia thành các trường hợp theo những nơi đi qua:", *rows, f"Cộng tất cả: {ans} cách."]
    else:
        if len(paths) != 1:
            raise BuildError("roundtrip expects a single town path")
        go = _road_seqs(edges, paths[0])
        back_paths = _paths(edges, e, s)
        back = [seq for bp in back_paths for seq in _road_seqs(edges, bp)]
        per = {sum(1 for b in back if not set(b) & set(g)) for g in go}
        if len(per) != 1:
            raise BuildError("roundtrip uneven")
        r = per.pop()
        ans = len(go) * r
        cs = [edges[i][2] for _, _, i in paths[0]]
        mistakes = [len(go) * len(go), len(go), len(go) + r, ans + 1]
        expl = [
            f"Lượt đi {name(paths[0])}: {' × '.join(map(str, cs))} = {len(go)} cách.",
            "Lượt về không được đi lại con đường đã đi, nên mỗi chặng còn ít hơn 1 con đường: "
            + " × ".join(f"({c} − 1)" for c in reversed(cs)) + f" = {r} cách.",
            f"Mỗi cách đi ghép với {r} cách về: {len(go)} × {r} = {ans} cách.",
        ]
    opts, idx = _num(ans, t, mistakes)
    svg = _map_svg({k: tuple(v) for k, v in towns.items()}, edges)
    return make("logic", p["vi"], p["en"], opts, idx, expl, svg)


# ------------------------------------------------------------------ 8. Xếp hàng

def tc_row_order(p, t):
    """Đếm số cách xếp hàng (có thể kèm điều kiện)."""
    names, mode = p["names"], p["mode"]
    X, Y = p.get("x"), p.get("y")
    rows = []
    for perm in itertools.permutations(names):
        if mode == "first" and perm[0] != X:
            continue
        if mode == "adjacent" and abs(perm.index(X) - perm.index(Y)) != 1:
            continue
        if mode == "not_end" and perm.index(X) in (0, len(perm) - 1):
            continue
        rows.append(perm)
    ans = len(rows)
    n = len(names)
    mistakes = [math.factorial(n), n, n * (n - 1), ans // 2, ans + 2]
    opts, idx = _num(ans, t, mistakes)
    lines = _group_lines(rows, key=lambda r: f"{r[0]} đứng đầu", show=lambda r: " – ".join(r))
    expl = [p["hint_vi"], *lines, f"Tổng cộng có {ans} cách xếp."]
    return make("logic", p["vi"], p["en"], opts, idx, expl)


# ------------------------------------------------------------------ 9. Lập số từ các tấm thẻ

def _cards_svg(cards):
    n = len(cards)
    body = []
    for i, d in enumerate(cards):
        x = 300 + (i - (n - 1) / 2) * 80 - 30
        body.append(f'<rect x="{x:.1f}" y="14" width="60" height="78" rx="8" fill="#fff7ed" stroke="{INK}" stroke-width="3"/>')
        body.append(text(x + 30, 54, str(d), size=38, fill="#c2410c"))
    return svg_doc(600, 108, "".join(body))


def tc_card_numbers(p, t):
    """Ghép thẻ số thành số có hai chữ số (mỗi thẻ dùng một lần)."""
    cards, cond = p["cards"], p.get("cond")
    nums = set()
    for a, b in itertools.permutations(cards, 2):
        if a == 0:
            continue
        v = 10 * a + b
        if cond == "even" and v % 2:
            continue
        nums.add(v)
    nums = sorted(nums)
    ans = len(nums)
    k = len(cards)
    opts, idx = _num(ans, t, [k * (k - 1), k * k, ans + 1, ans - 1, k])
    by_tens = {}
    for v in nums:
        by_tens.setdefault(v // 10, []).append(v)
    lines = [f"Hàng chục là {d}: " + ", ".join(map(str, vs)) + f" ({len(vs)} số)" for d, vs in by_tens.items()]
    expl = [p["hint_vi"], *lines, f"Tổng cộng: {ans} số."]
    return make("arithmetic", p["vi"], p["en"], opts, idx, expl, _cards_svg(cards))


# ------------------------------------------------------------------ 10. Số cách trả tiền / đạt điểm

def tc_coin_ways(p, t):
    """Liệt kê có hệ thống các cách tạo một tổng từ các giá trị cho trước."""
    vals, amount = p["vals"], p["amount"]
    ways = []
    for cnt in itertools.product(*[range(amount // v + 1) for v in vals]):
        if sum(c * v for c, v in zip(cnt, vals)) == amount:
            ways.append(cnt)
    ways.sort(key=lambda c: tuple(-x for x in reversed(c)))
    ans = len(ways)

    def show(cnt):
        parts = []
        for c, v in sorted(zip(cnt, vals), key=lambda z: -z[1]):
            parts += [str(v)] * c
        return " + ".join(parts)

    opts, idx = _num(ans, t, [ans - 1, ans + 1, ans + 2, len(vals)])
    big = max(vals)
    groups = {}
    for cnt in ways:
        groups.setdefault(cnt[vals.index(big)], []).append(cnt)
    lines = [f"{c} {p['big_vi']}: " + "; ".join(f"{amount} = {show(w)}" for w in ws) + f" ({len(ws)} cách)"
             for c, ws in sorted(groups.items(), reverse=True)]
    expl = [f"Liệt kê theo số {p['big_vi']} (loại {big}), từ nhiều đến ít; phần còn lại chia tiếp cho các loại nhỏ hơn:",
            *lines, f"Tổng cộng: {ans} cách."]
    return make(p.get("topic", "arithmetic"), p["vi"], p["en"], opts, idx, expl)


# ------------------------------------------------------------------ 11. Tô màu sọc cờ / tầng bánh / toa tàu

def _stripes_svg(pic, n, colors):
    body = []
    if pic == "flag":
        x0, y0, w, h = 200, 20, 220, 150
        body.append(line(x0 - 4, y0 - 6, x0 - 4, y0 + h + 40, width=6, color="#78350f"))
        for i in range(n):
            body.append(f'<rect x="{x0}" y="{y0 + i * h / n:.1f}" width="{w}" height="{h / n:.1f}" fill="#ffffff" stroke="{INK}" stroke-width="2.5"/>')
            body.append(text(x0 + w / 2, y0 + (i + 0.5) * h / n, str(i + 1), size=18, fill="#9ca3af"))
        top = y0 + h + 50
    elif pic == "cake":
        widths = [120 + 60 * i for i in range(n)]
        y = 20
        for i, w in enumerate(widths):
            body.append(f'<rect x="{300 - w / 2:.1f}" y="{y}" width="{w}" height="44" rx="6" fill="#ffffff" stroke="{INK}" stroke-width="2.5"/>')
            body.append(text(300, y + 22, f"tầng {i + 1}", size=16, fill="#9ca3af"))
            y += 44
        top = y + 24
    else:
        w = 104
        x0 = 300 - n * (w + 10) / 2
        for i in range(n):
            x = x0 + i * (w + 10)
            body.append(f'<rect x="{x:.1f}" y="30" width="{w}" height="60" rx="6" fill="#ffffff" stroke="{INK}" stroke-width="2.5"/>')
            body.append(text(x + w / 2, 60, f"toa {i + 1}", size=16, fill="#9ca3af"))
            for dx in (24, w - 24):
                body.append(f'<circle cx="{x + dx:.1f}" cy="96" r="9" fill="{BLACK}"/>')
            if i:
                body.append(line(x - 10, 70, x, 70, width=3))
        top = 130
    for i, (vi, _, hx) in enumerate(colors):
        cx = 300 + (i - (len(colors) - 1) / 2) * 110
        body.append(f'<rect x="{cx - 46:.1f}" y="{top}" width="26" height="26" rx="4" fill="{hx}" stroke="{INK}" stroke-width="2"/>')
        body.append(text(cx - 14, top + 13, vi, size=16, anchor="start"))
    return svg_doc(600, top + 40, "".join(body))


def tc_flag_colors(p, t):
    """Tô màu các phần xếp thành hàng: mỗi màu một lần / hai phần kề nhau khác màu."""
    n, colors, mode = p["n"], p["colors"], p["mode"]
    fixed = p.get("fixed", {})
    names = [c[0] for c in colors]
    rows = []
    for combo in itertools.product(range(len(colors)), repeat=n):
        if mode == "once" and len(set(combo)) != n:
            continue
        if mode == "adjdiff" and any(combo[i] == combo[i + 1] for i in range(n - 1)):
            continue
        if any(combo[i] != c for i, c in fixed.items()):
            continue
        rows.append(tuple(names[c] for c in combo))
    ans = len(rows)
    k = len(colors)
    opts, idx = _num(ans, t, [k ** n, k * n, math.factorial(k), ans // 2, ans + 2])
    lines = _group_lines(rows, key=lambda r: f"{p['part_vi']} 1 {r[0]}", show=lambda r: " – ".join(r))
    expl = [p["hint_vi"], *lines, f"Tổng cộng: {ans} cách tô."]
    return make("logic", p["vi"], p["en"], opts, idx, expl, _stripes_svg(p["pic"], n, colors))


# ------------------------------------------------------------------ 12. Chọn hai người / hai món

def tc_pick_two(p, t):
    """Chọn 2 trong nhóm: không thứ tự, có vai trò khác nhau, hoặc có cặp không được đi cùng."""
    items, mode = p["items"], p["mode"]
    if mode == "roles":
        picks = list(itertools.permutations(items, 2))
        show = lambda c: f"{c[0]} – {c[1]}"  # noqa: E731
        key = lambda c: f"{p['role1_vi']} là {c[0]}"  # noqa: E731
    else:
        picks = list(itertools.combinations(items, 2))
        if mode == "conflict":
            bad = set(p["bad"])
            picks = [c for c in picks if set(c) != bad]
        show = lambda c: f"{c[0]} và {c[1]}"  # noqa: E731
        key = lambda c: f"Có {c[0]}"  # noqa: E731
    ans = len(picks)
    n = len(items)
    opts, idx = _num(ans, t, [n * (n - 1), n * (n - 1) // 2, n, ans + 1, ans - 1, 2 * n])
    lines = _group_lines(picks, key=key, show=show)
    expl = [p["hint_vi"], *lines, f"Tổng cộng: {ans} cách."]
    return make("logic", p["vi"], p["en"], opts, idx, expl)


# ------------------------------------------------------------------ 13. Leo cầu thang 1 hoặc 2 bậc

def _stairs_svg(n, broken):
    w = 460 / n
    body = []
    for s in range(n + 1):
        x = 70 + s * w - w
        y = 210 - s * 26
        if s == 0:
            continue
        fill = "#fecaca" if s in broken else "#e9edc9"
        body.append(f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{230 - y}" fill="{fill}" stroke="{INK}" stroke-width="1.5"/>')
        body.append(text(x + w / 2, y + 13, str(s), size=14))
        if s in broken:
            body.append(line(x + 8, y + 22, x + w - 8, y + 40, width=4, color=RED))
            body.append(line(x + w - 8, y + 22, x + 8, y + 40, width=4, color=RED))
    return svg_doc(600, 240, "".join(body))


def tc_climb_ways(p, t):
    """Đếm số cách đi lên n bậc, mỗi lần 1 hoặc 2 bậc (có thể có bậc hỏng)."""
    n, steps = p["n"], tuple(p.get("steps", (1, 2)))
    broken = set(p.get("broken", ()))
    seqs = []
    for length in range(1, n + 1):
        for seq in itertools.product(steps, repeat=length):
            if sum(seq) != n:
                continue
            spots = list(itertools.accumulate(seq))
            if broken & set(spots):
                continue
            seqs.append(seq)
    ans = len(seqs)
    opts, idx = _num(ans, t, [ans - 1, ans + 1, n, ans + 2, n + 1])
    by_len = {}
    for s in seqs:
        by_len.setdefault(len(s), []).append(s)
    lines = [f"{p.get('move_vi', 'Bước')} {k} lần: " + "; ".join(" + ".join(map(str, s)) for s in ss) + f" ({len(ss)} cách)"
             for k, ss in sorted(by_len.items(), reverse=True)]
    expl = [p["hint_vi"], *lines, f"Tổng cộng: {ans} cách."]
    svg = _stairs_svg(n, broken) if p.get("svg") else None
    return make("logic", p["vi"], p["en"], opts, idx, expl, svg)


# ------------------------------------------------------------------ 14. Xúc xắc và domino

def tc_dice_pairs(p, t):
    """Đếm các cặp số trên hai xúc xắc (có thứ tự) hoặc các quân domino (không thứ tự)."""
    kind, rule, v = p["kind"], p["rule"], p["v"]
    if kind == "dice":
        pairs = list(itertools.product(range(1, 7), repeat=2))
        show = lambda pr: f"{p['c1_vi']} {pr[0]} – {p['c2_vi']} {pr[1]}"  # noqa: E731
    else:
        pairs = list(itertools.combinations_with_replacement(range(0, p["top"] + 1), 2))
        show = lambda pr: f"{pr[0]}|{pr[1]}"  # noqa: E731
    test = {
        "sum": lambda a, b: a + b == v,
        "has": lambda a, b: v in (a, b),
        "diff": lambda a, b: abs(a - b) == v,
    }[rule]
    hits = [pr for pr in pairs if test(*pr)]
    ans = len(hits)
    unordered = len({tuple(sorted(h)) for h in hits})
    mistakes = [ans - 1, ans + 1, unordered if unordered != ans else ans + 2, ans * 2]
    opts, idx = _num(ans, t, mistakes)
    expl = [p["hint_vi"], "Liệt kê: " + "; ".join(show(h) for h in hits) + ".", f"Có tất cả {ans} {p['count_vi']}."]
    return make("logic", p["vi"], p["en"], opts, idx, expl)


# ------------------------------------------------------------------ 15. Chia thành các phần

def tc_split_piles(p, t):
    """Chia N vật: vào các hộp có tên (mỗi hộp ít nhất m) hoặc thành tổng các số khác nhau."""
    N, k, mode = p["N"], p["k"], p["mode"]
    if mode == "ordered":
        lo = p["min"]
        sols = [c for c in itertools.product(range(lo, N + 1), repeat=k) if sum(c) == N]
        show = lambda c: " + ".join(map(str, c))  # noqa: E731
        mistakes = [len(sols) - 1, len(sols) + 1, N - 1, len({tuple(sorted(c)) for c in sols})]
        lines = _group_lines(sols, key=lambda c: f"{p['names'][0]} có {c[0]}".capitalize(), show=show)
    else:
        sols = [c for c in itertools.combinations(range(1, N + 1), k) if sum(c) == N]
        show = lambda c: f"{N} = " + " + ".join(map(str, c))  # noqa: E731
        allk = [c for c in itertools.combinations_with_replacement(range(1, N + 1), k) if sum(c) == N]
        mistakes = [len(sols) - 1, len(sols) + 1, len(allk), len(sols) * 6]
        lines = _group_lines(sols, key=lambda c: f"Số nhỏ nhất là {c[0]}", show=show)
    ans = len(sols)
    opts, idx = _num(ans, t, mistakes)
    expl = [p["hint_vi"], *lines, f"Tổng cộng: {ans} cách."]
    return make("logic", p["vi"], p["en"], opts, idx, expl)


# ------------------------------------------------------------------ 16. Xếp tháp / xâu hạt hai màu

def _tower_svg(n, colors, horizontal):
    body = []
    if horizontal:
        body.append(line(300 - n * 30 - 30, 50, 300 + n * 30 + 30, 50, width=3))
        for i in range(n):
            cx = 300 + (i - (n - 1) / 2) * 60
            body.append(f'<circle cx="{cx:.1f}" cy="50" r="24" fill="#ffffff" stroke="{INK}" stroke-width="2.5"/>')
            body.append(text(cx, 51, str(i + 1), size=16, fill="#9ca3af"))
        top = 100
    else:
        for i in range(n):
            y = 20 + (n - 1 - i) * 50
            body.append(f'<rect x="275" y="{y}" width="50" height="50" fill="#ffffff" stroke="{INK}" stroke-width="2.5"/>')
            body.append(text(300, y + 25, str(i + 1), size=16, fill="#9ca3af"))
        top = 20 + n * 50 + 20
    for i, (vi, _, hx) in enumerate(colors):
        cx = 300 + (i - (len(colors) - 1) / 2) * 120
        body.append(f'<rect x="{cx - 46:.1f}" y="{top}" width="26" height="26" rx="4" fill="{hx}" stroke="{INK}" stroke-width="2"/>')
        body.append(text(cx - 14, top + 13, vi, size=16, anchor="start"))
    return svg_doc(600, top + 40, "".join(body))


def tc_towers(p, t):
    """Xếp n khối (hạt), mỗi cái một trong 2 màu: tất cả / không có 2 cái màu X sát nhau / đúng e cái màu X."""
    n, colors, mode = p["n"], p["colors"], p["mode"]
    names = [c[0] for c in colors]
    X = p.get("x", 0)
    rows = []
    for combo in itertools.product(range(len(colors)), repeat=n):
        if mode == "no_adj" and any(combo[i] == X == combo[i + 1] for i in range(n - 1)):
            continue
        if mode == "exact" and combo.count(X) != p["e"]:
            continue
        rows.append(tuple(names[c] for c in combo))
    ans = len(rows)
    opts, idx = _num(ans, t, [2 * n, 2 ** n, n, ans + 1, ans - 1])
    lines = _group_lines(rows, key=lambda r: f"{p['part_vi']} 1 {r[0]}", show=lambda r: " – ".join(r))
    expl = [p["hint_vi"], *lines, f"Tổng cộng: {ans} cách."]
    return make("logic", p["vi"], p["en"], opts, idx, expl, _tower_svg(n, colors, p.get("horizontal", False)))


# ------------------------------------------------------------------ 17. Bỏ các vật giống nhau vào hộp

def tc_identical_boxes(p, t):
    """Bỏ n vật giống hệt nhau vào k hộp có tên (hộp có thể trống)."""
    n, boxes = p["n"], p["boxes"]
    k = len(boxes)
    sols = [c for c in itertools.product(range(n + 1), repeat=k) if sum(c) == n]
    sols.sort(reverse=True)
    ans = len(sols)
    opts, idx = _num(ans, t, [k ** n, k, n * k, ans - 1, ans + 1])
    lines = _group_lines(sols, key=lambda c: f"{boxes[0]} có {c[0]}".capitalize(),
                         show=lambda c: " – ".join(map(str, c)))
    expl = [p["hint_vi"], *lines, f"Tổng cộng: {ans} cách."]
    return make("logic", p["vi"], p["en"], opts, idx, expl)


# ------------------------------------------------------------------ 18. Cặp số có tổng cho trước / tổng hay gặp nhất

def tc_pair_sum(p, t):
    """Đếm cặp thẻ có tổng cho trước, hoặc tìm tổng có nhiều cách xảy ra nhất của hai vòng quay."""
    if p["mode"] == "pairs":
        cards, S = p["cards"], p["S"]
        pairs = [c for c in itertools.combinations(cards, 2) if sum(c) == S]
        ans = len(pairs)
        half = [c for c in cards if 2 * c == S]
        opts, idx = _num(ans, t, [ans + 1, 2 * ans, ans - 1, ans + 2])
        expl = [
            p["hint_vi"],
            "Các cặp: " + "; ".join(f"{a} + {b} = {S}" for a, b in pairs) + ".",
            f"Có {ans} cặp." + (f" Chú ý: {half[0]} + {half[0]} không được vì chỉ có một số {half[0]}." if half else ""),
        ]
    else:
        A, B = p["A"], p["B"]
        ways = {}
        for a, b in itertools.product(A, B):
            ways.setdefault(a + b, []).append((a, b))
        best = max(len(v) for v in ways.values())
        top = [s for s, v in ways.items() if len(v) == best]
        if len(top) != 1:
            raise BuildError("pair_sum most not unique")
        ans = top[0]
        pick = [s for s in sorted(ways, key=lambda s: (-len(ways[s]), s)) if s != ans][:4]
        opts, idx = sorted_options(ans, pick + [ans])
        expl = [
            p["hint_vi"],
            *[f"Tổng {s}: " + "; ".join(f"{a} + {b}" for a, b in ways[s]) + f" ({len(ways[s])} cách)" for s in sorted(ways)],
            f"Tổng {ans} có nhiều cách xảy ra nhất ({best} cách).",
        ]
    return make("logic", p["vi"], p["en"], opts, idx, expl)


# ====================================================================== uses

ARCHETYPES = [
    dict(fn=tc_draw_sure, category="combinatorics", uses=[
        ("A", dict(mode="same", k=2, who="Nam", item_vi="chiếc tất", item_en="socks", icon="sock", cont_vi="ngăn kéo",
                   colors=[("đỏ", "red", RED, 5), ("xanh", "blue", BLUE, 4)],
                   intro_vi="Phòng của Nam bị mất điện, tối om.", intro_en="The light in Nam's room is off and his sock drawer is dark.")),
        ("B", dict(mode="color", k=2, target=0, who="Mai", item_vi="cái bút chì", item_en="pencils", icon="pencil", cont_vi="hộp bút",
                   colors=[("đỏ", "red", RED, 3), ("xanh", "green", GREEN, 4), ("vàng", "yellow", YELLOW, 5)],
                   intro_vi="Mai bịt mắt chơi trò đoán màu.", intro_en="Mai plays a blindfold game with a pencil box.")),
        ("C", dict(mode="each", who="Bin", item_vi="quả bóng", item_en="balls", icon="ball", cont_vi="túi vải",
                   colors=[("đỏ", "red", RED, 5), ("xanh", "blue", BLUE, 3), ("vàng", "yellow", YELLOW, 2)],
                   intro_vi="Cô giáo cần đủ bóng các màu cho trò chơi.", intro_en="The teacher has a cloth bag of balls for a game.")),
    ]),
    dict(fn=tc_pigeon_share, category="combinatorics", uses=[
        ("A", dict(mode="atleast", N=7, k=3, box_vi="chuồng", thing_vi="con chim",
                   vi="Có {N} con chim bồ câu bay về {k} cái chuồng, con nào cũng vào một chuồng. Chắc chắn có một chuồng có ít nhất bao nhiêu con chim?",
                   en="{N} pigeons fly into {k} coops. At least how many pigeons must be in some coop for sure?")),
        ("B", dict(mode="need", m=3, k=4, box_vi="vị kem", thing_vi="bạn",
                   vi="Quầy kem có {k} vị kem. Mỗi bạn nhỏ đến mua đúng 1 cây kem. Cần ít nhất bao nhiêu bạn đến mua để chắc chắn có {m} bạn chọn cùng một vị?",
                   en="An ice-cream stand has {k} flavours and each child buys one ice cream. At least how many children must come to be sure that {m} of them chose the same flavour?")),
        ("B", dict(mode="atleast", N=22, k=7, box_vi="thứ", thing_vi="bạn",
                   vi="Lớp 2A có {N} bạn. Năm nay, sinh nhật của mỗi bạn rơi vào một thứ trong tuần (từ thứ Hai đến Chủ nhật). Chắc chắn có ít nhất bao nhiêu bạn có sinh nhật rơi vào cùng một thứ?",
                   en="Class 2A has {N} pupils. This year each birthday falls on one of the 7 days of the week. At least how many pupils must have their birthday on the same day of the week?")),
    ]),
    dict(fn=tc_trees_loop, category="combinatorics", uses=[
        ("A", dict(mode="circle", L=30, g=5, unit_vi="cây", place_vi="hồ",
                   vi="Quanh một cái hồ hình tròn dài 30 m, người ta trồng các cây liễu, hai cây liền nhau cách nhau 5 m. Có tất cả bao nhiêu cây liễu?",
                   en="Willow trees are planted around a round pond 30 m around, 5 m apart. How many willow trees are there?")),
        ("B", dict(mode="between", L=40, g=5, unit_vi="cột đèn",
                   vi="Nhà Hoa và nhà Bình cách nhau 40 m. Ở giữa hai nhà, người ta dựng các cột đèn, cứ 5 m một cột, nhưng không dựng cột sát nhà Hoa và sát nhà Bình. Có bao nhiêu cột đèn?",
                   en="Hoa's and Binh's houses are 40 m apart. Lamp posts stand between them every 5 m, but not right next to either house. How many lamp posts are there?")),
        ("C", dict(mode="square", s=12, g=3, unit_vi="cọc",
                   vi="Bác Ba rào xung quanh một mảnh vườn hình vuông, mỗi cạnh dài 12 m. Cứ 3 m bác chôn một cái cọc, ở cả 4 góc vườn đều có cọc. Bác cần tất cả bao nhiêu cái cọc?",
                   en="Uncle Ba fences a square garden with 12 m sides, putting a post every 3 m and a post at each of the 4 corners. How many posts does he need?")),
    ]),
    dict(fn=tc_saw_log, category="combinatorics", uses=[
        ("A", dict(mode="time", P=5, m=3, unit_vi="phút",
                   vi="Bác thợ mộc cưa một khúc gỗ dài thành 5 đoạn. Mỗi lần cưa mất 3 phút. Bác cưa xong hết bao nhiêu phút?",
                   en="A carpenter saws a log into 5 pieces. Each cut takes 3 minutes. How long does it take?")),
        ("A", dict(mode="pieces", T=20, m=4,
                   vi="Bố cắt một ống tre thành nhiều đoạn. Mỗi lần cắt mất 4 phút và bố cắt tất cả 20 phút. Ống tre được cắt thành bao nhiêu đoạn?",
                   en="Dad cuts a bamboo pole into pieces. Each cut takes 4 minutes and he cuts for 20 minutes in total. How many pieces are there?")),
        ("B", dict(mode="rope", L=60, d=10, m=2, unit_vi="giây",
                   vi="Mẹ có một sợi ruy băng dài 60 cm. Mẹ cắt sợi ruy băng thành các đoạn dài 10 cm, mỗi lần cắt mất 2 giây. Mẹ cắt xong hết bao nhiêu giây?",
                   en="Mum has a 60 cm ribbon and cuts it into 10 cm pieces. Each cut takes 2 seconds. How many seconds does she need?")),
    ]),
    dict(fn=tc_floors, category="combinatorics", uses=[
        ("A", dict(mode="steps", S=10, a=1, c=4,
                   vi="Giữa hai tầng liền nhau của nhà Tí có 10 bậc cầu thang. Tí đi bộ từ tầng 1 lên tầng 4. Tí đi qua bao nhiêu bậc cầu thang?",
                   en="There are 10 steps between two neighbouring floors of Ti's building. Ti walks from floor 1 up to floor 4. How many steps does he climb?")),
        ("B", dict(mode="time", b=3, T=20, c=6,
                   vi="An đi bộ từ tầng 1 lên tầng 3 hết 20 giây. Nhà An ở tầng 6. Nếu đi đều như vậy, An đi từ tầng 1 lên đến nhà mình hết bao nhiêu giây?",
                   en="An walks from floor 1 to floor 3 in 20 seconds. An lives on floor 6. Walking at the same speed, how long does it take from floor 1 to home?")),
        ("B", dict(mode="updown", X=8, Y=5, a=2, b=6, c=1,
                   vi="Trong một tòa nhà, Minh đi lên mỗi tầng hết 8 giây, đi xuống mỗi tầng hết 5 giây. Minh đi từ tầng 2 lên tầng 6 để lấy sách, rồi đi xuống tầng 1. Minh đi hết tất cả bao nhiêu giây?",
                   en="In a building Minh takes 8 seconds to go up one floor and 5 seconds to go down one floor. He goes from floor 2 up to floor 6, then down to floor 1. How many seconds does he walk?")),
    ]),
    dict(fn=tc_outfits, category="combinatorics", uses=[
        ("A", dict(svg="shorts",
                   groups=[("áo", "shirt", [("áo đỏ", "red", RED), ("áo vàng", "yellow", YELLOW), ("áo xanh lá", "green", GREEN)]),
                           ("quần", "shorts", [("quần xanh", "blue", BLUE), ("quần đen", "black", BLACK)])],
                   vi="Lan có 3 cái áo và 2 cái quần như hình. Mỗi ngày Lan mặc 1 áo và 1 quần. Lan có bao nhiêu cách chọn bộ quần áo khác nhau?",
                   en="Lan has the 3 shirts and 2 pairs of shorts shown. Each day she wears one shirt and one pair of shorts. How many different outfits can she make?")),
        ("B", dict(svg="skirt", no_same_color=True,
                   groups=[("áo", "shirt", [("áo đỏ", "red", RED), ("áo xanh", "blue", BLUE), ("áo trắng", "white", WHITE)]),
                           ("váy", "skirt", [("váy đỏ", "red", RED), ("váy xanh", "blue", BLUE), ("váy vàng", "yellow", YELLOW)])],
                   vi="Hoa có 3 cái áo (đỏ, xanh, trắng) và 3 cái váy (đỏ, xanh, vàng). Hoa không thích mặc áo và váy cùng màu. Hoa có bao nhiêu cách chọn 1 áo và 1 váy?",
                   en="Hoa has 3 shirts (red, blue, white) and 3 skirts (red, blue, yellow). She never wears a shirt and skirt of the same colour. How many ways can she choose one shirt and one skirt?")),
        ("C", dict(forbid=[("xôi", "nước cam")],
                   groups=[("món ăn", "food", [("bánh mì", "bread", None), ("bánh bao", "bun", None), ("xôi", "sticky rice", None)]),
                           ("đồ uống", "drink", [("sữa", "milk", None), ("nước cam", "orange juice", None)]),
                           ("hoa quả", "fruit", [("chuối", "banana", None), ("táo", "apple", None)])],
                   vi="Bữa sáng ở nhà Gấu Con có 3 món ăn (bánh mì, bánh bao, xôi), 2 đồ uống (sữa, nước cam) và 2 loại hoa quả (chuối, táo). Gấu Con chọn 1 món ăn, 1 đồ uống và 1 loại hoa quả, nhưng mẹ dặn: ăn xôi thì không uống nước cam. Gấu Con có bao nhiêu cách chọn bữa sáng?",
                   en="Little Bear's breakfast has 3 foods (bread, steamed bun, sticky rice), 2 drinks (milk, orange juice) and 2 fruits (banana, apple). He picks one of each, but sticky rice may not go with orange juice. How many breakfasts can he choose?")),
    ]),
    dict(fn=tc_routes, category="combinatorics", uses=[
        ("A", dict(mode="oneway", start="T", end="H",
                   towns={"T": (80, 80, "#fde68a"), "G": (300, 80, "#bbf7d0"), "H": (520, 80, "#bfdbfe")},
                   edges=[("T", "G", 3), ("G", "H", 2)],
                   vi="Từ làng Thỏ (T) đến làng Gấu (G) có 3 con đường, từ làng Gấu đến làng Hươu (H) có 2 con đường như hình. Thỏ muốn đi từ làng Thỏ đến làng Hươu, phải đi qua làng Gấu. Thỏ có bao nhiêu cách đi?",
                   en="There are 3 roads from Rabbit village (T) to Bear village (G) and 2 roads from Bear village to Deer village (H). How many ways can Rabbit go from T to H through G?")),
        ("B", dict(mode="oneway", start="N", end="S",
                   towns={"N": (80, 170, "#fde68a"), "B": (300, 60, "#fbcfe8"), "S": (520, 170, "#bfdbfe")},
                   edges=[("N", "B", 2), ("B", "S", 3), ("N", "S", 1)],
                   vi="Na đi từ nhà (N) đến trường (S). Na có thể ghé qua nhà bà (B) hoặc đi thẳng. Từ nhà Na đến nhà bà có 2 con đường, từ nhà bà đến trường có 3 con đường, và có 1 con đường đi thẳng từ nhà Na đến trường. Na có bao nhiêu cách đi đến trường (mỗi nơi đi qua nhiều nhất một lần)?",
                   en="Na goes from home (N) to school (S), either via Grandma's house (B) or directly. There are 2 roads N–B, 3 roads B–S and 1 road N–S. How many ways can Na get to school, visiting each place at most once?")),
        ("C", dict(mode="roundtrip", start="T", end="K",
                   towns={"T": (80, 80, "#fde68a"), "M": (300, 80, "#fecaca"), "K": (520, 80, "#d9f99d")},
                   edges=[("T", "M", 3), ("M", "K", 2)],
                   vi="Từ tổ kiến (T) đến cây nấm (M) có 3 con đường, từ cây nấm đến kho thóc (K) có 2 con đường. Chú kiến đi từ tổ đến kho thóc rồi quay về tổ, đều phải qua cây nấm, và không đi lại con đường nào đã đi. Chú kiến có bao nhiêu cách đi cả đi lẫn về?",
                   en="There are 3 paths from the ant nest (T) to the mushroom (M) and 2 paths from the mushroom to the barn (K). The ant goes from the nest to the barn and back, always via the mushroom, never using a path twice. How many ways can it make the round trip?")),
    ]),
    dict(fn=tc_row_order, category="combinatorics", uses=[
        ("A", dict(mode="all", names=["An", "Bình", "Chi"],
                   hint_vi="Chọn bạn đứng đầu, rồi đổi chỗ hai bạn còn lại:",
                   vi="Ba bạn An, Bình, Chi đứng thành một hàng ngang để chụp ảnh. Có bao nhiêu cách xếp ba bạn?",
                   en="An, Binh and Chi stand in a row for a photo. In how many ways can they line up?")),
        ("B", dict(mode="first", x="Thỏ", names=["Thỏ", "Gấu", "Mèo", "Chó"],
                   hint_vi="Thỏ đứng đầu rồi, chỉ cần xếp Gấu, Mèo, Chó vào 3 chỗ sau:",
                   vi="Thỏ, Gấu, Mèo và Chó xếp thành một hàng dọc để đi qua cầu. Thỏ là đội trưởng nên phải đi đầu tiên. Có bao nhiêu cách xếp hàng?",
                   en="Rabbit, Bear, Cat and Dog line up to cross a bridge. Rabbit is the leader and must go first. How many ways can they line up?")),
        ("C", dict(mode="adjacent", x="Mai", y="Lan", names=["Mai", "Lan", "Hà", "Tú"],
                   hint_vi="Mai và Lan luôn đứng sát nhau. Liệt kê theo bạn đứng đầu hàng:",
                   vi="Bốn bạn Mai, Lan, Hà, Tú xếp thành một hàng ngang. Mai và Lan là đôi bạn thân nên muốn đứng cạnh nhau. Có bao nhiêu cách xếp hàng?",
                   en="Mai, Lan, Ha and Tu stand in a row. Best friends Mai and Lan want to stand next to each other. How many ways are there?")),
    ]),
    dict(fn=tc_card_numbers, category="combinatorics", uses=[
        ("A", dict(cards=[1, 3, 5],
                   hint_vi="Chọn thẻ làm chữ số hàng chục, rồi chọn một thẻ khác làm hàng đơn vị:",
                   vi="Tí có 3 tấm thẻ ghi các số 1, 3, 5. Tí ghép 2 tấm thẻ thành một số có hai chữ số. Tí ghép được bao nhiêu số khác nhau?",
                   en="Ti has 3 cards showing 1, 3 and 5. He puts 2 cards side by side to make a 2-digit number. How many different numbers can he make?")),
        ("B", dict(cards=[0, 2, 7],
                   hint_vi="Số có hai chữ số không thể bắt đầu bằng 0, nên hàng chục chỉ là 2 hoặc 7:",
                   vi="Cô giáo đưa cho Na 3 tấm thẻ số 0, 2, 7. Na chọn 2 tấm thẻ đặt cạnh nhau để được số có hai chữ số. Na lập được bao nhiêu số như vậy?",
                   en="The teacher gives Na 3 cards: 0, 2, 7. Na places 2 of them side by side to make a 2-digit number. How many such numbers can she make?")),
        ("C", dict(cards=[0, 1, 2, 3], cond="even",
                   hint_vi="Số chẵn có chữ số hàng đơn vị là 0 hoặc 2; hàng chục không được là 0:",
                   vi="Bình có 4 tấm thẻ số 0, 1, 2, 3. Bình ghép 2 tấm thẻ thành một số chẵn có hai chữ số. Bình ghép được bao nhiêu số chẵn khác nhau?",
                   en="Binh has 4 cards: 0, 1, 2, 3. He makes an even 2-digit number with 2 of the cards. How many different even numbers can he make?")),
    ]),
    dict(fn=tc_coin_ways, category="combinatorics", uses=[
        ("A", dict(vals=[1, 2], amount=6, big_vi="tờ 2 nghìn", topic="measurement",
                   vi="Mẹ mua một gói kẹo giá 6 nghìn đồng. Mẹ chỉ có các tờ 1 nghìn đồng và 2 nghìn đồng (mỗi loại có nhiều tờ). Mẹ có bao nhiêu cách trả đúng 6 nghìn đồng? (Chỉ tính số tờ mỗi loại, không tính thứ tự đưa tiền.)",
                   en="Mum buys sweets for 6 thousand dong using only 1-thousand and 2-thousand notes (she has plenty of each). How many ways can she pay exactly? (Only the number of each note counts, not the order.)")),
        ("B", dict(vals=[1, 2, 5], amount=7, big_vi="lần trúng cọc vàng",
                   vi="Trong trò ném vòng, mỗi lần trúng cọc xanh được 1 điểm, cọc đỏ được 2 điểm, cọc vàng được 5 điểm. Bin được tất cả 7 điểm. Có bao nhiêu khả năng khác nhau về số lần Bin ném trúng mỗi loại cọc?",
                   en="In a ring toss, a green peg scores 1, a red peg 2 and a yellow peg 5. Bin scores 7 points. How many different possibilities are there for how many times he hit each kind of peg?")),
        ("C", dict(vals=[1, 2, 5], amount=9, big_vi="quả cân 5 kg", topic="measurement",
                   vi="Cô bán hàng có rất nhiều quả cân loại 1 kg, 2 kg và 5 kg. Cô muốn đặt các quả cân lên một đĩa cân sao cho tổng đúng 9 kg. Có bao nhiêu cách chọn các quả cân?",
                   en="A shopkeeper has plenty of 1 kg, 2 kg and 5 kg weights and puts some on one pan to make exactly 9 kg. How many ways can she choose the weights?")),
    ]),
    dict(fn=tc_flag_colors, category="combinatorics", uses=[
        ("A", dict(mode="once", n=3, pic="flag", part_vi="Sọc",
                   colors=[("đỏ", "red", RED), ("vàng", "yellow", YELLOW), ("xanh", "blue", BLUE)],
                   hint_vi="Mỗi màu dùng đúng một lần. Chọn màu cho sọc 1, rồi xếp hai màu còn lại:",
                   vi="Hùng tô một lá cờ có 3 sọc ngang bằng 3 màu đỏ, vàng, xanh, mỗi sọc một màu và mỗi màu dùng đúng một lần. Hùng có bao nhiêu cách tô?",
                   en="Hung colours a flag with 3 horizontal stripes using red, yellow and blue, each colour exactly once. How many ways can he colour it?")),
        ("B", dict(mode="adjdiff", n=3, pic="cake", part_vi="Tầng",
                   colors=[("hồng", "pink", PINK), ("trắng", "white", WHITE), ("nâu", "brown", "#a16207")],
                   hint_vi="Hai tầng sát nhau phải khác màu (tầng 1 và tầng 3 được cùng màu). Liệt kê theo màu tầng 1:",
                   vi="Bác thợ làm bánh phủ kem cho một chiếc bánh 3 tầng. Mỗi tầng phủ một màu: hồng, trắng hoặc nâu. Hai tầng sát nhau phải khác màu. Bác có bao nhiêu cách phủ kem?",
                   en="A baker covers a 3-layer cake, each layer in pink, white or brown icing. Touching layers must have different colours. How many ways are there?")),
        ("C", dict(mode="adjdiff", n=4, pic="train", part_vi="Toa", fixed={0: 0},
                   colors=[("đỏ", "red", RED), ("xanh", "blue", BLUE), ("vàng", "yellow", YELLOW)],
                   hint_vi="Toa 1 đã là màu đỏ. Mỗi toa sau chỉ cần khác màu toa ngay trước nó:",
                   vi="Đoàn tàu đồ chơi của Tôm có 4 toa xếp thành hàng. Tôm sơn mỗi toa một màu đỏ, xanh hoặc vàng sao cho hai toa nối liền nhau khác màu, và toa 1 phải màu đỏ. Tôm có bao nhiêu cách sơn?",
                   en="Tom's toy train has 4 cars in a row. He paints each car red, blue or yellow so that coupled cars differ, and car 1 must be red. How many ways can he paint it?")),
    ]),
    dict(fn=tc_pick_two, category="combinatorics", uses=[
        ("A", dict(mode="pair", items=["dâu", "sô-cô-la", "vani", "cốm"],
                   hint_vi="Chọn 2 vị khác nhau, không quan tâm vị nào múc trước. Liệt kê theo vị đầu tiên:",
                   vi="Quán kem có 4 vị: dâu, sô-cô-la, vani và cốm. Hà mua một cốc kem gồm 2 viên khác vị nhau. Hà có bao nhiêu cách chọn?",
                   en="An ice-cream shop has 4 flavours: strawberry, chocolate, vanilla and green rice. Ha buys a cup with 2 scoops of different flavours. How many choices does she have?")),
        ("B", dict(mode="roles", role1_vi="Tổ trưởng", items=["Long", "Mai", "Nga", "Phú"],
                   hint_vi="Tổ trưởng và tổ phó là hai việc khác nhau, nên \"Long – Mai\" khác \"Mai – Long\". Liệt kê theo tổ trưởng (tổ trưởng – tổ phó):",
                   vi="Tổ 1 có 4 bạn: Long, Mai, Nga, Phú. Cô giáo chọn 1 bạn làm tổ trưởng và 1 bạn khác làm tổ phó. Cô có bao nhiêu cách chọn?",
                   en="Group 1 has 4 pupils: Long, Mai, Nga and Phu. The teacher picks one as leader and another as deputy. How many ways can she choose?")),
        ("C", dict(mode="conflict", bad=["Hùng", "Dũng"], items=["Hùng", "Dũng", "Khoa", "Lâm", "Tín"],
                   hint_vi="Liệt kê các cặp 2 bạn (không quan tâm thứ tự), bỏ cặp Hùng và Dũng:",
                   vi="Thầy giáo cần chọn 2 bạn trong 5 bạn Hùng, Dũng, Khoa, Lâm, Tín đi thi cờ vua. Hùng và Dũng vừa giận nhau nên không chịu đi cùng nhau. Thầy có bao nhiêu cách chọn?",
                   en="A teacher must choose 2 of Hung, Dung, Khoa, Lam and Tin for a chess contest. Hung and Dung refuse to go together. How many ways can he choose?")),
    ]),
    dict(fn=tc_climb_ways, category="combinatorics", uses=[
        ("A", dict(n=4, svg=True,
                   hint_vi="Mỗi lần bước 1 hoặc 2 bậc, tổng phải là 4. Liệt kê theo số lần bước:",
                   vi="Cầu thang trước nhà Su có 4 bậc. Mỗi lần Su bước lên 1 bậc hoặc 2 bậc. Su có bao nhiêu cách đi từ dưới đất lên bậc thứ 4?",
                   en="The stairs in front of Su's house have 4 steps. Each move Su goes up 1 or 2 steps. In how many ways can Su get from the ground to step 4?")),
        ("B", dict(n=5, move_vi="Nhảy",
                   hint_vi="Ếch đi từ hòn 1 đến hòn 6 là đi xa 5 hòn; mỗi lần nhảy 1 (sang hòn kế bên) hoặc 2 (qua một hòn). Liệt kê theo số lần nhảy:",
                   vi="Các hòn đá trên suối được đánh số từ 1 đến 6. Chú ếch đang ở hòn đá số 1, muốn đến hòn đá số 6. Ếch chỉ nhảy về phía trước, mỗi lần nhảy sang hòn đá kế bên hoặc nhảy qua đúng 1 hòn đá. Ếch có bao nhiêu cách nhảy?",
                   en="Stones in a stream are numbered 1 to 6. A frog on stone 1 wants to reach stone 6. It only jumps forward, each jump going to the next stone or skipping exactly one stone. How many ways can it jump?")),
        ("C", dict(n=7, broken=[3], svg=True,
                   hint_vi="Không được dừng ở bậc 3, nên phải bước từ bậc 2 lên thẳng bậc 4. Liệt kê theo số lần bước:",
                   vi="Cầu thang có 7 bậc, bậc thứ 3 bị gãy nên không được giẫm lên. Mỗi lần Tùng bước lên 1 bậc hoặc 2 bậc. Tùng có bao nhiêu cách đi từ dưới đất lên bậc thứ 7?",
                   en="A staircase has 7 steps but step 3 is broken and cannot be stepped on. Tung goes up 1 or 2 steps at a time. In how many ways can he get from the ground to step 7?")),
    ]),
    dict(fn=tc_dice_pairs, category="combinatorics", uses=[
        ("A", dict(kind="dice", rule="sum", v=5, c1_vi="đỏ", c2_vi="xanh", count_vi="cách",
                   hint_vi="Xúc xắc đỏ ra 1, 2, 3, … thì xúc xắc xanh phải ra số còn thiếu để đủ 5:",
                   vi="Bi gieo một con xúc xắc đỏ và một con xúc xắc xanh. Tổng số chấm trên hai mặt ngửa là 5. Có bao nhiêu cách để hai con xúc xắc ra tổng bằng 5?",
                   en="Bi rolls a red die and a blue die and the total is 5. In how many ways can the two dice show a total of 5?")),
        ("B", dict(kind="domino", top=6, rule="has", v=6, count_vi="quân",
                   hint_vi="Mỗi quân domino có hai nửa, mỗi nửa có từ 0 đến 6 chấm, mỗi cặp số chỉ có một quân. Ghép 6 với từng số từ 0 đến 6:",
                   vi="Bộ domino của Nam có các quân mà mỗi nửa có từ 0 đến 6 chấm, mỗi cặp số có đúng một quân (ví dụ quân 2|5 cũng là quân 5|2). Có bao nhiêu quân có ít nhất một nửa 6 chấm?",
                   en="Nam's domino set has halves with 0 to 6 dots, one tile for each pair of numbers (2|5 is the same tile as 5|2). How many tiles have at least one half with 6 dots?")),
        ("C", dict(kind="dice", rule="diff", v=2, c1_vi="trắng", c2_vi="đen", count_vi="cách",
                   hint_vi="Hai số hơn kém nhau 2. Xét xúc xắc trắng ra 1, 2, …, 6, xem xúc xắc đen có thể ra số nào:",
                   vi="Hai bạn gieo một con xúc xắc trắng và một con xúc xắc đen. Số chấm trên hai con hơn kém nhau đúng 2. Có bao nhiêu kết quả như vậy (trắng 1 – đen 3 khác với trắng 3 – đen 1)?",
                   en="A white die and a black die are rolled and the numbers differ by exactly 2. How many such results are there (white 1 – black 3 is different from white 3 – black 1)?")),
    ]),
    dict(fn=tc_split_piles, category="combinatorics", uses=[
        ("A", dict(mode="ordered", N=6, k=2, min=1, names=["lọ xanh", "lọ đỏ"],
                   hint_vi="Lọ xanh có 1, 2, 3, … bông thì lọ đỏ có phần còn lại (lọ xanh + lọ đỏ):",
                   vi="Bé có 6 bông hoa và cắm hết vào 2 cái lọ: một lọ xanh và một lọ đỏ. Lọ nào cũng có ít nhất 1 bông. Bé có bao nhiêu cách cắm (chỉ tính số bông trong mỗi lọ)?",
                   en="A child puts 6 flowers into a blue vase and a red vase, at least 1 flower in each. How many ways are there (counting only how many flowers go in each vase)?")),
        ("B", dict(mode="distinct", N=10, k=3,
                   hint_vi="Viết các số từ bé đến lớn để không đếm trùng; bắt đầu từ số nhỏ nhất:",
                   vi="Có bao nhiêu cách viết số 10 thành tổng của 3 số khác nhau (các số đều lớn hơn 0)? Đổi chỗ các số hạng thì vẫn tính là một cách, ví dụ 1 + 2 + 7 và 7 + 2 + 1 là một cách.",
                   en="In how many ways can 10 be written as a sum of 3 different positive numbers? Changing the order does not count as a new way (1 + 2 + 7 is the same as 7 + 2 + 1).")),
        ("C", dict(mode="ordered", N=8, k=3, min=2, names=["Tôm", "Tép", "Cua"],
                   hint_vi="Mỗi bạn ít nhất 2 cái. Liệt kê theo số kẹo của Tôm (Tôm + Tép + Cua):",
                   vi="Mẹ chia hết 8 cái kẹo cho ba anh em Tôm, Tép, Cua, mỗi bạn được ít nhất 2 cái. Mẹ có bao nhiêu cách chia?",
                   en="Mum shares 8 sweets among Tom, Tep and Cua so that each gets at least 2. How many ways can she share them?")),
    ]),
    dict(fn=tc_towers, category="combinatorics", uses=[
        ("A", dict(mode="all", n=3, part_vi="Khối",
                   colors=[("đỏ", "red", RED), ("xanh", "blue", BLUE)],
                   hint_vi="Mỗi khối có 2 cách chọn màu. Liệt kê từ khối dưới cùng (khối 1) lên trên:",
                   vi="Na xếp một cái tháp gồm 3 khối gỗ chồng lên nhau. Mỗi khối là màu đỏ hoặc màu xanh (Na có rất nhiều khối mỗi màu). Na xếp được bao nhiêu cái tháp khác nhau?",
                   en="Na builds a tower of 3 blocks stacked on top of each other. Each block is red or blue (she has plenty of both). How many different towers can she build?")),
        ("B", dict(mode="no_adj", n=3, x=0, part_vi="Khối",
                   colors=[("vàng", "yellow", YELLOW), ("tím", "purple", PURPLE)],
                   hint_vi="Hai khối vàng không được nằm sát nhau. Liệt kê từ khối dưới cùng (khối 1) lên trên:",
                   vi="Bin xếp tháp 3 tầng bằng các khối màu vàng hoặc tím. Bin không muốn có hai khối màu vàng nằm sát nhau. Bin xếp được bao nhiêu cái tháp khác nhau?",
                   en="Bin builds a 3-block tower from yellow and purple blocks. He does not want two yellow blocks touching. How many different towers can he build?")),
        ("B", dict(mode="exact", n=4, x=1, e=2, part_vi="Hạt", horizontal=True,
                   colors=[("trắng", "white", WHITE), ("hồng", "pink", PINK)],
                   hint_vi="Đúng 2 hạt hồng trong 4 chỗ, các chỗ còn lại là hạt trắng. Liệt kê theo màu hạt 1 (từ trái sang phải):",
                   vi="Mai xâu 4 hạt vào một sợi dây thành hàng từ trái sang phải. Mỗi hạt màu trắng hoặc hồng, và phải có đúng 2 hạt hồng. Mai có bao nhiêu cách xâu?",
                   en="Mai threads 4 beads in a row from left to right. Each bead is white or pink, with exactly 2 pink beads. How many ways can she do it?")),
    ]),
    dict(fn=tc_identical_boxes, category="combinatorics", uses=[
        ("A", dict(n=2, boxes=["cốc 1", "cốc 2", "cốc 3"],
                   hint_vi="Hai viên bi giống hệt nhau, chỉ cần biết mỗi cốc có mấy viên. Ghi số bi ở cốc 1 – cốc 2 – cốc 3:",
                   vi="Tí có 2 viên bi giống hệt nhau và 3 cái cốc xếp thành hàng. Tí bỏ cả 2 viên bi vào các cốc (một cốc có thể chứa cả 2 viên). Tí có bao nhiêu cách bỏ bi?",
                   en="Ti has 2 identical marbles and 3 cups in a row. He puts both marbles into the cups (one cup may hold both). How many ways are there?")),
        ("B", dict(n=3, boxes=["hộp đỏ", "hộp xanh", "hộp vàng"],
                   hint_vi="Ba cái kẹo giống nhau, chỉ cần biết mỗi hộp có mấy cái; hộp có thể trống. Ghi số kẹo ở hộp đỏ – hộp xanh – hộp vàng:",
                   vi="Mẹ có 3 cái kẹo giống hệt nhau và 3 cái hộp: đỏ, xanh, vàng. Mẹ cất hết kẹo vào các hộp, có hộp có thể không có kẹo. Mẹ có bao nhiêu cách cất kẹo?",
                   en="Mum has 3 identical sweets and 3 boxes (red, blue, yellow). She puts all the sweets into the boxes; a box may stay empty. How many ways are there?")),
    ]),
    dict(fn=tc_pair_sum, category="combinatorics", uses=[
        ("A", dict(mode="pairs", cards=[1, 2, 3, 4, 5, 6], S=7,
                   hint_vi="Ghép mỗi thẻ với thẻ còn thiếu để đủ 7, bắt đầu từ thẻ nhỏ nhất:",
                   vi="Có 6 tấm thẻ ghi các số 1, 2, 3, 4, 5, 6. Hà chọn 2 tấm thẻ có tổng bằng 7. Có bao nhiêu cặp thẻ như vậy?",
                   en="There are 6 cards numbered 1 to 6. Ha picks 2 cards whose numbers add up to 7. How many such pairs are there?")),
        ("B", dict(mode="pairs", cards=[1, 2, 3, 4, 5, 6, 7, 8, 9], S=10,
                   hint_vi="Hai quả bóng có tổng 10: lấy số nhỏ hơn là 1, 2, 3, … rồi tìm số còn lại:",
                   vi="Trong hộp có 9 quả bóng ghi các số từ 1 đến 9, mỗi số một quả. Long lấy ra 2 quả bóng sao cho tổng hai số bằng 10. Có bao nhiêu cách lấy như vậy?",
                   en="A box holds 9 balls numbered 1 to 9, one of each. Long takes out 2 balls whose numbers add up to 10. How many ways can he do this?")),
        ("B", dict(mode="most", A=[1, 2, 3, 4], B=[1, 2, 3, 4],
                   hint_vi="Liệt kê mọi kết quả (vòng thứ nhất + vòng thứ hai), xếp theo tổng:",
                   vi="Có hai vòng quay may mắn, mỗi vòng có 4 ô bằng nhau ghi số 1, 2, 3, 4. Quay cả hai vòng rồi cộng hai số chỉ được. Tổng nào có nhiều cách xảy ra nhất?",
                   en="Two spinners each have 4 equal sections numbered 1, 2, 3, 4. Both are spun and the two numbers are added. Which total can happen in the most ways?")),
    ]),
]
