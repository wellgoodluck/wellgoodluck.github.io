#!/usr/bin/env python3
"""Generates data/overlays.json for economyincontext.org. Hand-compiled; edit
here (or the JSON directly), re-run, commit."""
import json, sys

D, R = "D", "R"

# ---- Presidency: start = inauguration (or succession). ---------------------
presidents = [
    ("1929-03-04", "Hoover", R), ("1933-03-04", "F. Roosevelt", D), ("1945-04-12", "Truman", D),
    ("1953-01-20", "Eisenhower", R), ("1961-01-20", "Kennedy", D), ("1963-11-22", "Johnson", D),
    ("1969-01-20", "Nixon", R), ("1974-08-09", "Ford", R), ("1977-01-20", "Carter", D),
    ("1981-01-20", "Reagan", R), ("1989-01-20", "G.H.W. Bush", R), ("1993-01-20", "Clinton", D),
    ("2001-01-20", "G.W. Bush", R), ("2009-01-20", "Obama", D), ("2017-01-20", "Trump", R),
    ("2021-01-20", "Biden", D), ("2025-01-20", "Trump", R),
]

# ---- Congress: start = seating (Mar 4 before 1935, Jan 3 after). -----------
# Senate majority (which party organized the chamber).
senate = [
    ("1933-03-04", D), ("1947-01-03", R), ("1949-01-03", D), ("1953-01-03", R), ("1955-01-03", D),
    ("1981-01-03", R), ("1987-01-03", D), ("1995-01-03", R),
    ("2001-01-03", D),   # 50–50, Vice President Gore's tie-break for 17 days
    ("2001-01-20", R),   # 50–50, Vice President Cheney's tie-break
    ("2001-06-06", D),   # Sen. Jeffords (VT) leaves the Republican conference
    ("2003-01-03", R), ("2007-01-03", D), ("2015-01-03", R),
    ("2021-01-03", R),   # Georgia's two senators not yet seated
    ("2021-01-20", D),   # 50–50, Vice President Harris's tie-break
    ("2025-01-03", R),
]
house = [
    ("1933-03-04", D), ("1947-01-03", R), ("1949-01-03", D), ("1953-01-03", R), ("1955-01-03", D),
    ("1995-01-03", R), ("2007-01-03", D), ("2011-01-03", R), ("2019-01-03", D), ("2023-01-03", R),
]

def segments(starts, end=None):
    out = []
    for i, s in enumerate(starts):
        nxt = starts[i + 1][0] if i + 1 < len(starts) else end
        seg = {"start": s[0], "end": nxt}
        if len(s) == 3: seg["label"], seg["party"] = s[1], s[2]
        else: seg["party"] = s[1]
        out.append(seg)
    return out

# ---- Fed chairs -------------------------------------------------------------
fed_chairs = [
    ("1934-11-15", "Eccles"), ("1948-04-15", "McCabe"), ("1951-04-02", "Martin"), ("1970-02-01", "Burns"),
    ("1978-03-08", "Miller"), ("1979-08-06", "Volcker"), ("1987-08-11", "Greenspan"), ("2006-02-01", "Bernanke"),
    ("2014-02-03", "Yellen"), ("2018-02-05", "Powell"), ("2026-05-22", "Warsh"),
]
fed_chair_segments = []
for i, (s, n) in enumerate(fed_chairs):
    fed_chair_segments.append({"start": s, "end": fed_chairs[i + 1][0] if i + 1 < len(fed_chairs) else None, "label": n})
# gaps between chairs are short (weeks); the lane simply runs each tenure to the next start.

