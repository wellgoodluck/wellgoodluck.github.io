#!/usr/bin/env python3
"""Who Owns the Wires illustrations (Dec 9, 2026): the deal maps for part 2, Selling the Countryside, Buying It Back.
Same rules as make_money_traps_illustrations.py: 360-unit viewBox, text 12.5 units and up, every color from the
.illo classes in assets/site.css (nothing here sets a color), identity always paired with a second cue.
Run by hand: python3 tools/make_wires_illustrations.py [out dir]  (default articles/illustrations)."""
import html, os, sys

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join("articles", "illustrations")
os.makedirs(OUT, exist_ok=True)
W = 360
BAND = 10          # thickness of a deal arrow
HEAD = 9           # arrowhead length


def esc(s):
    return html.escape(str(s), quote=True)


def T(x, y, s, cls="", anchor="start"):
    a = "" if anchor == "start" else f' text-anchor="{anchor}"'
    c = f' class="{cls}"' if cls else ""
    return f'<text x="{x:g}" y="{y:g}"{a}{c}>{s}</text>'


def R(x, y, w, h, cls, rx=0, extra=""):
    r = f' rx="{rx:g}"' if rx else ""
    c = f' class="{cls}"' if cls else ""
    return f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}"{r}{c}{extra}/>'


def L(x1, y1, x2, y2, cls):
    return f'<line x1="{x1:g}" y1="{y1:g}" x2="{x2:g}" y2="{y2:g}" class="{cls}"/>'


def P(d, cls):
    return f'<path d="{d}" class="{cls}"/>'


def hatch_def(pid):
    return (f'<defs><pattern id="{pid}" width="4" height="4" patternUnits="userSpaceOnUse" '
            f'patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="4" class="hatch-line"/></pattern></defs>')


def tag(cx, y, label, w=128):
    """An inverted ink tag (the house mark for a warning), centered on cx, top at y."""
    return R(cx - w / 2, y, w, 19, "ink-fill", rx=3) + T(cx, y + 13.5, esc(label), "xs rev", "middle")


def box(x, y, w, h, lines):
    """A company: a Sheet box with its name (600) and an optional second line (Ink Secondary)."""
    out = [R(x, y, w, h, "sheet", rx=4)]
    cx = x + w / 2
    if len(lines) == 1:
        out.append(T(cx, y + h / 2 + 5, esc(lines[0]), "m", "middle"))
    else:
        out.append(T(cx, y + h / 2 - 2, esc(lines[0]), "m", "middle"))
        out.append(T(cx, y + h / 2 + 13, esc(lines[1]), "xs i2", "middle"))
    return "".join(out)


def band(x1, x2, y, pid, fiber=0.0):
    """A deal arrow from x1 to x2 (either way) at height y: hatched for copper lines, teal for fiber.
    fiber is the share of the band's thickness drawn teal (its top part); the rest is hatched."""
    left, right = min(x1, x2), max(x1, x2)
    if x2 > x1:
        right -= HEAD
    else:
        left += HEAD
    top, w = y - BAND / 2, right - left
    out = []
    tf = BAND * fiber
    if fiber < 1:
        out.append(R(left, top + tf, w, BAND - tf, "sheet"))
        out.append(R(left, top + tf, w, BAND - tf, "", extra=f' fill="url(#{pid})"'))
    if fiber > 0:
        out.append(R(left, top, w, tf, "teal-fill"))
    if fiber < 1:
        out.append(R(left, top, w, BAND, "frame"))
    hx = x2
    d = (f"M{hx:g} {y:g} L{hx - HEAD:g} {y - 8:g} L{hx - HEAD:g} {y + 8:g} Z" if x2 > x1 else
         f"M{hx:g} {y:g} L{hx + HEAD:g} {y - 8:g} L{hx + HEAD:g} {y + 8:g} Z")
    out.append(P(d, "ink-fill"))
    return "".join(out)


def label(x, y, year, rest, anchor="start"):
    a = "" if anchor == "start" else f' text-anchor="{anchor}"'
    return f'<text x="{x:g}" y="{y:g}"{a} class="xs"><tspan class="b">{esc(year)}</tspan> · {esc(rest)}</text>'


