#!/usr/bin/env python3
"""Build the "AI generate" set: 15 exams x 24 questions (IKMC Pre-Ecolier, lớp 1-2).

Đề 1-10 are variants of question types found in the official 2014-2023 bank; repeated types
(same archetype more than twice, or the same wording with only the numbers changed) are
replaced by TIMO / HKIMO style archetypes from scripts/ai_v2/. Đề 11-15 come only from ai_v2.
Replaced questions get a new id (…-v2); the old ones are listed under "retired" and archived.
Answers are always computed by code from the same parameters that draw the figure,
and the build aborts if any option set is ambiguous (duplicate options, answer not
unique, puzzle with more than one solution).

Output:
  server/data/ai_exams.seed.json
  public/question-images/ai/e{N}/qNN.svg

Run: python3 scripts/build_ai_exams.py
"""
from __future__ import annotations

import hashlib
import itertools
import json
import math
import random
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
IMG_ROOT = ROOT / "public/question-images/ai"
OUT = ROOT / "server/data/ai_exams.seed.json"

LETTERS = "ABCDE"
DAYS = ["Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ Nhật"]
DAYS_EN = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
PALETTE = ["#e63946", "#3a86ff", "#2a9d8f", "#ffbe0b", "#fb8500", "#8338ec", "#ff70a6"]
INK = "#1f2937"
KIND_VI = {
    "circle": "hình tròn", "triangle": "hình tam giác", "square": "hình vuông",
    "star": "ngôi sao", "heart": "hình trái tim",
}
KIND_EN = {"circle": "circles", "triangle": "triangles", "square": "squares", "star": "stars", "heart": "hearts"}
KIND_NAME_VI = {
    "circle": "Hình tròn", "triangle": "Hình tam giác", "square": "Hình vuông",
    "star": "Ngôi sao", "heart": "Trái tim",
}


class BuildError(RuntimeError):
    pass


# ---------------------------------------------------------------- SVG helpers

def svg_doc(w: int, h: int, body: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        f'font-family="Arial, Helvetica, sans-serif"><rect width="{w}" height="{h}" fill="#ffffff"/>{body}</svg>'
    )


def text(x, y, s, size=18, anchor="middle", weight="bold", fill=INK):
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}" '
        f'font-weight="{weight}" fill="{fill}" dominant-baseline="middle">{s}</text>'
    )


def poly(points, fill, stroke=INK, width=2):
    pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
    return f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" stroke-linejoin="round"/>'


def shape(kind, cx, cy, r, fill, rot=0):
    if kind == "circle":
        return f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{fill}" stroke="{INK}" stroke-width="2"/>'
    if kind == "square":
        s = r * 1.55
        return (
            f'<rect x="{cx - s / 2:.1f}" y="{cy - s / 2:.1f}" width="{s:.1f}" height="{s:.1f}" fill="{fill}" '
            f'stroke="{INK}" stroke-width="2" transform="rotate({rot} {cx:.1f} {cy:.1f})"/>'
        )
    if kind == "triangle":
        pts = []
        for k in range(3):
            a = math.radians(rot - 90 + 120 * k)
            pts.append((cx + r * 1.1 * math.cos(a), cy + r * 1.1 * math.sin(a) + r * 0.15))
        return poly(pts, fill)
    if kind == "star":
        pts = []
        for k in range(10):
            rr = r * 1.15 if k % 2 == 0 else r * 0.48
            a = math.radians(rot - 90 + 36 * k)
            pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
        return poly(pts, fill)
    if kind == "heart":
        s = r
        d = (
            f"M {cx:.1f},{cy + 0.85 * s:.1f} "
            f"C {cx - 1.25 * s:.1f},{cy:.1f} {cx - 0.65 * s:.1f},{cy - 0.95 * s:.1f} {cx:.1f},{cy - 0.35 * s:.1f} "
            f"C {cx + 0.65 * s:.1f},{cy - 0.95 * s:.1f} {cx + 1.25 * s:.1f},{cy:.1f} {cx:.1f},{cy + 0.85 * s:.1f} Z"
        )
        return f'<path d="{d}" fill="{fill}" stroke="{INK}" stroke-width="2"/>'
    raise BuildError(f"unknown shape {kind}")


def label(x, y, letter):
    return text(x, y, f"({letter})", size=18)