# ---- Wars -------------------------------------------------------------------
# Rule (Nov 12, 2026): wars Congress declared or authorized, from the authorization to the end of U.S. combat; and
# (kind "unauthorized", drawn hatched) campaigns against another country's forces that went on more than 60 days
# without an authorization, the limit the War Powers Resolution has set since 1973. Shorter operations, no-fly-zone
# patrols and campaigns against armed groups rather than a country's forces are left out (the lane's note names them).
# end None: still going.
wars = [
    {"start": "1941-12-08", "end": "1945-09-02", "label": "World War II", "note": "Declaration of war to the Japanese surrender."},
    {"start": "1950-06-27", "end": "1953-07-27", "label": "Korea", "kind": "unauthorized", "note": "U.S. forces committed under a UN resolution; Congress never declared war or authorized it. Ends at the armistice."},
    {"start": "1964-08-07", "end": "1973-03-29", "label": "Vietnam", "note": "Gulf of Tonkin Resolution to the withdrawal of the last U.S. combat troops."},
    {"start": "1991-01-12", "end": "1991-02-28", "label": "Gulf War", "note": "Congressional authorization to the ceasefire."},
    {"start": "1999-03-24", "end": "1999-06-10", "label": "Kosovo", "kind": "unauthorized", "note": "NATO's 78-day air campaign against Yugoslavia. A resolution authorizing it failed in the House, 213 to 213, on April 28, 1999."},
    {"start": "2001-09-18", "end": "2021-08-30", "label": "Afghanistan", "note": "2001 authorization to the completion of the withdrawal."},
    {"start": "2002-10-16", "end": "2011-12-18", "label": "Iraq", "note": "2002 authorization (combat began March 2003) to the departure of the last U.S. troops."},
    {"start": "2011-03-19", "end": "2011-10-31", "label": "Libya", "kind": "unauthorized", "note": "U.S. and NATO air campaign, from the first U.S. strikes to the end of NATO's mission. The House voted down an authorization, 123 to 295, on June 24, 2011."},
    {"start": "2026-02-28", "end": None, "label": "Iran", "kind": "unauthorized", "note": "U.S. and Israeli strikes from February 28, 2026; an April ceasefire and a June agreement broke down, and the U.S. blockade of Iranian ports and periodic strikes continue. Congress has not authorized it. Repeated war powers resolutions to end it have come to a vote; none has taken effect. The administration told Congress on May 1 that hostilities had ended with the April ceasefire, and reported renewed action on July 10; that phase alone has run more than 60 days."},
]

def flatten(segments):
    """Split overlapping periods into non-overlapping segments; where two overlap, the label joins both.
    Afghanistan (2001-21) and Iraq (2002-11) otherwise draw on top of each other and the label is clipped.
    An open end (None, still going) sorts last. A joined segment is "unauthorized" only if every war in it is."""
    OPEN = "9999-12-31"
    end_of = lambda sg: sg["end"] or OPEN
    edges = sorted({d for sg in segments for d in (sg["start"], end_of(sg))})
    out = []
    for a, b in zip(edges, edges[1:]):
        active = [sg for sg in segments if sg["start"] <= a and end_of(sg) >= b]
        if not active:
            continue
        names = [sg["label"] for sg in active]
        label = " & ".join(names) if len(names) < 3 else ", ".join(names[:-1]) + " & " + names[-1]
        note = " ".join(f"{sg['label']}: {sg['note']}" for sg in active if sg.get("note")) if len(active) > 1 else active[0].get("note", "")
        kind = "unauthorized" if all(sg.get("kind") == "unauthorized" for sg in active) else None
        if out and out[-1]["label"] == label and out[-1]["end"] == a:
            out[-1]["end"] = None if b == OPEN else b
        else:
            out.append({"start": a, "end": None if b == OPEN else b, "label": label, **({"kind": kind} if kind else {}), **({"note": note} if note else {})})
    return out


wars = flatten(wars)

# ---- Fed balance sheet ---------------------------------------------------------
qe = [
    {"start": "2008-11-25", "end": "2010-03-31", "label": "QE1", "kind": "expand"},
    {"start": "2010-11-03", "end": "2011-06-30", "label": "QE2", "kind": "expand"},
    {"start": "2012-09-13", "end": "2014-10-29", "label": "QE3", "kind": "expand", "note": "Purchases tapered from December 2013."},
    {"start": "2017-10-01", "end": "2019-08-01", "label": "Runoff", "kind": "shrink"},
    {"start": "2020-03-15", "end": "2022-03-09", "label": "Pandemic QE", "kind": "expand"},
    {"start": "2022-06-01", "end": "2025-12-01", "label": "Runoff", "kind": "shrink"},
]