def legend(y, pid, items):
    """Swatches with their names, left to right: ('copper'|'fiber'|'tag', text)."""
    out, x = [], 0
    for kind, text in items:
        if kind == "copper":
            out += [R(x, y - 9, 22, 10, "sheet"), R(x, y - 9, 22, 10, "", extra=f' fill="url(#{pid})"'),
                    R(x, y - 9, 22, 10, "frame")]
            x += 28
        elif kind == "fiber":
            out.append(R(x, y - 9, 22, 10, "teal-fill"))
            x += 28
        out.append(T(x, y, esc(text), "xs"))
        x += 6.6 * len(text) + 16
    return "".join(out)


def write(name, h, body, title, desc):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h:g}" role="img" '
           f'aria-labelledby="{name}-t {name}-d">'
           f'<title id="{name}-t">{esc(title)}</title><desc id="{name}-d">{esc(desc)}</desc>\n'
           + "\n".join(body) + "\n</svg>\n")
    with open(os.path.join(OUT, name + ".svg"), "w", encoding="utf-8") as f:
        f.write(svg)
    print("wrote", name, h)


# ---------------------------------------------------------------- 1. Verizon's round trip
def verizon_round_trip():
    pid = "vz-hatch"
    VZ, FP, FR = 58, 192, 296               # lane centers: Verizon, FairPoint, Frontier
    b = [hatch_def(pid)]
    b.append(T(0, 16, "Verizon sold the lines, then bought them back", "h"))
    b.append(T(0, 35, "Arrows show which way the lines went, and the price.", "s i2"))
    top = 50
    b.append(box(VZ - 44, top, 88, 26, ["Verizon"]))
    b.append(box(FR - 44, top, 88, 26, ["Frontier"]))
    ys = {"fp": 118, "fpb": 160, "fr10": 208, "fr16": 254, "bk": 300, "fib": 346, "back": 402}
    end = ys["back"]
    # lanes: the company is there the whole time
    b.append(L(VZ, top + 26, VZ, end, "rule"))
    b.append(L(FR, top + 26, FR, ys["bk"], "rule"))
    # FairPoint: arrives in 2008, bankrupt in 2009
    b.append(label(VZ + 10, ys["fp"] - 19, "2008", "Maine, N.H., Vt. · $2.3B"))
    b.append(band(VZ, FP - 42, ys["fp"], pid))
    b.append(box(FP - 42, ys["fp"] - 13, 84, 26, ["FairPoint"]))
    b.append(L(FP, ys["fp"] + 13, FP, ys["fpb"] - 9, "rule"))
    b.append(tag(FP, ys["fpb"] - 9, "2009 · BANKRUPT"))
    # Frontier: two purchases
    b.append(label(VZ + 10, ys["fr10"] - 12, "2010", "14 states · $8.6B"))
    b.append(band(VZ, FR, ys["fr10"], pid))
    b.append(label(VZ + 10, ys["fr16"] - 13, "2016", "Calif., Texas, Fla. · $10.54B"))
    b.append(band(VZ, FR, ys["fr16"], pid, fiber=0.3))
    # bankruptcy, then fiber
    b.append(tag(FR, ys["bk"] - 9, "2020 · BANKRUPT"))
    b.append(T(FR - 72, ys["bk"] + 5, "debt cut by about $11B", "xs i2", "end"))
    b.append(L(FR, ys["bk"] + 10, FR, ys["back"] - 6, "teal-line"))
    b.append(T(FR - 12, ys["fib"] - 4, "2021–25 · its fiber grows to reach", "xs", "end"))
    b.append(T(FR - 12, ys["fib"] + 12, "8.8M homes and businesses", "xs", "end"))
    # the buyback
    b.append(label(VZ + 10, ys["back"] - 12, "2026", "all of Frontier · about $20B"))
    b.append(band(FR, VZ, ys["back"], pid, fiber=0.6))
    ly = end + 46
    b.append(L(0, ly - 22, W, ly - 22, "rule"))
    b.append(legend(ly, pid, [("copper", "copper phone lines"), ("fiber", "fiber")]))
    write("wires-verizon-round-trip", ly + 6, b,
          "Verizon sold its rural and small-town lines, then bought them back",
          "A timeline of Verizon's sales and its buyback. Arrows show which way the lines went: hatched for copper "
          "phone lines, teal for fiber. 2008: Verizon sells its lines in Maine, New Hampshire and Vermont to FairPoint "
          "for $2.3 billion. 2009: FairPoint goes bankrupt. 2010: Verizon sells lines in 14 states to Frontier for "
          "$8.6 billion. 2016: Verizon sells its California, Texas and Florida networks, mostly copper with some fiber, "
          "to Frontier for $10.54 billion. 2020: Frontier goes bankrupt, and its debt is cut by about $11 billion. "
          "2021 to 2025: Frontier's fiber grows to reach 8.8 million homes and businesses. 2026: Verizon buys all of "
          "Frontier, fiber and copper, for about $20 billion including debt.")


