"""ARITHMETIC (Số học) archetypes inspired by TIMO / HKIMO grade-2 contests.

Every answer is computed from the parameters; puzzles that could have several
solutions are brute-forced and rejected (BuildError) unless the asked value is unique.
"""
from __future__ import annotations

import itertools

from build_ai_exams import (  # noqa: F401
    INK, PALETTE, BuildError, join_vi, line, make, numeric, place, place_last, poly, shape,
    sorted_options, svg_doc, text, fmt_money,
)

MINUS = "−"


def _ev(expr: str) -> int:
    """Evaluate a small integer expression written with − and ×."""
    s = expr.replace(MINUS, "-").replace("×", "*").replace(":", "//")
    if any(ch not in "0123456789+-*/() " for ch in s):
        raise BuildError(f"bad expression {expr}")
    return int(eval(s))  # noqa: S307 - only digits and operators


def _signed(nums, signs):
    out = nums[0]
    for s, n in zip(signs, nums[1:]):
        out = out + n if s == "+" else out - n
    return out


def _sign_str(nums, signs):
    parts = [str(nums[0])]
    for s, n in zip(signs, nums[1:]):
        parts.append(f"{'+' if s == '+' else MINUS} {n}")
    return " ".join(parts)


def _card(x, y, s, fill="#fff7e6", w=46, h=60):
    return (
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{w}" height="{h}" rx="8" fill="{fill}" stroke="{INK}" stroke-width="2"/>'
        + text(x + w / 2, y + h / 2 + 1, s, size=30)
    )


# ------------------------------------------------------------- 1. tính nhanh

def ta_smart_sum(p, t):
    """Tính nhanh bằng cách ghép cặp: dãy liên tiếp, ghép tròn chục, trừ liên tiếp, cộng trừ xen kẽ."""
    mode = p["mode"]
    if mode == "range":
        a, b = p["a"], p["b"]
        nums = list(range(a, b + 1))
        ans = sum(nums)
        n = len(nums)
        if n % 2:
            raise BuildError("range needs an even count")
        pairs = n // 2
        vi = (f"{p['who_vi']} viết các số từ {a} đến {b} lên bảng (mỗi số viết một lần) rồi cộng tất cả lại. "
              "Tổng bạn ấy tìm được là bao nhiêu?")
        en = f"{p['who_en']} writes the numbers from {a} to {b} on the board (each once) and adds them all. What is the total?"
        expl = [
            f"Ghép số đầu với số cuối: {a} + {b} = {a + b}, {a + 1} + {b - 1} = {a + b}, … mỗi cặp đều bằng {a + b}.",
            f"Có {n} số nên ghép được {pairs} cặp. Tổng là {pairs} lần {a + b}: "
            + " + ".join([str(a + b)] * pairs) + f" = {ans}.",
            "Mẹo: cộng nhiều số liên tiếp thì ghép số đầu với số cuối thành các cặp bằng nhau.",
        ]
        mistakes = [ans - b, ans - a, ans + 10, ans - 10, (a + b) * n]
    elif mode == "pairs":
        nums = p["nums"]
        ans = sum(nums)
        pair = None
        for perm in itertools.permutations(range(len(nums))):
            ps = [(perm[i], perm[i + 1]) for i in range(0, len(nums), 2)]
            if all(i < j for i, j in ps) and all((nums[i] + nums[j]) % 10 == 0 for i, j in ps):
                pair = ps
                break
        if pair is None:
            raise BuildError("pairs: no round-ten pairing")
        lst = ", ".join(map(str, nums[:-1])) + f" và {nums[-1]}"
        vi = p["vi"].format(lst=lst)
        en = p["en"].format(lst=", ".join(map(str, nums)))
        groups = [f"({nums[i]} + {nums[j]})" for i, j in pair]
        vals = [nums[i] + nums[j] for i, j in pair]
        expl = [
            "Tìm các cặp số cộng lại được số tròn chục: " + ", ".join(
                f"{nums[i]} + {nums[j]} = {nums[i] + nums[j]}" for i, j in pair) + ".",
            f"Vậy tổng = {' + '.join(groups)} = {' + '.join(map(str, vals))} = {ans}.",
            "Mẹo: hai số có chữ số hàng đơn vị cộng lại bằng 10 sẽ ghép thành số tròn chục.",
        ]
        mistakes = [ans - 10, ans + 10, ans - 1, ans + 1, ans - 20]
    elif mode == "subtract":
        S, subs = p["start"], p["subs"]
        ans = S - sum(subs)
        if ans < 0:
            raise BuildError("subtract negative")
        lst = ", ".join(f"{x}" for x in subs[:-1]) + f" và {subs[-1]}"
        vi = p["vi"].format(S=S, lst=lst)
        en = p["en"].format(S=S, lst=", ".join(map(str, subs)))
        groups = p["groups"]
        if sorted(sum(groups, [])) != sorted(subs) or any(sum(g) % 10 for g in groups):
            raise BuildError("subtract groups")
        expl = [
            "Thay vì trừ từng số, ta cộng các số bị bớt đi trước, ghép thành số tròn chục: "
            + ", ".join(f"{' + '.join(map(str, g))} = {sum(g)}" for g in groups) + ".",
            f"Tổng cộng bớt đi {' + '.join(str(sum(g)) for g in groups)} = {sum(subs)}.",
            f"Còn lại: {S} {MINUS} {sum(subs)} = {ans}.",
        ]
        mistakes = [ans + 10, ans - 10, ans + subs[-1], ans + 1, ans - 1]
    elif mode == "alternate":
        top = p["top"]
        if top % 2:
            raise BuildError("alternate needs even top")
        ans = top // 2
        vi = (f"{p['who_vi']} đi nhặt hạt dẻ. Ngày thứ nhất {p['pron_vi']} nhặt được {top} hạt, ngày thứ hai ăn mất {top - 1} hạt, "
              f"ngày thứ ba nhặt được {top - 2} hạt, ngày thứ tư ăn mất {top - 3} hạt, … cứ thế cho đến khi nhặt được 2 hạt "
              f"rồi ăn mất 1 hạt. Hỏi cuối cùng {p['pron_vi']} còn lại bao nhiêu hạt dẻ?")
        en = (f"{p['who_en']} collects chestnuts: {top} on day 1, eats {top - 1} on day 2, collects {top - 2} on day 3, "
              f"eats {top - 3} on day 4, … until collecting 2 and eating 1. How many chestnuts are left?")
        expl = [
            f"Ghép mỗi lần nhặt với lần ăn ngay sau đó: ({top} {MINUS} {top - 1}) + ({top - 2} {MINUS} {top - 3}) + … + (2 {MINUS} 1).",
            f"Mỗi cặp còn lại đúng 1 hạt. Từ {top} đến 1 có {top} số nên có {top // 2} cặp.",
            f"Vậy còn lại {top // 2} × 1 = {ans} hạt dẻ.",
            "Mẹo: với dãy cộng trừ xen kẽ, hãy ghép từng cặp liền nhau.",
        ]
        mistakes = [ans - 1, ans + 1, top, 1, 0]
    else:
        raise BuildError(mode)
    opts, idx = numeric(ans, t, mistakes=mistakes, lo=0)
    return make("arithmetic", vi, en, opts, idx, expl)


# ------------------------------------------------------------ 2. tổng – hiệu