# ---- Fed rate cycles ------------------------------------------------------------
# Rule: a cycle runs from the first change in the Fed funds target in one direction
# to the last change before a move the other way, and must contain at least two
# moves. A cycle still under way is shown from its first move. Before 1988 the
# Fed did not announce a target and adjusted it in frequent small steps, so those
# years are left blank rather than guessed.
fed_cycles = [
    {"start": "1988-03-30", "end": "1989-05-17", "label": "Hikes", "kind": "tighten", "note": "6.50% to 9.81%"},
    {"start": "1989-06-06", "end": "1992-09-04", "label": "Cuts", "kind": "ease", "note": "9.81% to 3.00%"},
    {"start": "1994-02-04", "end": "1995-02-01", "label": "Hikes", "kind": "tighten", "note": "3.00% to 6.00%"},
    {"start": "1995-07-06", "end": "1996-01-31", "label": "Cuts", "kind": "ease", "note": "6.00% to 5.25%"},
    {"start": "1998-09-29", "end": "1998-11-17", "label": "Cuts", "kind": "ease", "note": "5.50% to 4.75%, after the LTCM collapse"},
    {"start": "1999-06-30", "end": "2000-05-16", "label": "Hikes", "kind": "tighten", "note": "4.75% to 6.50%"},
    {"start": "2001-01-03", "end": "2003-06-25", "label": "Cuts", "kind": "ease", "note": "6.50% to 1.00%"},
    {"start": "2004-06-30", "end": "2006-06-29", "label": "Hikes", "kind": "tighten", "note": "1.00% to 5.25%, a quarter point at 17 straight meetings"},
    {"start": "2007-09-18", "end": "2008-12-16", "label": "Cuts", "kind": "ease", "note": "5.25% to 0–0.25%"},
    {"start": "2015-12-16", "end": "2018-12-19", "label": "Hikes", "kind": "tighten", "note": "0–0.25% to 2.25–2.50%"},
    {"start": "2019-07-31", "end": "2020-03-15", "label": "Cuts", "kind": "ease", "note": "2.25–2.50% to 0–0.25%"},
    {"start": "2022-03-16", "end": "2023-07-26", "label": "Hikes", "kind": "tighten", "note": "0–0.25% to 5.25–5.50%, the fastest since the early 1980s"},
    {"start": "2024-09-18", "end": "2025-12-10", "label": "Cuts", "kind": "ease", "note": "5.25–5.50% to 3.50–3.75%"},
    {"start": "2026-09-16", "end": None, "label": "Hikes", "kind": "tighten", "note": "3.50–3.75% to 4.00–4.25% so far"},
]
# A cycle needs two or more moves (the lane's rule). The Sep 16, 2026 hike was one move, shown only as the "First hike
# since 2023" event; the Dec 9, 2026 hike (to 4.00–4.25%, 12–0) made it a cycle, still under way. Update the note's
# range at each further hike, and set "end" to the date of the last hike once the committee holds or cuts for good.

# ---- Events -------------------------------------------------------------------
RULE = ("An event is listed if it visibly moved at least one indicator on this site within three months, "
        "or committed federal money or changed federal policy on a scale that shows up in GDP investment, "
        "household income or an indicator here over the following years. Nothing is listed because it fits a story. "
        "Dates are when the thing happened or was signed, not when its effects showed up.")