# ---------------------------------------------------------------- 2. CenturyLink in, Lumen out
def lumen_in_and_out():
    pid = "lu-hatch"
    LU = 58                                  # the company's lane
    BX, BW = 238, 108                        # the other companies' boxes, at the right
    b = [hatch_def(pid)]
    b.append(T(0, 16, "CenturyLink bought in; as Lumen, it sold off", "h"))
    b.append(T(0, 35, "Arrows show which way the lines went, and the price.", "s i2"))
    top = 50
    b.append(box(LU - 46, top, 92, 26, ["CenturyTel"]))
    ys = {"em": 126, "qw": 190, "ren": 238, "bs": 300, "att": 362}
    end = ys["att"] + 30
    b.append(L(LU, top + 26, LU, end, "rule"))
    # buying in
    b.append(label(LU + 10, ys["em"] - 19, "2009", "merger; now CenturyLink"))
    b.append(band(BX, LU, ys["em"], pid))
    b.append(box(BX, ys["em"] - 13, BW, 26, ["Embarq"]))
    b.append(label(LU + 10, ys["qw"] - 26, "2011", "9M lines in 14 states"))
    b.append(band(BX, LU, ys["qw"], pid))
    b.append(box(BX, ys["qw"] - 20, BW, 40, ["Qwest", "once US West"]))
    b.append(label(LU + 10, ys["ren"] + 4, "2020", "CenturyLink is renamed Lumen"))
    # selling off
    b.append(label(LU + 10, ys["bs"] - 26, "2022", "local lines, 20 states · $7.5B"))
    b.append(band(LU, BX, ys["bs"], pid))
    b.append(box(BX, ys["bs"] - 20, BW, 40, ["Brightspeed", "Apollo funds"]))
    b.append(label(LU + 10, ys["att"] - 19, "2026", "consumer fiber · $5.75B"))
    b.append(band(LU, BX, ys["att"], pid, fiber=1))
    b.append(box(BX, ys["att"] - 13, BW, 26, ["AT&T"]))
    # what's left
    ky = end + 6
    b.append(R(0, ky, 232, 44, "well", rx=4))
    b.append(T(10, ky + 18, "Lumen keeps", "xs b"))
    b.append(T(10, ky + 35, "its other copper, and business fiber", "xs i2"))
    ly = ky + 44 + 30
    b.append(L(0, ly - 22, W, ly - 22, "rule"))
    b.append(legend(ly, pid, [("copper", "copper phone lines"), ("fiber", "fiber")]))
    write("wires-lumen-in-and-out", ly + 6, b,
          "CenturyLink bought up local phone companies; as Lumen, it sold some of them off",
          "A timeline of CenturyLink's purchases and Lumen's sales. Arrows show which way the lines went: hatched for "
          "copper phone lines, teal for fiber. 2009: CenturyTel merges with Embarq and becomes CenturyLink. 2011: "
          "CenturyLink buys Qwest, once US West, with 9 million lines in 14 states. 2020: CenturyLink is renamed Lumen. "
          "2022: Lumen sells its local lines in 20 states to Apollo funds, which call the company Brightspeed, for "
          "$7.5 billion. 2026: Lumen sells its consumer fiber business to AT&T for $5.75 billion. Lumen keeps its "
          "other copper lines and its business fiber.")


if __name__ == "__main__":
    verizon_round_trip()
    lumen_in_and_out()