def ta_sum_diff(p, t):
    """Bài toán tổng – hiệu (hai đại lượng) và biến thể ba bạn."""
    unit = p["unit"]
    if p["mode"] == "two":
        T, d = p["total"], p["diff"]
        if (T - d) % 2 or T <= d:
            raise BuildError("sum_diff")
        small = (T - d) // 2
        big = small + d
        ans = big if p["ask"] == "big" else small
        vi = p["vi"].format(T=T, d=d)
        en = p["en"].format(T=T, d=d)
        expl = [
            f"Nếu bớt đi phần nhiều hơn ({d} {unit}) thì hai phần bằng nhau: {T} {MINUS} {d} = {T - d}.",
            f"Phần ít hơn là {T - d} : 2 = {small} {unit}. Phần nhiều hơn là {small} + {d} = {big} {unit}.",
            f"Thử lại: {big} + {small} = {T} và {big} {MINUS} {small} = {d}. Đáp số: {ans} {unit}.",
        ]
        mistakes = [big if ans == small else small, T - d, T // 2, ans + d, ans - 1]
    elif p["mode"] == "three":
        names = p["names"]  # [X, Y, Z] with X = Y + a, Z = Y - b
        a, b, T = p["a"], p["b"], p["total"]
        y = T - a + b
        if y % 3:
            raise BuildError("three")
        y //= 3
        vals = {names[0]: y + a, names[1]: y, names[2]: y - b}
        if vals[names[2]] <= 0:
            raise BuildError("three neg")
        ans = vals[p["ask"]]
        X, Y, Z = names
        vi = p["vi"].format(X=X, Y=Y, Z=Z, a=a, b=b, T=T)
        en = p["en"].format(X=X, Y=Y, Z=Z, a=a, b=b, T=T)
        expl = [
            f"Lấy số {unit} của {Y} làm “một phần”. {X} có một phần thêm {a}, {Z} có một phần bớt {b}.",
            f"Ba phần bằng nhau là: {T} {MINUS} {a} + {b} = {T - a + b}, nên một phần là {T - a + b} : 3 = {y}. Vậy {Y} có {y} {unit}.",
            f"{X} có {y} + {a} = {y + a}, {Z} có {y} {MINUS} {b} = {y - b}. Thử lại: {y + a} + {y} + {y - b} = {T}.",
            f"Đáp số: {p['ask']} có {ans} {unit}.",
        ]
        mistakes = list(vals.values()) + [T // 3, ans + a, ans - b, ans + 1]
    else:
        raise BuildError("mode")
    opts, idx = numeric(ans, t, mistakes=mistakes)
    return make(p.get("topic", "arithmetic"), vi, en, opts, idx, expl)


# ---------------------------------------------------- 3. chuỗi nhiều hơn / ít hơn

def ta_more_less(p, t):
    """Chuỗi so sánh “nhiều hơn / ít hơn” qua nhiều bạn."""
    rels, unit, unit_en = p["rels"], p["unit"], p["unit_en"]
    # rels: (X, Y, k) meaning X = Y + k
    val = {}
    if "base" in p:
        val[p["base"][0]] = p["base"][1]
    else:
        val[rels[0][1]] = 0
    changed = True
    while changed:
        changed = False
        for X, Y, k in rels:
            if Y in val and X not in val:
                val[X] = val[Y] + k
                changed = True
            elif X in val and Y not in val:
                val[Y] = val[X] - k
                changed = True
    sentences_vi, sentences_en, steps = [], [], []
    for X, Y, k in rels:
        word = "nhiều hơn" if k > 0 else "ít hơn"
        word_en = "more" if k > 0 else "fewer"
        sentences_vi.append(f"{X} có {word} {Y} {abs(k)} {unit}.")
        sentences_en.append(f"{X} has {abs(k)} {word_en} {unit_en} than {Y}.")
    story_vi = " ".join(sentences_vi)
    story_en = " ".join(sentences_en)
    mode = p["mode"]
    if mode in ("value", "total"):
        if any(v <= 0 for v in val.values()):
            raise BuildError("non-positive")
        b, bv = p["base"]
        order = [b]
        for X, Y, k in rels:
            for n in (X, Y):
                if n not in order:
                    order.append(n)
        for X, Y, k in rels:
            if val[X] == val[Y] + k:
                if k > 0:
                    steps.append(f"{X} có: {val[Y]} + {k} = {val[X]} {unit}.")
                else:
                    steps.append(f"{X} có: {val[Y]} {MINUS} {-k} = {val[X]} {unit}.")
        intro_vi = f"{p['ctx_vi']} {b} có {bv} {unit}. "
        intro_en = f"{p['ctx_en']} {b} has {bv} {unit_en}. "
        if mode == "value":
            who = p["ask"]
            ans = val[who]
            vi = intro_vi + story_vi + f" Hỏi {who} có bao nhiêu {unit}?"
            en = intro_en + story_en + f" How many {unit_en} does {who} have?"
            mistakes = [bv + sum(abs(k) for _, _, k in rels), ans + 2 * abs(rels[-1][2]), ans - 1, ans + 1]
            steps.append(f"Vậy {who} có {ans} {unit}.")
        else:
            ans = sum(val.values())
            group = p.get("group_vi", f"cả {len(val)} bạn")
            vi = intro_vi + story_vi + f" Hỏi {group} có tất cả bao nhiêu {unit}?"
            en = intro_en + story_en + f" How many {unit_en} do the {len(val)} of them have altogether?"
            steps.append(f"{group[0].upper() + group[1:]} có: " + " + ".join(str(val[n]) for n in order) + f" = {ans} {unit}.")
            mistakes = [ans - bv, ans - val[order[-1]], ans + 2, ans - 2, sum(val[n] for n in order[1:]) + 2 * bv]
        steps.append("Mẹo: đi lần lượt từng bạn, “nhiều hơn” thì cộng, “ít hơn” thì trừ.")
    elif mode == "diff":
        A, B = p["ask"]
        d = val[A] - val[B]
        if d <= 0:
            raise BuildError("diff must be positive")
        ans = d
        vi = f"{p['ctx_vi']} {story_vi} Hỏi {A} có nhiều hơn {B} bao nhiêu {unit}?"
        en = f"{p['ctx_en']} {story_en} How many more {unit_en} does {A} have than {B}?"
        # walk from B to A along the chain for explanation
        steps.append(f"Giả sử {B} có một số {unit} nào đó, ta đi dần từ {B} lên {A}.")
        cur = {B: 0}
        changed = True
        while changed:
            changed = False
            for X, Y, k in rels:
                if Y in cur and X not in cur:
                    cur[X] = cur[Y] + k
                    steps.append(f"{X} = {Y} {'+' if k > 0 else MINUS} {abs(k)} → {X} hơn {B} {cur[X]} {unit}." if cur[X] >= 0
                                 else f"{X} = {Y} {'+' if k > 0 else MINUS} {abs(k)} → {X} kém {B} {-cur[X]} {unit}.")
                    changed = True
                elif X in cur and Y not in cur:
                    cur[Y] = cur[X] - k
                    steps.append(f"{Y} = {X} {MINUS if k > 0 else '+'} {abs(k)} → {Y} hơn {B} {cur[Y]} {unit}." if cur[Y] >= 0
                                 else f"{Y} = {X} {MINUS if k > 0 else '+'} {abs(k)} → {Y} kém {B} {-cur[Y]} {unit}.")
                    changed = True
        steps.append(f"Vậy {A} nhiều hơn {B} {ans} {unit}. Mẹo: vẽ các bạn trên một cột dọc, ai nhiều hơn đứng cao hơn.")
        mistakes = [sum(abs(k) for _, _, k in rels), ans + 2, ans - 2, abs(rels[0][2]), ans + 1]
    else:
        raise BuildError(mode)
    opts, idx = numeric(ans, t, mistakes=mistakes)
    return make("arithmetic", vi, en, opts, idx, steps)


# ------------------------------------------------------------ 4. chữ số bị che

SYM_KIND = {"★": ("star", "#ffbe0b"), "●": ("circle", "#3a86ff"), "▲": ("triangle", "#2a9d8f")}
SYM_VI = {"★": "ngôi sao", "●": "hình tròn", "▲": "hình tam giác"}


def _hidden_solutions(eq):
    lhs, rhs = eq.split("=")
    op = "+" if "+" in lhs else MINUS
    a, b = [s.strip() for s in lhs.split(op)]
    c = rhs.strip()
    syms = sorted({ch for ch in a + b + c if ch in SYM_KIND})
    sols = []
    for digs in itertools.permutations(range(10), len(syms)):
        m = dict(zip(syms, map(str, digs)))
        nums = []
        ok = True
        for w in (a, b, c):
            s = "".join(m.get(ch, ch) for ch in w)
            if len(s) > 1 and s[0] == "0":
                ok = False
            nums.append(int(s))
        if not ok:
            continue
        if (nums[0] + nums[1] if op == "+" else nums[0] - nums[1]) == nums[2]:
            sols.append(({k: int(v) for k, v in m.items()}, nums))
    return (a, b, c, op), syms, sols


def _hidden_svg(a, b, c, op):
    width = max(len(a), len(b), len(c))
    cw, x_right, y0, rh = 56, 330, 40, 58
    body = []

    def row(w, y):
        for i, ch in enumerate(reversed(w)):
            x = x_right - i * cw
            if ch in SYM_KIND:
                kind, fill = SYM_KIND[ch]
                body.append(shape(kind, x, y, 19, fill))
            else:
                body.append(text(x, y + 1, ch, size=40))

    row(a, y0)
    row(b, y0 + rh)
    body.append(text(x_right - width * cw - 8, y0 + rh, "+" if op == "+" else MINUS, size=40))
    body.append(line(x_right - width * cw - 30, y0 + rh + 32, x_right + 30, y0 + rh + 32, width=3))
    row(c, y0 + 2 * rh + 20)
    return svg_doc(420, 220, "".join(body))


def ta_hidden_digits(p, t):
    """Phép tính dọc có chữ số bị hình che; hình giống nhau = chữ số giống nhau."""
    eq = p["eq"]
    (a, b, c, op), syms, sols = _hidden_solutions(eq)
    if len(sols) != 1:
        raise BuildError(f"hidden digits {eq}: {len(sols)} solutions")
    m, nums = sols[0]
    ask = p["ask"]
    names = [SYM_VI[s] for s in syms]
    rule = ("Mỗi hình che một chữ số. Các hình giống nhau che cùng một chữ số, các hình khác nhau che các chữ số khác nhau."
            if len(syms) > 1 else f"Các {SYM_VI[syms[0]]} che cùng một chữ số.")
    if ask == "sum":
        ans = sum(m.values())
        q_vi = "Tổng các chữ số bị che bởi " + join_vi(f"{SYM_VI[s]} ({s})" for s in syms) + " là bao nhiêu?"
        q_en = "What is the sum of the digits hidden by " + " and ".join(syms) + "?"
    else:
        ans = m[ask]
        q_vi = f"{SYM_VI[ask].capitalize()} ({ask}) che chữ số nào?"
        q_en = f"Which digit is hidden by {ask}?"
    disp = f"{a} {'+' if op == '+' else MINUS} {b} = {c}"
    vi = f"{p['ctx_vi']} {disp}. {rule} {q_vi}"
    en = f"{p['ctx_en']} {disp}. Equal shapes hide equal digits, different shapes hide different digits. {q_en}"
    sub = f"{nums[0]} {'+' if op == '+' else MINUS} {nums[1]} = {nums[2]}"
    assign = ", ".join(f"{s} = {v}" for s, v in m.items())
    expl = [p["hint_vi"], f"Chỉ có {assign} là thỏa mãn. Thử lại: {sub} (đúng).",
            f"Đáp số: {ans}." if ask == "sum" else f"Vậy {SYM_VI[ask]} che chữ số {ans}.",
            "Mẹo: bắt đầu từ hàng đơn vị, nhớ xem có nhớ (hay mượn) sang hàng chục không."]
    if ask == "sum":
        expl[2] = f"Tổng các chữ số bị che: {' + '.join(str(v) for v in m.values())} = {ans}."
    opts, idx = numeric(ans, t, mistakes=p.get("mistakes", []) + [ans + 1, ans - 1], lo=0)
    return make("arithmetic", vi, en, opts, idx, expl, svg=_hidden_svg(a, b, c, op))


# ---------------------------------------------------------------- 5. điền dấu

def ta_signs(p, t):
    """Điền dấu + / − vào ô trống: tìm cách điền, đếm số cách, hoặc kết quả nhỏ nhất không âm."""
    nums, mode = p["nums"], p["mode"]
    k = len(nums) - 1
    allseq = list(itertools.product("+-", repeat=k))
    boxes = " □ ".join(map(str, nums))
    if mode == "which":
        T = p["target"]
        good = [s for s in allseq if _signed(nums, s) == T]
        if len(good) != 1:
            raise BuildError(f"signs which: {len(good)}")
        fmt = lambda s: ", ".join("+" if c == "+" else MINUS for c in s)  # noqa: E731
        ans = fmt(good[0])
        others = [fmt(s) for s in allseq if s != good[0]]
        # prefer distractors that are "near" the target
        others.sort(key=lambda s: abs(_signed(nums, [("+" if c == "+" else "-") for c in s.split(", ")]) - T))
        opts, idx = place(ans, others, t)
        vi = (f"{p['who_vi']} cần điền dấu + hoặc {MINUS} vào mỗi ô trống để được phép tính đúng: {boxes} = {T}. "
              "Các dấu cần điền theo thứ tự từ trái sang phải là:")
        en = f"{p['who_en']} puts + or − in each box so that {boxes.replace('□', '?')} = {T}. Which signs, from left to right?"
        expl = [
            f"Tổng tất cả các số là {sum(nums)}, lớn hơn {T}, nên phải có dấu {MINUS}.",
            f"Thử các cách điền: chỉ có {_sign_str(nums, good[0])} = {T} là đúng.",
            f"Vậy các dấu là: {ans}.",
        ]
        topic_ans = (opts, idx)
    elif mode == "count":
        T = p["target"]
        good = [s for s in allseq if _signed(nums, s) == T]
        ans = len(good)
        if ans < 2:
            raise BuildError("signs count too small")
        vi = (f"{p['who_vi']} điền dấu + hoặc {MINUS} vào mỗi ô trống: {boxes} = {T}. "
              "Có bao nhiêu cách điền dấu để được phép tính đúng?")
        en = f"{p['who_en']} puts + or − in each box: {boxes.replace('□', '?')} = {T}. In how many ways can it be done?"
        tot = sum(nums)
        need = (tot - T) // 2
        expl = [
            f"Nếu điền toàn dấu + thì được {tot}. Đổi dấu + trước một số thành {MINUS} thì kết quả giảm đi 2 lần số đó.",
            f"Cần giảm {tot} {MINUS} {T} = {tot - T}, tức là các số đứng sau dấu {MINUS} phải có tổng {need}.",
            "Các cách: " + "; ".join(f"{_sign_str(nums, s)} = {T}" for s in good) + ".",
            f"Có {ans} cách.",
        ]
        topic_ans = numeric(ans, t, mistakes=[ans - 1, ans + 1, ans + 2, 1], lo=0)
    elif mode == "min":
        vals = sorted({_signed(nums, s) for s in allseq if _signed(nums, s) >= 0})
        ans = vals[0]
        best = next(s for s in allseq if _signed(nums, s) == ans)
        tot = sum(nums)
        vi = (f"{p['who_vi']} điền dấu + hoặc {MINUS} vào mỗi ô trống: {boxes}. "
              f"Bạn ấy muốn kết quả nhỏ nhất có thể nhưng không nhỏ hơn 0. Kết quả nhỏ nhất đó là bao nhiêu?")
        en = (f"{p['who_en']} puts + or − in each box of {boxes.replace('□', '?')} to make the result as small as possible "
              "but not below 0. What is that smallest result?")
        expl = [
            f"Nếu điền toàn dấu + thì được {tot}. Đổi một dấu + thành {MINUS} làm kết quả giảm 2 lần số đó (một số chẵn).",
            f"Vì {tot} là số {'lẻ' if tot % 2 else 'chẵn'} nên kết quả luôn là số {'lẻ' if tot % 2 else 'chẵn'}"
            + (", không thể bằng 0." if tot % 2 else "."),
            f"Có thể đạt được: {_sign_str(nums, best)} = {ans}. Vậy kết quả nhỏ nhất là {ans}.",
            "Mẹo: tổng ban đầu chẵn hay lẻ thì kết quả cũng chẵn hay lẻ như vậy.",
        ]
        topic_ans = numeric(ans, t, mistakes=[0, 2, 3, 4], lo=0)
    else:
        raise BuildError(mode)
    opts, idx = topic_ans
    return make("arithmetic", vi, en, opts, idx, expl)


# --------------------------------------------------------- 6. tam giác / ô vuông kì diệu

TRI_SIDES = [(0, 3, 1), (1, 4, 2), (2, 5, 0)]
SQ_LINES = [(0, 1, 2), (3, 4, 5), (6, 7, 8), (0, 3, 6), (1, 4, 7), (2, 5, 8), (0, 4, 8), (2, 4, 6)]
SQ_LINE_VI = ["hàng trên", "hàng giữa", "hàng dưới", "cột trái", "cột giữa", "cột phải", "đường chéo", "đường chéo"]


def _magic_solutions(cells, lines, numbers, S, given):
    free_pos = [i for i in range(cells) if i not in given]
    free_num = [n for n in numbers if n not in given.values()]
    sols = []
    for perm in itertools.permutations(free_num, len(free_pos)):
        v = dict(given)
        v.update(zip(free_pos, perm))
        if all(sum(v[i] for i in ln) == S for ln in lines):
            sols.append(v)
    return sols


def _tri_svg(vals, ask):
    pts = [(300, 34), (130, 214), (470, 214)]
    pts += [((pts[0][0] + pts[1][0]) / 2, (pts[0][1] + pts[1][1]) / 2), ((pts[1][0] + pts[2][0]) / 2, 214),
            ((pts[0][0] + pts[2][0]) / 2, (pts[0][1] + pts[2][1]) / 2)]
    body = [poly(pts[:3], "none", width=3)]
    for i, (x, y) in enumerate(pts):
        if i == ask:
            body.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="24" fill="#ffe8a3" stroke="#e63946" stroke-width="3"/>')
            body.append(text(x, y + 1, "?", size=26, fill="#e63946"))
        else:
            body.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="24" fill="#ffffff" stroke="{INK}" stroke-width="2.5"/>')
            if i in vals:
                body.append(text(x, y + 1, vals[i], size=24))
    return svg_doc(600, 250, "".join(body))


def _sq_svg(vals, ask):
    cell, x0, y0 = 66, 201, 12
    body = []
    for i in range(9):
        r, c = divmod(i, 3)
        x, y = x0 + c * cell, y0 + r * cell
        fill = "#ffe8a3" if i == ask else "#ffffff"
        body.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" fill="{fill}" stroke="{INK}" stroke-width="2.5"/>')
        if i == ask:
            body.append(text(x + cell / 2, y + cell / 2 + 1, "?", size=30, fill="#e63946"))
        elif i in vals:
            body.append(text(x + cell / 2, y + cell / 2 + 1, vals[i], size=30))
    return svg_doc(600, 224, "".join(body))


def ta_magic(p, t):
    """Tam giác số / bảng 3×3 kì diệu: tìm số ở ô có dấu ?."""
    mode, numbers, S, given, ask = p["mode"], p["numbers"], p["S"], dict(p["given"]), p["ask"]
    lo, hi = min(numbers), max(numbers)
    if mode.startswith("tri"):
        sols = _magic_solutions(6, TRI_SIDES, numbers, S, given)
        svg = _tri_svg(given, ask)
    else:
        sols = _magic_solutions(9, SQ_LINES, numbers, S, given)
        svg = _sq_svg(given, ask)
    answers = {s[ask] for s in sols}
    if len(answers) != 1:
        raise BuildError(f"magic: answers {answers}")
    ans = answers.pop()
    sol = sols[0]
    if mode == "tri_side":
        side = next(sd for sd in TRI_SIDES if ask in sd)
        known = [given[i] for i in side if i != ask]
        vi = (f"{p['who_vi']} điền các số từ {lo} đến {hi} vào các hình tròn (mỗi số dùng một lần) sao cho tổng ba số "
              f"trên mỗi cạnh của tam giác đều bằng {S}. Một vài số đã được điền sẵn. Số ở hình tròn có dấu ? là số nào?")
        en = (f"{p['who_en']} puts the numbers {lo} to {hi} in the circles (each once) so that each side of the triangle adds up "
              f"to {S}. Some numbers are already filled in. Which number goes in the circle marked ?")
        expl = [
            f"Hình tròn có dấu ? nằm trên cạnh có hai số {known[0]} và {known[1]} ở hai đầu.",
            f"Tổng ba số trên cạnh đó là {S}, nên số cần tìm là {S} {MINUS} {known[0]} {MINUS} {known[1]} = {ans}.",
            "Mẹo: cạnh nào đã biết hai số thì tìm số thứ ba trước.",
        ]
        mistakes = [S - known[0], S - known[1], ans + 1, ans - 1, known[0] + known[1]]
    elif mode == "tri_corner":
        tot = sum(numbers)
        corners = 3 * S - tot
        gpos, gval = next(iter(given.items()))
        side = next(sd for sd in TRI_SIDES if gpos in sd)
        vi = (f"{p['who_vi']} điền các số từ {lo} đến {hi} vào sáu hình tròn (mỗi số dùng một lần) sao cho tổng ba số trên mỗi "
              f"cạnh của tam giác đều bằng {S}. Số {gval} đã được điền như hình vẽ. Số ở góc có dấu ? là số nào?")
        en = (f"{p['who_en']} puts the numbers {lo} to {hi} in the six circles (each once) so that every side adds up to {S}. "
              f"The number {gval} is already placed as shown. Which number goes in the corner marked ?")
        cset = sorted(sol[i] for i in (0, 1, 2))
        other = [sol[i] for i in side if i != gpos]
        expl = [
            f"Cộng ba cạnh được {S} + {S} + {S} = {3 * S}. Trong tổng này mỗi số ở góc được tính hai lần, các số còn lại một lần.",
            f"Tổng các số từ {lo} đến {hi} là {tot}, nên ba số ở góc có tổng {3 * S} {MINUS} {tot} = {corners}. "
            f"Chỉ có {cset[0]} + {cset[1]} + {cset[2]} = {corners} (vì {gval} nằm giữa cạnh, không ở góc).",
            f"Cạnh chứa số {gval} có hai góc với tổng {S} {MINUS} {gval} = {S - gval}, đó là {min(other)} và {max(other)}.",
            f"Vậy góc còn lại (dấu ?) là số {ans}.",
        ]
        mistakes = [min(other), max(other), S - gval, ans - 1, ans - 2]
    else:  # square
        filled = dict(given)
        steps = []
        while ask not in filled:
            progress = False
            for li, ln in enumerate(SQ_LINES):
                unk = [i for i in ln if i not in filled]
                if len(unk) == 1:
                    u = unk[0]
                    kn = [filled[i] for i in ln if i in filled]
                    filled[u] = S - sum(kn)
                    steps.append(f"Ở {SQ_LINE_VI[li]}: {S} {MINUS} {kn[0]} {MINUS} {kn[1]} = {filled[u]}.")
                    progress = True
                    break
            if not progress:
                raise BuildError("square not solvable by propagation")
        if filled[ask] != ans:
            raise BuildError("square mismatch")
        vi = (f"{p['who_vi']} điền các số từ {lo} đến {hi} vào bảng (mỗi số dùng một lần) sao cho tổng ba số trên mỗi hàng, "
              f"mỗi cột và mỗi đường chéo đều bằng {S}. Một vài số đã được điền sẵn. Số ở ô có dấu ? là số nào?")
        en = (f"{p['who_en']} fills a 3 × 3 table with the numbers {lo} to {hi} (each once) so that every row, column and "
              f"diagonal adds up to {S}. Some numbers are given. Which number goes in the cell marked ?")
        expl = ["Tìm hàng, cột hoặc đường chéo nào đã biết hai số, rồi tìm số thứ ba."] + steps + [
            f"Vậy ô có dấu ? là số {ans}."]
        mistakes = [ans + 1, ans - 1, ans + 2, ans - 2, S - ans]
    mistakes = [m for m in mistakes if lo <= m <= hi + 3]
    opts, idx = numeric(ans, t, mistakes=mistakes)
    return make("arithmetic", vi, en, opts, idx, expl, svg=svg)


# --------------------------------------------------------- 7. tính ngược

def ta_backwards(p, t):
    """Tính ngược từ cuối: nghĩ một số, xe buýt lên xuống, nhân đôi, qua cầu chia đôi."""
    mode = p["mode"]
    if mode == "think":
        ops, R = p["ops"], p["result"]
        x = R
        back = []
        for o, k in reversed(ops):
            y = x - k if o == "+" else x + k
            back.append(f"Trước khi {'cộng' if o == '+' else 'trừ'} {k} thì số đó là {x} {MINUS if o == '+' else '+'} {k} = {y}.")
            x = y
        ans = x
        chain_vi = ", rồi ".join(f"{'cộng thêm' if o == '+' else 'bớt đi'} {k}" for o, k in ops)
        chain_en = ", then ".join(f"{'adds' if o == '+' else 'subtracts'} {k}" for o, k in ops)
        vi = f"{p['who_vi']} nghĩ ra một số. Lấy số đó {chain_vi} thì được {R}. Hỏi {p['who_vi']} đã nghĩ ra số nào?"
        en = f"{p['who_en']} thinks of a number, then {chain_en}, and gets {R}. What was the number?"
        expl = ["Ta đi ngược từ cuối lên: phép cộng đổi thành phép trừ, phép trừ đổi thành phép cộng."] + back + [
            f"Vậy số đã nghĩ là {ans}."]
        fwd = R
        for o, k in ops:
            fwd = fwd + k if o == "+" else fwd - k
        mistakes = [fwd, R - sum(k for _, k in ops), ans + 2, ans - 2]
        topic = "arithmetic"
    elif mode == "bus":
        stops, R = p["stops"], p["result"]
        x = R
        back = []
        for i, (off, on) in reversed(list(enumerate(stops))):
            y = x + off - on
            back.append(f"Trước bến {i + 1}: {x} + {off} {MINUS} {on} = {y} người.")
            x = y
        ans = x
        desc_vi = " ".join(f"Đến bến thứ {['nhất', 'hai', 'ba', 'tư'][i]} có {off} người xuống và {on} người lên." for i, (off, on) in enumerate(stops))
        desc_en = " ".join(f"At stop {i + 1}, {off} get off and {on} get on." for i, (off, on) in enumerate(stops))
        vi = f"Một chiếc xe buýt chở khách rời bến đầu. {desc_vi} Lúc này trên xe có {R} người. Hỏi lúc rời bến đầu xe chở bao nhiêu người?"
        en = f"A bus leaves the depot. {desc_en} Now there are {R} people on the bus. How many were on it at the start?"
        expl = ["Đi ngược từ cuối: người xuống thì cộng trả lại, người lên thì trừ bớt đi."] + back + [
            f"Vậy lúc đầu trên xe có {ans} người."]
        mistakes = [R + sum(o for o, _ in stops), R - sum(o for o, _ in stops) + sum(n for _, n in stops), ans + 2, ans - 2]
        topic = "arithmetic"
    elif mode == "double":
        a, R = p["add"], p["result"]
        if (R - a) % 2:
            raise BuildError("double")
        ans = (R - a) // 2
        vi = (f"{p['who_vi']} có một số {p['obj_vi']}. Mẹ cho thêm đúng bằng số {p['obj_vi']} {p['who_vi']} đang có, "
              f"sau đó bà cho thêm {a} {p['obj_vi']} nữa. Bây giờ {p['who_vi']} có {R} {p['obj_vi']}. "
              f"Hỏi lúc đầu {p['who_vi']} có bao nhiêu {p['obj_vi']}?")
        en = (f"{p['who_en']} has some {p['obj_en']}. Mum gives as many again, then Grandma gives {a} more. "
              f"Now there are {R}. How many {p['obj_en']} were there at first?")
        expl = [
            f"Trước khi bà cho thêm {a}: {R} {MINUS} {a} = {R - a} {p['obj_vi']}.",
            f"Mẹ cho thêm bằng số đang có, tức là số {p['obj_vi']} được gấp đôi. Số lúc đầu là một nửa của {R - a}: {R - a} : 2 = {ans}.",
            f"Thử lại: {ans} + {ans} = {2 * ans}, {2 * ans} + {a} = {R} (đúng).",
        ]
        mistakes = [R - a, (R + a) // 2, R // 2, ans + a]
        topic = "arithmetic"
    elif mode == "bridges":
        n, r = p["n"], p["left"]
        x = r
        back = []
        for i in range(n, 0, -1):
            y = (x + 1) * 2
            back.append(f"Trước cây cầu thứ {i}: ({x} + 1) × 2 = {y} quả.")
            x = y
        ans = x
        vi = (f"{p['who_vi']} mang một giỏ {p['obj_vi']} đi qua {n} cây cầu. Ở mỗi cây cầu, {p['who_vi']} phải đưa cho người gác cầu "
              f"một nửa số {p['obj_vi']} đang có rồi đưa thêm 1 quả. Qua hết {n} cây cầu, {p['who_vi']} còn lại {r} quả. "
              f"Hỏi lúc đầu giỏ có bao nhiêu quả {p['obj_vi']}?")
        en = (f"{p['who_en']} carries a basket of {p['obj_en']} over {n} bridges. At each bridge, half of the fruit plus 1 more "
              f"must be given to the guard. After all {n} bridges, {r} are left. How many were there at first?")
        expl = ["Đi ngược từ cây cầu cuối: số còn lại cộng 1 (trả lại quả đưa thêm) rồi gấp đôi (trả lại nửa đã đưa)."] + back + [
            f"Vậy lúc đầu có {ans} quả. Mẹo: ngược của “lấy một nửa” là “gấp đôi”, ngược của “bớt 1” là “thêm 1”."]
        alt = r
        for _ in range(n):
            alt = alt * 2 + 1
        mistakes = [alt, r * 2 ** n, ans - 2, ans + 2]
        topic = "arithmetic"
    else:
        raise BuildError(mode)
    opts, idx = numeric(ans, t, mistakes=mistakes)
    return make(topic, vi, en, opts, idx, expl)


# --------------------------------------------------------- 8. cho – nhận

def ta_transfer(p, t):
    """Cho đi rồi bằng nhau / hơn kém: suy ra số lúc đầu."""
    A, B, k, unit, mode = p["A"], p["B"], p["k"], p["unit"], p["mode"]
    if mode == "equal_diff":
        ans = 2 * k
        vi = p["vi"].format(A=A, B=B, k=k)
        en = p["en"].format(A=A, B=B, k=k)
        expl = [
            f"Khi {A} chuyển {k} {unit} cho {B}: {A} bớt đi {k}, còn {B} được thêm {k}.",
            f"Sau đó hai bên bằng nhau, nên lúc đầu {A} hơn {B} {k} (phần bớt đi) + {k} (phần {B} được thêm) = {ans} {unit}.",
            "Mẹo: cho đi k mà hai bên bằng nhau thì lúc đầu hơn nhau 2 lần k.",
        ]
        mistakes = [k, k + 1, 3 * k, ans - 1]
    elif mode == "equal_total":
        T = p["total"]
        if T % 2:
            raise BuildError("equal_total")
        half = T // 2
        ans = half + k
        vi = p["vi"].format(A=A, B=B, k=k, T=T)
        en = p["en"].format(A=A, B=B, k=k, T=T)
        expl = [
            f"Cho qua cho lại thì tổng không đổi, vẫn là {T} {unit}.",
            f"Sau khi cho, hai bạn bằng nhau nên mỗi bạn có {T} : 2 = {half} {unit}.",
            f"Lúc đầu {A} có nhiều hơn {k}: {half} + {k} = {ans} {unit} (còn {B} có {half} {MINUS} {k} = {half - k}).",
        ]
        mistakes = [half, half - k, ans + k, T - k]
    elif mode == "more_after":
        d, T = p["d"], p["total"]
        diff = 2 * k - d  # A - B originally
        if diff <= 0 or (T - diff) % 2:
            raise BuildError("more_after")
        b0 = (T - diff) // 2
        a0 = b0 + diff
        ans = a0
        vi = p["vi"].format(A=A, B=B, k=k, d=d, T=T)
        en = p["en"].format(A=A, B=B, k=k, d=d, T=T)
        expl = [
            f"Khi {A} cho {B} {k} {unit} thì khoảng cách giữa hai bạn thay đổi 2 × {k} = {2 * k} {unit}.",
            f"Sau khi cho, {B} hơn {A} {d}. Vậy lúc đầu {A} hơn {B}: {2 * k} {MINUS} {d} = {diff} {unit}.",
            f"Tổng là {T}, {A} hơn {B} {diff}, nên {B} có ({T} {MINUS} {diff}) : 2 = {b0} và {A} có {b0} + {diff} = {a0} {unit}.",
            f"Thử lại: {A} còn {a0 - k}, {B} có {b0 + k}, {B} hơn {A} {d} (đúng).",
        ]
        mistakes = [b0, (T + d) // 2 + k, a0 + d, a0 - 2, T // 2 + k]
    else:
        raise BuildError(mode)
    opts, idx = numeric(ans, t, mistakes=mistakes)
    return make("arithmetic", vi, en, opts, idx, expl)


# --------------------------------------------------------- 9. nhảy trên tia số

def _numline_svg(lo, hi, marks):
    x0, x1, y = 30, 570, 120
    step = (x1 - x0) / (hi - lo)
    body = [line(x0 - 10, y, x1 + 12, y, width=3), poly([(x1 + 18, y), (x1 + 6, y - 6), (x1 + 6, y + 6)], INK)]
    for v in range(lo, hi + 1):
        x = x0 + (v - lo) * step
        big = v % 5 == 0
        body.append(line(x, y - (9 if big else 5), x, y + (9 if big else 5), width=2))
        if big or hi - lo <= 12:
            body.append(text(x, y + 24, str(v), size=15))
    for v, color, lab in marks:
        x = x0 + (v - lo) * step
        body.append(f'<circle cx="{x:.1f}" cy="{y - 30:.1f}" r="15" fill="{color}" stroke="{INK}" stroke-width="2"/>')
        body.append(f'<circle cx="{x - 5:.1f}" cy="{y - 34:.1f}" r="3" fill="#ffffff"/><circle cx="{x + 5:.1f}" cy="{y - 34:.1f}" r="3" fill="#ffffff"/>')
        body.append(line(x, y - 15, x, y - 3, width=2))
        body.append(text(x, y - 60, lab, size=15))
    return svg_doc(600, 160, "".join(body))


def ta_jumps(p, t):
    """Nhảy trên tia số: tiến – lùi theo chu kì, hai bạn nhảy ngược chiều gặp nhau, bước nhảy tăng dần."""
    mode = p["mode"]
    svg = None
    if mode == "pattern":
        s, a, b, n = p["start"], p["fwd"], p["back"], p["rounds"]
        pos = s
        for _ in range(n):
            pos += a
            pos -= b
        ans = pos
        vi = (f"{p['who_vi']} đứng ở số {s} trên tia số. {p['who_vi']} nhảy lần lượt: tiến {a} bước rồi lùi {b} bước, "
              f"tiến {a} bước rồi lùi {b} bước, … Sau {n} lần tiến và {n} lần lùi, {p['who_vi']} đứng ở số nào?")
        en = (f"{p['who_en']} stands at {s} on a number line and repeats: forward {a}, back {b}. "
              f"After {n} forward jumps and {n} back jumps, where is {p['who_en']}?")
        expl = [
            f"Mỗi lần tiến {a} rồi lùi {b} thì thực ra tiến được {a} {MINUS} {b} = {a - b} bước.",
            f"Sau {n} lần như vậy tiến được {n} × {a - b} = {n * (a - b)} bước.",
            f"Vị trí cuối cùng: {s} + {n * (a - b)} = {ans}.",
        ]
        mistakes = [s + n * a, ans + b, ans - (a - b), s + a - b, ans + 1]
        svg = _numline_svg(0, max(20, ans + 4), [(s, "#2a9d8f", "")])
    elif mode == "meet":
        a0, sa, b0, sb = p["a_start"], p["a_step"], p["b_start"], p["b_step"]
        gap = b0 - a0
        if gap % (sa + sb):
            raise BuildError("meet")
        n = gap // (sa + sb)
        ans = a0 + n * sa
        A, B = p["names_vi"]
        vi = (f"Trên tia số, {A} đứng ở số {a0}, mỗi lần nhảy {sa} bước sang phải. {B} đứng ở số {b0}, mỗi lần nhảy {sb} bước "
              f"sang trái. Hai bạn nhảy cùng một lúc. Hai bạn gặp nhau ở số nào?")
        en = (f"On a number line {p['names_en'][0]} starts at {a0} and jumps {sa} to the right each time; {p['names_en'][1]} starts at "
              f"{b0} and jumps {sb} to the left each time. They jump at the same time. At which number do they meet?")
        rows = []
        pa, pb = a0, b0
        for i in range(1, n + 1):
            pa += sa
            pb -= sb
            rows.append(f"lần {i}: {A} ở {pa}, {B} ở {pb}")
        expl = [
            f"Mỗi lần nhảy, hai bạn lại gần nhau thêm {sa} + {sb} = {sa + sb} bước. Lúc đầu cách nhau {b0} {MINUS} {a0} = {gap} bước.",
            f"Cần {gap} : {sa + sb} = {n} lần nhảy: " + "; ".join(rows) + ".",
            f"Vậy hai bạn gặp nhau ở số {ans}.",
        ]
        mistakes = [(a0 + b0) // 2, b0 - n * sa, ans + sa, ans - sb, n]
        svg = _numline_svg(a0, b0, [(a0, "#2a9d8f", A), (b0, "#ffbe0b", B)])
    elif mode == "growing":
        s, n = p["start"], p["n"]
        pos = s
        path = []
        for i in range(1, n + 1):
            pos = pos + i if i % 2 else pos - i
            if pos < 0:
                raise BuildError("growing negative")
            path.append(pos)
        ans = pos
        vi = (f"{p['who_vi']} đứng ở số {s} trên tia số. Lần thứ nhất nhảy sang phải 1 bước, lần thứ hai nhảy sang trái 2 bước, "
              f"lần thứ ba nhảy sang phải 3 bước, lần thứ tư sang trái 4 bước, … Sau {n} lần nhảy, {p['who_vi']} đứng ở số nào?")
        en = (f"{p['who_en']} starts at {s}. Jump 1: right 1, jump 2: left 2, jump 3: right 3, jump 4: left 4, … "
              f"Where is {p['who_en']} after {n} jumps?")
        pairs = n // 2
        expl = [
            "Ghép hai lần nhảy liền nhau: (sang phải 1, sang trái 2), (sang phải 3, sang trái 4), … mỗi cặp làm lùi lại 1 bước.",
            f"{n} lần nhảy là {pairs} cặp" + (f" và thêm lần thứ {n} sang phải {n} bước" if n % 2 else "") + ".",
            f"Các vị trí lần lượt: {', '.join(map(str, path))}. Vậy cuối cùng ở số {ans}.",
        ]
        mistakes = [s + pairs, s - pairs + 1, s + n, ans - 1, ans + 1]
    else:
        raise BuildError(mode)
    opts, idx = numeric(ans, t, mistakes=mistakes, lo=0)
    return make("arithmetic", vi, en, opts, idx, expl, svg=svg)


# --------------------------------------------------------- 10. dãy có khoảng cách tăng dần

def _stair_svg(figs):
    body = []
    cell = 18
    x = 30
    for k in range(1, figs + 1):
        base = 92
        for col in range(k):
            for r in range(col + 1):
                body.append(f'<rect x="{x + col * cell}" y="{base - (r + 1) * cell}" width="{cell}" height="{cell}" '
                            f'fill="{PALETTE[(k + 1) % len(PALETTE)]}" stroke="{INK}" stroke-width="1.5"/>')
        body.append(text(x + k * cell / 2, base + 22, f"Hình {k}", size=15))
        x += k * cell + 60
    body.append(text(x + 10, 70, "…", size=28))
    return svg_doc(max(380, x + 40), 130, "".join(body))


def ta_growing_seq(p, t):
    """Dãy số có khoảng cách tăng dần: số tiếp theo, số còn thiếu, hình thứ n trong dãy cầu thang."""
    mode = p["mode"]
    svg = None
    if mode in ("next", "missing"):
        first, d0, step, n = p["first"], p["d0"], p["step"], p["n"]
        seq = [first]
        diffs = []
        for i in range(n - 1):
            d = d0 + i * step
            diffs.append(d)
            seq.append(seq[-1] + d)
        if mode == "next":
            ans = seq[-1] + d0 + (n - 1) * step
            shown = ", ".join(map(str, seq)) + ", ?"
            vi = f"{p['ctx_vi']} {shown}. Số tiếp theo là số nào?"
            en = f"{p['ctx_en']} {shown}. What comes next?"
            expl = [
                "Tìm khoảng cách giữa hai số liền nhau: " + ", ".join(f"+{d}" for d in diffs) + ".",
                f"Khoảng cách tăng thêm {step} mỗi lần, nên lần tiếp theo là +{d0 + (n - 1) * step}.",
                f"Số tiếp theo: {seq[-1]} + {d0 + (n - 1) * step} = {ans}.",
            ]
            mistakes = [seq[-1] + diffs[-1], seq[-1] + 2 * diffs[-1], ans + 1, ans - 1]
        else:
            m = p["hole"]
            ans = seq[m]
            shown = ", ".join("?" if i == m else str(v) for i, v in enumerate(seq))
            vi = f"{p['ctx_vi']} {shown}. Số bị thiếu ở dấu ? là số nào?"
            en = f"{p['ctx_en']} {shown}. Which number is missing?"
            expl = [
                f"Nhìn các số ở đầu dãy: {seq[0]} → {seq[1]} (+{diffs[0]}), {seq[1]} → {seq[2]} (+{diffs[1]}). Khoảng cách tăng thêm {step} mỗi lần.",
                f"Vậy số ở dấu ? là {seq[m - 1]} + {diffs[m - 1]} = {ans}.",
                f"Kiểm tra: {ans} + {diffs[m]} = {seq[m + 1]} (đúng).",
            ]
            mistakes = [(seq[m - 1] + seq[m + 1]) // 2, seq[m - 1] + diffs[m - 2], ans + 1, ans - 1, ans + 2]
    elif mode == "stairs":
        k = p["k"]
        ans = k * (k + 1) // 2
        vi = (f"{p['who_vi']} xếp các khối vuông thành những bậc cầu thang như hình: Hình 1 có 1 khối, Hình 2 có 3 khối, "
              f"Hình 3 có 6 khối, … Hỏi Hình {k} cần bao nhiêu khối vuông?")
        en = (f"{p['who_en']} builds staircases from squares: figure 1 has 1, figure 2 has 3, figure 3 has 6, … "
              f"How many squares does figure {k} need?")
        expl = [
            "Mỗi hình có thêm một cột mới cao hơn cột trước 1 khối: Hình 2 thêm 2 khối, Hình 3 thêm 3 khối, …",
            f"Hình {k} có: " + " + ".join(map(str, range(1, k + 1))) + f" = {ans} khối.",
            f"Mẹo: ghép cặp đầu – cuối để cộng nhanh, ví dụ 1 + {k} = {k + 1}.",
        ]
        mistakes = [ans - k, ans + k + 1, k * k, ans + 1, ans - 1]
        svg = _stair_svg(3)
    else:
        raise BuildError(mode)
    opts, idx = numeric(ans, t, mistakes=mistakes)
    return make("arithmetic", vi, en, opts, idx, expl, svg=svg)


# --------------------------------------------------------- 11. khoảng cách (cắt, trồng cây, leo tầng)

def ta_intervals(p, t):
    """Bài toán khoảng cách: số lần cưa, số cây trồng hai đầu, leo tầng."""
    mode = p["mode"]
    if mode == "cuts":
        pieces, m = p["pieces"], p["minutes"]
        cuts = pieces - 1
        ans = cuts * m
        vi = (f"{p['who_vi']} cưa một khúc gỗ thành {pieces} đoạn. Mỗi lần cưa mất {m} phút. "
              f"Hỏi {p['who_vi']} cưa xong hết bao nhiêu phút?")
        en = f"{p['who_en']} saws a log into {pieces} pieces. Each cut takes {m} minutes. How long does it take?"
        expl = [
            f"Cưa 1 lần được 2 đoạn, cưa 2 lần được 3 đoạn… Số lần cưa luôn ít hơn số đoạn 1: {pieces} {MINUS} 1 = {cuts} lần.",
            f"Thời gian: {cuts} × {m} = {ans} phút.",
            "Mẹo: đếm số “vết cắt”, không phải số đoạn.",
        ]
        mistakes = [pieces * m, ans - m, (pieces + 1) * m, ans + 1]
    elif mode == "trees":
        L, d = p["length"], p["gap"]
        if L % d:
            raise BuildError("trees")
        gaps = L // d
        per_side = gaps + 1
        sides = p.get("sides", 1)
        ans = per_side * sides
        vi = p["vi"].format(L=L, d=d)
        en = p["en"].format(L=L, d=d)
        expl = [
            f"Con đường dài {L} m, cứ {d} m có một khoảng: {L} : {d} = {gaps} khoảng.",
            f"Trồng ở cả hai đầu nên số cây nhiều hơn số khoảng 1: {gaps} + 1 = {per_side} cây.",
        ]
        if sides == 2:
            expl.append(f"Trồng hai bên đường nên có {per_side} × 2 = {ans} cây.")
            mistakes = [per_side, gaps * 2, ans + 2, ans - 1, ans + 1]
        else:
            expl.append("Mẹo: vẽ thử một đoạn ngắn để thấy số cây hơn số khoảng 1.")
            mistakes = [gaps, gaps - 1, ans + 1, ans + 2]
    elif mode == "floors":
        f1, f2, m, target = p["from"], p["to"], p["minutes"], p["target"]
        per = m // (f2 - f1)
        if m % (f2 - f1):
            raise BuildError("floors")
        ans = (target - 1) * per
        vi = (f"Nhà {p['who_vi']} ở một tòa nhà cao tầng. {p['who_vi']} đi bộ từ tầng {f1} lên tầng {f2} hết {m} phút. "
              f"Cứ đi như vậy, hỏi đi từ tầng 1 lên tầng {target} hết bao nhiêu phút?")
        en = (f"{p['who_en']} walks from floor {f1} to floor {f2} in {m} minutes. At the same speed, "
              f"how long does it take from floor 1 to floor {target}?")
        expl = [
            f"Từ tầng {f1} lên tầng {f2} phải đi qua {f2} {MINUS} {f1} = {f2 - f1} lượt cầu thang, mỗi lượt mất {m} : {f2 - f1} = {per} phút.",
            f"Từ tầng 1 lên tầng {target} phải đi {target} {MINUS} 1 = {target - 1} lượt cầu thang.",
            f"Thời gian: {target - 1} × {per} = {ans} phút.",
            "Mẹo: đếm số lượt cầu thang giữa hai tầng, không phải số tầng.",
        ]
        mistakes = [target * per, m // f2 * target if m % f2 == 0 else ans + 2 * per, ans + per, (target - 1) * m // f2]
    else:
        raise BuildError(mode)
    opts, idx = numeric(ans, t, mistakes=mistakes)
    return make("measurement", vi, en, opts, idx, expl)


# --------------------------------------------------------- 12. trả tiền bằng tờ tiền

def _ways(amount, notes):
    out = []

    def rec(i, rest, used):
        if rest == 0:
            out.append(list(used))
            return
        if i == len(notes):
            return
        nv = notes[i]
        for c in range(rest // nv, -1, -1):
            rec(i + 1, rest - c * nv, used + [nv] * c)

    rec(0, amount, [])
    return out


def ta_money_notes(p, t):
    """Trả đúng số tiền bằng các tờ 1.000, 2.000, 5.000, 10.000 đồng: ít tờ nhất, số cách trả."""
    mode, X = p["mode"], p["amount"]
    notes = sorted(p["notes"] if "notes" in p else p["have"], reverse=True)
    nlist = join_vi(fmt_money(n * 1000) for n in sorted(notes))
    if mode == "fewest":
        ways = _ways(X, notes)
        best = min(len(w) for w in ways)
        bw = next(w for w in ways if len(w) == best)
        ans = best
        vi = (f"{p['who_vi']} mua {p['item_vi']} giá {fmt_money(X * 1000)}. {p['who_vi']} có rất nhiều tờ tiền loại {nlist}. "
              f"Để trả vừa đúng số tiền, {p['who_vi']} cần đưa ít nhất bao nhiêu tờ tiền?")
        en = (f"{p['who_en']} buys {p['item_en']} for {X * 1000} dong, having plenty of {', '.join(str(n * 1000) for n in sorted(notes))} "
              f"dong notes. What is the fewest number of notes to pay exactly?")
        expl = [
            "Muốn ít tờ nhất thì dùng tờ có giá trị lớn nhất càng nhiều càng tốt.",
            f"Chọn: {' + '.join(fmt_money(v * 1000) for v in bw)} = {fmt_money(X * 1000)}.",
            f"Vậy cần ít nhất {ans} tờ.",
        ]
        mistakes = [ans + 1, ans + 2, ans - 1, X // min(notes)]
    elif mode == "ways":
        ways = _ways(X, notes)
        ans = len(ways)
        vi = (f"{p['who_vi']} cần trả đúng {fmt_money(X * 1000)} tiền {p['item_vi']}, chỉ dùng các tờ tiền loại {nlist} "
              f"(mỗi loại có nhiều tờ). Có bao nhiêu cách trả khác nhau? (Chỉ tính số tờ mỗi loại, không tính thứ tự đưa.)")
        en = (f"{p['who_en']} must pay exactly {X * 1000} dong for {p['item_en']} using only "
              f"{', '.join(str(n * 1000) for n in sorted(notes))} dong notes. In how many different ways (order does not matter)?")
        k = lambda w: " + ".join(f"{v}" for v in w)  # noqa: E731
        expl = [
            "Liệt kê theo số tờ loại lớn nhất, từ nhiều đến ít (viết gọn theo nghìn đồng):",
            "; ".join(k(w) for w in ways) + ".",
            f"Có tất cả {ans} cách.",
        ]
        mistakes = [ans - 1, ans + 1, ans + 2, ans - 2]
    elif mode == "limited":
        have = p["have"]  # {value: count}
        pool = []
        for v, c in sorted(have.items(), reverse=True):
            pool += [v] * c
        best = None
        for r in range(1, len(pool) + 1):
            for combo in itertools.combinations(range(len(pool)), r):
                if sum(pool[i] for i in combo) == X:
                    best = [pool[i] for i in combo]
                    break
            if best:
                break
        if not best:
            raise BuildError("limited")
        ans = len(best)
        hv = join_vi(f"{c} tờ {fmt_money(v * 1000)}" for v, c in sorted(have.items(), reverse=True))
        hv_en = ", ".join(f"{c} notes of {v * 1000}" for v, c in sorted(have.items(), reverse=True))
        vi = (f"Trong ví của {p['who_vi']} có {hv}. {p['who_vi']} mua {p['item_vi']} giá {fmt_money(X * 1000)} "
              f"và muốn trả vừa đúng, không cần thối lại. Hỏi {p['who_vi']} phải đưa ít nhất bao nhiêu tờ tiền?")
        en = (f"{p['who_en']}'s wallet holds {hv_en} dong. To pay exactly {X * 1000} dong for {p['item_en']}, "
              "what is the fewest number of notes needed?")
        expl = list(p["hint_vi"]) + [
            f"Cách ít tờ nhất: {' + '.join(fmt_money(v * 1000) for v in best)} = {fmt_money(X * 1000)}, gồm {ans} tờ.",
        ]
        mistakes = [ans + 1, ans - 1, ans + 2, ans - 2]
    else:
        raise BuildError(mode)
    opts, idx = numeric(ans, t, mistakes=mistakes)
    return make("measurement", vi, en, opts, idx, expl)


# --------------------------------------------------------- 13. so sánh phép tính

def ta_compare_expr(p, t):
    """Chọn phép tính có kết quả lớn nhất / nhỏ nhất / khác các phép còn lại / gần một số nhất."""
    exprs, mode = p["exprs"], p["mode"]
    vals = [_ev(e) for e in exprs]
    if mode == "max":
        if vals.count(max(vals)) != 1:
            raise BuildError("max tie")
        i = vals.index(max(vals))
    elif mode == "min":
        if vals.count(min(vals)) != 1:
            raise BuildError("min tie")
        i = vals.index(min(vals))
    elif mode == "odd":
        common = [v for v in vals if vals.count(v) == 4]
        if not common:
            raise BuildError("odd one")
        i = next(j for j, v in enumerate(vals) if v != common[0])
    elif mode == "closest":
        T = p["target"]
        d = [abs(v - T) for v in vals]
        if d.count(min(d)) != 1:
            raise BuildError("closest tie")
        i = d.index(min(d))
    else:
        raise BuildError(mode)
    ans = exprs[i]
    others = [e for j, e in enumerate(exprs) if j != i]
    opts, idx = place(ans, others, t)
    vi = p["vi"].format(T=p.get("target", ""))
    en = p["en"].format(T=p.get("target", ""))
    expl = ["Tính kết quả từng phép tính: " + "; ".join(f"{e} = {v}" for e, v in zip(exprs, vals)) + "."]
    if mode == "max":
        expl.append(f"Kết quả lớn nhất là {vals[i]}, của phép tính {ans}.")
    elif mode == "min":
        expl.append(f"Kết quả nhỏ nhất là {vals[i]}, của phép tính {ans}.")
    elif mode == "odd":
        expl.append(f"Bốn phép tính đều bằng {common[0]}, chỉ có {ans} = {vals[i]} là khác.")
    else:
        expl.append(f"Phép tính {ans} = {vals[i]} chỉ cách {p['target']} có {abs(vals[i] - p['target'])} đơn vị, gần nhất.")
    expl.append(p["tip_vi"])
    return make("arithmetic", vi, en, opts, idx, expl)


# --------------------------------------------------------- 14. lập số từ thẻ

def _cards_svg(digits):
    w = 46
    gap = 22
    tot = len(digits) * w + (len(digits) - 1) * gap
    x0 = (360 - tot) / 2
    body = "".join(_card(x0 + i * (w + gap), 14, str(d)) for i, d in enumerate(digits))
    return svg_doc(360, 90, body)


def ta_cards(p, t):
    """Lập số có hai chữ số từ các tấm thẻ: gần một số nhất, hiệu lớn nhất – nhỏ nhất, hiệu nhỏ nhất của hai số."""
    digits, mode = p["digits"], p["mode"]
    two = sorted({10 * a + b for a, b in itertools.permutations(digits, 2) if a != 0})
    if mode == "closest":
        T = p["target"]
        d = [abs(n - T) for n in two]
        best = [n for n, x in zip(two, d) if x == min(d)]
        if len(best) != 1:
            raise BuildError("closest tie")
        ans = best[0]
        vi = (f"{p['who_vi']} có các tấm thẻ số như hình. {p['who_vi']} chọn hai tấm thẻ để ghép thành một số có hai chữ số "
              f"gần với {T} nhất. Đó là số nào?")
        en = f"{p['who_en']} picks two of the cards to make a two-digit number as close to {T} as possible. Which number is it?"
        below = max([n for n in two if n < T], default=None)
        above = min([n for n in two if n > T], default=None)
        expl = [
            "Các số có hai chữ số ghép được: " + ", ".join(map(str, two)) + ".",
            f"Số gần {T} nhất ở phía dưới là {below} (cách {T - below}), ở phía trên là {above} (cách {above - T}).",
            f"Vậy số gần {T} nhất là {ans}.",
        ]
        others = [n for n in two if n != ans]
        others.sort(key=lambda n: abs(n - T))
        vals = sorted(others[:4] + [ans])
        opts, idx = sorted_options(ans, vals)
    elif mode == "range":
        big, small = max(two), min(two)
        ans = big - small
        vi = (f"{p['who_vi']} dùng hai trong các tấm thẻ như hình để ghép thành số có hai chữ số. Lấy số lớn nhất ghép được "
              "trừ đi số nhỏ nhất ghép được thì được bao nhiêu?")
        en = ("Two of the cards make a two-digit number. What is the largest such number minus the smallest such number?")
        expl = [
            f"Số lớn nhất: đặt chữ số lớn nhất ở hàng chục, lớn thứ hai ở hàng đơn vị → {big}.",
            f"Số nhỏ nhất: hàng chục không được là 0, nên chọn chữ số nhỏ nhất khác 0 ở hàng chục, rồi chữ số nhỏ nhất còn lại → {small}.",
            f"Hiệu: {big} {MINUS} {small} = {ans}.",
        ]
        srt = sorted(digits)
        wrong_small = int(f"{srt[0]}{srt[1]}") if srt[0] == 0 else small + 1
        opts, idx = numeric(ans, t, mistakes=[big - wrong_small, big - small - 9, ans + 9, ans + 1])
    elif mode == "min_diff":
        best = None
        for a, b, c, d in itertools.permutations(digits, 4):
            if a == 0 or c == 0:
                continue
            x, y = 10 * a + b, 10 * c + d
            if x > y and (best is None or x - y < best[0]):
                best = (x - y, x, y)
        ans, x, y = best
        vi = (f"{p['who_vi']} dùng cả bốn tấm thẻ như hình để ghép thành hai số có hai chữ số (mỗi thẻ dùng đúng một lần). "
              "Hiệu của hai số đó nhỏ nhất có thể là bao nhiêu?")
        en = "Using all four cards once, make two two-digit numbers. What is the smallest possible difference between them?"
        expl = [
            "Muốn hiệu nhỏ, hai chữ số hàng chục phải gần nhau nhất (hơn kém nhau 1 nếu được).",
            "Khi đó số lớn hơn nên có hàng đơn vị nhỏ nhất có thể, số bé hơn có hàng đơn vị lớn nhất có thể.",
            f"Thử các cách, nhỏ nhất là {x} {MINUS} {y} = {ans}.",
        ]
        srt = sorted(digits, reverse=True)
        naive = abs(int(f"{srt[0]}{srt[1]}") - int(f"{srt[2]}{srt[3]}")) if srt[3] else ans + 10
        opts, idx = numeric(ans, t, mistakes=[ans + 10, ans + 2, ans - 2, naive], lo=1)
    else:
        raise BuildError(mode)
    return make("arithmetic", vi, en, opts, idx, expl, svg=_cards_svg(digits))


# =================================================================== uses

ARCHETYPES = [
    dict(fn=ta_smart_sum, category="arithmetic", uses=[
        ("A", dict(mode="range", a=1, b=10, who_vi="Bé Na", who_en="Na")),
        ("A", dict(mode="pairs", nums=[19, 28, 31, 22],
                   vi="Bốn chiếc giỏ lần lượt đựng {lst} quả trứng. Cả bốn giỏ có tất cả bao nhiêu quả trứng?",
                   en="Four baskets hold {lst} eggs. How many eggs are there altogether?")),
        ("B", dict(mode="subtract", start=60, subs=[9, 8, 7, 3, 2, 1], groups=[[9, 1], [8, 2], [7, 3]],
                   vi="Một bể có {S} lít nước. Bác Tư lần lượt múc ra {lst} lít để tưới rau. Hỏi trong bể còn lại bao nhiêu lít nước?",
                   en="A tank holds {S} litres of water. Uncle Tu scoops out {lst} litres in turn. How many litres are left?")),
        ("C", dict(mode="alternate", top=30, who_vi="Sóc Nâu", pron_vi="sóc", who_en="Brown Squirrel")),
    ]),
    dict(fn=ta_sum_diff, category="arithmetic", uses=[
        ("A", dict(mode="two", total=20, diff=4, ask="small", unit="quả",
                   vi="Hai rổ có tất cả {T} quả cam. Rổ thứ nhất nhiều hơn rổ thứ hai {d} quả. Hỏi rổ thứ hai có bao nhiêu quả cam?",
                   en="Two baskets hold {T} oranges in total. The first has {d} more than the second. How many are in the second basket?")),
        ("B", dict(mode="two", total=36, diff=8, ask="big", unit="nhãn vở",
                   vi="Lan và Huệ có tất cả {T} nhãn vở. Lan có nhiều hơn Huệ {d} nhãn vở. Hỏi Lan có bao nhiêu nhãn vở?",
                   en="Lan and Hue have {T} labels together. Lan has {d} more than Hue. How many labels does Lan have?")),
        ("B", dict(mode="two", total=50, diff=10, ask="big", unit="cm", topic="measurement",
                   vi="Mẹ cắt một sợi ruy băng dài {T} cm thành hai đoạn. Đoạn dài hơn đoạn ngắn {d} cm. Hỏi đoạn dài dài bao nhiêu xăng-ti-mét?",
                   en="Mum cuts a {T} cm ribbon into two pieces; one is {d} cm longer than the other. How long is the longer piece?")),
        ("C", dict(mode="three", names=["Mai", "Bình", "Cường"], a=5, b=3, total=47, ask="Mai", unit="hình dán",
                   vi="Ba bạn {X}, {Y} và {Z} có tất cả {T} hình dán. {X} có nhiều hơn {Y} {a} hình, {Z} có ít hơn {Y} {b} hình. Hỏi {X} có bao nhiêu hình dán?",
                   en="{X}, {Y} and {Z} have {T} stickers in total. {X} has {a} more than {Y}, {Z} has {b} fewer than {Y}. How many does {X} have?")),
    ]),
    dict(fn=ta_more_less, category="arithmetic", uses=[
        ("A", dict(mode="value", base=("An", 12), rels=[("Bình", "An", 5), ("Chi", "Bình", -3)], ask="Chi",
                   unit="viên bi", unit_en="marbles", ctx_vi="Ba bạn chơi bắn bi.", ctx_en="Three friends play marbles.")),
        ("B", dict(mode="total", base=("Mái Mơ", 8), rels=[("Mái Hoa", "Mái Mơ", 4), ("Mái Xám", "Mái Hoa", -6)],
                   unit="quả trứng", unit_en="eggs", group_vi="cả ba cô gà", ctx_vi="Trong tuần, ba cô gà mái đẻ trứng.", ctx_en="Three hens lay eggs this week.")),
        ("C", dict(mode="diff", rels=[("Hùng", "Dũng", 7), ("Dũng", "Minh", -4), ("Minh", "Tuấn", 9)], ask=("Hùng", "Tuấn"),
                   unit="quyển truyện", unit_en="comic books", ctx_vi="Bốn bạn khoe tủ truyện của mình.",
                   ctx_en="Four boys compare their comic collections.")),
    ]),
    dict(fn=ta_hidden_digits, category="arithmetic", uses=[
        ("A", dict(eq="★2 + 3★ = 76", ask="★", ctx_vi="Bạn Gấu làm phép cộng nhưng lỡ để hai ngôi sao che mất chữ số:",
                   ctx_en="Bear's addition has two digits covered by stars:",
                   hint_vi="Hàng đơn vị: 2 + ★ có tận cùng là 6, nên ★ là 4 (2 + 4 = 6). Hàng chục: ★ + 3 = 7 cũng cho ★ = 4.",
                   mistakes=[3, 5, 6])),
        ("B", dict(eq="★7 + 2● = 63", ask="sum", ctx_vi="Mèo Tom làm một phép cộng, nhưng có hai chữ số bị che bởi hình:",
                   ctx_en="Tom the cat's sum has two digits covered by shapes:",
                   hint_vi="Hàng đơn vị: 7 + ● có tận cùng là 3, nên 7 + ● = 13, ● = 6 và nhớ 1 sang hàng chục. "
                           "Hàng chục: ★ + 2 + 1 (nhớ) = 6, nên ★ = 3.",
                   mistakes=[8, 10, 13])),
        ("C", dict(eq="★★ + ●● = ▲●▲", ask="sum", ctx_vi="Trong phép cộng sau, ba hình che ba chữ số:",
                   ctx_en="In this addition, three shapes cover digits:",
                   hint_vi="Tổng hai số có hai chữ số nhỏ hơn 200, nên kết quả có ba chữ số thì ▲ = 1. "
                           "Hàng đơn vị: ★ + ● có tận cùng là 1, nên ★ + ● = 11, nhớ 1. Hàng chục: ★ + ● + 1 = 12, "
                           "viết 2 nhớ 1. Chữ số hàng chục của kết quả là ●, nên ● = 2 và ★ = 11 − 2 = 9.",
                   mistakes=[11, 13, 21])),
    ]),
    dict(fn=ta_signs, category="arithmetic", uses=[
        ("A", dict(mode="which", nums=[8, 5, 3, 2], target=4, who_vi="Bé Hoa", who_en="Hoa")),
        ("B", dict(mode="count", nums=[1, 2, 3, 4, 5, 6], target=3, who_vi="Thỏ Trắng", who_en="White Rabbit")),
        ("C", dict(mode="min", nums=[9, 8, 6, 5, 3, 2], who_vi="Khỉ Con", who_en="Little Monkey")),
    ]),
    dict(fn=ta_magic, category="arithmetic", uses=[
        ("A", dict(mode="tri_side", numbers=[1, 2, 3, 4, 5, 6], S=9, given={0: 1, 1: 2, 2: 3}, ask=4,
                   who_vi="Bạn Nam", who_en="Nam")),
        ("B", dict(mode="square", numbers=list(range(1, 10)), S=15, given={0: 2, 3: 9, 7: 3}, ask=2,
                   who_vi="Bạn Hà", who_en="Ha")),
        ("C", dict(mode="tri_corner", numbers=[1, 2, 3, 4, 5, 6], S=12, given={3: 1}, ask=2,
                   who_vi="Bạn Lan", who_en="Lan")),
    ]),
    dict(fn=ta_backwards, category="arithmetic", uses=[
        ("A", dict(mode="think", ops=[("+", 7), ("-", 3)], result=15, who_vi="Tí", who_en="Ti")),
        ("B", dict(mode="bus", stops=[(5, 3), (4, 6), (7, 2)], result=14)),
        ("B", dict(mode="double", add=6, result=30, who_vi="Bông", obj_vi="viên kẹo", who_en="Bong", obj_en="sweets")),
        ("C", dict(mode="bridges", n=3, left=2, who_vi="Bác Ba", obj_vi="táo", who_en="A farmer", obj_en="apples")),
    ]),
    dict(fn=ta_transfer, category="arithmetic", uses=[
        ("A", dict(mode="equal_diff", A="bể A", B="bể B", k=4, unit="con cá",
                   vi="Bố chuyển {k} con cá từ {A} sang {B}. Lúc này hai bể có số cá bằng nhau. Hỏi lúc đầu {A} có nhiều hơn {B} bao nhiêu con cá?",
                   en="Dad moves {k} fish from tank A to tank B; now both tanks have the same number. How many more fish did tank A have at first?")),
        ("B", dict(mode="equal_total", A="Hà", B="Thu", k=5, total=40, unit="con tem",
                   vi="Hà và Thu có tất cả {T} con tem. Nếu Hà cho Thu {k} con tem thì số tem của hai bạn bằng nhau. Hỏi lúc đầu Hà có bao nhiêu con tem?",
                   en="Ha and Thu have {T} stamps together. If Ha gives Thu {k}, they have the same number. How many stamps did Ha have at first?")),
        ("C", dict(mode="more_after", A="An", B="Bảo", k=6, d=2, total=40, unit="viên bi",
                   vi="An và Bảo có tất cả {T} viên bi. Nếu An cho Bảo {k} viên bi thì Bảo sẽ có nhiều hơn An {d} viên. Hỏi lúc đầu An có bao nhiêu viên bi?",
                   en="An and Bao have {T} marbles together. If An gives Bao {k} marbles, Bao will have {d} more than An. How many marbles did An have at first?")),
    ]),
    dict(fn=ta_jumps, category="arithmetic", uses=[
        ("A", dict(mode="pattern", start=2, fwd=5, back=2, rounds=4, who_vi="Ếch Xanh", who_en="Green Frog")),
        ("B", dict(mode="meet", a_start=0, a_step=3, b_start=20, b_step=2, names_vi=("Thỏ", "Rùa"), names_en=("Rabbit", "Turtle"))),
        ("C", dict(mode="growing", start=10, n=11, who_vi="Chuột Túi", who_en="Kangaroo")),
    ]),
    dict(fn=ta_growing_seq, category="arithmetic", uses=[
        ("A", dict(mode="next", first=1, d0=1, step=1, n=5, ctx_vi="Tìm quy luật của dãy số:", ctx_en="Find the rule:")),
        ("B", dict(mode="missing", first=3, d0=2, step=2, n=6, hole=3,
                   ctx_vi="Ông Cú viết một dãy số trên thân cây, nhưng một số bị mưa xóa mất:",
                   ctx_en="Owl wrote a sequence on a tree but rain washed one number away:")),
        ("C", dict(mode="stairs", k=7, who_vi="Bạn Kiên", who_en="Kien")),
    ]),
    dict(fn=ta_intervals, category="measurement", uses=[
        ("A", dict(mode="cuts", pieces=5, minutes=3, who_vi="Bác thợ mộc Sơn", who_en="Carpenter Son")),
        ("B", dict(mode="trees", length=40, gap=5,
                   vi="Người ta trồng cây ở một bên con đường dài {L} m, cứ {d} m trồng một cây, ở cả hai đầu đường đều có cây. Hỏi trồng tất cả bao nhiêu cây?",
                   en="Trees are planted along one side of a {L} m road, one every {d} m, including both ends. How many trees?")),
        ("C", dict(mode="floors", **{"from": 1, "to": 3}, minutes=6, target=7, who_vi="Minh", who_en="Minh")),
    ]),
    dict(fn=ta_money_notes, category="measurement", uses=[
        ("A", dict(mode="fewest", amount=17, notes=[10, 5, 2], who_vi="Mẹ", item_vi="một bó rau", who_en="Mum", item_en="vegetables")),
        ("B", dict(mode="ways", amount=7, notes=[5, 2, 1], who_vi="Bé Ngọc", item_vi="một chiếc kẹo mút", who_en="Ngoc", item_en="a lollipop")),
        ("C", dict(mode="limited", amount=29, have={10: 2, 5: 3, 2: 4}, who_vi="Chị Hằng", item_vi="một quyển sách",
                   who_en="Hang", item_en="a book",
                   hint_vi=["29.000 là số lẻ mà tờ 10.000 và 2.000 đều cho số chẵn, nên phải dùng một số lẻ tờ 5.000 (1 hoặc 3 tờ).",
                            "Dùng hai tờ 10.000 và một tờ 5.000 được 25.000, còn thiếu 4.000 = hai tờ 2.000."])),
    ]),
    dict(fn=ta_compare_expr, category="arithmetic", uses=[
        ("A", dict(mode="max", exprs=["19 + 28", "50 − 4", "23 + 23", "60 − 15", "39 + 9"],
                   vi="Năm chú thỏ, mỗi chú cầm một tấm thẻ ghi phép tính. Tấm thẻ nào có kết quả lớn nhất?",
                   en="Five rabbits each hold a card with a calculation. Which card shows the largest result?",
                   tip_vi="Mẹo: tính nhẩm bằng cách làm tròn, ví dụ 39 + 9 = 40 + 8.")),
        ("A", dict(mode="min", exprs=["70 − 35", "18 + 18", "45 − 9", "100 − 66", "27 + 8"],
                   vi="Trên cửa mỗi ngôi nhà có ghi một phép tính. Bạn Mèo sống ở ngôi nhà có kết quả nhỏ nhất. Đó là nhà ghi phép tính nào?",
                   en="Each house door shows a calculation. Cat lives in the house with the smallest result. Which one?",
                   tip_vi="Mẹo: tính từng phép rồi xếp các kết quả từ bé đến lớn.")),
        ("B", dict(mode="odd", exprs=["25 + 17", "50 − 8", "21 + 21", "60 − 19", "14 + 14 + 14"],
                   vi="Bốn trong năm phép tính dưới đây có cùng kết quả. Phép tính nào có kết quả khác?",
                   en="Four of these five calculations give the same result. Which one is different?",
                   tip_vi="Mẹo: 60 − 19 = 60 − 20 + 1, trừ số gần tròn chục thì trừ tròn chục rồi bù lại.")),
        ("C", dict(mode="closest", target=50, exprs=["99 − 48", "26 + 26", "73 − 25", "16 + 16 + 16", "100 − 53"],
                   vi="Chuột Túi muốn tìm phép tính có kết quả gần {T} nhất. Đó là phép tính nào?",
                   en="Kangaroo looks for the calculation whose result is closest to {T}. Which one is it?",
                   tip_vi="Mẹo: tính chính xác từng phép, rồi so xem mỗi kết quả cách 50 bao nhiêu.")),
    ]),
    dict(fn=ta_cards, category="arithmetic", uses=[
        ("A", dict(mode="closest", digits=[3, 6, 8], target=50, who_vi="Bé Mi", who_en="Mi")),
        ("B", dict(mode="range", digits=[0, 4, 7, 2], who_vi="Bạn Tùng", who_en="Tung")),
        ("C", dict(mode="min_diff", digits=[2, 5, 7, 9], who_vi="Bạn Thảo", who_en="Thao")),
    ]),
]


# --------------------------------------------------------- 15. biểu đồ tranh

def _picto_svg(rows, icon_color, unit_vi, k):
    rh, x0 = 44, 150
    body = []
    for i, (name, _, n) in enumerate(rows):
        y = 30 + i * rh
        body.append(text(x0 - 14, y, name, size=17, anchor="end"))
        for j in range(n // k):
            body.append(shape("circle", x0 + 18 + j * 36, y, 14, icon_color))
    y = 30 + len(rows) * rh
    body.append(line(20, y - 14, 580, y - 14, width=1.5, color="#9ca3af"))
    body.append(shape("circle", x0 + 18, y + 12, 14, icon_color))
    body.append(text(x0 + 42, y + 13, f"= {k} {unit_vi}", size=17, anchor="start"))
    return svg_doc(600, y + 34, "".join(body))


def ta_pictograph(p, t):
    """Đọc biểu đồ tranh có chú thích (mỗi hình = k đồ vật)."""
    rows, k, mode = p["rows"], p["key"], p["mode"]
    if any(n % k for _, _, n in rows):
        raise BuildError("pictograph counts must be multiples of key")
    unit, unit_en = p["unit_vi"], p["unit_en"]
    icons = {name: n // k for name, _, n in rows}
    val = {name: n for name, _, n in rows}
    en_name = {name: e for name, e, _ in rows}
    head_vi = f"{p['ctx_vi']} Mỗi hình tròn trong biểu đồ chỉ {k} {unit}."
    head_en = f"{p['ctx_en']} Each circle in the chart stands for {k} {unit_en}."
    if mode == "one":
        X = p["ask"]
        ans = val[X]
        vi = f"{head_vi} Hỏi {X} có bao nhiêu {unit}?"
        en = f"{head_en} How many {unit_en} does {en_name[X]} have?"
        expl = [
            f"Hàng của {X} có {icons[X]} hình tròn.",
            f"Mỗi hình tròn là {k} {unit}, nên {X} có " + " + ".join([str(k)] * icons[X]) + f" = {ans} {unit}.",
            "Mẹo: luôn đọc chú thích trước, một hình không phải lúc nào cũng là 1.",
        ]
        mistakes = [icons[X], ans + k, ans - k, ans + 1]
    elif mode == "diff":
        X, Y = p["ask"]
        ans = val[X] - val[Y]
        if ans <= 0:
            raise BuildError("diff")
        vi = f"{head_vi} Hỏi {X} góp nhiều hơn {Y} bao nhiêu {unit}?"
        en = f"{head_en} How many more {unit_en} did {en_name[X]} give than {en_name[Y]}?"
        expl = [
            f"{X} có {icons[X]} hình, {Y} có {icons[Y]} hình. {X} nhiều hơn {icons[X]} {MINUS} {icons[Y]} = {icons[X] - icons[Y]} hình.",
            f"Mỗi hình là {k} {unit}, nên {X} nhiều hơn " + " + ".join([str(k)] * (icons[X] - icons[Y])) + f" = {ans} {unit}.",
            f"Kiểm tra: {X} có {val[X]}, {Y} có {val[Y]}, {val[X]} {MINUS} {val[Y]} = {ans}.",
        ]
        mistakes = [icons[X] - icons[Y], ans + k, ans - k, val[X]]
    elif mode == "total":
        ans = sum(val.values())
        n_icons = sum(icons.values())
        vi = f"{head_vi} Hỏi {p['group_vi']} câu được tất cả bao nhiêu {unit}?"
        en = f"{head_en} How many {unit_en} are there altogether?"
        expl = [
            "Đếm tất cả các hình tròn: " + " + ".join(str(icons[n]) for n, _, _ in rows) + f" = {n_icons} hình.",
            f"Mỗi hình là {k} {unit}, nên có tất cả {n_icons} lần {k} = {ans} {unit}.",
            "Mẹo: đếm hết số hình trước rồi mới đổi ra số đồ vật.",
        ]
        mistakes = [n_icons, ans + k, ans - k, ans + 2 * k]
    else:
        raise BuildError(mode)
    opts, idx = numeric(ans, t, mistakes=mistakes)
    return make("arithmetic", vi, en, opts, idx, expl, svg=_picto_svg(rows, p["color"], unit, k))


# --------------------------------------------------------- 16. đo bằng thước

def _ruler_svg(L, objs):
    x0, unit, y = 30, 540 / L, 40 + 34 * len(objs)
    body = [f'<rect x="{x0 - 12}" y="{y}" width="{540 + 24}" height="48" fill="#fde68a" stroke="{INK}" stroke-width="2"/>']
    for v in range(L + 1):
        x = x0 + v * unit
        body.append(line(x, y, x, y + 14, width=2))
        body.append(text(x, y + 30, str(v), size=14))
    for i, (a, b, color, _) in enumerate(objs):
        top = 24 + i * 34
        xa, xb = x0 + a * unit, x0 + b * unit
        body.append(f'<rect x="{xa:.1f}" y="{top}" width="{xb - xa - 14:.1f}" height="20" fill="{color}" stroke="{INK}" stroke-width="2"/>')
        body.append(poly([(xb - 14, top), (xb, top + 10), (xb - 14, top + 20)], "#f5deb3"))
        body.append(line(xa, top + 20, xa, y, width=1, dash="3,3"))
        body.append(line(xb, top + 10, xb, y, width=1, dash="3,3"))
    return svg_doc(600, y + 56, "".join(body))


def ta_ruler(p, t):
    """Đo độ dài vật đặt lệch trên thước (không bắt đầu từ vạch 0)."""
    L, objs, mode = p["L"], p["objs"], p["mode"]
    if mode == "one":
        a, b, _, name = objs[0]
        ans = b - a
        vi = (f"{p['who_vi']} đặt {name} lên thước kẻ như hình, nhưng một đầu không đặt ở vạch số 0. "
              f"Hỏi {name} dài bao nhiêu xăng-ti-mét?")
        en = f"{p['who_en']} puts a {p['name_en']} on a ruler, but its end is not at 0. How many centimetres long is it?"
        expl = [
            f"Một đầu {name} ở vạch {a}, đầu kia ở vạch {b}.",
            f"Độ dài là {b} {MINUS} {a} = {ans} cm.",
            f"Mẹo: nếu không bắt đầu từ 0 thì lấy số lớn trừ số nhỏ (hoặc đếm số khoảng 1 cm từ {a} đến {b}).",
        ]
        mistakes = [b, b - a + 1, a, ans - 1]
    elif mode == "compare":
        (a1, b1, _, n1), (a2, b2, _, n2) = objs
        l1, l2 = b1 - a1, b2 - a2
        ans = abs(l1 - l2)
        if ans == 0:
            raise BuildError("compare equal")
        longer, shorter = (n1, n2) if l1 > l2 else (n2, n1)
        vi = (f"{p['who_vi']} đặt {n1} và {n2} lên cùng một chiếc thước như hình. "
              f"Hỏi {longer} dài hơn {shorter} bao nhiêu xăng-ti-mét?")
        en = f"{p['who_en']} places two crayons on the same ruler as shown. How many centimetres longer is the longer one?"
        expl = [
            f"{n1[0].upper() + n1[1:]} từ vạch {a1} đến vạch {b1}, dài {b1} {MINUS} {a1} = {l1} cm.",
            f"{n2[0].upper() + n2[1:]} từ vạch {a2} đến vạch {b2}, dài {b2} {MINUS} {a2} = {l2} cm.",
            f"{longer[0].upper() + longer[1:]} dài hơn: {max(l1, l2)} {MINUS} {min(l1, l2)} = {ans} cm.",
            "Mẹo: đừng so vạch cuối của hai vật, vì chúng bắt đầu ở hai vạch khác nhau.",
        ]
        mistakes = [abs(b1 - b2), abs(a1 - a2), ans + 1, ans + 2]
    else:
        raise BuildError(mode)
    opts, idx = numeric(ans, t, mistakes=mistakes)
    return make("measurement", vi, en, opts, idx, expl, svg=_ruler_svg(L, objs))


# --------------------------------------------------------- 17. cần thêm bao nhiêu cho đủ nhóm

def ta_need_more(p, t):
    """Xếp đồ vật thành nhóm đều nhau: cần thêm bao nhiêu để đủ số nhóm / để nhóm cuối đầy."""
    n, g, mode = p["have"], p["size"], p["mode"]
    if mode == "fill":
        m = p["groups"]
        need = m * g
        ans = need - n
        if ans <= 0:
            raise BuildError("fill")
        vi = p["vi"].format(n=n, g=g, m=m)
        en = p["en"].format(n=n, g=g, m=m)
        expl = [
            f"{m} {p['grp_vi']}, mỗi {p['grp_vi']} {g} {p['unit_vi']} thì cần " + " + ".join([str(g)] * m) + f" = {need} {p['unit_vi']}.",
            f"Đã có {n}, còn thiếu {need} {MINUS} {n} = {ans} {p['unit_vi']}.",
            "Mẹo: tính số cần có trước, rồi trừ đi số đang có.",
        ]
        mistakes = [need, ans + g, ans - 1, ans + 1, g]
    elif mode == "next":
        full, rest = divmod(n, g)
        if rest == 0:
            raise BuildError("next")
        ans = g - rest
        vi = p["vi"].format(n=n, g=g)
        en = p["en"].format(n=n, g=g)
        expl = [
            f"Đếm từng {p['grp_vi']}: " + ", ".join(str(g * i) for i in range(1, full + 1))
            + f". Vậy {full} {p['grp_vi']} đầy dùng hết {full * g} {p['unit_vi']}, còn lẻ {n} {MINUS} {full * g} = {rest}.",
            f"{p['grp_vi'][0].upper() + p['grp_vi'][1:]} cuối mới có {rest}, cần thêm {g} {MINUS} {rest} = {ans} {p['unit_vi']} cho đầy.",
            "Mẹo: tìm số tròn nhóm gần nhất lớn hơn số đang có.",
        ]
        mistakes = [rest, full, full + 1, g, ans + 1]
    else:
        raise BuildError(mode)
    opts, idx = numeric(ans, t, mistakes=mistakes)
    return make("arithmetic", vi, en, opts, idx, expl)


ARCHETYPES += [
    dict(fn=ta_pictograph, category="arithmetic", uses=[
        ("A", dict(mode="one", key=2, ask="Lan", unit_vi="quả táo", unit_en="apples", color="#e63946",
                   rows=[("Lan", "Lan", 8), ("Hưng", "Hung", 6), ("Quân", "Quan", 10)],
                   ctx_vi="Biểu đồ dưới đây cho biết số quả táo mỗi bạn hái được.",
                   ctx_en="The chart shows how many apples each child picked.")),
        ("B", dict(mode="diff", key=5, ask=("Lớp 2A", "Lớp 2C"), unit_vi="quyển sách", unit_en="books", color="#3a86ff",
                   rows=[("Lớp 2A", "class 2A", 35), ("Lớp 2B", "class 2B", 25), ("Lớp 2C", "class 2C", 15)],
                   ctx_vi="Trong tuần lễ đọc sách, ba lớp góp sách cho thư viện như biểu đồ.",
                   ctx_en="In reading week, three classes donated books as shown.")),
        ("B", dict(mode="total", key=3, unit_vi="con cá", unit_en="fish", color="#2a9d8f", group_vi="cả ba chú mèo",
                   rows=[("Mèo Mun", "Black Cat", 9), ("Mèo Mướp", "Tabby", 12), ("Mèo Vàng", "Ginger", 6)],
                   ctx_vi="Ba chú mèo đi câu cá, biểu đồ ghi lại số cá mỗi chú câu được.",
                   ctx_en="Three cats went fishing; the chart records their catches.")),
    ]),
    dict(fn=ta_ruler, category="measurement", uses=[
        ("A", dict(mode="one", L=12, objs=[(3, 10, "#ffbe0b", "chiếc bút chì")], who_vi="Bạn Hiền", who_en="Hien",
                   name_en="pencil")),
        ("B", dict(mode="compare", L=14, objs=[(1, 9, "#3a86ff", "chiếc bút sáp xanh"), (4, 14, "#ff70a6", "chiếc bút sáp hồng")],
                   who_vi="Bé Bông", who_en="Bong")),
    ]),
    dict(fn=ta_need_more, category="arithmetic", uses=[
        ("A", dict(mode="fill", have=23, size=10, groups=3, grp_vi="hộp", unit_vi="quả trứng",
                   vi="Bà có {n} quả trứng và muốn xếp đầy {m} hộp, mỗi hộp đựng {g} quả. Hỏi bà cần thêm bao nhiêu quả trứng nữa?",
                   en="Grandma has {n} eggs and wants to fill {m} boxes of {g}. How many more eggs does she need?")),
        ("B", dict(mode="next", have=38, size=6, grp_vi="trang", unit_vi="nhãn dán",
                   vi="Cúc có {n} nhãn dán. Bạn ấy dán vào album, mỗi trang dán đúng {g} nhãn, dán đầy trang này rồi mới sang trang sau. "
                      "Hỏi Cúc cần thêm ít nhất bao nhiêu nhãn dán nữa để trang cuối cùng cũng được dán đầy?",
                   en="Cuc has {n} stickers and fills album pages of {g}, one page at a time. "
                      "At least how many more stickers does she need so the last page is full too?")),
    ]),
]