shocks = [
    ("1973-10-17", "Oil embargo", "OPEC embargo begins; oil prices quadruple over the following months."),
    ("1979-01-16", "Second oil shock", "The Shah leaves Iran; oil output collapses and prices more than double."),
    ("1985-09-22", "Plaza Accord", "Five governments agree to push the dollar down."),
    ("1987-10-19", "Black Monday", "Stocks fall 22% in a day."),
    ("2000-03-10", "Dot-com peak", "The Nasdaq's high; it loses three-quarters of its value over the next two years."),
    ("2001-09-11", "September 11 attacks", ""),
    ("1990-08-02", "Iraq invades Kuwait", "Oil doubles within two months; the recession is dated from July."),
    ("2005-08-29", "Hurricane Katrina", "Jobless claims and energy prices jump in the weeks after."),
    ("2008-03-16", "Bear Stearns rescue", ""),
    ("2008-09-15", "Lehman Brothers fails", "The largest bankruptcy in U.S. history; credit markets seize."),
    ("2013-05-22", "Taper tantrum", "Bond yields jump after the Fed signals the end of QE3 purchases."),
    ("2020-03-13", "COVID national emergency", "Declared March 13; the WHO had called it a pandemic on the 11th."),
    ("2022-02-24", "Russia invades Ukraine", "Oil passes $120 and U.S. gasoline tops $5 by June; wheat and fertilizer prices jump."),
    ("2023-03-10", "Silicon Valley Bank fails", "Second-largest bank failure in U.S. history at the time."),
    ("2026-02-28", "U.S. and Israel strike Iran", "Iran closes the Strait of Hormuz to most shipping within days; gasoline is up a third over the following months. No congressional authorization; on the war lane, hatched."),
]
fiscal = [
    ("1986-10-22", "Tax Reform Act of 1986", "Lowers rates, broadens the base."),
    ("2001-06-07", "2001 tax cut (EGTRRA)", ""),
    ("2003-05-28", "2003 tax cut (JGTRRA)", ""),
    ("2008-10-03", "TARP", "$700 billion bank rescue signed."),
    ("2009-02-17", "Recovery Act (ARRA)", "$787 billion stimulus signed."),
    ("2013-03-01", "Sequestration", "Across-the-board federal spending cuts begin."),
    ("2017-12-22", "Tax Cuts and Jobs Act", ""),
    ("2020-03-27", "CARES Act", "$2.2 trillion pandemic relief signed."),
    ("2020-12-27", "Second pandemic relief bill", "$900 billion, including $600 payments, in the year-end appropriations act."),
    ("2021-03-11", "American Rescue Plan", "$1.9 trillion pandemic relief signed."),
    ("2021-11-15", "Infrastructure Investment and Jobs Act", "$1.2 trillion over several years for roads, transit, broadband, water and the grid."),
    ("2022-08-09", "CHIPS and Science Act", "$52 billion in grants and a 25% tax credit for semiconductor plants."),
    ("2022-08-16", "Inflation Reduction Act", "Energy and manufacturing tax credits, drug-price negotiation, a corporate minimum tax."),
    ("2025-07-04", "One Big Beautiful Bill Act", "Extends the 2017 tax cuts and changes spending programs."),
]
monetary = [
    ("1979-10-06", "Volcker shock", "The Fed shifts to targeting bank reserves; rates spike to break inflation."),
    ("2008-12-16", "Fed cuts to zero", ""),
    ("2015-12-16", "First hike after seven years at zero", ""),
    ("2020-03-15", "Fed cuts to zero", "Emergency Sunday action."),
    ("2022-03-16", "Rate hikes begin", "First of 11 increases over 16 months."),
    ("2024-09-18", "Rate cuts begin", ""),
    ("2026-09-16", "First hike since 2023", "Target range raised to 3¾–4%."),
]
trade = [
    ("1994-01-01", "NAFTA takes effect", ""),
    ("2001-12-11", "China joins the WTO", ""),
    ("2018-03-08", "Steel and aluminum tariffs", "Section 232 tariffs; broader China tariffs follow in July."),
    ("2025-04-02", "Broad tariffs announced", "'Liberation Day' tariffs on most trading partners."),
    ("2026-02-20", "Supreme Court strikes down IEEPA tariffs", "Replacement tariffs follow under other statutes."),
]
shutdowns = [
    ("1995-12-16", "Shutdown, 21 days", "Through January 6, 1996."),
    ("2013-10-01", "Shutdown, 16 days", "Through October 17, 2013."),
    ("2018-12-22", "Shutdown, 35 days", "Through January 25, 2019. Partial."),
    ("2025-10-01", "Shutdown, 43 days", "Through November 12, 2025. The longest government-wide shutdown on record; October's jobs and CPI reports were delayed or skipped."),
    ("2026-02-14", "Shutdown, 76 days", "Through April 30, 2026. Partial: the Department of Homeland Security only. The longest on record."),
]
min_wage = [  # effective date, new federal minimum
    ("1938-10-24", 0.25), ("1939-10-24", 0.30), ("1945-10-24", 0.40), ("1950-01-25", 0.75), ("1956-03-01", 1.00),
    ("1961-09-03", 1.15), ("1963-09-03", 1.25), ("1967-02-01", 1.40), ("1968-02-01", 1.60), ("1974-05-01", 2.00),
    ("1975-01-01", 2.10), ("1976-01-01", 2.30), ("1978-01-01", 2.65), ("1979-01-01", 2.90), ("1980-01-01", 3.10),
    ("1981-01-01", 3.35), ("1990-04-01", 3.80), ("1991-04-01", 4.25), ("1996-10-01", 4.75), ("1997-09-01", 5.15),
    ("2007-07-24", 5.85), ("2008-07-24", 6.55), ("2009-07-24", 7.25),
]

def items(lst):
    return [{"date": d, "label": l, **({"note": n} if n else {})} for d, l, n in sorted(lst)]

# ---- Supply shocks to single items (the What things cost tiles) ---------------
# One overlay per item, shown on that item's chart only, each event with its own source.
GOODS_RULE = ("Supply events that the U.S. Department of Agriculture or another federal agency names as a main cause of a move "
              "in this item's price, such as animal disease, drought and frost, or plant shutdowns. Dated by onset, from the "
              "agencies' own reports; where a report gives only a season or a year, the list says so. Prices react over the "
              "following weeks and months.")
