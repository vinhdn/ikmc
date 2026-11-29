"""Number theory archetypes (Lý thuyết số – số và chữ số), TIMO / HKIMO grade-2 style.

Every answer is computed from the parameters (usually by enumerating all numbers in the range);
the generator raises BuildError when the question would be ambiguous.
"""
from __future__ import annotations

import itertools

from build_ai_exams import (  # noqa: F401
    INK, PALETTE, BuildError, join_vi, line, make, numeric, place, place_last, poly, shape,
    sorted_options, svg_doc, text,
)

# ------------------------------------------------------------------ helpers


def digits_of(n):
    return [int(c) for c in str(n)]


def dsum(n):
    return sum(digits_of(n))


def fmt_list(nums, limit=8):
    nums = list(nums)
    if len(nums) <= limit:
        return ", ".join(map(str, nums))
    return f"{nums[0]}, {nums[1]}, {nums[2]}, ..., {nums[-1]}"


def check_distractors(opts, ans, ok):
    """Every option other than the answer must fail the condition `ok`."""
    for o in opts:
        v = int(o)
        if v != ans and ok(v):
            raise BuildError(f"distractor {v} also satisfies the condition")


def cards_svg(ds):
    n = len(ds)
    w, gap = 70, 22
    total = n * w + (n - 1) * gap
    x0 = (600 - total) / 2
    body = []
    for i, d in enumerate(ds):
        x = x0 + i * (w + gap)
        body.append(
            f'<rect x="{x:.1f}" y="20" width="{w}" height="90" rx="12" fill="{PALETTE[i % len(PALETTE)]}" '
            f'fill-opacity="0.25" stroke="{INK}" stroke-width="2.5"/>'
        )
        body.append(text(x + w / 2, 67, str(d), size=46))
    return svg_doc(600, 130, "".join(body))


def book_svg(last):
    body = [
        poly([(120, 30), (300, 45), (300, 205), (120, 190)], "#fff7ed"),
        poly([(300, 45), (480, 30), (480, 190), (300, 205)], "#fff7ed"),
        line(300, 45, 300, 205, width=3),
    ]
    for k in range(5):
        y = 70 + k * 22
        body.append(line(145, y - 2 + k * 0.5, 280, y + 6, width=1.5, color="#9ca3af"))
        body.append(line(320, y + 6, 455, y - 2 + k * 0.5, width=1.5, color="#9ca3af"))
    body.append(text(140, 178, "1", size=18))
    body.append(text(460, 178, "2", size=18))
    body.append(text(300, 228, f"Trang 1, 2, 3, ..., {last}", size=18, weight="normal"))
    return svg_doc(600, 245, "".join(body))


def street_svg(nums, last="?", last_caption=None):
    """Houses with the given numbers, then "..." and the asked house (captioned, e.g. "Nhà thứ 12")."""
    labels = [str(n) for n in nums] + [last]
    n = len(labels) + 1  # one slot for the "..." gap
    step = 560 / n
    body = [line(10, 150, 590, 150, width=3, color="#6b7280")]
    body.append(text(20 + step * (len(nums) + 0.5), 110, "...", size=30))
    if last_caption:
        body.append(text(20 + step * (n - 0.5), 168, last_caption, size=15))
    for i, lab in enumerate(labels):
        slot = i if lab != last else n - 1
        cx = 20 + step * (slot + 0.5)
        fill = PALETTE[i % len(PALETTE)] if lab != last else "#e5e7eb"
        body.append(f'<rect x="{cx - 30:.1f}" y="75" width="60" height="70" fill="{fill}" fill-opacity="0.35" '
                    f'stroke="{INK}" stroke-width="2"/>')
        body.append(poly([(cx - 38, 77), (cx, 35), (cx + 38, 77)], "#ef4444" if lab != last else "#d1d5db"))
        body.append(f'<rect x="{cx - 16:.1f}" y="92" width="32" height="24" fill="#ffffff" stroke="{INK}" stroke-width="1.5"/>')
        body.append(text(cx, 105, lab, size=17))
    return svg_doc(600, 180, "".join(body))


COLOR_HEX = {"đỏ": "#e63946", "vàng": "#ffbe0b", "xanh lá": "#2a9d8f", "xanh dương": "#3a86ff",
             "xanh": "#3a86ff", "tím": "#8338ec", "trắng": "#ffffff"}


def beads_svg(colors, shown, numbered=True):
    step = 560 / (shown + 1)
    body = [line(20, 60, 20 + step * (shown + 0.2), 60, width=2, color="#6b7280")]
    for i in range(shown):
        cx = 20 + step * (i + 0.5)
        body.append(f'<circle cx="{cx:.1f}" cy="60" r="{min(18, step * 0.42):.1f}" fill="{COLOR_HEX[colors[i % len(colors)]]}" '
                    f'stroke="{INK}" stroke-width="2"/>')
        if numbered:
            body.append(text(cx, 100, str(i + 1), size=13, weight="normal"))
    body.append(text(20 + step * (shown + 0.55), 60, "...", size=26))
    return svg_doc(600, 120, "".join(body))


SEG = {0: "abcdef", 1: "bc", 2: "abged", 3: "abgcd", 4: "fgbc", 5: "afgcd", 6: "afgedc",
       7: "abc", 8: "abcdefg", 9: "abcdfg"}
STICKS = {d: len(s) for d, s in SEG.items()}


def seg_digit(x, y, d, w=26, color="#b45309"):
    pts = {
        "a": (x, y, x + w, y), "b": (x + w, y, x + w, y + w), "c": (x + w, y + w, x + w, y + 2 * w),
        "d": (x, y + 2 * w, x + w, y + 2 * w), "e": (x, y + w, x, y + 2 * w), "f": (x, y, x, y + w),
        "g": (x, y + w, x + w, y + w),
    }
    out = []
    for s in SEG[d]:
        x1, y1, x2, y2 = pts[s]
        # shrink a little so sticks do not touch, like real matchsticks
        dx, dy = (x2 - x1) * 0.08, (y2 - y1) * 0.08
        out.append(line(x1 + dx, y1 + dy, x2 - dx, y2 - dy, width=5, color=color))
        out.append(f'<circle cx="{x2 - dx:.1f}" cy="{y2 - dy:.1f}" r="3.5" fill="#dc2626"/>')
    return "".join(out)


def seg_reference_svg():
    body = []
    for d in range(10):
        x = 28 + d * 56
        body.append(seg_digit(x, 22, d))
        body.append(text(x + 13, 100, f"{STICKS[d]} que", size=12, weight="normal"))
    return svg_doc(600, 120, "".join(body))


def seg_number_svg(n):
    ds = digits_of(n)
    w = 40
    total = len(ds) * w + (len(ds) - 1) * 30
    x0 = (600 - total) / 2
    body = [seg_digit(x0 + i * (w + 30), 20, d, w=w) for i, d in enumerate(ds)]
    return svg_doc(600, 120, "".join(body))


def stones_svg(n_shown, jump):
    step = 560 / (n_shown + 1)
    body = []
    for i in range(n_shown + 1):
        cx = 20 + step * (i + 0.5)
        body.append(f'<ellipse cx="{cx:.1f}" cy="110" rx="{step * 0.42:.1f}" ry="12" fill="#cbd5e1" stroke="{INK}" stroke-width="1.5"/>')
        body.append(text(cx, 111, str(i), size=12))
    for a in range(0, n_shown - jump + 1, jump):
        x1 = 20 + step * (a + 0.5)
        x2 = 20 + step * (a + jump + 0.5)
        mx = (x1 + x2) / 2
        body.append(f'<path d="M {x1:.1f},96 Q {mx:.1f},{40:.1f} {x2:.1f},96" fill="none" stroke="#16a34a" '
                    f'stroke-width="2.5" stroke-dasharray="6 4"/>')
    fx = 20 + step * 0.5
    body.append(f'<ellipse cx="{fx:.1f}" cy="80" rx="13" ry="10" fill="#22c55e" stroke="{INK}" stroke-width="2"/>')
    body.append(f'<circle cx="{fx - 5:.1f}" cy="72" r="3" fill="#ffffff" stroke="{INK}"/>')
    body.append(f'<circle cx="{fx + 5:.1f}" cy="72" r="3" fill="#ffffff" stroke="{INK}"/>')
    body.append(text(20 + step * (n_shown + 1.1), 110, "...", size=22))
    return svg_doc(600, 135, "".join(body))


def odometer_svg(n):
    s = str(n)  # no leading zeros: "047" would make 050 look like a palindrome
    w = 30 + 58 * len(s)
    x0 = 300 - w / 2
    body = [f'<rect x="{x0:.1f}" y="20" width="{w}" height="80" rx="10" fill="#111827"/>']
    for i, c in enumerate(s):
        x = x0 + 18 + i * 58
        body.append(f'<rect x="{x}" y="32" width="52" height="56" rx="4" fill="#f9fafb"/>')
        body.append(text(x + 26, 61, c, size=36))
    body.append(text(300, 115, "km", size=16, weight="normal"))
    return svg_doc(600, 130, "".join(body))


# ------------------------------------------------------------------ archetypes


