#!/usr/bin/env python3
"""Write assets/bell-map.json for "Who owns the old Bell lines in each state" (Who Owns the Wires, part 6), Dec 9, 2026.

Input: the same us-atlas 3.0.1 states-albers-10m.json that tools/make_us_map.py reads (get it with
`npm pack us-atlas@3.0.1`). Stdlib only; borrows make_us_map.py's arc decoding and simplification, so the
company boundaries drawn here sit exactly on the state lines in assets/us-map.json.

    python3 tools/make_bell_map.py path/to/states-albers-10m.json [assets/bell-map.json]

Everything a reader sees comes from the tables below: who owned each state's former Bell local network from
1984 on (state level: the company that holds most of the state's old Bell lines), the event at each stop, and its
sources. Change a table and rerun; never edit the JSON. Run by hand; never by workflows.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_us_map import FIPS, TOL, decode_arcs, dp, ring_pts, area, fmt  # noqa: E402

# ---------------------------------------------------------------- companies
# fam: the color family. "orig" = one of the seven 1984 companies before it merged with another (gray, named on
# the map); the others are identity colors kept across names (SBC and AT&T; Bell Atlantic after NYNEX and Verizon;
# Qwest, CenturyLink and Lumen; FairPoint and Consolidated).
COMPANIES = {
    "swb": ("Southwestern Bell", "orig"), "pactel": ("Pacific Telesis", "orig"), "ameritech": ("Ameritech", "orig"),
    "bellsouth": ("BellSouth", "orig"), "nynex": ("NYNEX", "orig"), "ba84": ("Bell Atlantic", "orig"),
    "uswest": ("US West", "orig"),
    "snet": ("SNET", "snet"),
    "sbc": ("SBC", "att"), "att": ("AT&T", "att"),
    "ba": ("Bell Atlantic", "vz"), "vz": ("Verizon", "vz"),
    "qwest": ("Qwest", "lu"), "ctl": ("CenturyLink", "lu"), "lumen": ("Lumen", "lu"),
    "frontier": ("Frontier", "fr"),
    "fp": ("FairPoint", "fp"), "cons": ("Consolidated", "fp"),
    "none": ("No Bell company", "none"),
}

# ---------------------------------------------------------------- who owned what, and when
# [year, company]: the company from that year on. SBC's 1995 rename and Bell Atlantic's color change in 1997
# (after NYNEX) fall between stops; the readout's history merges repeated names.
R = {
    "swb": "TX OK KS MO AR", "pactel": "CA NV", "ameritech": "IL IN MI OH WI",
    "bellsouth": "AL FL GA KY LA MS NC SC TN", "ba84": "NJ PA DE MD VA DC", "nynex": "NY MA RI",
    "uswest": "AZ CO ID IA MN MT NE NM ND OR SD UT WA WY",
}
HIST = {}
for s in R["swb"].split():
    HIST[s] = [[1984, "swb"], [1995, "sbc"], [2005, "att"]]
for s in R["pactel"].split():
    HIST[s] = [[1984, "pactel"], [1997, "sbc"], [2005, "att"]]
for s in R["ameritech"].split():
    HIST[s] = [[1984, "ameritech"], [1999, "sbc"], [2005, "att"]]
for s in R["bellsouth"].split():
    HIST[s] = [[1984, "bellsouth"], [2006, "att"]]
for s in R["ba84"].split():
    HIST[s] = [[1984, "ba84"], [1997, "ba"], [2000, "vz"]]
HIST["WV"] = [[1984, "ba84"], [1997, "ba"], [2000, "vz"], [2010, "frontier"], [2026, "vz"]]
for s in R["nynex"].split():
    HIST[s] = [[1984, "nynex"], [1997, "ba"], [2000, "vz"]]
for s in "ME NH VT".split():
    HIST[s] = [[1984, "nynex"], [1997, "ba"], [2000, "vz"], [2008, "fp"], [2017, "cons"]]
for s in R["uswest"].split():
    HIST[s] = [[1984, "uswest"], [2000, "qwest"], [2011, "ctl"], [2020, "lumen"]]
HIST["CT"] = [[1984, "snet"], [1998, "sbc"], [2005, "att"], [2014, "frontier"], [2026, "vz"]]
HIST["AK"] = [[1984, "none"]]
HIST["HI"] = [[1984, "none"]]

NOTES = {   # one more line in a state's readout, where the whole-state shading would mislead: (text, source ids)
    "NV": ("Nevada Bell had about 300,000 lines in 1998. Central Telephone, not a Bell company, also served part of the state.",
           ["sbc98", "fccctl"]),
    "CT": ("Southern New England Telephone (SNET) was Connecticut's phone company and not one of the seven regional companies.",
           ["sbc98"]),
    "AK": ("Alaska had no Bell company.", []),
    "HI": ("Hawaii had no Bell company.", []),
}

NAMES = {"AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas", "CA": "California", "CO": "Colorado",
         "CT": "Connecticut", "DE": "Delaware", "DC": "District of Columbia", "FL": "Florida", "GA": "Georgia",
         "HI": "Hawaii", "ID": "Idaho", "IL": "Illinois", "IN": "Indiana", "IA": "Iowa", "KS": "Kansas",
         "KY": "Kentucky", "LA": "Louisiana", "ME": "Maine", "MD": "Maryland", "MA": "Massachusetts",
         "MI": "Michigan", "MN": "Minnesota", "MS": "Mississippi", "MO": "Missouri", "MT": "Montana",
         "NE": "Nebraska", "NV": "Nevada", "NH": "New Hampshire", "NJ": "New Jersey", "NM": "New Mexico",
         "NY": "New York", "NC": "North Carolina", "ND": "North Dakota", "OH": "Ohio", "OK": "Oklahoma",
         "OR": "Oregon", "PA": "Pennsylvania", "RI": "Rhode Island", "SC": "South Carolina", "SD": "South Dakota",
         "TN": "Tennessee", "TX": "Texas", "UT": "Utah", "VT": "Vermont", "VA": "Virginia", "WA": "Washington",
         "WV": "West Virginia", "WI": "Wisconsin", "WY": "Wyoming"}

# ---------------------------------------------------------------- the stops
S = {
    "crs84": ("Congressional Research Service, 1984", "https://www.everycrsreport.com/reports/84-58E.html"),
    "att": ("AT&T, company history", "https://about.att.com/innovation/intellectualproperty/ip_brands/ip_history.html"),
    "fccctl": ("FCC, Central Telephone history", "https://www.fcc.gov/wcb/armis/carrier_filing_history/COSA_History/ceto.htm"),
    "sbc98": ("SBC 10-K for 1998, SEC", "https://www.sec.gov/Archives/edgar/data/0000732717/000073271799000007/0000732717-99-000007.txt"),
    "sbc99": ("SBC 10-K for 1999, SEC", "https://www.sec.gov/Archives/edgar/data/0000732717/000073271700000018/0000732717-00-000018.txt"),
    "vz": ("Verizon history brochure", "https://www.verizon.com/about/sites/default/files/Verizon-History-Brochure-04-2023.pdf"),
    "qwest": ("Qwest Corporation 10-K for 2004, SEC", "https://www.sec.gov/Archives/edgar/data/68622/000104746905005037/a2152173z10-k.htm"),
    "nge": ("New Georgia Encyclopedia, AT&T and BellSouth", "https://www.georgiaencyclopedia.org/articles/business-economy/att-bellsouth-corporation/"),
    "fp08": ("Vermont Business Magazine, FairPoint closing", "https://vermontbiz.com/node/193562"),
    "fr10": ("Frontier closing release, SEC", "https://sec.gov/Archives/edgar/data/20520/000095015710000900/ex99-1.htm"),
    "fierce": ("Fierce Network, Frontier's 14-state conversion", "https://www.fierce-network.com/telecom/frontier-completes-14-state-conversion-verizon-s-rural-lines"),
    "ctl11": ("Associated Press, via Washington Times", "https://m.washingtontimes.com/news/2011/apr/1/centurylink-completes-122b-acquisition-of-qwest/"),
    "fr14": ("Frontier, Connecticut closing", "https://investor.frontier.com/news/news-details/2014/Frontier-Communications-Completes-Acquisition-of-ATT-Connecticuts-Wireline-Broadband-and-Video-Operations-10-24-2014/default.aspx"),
    "cons17": ("Consolidated closing release, SEC", "https://www.sec.gov/Archives/edgar/data/0001304421/000117184317004002/exh_991.htm"),
    "lumen20": ("CenturyLink, rebrand release", "https://s21.q4cdn.com/756714007/files/doc_news/CenturyLink-Transforms-Rebrands-as-Lumen-2020.pdf"),
    "vzfr26": ("Frontier wholesale notice", "https://wholesale.frontier.com/dcaas-staticassets/wholesale/SourceFiles/2026Notifications/CCBFTR02379_Verizon_Frontier_Acquisition_Closed_01202026.pdf"),
}
STOPS = [
    (1984, "January 1: AT&T hands its local phone companies to seven new regional companies.", ["crs84", "vz", "sbc98"]),
    (1997, "Southwestern Bell, renamed SBC in 1995, buys Pacific Telesis in April. Bell Atlantic merges with NYNEX in August.", ["sbc98", "att", "vz"]),
    (1998, "SBC buys Southern New England Telecommunications, Connecticut's phone company, in October.", ["sbc98"]),
    (1999, "SBC buys Ameritech in October.", ["sbc99", "att"]),
    (2000, "On June 30, Bell Atlantic merges with GTE and becomes Verizon, and Qwest buys US West.", ["vz", "qwest"]),
    (2005, "SBC buys AT&T Corp., its former parent, and takes the AT&T name.", ["att"]),
    (2006, "AT&T buys BellSouth in December.", ["att", "nge"]),
    (2008, "On March 31, Verizon's lines in Maine, New Hampshire and Vermont go to FairPoint.", ["fp08"]),
    (2010, "On July 1, Frontier takes over Verizon's West Virginia lines, along with lines in 13 other states that Verizon got from GTE, not the Bell System.", ["fr10", "fierce"]),
    (2011, "CenturyLink buys Qwest on April 1.", ["ctl11"]),
    (2014, "AT&T sells its Connecticut lines to Frontier in October.", ["fr14"]),
    (2017, "Consolidated Communications buys FairPoint on July 3.", ["cons17"]),
    (2020, "CenturyLink renames itself Lumen in September.", ["lumen20"]),
    (2026, "On January 20, Verizon buys Frontier, and West Virginia and Connecticut come to Verizon.", ["vzfr26"]),
]

# label placement: nudges from the computed centroid, and leader lines for groups too small to hold a name
NUDGE = {"Bell Atlantic": (-34, 6)}   # name: (dx, dy) from the label point, in map units; filled in after looking at every stop
LEADER = {   # company: (label x, label y, anchor); the leader runs to the group's label point
    "FairPoint": (972, 30, "end"), "Consolidated": (972, 30, "end"),
    "Frontier": (972, 330, "end"), "SNET": (972, 300, "end"),
}
SMALL_AREA = 6000   # a group smaller than this (in map units squared) gets a leader, or no name if it has none


def owner(st, year):
    cur = None
    for y, c in HIST[st]:
        if y <= year:
            cur = c
    return cur


def main():
    src = sys.argv[1]
    dst = sys.argv[2] if len(sys.argv) > 2 else "assets/bell-map.json"
    t = json.load(open(src))
    arcs = [dp(a, TOL) for a in decode_arcs(t)]
    geoms = {FIPS[g["id"]]: (g["arcs"] if g["type"] == "MultiPolygon" else [g["arcs"]])
             for g in t["objects"]["states"]["geometries"]}
    if sorted(geoms) != sorted(HIST) or sorted(HIST) != sorted(NAMES):
        sys.exit("make_bell_map: the 50 states and DC must each have a history and a name")
    users = {}                                   # arc index -> states using it
    for st, polys in geoms.items():
        for poly in polys:
            for ring in poly:
                for i in ring:
                    users.setdefault(i if i >= 0 else ~i, []).append(st)
    cent = {}                                    # state -> (area, cx, cy) of its outer rings
    for st, polys in geoms.items():
        A = cx = cy = 0.0
        for poly in polys:
            pts = ring_pts(poly[0], arcs)
            a = area(pts)
            if abs(a) < 0.4:
                continue
            x = sum((x1 + x2) * (x1 * y2 - x2 * y1) for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1])) / (6 * a)
            y = sum((y1 + y2) * (x1 * y2 - x2 * y1) for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1])) / (6 * a)
            A += abs(a); cx += abs(a) * x; cy += abs(a) * y
        cent[st] = (A, cx / A, cy / A)

    neigh = {st: set() for st in geoms}
    for sts in users.values():
        if len(sts) == 2:
            neigh[sts[0]].add(sts[1]); neigh[sts[1]].add(sts[0])
    rings = {st: [ring_pts(poly[0], arcs) for poly in polys] for st, polys in geoms.items()}

    def inside(st, x, y):
        for pts in rings[st]:
            c = False
            for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
                if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
                    c = not c
            if c:
                return True
        return False

    def label_point(sts):
        """The centroid of the group's largest connected piece, if it falls inside the piece; else the centroid of
        the piece's largest state. A group in two pieces (SBC in 1997) is named on its larger piece."""
        left, pieces = set(s for s in sts if s not in ("AK", "HI")), []
        while left:
            todo, piece = [left.pop()], set()
            while todo:
                a = todo.pop(); piece.add(a)
                for b in neigh[a]:
                    if b in left:
                        left.discard(b); todo.append(b)
            pieces.append(piece)
        if not pieces:
            return None
        piece = max(pieces, key=lambda pc: sum(cent[s][0] for s in pc))
        A = sum(cent[s][0] for s in piece)
        x = sum(cent[s][0] * cent[s][1] for s in piece) / A
        y = sum(cent[s][0] * cent[s][2] for s in piece) / A
        if not any(inside(s, x, y) for s in piece):
            big = max(piece, key=lambda s: cent[s][0])
            x, y = cent[big][1], cent[big][2]
        return x, y, A

    stops = []
    for year, text, srcs in STOPS:
        own = {st: owner(st, year) for st in HIST}
        d = []
        for i, sts in users.items():
            if len(sts) == 2 and own[sts[0]] != own[sts[1]]:
                d.append("M" + "L".join(fmt(x) + "," + fmt(y) for x, y in arcs[i]))
        groups = {}
        for st, c in own.items():
            groups.setdefault(c, []).append(st)
        labels = []
        for c, sts in sorted(groups.items()):
            if c == "none":
                continue
            name = COMPANIES[c][0]
            x, y, A = label_point(sts)
            if name in LEADER:
                lx, ly, anchor = LEADER[name]
                tx, ty = (cent["WV"][1], cent["WV"][2]) if name == "Frontier" else (x, y)
                labels.append({"c": c, "x": lx, "y": ly, "a": anchor, "to": [round(tx, 1), round(ty, 1)]})
            elif A >= SMALL_AREA:
                dx, dy = NUDGE.get(name, (0, 0))
                labels.append({"c": c, "x": round(x + dx, 1), "y": round(y + dy, 1), "a": "middle"})
        stops.append({"year": year, "event": text, "sources": srcs, "owners": own, "bounds": "".join(d),
                      "labels": labels})

    out = {
        "note": ("Who owned each state's former Bell local network, at state level, 1984 to 2026. Written by "
                 "tools/make_bell_map.py; shapes as in assets/us-map.json (U.S. Census Bureau cartographic state "
                 "boundaries, 2017, via us-atlas 3.0.1, ISC)."),
        "companies": {k: {"name": v[0], "fam": v[1]} for k, v in COMPANIES.items()},
        "states": {st: {"name": NAMES[st], "hist": HIST[st],
                        **({"note": NOTES[st][0], "noteSrc": NOTES[st][1]} if st in NOTES else {})}
                   for st in sorted(HIST)},
        "stops": stops,
        "sources": {k: {"t": v[0], "u": v[1]} for k, v in S.items()},
    }
    with open(dst, "w") as f:
        json.dump(out, f, separators=(",", ":"), ensure_ascii=False)
        f.write("\n")
    for s in stops:
        cnt = {}
        for c in s["owners"].values():
            cnt[COMPANIES[c][0]] = cnt.get(COMPANIES[c][0], 0) + 1
        print(s["year"], cnt)
    print("bell-map: %d stops, %d bytes, %s" % (len(stops), os.path.getsize(dst), dst))


if __name__ == "__main__":
    main()