GOODS_LEFT_OUT = {
    "eggs": "Left out: the 2007–08 rise in feed costs, which USDA names but which has no single onset, and the spring 2020 "
            "jump, which it puts down to demand.",
    "coffee": "Left out: the 2023–25 drought and heat in Brazil and Vietnam, which USDA blames for record prices but does not "
              "date, and the 2025 U.S. tariffs on Brazilian coffee, which were trade policy, not a supply shock.",
    "ground_beef": "Left out: the 2024–26 halts in cattle imports from Mexico over screwworm, which no agency ties to the retail "
                   "price, and the 2019 fire at a Tyson beef plant, which moved wholesale beef but barely moved retail.",
}
# (date, label, note, source url[, how the date reads when the report gives only a season or year])
ERS_EGGS_2016 = "https://www.ers.usda.gov/amber-waves/2016/january-february/retail-egg-price-volatility-in-2015-reflects-farm-conditions"
EGGS_SHOCKS = [
    ("2002-10-01", "Exotic Newcastle disease",
     "Confirmed in backyard poultry in California; laying flocks were destroyed, and retail egg prices rose sharply in late 2003.",
     ERS_EGGS_2016),
    ("2014-12-14", "Bird flu outbreak, 2014–15",
     "About 33 million laying hens, 11% of the flock, were destroyed before it ended in June 2015. "
     "In September 2015 eggs cost 36% more than a year earlier.",
     ERS_EGGS_2016),
    ("2022-02-08", "Bird flu returns",
     "More than 43 million laying hens were lost in 2022, and wholesale eggs hit a record $5.37 a dozen in late December.",
     "https://www.ers.usda.gov/data-products/charts-of-note/106845"),
    ("2024-10-15", "Bird flu wave, 2024–25",
     "50.7 million laying hens were destroyed from mid-October to early March, and egg prices reached all-time highs by February 2025.",
     "https://ers.usda.gov/data-products/charts-of-note/112677", "Mid-Oct 2024"),
]
COFFEE_SHOCKS = [
    ("1994-06-25", "Frosts in Brazil",
     "Two major frosts, in late June and early July, hit the country that grows about a quarter of the world's coffee, "
     "and coffee led the CPI for nonalcoholic beverages up 7.5% in 1994.",
     "https://ageconsearch.umn.edu/record/305732/files/aer729.pdf", "Late Jun 1994"),
    ("2021-06-30", "Frosts in Brazil",
     "Frosts on June 30, July 20 and July 30 followed months of drought and heat; the world coffee price index rose 70% in the year to November.",
     "https://esmis.nal.usda.gov/sites/default/release-files/m900nt40f/9g54zj36v/hx11zg97f/coffee.pdf"),
]
BEEF_SHOCKS = [
    ("2010-01-01", "Drought shrinks the cattle herd",
     "Drought in the Plains and Southwest from 2010, and nationwide in 2012, forced ranchers to sell off herds. "
     "By January 2014 the herd was the smallest since 1951, and cattle and beef prices had been at records since mid-2013.",
     "https://ers.usda.gov/data-products/charts-of-note/77663", "From 2010"),
    ("2020-04-13", "Meatpacking plants close",
     "JBS closed its beef plant in Greeley, Colorado, after a COVID outbreak among workers, and other plants closed or slowed. "
     "Retail ground beef rose 4.4% from March to April.",
     "https://www.usda.gov/node/34625"),
]

def sourced(lst):
    out = []
    for d, l, n, u, *when in sorted(lst):
        out.append({"date": d, "label": l, **({"note": n} if n else {}), "source": u, **({"when": when[0]} if when else {})})
    return out

POLITICAL_NOTE = ("Control is shown as of inauguration (January 20) and the seating of each Congress (January 3). "
                  "Policy acts with a lag, often a year or more, and shocks do not follow the election calendar.")

# Said once at the top of a panel group instead of under every overlay it covers. The chart page shows the first
# sentence and folds the rest behind "More"; GROUP_NOTE_FOR names the overlays a note covers, so a page with none
# of them shows no note.
GROUP_NOTES = {
    "Eras": "Party lanes show control as of inauguration (January 20) and the seating of each Congress (January 3). "
            "Policy acts with a lag, often a year or more, and shocks do not follow the election calendar.",
    "Events": "Shocks and crises, tax and spending laws, Fed turning points and trade policy are listed only if they moved "
              "an indicator here or committed federal money on a scale that shows up in the data. The test: " + RULE[0].lower() + RULE[1:],
}
GROUP_NOTE_FOR = {
    "Eras": ["president", "senate", "house", "unified"],
    "Events": ["ev_shocks", "ev_fiscal", "ev_monetary", "ev_trade"],
}