def tn_digit_cards(p, t):
    """Largest / smallest 2-digit number from digit cards (each card used once), with the 0 trap."""
    ds, mode, name = p["digits"], p["mode"], p["name"]
    nums = sorted({10 * ds[i] + ds[j] for i, j in itertools.permutations(range(len(ds)), 2) if ds[i] != 0})
    big, small = nums[-1], nums[0]
    sd = sorted(ds)
    dg = join_vi(map(str, ds))
    svg = cards_svg(ds)
    if mode == "largest":
        ans = big
        mistakes = [nums[-2], 10 * sd[-2] + sd[-1], small, big + 1]
        vi = (f"{name} có {len(ds)} tấm thẻ ghi các chữ số {dg} như hình. {name} chọn hai tấm thẻ và đặt cạnh nhau "
              f"để được một số có hai chữ số. Số lớn nhất {name} có thể xếp được là số nào?")
        en = (f"{name} has {len(ds)} cards with the digits {', '.join(map(str, ds))}. {name} puts two cards side by side "
              f"to make a two-digit number. What is the largest number {name} can make?")
        expl = [
            f"Muốn số lớn nhất thì chữ số hàng chục phải lớn nhất: chọn {sd[-1]}.",
            f"Chữ số hàng đơn vị lớn nhất trong các thẻ còn lại là {sd[-2]}.",
            f"Số lớn nhất là {big}. Mẹo: xếp chữ số lớn ở hàng chục trước.",
        ]
    elif mode == "smallest":
        if sd[0] != 0:
            raise BuildError("smallest mode needs a 0 card")
        ans = small
        mistakes = [sd[1], 10 * sd[1] + sd[2], 10 * sd[2] + sd[0], small + 1]
        vi = (f"Trên bàn có {len(ds)} tấm bìa ghi các chữ số {dg}. {name} lấy hai tấm bìa ghép thành một số có hai chữ số. "
              f"Hỏi số nhỏ nhất {name} ghép được là số nào?")
        en = (f"There are {len(ds)} cards with the digits {', '.join(map(str, ds))}. {name} uses two of them to make a "
              f"two-digit number. What is the smallest number {name} can make?")
        expl = [
            "Chữ số 0 không thể đứng ở hàng chục (vì 0" + f"{sd[1]} không phải số có hai chữ số).",
            f"Vậy hàng chục là chữ số nhỏ nhất khác 0: {sd[1]}; hàng đơn vị là chữ số nhỏ nhất còn lại: 0.",
            f"Số nhỏ nhất là {small}. Mẹo: số 0 được đặt ở hàng đơn vị.",
        ]
    elif mode == "diff":
        if sd[0] != 0:
            raise BuildError("diff mode needs a 0 card")
        ans = big - small
        mistakes = [big - sd[1], big - (10 * sd[1] + sd[2]), big + small - 100, ans + 10]
        vi = (f"Bạn {name} có các tấm thẻ số {dg}. Mỗi lần, {name} chọn hai tấm thẻ khác nhau để ghép thành một số có "
              f"hai chữ số. Hiệu của số lớn nhất và số nhỏ nhất mà {name} ghép được là bao nhiêu?")
        en = (f"{name} has cards {', '.join(map(str, ds))} and makes two-digit numbers from two different cards. "
              "What is the difference between the largest and the smallest number?")
        expl = [
            f"Số lớn nhất: hàng chục {sd[-1]}, hàng đơn vị {sd[-2]} → {big}.",
            f"Số nhỏ nhất: 0 không đứng đầu được nên hàng chục là {sd[1]}, hàng đơn vị là 0 → {small}.",
            f"Hiệu: {big} − {small} = {ans}.",
        ]
    else:
        raise BuildError(mode)
    opts, idx = numeric(ans, t, mistakes=mistakes)
    return make("arithmetic", vi, en, opts, idx, expl, svg)


def page_digits(n):
    return sum(len(str(i)) for i in range(1, n + 1))


