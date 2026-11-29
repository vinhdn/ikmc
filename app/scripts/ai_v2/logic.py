"""ai_v2 · Tư duy logic (TIMO / HKIMO lớp 2 style).

Mỗi archetype `tl_xxx(p, t)` trả về `make(...)`. Đáp án luôn được tính bằng code;
các bài suy luận được vét cạn mọi cách sắp xếp và báo lỗi nếu lời giải không duy nhất.
"""
from __future__ import annotations

import itertools

from build_ai_exams import (  # noqa: F401
    BuildError, INK, PALETTE, join_vi, line, make, numeric, place, place_last, poly, shape,
    sorted_options, svg_doc, text,
)

UNKNOWN_VI = "Không xác định được"


def _en(p, name):
    return p.get("en_names", {}).get(name, name)


def _uniq(seq):
    return list(dict.fromkeys(seq))


# ------------------------------------------------------------ 1. Ai là thủ phạm

def tl_culprit(p, t):
    """Mỗi bạn nói một câu; biết đúng k câu là thật. Thử từng nghi phạm, đếm số câu đúng."""
    names, sts, want = p["names"], p["statements"], p["true_count"]
    rows, sols = [], []
    for c in names:
        k = sum(bool(fn(c)) for _, _, _, fn in sts)
        rows.append((c, k))
        if k == want:
            sols.append(c)
    if len(sols) != 1:
        raise BuildError(f"culprit {sols}")
    ans = sols[0]
    opts, idx = place_last(ans, [n for n in names if n != ans], t)
    said_vi = " ".join(f"{s}: “{v}”" for s, v, _, _ in sts)
    said_en = " ".join(f'{_en(p, s)}: "{e}"' for s, _, e, _ in sts)
    vi = f"{p['intro_vi']} {said_vi} {p['rule_vi']} Hỏi ai {p['act_vi']}?"
    en = f"{p['intro_en']} {said_en} {p['rule_en']} Who {p['act_en']}?"
    expl = [
        f"Thử lần lượt từng bạn là người {p['act_vi']}, rồi đếm xem có mấy câu nói đúng.",
        "N" + "; ".join(f"nếu là {c} thì có {k} câu đúng" for c, k in rows)[1:] + ".",
        f"Đề bài cho biết có đúng {want} câu đúng, chỉ trường hợp {ans} thỏa mãn. Vậy {ans} {p['act_vi']}.",
        "Mẹo: Giả sử từng người là thủ phạm rồi đếm số câu nói thật — trường hợp nào khớp với đề bài là đáp án.",
    ]
    return make("logic", vi, en, opts, idx, expl)


# ------------------------------------------------------ 2. Người nói thật / nói dối

def _subset_vi(sub, names):
    if not sub:
        return "Không ai nói thật"
    if len(sub) == len(names):
        return f"Cả {len(names)} bạn"
    if len(sub) == 1:
        return f"Chỉ {sub[0]}"
    return join_vi(sub)


def tl_truth_tellers(p, t):
    """Mỗi người hoặc luôn nói thật hoặc luôn nói dối; vét cạn mọi khả năng."""
    names, sts = p["names"], p["statements"]
    sols = []
    for bits in itertools.product([True, False], repeat=len(names)):
        T = dict(zip(names, bits))
        if all(bool(fn(T)) == T[s] for s, _, _, fn in sts):
            sols.append(T)
    if len(sols) != 1:
        raise BuildError(f"truth tellers {sols}")
    T = sols[0]
    honest = [n for n in names if T[n]]
    if p["ask"] == "count":
        ans = len(honest)
        opts, idx = numeric(ans, t, mistakes=p.get("mistakes", []), lo=0)
    else:
        ans = _subset_vi(honest, names)
        others = []
        for k in (1, 2, 0, 3):
            for sub in itertools.combinations(names, k):
                others.append(_subset_vi(list(sub), names))
        opts, idx = place(ans, others, t)
    said_vi = " ".join(f"{s}: “{v}”" for s, v, _, _ in sts)
    said_en = " ".join(f'{_en(p, s)}: "{e}"' for s, _, e, _ in sts)
    vi = f"{p['intro_vi']} {said_vi} {p['ask_vi']}"
    en = f"{p['intro_en']} {said_en} {p['ask_en']}"
    return make("logic", vi, en, opts, idx, p["expl"])


# ------------------------------------------------------------- 3. Đếm anh chị em

def tl_family(p, t):
    mode = p["mode"]
    if mode == "sibs":
        name, b, s = p["name"], p["b"], p["s"]
        ans = b + s + 1
        opts, idx = numeric(ans, t, mistakes=[b + s, b + s + 2, b * s])
        vi = (f"{name} có {b} anh em trai và {s} chị em gái. Bố mẹ {name} không có thêm người con nào khác. "
              f"Hỏi bố mẹ {name} có tất cả bao nhiêu người con?")
        en = f"{name} has {b} brothers and {s} sisters. How many children do {name}'s parents have?"
        expl = [
            f"Các anh em trai và chị em gái của {name}: {b} + {s} = {b + s} bạn.",
            f"Phải tính thêm chính {name} nữa: {b + s} + 1 = {ans} người con.",
            "Mẹo: Khi một bạn kể anh chị em của mình, bạn ấy không tự đếm mình — nhớ cộng thêm 1.",
        ]
    elif mode == "each":
        name, home, s, b = p["name"], p["home"], p["s"], p["b"]
        ans = s + b
        opts, idx = numeric(ans, t, mistakes=[s + b + 1, s * b, s + b - 1, b + 1])
        vi = (f"{name} là con trai {home}. {name} có {s} chị em gái. Mỗi chị em gái của {name} đều có đúng {b} anh em trai. "
              f"Hỏi {home} có tất cả bao nhiêu người con?")
        en = (f"{name} is a son of {p['home_en']}. {name} has {s} sisters. Each of his sisters has exactly {b} brothers. "
              f"How many children are there in the family?")
        expl = [
            f"{b} anh em trai của mỗi chị em gái đã gồm cả {name}. Vậy nhà có đúng {b} con trai (không cộng thêm {name}).",
            f"Nhà có {s} con gái (các chị em gái của {name}).",
            f"Tổng số con: {b} + {s} = {ans} người con.",
            "Mẹo: Đứng ở chỗ một bạn gái mà đếm thì số anh em trai của bạn ấy chính là tất cả con trai trong nhà.",
        ]
    elif mode == "ratio":
        k = p["k"]
        sols = [(B, G) for B in range(1, 21) for G in range(1, 21) if B - 1 == G and B == k * (G - 1)]
        if len(sols) != 1:
            raise BuildError(f"family ratio {sols}")
        B, G = sols[0]
        ans = B + G
        opts, idx = numeric(ans, t, mistakes=[ans - 1, ans + 1, 2 * G, B + G + 2])
        times = {2: "gấp đôi", 3: "gấp 3 lần"}[k]
        trials = []
        for g in range(2, G + 1):
            bro, sis = g + 1, g - 1
            ok = "đúng!" if bro == k * sis else "chưa đúng"
            trials.append(f"{g} con gái, {g + 1} con trai: mỗi bạn gái có {bro} anh em trai và {sis} chị em gái — {ok}")
        vi = (f"Trong {p['home_vi']}, mỗi bạn trai có số anh em trai bằng số chị em gái. "
              f"Còn mỗi bạn gái thì có số anh em trai {times} số chị em gái. Hỏi {p['home_vi']} có bao nhiêu người con?")
        en = (f"In {p['home_en']}, each boy has as many brothers as sisters, and each girl has {k} times as many brothers as sisters. "
              f"How many children are there?")
        expl = [
            "Một bạn trai không tự đếm mình. Số anh em trai của bạn ấy = số con trai − 1, và bằng số con gái. Vậy số con trai nhiều hơn số con gái 1.",
            "Thử từng trường hợp: " + "; ".join(trials),
            f"Vậy có {B} con trai và {G} con gái, tất cả {B} + {G} = {ans} người con.",
            "Mẹo: Đếm anh chị em thì người đang nói không tính chính mình — hãy trừ đi 1 ở nhóm của người đó.",
        ]
    else:
        raise BuildError(mode)
    return make("logic", vi, en, opts, idx, expl)


# ------------------------------------------------------------- 4. Vượt nhau khi đua

def tl_overtake(p, t):
    mode, name = p["mode"], p["name"]
    fmt = lambda v: f"Thứ {v}"  # noqa: E731
    if mode == "pass":
        k = p["k"]
        ans = k
        opts, idx = numeric(ans, t, mistakes=[k - 1, k + 1, 1], fmt=fmt)
        vi = (f"Trong cuộc thi {p['race_vi']}, {name} vừa vượt qua bạn đang ở vị trí thứ {k}. "
              f"Ngay lúc đó {name} đang ở vị trí thứ mấy?")
        en = f"In a {p['race_en']} race, {name} has just overtaken the person in place {k}. What place is {name} in now?"
        expl = [
            f"Vượt qua bạn đang đứng thứ {k} nghĩa là {name} chiếm đúng chỗ của bạn ấy.",
            f"Bạn kia lùi xuống thứ {k + 1}, còn {name} ở vị trí thứ {k}.",
            "Mẹo: Vượt qua ai thì đứng vào đúng vị trí của người đó — không phải đứng trên người đó một bậc.",
        ]
    elif mode == "events":
        s, a, b = p["start"], p["up"], p["down"]
        ans = s - a + b
        if not 1 <= ans <= p["n"] or s - a < 1:
            raise BuildError("overtake events")
        opts, idx = numeric(ans, t, mistakes=[s + a - b, s - a - b, s - a], fmt=fmt)
        vi = (f"{p['n']} bạn thi {p['race_vi']}. Lúc đầu {name} ở vị trí thứ {s}. {name} vượt lên trước {a} bạn, "
              f"sau đó lại bị {b} bạn vượt qua. Bây giờ {name} ở vị trí thứ mấy?")
        en = (f"{p['n']} children race ({p['race_en']}). {name} starts in place {s}, overtakes {a} children, "
              f"then is overtaken by {b}. What place is {name} in now?")
        expl = [
            f"Vượt lên trước {a} bạn thì số thứ tự nhỏ đi {a}: {s} − {a} = {s - a}.",
            f"Bị {b} bạn vượt qua thì số thứ tự tăng thêm {b}: {s - a} + {b} = {ans}.",
            f"Vậy {name} ở vị trí thứ {ans}.",
            "Mẹo: Vượt người khác thì số thứ tự giảm, bị người khác vượt thì số thứ tự tăng.",
        ]
    elif mode == "runners":
        a, b, f = p["up"], p["down"], p["finish"]
        ans = f + a - b
        if ans < f or ans <= a:
            raise BuildError("overtake runners")
        opts, idx = numeric(ans, t, mistakes=[f + a, f + a - b + 1, f - a + b, a + b + f])
        vi = (f"Trong cuộc đua {p['race_vi']}, lúc xuất phát {name} ở vị trí cuối cùng. Trên đường đua, {name} vượt qua {a} bạn "
              f"và bị {b} bạn vượt lại. {name} về đích ở vị trí thứ {f}. Hỏi có bao nhiêu bạn tham gia cuộc đua?")
        en = (f"In a {p['race_en']} race, {name} starts last, overtakes {a} racers and is overtaken by {b}. "
              f"{name} finishes in place {f}. How many racers are there?")
        expl = [
            f"Vượt {a} bạn rồi bị {b} bạn vượt lại, {name} tiến lên tất cả {a} − {b} = {a - b} chỗ.",
            f"{name} về thứ {f}, nên lúc xuất phát {name} ở vị trí thứ {f} + {a - b} = {ans}.",
            f"Vị trí xuất phát là vị trí cuối cùng, nên có {ans} bạn tham gia.",
            "Mẹo: Đi ngược lại từ lúc về đích: bị vượt thì lùi lại, vượt người khác thì tiến lên.",
        ]
    else:
        raise BuildError(mode)
    topic = "logic"
    return make(topic, vi, en, opts, idx, expl)


# ---------------------------------------------------------- 5. Ai có gì (bảng loại trừ)