def line(x1, y1, x2, y2, width=2, color=INK, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return (
        f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{color}" '
        f'stroke-width="{width}" stroke-linecap="round"{d}/>'
    )


def mini_shapes(kinds, x0, y0, w, h, rng, cols=3, r=11):
    """Lay out a list of shape kinds inside a box, in a jittered grid."""
    rows = math.ceil(len(kinds) / cols) or 1
    out = []
    order = list(kinds)
    for i, kind in enumerate(order):
        cx = x0 + (i % cols + 0.5) * w / cols + rng.uniform(-3, 3)
        cy = y0 + (i // cols + 0.5) * h / rows + rng.uniform(-3, 3)
        out.append(shape(kind, cx, cy, r, rng.choice(PALETTE), rot=rng.choice([0, 0, 180, 15, -15])))
    return "".join(out)


# ---------------------------------------------------------- option helpers

def numeric(ans, target, mistakes=(), lo=1, step=1, fmt=str):
    pool = []
    for m in mistakes:
        if m != ans and m >= lo and m not in pool:
            pool.append(m)
    d = 1
    while d < 80:
        for c in (ans - d * step, ans + d * step):
            if c >= lo and c != ans and c not in pool:
                pool.append(c)
        d += 1
    below = [c for c in pool if c < ans]
    above = [c for c in pool if c > ans]
    t = max(min(target, len(below)), 4 - len(above))
    chosen = below[:t] + above[: 4 - t]
    values = sorted(chosen + [ans])
    return [fmt(v) for v in values], values.index(ans)


def place(answer_text, others, target):
    others = [o for o in others if o != answer_text]
    seen = []
    for o in others:
        if o not in seen:
            seen.append(o)
    if len(seen) < 4:
        raise BuildError(f"not enough distractors for {answer_text}: {others}")
    opts = seen[:4]
    opts.insert(target, answer_text)
    return opts, target


def fmt_clock(minutes):
    minutes %= 24 * 60
    h = (minutes // 60) % 12
    h = 12 if h == 0 else h
    m = minutes % 60
    return f"{h} giờ" if m == 0 else f"{h} giờ {m} phút"


def fmt_clock_en(minutes):
    minutes %= 24 * 60
    h = (minutes // 60) % 12
    return f"{12 if h == 0 else h}:{minutes % 60:02d}"


def fmt_dur(minutes):
    h, m = divmod(minutes, 60)
    if h and m:
        return f"{h} giờ {m} phút"
    if h:
        return f"{h} giờ"
    return f"{m} phút"


def fmt_dur_en(minutes):
    h, m = divmod(minutes, 60)
    parts = []
    if h:
        parts.append(f"{h} hour" + ("s" if h > 1 else ""))
    if m:
        parts.append(f"{m} minutes")
    return " ".join(parts)


def ordinal_en(n):
    return f"{n}" + ("st" if n % 10 == 1 and n != 11 else "nd" if n % 10 == 2 and n != 12 else "rd" if n % 10 == 3 and n != 13 else "th")


def join_vi(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " và " + items[-1]


def make(topic, vi, en, options, answer, expl, svg=None):
    return {"topic": topic, "vi": vi, "en": en, "options": options, "answer": answer, "expl": expl, "svg": svg}


# =========================================================== Section A (3 đ)

def a_count_shapes(p, t):
    rng = random.Random(p["seed"])
    items = [k for k, n in p["counts"].items() for _ in range(n)]
    rng.shuffle(items)
    cols = 8
    rows = math.ceil(len(items) / cols)
    body = []
    per_row = [0] * rows
    for i, kind in enumerate(items):
        r_i = i // cols
        if kind == p["kind"]:
            per_row[r_i] += 1
        cx = 45 + (i % cols) * 72 + rng.uniform(-8, 8)
        cy = 50 + r_i * 82 + rng.uniform(-8, 8)
        size = rng.uniform(17, 25)
        body.append(shape(kind, cx, cy, size, rng.choice(PALETTE), rot=rng.choice([0, 180, 25, -30, 90])))
    ans = p["counts"][p["kind"]]
    others = [v for k, v in p["counts"].items() if k != p["kind"]]
    opts, idx = numeric(ans, t, mistakes=[ans - 1, ans + 1, *others, len(items)])
    kv = KIND_VI[p["kind"]]
    row_txt = ", ".join(f"hàng {i + 1} có {c}" for i, c in enumerate(per_row))
    expl = [
        f"Đếm {kv} theo từng hàng để không bỏ sót: {row_txt}.",
        f"Cộng lại: {' + '.join(str(c) for c in per_row)} = {ans}.",
        f"Mẹo: {kv} dù bị xoay nghiêng hay lộn ngược vẫn là {kv}.",
    ]
    return make(
        "spatial", f"Trong hình có bao nhiêu {kv}?", f"How many {KIND_EN[p['kind']]} are in the picture?",
        opts, idx, expl, svg_doc(600, rows * 82 + 20, "".join(body)),
    )


DOT_POS = {
    1: [(-15, 4)], 2: [(-17, 0), (17, 0)], 3: [(-17, -6), (17, -6), (-14, 18)],
    4: [(-17, -6), (17, -6), (-15, 16), (15, 16)],
    5: [(-17, -8), (17, -8), (-24, 9), (24, 9), (-12, 23)],
    6: [(-17, -8), (17, -8), (-24, 9), (24, 9), (-13, 23), (13, 23)],
}


def ladybug(cx, cy, dots):
    out = [
        f'<ellipse cx="{cx}" cy="{cy}" rx="38" ry="32" fill="#e63946" stroke="{INK}" stroke-width="2"/>',
        f'<circle cx="{cx}" cy="{cy - 30}" r="14" fill="{INK}"/>',
        line(cx, cy - 18, cx, cy + 32, width=2),
    ]
    for dx, dy in DOT_POS[dots]:
        out.append(f'<circle cx="{cx + dx}" cy="{cy + dy}" r="5" fill="{INK}"/>')
    return "".join(out)


def a_dots(p, t):
    dots = p["dots"]
    n = len(dots)
    gap = 600 / n
    body = "".join(ladybug(gap * (i + 0.5), 75, d) for i, d in enumerate(dots))
    ans = sum(dots)
    opts, idx = numeric(ans, t, mistakes=[ans - 1, ans + 1, ans - dots[-1], ans + 2])
    expl = [
        "Đếm số chấm trên từng chú bọ rùa: " + ", ".join(str(d) for d in dots) + ".",
        f"Cộng lại: {' + '.join(str(d) for d in dots)} = {ans}.",
        "Mẹo: ghép các số thành cặp tròn chục (ví dụ 4 + 6 = 10) để cộng nhanh và ít nhầm.",
    ]
    return make(
        "arithmetic",
        f"Có {n} chú bọ rùa đậu trên lá. Tổng cộng các chú bọ rùa có bao nhiêu chấm?",
        f"There are {n} ladybirds on a leaf. How many dots do they have altogether?",
        opts, idx, expl, svg_doc(600, 130, body),
    )


def a_ladybug_fly(p, t):
    dots = list(p["others"])
    dots.insert(t, p["flyer"])
    if dots.count(p["flyer"]) != 1:
        raise BuildError("ladybug_fly: flyer value must be unique")
    total = sum(dots)
    remain = total - p["flyer"]
    body = []
    for i, d in enumerate(dots):
        cx = 60 + i * 120
        body.append(ladybug(cx, 70, d))
        body.append(label(cx, 128, LETTERS[i]))
    opts = [f"Bọ rùa {LETTERS[i]}" for i in range(5)]
    expl = [
        "Tổng số chấm của cả 5 chú: " + " + ".join(str(d) for d in dots) + f" = {total}.",
        f"Muốn còn lại {remain} chấm thì chú bay đi phải có {total} − {remain} = {p['flyer']} chấm.",
        f"Chỉ có bọ rùa {LETTERS[t]} có {p['flyer']} chấm.",
    ]
    return make(
        "arithmetic",
        f"Bọ rùa nào phải bay đi để những chú còn lại có tổng cộng {remain} chấm?",
        f"Which ladybird must fly away so that the others have {remain} dots altogether?",
        opts, t, expl, svg_doc(600, 145, "".join(body)),
    )


def a_day(p, t):
    d = p["day"]
    mode = p["mode"]
    if mode == "yesterday->tomorrow":
        ans = (d + 2) % 7
        vi = f"Hôm qua là {DAYS[d]}. Hỏi ngày mai là thứ mấy?"
        en = f"Yesterday was {DAYS_EN[d]}. What day will it be tomorrow?"
        expl = [
            f"Hôm qua là {DAYS[d]} nên hôm nay là {DAYS[(d + 1) % 7]}.",
            f"Ngày mai là ngày sau hôm nay: {DAYS[ans]}.",
            "Mẹo: vẽ một hàng các ngày trong tuần rồi đánh dấu hôm qua – hôm nay – ngày mai.",
        ]
    elif mode == "daybefore->dayafter":
        ans = (d + 4) % 7
        vi = f"Hôm kia là {DAYS[d]}. Hỏi ngày kia là thứ mấy?"
        en = f"The day before yesterday was {DAYS_EN[d]}. What day will it be the day after tomorrow?"
        expl = [
            f"Hôm kia là 2 ngày trước hôm nay, nên hôm nay là {DAYS[(d + 2) % 7]}.",
            f"Ngày kia là 2 ngày sau hôm nay: {DAYS[ans]}.",
            "Mẹo: từ hôm kia đến ngày kia cách nhau 4 ngày.",
        ]
    else:  # tomorrow->yesterday
        ans = (d - 2) % 7
        vi = f"Ngày mai là {DAYS[d]}. Hỏi hôm qua là thứ mấy?"
        en = f"Tomorrow will be {DAYS_EN[d]}. What day was it yesterday?"
        expl = [
            f"Ngày mai là {DAYS[d]} nên hôm nay là {DAYS[(d - 1) % 7]}.",
            f"Hôm qua là ngày trước hôm nay: {DAYS[ans]}.",
        ]
    others = [DAYS[(ans + k) % 7] for k in (-1, 1, 2, -2, 3)]
    opts, idx = place(DAYS[ans], others, t)
    return make("measurement", vi, en, opts, idx, expl)


def a_queue(p, t):
    n, a, b, x, y = p["n"], p["a"], p["b"], p["x"], p["y"]
    pos_y = n - b + 1
    if pos_y <= a:
        raise BuildError("queue: Y must stand behind X")
    ans = pos_y - a - 1
    opts, idx = numeric(ans, t, mistakes=[ans + 1, ans + 2, ans - 1, pos_y - a + 1], lo=0)
    expl = [
        f"Hàng có {n} bạn. {y} đứng thứ {b} tính từ cuối, nên tính từ đầu hàng {y} đứng thứ {n} − {b} + 1 = {pos_y}.",
        f"{x} đứng thứ {a}. Các bạn đứng giữa ở các vị trí từ {a + 1} đến {pos_y - 1}.",
        f"Số bạn đứng giữa: {pos_y - 1} − {a} = {ans} bạn.",
        "Mẹo: vẽ một hàng chấm tròn và đánh số để dễ đếm.",
    ]
    return make(
        "logic",
        f"Có {n} bạn nhỏ xếp thành một hàng. {x} đứng thứ {a} tính từ đầu hàng, {y} đứng thứ {b} tính từ cuối hàng. "
        f"Có bao nhiêu bạn đứng giữa {x} và {y}?",
        f"{n} children stand in a line. {x} is {ordinal_en(a)} from the front and {y} is {ordinal_en(b)} from the back. "
        f"How many children stand between {x} and {y}?",
        opts, idx, expl,
    )


def a_cake(p, t):
    big, small = p["big"], p["small"]
    rng = random.Random(p["seed"])
    candles = ["big"] * big + ["small"] * small
    rng.shuffle(candles)
    body = [
        '<rect x="110" y="140" width="380" height="90" rx="14" fill="#ffb3c6" stroke="#1f2937" stroke-width="2"/>',
        '<rect x="110" y="140" width="380" height="24" rx="10" fill="#ffffff" stroke="#1f2937" stroke-width="2"/>',
        '<rect x="90" y="228" width="420" height="14" rx="6" fill="#d4a373" stroke="#1f2937" stroke-width="2"/>',
    ]
    gap = 360 / len(candles)
    for i, c in enumerate(candles):
        x = 120 + gap * (i + 0.5)
        if c == "big":
            body.append(f'<rect x="{x - 7:.1f}" y="70" width="14" height="72" fill="#e63946" stroke="{INK}" stroke-width="2"/>')
            body.append(f'<path d="M {x:.1f} 50 Q {x + 9:.1f} 62 {x:.1f} 70 Q {x - 9:.1f} 62 {x:.1f} 50 Z" fill="#ffbe0b"/>')
        else:
            body.append(f'<rect x="{x - 4:.1f}" y="112" width="8" height="30" fill="#3a86ff" stroke="{INK}" stroke-width="2"/>')
            body.append(f'<path d="M {x:.1f} 96 Q {x + 6:.1f} 105 {x:.1f} 112 Q {x - 6:.1f} 105 {x:.1f} 96 Z" fill="#ffbe0b"/>')
    ans = 10 * big + small
    opts, idx = numeric(ans, t, mistakes=[10 * small + big, ans + 10, ans - 10, ans + 1, ans - 1])
    who_vi, who_en = p["who"]
    expl = [
        f"Có {big} cây nến to (mỗi cây 10 tuổi) → {big} × 10 = {10 * big} tuổi.",
        f"Có {small} cây nến nhỏ (mỗi cây 1 tuổi) → {small} tuổi.",
        f"{who_vi.capitalize()} có {10 * big} + {small} = {ans} tuổi.",
        "Chú ý: đếm riêng nến to và nến nhỏ, đừng đảo hàng chục với hàng đơn vị.",
    ]
    return make(
        "measurement",
        f"Đây là bánh sinh nhật của {who_vi}. Mỗi cây nến to là 10 tuổi, mỗi cây nến nhỏ là 1 tuổi. {who_vi.capitalize()} bao nhiêu tuổi?",
        f"This is {who_en}'s birthday cake. A big candle stands for 10 years and a small one for 1 year. How old is {who_en}?",
        opts, idx, expl, svg_doc(600, 250, "".join(body)),
    )


def a_pattern(p, t):
    unit, shown, k = p["unit"], p["shown"], p["k"]
    L = len(unit)
    seq = [unit[i % L] for i in range(shown)]
    body = []
    step = 560 / (shown + 1)
    for i, kind in enumerate(seq):
        cx = 30 + step * (i + 0.5)
        body.append(shape(kind, cx, 55, 20, PALETTE[unit.index(kind) % len(PALETTE)]))
        body.append(text(cx, 100, str(i + 1), size=14, weight="normal"))
    body.append(text(30 + step * (shown + 0.5), 55, "...", size=26))
    ans_kind = unit[(k - 1) % L]
    q, r = divmod(k, L)
    names = [KIND_NAME_VI[x] for x in ["circle", "triangle", "square", "star", "heart"]]
    opts, idx = place(KIND_NAME_VI[ans_kind], names, t)
    group = ", ".join(KIND_VI[u] for u in unit)
    if r == 0:
        step_txt = f"{k} = {L} × {q}, nên hình thứ {k} là hình cuối cùng của một nhóm: {KIND_VI[ans_kind]}."
    else:
        step_txt = f"{k} = {L} × {q} + {r}, nên hình thứ {k} giống hình thứ {r} trong nhóm: {KIND_VI[ans_kind]}."
    expl = [
        f"Nhóm hình lặp lại gồm {L} hình: {group}.",
        step_txt,
        "Mẹo: tìm nhóm lặp lại trước, rồi chia vị trí cần tìm cho số hình trong nhóm.",
    ]
    return make(
        "logic",
        f"Bạn Na xếp các hình theo một quy luật lặp lại như hình vẽ. Hình thứ {k} là hình gì?",
        f"Na arranges shapes in a repeating pattern as shown. What is the {ordinal_en(k)} shape?",
        opts, idx, expl, svg_doc(600, 120, "".join(body)),
    )


def a_grid_missing(p, t):
    n, missing = p["n"], set(p["missing"])
    cell = 46
    x0 = (600 - n * cell) / 2
    body = []
    present_rows = []
    for r in range(n):
        cnt = 0
        for c in range(n):
            if (r, c) in missing:
                body.append(
                    f'<rect x="{x0 + c * cell + 3:.1f}" y="{18 + r * cell}" width="{cell - 6}" height="{cell - 6}" '
                    f'fill="#f1f5f9" stroke="#94a3b8" stroke-width="1.5" stroke-dasharray="5 4"/>'
                )
                continue
            cnt += 1
            body.append(
                f'<rect x="{x0 + c * cell:.1f}" y="{15 + r * cell}" width="{cell}" height="{cell}" '
                f'fill="#bde0fe" stroke="{INK}" stroke-width="2"/>'
            )
        present_rows.append(cnt)
    ans = len(missing)
    total = n * n
    opts, idx = numeric(ans, t, mistakes=[ans - 1, ans + 1, ans + 2, total - ans])
    expl = [
        f"Hình vuông lớn có {n} hàng, mỗi hàng {n} ô, tất cả {n} × {n} = {total} ô.",
        "Đếm số ô còn lại theo từng hàng: " + " + ".join(str(c) for c in present_rows) + f" = {total - ans} ô.",
        f"Số ô bị mất: {total} − {total - ans} = {ans} ô.",
    ]
    return make(
        "spatial",
        f"Một hình vuông lớn được ghép từ {total} ô vuông nhỏ ({n} hàng, mỗi hàng {n} ô). Một số ô đã bị rơi mất, để lại các chỗ trống (ô viền nét đứt). Có bao nhiêu ô bị mất?",
        f"A big square was made of {total} small squares ({n} rows of {n}). Some squares fell out. How many squares are missing?",
        opts, idx, expl, svg_doc(600, n * cell + 30, "".join(body)),
    )


def a_equalize(p, t):
    x, y, a, b, item_vi, item_en = p["x"], p["y"], p["a"], p["b"], p["item_vi"], p["item_en"]
    if (y - x) % 2:
        raise BuildError("equalize needs even difference")
    ans = (y - x) // 2
    each = (x + y) // 2
    opts, idx = numeric(ans, t, mistakes=[y - x, ans + 1, ans - 1, each])
    expl = [
        f"Hai bạn có tất cả {x} + {y} = {x + y} {item_vi}.",
        f"Chia đều thì mỗi bạn có {x + y} : 2 = {each} {item_vi}.",
        f"{b} có {y}, cần đưa cho {a}: {y} − {each} = {ans} {item_vi}.",
        f"Chú ý: không phải {y} − {x} = {y - x}, vì khi {b} đưa đi thì {b} cũng bị bớt.",
    ]
    return make(
        "arithmetic",
        f"{a} có {x} {item_vi}, {b} có {y} {item_vi}. {b} cần cho {a} bao nhiêu {item_vi} để hai bạn có số {item_vi} bằng nhau?",
        f"{a} has {x} {item_en} and {b} has {y}. How many {item_en} must {b} give {a} so they have the same number?",
        opts, idx, expl,
    )


def a_midpoint(p, t):
    a, b = p["a"], p["b"]
    if (a + b) % 2:
        raise BuildError("midpoint must be whole")
    ans = (a + b) // 2
    half = (b - a) // 2
    opts, idx = numeric(ans, t, mistakes=[b - a, half, ans + 1, ans - 1, ans + 2])
    expl = [
        f"Khoảng cách từ {a} đến {b} là {b} − {a} = {b - a}.",
        f"Số chính giữa cách mỗi đầu một nửa khoảng đó: {b - a} : 2 = {half}.",
        f"Số cần tìm: {a} + {half} = {ans} (kiểm tra: {ans} + {half} = {b}).",
    ]
    return make(
        "arithmetic",
        f"Số nào nằm chính giữa hai số {a} và {b} trên tia số?",
        f"Which number is exactly halfway between {a} and {b}?",
        opts, idx, expl,
    )


def a_largest_below(p, t):
    n, exprs = p["n"], p["exprs"]
    vals = {e: eval(e.replace("−", "-")) for e in exprs}
    below = [e for e in exprs if vals[e] < n]
    best = max(vals[e] for e in below)
    winners = [e for e in below if vals[e] == best]
    if len(winners) != 1:
        raise BuildError("largest_below not unique")
    ans_e = winners[0]
    opts, idx = place(ans_e, [e for e in exprs if e != ans_e], t)
    calc = "; ".join(f"{e} = {vals[e]}" for e in opts)
    expl = [
        f"Tính từng phép: {calc}.",
        f"Loại các kết quả không nhỏ hơn {n}.",
        f"Trong các kết quả còn lại, lớn nhất là {best} (phép tính {ans_e}).",
    ]
    return make(
        "arithmetic",
        f"Phép tính nào cho kết quả lớn nhất nhưng vẫn nhỏ hơn {n}?",
        f"Which calculation gives the largest result that is still smaller than {n}?",
        opts, idx, expl,
    )


def clock_svg(minutes):
    cx, cy, R = 300, 120, 100
    out = [f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="#fffbea" stroke="{INK}" stroke-width="4"/>']
    for k in range(60):
        a = math.radians(k * 6 - 90)
        r1 = R - (12 if k % 5 == 0 else 6)
        out.append(line(cx + r1 * math.cos(a), cy + r1 * math.sin(a), cx + (R - 2) * math.cos(a), cy + (R - 2) * math.sin(a),
                        width=3 if k % 5 == 0 else 1))
    for h in range(1, 13):
        a = math.radians(h * 30 - 90)
        out.append(text(cx + (R - 26) * math.cos(a), cy + (R - 26) * math.sin(a), str(h), size=18))
    h = (minutes // 60) % 12
    m = minutes % 60
    ah = math.radians((h + m / 60) * 30 - 90)
    am = math.radians(m * 6 - 90)
    out.append(line(cx, cy, cx + 44 * math.cos(ah), cy + 44 * math.sin(ah), width=7))
    out.append(line(cx, cy, cx + 64 * math.cos(am), cy + 64 * math.sin(am), width=4, color="#e63946"))
    out.append(f'<circle cx="{cx}" cy="{cy}" r="6" fill="{INK}"/>')
    return svg_doc(600, 240, "".join(out))


def a_clock(p, t):
    start = p["h"] * 60 + p["m"]
    add = p["add"]
    ans = start + add
    opts, idx = numeric(ans, t, mistakes=[start, ans + 30, ans - 30, ans + 60, ans - 60], step=30, lo=0, fmt=fmt_clock)
    expl = [
        f"Kim ngắn chỉ giờ, kim dài (màu đỏ) chỉ phút: đồng hồ đang chỉ {fmt_clock(start)}.",
        f"Thêm {fmt_dur(add)}: {fmt_clock(start)} + {fmt_dur(add)} = {fmt_clock(ans)}.",
        "Mẹo: kim dài chỉ số 6 là 30 phút (rưỡi), chỉ số 12 là giờ đúng.",
    ]
    return make(
        "measurement",
        f"Đồng hồ chỉ giờ như hình. Sau {fmt_dur(add)} nữa thì đồng hồ chỉ mấy giờ?",
        f"The clock shows the time. What time will it be {fmt_dur_en(add)} later?",
        opts, idx, expl, clock_svg(start),
    )


def boxes_svg(contents, rng, title_letters=True):
    body = []
    for i, kinds in enumerate(contents):
        x = 10 + i * 118
        body.append(f'<rect x="{x}" y="10" width="106" height="120" rx="12" fill="#f8fafc" stroke="{INK}" stroke-width="2"/>')
        crowded = len(kinds) > 9
        body.append(mini_shapes(kinds, x + 4, 14, 98, 112, rng, cols=4 if crowded else 3, r=9 if crowded else 11))
        if title_letters:
            body.append(label(x + 53, 150, LETTERS[i]))
    return svg_doc(600, 165, "".join(body))


def a_most_shape(p, t):
    rng = random.Random(p["seed"])
    counts = list(p["others"])
    counts.insert(t, p["max"])
    if sorted(counts)[-2] >= p["max"]:
        raise BuildError("most_shape max not unique")
    fillers = [k for k in ["circle", "triangle", "square", "star", "heart"] if k != p["kind"]]
    contents = []
    for c in counts:
        extra = rng.randint(1, max(1, 9 - c))
        kinds = [p["kind"]] * c + [rng.choice(fillers) for _ in range(extra)]
        rng.shuffle(kinds)
        if kinds.count(p["kind"]) != c:
            raise BuildError("most_shape drawn count mismatch")
        contents.append(kinds)
    opts = [f"Hộp {LETTERS[i]}" for i in range(5)]
    kv = KIND_VI[p["kind"]]
    expl = [
        "Đếm " + kv + " trong từng hộp: " + ", ".join(f"hộp {LETTERS[i]} có {c}" for i, c in enumerate(counts)) + ".",
        f"Hộp {LETTERS[t]} có nhiều {kv} nhất ({p['max']}).",
        "Mẹo: chỉ đếm đúng loại hình được hỏi, bỏ qua các hình khác.",
    ]
    return make(
        "spatial", f"Hộp nào có nhiều {kv} nhất?", f"Which box has the most {KIND_EN[p['kind']]}?",
        opts, t, expl, boxes_svg(contents, rng),
    )


def a_attr(p, t):
    rng = random.Random(p["seed"])
    cards = list(p["others"])
    cards.insert(t, p["target"])
    ok = [i for i, card in enumerate(cards) if p["rule"](*card)]
    if ok != [t]:
        raise BuildError(f"attr rule not unique: {ok}")
    contents = []
    for c, tr, sq in cards:
        kinds = ["circle"] * c + ["triangle"] * tr + ["square"] * sq
        rng.shuffle(kinds)
        contents.append(kinds)
    opts = [f"{p['noun']} {LETTERS[i]}" for i in range(5)]
    checks = []
    for i, (c, tr, sq) in enumerate(cards):
        checks.append(f"{LETTERS[i]}: {c} tròn, {tr} tam giác, {sq} vuông")
    expl = [
        "Đếm từng loại hình: " + "; ".join(checks) + ".",
        p["why"],
        f"Chỉ có {p['noun'].lower()} {LETTERS[t]} đúng cả hai điều kiện.",
    ]
    return make("logic", p["vi"], p["en"], opts, t, expl, boxes_svg(contents, rng))


def a_stairs(p, t):
    S, a, b = p["S"], p["a"], p["b"]
    if S % (a + b):
        raise BuildError("stairs must meet exactly")
    turns = S // (a + b)
    ans = a * turns
    w = 520 / (S + 1)
    body = []
    for s in range(S + 1):
        x = 40 + s * w
        y = 210 - s * 15
        body.append(f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{230 - y}" fill="#e9edc9" stroke="{INK}" stroke-width="1.5"/>')
        body.append(text(x + w / 2, y + 12, str(s), size=13))
    body.append(text(40 + w / 2, 182, "K", size=22, fill="#fb8500"))
    body.append(text(40 + S * w + w / 2, 210 - S * 15 - 22, "T", size=22, fill="#3a86ff"))
    rows = []
    for k in range(1, turns + 1):
        rows.append(f"lượt {k}: chuột túi ở bậc {a * k}, thỏ ở bậc {S - b * k}")
    opts, idx = numeric(ans, t, mistakes=[S // 2, ans + a, ans - b, S - ans], lo=0)
    expl = [
        f"Mỗi lượt hai bạn lại gần nhau thêm {a} + {b} = {a + b} bậc.",
        "Theo dõi từng lượt: " + "; ".join(rows) + ".",
        f"Sau {turns} lượt cả hai cùng ở bậc {ans}.",
    ]
    return make(
        "measurement",
        f"Cầu thang có các bậc được đánh số từ 0 đến {S}. Chuột túi (K) đứng ở bậc 0, thỏ (T) đứng ở bậc {S}. "
        f"Mỗi lượt, chuột túi đi lên {a} bậc và cùng lúc thỏ đi xuống {b} bậc. Hai bạn gặp nhau ở bậc nào?",
        f"Stairs are numbered 0 to {S}. The kangaroo (K) is on step 0 and the rabbit (T) on step {S}. "
        f"Each turn the kangaroo goes up {a} steps while the rabbit goes down {b}. On which step do they meet?",
        opts, idx, expl, svg_doc(600, 240, "".join(body)),
    )


def a_weight(p, t):
    total, mother, an_vi, an_en = p["total"], p["mother"], p["animal_vi"], p["animal_en"]
    ans = total - mother
    opts, idx = numeric(ans, t, mistakes=[total + mother, mother - ans, ans + 1, ans - 1, ans + 10],
                        fmt=lambda v: f"{v} kg")
    expl = [
        f"Cả hai cùng nặng {total} kg, riêng {an_vi} mẹ nặng {mother} kg.",
        f"{an_vi.capitalize()} con nặng: {total} − {mother} = {ans} kg.",
        f"Kiểm tra: {mother} + {ans} = {total} kg.",
    ]
    return make(
        "measurement",
        f"{an_vi.capitalize()} mẹ và {an_vi} con cùng nặng {total} kg. Riêng {an_vi} mẹ nặng {mother} kg. {an_vi.capitalize()} con nặng bao nhiêu ki-lô-gam?",
        f"A mother {an_en} and her baby weigh {total} kg together. The mother weighs {mother} kg. How much does the baby weigh?",
        opts, idx, expl,
    )


def a_ages(p, t):
    a, diff, name = p["a"], p["diff"], p["name"]
    ans = 2 * a + diff
    opts, idx = numeric(ans, t, mistakes=[a + diff, 2 * a, ans + diff, ans - 1, ans + 1])
    expl = [
        f"{name} {a} tuổi, anh trai hơn {diff} tuổi nên anh {a} + {diff} = {a + diff} tuổi.",
        f"Tổng số tuổi hai anh em: {a} + {a + diff} = {ans} tuổi.",
        f"Chú ý: {a + diff} là tuổi của anh, chưa phải tổng.",
    ]
    return make(
        "measurement",
        f"{name} năm nay {a} tuổi. Anh trai của {name} hơn {name} {diff} tuổi. Tổng số tuổi của hai anh em là bao nhiêu?",
        f"{name} is {a} years old. Her brother is {diff} years older. What is the sum of their ages?",
        opts, idx, expl,
    )


# =========================================================== Section B (4 đ)

def balance_svg(scales):
    """scales: list of (left_kinds, right_kinds_or_'?')."""
    body = []
    n = len(scales)
    width = 600 / n
    colors = {"circle": "#e63946", "square": "#3a86ff", "triangle": "#2a9d8f"}
    for i, (left, right) in enumerate(scales):
        cx = width * (i + 0.5)
        beam_y, pan_y, base_y = 70, 150, 215
        body.append(poly([(cx, beam_y), (cx - 20, base_y), (cx + 20, base_y)], "#adb5bd"))
        body.append(line(cx - 62, beam_y, cx + 62, beam_y, width=5))
        for side, items in ((-1, left), (1, right)):
            px = cx + side * 62
            body.append(line(px, beam_y, px - 26, pan_y, width=1.5))
            body.append(line(px, beam_y, px + 26, pan_y, width=1.5))
            body.append(line(px - 30, pan_y, px + 30, pan_y, width=4))
            if items == "?":
                body.append(text(px, pan_y - 20, "?", size=32, fill="#e63946"))
                continue
            for j, kind in enumerate(items):
                col, row = j % 3, j // 3
                per_row = min(3, len(items) - row * 3)
                ix = px + (col - (per_row - 1) / 2) * 19
                iy = pan_y - 11 - row * 20
                body.append(shape(kind, ix, iy, 8.5, colors[kind]))
        body.append(text(cx, 232, f"Cân {i + 1}", size=15, weight="normal"))
    return svg_doc(600, 245, "".join(body))


def b_balance(p, t):
    k1, k2, e = p["k1"], p["k2"], p["e"]
    ans = k1 * k2 + e
    scales = [(["square"], ["circle"] * k1), (["triangle"], ["square"] * k2 + ["circle"] * e), (["triangle"], "?")]
    extra_vi = f" và {e} hình tròn" if e else ""
    opts, idx = numeric(ans, t, mistakes=[k1 + k2 + e, k1 * k2, k2 + e, ans + 1, ans - 1])
    expl = [
        f"Cân 1: 1 hình vuông nặng bằng {k1} hình tròn.",
        f"Cân 2: 1 hình tam giác nặng bằng {k2} hình vuông{extra_vi}.",
        f"Đổi mỗi hình vuông thành {k1} hình tròn: {k2} hình vuông = {k2} × {k1} = {k1 * k2} hình tròn.",
        f"Vậy 1 hình tam giác nặng bằng {k1 * k2}" + (f" + {e} = {ans}" if e else "") + " hình tròn.",
        "Mẹo: thay dần các hình nặng hơn bằng các hình nhỏ nhất.",
    ]
    return make(
        "measurement",
        "Cân 1 và cân 2 đang thăng bằng. Cần đặt bao nhiêu hình tròn lên đĩa bên phải để cân 3 cũng thăng bằng?",
        "Scales 1 and 2 are balanced. How many circles must go on the right pan so that scale 3 balances too?",
        opts, idx, expl, balance_svg(scales),
    )


def equation_svg(lines_tokens):
    body = []
    colors = {"square": "#3a86ff", "triangle": "#2a9d8f", "circle": "#e63946", "star": "#ffbe0b", "heart": "#ff70a6"}
    for li, tokens in enumerate(lines_tokens):
        x = 150
        y = 40 + li * 62
        for tok in tokens:
            if tok in colors:
                body.append(shape(tok, x, y, 17, colors[tok]))
            else:
                body.append(text(x, y + 2, tok, size=28, fill="#e63946" if tok == "?" else INK))
            x += 50
    return svg_doc(600, 40 + 62 * len(lines_tokens) - 10, "".join(body))


def b_symbols(p, t):
    mode = p["mode"]
    if mode == "two":
        s1, n1, s2, n2, ask = p["s1"], p["n1"], p["s2"], p["n2"], p["ask"]
        v = {s1: p["v1"], s2: p["v2"]}
        lines = [
            sum(([s1, "+"] for _ in range(n1)), [])[:-1] + ["=", str(n1 * v[s1])],
            sum(([s2, "+"] for _ in range(n2)), [])[:-1] + ["=", str(n2 * v[s2])],
            sum(([s, "+"] for s in ask), [])[:-1] + ["=", "?"],
        ]
        ans = sum(v[s] for s in ask)
        expl = [
            f"{n1} {KIND_VI[s1]} bằng {n1 * v[s1]}, nên 1 {KIND_VI[s1]} = {n1 * v[s1]} : {n1} = {v[s1]}.",
            f"{n2} {KIND_VI[s2]} bằng {n2 * v[s2]}, nên 1 {KIND_VI[s2]} = {n2 * v[s2]} : {n2} = {v[s2]}.",
            "Thay vào dòng cuối: " + " + ".join(str(v[s]) for s in ask) + f" = {ans}.",
        ]
    else:  # chain: n1*s1 = A ; s1 + s2 = B ; ask
        s1, n1, s2, ask = p["s1"], p["n1"], p["s2"], p["ask"]
        v1, v2 = p["v1"], p["v2"]
        v = {s1: v1, s2: v2}
        lines = [
            sum(([s1, "+"] for _ in range(n1)), [])[:-1] + ["=", str(n1 * v1)],
            [s1, "+", s2, "=", str(v1 + v2)],
            sum(([s, "+"] for s in ask), [])[:-1] + ["=", "?"],
        ]
        ans = sum(v[s] for s in ask)
        expl = [
            f"Dòng 1: {n1} {KIND_VI[s1]} = {n1 * v1}, nên 1 {KIND_VI[s1]} = {v1}.",
            f"Dòng 2: {v1} + {KIND_VI[s2]} = {v1 + v2}, nên {KIND_VI[s2]} = {v1 + v2} − {v1} = {v2}.",
            "Dòng 3: " + " + ".join(str(v[s]) for s in ask) + f" = {ans}.",
        ]
    opts, idx = numeric(ans, t, mistakes=[ans + 1, ans - 1, ans + 2, ans - 2])
    return make(
        "logic",
        "Mỗi hình tượng trưng cho một số; các hình giống nhau là cùng một số. Số nào thay cho dấu “?”?",
        "Each shape stands for a number; equal shapes are equal numbers. Which number replaces the “?”?",
        opts, idx, expl, equation_svg(lines),
    )


def b_pizza(p, t):
    pizzas, slices, people, each = p["pizzas"], p["slices"], p["people"], p["each"]
    total = pizzas * slices
    ans = total - people * each
    if ans <= 0:
        raise BuildError("pizza leftover must be positive")
    opts, idx = numeric(ans, t, mistakes=[total - people, ans + each, ans - 1, ans + 1], lo=1)
    expl = [
        f"Số miếng bánh: {pizzas} × {slices} = {total} miếng.",
        f"{people} bạn, mỗi bạn ăn {each} miếng: {people} × {each} = {people * each} miếng.",
        f"Còn lại: {total} − {people * each} = {ans} miếng.",
    ]
    return make(
        "arithmetic",
        f"Mẹ nướng {pizzas} chiếc bánh pizza, mỗi chiếc cắt thành {slices} miếng bằng nhau. "
        f"Có {people} bạn nhỏ, mỗi bạn ăn {each} miếng. Hỏi còn lại bao nhiêu miếng bánh?",
        f"Mum bakes {pizzas} pizzas, each cut into {slices} equal slices. {people} children each eat {each} slices. How many slices are left?",
        opts, idx, expl,
    )


def b_digits(p, t):
    lo, hi, digits = p["lo"], p["hi"], p["digits"]
    nums = [n for n in range(lo, hi + 1) if set(str(n)) <= set(map(str, digits))]
    ans = len(nums)
    opts, idx = numeric(ans, t, mistakes=[ans - 1, ans + 1, ans + 2, len(digits) ** 2])
    dg = ", ".join(map(str, digits))
    expl = [
        f"Liệt kê các số từ {lo} đến {hi} chỉ dùng chữ số {dg}: " + ", ".join(map(str, nums)) + ".",
        f"Đếm được {ans} số.",
        "Mẹo: liệt kê theo hàng chục (chục 1, chục 2, ...) để không bỏ sót.",
    ]
    return make(
        "arithmetic",
        f"Có bao nhiêu số từ {lo} đến {hi} chỉ được viết bằng các chữ số {dg}? (Mỗi chữ số có thể dùng nhiều lần.)",
        f"How many numbers from {lo} to {hi} are written using only the digits {dg}? (Digits may repeat.)",
        opts, idx, expl,
    )


def grid_svg(rows, cols, colored=(), cell=44, col_labels=False, row_labels=False, painted_rows=(), painted_cols=()):
    w = cols * cell
    x0 = (600 - w) / 2
    y0 = 30 if col_labels else 12
    body = []
    for r in range(rows):
        for c in range(cols):
            fill = "#ffffff"
            if (r, c) in colored:
                fill = "#8338ec"
            body.append(
                f'<rect x="{x0 + c * cell:.1f}" y="{y0 + r * cell}" width="{cell}" height="{cell}" fill="{fill}" '
                f'stroke="{INK}" stroke-width="2"/>'
            )
    if col_labels:
        for c in range(cols):
            body.append(text(x0 + c * cell + cell / 2, 14, "ABCDEFGH"[c], size=18))
    if row_labels:
        for r in range(rows):
            body.append(text(x0 - 16, y0 + r * cell + cell / 2, str(r + 1), size=18))
    return svg_doc(600, y0 + rows * cell + 14, "".join(body))


def b_half_grid(p, t):
    rows, cols, colored = p["rows"], p["cols"], set(p["colored"])
    total = rows * cols
    ans = total // 2 - len(colored)
    if ans <= 0 or total % 2:
        raise BuildError("half_grid invalid")
    opts, idx = numeric(ans, t, mistakes=[total // 2, total - len(colored), ans + 1, ans - 1])
    expl = [
        f"Hình có {rows} × {cols} = {total} ô, một nửa là {total} : 2 = {total // 2} ô.",
        f"Đã tô màu {len(colored)} ô.",
        f"Cần tô thêm: {total // 2} − {len(colored)} = {ans} ô.",
    ]
    return make(
        "spatial",
        f"Hình có {total} ô vuông. Bạn Mai đã tô màu một số ô. Cần tô thêm bao nhiêu ô nữa để đúng một nửa số ô được tô màu?",
        f"The picture has {total} squares. Mai has coloured some of them. How many more must she colour so that exactly half are coloured?",
        opts, idx, expl, grid_svg(rows, cols, colored),
    )


def b_paint(p, t):
    rows, cols, prow, pcol = p["rows"], p["cols"], p["rows_painted"], p["cols_painted"]
    ans = (rows - len(prow)) * (cols - len(pcol))
    wrong = rows * cols - len(prow) * cols - len(pcol) * rows
    opts, idx = numeric(ans, t, mistakes=[wrong, ans + 2, ans - 2, ans + cols, len(prow) * cols + len(pcol) * rows])
    rv = join_vi(f"hàng {r}" for r in prow)
    cv = join_vi(f"cột {c}" for c in pcol)
    expl = [
        f"Các ô không bị tô phải nằm ở hàng không tô và cột không tô.",
        f"Số hàng không tô: {rows} − {len(prow)} = {rows - len(prow)}; số cột không tô: {cols} − {len(pcol)} = {cols - len(pcol)}.",
        f"Số ô không tô: {rows - len(prow)} × {cols - len(pcol)} = {ans}.",
        "Chú ý: ô nằm ở chỗ giao nhau của hàng và cột được tô chỉ tính một lần.",
    ]
    return make(
        "spatial",
        f"Bảng có {rows * cols} ô ({rows} hàng, {cols} cột). Sau khi tô màu tất cả các ô ở {rv} cùng với {cv}, có bao nhiêu ô không được tô màu?",
        f"The table has {rows * cols} boxes ({rows} rows, {cols} columns). After painting every box in "
        + ", ".join(f"row {r}" for r in prow) + " and " + ", ".join(f"column {c}" for c in pcol)
        + ", how many boxes are not painted?",
        opts, idx, expl, grid_svg(rows, cols, col_labels=True, row_labels=True),
    )


def b_time(p, t):
    now = p["h"] * 60 + p["m"]
    delta = p["delta"]
    ans = now + delta
    opts, idx = numeric(ans, t, mistakes=[now - delta if delta > 0 else now + abs(delta), ans + 60, ans - 60, ans + 30],
                        step=30, lo=-10_000, fmt=fmt_clock)
    if delta < 0:
        vi = f"Bây giờ là {fmt_clock(now)}. Cách đây {fmt_dur(-delta)} là mấy giờ?"
        en = f"It is now {fmt_clock_en(now)}. What time was it {fmt_dur_en(-delta)} ago?"
        expl = [
            f"Lùi {(-delta) // 60} giờ: {fmt_clock(now)} → {fmt_clock(now - (-delta) // 60 * 60)}.",
            f"Lùi tiếp {(-delta) % 60} phút: {fmt_clock(now - (-delta) // 60 * 60)} → {fmt_clock(ans)}.",
            "Mẹo: vẽ đồng hồ và quay kim ngược chiều để kiểm tra.",
        ]
    else:
        vi = f"Bây giờ là {fmt_clock(now)}. Sau {fmt_dur(delta)} nữa là mấy giờ?"
        en = f"It is now {fmt_clock_en(now)}. What time will it be {fmt_dur_en(delta)} later?"
        expl = [
            f"Thêm {delta // 60} giờ: {fmt_clock(now)} → {fmt_clock(now + delta // 60 * 60)}.",
            f"Thêm tiếp {delta % 60} phút: {fmt_clock(now + delta // 60 * 60)} → {fmt_clock(ans)}.",
            "Chú ý: sau 12 giờ đồng hồ quay lại 1 giờ.",
        ]
    return make("measurement", vi, en, opts, idx, expl)


def b_ages_future(p, t):
    names, s, years = p["names"], p["sum"], p["years"]
    n = len(names)
    ans = s + n * years
    opts, idx = numeric(ans, t, mistakes=[s + years, s + years * 2, ans + 1, ans - 1])
    nm = ", ".join(names[:-1]) + " và " + names[-1]
    expl = [
        f"Sau {years} năm, mỗi bạn đều thêm {years} tuổi.",
        f"Có {n} bạn nên tổng số tuổi tăng thêm {n} × {years} = {n * years}.",
        f"Tổng số tuổi khi đó: {s} + {n * years} = {ans}.",
        f"Chú ý: không phải chỉ cộng thêm {years}.",
    ]
    return make(
        "measurement",
        f"Hôm nay, tuổi của {nm} cộng lại bằng {s}. Sau {years} năm nữa, tổng số tuổi của {n} bạn là bao nhiêu?",
        f"Today the ages of {', '.join(names)} add up to {s}. What will their ages add up to in {years} years?",
        opts, idx, expl,
    )


def b_rabbit(p, t):
    days, carrots, cabbages, cab_total = p["days"], p["carrots"], p["cabbages"], p["cab_total"]
    if cab_total % cabbages:
        raise BuildError("rabbit cabbages")
    cab_days = cab_total // cabbages
    ans = (days - cab_days) * carrots
    opts, idx = numeric(ans, t, mistakes=[days * carrots, cab_days * carrots, ans + carrots, ans - carrots],
                        step=1, lo=1)
    expl = [
        f"Mỗi ngày ăn bắp cải thì ăn {cabbages} cây. Cả tuần ăn {cab_total} cây nên có {cab_total} : {cabbages} = {cab_days} ngày ăn bắp cải.",
        f"Số ngày ăn cà rốt: {days} − {cab_days} = {days - cab_days} ngày.",
        f"Số cà rốt: {days - cab_days} × {carrots} = {ans} củ.",
    ]
    return make(
        "measurement",
        f"Chú thỏ chỉ ăn cà rốt hoặc bắp cải. Mỗi ngày chú ăn hoặc {carrots} củ cà rốt, hoặc {cabbages} cây bắp cải. "
        f"Tuần trước ({days} ngày) chú ăn tất cả {cab_total} cây bắp cải. Tuần trước chú ăn bao nhiêu củ cà rốt?",
        f"A rabbit eats either {carrots} carrots or {cabbages} cabbages each day. Last week ({days} days) it ate {cab_total} cabbages. How many carrots did it eat?",
        opts, idx, expl,
    )


def b_border(p, t):
    e, n = p["example"], p["ask"]
    cell = 28
    side = e + 2
    x0 = (600 - side * cell) / 2
    body = []
    for r in range(side):
        for c in range(side):
            ring = r in (0, side - 1) or c in (0, side - 1)
            body.append(
                f'<rect x="{x0 + c * cell:.1f}" y="{12 + r * cell}" width="{cell}" height="{cell}" '
                f'fill="{"#fb8500" if ring else "#d9d9d9"}" stroke="{INK}" stroke-width="2"/>'
            )
    ans = 4 * n + 4
    opts, idx = numeric(ans, t, mistakes=[4 * n, 4 * n + 2, n * n, ans + 4, ans - 4])
    expl = [
        f"Ở hình mẫu (cạnh {e}): mỗi cạnh có {e} viên, 4 cạnh là 4 × {e} = {4 * e} viên, thêm 4 viên ở 4 góc: {4 * e + 4} viên.",
        f"Với hình vuông cạnh {n}: 4 × {n} = {4 * n} viên dọc 4 cạnh, thêm 4 viên góc.",
        f"Tổng: {4 * n} + 4 = {ans} viên gạch.",
        "Chú ý: đừng quên 4 viên ở các góc.",
    ]
    return make(
        "spatial",
        f"Bạn Nam lát một đường viền bằng các viên gạch vuông nhỏ (màu cam) quanh một hình vuông. "
        f"Hình vẽ cho thấy đường viền quanh hình vuông có cạnh dài {e} viên gạch, dùng {4 * e + 4} viên. "
        f"Cần bao nhiêu viên gạch để lát đường viền quanh hình vuông có cạnh dài {n} viên gạch?",
        f"Nam puts a border of small square tiles (orange) around a square. The picture shows the border around a square of side {e}, using {4 * e + 4} tiles. "
        f"How many tiles are needed for a square of side {n}?",
        opts, idx, expl, svg_doc(600, side * cell + 25, "".join(body)),
    )


def b_encode(p, t):
    grid = p["grid"]
    pos = {}
    for r, row in enumerate(grid):
        for c, ch in enumerate(row):
            if ch in pos:
                raise BuildError("encode grid letters must be unique")
            pos[ch] = f"{'ABCD'[c]}{r + 1}"
    code = lambda w: " ".join(pos[ch] for ch in w)
    target = p["target"]
    target_code = code(target)
    for w in p["others"]:
        if all(ch in pos for ch in w) and code(w) == target_code:
            raise BuildError("encode distractor collides")
    cell = 46
    x0 = 300 - 2 * cell
    body = []
    for r, row in enumerate(grid):
        body.append(text(x0 - 18, 14 + r * cell + cell / 2, str(r + 1), size=18, fill="#e63946"))
        for c, ch in enumerate(row):
            body.append(f'<rect x="{x0 + c * cell}" y="{14 + r * cell}" width="{cell}" height="{cell}" fill="#ffffff" stroke="{INK}" stroke-width="2"/>')
            body.append(text(x0 + c * cell + cell / 2, 14 + r * cell + cell / 2 + 1, ch, size=22))
    for c in range(4):
        body.append(text(x0 + c * cell + cell / 2, 14 + 4 * cell + 16, "ABCD"[c], size=18, fill="#e63946"))
    opts, idx = place(target, p["others"], t)
    steps = "; ".join(f"{pos[ch]} → {ch}" for ch in target)
    expl = [
        "Mỗi mã gồm chữ của cột (A, B, C, D) và số của hàng (1, 2, 3, 4).",
        f"Giải mã từng phần: {steps}.",
        f"Ghép lại được từ {target}.",
    ]
    ex = p["example"]
    return make(
        "logic",
        f"Bin mã hóa các chữ cái bằng bảng bên. Ví dụ, từ {ex} có mã là {code(ex)}. Bin đã mã hóa từ nào thành {target_code}?",
        f"Bin encodes letters with the board shown. For example, {ex} has the code {code(ex)}. Which word did Bin encode as {target_code}?",
        opts, idx, expl, svg_doc(600, 14 + 4 * cell + 34, "".join(body)),
    )


def b_cookies(p, t):
    cookies, kids = p["cookies"], p["kids"]
    r = cookies % kids
    if r == 0:
        raise BuildError("cookies already divisible")
    ans = kids - r
    opts, idx = numeric(ans, t, mistakes=[r, ans + 1, kids, ans - 1], lo=1)
    nxt = cookies + ans
    expl = [
        f"Muốn chia đều cho {kids} bạn thì số bánh phải chia hết cho {kids}.",
        f"Các số chia hết cho {kids} gần {cookies}: ... {nxt - kids}, {nxt}, ... Số nhỏ nhất không ít hơn {cookies} là {nxt}.",
        f"Cần nướng thêm: {nxt} − {cookies} = {ans} chiếc (mỗi bạn được {nxt // kids} chiếc).",
    ]
    return make(
        "arithmetic",
        f"Bà vừa nướng {cookies} chiếc bánh quy. Bà muốn chia hết số bánh cho {kids} đứa cháu, mỗi cháu được số bánh như nhau. Bà cần nướng thêm ít nhất bao nhiêu chiếc?",
        f"Grandma baked {cookies} cookies. She wants to share all of them equally among {kids} grandchildren. At least how many more must she bake?",
        opts, idx, expl,
    )


def b_glue(p, t):
    cells = set(map(tuple, p["cells"]))
    edges = sum(1 for (r, c) in cells for (dr, dc) in ((0, 1), (1, 0)) if (r + dr, c + dc) in cells)
    rows = max(r for r, _ in cells) + 1
    cols = max(c for _, c in cells) + 1
    cell = 52
    x0 = (600 - cols * cell) / 2
    body = []
    for r, c in sorted(cells):
        body.append(f'<rect x="{x0 + c * cell:.1f}" y="{12 + r * cell}" width="{cell}" height="{cell}" fill="#ffd166" stroke="{INK}" stroke-width="3"/>')
    opts, idx = numeric(edges, t, mistakes=[len(cells), len(cells) - 1, edges + 2, edges - 1, 4 * len(cells)])
    horiz = sum(1 for (r, c) in cells if (r, c + 1) in cells)
    vert = sum(1 for (r, c) in cells if (r + 1, c) in cells)
    expl = [
        "Mỗi chỗ hai tấm bìa chạm nhau bằng một cạnh cần một miếng băng dính.",
        f"Đếm các cạnh chung nằm dọc (giữa hai tấm cạnh nhau theo hàng ngang): {horiz}; các cạnh chung nằm ngang (giữa hai tấm trên – dưới): {vert}.",
        f"Tổng: {horiz} + {vert} = {edges} miếng.",
    ]
    return make(
        "spatial",
        f"Bạn Hà ghép {len(cells)} tấm bìa hình vuông như hình. Ở mỗi chỗ hai tấm bìa chạm nhau bằng cả một cạnh, Hà dán một miếng băng dính. Hà cần bao nhiêu miếng băng dính?",
        f"Ha puts {len(cells)} square cards together as shown. Wherever two cards share a whole side she uses one piece of tape. How many pieces of tape does she need?",
        opts, idx, expl, svg_doc(600, rows * cell + 25, "".join(body)),
    )


def b_order(p, t):
    items, rel, ask = p["items"], p["relations"], p["ask"]
    greater = {(a, b) for a, b in rel}
    changed = True
    while changed:
        changed = False
        for (a, b) in list(greater):
            for (c, d) in list(greater):
                if b == c and (a, d) not in greater:
                    greater.add((a, d))
                    changed = True
    if ask == "max":
        win = [x for x in items if all((x, y) in greater for y in items if y != x)]
    else:
        win = [x for x in items if all((y, x) in greater for y in items if y != x)]
    if len(win) != 1:
        raise BuildError(f"order not determinable: {win}")
    ans = p["display"][win[0]]
    others = [p["display"][x] for x in items if x != win[0]] + p.get("extra", [])
    opts, idx = place(ans, others, t)
    return make("logic", p["vi"], p["en"], opts, idx, p["expl"])


MONTHS_EN = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]


def d_en(day, month):
    return f"{MONTHS_EN[month - 1]} {day}"


def b_calendar(p, t):
    s, d, month = p["start"], p["day"], p["month"]
    ans = (s + d - 1) % 7
    same = [x for x in range(1, 32) if (x - 1) % 7 == 0]
    others = [DAYS[(ans + k) % 7] for k in (1, -1, 2, -2)]
    opts, idx = place(DAYS[ans], others, t)
    base = max(x for x in same if x <= d)
    expl = [
        f"Cứ 7 ngày thì thứ lặp lại. Các ngày {', '.join(map(str, same))} tháng {month} đều là {DAYS[s]}.",
        f"Ngày {base} là {DAYS[s]}; ngày {d} sau đó {d - base} ngày.",
        f"Đếm tiếp {d - base} ngày từ {DAYS[s]}: ngày {d} là {DAYS[ans]}.",
    ]
    return make(
        "measurement",
        f"Ngày 1 tháng {month} là {DAYS[s]}. Hỏi ngày {d} tháng {month} là thứ mấy?",
        f"{d_en(1, month)} is a {DAYS_EN[s]}. What day of the week is {d_en(d, month)}?",
        opts, idx, expl,
    )


# =========================================================== Section C (5 đ)

def c_two_kinds(p, t):
    """Camels / chickens-and-dogs / bikes: n items, total of a feature, each item has a or b."""
    n, total, a, b = p["n"], p["total"], p["a"], p["b"]
    if (total - a * n) % (b - a):
        raise BuildError("two_kinds non-integer")
    big = (total - a * n) // (b - a)
    if not (0 < big < n):
        raise BuildError("two_kinds out of range")
    ans = big if p["ask"] == "big" else n - big
    opts, idx = numeric(ans, t, mistakes=[n - ans, total - n, ans + 1, ans - 1])
    expl = [
        f"Giả sử cả {n} {p['unit_vi']} đều là loại có {a} {p['feat_vi']}: khi đó có {a} × {n} = {a * n} {p['feat_vi']}.",
        f"Thực tế có {total} {p['feat_vi']}, thừa ra {total} − {a * n} = {total - a * n}.",
        f"Mỗi {p['unit_vi']} loại {b} {p['feat_vi']} làm thừa thêm {b - a}, nên có {total - a * n} : {b - a} = {big} {p['unit_vi']} loại {b} {p['feat_vi']}.",
        f"Đáp số: {ans}.",
    ]
    return make("arithmetic", p["vi"], p["en"], opts, idx, expl)


def c_ratio_diff(p, t):
    mult, diff = p["mult"], p["diff"]
    if diff % (mult - 1):
        raise BuildError("ratio_diff")
    small = diff // (mult - 1)
    big = small * mult
    ans = small + big
    opts, idx = numeric(ans, t, mistakes=[big, diff * 2, ans + diff, small * 2, ans - 2])
    expl = [
        f"Nếu {p['small_vi']} là 1 phần thì {p['big_vi']} là {mult} phần; {p['big_vi']} nhiều hơn {mult} − 1 = {mult - 1} phần.",
        f"{mult - 1} phần bằng {diff} con, nên 1 phần là {diff} : {mult - 1} = {small} con.",
        f"{p['small_vi'].capitalize()}: {small} con, {p['big_vi']}: {big} con. Tất cả: {small} + {big} = {ans} con.",
    ]
    return make("arithmetic", p["vi"], p["en"], opts, idx, expl)


def c_middle(p, t):
    k = p["k"]
    ans = 2 * k - 1
    opts, idx = numeric(ans, t, mistakes=[2 * k, k, 2 * k + 1, 2 * k - 2])
    expl = [
        f"Người đứng chính giữa là người thứ {k} tính từ đầu, nên phía trước có {k - 1} người.",
        f"Đứng chính giữa nghĩa là phía sau cũng có {k - 1} người.",
        f"Tổng: {k - 1} + 1 + {k - 1} = {ans} người.",
    ]
    return make("arithmetic", p["vi"].format(k=k), p["en"].format(k=k), opts, idx, expl)


def c_flags(p, t):
    n, gap, sides = p["n"], p["gap"], p.get("sides", 1)
    if p["mode"] == "length":
        ans = (n - 1) * gap
        opts, idx = numeric(ans, t, mistakes=[n * gap, (n + 1) * gap, ans - gap // 2], step=gap,
                            fmt=lambda v: f"{v} m")
        expl = [
            f"Có {n} lá cờ thì có {n} − 1 = {n - 1} khoảng cách giữa hai lá liền nhau.",
            f"Độ dài đường chạy: {n - 1} × {gap} = {ans} m.",
            f"Chú ý: số khoảng cách ít hơn số lá cờ 1 (không phải {n} × {gap}).",
        ]
        vi = f"Có {n} lá cờ cắm trên một đường chạy thẳng. Lá cờ đầu tiên ở vạch xuất phát, lá cuối cùng ở vạch đích. Hai lá cờ liền nhau cách nhau {gap} m. Đường chạy dài bao nhiêu mét?"
        en = f"{n} flags stand along a straight track, the first at the start and the last at the finish. Neighbouring flags are {gap} m apart. How long is the track?"
    else:
        length = p["length"]
        per_side = length // gap + 1
        ans = per_side * sides
        opts, idx = numeric(ans, t, mistakes=[length // gap * sides, per_side, ans + sides, ans - 1])
        expl = [
            f"Mỗi bên đường dài {length} m, chia thành {length} : {gap} = {length // gap} khoảng.",
            f"Hai đầu đều có cây nên mỗi bên có {length // gap} + 1 = {per_side} cây.",
            f"Hai bên đường: {per_side} × 2 = {ans} cây.",
        ]
        vi = f"Dọc hai bên một con đường dài {length} m, người ta trồng cây cách đều nhau {gap} m. Ở cả hai đầu đường, mỗi bên đều có một cây. Có tất cả bao nhiêu cây?"
        en = f"Trees are planted along both sides of a {length} m road, {gap} m apart, with a tree at both ends on each side. How many trees are there?"
    return make("logic", vi, en, opts, idx, expl)


def c_erase(p, t):
    N, S = p["N"], p["S"]
    best = None
    for k in range(N, 0, -1):
        for combo in itertools.combinations(range(1, N + 1), k):
            if sum(combo) == S:
                best = (k, combo)
                break
        if best:
            break
    ans, combo = best
    small = sum(range(1, ans + 2))
    opts, idx = numeric(ans, t, mistakes=[ans + 1, ans - 1, ans + 2, N - ans])
    expl = [
        "Muốn còn lại nhiều số nhất thì phải giữ các số nhỏ nhất.",
        f"Nếu giữ {ans + 1} số thì tổng nhỏ nhất là 1 + 2 + ... + {ans + 1} = {small} > {S}, không được.",
        f"Giữ {ans} số được: ví dụ {' + '.join(map(str, combo))} = {S}.",
        f"Vậy còn lại nhiều nhất {ans} số.",
    ]
    return make(
        "arithmetic",
        f"Nam viết các số từ 1 đến {N} lên bảng. Nam xóa đi một số số rồi cộng các số còn lại, được tổng bằng {S}. Trên bảng còn lại nhiều nhất bao nhiêu số?",
        f"Nam writes the numbers 1 to {N} on the board, erases some, and adds the rest to get {S}. At most how many numbers are left?",
        opts, idx, expl,
    )


def c_grid_paths(p, t):
    R, C, blocked = p["rows"], p["cols"], set(map(tuple, p["blocked"]))
    ways = [[0] * C for _ in range(R)]
    for r in range(R):
        for c in range(C):
            if (r, c) in blocked:
                continue
            if r == 0 and c == 0:
                ways[r][c] = 1
            else:
                ways[r][c] = (ways[r - 1][c] if r else 0) + (ways[r][c - 1] if c else 0)
    ans = ways[R - 1][C - 1]
    cell = 62
    x0 = (600 - C * cell) / 2
    body = []
    for r in range(R):
        for c in range(C):
            fill = "#6c757d" if (r, c) in blocked else "#e9f5db"
            body.append(f'<rect x="{x0 + c * cell:.1f}" y="{12 + r * cell}" width="{cell}" height="{cell}" fill="{fill}" stroke="{INK}" stroke-width="2"/>')
    body.append(text(x0 + cell / 2, 12 + cell / 2, "S", size=26, fill="#e63946"))
    body.append(text(x0 + (C - 0.5) * cell, 12 + (R - 0.5) * cell, "Đ", size=26, fill="#2a9d8f"))
    opts, idx = numeric(ans, t, mistakes=[ans + 1, ans - 1, ans + 2, ans * 2])
    table = " | ".join(" ".join("x" if (r, c) in blocked else str(ways[r][c]) for c in range(C)) for r in range(R))
    expl = [
        "Vì chỉ được đi sang phải hoặc đi xuống, số cách đến một ô = số cách đến ô bên trái + số cách đến ô bên trên.",
        "Ô có đá ghi 0 cách. Điền dần từ ô S: " + table + " (mỗi hàng cách nhau bởi |, x là ô đá).",
        f"Ô Đ có {ans} cách.",
    ]
    return make(
        "spatial",
        "Chú chuột đi từ ô S đến ô Đ. Mỗi bước chú chỉ được đi sang phải hoặc đi xuống một ô, và không được đi vào ô có đá (màu xám). Có bao nhiêu đường đi khác nhau?",
        "A mouse goes from S to Đ, each step moving one square right or down, never onto a grey rock. How many different routes are there?",
        opts, idx, expl, svg_doc(600, R * cell + 25, "".join(body)),
    )


def c_frogs(p, t):
    N, a, y = p["N"], p["sang"], p["listened"]
    sang2 = N - y
    sang3 = N - a - sang2
    if sang2 < 0 or sang3 < 0:
        raise BuildError("frogs")
    ans = N - sang3
    opts, idx = numeric(ans, t, mistakes=[sang3, N - a, y, ans + 1, ans - 1], lo=0)
    expl = [
        f"Mỗi đêm có 1 chú hát, 2 chú nghe. Một chú nghe bài hát vào mọi đêm mà chú không hát.",
        f"Chú thứ hai nghe {y} bài nên chú hát {N} − {y} = {sang2} đêm.",
        f"Chú thứ nhất hát {a} đêm, nên chú thứ ba hát {N} − {a} − {sang2} = {sang3} đêm.",
        f"Chú thứ ba nghe vào các đêm còn lại: {N} − {sang3} = {ans} bài.",
    ]
    return make(
        "logic",
        f"Ba chú ếch sống trong một cái ao. Mỗi đêm, đúng một chú ếch hát một bài cho hai chú kia nghe. Sau {N} đêm, một chú ếch đã hát {a} lần, "
        f"một chú khác đã nghe {y} bài hát. Chú ếch thứ ba đã nghe bao nhiêu bài hát?",
        f"Three frogs live in a pond. Each night exactly one frog sings to the other two. After {N} nights one frog has sung {a} times and another has listened to {y} songs. "
        f"How many songs has the third frog listened to?",
        opts, idx, expl,
    )


def c_triangles(p, t):
    cev, hor = p["cevians"], p["horizontals"]
    A = (300.0, 25.0)
    BL, BR = (90.0, 255.0), (510.0, 255.0)
    feet = [(BL[0] + (BR[0] - BL[0]) * (i + 1) / (cev + 1), BL[1]) for i in range(cev)]
    rays = [BL] + feet + [BR]  # apex lines in order left->right
    levels = [A[1] + (BL[1] - A[1]) * (j + 1) / (hor + 1) for j in range(hor)] + [BL[1]]

    def on_ray(i, y):
        bx, by = rays[i]
        s = (y - A[1]) / (by - A[1])
        return (A[0] + (bx - A[0]) * s, y)

    pts = {"apex": A}
    lines_of = {"apex": {("ray", i) for i in range(len(rays))}}
    for j, y in enumerate(levels):
        for i in range(len(rays)):
            key = f"p{i}_{j}"
            pts[key] = on_ray(i, y)
            lines_of[key] = {("ray", i), ("lev", j)}
    keys = list(pts)
    count = 0
    for a, b, c in itertools.combinations(keys, 3):
        la, lb, lc = lines_of[a], lines_of[b], lines_of[c]
        if (la & lb) and (lb & lc) and (la & lc) and not (la & lb & lc):
            count += 1
    formula = math.comb(len(rays), 2) * (hor + 1)
    if count != formula:
        raise BuildError(f"triangle count mismatch {count} vs {formula}")
    body = [poly([A, BL, BR], "#fff3bf")]
    for fx in feet:
        body.append(line(A[0], A[1], fx[0], fx[1], width=3))
    for y in levels[:-1]:
        lx, _ = on_ray(0, y)
        rx, _ = on_ray(len(rays) - 1, y)
        body.append(line(lx, y, rx, y, width=3))
    ans = count
    opts, idx = numeric(ans, t, mistakes=[ans - 2, ans + 2, len(rays) - 1 + hor, ans - len(rays) + 1, ans + 3])
    small = (len(rays) - 1)
    expl = [
        f"Từ đỉnh trên có {len(rays)} đường đi xuống. Hai đường bất kỳ trong số đó cùng với một đường nằm ngang tạo thành một hình tam giác.",
        f"Số cách chọn 2 đường từ {len(rays)} đường: {small} + {small - 1} + ... + 1 = {math.comb(len(rays), 2)}.",
        f"Có {hor + 1} đường nằm ngang (kể cả cạnh đáy), nên có {math.comb(len(rays), 2)} × {hor + 1} = {ans} hình tam giác.",
        "Mẹo: đếm có hệ thống – tam giác nhỏ, rồi tam giác ghép từ 2, 3 phần...",
    ]
    return make(
        "spatial", "Có bao nhiêu hình tam giác trong hình vẽ?", "How many triangles are there in the picture?",
        opts, idx, expl, svg_doc(600, 275, "".join(body)),
    )


def c_cross(p, t):
    nums = p["nums"]
    total = sum(nums)
    valid = []
    for c in nums:
        rest = [x for x in nums if x != c]
        for pair in itertools.combinations(rest, 2):
            other = [x for x in rest if x not in pair]
            if sum(pair) == sum(other):
                valid.append((c, pair, tuple(other)))
                break
    centers = sorted({v[0] for v in valid})
    if len(centers) != 1:
        raise BuildError(f"cross not unique: {centers}")
    ans, pair, other = valid[0]
    pos = [(300, 130), (215, 130), (385, 130), (300, 50), (300, 210)]
    body = [line(215, 130, 385, 130, width=3, color="#adb5bd"), line(300, 50, 300, 210, width=3, color="#adb5bd")]
    for i, (x, y) in enumerate(pos):
        body.append(f'<circle cx="{x}" cy="{y}" r="30" fill="{"#ffe5ec" if i == 0 else "#ffffff"}" stroke="{INK}" stroke-width="3"/>')
    body.append(text(300, 132, "?", size=30, fill="#e63946"))
    opts, idx = numeric(ans, t, mistakes=[x for x in nums if x != ans])
    if not set(map(int, opts)) >= {ans}:
        raise BuildError("cross opts")
    tried = []
    for c in nums:
        rest = [x for x in nums if x != c]
        tried.append(f"giữa là {c}: còn {', '.join(map(str, rest))}" + (" → chia được" if c == ans else " → không chia được thành hai cặp bằng nhau"))
    expl = [
        "Hàng ngang và hàng dọc dùng chung số ở giữa, nên 4 số còn lại phải chia thành 2 cặp có tổng bằng nhau.",
        "Thử từng số ở giữa: " + "; ".join(tried) + ".",
        f"Chỉ khi số giữa là {ans}: {pair[0]} + {pair[1]} = {other[0]} + {other[1]} = {sum(pair)}.",
    ]
    return make(
        "spatial",
        f"Bạn Kiên viết mỗi số {', '.join(map(str, nums))} vào một hình tròn sao cho tổng ba số ở hàng ngang bằng tổng ba số ở hàng dọc. Số nào được viết ở hình tròn chính giữa?",
        f"Kien writes each of {', '.join(map(str, nums))} in a circle so that the row and the column have the same sum. Which number is in the middle circle?",
        opts, idx, expl, svg_doc(600, 255, "".join(body)),
    )


def c_swaps(p, t):
    cards = p["cards"]
    n = len(cards)
    seen, cycles = set(), 0
    for i in range(n):
        if i in seen:
            continue
        cycles += 1
        j = i
        while j not in seen:
            seen.add(j)
            j = cards[j] - 1
    ans = n - cycles
    arr = list(cards)
    steps = []
    for i in range(n):
        if arr[i] != i + 1:
            j = arr.index(i + 1)
            arr[i], arr[j] = arr[j], arr[i]
            steps.append(" ".join(map(str, arr)))
    if len(steps) != ans:
        raise BuildError("swap greedy mismatch")
    body = []
    for i, v in enumerate(cards):
        x = 300 - n * 40 + i * 80
        body.append(f'<rect x="{x + 6}" y="15" width="68" height="90" rx="10" fill="#ffffff" stroke="{INK}" stroke-width="3"/>')
        body.append(text(x + 40, 61, str(v), size=40))
    opts, idx = numeric(ans, t, mistakes=[ans + 1, ans - 1, n, n - 1], lo=1)
    expl = [
        "Mỗi bước đổi chỗ 2 thẻ có thể đưa ít nhất một thẻ về đúng chỗ.",
        "Làm lần lượt: " + " → ".join([" ".join(map(str, cards))] + steps) + f" ({ans} bước).",
        f"Không thể ít hơn {ans} bước vì các thẻ sai chỗ tạo thành {cycles} nhóm vòng; mỗi nhóm k thẻ cần k − 1 lần đổi.",
    ]
    return make(
        "arithmetic",
        "Trên bàn có các tấm thẻ như hình. Mỗi bước, em được đổi chỗ hai tấm thẻ bất kỳ. Cần ít nhất bao nhiêu bước để các thẻ được xếp theo thứ tự từ bé đến lớn?",
        "Cards lie on the table as shown. In each step you may swap any two cards. What is the smallest number of steps to put them in increasing order?",
        opts, idx, expl, svg_doc(600, 120, "".join(body)),
    )


def c_split(p, t):
    T, names, rule, ask = p["T"], p["names"], p["rule"], p["ask"]
    sols = [
        combo for combo in itertools.product(range(1, T), repeat=3)
        if sum(combo) == T and len(set(combo)) == 3 and rule(*combo)
    ]
    if len(sols) != 1:
        raise BuildError(f"split not unique {sols}")
    sol = sols[0]
    ans = sol[names.index(ask)]
    opts, idx = numeric(ans, t, mistakes=[x for x in sol if x != ans] + [ans + 1, ans - 1])
    return make("arithmetic", p["vi"], p["en"], opts, idx, p["expl"](sol))


def c_age_cakes(p, t):
    ages, kids, rule, ask = p["ages"], p["kids"], p["rule"], p["ask"]
    sols = [perm for perm in itertools.permutations(ages) if rule(dict(zip(kids, perm)))]
    if len(sols) != 1:
        raise BuildError(f"age cakes not unique: {len(sols)}")
    sol = dict(zip(kids, sols[0]))
    ans_age = sol[ask]
    order = sorted(a for a in ages if a != ans_age)
    order.insert(t, ans_age)
    body = []
    for i, a in enumerate(order):
        cx = 60 + i * 120
        body.append(f'<rect x="{cx - 38}" y="85" width="76" height="45" rx="8" fill="#f4a261" stroke="{INK}" stroke-width="2"/>')
        body.append(f'<rect x="{cx - 38}" y="85" width="76" height="12" rx="6" fill="#fefae0" stroke="{INK}" stroke-width="2"/>')
        body.append(text(cx, 55, str(a), size=34, fill="#8338ec"))
        body.append(label(cx, 150, LETTERS[i]))
    opts = [f"Bánh {LETTERS[i]}" for i in range(5)]
    return make("logic", p["vi"], p["en"], opts, t, p["expl"](sol), svg_doc(600, 165, "".join(body)))


def c_rooms(p, t):
    nums, walls = p["nums"], {frozenset(map(tuple, w)) for w in p["walls"]}
    R = len(nums)

    def nbrs(r, c):
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            rr, cc = r + dr, c + dc
            if 0 <= rr < R and 0 <= cc < R and frozenset({(r, c), (rr, cc)}) not in walls:
                yield rr, cc

    best = (-1, None)

    def dfs(node, seen, total, path):
        nonlocal best
        if node == (R - 1, R - 1):
            if total > best[0]:
                best = (total, list(path))
        for nb in nbrs(*node):
            if nb not in seen:
                seen.add(nb)
                path.append(nb)
                dfs(nb, seen, total + nums[nb[0]][nb[1]], path)
                path.pop()
                seen.remove(nb)

    dfs((0, 0), {(0, 0)}, nums[0][0], [(0, 0)])
    ans, path = best
    total_all = sum(map(sum, nums))
    if ans == total_all:
        raise BuildError("rooms: best path visits every room, too easy")
    cell = 80
    x0, y0 = 180, 20
    body = []
    for r in range(R):
        for c in range(R):
            body.append(f'<rect x="{x0 + c * cell}" y="{y0 + r * cell}" width="{cell}" height="{cell}" fill="#f1faee"/>')
            body.append(text(x0 + c * cell + cell / 2, y0 + r * cell + cell / 2, str(nums[r][c]), size=30))
    # walls are thick lines; a door is an opening in the middle of a wall
    for r in range(R):
        for c in range(R):
            for dr, dc in ((0, 1), (1, 0)):
                rr, cc = r + dr, c + dc
                if rr >= R or cc >= R:
                    continue
                wall = frozenset({(r, c), (rr, cc)}) in walls
                if dc:
                    x = x0 + cc * cell
                    a, b = (x, y0 + r * cell), (x, y0 + (r + 1) * cell)
                else:
                    y = y0 + rr * cell
                    a, b = (x0 + c * cell, y), (x0 + (c + 1) * cell, y)
                if wall:
                    body.append(line(*a, *b, width=7))
                else:
                    k = 0.3
                    body.append(line(a[0], a[1], a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, width=7))
                    body.append(line(b[0] - (b[0] - a[0]) * k, b[1] - (b[1] - a[1]) * k, b[0], b[1], width=7))
    body.append(f'<rect x="{x0}" y="{y0}" width="{R * cell}" height="{R * cell}" fill="none" stroke="{INK}" stroke-width="7"/>')
    body.append(f'<rect x="{x0 - 4}" y="{y0 + 18}" width="10" height="44" fill="#ffffff"/>')
    body.append(text(x0 - 40, y0 + 40, "Vào →", size=16))
    body.append(f'<rect x="{x0 + R * cell - 6}" y="{y0 + (R - 1) * cell + 18}" width="10" height="44" fill="#ffffff"/>')
    body.append(text(x0 + R * cell + 40, y0 + (R - 1) * cell + 40, "→ Ra", size=16))
    opts, idx = numeric(ans, t, mistakes=[total_all, ans - 2, ans + 2, ans - 1, ans + 1])
    path_txt = " → ".join(str(nums[r][c]) for r, c in path)
    skipped = [nums[r][c] for r in range(R) for c in range(R) if (r, c) not in path]
    expl = [
        "Chỉ đi được qua những chỗ hở trên tường (cửa). Mỗi phòng chỉ đi qua một lần.",
        f"Tổng tất cả các phòng là {total_all}, nhưng không có đường nào đi qua hết mọi phòng.",
        f"Đường tốt nhất: {path_txt}, bỏ qua phòng {', '.join(map(str, skipped))}.",
        f"Tổng lớn nhất: {' + '.join(str(nums[r][c]) for r, c in path)} = {ans}.",
    ]
    return make(
        "spatial",
        "Bé Bi đi từ cửa Vào đến cửa Ra qua các căn phòng. Hai phòng cạnh nhau chỉ thông nhau khi trên bức tường giữa chúng có chỗ hở (cửa). "
        "Mỗi phòng chỉ được đi qua một lần, và Bi cộng các số ở những phòng đã đi qua. Tổng lớn nhất Bi có thể được là bao nhiêu?",
        "Bi walks from the entrance to the exit through the rooms (gaps in the walls are doors), visiting each room at most once and adding the numbers in the rooms. What is the largest possible total?",
        opts, idx, expl, svg_doc(600, R * cell + 40, "".join(body)),
    )


def c_digits(p, t):
    digits = p["digits"]
    best = -1
    best_pair = None
    for a, b, c, d in itertools.permutations(digits):
        if a == 0 or c == 0:
            continue
        s = 10 * a + b + 10 * c + d
        if s > best:
            best, best_pair = s, (10 * a + b, 10 * c + d)
    srt = sorted(digits, reverse=True)
    ans = best
    opts, idx = numeric(ans, t, mistakes=[ans - 9, ans - 18, ans - 1, ans + 9, int("".join(map(str, srt[:2]))) + int("".join(map(str, srt[2:])))])
    expl = [
        "Chữ số ở hàng chục có giá trị gấp 10 lần, nên đặt hai chữ số lớn nhất ở hàng chục.",
        f"Hàng chục: {srt[0]} và {srt[1]}; hàng đơn vị: {srt[2]} và {srt[3]}.",
        f"Ví dụ: {best_pair[0]} + {best_pair[1]} = {ans} (đổi chỗ hai chữ số đơn vị tổng vẫn như vậy).",
    ]
    dg = ", ".join(map(str, digits))
    return make(
        "arithmetic",
        f"Đặt mỗi chữ số {dg} vào một ô trong phép tính □□ + □□ sao cho tổng lớn nhất. Tổng lớn nhất là bao nhiêu?",
        f"Put each of the digits {dg} in a box of □□ + □□ to make the largest sum. What is it?",
        opts, idx, expl,
    )


def c_zebra(p, t):
    a, more, less = p["runa"], p["more"], p["less"]
    zara = a + more
    biba = a + less
    ans = max(a, zara, biba)
    opts, idx = numeric(ans, t, mistakes=[zara, a - less, a + more + less, ans + 1, ans - 1])
    expl = [
        f"Runa có {a} sọc.",
        f"Zara nhiều hơn Runa {more} sọc: {a} + {more} = {zara} sọc.",
        f"Runa ít hơn Biba {less} sọc, nghĩa là Biba nhiều hơn Runa {less} sọc: {a} + {less} = {biba} sọc.",
        f"Nhiều sọc nhất là {ans} sọc.",
        "Chú ý: “Runa ít hơn Biba” nghĩa là Biba nhiều hơn, phải cộng chứ không trừ.",
    ]
    return make(
        "arithmetic",
        f"Ba chú ngựa vằn thi xem ai nhiều sọc nhất. Runa có {a} sọc. Zara có nhiều hơn Runa {more} sọc. Runa có ít hơn Biba {less} sọc. Chú thắng cuộc có bao nhiêu sọc?",
        f"Three zebras compete for the most stripes. Runa has {a}. Zara has {more} more than Runa. Runa has {less} fewer than Biba. How many stripes does the winner have?",
        opts, idx, expl,
    )


def c_handshake(p, t):
    n = p["n"]
    ans = n * (n - 1) // 2
    opts, idx = numeric(ans, t, mistakes=[n * (n - 1), n * n, ans + n, ans - 1])
    terms = " + ".join(str(k) for k in range(n - 1, 0, -1))
    expl = [
        f"Bạn thứ nhất bắt tay {n - 1} bạn còn lại.",
        f"Bạn thứ hai bắt tay thêm {n - 2} bạn mới (đã bắt tay bạn thứ nhất rồi), cứ thế tiếp tục.",
        f"Tổng: {terms} = {ans} cái bắt tay.",
        f"Chú ý: không phải {n} × {n - 1} = {n * (n - 1)}, vì mỗi cái bắt tay bị đếm hai lần.",
    ]
    return make(
        "arithmetic",
        f"Có {n} bạn gặp nhau. Mỗi bạn bắt tay mỗi bạn khác đúng một lần. Có tất cả bao nhiêu cái bắt tay?",
        f"{n} friends meet and each shakes hands with every other friend exactly once. How many handshakes are there?",
        opts, idx, expl,
    )


def c_snail(p, t):
    H, up, down = p["H"], p["up"], p["down"]
    day, pos = 0, 0
    log = []
    while True:
        day += 1
        pos += up
        if pos >= H:
            log.append(f"ngày {day}: bò lên tới {pos} m, chạm đỉnh")
            break
        log.append(f"ngày {day}: lên {pos} m, đêm tụt còn {pos - down} m")
        pos -= down
    ans = day
    naive = math.ceil(H / (up - down))
    opts, idx = numeric(ans, t, mistakes=[naive, ans + 1, ans - 1, H // up])
    expl = [
        f"Mỗi ngày ốc lên {up} m, mỗi đêm tụt {down} m. Nhưng ngày cuối cùng chạm đỉnh là xong, không tụt nữa.",
        "Theo dõi từng ngày: " + "; ".join(log) + ".",
        f"Ốc lên tới đỉnh vào ngày thứ {ans} (không phải {H} : {up - down} = {naive}).",
    ]
    return make(
        "measurement",
        f"Một con ốc sên bò lên một bức tường cao {H} m. Ban ngày ốc bò lên được {up} m, ban đêm ốc tụt xuống {down} m. Bắt đầu từ chân tường vào sáng ngày thứ nhất, ốc lên tới đỉnh tường vào ngày thứ mấy?",
        f"A snail climbs a {H} m wall: up {up} m each day, down {down} m each night. Starting at the bottom on the morning of day 1, on which day does it reach the top?",
        opts, idx, expl,
    )


def c_timespan(p, t):
    sh, sm, eh, em = p["sh"], p["sm"], p["eh"], p["em"]
    start = (sh + 12) * 60 + sm
    end = 24 * 60 + eh * 60 + em
    ans = end - start
    opts, idx = numeric(ans, t, mistakes=[ans + 60, ans - 60, abs((eh * 60 + em) - (sh * 60 + sm)), ans + 120, ans - 120],
                        step=10, lo=10, fmt=fmt_dur)
    to_mid = 24 * 60 - start
    expl = [
        f"Từ {sh} giờ {sm} phút tối đến 12 giờ đêm: {fmt_dur(to_mid)}.",
        f"Từ 12 giờ đêm đến {eh} giờ {em} phút sáng: {fmt_dur(eh * 60 + em)}.",
        f"Tổng: {fmt_dur(to_mid)} + {fmt_dur(eh * 60 + em)} = {fmt_dur(ans)}.",
        "Mẹo: chia chuyến đi thành hai đoạn – trước và sau nửa đêm.",
    ]
    return make(
        "measurement",
        f"Một chuyến tàu đêm khởi hành lúc {sh} giờ {sm} phút tối và đến nơi lúc {eh} giờ {em} phút sáng hôm sau. Chuyến tàu đi hết bao lâu?",
        f"A night train leaves at {sh}:{sm:02d} in the evening and arrives at {eh}:{em:02d} the next morning. How long is the journey?",
        opts, idx, expl,
    )


def c_witch(p, t):
    start = (p["apples"], p["bananas"])
    terminals = set()
    stack = [start]
    seen = set()
    while stack:
        a, b = stack.pop()
        if (a, b) in seen:
            continue
        seen.add((a, b))
        moves = []
        if a >= 3:
            moves.append((a - 3, b + 1))
        if b >= 3:
            moves.append((a + 1, b - 3))
        if not moves:
            terminals.add((a, b))
        stack.extend(moves)
    if len(terminals) != 1:
        raise BuildError(f"witch ambiguous: {terminals}")
    fa, fb = terminals.pop()

    def describe(a, b):
        parts = []
        if a:
            parts.append(f"{a} quả táo")
        if b:
            parts.append(f"{b} quả chuối")
        return " và ".join(parts) or "không còn gì"

    a, b = start
    log = [describe(a, b)]
    while a >= 3 or b >= 3:
        if a >= 3:
            a, b = a - 3, b + 1
        else:
            a, b = a + 1, b - 3
        log.append(describe(a, b))
    ans = describe(fa, fb)
    candidates = [describe(x, y) for x, y in [(1, 0), (0, 1), (0, 2), (1, 1), (2, 0), (1, 2), (2, 1), (0, 3)] if (x, y) != (fa, fb)]
    opts, idx = place(ans, candidates, t)
    expl = [
        "Cứ có 3 quả táo thì đổi thành 1 quả chuối; có 3 quả chuối thì đổi thành 1 quả táo. Đổi đến khi không đổi được nữa.",
        "Theo dõi: " + " → ".join(log) + ".",
        f"Cuối cùng bà còn {ans}.",
    ]
    return make(
        "logic",
        f"Mỗi khi bà phù thủy có 3 quả táo, bà biến chúng thành 1 quả chuối. Mỗi khi bà có 3 quả chuối, bà biến chúng thành 1 quả táo. "
        f"Bà bắt đầu với {describe(*start)} và cứ biến đổi cho đến khi không biến được nữa. Cuối cùng bà còn lại gì?",
        f"Whenever the witch has 3 apples she turns them into 1 banana, and 3 bananas into 1 apple. She starts with {start[0]} apples and {start[1]} bananas "
        f"and keeps going until no change is possible. What does she end with?",
        opts, idx, expl,
    )


def c_candy(p, t):
    ea, eb = p["end_a"], p["end_b"]
    if ea % 2:
        raise BuildError("candy")
    a1, b1 = ea // 2, eb + ea // 2
    if b1 % 2:
        raise BuildError("candy2")
    b0 = b1 // 2
    a0 = a1 + b0
    ask = p["ask"]
    ans = a0 if ask == "a" else b0
    na, nb = p["name_a"], p["name_b"]
    opts, idx = numeric(ans, t, mistakes=[ea, eb, a1, b1, ans + 2, ans - 2])
    expl = [
        "Đi ngược từ cuối lên đầu.",
        f"Lần 2: {nb} cho {na} số kẹo bằng số kẹo {na} đang có, tức là {na} được gấp đôi. Trước lần 2: {na} có {ea} : 2 = {a1}, {nb} có {eb} + {a1} = {b1}.",
        f"Lần 1: {na} cho {nb} số kẹo bằng số kẹo {nb} đang có, tức là {nb} được gấp đôi. Trước lần 1: {nb} có {b1} : 2 = {b0}, {na} có {a1} + {b0} = {a0}.",
        f"Lúc đầu {na} có {a0} viên, {nb} có {b0} viên. Kiểm tra lại theo chiều xuôi là đúng.",
    ]
    who = na if ask == "a" else nb
    return make(
        "arithmetic",
        f"{na} và {nb} trao đổi kẹo. Đầu tiên {na} cho {nb} số kẹo bằng số kẹo {nb} đang có. Sau đó {nb} cho {na} số kẹo bằng số kẹo {na} đang có. "
        f"Cuối cùng {na} có {ea} viên và {nb} có {eb} viên. Lúc đầu {who} có bao nhiêu viên kẹo?",
        f"{na} and {nb} swap sweets. First {na} gives {nb} as many sweets as {nb} has. Then {nb} gives {na} as many as {na} has. "
        f"In the end {na} has {ea} and {nb} has {eb}. How many sweets did {who} have at the start?",
        opts, idx, expl,
    )


def c_trains(p, t):
    n, k, m = p["n"], p["k"], p["m"]
    ans = 2 * k - m
    if not 1 <= ans <= n:
        raise BuildError("trains")
    opts, idx = numeric(ans, t, mistakes=[m, n - m + 1, ans + 1, ans - 1, m - k])
    expl = [
        "Hai đoàn tàu chạy ngược chiều nhau nên khi số toa ở đoàn này tăng thì số toa đối diện ở đoàn kia giảm.",
        f"Toa {k} đối diện toa {k}: tổng hai số là {2 * k}. Mọi cặp toa đối diện đều có tổng bằng {2 * k}.",
        f"Toa {m} đối diện toa {2 * k} − {m} = {ans}.",
    ]
    return make(
        "logic",
        f"Hai đoàn tàu giống hệt nhau, mỗi đoàn có {n} toa đánh số từ 1 đến {n}, chạy ngược chiều nhau trên hai đường ray song song. "
        f"Khi toa số {k} của đoàn này đối diện toa số {k} của đoàn kia thì toa số {m} của đoàn này đối diện toa số mấy?",
        f"Two identical trains with cars numbered 1 to {n} pass each other in opposite directions. When car {k} faces car {k}, which car faces car {m}?",
        opts, idx, expl,
    )


# ============================================== New Pre-Ecolier visual generators

def domino_svg(pairs):
    body = []
    for i, (left, right) in enumerate(pairs):
        x, y, w, h = 24 + i * 94, 25, 78, 128
        body.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="#fffbea" stroke="{INK}" stroke-width="3"/>')
        body.append(line(x, y + h / 2, x + w, y + h / 2, width=3))
        for half, dots in enumerate((left, right)):
            cy = y + h * (0.25 if half == 0 else 0.75)
            for dx, dy in DOT_POS.get(dots, []):
                body.append(f'<circle cx="{x + w / 2 + dx * 0.72:.1f}" cy="{cy + dy * 0.72 - 6:.1f}" r="4.8" fill="{INK}"/>')
    return svg_doc(600, 178, "".join(body))


def n_domino_total(p, t):
    pairs = [tuple(pair) for pair in p["pairs"]]
    ans = sum(a + b for a, b in pairs)
    opts, idx = numeric(ans, t, mistakes=[sum(a for a, _ in pairs), sum(b for _, b in pairs), ans - 1, ans + 2])
    subtotals = [a + b for a, b in pairs]
    expl = [
        "Đếm hai nửa của từng quân domino: " + "; ".join(f"{a} + {b} = {a + b}" for a, b in pairs) + ".",
        f"Cộng các quân lại: {' + '.join(map(str, subtotals))} = {ans} chấm.",
        "Có thể ghép các tổng thành cặp tròn chục để kiểm tra lại.",
    ]
    return make(
        "arithmetic", f"Tất cả {len(pairs)} quân domino trong hình có bao nhiêu chấm?",
        f"How many dots are there on all {len(pairs)} dominoes in the picture?",
        opts, idx, expl, domino_svg(pairs),
    )


def n_coin_total(p, t):
    coins = list(p["coins"])
    ans = sum(coins)
    opts, idx = numeric(ans, t, mistakes=[ans - coins[-1], ans + coins[0], ans - 1, ans + 2],
                        fmt=lambda v: f"{v} nghìn đồng")
    body = []
    coin_gap = 510 / max(1, len(coins) - 1)
    coin_r = min(38, coin_gap * 0.4)
    for i, value in enumerate(coins):
        cx = 48 + i * coin_gap
        body.append(f'<circle cx="{cx:.1f}" cy="76" r="{coin_r:.1f}" fill="#ffd166" stroke="{INK}" stroke-width="3"/>')
        body.append(f'<circle cx="{cx:.1f}" cy="76" r="{coin_r - 6:.1f}" fill="none" stroke="#b7791f" stroke-width="2"/>')
        body.append(text(cx, 73, str(value), size=25, fill="#7c4a03"))
        body.append(text(cx, 98, "nghìn", size=11, weight="normal", fill="#7c4a03"))
    expl = [
        "Đọc giá trị từng đồng xu: " + ", ".join(f"{v} nghìn" for v in coins) + ".",
        f"Cộng lại: {' + '.join(map(str, coins))} = {ans} nghìn đồng.",
    ]
    return make(
        "measurement", f"{len(coins)} đồng xu trong hình có tổng giá trị bao nhiêu?",
        f"What is the total value of the {len(coins)} coins in the picture?",
        opts, idx, expl, svg_doc(600, 130, "".join(body)),
    )


def n_number_pattern(p, t):
    start, jumps, shown = p["start"], list(p["jumps"]), p["shown"]
    seq = [start]
    while len(seq) <= shown:
        seq.append(seq[-1] + jumps[(len(seq) - 1) % len(jumps)])
    ans = seq[shown]
    opts, idx = numeric(ans, t, mistakes=[seq[-2] + jumps[0], ans - 1, ans + 1, ans + jumps[-1]])
    body = []
    card_step = 524 / shown
    for i, value in enumerate(seq[:-1]):
        x = 38 + i * card_step
        body.append(f'<rect x="{x - 23:.1f}" y="30" width="46" height="55" rx="10" fill="#e0f2fe" stroke="{INK}" stroke-width="2"/>')
        body.append(text(x, 58, str(value), size=22))
        if i < shown - 1:
            body.append(text(x + card_step / 2, 105, f"+{jumps[i % len(jumps)]}", size=13, weight="normal", fill="#2563eb"))
    body.append(text(562, 58, "?", size=30, fill="#e63946"))
    jump_text = ", ".join(f"+{j}" for j in jumps)
    expl = [
        f"Các bước tăng lặp lại theo thứ tự {jump_text}.",
        "Đi lần lượt: " + " → ".join(map(str, seq)) + f", nên số cần điền là {ans}.",
    ]
    return make(
        "logic", "Dãy số trong hình tuân theo một quy luật lặp lại. Số nào thay cho dấu hỏi?",
        "The number sequence follows a repeating rule. Which number replaces the question mark?",
        opts, idx, expl, svg_doc(600, 125, "".join(body)),
    )


def n_position_from_right(p, t):
    n, left, name = p["n"], p["left"], p["name"]
    ans = n - left + 1
    opts, idx = numeric(ans, t, mistakes=[left, n - left, ans + 1, ans - 1])
    body = [line(35, 80, 565, 80, width=3, color="#94a3b8")]
    dot_r = min(19, (510 / max(1, n - 1)) * 0.38)
    dot_text = 10 if n > 14 else 12
    for i in range(n):
        cx = 45 + i * 510 / max(1, n - 1)
        fill = "#fb8500" if i + 1 == left else "#bfdbfe"
        body.append(f'<circle cx="{cx:.1f}" cy="80" r="{dot_r:.1f}" fill="{fill}" stroke="{INK}" stroke-width="2"/>')
        body.append(text(cx, 80, name[0] if i + 1 == left else str(i + 1), size=dot_text))
    body.append(text(38, 122, "Trái / Left", size=13, anchor="start", weight="normal"))
    body.append(text(562, 122, "Phải / Right", size=13, anchor="end", weight="normal"))
    expl = [
        f"Có {n} bạn. {name} đứng thứ {left} từ trái nên bên phải {name} có {n} − {left} = {n - left} bạn.",
        f"Tính từ phải, đếm {n - left} bạn đó rồi đến {name}: {n - left} + 1 = thứ {ans}.",
    ]
    return make(
        "logic", f"Có {n} bạn đứng thành một hàng. {name} đứng thứ {left} tính từ trái. {name} đứng thứ mấy tính từ phải?",
        f"{n} children stand in a row. {name} is {ordinal_en(left)} from the left. What is {name}'s position from the right?",
        opts, idx, expl, svg_doc(600, 140, "".join(body)),
    )


def n_maze_shortest(p, t):
    rows, cols = p["rows"], p["cols"]
    blocked = set(map(tuple, p["blocked"]))
    start, end = (0, 0), (rows - 1, cols - 1)
    queue = [(start, 0)]
    parent = {start: None}
    distance = None
    for node, dist in queue:
        if node == end:
            distance = dist
            break
        r, c = node
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nxt = (r + dr, c + dc)
            if 0 <= nxt[0] < rows and 0 <= nxt[1] < cols and nxt not in blocked and nxt not in parent:
                parent[nxt] = node
                queue.append((nxt, dist + 1))
    if distance is None:
        raise BuildError("maze has no route")
    path, node = [], end
    while node is not None:
        path.append(node)
        node = parent[node]
    path.reverse()
    ans = distance
    opts, idx = numeric(ans, t, mistakes=[len(path), ans + 2, ans - 1, rows + cols])
    cell = min(72, 470 // max(rows, cols))
    x0 = (600 - cols * cell) / 2
    body = []
    for r in range(rows):
        for c in range(cols):
            fill = "#475569" if (r, c) in blocked else "#f0fdf4"
            body.append(f'<rect x="{x0 + c * cell:.1f}" y="{15 + r * cell}" width="{cell}" height="{cell}" fill="{fill}" stroke="{INK}" stroke-width="2"/>')
    body.append(text(x0 + cell / 2, 15 + cell / 2, "S", size=25, fill="#e63946"))
    body.append(text(x0 + (cols - .5) * cell, 15 + (rows - .5) * cell, "Đ", size=25, fill="#059669"))
    route = " → ".join(f"({r + 1},{c + 1})" for r, c in path)
    expl = [
        "Từ ô S, đánh số 1 cho các ô đi được trong một bước, rồi tiếp tục đánh số 2, 3...; không đi vào ô xám.",
        f"Một đường ngắn nhất đi qua các ô: {route}.",
        f"Đường này có {len(path)} ô nên có {len(path)} − 1 = {ans} bước; cách đánh số theo lớp cho thấy không có đường ngắn hơn.",
    ]
    return make(
        "spatial", f"Đi trong mê cung {rows} hàng, {cols} cột từ ô S đến ô Đ, mỗi bước sang một ô chung cạnh và không đi vào ô xám. Ít nhất cần bao nhiêu bước?",
        f"In the {rows}-by-{cols} maze, move from S to Đ one side-sharing square per step without entering a grey square. What is the fewest number of steps?",
        opts, idx, expl, svg_doc(600, rows * cell + 30, "".join(body)),
    )


def n_fold_punches(p, t):
    rows, cols, folds = p["rows"], p["cols"], list(p["folds"])
    dims = [(rows, cols)]
    r_now, c_now = rows, cols
    for fold in folds:
        if fold == "V":
            if c_now % 2:
                raise BuildError("vertical fold needs even columns")
            c_now //= 2
        elif fold == "H":
            if r_now % 2:
                raise BuildError("horizontal fold needs even rows")
            r_now //= 2
        else:
            raise BuildError("unknown fold")
        dims.append((r_now, c_now))
    punch = tuple(p.get("punch", (0, 0)))
    if not (0 <= punch[0] < r_now and 0 <= punch[1] < c_now):
        raise BuildError("punch outside folded paper")
    holes = {punch}
    for fold, (prev_r, prev_c) in reversed(list(zip(folds, dims[:-1]))):
        if fold == "V":
            holes |= {(r, prev_c - 1 - c) for r, c in list(holes)}
        else:
            holes |= {(prev_r - 1 - r, c) for r, c in list(holes)}
    ans = len(holes)
    opts, idx = numeric(ans, t, mistakes=[ans // 2, ans + 1, ans * 2, len(folds)], lo=1)
    cell = min(46, 300 // max(rows, cols))
    x0, y0 = 35, 24
    body = []
    for r in range(rows):
        for c in range(cols):
            body.append(f'<rect x="{x0 + c * cell}" y="{y0 + r * cell}" width="{cell}" height="{cell}" fill="#fef3c7" stroke="#64748b" stroke-width="1.5"/>')
    if "V" in folds:
        body.append(line(x0 + cols * cell / 2, y0, x0 + cols * cell / 2, y0 + rows * cell, width=3, color="#e63946", dash="7 5"))
    if "H" in folds:
        body.append(line(x0, y0 + rows * cell / 2, x0 + cols * cell, y0 + rows * cell / 2, width=3, color="#3a86ff", dash="7 5"))
    fx, fy = 430, 55
    folded_cell = min(cell, 140 / max(r_now, c_now))
    body.append(text(360, 80, "gấp →", size=18, weight="normal"))
    body.append(f'<rect x="{fx}" y="{fy}" width="{c_now * folded_cell:.1f}" height="{r_now * folded_cell:.1f}" fill="#fde68a" stroke="{INK}" stroke-width="2"/>')
    body.append(f'<circle cx="{fx + (punch[1] + .5) * folded_cell:.1f}" cy="{fy + (punch[0] + .5) * folded_cell:.1f}" r="7" fill="#e63946"/>')
    fold_vi = " rồi ".join("gấp đôi theo đường dọc" if f == "V" else "gấp đôi theo đường ngang" for f in folds)
    fold_en = ", then ".join("vertically in half" if f == "V" else "horizontally in half" for f in folds)
    expl = [
        f"Mỗi lần mở một nếp gấp, mọi lỗ được phản chiếu sang nửa giấy đối diện. Có {len(folds)} nếp gấp.",
        "Số lỗ sau từng lần mở: " + " → ".join(str(2 ** k) for k in range(len(folds) + 1)) + f"; cuối cùng có {ans} lỗ.",
        "Các lỗ nằm đối xứng qua những đường gấp nét đứt.",
    ]
    return make(
        "spatial", f"Một tờ giấy {rows} × {cols} ô được {fold_vi}. Bé đục một lỗ đỏ như hình. Mở giấy ra có bao nhiêu lỗ?",
        f"A {rows}-by-{cols} square-grid paper is folded {fold_en}. One red hole is punched. How many holes appear after unfolding?",
        opts, idx, expl, svg_doc(600, max(rows * cell + 48, 190), "".join(body)),
    )


def n_cube_layers(p, t):
    heights = [list(row) for row in p["heights"]]
    if not heights or any(len(row) != len(heights[0]) for row in heights):
        raise BuildError("cube layers grid")
    ans = sum(map(sum, heights))
    max_h = max(map(max, heights))
    layer_counts = [sum(h >= level for row in heights for h in row) for level in range(1, max_h + 1)]
    opts, idx = numeric(ans, t, mistakes=[sum(layer_counts[:-1]), len(heights) * len(heights[0]), ans + 1, ans - max_h])
    body = []
    size = 34
    for r in reversed(range(len(heights))):
        for c in range(len(heights[0])):
            for z in range(heights[r][c]):
                x = 180 + c * 82 + r * 26
                y = 185 + r * 20 - z * size
                body.append(f'<rect x="{x}" y="{y}" width="{size}" height="{size}" fill="#bfdbfe" stroke="{INK}" stroke-width="2"/>')
                body.append(poly([(x, y), (x + 10, y - 8), (x + size + 10, y - 8), (x + size, y)], "#dbeafe", width=1.5))
                body.append(poly([(x + size, y), (x + size + 10, y - 8), (x + size + 10, y + size - 8), (x + size, y + size)], "#93c5fd", width=1.5))
    expl = [
        "Đếm theo tầng từ dưới lên: " + ", ".join(f"tầng {i + 1} có {count} khối" for i, count in enumerate(layer_counts)) + ".",
        f"Cộng các tầng: {' + '.join(map(str, layer_counts))} = {ans} khối lập phương.",
        "Đếm theo cột cũng cho cùng kết quả: " + " + ".join(str(h) for row in heights for h in row) + f" = {ans}.",
    ]
    return make(
        "spatial", "Hình được ghép từ các khối lập phương bằng nhau. Có tất cả bao nhiêu khối?",
        "The solid is built from equal cubes. How many cubes are there altogether?",
        opts, idx, expl, svg_doc(600, 245, "".join(body)),
    )


def n_latin4(p, t):
    symbols = list(p["symbols"])
    if sorted(symbols) != [1, 2, 3, 4]:
        raise BuildError("latin symbols")
    offset = p.get("offset", 0) % 4
    board = [[symbols[(r + c + offset) % 4] for c in range(4)] for r in range(4)]
    target = tuple(p["target"])
    ans = board[target[0]][target[1]]
    opts, idx = place(str(ans), ["1", "2", "3", "4", "5"], t)
    cell, x0, y0 = 58, 184, 16
    body = []
    for r in range(4):
        for c in range(4):
            fill = "#fee2e2" if (r, c) == target else "#ffffff"
            body.append(f'<rect x="{x0 + c * cell}" y="{y0 + r * cell}" width="{cell}" height="{cell}" fill="{fill}" stroke="{INK}" stroke-width="2"/>')
            body.append(text(x0 + (c + .5) * cell, y0 + (r + .5) * cell, "?" if (r, c) == target else str(board[r][c]), size=26,
                             fill="#e63946" if (r, c) == target else INK))
    visible_row = [board[target[0]][c] for c in range(4) if c != target[1]]
    expl = [
        f"Mỗi hàng và mỗi cột phải có đủ các số 1, 2, 3, 4 đúng một lần.",
        f"Hàng chứa dấu hỏi đã có {', '.join(map(str, visible_row))}; số còn thiếu trong bộ 1, 2, 3, 4 là {ans}.",
        f"Kiểm tra cột chứa dấu hỏi cũng thiếu đúng số {ans}.",
    ]
    return make(
        "logic", f"Trong bảng 4 × 4, ô hàng {target[0] + 1}, cột {target[1] + 1} bị che. Điền các số 1, 2, 3, 4 sao cho mỗi hàng và mỗi cột có đủ bốn số, không lặp. Số nào thay dấu hỏi?",
        f"In the 4-by-4 grid, row {target[0] + 1}, column {target[1] + 1} is hidden. Fill 1, 2, 3 and 4 so every row and column contains each number once. Which number replaces the question mark?",
        opts, idx, expl, svg_doc(600, 265, "".join(body)),
    )


def n_schedule(p, t):
    day, start, duration = p["day"], p["start"], p["duration"]
    absolute = day * 24 * 60 + start
    finish = absolute + duration
    end_day = (finish // (24 * 60)) % 7
    end_minutes = finish % (24 * 60)

    def answer_text(value):
        d = (value // (24 * 60)) % 7
        m = value % (24 * 60)
        return f"{DAYS[d]}, {fmt_clock(m)}"

    answer = answer_text(finish)
    distractors = [answer_text(finish + delta) for delta in (-60, -30, 30, 60, 24 * 60)]
    opts, idx = place(answer, distractors, t)
    body = []
    for i, day_name in enumerate(DAYS):
        x = 12 + i * 83
        fill = "#fde68a" if i == day else "#f8fafc"
        body.append(f'<rect x="{x}" y="20" width="76" height="70" rx="8" fill="{fill}" stroke="{INK}" stroke-width="2"/>')
        body.append(text(x + 38, 42, day_name.replace("Thứ ", "T"), size=13))
        if i == day:
            body.append(text(x + 38, 70, fmt_clock(start), size=13, fill="#b45309"))
    days_added, rem = divmod(start + duration, 24 * 60)
    expl = [
        f"Bắt đầu vào {DAYS[day]} lúc {fmt_clock(start)}. Cộng {fmt_dur(duration)}.",
        f"Tổng thời gian trong ngày là {fmt_clock(start)} + {fmt_dur(duration)}; đi qua {days_added} lần nửa đêm và còn {fmt_clock(end_minutes)}.",
        f"Tiến {days_added} ngày từ {DAYS[day]} đến {DAYS[end_day]}. Kết thúc vào {DAYS[end_day]}, {fmt_clock(end_minutes)}.",
    ]
    return make(
        "measurement", f"Một hoạt động bắt đầu vào {DAYS[day]} lúc {fmt_clock(start)} và kéo dài {fmt_dur(duration)}. Hoạt động kết thúc khi nào?",
        f"An activity starts on {DAYS_EN[day]} at {fmt_clock_en(start)} and lasts {fmt_dur_en(duration)}. When does it finish?",
        opts, idx, expl, svg_doc(600, 110, "".join(body)),
    )


def n_polyomino_perimeter(p, t):
    cells = set(map(tuple, p["cells"]))
    if not cells:
        raise BuildError("empty polyomino")
    shared = sum(1 for r, c in cells for dr, dc in ((1, 0), (0, 1)) if (r + dr, c + dc) in cells)
    ans = 4 * len(cells) - 2 * shared
    opts, idx = numeric(ans, t, mistakes=[4 * len(cells), ans - 2, ans + 2, len(cells) + shared], lo=1)
    min_r, max_r = min(r for r, _ in cells), max(r for r, _ in cells)
    min_c, max_c = min(c for _, c in cells), max(c for _, c in cells)
    cell = min(55, 430 // max(max_r - min_r + 1, max_c - min_c + 1))
    x0 = (600 - (max_c - min_c + 1) * cell) / 2
    body = []
    for r, c in sorted(cells):
        body.append(f'<rect x="{x0 + (c - min_c) * cell:.1f}" y="{15 + (r - min_r) * cell}" width="{cell}" height="{cell}" fill="#bbf7d0" stroke="{INK}" stroke-width="2"/>')
    expl = [
        f"Nếu {len(cells)} ô rời nhau thì có {len(cells)} × 4 = {4 * len(cells)} cạnh.",
        f"Có {shared} cặp ô chung cạnh. Mỗi cạnh chung nằm bên trong làm mất 2 cạnh ngoài.",
        f"Chu vi: {4 * len(cells)} − 2 × {shared} = {ans} đơn vị.",
    ]
    return make(
        "spatial", f"Hình được ghép từ {len(cells)} ô vuông cạnh 1 đơn vị. Chu vi của hình là bao nhiêu đơn vị?",
        f"The shape is made from {len(cells)} unit squares. What is its perimeter?",
        opts, idx, expl, svg_doc(600, (max_r - min_r + 1) * cell + 30, "".join(body)),
    )


# ============================================== Chuyên đề 12 · biến thể 5 điểm
# Các dạng dưới đây phát triển từ "Chuyên đề 12 – Một số bài toán nâng cao"
# (Kì thi Toán Quốc tế Kangaroo – Các chuyên đề chọn lọc, Cấp độ 1). Mỗi câu đổi
# số liệu, nhân vật, ngữ cảnh hoặc thêm một bước suy luận cho đúng mức 5 điểm.
# Đáp án luôn tính bằng code; các bài logic được vét cạn để bảo đảm đáp án duy nhất.

UNKNOWN_VI = "Không xác định được"
MONTH_DAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
MONTH_VI = ["tháng Một", "tháng Hai", "tháng Ba", "tháng Tư", "tháng Năm", "tháng Sáu", "tháng Bảy",
            "tháng Tám", "tháng Chín", "tháng Mười", "tháng Mười Một", "tháng Mười Hai"]
ORD_VI = ["thứ nhất", "thứ hai", "thứ ba", "thứ tư", "thứ năm", "thứ sáu"]


def place_last(answer_text, others, t, last=UNKNOWN_VI):
    """Place the answer among four options while keeping `last` (e.g. "cannot be determined") at E."""
    pool = [o for o in dict.fromkeys(others) if o not in (answer_text, last)]
    if answer_text == last:
        if len(pool) < 4:
            raise BuildError(f"not enough distractors for {answer_text}")
        return pool[:4] + [last], 4
    if len(pool) < 3:
        raise BuildError(f"not enough distractors for {answer_text}")
    k = t % 4
    opts = pool[:3]
    opts.insert(k, answer_text)
    return opts + [last], k


def sorted_options(answer, values, fmt=str):
    values = sorted(set(values))
    if len(values) != 5 or answer not in values:
        raise BuildError(f"sorted_options needs 5 distinct values incl. answer: {values}")
    return [fmt(v) for v in values], values.index(answer)


def fmt_money(v):
    return f"{v:,}".replace(",", ".") + " đồng"


def fmt_sec(seconds):
    m, s = divmod(seconds, 60)
    if m and s:
        return f"{m} phút {s} giây"
    return f"{m} phút" if m else f"{s} giây"


def scissors(x, y):
    return (
        f'<circle cx="{x - 6:.1f}" cy="{y + 9:.1f}" r="4.5" fill="none" stroke="{INK}" stroke-width="2"/>'
        f'<circle cx="{x + 6:.1f}" cy="{y + 9:.1f}" r="4.5" fill="none" stroke="{INK}" stroke-width="2"/>'
        + line(x - 4, y + 5, x + 7, y - 12, width=2) + line(x + 4, y + 5, x - 7, y - 12, width=2)
    )


def k_known_kind(p, t):
    """Ví dụ 1: biết số con loại thứ nhất và tổng số chân/bướu, hỏi tổng số đầu."""
    nA, a, b, F = p["nA"], p["a"], p["b"], p["F"]
    rest = F - nA * a
    if rest <= 0 or rest % b:
        raise BuildError("known_kind")
    nB = rest // b
    ans = nA + nB
    A, B, feat = p["a_vi"], p["b_vi"], p["feat_vi"]
    opts, idx = numeric(ans, t, mistakes=[nB, nA + rest, ans + 2, ans - 2])
    expl = [
        f"{nA} {A} có {nA} × {a} = {nA * a} {feat}.",
        f"Số {feat} còn lại là của các {B}: {F} − {nA * a} = {rest}. Mỗi {B} có {b} {feat} nên có {rest} : {b} = {nB} {B}.",
        f"Mỗi con có một cái đầu, nên có tất cả {nA} + {nB} = {ans} cái đầu.",
    ]
    vi = f"{p['where_vi']} có {nA} {A} và một số {B}. Đếm được tất cả {F} {feat}. Hỏi có tất cả bao nhiêu cái đầu?"
    en = f"{p['where_en']} there are {nA} {p['a_en']} and some {p['b_en']}, with {F} {p['feat_en']} altogether. How many heads are there?"
    return make("arithmetic", vi, en, opts, idx, expl)


def k_last_round(p, t):
    """Ví dụ 2: cùng điểm sau lượt cuối, suy ra thứ tự trước lượt cuối."""
    names, pts, final = p["names"], p["points"], p["final"]
    if len(set(pts)) != len(pts) or any(q >= final for q in pts):
        raise BuildError("last_round")
    before = {n: final - q for n, q in zip(names, pts)}
    order = sorted(names, key=lambda n: -before[n])
    ans = ", ".join(order)
    rng = random.Random(p.get("seed", 5))
    wrong = [", ".join(reversed(order)), ", ".join(names)]
    for _ in range(300):
        if len({w for w in wrong if w != ans}) >= 4:
            break
        perm = names[:]
        rng.shuffle(perm)
        wrong.append(", ".join(perm))
    opts, idx = place(ans, wrong, t)
    scored = ", ".join(f"{n} được {q} điểm" for n, q in zip(names, pts))
    expl = [
        "Sau lượt cuối mọi bạn có cùng số điểm, nên bạn được ít điểm ở lượt cuối thì trước lượt đó phải có nhiều điểm hơn.",
        f"Chẳng hạn cuối cùng mỗi bạn có {final} điểm thì trước lượt cuối: "
        + "; ".join(f"{n} có {final} − {q} = {before[n]}" for n, q in zip(names, pts)) + ".",
        f"Xếp từ nhiều điểm đến ít điểm: {ans}.",
    ]
    vi = (f"{join_vi(names)} cùng chơi một trò chơi. Ở lượt chơi cuối cùng, {scored}. Sau lượt đó, cả {len(names)} bạn có số điểm bằng nhau. "
          "Trước lượt chơi cuối cùng, thứ tự các bạn từ nhiều điểm nhất đến ít điểm nhất là:")
    en = (f"{', '.join(names)} play a game. In the last round they score {', '.join(map(str, pts))} points respectively, "
          "and afterwards all of them have the same total. Before the last round, what was their order from most to fewest points?")
    return make("logic", vi, en, opts, idx, expl)


def k_split_sums(p, t):
    """Bài tập 2: chia các thẻ thành hai tổng, tìm hiệu nhỏ nhất."""
    n, a, b = p["n"], p["a"], p["b"]
    rest = [x for x in range(1, n + 1) if x not in (a, b)]
    total = n * (n + 1) // 2
    best = None
    for k in range(1, len(rest)):
        for combo in itertools.combinations(rest, k):
            d = abs(total - 2 * (a + sum(combo)))
            if best is None or d < best[0]:
                best = (d, combo)
    ans, combo = best
    g1 = [a, *combo]
    g2 = [b, *[x for x in rest if x not in combo]]
    opts, idx = numeric(ans, t, mistakes=[ans + 1, ans + 2, ans + 3, abs(a - b)], lo=0)
    parity = ("lẻ nên không thể chia thành hai phần bằng nhau: hiệu ít nhất là 1" if total % 2
              else "chẵn nên có thể thử chia thành hai phần bằng nhau")
    expl = [
        f"Mỗi thẻ được cộng đúng một lần, nên hai kết quả cộng lại luôn bằng 1 + 2 + … + {n} = {total}.",
        f"{total} là số {parity}.",
        f"Chia được như sau: {' + '.join(map(str, g1))} = {sum(g1)} và {' + '.join(map(str, g2))} = {sum(g2)}; hiệu bằng {ans}.",
    ]
    vi = (f"Bi có {n} tấm thẻ ghi các số từ 1 đến {n}. Bi lấy thẻ số {a} cộng với một vài thẻ khác, rồi lấy thẻ số {b} "
          "cộng với tất cả các thẻ còn lại. Hiệu nhỏ nhất có thể giữa hai kết quả là bao nhiêu?")
    en = (f"Bi has {n} cards numbered 1 to {n}. He adds card {a} to some other cards, and card {b} to all the remaining cards. "
          "What is the smallest possible difference between the two results?")
    return make("arithmetic", vi, en, opts, idx, expl)


SPOT_SLOTS = [(-24, -12), (0, -26), (24, -12), (-34, 6), (34, 6), (-10, 2), (12, 0), (0, 16)]


def mushroom(cx, base_y, spots, shade):
    top = base_y - 70
    return "".join([
        f'<rect x="{cx - 14}" y="{top + 8}" width="28" height="62" rx="11" fill="#f8fafc" stroke="{INK}" stroke-width="2.5"/>',
        f'<path d="M {cx - 54} {top + 18} Q {cx - 54} {top - 48} {cx} {top - 48} Q {cx + 54} {top - 48} {cx + 54} {top + 18} Z" '
        f'fill="{shade}" stroke="{INK}" stroke-width="2.5"/>',
        *(f'<circle cx="{cx + dx}" cy="{top + dy - 4}" r="7" fill="#ffffff" stroke="{INK}" stroke-width="1.5"/>'
          for dx, dy in SPOT_SLOTS[:spots]),
    ])


def k_mushrooms(p, t):
    """Bài tập 3: số đốm mặt trước = mặt sau; đếm số chú lùn bị ướt."""
    spots, N = p["spots"], p["dwarfs"]
    front = sum(spots)
    total = 2 * front
    wet = N - total
    if wet <= 0:
        raise BuildError("mushrooms")
    opts, idx = numeric(wet, t, mistakes=[N - front, wet + 2, wet - 1], lo=0)
    gap = 600 / len(spots)
    shades = ["#e63946", "#fb8500", "#8338ec", "#2a9d8f", "#3a86ff"]
    body = "".join(mushroom(gap * (i + 0.5), 175, s, shades[i % len(shades)]) for i, s in enumerate(spots))
    expl = [
        "Đếm đốm ở mặt trước từng cây nấm: " + ", ".join(map(str, spots)) + f"; cộng lại được {front} đốm.",
        f"Mặt sau có số đốm giống mặt trước nên mỗi cây có gấp đôi: tất cả {front} + {front} = {total} đốm, tức là {total} chỗ trú mưa.",
        f"Có {N} chú lùn nên số chú bị ướt là {N} − {total} = {wet}.",
    ]
    vi = (f"Mỗi cây nấm che mưa được cho số chú lùn đúng bằng số đốm trên cây nấm đó. Hình vẽ cho thấy mặt trước của {len(spots)} cây nấm; "
          f"mặt sau của mỗi cây có số đốm giống hệt mặt trước. Có {N} chú lùn đang tìm chỗ trú mưa. Hỏi có bao nhiêu chú lùn bị ướt?")
    en = (f"Under each mushroom there is room for as many dwarfs as it has spots. The picture shows the front of {len(spots)} mushrooms; "
          f"the back of each one has the same number of spots. {N} dwarfs look for shelter from the rain. How many of them get wet?")
    return make("arithmetic", vi, en, opts, idx, expl, svg_doc(600, 190, body))


def k_jump_rest(p, t):
    """Bài tập 5: nhảy 1 phút rồi nghỉ; thời gian ít nhất để đủ số bước."""
    j, r, S = p["per_min"], p["rest"], p["steps"]
    k = -(-S // j)
    ans = k + (k - 1) * r
    opts, idx = numeric(ans, t, mistakes=[k * (1 + r), (k - 1) * (1 + r), ans + 1], fmt=lambda v: f"{v} phút")
    expl = [
        f"Mỗi phút nhảy được {j} bước. Sau {k - 1} phút nhảy mới được {(k - 1) * j} bước (< {S}), nên cần {k} phút nhảy.",
        f"Giữa {k} phút nhảy có {k - 1} lần nghỉ, mỗi lần {r} phút: {k - 1} × {r} = {(k - 1) * r} phút. Không cần nghỉ sau lần nhảy cuối.",
        f"Thời gian ít nhất: {k} + {(k - 1) * r} = {ans} phút.",
    ]
    vi = (f"Một chú thỏ nhảy {j} bước trong 1 phút rồi nghỉ {r} phút, sau đó lại nhảy {j} bước trong 1 phút rồi nghỉ {r} phút, "
          f"cứ như vậy. Hỏi sau ít nhất bao nhiêu phút thì thỏ nhảy được {S} bước?")
    en = (f"A rabbit hops {j} steps in 1 minute, then rests {r} minutes, then hops {j} steps in 1 minute and rests {r} minutes, and so on. "
          f"What is the least number of minutes after which it can have made {S} hops?")
    return make("measurement", vi, en, opts, idx, expl)


def k_window_sum(p, t):
    """Bài tập 8: hình vuông 2×2 có tổng lớn hơn T; số nào chắc chắn có mặt."""
    R, C, T = p["rows"], p["cols"], p["more_than"]
    val = lambda r, c: r * C + c + 1  # noqa: E731
    windows = {}
    for r in range(R - 1):
        for c in range(C - 1):
            windows[(r, c)] = [val(r, c), val(r, c + 1), val(r + 1, c), val(r + 1, c + 1)]
    big = [cells for cells in windows.values() if sum(cells) > T]
    if not big:
        raise BuildError("window_sum: none")
    common = set(big[0]).intersection(*map(set, big[1:]))
    hits = [o for o in p["options"] if o in common]
    if len(hits) != 1:
        raise BuildError(f"window_sum hits {hits}")
    ans = hits[0]
    opts, idx = sorted_options(ans, p["options"])
    row_max = []
    for r in range(R - 2):
        best = max((cells for (rr, _), cells in windows.items() if rr == r), key=sum)
        row_max.append(f"hàng {r + 1}–{r + 2}: lớn nhất {' + '.join(map(str, best))} = {sum(best)}")
    expl = [
        f"Ô vuông 2 × 2 càng nằm thấp, càng sang phải thì tổng càng lớn. Ở các hàng trên: {'; '.join(row_max)} — đều không lớn hơn {T}.",
        "Ở hai hàng dưới cùng, các hình vuông có tổng lớn hơn " + str(T) + ": "
        + "; ".join(f"{' + '.join(map(str, c))} = {sum(c)}" for c in big) + ".",
        f"Số có mặt trong mọi hình vuông đó và có trong các đáp án là {ans}.",
    ]
    cell = 50
    x0 = (600 - C * cell) / 2
    body = []
    for r in range(R):
        for c in range(C):
            body.append(f'<rect x="{x0 + c * cell}" y="{10 + r * cell}" width="{cell}" height="{cell}" fill="#fffbea" stroke="{INK}" stroke-width="2"/>')
            body.append(text(x0 + (c + 0.5) * cell, 10 + (r + 0.5) * cell, str(val(r, c)), size=19))
    vi = (f"Bảng có {R} hàng, {C} cột ghi các số từ 1 đến {R * C}. Na chọn một hình vuông gồm 4 ô (2 hàng, 2 cột) "
          f"sao cho tổng 4 số trong đó lớn hơn {T}. Số nào chắc chắn có trong hình vuông của Na?")
    en = (f"A table with {R} rows and {C} columns contains the numbers 1 to {R * C}. Na chooses a 2-by-2 square of 4 cells "
          f"whose sum is greater than {T}. Which number is certainly in Na's square?")
    return make("logic", vi, en, opts, idx, expl, svg_doc(600, R * cell + 20, "".join(body)))


def k_short_money(p, t):
    """Bài tập 12: hai bạn đều thiếu tiền, góp lại vẫn thiếu."""
    a, b, A, B = p["short_a"], p["short_b"], p["name_a"], p["name_b"]
    cands = [P for P in range(max(a, b) + 1, a + b + 30) if (P - a) + (P - b) < P]
    hits = [o for o in p["options"] if o in cands]
    if len(hits) != 1:
        raise BuildError(f"short_money hits {hits}")
    ans = hits[0]
    opts, idx = sorted_options(ans, p["options"], fmt=lambda v: f"{v} nghìn đồng")
    expl = [
        f"Góp lại vẫn không đủ, nên số tiền {A} có phải ít hơn số tiền {B} còn thiếu (nếu không, {A} đưa cho {B} là {B} đủ tiền).",
        f"{B} thiếu {b} nghìn đồng nên {A} có ít hơn {b} nghìn đồng; mà {A} có tiền nên {A} có {ans - a} nghìn đồng.",
        f"Giá con gấu bông: {a} + {ans - a} = {ans} nghìn đồng. Kiểm tra: {B} có {ans - b} nghìn, hai bạn góp {ans - a + ans - b} nghìn, vẫn thiếu.",
    ]
    vi = (f"{A} muốn mua một con gấu bông nhưng còn thiếu {a} nghìn đồng. {B} cũng muốn mua con gấu bông đó nhưng còn thiếu {b} nghìn đồng. "
          f"Hai bạn góp hết tiền của mình lại nhưng vẫn chưa đủ. Biết mỗi bạn đều có một số tròn nghìn đồng. Con gấu bông giá bao nhiêu?")
    en = (f"{A} wants to buy a teddy bear but is {a} thousand dong short. {B} wants the same bear but is {b} thousand dong short. "
          "Together they still do not have enough. Each has a whole number of thousands. How much does the bear cost?")
    return make("logic", vi, en, opts, idx, expl)


def lcs_pair(a, b):
    dp = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(len(a) - 1, -1, -1):
        for j in range(len(b) - 1, -1, -1):
            dp[i][j] = dp[i + 1][j + 1] + 1 if a[i] == b[j] else max(dp[i + 1][j], dp[i][j + 1])
    i = j = 0
    seq = []
    while i < len(a) and j < len(b):
        if a[i] == b[j]:
            seq.append(a[i])
            i += 1
            j += 1
        elif dp[i + 1][j] >= dp[i][j + 1]:
            i += 1
        else:
            j += 1
    return dp[0][0], "".join(seq)


def k_lcs(p, t):
    """Bài tập 28: nối thẻ cùng chữ ở hai hàng, nhiều nhất bao nhiêu đoạn không cắt nhau."""
    top, bottom = p["top"], p["bottom"]
    if sorted(top) != sorted(bottom):
        raise BuildError("lcs rows must use the same cards")
    ans, seq = lcs_pair(top, bottom)
    opts, idx = numeric(ans, t, mistakes=[ans + 1, ans - 1, len(top)], lo=1)
    w, g = 44, 8
    body = []
    for row, word in enumerate((top, bottom)):
        x0 = (600 - len(word) * (w + g) + g) / 2 + (18 if row else 0)
        y = 15 + row * 105
        for k, ch in enumerate(word):
            x = x0 + k * (w + g)
            body.append(f'<rect x="{x:.1f}" y="{y}" width="{w}" height="{w}" rx="6" fill="#e0f2fe" stroke="{INK}" stroke-width="2"/>')
            body.append(text(x + w / 2, y + w / 2, ch, size=22))
    expl = [
        "Hai đoạn thẳng không cắt nhau khi các chữ được nối xuất hiện theo cùng một thứ tự ở cả hai hàng.",
        f"Ta tìm dãy chữ dài nhất có mặt theo đúng thứ tự trong cả “{top}” và “{bottom}”: chẳng hạn {'–'.join(seq)}.",
        f"Không có dãy {ans + 1} chữ nào như vậy, nên kẻ được nhiều nhất {ans} đoạn thẳng không cắt nhau.",
    ]
    spaced_top, spaced_bottom = " ".join(top), " ".join(bottom)
    vi = (f"Các tấm thẻ ở hàng trên xếp theo thứ tự {spaced_top}; các tấm thẻ ở hàng dưới xếp theo thứ tự {spaced_bottom}. "
          "Mỗi tấm thẻ ở hàng trên được nối với một tấm thẻ cùng chữ ở hàng dưới bằng một đoạn thẳng (mỗi thẻ nối nhiều nhất một lần). "
          "Có thể kẻ được nhiều nhất bao nhiêu đoạn thẳng không cắt nhau?")
    en = (f"The top row of cards reads {spaced_top} and the bottom row reads {spaced_bottom}. Each card may be joined by a straight segment "
          "to at most one card with the same letter in the other row. At most how many non-crossing segments can be drawn?")
    return make("logic", vi, en, opts, idx, expl, svg_doc(600, 180, "".join(body)))


def k_row_puzzle(p, t):
    """Ví dụ 3: xếp hàng + màu sắc, vét cạn mọi cách xếp."""
    items, colors = p["items"], p["colors"]
    answers, solutions = set(), 0
    for order in itertools.permutations(items):
        pos = {it: i for i, it in enumerate(order)}
        for cols in itertools.permutations(colors):
            col = dict(zip(items, cols))
            s = SimpleNamespace(pos=pos, col=col, who={c: it for it, c in col.items()}, n=len(items))
            if all(fn(s) for _, _, fn in p["clues"]):
                solutions += 1
                answers.add(col[p["ask"]])
    if len(answers) != 1:
        raise BuildError(f"row_puzzle answers {answers}")
    ans = answers.pop().capitalize()
    opts, idx = place_last(ans, [c.capitalize() for c in colors] + p["extra"], t)
    vi = p["intro_vi"] + " Biết: " + " ".join(c for c, _, _ in p["clues"]) + " " + p["ask_vi"]
    en = p["intro_en"] + " " + " ".join(c for _, c, _ in p["clues"]) + " " + p["ask_en"]
    return make("logic", vi, en, opts, idx, p["expl"])


def k_months(p, t):
    """Ví dụ 4: kì nghỉ nhiều tháng liền nhau, một tháng ít ngày nhất."""
    n, s, q = p["n"], p["shortest"], p["ask"]
    found = {}
    for start in range(12):
        for leap in (False, True):
            months = [(start + i) % 12 for i in range(n)]
            days = [MONTH_DAYS[m] + (1 if leap and m == 1 else 0) for m in months]
            if all(days[s] < days[i] for i in range(n) if i != s):
                found.setdefault(days[q], set()).add(start)
    if len(found) != 1:
        raise BuildError(f"months ambiguous {found}")
    ans = next(iter(found))
    starts = sorted(found[ans])
    options = ["28", "29", "30", "31", UNKNOWN_VI]
    spans = [f"{MONTH_VI[st]} đến {MONTH_VI[(st + n - 1) % 12]}" for st in starts]
    expl = [
        f"Tháng {ORD_VI[s]} phải ít ngày hơn từng tháng còn lại. Thử mọi cách chọn {n} tháng liền nhau: chỉ có kì nghỉ từ "
        + " hoặc từ ".join(spans) + " là thỏa mãn.",
        f"Trong cả hai trường hợp, tháng {ORD_VI[q]} của kì nghỉ đều có {ans} ngày.",
        "Mẹo: nhớ số ngày bằng nắm tay — các tháng ở “gò” có 31 ngày; tháng Hai có 28 hoặc 29 ngày.",
    ]
    vi = (f"Ở làng Cầu Vồng, học sinh có một kì nghỉ dài {n} tháng liền nhau. Biết tháng {ORD_VI[s]} của kì nghỉ có ít ngày hơn "
          f"mỗi tháng còn lại của kì nghỉ. Hỏi tháng {ORD_VI[q]} của kì nghỉ có bao nhiêu ngày?")
    en = (f"In Rainbow Village the school holiday lasts {n} consecutive months. Month number {s + 1} of the holiday has fewer days than "
          f"each of the other months. How many days does month number {q + 1} have?")
    return make("measurement", vi, en, options, options.index(str(ans)), expl)


def k_round_trip(p, t):
    """Bài tập 6: quãng đường đi và về bằng các bước dài khác nhau."""
    n1, L1, n2, L2, L3 = p["n1"], p["L1"], p["n2"], p["L2"], p["L3"]
    dist = n1 * L1
    rem = dist - n2 * L2
    if rem <= 0 or rem % L3:
        raise BuildError("round_trip")
    ans = rem // L3
    opts, idx = numeric(ans, t, mistakes=[dist // L3, rem, ans + n2, ans - 1])
    expl = [
        f"Quãng đường từ gốc cây đến hồ nước: {n1} × {L1} = {dist} m.",
        f"Lúc về, {n2} bước dài {L2} m đi được {n2} × {L2} = {n2 * L2} m; còn lại {dist} − {n2 * L2} = {rem} m.",
        f"Số bước dài {L3} m: {rem} : {L3} = {ans} bước.",
    ]
    vi = (f"Chú kangaroo đi từ gốc cây đến hồ nước bằng {n1} bước nhảy, mỗi bước dài {L1} m. Trên đường quay lại gốc cây, "
          f"kangaroo nhảy {n2} bước dài {L2} m và một số bước dài {L3} m. Hỏi kangaroo đã nhảy bao nhiêu bước dài {L3} m?")
    en = (f"A kangaroo goes from a tree to a pond in {n1} jumps of {L1} m. On the way back it makes {n2} jumps of {L2} m "
          f"and some jumps of {L3} m. How many {L3}-metre jumps does it make?")
    return make("measurement", vi, en, opts, idx, expl)


def k_chests(p, t):
    """Bài tập 9: hai hòm vàng thêm khác nhau mỗi ngày, khi nào bằng nhau."""
    a0, da, b0, db = p["a0"], p["da"], p["b0"], p["db"]
    day = next((d for d in range(1, 200) if a0 + da * d == b0 + db * d), None)
    if day is None:
        raise BuildError("chests never equal")
    gap, close = a0 - b0, db - da
    opts, idx = numeric(day, t, mistakes=[gap, gap // db, day + 1, day * 2])
    expl = [
        f"Lúc đầu hòm trái nhiều hơn hòm phải {a0} − {b0} = {gap} đồng vàng.",
        f"Mỗi ngày hòm phải được thêm nhiều hơn hòm trái {db} − {da} = {close} đồng, nên khoảng cách giảm {close} đồng mỗi ngày.",
        f"Sau {gap} : {close} = {day} ngày hai hòm bằng nhau. Kiểm tra: {a0} + {da} × {day} = {a0 + da * day} và {b0} + {db} × {day} = {b0 + db * day}.",
    ]
    vi = (f"Tên cướp biển có hai cái hòm. Hòm bên trái có {a0} đồng vàng, hòm bên phải có {b0} đồng vàng. Bắt đầu từ ngày mai, "
          f"mỗi ngày hắn bỏ thêm {da} đồng vàng vào hòm bên trái và {db} đồng vàng vào hòm bên phải. Hỏi sau bao nhiêu ngày thì số đồng vàng ở hai hòm bằng nhau?")
    en = (f"A pirate has two chests: the left one holds {a0} gold coins and the right one {b0}. From tomorrow, each day he adds {da} coins to the left "
          f"chest and {db} coins to the right chest. After how many days will both chests hold the same number of coins?")
    return make("arithmetic", vi, en, opts, idx, expl)


def k_baskets(p, t):
    """Bài tập 13: chuyển cà rốt giữa hai giỏ, tìm hiệu ban đầu."""
    m, d = p["move"], p["diff_after"]
    D = d + 2 * m
    opts, idx = numeric(D, t, mistakes=[d + m, d, D + m, D - 1])
    expl = [
        f"Khi chuyển {m} củ từ giỏ to sang giỏ nhỏ: giỏ to bớt {m} củ và giỏ nhỏ thêm {m} củ.",
        f"Vì vậy khoảng cách giữa hai giỏ giảm đi {m} + {m} = {2 * m} củ.",
        f"Lúc đầu giỏ to nhiều hơn giỏ nhỏ: {d} + {2 * m} = {D} củ.",
        f"Chú ý: không phải {d} + {m} = {d + m}, vì giỏ nhỏ cũng được thêm củ.",
    ]
    vi = (f"Thỏ có hai giỏ cà rốt: giỏ to và giỏ nhỏ. Thỏ lấy {m} củ cà rốt từ giỏ to bỏ sang giỏ nhỏ. Khi đó, giỏ to vẫn nhiều hơn giỏ nhỏ {d} củ. "
          "Hỏi lúc đầu giỏ to nhiều hơn giỏ nhỏ bao nhiêu củ cà rốt?")
    en = (f"A rabbit has a big and a small basket of carrots. It moves {m} carrots from the big basket to the small one. "
          f"Now the big basket still has {d} more carrots than the small one. At first, how many more carrots did the big basket have?")
    return make("arithmetic", vi, en, opts, idx, expl)


def k_pouch(p, t):
    """Bài tập 16: kangaroo con trong túi chỉ lộ đầu và 2 chân trước."""
    A, B, T = p["adults"], p["babies"], p["tails"]
    inside = A + B - T
    if not 0 < inside < B:
        raise BuildError("pouch")
    ans = 4 * A + 4 * (B - inside) + 2 * inside
    opts, idx = numeric(ans, t, mistakes=[4 * (A + B), 4 * A + 4 * (B - inside), ans + 2, ans - 4], step=2)
    expl = [
        f"Kangaroo trong túi không lộ đuôi. Có {A} + {B} = {A + B} con mà chỉ thấy {T} cái đuôi, nên có {A + B} − {T} = {inside} con đang ở trong túi.",
        f"Thấy chân của {A} con mẹ: {A} × 4 = {4 * A}; của {B - inside} con đang chạy: {B - inside} × 4 = {4 * (B - inside)}; "
        f"của {inside} con trong túi: {inside} × 2 = {2 * inside}.",
        f"Tổng số chân nhìn thấy: {4 * A} + {4 * (B - inside)} + {2 * inside} = {ans}.",
    ]
    vi = (f"Bin nhìn thấy {A} con kangaroo mẹ và {B} con kangaroo con. Một số kangaroo con đang ở trong túi mẹ: Bin chỉ thấy đầu và 2 chân trước của chúng. "
          f"Các kangaroo con còn lại đang chạy nhảy quanh mẹ. Bin thấy tất cả {T} cái đuôi. Hỏi Bin thấy tất cả bao nhiêu cái chân?")
    en = (f"Bin sees {A} mother kangaroos and {B} baby kangaroos. Some babies are in their mothers' pouches, showing only the head and 2 front legs. "
          f"The other babies hop around. Bin sees {T} tails in total. How many legs does Bin see?")
    return make("arithmetic", vi, en, opts, idx, expl)


def fold_cut_svg(folds, cut, at):
    states = [(1.0, 1.0)]
    for f in folds:
        w, h = states[-1]
        states.append((w / 2, h) if f == "V" else (w, h / 2))
    slot = 600 / len(states)
    bw, bh = min(slot - 50, 120), 150
    body = []
    for i, (w, h) in enumerate(states):
        pw, ph = bw * w, bh * h
        x = slot * i + (slot - 34 - pw) / 2 + 4
        y = 22 + (bh - ph) / 2
        body.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{pw:.1f}" height="{ph:.1f}" fill="#fef3c7" stroke="{INK}" stroke-width="2"/>')
        if i < len(folds):
            if folds[i] == "V":
                body.append(line(x + pw / 2, y, x + pw / 2, y + ph, width=2, dash="6 5"))
            else:
                body.append(line(x, y + ph / 2, x + pw, y + ph / 2, width=2, dash="6 5"))
            body.append(text(slot * (i + 1) - 16, 22 + bh / 2, "→", size=26))
        elif cut == "V":
            cx = x + pw * at
            body.append(line(cx, y - 6, cx, y + ph + 6, width=3, color="#e63946", dash="7 4"))
            body.append(scissors(cx, y - 18))
        else:
            cy = y + ph * at
            body.append(line(x - 6, cy, x + pw + 6, cy, width=3, color="#e63946", dash="7 4"))
            body.append(scissors(x + pw + 18, cy - 4))
    return svg_doc(600, bh + 45, "".join(body))


def k_fold_cut(p, t):
    """Bài tập 26: gấp giấy nhiều lần rồi cắt một nhát thẳng."""
    folds, cut, at = p["folds"], p["cut"], p["at"]
    relevant = [f for f in folds if f == cut]
    length, lines = 1.0, {at}
    for _ in reversed(relevant):
        lines |= {2 * length - x for x in lines}
        length *= 2
    ans = len(lines) + 1
    opts, idx = numeric(ans, t, mistakes=[len(folds) + 2, 2 ** len(folds) + 1, ans + 1, ans - 1], lo=2)
    word_vi = {"V": "theo đường dọc", "H": "theo đường ngang"}
    word_en = {"V": "vertically", "H": "horizontally"}
    other = len(folds) - len(relevant)
    seq = " → ".join(str(2 ** k) for k in range(len(relevant) + 1))
    expl = [
        f"Đường cắt {'dọc' if cut == 'V' else 'ngang'} chỉ được “nhân đôi” khi mở một nếp gấp song song với nó; "
        f"{'có ' + str(other) + ' nếp gấp vuông góc với đường cắt, chúng không làm tăng số đường cắt.' if other else 'mọi nếp gấp đều song song với đường cắt.'}",
        f"Mở {len(relevant)} nếp gấp song song, số đường cắt trên tờ giấy là: {seq}.",
        f"{len(lines)} đường cắt song song chạy suốt tờ giấy chia nó thành {len(lines)} + 1 = {ans} mảnh.",
    ]
    vi = (f"Na gấp đôi một tờ giấy hình chữ nhật {len(folds)} lần như hình vẽ ("
          + ", rồi ".join(word_vi[f] for f in folds)
          + "; nét đứt đen là đường gấp), sau đó cắt một nhát thẳng theo đường nét đứt đỏ ở hình cuối. Mở tờ giấy ra, Na được bao nhiêu mảnh giấy?")
    en = (f"Na folds a rectangular sheet in half {len(folds)} times (" + ", then ".join(word_en[f] for f in folds)
          + ") and makes one straight cut along the red dashed line. How many pieces of paper does she get after unfolding?")
    return make("spatial", vi, en, opts, idx, expl, fold_cut_svg(folds, cut, at))


def k_pinocchio(p, t):
    """Bài tập 7: nói dối mũi dài thêm, nói thật mũi ngắn lại; tìm số lần nói dối."""
    L0, n, g, s, Lf = p["start"], p["talks"], p["lie"], p["truth"], p["end"]
    sols = [x for x in range(n + 1) if L0 + g * x - s * (n - x) == Lf]
    if len(sols) != 1:
        raise BuildError("pinocchio")
    ans = sols[0]
    one = L0 + g - s * (n - 1)
    opts, idx = numeric(ans, t, mistakes=[n - ans, ans + 1, (Lf - L0) // g], lo=0)
    expl = [
        f"Nếu nói dối 1 lần và nói thật {n - 1} lần, mũi dài {L0} + {g} − {s} × {n - 1} = {one} cm.",
        f"Mỗi lần đổi một câu nói thật thành nói dối, mũi dài thêm {g} + {s} = {g + s} cm.",
        f"Từ {one} cm đến {Lf} cm cần thêm {Lf - one} cm, tức là {(Lf - one) // (g + s)} lần đổi. Vậy Pinocchio nói dối {ans} lần.",
        f"Kiểm tra: {L0} + {g} × {ans} − {s} × {n - ans} = {Lf} cm.",
    ]
    vi = (f"Mỗi lần Pinocchio nói dối, mũi cậu dài thêm {g} cm; mỗi lần nói thật, mũi ngắn đi {s} cm. Lúc đầu mũi dài {L0} cm. "
          f"Pinocchio nói {n} câu, mỗi câu là nói thật hoặc nói dối. Sau đó mũi dài {Lf} cm. Hỏi Pinocchio đã nói dối mấy lần?")
    en = (f"Each lie makes Pinocchio's nose {g} cm longer and each true sentence makes it {s} cm shorter. At first the nose is {L0} cm. "
          f"He says {n} sentences and then his nose is {Lf} cm long. How many times did he lie?")
    return make("arithmetic", vi, en, opts, idx, expl)


def k_predictions(p, t):
    """Bài tập 10: đoán đúng được thưởng, đoán sai bị trừ; tổng thay đổi đã biết."""
    n, g, l, net = p["days"], p["gain"], p["loss"], p["net"]
    sols = [c for c in range(n + 1) if g * c - l * (n - c) == net]
    if len(sols) != 1:
        raise BuildError("predictions")
    ans = sols[0]
    opts, idx = numeric(ans, t, mistakes=[n - ans, ans + 1, ans - 1], lo=0)
    def outcome(c):
        v = g * c - l * (n - c)
        return f"được thêm {v} nhãn" if v >= 0 else f"bị mất {-v} nhãn"

    expl = [
        f"Thử số lần đoán đúng: đúng {ans - 1} lần thì {g} × {ans - 1} − {l} × {n - ans + 1}, tức là {outcome(ans - 1)}.",
        f"Đúng {ans} lần thì {g} × {ans} − {l} × {n - ans} = {net}: được thêm đúng {net} nhãn — khớp với đề bài.",
        f"Mỗi lần đoán đúng thêm làm thay đổi {g} + {l} = {g + l} nhãn, nên chỉ có một đáp án: {ans} lần.",
    ]
    vi = (f"Mỗi buổi tối, Bo đoán ngày mai trời nắng hay mưa. Đoán đúng, Bo được thưởng {g} nhãn dán; đoán sai, Bo phải trả lại {l} nhãn dán. "
          f"Sau {n} ngày, Bo có nhiều hơn lúc đầu đúng {net} nhãn dán. Hỏi Bo đã đoán đúng mấy lần?")
    en = (f"Every evening Bo guesses whether tomorrow will be sunny or rainy. A right guess wins {g} stickers; a wrong one costs {l}. "
          f"After {n} days Bo has exactly {net} more sticker(s) than at the start. How many right guesses did he make?")
    return make("logic", vi, en, opts, idx, expl)


def k_consecutive(p, t):
    """Bài tập 14: cho bi làm đảo thứ tự, ba số liên tiếp."""
    (A, B, C), T, k = p["names"], p["total"], p["give"]
    if k != 2:
        raise BuildError("consecutive: explanation assumes give=2")
    sols = [(a, b, T - a - b) for a in range(1, T) for b in range(a + 1, T)
            if T - a - b > b and (T - a - b) - k < b < a + k]
    bs = {s[1] for s in sols}
    if len(bs) != 1:
        raise BuildError(f"consecutive {sols}")
    a, b, c = sols[0]
    opts, idx = numeric(b, t, mistakes=[T // 3 + 1 if T % 3 else T // 3 - 1, b + 2, b - 2])
    expl = [
        f"{A} chỉ được thêm {k} viên mà đã nhiều hơn {B}, nên lúc đầu {A} chỉ kém {B} đúng 1 viên.",
        f"{C} chỉ bớt {k} viên mà đã ít hơn {B}, nên lúc đầu {C} chỉ hơn {B} đúng 1 viên.",
        f"Ba số liên tiếp có tổng {T}: {a} + {b} + {c} = {T}. Vậy {B} có {b} viên bi.",
    ]
    vi = (f"{A}, {B} và {C} có tất cả {T} viên bi. {A} có ít bi hơn {B}, {B} có ít bi hơn {C}. Nếu {C} cho {A} {k} viên bi "
          f"thì {C} có ít bi hơn {B} và {B} có ít bi hơn {A}. Hỏi {B} có bao nhiêu viên bi?")
    en = (f"{A}, {B} and {C} have {T} marbles altogether. {A} has fewer than {B}, and {B} has fewer than {C}. If {C} gives {A} {k} marbles, "
          f"then {C} has fewer than {B} and {B} has fewer than {A}. How many marbles does {B} have?")
    return make("logic", vi, en, opts, idx, expl)


def k_ratios(p, t):
    """Bài tập 17: chuỗi so sánh “gấp … lần”."""
    val = {p["rel"][0][2]: Fraction(1)}
    for _ in range(len(p["rel"]) + 1):
        for x, m, y in p["rel"]:
            if y in val and x not in val:
                val[x] = val[y] * m
            if x in val and y not in val:
                val[y] = val[x] / m
    r = val[p["a"]] / val[p["b"]]
    if r.denominator != 1:
        raise BuildError("ratios not whole")
    ans = int(r)
    opts, idx = numeric(ans, t, mistakes=p["mistakes"])
    vi = "Trong khu rừng vui vẻ: " + " ".join(f"{x} vui gấp {m} lần {y}." for x, m, y in p["rel"]) + f" Hỏi {p['a']} vui gấp mấy lần {p['b']}?"
    en = "In the happy forest: " + " ".join(f"{x} is {m} times as happy as {y}." for x, m, y in p["rel"]) + f" How many times as happy as {p['b']} is {p['a']}?"
    return make("logic", vi, en, opts, idx, p["expl"])


def k_frogs(p, t):
    """Bài tập 19: ba con chim nói về số ếch."""
    (P, H, K), lo, hi = p["names"], p["at_least"], p["at_most"]
    sols = [(a, b, c) for a in range(30) for b in range(30) for c in range(30) if a >= lo and a < b < c and c <= hi]
    totals = {sum(s) for s in sols}
    if len(totals) != 1:
        raise BuildError("frogs")
    a, b, c = sols[0]
    ans = a + b + c
    opts, idx = numeric(ans, t, mistakes=[lo + hi, ans - 1, ans + 1, 3 * hi])
    bubbles = [
        (P, ["Tớ bắt được", f"ít nhất {lo} con ếch."]),
        (H, ["Tớ bắt được nhiều", f"ếch hơn {P} nhưng", f"ít hơn {K}."]),
        (K, ["Tớ bắt được", f"nhiều nhất {hi} con ếch."]),
    ]
    body = []
    for i, (name, lines_) in enumerate(bubbles):
        cx = 100 + i * 200
        body.append(f'<rect x="{cx - 88}" y="8" width="176" height="{24 + 20 * len(lines_)}" rx="20" fill="#ffffff" stroke="{INK}" stroke-width="2"/>')
        body.append(poly([(cx - 10, 30 + 20 * len(lines_)), (cx + 12, 30 + 20 * len(lines_)), (cx + 2, 112)], "#ffffff", width=2))
        for k, s in enumerate(lines_):
            body.append(text(cx, 30 + k * 20, s, size=14, weight="normal"))
        body.append(f'<ellipse cx="{cx - 8}" cy="160" rx="34" ry="20" fill="#e5e7eb" stroke="{INK}" stroke-width="2"/>')
        body.append(f'<circle cx="{cx + 22}" cy="128" r="14" fill="#e5e7eb" stroke="{INK}" stroke-width="2"/>')
        body.append(poly([(cx + 34, 122), (cx + 62, 130), (cx + 34, 136)], "#fbbf24", width=1.5))
        body.append(f'<circle cx="{cx + 26}" cy="124" r="2.5" fill="{INK}"/>')
        body.append(text(cx - 6, 196, name, size=15))
    expl = [
        f"{H} bắt được nhiều hơn {P} và ít hơn {K}, nên {P} < {H} < {K}.",
        f"{P} bắt được ít nhất {lo} con, {K} bắt được nhiều nhất {hi} con; ba số khác nhau tăng dần chỉ có thể là {a}, {b}, {c}.",
        f"Cả ba bắt được {a} + {b} + {c} = {ans} con ếch.",
    ]
    vi = f"Ba con chim {P}, {H} và {K} đi bắt ếch và nói như trong hình. Cả ba đều nói thật. Hỏi ba con chim bắt được tất cả bao nhiêu con ếch?"
    en = (f"Three birds talk about the frogs they caught. {P}: “I caught at least {lo}.” {H}: “I caught more than {P} but fewer than {K}.” "
          f"{K}: “I caught at most {hi}.” All tell the truth. How many frogs did they catch altogether?")
    return make("logic", vi, en, opts, idx, expl, svg_doc(600, 210, "".join(body)))


def k_class_size(p, t):
    """Bài tập 21: sĩ số trong khoảng, nam gấp k lần nữ; tổng chữ số."""
    lo, hi, r = p["lo"], p["hi"], p["ratio"]
    sizes = [n for n in range(lo, hi + 1) if n % (r + 1) == 0]
    sums = {n: sum(map(int, str(n))) for n in sizes}
    hits = [o for o in p["options"] if o in sums.values()]
    if len(hits) != 1:
        raise BuildError(f"class_size hits {hits}")
    ans = hits[0]
    opts, idx = sorted_options(ans, p["options"])
    expl = [
        f"Số nam gấp {r} lần số nữ, nên cả lớp gấp {r + 1} lần số nữ: sĩ số chia hết cho {r + 1}.",
        f"Từ {lo} đến {hi}, các số chia hết cho {r + 1} là: {', '.join(map(str, sizes))}.",
        "Tổng các chữ số tương ứng: " + ", ".join(f"{n} → {sums[n]}" for n in sizes) + f". Trong các đáp án chỉ có {ans}.",
    ]
    vi = (f"Số học sinh của một lớp nằm trong khoảng từ {lo} đến {hi}. Số học sinh nam gấp {r} lần số học sinh nữ. "
          "Hỏi tổng các chữ số của số học sinh cả lớp là bao nhiêu?")
    en = (f"A class has between {lo} and {hi} pupils. There are {r} times as many boys as girls. "
          "What is the sum of the digits of the number of pupils?")
    return make("arithmetic", vi, en, opts, idx, expl)


def k_squares_rect(p, t):
    """Bài tập 30: hình chữ nhật ghép từ các hình vuông."""
    mode = p["mode"]
    if mode == "big":
        Pb = p["perimeter"]
        if Pb % 4 or (Pb // 4) % 3:
            raise BuildError("squares big")
        s = Pb // 4
        a = s // 3
        W, H = s + 2 * a, s
        squares = [(0, 0, s, True), (s, 0, a, False), (s + a, 0, a, False), (s, a, 2 * a, False)]
        vi = (f"Một hình chữ nhật được ghép từ 4 hình vuông như hình vẽ: một hình vuông lớn màu xám, hai hình vuông nhỏ bằng nhau và một hình vuông vừa. "
              f"Chu vi hình vuông xám là {Pb} cm. Tính chu vi hình chữ nhật.")
        en = (f"A rectangle is made of 4 squares as shown: a big grey square, two equal small squares and a medium square. "
              f"The grey square has perimeter {Pb} cm. What is the perimeter of the rectangle?")
        expl = [
            f"Cạnh hình vuông xám: {Pb} : 4 = {s} cm.",
            "Hai hình vuông nhỏ đặt cạnh nhau dài bằng cạnh hình vuông vừa, nên cạnh hình vuông vừa gấp đôi cạnh hình vuông nhỏ.",
            f"Bên phải, một cạnh nhỏ + một cạnh vừa = 3 cạnh nhỏ = {s} cm, nên cạnh nhỏ là {s} : 3 = {a} cm, cạnh vừa là {2 * a} cm.",
            f"Hình chữ nhật dài {s} + {2 * a} = {W} cm, rộng {H} cm; chu vi: ({W} + {H}) × 2 = {2 * (W + H)} cm.",
        ]
        mistakes = [4 * W, Pb + 4 * a, 2 * (W + H) - 4, 2 * (W + H) + 8]
    else:
        Ps = p["perimeter"]
        if Ps % 4:
            raise BuildError("squares small")
        a = Ps // 4
        s = 3 * a
        W, H = s + a, s
        squares = [(0, 0, s, False), (s, 0, a, True), (s, a, a, False), (s, 2 * a, a, False)]
        vi = (f"Một hình chữ nhật được ghép từ một hình vuông lớn và 3 hình vuông nhỏ bằng nhau xếp thành một cột như hình vẽ. "
              f"Chu vi hình vuông nhỏ màu xám là {Ps} cm. Tính chu vi hình chữ nhật.")
        en = (f"A rectangle is made of one big square and a column of 3 equal small squares as shown. "
              f"The grey small square has perimeter {Ps} cm. What is the perimeter of the rectangle?")
        expl = [
            f"Cạnh hình vuông nhỏ: {Ps} : 4 = {a} cm.",
            f"Ba hình vuông nhỏ xếp chồng cao bằng cạnh hình vuông lớn: {a} × 3 = {s} cm.",
            f"Hình chữ nhật dài {s} + {a} = {W} cm, rộng {H} cm; chu vi: ({W} + {H}) × 2 = {2 * (W + H)} cm.",
        ]
        mistakes = [4 * s, Ps * 4, 2 * (W + H) - 6, 2 * (W + H) + 6]
    ans = 2 * (W + H)
    opts, idx = numeric(ans, t, mistakes=mistakes, step=2, fmt=lambda v: f"{v} cm")
    k = 200 / max(W, H)
    x0 = (600 - W * k) / 2
    body = []
    for x, y, side, grey in squares:
        body.append(f'<rect x="{x0 + x * k:.1f}" y="{10 + y * k:.1f}" width="{side * k:.1f}" height="{side * k:.1f}" '
                    f'fill="{"#6b7280" if grey else "#ffffff"}" stroke="{INK}" stroke-width="2.5"/>')
    return make("spatial", vi, en, opts, idx, expl, svg_doc(600, H * k + 20, "".join(body)))


def pyramid_cells(rows):
    return [(r, i) for r in range(rows) for i in range(r + 1)]


def pyramid_touch(a, b):
    (r1, i1), (r2, i2) = a, b
    if r1 == r2:
        return abs(i1 - i2) == 1
    if r2 == r1 + 1:
        return i2 in (i1, i1 + 1)
    if r1 == r2 + 1:
        return i1 in (i2, i2 + 1)
    return False


def k_pyramid(p, t):
    """Ví dụ 5: tháp khối vuông, hai khối cùng màu không chạm nhau."""
    rows, counts, pre, mark = p["rows"], dict(p["counts"]), dict(p["given"]), tuple(p["mark"])
    cells = pyramid_cells(rows)
    if sum(counts.values()) != len(cells):
        raise BuildError("pyramid counts")
    found = set()
    assign = {}

    def solve(k, left):
        if k == len(cells):
            found.add(assign[mark])
            return
        cell = cells[k]
        for color in counts:
            if left[color] == 0 or (cell in pre and pre[cell] != color):
                continue
            if any(pyramid_touch(cell, o) and assign.get(o) == color for o in cells[:k]):
                continue
            assign[cell] = color
            left[color] -= 1
            solve(k + 1, left)
            left[color] += 1
            del assign[cell]

    solve(0, dict(counts))
    if len(found) != 1:
        raise BuildError(f"pyramid answers {found}")
    ans = found.pop().capitalize()
    options = [c.capitalize() for c in counts] + [UNKNOWN_VI]
    size = 48
    body = []
    for r, i in cells:
        x = 300 - (r + 1) * size / 2 + i * size
        y = 12 + r * size
        body.append(f'<rect x="{x:.1f}" y="{y}" width="{size}" height="{size}" fill="#f8fafc" stroke="{INK}" stroke-width="2.5"/>')
        if (r, i) in pre:
            body.append(text(x + size / 2, y + size / 2, p["given_label"], size=22))
        if (r, i) == mark:
            body.append(f'<circle cx="{x + size / 2:.1f}" cy="{y + size / 2}" r="10" fill="{INK}"/>')
    count_txt = ", ".join(f"{n} khối {c}" for c, n in counts.items())
    vi = (f"Mi có {len(cells)} khối vuông: {count_txt}. Mi xếp cả {len(cells)} khối thành tháp như hình vẽ sao cho không có hai khối cùng màu nào "
          f"chạm nhau (đặt cạnh nhau trong một hàng, hoặc khối trên đặt lên khối dưới). Khối có chữ {p['given_label']} màu {next(iter(pre.values()))}. "
          "Hỏi khối có dấu chấm màu gì?")
    en = (f"Mi has {len(cells)} cubes: " + ", ".join(f"{n} {p['color_en'][c]}" for c, n in counts.items())
          + ". She builds the tower shown so that no two cubes of the same colour touch (side by side, or one on top of another). "
          f"The cube marked {p['given_label']} is {p['color_en'][next(iter(pre.values()))]}. What colour is the cube with the dot?")
    return make("spatial", vi, en, options, options.index(ans), p["expl"], svg_doc(600, rows * size + 24, "".join(body)))


def k_change(p, t):
    """Bài tập 11: trả tiền, nhận tiền thừa, tính số món đã mua."""
    n, v, c, q = p["notes"], p["note"], p["change"], p["price"]
    paid = n * v - c
    if paid % q:
        raise BuildError("change")
    ans = paid // q
    opts, idx = numeric(ans, t, mistakes=[n * v // q, ans + 1, ans - 1, (n * v + c) // q])
    expl = [
        f"Lan đưa {n} × {fmt_money(v)} = {fmt_money(n * v)}.",
        f"Được trả lại {fmt_money(c)}, nên tiền mua bút là {fmt_money(n * v)} − {fmt_money(c)} = {fmt_money(paid)}.",
        f"Mỗi chiếc {fmt_money(q)}: cộng dần {', '.join(fmt_money(q * k) for k in range(1, ans + 1))}. Vậy Lan mua {ans} chiếc.",
    ]
    vi = (f"Lan đưa cho cô bán hàng {n} tờ {fmt_money(v)} và được trả lại {fmt_money(c)}. Mỗi chiếc bút chì giá {fmt_money(q)}. "
          "Hỏi Lan đã mua bao nhiêu chiếc bút chì?")
    en = (f"Lan pays with {n} notes of {v:,} dong and gets {c:,} dong change. Each pencil costs {q:,} dong. How many pencils did she buy?")
    return make("measurement", vi, en, opts, idx, expl)


def k_grid_neighbors(p, t):
    """Bài tập 15: điền số vào bảng, tổng các ô kề với một số đã biết."""
    R, C, pre, X, S, ask = p["rows"], p["cols"], dict(p["given"]), p["x"], p["sum"], tuple(p["ask"])
    cells = [(r, c) for r in range(R) for c in range(C)]

    def nb(cell):
        r, c = cell
        return [(r + dr, c + dc) for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)) if 0 <= r + dr < R and 0 <= c + dc < C]

    found = set()
    for perm in itertools.permutations(range(1, R * C + 1)):
        g = dict(zip(cells, perm))
        if any(g[k] != v for k, v in pre.items()):
            continue
        at = next(k for k in cells if g[k] == X)
        if sum(g[n] for n in nb(at)) == S:
            found.add(g[ask])
    if len(found) != 1:
        raise BuildError(f"grid_neighbors {found}")
    ans = found.pop()
    free = [v for v in range(1, R * C + 1) if v not in pre.values()]
    opts, idx = sorted_options(ans, free) if len(free) == 5 else numeric(ans, t, lo=2)
    cell = 70
    x0 = (600 - C * cell) / 2
    body = []
    for r, c in cells:
        body.append(f'<rect x="{x0 + c * cell}" y="{10 + r * cell}" width="{cell}" height="{cell}" fill="#ffffff" stroke="{INK}" stroke-width="2.5"/>')
        label_ = str(pre[(r, c)]) if (r, c) in pre else ("?" if (r, c) == ask else "")
        if label_:
            body.append(text(x0 + (c + 0.5) * cell, 10 + (r + 0.5) * cell, label_, size=28, fill="#e63946" if label_ == "?" else INK))
    nums = ", ".join(map(str, range(1, R * C + 1)))
    vi = (f"Tí điền các số {nums} vào {R * C} ô của bảng (mỗi ô một số, không lặp lại). Số {next(iter(pre.values()))} đã được điền sẵn như hình. "
          f"Biết các số ở những ô kề (chung cạnh) với ô số {X} có tổng bằng {S}. Số nào được điền vào ô có dấu “?”?")
    en = (f"Ti writes the numbers {nums} into the {R * C} cells of the table, one in each cell; one number is already given. "
          f"The numbers in the cells sharing a side with the cell containing {X} add up to {S}. Which number goes in the cell with “?”?")
    return make("logic", vi, en, opts, idx, p["expl"], svg_doc(600, R * cell + 20, "".join(body)))


def k_bundle(p, t):
    """Bài tập 18: mua lẻ và mua theo hộp, mua được nhiều nhất bao nhiêu."""
    s, k, c, M = p["single"], p["pack"], p["pack_price"], p["money"]
    best = max(((b * k + (M - b * c) // s), b) for b in range(M // c + 1))
    ans, b = best
    alt_b = b - 1
    alt = alt_b * k + (M - alt_b * c) // s
    opts, idx = numeric(ans, t, mistakes=[M // s, (M // c) * k, ans + 1, ans + 2])
    expl = [
        f"Mua theo hộp rẻ hơn: {c} nghìn đồng được {k} chiếc (mua lẻ {k} chiếc mất {k * s} nghìn đồng).",
        f"Với {M} nghìn đồng mua {b} hộp hết {b * c} nghìn, được {b * k} chiếc; còn {M - b * c} nghìn mua thêm {(M - b * c) // s} chiếc lẻ.",
        f"Tổng: {b * k} + {(M - b * c) // s} = {ans} chiếc (nếu chỉ mua {alt_b} hộp thì được {alt} chiếc, ít hơn).",
    ]
    vi = (f"Một chiếc bút chì giá {s} nghìn đồng, nhưng một hộp {k} chiếc chỉ giá {c} nghìn đồng. "
          f"Với {M} nghìn đồng, Hà mua được nhiều nhất bao nhiêu chiếc bút chì?")
    en = (f"One pencil costs {s} thousand dong, but a box of {k} pencils costs only {c} thousand dong. "
          f"With {M} thousand dong, what is the largest number of pencils Ha can buy?")
    return make("arithmetic", vi, en, opts, idx, expl)


def k_jobs(p, t):
    """Bài tập 20: ba anh chị em, ba nghề, so sánh tuổi."""
    names, jobs = p["names"], p["jobs"]
    sols = []
    for jp in itertools.permutations(jobs):
        job = dict(zip(names, jp))
        for ap in itertools.permutations(range(len(names))):
            s = SimpleNamespace(job=job, who={j: n for n, j in job.items()}, age=dict(zip(names, ap)))
            if all(fn(s) for _, _, fn in p["clues"]):
                sols.append(s)
    assignments = {tuple(sorted(s.job.items())) for s in sols}
    if len(assignments) != 1:
        raise BuildError(f"jobs assignments {assignments}")
    job = sols[0].job
    truth = [fn(job) for _, _, fn in p["statements"]]
    if sum(truth) != 1:
        raise BuildError(f"jobs statements {truth}")
    ans = next(s for (s, _, _), ok in zip(p["statements"], truth) if ok)
    others = [s for (s, _, _), ok in zip(p["statements"], truth) if not ok]
    opts, idx = place_last(ans, others, t, last="Không có câu nào đúng")
    vi = p["intro_vi"] + " Biết: " + " ".join(c for c, _, _ in p["clues"]) + " Câu nào dưới đây đúng?"
    en = p["intro_en"] + " " + " ".join(c for _, c, _ in p["clues"]) + " Which statement is true?"
    return make("logic", vi, en, opts, idx, p["expl"])


def k_bus(p, t):
    """Bài tập 22: xe buýt, một nửa xuống, số người lên tăng dần."""
    on, inc, k = p["first"], p["inc"], p["arrive"]
    pas, board, rows = on, on, []
    for stop in range(2, k):
        if pas % 2:
            raise BuildError("bus odd")
        off = pas // 2
        board += inc
        rows.append(f"Trạm {stop}: có {pas} người, xuống {off}, còn {pas - off}; lên {board} → {pas - off + board} người.")
        pas = pas - off + board
    ans = pas
    opts, idx = numeric(ans, t, mistakes=[on + (on + inc) + (on + 2 * inc), ans + 1, ans - 2])
    expl = [f"Sau trạm 1 trên xe có {on} người.", *rows, f"Khi đến trạm {k}, trên xe có {ans} hành khách."]
    vi = (f"Ở trạm đầu tiên có {on} người lên một chiếc xe buýt trống. Ở mỗi trạm tiếp theo, một nửa số hành khách trên xe xuống xe, "
          f"rồi số người lên xe nhiều hơn số người lên ở trạm trước {inc} người. Hỏi khi xe vừa đến trạm thứ {k}, trên xe có bao nhiêu hành khách?")
    en = (f"At the first stop {on} people get on an empty bus. At every following stop half of the passengers get off, then {inc} more people "
          f"get on than at the previous stop. How many passengers are on the bus when it arrives at stop {k}?")
    return make("arithmetic", vi, en, opts, idx, expl)


def k_teams(p, t):
    """Bài tập 23: đủ người cho các đội, cần tuyển thêm bao nhiêu."""
    bt, gt, n, bR, gR = p["boys_team"], p["girls_team"], p["teams"], p["boys"], p["girls"]
    nb_, ng = bt * n - bR, gt * n - gR
    if nb_ < 0 or ng < 0:
        raise BuildError("teams")
    say = lambda b, g: f"{b} bạn nam và {g} bạn nữ"  # noqa: E731
    others = [say(ng, nb_), say(nb_, 0), say(nb_ - 1, ng), say(nb_, ng + 1), say(nb_ + 1, ng - 1)]
    last = f"Đã đủ người cho {n} đội"
    opts, idx = place_last(say(nb_, ng), others, t, last=last)
    expl = [
        f"{n} đội cần {bt} × {n} = {bt * n} bạn nam và {gt} × {n} = {gt * n} bạn nữ.",
        f"Cần tuyển thêm {bt * n} − {bR} = {nb_} bạn nam và {gt * n} − {gR} = {ng} bạn nữ.",
    ]
    vi = (f"Mỗi đội kéo co của trường gồm {bt} bạn nam và {gt} bạn nữ. Đã có {bR} bạn nam và {gR} bạn nữ đăng kí. "
          f"Nhà trường cần tuyển thêm bao nhiêu bạn để đủ người cho {n} đội?")
    en = (f"Each tug-of-war team has {bt} boys and {gt} girls. {bR} boys and {gR} girls have signed up. "
          f"How many more boys and girls are needed for {n} teams?")
    return make("arithmetic", vi, en, opts, idx, expl)


def k_flowers(p, t):
    """Bài tập 24: côn trùng đậu trên hoa, hơn một nửa số hoa trống."""
    N, r = p["flowers"], p["ratio"]
    group = r + 1
    max_busy = N - (N // 2 + 1)
    busy = [m for m in range(group, max_busy + 1, group)]
    if len(busy) != 1:
        raise BuildError(f"flowers {busy}")
    occ = busy[0]
    ans = occ // group * r
    opts, idx = numeric(ans, t, mistakes=[occ, occ // group, ans + r], lo=1)
    expl = [
        f"Cứ 1 con ong thì có {r} con bướm, nên các con đậu chia được thành từng nhóm {group} con: tổng số con là {group}, {2 * group}, {3 * group}, …",
        f"Hơn một nửa trong {N} bông không có con nào, tức ít nhất {N // 2 + 1} bông trống, nên nhiều nhất {max_busy} bông có con đậu.",
        f"Chỉ có thể là {occ} con: {occ // group} con ong và {ans} con bướm.",
    ]
    vi = (f"Trên một khóm hoa có {N} bông hoa. Một số con bướm và ong đến đậu, mỗi bông hoa có nhiều nhất một con. "
          f"Hơn một nửa số bông hoa không có con nào đậu. Số bướm gấp {r} lần số ong. Hỏi có bao nhiêu con bướm?")
    en = (f"A bush has {N} flowers. Some butterflies and bees land on them, at most one insect per flower. More than half of the flowers "
          f"have no insect. There are {r} times as many butterflies as bees. How many butterflies are there?")
    return make("logic", vi, en, opts, idx, expl)


def k_pair_sums(p, t):
    """Bài tập 25: biết tổng tuổi từng cặp."""
    (A, B, C), (ab, bc, ac) = p["names"], p["sums"]
    if (ab + bc + ac) % 2:
        raise BuildError("pair sums")
    total = (ab + bc + ac) // 2
    ages = {A: total - bc, B: total - ac, C: total - ab}
    if len(set(ages.values())) != 3:
        raise BuildError("pair ages")
    who = min(ages, key=ages.get) if p["ask"] == "min" else max(ages, key=ages.get)
    ans = ages[who]
    opts, idx = numeric(ans, t, mistakes=[total, ans + 1, ans - 1, max(ages.values()) if p["ask"] == "min" else min(ages.values())])
    expl = [
        f"Cộng ba tổng: {ab} + {bc} + {ac} = {ab + bc + ac}. Trong tổng này tuổi mỗi bạn được cộng hai lần.",
        f"Tổng tuổi ba bạn: {ab + bc + ac} : 2 = {total}.",
        f"{A}: {total} − {bc} = {ages[A]}; {B}: {total} − {ac} = {ages[B]}; {C}: {total} − {ab} = {ages[C]}.",
        f"Bạn {'nhỏ' if p['ask'] == 'min' else 'lớn'} tuổi nhất là {who}, {ans} tuổi.",
    ]
    word = "nhỏ tuổi nhất" if p["ask"] == "min" else "lớn tuổi nhất"
    vi = (f"Tổng số tuổi của {A} và {B} là {ab}, của {B} và {C} là {bc}, của {A} và {C} là {ac}. "
          f"Bạn {word} bao nhiêu tuổi?")
    en = (f"The ages of {A} and {B} add up to {ab}, of {B} and {C} to {bc}, and of {A} and {C} to {ac}. "
          f"How old is the {'youngest' if p['ask'] == 'min' else 'oldest'} of them?")
    return make("arithmetic", vi, en, opts, idx, expl)


def k_race(p, t):
    """Bài tập 29: bốn bạn thi chạy, suy luận thứ hạng."""
    names = p["names"]
    sols = []
    for order in itertools.permutations(names):
        rank = {n: i + 1 for i, n in enumerate(order)}
        if all(fn(rank) for _, _, fn in p["clues"]):
            sols.append(order)
    if len(sols) != 1:
        raise BuildError(f"race {sols}")
    ans = ", ".join(sols[0])
    rng = random.Random(p.get("seed", 3))
    wrong = [", ".join(reversed(sols[0]))]
    for _ in range(300):
        if len({w for w in wrong if w != ans}) >= 4:
            break
        perm = list(names)
        rng.shuffle(perm)
        wrong.append(", ".join(perm))
    opts, idx = place(ans, wrong, t)
    vi = (f"Bốn bạn {join_vi(names)} thi chạy, không có hai bạn nào về đích cùng lúc. Biết: " + " ".join(c for c, _, _ in p["clues"])
          + " Thứ tự về đích từ người về nhất đến người về cuối là:")
    en = (f"{', '.join(names)} run a race with no ties. " + " ".join(c for _, c, _ in p["clues"])
          + " What is the order from first to last?")
    return make("logic", vi, en, opts, idx, p["expl"])


def k_descent(p, t):
    """Bài tập 31: hạ độ cao đều đặn, tính thời gian."""
    H, d, sec = p["height"], p["drop"], p["every"]
    if H % d:
        raise BuildError("descent")
    total = H // d * sec
    per_min = d * 60 // sec
    opts, idx = numeric(total, t, mistakes=[total - 30, total + 30], step=30, lo=30, fmt=fmt_sec)
    full, rest = divmod(H, per_min)
    expl = [
        f"Cứ {sec} giây xuống {d} m, nên 1 phút ({60 // sec} lần {sec} giây) xuống {60 // sec} × {d} = {per_min} m.",
        f"{H} m = {' + '.join([str(per_min)] * full)}{f' + {rest}' if rest else ''} m: cần {full} phút"
        + (f" và thêm {rest // d} lần {sec} giây nữa." if rest else "."),
        f"Khinh khí cầu chạm đất sau {fmt_sec(total)}.",
    ]
    vi = (f"Một khinh khí cầu đang bay ở độ cao {H} m thì bắt đầu hạ xuống. Cứ {sec} giây, khinh khí cầu hạ xuống được {d} m. "
          "Hỏi sau bao lâu thì khinh khí cầu chạm đất?")
    en = (f"A hot-air balloon at a height of {H} m starts to come down, dropping {d} m every {sec} seconds. How long does it take to reach the ground?")
    return make("measurement", vi, en, opts, idx, expl)


def k_candy(p, t):
    """Bài tập 4 (nâng cao): so sánh tổng, tìm một số hạng còn thiếu."""
    a, b, more = p["nam"], p["viet_known"], p["more"]
    total_a = sum(a)
    total_b = total_a - more
    ans = total_b - sum(b)
    if ans <= 0:
        raise BuildError("candy")
    opts, idx = numeric(ans, t, mistakes=[total_a + more - sum(b), total_b, ans + 1, ans - more])
    expl = [
        f"Nam hứng được {' + '.join(map(str, a))} = {total_a} viên kẹo.",
        f"Việt hứng ít hơn Nam {more} viên: {total_a} − {more} = {total_b} viên.",
        f"Kẹo dâu và kẹo dừa của Việt: {' + '.join(map(str, b))} = {sum(b)} viên, nên kẹo nho là {total_b} − {sum(b)} = {ans} viên.",
    ]
    vi = (f"Trong cơn mưa kẹo, Nam hứng được {a[0]} viên kẹo dâu, {a[1]} viên kẹo dừa và {a[2]} viên kẹo nho. Việt hứng được {b[0]} viên kẹo dâu, "
          f"{b[1]} viên kẹo dừa và một số viên kẹo nho. Biết Nam hứng được nhiều hơn Việt {more} viên kẹo. Hỏi Việt hứng được bao nhiêu viên kẹo nho?")
    en = (f"In a candy rain Nam catches {a[0]} strawberry, {a[1]} coconut and {a[2]} grape candies. Viet catches {b[0]} strawberry, "
          f"{b[1]} coconut and some grape candies. Nam has {more} more candies than Viet. How many grape candies does Viet have?")
    return make("arithmetic", vi, en, opts, idx, expl)


# ================================================================== plans

def rule_vi(text_):
    return text_


EXAMS = [
    # ---------------------------------------------------------------- Đề 1
    [
        (a_count_shapes, dict(kind="triangle", counts={"triangle": 7, "circle": 5, "square": 4}, seed=11)),
        (a_dots, dict(dots=[3, 5, 2, 4, 6])),
        (a_day, dict(mode="yesterday->tomorrow", day=3)),
        (a_queue, dict(n=11, a=4, b=3, x="Lan", y="Minh")),
        (a_cake, dict(big=6, small=7, seed=3, who=("bà", "Grandma"))),
        (a_pattern, dict(unit=["circle", "triangle", "square"], shown=9, k=20)),
        (a_grid_missing, dict(n=5, missing=[(0, 1), (1, 3), (2, 2), (3, 0), (4, 4), (4, 2), (0, 4)])),
        (a_equalize, dict(x=7, y=19, a="An", b="Bình", item_vi="viên bi", item_en="marbles")),
        (b_balance, dict(k1=3, k2=2, e=0)),
        (b_symbols, dict(mode="chain", s1="star", n1=3, v1=4, s2="triangle", v2=7, ask=["triangle", "triangle", "star"])),
        (b_pizza, dict(pizzas=3, slices=6, people=8, each=2)),
        (b_half_grid, dict(rows=4, cols=6, colored=[(0, 0), (0, 3), (1, 1), (1, 4), (2, 2), (2, 5), (3, 0), (3, 3)])),
        (b_time, dict(h=2, m=30, delta=-210)),
        (b_encode, dict(grid=[["M", "E", "O", "T"], ["A", "H", "N", "C"], ["S", "I", "B", "U"], ["K", "R", "D", "L"]],
                        example="MEO", target="HOA", others=["HAO", "HOE", "NOA", "HOI"])),
        (b_glue, dict(cells=[(0, 1), (1, 0), (1, 1), (1, 2), (2, 1), (2, 2)])),
        (b_digits, dict(lo=10, hi=60, digits=[1, 3, 5])),
        (c_two_kinds, dict(n=12, total=17, a=1, b=2, ask="big", unit_vi="con lạc đà", feat_vi="bướu",
                           vi="Trong sở thú có 12 con lạc đà, mỗi con có 1 bướu hoặc 2 bướu. Tổng cộng có 17 cái bướu. Có bao nhiêu con lạc đà 2 bướu?",
                           en="A zoo has 12 camels, each with 1 or 2 humps, 17 humps in total. How many camels have 2 humps?")),
        (c_flags, dict(mode="length", n=9, gap=6)),
        (c_grid_paths, dict(rows=3, cols=4, blocked=[(1, 1)])),
        (c_frogs, dict(N=10, sang=3, listened=6)),
        (c_triangles, dict(cevians=2, horizontals=1)),
        (c_snail, dict(H=10, up=3, down=1)),
        (c_swaps, dict(cards=[3, 1, 2, 5, 4])),
        (c_age_cakes, dict(
            ages=[5, 6, 7, 8, 9], kids=["Hà", "Lan", "Minh", "Tùng", "Vy"], ask="Vy",
            rule=lambda a: a["Lan"] == a["Hà"] + 2 and a["Minh"] == a["Lan"] - 1 and a["Tùng"] == 9 and a["Vy"] != min(a.values()),
            vi="Năm bạn Hà, Lan, Minh, Tùng, Vy có cùng ngày sinh nhật; mỗi bạn có một chiếc bánh với cây nến ghi số tuổi. "
               "Lan hơn Hà 2 tuổi. Minh kém Lan 1 tuổi. Tùng lớn tuổi nhất. Vy không phải là bạn nhỏ tuổi nhất. Bánh nào là của Vy?",
            en="Ha, Lan, Minh, Tung and Vy share a birthday; each cake shows the child's age. Lan is 2 years older than Ha. Minh is 1 year younger than Lan. "
               "Tung is the oldest. Vy is not the youngest. Which cake is Vy's?",
            expl=lambda s: [
                "Tùng lớn tuổi nhất nên Tùng 9 tuổi. Hà, Minh, Lan là ba tuổi liên tiếp (Minh = Hà + 1, Lan = Hà + 2).",
                "Còn lại các tuổi 5, 6, 7, 8 cho Hà, Minh, Lan, Vy. Nếu Hà 6 tuổi thì Vy 5 tuổi là nhỏ nhất – không được.",
                f"Vậy Hà {s['Hà']}, Minh {s['Minh']}, Lan {s['Lan']}, Vy {s['Vy']} tuổi. Bánh của Vy có số {s['Vy']}.",
            ],
        )),
    ],
    # ---------------------------------------------------------------- Đề 2
    [
        (a_most_shape, dict(kind="circle", others=[4, 3, 5, 4], max=6, seed=21)),
        (a_midpoint, dict(a=18, b=46)),
        (a_clock, dict(h=4, m=0, add=90)),
        (a_attr, dict(
            seed=22, target=(2, 3, 1), others=[(1, 3, 1), (3, 2, 1), (2, 4, 1), (3, 4, 3)], noun="Lá cờ",
            rule=lambda c, tr, sq: c > 1 and tr == sq + 2,
            vi="Lá cờ của Bin có nhiều hơn 1 hình tròn, và số hình tam giác nhiều hơn số hình vuông đúng 2 hình. Lá cờ nào là của Bin?",
            en="Bin's flag has more than 1 circle, and exactly 2 more triangles than squares. Which flag is Bin's?",
            why="Lá cờ cần: số hình tròn lớn hơn 1, và số tam giác = số hình vuông + 2.",
        )),
        (a_weight, dict(total=25, mother=18, animal_vi="chó", animal_en="dog")),
        (a_ladybug_fly, dict(others=[4, 2, 5, 3], flyer=6)),
        (a_pattern, dict(unit=["star", "star", "heart", "circle"], shown=10, k=17)),
        (a_count_shapes, dict(kind="circle", counts={"circle": 8, "square": 5, "star": 4}, seed=23)),
        (b_paint, dict(rows=6, cols=5, rows_painted=[2, 5], cols_painted=["B", "D"])),
        (b_order, dict(
            items=["pink", "red", "green", "silver", "yellow"],
            relations=[("red", "yellow"), ("pink", "red"), ("green", "pink"), ("yellow", "silver")],
            ask="max",
            display={"pink": "Tháp hồng", "red": "Tháp đỏ", "green": "Tháp xanh lá", "silver": "Tháp bạc", "yellow": "Tháp vàng"},
            vi="Tháp vàng thấp hơn tháp đỏ. Tháp hồng cao hơn tháp đỏ nhưng thấp hơn tháp xanh lá. Tháp bạc thấp hơn tháp vàng. Tháp nào cao nhất?",
            en="The yellow tower is shorter than the red one. The pink tower is taller than the red but shorter than the green. The silver tower is shorter than the yellow. Which tower is the tallest?",
            expl=[
                "Xếp từ cao xuống thấp theo từng câu: hồng cao hơn đỏ, xanh lá cao hơn hồng → xanh lá > hồng > đỏ.",
                "Vàng thấp hơn đỏ, bạc thấp hơn vàng → đỏ > vàng > bạc.",
                "Ghép lại: xanh lá > hồng > đỏ > vàng > bạc. Tháp xanh lá cao nhất.",
            ],
        )),
        (b_cookies, dict(cookies=17, kids=5)),
        (b_calendar, dict(start=2, day=20, month=5)),
        (b_border, dict(example=2, ask=5)),
        (b_symbols, dict(mode="chain", s1="circle", n1=3, v1=4, s2="square", v2=6, ask=["square", "square", "circle"])),
        (b_rabbit, dict(days=7, carrots=10, cabbages=2, cab_total=8)),
        (b_half_grid, dict(rows=5, cols=4, colored=[(0, 1), (1, 3), (3, 0), (4, 2)])),
        (c_two_kinds, dict(n=12, total=34, a=2, b=4, ask="big", unit_vi="con", feat_vi="chân",
                           vi="Trong sân có gà và chó, tất cả 12 con. Đếm được 34 cái chân. Có bao nhiêu con chó?",
                           en="A yard has chickens and dogs, 12 animals and 34 legs in total. How many dogs are there?")),
        (c_trains, dict(n=25, k=10, m=16)),
        (c_cross, dict(nums=[1, 2, 4, 7, 8])),
        (c_witch, dict(apples=5, bananas=2)),
        (c_timespan, dict(sh=8, sm=15, eh=6, em=40)),
        (c_split, dict(
            T=10, names=["An", "Bình", "Chi"], ask="Chi",
            rule=lambda a, b, c: a < b and a < c and c == 2 * b,
            vi="Ba bạn An, Bình, Chi hái được tất cả 10 quả cam. Mỗi bạn hái được ít nhất 1 quả và không có hai bạn nào hái được số quả bằng nhau. "
               "An hái được ít nhất. Chi hái được gấp đôi Bình. Chi hái được bao nhiêu quả?",
            en="An, Binh and Chi picked 10 oranges, each at least 1 and all different. An picked the fewest. Chi picked twice as many as Binh. How many did Chi pick?",
            expl=lambda s: [
                "Chi gấp đôi Bình nên Bình + Chi = 3 phần (Bình 1 phần, Chi 2 phần), An = 10 − 3 phần.",
                "Thử Bình = 1: Chi 2, An 7 – An không ít nhất. Bình = 2: Chi 4, An 4 – trùng nhau. Bình = 3: Chi 6, An 1 – đúng!",
                f"Vậy An {s[0]}, Bình {s[1]}, Chi {s[2]} quả.",
            ],
        )),
        (c_rooms, dict(nums=[[2, 6, 3], [5, 1, 8], [4, 7, 2]], walls=[[(0, 1), (1, 1)], [(1, 1), (1, 2)], [(1, 0), (2, 0)]])),
        (c_middle, dict(k=9,
                        vi="Các bạn xếp hàng lên xe buýt. Cô giáo đứng chính giữa hàng và là người thứ {k} tính từ đầu hàng. Hàng có bao nhiêu người?",
                        en="Children queue for the bus. The teacher stands exactly in the middle and is {k}th from the front. How many people are in the queue?")),
    ],
    # ---------------------------------------------------------------- Đề 3
    [
        (a_grid_missing, dict(n=4, missing=[(0, 0), (1, 2), (2, 1), (3, 3), (3, 1)])),
        (a_largest_below, dict(n=20, exprs=["9 + 9", "25 − 4", "12 + 7", "30 − 10", "6 + 11"])),
        (a_ages, dict(a=6, diff=5, name="Tí")),
        (a_queue, dict(n=15, a=6, b=4, x="Mai", y="Hoa")),
        (a_clock, dict(h=9, m=30, add=30)),
        (a_attr, dict(
            seed=32, target=(1, 3, 2), others=[(2, 3, 1), (1, 2, 3), (2, 3, 2), (1, 4, 3)], noun="Thẻ",
            rule=lambda c, tr, sq: tr == 3 and c < sq,
            vi="Thẻ của Na có đúng 3 hình tam giác, và số hình tròn ít hơn số hình vuông. Thẻ nào là của Na?",
            en="Na's card has exactly 3 triangles, and fewer circles than squares. Which card is Na's?",
            why="Thẻ cần: đúng 3 hình tam giác, và số hình tròn nhỏ hơn số hình vuông.",
        )),
        (a_dots, dict(dots=[6, 1, 5, 3, 2, 4])),
        (a_most_shape, dict(kind="square", others=[3, 4, 2, 4], max=5, seed=33)),
        (b_balance, dict(k1=2, k2=3, e=1)),
        (b_encode, dict(grid=[["C", "A", "T", "O"], ["L", "U", "N", "G"], ["B", "I", "E", "S"], ["H", "R", "M", "D"]],
                        example="LUA", target="SEN", others=["SAN", "SON", "BEN", "SET"])),
        (b_digits, dict(lo=10, hi=50, digits=[0, 2, 4])),
        (b_glue, dict(cells=[(0, 0), (1, 0), (2, 0), (2, 1), (2, 2), (1, 2)])),
        (b_ages_future, dict(names=["Bo", "Bi", "Bống"], sum=21, years=3)),
        (b_order, dict(
            items=["An", "Binh", "Chi", "Dung"],
            relations=[("An", "Binh"), ("Binh", "Chi"), ("Dung", "An")],
            ask="min",
            display={"An": "An", "Binh": "Bình", "Chi": "Chi", "Dung": "Dũng"},
            extra=["Không xác định được"],
            vi="An cao hơn Bình. Chi thấp hơn Bình. Dũng cao hơn An. Bạn nào thấp nhất?",
            en="An is taller than Binh. Chi is shorter than Binh. Dung is taller than An. Who is the shortest?",
            expl=[
                "Dũng cao hơn An, An cao hơn Bình → Dũng > An > Bình.",
                "Chi thấp hơn Bình → Dũng > An > Bình > Chi.",
                "Chi thấp nhất.",
            ],
        )),
        (b_pizza, dict(pizzas=4, slices=6, people=9, each=2)),
        (b_border, dict(example=3, ask=6)),
        (c_ratio_diff, dict(mult=3, diff=12, small_vi="vịt", big_vi="gà",
                            vi="Trong chuồng có gà và vịt. Số gà gấp 3 lần số vịt, và gà nhiều hơn vịt 12 con. Trong chuồng có tất cả bao nhiêu con?",
                            en="A pen has hens and ducks. There are 3 times as many hens as ducks, and 12 more hens than ducks. How many birds are there?")),
        (c_flags, dict(mode="trees", n=0, gap=5, length=30, sides=2)),
        (c_triangles, dict(cevians=3, horizontals=0)),
        (c_frogs, dict(N=12, sang=5, listened=9)),
        (c_snail, dict(H=12, up=4, down=2)),
        (c_candy, dict(end_a=8, end_b=8, ask="a", name_a="Tom", name_b="Lily")),
        (c_digits, dict(digits=[1, 2, 4, 5])),
        (c_trains, dict(n=20, k=7, m=11)),
    ],
    # ---------------------------------------------------------------- Đề 4
    [
        (a_count_shapes, dict(kind="star", counts={"star": 6, "heart": 5, "triangle": 6}, seed=41)),
        (a_equalize, dict(x=12, y=30, a="Hùng", b="Dũng", item_vi="nhãn dán", item_en="stickers")),
        (a_stairs, dict(S=10, a=3, b=2)),
        (a_pattern, dict(unit=["heart", "square", "square", "triangle", "circle"], shown=10, k=23)),
        (a_cake, dict(big=7, small=4, seed=4, who=("ông", "Grandpa"))),
        (a_ladybug_fly, dict(others=[5, 3, 6, 2], flyer=4)),
        (a_day, dict(mode="daybefore->dayafter", day=4)),
        (a_grid_missing, dict(n=5, missing=[(0, 2), (1, 0), (1, 4), (2, 3), (3, 1), (4, 2)])),
        (b_half_grid, dict(rows=3, cols=8, colored=[(0, 0), (0, 5), (1, 2), (1, 6), (2, 1), (2, 4), (2, 7)])),
        (b_symbols, dict(mode="two", s1="heart", n1=3, v1=4, s2="circle", n2=2, v2=7, ask=["heart", "heart", "circle"])),
        (b_cookies, dict(cookies=38, kids=7)),
        (b_calendar, dict(start=6, day=25, month=10)),
        (b_paint, dict(rows=5, cols=6, rows_painted=[1, 4, 5], cols_painted=["C"])),
        (b_encode, dict(grid=[["G", "A", "H", "K"], ["O", "N", "I", "T"], ["E", "M", "U", "B"], ["R", "S", "C", "L"]],
                        example="MUA", target="BONG", others=["BONT", "BANG", "LONG", "BOGN"])),
        (b_time, dict(h=10, m=30, delta=150)),
        (b_glue, dict(cells=[(0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (1, 2), (2, 1)])),
        (c_erase, dict(N=10, S=20)),
        (c_age_cakes, dict(
            ages=[4, 5, 6, 7, 8], kids=["An", "Bình", "Chi", "Dung", "Em"], ask="Em",
            rule=lambda a: a["Bình"] == a["An"] + 3 and a["Chi"] < a["An"] and a["Dung"] == a["Bình"] - 2,
            vi="Năm bạn An, Bình, Chi, Dung, Em có cùng ngày sinh nhật; mỗi bạn có một chiếc bánh với cây nến ghi số tuổi. "
               "Bình hơn An 3 tuổi. Chi nhỏ tuổi hơn An. Dung kém Bình 2 tuổi. Bánh nào là của Em?",
            en="An, Binh, Chi, Dung and Em share a birthday; each cake shows the child's age. Binh is 3 years older than An. Chi is younger than An. "
               "Dung is 2 years younger than Binh. Which cake is Em's?",
            expl=lambda s: [
                "Chi nhỏ hơn An nên An không thể 4 tuổi. Bình = An + 3 ≤ 8 nên An ≤ 5. Vậy An 5 tuổi, Bình 8 tuổi.",
                "Dung = Bình − 2 = 6 tuổi. Chi nhỏ hơn An: Chi 4 tuổi.",
                f"Tuổi còn lại là {s['Em']}: bánh của Em có số {s['Em']}.",
            ],
        )),
        (c_grid_paths, dict(rows=4, cols=4, blocked=[(1, 2), (2, 0)])),
        (c_witch, dict(apples=7, bananas=0)),
        (c_timespan, dict(sh=7, sm=30, eh=5, em=50)),
        (c_two_kinds, dict(n=9, total=22, a=2, b=3, ask="big", unit_vi="chiếc xe", feat_vi="bánh",
                           vi="Ở bãi giữ xe có 9 chiếc xe gồm xe đạp (2 bánh) và xe ba bánh. Đếm được tất cả 22 bánh xe. Có bao nhiêu chiếc xe ba bánh?",
                           en="A bike park has 9 bicycles and tricycles with 22 wheels in total. How many tricycles are there?")),
        (c_cross, dict(nums=[1, 4, 5, 6, 8])),
        (c_handshake, dict(n=6)),
    ],
    # ---------------------------------------------------------------- Đề 5
    [
        (a_most_shape, dict(kind="triangle", others=[5, 3, 4, 6], max=7, seed=51)),
        (a_midpoint, dict(a=24, b=52)),
        (a_weight, dict(total=95, mother=78, animal_vi="gấu", animal_en="bear")),
        (a_queue, dict(n=14, a=3, b=5, x="Bin", y="Na")),
        (a_clock, dict(h=11, m=0, add=90)),
        (a_attr, dict(
            seed=52, target=(3, 2, 1), others=[(2, 2, 2), (3, 2, 2), (1, 3, 2), (4, 1, 2)], noun="Tranh",
            rule=lambda c, tr, sq: c + tr + sq == 6 and c > tr,
            vi="Bức tranh của Tú có tất cả 6 hình, trong đó số hình tròn nhiều hơn số hình tam giác. Bức tranh nào là của Tú?",
            en="Tu's picture has 6 shapes in total, with more circles than triangles. Which picture is Tu's?",
            why="Tranh cần: tổng cộng đúng 6 hình, và số hình tròn nhiều hơn số hình tam giác.",
        )),
        (a_largest_below, dict(n=30, exprs=["16 + 13", "41 − 10", "18 + 9", "35 − 5", "22 + 6"])),
        (a_count_shapes, dict(kind="square", counts={"square": 9, "triangle": 6, "circle": 3}, seed=53)),
        (b_balance, dict(k1=4, k2=2, e=0)),
        (b_order, dict(
            items=["red", "blue", "yellow", "purple", "black"],
            relations=[("red", "blue"), ("blue", "yellow"), ("purple", "red"), ("purple", "black"), ("black", "red")],
            ask="max",
            display={"red": "Bút đỏ", "blue": "Bút xanh", "yellow": "Bút vàng", "purple": "Bút tím", "black": "Bút đen"},
            vi="Bút đỏ dài hơn bút xanh. Bút vàng ngắn hơn bút xanh. Bút tím dài hơn bút đỏ. Bút đen ngắn hơn bút tím nhưng dài hơn bút đỏ. Bút nào dài nhất?",
            en="The red pen is longer than the blue. The yellow pen is shorter than the blue. The purple pen is longer than the red. The black pen is shorter than the purple but longer than the red. Which pen is the longest?",
            expl=[
                "Tím > đen > đỏ (đen ngắn hơn tím nhưng dài hơn đỏ).",
                "Đỏ > xanh > vàng.",
                "Ghép lại: tím > đen > đỏ > xanh > vàng. Bút tím dài nhất.",
            ],
        )),
        (b_pizza, dict(pizzas=3, slices=8, people=10, each=2)),
        (b_border, dict(example=2, ask=7)),
        (b_rabbit, dict(days=7, carrots=5, cabbages=3, cab_total=9)),
        (b_symbols, dict(mode="chain", s1="square", n1=2, v1=5, s2="triangle", v2=8, ask=["triangle", "triangle", "square"])),
        (b_digits, dict(lo=20, hi=60, digits=[1, 2, 5])),
        (b_paint, dict(rows=4, cols=7, rows_painted=[2], cols_painted=["A", "D", "G"])),
        (c_rooms, dict(nums=[[4, 3, 9], [1, 8, 2], [6, 5, 3]], walls=[[(0, 0), (1, 0)], [(1, 1), (2, 1)], [(0, 2), (1, 2)]])),
        (c_frogs, dict(N=11, sang=4, listened=7)),
        (c_triangles, dict(cevians=1, horizontals=2)),
        (c_candy, dict(end_a=12, end_b=10, ask="a", name_a="John", name_b="Mai")),
        (c_snail, dict(H=15, up=5, down=3)),
        (c_erase, dict(N=12, S=30)),
        (c_age_cakes, dict(
            ages=[6, 7, 8, 9, 10], kids=["Phúc", "Quân", "Sơn", "Tâm", "Uyên"], ask="Uyên",
            rule=lambda a: a["Phúc"] == a["Quân"] - 2 and a["Sơn"] == a["Quân"] + 2 and a["Tâm"] > a["Uyên"],
            vi="Năm bạn Phúc, Quân, Sơn, Tâm, Uyên có cùng ngày sinh nhật; mỗi bạn có một chiếc bánh với cây nến ghi số tuổi. "
               "Phúc kém Quân 2 tuổi. Sơn hơn Quân 2 tuổi. Tâm lớn tuổi hơn Uyên. Bánh nào là của Uyên?",
            en="Phuc, Quan, Son, Tam and Uyen share a birthday; each cake shows the child's age. Phuc is 2 years younger than Quan. Son is 2 years older than Quan. "
               "Tam is older than Uyen. Which cake is Uyen's?",
            expl=lambda s: [
                "Phúc, Quân, Sơn cách nhau đều 2 tuổi: Quân − 2, Quân, Quân + 2. Với các tuổi 6 đến 10 chỉ có thể là 6, 8, 10.",
                "Còn lại 7 và 9 cho Tâm và Uyên. Tâm lớn hơn Uyên nên Tâm 9 tuổi, Uyên 7 tuổi.",
                f"Bánh của Uyên có số {s['Uyên']}.",
            ],
        )),
        (c_ratio_diff, dict(mult=2, diff=9, small_vi="bò", big_vi="cừu",
                            vi="Trang trại chỉ có cừu và bò. Số bò bằng một nửa số cừu, và cừu nhiều hơn bò 9 con. Trang trại có tất cả bao nhiêu con?",
                            en="A farm has only sheep and cows. There are half as many cows as sheep, and 9 more sheep than cows. How many animals are there?")),
    ],
]

# Five additional exams emphasize the new visual/reasoning generators above.
EXAMS.extend([
    # ---------------------------------------------------------------- Đề 6
    [
        # A · 3 điểm
        (n_domino_total, dict(pairs=[(2, 5), (4, 1), (3, 6), (0, 3), (1, 2)])),
        (n_coin_total, dict(coins=[1, 2, 2, 5, 10])),
        (n_number_pattern, dict(start=2, jumps=[2, 3], shown=6)),
        (n_position_from_right, dict(n=12, left=5, name="Mai")),
        (a_day, dict(mode="tomorrow->yesterday", day=1)),
        (a_clock, dict(h=7, m=30, add=60)),
        (a_grid_missing, dict(n=4, missing=[(0, 1), (1, 0), (1, 3), (2, 2), (3, 0), (3, 3)])),
        (a_equalize, dict(x=9, y=21, a="Linh", b="Nam", item_vi="hạt dẻ", item_en="nuts")),
        # B · 4 điểm
        (n_maze_shortest, dict(rows=4, cols=5, blocked=[(0, 2), (1, 2), (2, 0), (2, 3)])),
        (n_fold_punches, dict(rows=4, cols=4, folds=["V"], punch=(2, 0))),
        (n_cube_layers, dict(heights=[[1, 2, 1], [2, 3, 1]])),
        (n_latin4, dict(symbols=[1, 2, 3, 4], offset=0, target=(0, 1))),
        (n_schedule, dict(day=1, start=22 * 60 + 30, duration=180)),
        (n_polyomino_perimeter, dict(cells=[(0, 0), (0, 1), (0, 2), (1, 1), (2, 1), (2, 2)])),
        (b_balance, dict(k1=2, k2=4, e=1)),
        (b_calendar, dict(start=0, day=17, month=8)),
        # C · 5 điểm — biến thể từ Chuyên đề 12 (Một số bài toán nâng cao)
        (k_known_kind, dict(where_vi="Trong một trang trại", where_en="On a farm", nA=14, a=2, b=4, F=48,
                            a_vi="con gà", b_vi="con thỏ", feat_vi="cái chân", a_en="chickens", b_en="rabbits", feat_en="legs")),
        (k_last_round, dict(names=["Mai", "Nam", "Hoa", "Tùng"], points=[3, 6, 1, 4], final=10, seed=61)),
        (k_split_sums, dict(n=10, a=4, b=7)),
        (k_mushrooms, dict(spots=[3, 5, 2, 4, 1], dwarfs=34)),
        (k_jump_rest, dict(per_min=8, rest=2, steps=45)),
        (k_window_sum, dict(rows=4, cols=6, more_than=77, options=[16, 17, 18, 22, 24])),
        (k_short_money, dict(short_a=11, short_b=2, name_a="Tú", name_b="Na", options=[10, 11, 12, 13, 14])),
        (k_lcs, dict(top="KANGAROO", bottom="GOARKONA")),
    ],
    # ---------------------------------------------------------------- Đề 7
    [
        # A · 3 điểm
        (n_domino_total, dict(pairs=[(6, 1), (2, 2), (5, 3), (4, 0)])),
        (n_coin_total, dict(coins=[1, 1, 2, 5, 5, 10])),
        (n_number_pattern, dict(start=5, jumps=[1, 4, 2], shown=7)),
        (n_position_from_right, dict(n=15, left=9, name="Bình")),
        (a_cake, dict(big=5, small=8, seed=71, who=("cô", "Aunt"))),
        (a_midpoint, dict(a=16, b=38)),
        (a_count_shapes, dict(kind="heart", counts={"heart": 7, "circle": 6, "star": 5}, seed=72)),
        (a_weight, dict(total=42, mother=29, animal_vi="hươu", animal_en="deer")),
        # B · 4 điểm
        (n_maze_shortest, dict(rows=5, cols=5, blocked=[(0, 3), (1, 1), (1, 3), (2, 1), (3, 3)])),
        (n_fold_punches, dict(rows=8, cols=4, folds=["H"], punch=(1, 2))),
        (n_cube_layers, dict(heights=[[3, 1, 2], [1, 2, 2]])),
        (n_latin4, dict(symbols=[3, 1, 4, 2], offset=2, target=(2, 0))),
        (n_schedule, dict(day=6, start=23 * 60, duration=150)),
        (n_polyomino_perimeter, dict(cells=[(0, 0), (0, 1), (1, 0), (1, 1), (1, 2), (2, 2), (3, 2)])),
        (b_symbols, dict(mode="two", s1="star", n1=4, v1=3, s2="circle", n2=3, v2=5, ask=["star", "circle", "circle"])),
        (b_cookies, dict(cookies=29, kids=6)),
        # C · 5 điểm — biến thể từ Chuyên đề 12 (Một số bài toán nâng cao)
        (k_row_puzzle, dict(
            items=["mèo", "chó", "thỏ"], colors=["đỏ", "xanh", "vàng"], ask="thỏ", extra=["Trắng"],
            intro_vi="Ba con vật mèo, chó và thỏ đứng thành một hàng ngang. Mỗi con đội một chiếc mũ: một mũ đỏ, một mũ xanh và một mũ vàng.",
            intro_en="A cat, a dog and a rabbit stand in a row, each wearing one hat: red, blue or yellow.",
            clues=[
                ("Con vật đội mũ vàng đứng ngay bên trái con thỏ.", "The animal in the yellow hat stands just left of the rabbit.",
                 lambda s: s.pos["thỏ"] == s.pos[s.who["vàng"]] + 1),
                ("Con vật đội mũ vàng không đứng ở đầu hàng bên trái.", "The yellow hat is not at the left end.",
                 lambda s: s.pos[s.who["vàng"]] != 0),
                ("Con mèo đứng ngay bên phải con vật đội mũ đỏ.", "The cat stands just right of the animal in the red hat.",
                 lambda s: s.pos["mèo"] == s.pos[s.who["đỏ"]] + 1),
            ],
            ask_vi="Hỏi con thỏ đội mũ màu gì?", ask_en="What colour is the rabbit's hat?",
            expl=[
                "Mũ vàng đứng ngay bên trái thỏ nên mũ vàng không ở đầu bên phải; mũ vàng cũng không ở đầu bên trái. Vậy mũ vàng ở giữa và thỏ ở đầu bên phải.",
                "Mèo đứng ngay bên phải mũ đỏ nên mèo không ở đầu bên trái; đầu bên phải là thỏ, nên mèo ở giữa và đội mũ vàng.",
                "Chó ở đầu bên trái, đội mũ đỏ. Còn lại mũ xanh là của thỏ.",
            ],
        )),
        (k_months, dict(n=4, shortest=2, ask=0)),
        (c_two_kinds, dict(n=10, total=68, a=6, b=8, ask="big", unit_vi="con vật", feat_vi="chân",
                           vi="Trong một chiếc hộp có 10 con vật, gồm bọ cánh cứng (mỗi con 6 chân) và nhện (mỗi con 8 chân). Đếm được tất cả 68 cái chân. Có bao nhiêu con nhện?",
                           en="A box holds 10 beetles (6 legs each) and spiders (8 legs each), with 68 legs altogether. How many spiders are there?")),
        (k_round_trip, dict(n1=8, L1=5, n2=6, L2=3, L3=2)),
        (k_chests, dict(a0=15, da=2, b0=3, db=5)),
        (k_baskets, dict(move=4, diff_after=3)),
        (k_pouch, dict(adults=6, babies=6, tails=9)),
        (k_fold_cut, dict(folds=["V", "V"], cut="V", at=0.35)),
    ],
    # ---------------------------------------------------------------- Đề 8
    [
        # A · 3 điểm
        (n_domino_total, dict(pairs=[(1, 4), (3, 3), (6, 2), (5, 0), (2, 1), (4, 2)])),
        (n_coin_total, dict(coins=[2, 2, 5, 5, 10, 10])),
        (n_number_pattern, dict(start=3, jumps=[5, 2], shown=8)),
        (n_position_from_right, dict(n=11, left=7, name="An")),
        (a_pattern, dict(unit=["triangle", "circle", "circle", "star"], shown=9, k=26)),
        (a_clock, dict(h=2, m=30, add=120)),
        (a_ladybug_fly, dict(others=[1, 3, 5, 6], flyer=2)),
        (a_ages, dict(a=7, diff=4, name="Na")),
        # B · 4 điểm
        (n_maze_shortest, dict(rows=4, cols=6, blocked=[(0, 4), (1, 1), (1, 4), (2, 3)])),
        (n_fold_punches, dict(rows=4, cols=8, folds=["V"], punch=(3, 1))),
        (n_cube_layers, dict(heights=[[2, 2, 1, 3], [1, 3, 2, 1]])),
        (n_latin4, dict(symbols=[2, 1, 4, 3], offset=3, target=(0, 3))),
        (n_schedule, dict(day=3, start=20 * 60 + 15, duration=345)),
        (n_polyomino_perimeter, dict(cells=[(0, 0), (0, 1), (0, 2), (0, 3), (1, 0), (2, 0), (2, 1), (2, 2)])),
        (b_paint, dict(rows=6, cols=6, rows_painted=[1, 6], cols_painted=["B", "E"])),
        (b_digits, dict(lo=30, hi=80, digits=[3, 5, 7])),
        # C · 5 điểm — biến thể từ Chuyên đề 12 (Một số bài toán nâng cao)
        (k_pyramid, dict(
            rows=4, counts={"đỏ": 4, "xanh": 3, "vàng": 2, "nâu": 1}, given={(1, 0): "vàng"}, given_label="V", mark=(3, 2),
            color_en={"đỏ": "red", "xanh": "blue", "vàng": "yellow", "nâu": "brown"},
            expl=[
                "4 khối đỏ phải đôi một không chạm nhau. Cách duy nhất là: khối trên cùng, khối giữa của hàng thứ ba và hai khối ở hai đầu hàng dưới cùng.",
                "6 khối còn lại chạm nhau thành một vòng: hai khối hàng thứ hai → khối bên phải hàng thứ ba → hai khối giữa hàng dưới cùng → khối bên trái hàng thứ ba → quay lại.",
                "3 khối xanh không chạm nhau nên phải đặt cách một khối trên vòng đó; khối V màu vàng nên 3 khối xanh là: khối bên phải hàng thứ hai, khối bên trái hàng thứ ba và khối thứ ba của hàng dưới cùng.",
                "Khối có dấu chấm (khối thứ ba của hàng dưới cùng) màu xanh.",
            ],
        )),
        (k_pinocchio, dict(start=9, talks=5, lie=6, truth=2, end=15)),
        (k_predictions, dict(days=8, gain=2, loss=3, net=1)),
        (k_consecutive, dict(names=["An", "Bình", "Chi"], total=33, give=2)),
        (k_ratios, dict(rel=[("Mèo", 6, "Chuột"), ("Mèo", 3, "Chó"), ("Chó", 4, "Gà")], a="Chuột", b="Gà", mistakes=[3, 4, 6, 8],
                        expl=[
                            "Mèo vui bằng 6 lần Chuột và cũng bằng 3 lần Chó, nên 3 lần Chó bằng 6 lần Chuột: Chó vui gấp 2 lần Chuột.",
                            "Chó lại vui gấp 4 lần Gà, nên 2 lần Chuột bằng 4 lần Gà.",
                            "Vậy Chuột vui gấp 2 lần Gà.",
                        ])),
        (k_frogs, dict(names=["Bồ Nông", "Cò", "Diệc"], at_least=3, at_most=5)),
        (k_class_size, dict(lo=25, hi=35, ratio=3, options=[4, 5, 6, 7, 8])),
        (k_squares_rect, dict(mode="big", perimeter=48)),
    ],
    # ---------------------------------------------------------------- Đề 9
    [
        # A · 3 điểm
        (n_domino_total, dict(pairs=[(0, 6), (2, 4), (1, 5), (3, 2), (6, 3)])),
        (n_coin_total, dict(coins=[1, 2, 5, 10, 10, 10])),
        (n_number_pattern, dict(start=10, jumps=[3, 1, 2], shown=8)),
        (n_position_from_right, dict(n=16, left=6, name="Hoa")),
        (a_most_shape, dict(kind="star", others=[3, 5, 4, 6], max=8, seed=91)),
        (a_day, dict(mode="yesterday->tomorrow", day=5)),
        (a_stairs, dict(S=18, a=4, b=2)),
        (a_equalize, dict(x=14, y=32, a="Tú", b="Vy", item_vi="mảnh ghép", item_en="puzzle pieces")),
        # B · 4 điểm
        (n_maze_shortest, dict(rows=6, cols=4, blocked=[(1, 0), (1, 2), (2, 2), (3, 1), (4, 1)])),
        (n_fold_punches, dict(rows=8, cols=8, folds=["H"], punch=(2, 6))),
        (n_cube_layers, dict(heights=[[1, 4, 2], [2, 1, 3], [1, 2, 1]])),
        (n_latin4, dict(symbols=[4, 1, 2, 3], offset=2, target=(2, 2))),
        (n_schedule, dict(day=5, start=9 * 60 + 30, duration=16 * 60)),
        (n_polyomino_perimeter, dict(cells=[(0, 0), (0, 1), (1, 1), (1, 2), (2, 2), (2, 3), (3, 3), (3, 4), (4, 4)])),
        (b_half_grid, dict(rows=6, cols=8, colored=[(0, 0), (0, 4), (1, 2), (2, 5), (3, 1), (4, 3), (5, 6)])),
        (b_time, dict(h=8, m=30, delta=270)),
        # C · 5 điểm — biến thể từ Chuyên đề 12 (Một số bài toán nâng cao)
        (k_change, dict(notes=2, note=10000, change=5000, price=2500)),
        (k_grid_neighbors, dict(
            rows=2, cols=3, given={(0, 0): 1}, x=4, sum=12, ask=(0, 1),
            expl=[
                "Ô ở góc chỉ có 2 ô kề; hai số lớn nhất là 5 + 6 = 11, nhỏ hơn 12. Vậy số 4 nằm ở một trong hai ô giữa (mỗi ô có 3 ô kề).",
                "Nếu số 4 ở ô giữa hàng dưới, ba ô kề lấy ba số trong 2, 3, 5, 6 (ô số 1 không kề): tổng chỉ có thể là 10, 11, 13 hoặc 14, không bằng 12.",
                "Vậy số 4 ở ô giữa hàng trên — chính là ô có dấu “?”. Ba ô kề là 1 và hai số có tổng 11, tức 5 và 6.",
            ],
        )),
        (k_bundle, dict(single=2, pack=5, pack_price=8, money=30)),
        (k_jobs, dict(
            names=["Hà", "Linh", "Minh"], jobs=["bác sĩ", "giáo viên", "đầu bếp"],
            intro_vi="Ba chị em Hà, Linh và Minh làm ba nghề khác nhau: bác sĩ, giáo viên và đầu bếp.",
            intro_en="Sisters Ha, Linh and Minh are a doctor, a teacher and a cook, in some order.",
            clues=[
                ("Linh ít tuổi hơn bác sĩ.", "Linh is younger than the doctor.", lambda s: s.age["Linh"] < s.age[s.who["bác sĩ"]]),
                ("Hà không phải giáo viên.", "Ha is not the teacher.", lambda s: s.job["Hà"] != "giáo viên"),
                ("Giáo viên lớn tuổi hơn Hà.", "The teacher is older than Ha.", lambda s: s.age[s.who["giáo viên"]] > s.age["Hà"]),
                ("Bác sĩ là người lớn tuổi nhất.", "The doctor is the oldest.", lambda s: s.age[s.who["bác sĩ"]] == 2),
            ],
            statements=[
                ("Hà là bác sĩ", "Ha is the doctor", lambda j: j["Hà"] == "bác sĩ"),
                ("Minh là giáo viên", "Minh is the teacher", lambda j: j["Minh"] == "giáo viên"),
                ("Linh là đầu bếp", "Linh is the cook", lambda j: j["Linh"] == "đầu bếp"),
                ("Linh là giáo viên", "Linh is the teacher", lambda j: j["Linh"] == "giáo viên"),
            ],
            expl=[
                "Linh ít tuổi hơn bác sĩ nên Linh không phải bác sĩ. Hà không phải giáo viên.",
                "Nếu Hà là bác sĩ thì Hà lớn tuổi nhất, trái với “giáo viên lớn tuổi hơn Hà”. Vậy Hà là đầu bếp.",
                "Linh không phải bác sĩ nên Minh là bác sĩ và Linh là giáo viên. Câu đúng: “Linh là giáo viên”.",
            ],
        )),
        (k_bus, dict(first=8, inc=2, arrive=4)),
        (k_teams, dict(boys_team=3, girls_team=5, teams=7, boys=17, girls=30)),
        (k_flowers, dict(flowers=15, ratio=3)),
        (k_pair_sums, dict(names=["Khoa", "Long", "Minh"], sums=[19, 25, 22], ask="min")),
    ],
    # ---------------------------------------------------------------- Đề 10
    [
        # A · 3 điểm
        (n_domino_total, dict(pairs=[(5, 5), (4, 3), (2, 6), (1, 1), (0, 4), (3, 1)])),
        (n_coin_total, dict(coins=[1, 1, 2, 2, 5, 10, 10, 10])),
        (n_number_pattern, dict(start=1, jumps=[2, 4, 3], shown=9)),
        (n_position_from_right, dict(n=18, left=13, name="Minh")),
        (a_grid_missing, dict(n=6, missing=[(0, 0), (0, 5), (1, 2), (2, 4), (3, 1), (4, 3), (5, 0), (5, 5)])),
        (a_clock, dict(h=5, m=0, add=150)),
        (a_largest_below, dict(n=50, exprs=["28 + 20", "61 − 10", "35 + 14", "70 − 20", "30 + 17"])),
        (a_weight, dict(total=68, mother=49, animal_vi="hải cẩu", animal_en="seal")),
        # B · 4 điểm
        (n_maze_shortest, dict(rows=5, cols=8, blocked=[(0, 5), (1, 1), (1, 5), (2, 3), (3, 1), (3, 6)])),
        (n_fold_punches, dict(rows=8, cols=4, folds=["H"], punch=(0, 3))),
        (n_cube_layers, dict(heights=[[3, 2, 4], [2, 3, 1], [1, 1, 2]])),
        (n_latin4, dict(symbols=[2, 3, 4, 1], offset=1, target=(0, 0))),
        (n_schedule, dict(day=0, start=11 * 60, duration=38 * 60)),
        (n_polyomino_perimeter, dict(cells=[(0, 0), (0, 1), (0, 2), (1, 2), (2, 0), (2, 1), (2, 2), (3, 0), (4, 0), (4, 1), (4, 2), (4, 3), (3, 3)])),
        (b_glue, dict(cells=[(0, 0), (0, 1), (1, 0), (1, 1), (1, 2), (2, 2), (2, 3), (3, 3)])),
        (b_calendar, dict(start=4, day=29, month=11)),
        # C · 5 điểm — biến thể từ Chuyên đề 12 (Một số bài toán nâng cao)
        (k_race, dict(
            names=["Na", "Bo", "Tí", "Su"], seed=101,
            clues=[
                ("Na về đích thứ hai hoặc thứ ba.", "Na finishes 2nd or 3rd.", lambda r: r["Na"] in (2, 3)),
                ("Bo không về nhất và cũng không về cuối.", "Bo is neither first nor last.", lambda r: r["Bo"] not in (1, 4)),
                ("Tí về đích ngay sau Na.", "Ti finishes right after Na.", lambda r: r["Tí"] == r["Na"] + 1),
                ("Su về đích trước Bo.", "Su finishes before Bo.", lambda r: r["Su"] < r["Bo"]),
            ],
            expl=[
                "Tí về ngay sau Na. Nếu Na về thứ hai thì Tí về thứ ba; khi đó Bo (không nhất, không cuối) không còn chỗ — vô lí.",
                "Vậy Na về thứ ba, Tí về thứ tư. Bo không về nhất nên Bo về thứ hai, Su về nhất (đúng với “Su về trước Bo”).",
                "Thứ tự từ nhất đến cuối: Su, Bo, Na, Tí.",
            ],
        )),
        (k_descent, dict(height=1440, drop=80, every=10)),
        (k_candy, dict(nam=[14, 9, 6], viet_known=[7, 8], more=3)),
        (k_lcs, dict(top="TOANHOC", bottom="HOCTOAN")),
        (k_fold_cut, dict(folds=["H", "H", "V"], cut="V", at=0.4)),
        (k_row_puzzle, dict(
            items=["tam giác", "tròn", "vuông", "ngôi sao"], colors=["đỏ", "xanh", "vàng", "tím"], ask="ngôi sao", extra=["Trắng"],
            intro_vi="Bốn hình tam giác, tròn, vuông và ngôi sao xếp thành một hàng ngang; mỗi hình tô một màu khác nhau: đỏ, xanh, vàng, tím.",
            intro_en="A triangle, a circle, a square and a star lie in a row, coloured red, blue, yellow and purple (all different).",
            clues=[
                ("Hình tròn ở đầu hàng bên trái.", "The circle is at the left end.", lambda s: s.pos["tròn"] == 0),
                ("Hình màu xanh ở ngay bên phải hình tròn.", "The blue shape is just right of the circle.",
                 lambda s: s.pos[s.who["xanh"]] == s.pos["tròn"] + 1),
                ("Hình ngôi sao ở ngay bên phải hình màu xanh.", "The star is just right of the blue shape.",
                 lambda s: s.pos["ngôi sao"] == s.pos[s.who["xanh"]] + 1),
                ("Hình vuông màu vàng.", "The square is yellow.", lambda s: s.col["vuông"] == "vàng"),
                ("Hình tròn không có màu tím.", "The circle is not purple.", lambda s: s.col["tròn"] != "tím"),
            ],
            ask_vi="Hỏi hình ngôi sao màu gì?", ask_en="What colour is the star?",
            expl=[
                "Hình tròn đứng đầu, hình màu xanh đứng thứ hai, ngôi sao đứng thứ ba. Vị trí thứ hai và thứ tư là tam giác và vuông.",
                "Hình vuông màu vàng nên không thể là hình xanh ở vị trí thứ hai: vuông đứng thứ tư, tam giác đứng thứ hai và màu xanh.",
                "Còn màu đỏ và tím cho hình tròn và ngôi sao. Hình tròn không tím nên hình tròn đỏ, ngôi sao màu tím.",
            ],
        )),
        (k_last_round, dict(names=["Lan", "Quân", "Vy", "Đức", "Hải"], points=[5, 2, 7, 4, 6], final=12, seed=107)),
        (k_squares_rect, dict(mode="small", perimeter=12)),
    ],
])



LEGACY_EXAMS = 10          # Đề 1–10 (plans above)
NEW_EXAMS = 5              # Đề 11–15, built only from ai_v2 (TIMO / HKIMO style) archetypes
QUESTIONS_PER_EXAM = 24
MAX_ARCHETYPE_USES = 2     # a legacy archetype may appear in at most 2 of the 15 exams
V2_MODULES = ["logic", "arithmetic", "number_theory", "geometry", "combinatorics"]
# Uses dropped because another module already covers the same question type
# (archetype -> use indexes, or "all").
V2_SKIP = {
    "ta_intervals": "all",   # saw cuts / trees / floors: covered by tc_saw_log, tg_fence, tc_floors
    "tn_sticks": "all",      # digit matchsticks: covered by tl_matchsticks
    "tg_cuts": {0, 2},       # ribbon snips / log sawing: covered by tc_saw_log
    "tg_fence": {1},         # posts around a square garden: covered by tc_trees_loop
    "ta_cards": {1},         # largest − smallest from cards: covered by tn_digit_cards
}
CATEGORY_VI = {
    "logic": "Tư duy logic", "arithmetic": "Số học", "number_theory": "Lý thuyết số",
    "geometry": "Hình học", "combinatorics": "Tổ hợp",
}


def norm_stem(stem: str) -> str:
    """Two stems that only differ in their numbers count as the same question."""
    import re
    return re.sub(r"\d+", "#", stem).strip()


def section_of(i):
    return ("A", 3) if i <= 8 else ("B", 4) if i <= 16 else ("C", 5)


def slot_targets(e):
    rng = random.Random(1000 + e)
    targets = [0, 1, 2, 3, 4] * 5
    rng.shuffle(targets)
    return targets


def load_v2_pool():
    import importlib
    import sys
    # Let ai_v2 modules `from build_ai_exams import ...` without re-executing this file.
    sys.modules.setdefault("build_ai_exams", sys.modules[__name__])
    pool = []
    for name in V2_MODULES:
        mod = importlib.import_module(f"ai_v2.{name}")
        for arch in mod.ARCHETYPES:
            skip = V2_SKIP.get(arch["fn"].__name__, set())
            for u, (section, params) in enumerate(arch["uses"]):
                if skip == "all" or u in skip:
                    continue
                pool.append(SimpleNamespace(fn=arch["fn"], category=name, section=section,
                                            params=params, use=u))
    return pool


def legacy_keep_ids(generated):
    """Decide which legacy questions survive.

    * an archetype keeps at most MAX_ARCHETYPE_USES questions, preferring one in Đề 1–5 and one in Đề 6–10;
    * no two surviving questions may share a stem template (same wording, only numbers changed).
    """
    by_arch = {}
    for g in generated:
        by_arch.setdefault(g["fn"].__name__, []).append(g)
    keep = set()
    for items in by_arch.values():
        first = [g for g in items if g["e"] <= 5]
        second = [g for g in items if g["e"] > 5]
        chosen = first[:1] + second[:1] if first and second else items[:MAX_ARCHETYPE_USES]
        keep |= {g["qid"] for g in chosen[:MAX_ARCHETYPE_USES]}
    seen = set()
    survivors = set()
    for g in generated:
        n = norm_stem(g["q"]["vi"])
        if g["qid"] in keep and n not in seen:
            seen.add(n)
            survivors.add(g["qid"])
    return survivors


def allocate(slots, pool):
    """Greedy, deterministic assignment of v2 pool items to (exam, index, section) slots.

    Rules: an archetype at most once per exam; spread categories evenly inside each exam;
    prefer archetypes with more unused uses so every archetype gets spread over different exams.
    """
    rng = random.Random(2026)
    order = list(range(len(pool)))
    rng.shuffle(order)
    rank = {k: r for r, k in enumerate(order)}
    free = set(range(len(pool)))
    exam_arch = {}
    exam_cat = {}
    remaining = {}
    for k in free:
        remaining[pool[k].fn.__name__] = remaining.get(pool[k].fn.__name__, 0) + 1
    out = {}
    for e, i, section in slots:
        cands = [k for k in free if pool[k].section == section and pool[k].fn.__name__ not in exam_arch.get(e, set())]
        if not cands:
            short = sum(1 for s in slots if s[2] == section)
            have = sum(1 for p in pool if p.section == section)
            raise BuildError(f"v2 pool exhausted for section {section} at exam {e} q{i} (need {short}, have {have})")
        cats = exam_cat.setdefault(e, {})
        k = min(cands, key=lambda k: (cats.get(pool[k].category, 0), -remaining[pool[k].fn.__name__], rank[k]))
        free.discard(k)
        remaining[pool[k].fn.__name__] -= 1
        exam_arch.setdefault(e, set()).add(pool[k].fn.__name__)
        cats[pool[k].category] = cats.get(pool[k].category, 0) + 1
        out[(e, i)] = pool[k]
    return out


def build():
    if len(EXAMS) != LEGACY_EXAMS:
        raise BuildError(f"expected {LEGACY_EXAMS} legacy exams, got {len(EXAMS)}")
    total_exams = LEGACY_EXAMS + NEW_EXAMS

    # 1) Generate the legacy plans, then decide which questions survive.
    generated = []
    for e, plan in enumerate(EXAMS, start=1):
        if len(plan) != QUESTIONS_PER_EXAM:
            raise BuildError(f"exam {e} has {len(plan)} questions")
        targets = slot_targets(e)
        for i, (fn, params) in enumerate(plan, start=1):
            generated.append(dict(e=e, i=i, fn=fn, qid=f"ai-e{e}-q{i:02d}", q=fn(params, targets[i - 1])))
    survivors = legacy_keep_ids(generated)

    # 2) Slots to fill from the v2 pool: replaced legacy questions + every slot of the new exams.
    slots = [(e, i, section_of(i)[0]) for e in range(LEGACY_EXAMS + 1, total_exams + 1) for i in range(1, 25)]
    slots += [(g["e"], g["i"], section_of(g["i"])[0]) for g in generated if g["qid"] not in survivors]
    assigned = allocate(slots, load_v2_pool())

    # 3) Assemble every exam.
    entries = []  # (e, i, qid, number, fn_name, q, provenance, svg_name)
    legacy = {(g["e"], g["i"]): g for g in generated}
    for e in range(1, total_exams + 1):
        targets = slot_targets(e)
        for i in range(1, QUESTIONS_PER_EXAM + 1):
            g = legacy.get((e, i))
            if g and g["qid"] in survivors:
                fn = g["fn"]
                src = (
                    f"AI generate: biến thể từ Chuyên đề 12 – Các chuyên đề chọn lọc Cấp độ 1; đáp án tính bằng code ({fn.__name__})"
                    if fn.__name__.startswith("k_") or (e >= 6 and i > 16)
                    else f"AI generate: đáp án tính bằng code ({fn.__name__}), đã kiểm tra lại bằng lời giải độc lập"
                )
                entries.append((e, i, g["qid"], (e - 1) * 24 + i, g["q"], src, f"q{i:02d}.svg"))
                continue
            item = assigned[(e, i)]
            q = item.fn(item.params, targets[i - 1])
            src = (f"AI generate v2: dạng TIMO/HKIMO · {CATEGORY_VI[item.category]}; "
                   f"đáp án tính bằng code ({item.fn.__name__}), kiểm tra lại bằng lời giải độc lập")
            if g:  # replaced legacy slot: new id so old attempts keep pointing at the old question
                entries.append((e, i, f"ai-e{e}-q{i:02d}-v2", 1000 + (e - 1) * 24 + i, q, src, f"q{i:02d}-v2.svg"))
            else:
                entries.append((e, i, f"ai-e{e}-q{i:02d}", (e - 1) * 24 + i, q, src, f"q{i:02d}.svg"))

    previous = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {"questions": [], "retired": []}

    questions = []
    templates = {}
    letter_stats = {}
    topic_stats = {}
    keep_files = {}
    for e, i, qid, number, q, src, svg_name in entries:
        opts = q["options"]
        if len(opts) != 5 or len(set(opts)) != 5:
            raise BuildError(f"{qid}: options invalid {opts}")
        if not 0 <= q["answer"] < 5:
            raise BuildError(f"{qid}: answer index")
        if not q["vi"].strip() or not q["en"].strip():
            raise BuildError(f"{qid}: bilingual stem required")
        if not isinstance(q["expl"], list) or len(q["expl"]) < 2 or any(not step.strip() for step in q["expl"]):
            raise BuildError(f"{qid}: explanation needs at least 2 non-empty steps")
        section, points = section_of(i)
        out_dir = IMG_ROOT / f"e{e}"
        out_dir.mkdir(parents=True, exist_ok=True)
        image_url = None
        if q["svg"]:
            (out_dir / svg_name).write_text(q["svg"], encoding="utf-8")
            keep_files.setdefault(e, set()).add(svg_name)
            # Content hash busts the 30-day immutable cache when a figure changes.
            digest = hashlib.sha256(q["svg"].encode("utf-8")).hexdigest()[:10]
            image_url = f"/question-images/ai/e{e}/{svg_name}?v={digest}"
        letter = LETTERS[q["answer"]]
        letter_stats.setdefault(e, {}).setdefault(letter, 0)
        letter_stats[e][letter] += 1
        topic_stats.setdefault(e, {}).setdefault(q["topic"], 0)
        topic_stats[e][q["topic"]] += 1
        questions.append({
            "id": qid, "canonical_hash": qid, "source_id": "src-ai-v1", "source_question_number": number,
            "source_page": 1, "year": None, "section": section, "points": points, "topic": q["topic"],
            "stem": q["en"], "stem_vi": q["vi"], "image_url": image_url, "correct_option": letter,
            "explanation": q["expl"], "status": "published", "answer_verified": True, "answer_source": src,
            "origin": "ai",
            "options": [{"key": LETTERS[k], "text": opts[k], "image_url": None, "sort_order": k + 1} for k in range(5)],
        })
        templates.setdefault(e, []).append(qid)

    # 4) Quality gates across the whole set.
    stems = [q["stem_vi"] + "|" + "|".join(o["text"] for o in q["options"]) for q in questions]
    if len(set(stems)) != len(stems):
        raise BuildError("duplicate question across exams")
    norms = {}
    for q in questions:
        n = norm_stem(q["stem_vi"])
        if n in norms:
            raise BuildError(f"{q['id']} repeats the wording of {norms[n]} (only numbers differ)")
        norms[n] = q["id"]
    arch_uses = {}
    for q in questions:
        name = q["answer_source"].rsplit("(", 1)[1].split(")")[0]
        arch_uses.setdefault(name, []).append(q["id"])
    for name, ids in arch_uses.items():
        exams = [i.split("-")[1] for i in ids]
        if len(set(exams)) != len(exams):
            raise BuildError(f"archetype {name} used twice in one exam: {ids}")
        limit = MAX_ARCHETYPE_USES if not name.startswith("t") else 4  # v2 uses each have their own context and twist
        if len(ids) > limit:
            raise BuildError(f"archetype {name} used {len(ids)} times: {ids}")

    # 5) Questions that left the set are archived (kept in the DB for old attempts, hidden elsewhere).
    current_ids = {q["id"] for q in questions}
    retired = {r["id"]: r for r in previous.get("retired", [])}
    for q in previous.get("questions", []):
        if q["id"] not in current_ids:
            retired[q["id"]] = {"id": q["id"], "image_url": q.get("image_url")}
    retired = [r for rid, r in sorted(retired.items()) if rid not in current_ids]
    for r in retired:
        url = (r.get("image_url") or "").split("?")[0]
        if url.startswith("/question-images/ai/"):
            parts = url.split("/")
            keep_files.setdefault(int(parts[-2][1:]), set()).add(parts[-1])
    for e in range(1, total_exams + 1):
        for stale in (IMG_ROOT / f"e{e}").glob("q*.svg"):
            if stale.name not in keep_files.get(e, set()):
                stale.unlink()

    template_rows = [{
        "id": f"tpl-ai-{e:02d}", "slug": f"de-ai-{e}", "title": f"Đề AI số {e}",
        "position": 100 + e, "tag": "ai_generated", "question_ids": ids,
    } for e, ids in sorted(templates.items())]
    for e in sorted(templates):
        new = sum(1 for qid in templates[e] if e > LEGACY_EXAMS or qid.endswith("-v2"))
        print(f"AI exam {e}: v2={new:2d} topics={topic_stats[e]} letters={dict(sorted(letter_stats[e].items()))}")

    payload = {
        "version": 2,
        "source": {
            "id": "src-ai-v1", "slug": "ai-generate-v1", "title": "AI generate · Bộ đề thử nghiệm", "year": None,
            "language": "bilingual", "kind": "practice", "source_pdf_url": "", "page_count": 1,
            "question_count": len(questions), "review_status": "reviewed",
        },
        "templates": template_rows,
        "questions": questions,
        "retired": retired,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Wrote {len(questions)} questions, {len(template_rows)} templates, {len(retired)} retired -> {OUT}")


if __name__ == "__main__":
    build()
