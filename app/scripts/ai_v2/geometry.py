"""ai_v2 · GEOMETRY archetypes (Hình học) for IKMC Level 1 practice.

Inspired by TIMO / HKIMO grade-2 geometry content. Every answer is computed from the
same data that draws the figure (enumerated squares/rectangles, polygon perimeters,
folded cube nets, height maps, enumerated painted cubes, ...).
"""
from __future__ import annotations

import itertools
import math

from build_ai_exams import (  # noqa: F401
    make, numeric, place, place_last, sorted_options, svg_doc, text, poly, shape, line, label,
    BuildError, INK, PALETTE,
)

LETTERS_UP = "ABCDEFGHIJ"


def rect(x, y, w, h, fill="#ffffff", width=2, stroke=INK, dash=None, rx=0):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    r = f' rx="{rx}"' if rx else ""
    return (f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="{width}"{d}{r}/>')


def dot(x, y, r=6, fill=INK):
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{fill}" stroke="{INK}" stroke-width="1.5"/>'


def arrow(x1, y1, x2, y2, color=INK, width=3):
    ang = math.atan2(y2 - y1, x2 - x1)
    a1 = (x2 - 12 * math.cos(ang - 0.45), y2 - 12 * math.sin(ang - 0.45))
    a2 = (x2 - 12 * math.cos(ang + 0.45), y2 - 12 * math.sin(ang + 0.45))
    return line(x1, y1, x2, y2, width=width, color=color) + poly([(x2, y2), a1, a2], color, stroke=color, width=1)


# ============================================================ 1. all squares in a grid

SQ_CTX = {
    "window": dict(
        vi="Ô cửa sổ nhà bạn Nam được chia thành các ô kính vuông bằng nhau như hình vẽ. Trên ô cửa sổ có tất cả bao nhiêu hình vuông (kể cả hình vuông to)?",
        en="Nam's window is divided into equal square panes as shown. How many squares (of any size) are there on the window?",
        fill="#bae6fd"),
    "choco": dict(
        vi="Thanh sô-cô-la của bé Lan gồm các ô vuông bằng nhau như hình vẽ. Đếm tất cả các hình vuông to và nhỏ có trên thanh sô-cô-la.",
        en="Lan's chocolate bar is made of equal squares as shown. Count all the squares, big and small, on the bar.",
        fill="#d6a77a"),
    "board": dict(
        vi="Bạn Minh vẽ một bàn cờ ca-rô gồm các ô vuông bằng nhau như hình vẽ. Hỏi trên bàn cờ có tất cả bao nhiêu hình vuông?",
        en="Minh draws a game board of equal squares as shown. How many squares are there on the board altogether?",
        fill="#fde68a"),
}


def tg_count_squares(p, t):
    R, C = p["rows"], p["cols"]
    ctx = SQ_CTX[p["ctx"]]
    by_size = []
    for k in range(1, min(R, C) + 1):
        n = sum(1 for r in range(R - k + 1) for c in range(C - k + 1))
        by_size.append((k, n))
    ans = sum(n for _, n in by_size)
    opts, idx = numeric(ans, t, mistakes=[R * C, R * C + 1, ans + 1, ans - 1, ans + 2])
    cell = min(70, 300 // max(R, C))
    x0 = (600 - C * cell) / 2
    body = [rect(x0 + c * cell, 15 + r * cell, cell, cell, ctx["fill"], width=3) for r in range(R) for c in range(C)]
    body.append(rect(x0, 15, C * cell, R * cell, "none", width=5))
    expl = [f"Hình vuông {k} × {k} (gồm {k * k} ô nhỏ): có {n} hình." for k, n in by_size]
    expl.append(f"Cộng lại: {' + '.join(str(n) for _, n in by_size)} = {ans} hình vuông.")
    expl.append("Mẹo: Đừng quên các hình vuông to được ghép từ nhiều ô nhỏ.")
    return make("spatial", ctx["vi"], ctx["en"], opts, idx, expl, svg_doc(600, R * cell + 30, "".join(body)))


# ============================================================ 2. all rectangles in a grid

RECT_CTX = {
    "ribbon": dict(
        vi="Bạn An vẽ một băng giấy rồi kẻ chia thành các ô như hình vẽ. Trong hình có tất cả bao nhiêu hình chữ nhật (kể cả hình vuông)?",
        en="An draws a paper strip divided into boxes as shown. How many rectangles (squares included) are there in the picture?",
        fill="#fbcfe8"),
    "sign": dict(
        vi="Tấm biển tên lớp được chia thành các ô bằng nhau xếp thành một hàng như hình vẽ. Có bao nhiêu hình chữ nhật (kể cả hình vuông) trên tấm biển?",
        en="A class name board is divided into equal boxes in one row as shown. How many rectangles (squares included) are on the board?",
        fill="#c7d2fe"),
    "tray": dict(
        vi="Khay làm đá của mẹ có các ngăn vuông bằng nhau như hình vẽ. Đếm tất cả các hình chữ nhật (kể cả hình vuông) có trong hình.",
        en="Mom's ice tray has equal square compartments as shown. Count all the rectangles (squares included) in the picture.",
        fill="#cffafe"),
}


def tg_count_rects(p, t):
    R, C = p["rows"], p["cols"]
    ctx = RECT_CTX[p["ctx"]]
    by_area = {}
    squares = 0
    for r1, r2 in itertools.combinations(range(R + 1), 2):
        for c1, c2 in itertools.combinations(range(C + 1), 2):
            a = (r2 - r1) * (c2 - c1)
            by_area[a] = by_area.get(a, 0) + 1
            squares += (r2 - r1) == (c2 - c1)
    ans = sum(by_area.values())
    opts, idx = numeric(ans, t, mistakes=[R * C, squares, ans - 1, ans + 2, R * C + 1])
    cell = min(80, 480 // C)
    x0 = (600 - C * cell) / 2
    body = [rect(x0 + c * cell, 15 + r * cell, cell, cell, ctx["fill"], width=3) for r in range(R) for c in range(C)]
    body.append(rect(x0, 15, C * cell, R * cell, "none", width=5))
    expl = [f"Hình chữ nhật gồm {a} ô: có {n} hình." for a, n in sorted(by_area.items())]
    expl.append(f"Cộng lại: {' + '.join(str(n) for _, n in sorted(by_area.items()))} = {ans} hình chữ nhật.")
    expl.append("Mẹo: Đếm lần lượt hình gồm 1 ô, 2 ô, 3 ô... để không sót hình nào.")
    return make("spatial", ctx["vi"], ctx["en"], opts, idx, expl, svg_doc(600, R * cell + 30, "".join(body)))


# ============================================================ 3. points on a line

def tg_segments(p, t):
    mode = p["mode"]
    if mode == "length":
        gaps = p["gaps"]
        n = len(gaps) + 1
    else:
        n = p["n"]
        gaps = [1] * (n - 1)
    names = LETTERS_UP[:n]
    total = sum(gaps)
    k = 460 / total
    xs = [70 + k * sum(gaps[:i]) for i in range(n)]
    body = [line(40, 80, 560, 80, width=3)]
    if mode == "bus":
        body = [rect(30, 66, 540, 28, "#d1d5db", width=1, stroke="#9ca3af"), line(40, 80, 560, 80, width=2, color="#ffffff", dash="12 10")]
    for i, x in enumerate(xs):
        if mode == "bus":
            body.append(rect(x - 14, 22, 28, 30, "#3a86ff", width=2, rx=4))
            body.append(line(x, 52, x, 66, width=3))
            body.append(text(x, 37, names[i], size=16, fill="#ffffff"))
        else:
            body.append(dot(x, 80, 7, "#e63946"))
            body.append(text(x, 52, names[i], size=22))
    if mode == "length":
        for i, g in enumerate(gaps):
            body.append(text((xs[i] + xs[i + 1]) / 2, 112, f"{g} cm", size=18, fill="#2563eb"))
        ans = total
        opts, idx = numeric(ans, t, mistakes=[max(gaps), total - gaps[0], total - gaps[-1], total + 1])
        a, z = names[0], names[-1]
        vi = (f"Trên một đường thẳng, bạn Hà đánh dấu {n} điểm {', '.join(names)} theo thứ tự như hình vẽ, với "
              + ", ".join(f"{names[i]}{names[i + 1]} = {g} cm" for i, g in enumerate(gaps))
              + ". Đoạn thẳng dài nhất có hai đầu là hai trong các điểm đó dài bao nhiêu xăng-ti-mét?")
        en = (f"Ha marks {n} points {', '.join(names)} in order on a straight line, with "
              + ", ".join(f"{names[i]}{names[i + 1]} = {g} cm" for i, g in enumerate(gaps))
              + ". How long is the longest segment whose ends are two of these points?")
        expl = [
            f"Đoạn thẳng dài nhất nối hai điểm ở hai đầu: đoạn {a}{z}.",
            f"{a}{z} = {' + '.join(map(str, gaps))} = {ans} cm.",
            "Mẹo: Đoạn dài nhất luôn nối điểm đầu tiên với điểm cuối cùng.",
        ]
        return make("measurement", vi, en, opts, idx, expl, svg_doc(600, 130, "".join(body)))
    ans = math.comb(n, 2)
    opts, idx = numeric(ans, t, mistakes=[n - 1, n, 2 * (n - 1), n * (n - 1), ans - 1])
    steps = " + ".join(str(n - 1 - i) for i in range(n - 1))
    if mode == "bus":
        vi = (f"Trên một con đường thẳng có {n} trạm xe buýt {', '.join(names)} như hình vẽ. Mỗi loại vé ghi tên hai trạm khác nhau "
              f"(đi chiều nào cũng dùng chung một loại vé). Cần in bao nhiêu loại vé khác nhau?")
        en = (f"There are {n} bus stops {', '.join(names)} along a straight road as shown. Each kind of ticket names two different stops "
              f"(the same ticket works in both directions). How many different kinds of tickets are needed?")
        first = f"Từ trạm {names[0]} có {n - 1} loại vé đi tới các trạm còn lại."
    else:
        vi = (f"Trên một đường thẳng, bạn Hà đánh dấu {n} điểm {', '.join(names)} như hình vẽ. Có tất cả bao nhiêu đoạn thẳng "
              f"có hai đầu là hai trong các điểm đó?")
        en = (f"Ha marks {n} points {', '.join(names)} on a straight line as shown. How many segments have both ends "
              f"among these points?")
        first = f"Từ điểm {names[0]} nối tới {n - 1} điểm còn lại: {n - 1} đoạn."
    expl = [
        first,
        f"Điểm tiếp theo chỉ nối với các điểm phía sau (đoạn đã đếm thì bỏ qua): {steps} = {ans}.",
        "Mẹo: Đếm từ trái sang phải, mỗi lần bớt đi 1 để không đếm trùng.",
    ]
    return make("spatial", vi, en, opts, idx, expl, svg_doc(600, 120, "".join(body)))


# ============================================================ 4. matchsticks

def stick(a, b):
    (x1, y1), (x2, y2) = a, b
    L = math.hypot(x2 - x1, y2 - y1)
    ux, uy = (x2 - x1) / L, (y2 - y1) / L
    s = (x1 + 4 * ux, y1 + 4 * uy)
    e = (x2 - 4 * ux, y2 - 4 * uy)
    return (line(s[0], s[1], e[0], e[1], width=6, color="#c58b4a")
            + f'<circle cx="{e[0]:.1f}" cy="{e[1]:.1f}" r="4.5" fill="#e63946"/>')


def grid_sticks(R, C):
    edges = set()
    for r in range(R):
        for c in range(C):
            edges |= {((r, c), (r, c + 1)), ((r + 1, c), (r + 1, c + 1)), ((r, c), (r + 1, c)), ((r, c + 1), (r + 1, c + 1))}
    return edges


def tri_sticks(n):
    edges = set()
    for k in range(n):
        i = k // 2
        if k % 2 == 0:
            tri = [("B", i), ("B", i + 1), ("T", i)]
        else:
            tri = [("T", i), ("T", i + 1), ("B", i + 1)]
        for a, b in itertools.combinations(tri, 2):
            edges.add(tuple(sorted([a, b])))
    return edges


def tg_matchsticks(p, t):
    mode = p["mode"]
    body = []
    if mode == "row":
        n = p["n"]
        edges = grid_sticks(1, n)
        ans = len(edges)
        s = min(80, 500 // n)
        x0 = (600 - n * s) / 2
        for (r1, c1), (r2, c2) in sorted(edges):
            body.append(stick((x0 + c1 * s, 20 + r1 * s), (x0 + c2 * s, 20 + r2 * s)))
        h = s + 45
        opts, idx = numeric(ans, t, mistakes=[4 * n, 3 * n, ans + 1, ans - 2])
        vi = f"Bạn Bình dùng que tính xếp {n} hình vuông thành một hàng như hình vẽ. Bạn Bình đã dùng tất cả bao nhiêu que tính?"
        en = f"Binh uses matchsticks to make {n} squares in a row as shown. How many matchsticks did he use?"
        expl = [
            "Hình vuông đầu tiên cần 4 que.",
            f"Mỗi hình vuông sau dùng chung 1 que với hình trước nên chỉ cần thêm 3 que: 4 + 3 × {n - 1} = {ans}.",
            f"Hoặc đếm: {n} que hàng trên + {n} que hàng dưới + {n + 1} que đứng = {ans} que.",
        ]
        return make("spatial", vi, en, opts, idx, expl, svg_doc(600, h, "".join(body)))
    if mode == "tri":
        N = p["n"]
        ans = len(tri_sticks(N))
        s = 60
        h = s * 0.87
        widths = [(k + 1) * s / 2 for k in (1, 2, 3)]
        slots = [max(w, 120) for w in widths]
        xs = (600 - sum(slots) - 2 * 40) / 2
        for k, w, slot in zip((1, 2, 3), widths, slots):
            edges = tri_sticks(k)
            left = xs + (slot - w) / 2

            def pt(v, left=left):
                kind, i = v
                return (left + i * s + (s / 2 if kind == "T" else 0), 25 + (0 if kind == "T" else h))
            for a, b in sorted(edges):
                body.append(stick(pt(a), pt(b)))
            body.append(text(xs + slot / 2, 25 + h + 28, f"Hình {k}: {len(edges)} que", size=16))
            xs += slot + 40
        opts, idx = numeric(ans, t, mistakes=[3 * N, 2 * N, ans + 2, ans - 2, 2 * N + 3])
        vi = (f"Bạn Hoa xếp que tính thành các hình tam giác nối tiếp nhau như hình vẽ: Hình 1 có 1 tam giác, Hình 2 có 2 tam giác, "
              f"Hình 3 có 3 tam giác. Cứ xếp như vậy, để được hình có {N} tam giác thì Hoa cần bao nhiêu que tính?")
        en = (f"Hoa builds rows of triangles with matchsticks as shown: Figure 1 has 1 triangle, Figure 2 has 2, Figure 3 has 3. "
              f"Continuing this way, how many matchsticks does she need for {N} triangles?")
        expl = [
            "Tam giác đầu tiên cần 3 que. Mỗi tam giác sau dùng chung 1 que với tam giác trước nên chỉ thêm 2 que.",
            f"Với {N} tam giác: 3 + 2 × {N - 1} = {ans} que.",
            "Mẹo: Kiểm tra với hình vẽ: 3, 5, 7 que – mỗi lần thêm 2 que.",
        ]
        return make("spatial", vi, en, opts, idx, expl, svg_doc(600, int(25 + h + 50), "".join(body)))
    # grid: small example drawn, bigger grid asked
    er, ec = p["example"]
    R, C = p["rows"], p["cols"]
    ex = grid_sticks(er, ec)
    ans = len(grid_sticks(R, C))
    s = 60
    x0 = (600 - ec * s) / 2
    for (r1, c1), (r2, c2) in sorted(ex):
        body.append(stick((x0 + c1 * s, 15 + r1 * s), (x0 + c2 * s, 15 + r2 * s)))
    body.append(text(300, 15 + er * s + 28, f"{len(ex)} que tính", size=18))
    opts, idx = numeric(ans, t, mistakes=[4 * R * C, 3 * R * C + 1, ans - 1, ans + 2, (R + 1) * (C + 1)])
    vi = (f"Bạn Lan dùng {len(ex)} que tính để xếp hình gồm {er} hàng, mỗi hàng {ec} ô vuông như hình vẽ. "
          f"Để xếp hình gồm {R} hàng, mỗi hàng {C} ô vuông theo cách như vậy, Lan cần bao nhiêu que tính?")
    en = (f"Lan uses {len(ex)} matchsticks to make {er} rows of {ec} squares as shown. "
          f"How many matchsticks does she need to make {R} rows of {C} squares in the same way?")
    expl = [
        f"Que nằm ngang: có {R + 1} đường ngang, mỗi đường {C} que: {R + 1} × {C} = {(R + 1) * C} que.",
        f"Que đứng: có {R} hàng, mỗi hàng {C + 1} que: {R} × {C + 1} = {R * (C + 1)} que.",
        f"Tổng cộng: {(R + 1) * C} + {R * (C + 1)} = {ans} que tính.",
        f"Mẹo: Thử lại với hình mẫu: {er + 1} × {ec} + {er} × {ec + 1} = {len(ex)} que – đúng!",
    ]
    return make("spatial", vi, en, opts, idx, expl, svg_doc(600, 15 + er * s + 50, "".join(body)))


# ============================================================ 5. height map (numbers on a grid)

def tg_height_map(p, t):
    H = [list(r) for r in p["heights"]]  # row 0 = back, last row = front
    R, C = len(H), len(H[0])
    mode = p["mode"]
    total = sum(map(sum, H))
    front_cols = [max(H[r][c] for r in range(R)) for c in range(C)]
    side_rows = [max(row) for row in H]
    top = max(map(max, H))
    cell = 64
    x0 = (600 - C * cell) / 2
    body = []
    for r in range(R):
        for c in range(C):
            x, y = x0 + c * cell, 12 + r * cell
            body.append(rect(x, y, cell, cell, "#dbeafe", width=3))
            body.append(text(x + cell / 2, y + cell / 2 + 1, str(H[r][c]), size=28, fill="#1d4ed8"))
    yb = 12 + R * cell
    body.append(arrow(300, yb + 52, 300, yb + 12, color="#e63946"))
    body.append(text(300 + 18, yb + 40, "Phía trước", size=16, anchor="start", fill="#e63946"))
    svg = svg_doc(600, yb + 62, "".join(body))
    intro_vi = (f"Trên mỗi ô của bảng {R} × {C}, bạn Khoa xếp chồng các khối lập phương bằng nhau. "
                "Số trong mỗi ô cho biết số khối xếp chồng ở ô đó.")
    intro_en = (f"On each square of a {R} × {C} board, Khoa stacks equal cubes. "
                "The number in each square tells how many cubes are stacked there.")
    if mode == "total":
        ans = total
        opts, idx = numeric(ans, t, mistakes=[R * C, top * R * C, ans - 1, ans + 2, sum(front_cols)])
        vi = intro_vi + " Bạn Khoa đã dùng tất cả bao nhiêu khối lập phương?"
        en = intro_en + " How many cubes did Khoa use altogether?"
        expl = [f"Hàng {i + 1}: {' + '.join(map(str, row))} = {sum(row)} khối." for i, row in enumerate(H)]
        expl.append(f"Tổng: {' + '.join(str(sum(row)) for row in H)} = {ans} khối lập phương.")
        return make("spatial", vi, en, opts, idx, expl, svg)
    if mode == "front":
        ans = sum(front_cols)
        opts, idx = numeric(ans, t, mistakes=[total, sum(side_rows), R * C, ans + 1, ans - 1])
        vi = (intro_vi.replace("bạn Khoa", "bạn Mai").replace("Bạn Khoa", "Bạn Mai")
              + " Nhìn từ phía trước (theo mũi tên), Mai thấy một hình gồm bao nhiêu ô vuông?")
        en = intro_en.replace("Khoa", "Mai") + " Looking from the front (along the arrow), how many squares does Mai see?"
        expl = [
            "Nhìn từ phía trước, ở mỗi cột ta chỉ thấy chồng khối cao nhất của cột đó (các chồng thấp hơn bị che khuất).",
            "Chồng cao nhất của từng cột (từ trái sang phải): " + ", ".join(map(str, front_cols)) + ".",
            f"Số ô vuông nhìn thấy: {' + '.join(map(str, front_cols))} = {ans}.",
        ]
        return make("spatial", vi, en, opts, idx, expl, svg)
    # fill to a full box
    ans = R * C * top - total
    opts, idx = numeric(ans, t, mistakes=[R * C * top, total, ans - 1, ans + 2, R * C * top - sum(front_cols)])
    vi = (intro_vi.replace("bạn Khoa", "bạn Tú").replace("Bạn Khoa", "Bạn Tú")
          + f" Bạn Tú muốn xếp thêm khối để mọi ô đều có chồng cao {top} khối (thành một khối hộp đặc). Tú cần thêm ít nhất bao nhiêu khối?")
    en = (intro_en.replace("Khoa", "Tu")
          + f" Tu wants to add cubes so that every square has a stack {top} cubes tall (a solid box). How many cubes must Tu add?")
    expl = [
        f"Khối hộp đặc cần {R} × {C} = {R * C} chồng, mỗi chồng {top} khối: {R * C} × {top} = {R * C * top} khối.",
        f"Hiện có: {' + '.join(str(h) for row in H for h in row)} = {total} khối.",
        f"Cần thêm: {R * C * top} − {total} = {ans} khối.",
        "Mẹo: Có thể đếm số khối còn thiếu ở từng ô: " + " + ".join(str(top - h) for row in H for h in row) + f" = {ans}.",
    ]
    return make("spatial", vi, en, opts, idx, expl, svg)


# ============================================================ 6. perimeter of a rectilinear shape

def poly_perimeter(pts):
    return sum(abs(pts[i][0] - pts[i - 1][0]) + abs(pts[i][1] - pts[i - 1][1]) for i in range(len(pts)))


def tg_perimeter_shape(p, t):
    mode = p["mode"]
    W, Hh = p["W"], p["H"]
    unit = p.get("unit", "cm")
    if mode == "L":
        cw, ch = p["cut"]
        pts = [(0, 0), (W - cw, 0), (W - cw, ch), (W, ch), (W, Hh), (0, Hh)]
        labels = "all"
    elif mode == "stairs":
        k = p["steps"]
        sw, sh = W // k, Hh // k
        if sw * k != W or sh * k != Hh:
            raise BuildError("stairs must divide evenly")
        pts = [(0, 0), (sw, 0)]
        for i in range(1, k):
            pts += [(i * sw, i * sh), ((i + 1) * sw, i * sh)]
        pts += [(W, Hh), (0, Hh)]
        labels = "outer"
    else:  # notch on the top side
        nx, nw, d = p["notch"]
        pts = [(0, 0), (nx, 0), (nx, d), (nx + nw, d), (nx + nw, 0), (W, 0), (W, Hh), (0, Hh)]
        labels = "notch"
    ans = poly_perimeter(pts)
    sc = min(380 / W, 220 / Hh)
    x0 = (600 - W * sc) / 2
    y0 = 30
    P = [(x0 + x * sc, y0 + y * sc) for x, y in pts]
    body = [poly(P, "#bbf7d0", width=3)]

    def lab(a, b, val, side):
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        off = {"up": (0, -14), "down": (0, 16), "left": (-12, 0), "right": (12, 0)}[side]
        anchor = "end" if side == "left" else "start" if side == "right" else "middle"
        return text(mx + off[0], my + off[1], f"{val} {unit}", size=16, anchor=anchor, fill="#1d4ed8")

    cx = x0 + W * sc / 2
    cy = y0 + Hh * sc / 2
    if labels == "all":
        for i in range(len(pts)):
            a, b = P[i - 1], P[i]
            val = abs(pts[i][0] - pts[i - 1][0]) + abs(pts[i][1] - pts[i - 1][1])
            mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            if a[1] == b[1]:
                side = "up" if my < cy or (pts[i][1] == ch and pts[i - 1][1] == ch) else "down"
                if pts[i][1] == ch and 0 < ch < Hh:
                    side = "up"
            else:
                side = "right" if mx > cx else "left"
            body.append(lab(a, b, val, side))
    elif labels == "outer":
        body.append(lab(P[-1], P[-2], W, "down"))
        body.append(lab(P[0], P[-1], Hh, "left"))
    else:
        body.append(lab(P[-2], P[-1], W, "down"))
        body.append(lab(P[-1], P[0], Hh, "left"))
        body.append(lab(P[1], P[2], d, "left"))
        body.append(lab(P[2], P[3], nw, "down"))
    svg = svg_doc(600, int(y0 + Hh * sc + 35), "".join(body))
    if mode == "L":
        sides = [abs(pts[i][0] - pts[i - 1][0]) + abs(pts[i][1] - pts[i - 1][1]) for i in range(len(pts))]
        opts, idx = numeric(ans, t, mistakes=[2 * (W + Hh) - 2 * ch, ans - cw, ans + ch, sum(sides[:-1]), W * 2 + Hh])
        vi = (f"Mảnh vườn nhà bác Tư có dạng như hình vẽ (độ dài các cạnh ghi trên hình, đơn vị: {unit}). "
              f"Bác muốn rào xung quanh mảnh vườn. Hàng rào dài bao nhiêu mét?")
        en = (f"Uncle Tu's garden has the shape shown (side lengths in {unit}). He wants to fence all around it. "
              f"How many metres long is the fence?")
        expl = [
            "Hàng rào chạy quanh mép vườn, nên độ dài hàng rào bằng chu vi hình.",
            f"Cộng tất cả các cạnh: {' + '.join(map(str, sides))} = {ans} {unit}.",
            "Mẹo: Đánh dấu cạnh đã cộng để không bỏ sót hay cộng trùng.",
        ]
        return make("measurement", vi, en, [f"{o} {unit}" for o in opts], idx, expl, svg)
    if mode == "stairs":
        opts, idx = numeric(ans, t, mistakes=[W + Hh, 2 * (W + Hh) - sw - sh, 2 * (W + Hh) + 2 * sh, ans + 2], step=2)
        vi = (f"Một bậc thang gồm {k} bậc bằng nhau được vẽ như hình. Chiều ngang cả bậc thang là {W} cm, chiều cao là {Hh} cm. "
              f"Một chú kiến bò một vòng quanh mép hình. Chú kiến bò được bao nhiêu xăng-ti-mét?")
        en = (f"A staircase with {k} equal steps is drawn as shown. It is {W} cm wide and {Hh} cm tall. "
              f"An ant crawls once around the edge of the shape. How far does it crawl?")
        expl = [
            f"Các đoạn nằm ngang ở bậc thang ghép lại dài đúng bằng cạnh đáy: {W} cm. Các đoạn đứng ghép lại cao đúng bằng cạnh trái: {Hh} cm.",
            f"Vậy chu vi bằng chu vi hình chữ nhật {W} cm × {Hh} cm: ({W} + {Hh}) × 2 = {ans} cm.",
            "Mẹo: “Đẩy” các bậc ra ngoài sẽ thành hình chữ nhật có cùng chu vi.",
        ]
        return make("measurement", vi, en, [f"{o} cm" for o in opts], idx, expl, svg)
    base = 2 * (W + Hh)
    opts, idx = numeric(ans, t, mistakes=[base, base + d, base + 2 * nw, base - 2 * d], step=1)
    vi = (f"Từ một tấm bìa hình chữ nhật dài {W} cm, rộng {Hh} cm, bạn Vy cắt bỏ một miếng hình chữ nhật ở cạnh trên như hình vẽ "
          f"(chỗ khoét sâu {d} cm, rộng {nw} cm). Chu vi tấm bìa còn lại là bao nhiêu xăng-ti-mét?")
    en = (f"From a {W} cm by {Hh} cm rectangular card, Vy cuts away a rectangle at the top edge as shown "
          f"(the notch is {d} cm deep and {nw} cm wide). What is the perimeter of the remaining card?")
    expl = [
        f"Chu vi tấm bìa lúc đầu: ({W} + {Hh}) × 2 = {base} cm.",
        f"Đáy chỗ khoét dài {nw} cm, bù đúng cho {nw} cm bị cắt mất ở cạnh trên. Nhưng có thêm 2 cạnh đứng, mỗi cạnh {d} cm.",
        f"Chu vi mới: {base} + {d} + {d} = {ans} cm.",
        "Mẹo: Khoét vào giữa cạnh làm chu vi dài thêm hai lần độ sâu.",
    ]
    return make("measurement", vi, en, [f"{o} cm" for o in opts], idx, expl, svg)


# ============================================================ 7. rectangles put together / cut apart

def tg_join_rects(p, t):
    mode = p["mode"]
    body = []
    if mode == "squares":
        n, a = p["n"], p["side"]
        W, H = n * a, a
        ans = 2 * (W + H)
        k = min(480 / W, 120 / H)
        x0 = (600 - W * k) / 2
        for i in range(n):
            body.append(rect(x0 + i * a * k, 20, a * k, a * k, "#fde68a", width=3))
        body.append(text(x0 + a * k / 2, 20 + a * k + 18, f"{a} cm", size=16, fill="#1d4ed8"))
        svg = svg_doc(600, int(20 + a * k + 35), "".join(body))
        opts, idx = numeric(ans, t, mistakes=[4 * a * n, 2 * W, ans + 2 * a, W + H], step=2)
        vi = (f"Bé Na xếp {n} viên gạch hình vuông, mỗi viên cạnh {a} cm, thành một hàng như hình vẽ. "
              f"Chu vi hình chữ nhật tạo thành là bao nhiêu xăng-ti-mét?")
        en = (f"Na lays {n} square tiles with side {a} cm in a row as shown. "
              f"What is the perimeter of the rectangle formed?")
        expl = [
            f"Hình chữ nhật dài {n} × {a} = {W} cm, rộng {a} cm.",
            f"Chu vi: ({W} + {H}) × 2 = {ans} cm.",
            f"Mẹo: Không lấy {n} × {4 * a} = {4 * a * n} cm vì các cạnh ghép vào nhau nằm bên trong, không thuộc chu vi.",
        ]
        return make("measurement", vi, en, [f"{o} cm" for o in opts], idx, expl, svg)
    if mode == "long":
        n, L, S = p["n"], p["long"], p["short"]
        W, H = L, n * S
        ans = 2 * (W + H)
        k = min(300 / W, 230 / H)
        x0 = (600 - W * k) / 2
        for i in range(n):
            body.append(rect(x0, 15 + i * S * k, L * k, S * k, ["#fecaca", "#bfdbfe", "#bbf7d0", "#fde68a", "#e9d5ff"][i % 5], width=3))
        body.append(text(x0 + L * k / 2, 15 + H * k + 18, f"{L} cm", size=16, fill="#1d4ed8"))
        body.append(text(x0 + L * k + 10, 15 + S * k / 2, f"{S} cm", size=16, anchor="start", fill="#1d4ed8"))
        svg = svg_doc(600, int(15 + H * k + 35), "".join(body))
        opts, idx = numeric(ans, t, mistakes=[n * 2 * (L + S), 2 * (n * L + S), ans - 2 * S, ans + 2 * S], step=2)
        vi = (f"Chú Ba ghép {n} tấm ván hình chữ nhật giống nhau, mỗi tấm dài {L} cm, rộng {S} cm, sát cạnh dài vào nhau như hình vẽ. "
              f"Chu vi tấm lớn ghép được là bao nhiêu xăng-ti-mét?")
        en = (f"Uncle Ba puts {n} identical boards, each {L} cm long and {S} cm wide, together along their long sides as shown. "
              f"What is the perimeter of the big board?")
        expl = [
            f"Tấm lớn là hình chữ nhật dài {L} cm, rộng {n} × {S} = {H} cm.",
            f"Chu vi: ({L} + {H}) × 2 = {ans} cm.",
            "Mẹo: Vẽ lại hình chữ nhật lớn rồi tìm chiều dài, chiều rộng của nó.",
        ]
        return make("measurement", vi, en, [f"{o} cm" for o in opts], idx, expl, svg)
    # strips: square with perimeter P cut into k equal strips
    P, k = p["perimeter"], p["k"]
    S = P // 4
    if S * 4 != P or S % k:
        raise BuildError("strip sizes")
    w = S // k
    ans = 2 * (S + w)
    sc = 220 / S
    x0 = (600 - S * sc) / 2
    body.append(rect(x0, 15, S * sc, S * sc, "#e9d5ff", width=3))
    for i in range(1, k):
        body.append(line(x0 + i * w * sc, 15, x0 + i * w * sc, 15 + S * sc, width=3, color="#e63946", dash="10 7"))
    body.append(text(x0 + S * sc + 14, 15 + S * sc / 2, f"Chu vi {P} cm", size=16, anchor="start", fill="#1d4ed8"))
    svg = svg_doc(600, int(15 + S * sc + 20), "".join(body))
    opts, idx = numeric(ans, t, mistakes=[P // k, 2 * (S + w) - w * 2, P, ans + 2, 4 * w], step=2)
    vi = (f"Một tờ giấy hình vuông có chu vi {P} cm. Bạn Mai cắt theo các đường nét đứt để được {k} băng giấy hình chữ nhật bằng nhau. "
          f"Chu vi một băng giấy là bao nhiêu xăng-ti-mét?")
    en = (f"A square sheet of paper has perimeter {P} cm. Mai cuts along the dashed lines into {k} equal rectangular strips. "
          f"What is the perimeter of one strip?")
    expl = [
        f"Cạnh tờ giấy hình vuông: {P} : 4 = {S} cm.",
        f"Mỗi băng giấy dài {S} cm, rộng {S} : {k} = {w} cm.",
        f"Chu vi một băng: ({S} + {w}) × 2 = {ans} cm.",
        f"Mẹo: Chu vi một băng không phải {P} : {k} vì băng giấy có thêm các cạnh mới do cắt.",
    ]
    return make("measurement", vi, en, [f"{o} cm" for o in opts], idx, expl, svg)


# ============================================================ 8. cuts and pieces

def tg_cuts(p, t):
    mode = p["mode"]
    body = []
    if mode == "ribbon":
        n = p["pieces"]
        ans = n - 1
        body.append(rect(60, 40, 480, 34, "#ff70a6", width=2, rx=4))
        body.append(line(60, 57, 540, 57, width=2, color="#ffffff", dash="6 8"))
        x, y = 300, 104
        body.append(f'<circle cx="{x - 8}" cy="{y + 10}" r="7" fill="none" stroke="{INK}" stroke-width="3"/>'
                    f'<circle cx="{x + 8}" cy="{y + 10}" r="7" fill="none" stroke="{INK}" stroke-width="3"/>'
                    + line(x - 5, y + 4, x + 10, y - 20, width=3) + line(x + 5, y + 4, x - 10, y - 20, width=3))
        opts, idx = numeric(ans, t, mistakes=[n, n + 1, n - 2, 2 * n])
        vi = (f"Cô giáo cắt một sợi ruy băng thành {n} đoạn để buộc quà. Mỗi nhát kéo cắt sợi ruy băng làm hai. "
              f"Cô cần cắt ít nhất bao nhiêu nhát kéo?")
        en = (f"The teacher cuts a ribbon into {n} pieces to tie presents. Each snip cuts one piece into two. "
              f"What is the least number of snips she needs?")
        expl = [
            "Mỗi nhát cắt làm số đoạn tăng thêm 1: chưa cắt có 1 đoạn, cắt 1 nhát có 2 đoạn, cắt 2 nhát có 3 đoạn...",
            f"Muốn có {n} đoạn thì cần {n} − 1 = {ans} nhát cắt.",
            "Mẹo: Số nhát cắt luôn ít hơn số đoạn 1 đơn vị.",
        ]
        return make("measurement", vi, en, opts, idx, expl, svg_doc(600, 135, "".join(body)))
    if mode == "cake":
        a, b = p["down"], p["across"]
        ans = (a + 1) * (b + 1)
        W, H = 420, 200
        x0, y0 = 90, 30
        body.append(rect(x0, y0, W, H, "#fde68a", width=3, rx=14))
        for i in range(1, a + 1):
            x = x0 + i * W / (a + 1)
            body.append(poly([(x, y0 - 2), (x - 7, y0 - 16), (x + 7, y0 - 16)], "#e63946", stroke="#e63946"))
            body.append(poly([(x, y0 + H + 2), (x - 7, y0 + H + 16), (x + 7, y0 + H + 16)], "#e63946", stroke="#e63946"))
        for j in range(1, b + 1):
            y = y0 + j * H / (b + 1)
            body.append(poly([(x0 - 2, y), (x0 - 16, y - 7), (x0 - 16, y + 7)], "#3a86ff", stroke="#3a86ff"))
            body.append(poly([(x0 + W + 2, y), (x0 + W + 16, y - 7), (x0 + W + 16, y + 7)], "#3a86ff", stroke="#3a86ff"))
        opts, idx = numeric(ans, t, mistakes=[a + b + 1, a + b + 2, a * b, ans + 1, ans - 2])
        vi = (f"Mẹ cắt một chiếc bánh hình chữ nhật bằng {a} nhát dao thẳng từ trên xuống (giữa hai mũi tên đỏ) và {b} nhát dao thẳng "
              f"từ trái sang phải (giữa hai mũi tên xanh) như hình vẽ. Mẹ được bao nhiêu miếng bánh?")
        en = (f"Mom cuts a rectangular cake with {a} straight cuts from top to bottom (between the red arrows) and {b} straight cuts "
              f"from left to right (between the blue arrows). How many pieces does she get?")
        expl = [
            f"{a} nhát dọc chia bánh thành {a + 1} cột.",
            f"{b} nhát ngang chia mỗi cột thành {b + 1} miếng.",
            f"Số miếng bánh: {a + 1} × {b + 1} = {ans} miếng.",
            "Mẹo: Kẻ thử các đường cắt lên hình rồi đếm từng hàng.",
        ]
        return make("spatial", vi, en, opts, idx, expl, svg_doc(600, 275, "".join(body)))
    # log: cutting time with rests
    n, m, r = p["pieces"], p["minutes"], p["rest"]
    cuts = n - 1
    ans = cuts * m + (cuts - 1) * r
    x0, y0, W, H = 70, 40, 440, 70
    body.append(rect(x0, y0, W, H, "#c58b4a", width=3, rx=10))
    body.append(f'<ellipse cx="{x0 + W}" cy="{y0 + H / 2}" rx="18" ry="{H / 2}" fill="#e9c46a" stroke="{INK}" stroke-width="3"/>')
    for i in range(1, n):
        x = x0 + i * W / n
        body.append(line(x, y0 - 12, x, y0 + H + 12, width=2, color="#e63946", dash="8 6"))
    opts, idx = numeric(ans, t, mistakes=[n * m + (n - 1) * r, cuts * m + cuts * r, cuts * m, n * m])
    vi = (f"Bác thợ mộc cưa một khúc gỗ thành {n} đoạn theo các vạch như hình vẽ. Mỗi lần cưa mất {m} phút, "
          f"sau mỗi lần cưa bác nghỉ {r} phút (cưa xong lần cuối thì không nghỉ nữa). Bác làm xong hết bao nhiêu phút?")
    en = (f"A carpenter saws a log into {n} pieces along the marks shown. Each cut takes {m} minutes, and he rests {r} minutes "
          f"after each cut (but not after the last one). How many minutes does the whole job take?")
    expl = [
        f"Cưa thành {n} đoạn cần {n} − 1 = {cuts} lần cưa: {cuts} × {m} = {cuts * m} phút.",
        f"Số lần nghỉ ít hơn số lần cưa 1: {cuts - 1} lần nghỉ, {cuts - 1} × {r} = {(cuts - 1) * r} phút.",
        f"Tổng thời gian: {cuts * m} + {(cuts - 1) * r} = {ans} phút.",
    ]
    return make("measurement", vi, en, [f"{o} phút" for o in opts], idx, expl, svg_doc(600, 150, "".join(body)))


# ============================================================ 9. symmetry

SYM_V = set("AHIMOTUVWXY")
SYM_BOTH = set("HIOX")


def sym_shape(kind, cx, cy):
    """Simple shapes; returns (svg, has_mirror_line)."""
    if kind == "circle":
        return shape("circle", cx, cy, 26, "#ffbe0b"), True
    if kind == "heart":
        return shape("heart", cx, cy + 4, 30, "#ff70a6"), True
    if kind == "star":
        return shape("star", cx, cy + 2, 26, "#ffbe0b"), True
    if kind == "iso":
        return poly([(cx, cy - 30), (cx - 26, cy + 26), (cx + 26, cy + 26)], "#2a9d8f"), True
    if kind == "arrow":
        return poly([(cx, cy - 30), (cx - 24, cy - 6), (cx - 10, cy - 6), (cx - 10, cy + 28), (cx + 10, cy + 28),
                     (cx + 10, cy - 6), (cx + 24, cy - 6)], "#3a86ff"), True
    if kind == "trap":
        return poly([(cx - 14, cy - 22), (cx + 14, cy - 22), (cx + 30, cy + 22), (cx - 30, cy + 22)], "#8338ec"), True
    if kind == "right":
        return poly([(cx - 18, cy - 30), (cx - 18, cy + 28), (cx + 12, cy + 28)], "#e63946"), False  # clearly uneven legs
    if kind == "para":
        return poly([(cx - 16, cy - 20), (cx + 32, cy - 20), (cx + 16, cy + 20), (cx - 32, cy + 20)], "#fb8500"), False
    if kind == "flag":
        return (line(cx - 18, cy - 30, cx - 18, cy + 30, width=4)
                + poly([(cx - 18, cy - 30), (cx + 26, cy - 16), (cx - 18, cy - 2)], "#e63946")), False
    if kind == "rtrap":
        return poly([(cx - 26, cy - 22), (cx + 6, cy - 22), (cx + 28, cy + 22), (cx - 26, cy + 22)], "#2a9d8f"), False
    raise BuildError(kind)


def tg_symmetry(p, t):
    mode = p["mode"]
    items = p["items"]
    n = len(items)
    gap = 560 / n
    body = []
    flags = []
    for i, it in enumerate(items):
        cx = 20 + gap * (i + 0.5)
        if mode == "shapes":
            s, ok = sym_shape(it, cx, 50)
            body.append(s)
            flags.append(ok)
        else:
            cw = min(60, gap - 10)
            body.append(rect(cx - cw / 2, 15, cw, 70, "#f1f5f9", width=2, rx=8))
            body.append(text(cx, 53, it, size=44, fill="#1d4ed8"))
            flags.append(it in (SYM_V if mode == "letters_v" else SYM_BOTH))
    ans = sum(flags)
    yes = [items[i] for i in range(n) if flags[i]]
    opts, idx = numeric(ans, t, mistakes=[n - ans, ans + 1, ans - 1, ans + 2], lo=0)
    if mode == "shapes":
        names = {"circle": "hình tròn", "heart": "trái tim", "star": "ngôi sao", "iso": "tam giác cân", "arrow": "mũi tên",
                 "trap": "hình thang cân"}
        vi = (f"Bạn Hương cắt {n} hình bằng giấy màu như hình vẽ. Có bao nhiêu hình có thể gấp đôi lại sao cho hai nửa "
              f"trùng khít lên nhau?")
        en = (f"Huong cuts out {n} paper shapes as shown. How many of them can be folded in half so that the two halves "
              f"match exactly?")
        expl = [
            "Một hình gấp đôi trùng khít khi có một đường thẳng chia hình thành hai nửa giống hệt nhau như soi gương.",
            "Các hình gấp được: " + ", ".join(names[x] for x in yes) + ".",
            f"Các hình còn lại (tam giác vuông lệch, hình bình hành, lá cờ, hình thang vuông...) không gấp trùng khít được. Đáp số: {ans} hình.",
        ]
        return make("spatial", vi, en, opts, idx, expl, svg_doc(600, 100, "".join(body)))
    if mode == "letters_v":
        vi = (f"Bạn Phúc soi {n} chữ cái in hoa dưới đây vào một chiếc gương dựng đứng. Có bao nhiêu chữ cái mà hình trong gương "
              f"trông giống hệt chữ ban đầu (chữ có trục đối xứng dọc)?")
        en = (f"Phuc holds the {n} capital letters below up to an upright mirror. For how many letters does the reflection look "
              f"exactly like the original (letters with a vertical line of symmetry)?")
        expl = [
            "Chữ có trục đối xứng dọc: kẻ một đường thẳng đứng ở giữa, nửa trái và nửa phải giống hệt nhau.",
            "Các chữ như vậy: " + ", ".join(yes) + ".",
            f"Có {ans} chữ cái. Các chữ còn lại khi soi gương bị quay ngược.",
        ]
    else:
        vi = (f"Trong {n} chữ cái in hoa dưới đây, có bao nhiêu chữ vừa có trục đối xứng dọc vừa có trục đối xứng ngang "
              f"(gấp theo chiều dọc hay chiều ngang đều trùng khít)?")
        en = (f"Among the {n} capital letters below, how many have both a vertical and a horizontal line of symmetry "
              f"(they match when folded either way)?")
        expl = [
            "Kiểm tra từng chữ: gấp theo đường dọc ở giữa, rồi gấp theo đường ngang ở giữa.",
            "Chữ thỏa mãn cả hai: " + ", ".join(yes) + ".",
            f"Có {ans} chữ. Ví dụ chữ A chỉ có trục dọc, chữ B chỉ có trục ngang.",
        ]
    return make("spatial", vi, en, opts, idx, expl, svg_doc(600, 100, "".join(body)))


# ============================================================ 10. cube nets

def fold_net(cells):
    cells = [tuple(c) for c in cells]
    start = cells[0]
    frames = {start: ((0, 0, -1), (1, 0, 0), (0, 1, 0))}  # normal, east, south
    stack = [start]
    neg = lambda v: tuple(-x for x in v)  # noqa: E731
    while stack:
        cur = stack.pop()
        n, e, s = frames[cur]
        r, c = cur
        for (dr, dc), f in (((0, 1), lambda: (e, neg(n), s)), ((0, -1), lambda: (neg(e), n, s)),
                            ((1, 0), lambda: (s, e, neg(n))), ((-1, 0), lambda: (neg(s), e, n))):
            nb = (r + dr, c + dc)
            if nb in cells and nb not in frames:
                frames[nb] = f()
                stack.append(nb)
    normals = [frames[c][0] for c in cells]
    if len(frames) != 6 or len(set(normals)) != 6:
        raise BuildError("not a cube net")
    opposite = {}
    for a in cells:
        for b in cells:
            if frames[a][0] == neg(frames[b][0]):
                opposite[a] = b
    return opposite


COLOR_VI = {"#e63946": "Đỏ", "#ffbe0b": "Vàng", "#2a9d8f": "Xanh lá", "#3a86ff": "Xanh dương", "#8338ec": "Tím", "#fb8500": "Cam"}
COLOR_EN = {"#e63946": "red", "#ffbe0b": "yellow", "#2a9d8f": "green", "#3a86ff": "blue", "#8338ec": "purple", "#fb8500": "orange"}


def tg_cube_net(p, t):
    cells = [tuple(c) for c in p["cells"]]
    labels = p["labels"]
    mode = p["mode"]
    opp = fold_net(cells)
    lab = dict(zip(cells, labels))
    R = max(r for r, _ in cells) + 1
    C = max(c for _, c in cells) + 1
    s = min(62, 260 // R)
    x0 = (600 - C * s) / 2
    body = []
    for cell in cells:
        r, c = cell
        x, y = x0 + c * s, 12 + r * s
        if mode == "color":
            body.append(rect(x, y, s, s, lab[cell], width=3))
        else:
            mark = mode == "digit" and lab[cell] == p["marked"]
            body.append(rect(x, y, s, s, "#fde68a" if mark else "#ffffff", width=3))
            body.append(text(x + s / 2, y + s / 2 + 1, str(lab[cell]), size=28))
    svg = svg_doc(600, R * s + 25, "".join(body))
    pairs = []
    for a in cells:
        b = opp[a]
        if cells.index(a) < cells.index(b):
            pairs.append((lab[a], lab[b]))
    if mode == "sum":
        sums = [a + b for a, b in pairs]
        ans = max(sums)
        opts, idx = numeric(ans, t, mistakes=[11, 12 if ans != 12 else 10] + sums)
        vi = ("Bạn Quân gấp hình bên thành một hình lập phương rồi cộng hai số nằm trên hai mặt đối diện nhau. "
              "Tổng lớn nhất Quân có thể nhận được là bao nhiêu?")
        en = ("Quan folds the net into a cube and adds the two numbers on opposite faces. "
              "What is the largest such sum he can get?")
        expl = [
            "Khi gấp, hai ô cách nhau đúng 1 ô trên cùng một hàng thẳng sẽ nằm đối diện nhau; ở phần hình chữ Z, hai ô ở hai đầu chữ Z đối diện nhau.",
            "Ba cặp mặt đối diện: " + "; ".join(f"{a} và {b}" for a, b in pairs) + ".",
            "Tổng từng cặp: " + ", ".join(f"{a} + {b} = {a + b}" for a, b in pairs) + f". Tổng lớn nhất là {ans}.",
        ]
        return make("spatial", vi, en, opts, idx, expl, svg)
    marked_cell = next(c for c in cells if lab[c] == p["marked"])
    ans_lab = lab[opp[marked_cell]]
    if mode == "color":
        others = [COLOR_VI[lab[c]] for c in cells if c not in (marked_cell, opp[marked_cell])]
        opts, idx = place(COLOR_VI[ans_lab], others, t)
        mv = COLOR_VI[p["marked"]].lower()
        vi = (f"Bạn Thảo tô màu 6 ô vuông như hình vẽ rồi gấp lại thành một hình lập phương. Mặt nằm đối diện với mặt màu {mv} có màu gì?")
        en = (f"Thao colours the 6 squares as shown and folds them into a cube. What colour is the face opposite the "
              f"{COLOR_EN[p['marked']]} face?")
        a_txt, b_txt = mv, COLOR_VI[ans_lab].lower()
    else:
        others = [str(lab[c]) for c in cells if c not in (marked_cell, opp[marked_cell])]
        opts, idx = place(str(ans_lab), others, t)
        vi = (f"Bạn Đức gấp hình bên thành một con xúc xắc hình lập phương. Mặt nằm đối diện với mặt số {p['marked']} "
              f"(ô tô vàng) là mặt số mấy?")
        en = (f"Duc folds the net into a cube-shaped die. Which number is on the face opposite the face with {p['marked']} "
              f"(the yellow square)?")
        a_txt, b_txt = f"số {p['marked']}", f"số {ans_lab}"
    (r1, c1), (r2, c2) = marked_cell, opp[marked_cell]
    if (r1 == r2 and abs(c1 - c2) == 2) or (c1 == c2 and abs(r1 - r2) == 2):
        why = f"Ô {a_txt} và ô {b_txt} nằm trên cùng một hàng thẳng và cách nhau đúng 1 ô, nên khi gấp chúng đối diện nhau."
    else:
        why = f"Ô {a_txt} và ô {b_txt} nằm ở hai đầu của phần hình chữ Z, nên khi gấp chúng đối diện nhau."
    others_adj = [x for x in opts if x != opts[idx]]
    expl = [
        "Tưởng tượng gấp: các ô chung cạnh với một ô sẽ thành các mặt bên cạnh nó, không thể đối diện.",
        why,
        "Các mặt còn lại (" + ", ".join(others_adj) + ") đều là mặt bên cạnh.",
    ]
    return make("spatial", vi, en, opts, idx, expl, svg)


# ============================================================ 11. turning a 3x3 card

def tg_rotate(p, t):
    r0, c0 = p["cell"]
    turn = p["turn"]
    icon = p["icon"]
    rot = {
        "cw": lambda r, c: (c, 2 - r),
        "ccw": lambda r, c: (2 - c, r),
        "half": lambda r, c: (2 - r, 2 - c),
    }
    r1, c1 = rot[turn](r0, c0)
    num = lambda r, c: 3 * r + c + 1  # noqa: E731
    ans = num(r1, c1)
    cands = [num(r0, c0), num(*rot["cw"](r0, c0)), num(*rot["ccw"](r0, c0)), num(*rot["half"](r0, c0)),
             num(r0, 2 - c0), num(2 - r0, c0), num(c0, r0), num(2 - c0, 2 - r0)]
    cands += list(range(1, 10))
    opts, idx = place(f"Ô {ans}", [f"Ô {v}" for v in cands if v != 5 or ans == 5], t)
    s = 56
    body = []
    xa, ya = 60, 20
    for r in range(3):
        for c in range(3):
            body.append(rect(xa + c * s, ya + r * s, s, s, "#f1f5f9", width=2))
    body.append(rect(xa, ya, 3 * s, 3 * s, "none", width=4))
    cx, cy = xa + c0 * s + s / 2, ya + r0 * s + s / 2
    body.append(shape(icon, cx, cy, 18, {"star": "#ffbe0b", "heart": "#ff70a6", "circle": "#e63946", "triangle": "#2a9d8f"}[icon]))
    # turn symbol
    mx, my = 300, ya + 1.5 * s
    body.append(f'<circle cx="{mx}" cy="{my}" r="30" fill="none" stroke="#e5e7eb" stroke-width="3"/>')
    if turn == "cw":
        body.append(f'<path d="M {mx} {my - 30} A 30 30 0 0 1 {mx + 30} {my}" fill="none" stroke="#e63946" stroke-width="5"/>')
        body.append(poly([(mx + 30, my + 8), (mx + 22, my - 6), (mx + 38, my - 6)], "#e63946", stroke="#e63946"))
    elif turn == "ccw":
        body.append(f'<path d="M {mx} {my - 30} A 30 30 0 0 0 {mx - 30} {my}" fill="none" stroke="#e63946" stroke-width="5"/>')
        body.append(poly([(mx - 30, my + 8), (mx - 22, my - 6), (mx - 38, my - 6)], "#e63946", stroke="#e63946"))
    else:
        body.append(f'<path d="M {mx} {my - 30} A 30 30 0 0 1 {mx} {my + 30}" fill="none" stroke="#e63946" stroke-width="5"/>')
        body.append(poly([(mx - 8, my + 30), (mx + 6, my + 22), (mx + 6, my + 38)], "#e63946", stroke="#e63946"))
    xb = 372
    for r in range(3):
        for c in range(3):
            body.append(rect(xb + c * s, ya + r * s, s, s, "#ffffff", width=2))
            body.append(text(xb + c * s + s / 2, ya + r * s + s / 2 + 1, str(num(r, c)), size=20, fill="#6b7280"))
    body.append(rect(xb, ya, 3 * s, 3 * s, "none", width=4))
    svg = svg_doc(600, ya + 3 * s + 20, "".join(body))
    icon_vi = {"star": "ngôi sao", "heart": "trái tim", "circle": "hình tròn", "triangle": "hình tam giác"}[icon]
    icon_en = {"star": "star", "heart": "heart", "circle": "circle", "triangle": "triangle"}[icon]
    turn_vi = {"cw": "một phần tư vòng theo chiều kim đồng hồ", "ccw": "một phần tư vòng ngược chiều kim đồng hồ",
               "half": "nửa vòng"}[turn]
    turn_en = {"cw": "a quarter turn clockwise", "ccw": "a quarter turn anticlockwise", "half": "a half turn"}[turn]
    who = p.get("who", "Bé Bông")
    vi = (f"{who} có một tấm thẻ vuông kẻ 3 × 3 ô, trên đó vẽ một {icon_vi} (hình bên trái). {who} xoay tấm thẻ {turn_vi} "
          f"quanh tâm của nó (theo mũi tên), rồi đặt vừa vào khung đánh số bên phải. Khi đó {icon_vi} nằm ở ô số mấy?")
    en = (f"{who} has a 3 × 3 square card with a {icon_en} on it (left). The card is given {turn_en} about its centre "
          f"(see the arrow) and placed into the numbered frame on the right. In which square is the {icon_en} now?")
    edge_vi = {(0, 0): "góc trên bên trái", (0, 2): "góc trên bên phải", (2, 0): "góc dưới bên trái", (2, 2): "góc dưới bên phải",
               (0, 1): "giữa cạnh trên", (1, 0): "giữa cạnh trái", (1, 2): "giữa cạnh phải", (2, 1): "giữa cạnh dưới"}
    expl = [
        f"Lúc đầu {icon_vi} ở {edge_vi[(r0, c0)]} của tấm thẻ.",
        {"cw": "Xoay một phần tư vòng theo chiều kim đồng hồ: cạnh trên sang bên phải, cạnh phải xuống dưới, cạnh dưới sang trái, cạnh trái lên trên.",
         "ccw": "Xoay một phần tư vòng ngược chiều kim đồng hồ: cạnh trên sang bên trái, cạnh trái xuống dưới, cạnh dưới sang phải, cạnh phải lên trên.",
         "half": "Xoay nửa vòng: trên đổi thành dưới, trái đổi thành phải."}[turn],
        f"Vậy {icon_vi} chuyển tới {edge_vi[(r1, c1)]}, tức là ô số {ans}.",
        "Mẹo: Cắt một mảnh giấy vuông, vẽ hình lên rồi xoay thử.",
    ]
    return make("spatial", vi, en, opts, idx, expl, svg)


# ============================================================ 12. painted cuboid

def tg_painted(p, t):
    a, b, c = p["dims"]  # x (width), y (depth), z (height)
    ask = p["ask"]
    counts = {}
    for x in range(a):
        for y in range(b):
            for z in range(c):
                k = sum([x == 0, x == a - 1, y == 0, y == b - 1, z == 0, z == c - 1])
                counts[k] = counts.get(k, 0) + 1
    surface = 2 * (a * b + b * c + a * c)
    if surface != sum(k * v for k, v in counts.items()):
        raise BuildError("painted mismatch")
    s, dx, dy = 46, 30, 22
    cf, ct, cr = ("#fca5a5", "#fecaca", "#f87171") if ask == "faces" else ("#93c5fd", "#bfdbfe", "#60a5fa")
    W = a * s + b * dx
    ox = (600 - W) / 2
    oy = 20 + b * dy + c * s

    def P(x, y, z):
        return (ox + x * s + y * dx, oy - z * s - y * dy)

    body = []
    for x in range(a):
        for z in range(c):
            body.append(poly([P(x, 0, z), P(x + 1, 0, z), P(x + 1, 0, z + 1), P(x, 0, z + 1)], cf))
    for x in range(a):
        for y in range(b):
            body.append(poly([P(x, y, c), P(x + 1, y, c), P(x + 1, y + 1, c), P(x, y + 1, c)], ct))
    for y in range(b):
        for z in range(c):
            body.append(poly([P(a, y, z), P(a, y + 1, z), P(a, y + 1, z + 1), P(a, y, z + 1)], cr))
    svg = svg_doc(600, int(oy + 20), "".join(body))
    n = a * b * c
    if ask == "faces":
        ans = surface
        opts, idx = numeric(ans, t, mistakes=[6 * n, 4 * n, ans - 2, ans + 2, 4 * n + 1])
        vi = (f"Bạn Sơn dán {n} khối lập phương nhỏ bằng nhau thành một thanh dài như hình vẽ rồi sơn đỏ toàn bộ mặt ngoài "
              f"(kể cả mặt đáy). Có tất cả bao nhiêu mặt vuông nhỏ được sơn?")
        en = (f"Son glues {n} equal small cubes into a bar as shown and paints the whole outside red (bottom included). "
              f"How many small square faces are painted?")
        expl = [
            f"Mỗi khối ở hai đầu có 5 mặt được sơn (chỉ 1 mặt dán vào khối bên cạnh): 2 × 5 = 10 mặt.",
            f"Mỗi khối ở giữa có 4 mặt được sơn: {n - 2} × 4 = {4 * (n - 2)} mặt.",
            f"Tổng: 10 + {4 * (n - 2)} = {ans} mặt.",
        ]
        return make("spatial", vi, en, opts, idx, expl, svg)
    k = ask
    ans = counts.get(k, 0)
    others = [v for kk, v in counts.items() if kk != k]
    opts, idx = numeric(ans, t, mistakes=others + [n - ans, ans + 2, ans - 2], lo=0)
    if p.get("ctx") == "tower":
        vi = (f"Bạn Hùng xếp {n} khối gỗ lập phương nhỏ thành một cái tháp như hình vẽ rồi quét sơn xanh lên toàn bộ mặt ngoài của tháp "
              f"(kể cả mặt đáy). Khi tháo tháp ra, có bao nhiêu khối gỗ có đúng {k} mặt bị dính sơn?")
        en = (f"Hung stacks {n} small wooden cubes into the tower shown and paints the whole outside blue (bottom included). "
              f"When he takes the tower apart, how many cubes have exactly {k} painted faces?")
    else:
        vi = (f"Một khối hộp được ghép từ {n} khối lập phương nhỏ ({a} × {b} × {c}) như hình vẽ. Người ta sơn xanh toàn bộ mặt ngoài "
              f"của khối hộp (kể cả mặt đáy) rồi tách rời các khối nhỏ. Có bao nhiêu khối nhỏ được sơn đúng {k} mặt?")
        en = (f"A box is built from {n} small cubes ({a} × {b} × {c}) as shown. Its whole outside (bottom included) is painted blue, "
              f"then the small cubes are separated. How many small cubes have exactly {k} painted faces?")
    detail = ", ".join(f"{v} khối được sơn {kk} mặt" for kk, v in sorted(counts.items(), reverse=True))
    expl = [
        "Một khối nhỏ được sơn ở những mặt nằm ở mặt ngoài của khối hộp; mặt dán vào khối khác thì không được sơn.",
        f"Xét từng vị trí (góc, cạnh, giữa) và từng tầng: {detail}.",
        f"Vậy có {ans} khối được sơn đúng {k} mặt.",
        f"Mẹo: Kiểm tra lại: tổng số khối là {' + '.join(str(v) for _, v in sorted(counts.items(), reverse=True))} = {n}.",
    ]
    return make("spatial", vi, en, opts, idx, expl, svg)


# ============================================================ 13. street map distances

def tg_street(p, t):
    cols, rows = p["cols"], p["rows"]  # block widths / heights in metres (drawn left->right, top->bottom)
    pts = p["points"]  # name -> (i, j) intersection index
    route = p["route"]  # list of names
    W, H = sum(cols), sum(rows)
    k = min(370 / W, 230 / H)
    x0, y0 = (600 - W * k) / 2 + 5, 40
    X = [x0 + k * sum(cols[:i]) for i in range(len(cols) + 1)]
    Y = [y0 + k * sum(rows[:j]) for j in range(len(rows) + 1)]
    body = []
    for i in range(len(cols)):
        for j in range(len(rows)):
            body.append(rect(X[i] + 7, Y[j] + 7, X[i + 1] - X[i] - 14, Y[j + 1] - Y[j] - 14, "#bbf7d0", width=1, stroke="#86efac", rx=4))
    for x in X:
        body.append(line(x, Y[0], x, Y[-1], width=4, color="#9ca3af"))
    for y in Y:
        body.append(line(X[0], y, X[-1], y, width=4, color="#9ca3af"))
    for i, w in enumerate(cols):
        body.append(text((X[i] + X[i + 1]) / 2, y0 - 16, f"{w} m", size=15, fill="#1d4ed8"))
    for j, h in enumerate(rows):
        body.append(text(X[0] - 10, (Y[j] + Y[j + 1]) / 2, f"{h} m", size=15, anchor="end", fill="#1d4ed8"))
    colors = {"Nhà": "#e63946", "Trường": "#3a86ff", "Hiệu sách": "#8338ec", "Công viên": "#2a9d8f", "Chợ": "#fb8500"}
    for name, (i, j) in pts.items():
        body.append(dot(X[i], Y[j], 9, colors[name]))
        tw = 9 * len(name) + 8
        if i == 0:
            lx, ly, anchor, bx = X[i] - 14, Y[j], "end", X[i] - 14 - tw
        elif i == len(cols):
            lx, ly, anchor, bx = X[i] + 14, Y[j], "start", X[i] + 14
        else:
            lx, ly, anchor, bx = X[i], Y[j] + 22, "middle", X[i] - tw / 2
        body.append(rect(bx - 2, ly - 10, tw + 4, 20, "#ffffff", width=0, stroke="#ffffff", rx=4))
        body.append(text(lx, ly, name, size=14, anchor=anchor, fill=colors[name]))
    svg = svg_doc(600, int(Y[-1] + 40), "".join(body))

    def dist(a, b):
        (i1, j1), (i2, j2) = pts[a], pts[b]
        dx = sum(cols[min(i1, i2):max(i1, i2)])
        dy = sum(rows[min(j1, j2):max(j1, j2)])
        return dx, dy

    legs = [dist(route[i], route[i + 1]) for i in range(len(route) - 1)]
    ans = sum(dx + dy for dx, dy in legs)
    direct = sum(dist(route[0], route[-1]))
    mistakes = [W + H, 2 * (W + H), ans - min(cols), ans + min(rows) * 2, direct, ans + min(cols) * 2]
    opts, idx = numeric(ans, t, mistakes=mistakes, step=10 if all(v % 10 == 0 for v in cols + rows) else 1)
    names_en = {"Nhà": "home", "Trường": "school", "Hiệu sách": "bookshop", "Công viên": "park", "Chợ": "market"}
    who = p["who"]
    if len(route) == 2:
        vi = (f"Hình vẽ là bản đồ các con phố (màu xám) quanh nhà {who}; độ dài mỗi đoạn phố ghi trên hình. {who} đi dọc theo các con phố "
              f"từ {route[0].lower()} đến {route[1].lower()} theo đường ngắn nhất. {who} phải đi bao nhiêu mét?")
        en = (f"The picture is a map of the streets (grey) around {who}'s house; each block length is marked. {who} walks along the streets "
              f"from the {names_en[route[0]]} to the {names_en[route[1]]} by the shortest way. How many metres does {who} walk?")
        dx, dy = legs[0]
        expl = [
            "Đường ngắn nhất chỉ đi sang ngang và đi lên/xuống về phía đích, không bao giờ quay ngược lại.",
            f"Quãng đường đi ngang: {dx} m. Quãng đường đi dọc: {dy} m.",
            f"Tổng cộng: {dx} + {dy} = {ans} m.",
            "Mẹo: Mọi đường ngắn nhất (không quay lại) đều dài bằng nhau.",
        ]
    else:
        a, m, b = route
        vi = (f"Hình vẽ là bản đồ các con phố (màu xám); độ dài mỗi đoạn phố ghi trên hình. Sáng nay {who} đi dọc theo các con phố "
              f"từ {a.lower()} đến {m.lower()} rồi từ {m.lower()} đến {b.lower()}, mỗi chặng đều đi đường ngắn nhất. {who} đã đi tất cả bao nhiêu mét?")
        en = (f"The picture is a map of the streets (grey); each block length is marked. This morning {who} walks along the streets "
              f"from the {names_en[a]} to the {names_en[m]}, then from the {names_en[m]} to the {names_en[b]}, each time by the shortest way. "
              f"How many metres does {who} walk altogether?")
        (dx1, dy1), (dx2, dy2) = legs
        expl = [
            f"Chặng 1 ({a.lower()} → {m.lower()}): đi ngang {dx1} m, đi dọc {dy1} m, cộng {dx1 + dy1} m.",
            f"Chặng 2 ({m.lower()} → {b.lower()}): đi ngang {dx2} m, đi dọc {dy2} m, cộng {dx2 + dy2} m.",
            f"Tổng cộng: {dx1 + dy1} + {dx2 + dy2} = {ans} m.",
            "Mẹo: Mỗi chặng chỉ đi về phía đích, không quay ngược lại.",
        ]
    return make("measurement", vi, en, [f"{o} m" for o in opts], idx, expl, svg)


# ============================================================ 14. posts and trees

def tg_fence(p, t):
    mode = p["mode"]
    body = []
    if mode == "line":
        L, d = p["length"], p["gap"]
        n = L // d
        if n * d != L:
            raise BuildError("fence line")
        ans = n + 1
        x0, x1 = 50, 550
        body.append(rect(30, 92, 540, 26, "#d1d5db", width=1, stroke="#9ca3af"))
        step = 62
        shown = [x0 + step * i for i in range(3)] + [x1 - step, x1]
        for x in shown:
            body.append(rect(x - 3, 62, 6, 26, "#8b5a2b", width=1))
            body.append(f'<circle cx="{x:.1f}" cy="{52}" r="16" fill="#2a9d8f" stroke="{INK}" stroke-width="1.5"/>')
        body.append(text((x0 + 2 * step + x1 - step) / 2, 60, ". . . . . .", size=26, fill="#2a9d8f"))
        body.append(line(x0, 26, x0 + step, 26, width=2, color="#1d4ed8"))
        body.append(text(x0 + step / 2, 14, f"{d} m", size=15, fill="#1d4ed8"))
        body.append(arrow(x0 + 20, 140, x0, 140, width=2) + arrow(x1 - 20, 140, x1, 140, width=2))
        body.append(line(x0, 140, x1, 140, width=2))
        body.append(rect(250, 128, 100, 24, "#ffffff", width=0, stroke="#ffffff"))
        body.append(text(300, 141, f"{L} m", size=18, fill="#1d4ed8"))
        opts, idx = numeric(ans, t, mistakes=[n, n - 1, n + 2, 2 * n])
        vi = (f"Một con đường dài {L} m. Các bác công nhân trồng cây ở một bên đường, cứ {d} m trồng một cây, "
              f"hai đầu đường đều có cây (hình vẽ minh họa). Có tất cả bao nhiêu cây?")
        en = (f"A road is {L} m long. Workers plant trees on one side, one tree every {d} m, with a tree at both ends "
              f"(the picture is an illustration). How many trees are there?")
        expl = [
            f"Số khoảng cách giữa hai cây liền nhau: {L} : {d} = {n} khoảng.",
            f"Hai đầu đều có cây nên số cây nhiều hơn số khoảng 1: {n} + 1 = {ans} cây.",
            "Mẹo: Thử với đường ngắn: 2 khoảng thì có 3 cây.",
        ]
        return make("measurement", vi, en, opts, idx, expl, svg_doc(600, 160, "".join(body)))
    if mode == "square":
        side, d = p["side"], p["gap"]
        per = side // d
        if per * d != side:
            raise BuildError("fence square")
        ans = 4 * per
        S = 200
        x0, y0 = 200, 25
        x0, y0 = 200, 40
        body.append(rect(x0, y0, S, S, "#dcfce7", width=3, stroke="#8b5a2b"))
        pts = [(x0 + S * i / per, y0) for i in range(per + 1)] + [(x0, y0 + S), (x0 + S, y0 + S)]
        for x, y in pts:
            body.append(dot(x, y, 7, "#8b5a2b"))
        body.append(text(x0 + S / (2 * per), y0 - 20, f"{d} m", size=15, fill="#1d4ed8"))
        body.append(text(x0 + S + 12, y0 + S / 2, f"{side} m", size=16, anchor="start", fill="#1d4ed8"))
        body.append(text(x0 + S / 2, y0 + S / 2, "?", size=40, fill="#9ca3af"))
        opts, idx = numeric(ans, t, mistakes=[4 * per + 4, 4 * (per + 1), 4 * per - 4, per + 1], lo=1)
        vi = (f"Một mảnh vườn hình vuông có cạnh {side} m. Bác Hai đóng cọc rào xung quanh vườn, cứ {d} m đóng một cọc, "
              f"ở mỗi góc vườn đều có cọc (hình vẽ cạnh trên). Bác đóng tất cả bao nhiêu cọc?")
        en = (f"A square garden has sides of {side} m. Uncle Hai puts fence posts all around it, one post every {d} m, "
              f"with a post at every corner (the top side is shown). How many posts are there?")
        expl = [
            f"Chu vi vườn: {side} × 4 = {4 * side} m.",
            f"Hàng rào khép kín nên số cọc bằng số khoảng: {4 * side} : {d} = {ans} cọc.",
            "Mẹo: Đường khép kín (vòng tròn, hình vuông) thì số cọc bằng số khoảng, không cộng thêm 1.",
        ]
        return make("measurement", vi, en, opts, idx, expl, svg_doc(600, 275, "".join(body)))
    # per side: each side has n posts including the corners
    n = p["per_side"]
    ans = 4 * n - 4
    S = 200
    x0, y0 = 200, 25
    body.append(rect(x0, y0, S, S, "#fef9c3", width=2, stroke="#9ca3af", dash="8 6"))
    for i in range(n):
        body.append(dot(x0 + S * i / (n - 1), y0, 7, "#e63946"))
    for x, y in ((x0, y0 + S), (x0 + S, y0 + S)):
        body.append(dot(x, y, 7, "#e63946"))
    body.append(text(x0 + S / 2, y0 + S / 2, "?", size=40, fill="#9ca3af"))
    opts, idx = numeric(ans, t, mistakes=[4 * n, 4 * n - 8, 4 * n - 2, 3 * n])
    vi = (f"Các bạn học sinh đứng quanh sân trường hình vuông để xếp hình. Mỗi cạnh của hình vuông có {n} bạn, "
          f"ở mỗi góc đều có một bạn đứng (hình vẽ cạnh trên). Có tất cả bao nhiêu bạn?")
    en = (f"Pupils stand around a square schoolyard. Each side of the square has {n} pupils, with one pupil standing at "
          f"every corner (the top side is shown). How many pupils are there altogether?")
    expl = [
        f"Nếu cộng 4 cạnh: {n} × 4 = {4 * n} bạn, nhưng mỗi bạn đứng ở góc được đếm 2 lần (thuộc 2 cạnh).",
        f"Có 4 góc nên phải bớt 4: {4 * n} − 4 = {ans} bạn.",
        "Mẹo: Vẽ hình vuông nhỏ với 3 bạn mỗi cạnh rồi đếm để kiểm tra: 3 × 4 − 4 = 8.",
    ]
    return make("logic", vi, en, opts, idx, expl, svg_doc(600, 255, "".join(body)))


# ============================================================ 15. area with half squares

HALF_PTS = {  # triangle corners in unit-cell coordinates
    "ul": [(0, 0), (1, 0), (0, 1)], "ur": [(0, 0), (1, 0), (1, 1)],
    "ll": [(0, 0), (0, 1), (1, 1)], "lr": [(1, 0), (1, 1), (0, 1)],
}


def shape_area(cells):
    full = sum(1 for v in cells.values() if v == "full")
    halves = sum(1 for v in cells.values() if v != "full")
    if halves % 2:
        raise BuildError("odd number of half squares")
    return full, halves, full + halves // 2


def draw_cells(cells, x0, y0, s, fill):
    out = []
    for (r, c), kind in cells.items():
        x, y = x0 + c * s, y0 + r * s
        if kind == "full":
            out.append(rect(x, y, s, s, fill, width=0, stroke=fill))
        else:
            out.append(poly([(x + px * s, y + py * s) for px, py in HALF_PTS[kind]], fill, stroke=fill, width=0))
    return "".join(out)


def tg_area_grid(p, t):
    shapes = [{tuple(map(int, k.split(","))): v for k, v in sh.items()} for sh in p["shapes"]]
    R, C = p["grid"]
    s = min(44, 260 // R)
    x0 = (600 - C * s) / 2
    y0 = 12
    fills = ["#60a5fa", "#f87171"]
    body = []
    for i, sh in enumerate(shapes):
        body.append(draw_cells(sh, x0, y0, s, fills[i]))
    for r in range(R + 1):
        body.append(line(x0, y0 + r * s, x0 + C * s, y0 + r * s, width=1.2, color="#9ca3af"))
    for c in range(C + 1):
        body.append(line(x0 + c * s, y0, x0 + c * s, y0 + R * s, width=1.2, color="#9ca3af"))
    svg = svg_doc(600, R * s + 25, "".join(body))
    if len(shapes) == 1:
        full, halves, ans = shape_area(shapes[0])
        opts, idx = numeric(ans, t, mistakes=[full + halves, full, ans + 1, ans - 1])
        if p["ctx"] == "fish":
            vi = ("Bạn Ngân tô màu một hình trang trí trên giấy kẻ ô vuông như hình vẽ. Hai nửa ô vuông (hình tam giác) ghép lại được một ô vuông. "
                  "Phần tô màu bằng bao nhiêu ô vuông?")
            en = ("Ngan colours a decoration on squared paper as shown. Two half squares (triangles) make one whole square. "
                  "How many squares does the coloured part cover?")
        else:
            vi = ("Bác Năm vẽ sơ đồ mảnh vườn (màu xanh) trên giấy kẻ ô vuông như hình vẽ, mỗi ô vuông là 1 luống rau. "
                  "Biết hai nửa ô ghép lại thành một ô, mảnh vườn rộng bằng bao nhiêu ô vuông?")
            en = ("Uncle Nam draws his garden (blue) on squared paper as shown; each square is one vegetable bed. "
                  "Two half squares make one square. How many squares big is the garden?")
        expl = [
            f"Đếm các ô vuông nguyên được tô: {full} ô.",
            f"Đếm các nửa ô (hình tam giác): {halves} nửa ô, ghép từng đôi được {halves} : 2 = {halves // 2} ô.",
            f"Tổng: {full} + {halves // 2} = {ans} ô vuông.",
        ]
        return make("spatial", vi, en, opts, idx, expl, svg)
    (f1, h1, a1), (f2, h2, a2) = shape_area(shapes[0]), shape_area(shapes[1])
    if a1 == a2:
        raise BuildError("areas equal")
    ans = abs(a1 - a2)
    bigger = "xanh" if a1 > a2 else "đỏ"
    opts, idx = numeric(ans, t, mistakes=[abs((f1 + h1) - (f2 + h2)), abs(f1 - f2), ans + 1, ans + 2], lo=1)
    vi = ("Trên giấy kẻ ô vuông, bạn Tín tô một hình màu xanh và một hình màu đỏ như hình vẽ (hai nửa ô ghép lại thành một ô). "
          "Hình nào lớn hơn thì lớn hơn hình kia bao nhiêu ô vuông?")
    en = ("On squared paper Tin colours a blue shape and a red shape as shown (two half squares make one square). "
          "By how many squares is the bigger shape larger than the other?")
    expl = [
        f"Hình xanh: {f1} ô nguyên và {h1} nửa ô, tức là {f1} + {h1 // 2} = {a1} ô.",
        f"Hình đỏ: {f2} ô nguyên và {h2} nửa ô, tức là {f2} + {h2 // 2} = {a2} ô.",
        f"Hình {bigger} lớn hơn: {max(a1, a2)} − {min(a1, a2)} = {ans} ô vuông.",
    ]
    return make("spatial", vi, en, opts, idx, expl, svg)


# ============================================================ 16. sides of a shape made of squares

def outline_corners(cells):
    corners = 0
    rs = [r for r, _ in cells]
    cs = [c for _, c in cells]
    for r in range(min(rs), max(rs) + 2):
        for c in range(min(cs), max(cs) + 2):
            around = [(r - 1, c - 1) in cells, (r - 1, c) in cells, (r, c - 1) in cells, (r, c) in cells]
            k = sum(around)
            if k in (1, 3):
                corners += 1
            elif k == 2 and around[0] == around[3]:
                raise BuildError("diagonal touch")
    return corners


def tg_shape_sides(p, t):
    cells = set(map(tuple, p["cells"]))
    ans = outline_corners(cells)
    rs = [r for r, _ in cells]
    cs = [c for _, c in cells]
    R, C = max(rs) + 1, max(cs) + 1
    s = min(50, 240 // R)
    x0 = (600 - C * s) / 2
    y0 = 14
    body = [draw_cells({c: "full" for c in cells}, x0, y0, s, "#fde68a")]
    def edge(x1, y1, x2, y2):  # square caps so unit segments join without bumps
        return (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{INK}" '
                f'stroke-width="4" stroke-linecap="square"/>')

    for r, c in cells:  # outline only: boundary unit edges
        x, y = x0 + c * s, y0 + r * s
        if (r - 1, c) not in cells:
            body.append(edge(x, y, x + s, y))
        if (r + 1, c) not in cells:
            body.append(edge(x, y + s, x + s, y + s))
        if (r, c - 1) not in cells:
            body.append(edge(x, y, x, y + s))
        if (r, c + 1) not in cells:
            body.append(edge(x + s, y, x + s, y + s))
    svg = svg_doc(600, R * s + 30, "".join(body))
    perim_units = sum(1 for r, c in cells for d in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (r + d[0], c + d[1]) not in cells)
    opts, idx = numeric(ans, t, mistakes=[4, ans - 2, ans + 2, perim_units, len(cells)], lo=3)
    if p["ctx"] == "card":
        vi = ("Bạn Quỳnh cắt một tấm bìa có hình dạng như hình vẽ. Tấm bìa có bao nhiêu cạnh "
              "(mỗi cạnh là một đoạn thẳng nối hai góc liền nhau)?")
        en = ("Quynh cuts out a card with the shape shown. How many sides does the card have "
              "(each side is a straight segment between two neighbouring corners)?")
        last = f"Hình khép kín nên số cạnh bằng số góc: {ans} cạnh."
    else:
        vi = ("Sân chơi của trường có hình dạng như hình vẽ (nhìn từ trên xuống). Thầy giáo muốn đặt một chậu hoa ở mỗi góc của sân "
              "(kể cả góc lõm vào trong). Thầy cần bao nhiêu chậu hoa?")
        en = ("The school playground has the shape shown (seen from above). The teacher wants to put a flower pot at every corner "
              "(including the corners that point inwards). How many flower pots does he need?")
        last = f"Mỗi góc một chậu nên cần {ans} chậu hoa."
    expl = [
        "Đi một vòng theo mép hình, mỗi lần phải rẽ là gặp một góc; đánh số các góc 1, 2, 3...",
        f"Đếm được {ans} góc (kể cả các góc lõm vào trong).",
        last,
        "Mẹo: Đánh dấu góc bắt đầu để biết khi nào đã đi hết một vòng.",
    ]
    return make("spatial", vi, en, opts, idx, expl, svg)


# ============================================================ 17. triangle split into small triangles

def tg_triangle_grid(p, t):
    n = p["n"]
    mode = p["mode"]
    up = {k: (n - k + 1) * (n - k + 2) // 2 for k in range(1, n + 1)}
    down = {k: (n - 2 * k + 1) * (n - 2 * k + 2) // 2 for k in range(1, n // 2 + 1)}
    small = up[1] + down.get(1, 0)
    if small != n * n:
        raise BuildError("triangle grid count")
    total = sum(up.values()) + sum(down.values())
    side = 270
    h = side * math.sqrt(3) / 2
    A = (300, 15)
    BL = (300 - side / 2, 15 + h)
    BR = (300 + side / 2, 15 + h)

    def lerp(a, b, f):
        return (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)

    body = [poly([A, BL, BR], p.get("fill", "#bbf7d0"), width=3)]
    for i in range(1, n):
        f = i / n
        body.append(line(*lerp(A, BL, f), *lerp(A, BR, f), width=2.5))
        body.append(line(*lerp(BL, A, f), *lerp(BL, BR, f), width=2.5))
        body.append(line(*lerp(BR, A, f), *lerp(BR, BL, f), width=2.5))
    svg = svg_doc(600, int(15 + h + 15), "".join(body))
    if mode == "small":
        ans = small
        opts, idx = numeric(ans, t, mistakes=[up[1], total, ans - 1, ans + 1])
        vi = ("Một miếng bánh hình tam giác được cắt thành các miếng tam giác nhỏ bằng nhau như hình vẽ. "
              "Có bao nhiêu miếng bánh tam giác nhỏ?")
        en = "A triangular cake is cut into equal small triangles as shown. How many small triangular pieces are there?"
        expl = [
            "Đếm theo từng hàng từ trên xuống: " + ", ".join(f"hàng {i + 1} có {2 * i + 1} miếng" for i in range(n)) + ".",
            f"Cộng lại: {' + '.join(str(2 * i + 1) for i in range(n))} = {ans} miếng.",
            "Mẹo: Đừng quên các miếng tam giác “lộn ngược” (đỉnh quay xuống).",
        ]
        return make("spatial", vi, en, opts, idx, expl, svg)
    ans = total
    opts, idx = numeric(ans, t, mistakes=[small, small + 1, ans + 1, ans + 2], lo=2)
    vi = ("Bạn Phong kẻ các đường thẳng chia một hình tam giác lớn như hình vẽ. Trong hình có tất cả bao nhiêu hình tam giác "
          "(kể cả hình tam giác lớn)?")
    en = "Phong draws lines dividing a big triangle as shown. How many triangles are there in the picture (the big one included)?"
    expl = [
        f"Tam giác nhỏ nhất: {small} hình (gồm cả hình có đỉnh quay xuống).",
        "Tam giác ghép từ nhiều tam giác nhỏ: " + ", ".join(
            f"hình gồm {k * k} tam giác nhỏ có {up[k] + down.get(k, 0)} hình" for k in range(2, n + 1)) + ".",
        f"Tổng: {small} + {' + '.join(str(up[k] + down.get(k, 0)) for k in range(2, n + 1))} = {ans} hình tam giác.",
    ]
    return make("spatial", vi, en, opts, idx, expl, svg)


# ============================================================ registry

NET_CROSS = [(0, 1), (1, 0), (1, 1), (1, 2), (1, 3), (2, 1)]
NET_ZIG = [(0, 0), (0, 1), (1, 1), (1, 2), (2, 2), (2, 3)]
NET_132 = [(0, 0), (1, 0), (1, 1), (1, 2), (2, 2), (2, 3)]
NET_T = [(0, 0), (0, 1), (0, 2), (1, 1), (2, 1), (3, 1)]

ARCHETYPES = [
    dict(fn=tg_count_squares, category="geometry", uses=[
        ("A", dict(rows=2, cols=2, ctx="window")),
        ("B", dict(rows=2, cols=3, ctx="choco")),
        ("C", dict(rows=3, cols=3, ctx="board")),
    ]),
    dict(fn=tg_count_rects, category="geometry", uses=[
        ("A", dict(rows=1, cols=3, ctx="ribbon")),
        ("B", dict(rows=1, cols=4, ctx="sign")),
        ("C", dict(rows=2, cols=3, ctx="tray")),
    ]),
    dict(fn=tg_segments, category="geometry", uses=[
        ("A", dict(mode="count", n=4)),
        ("A", dict(mode="length", gaps=[3, 2, 4])),
        ("B", dict(mode="bus", n=5)),
    ]),
    dict(fn=tg_matchsticks, category="geometry", uses=[
        ("A", dict(mode="row", n=5)),
        ("B", dict(mode="tri", n=8)),
        ("C", dict(mode="grid", example=(2, 2), rows=3, cols=4)),
    ]),
    dict(fn=tg_height_map, category="geometry", uses=[
        ("A", dict(mode="total", heights=[[2, 1, 3], [1, 2, 1]])),
        ("B", dict(mode="front", heights=[[3, 1, 2], [1, 2, 1], [2, 1, 1]])),
        ("C", dict(mode="fill", heights=[[3, 2, 3], [1, 3, 2], [2, 1, 1]])),
    ]),
    dict(fn=tg_perimeter_shape, category="geometry", uses=[
        ("A", dict(mode="L", W=9, H=6, cut=(4, 2), unit="m")),
        ("B", dict(mode="stairs", W=12, H=9, steps=3)),
        ("C", dict(mode="notch", W=10, H=6, notch=(3, 4, 3))),
    ]),
    dict(fn=tg_join_rects, category="geometry", uses=[
        ("A", dict(mode="squares", n=4, side=3)),
        ("B", dict(mode="long", n=3, long=8, short=2)),
        ("C", dict(mode="strips", perimeter=36, k=3)),
    ]),
    dict(fn=tg_cuts, category="geometry", uses=[
        ("A", dict(mode="ribbon", pieces=7)),
        ("B", dict(mode="cake", down=3, across=2)),
        ("C", dict(mode="log", pieces=5, minutes=6, rest=2)),
    ]),
    dict(fn=tg_symmetry, category="geometry", uses=[
        ("A", dict(mode="letters_v", items=["T", "R", "A", "N", "U", "K", "M", "S", "Y"])),
        ("B", dict(mode="shapes", items=["heart", "para", "arrow", "right", "star", "flag", "trap", "rtrap"])),
        ("B", dict(mode="letters_both", items=["H", "E", "O", "A", "X", "B", "T", "I"])),
    ]),
    dict(fn=tg_cube_net, category="geometry", uses=[
        ("A", dict(mode="digit", cells=NET_CROSS, labels=[1, 2, 3, 4, 5, 6], marked=2)),
        ("B", dict(mode="color", cells=NET_ZIG, labels=["#e63946", "#ffbe0b", "#2a9d8f", "#3a86ff", "#8338ec", "#fb8500"],
                   marked="#e63946")),
        ("C", dict(mode="sum", cells=NET_132, labels=[6, 1, 2, 3, 4, 5])),
    ]),
    dict(fn=tg_rotate, category="geometry", uses=[
        ("A", dict(cell=(0, 0), turn="half", icon="star", who="Bé Bông")),
        ("B", dict(cell=(0, 1), turn="cw", icon="heart", who="Bạn Khôi")),
        ("B", dict(cell=(1, 2), turn="ccw", icon="circle", who="Bạn Ngọc")),
    ]),
    dict(fn=tg_painted, category="geometry", uses=[
        ("A", dict(dims=(5, 1, 1), ask="faces")),
        ("B", dict(dims=(2, 2, 3), ask=2, ctx="tower")),
        ("C", dict(dims=(3, 3, 2), ask=2)),
    ]),
    dict(fn=tg_street, category="geometry", uses=[
        ("A", dict(cols=[40, 60], rows=[30, 50], points={"Nhà": (0, 2), "Trường": (2, 0)}, route=["Nhà", "Trường"], who="Bình")),
        ("B", dict(cols=[50, 30, 40], rows=[20, 40], points={"Nhà": (0, 0), "Công viên": (2, 2), "Chợ": (3, 1)},
                   route=["Nhà", "Công viên"], who="Lan")),
        ("C", dict(cols=[30, 50, 20], rows=[40, 30], points={"Nhà": (1, 2), "Hiệu sách": (3, 0), "Trường": (0, 1)},
                   route=["Nhà", "Hiệu sách", "Trường"], who="Minh")),
    ]),
    dict(fn=tg_fence, category="geometry", uses=[
        ("A", dict(mode="line", length=40, gap=5)),
        ("A", dict(mode="square", side=12, gap=3)),
        ("B", dict(mode="per_side", per_side=6)),
    ]),
    dict(fn=tg_area_grid, category="geometry", uses=[
        ("A", dict(grid=(5, 7), ctx="fish", shapes=[{
            "2,1": "lr", "1,2": "ul", "2,2": "full", "3,2": "ll", "1,3": "full", "2,3": "full", "3,3": "full",
            "1,4": "ur", "2,4": "full", "3,4": "lr", "2,5": "ul"}])),
        ("B", dict(grid=(6, 7), ctx="garden", shapes=[{
            "0,2": "lr", "0,3": "full", "0,4": "ll", "1,1": "lr", "1,2": "full", "1,3": "full", "1,4": "full", "1,5": "ll",
            "2,1": "full", "2,2": "full", "2,3": "full", "2,4": "full", "2,5": "full", "3,1": "ur", "3,2": "full",
            "3,3": "full", "3,4": "full", "3,5": "ul", "4,2": "ur", "4,4": "ul"}])),
        ("B", dict(grid=(5, 9), shapes=[
            {"0,1": "lr", "1,0": "lr", "1,1": "full", "2,0": "full", "2,1": "full", "3,0": "full", "3,1": "full", "1,2": "ll",
             "3,2": "ul"},
            {"1,5": "full", "1,6": "full", "2,5": "full", "2,6": "full", "2,7": "ll", "3,5": "ur", "3,6": "full", "0,6": "ll",
             "0,5": "lr", "3,7": "full", "4,6": "full"}])),
    ]),
    dict(fn=tg_shape_sides, category="geometry", uses=[
        ("A", dict(ctx="card", cells=[(0, 0), (1, 0), (2, 0), (2, 1), (2, 2)])),
        ("B", dict(ctx="yard", cells=[(0, 1), (0, 2), (1, 0), (1, 1), (1, 2), (1, 3), (2, 0), (2, 1), (2, 2), (2, 3),
                                      (3, 1), (3, 2), (3, 3), (3, 4)])),
    ]),
    dict(fn=tg_triangle_grid, category="geometry", uses=[
        ("A", dict(mode="small", n=3, fill="#fde68a")),
        ("B", dict(mode="all", n=2)),
    ]),
]