def tn_page_digits(p, t):
    """Digits needed to number pages 1..N, or the reverse question."""
    mode = p["mode"]
    if mode == "count":
        n = p["n"]
        ans = page_digits(n)
        if n < 10 or n > 99:
            raise BuildError("count mode expects 10..99")
        mistakes = [n, 2 * n, ans - 1, ans + 9]
        expl = [
            "Các trang từ 1 đến 9 có 9 số, mỗi số 1 chữ số: cần 9 chữ số.",
            f"Từ 10 đến {n} có {n - 9} số, mỗi số 2 chữ số: cần {n - 9} × 2 = {2 * (n - 9)} chữ số.",
            f"Tất cả: 9 + {2 * (n - 9)} = {ans} chữ số. Mẹo: tách riêng số có 1 chữ số và số có 2 chữ số.",
        ]
        if p["ctx"] == "book":
            vi = (f"Cuốn truyện tranh của {p['name']} có {n} trang, được đánh số 1, 2, 3, ... đến {n}. "
                  "Để đánh số tất cả các trang, người ta phải viết tất cả bao nhiêu chữ số?")
            en = (f"{p['name']}'s comic book has {n} pages numbered 1, 2, 3, ..., {n}. "
                  "How many digits are printed to number all the pages?")
            svg = book_svg(n)
        else:
            vi = (f"Phòng thay đồ của bể bơi có {n} chiếc tủ, đánh số từ 1 đến {n}. Mỗi chữ số được làm bằng một miếng "
                  "nhãn dán riêng. Cần tất cả bao nhiêu miếng nhãn dán để dán số cho các tủ?")
            en = (f"A swimming pool has {n} lockers numbered 1 to {n}. Each digit is a separate sticker. "
                  "How many stickers are needed?")
            svg = None
    elif mode == "reverse":
        D = p["d"]
        found = [n for n in range(1, 100) if page_digits(n) == D]
        if len(found) != 1:
            raise BuildError("reverse page digits ambiguous")
        ans = found[0]
        two = (D - 9) // 2
        mistakes = [D // 2, two, D - 9, ans + 9]
        expl = [
            "Các trang 1 đến 9 dùng hết 9 chữ số.",
            f"Còn lại {D} − 9 = {D - 9} chữ số cho các trang có 2 chữ số, tức là {D - 9} : 2 = {two} trang.",
            f"{two} trang tiếp theo là từ trang 10 đến trang {ans}. Vậy quyển sổ có {ans} trang.",
        ]
        vi = (f"Bác thợ in đánh số trang cho một quyển sổ, bắt đầu từ trang 1. Bác đã in tất cả {D} chữ số. "
              "Hỏi quyển sổ có bao nhiêu trang?")
        en = f"A printer numbers the pages of a notebook starting from 1 and prints {D} digits in total. How many pages are there?"
        svg = book_svg("?")
    else:
        raise BuildError(mode)
    opts, idx = numeric(ans, t, mistakes=mistakes)
    return make("arithmetic", vi, en, opts, idx, expl, svg)


def tn_digit_count(p, t):
    """How many times a digit is written from a to b / how many numbers contain the digit."""
    a, b, d, mode, ctx = p["a"], p["b"], p["d"], p["mode"], p["ctx"]
    rng = range(a, b + 1)
    units = [n for n in rng if n % 10 == d]
    tens = [n for n in rng if n >= 10 and (n // 10) % 10 == d]
    hund = [n for n in rng if n >= 100 and n // 100 == d]
    if mode == "digits":
        ans = sum(str(n).count(str(d)) for n in rng)
        if ans != len(units) + len(tens) + len(hund):
            raise BuildError("digit count mismatch")
        mistakes = [len(units) + len(tens) - 1, len(units), len(tens), ans + 1, ans - 1]
        expl = [f"Chữ số {d} ở hàng đơn vị: {fmt_list(units)} ({len(units)} lần).",
                f"Chữ số {d} ở hàng chục: {fmt_list(tens)} ({len(tens)} lần)."]
        if hund:
            expl.append(f"Chữ số {d} ở hàng trăm: {fmt_list(hund)} ({len(hund)} lần).")
        expl.append(f"Cộng lại: {' + '.join(str(len(x)) for x in (units, tens, hund) if x)} = {ans} lần. "
                    f"Mẹo: số {d}{d} có hai chữ số {d} nên phải đếm 2 lần.")
    else:
        hits = [n for n in rng if str(d) in str(n)]
        ans = len(hits)
        both = [n for n in hits if str(n).count(str(d)) > 1]
        mistakes = [len(units) + len(tens), len(tens), len(units), ans - 1]
        expl = [
            f"Các số có chữ số {d} ở hàng đơn vị: {fmt_list(units)} ({len(units)} số).",
            f"Các số có chữ số {d} ở hàng chục: {fmt_list(tens)} ({len(tens)} số).",
            f"Số {fmt_list(both)} bị đếm hai lần nên chỉ tính một lần: {len(units)} + {len(tens)} − {len(both)} = {ans} số.",
        ]
    if ctx == "board":
        vi = f"{p['name']} viết các số từ {a} đến {b} lên bảng. Hỏi {p['name']} đã viết chữ số {d} bao nhiêu lần?"
        en = f"{p['name']} writes the numbers from {a} to {b} on the board. How many times does {p['name']} write the digit {d}?"
    elif ctx == "tickets":
        vi = (f"Rạp xiếc phát {b} chiếc vé đánh số từ {a} đến {b}. Vé nào có chữ số {d} thì được nhận một quả bóng bay. "
              "Có bao nhiêu vé được nhận bóng bay?")
        en = (f"A circus hands out {b} tickets numbered {a} to {b}. Every ticket whose number contains the digit {d} "
              "wins a balloon. How many tickets win a balloon?")
    elif ctx == "robot":
        vi = f"Một chú rô-bốt in lần lượt các số từ {a} đến {b} ra giấy. Hỏi chữ số {d} được in ra tất cả bao nhiêu lần?"
        en = f"A robot prints the numbers from {a} to {b}. How many times is the digit {d} printed?"
    elif ctx == "seats":
        vi = (f"Hội trường có {b} chỗ ngồi, đánh số từ {a} đến {b}. Chú Tư sơn từng chữ số lên ghế. "
              f"Hỏi chú Tư phải sơn chữ số {d} bao nhiêu lần?")
        en = (f"A hall has {b} seats numbered {a} to {b}. Mr. Tu paints each digit on the seats. "
              f"How many times does he paint the digit {d}?")
    else:
        raise BuildError(ctx)
    opts, idx = numeric(ans, t, mistakes=mistakes)
    return make("arithmetic", vi, en, opts, idx, expl)


def tn_digit_sum_count(p, t):
    """How many two-digit numbers have a given digit sum (optionally with an extra condition)."""
    s, cond, ctx = p["s"], p.get("cond"), p["ctx"]
    base = [n for n in range(10, 100) if dsum(n) == s]
    if cond == "tens_gt":
        hits = [n for n in base if n // 10 > n % 10]
    elif cond is None:
        hits = base
    else:
        raise BuildError(cond)
    ans = len(hits)
    mistakes = [len(base), ans + 1, ans - 1, s]
    expl = [f"Liệt kê theo chữ số hàng chục, các số có hai chữ số có tổng các chữ số bằng {s}: {', '.join(map(str, base))}."]
    if cond == "tens_gt":
        expl.append(f"Chỉ giữ các số có chữ số hàng chục lớn hơn hàng đơn vị: {', '.join(map(str, hits))}.")
    expl.append(f"Có tất cả {ans} số. Mẹo: hàng chục chạy từ 1, hàng đơn vị bằng {s} trừ hàng chục (phải từ 0 đến 9).")
    if ctx == "lucky":
        vi = (f"Lớp 2A gọi một số có hai chữ số là \"số may mắn\" nếu cộng hai chữ số của nó được {s}. "
              "Có bao nhiêu số may mắn như vậy?")
        en = f"Class 2A calls a two-digit number lucky if its digits add up to {s}. How many lucky numbers are there?"
    elif ctx == "lock":
        vi = (f"Mật mã chiếc vali của bố là một số có hai chữ số. Bố chỉ nhớ rằng cộng hai chữ số lại thì được {s}. "
              "Có bao nhiêu số có thể là mật mã?")
        en = f"Dad's suitcase code is a two-digit number whose digits add up to {s}. How many numbers could be the code?"
    elif ctx == "house":
        vi = (f"Số nhà của bạn Khoa là một số có hai chữ số. Cộng hai chữ số được {s}, và chữ số hàng chục lớn hơn "
              "chữ số hàng đơn vị. Có bao nhiêu số có thể là số nhà của Khoa?")
        en = (f"Khoa's house number has two digits that add up to {s}, and the tens digit is greater than the ones digit. "
              "How many numbers are possible?")
    else:
        raise BuildError(ctx)
    opts, idx = numeric(ans, t, mistakes=mistakes)
    return make("arithmetic", vi, en, opts, idx, expl)


def tn_digit_special(p, t):
    """Find the number with a digit-sum / digit-product property."""
    mode = p["mode"]
    if mode == "largest_sum":
        s = p["s"]
        cands = [n for n in range(10, 100) if dsum(n) == s]
        ans = max(cands)
        ok = lambda v: 10 <= v <= 99 and dsum(v) == s and v > ans  # noqa: E731
        mistakes = [cands[-2], int(str(ans)[::-1]) if ans % 10 else s * 11 if s <= 9 else ans - 9, 10 * s if s < 10 else ans + 9,
                    10 * (s - 1) + 1 if s > 1 else 99]
        vi = (f"Cô giáo đố: \"Số lớn nhất có hai chữ số mà cộng hai chữ số của nó được {s} là số nào?\"")
        en = f"What is the largest two-digit number whose digits add up to {s}?"
        expl = [
            f"Muốn số lớn nhất, chữ số hàng chục phải lớn nhất có thể. Hàng chục không vượt quá {s} nên lớn nhất là {ans // 10}.",
            f"Khi đó hàng đơn vị là {s} − {ans // 10} = {ans % 10}.",
            f"Số cần tìm là {ans}.",
        ]
    elif mode == "smallest_sum":
        s = p["s"]
        ans = next(n for n in range(1, 2000) if dsum(n) == s)
        if ans < 10 or ans > 99:
            raise BuildError("smallest_sum should give a two-digit number")
        ok = lambda v: dsum(v) == s and v < ans  # noqa: E731
        rev = int(str(ans)[::-1])
        mistakes = [rev, ans + 9, rev - 9, 100 + ans]
        vi = (f"Thỏ Trắng tìm số tự nhiên nhỏ nhất có tổng các chữ số bằng {s}. Thỏ Trắng tìm được số nào?")
        en = f"White Rabbit looks for the smallest whole number whose digits add up to {s}. Which number is it?"
        expl = [
            f"Số có một chữ số có tổng lớn nhất là 9 < {s}, nên số cần tìm có hai chữ số.",
            f"Để số nhỏ nhất, hàng chục nhỏ nhất có thể, nên hàng đơn vị lớn nhất: 9. Hàng chục là {s} − 9 = {s - 9}.",
            f"Số cần tìm là {ans}. Mẹo: muốn số nhỏ thì dồn phần lớn vào hàng đơn vị.",
        ]
    elif mode == "sum_eq_product":
        cands = [n for n in range(10, 100) if dsum(n) == (n // 10) * (n % 10)]
        if len(cands) != 1:
            raise BuildError("sum = product not unique")
        ans = cands[0]
        ok = lambda v: 10 <= v <= 99 and dsum(v) == (v // 10) * (v % 10)  # noqa: E731
        mistakes = [11, 33, 20, 12, 21]
        vi = ("Rô-bốt Bi chọn một số có hai chữ số. Khi cộng hai chữ số với nhau hay nhân hai chữ số với nhau, "
              "Bi đều được cùng một kết quả. Số Bi chọn là số nào?")
        en = ("Robot Bi picks a two-digit number. Adding its two digits or multiplying them gives the same result. "
              "Which number did Bi pick?")
        expl = [
            "Thử với các số có hai chữ số giống nhau: 11 → 1 + 1 = 2 nhưng 1 × 1 = 1; 22 → 2 + 2 = 4 và 2 × 2 = 4. Đúng!",
            "Nếu có chữ số 0 hoặc 1 thì tích nhỏ hơn tổng; nếu hai chữ số đều từ 2 trở lên và có chữ số lớn hơn 2 thì tích lớn hơn tổng (ví dụ 23: 5 và 6).",
            f"Vậy số Bi chọn là {ans}.",
        ]
    else:
        raise BuildError(mode)
    opts, idx = numeric(ans, t, mistakes=mistakes)
    check_distractors(opts, ans, ok)
    return make("arithmetic", vi, en, opts, idx, expl)


def tn_digit_product(p, t):
    """Two-digit numbers whose digit product is P: count, or largest."""
    P, mode = p["P"], p["mode"]
    hits = [n for n in range(10, 100) if (n // 10) * (n % 10) == P]
    if mode == "count":
        ans = len(hits)
        if P == 0:
            mistakes = [10, 18, 8, 1]
            vi = "Có bao nhiêu số có hai chữ số mà khi nhân hai chữ số của nó với nhau thì được kết quả bằng 0?"
            en = "How many two-digit numbers have digits whose product is 0?"
            expl = [
                "Tích bằng 0 khi có một chữ số là 0.",
                "Chữ số hàng chục không thể là 0, nên chữ số hàng đơn vị phải là 0: " + ", ".join(map(str, hits)) + ".",
                f"Có {ans} số. Mẹo: số 00 hay 0 không phải số có hai chữ số.",
            ]
        else:
            mistakes = [ans // 2, ans + 1, ans - 1, P]
            vi = (f"Nhân hai chữ số của số 23 ta được 2 × 3 = 6. Có bao nhiêu số có hai chữ số mà nhân hai chữ số "
                  f"với nhau được {P}?")
            if P != 6:
                raise BuildError("example in stem uses product 6")
            en = f"Multiplying the digits of 23 gives 6. How many two-digit numbers have digits whose product is {P}?"
            expl = [
                f"Tìm các cặp chữ số có tích bằng {P}: 1 × 6 và 2 × 3.",
                "Mỗi cặp đổi chỗ được hai số: " + ", ".join(map(str, hits)) + ".",
                f"Có {ans} số. Mẹo: nhớ đổi chỗ hai chữ số để không bỏ sót.",
            ]
    elif mode == "largest":
        ans = max(hits)
        mistakes = [x for x in sorted(hits, reverse=True)[1:]] + [10 * P if P < 10 else ans + 10, P]
        vi = (f"Số áo của cầu thủ Long là số có hai chữ số lớn nhất mà nhân hai chữ số với nhau được {P}. "
              "Số áo của Long là số nào?")
        en = f"Long's shirt number is the largest two-digit number whose digits multiply to {P}. What is it?"
        expl = [
            f"Các số có hai chữ số có tích hai chữ số bằng {P}: " + ", ".join(map(str, hits)) + ".",
            f"Số lớn nhất trong đó là {ans}.",
            "Mẹo: số nào có chữ số hàng chục lớn hơn thì lớn hơn.",
        ]
    else:
        raise BuildError(mode)
    opts, idx = numeric(ans, t, mistakes=mistakes)
    if mode == "largest":
        check_distractors(opts, ans, lambda v: v in hits and v > ans)
    return make("arithmetic", vi, en, opts, idx, expl)


def tn_parity_sum(p, t):
    """Which total is possible for k odd numbers (optionally all different)?"""
    k, distinct, options, ctx = p["k"], p.get("distinct", False), p["options"], p["ctx"]
    least = k * k if distinct else k
    valid = [x for x in options if x % 2 == k % 2 and x >= least]
    if len(valid) != 1:
        raise BuildError(f"parity options not unique: {valid}")
    ans = valid[0]
    opts, idx = sorted_options(ans, options)
    par = "chẵn" if k % 2 == 0 else "lẻ"
    expl = [
        "Lẻ + lẻ = chẵn; chẵn + lẻ = lẻ. Cứ thêm hai số lẻ thì tổng lại chẵn.",
        f"Có {k} số lẻ nên tổng là số {par}.",
    ]
    if distinct:
        odds = [2 * i + 1 for i in range(k)]
        expl.append(f"Các số lẻ khác nhau nhỏ nhất là {' + '.join(map(str, odds))} = {least}, nên tổng ít nhất là {least}. "
                    f"Chỉ có {ans} vừa là số {par} vừa không nhỏ hơn {least}.")
    else:
        expl.append(f"Trong các đáp án chỉ có {ans} là số {par}.")
    if ctx == "marbles":
        vi = f"Bình có {k} túi bi, túi nào cũng có một số lẻ viên bi. Tổng số bi của Bình có thể là số nào dưới đây?"
        en = f"Binh has {k} bags of marbles, each with an odd number of marbles. Which could be the total number of marbles?"
    elif ctx == "pencils":
        vi = (f"Cô giáo có {k} hộp bút màu. Số bút trong mỗi hộp đều là số lẻ. "
              f"Hỏi tổng số bút trong {k} hộp có thể là bao nhiêu?")
        en = f"The teacher has {k} boxes of crayons, each with an odd number of crayons. Which could be the total?"
    elif ctx == "apples":
        vi = (f"{k} bạn nhỏ đi hái táo. Mỗi bạn hái được một số lẻ quả táo và không có hai bạn nào hái được số táo bằng nhau. "
              f"Cả {k} bạn có thể đã hái được tất cả bao nhiêu quả táo?")
        en = (f"{k} children pick apples. Each picks an odd number of apples and no two pick the same number. "
              "How many apples could they have picked altogether?")
    else:
        raise BuildError(ctx)
    return make("arithmetic", vi, en, opts, idx, expl)


def tn_house_numbers(p, t):
    """Odd / even house numbers on the two sides of a street."""
    mode = p["mode"]
    svg = None
    if mode == "nth":
        k = p["k"]
        odd = [2 * i + 1 for i in range(k)]
        ans = odd[-1]
        mistakes = [k, 2 * k, ans - 2, ans + 2]
        vi = (f"Trên phố {p['street']}, các ngôi nhà bên trái được đánh số lẻ: 1, 3, 5, 7, ... "
              f"Ngôi nhà thứ {k} bên trái mang số mấy?")
        en = f"On {p['street']} Street the houses on the left have odd numbers 1, 3, 5, 7, ... What is the number of the {k}th house?"
        expl = [
            "Mỗi nhà tiếp theo có số lớn hơn nhà trước 2 đơn vị.",
            f"Từ nhà thứ 1 đến nhà thứ {k} có {k - 1} bước, mỗi bước thêm 2: 1 + {k - 1} × 2 = {ans}.",
            f"Ngôi nhà thứ {k} mang số {ans}. Mẹo: số lẻ thứ n bằng n + n − 1.",
        ]
        svg = street_svg([1, 3, 5, 7, 9], last_caption=f"Nhà thứ {k}")
    elif mode == "between":
        a, b = p["a"], p["b"]
        if a % 2 != b % 2:
            raise BuildError("same side needed")
        mid = list(range(a + 2, b, 2))
        ans = len(mid)
        mistakes = [ans + 1, b - a, (b - a) // 2, ans + 2]
        vi = (f"Nhà bạn {p['n1']} số {a} và nhà bạn {p['n2']} số {b}, cùng nằm ở dãy nhà số chẵn của một con phố "
              "(2, 4, 6, ...). Giữa hai nhà này có bao nhiêu ngôi nhà?")
        en = (f"{p['n1']} lives at number {a} and {p['n2']} at number {b}, both on the even side of a street (2, 4, 6, ...). "
              "How many houses are between them?")
        expl = [
            f"Các nhà ở giữa có số: {fmt_list(mid)}.",
            f"Từ {a} đến {b} có ({b} − {a}) : 2 = {(b - a) // 2} bước, nên ở giữa có {(b - a) // 2} − 1 = {ans} nhà.",
            "Mẹo: không tính hai nhà ở hai đầu.",
        ]
    elif mode == "last":
        last_even, fewer = p["last_even"], p["fewer"]
        n_even = last_even // 2
        n_odd = n_even - fewer
        ans = 2 * n_odd - 1
        mistakes = [last_even - fewer, ans + 2, ans - 2, last_even - 2 * fewer]
        if last_even - 2 * fewer == ans:
            raise BuildError("trap equals answer")
        vi = (f"Một con phố có dãy nhà số chẵn 2, 4, 6, ... và nhà cuối cùng của dãy này mang số {last_even}. "
              f"Dãy nhà số lẻ 1, 3, 5, ... có ít hơn dãy chẵn {fewer} ngôi nhà. Ngôi nhà cuối cùng của dãy lẻ mang số mấy?")
        en = (f"On a street the even side is numbered 2, 4, 6, ... and its last house is number {last_even}. "
              f"The odd side (1, 3, 5, ...) has {fewer} fewer houses. What is the number of the last house on the odd side?")
        expl = [
            f"Dãy chẵn từ 2 đến {last_even} có {last_even} : 2 = {n_even} nhà.",
            f"Dãy lẻ có {n_even} − {fewer} = {n_odd} nhà.",
            f"Số lẻ thứ {n_odd} là {n_odd} + {n_odd} − 1 = {ans}. Vậy nhà cuối dãy lẻ mang số {ans}.",
        ]
    else:
        raise BuildError(mode)
    opts, idx = numeric(ans, t, mistakes=mistakes)
    return make("arithmetic", vi, en, opts, idx, expl, svg)


def tn_cyclic(p, t):
    """Repeating word / lights / beads: the n-th item, or how many of one kind among the first n."""
    items, n, mode, ctx = p["items"], p["n"], p["mode"], p["ctx"]
    L = len(items)
    seq = [items[i % L] for i in range(n)]
    q, r = divmod(n, L)
    svg = None
    if mode == "nth":
        ans_item = seq[-1]
        others = [items[(n - 2) % L], items[n % L]] + list(items) + p.get("extra", [])
        disp = p.get("disp", {})
        opts, idx = place(disp.get(ans_item, ans_item), [disp.get(o, o) for o in others if o != ans_item], t)
        pos = r if r else L
        expl = [
            f"Nhóm lặp lại gồm {L} {p['unit_vi']}: {', '.join(items)}.",
            (f"{n} = {L} × {q} + {r}, nên vị trí thứ {n} giống vị trí thứ {r} trong nhóm."
             if r else f"{n} = {L} × {q}, nên vị trí thứ {n} là vị trí cuối cùng (thứ {L}) của nhóm."),
            f"Vị trí thứ {pos} trong nhóm là: {ans_item}.",
        ]
    else:
        kind = p["kind"]
        per = items.count(kind)
        extra = seq[q * L:].count(kind)
        ans = seq.count(kind)
        if ans != q * per + extra:
            raise BuildError("cyclic count mismatch")
        mistakes = [ans + per, q * per + per, ans - 1, ans + 1, (n * per) // L + 1]
        opts, idx = numeric(ans, t, mistakes=mistakes)
        expl = [
            f"Mỗi nhóm lặp lại có {L} {p['unit_vi']}, trong đó có {per} {p['kind_vi']}.",
            f"{n} = {L} × {q} + {r}: có {q} nhóm đầy đủ ({q} × {per} = {q * per}) và {r} {p['unit_vi']} lẻ "
            f"({', '.join(seq[q * L:]) if r else 'không có'}) có thêm {extra}.",
            f"Tất cả: {q * per} + {extra} = {ans}.",
        ]
    if ctx == "kangaroo":
        word = "".join(items)
        vi = (f"Bạn Tú viết liên tiếp chữ {word} nhiều lần: {word}{word}{word}... "
              f"Chữ cái thứ {n} Tú viết là chữ gì?")
        en = f"Tu writes {word} over and over: {word}{word}{word}... What is the {n}th letter?"
    elif ctx == "lights":
        vi = (f"Dây đèn trang trí sáng theo thứ tự {', '.join(items)}, rồi lại {', '.join(items)}, ... "
              f"Bóng đèn thứ {n} có màu gì?")
        en = f"A string of lights repeats the colours {', '.join(p['items_en'])}. What colour is the {n}th light?"
        svg = beads_svg(items, 12)
    elif ctx == "count_letter":
        word = "".join(items)
        vi = (f"Trên băng rôn, chữ {word} được viết lặp lại liên tục: {word}{word}... "
              f"Trong {n} chữ cái đầu tiên có bao nhiêu chữ {p['kind']}?")
        en = f"A banner repeats the word {word}: {word}{word}... How many letters {p['kind']} are among the first {n} letters?"
    elif ctx == "beads":
        vi = (f"Mẹ xâu một chiếc vòng theo quy luật như hình: 2 hạt đỏ, 1 hạt xanh, 3 hạt vàng, rồi lặp lại. "
              f"Mẹ xâu tất cả {n} hạt. Hỏi có bao nhiêu hạt màu vàng?")
        en = (f"Mum threads beads in the pattern 2 red, 1 blue, 3 yellow, then repeats. She threads {n} beads. "
              "How many beads are yellow?")
        if items != ["đỏ", "đỏ", "xanh", "vàng", "vàng", "vàng"]:
            raise BuildError("beads stem assumes the 2-1-3 pattern")
        svg = beads_svg(items, 14)
    else:
        raise BuildError(ctx)
    return make("logic", vi, en, opts, idx, expl, svg)


def tn_place_value(p, t):
    """Tens and ones: bundles, digit conditions, swapping digits."""
    mode = p["mode"]
    if mode == "bundles":
        tens, ones = p["tens"], p["ones"]
        ans = 10 * tens + ones
        mistakes = [int(f"{tens}{ones}"), 10 * tens + ones % 10, tens + ones, ans + 10, 10 * (ones % 10) + tens]
        vi = f"Cô giáo viết lên bảng: \"Số này gồm {tens} chục và {ones} đơn vị\". Đó là số nào?"
        en = f"The teacher writes: \"This number has {tens} tens and {ones} ones.\" What is the number?"
        expl = [
            f"{ones} đơn vị = 1 chục và {ones - 10} đơn vị." if ones >= 10 else f"{ones} đơn vị là {ones}.",
            f"{tens} chục = {10 * tens}. Cộng thêm {ones}: {10 * tens} + {ones} = {ans}.",
            "Mẹo: đủ 10 đơn vị thì đổi thành 1 chục.",
        ]
    elif mode == "cond":
        diff, s = p["diff"], p["s"]
        hits = [n for n in range(10, 100) if n // 10 - n % 10 == diff and dsum(n) == s]
        if len(hits) != 1:
            raise BuildError("cond not unique")
        ans = hits[0]
        a, b = divmod(ans, 10)
        mistakes = [10 * b + a, ans + 9, ans - 9, ans + 11]
        vi = (f"Số áo của Tuấn là số có hai chữ số. Chữ số hàng chục lớn hơn chữ số hàng đơn vị {diff} đơn vị, "
              f"và cộng hai chữ số được {s}. Số áo của Tuấn là số nào?")
        en = (f"Tuan's shirt number has two digits. The tens digit is {diff} more than the ones digit and the digits "
              f"add up to {s}. What is the number?")
        expl = [
            f"Thử các cặp chữ số có tổng {s}: hàng chục phải lớn hơn hàng đơn vị {diff}.",
            f"{a} + {b} = {s} và {a} − {b} = {diff}.",
            f"Số áo của Tuấn là {ans}.",
        ]
        check_distractors_fn = lambda v: 10 <= v <= 99 and v // 10 - v % 10 == diff and dsum(v) == s  # noqa: E731
    elif mode == "swap_count":
        inc = p["inc"]
        hits = [n for n in range(10, 100) if n % 10 and int(str(n)[::-1]) - n == inc]
        ans = len(hits)
        k = inc // 9
        mistakes = [ans + 1, ans - 1, 9, ans + 2]
        vi = (f"Có bao nhiêu số có hai chữ số mà khi đổi chỗ hai chữ số cho nhau thì được số mới lớn hơn số cũ "
              f"đúng {inc} đơn vị?")
        en = f"How many two-digit numbers increase by exactly {inc} when their two digits are swapped?"
        expl = [
            f"Ví dụ {hits[0]} → {int(str(hits[0])[::-1])}: tăng {inc}. Số tăng {inc} khi chữ số hàng đơn vị lớn hơn "
            f"hàng chục đúng {k}.",
            "Các số đó là: " + ", ".join(map(str, hits)) + ".",
            f"Có {ans} số. Mẹo: hàng chục không thể là 0.",
        ]
    elif mode == "swap_find":
        inc, s = p["inc"], p["s"]
        hits = [n for n in range(10, 100) if n % 10 and int(str(n)[::-1]) - n == inc and dsum(n) == s]
        if len(hits) != 1:
            raise BuildError("swap_find not unique")
        ans = hits[0]
        a, b = divmod(ans, 10)
        mistakes = [10 * b + a, ans - 11, ans + 11, ans + 9]
        vi = (f"Hà nghĩ ra một số có hai chữ số, cộng hai chữ số được {s}. Nếu đổi chỗ hai chữ số thì được số mới "
              f"lớn hơn số Hà nghĩ {inc} đơn vị. Hà đã nghĩ ra số nào?")
        en = (f"Ha thinks of a two-digit number whose digits add up to {s}. Swapping the digits makes the number "
              f"{inc} bigger. Which number did Ha think of?")
        pairs = [n for n in range(10, 100) if dsum(n) == s and n % 10]
        expl = [
            f"Các số có tổng hai chữ số bằng {s}: {', '.join(map(str, pairs))}.",
            f"Số mới lớn hơn nên hàng đơn vị lớn hơn hàng chục. Thử: {ans} → {10 * b + a}, {10 * b + a} − {ans} = {inc}.",
            f"Hà đã nghĩ ra số {ans}.",
        ]
    else:
        raise BuildError(mode)
    opts, idx = numeric(ans, t, mistakes=mistakes)
    if mode == "cond":
        check_distractors(opts, ans, check_distractors_fn)
    if mode == "swap_find":
        check_distractors(opts, ans, lambda v: 10 <= v <= 99 and v % 10 and int(str(v)[::-1]) - v == inc and dsum(v) == s)
    return make("arithmetic", vi, en, opts, idx, expl)


def tn_sticks(p, t):
    """Seven-segment (matchstick) digits."""
    mode = p["mode"]
    svg = None
    if mode == "count":
        n = p["n"]
        ans = sum(STICKS[d] for d in digits_of(n))
        mistakes = [7 * len(str(n)), ans + 1, ans - 1, ans + 2]
        vi = (f"Bạn Tí xếp các chữ số bằng que diêm như hình. Để xếp số {n}, Tí cần bao nhiêu que diêm?")
        en = f"Ti makes digits with matchsticks as shown. How many matchsticks does Ti need to make the number {n}?"
        expl = [
            "Đếm que của từng chữ số theo hình: " + ", ".join(f"chữ số {d} cần {STICKS[d]} que" for d in digits_of(n)) + ".",
            f"Cộng lại: {' + '.join(str(STICKS[d]) for d in digits_of(n))} = {ans} que.",
        ]
        svg = seg_reference_svg()
        opts, idx = numeric(ans, t, mistakes=mistakes)
    elif mode == "most":
        nums = p["nums"]
        cost = {x: sum(STICKS[d] for d in digits_of(x)) for x in nums}
        best = max(cost.values())
        top = [x for x in nums if cost[x] == best]
        if len(top) != 1:
            raise BuildError("sticks: max not unique")
        ans = top[0]
        opts, idx = sorted_options(ans, nums)
        vi = ("Trên đồng hồ điện tử, mỗi chữ số được tạo bởi các vạch sáng như hình. "
              "Số nào dưới đây cần nhiều vạch sáng nhất?")
        en = "On a digital clock each digit is made of light bars as shown. Which number needs the most bars?"
        expl = [
            "Số vạch của mỗi chữ số: 0→6, 1→2, 2→5, 3→5, 4→4, 5→5, 6→6, 7→3, 8→7, 9→6.",
            "Tính từng số: " + "; ".join(f"{x}: {cost[x]}" for x in sorted(nums)) + ".",
            f"Số {ans} cần nhiều vạch nhất ({best} vạch). Mẹo: số lớn hơn chưa chắc cần nhiều vạch hơn.",
        ]
        svg = seg_reference_svg()
    elif mode == "largest":
        S = p["S"]
        hits = [x for x in range(10, 100) if sum(STICKS[d] for d in digits_of(x)) == S]
        ans = max(hits)
        mistakes = [99, 98, 97, ans - 1, ans + 1]
        opts, idx = numeric(ans, t, mistakes=mistakes)
        check_distractors(opts, ans, lambda v: v in hits)
        vi = (f"Bạn Tí có đúng {S} que diêm và xếp chữ số như trên đồng hồ điện tử (ví dụ số 47 như hình). "
              f"Tí dùng hết {S} que để xếp một số có hai chữ số. Số lớn nhất Tí có thể xếp được là số nào?")
        en = (f"Ti has exactly {S} matchsticks and makes digits like on a digital clock (47 is shown). Using all {S} sticks "
              "he makes a two-digit number. What is the largest number he can make?")
        h = ans // 10
        expl = [
            "Số que: 0→6, 1→2, 2→5, 3→5, 4→4, 5→5, 6→6, 7→3, 8→7, 9→6.",
            f"Muốn số lớn nhất, thử hàng chục lớn nhất: 9 cần 6 que, còn {S} − 6 = {S - 6} que cho hàng đơn vị."
            if h == 9 else f"Hàng chục 9 không xếp được với số que còn lại, thử hàng chục nhỏ dần đến {h}.",
            f"Chữ số dùng đúng {S - STICKS[h]} que và lớn nhất là {ans % 10}. Vậy số lớn nhất là {ans}.",
        ]
        svg = seg_number_svg(47)
    else:
        raise BuildError(mode)
    return make("logic", vi, en, opts, idx, expl, svg)


def tn_remainder(p, t):
    """Equal sharing: quotient, remainder, boxes needed, two remainder conditions."""
    mode = p["mode"]
    if mode in ("quotient", "remainder", "boxes"):
        n, k = p["n"], p["k"]
        q, r = divmod(n, k)
        if r == 0:
            raise BuildError("needs a remainder")
        if mode == "quotient":
            ans = q
            mistakes = [q + 1, r, q - 1, n - k]
            vi = (f"{p['name']} có {n} bông hoa và cắm vào các lọ, mỗi lọ đúng {k} bông. "
                  f"Hỏi {p['name']} cắm được nhiều nhất bao nhiêu lọ hoa đủ {k} bông?")
            en = f"{p['name']} has {n} flowers and puts exactly {k} in each vase. How many full vases can she make?"
            expl = [f"Đếm thêm {k}: " + ", ".join(str(k * i) for i in range(1, q + 2)) + ".",
                    f"{k * q} ≤ {n} < {k * (q + 1)}, nên được {q} lọ và còn thừa {r} bông.",
                    f"Cắm được nhiều nhất {q} lọ."]
        elif mode == "remainder":
            ans = r
            mistakes = [q, k - r, r + 1, r - 1 if r > 1 else k]
            vi = (f"Bà có {n} cái kẹo, chia đều cho {k} cháu, mỗi cháu được nhiều nhất có thể. "
                  "Hỏi bà còn thừa lại mấy cái kẹo?")
            en = f"Grandma shares {n} sweets equally among {k} grandchildren, as many each as possible. How many are left over?"
            expl = [f"Mỗi lượt chia cho {k} cháu thì hết {k} cái: {', '.join(str(k * i) for i in range(1, q + 1))}.",
                    f"Chia được {q} lượt, hết {k * q} cái kẹo (mỗi cháu {q} cái).",
                    f"Còn thừa: {n} − {k * q} = {r} cái kẹo. Mẹo: số thừa luôn nhỏ hơn số người được chia."]
        else:
            ans = q + 1
            mistakes = [q, r, q + 2, k]
            vi = (f"Cô bán hàng cần xếp {n} quả trứng vào các hộp, mỗi hộp chứa được {k} quả. "
                  "Cần ít nhất bao nhiêu hộp để xếp hết số trứng?")
            en = f"A shopkeeper packs {n} eggs into boxes holding {k} eggs each. At least how many boxes are needed?"
            expl = [f"{q} hộp chứa được {q} × {k} = {k * q} quả, còn thừa {n} − {k * q} = {r} quả.",
                    f"{r} quả còn lại cần thêm 1 hộp nữa.",
                    f"Cần ít nhất {q} + 1 = {ans} hộp. Mẹo: đừng quên hộp cho số trứng thừa."]
        lo = 0 if ans == 0 else 1
        opts, idx = numeric(ans, t, mistakes=mistakes, lo=lo)
    elif mode == "two":
        lo_, hi, m1, r1, m2, r2 = p["lo"], p["hi"], p["m1"], p["r1"], p["m2"], p["r2"]
        ok = lambda v: lo_ < v < hi and v % m1 == r1 and v % m2 == r2  # noqa: E731
        hits = [v for v in range(lo_ + 1, hi) if ok(v)]
        if len(hits) != 1:
            raise BuildError("two remainders not unique")
        ans = hits[0]
        first = [v for v in range(lo_ + 1, hi) if v % m2 == r2]
        mistakes = [v for v in first if v != ans][:2] + [v for v in range(lo_ + 1, hi) if v % m1 == r1 and v != ans][:2]
        opts, idx = numeric(ans, t, mistakes=mistakes)
        check_distractors(opts, ans, ok)
        vi = (f"Số học sinh khối 2 tham gia đồng diễn nhiều hơn {lo_} và ít hơn {hi}. Nếu xếp thành các hàng {m1} bạn thì "
              f"thừa {r1} bạn; nếu xếp thành các hàng {m2} bạn thì thừa {r2} bạn. Có bao nhiêu học sinh tham gia đồng diễn?")
        en = (f"More than {lo_} but fewer than {hi} pupils take part in a parade. In rows of {m1} there are {r1} left over; "
              f"in rows of {m2} there are {r2} left over. How many pupils are there?")
        expl = [
            f"Xếp hàng {m2} thừa {r2}: số học sinh là một trong các số {', '.join(map(str, first))}.",
            f"Kiểm tra xếp hàng {m1}: " + "; ".join(f"{v} = {m1} × {v // m1} + {v % m1}" for v in first) + ".",
            f"Chỉ có {ans} thừa {r1} khi xếp hàng {m1}. Vậy có {ans} học sinh.",
        ]
    else:
        raise BuildError(mode)
    return make("arithmetic", vi, en, opts, idx, expl)


def is_pal(n):
    return str(n) == str(n)[::-1]


def tn_palindrome(p, t):
    """Numbers that read the same both ways."""
    mode = p["mode"]
    svg = None
    if mode == "count_below":
        N = p["N"]
        hits = [n for n in range(10, N) if is_pal(n)]
        ans = len(hits)
        mistakes = [ans + 1, ans - 1, N // 10, 2 * ans]
        vi = (f"Số 33 đọc từ trái sang phải hay từ phải sang trái đều giống nhau. "
              f"Có bao nhiêu số có hai chữ số nhỏ hơn {N} cũng có tính chất như vậy?")
        en = f"33 reads the same forwards and backwards. How many two-digit numbers less than {N} have this property?"
        expl = [
            "Số có hai chữ số đọc xuôi ngược như nhau thì hai chữ số phải giống nhau.",
            f"Các số nhỏ hơn {N}: {', '.join(map(str, hits))}.",
            f"Có {ans} số.",
        ]
    elif mode == "next":
        s = p["s"]
        nxt = next(n for n in range(s + 1, 1000) if is_pal(n))
        ans = nxt - s
        after = next(n for n in range(nxt + 1, 1000) if is_pal(n))
        mistakes = [ans - 1, ans + 1, after - s, (s // 10) * 11 - s if (s // 10) * 11 < s else ans + 2]
        vi = (f"Đồng hồ quãng đường trên xe đạp của anh Dũng đang chỉ {s} km. Anh muốn đạp tiếp đến khi đồng hồ chỉ "
              "một số đọc xuôi hay đọc ngược đều giống nhau, sớm nhất có thể. Anh cần đạp thêm bao nhiêu ki-lô-mét?")
        en = (f"Dung's bike counter shows {s} km. He rides until the counter first shows a number that reads the same "
              "forwards and backwards. How many more kilometres does he ride?")
        expl = [
            f"Các số đọc xuôi ngược như nhau lớn hơn {s}: {nxt}, {after}, ...",
            f"Số gần nhất là {nxt}.",
            f"Anh cần đạp thêm {nxt} − {s} = {ans} km.",
        ]
        svg = odometer_svg(s)
    elif mode == "digits_upto":
        N = p["N"]
        hits = [n for n in range(1, N + 1) if is_pal(n)]
        ans = sum(len(str(n)) for n in hits)
        one = [n for n in hits if n < 10]
        two = [n for n in hits if 10 <= n < 100]
        if any(n >= 100 for n in hits):
            raise BuildError("digits_upto expects N < 100")
        mistakes = [len(hits), 2 * len(hits), len(two) * 2, ans + 1]
        vi = (f"Ngọc viết ra tất cả các số từ 1 đến {N} mà đọc từ trái sang phải hay từ phải sang trái đều giống nhau "
              "(ví dụ 7 hoặc 44). Hỏi Ngọc đã viết tất cả bao nhiêu chữ số?")
        en = (f"Ngoc writes every number from 1 to {N} that reads the same both ways (like 7 or 44). "
              "How many digits does she write in total?")
        expl = [
            f"Các số có một chữ số đều đọc xuôi ngược như nhau: {len(one)} số, viết {len(one)} chữ số.",
            f"Các số có hai chữ số: {', '.join(map(str, two))} ({len(two)} số), viết {len(two)} × 2 = {2 * len(two)} chữ số.",
            f"Tất cả: {len(one)} + {2 * len(two)} = {ans} chữ số. Mẹo: câu hỏi đếm chữ số, không phải đếm số.",
        ]
    else:
        raise BuildError(mode)
    opts, idx = numeric(ans, t, mistakes=mistakes)
    return make("arithmetic", vi, en, opts, idx, expl, svg)


def tn_count_property(p, t):
    """Count numbers in a range with a digit property."""
    a, b, mode = p["a"], p["b"], p["mode"]
    if mode == "end5":
        rng = range(a + 1, b)
        hits = [n for n in rng if n % 10 == 5]
        ans = len(hits)
        mistakes = [ans + 1, ans - 1, (b - a) // 5, 5]
        vi = (f"Các bạn xếp hàng nhận số báo danh. Có bao nhiêu số lớn hơn {a} và nhỏ hơn {b} "
              "có chữ số hàng đơn vị là 5?")
        en = f"How many numbers greater than {a} and less than {b} have 5 as their ones digit?"
        expl = [f"Mỗi chục có đúng một số tận cùng là 5: {', '.join(map(str, hits))}.", f"Có {ans} số."]
    elif mode == "end05":
        rng = range(a, b + 1)
        hits = [n for n in rng if n % 5 == 0]
        e5 = [n for n in hits if n % 10 == 5]
        e0 = [n for n in hits if n % 10 == 0]
        ans = len(hits)
        mistakes = [len(e5), len(e0), ans + 1, ans - 1]
        vi = (f"Ở hội chợ, các vé được đánh số từ {a} đến {b}. Vé nào có số tận cùng là 0 hoặc 5 thì được tặng "
              "một chiếc mũ. Có bao nhiêu vé được tặng mũ?")
        en = f"Fair tickets are numbered {a} to {b}. Tickets ending in 0 or 5 win a hat. How many tickets win a hat?"
        expl = [
            f"Các số tận cùng là 5: {', '.join(map(str, e5))} ({len(e5)} số).",
            f"Các số tận cùng là 0: {', '.join(map(str, e0))} ({len(e0)} số).",
            f"Tất cả: {len(e5)} + {len(e0)} = {ans} vé. Mẹo: đếm thêm 5 bắt đầu từ {hits[0]}.",
        ]
    elif mode == "ones_gt":
        rng = range(a, b + 1)
        hits = [n for n in rng if n >= 10 and n % 10 > n // 10]
        groups = {}
        for n in hits:
            groups.setdefault(n // 10, []).append(n)
        ans = len(hits)
        mistakes = [ans + len(groups), ans - 1, ans + 1, ans - len(groups)]
        vi = (f"Một số được gọi là \"số leo dốc\" nếu chữ số hàng đơn vị lớn hơn chữ số hàng chục (như 37). "
              f"Từ {a} đến {b} có bao nhiêu số leo dốc?")
        en = (f"A number is a 'climbing number' if its ones digit is bigger than its tens digit (like 37). "
              f"How many climbing numbers are there from {a} to {b}?")
        expl = [f"Chục {k}: {g[0]} đến {g[-1]} ({len(g)} số)." for k, g in groups.items()]
        expl = ["; ".join(expl)]
        expl.append(f"Cộng lại: {' + '.join(str(len(g)) for g in groups.values())} = {ans} số.")
        expl.append("Mẹo: với mỗi chữ số hàng chục, đếm các chữ số hàng đơn vị lớn hơn nó.")
    else:
        raise BuildError(mode)
    opts, idx = numeric(ans, t, mistakes=mistakes)
    return make("arithmetic", vi, en, opts, idx, expl)


def tn_skip_count(p, t):
    """Skip counting by 2, 3, 5: frogs on stones, children counting aloud."""
    mode = p["mode"]
    svg = None
    if mode == "one":
        j, N = p["j"], p["N"]
        hits = list(range(j, N + 1, j))
        ans = len(hits)
        mistakes = [ans + 1, ans - 1, N // 2, N - ans]
        vi = (f"Chú ếch đứng ở hòn đá số 0 và nhảy về phía trước như hình: từ 0 đến {j}, từ {j} đến {2 * j}, ... "
              f"Ếch dừng lại ở hòn đá số {N}. Hỏi ếch đã đặt chân lên bao nhiêu hòn đá (không tính hòn số 0)?")
        en = (f"A frog starts on stone 0 and jumps {j} stones at a time, stopping on stone {N}. "
              "On how many stones did it land (not counting stone 0)?")
        expl = [f"Ếch đặt chân lên các hòn: {fmt_list(hits, 12)}.",
                f"Đếm thêm {j} từ {j} đến {N}: {N} : {j} = {ans} lần nhảy, mỗi lần đặt chân lên một hòn.",
                f"Có {ans} hòn đá."]
        svg = stones_svg(13, j)
    elif mode == "both":
        a, b, N = p["a"], p["b"], p["N"]
        A = set(range(a, N + 1, a))
        B = set(range(b, N + 1, b))
        both = sorted(A & B)
        ans = len(both)
        mistakes = [len(B), ans + 1, ans - 1, len(A) // 2]
        vi = (f"{p['n1']} đếm cách {a}: {a}, {2 * a}, {3 * a}, ... còn {p['n2']} đếm cách {b}: {b}, {2 * b}, {3 * b}, ... "
              f"Cả hai bạn cùng đếm đến {N}. Có bao nhiêu số được cả hai bạn đọc lên?")
        en = (f"{p['n1']} counts in {a}s and {p['n2']} counts in {b}s, both up to {N}. "
              "How many numbers do both of them say?")
        expl = [f"{p['n2']} đọc: {fmt_list(sorted(B), 12)}.",
                f"Trong đó các số {p['n1']} cũng đọc (số chẵn): {', '.join(map(str, both))}.",
                f"Có {ans} số. Mẹo: đó là các số tròn chục." if (a, b) == (2, 5) else f"Có {ans} số."]
    elif mode == "neither":
        a, b, N = p["a"], p["b"], p["N"]
        A = set(range(a, N + 1, a))
        B = set(range(b, N + 1, b))
        U = A | B
        ans = N - len(U)
        mistakes = [N - len(A) - len(B), N - len(A), len(A & B) + ans, ans + 2]
        vi = (f"Có {N} chiếc lá súng đánh số từ 1 đến {N}. Ếch Xanh xuất phát từ bờ (số 0), mỗi lần nhảy {a} lá; "
              f"Ếch Nâu cũng xuất phát từ bờ, mỗi lần nhảy {b} lá. Cả hai nhảy đến lá số {N}. "
              "Có bao nhiêu lá súng không con ếch nào đặt chân lên?")
        en = (f"There are {N} lily pads numbered 1 to {N}. Green Frog jumps {a} pads at a time and Brown Frog {b} pads "
              f"at a time, both starting from the bank (0) and going to pad {N}. How many pads are never touched?")
        expl = [
            f"Ếch Xanh đặt chân lên {len(A)} lá ({a}, {2 * a}, ..., {max(A)}); Ếch Nâu đặt chân lên {len(B)} lá "
            f"({b}, {2 * b}, ..., {max(B)}).",
            f"Có {len(A & B)} lá cả hai ếch cùng đặt chân ({', '.join(map(str, sorted(A & B)))}), nên số lá có ếch đặt chân là "
            f"{len(A)} + {len(B)} − {len(A & B)} = {len(U)}.",
            f"Số lá không ai đặt chân: {N} − {len(U)} = {ans}.",
        ]
    else:
        raise BuildError(mode)
    opts, idx = numeric(ans, t, mistakes=mistakes)
    return make("arithmetic", vi, en, opts, idx, expl, svg)


def tn_odd_even_range(p, t):
    """Odd / even in a range: count evens, numbers with odd digit sum, digits used by the odd numbers."""
    a, b, mode = p["a"], p["b"], p["mode"]
    rng = list(range(a, b + 1))
    if mode == "even":
        hits = [n for n in rng if n % 2 == 0]
        ans = len(hits)
        mistakes = [ans + 1, ans - 1, len(rng), b - a]
        vi = (f"{p['name']} có một xấp phiếu bé ngoan đánh số từ {a} đến {b}. Bé tô màu đỏ các phiếu mang số chẵn. "
              "Bé đã tô màu bao nhiêu phiếu?")
        en = f"{p['name']} has reward cards numbered {a} to {b} and colours the even-numbered cards red. How many cards are red?"
        expl = [f"Các số chẵn từ {a} đến {b}: {fmt_list(hits)}.",
                f"Có {len(rng)} số, xen kẽ chẵn, lẻ; đếm được {ans} số chẵn.",
                "Mẹo: số chẵn có chữ số tận cùng là 0, 2, 4, 6, 8."]
    elif mode == "odd_digits":
        hits = [n for n in rng if n % 2 == 1]
        ans = sum(len(str(n)) for n in hits)
        one = [n for n in hits if n < 10]
        two = [n for n in hits if n >= 10]
        mistakes = [len(hits), 2 * len(hits), ans + 1, ans - 1]
        vi = (f"Bạn {p['name']} viết tất cả các số lẻ từ {a} đến {b} vào vở. Hỏi bạn ấy đã viết tất cả bao nhiêu chữ số?")
        en = f"{p['name']} writes all the odd numbers from {a} to {b}. How many digits does he write?"
        expl = [f"Số lẻ có một chữ số: {', '.join(map(str, one))} ({len(one)} chữ số).",
                f"Số lẻ có hai chữ số: {fmt_list(two)} ({len(two)} số, mỗi số 2 chữ số: {2 * len(two)} chữ số).",
                f"Tất cả: {len(one)} + {2 * len(two)} = {ans} chữ số."]
    elif mode == "pair_odd":
        hits = [n for n in rng if (n % 10 + n // 10) % 2 == 1 and n >= 10]
        ans = len(hits)
        groups = {}
        for n in hits:
            groups.setdefault(n // 10, []).append(n)
        mistakes = [len(rng) // 2, ans + 1, ans - 1, ans + 2]
        vi = (f"Có bao nhiêu số từ {a} đến {b} mà cộng hai chữ số của nó được một số lẻ?")
        en = f"How many numbers from {a} to {b} have an odd digit sum?"
        expl = [
            "Tổng hai chữ số là số lẻ khi một chữ số chẵn và một chữ số lẻ.",
            "; ".join(f"chục {k}: {', '.join(map(str, g))}" for k, g in groups.items()) + ".",
            f"Có {ans} số.",
        ]
    else:
        raise BuildError(mode)
    opts, idx = numeric(ans, t, mistakes=mistakes)
    return make("arithmetic", vi, en, opts, idx, expl)


def tn_pairs(p, t):
    """Pairs of objects / partners: pairs from single items, items from pairs, how many more to fill groups."""
    mode = p["mode"]
    if mode == "make_pairs":
        n = p["n"]
        ans, r = divmod(n, 2)
        mistakes = [ans + 1, n, ans - 1, n - 2]
        vi = (f"Sau khi giặt, mẹ đếm được {n} chiếc tất, các chiếc tất đều giống hệt nhau. "
              "Mẹ ghép được nhiều nhất bao nhiêu đôi tất?")
        en = f"After washing, Mum counts {n} identical socks. At most how many pairs can she make?"
        expl = ["Mỗi đôi gồm 2 chiếc. Đếm thêm 2: " + ", ".join(str(2 * i) for i in range(1, ans + 1)) + ".",
                f"{2 * ans} chiếc ghép được {ans} đôi" + (f", còn thừa {r} chiếc." if r else "."),
                f"Mẹ ghép được nhiều nhất {ans} đôi."]
    elif mode == "count_items":
        pairs, single = p["pairs"], p["single"]
        ans = 2 * pairs + single
        mistakes = [pairs + single, 2 * (pairs + single), 2 * pairs, ans + 1]
        vi = (f"Trong tủ giày nhà Minh có {pairs} đôi giày và {single} chiếc giày lẻ. "
              "Hỏi trong tủ có tất cả bao nhiêu chiếc giày?")
        en = f"Minh's shoe cupboard holds {pairs} pairs of shoes and {single} single shoes. How many shoes are there in total?"
        expl = [f"Mỗi đôi có 2 chiếc: {pairs} đôi có {pairs} × 2 = {2 * pairs} chiếc.",
                f"Thêm {single} chiếc lẻ: {2 * pairs} + {single} = {ans} chiếc.",
                "Mẹo: \"đôi\" là 2 chiếc, đừng đếm mỗi đôi là 1."]
    elif mode == "need_more":
        n, size = p["n"], p["size"]
        r = n % size
        if r == 0:
            raise BuildError("need_more needs a remainder")
        ans = size - r
        mistakes = [r, size, ans + 1, n // size]
        vi = (f"Lớp 2B có {n} bạn đi dã ngoại. Cô giáo chia lớp thành các nhóm, mỗi nhóm đúng {size} bạn. "
              "Cần thêm ít nhất mấy bạn nữa để nhóm nào cũng đủ người?")
        en = (f"{n} pupils of class 2B go on a trip in groups of exactly {size}. "
              "At least how many more pupils are needed so that every group is full?")
        expl = [f"{n} = {size} × {n // size} + {r}: có {n // size} nhóm đủ và còn lẻ {r} bạn.",
                f"Nhóm cuối cần {size} bạn nên phải thêm {size} − {r} = {ans} bạn.",
                f"Cần thêm ít nhất {ans} bạn."]
    else:
        raise BuildError(mode)
    opts, idx = numeric(ans, t, mistakes=mistakes)
    return make("arithmetic", vi, en, opts, idx, expl)


def blocks_svg(rods, ones):
    body = []
    x = 30
    for _ in range(rods):
        for k in range(10):
            body.append(f'<rect x="{x}" y="{15 + k * 14}" width="14" height="14" fill="#60a5fa" stroke="{INK}" stroke-width="1.2"/>')
        x += 24
    x += 20
    for k in range(ones):
        cx = x + (k % 5) * 20
        cy = 15 + (k // 5) * 20
        body.append(f'<rect x="{cx}" y="{cy}" width="14" height="14" fill="#fbbf24" stroke="{INK}" stroke-width="1.2"/>')
    if x + 100 > 600:
        raise BuildError("blocks figure too wide")
    return svg_doc(600, 170, "".join(body))


def tn_blocks(p, t):
    """Tens rods and unit cubes figure: read the number (with regrouping) or how many more to reach a target."""
    rods, ones, mode, name = p["rods"], p["ones"], p["mode"], p["name"]
    val = 10 * rods + ones
    svg = blocks_svg(rods, ones)
    if mode == "read":
        ans = val
        mistakes = [10 * ones + rods if ones < 10 else int(f"{rods}{ones}"), rods + ones, val + 10, val - 1]
        if ones >= 10:
            vi = (f"{name} có {rods} thanh xanh (mỗi thanh gồm 10 khối) và {ones} khối vàng lẻ như hình. "
                  f"{name} gom các khối vàng, cứ 10 khối đổi lấy 1 thanh xanh. Tất cả khối của {name} biểu diễn số nào?")
            en = (f"{name} has {rods} blue rods (10 cubes each) and {ones} loose yellow cubes, as shown. "
                  "Every 10 yellow cubes can be swapped for a rod. Which number do all the cubes show?")
        else:
            vi = (f"Mỗi thanh màu xanh gồm 10 khối vuông nhỏ. {name} dùng các thanh xanh và các khối vàng lẻ như hình "
                  "để biểu diễn một số. Đó là số nào?")
            en = (f"Each blue rod is made of 10 small cubes. {name} shows a number with the rods and yellow cubes "
                  "in the picture. What is the number?")
        expl = [f"Có {rods} thanh, mỗi thanh 10 khối: {rods} chục = {10 * rods}.",
                f"Có {ones} khối lẻ: {10 * rods} + {ones} = {val}."
                + (" (Đủ 10 khối lẻ thì đổi được 1 chục.)" if ones >= 10 else ""),
                f"Số đó là {val}."]
    elif mode == "to_target":
        target = p["target"]
        ans = target - val
        if ans <= 0:
            raise BuildError("target too small")
        mistakes = [target - 10 * rods, target - rods - ones, ans + 10, ans - 10 if ans > 10 else ans + 2]
        vi = (f"Hình bên là số khối gỗ của {name}: mỗi thanh xanh có 10 khối, mỗi khối vàng là 1 khối. "
              f"{name} cần tất cả {target} khối để xây lâu đài. {name} còn thiếu bao nhiêu khối?")
        en = (f"The picture shows {name}'s blocks: each blue rod is 10 cubes, each yellow cube is 1. "
              f"{name} needs {target} cubes for a castle. How many more cubes are needed?")
        expl = [f"{name} có {rods} chục và {ones} đơn vị, tức là {val} khối.",
                f"Còn thiếu: {target} − {val} = {ans} khối.",
                f"Mẹo: đếm thêm từ {val} đến {target}."]
    else:
        raise BuildError(mode)
    opts, idx = numeric(ans, t, mistakes=mistakes)
    return make("arithmetic", vi, en, opts, idx, expl, svg)


def tn_hidden_digit(p, t):
    """Comparisons where a star hides a digit."""
    mode = p["mode"]
    if mode == "count_lt":
        tens, other = p["tens"], p["other"]
        hits = [d for d in range(10) if 10 * tens + d < other]
        ans = len(hits)
        mistakes = [ans + 1, ans - 1, other % 10 + 1, 10 - ans]
        vi = (f"Bạn Na làm đổ mực che mất một chữ số trong phép so sánh {tens}★ < {other}. "
              "Có bao nhiêu chữ số có thể nằm dưới vết mực?")
        en = f"Na spilt ink over a digit in the comparison {tens}★ < {other}. How many digits could be under the ink?"
        expl = [f"Hai số có cùng chữ số hàng chục là {tens}, nên chỉ cần so sánh hàng đơn vị: ★ < {other % 10}.",
                f"★ có thể là: {', '.join(map(str, hits))}.",
                f"Có {ans} chữ số. Mẹo: đừng quên chữ số 0."]
    elif mode == "largest_lt":
        ones, other = p["ones"], p["other"]
        hits = [d for d in range(1, 10) if 10 * d + ones < other]
        ans = max(hits)
        mistakes = [ans + 1, ans - 1, ones, ans + 2]
        tt = other // 10
        vi = (f"Trong phép so sánh ★{ones} < {other}, ngôi sao che một chữ số. "
              "Chữ số lớn nhất có thể nằm dưới ngôi sao là chữ số nào?")
        en = f"In ★{ones} < {other} the star hides a digit. What is the largest digit it can be?"
        expl = [f"Thử ★ = {tt}: {10 * tt + ones} < {other} là " + ("đúng." if tt in hits else "sai.")
                + (f" Thử ★ = {tt - 1}: {10 * (tt - 1) + ones} < {other} là đúng." if tt not in hits else ""),
                f"Các chữ số thỏa mãn: {', '.join(map(str, hits))}.",
                f"Chữ số lớn nhất là {ans}."]
    elif mode == "same_star":
        a, b = p["a"], p["b"]  # a★ > ★b, both stars the same digit
        hits = [d for d in range(1, 10) if 10 * a + d > 10 * d + b]
        if not hits:
            raise BuildError("same_star has no solution")
        ans = len(hits)
        mistakes = [ans + 1, ans + 2, a, 9]
        tried = range(1, min(10, max(hits) + 2))
        vi = (f"Trong phép so sánh {a}★ > ★{b}, hai ngôi sao che cùng một chữ số và cả hai vế đều là số có hai chữ số. "
              "Có bao nhiêu chữ số có thể nằm dưới ngôi sao?")
        en = f"In {a}★ > ★{b} both stars hide the same digit and both sides are two-digit numbers. How many digits are possible?"
        expl = [f"★{b} là số có hai chữ số nên ★ khác 0.",
                "Thử lần lượt: " + "; ".join(
                    f"★ = {d}: {10 * a + d} {'>' if 10 * a + d > 10 * d + b else '<'} {10 * d + b}" for d in tried)
                + ". Chữ số lớn hơn nữa thì ★" + f"{b} càng lớn hơn.",
                f"Có {ans} chữ số: {', '.join(map(str, hits))}."]
    else:
        raise BuildError(mode)
    opts, idx = numeric(ans, t, mistakes=mistakes)
    return make("arithmetic", vi, en, opts, idx, expl)


ARCHETYPES = [
    dict(fn=tn_digit_cards, category="number_theory", uses=[
        ("A", {"mode": "largest", "digits": [4, 8, 1, 6], "name": "Bin"}),
        ("B", {"mode": "smallest", "digits": [5, 0, 7, 3], "name": "Mai"}),
        ("C", {"mode": "diff", "digits": [2, 0, 8, 5], "name": "Khang"}),
    ]),
    dict(fn=tn_page_digits, category="number_theory", uses=[
        ("A", {"mode": "count", "n": 18, "ctx": "book", "name": "Hoa"}),
        ("B", {"mode": "count", "n": 45, "ctx": "locker"}),
        ("C", {"mode": "reverse", "d": 135}),
    ]),
    dict(fn=tn_digit_count, category="number_theory", uses=[
        ("A", {"mode": "digits", "a": 1, "b": 40, "d": 5, "ctx": "board", "name": "Lan"}),
        ("B", {"mode": "numbers", "a": 1, "b": 70, "d": 6, "ctx": "tickets"}),
        ("B", {"mode": "digits", "a": 20, "b": 50, "d": 3, "ctx": "robot"}),
        ("C", {"mode": "digits", "a": 1, "b": 100, "d": 1, "ctx": "seats"}),
    ]),
    dict(fn=tn_digit_sum_count, category="number_theory", uses=[
        ("A", {"s": 5, "ctx": "lucky"}),
        ("B", {"s": 12, "ctx": "lock"}),
        ("C", {"s": 10, "cond": "tens_gt", "ctx": "house"}),
    ]),
    dict(fn=tn_digit_special, category="number_theory", uses=[
        ("A", {"mode": "largest_sum", "s": 7}),
        ("B", {"mode": "smallest_sum", "s": 15}),
        ("C", {"mode": "sum_eq_product"}),
    ]),
    dict(fn=tn_digit_product, category="number_theory", uses=[
        ("A", {"mode": "count", "P": 6}),
        ("B", {"mode": "largest", "P": 12}),
        ("C", {"mode": "count", "P": 0}),
    ]),
    dict(fn=tn_parity_sum, category="number_theory", uses=[
        ("A", {"k": 3, "options": [12, 15, 18, 20, 24], "ctx": "marbles"}),
        ("B", {"k": 4, "options": [13, 17, 21, 22, 25], "ctx": "pencils"}),
        ("C", {"k": 5, "distinct": True, "options": [21, 23, 26, 29, 30], "ctx": "apples"}),
    ]),
    dict(fn=tn_house_numbers, category="number_theory", uses=[
        ("A", {"mode": "nth", "k": 12, "street": "Hoa Sữa"}),
        ("B", {"mode": "between", "a": 14, "b": 40, "n1": "Hùng", "n2": "Lan"}),
        ("C", {"mode": "last", "last_even": 48, "fewer": 3}),
    ]),
    dict(fn=tn_cyclic, category="number_theory", uses=[
        ("A", {"mode": "nth", "ctx": "kangaroo", "items": list("KANGAROO"), "n": 20, "unit_vi": "chữ cái"}),
        ("A", {"mode": "nth", "ctx": "lights", "items": ["đỏ", "vàng", "xanh lá", "xanh dương"],
               "items_en": ["red", "yellow", "green", "blue"], "n": 31, "unit_vi": "bóng đèn",
               "extra": ["tím"], "disp": {"đỏ": "Đỏ", "vàng": "Vàng", "xanh lá": "Xanh lá", "xanh dương": "Xanh dương",
                                          "tím": "Tím"}}),
        ("B", {"mode": "count", "ctx": "count_letter", "items": list("KANGAROO"), "n": 31, "kind": "O",
               "kind_vi": "chữ O", "unit_vi": "chữ cái"}),
        ("C", {"mode": "count", "ctx": "beads", "items": ["đỏ", "đỏ", "xanh", "vàng", "vàng", "vàng"], "n": 50,
               "kind": "vàng", "kind_vi": "hạt vàng", "unit_vi": "hạt"}),
    ]),
    dict(fn=tn_place_value, category="number_theory", uses=[
        ("A", {"mode": "bundles", "tens": 5, "ones": 14}),
        ("B", {"mode": "cond", "diff": 3, "s": 11}),
        ("B", {"mode": "swap_count", "inc": 9}),
        ("C", {"mode": "swap_find", "inc": 27, "s": 11}),
    ]),
    dict(fn=tn_sticks, category="number_theory", uses=[
        ("A", {"mode": "count", "n": 58}),
        ("B", {"mode": "most", "nums": [74, 25, 60, 39, 81]}),
        ("C", {"mode": "largest", "S": 10}),
    ]),
    dict(fn=tn_remainder, category="number_theory", uses=[
        ("A", {"mode": "quotient", "n": 17, "k": 5, "name": "Mai"}),
        ("A", {"mode": "remainder", "n": 23, "k": 5}),
        ("B", {"mode": "boxes", "n": 38, "k": 6}),
        ("C", {"mode": "two", "lo": 20, "hi": 40, "m1": 3, "r1": 2, "m2": 5, "r2": 1}),
    ]),
    dict(fn=tn_palindrome, category="number_theory", uses=[
        ("A", {"mode": "count_below", "N": 60}),
        ("B", {"mode": "next", "s": 47}),
        ("C", {"mode": "digits_upto", "N": 99}),
    ]),
    dict(fn=tn_count_property, category="number_theory", uses=[
        ("A", {"mode": "end5", "a": 10, "b": 50}),
        ("B", {"mode": "end05", "a": 12, "b": 68}),
        ("C", {"mode": "ones_gt", "a": 20, "b": 60}),
    ]),
    dict(fn=tn_skip_count, category="number_theory", uses=[
        ("A", {"mode": "one", "j": 3, "N": 30}),
        ("B", {"mode": "both", "a": 2, "b": 5, "N": 40, "n1": "Nam", "n2": "Lan"}),
        ("C", {"mode": "neither", "a": 2, "b": 5, "N": 40}),
    ]),
    dict(fn=tn_odd_even_range, category="number_theory", uses=[
        ("A", {"mode": "even", "a": 15, "b": 37, "name": "Bé Su"}),
        ("B", {"mode": "pair_odd", "a": 30, "b": 49}),
        ("C", {"mode": "odd_digits", "a": 1, "b": 50, "name": "Phong"}),
    ]),
    dict(fn=tn_pairs, category="number_theory", uses=[
        ("A", {"mode": "make_pairs", "n": 13}),
        ("B", {"mode": "count_items", "pairs": 9, "single": 5}),
        ("B", {"mode": "need_more", "n": 23, "size": 4}),
    ]),
    dict(fn=tn_blocks, category="number_theory", uses=[
        ("A", {"mode": "read", "rods": 4, "ones": 7, "name": "Bơ"}),
        ("B", {"mode": "read", "rods": 2, "ones": 13, "name": "Cốm"}),
        ("B", {"mode": "to_target", "rods": 3, "ones": 6, "target": 60, "name": "Tít"}),
    ]),
    dict(fn=tn_hidden_digit, category="number_theory", uses=[
        ("A", {"mode": "count_lt", "tens": 4, "other": 43}),
        ("A", {"mode": "largest_lt", "ones": 6, "other": 52}),
        ("B", {"mode": "same_star", "a": 3, "b": 8}),
    ]),
]