overlays = [
    # ---- Reference lines ---------------------------------------------------
    {"id": "fed_target", "type": "line", "group": "Reference lines", "label": "Fed's 2% inflation target",
     "value": 2, "applies_to": ["cpi", "core_cpi"],
     "note": "The target is set on PCE inflation, which usually runs a few tenths below the CPI shown here. Turn on the PCE companion to see the index the target actually applies to.",
     "source": {"label": "Federal Reserve", "url": "https://www.federalreserve.gov/monetarypolicy/files/FOMC_LongerRunGoals.pdf"}},
    {"id": "fomc_longrun_ffr", "type": "line", "group": "Reference lines", "label": "FOMC longer-run Fed funds estimate (3.4%)",
     "value": 3.4, "applies_to": ["fed_funds"], "as_of": "December 2026",
     "note": "Median of FOMC participants' estimates of the rate consistent with full employment and 2% inflation, from the December 2026 projections (3.2% in September). An estimate, revised quarterly.",
     "source": {"label": "FOMC Summary of Economic Projections", "url": "https://www.federalreserve.gov/monetarypolicy/fomcprojtabl20261209.htm"}},
    {"id": "fomc_longrun_unrate", "type": "line", "group": "Reference lines", "label": "FOMC longer-run unemployment estimate (4.2%)",
     "value": 4.2, "applies_to": ["unemployment"], "as_of": "December 2026",
     "note": "Median FOMC estimate of the unemployment rate consistent with stable inflation, December 2026 projections (unchanged from September). Compare the CBO's estimate under companion series.",
     "source": {"label": "FOMC Summary of Economic Projections", "url": "https://www.federalreserve.gov/monetarypolicy/fomcprojtabl20261209.htm"}},
    {"id": "cbo_debt_2056", "type": "line", "group": "Reference lines", "label": "CBO projection for 2056 (175%)",
     "value": 175, "applies_to": ["debt"], "as_of": "March 2026",
     "note": "Where the Congressional Budget Office projects debt held by the public under current law. A projection, revised each year; the 2025 record was 99%.",
     "source": {"label": "CBO, The Long-Term Budget Outlook: 2026 to 2056", "url": "https://www.cbo.gov/publication/62044"}},
    {"id": "debt_ww2_peak", "type": "line", "group": "Reference lines", "label": "1946 peak (106%)",
     "value": 106, "applies_to": ["debt"],
     "note": "Debt held by the public at the end of World War II, the previous record, as a share of GDP. The chart's own series starts in 1970.",
     "source": {"label": "OMB Historical Tables, Table 7.1", "url": "https://www.whitehouse.gov/omb/information-resources/budget/historical-tables/"}},
    {"id": "sahm_threshold", "type": "line", "group": "Reference lines", "label": "Sahm rule threshold (0.5)",
     "value": 0.5, "applies_to": ["unemployment"], "requires": "sahm",
     "note": "Applies to the Sahm indicator, not the unemployment rate itself. Shown only when that companion is on."},
    # Breakeven job growth (Nov 22): a dated band of published estimates on the payrolls chart, one segment a period,
    # each spanning the lowest and highest estimate cited for it. Thousands of jobs a month, the tile's own unit. Only
    # in the tile's own form. Update when the cited estimates are revised or a new period's estimates appear.
    {"id": "breakeven_jobs", "type": "band", "group": "Reference lines",
     "label": "Breakeven job growth, range of three Federal Reserve estimates",
     "applies_to": ["payrolls"], "as_of": "November 2026",
     "alt": "about 155,000 to 250,000 a month in 2023–24, about zero to 85,000 in 2025, and near zero to 87,000 projected for 2026",
     "segments": [
         {"start": "2023-01-01", "end": "2024-12-31", "low": 155, "high": 250,
          "text": "2023–24: about 155,000 to 250,000 a month"},
         {"start": "2025-01-01", "end": "2025-12-31", "low": 0, "high": 85,
          "text": "2025: about zero to 85,000 a month"},
         {"start": "2026-01-01", "end": "2026-12-31", "low": 0, "high": 87,
          "text": "2026, projected in early 2026: near zero to 87,000 a month"},
     ],
     "note": "Breakeven is the number of jobs the economy needs to add each month to keep the unemployment rate steady as the number of people working or looking for work changes. Economists estimate it differently, largely because immigration is hard to measure and because they treat trends in who is working or looking for work differently. The band runs from the lowest to the highest of three Federal Reserve estimates for each period: for 2023–24, about 155,000 (Federal Reserve Board economists, the two-year average) to 250,000 (Dallas Fed, its 2023 peak); for 2025, about zero (Dallas Fed, late 2025) to 85,000 (Federal Reserve Board economists); for 2026, projections made early in the year, near zero (Federal Reserve Board economists, under low immigration) to 87,000 (St. Louis Fed, using CBO's immigration projection). Other published estimates fall outside the band; some put 2026 slightly below zero. Estimates, not targets: monthly job counts swing widely and are revised, so one month above or below the band says little.",
     "sources": [
         {"label": "Federal Reserve Board", "url": "https://www.federalreserve.gov/econres/notes/feds-notes/labor-force-growth-breakeven-employment-and-potential-gdp-growth-20260402.html"},
         {"label": "Dallas Fed", "url": "https://www.dallasfed.org/research/economics/2026/0331"},
         {"label": "St. Louis Fed", "url": "https://www.stlouisfed.org/on-the-economy/2026/mar/breakeven-employment-growth-estimate-range-widens-2026"},
     ]},
    {"id": "baseline", "type": "stat", "stat": "baseline_2015_19", "group": "Reference lines", "label": "2015–19 average",
     "applies_to": "all", "note": "The last five full years before the pandemic. A stand-in for recent normal, not a target."},
    {"id": "median", "type": "stat", "stat": "median", "group": "Reference lines", "label": "Median since records began",
     "applies_to": "all", "note": "Half of all readings are above this line, half below."},
    # ---- Eras ----------------------------------------------------------------
    {"id": "president", "type": "era", "group": "Eras", "lane": "Presidency", "label": "Party of the president",
     "applies_to": "all", "political": True, "segments": segments(presidents),
     "source": {"label": "The White House", "url": "https://www.whitehouse.gov/about-the-white-house/presidents/"}},
    {"id": "senate", "type": "era", "group": "Eras", "lane": "Senate", "label": "Senate majority",
     "applies_to": "all", "political": True, "note": "The Senate changed hands three times within the 2001–03 Congress; see the lane.",
     "segments": segments(senate),
     "source": {"label": "U.S. Senate, Party Division", "url": "https://www.senate.gov/history/partydiv.htm"}},
    {"id": "house", "type": "era", "group": "Eras", "lane": "House", "label": "House majority",
     "applies_to": "all", "political": True, "segments": segments(house),
     "source": {"label": "U.S. House, Party Divisions", "url": "https://history.house.gov/Institution/Party-Divisions/Party-Divisions/"}},
    {"id": "unified", "type": "era", "group": "Eras", "lane": "Government", "label": "Unified or divided government",
     "applies_to": "all", "political": True, "derived_from": ["president", "senate", "house"],
     "note": "Unified means one party holds the presidency and both chambers."},
    {"id": "fed_chair", "type": "era", "group": "Eras", "lane": "Fed chair", "label": "Federal Reserve chair",
     "applies_to": "all", "note": "Monetary policy is set by a 12-member committee, not the chair alone, and its effects take a year or more to show.",
     "segments": fed_chair_segments,
     "source": {"label": "Federal Reserve Board", "url": "https://www.federalreserve.gov/aboutthefed/bios/board/boardmembership.htm"}},
    {"id": "fed_balance_sheet", "type": "era", "group": "Eras", "lane": "Fed balance sheet", "label": "Fed bond-buying (QE) and runoff",
     "applies_to": ["fed_funds", "ten_year", "mortgage", "cpi", "core_cpi"],
     "note": "Periods when the Fed was expanding its holdings of Treasuries and mortgage bonds (QE) or letting them shrink. Dates are the announced start and end of net purchases or runoff. Treasury bill purchases made to keep bank reserves ample, from October 2019 and again from December 2025, are not shown: the Fed described them as technical steps with no bearing on the stance of monetary policy.",
     "segments": qe,
     "source": {"label": "Federal Reserve Board, Policy Tools", "url": "https://www.federalreserve.gov/monetarypolicy/bst.htm"}},
    {"id": "fed_cycles", "type": "era", "group": "Eras", "lane": "Fed cycle", "label": "Fed rate hikes and cuts",
     "applies_to": ["fed_funds", "ten_year", "mortgage", "cpi", "core_cpi", "housing_starts", "unemployment", "payrolls", "gdp"],
     "note": "From the first change in the Fed funds target in one direction to the last, two or more moves. Before 1988 the Fed did not announce a target and moved it in frequent small steps; those years are left blank.",
     "segments": fed_cycles,
     "source": {"label": "Federal Reserve Board, Open Market Operations", "url": "https://www.federalreserve.gov/monetarypolicy/openmarket.htm"}},
    {"id": "wars", "type": "era", "group": "Eras", "lane": "At war", "label": "U.S. at war",
     "applies_to": "all",
     "note": "Rule: wars Congress declared or authorized, from the authorization to the end of U.S. combat (solid), and campaigns against another country's forces that went on more than 60 days without an authorization (hatched): Korea, Kosovo, Libya, and Iran since February 2026. Sixty days is the limit the War Powers Resolution has set since 1973 for hostilities Congress has not approved. Not shown: shorter operations (Panama in 1989, the June 2025 strikes on Iran, the January 2026 raid in Venezuela), patrol and escort operations with periodic clashes (the 1987–88 tanker escorts in the Persian Gulf, the no-fly zones over Iraq from 1991 to 2003), and campaigns against armed groups rather than a country's forces (ISIS from 2014, the Houthis in 2024–25, the strikes on drug boats from 2025).",
     "segments": wars,
     "source": {"label": "Congressional Research Service, Declarations of War and Authorizations", "url": "https://crsreports.congress.gov/product/pdf/RL/RL31133"}},
    # ---- Events --------------------------------------------------------------
    {"id": "ev_shocks", "type": "events", "group": "Events", "label": "Shocks and crises", "applies_to": "all", "items": items(shocks)},
    {"id": "ev_fiscal", "type": "events", "group": "Events", "label": "Major tax and spending laws", "applies_to": "all", "items": items(fiscal)},
    {"id": "ev_monetary", "type": "events", "group": "Events", "label": "Fed turning points", "applies_to": ["fed_funds", "ten_year", "mortgage", "cpi", "core_cpi", "housing_starts"], "items": items(monetary)},
    {"id": "ev_trade", "type": "events", "group": "Events", "label": "Trade policy", "applies_to": "all", "items": items(trade)},
    {"id": "ev_shutdowns", "type": "events", "group": "Events", "label": "Government shutdowns (2 weeks or longer)", "applies_to": "all",
     "note": "Start dates. Shorter funding lapses, of which there have been several, are not shown.", "items": items(shutdowns)},
    {"id": "ev_min_wage", "type": "events", "group": "Events", "label": "Federal minimum wage increases", "applies_to": ["payrolls", "unemployment", "claims", "pay", "cpi", "core_cpi"],
     "note": "Effective dates of each increase in the federal minimum. Many states set higher minimums, so the federal rate has bound less and less of the workforce since the 1980s.",
     "items": [{"date": d, "label": "Minimum wage to $%.2f" % v} for d, v in min_wage],
     "source": {"label": "U.S. Department of Labor", "url": "https://www.dol.gov/agencies/whd/minimum-wage/history/chart"}},
    {"id": "ev_eggs", "type": "events", "group": "Events", "label": "Supply shocks: eggs", "applies_to": ["eggs"],
     "note": GOODS_RULE + " " + GOODS_LEFT_OUT["eggs"], "items": sourced(EGGS_SHOCKS),
     "source": {"label": "USDA Economic Research Service, Poultry & Eggs market outlook", "url": "https://www.ers.usda.gov/topics/animal-products/poultry-eggs/market-outlook"}},
    {"id": "ev_coffee", "type": "events", "group": "Events", "label": "Supply shocks: coffee", "applies_to": ["coffee"],
     "note": GOODS_RULE + " " + GOODS_LEFT_OUT["coffee"], "items": sourced(COFFEE_SHOCKS),
     "source": {"label": "USDA Foreign Agricultural Service, Coffee: World Markets and Trade", "url": "https://www.fas.usda.gov/data/coffee-world-markets-and-trade"}},
    {"id": "ev_beef", "type": "events", "group": "Events", "label": "Supply shocks: beef", "applies_to": ["ground_beef"],
     "note": GOODS_RULE + " " + GOODS_LEFT_OUT["ground_beef"], "items": sourced(BEEF_SHOCKS),
     "source": {"label": "USDA Economic Research Service, Cattle and Beef", "url": "https://www.ers.usda.gov/topics/animal-products/cattle-beef"}},
]
# An events overlay with nothing in it would show an empty toggle: leave it out until it has items.
overlays = [o for o in overlays if o["type"] != "events" or o.get("items")]

out = {
    "version": "2026-11-22",
    "maintenance": "Party lanes need a two-line edit every other January after a new Congress is seated (next: January 2027). Fed chair, FOMC estimates and events are edited as they happen.",
    "political_note": POLITICAL_NOTE,
    "group_notes": GROUP_NOTES,
    "group_note_for": GROUP_NOTE_FOR,
    "overlays": overlays,
}
path = sys.argv[1] if len(sys.argv) > 1 else "data/overlays.json"
with open(path, "w", encoding="utf-8") as f:
    json.dump(out, f, indent=1, ensure_ascii=False)
    f.write("\n")
print("wrote", path, len(overlays), "overlays")