class _Grid:
    def __init__(self, attrs):
        self.attrs = attrs  # key -> {name: value}

    def get(self, key, name):
        return self.attrs[key][name]

    def who(self, key, value):
        return next(n for n, v in self.attrs[key].items() if v == value)


def tl_owner_grid(p, t):
    names, attrs = p["names"], p["attrs"]  # attrs: list of (key, values)
    keys = [k for k, _ in attrs]
    answers, count = set(), 0
    for perms in itertools.product(*[itertools.permutations(v) for _, v in attrs]):
        g = _Grid({k: dict(zip(names, pv)) for k, pv in zip(keys, perms)})
        if all(fn(g) for _, _, fn in p["clues"]):
            count += 1
            kind, a, b = p["ask"]
            answers.add(g.get(b, a) if kind == "get" else g.who(a, b))
    if count != 1 or len(answers) != 1:
        raise BuildError(f"owner grid count={count} answers={answers}")
    ans = answers.pop()
    kind, a, b = p["ask"]
    pool = dict(attrs)[b] if kind == "get" else names
    cap = (lambda x: x[0].upper() + x[1:]) if kind == "get" else (lambda x: x)
    opts, idx = place(cap(ans), [cap(x) for x in pool if x != ans] + p["extra"], t)
    vi = p["intro_vi"] + " Biết rằng: " + " ".join(c for c, _, _ in p["clues"]) + " " + p["ask_vi"]
    en = p["intro_en"] + " " + " ".join(c for _, c, _ in p["clues"]) + " " + p["ask_en"]
    return make("logic", vi, en, opts, idx, p["expl"])


# ------------------------------------------------------------------ 6. Que diêm

STICKS = [6, 2, 5, 5, 4, 5, 6, 3, 7, 6]
SEGS = ["abcdef", "bc", "abged", "abgcd", "fgbc", "afgcd", "afgedc", "abc", "abcdefg", "abcdfg"]


def _sticks(n):
    return sum(STICKS[int(c)] for c in str(n))


def _digit_svg(d, x, y, w=26, h=50):
    pts = {
        "a": ((x, y), (x + w, y)), "b": ((x + w, y), (x + w, y + h / 2)), "c": ((x + w, y + h / 2), (x + w, y + h)),
        "d": ((x, y + h), (x + w, y + h)), "e": ((x, y + h / 2), (x, y + h)), "f": ((x, y), (x, y + h / 2)),
        "g": ((x, y + h / 2), (x + w, y + h / 2)),
    }
    out = []
    for s in SEGS[d]:
        (x1, y1), (x2, y2) = pts[s]
        dx, dy = (x2 - x1) * 0.1, (y2 - y1) * 0.1
        out.append(line(x1 + dx, y1 + dy, x2 - dx, y2 - dy, width=5, color="#d4a056"))
        out.append(f'<circle cx="{x2 - dx:.1f}" cy="{y2 - dy:.1f}" r="3.6" fill="#e63946"/>')
    return "".join(out)


def _matchstick_digits_svg():
    body = []
    for d in range(10):
        x = 22 + d * 57
        body.append(_digit_svg(d, x, 24))
        body.append(text(x + 13, 100, str(d), size=15, weight="normal", fill="#64748b"))
    return svg_doc(600, 116, "".join(body))


def tl_matchsticks(p, t):
    mode = p["mode"]
    svg = _matchstick_digits_svg()
    intro_vi = f"{p['who_vi']} dùng que diêm để xếp các chữ số như trong hình (số dưới mỗi hình là chữ số được xếp)."
    intro_en = f"{p['who_en']} makes digits from matchsticks as in the picture."
    if mode == "count":
        n = p["n"]
        ans = _sticks(n)
        parts = [STICKS[int(c)] for c in str(n)]
        opts, idx = numeric(ans, t, mistakes=[ans - 1, ans + 1, len(str(n)) * 7, ans - STICKS[int(str(n)[0])]])
        vi = f"{intro_vi} Cần tất cả bao nhiêu que diêm để xếp {p['what_vi']} {n}?"
        en = f"{intro_en} How many matchsticks are needed to make {p['what_en']} {n}?"
        expl = [
            "Đếm số que của từng chữ số: " + ", ".join(f"chữ số {c} cần {k} que" for c, k in zip(str(n), parts)) + ".",
            "Cộng lại: " + " + ".join(map(str, parts)) + f" = {ans} que diêm.",
            "Mẹo: Chữ số 1 cần ít que nhất (2 que), chữ số 8 cần nhiều que nhất (7 que).",
        ]
    elif mode in ("most", "least"):
        nums = p["nums"]
        vals = {n: _sticks(n) for n in nums}
        best = (max if mode == "most" else min)(vals.values())
        win = [n for n in nums if vals[n] == best]
        if len(win) != 1 or len(nums) != 5:
            raise BuildError(f"matchsticks {mode} {vals}")
        ans = str(win[0])
        opts, idx = place(ans, [str(n) for n in nums], t)
        word_vi, word_en = ("nhiều", "most") if mode == "most" else ("ít", "fewest")
        vi = f"{intro_vi} Trong các số dưới đây, số nào cần {word_vi} que diêm nhất để xếp?"
        en = f"{intro_en} Which of these numbers needs the {word_en} matchsticks?"
        expl = [
            "Đếm số que cho từng số: " + "; ".join(f"{n} cần {' + '.join(str(STICKS[int(c)]) for c in str(n))} = {vals[n]} que" for n in nums) + ".",
            f"Số cần {word_vi} que nhất là {ans} ({best} que).",
            "Mẹo: Số có nhiều chữ số chưa chắc đã tốn nhiều que — chữ số 1 chỉ cần 2 que, còn chữ số 8 cần tới 7 que.",
        ]
    elif mode == "largest":
        K = p["k"]
        best = max(n for n in range(1, 10 ** (K // 2)) if _sticks(n) == K)
        ans = str(best)
        for m in p["mistakes"]:
            if m == best or (_sticks(m) == K and m > best):
                raise BuildError("matchstick largest mistake")
        opts, idx = place(ans, [str(m) for m in p["mistakes"]], t)
        digits = len(ans)
        vi = (f"{intro_vi} {p['who_vi']} có đúng {K} que diêm và phải dùng hết tất cả số que đó để xếp thành một số. "
              "Số lớn nhất xếp được là số nào?")
        en = f"{intro_en} Using all of exactly {K} matchsticks, what is the largest number that can be made?"
        expl = [
            f"Số càng nhiều chữ số thì càng lớn. Chữ số 1 tốn ít que nhất (2 que), nên với {K} que được nhiều nhất {digits} chữ số.",
            f"{digits} chữ số 1 cần {2 * digits} que, còn thừa {K - 2 * digits} que. "
            + (f"Đổi chữ số 1 đầu tiên thành chữ số 7 (3 que) thì dùng vừa hết {K} que." if K % 2 else "Vừa đủ, không thừa que nào."),
            f"Vậy số lớn nhất là {ans}.",
            "Mẹo: Muốn số lớn nhất thì ưu tiên nhiều chữ số trước, rồi mới làm chữ số đầu tiên lớn nhất.",
        ]
    else:
        raise BuildError(mode)
    return make("logic", vi, en, opts, idx, expl, svg)


# ------------------------------------------------------------------ 7. Bàn tròn

class _Table:
    def __init__(self, seat, n):
        self.seat, self.n = seat, n

    def adj(self, a, b):
        return (self.seat[a] - self.seat[b]) % self.n in (1, self.n - 1)

    def opp(self, a, b):
        return (self.seat[a] - self.seat[b]) % self.n == self.n // 2

    def between(self, x, a, b):
        return self.adj(x, a) and self.adj(x, b)


def tl_round_table(p, t):
    names = p["names"]
    n = len(names)
    answers, layouts = set(), set()
    first, rest = names[0], names[1:]
    for perm in itertools.permutations(rest):
        order = (first,) + perm
        tb = _Table({nm: i for i, nm in enumerate(order)}, n)
        if all(fn(tb) for _, _, fn in p["clues"]):
            kind, x = p["ask"]
            if kind == "opp":
                answers.add(next(o for o in names if tb.opp(o, x)))
            else:
                raise BuildError(kind)
            rev = (first,) + tuple(reversed(perm))
            layouts.add(min(order, rev))
    if len(answers) != 1 or len(layouts) != 1:
        raise BuildError(f"round table {answers} {layouts}")
    ans = answers.pop()
    lay = layouts.pop()
    opts, idx = place(ans, [o for o in names if o != p["ask"][1]], t)
    vi = (f"{p['intro_vi']} Có {n} chỗ ngồi cách đều nhau quanh một cái bàn tròn. Biết rằng: "
          + " ".join(c for c, _, _ in p["clues"]) + f" Hỏi ai ngồi đối diện {p['ask'][1]}?")
    en = (f"{p['intro_en']} There are {n} evenly spaced seats around a round table. " + " ".join(c for _, c, _ in p["clues"])
          + f" Who sits opposite {_en(p, p['ask'][1])}?")
    expl = p["expl"] + [f"Đi một vòng quanh bàn ta có thứ tự: {', '.join(lay)} (rồi quay lại {lay[0]}). Người đối diện {p['ask'][1]} là {ans}."]
    return make("logic", vi, en, opts, idx, expl)


# ------------------------------------------------------------- 8. Hai nhóm giao nhau

def _venn_svg(la, lb, note=None):
    body = [
        f'<circle cx="235" cy="110" r="85" fill="#3a86ff" fill-opacity="0.18" stroke="#3a86ff" stroke-width="3"/>',
        f'<circle cx="355" cy="110" r="85" fill="#e63946" fill-opacity="0.18" stroke="#e63946" stroke-width="3"/>',
        text(195, 110, "chỉ", size=14, weight="normal") + text(195, 128, la, size=14, weight="normal"),
        text(395, 110, "chỉ", size=14, weight="normal") + text(395, 128, lb, size=14, weight="normal"),
        text(295, 110, "cả hai", size=14, weight="normal"),
        text(190, 14, la, size=16, fill="#1d4ed8"), text(400, 14, lb, size=16, fill="#b91c1c"),
    ]
    return svg_doc(590, 205, "".join(body))


def tl_venn(p, t):
    mode, N, a, b = p["mode"], p["total"], p["a"], p["b"]
    la, lb = p["la"], p["lb"]
    if mode == "both":
        ans = a + b - N
        if not 0 < ans < min(a, b):
            raise BuildError("venn both")
        opts, idx = numeric(ans, t, mistakes=[a + b, N - a, N - b, a - b])
        vi = (f"{p['intro_vi']} có {N} {p['unit_vi']}, {p['who_vi']} nào cũng {p['verb_vi']} ít nhất một trong hai: {la} hoặc {lb}. "
              f"Có {a} {p['who_vi']} {p['verb_vi']} {la} và {b} {p['who_vi']} {p['verb_vi']} {lb}. Hỏi có bao nhiêu {p['who_vi']} {p['verb_vi']} cả hai?")
        en = (f"{p['intro_en']} there are {N} {p['unit_en']}, each likes at least one of {p['la_en']} and {p['lb_en']}. "
              f"{a} like {p['la_en']} and {b} like {p['lb_en']}. How many like both?")
        expl = [
            f"Cộng hai nhóm: {a} + {b} = {a + b}. Số này lớn hơn {N} vì những {p['who_vi']} {p['verb_vi']} cả hai đã bị đếm hai lần.",
            f"Số {p['who_vi']} bị đếm hai lần: {a + b} − {N} = {ans}.",
            f"Vậy có {ans} {p['who_vi']} {p['verb_vi']} cả {la} và {lb}.",
            "Mẹo: Vẽ hai vòng tròn chồng lên nhau — phần chung chính là phần bị đếm hai lần.",
        ]
    elif mode == "neither":
        c = p["c"]
        ans = N - (a + b - c)
        if ans <= 0:
            raise BuildError("venn neither")
        opts, idx = numeric(ans, t, mistakes=[N - a - b, N - a - b + 2 * c, c, N - a])
        vi = (f"{p['intro_vi']} có {N} {p['unit_vi']}. Có {a} {p['who_vi']} {p['verb_vi']} {la}, {b} {p['who_vi']} {p['verb_vi']} {lb}, "
              f"trong đó có {c} {p['who_vi']} {p['verb_vi']} cả hai. Hỏi có bao nhiêu {p['who_vi']} không {p['verb_vi']} {la} cũng không {p['verb_vi']} {lb}?")
        en = (f"{p['intro_en']} there are {N} {p['unit_en']}. {a} have {p['la_en']}, {b} have {p['lb_en']}, and {c} have both. "
              f"How many have neither?")
        expl = [
            f"Chỉ {p['verb_vi']} {la}: {a} − {c} = {a - c}. Chỉ {p['verb_vi']} {lb}: {b} − {c} = {b - c}.",
            f"Số {p['who_vi']} {p['verb_vi']} ít nhất một thứ: {a - c} + {b - c} + {c} = {a + b - c}.",
            f"Không {p['verb_vi']} thứ nào: {N} − {a + b - c} = {ans}.",
            "Mẹo: Đừng trừ thẳng cả hai nhóm khỏi tổng — phần chung chỉ được tính một lần.",
        ]
    elif mode == "only_one":
        c = p["c"]
        ans = a + b - 2 * c
        opts, idx = numeric(ans, t, mistakes=[a + b - c, a + b, a - c, b - c])
        vi = (f"{p['intro_vi']}, có {a} {p['who_vi']} {p['verb_vi']} {la} và {b} {p['who_vi']} {p['verb_vi']} {lb}. "
              f"Trong số đó có {c} {p['who_vi']} {p['verb_vi']} cả {la} lẫn {lb}. Hỏi có bao nhiêu {p['who_vi']} chỉ {p['verb_vi']} đúng một thứ?")
        en = (f"{p['intro_en']}, {a} {p['unit_en']} {p['verb_en']} {p['la_en']} and {b} {p['verb_en']} {p['lb_en']}; "
              f"{c} of them {p['verb_en']} both. How many {p['verb_en']} exactly one of the two?")
        expl = [
            f"Chỉ {p['verb_vi']} {la}: {a} − {c} = {a - c}.",
            f"Chỉ {p['verb_vi']} {lb}: {b} − {c} = {b - c}.",
            f"Chỉ đúng một thứ: {a - c} + {b - c} = {ans}.",
            "Mẹo: Nhóm “cả hai” nằm trong cả hai vòng tròn, nên phải bớt ra ở mỗi vòng.",
        ]
    else:
        raise BuildError(mode)
    return make("logic", vi, en, opts, idx, expl, _venn_svg(la, lb))


# ------------------------------------------------------------- 9. Nhãn hộp ghi sai

def tl_wrong_labels(p, t):
    items = p["items"]
    answers, count = set(), 0
    for perm in itertools.permutations(items):
        box = dict(zip(items, perm))  # label -> real content
        if any(box[k] == k for k in items):
            continue
        if all(fn(box) for _, _, fn in p["obs"]):
            count += 1
            answers.add(box[p["ask"]])
    if count != 1:
        raise BuildError(f"wrong labels {count} {answers}")
    ans = answers.pop()
    disp = p["disp"]
    opts, idx = place_last(disp[ans], [disp[i] for i in items if i != ans] + p["extra"], t)
    labels = ", ".join(f"“{p['label'][i]}”" for i in items)
    vi = (f"{p['intro_vi']} Các nhãn ghi: {labels}. Nhưng tất cả các nhãn đều bị dán sai. "
          + " ".join(c for c, _, _ in p["obs"]) + f" Hỏi trong hộp có nhãn “{p['label'][p['ask']]}” đựng gì?")
    en = (f"{p['intro_en']} All labels are wrong. " + " ".join(c for _, c, _ in p["obs"])
          + f" What is in the box labelled \"{p['label_en'][p['ask']]}\"?")
    return make("logic", vi, en, opts, idx, p["expl"])


# --------------------------------------------------------------- 10. Nhà nhiều tầng

def _building_svg(n):
    w, fh = 170, 42
    x0, y0 = 210, 22
    body = [poly([(x0 - 12, y0), (x0 + w / 2, y0 - 18), (x0 + w + 12, y0)], "#fb8500")]
    for k in range(n):
        y = y0 + k * fh
        floor = n - k
        body.append(f'<rect x="{x0}" y="{y}" width="{w}" height="{fh}" fill="#fff7ed" stroke="{INK}" stroke-width="2"/>')
        for wx in (x0 + 25, x0 + w - 55):
            body.append(f'<rect x="{wx}" y="{y + 10}" width="30" height="22" fill="#bfdbfe" stroke="{INK}" stroke-width="1.5"/>')
        body.append(text(x0 - 50, y + fh / 2, f"Tầng {floor}", size=16))
    return svg_doc(600, y0 + n * fh + 10, "".join(body))


def tl_floors(p, t):
    names, n = p["names"], len(p["names"])
    answers, count = set(), 0
    for perm in itertools.permutations(range(1, n + 1)):
        f = dict(zip(names, perm))
        if all(fn(f) for _, _, fn in p["clues"]):
            count += 1
            sol = f
            kind, x = p["ask"]
            answers.add(f[x] if kind == "floor" else next(nm for nm in names if f[nm] == x))
    if count != 1:
        raise BuildError(f"floors {count} {answers}")
    ans = answers.pop()
    kind, x = p["ask"]
    if kind == "floor":
        opts, idx = sorted_options(ans, list(range(1, n + 1)), fmt=lambda v: f"Tầng {v}")
        q_vi = f"Hỏi {p.get('prefix_vi', '')}{x} ở tầng mấy?"
        q_en = f"Which floor does {_en(p, x)} live on?"
    else:
        opts, idx = place(ans, [nm for nm in names if nm != ans], t)
        q_vi, q_en = f"Hỏi ai ở tầng {x}?", f"Who lives on floor {x}?"
    vi = (f"{p['intro_vi']} Tòa nhà có {n} tầng, mỗi tầng có đúng một {p['unit_vi']} ở. Biết rằng: "
          + " ".join(c for c, _, _ in p["clues"]) + " " + q_vi)
    en = (f"{p['intro_en']} The building has {n} floors with exactly one {p['unit_en']} on each floor. "
          + " ".join(c for _, c, _ in p["clues"]) + " " + q_en)
    order = sorted(names, key=lambda nm: -sol[nm])
    expl = p["expl"] + ["Từ trên xuống: " + ", ".join(f"tầng {sol[nm]}: {nm}" for nm in order) + "."]
    return make("logic", vi, en, opts, idx, expl, _building_svg(n))


# ----------------------------------------------------------------- 11. Đoán số bí mật

def tl_secret_number(p, t):
    lo, hi = p["range"]
    mode = p["mode"]
    if mode == "count":
        sts = p["statements"]
        sols = [n for n in range(lo, hi + 1) if sum(bool(fn(n)) for _, _, fn in sts) == p["true_count"]]
    elif mode == "dist":
        target = sorted(p["dists"])
        sols = [n for n in range(lo, hi + 1) if sorted(abs(n - g) for _, g in p["guesses"]) == target]
    else:
        raise BuildError(mode)
    if len(sols) != 1:
        raise BuildError(f"secret number {sols}")
    ans = sols[0]
    opts, idx = numeric(ans, t, mistakes=p["mistakes"])
    if mode == "count":
        said = " ".join(f"{s}" for s, _, _ in p["statements"])
        said_en = " ".join(e for _, e, _ in p["statements"])
        vi = f"{p['intro_vi']} {said} {p['rule_vi']} {p['ask_vi']}"
        en = f"{p['intro_en']} {said_en} {p['rule_en']} {p['ask_en']}"
    else:
        gs = ", ".join(f"{nm} đoán {g}" for nm, g in p["guesses"])
        gs_en = ", ".join(f"{nm} guesses {g}" for nm, g in p["guesses"])
        vi = (f"{p['intro_vi']} {gs}. {p['host_vi']} nói: “Các bạn đều đoán sai. Có một bạn đoán lệch {p['dists'][0]}, "
              f"một bạn lệch {p['dists'][1]} và một bạn lệch {p['dists'][2]}.” {p['ask_vi']}")
        en = (f"{p['intro_en']} {gs_en}. All guesses are wrong: one is off by {p['dists'][0]}, one by {p['dists'][1]} "
              f"and one by {p['dists'][2]}. {p['ask_en']}")
    return make("logic", vi, en, opts, idx, p["expl"])


# ------------------------------------------------------------------- 12. Qua sông

def tl_boat(p, t):
    mode, c = p["mode"], p["cap"]
    if mode == "crossings":
        n = p["n"]
        f = 1
        while c + (f - 1) * (c - 1) < n:
            f += 1
        ans = 2 * f - 1
        naive = -(-n // c)
        opts, idx = numeric(ans, t, mistakes=[naive, 2 * naive - 1, 2 * f, ans - 2])
        vi = (f"{n} {p['who_vi']} cần sang {p['place_vi']}. {p['vehicle_vi']} chở được nhiều nhất {c} {p['who_vi']} mỗi lượt "
              f"và phải có ít nhất 1 {p['who_vi']} {p['drive_vi']} thì mới đi được. Hỏi {p['vehicle_vi'].lower()} phải đi ít nhất bao nhiêu lượt "
              "(tính cả lượt đi và lượt quay về) để đưa tất cả sang?")
        en = (f"{n} {p['who_en']} must cross {p['place_en']}. The {p['vehicle_en']} carries at most {c} at a time and needs someone in it to move. "
              "What is the least number of one-way trips (there and back both count) to get everyone across?")
        trips = []
        left = n
        for k in range(f):
            go = min(c, left) if k == 0 else min(c, left + 1)
            if k == 0:
                left -= go
                trips.append(f"lượt {2 * k + 1}: {go} {p['who_vi']} sang")
            else:
                left = left + 1 - go
                trips.append(f"1 {p['who_vi']} quay về, rồi {go} {p['who_vi']} sang")
        expl = [
            f"Mỗi lần sang (trừ lần cuối) phải có 1 {p['who_vi']} quay về {p['drive_vi']}, nên mỗi chuyến đi – về chỉ đưa thêm được {c} − 1 = {c - 1} {p['who_vi']}.",
            "Làm lần lượt: " + "; ".join(trips) + ".",
            f"Có {f} lượt sang và {f - 1} lượt quay về: {f} + {f - 1} = {ans} lượt.",
            "Mẹo: Đừng quên các lượt quay về — chúng cũng được tính.",
        ]
    elif mode == "max_people":
        k = p["trips"]
        f = (k + 1) // 2
        ans = c + (f - 1) * (c - 1)
        opts, idx = numeric(ans, t, mistakes=[c * k, c * f, ans + f - 1, ans - 1])
        vi = (f"{p['vehicle_vi']} chở được nhiều nhất {c} {p['who_vi']} mỗi lượt và phải có {p['who_vi']} {p['drive_vi']}. "
              f"Hôm nay {p['vehicle_vi'].lower()} chỉ được đi tất cả {k} lượt (tính cả lượt đi và lượt về). "
              f"Hỏi có thể đưa nhiều nhất bao nhiêu {p['who_vi']} từ bờ này sang {p['place_vi']}?")
        en = (f"A {p['vehicle_en']} carries at most {c} {p['who_en']} and needs one of them to steer. It may make {k} one-way trips in total. "
              f"At most how many {p['who_en']} can be moved across {p['place_en']}?")
        expl = [
            f"{k} lượt gồm {f} lượt sang và {k - f} lượt quay về (lượt cuối cùng phải là lượt sang).",
            f"Lượt sang đầu tiên đưa {c} {p['who_vi']}. Mỗi lần quay về cần 1 {p['who_vi']} {p['drive_vi']}, nên mỗi lượt sang sau đó chỉ thêm được {c - 1} {p['who_vi']} mới.",
            f"Nhiều nhất: {c} + {f - 1} × {c - 1} = {ans} {p['who_vi']}.",
            "Mẹo: Người quay về đi cùng chuyến sau, nên chuyến sau chỉ còn chỗ cho ít hơn 1 người mới.",
        ]
    else:
        raise BuildError(mode)
    return make("logic", vi, en, opts, idx, expl)


# ------------------------------------------------------------------ 13. Mã khóa

def _feedback(code, guess):
    right = sum(a == b for a, b in zip(code, guess))
    common = len(set(code) & set(guess))
    return right, common - right


def _fb_vi(r, w):
    if r == 0 and w == 0:
        return "không có chữ số nào đúng"
    parts = []
    if r:
        parts.append(f"có {r} chữ số đúng và nằm đúng chỗ")
    if w:
        parts.append(f"có {w} chữ số đúng nhưng nằm sai chỗ")
    return ", ".join(parts)


def _fb_en(r, w):
    if r == 0 and w == 0:
        return "no digit is correct"
    parts = []
    if r:
        parts.append(f"{r} correct digit(s) in the right place")
    if w:
        parts.append(f"{w} correct digit(s) in the wrong place")
    return ", ".join(parts)


def tl_lock_code(p, t):
    L, clues = p["length"], p["clues"]
    scored = []
    for code in itertools.permutations("0123456789", L):
        code = "".join(code)
        ok = sum(_feedback(code, g) == (r, w) for g, r, w in clues)
        scored.append((ok, code))
    sols = [c for ok, c in scored if ok == len(clues)]
    if len(sols) != 1:
        raise BuildError(f"lock {sols}")
    ans = sols[0]
    near = [c for ok, c in sorted(scored, key=lambda x: -x[0]) if c != ans and ok == len(clues) - 1]
    rot = [ans[1:] + ans[0], ans[::-1], ans[-1] + ans[:-1]]
    others = _uniq(p.get("mistakes", []) + [r for r in rot if r != ans] + near)
    opts, idx = place(ans, others, t)
    cl_vi = " ".join(f"Thử {g}: {_fb_vi(r, w)}." for g, r, w in clues)
    cl_en = " ".join(f"Try {g}: {_fb_en(r, w)}." for g, r, w in clues)
    vi = (f"{p['intro_vi']} Mã gồm {L} chữ số khác nhau. {cl_vi} Mã đúng là:")
    en = f"{p['intro_en']} The code has {L} different digits. {cl_en} What is the code?"
    return make("logic", vi, en, opts, idx, p["expl"])


# ----------------------------------------------------------- 14. Ai cầm thẻ số mấy

def tl_number_cards(p, t):
    names, values = p["names"], p["values"]
    answers, count = set(), 0
    for perm in itertools.permutations(values):
        v = dict(zip(names, perm))
        if all(fn(v) for _, _, fn in p["clues"]):
            count += 1
            answers.add(v[p["ask"]])
    if len(answers) != 1:
        raise BuildError(f"number cards {answers}")
    ans = answers.pop()
    opts, idx = numeric(ans, t, mistakes=[x for x in values if x != ans] + p.get("mistakes", []))
    vals = join_vi([str(x) for x in values])
    vi = (f"{p['intro_vi']} {join_vi(names)} mỗi bạn cầm một tấm thẻ, các thẻ ghi số {vals}. Biết rằng: "
          + " ".join(c for c, _, _ in p["clues"]) + f" Hỏi {p['ask']} cầm thẻ số mấy?")
    en = (f"{p['intro_en']} {', '.join(names)} each hold one card; the cards show {', '.join(map(str, values))}. "
          + " ".join(c for _, c, _ in p["clues"]) + f" Which number does {p['ask']} hold?")
    return make("logic", vi, en, opts, idx, p["expl"])


# ------------------------------------------------------------ 15. Số nào khác loại

_ODD_RULES = {
    "parity": lambda n: n % 2,
    "mult5": lambda n: n % 5 == 0,
    "mult3": lambda n: n % 3 == 0,
    "digit_sum": lambda n: sum(map(int, str(n))),
    "tens": lambda n: n // 10,
    "ones": lambda n: n % 10,
    "tens_gt_ones": lambda n: n // 10 > n % 10,
    "repdigit": lambda n: len(set(str(n))) == 1,
    "gt50": lambda n: n > 50,
    "ones_minus_tens": lambda n: n % 10 - n // 10,
}


def _outliers(nums, key):
    vals = [key(n) for n in nums]
    for v in set(vals):
        if vals.count(v) == len(nums) - 1:
            return [n for n, x in zip(nums, vals) if x != v]
    return None


def tl_odd_one_out(p, t):
    """Bốn số cùng theo một quy luật, một số không theo; kiểm tra không có quy luật khác chọn ra số khác."""
    nums, rule = p["nums"], p["rule"]
    out = _outliers(nums, _ODD_RULES[rule])
    if not out or len(out) != 1:
        raise BuildError(f"odd one out {out}")
    ans = out[0]
    for name, key in _ODD_RULES.items():
        o = _outliers(nums, key)
        if o and o[0] != ans:
            raise BuildError(f"odd one out: rule {name} picks {o[0]} instead of {ans}")
    opts, idx = place(str(ans), [str(n) for n in nums], t)
    vi = f"{p['intro_vi']} Có một số không theo cùng quy luật với bốn số còn lại. Đó là số nào?"
    en = f"{p['intro_en']} One number does not follow the same rule as the other four. Which one?"
    expl = p["expl"] + [f"Vậy số khác loại là {ans}.",
                        "Mẹo: Thử lần lượt các quy luật quen thuộc: chẵn – lẻ, tổng các chữ số, chữ số hàng chục và hàng đơn vị, hai chữ số giống nhau."]
    return make("logic", vi, en, opts, idx, expl)


# --------------------------------------------------------- 16. Cân đĩa: xếp thứ tự

def _balance_svg(pairs):
    body = []
    k = len(pairs)
    gap = 600 / k
    half = min(64, gap * 0.31)
    for i, (heavy, light, heavy_left) in enumerate(pairs):
        cx = gap * (i + 0.5)
        top = 30
        tilt = 10 if heavy_left else -10  # left end y offset (heavier side is lower)
        lx, rx = cx - half, cx + half
        ly, ry = top + tilt, top - tilt
        body.append(line(cx, top, cx, 120, width=4))
        body.append(poly([(cx - 24, 132), (cx + 24, 132), (cx, 118)], "#94a3b8"))
        body.append(line(lx, ly, rx, ry, width=4, color="#8d5524"))
        body.append(f'<circle cx="{cx:.1f}" cy="{top}" r="4" fill="{INK}"/>')
        for x, y, name in ((lx, ly, heavy if heavy_left else light), (rx, ry, light if heavy_left else heavy)):
            body.append(line(x, y, x - 16, y + 30, width=1.5) + line(x, y, x + 16, y + 30, width=1.5))
            body.append(f'<path d="M {x - 22:.1f},{y + 30:.1f} Q {x:.1f},{y + 44:.1f} {x + 22:.1f},{y + 30:.1f} Z" '
                        f'fill="#fde68a" stroke="{INK}" stroke-width="1.5"/>')
            body.append(text(x, y + 56, name, size=13))
    return svg_doc(600, 140, "".join(body))


def tl_balance_rank(p, t):
    """Các cân đĩa cho biết vật nào nặng hơn; hỏi vật nặng (nhẹ) thứ k."""
    items, pairs = p["items"], p["pairs"]
    answers = set()
    for perm in itertools.permutations(range(len(items))):
        w = dict(zip(items, perm))
        if all(w[h] > w[l] for h, l, _ in pairs):
            order = sorted(items, key=lambda x: -w[x])
            if p["ask"] == "light":
                order = order[::-1]
            answers.add(order[p["rank"] - 1])
    if len(answers) != 1:
        raise BuildError(f"balance rank {answers}")
    ans = answers.pop()
    opts, idx = place_last(ans, [x for x in items if x != ans], t)
    word_vi = "nặng" if p["ask"] == "heavy" else "nhẹ"
    word_en = "heaviest" if p["ask"] == "heavy" else "lightest"
    ord_vi = {1: "nhất", 2: "thứ hai", 3: "thứ ba"}[p["rank"]]
    ord_en = {1: "", 2: "second ", 3: "third "}[p["rank"]]
    vi = (f"{p['intro_vi']} {len(items)} {p['unit_vi']}: {join_vi(items)} được đặt lên cân như hình. "
          f"Mỗi cân bị lệch về phía {p['unit_vi']} nặng hơn. Hỏi {p['unit_vi']} nào {word_vi} {ord_vi}?")
    en = (f"{p['intro_en']} The scales tip towards the heavier side. Which is the {ord_en}{word_en}?")
    expl = p["expl"] + [f"Vậy {p['unit_vi']} {word_vi} {ord_vi} là {ans}.",
                        "Mẹo: Viết các vật thành một hàng từ nặng đến nhẹ, mỗi cân cho biết vật nào đứng trước vật nào."]
    return make("logic", vi, en, opts, idx, expl, _balance_svg(pairs))


# ------------------------------------------------------- 17. Nếu … thì … / Tất cả

NONE_SURE_VI = "Không câu nào chắc chắn đúng"


def tl_if_then(p, t):
    """Suy luận “nếu … thì …”: vét cạn mọi khả năng đúng/sai, tìm câu luôn đúng."""
    vars_ = p["vars"]
    models = []
    for bits in itertools.product([True, False], repeat=len(vars_)):
        m = dict(zip(vars_, bits))
        if all(fn(m) for fn in p["facts"]):
            models.append(m)
    if not models:
        raise BuildError("if_then no model")
    sure = [s for s, fn in p["options"] if all(fn(m) for m in models)]
    if len(sure) > 1:
        raise BuildError(f"if_then several sure {sure}")
    for s, fn in p["options"]:
        if s not in sure and all(fn(m) for m in models):
            raise BuildError(s)
    ans = sure[0] if sure else NONE_SURE_VI
    opts, idx = place_last(ans, [s for s, _ in p["options"]], t, last=NONE_SURE_VI)
    vi = f"{p['story_vi']} Câu nào dưới đây chắc chắn đúng?"
    en = f"{p['story_en']} Which statement must be true?"
    return make("logic", vi, en, opts, idx, p["expl"])


# ===================================================================== uses

def _cul(*rows):
    return list(rows)


ARCHETYPES = [
    dict(fn=tl_culprit, category="logic", uses=[
        ("A", dict(
            names=["An", "Bình", "Chi", "Dũng"], true_count=3, en_names={"Bình": "Binh", "Dũng": "Dung"},
            intro_vi="Chiếc bình hoa trong lớp bị vỡ. Cô giáo hỏi bốn bạn An, Bình, Chi, Dũng, và biết chỉ một bạn làm vỡ.",
            intro_en="The vase in the classroom is broken. Exactly one of An, Binh, Chi and Dung broke it.",
            act_vi="làm vỡ bình hoa", act_en="broke the vase",
            rule_vi="Trong bốn câu trên, chỉ có đúng một câu nói sai.", rule_en="Exactly one of them is lying.",
            statements=[
                ("An", "Không phải tớ.", "It wasn't me.", lambda c: c != "An"),
                ("Bình", "Chi làm vỡ.", "Chi did it.", lambda c: c == "Chi"),
                ("Chi", "Dũng làm vỡ.", "Dung did it.", lambda c: c == "Dũng"),
                ("Dũng", "Không phải tớ.", "It wasn't me.", lambda c: c != "Dũng"),
            ],
        )),
        ("B", dict(
            names=["Thỏ", "Gấu", "Cáo", "Sóc"], true_count=1,
            en_names={"Thỏ": "Rabbit", "Gấu": "Bear", "Cáo": "Fox", "Sóc": "Squirrel"},
            intro_vi="Chiếc bánh mật ong của bác Voi bị ai đó ăn mất. Bác hỏi bốn bạn Thỏ, Gấu, Cáo, Sóc; chỉ một bạn đã ăn.",
            intro_en="Someone ate Uncle Elephant's honey cake. Exactly one of Rabbit, Bear, Fox and Squirrel ate it.",
            act_vi="đã ăn bánh", act_en="ate the cake",
            rule_vi="Trong bốn câu trên, chỉ có đúng một câu nói thật.", rule_en="Only one of them tells the truth.",
            statements=[
                ("Thỏ", "Gấu ăn.", "Bear ate it.", lambda c: c == "Gấu"),
                ("Gấu", "Cáo ăn.", "Fox ate it.", lambda c: c == "Cáo"),
                ("Cáo", "Gấu nói sai.", "Bear is lying.", lambda c: c != "Cáo"),
                ("Sóc", "Tớ không ăn.", "I didn't eat it.", lambda c: c != "Sóc"),
            ],
        )),
        ("C", dict(
            names=["Hùng", "Long", "Minh", "Nam"], true_count=1, en_names={"Hùng": "Hung"},
            intro_vi="Một quả bóng bay vào làm vỡ kính cửa sổ nhà bác Ba. Bốn bạn Hùng, Long, Minh, Nam đang chơi gần đó, chỉ một bạn đá quả bóng.",
            intro_en="A ball broke Uncle Ba's window. Exactly one of Hung, Long, Minh and Nam kicked it.",
            act_vi="đá quả bóng", act_en="kicked the ball",
            rule_vi="Biết chỉ có đúng một bạn nói thật.", rule_en="Exactly one of them tells the truth.",
            statements=[
                ("Hùng", "Long hoặc Minh đá.", "Long or Minh did it.", lambda c: c in ("Long", "Minh")),
                ("Long", "Không phải tớ, cũng không phải Nam.", "Not me and not Nam.", lambda c: c not in ("Long", "Nam")),
                ("Minh", "Hùng đá.", "Hung did it.", lambda c: c == "Hùng"),
                ("Nam", "Long nói đúng.", "Long is right.", lambda c: c not in ("Long", "Nam")),
            ],
        )),
    ]),
    dict(fn=tl_truth_tellers, category="logic", uses=[
        ("B", dict(
            names=["Tôm", "Tép", "Cua"], ask="who", en_names={"Tôm": "Tom", "Tép": "Tep"},
            intro_vi="Ở làng dưới biển, mỗi bạn hoặc luôn nói thật, hoặc luôn nói dối. Ba bạn nói:",
            intro_en="In an undersea village everyone either always tells the truth or always lies. Three friends say:",
            statements=[
                ("Tôm", "Tép nói dối.", "Tep is a liar.", lambda T: not T["Tép"]),
                ("Tép", "Cua nói dối.", "Cua is a liar.", lambda T: not T["Cua"]),
                ("Cua", "Cả Tôm và Tép đều nói dối.", "Both Tom and Tep are liars.", lambda T: not T["Tôm"] and not T["Tép"]),
            ],
            ask_vi="Hỏi những bạn nào nói thật?", ask_en="Who tells the truth?",
            expl=[
                "Nếu Cua nói thật thì Tôm và Tép đều nói dối. Nhưng Tôm nói dối nghĩa là Tép nói thật — mâu thuẫn. Vậy Cua nói dối.",
                "Cua nói dối nên câu của Tép (“Cua nói dối”) là đúng: Tép nói thật.",
                "Tép nói thật nên câu của Tôm (“Tép nói dối”) là sai: Tôm nói dối. Kiểm tra: Cua nói “cả Tôm và Tép đều nói dối” là sai — đúng như vậy. Chỉ có Tép nói thật.",
                "Mẹo: Giả sử một bạn nói thật, lần theo từng câu; nếu gặp mâu thuẫn thì bạn đó nói dối.",
            ],
        )),
        ("B", dict(
            names=["Lùn Một", "Lùn Hai", "Lùn Ba", "Lùn Bốn"], ask="count", mistakes=[3, 2, 0],
            en_names={"Lùn Một": "Dwarf 1", "Lùn Hai": "Dwarf 2", "Lùn Ba": "Dwarf 3", "Lùn Bốn": "Dwarf 4"},
            intro_vi="Bốn chú lùn, mỗi chú hoặc luôn nói thật, hoặc luôn nói dối. Các chú nói:",
            intro_en="Each of four dwarfs either always tells the truth or always lies. They say:",
            statements=[
                ("Lùn Một", "Trong bốn chúng ta có đúng 1 chú nói dối.", "Exactly 1 of us lies.", lambda T: sum(not v for v in T.values()) == 1),
                ("Lùn Hai", "Có đúng 2 chú nói dối.", "Exactly 2 of us lie.", lambda T: sum(not v for v in T.values()) == 2),
                ("Lùn Ba", "Có đúng 3 chú nói dối.", "Exactly 3 of us lie.", lambda T: sum(not v for v in T.values()) == 3),
                ("Lùn Bốn", "Cả 4 chú đều nói dối.", "All 4 of us lie.", lambda T: sum(not v for v in T.values()) == 4),
            ],
            ask_vi="Hỏi có bao nhiêu chú lùn nói thật?", ask_en="How many dwarfs tell the truth?",
            expl=[
                "Bốn câu nói về bốn con số khác nhau, nên nhiều nhất chỉ một câu đúng.",
                "Nếu không câu nào đúng thì cả 4 chú nói dối — khi đó câu của Lùn Bốn lại đúng, mâu thuẫn. Vậy có đúng 1 câu đúng, tức là 1 chú nói thật và 3 chú nói dối.",
                "Câu “có đúng 3 chú nói dối” của Lùn Ba khớp. Vậy chỉ có 1 chú lùn nói thật.",
                "Mẹo: Khi các câu nói mâu thuẫn với nhau, hãy đếm xem có thể có nhiều nhất bao nhiêu câu đúng.",
            ],
        )),
        ("C", dict(
            names=["Rô-bốt A", "Rô-bốt B", "Rô-bốt C", "Rô-bốt D", "Rô-bốt E", "Rô-bốt G"], ask="count", mistakes=[1, 6, 2, 4],
            en_names={f"Rô-bốt {c}": f"Robot {c}" for c in "ABCDEG"},
            intro_vi="Trong phòng có 6 rô-bốt. Mỗi rô-bốt hoặc luôn nói thật, hoặc luôn nói dối. Lần lượt từng rô-bốt nói:",
            intro_en="There are 6 robots; each always tells the truth or always lies. They say in turn:",
            statements=[
                (f"Rô-bốt {ch}", f"Trong phòng có ít nhất {k} rô-bốt nói dối.", f"At least {k} robots in this room are liars.",
                 (lambda kk: (lambda T: sum(not v for v in T.values()) >= kk))(k))
                for k, ch in zip(range(1, 7), "ABCDEG")
            ],
            ask_vi="Hỏi có bao nhiêu rô-bốt nói thật?", ask_en="How many robots tell the truth?",
            expl=[
                "Nếu thật sự có 3 rô-bốt nói dối thì các câu “ít nhất 1”, “ít nhất 2”, “ít nhất 3” là đúng, còn ba câu “ít nhất 4, 5, 6” là sai.",
                "Khi đó có 3 rô-bốt nói thật (A, B, C) và 3 rô-bốt nói dối (D, E, G) — khớp hoàn toàn.",
                "Thử số khác, chẳng hạn 2 rô-bốt nói dối: thì có 2 câu đúng, 4 câu sai, tức là 4 rô-bốt nói dối — mâu thuẫn. Tương tự với 4 rô-bốt nói dối. Vậy có 3 rô-bốt nói thật.",
                "Mẹo: Số người nói thật phải đúng bằng số câu nói đúng — hãy thử từng con số.",
            ],
        )),
    ]),
    dict(fn=tl_family, category="logic", uses=[
        ("A", dict(mode="sibs", name="Lan", b=2, s=3)),
        ("B", dict(mode="each", name="Minh", home="nhà bác Tư", home_en="Uncle Tu's family", s=3, b=4)),
        ("C", dict(mode="ratio", k=2, home_vi="gia đình nhà Gấu", home_en="the Bear family")),
    ]),
    dict(fn=tl_overtake, category="logic", uses=[
        ("A", dict(mode="pass", name="Tí", k=2, race_vi="chạy", race_en="running")),
        ("A", dict(mode="events", name="Na", n=10, start=7, up=4, down=2, race_vi="bơi", race_en="swimming")),
        ("B", dict(mode="runners", name="Bo", up=9, down=3, finish=4, race_vi="xe đạp", race_en="bike")),
    ]),
    dict(fn=tl_owner_grid, category="logic", uses=[
        ("A", dict(
            names=["An", "Bình", "Chi"], attrs=[("pet", ["mèo", "chó", "thỏ"])], ask=("get", "Chi", "pet"),
            extra=["Vẹt", "Cá vàng"],
            intro_vi="Ba bạn An, Bình, Chi mỗi bạn nuôi một con vật khác nhau: mèo, chó, thỏ.",
            intro_en="An, Binh and Chi each keep a different pet: a cat, a dog, a rabbit.",
            clues=[
                ("An không nuôi mèo, cũng không nuôi chó.", "An keeps neither the cat nor the dog.",
                 lambda g: g.get("pet", "An") not in ("mèo", "chó")),
                ("Bình không nuôi mèo.", "Binh does not keep the cat.", lambda g: g.get("pet", "Bình") != "mèo"),
            ],
            ask_vi="Hỏi Chi nuôi con gì?", ask_en="Which pet does Chi keep?",
            expl=[
                "An không nuôi mèo, không nuôi chó, nên An nuôi thỏ.",
                "Bình không nuôi mèo, thỏ đã là của An, nên Bình nuôi chó.",
                "Còn lại con mèo là của Chi.",
                "Mẹo: Kẻ một bảng tên – con vật, gạch các ô “không”; ô duy nhất còn lại là đáp án.",
            ],
        )),
        ("B", dict(
            names=["Hoa", "Mai", "Lan", "Cúc"], attrs=[("ball", ["đỏ", "vàng", "xanh", "tím"])], ask=("who", "ball", "tím"),
            extra=["Không ai cả"],
            intro_vi="Bốn bạn Hoa, Mai, Lan, Cúc mỗi bạn cầm một quả bóng bay khác màu: đỏ, vàng, xanh, tím.",
            intro_en="Hoa, Mai, Lan and Cuc each hold a balloon of a different colour: red, yellow, blue, purple.",
            clues=[
                ("Hoa cầm bóng đỏ hoặc bóng vàng.", "Hoa's balloon is red or yellow.", lambda g: g.get("ball", "Hoa") in ("đỏ", "vàng")),
                ("Mai không cầm bóng đỏ, cũng không cầm bóng tím.", "Mai's is neither red nor purple.",
                 lambda g: g.get("ball", "Mai") not in ("đỏ", "tím")),
                ("Lan cầm bóng xanh.", "Lan's is blue.", lambda g: g.get("ball", "Lan") == "xanh"),
                ("Cúc không cầm bóng đỏ.", "Cuc's is not red.", lambda g: g.get("ball", "Cúc") != "đỏ"),
            ],
            ask_vi="Hỏi ai cầm quả bóng màu tím?", ask_en="Who holds the purple balloon?",
            expl=[
                "Lan cầm bóng xanh. Mai không cầm đỏ, không cầm tím, xanh đã của Lan, nên Mai cầm bóng vàng.",
                "Hoa cầm đỏ hoặc vàng, vàng đã của Mai, nên Hoa cầm bóng đỏ.",
                "Còn lại bóng tím là của Cúc.",
                "Mẹo: Bắt đầu từ manh mối chắc chắn nhất (Lan cầm bóng xanh), rồi loại dần.",
            ],
        )),
        ("C", dict(
            names=["Tùng", "Hải", "Nam"], attrs=[("shirt", ["đỏ", "xanh", "vàng"]), ("sport", ["bơi", "cờ vua", "bóng đá"])],
            ask=("get", "Hải", "sport"), extra=["Cầu lông", "Đá cầu"],
            intro_vi="Ba bạn Tùng, Hải, Nam mặc ba áo khác màu (đỏ, xanh, vàng) và mỗi bạn thích một môn khác nhau (bơi, cờ vua, bóng đá).",
            intro_en="Tung, Hai and Nam wear shirts of different colours (red, blue, yellow) and each likes a different sport (swimming, chess, football).",
            clues=[
                ("Bạn mặc áo đỏ thích bơi.", "The one in red likes swimming.", lambda g: g.get("sport", g.who("shirt", "đỏ")) == "bơi"),
                ("Hải mặc áo vàng.", "Hai wears yellow.", lambda g: g.get("shirt", "Hải") == "vàng"),
                ("Tùng không thích bơi.", "Tung does not like swimming.", lambda g: g.get("sport", "Tùng") != "bơi"),
                ("Bạn thích bóng đá không mặc áo xanh.", "The football fan does not wear blue.",
                 lambda g: g.get("shirt", g.who("sport", "bóng đá")) != "xanh"),
            ],
            ask_vi="Hỏi Hải thích môn gì?", ask_en="Which sport does Hai like?",
            expl=[
                "Hải mặc áo vàng, nên Tùng và Nam mặc áo đỏ và áo xanh. Bạn áo đỏ thích bơi, mà Tùng không thích bơi, nên Tùng mặc áo xanh, Nam mặc áo đỏ và thích bơi.",
                "Bạn thích bóng đá không mặc áo xanh, nên Tùng (áo xanh) không thích bóng đá. Tùng thích cờ vua.",
                "Còn lại môn bóng đá là của Hải (áo vàng — đúng là không phải áo xanh).",
                "Mẹo: Với hai loại thông tin, hãy kẻ bảng có cả cột màu áo và cột môn thể thao rồi điền dần.",
            ],
        )),
    ]),
    dict(fn=tl_matchsticks, category="logic", uses=[
        ("A", dict(mode="count", n=2026, who_vi="Bạn Na", who_en="Na", what_vi="số năm", what_en="the year")),
        ("A", dict(mode="most", nums=[18, 80, 111, 47, 96], who_vi="Bạn Khôi", who_en="Khoi")),
        ("B", dict(mode="largest", k=11, mistakes=[11111, 17111, 7111, 77711], who_vi="Bạn Quân", who_en="Quan")),
    ]),
    dict(fn=tl_round_table, category="logic", uses=[
        ("A", dict(
            names=["An", "Bình", "Chi", "Dũng", "Hà", "Khoa"], ask=("opp", "Chi"),
            intro_vi="Sáu bạn An, Bình, Chi, Dũng, Hà, Khoa ngồi ăn tiệc sinh nhật.",
            intro_en="An, Binh, Chi, Dung, Ha and Khoa sit at a birthday party.",
            clues=[
                ("An ngồi đối diện Bình.", "An sits opposite Binh.", lambda s: s.opp("An", "Bình")),
                ("Chi ngồi giữa An và Dũng.", "Chi sits between An and Dung.", lambda s: s.between("Chi", "An", "Dũng")),
                ("Hà ngồi cạnh Bình và cạnh Khoa.", "Ha sits next to Binh and next to Khoa.", lambda s: s.between("Hà", "Bình", "Khoa")),
            ],
            expl=[
                "Đặt An ở một chỗ, Bình ở chỗ đối diện. Giữa An và Bình có hai dãy, mỗi dãy 2 chỗ.",
                "Chi ngồi cạnh An và Dũng ngồi cạnh Chi, nên Chi và Dũng chiếm một dãy. Hà ngồi giữa Bình và Khoa, nên ở dãy kia Hà ngồi cạnh Bình, Khoa ngồi cạnh An.",
            ],
        )),
        ("B", dict(
            names=["Thỏ", "Gấu", "Nai", "Sóc", "Cáo", "Hươu"], ask=("opp", "Gấu"), en_names={"Gấu": "Bear"},
            intro_vi="Sáu con vật Thỏ, Gấu, Nai, Sóc, Cáo, Hươu ngồi uống trà trong rừng.",
            intro_en="Rabbit, Bear, Deer, Squirrel, Fox and Giraffe have tea in the forest.",
            clues=[
                ("Thỏ ngồi đối diện Sóc.", "Rabbit sits opposite Squirrel.", lambda s: s.opp("Thỏ", "Sóc")),
                ("Gấu ngồi cạnh Thỏ.", "Bear sits next to Rabbit.", lambda s: s.adj("Gấu", "Thỏ")),
                ("Cáo không ngồi cạnh Thỏ.", "Fox does not sit next to Rabbit.", lambda s: not s.adj("Cáo", "Thỏ")),
                ("Hươu ngồi cạnh Cáo và cạnh Thỏ.", "Giraffe sits next to Fox and next to Rabbit.", lambda s: s.between("Hươu", "Cáo", "Thỏ")),
            ],
            expl=[
                "Hai chỗ cạnh Thỏ là của Gấu và Hươu (Cáo không được ngồi cạnh Thỏ).",
                "Cáo ngồi cạnh Hươu, ở phía không có Thỏ. Sóc ngồi đối diện Thỏ, chỗ còn lại là của Nai.",
            ],
        )),
        ("C", dict(
            names=["Mai", "Lan", "Huệ", "Cúc", "Đào", "Mận"], ask=("opp", "Lan"),
            intro_vi="Sáu bạn gái Mai, Lan, Huệ, Cúc, Đào, Mận ngồi quanh bàn để gói bánh.",
            intro_en="Six girls Mai, Lan, Hue, Cuc, Dao and Man sit around a table wrapping cakes.",
            clues=[
                ("Mai ngồi cạnh Lan nhưng không ngồi cạnh Huệ.", "Mai sits next to Lan but not next to Hue.",
                 lambda s: s.adj("Mai", "Lan") and not s.adj("Mai", "Huệ")),
                ("Cúc ngồi giữa Huệ và Đào.", "Cuc sits between Hue and Dao.", lambda s: s.between("Cúc", "Huệ", "Đào")),
                ("Mận không ngồi cạnh Huệ.", "Man does not sit next to Hue.", lambda s: not s.adj("Mận", "Huệ")),
            ],
            expl=[
                "Huệ, Cúc, Đào ngồi liền nhau (Cúc ở giữa). Ba chỗ còn lại liền nhau dành cho Mai, Lan, Mận.",
                "Mai và Mận đều không được ngồi cạnh Huệ, nên người ngồi cạnh Huệ trong ba bạn này là Lan. Mai ngồi cạnh Lan, Mận ngồi cạnh Mai và Đào.",
            ],
        )),
    ]),
    dict(fn=tl_venn, category="logic", uses=[
        ("A", dict(mode="both", total=25, a=15, b=14, la="bơi", lb="vẽ", la_en="swimming", lb_en="drawing",
                   intro_vi="Lớp 2A", intro_en="In class 2A", unit_vi="bạn", unit_en="pupils", who_vi="bạn", verb_vi="thích")),
        ("B", dict(mode="neither", total=30, a=16, b=12, c=5, la="mèo", lb="chó", la_en="a cat", lb_en="a dog",
                   intro_vi="Trong câu lạc bộ yêu động vật", intro_en="In the animal club", unit_vi="thành viên", unit_en="members",
                   who_vi="thành viên", verb_vi="nuôi")),
        ("B", dict(mode="only_one", total=0, a=13, b=9, c=4, la="đàn", lb="sáo", la_en="the guitar", lb_en="the flute",
                   intro_vi="Trong buổi biểu diễn văn nghệ của trường", intro_en="At the school concert", unit_vi="bạn", unit_en="pupils",
                   who_vi="bạn", verb_vi="biết chơi", verb_en="can play")),
    ]),
    dict(fn=tl_wrong_labels, category="logic", uses=[
        ("A", dict(
            items=["táo", "cam", "lê"], ask="cam", extra=["Hộp rỗng"],
            disp={"táo": "Táo", "cam": "Cam", "lê": "Lê"},
            label={"táo": "Táo", "cam": "Cam", "lê": "Lê"}, label_en={"táo": "Apples", "cam": "Oranges", "lê": "Pears"},
            intro_vi="Có ba hộp quả: một hộp chỉ đựng táo, một hộp chỉ đựng cam, một hộp chỉ đựng lê.",
            intro_en="Three boxes hold only apples, only oranges and only pears.",
            obs=[("Mở hộp có nhãn “Táo” thì thấy toàn cam.", "The box labelled Apples contains oranges.", lambda b: b["táo"] == "cam")],
            expl=[
                "Hộp nhãn “Táo” đựng cam, nên táo và lê nằm ở hai hộp nhãn “Cam” và “Lê”.",
                "Hộp nhãn “Lê” không thể đựng lê (nhãn sai), nên hộp nhãn “Lê” đựng táo.",
                "Vậy hộp nhãn “Cam” đựng lê.",
                "Mẹo: Nhãn nào cũng sai thì mỗi hộp phải đựng thứ khác với tên trên nhãn của nó.",
            ],
        )),
        ("B", dict(
            items=["đỏ", "xanh", "trộn"], ask="đỏ", extra=["Kẹo vàng"],
            disp={"đỏ": "Chỉ kẹo đỏ", "xanh": "Chỉ kẹo xanh", "trộn": "Cả kẹo đỏ và kẹo xanh"},
            label={"đỏ": "Kẹo đỏ", "xanh": "Kẹo xanh", "trộn": "Kẹo đỏ và xanh"},
            label_en={"đỏ": "Red", "xanh": "Green", "trộn": "Red and green"},
            intro_vi="Có ba hộp kẹo: một hộp chỉ có kẹo đỏ, một hộp chỉ có kẹo xanh, một hộp có cả kẹo đỏ và kẹo xanh.",
            intro_en="One box has only red sweets, one only green, one both.",
            obs=[("Bé Mi lấy một viên kẹo từ hộp có nhãn “Kẹo đỏ và xanh” thì được viên kẹo đỏ.",
                  "A red sweet is taken from the box labelled Red and green.", lambda b: b["trộn"] in ("đỏ", "trộn"))],
            expl=[
                "Hộp nhãn “Kẹo đỏ và xanh” không thể đựng kẹo trộn (nhãn sai). Lấy ra kẹo đỏ, nên hộp này chỉ có kẹo đỏ.",
                "Hộp nhãn “Kẹo xanh” không đựng kẹo xanh, và kẹo đỏ đã ở hộp kia, nên hộp nhãn “Kẹo xanh” đựng kẹo trộn.",
                "Còn lại hộp nhãn “Kẹo đỏ” chỉ đựng kẹo xanh.",
                "Mẹo: Hãy mở hộp có nhãn “trộn” trước — nó chắc chắn chỉ đựng một loại.",
            ],
        )),
        ("C", dict(
            items=["bút chì", "bút màu", "tẩy", "thước"], ask="bút màu", extra=["Hộp rỗng"],
            disp={"bút chì": "Bút chì", "bút màu": "Bút màu", "tẩy": "Tẩy", "thước": "Thước kẻ"},
            label={"bút chì": "Bút chì", "bút màu": "Bút màu", "tẩy": "Tẩy", "thước": "Thước kẻ"},
            label_en={"bút chì": "Pencils", "bút màu": "Crayons", "tẩy": "Erasers", "thước": "Rulers"},
            intro_vi="Cô giáo có bốn hộp đồ dùng học tập, mỗi hộp đựng một loại: bút chì, bút màu, tẩy, thước kẻ.",
            intro_en="The teacher has four boxes holding pencils, crayons, erasers and rulers, one kind per box.",
            obs=[
                ("Hộp có nhãn “Tẩy” đựng bút chì.", "The box labelled Erasers holds pencils.", lambda b: b["tẩy"] == "bút chì"),
                ("Hộp có nhãn “Thước kẻ” không đựng bút màu.", "The box labelled Rulers does not hold crayons.", lambda b: b["thước"] != "bút màu"),
            ],
            expl=[
                "Hộp nhãn “Tẩy” đựng bút chì. Còn bút màu, tẩy, thước kẻ cho ba hộp nhãn “Bút chì”, “Bút màu”, “Thước kẻ”.",
                "Hộp nhãn “Thước kẻ” không đựng thước kẻ (nhãn sai) và không đựng bút màu, nên đựng tẩy.",
                "Còn bút màu và thước kẻ cho hai hộp nhãn “Bút chì” và “Bút màu”. Hộp nhãn “Bút màu” không đựng bút màu, nên đựng thước kẻ.",
                "Mẹo: Điền những hộp chắc chắn trước, rồi dùng luật “nhãn nào cũng sai” cho các hộp còn lại.",
            ],
        )),
    ]),
    dict(fn=tl_floors, category="logic", uses=[
        ("A", dict(
            names=["Mèo", "Chó", "Gà", "Vịt", "Thỏ"], ask=("floor", "Mèo"), unit_vi="gia đình", unit_en="family",
            prefix_vi="nhà ", en_names={"Mèo": "the Cat family"},
            intro_vi="Năm gia đình Mèo, Chó, Gà, Vịt, Thỏ sống chung một tòa nhà.",
            intro_en="The Cat, Dog, Hen, Duck and Rabbit families live in one building.",
            clues=[
                ("Nhà Thỏ ở tầng 1.", "The Rabbits live on floor 1.", lambda f: f["Thỏ"] == 1),
                ("Nhà Chó ở tầng cao nhất.", "The Dogs live on the top floor.", lambda f: f["Chó"] == 5),
                ("Nhà Mèo ở ngay dưới nhà Gà.", "The Cats live just below the Hens.", lambda f: f["Gà"] == f["Mèo"] + 1),
                ("Nhà Vịt ở thấp hơn nhà Mèo.", "The Ducks live lower than the Cats.", lambda f: f["Vịt"] < f["Mèo"]),
            ],
            expl=[
                "Thỏ ở tầng 1, Chó ở tầng 5. Còn tầng 2, 3, 4 cho Mèo, Gà, Vịt.",
                "Vịt thấp hơn Mèo, Mèo ngay dưới Gà, nên từ dưới lên là Vịt, Mèo, Gà: Vịt tầng 2, Mèo tầng 3, Gà tầng 4.",
            ],
        )),
        ("B", dict(
            names=["Hùng", "Long", "Minh", "Nam", "Phúc"], ask=("who", 3), unit_vi="bạn", unit_en="child",
            intro_vi="Năm bạn Hùng, Long, Minh, Nam, Phúc là hàng xóm của nhau.",
            intro_en="Hung, Long, Minh, Nam and Phuc are neighbours.",
            clues=[
                ("Minh ở tầng cao nhất.", "Minh lives on the top floor.", lambda f: f["Minh"] == 5),
                ("Hùng ở ngay trên Phúc.", "Hung lives just above Phuc.", lambda f: f["Hùng"] == f["Phúc"] + 1),
                ("Long ở thấp hơn Phúc.", "Long lives lower than Phuc.", lambda f: f["Long"] < f["Phúc"]),
                ("Nam ở cao hơn Hùng.", "Nam lives higher than Hung.", lambda f: f["Nam"] > f["Hùng"]),
            ],
            expl=[
                "Minh ở tầng 5. Từ dưới lên, Long thấp hơn Phúc, Phúc ngay dưới Hùng, Hùng thấp hơn Nam.",
                "Vậy thứ tự từ dưới lên là Long, Phúc, Hùng, Nam ở các tầng 1, 2, 3, 4.",
            ],
        )),
        ("C", dict(
            names=["Hươu", "Nai", "Gấu", "Khỉ", "Voi"], ask=("floor", "Gấu"), unit_vi="nhà", unit_en="family",
            prefix_vi="nhà ", en_names={"Gấu": "the Bear family"},
            intro_vi="Trong khu rừng có một tòa chung cư cho các con vật.",
            intro_en="There is an apartment building for animals in the forest.",
            clues=[
                ("Nhà Voi và nhà Gấu cách nhau 4 tầng.", "The Elephants and the Bears live 4 floors apart.", lambda f: abs(f["Voi"] - f["Gấu"]) == 4),
                ("Nhà Khỉ ở ngay dưới nhà Nai.", "The Monkeys live just below the Deer.", lambda f: f["Nai"] == f["Khỉ"] + 1),
                ("Nhà Hươu ở cao hơn nhà Khỉ 2 tầng.", "The Giraffes live 2 floors above the Monkeys.", lambda f: f["Hươu"] == f["Khỉ"] + 2),
                ("Nhà Voi ở thấp hơn nhà Nai.", "The Elephants live lower than the Deer.", lambda f: f["Voi"] < f["Nai"]),
            ],
            expl=[
                "Cách nhau 4 tầng trong tòa nhà 5 tầng thì phải là tầng 1 và tầng 5. Vậy Voi và Gấu ở tầng 1 và tầng 5.",
                "Khỉ, Nai, Hươu ở tầng 2, 3, 4: Nai ngay trên Khỉ, Hươu trên Khỉ 2 tầng, nên Khỉ tầng 2, Nai tầng 3, Hươu tầng 4.",
                "Voi thấp hơn Nai (tầng 3) nên Voi ở tầng 1, còn Gấu ở tầng 5.",
            ],
        )),
    ]),
    dict(fn=tl_secret_number, category="logic", uses=[
        ("A", dict(
            mode="count", range=(10, 99), true_count=3, mistakes=[73, 28, 36, 38],
            statements=[
                ("Số đó lớn hơn 30 và nhỏ hơn 40.", "It is greater than 30 and less than 40.", lambda n: 30 < n < 40),
                ("Tổng hai chữ số của nó bằng 10.", "Its digits add up to 10.", lambda n: n // 10 + n % 10 == 10),
                ("Chữ số hàng đơn vị lớn hơn chữ số hàng chục.", "Its ones digit is bigger than its tens digit.", lambda n: n % 10 > n // 10),
            ],
            intro_vi="Bạn Bi nghĩ ra một số có hai chữ số và gợi ý:", intro_en="Bi thinks of a two-digit number and says:",
            rule_vi="Cả ba gợi ý đều đúng.", rule_en="All three hints are true.",
            ask_vi="Bi đã nghĩ số nào?", ask_en="What is Bi's number?",
            expl=[
                "Số lớn hơn 30 và nhỏ hơn 40 nên chữ số hàng chục là 3.",
                "Tổng hai chữ số bằng 10, nên chữ số hàng đơn vị là 10 − 3 = 7. Số đó là 37 (và 7 lớn hơn 3 — đúng).",
                "Mẹo: Tìm chữ số hàng chục trước, rồi dùng tổng các chữ số để tìm chữ số còn lại.",
            ],
        )),
        ("B", dict(
            mode="dist", range=(1, 100), guesses=[("Mai", 25), ("Lan", 29), ("Hà", 31)], dists=[1, 3, 5], mistakes=[28, 30, 24, 27],
            intro_vi="Trong lọ có một số viên bi. Ba bạn đoán số bi:", intro_en="There are some marbles in a jar. Three friends guess:",
            host_vi="Cô giáo", ask_vi="Hỏi trong lọ có bao nhiêu viên bi?", ask_en="How many marbles are in the jar?",
            expl=[
                "Thử các số gần các lần đoán. Với 26: Mai lệch 1, Lan lệch 3, Hà lệch 5 — khớp!",
                "Kiểm tra các số khác: 24 lệch 1, 5, 7; 28 lệch 3, 1, 3; 30 lệch 5, 1, 1; 32 lệch 7, 3, 1 — đều không khớp.",
                "Vậy trong lọ có 26 viên bi.",
                "Mẹo: Bạn lệch 5 và bạn lệch 1 chỉ cách nhau 4 hoặc 6, hãy tìm hai bạn đoán cách nhau đúng như vậy.",
            ],
        )),
        ("C", dict(
            mode="count", range=(10, 99), true_count=4, mistakes=[20, 15, 42, 33],
            statements=[
                ("An: “Chữ số hàng đơn vị lớn hơn chữ số hàng chục.”", "An: Its ones digit is bigger than its tens digit.",
                 lambda n: n % 10 > n // 10),
                ("Bình: “Số đó lớn hơn 20.”", "Binh: It is greater than 20.", lambda n: n > 20),
                ("Chi: “Số đó nhỏ hơn 30.”", "Chi: It is less than 30.", lambda n: n < 30),
                ("Dũng: “Số đó là số tròn chục.”", "Dung: It is a multiple of ten.", lambda n: n % 10 == 0),
                ("Hà: “Tổng hai chữ số của số đó bằng 6.”", "Ha: Its digits add up to 6.", lambda n: n // 10 + n % 10 == 6),
            ],
            intro_vi="Cô giáo nghĩ một số có hai chữ số. Năm bạn nói về số đó:", intro_en="The teacher thinks of a two-digit number. Five pupils say:",
            rule_vi="Cô nói: “Chỉ có đúng một bạn nói sai.”", rule_en="Exactly one of them is wrong.",
            ask_vi="Cô giáo đã nghĩ số nào?", ask_en="What is the number?",
            expl=[
                "Nếu Dũng nói đúng (số tròn chục, chữ số hàng đơn vị là 0) thì An nói sai. Khi đó Bình và Chi phải đúng: số tròn chục lớn hơn 20 và nhỏ hơn 30 — không có số nào. Vậy Dũng nói sai, bốn bạn còn lại nói đúng.",
                "Số lớn hơn 20, nhỏ hơn 30 nên chữ số hàng chục là 2; tổng hai chữ số bằng 6 nên số đó là 24.",
                "Kiểm tra: 24 có 4 lớn hơn 2, lớn hơn 20, nhỏ hơn 30, không tròn chục, 2 + 4 = 6. Chỉ Dũng nói sai — đúng.",
                "Mẹo: Thử xem ai là người nói sai; nếu ai cũng đúng thì có mâu thuẫn ở đâu.",
            ],
        )),
    ]),
    dict(fn=tl_boat, category="logic", uses=[
        ("A", dict(mode="crossings", n=3, cap=2, who_vi="bạn", who_en="children", place_vi="bờ sông bên kia", place_en="the river",
                   vehicle_vi="Chiếc thuyền nhỏ", vehicle_en="small boat", drive_vi="chèo thuyền")),
        ("B", dict(mode="crossings", n=8, cap=3, who_vi="chú khỉ", who_en="monkeys", place_vi="bên kia hồ", place_en="the lake",
                   vehicle_vi="Chiếc bè", vehicle_en="raft", drive_vi="chống bè")),
        ("C", dict(mode="max_people", trips=9, cap=4, who_vi="chú vịt", who_en="ducks", place_vi="bên kia suối", place_en="the stream",
                   vehicle_vi="Chiếc xuồng", vehicle_en="canoe", drive_vi="lái xuồng")),
    ]),
    dict(fn=tl_lock_code, category="logic", uses=[
        ("A", dict(
            length=2, clues=[("13", 0, 0), ("56", 0, 0), ("25", 1, 0), ("46", 0, 1)], mistakes=["42", "26"],
            intro_vi="Bạn Tít quên mã số mở cặp sách.", intro_en="Tit forgot the code of his school bag lock.",
            expl=[
                "Thử 13 và 56: không có chữ số nào đúng, nên mã không có các chữ số 1, 3, 5, 6.",
                "Thử 25: có 1 chữ số đúng chỗ, mà 5 bị loại, nên chữ số 2 đứng đầu.",
                "Thử 46: có 1 chữ số đúng nhưng sai chỗ, 6 bị loại, nên 4 có trong mã nhưng không đứng đầu: mã là 24.",
                "Mẹo: Loại các chữ số “không đúng” trước, rồi mới xét vị trí.",
            ],
        )),
        ("B", dict(
            length=3, clues=[("123", 0, 0), ("567", 1, 0), ("980", 1, 0), ("418", 0, 2)],
            intro_vi="Rương kho báu của cướp biển có khóa số.", intro_en="The pirate treasure chest has a number lock.",
            expl=[
                "Thử 123: không chữ số nào đúng, loại 1, 2, 3. Thử 418: 1 bị loại nên 4 và 8 đều có trong mã, nhưng 4 không đứng đầu và 8 không đứng cuối.",
                "Thử 980: có 8 trong mã nên 8 là chữ số đúng chỗ (đứng giữa), 9 và 0 bị loại. Vậy 4 đứng cuối.",
                "Thử 567: có 1 chữ số đúng chỗ; vị trí giữa và cuối đã là 8 và 4, nên 5 đứng đầu. Mã là 584.",
                "Mẹo: Tìm các chữ số có trong mã trước, sau đó mới sắp vị trí.",
            ],
        )),
        ("C", dict(
            length=3, clues=[("682", 1, 0), ("614", 0, 1), ("206", 0, 2), ("738", 0, 0), ("780", 0, 1)],
            intro_vi="Két sắt của thám tử Mèo Đen có mã số bí mật.", intro_en="Detective Black Cat's safe has a secret code.",
            expl=[
                "Thử 738: loại 7, 3, 8. Thử 780: 7 và 8 bị loại, nên 0 có trong mã nhưng không đứng cuối.",
                "Thử 682: chỉ 1 chữ số đúng và đúng chỗ. Nếu là 6 (đứng đầu) thì thử 614 cũng có 6 đúng chỗ — mâu thuẫn. Vậy 2 đứng cuối, còn 6 không có trong mã.",
                "Thử 206: 2 và 0 đều sai chỗ, nên 0 không đứng giữa. 0 cũng không đứng cuối, vậy 0 đứng đầu.",
                "Thử 614: có 1 chữ số đúng nhưng sai chỗ. Chữ số giữa không thể là 1 (vì 1 nằm giữa trong 614 thì sẽ đúng chỗ), nên là 4. Mã là 042.",
            ],
        )),
    ]),
    dict(fn=tl_number_cards, category="logic", uses=[
        ("A", dict(
            names=["An", "Bình", "Chi"], values=[2, 5, 8], ask="Bình",
            intro_vi="Ba bạn chơi trò thẻ số.", intro_en="Three friends play a card game.",
            clues=[
                ("Số của An lớn hơn số của Chi.", "An's number is bigger than Chi's.", lambda v: v["An"] > v["Chi"]),
                ("Chi không cầm số 2.", "Chi does not hold 2.", lambda v: v["Chi"] != 2),
            ],
            expl=[
                "Chi không cầm số 2. Số của An lớn hơn số của Chi nên Chi không cầm số lớn nhất là 8. Vậy Chi cầm số 5.",
                "An lớn hơn Chi nên An cầm số 8. Còn lại Bình cầm số 2.",
                "Mẹo: Người “nhỏ hơn” một bạn khác thì không thể cầm số lớn nhất.",
            ],
        )),
        ("A", dict(
            names=["Tí", "Tèo", "Bin"], values=[3, 4, 7], ask="Bin",
            intro_vi="Trong trò chơi đếm nhãn dán,", intro_en="In a sticker game,",
            clues=[
                ("Số của Tí cộng số của Tèo bằng 7.", "Ti's and Teo's numbers add up to 7.", lambda v: v["Tí"] + v["Tèo"] == 7),
            ],
            expl=[
                "Trong ba số 3, 4, 7, hai số có tổng bằng 7 là 3 và 4.",
                "Vậy Tí và Tèo cầm số 3 và 4, còn Bin cầm số 7.",
                "Mẹo: Tìm cặp số có tổng đúng như đề bài, số còn lại là của bạn thứ ba.",
            ],
        )),
        ("B", dict(
            names=["Mai", "Lan", "Hồng", "Huệ"], values=[1, 3, 5, 7], ask="Mai", mistakes=[8],
            intro_vi="Bốn bạn bốc thăm thẻ số.", intro_en="Four friends draw number cards.",
            clues=[
                ("Số của Mai cộng số của Lan bằng 8.", "Mai's and Lan's numbers add up to 8.", lambda v: v["Mai"] + v["Lan"] == 8),
                ("Huệ cầm số nhỏ nhất.", "Hue holds the smallest number.", lambda v: v["Huệ"] == 1),
                ("Số của Mai lớn hơn số của Lan.", "Mai's number is bigger than Lan's.", lambda v: v["Mai"] > v["Lan"]),
            ],
            expl=[
                "Huệ cầm số nhỏ nhất là 1. Mai và Lan có tổng bằng 8, trong các số 3, 5, 7 chỉ có 3 + 5 = 8.",
                "Mai lớn hơn Lan nên Mai cầm số 5, Lan cầm số 3, còn Hồng cầm số 7.",
                "Mẹo: Dùng manh mối chắc chắn trước (Huệ có số nhỏ nhất), rồi mới tìm cặp có tổng cho trước.",
            ],
        )),
    ]),
    dict(fn=tl_odd_one_out, category="logic", uses=[
        ("A", dict(
            nums=[42, 26, 51, 58, 52], rule="parity",
            intro_vi="Bạn Su viết lên bảng năm số: 42, 26, 51, 58, 52.", intro_en="Su writes five numbers: 42, 26, 51, 58, 52.",
            expl=["Các số 42, 26, 58, 52 có chữ số hàng đơn vị là 2, 6, 8, 2 — đều là số chẵn.",
                  "Số 51 có chữ số hàng đơn vị là 1 — là số lẻ."],
        )),
        ("A", dict(
            nums=[46, 19, 73, 12, 82], rule="digit_sum",
            intro_vi="Trên năm chiếc lá có ghi các số 46, 19, 73, 12, 82.", intro_en="Five leaves show 46, 19, 73, 12, 82.",
            expl=["Cộng hai chữ số của từng số: 4 + 6 = 10, 1 + 9 = 10, 7 + 3 = 10, 1 + 2 = 3, 8 + 2 = 10.",
                  "Bốn số có tổng hai chữ số bằng 10, chỉ có 12 có tổng bằng 3."],
        )),
        ("B", dict(
            nums=[12, 34, 56, 41, 78], rule="ones_minus_tens",
            intro_vi="Năm toa tàu được đánh số 12, 34, 56, 41, 78.", intro_en="Five train carriages are numbered 12, 34, 56, 41, 78.",
            expl=["Xem chữ số hàng chục và hàng đơn vị: 12 (1 và 2), 34 (3 và 4), 56 (5 và 6), 78 (7 và 8) — hai chữ số là hai số liền nhau, chữ số hàng đơn vị lớn hơn 1.",
                  "Số 41 có chữ số hàng đơn vị (1) nhỏ hơn chữ số hàng chục (4), không theo quy luật đó. (41 cũng là số lẻ duy nhất.)"],
        )),
    ]),
    dict(fn=tl_balance_rank, category="logic", uses=[
        ("A", dict(
            items=["Táo", "Cam", "Lê", "Chuối"], ask="heavy", rank=2, unit_vi="quả",
            pairs=[("Táo", "Cam", True), ("Cam", "Chuối", False), ("Lê", "Táo", True)],
            intro_vi="Mẹ có", intro_en="Mum puts an apple, an orange, a pear and a banana on balance scales.",
            expl=["Cân 1: Táo nặng hơn Cam. Cân 2: Cam nặng hơn Chuối. Cân 3: Lê nặng hơn Táo.",
                  "Xếp từ nặng đến nhẹ: Lê, Táo, Cam, Chuối."],
        )),
        ("B", dict(
            items=["Gấu", "Thỏ", "Mèo", "Vịt"], ask="light", rank=2, unit_vi="con thú bông",
            pairs=[("Mèo", "Vịt", False), ("Gấu", "Mèo", True), ("Gấu", "Thỏ", True), ("Vịt", "Thỏ", True)],
            intro_vi="Bé Na có", intro_en="Na weighs her four soft toys: a bear, a rabbit, a cat and a duck.",
            expl=["Cân 1: Mèo nặng hơn Vịt. Cân 2: Gấu nặng hơn Mèo. Cân 3: Gấu nặng hơn Thỏ. Cân 4: Vịt nặng hơn Thỏ.",
                  "Ghép lại: Gấu nặng hơn Mèo, Mèo nặng hơn Vịt, Vịt nặng hơn Thỏ. Từ nhẹ đến nặng: Thỏ, Vịt, Mèo, Gấu."],
        )),
        ("B", dict(
            items=["Sách", "Hộp bút", "Cốc", "Bình nước"], ask="heavy", rank=3, unit_vi="đồ vật",
            pairs=[("Cốc", "Hộp bút", True), ("Bình nước", "Sách", False), ("Sách", "Cốc", True)],
            intro_vi="Trên bàn của Long có", intro_en="Long weighs a book, a pencil case, a cup and a water bottle.",
            expl=["Cân 1: Cốc nặng hơn Hộp bút. Cân 2: Bình nước nặng hơn Sách. Cân 3: Sách nặng hơn Cốc.",
                  "Ghép lại từ nặng đến nhẹ: Bình nước, Sách, Cốc, Hộp bút."],
        )),
    ]),
    dict(fn=tl_if_then, category="logic", uses=[
        ("A", dict(
            vars=["mua", "o", "ung"],
            facts=[lambda m: (not m["mua"]) or m["o"], lambda m: m["mua"]],
            story_vi="Bố nói: “Hễ trời mưa thì Nam mang ô đi học.” Sáng nay trời mưa.",
            story_en="Dad says: \"Whenever it rains, Nam takes an umbrella to school.\" It is raining this morning.",
            options=[("Nam mang ô đi học", lambda m: m["o"]), ("Nam không mang ô", lambda m: not m["o"]),
                     ("Trời không mưa", lambda m: not m["mua"]), ("Nam đi ủng", lambda m: m["ung"])],
            expl=["Bố nói hễ trời mưa thì Nam mang ô. Sáng nay trời mưa.",
                  "Vậy chắc chắn Nam mang ô đi học. Còn việc Nam có đi ủng hay không thì đề bài không nói.",
                  "Mẹo: “Nếu A thì B”, mà A đã xảy ra, thì B chắc chắn xảy ra."],
        )),
        ("B", dict(
            vars=["xong", "phim", "ngu"],
            facts=[lambda m: (not m["xong"]) or m["phim"], lambda m: not m["phim"]],
            story_vi="Mẹ dặn: “Nếu Mi làm xong bài tập thì Mi được xem phim hoạt hình.” Mẹ luôn giữ lời. Tối nay Mi không được xem phim hoạt hình.",
            story_en="Mum says: \"If Mi finishes her homework, she may watch cartoons.\" Mum keeps her word. Tonight Mi did not watch cartoons.",
            options=[("Mi đã làm xong bài tập", lambda m: m["xong"]), ("Mi chưa làm xong bài tập", lambda m: not m["xong"]),
                     ("Mi được xem phim", lambda m: m["phim"]), ("Mi đi ngủ sớm", lambda m: m["ngu"])],
            expl=["Nếu Mi đã làm xong bài tập thì Mi phải được xem phim (mẹ luôn giữ lời).",
                  "Nhưng Mi không được xem phim, nên Mi chưa làm xong bài tập.",
                  "Mẹo: “Nếu A thì B”, mà B không xảy ra, thì A cũng không xảy ra."],
        )),
        ("B", dict(
            vars=["meo", "trang", "dai"],
            facts=[lambda m: (not m["meo"]) or m["trang"], lambda m: m["trang"]],
            story_vi="Tất cả các con mèo nhà bà Tư đều có lông màu trắng. Trong sân có một con vật tên Bông, lông màu trắng.",
            story_en="All of Grandma Tu's cats are white. In the yard there is a white animal called Bong.",
            options=[("Bông là mèo nhà bà Tư", lambda m: m["meo"]), ("Bông không phải mèo nhà bà Tư", lambda m: not m["meo"]),
                     ("Bông không có lông trắng", lambda m: not m["trang"]), ("Bông có đuôi dài", lambda m: m["dai"])],
            expl=["Mèo nhà bà Tư thì lông trắng, nhưng con vật lông trắng chưa chắc là mèo nhà bà Tư — có thể là thỏ trắng, chó trắng hay mèo nhà khác.",
                  "Vì vậy không biết Bông có phải mèo nhà bà Tư hay không, cũng không biết Bông có đuôi dài không. Câu “Bông không có lông trắng” thì sai.",
                  "Không có câu nào chắc chắn đúng.",
                  "Mẹo: “Tất cả A đều là B” không có nghĩa là “tất cả B đều là A”."],
        )),
    ]),
]
