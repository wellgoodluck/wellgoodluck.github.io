#!/usr/bin/env python3
"""Build assets/minwage.json for /tools/minimum-wage-by-state.html. Run by hand, never by a workflow.

    python3 tools/make_minwage.py                       (reuses the incomes already in assets/minwage.json)
    python3 tools/make_minwage.py --income a.csv b.csv  (new FRED downloads, see below)

What is typed in here and what is read:

  RATES      Each state's own minimum wage, dollars an hour, as "year:rate" change points (a rate holds until
             the next change). The year is January 1 of that year. Typed in, because no single public series is
             reliable enough to fetch (checked Dec 25, 2026):
               - Base: the Labor Department's "Changes in Basic Minimum Wages in Non-Farm Employment Under State
                 Law" (selected years 1968-1998, yearly from 2000), as carried by FRED (STTMINWG<state>). Where
                 that table gives a range, the highest figure. For 1968-2016 a state that raised its rate in
                 mid-year may show the new rate a year early: the table is not consistently dated.
               - Re-dated to January 1 from the states' own schedules: Oregon 2017 on (standard rate; BOLI
                 schedule), District of Columbia 2017 on (DOES notices, Attorney General table), Nevada 2020-24
                 (higher tier; Labor Commissioner bulletins), Alaska 2026 on (Labor Department release 25-11),
                 Florida 2021 ($8.65 until Sept 30, 2021).
               - California 2020-22: the rate for employers of 26 or more ($13, $14, $15; DIR), as in the
                 years around them. Connecticut 2019-22 re-dated to January 1 from the governor's releases
                 ($10.10, $11, $12, $13).
               - Re-dated to January 1 from the statutes' schedules as recalled by two independent passes,
                 NOT yet confirmed at a state page (do so at the next January upkeep): Maryland 2017-18
                 ($8.75, $9.25), Delaware 2019 ($8.75), Illinois 2020 ($9.25), New Jersey 2019 ($8.85),
                 Michigan 2019 ($9.25), Virginia 2021 ($7.25), Hawaii 2022 ($10.10).
               - New York from 2024: the rate for the rest of the state, not New York City, Long Island and
                 Westchester (ny.gov schedule). Oregon: the standard rate, not Portland or rural counties.
               - Georgia and Wyoming: $5.15 of their own since 2002 (FRED shows $7.25 from 2019, which is wrong).
               - Minnesota 2006-2013: $6.15, the large-employer rate.
               - 2027: the states' announced January 1, 2027 rates (16 states change that day; New York's does
                 not: governor.ny.gov/new-york-state-minimum-wage-2027).
             Alabama, Louisiana, Mississippi, South Carolina and Tennessee have no minimum wage law.
  FEDERAL    The federal minimum the same way (the Labor Department table's yearly figure; its 1968 column
             is as of February, when $1.60 took effect), with the years the table skips filled in from the
             federal record: $2.10 on January 1, 1975 and $2.65 on January 1, 1978. A state above the federal
             rate in a skipped year (1969, 1971, 1973-75, 1977-78, 1982-87, 1989-90, 1993, 1995, 1999) shows
             its last listed rate.
             Watch: New York's governor has proposed raising its rates on March 1, 2027 ($16.55 rest of state)
             if the Legislature approves; that would show from the January 2028 update.
  ALSO       A state's other general rates, for its sentence.
  incomes    Median household income by state, current dollars (Census Bureau via FRED, MEHOINUS<ST>A646N, and
             MEHOINUSA646N for the country), 1984 on. fredgraph.csv serves at most 12 series a request and
             fred.stlouisfed.org is blocked from the workspace: fetch through the built-in browser, ten ids a
             file, and pass the files with --income. Without --income the incomes in the existing output are kept.
             (First run, Dec 25, 2026: 1984-2024 were keyed in rounded to the nearest $100, which the chart cannot
             show; 2025, the year the sentences and the map quote, is exact. The next --income run replaces all.)
  price levels, state names   assets/states.json (BEA regional price parities; tools/make_states.py).
  poverty thresholds          POVERTY_THRESHOLDS in fetch_fred.py (Census Bureau).
  today's dollars             the CPI the site already uses: data/companions.json min_wage_real over
                              data/series.json min_wage gives the factor for each January; the latest year is
                              taken at face value.

Yearly upkeep, early January: add the new year's change points to RATES (the Labor Department's State Minimum
Wage Laws page lists current rates; states that raise in mid-year take their January 1 rate), bump YEAR, rerun,
ship assets/minwage.json. September: new incomes (--income) after the Census release; the poverty line follows
fetch_fred.py.
"""
import ast, csv, json, os, re, sys, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "minwage.json")
Y0, YEAR = 1968, 2027

FEDERAL = "1968:1.60 1975:2.10 1976:2.30 1978:2.65 1979:2.90 1980:3.10 1981:3.35 1991:3.80 1992:4.25 1997:4.75 1998:5.15 2008:5.85 2009:6.55 2010:7.25"

RATES = {
    "AK": "1968:2.10 1976:2.80 1979:3.40 1980:3.60 1981:3.85 1991:4.30 1992:4.75 1997:5.25 1998:5.65 2003:7.15 2010:7.75 2015:8.75 2016:9.75 2017:9.80 2018:9.84 2019:9.89 2020:10.19 2021:10.34 2023:10.85 2024:11.73 2025:11.91 2026:13.00 2027:14.00",
    "AR": "1970:1.10 1972:1.20 1976:1.90 1979:2.30 1980:2.55 1981:2.70 1988:3.25 1991:3.35 1992:3.65 1994:4.25 1998:5.15 2007:6.25 2015:7.50 2016:8.00 2017:8.50 2019:9.25 2020:10.00 2021:11.00",
    "AZ": "2007:6.75 2008:6.90 2009:7.25 2011:7.35 2012:7.65 2013:7.80 2014:7.90 2015:8.05 2017:10.00 2018:10.50 2019:11.00 2020:12.00 2021:12.15 2022:12.80 2023:13.85 2024:14.35 2025:14.70 2026:15.15 2027:15.65",
    "CA": "1968:1.65 1976:2.00 1979:2.90 1981:3.35 1991:4.25 1997:4.75 1998:5.15 2000:5.75 2001:6.25 2002:6.75 2007:7.50 2008:8.00 2014:9.00 2016:10.00 2017:10.50 2018:11.00 2019:12.00 2020:13.00 2021:14.00 2022:15.00 2023:15.50 2024:16.00 2025:16.50 2026:16.90 2027:17.40",
    "CO": "1968:1.25 1979:1.90 1988:3.00 1997:4.75 1998:5.15 2007:6.85 2008:7.02 2009:7.28 2010:7.24 2011:7.36 2012:7.64 2013:7.78 2014:8.00 2015:8.23 2016:8.31 2017:9.30 2018:10.20 2019:11.10 2020:12.00 2021:12.32 2022:12.56 2023:13.65 2024:14.42 2025:14.81 2026:15.16 2027:15.71",
    "CT": "1968:1.40 1970:1.60 1972:1.85 1976:2.31 1979:2.91 1980:3.12 1981:3.37 1988:3.75 1991:4.25 1992:4.27 1997:4.77 1998:5.18 2000:6.15 2001:6.40 2002:6.70 2003:6.90 2004:7.10 2006:7.40 2007:7.65 2009:8.00 2010:8.25 2014:8.70 2015:9.15 2016:9.60 2017:10.10 2020:11.00 2021:12.00 2022:13.00 2023:14.00 2024:15.69 2025:16.35 2026:16.94 2027:17.48",
    "DC": "1968:1.40 1970:2.00 1972:2.25 1976:2.75 1979:3.00 1980:3.50 1981:3.75 1988:4.85 1992:5.45 1994:4.25 1996:5.25 1997:5.75 1998:6.15 2005:6.60 2006:7.00 2009:7.55 2010:8.25 2014:9.50 2015:10.50 2016:11.50 2018:12.50 2019:13.25 2020:14.00 2021:15.00 2022:15.20 2023:16.10 2024:17.00 2025:17.50 2026:17.95 2027:18.40",
    "DE": "1968:1.25 1972:1.60 1976:2.00 1988:3.35 1991:3.80 1992:4.25 1996:4.65 1997:5.00 1998:5.15 2000:5.65 2001:6.15 2007:6.65 2008:7.15 2010:7.25 2014:7.75 2015:8.25 2019:8.75 2020:9.25 2022:10.50 2023:11.75 2024:13.25 2025:15.00",
    "FL": "2006:6.40 2007:6.67 2008:6.79 2009:7.21 2010:7.25 2012:7.67 2013:7.79 2014:7.93 2015:8.05 2017:8.10 2018:8.25 2019:8.46 2020:8.56 2021:8.65 2022:10.00 2023:11.00 2024:12.00 2025:13.00 2026:14.00 2027:15.00",
    "GA": "1972:1.25 1979:1.23 1980:1.25 1988:3.25 2002:5.15",
    "HI": "1968:1.25 1970:1.60 1976:2.40 1979:2.65 1980:2.90 1981:3.10 1988:3.85 1994:5.25 2002:5.75 2003:6.25 2006:6.75 2007:7.25 2015:7.75 2016:8.50 2017:9.25 2018:10.10 2023:12.00 2024:14.00 2026:16.00",
    "IA": "1991:4.25 1992:4.65 1997:4.75 1998:5.15 2008:7.25",
    "ID": "1968:1.15 1970:1.25 1972:1.40 1976:1.60 1979:2.30 1991:3.80 1992:4.25 1998:5.15 2008:5.85 2009:6.55 2010:7.25",
    "IL": "1972:1.40 1976:2.10 1979:2.30 1991:3.80 1992:4.25 1997:4.75 1998:5.15 2004:5.50 2005:6.50 2008:7.50 2009:7.75 2010:8.00 2011:8.25 2020:9.25 2021:11.00 2022:12.00 2023:13.00 2024:14.00 2025:15.00",
    "IN": "1968:1.15 1970:1.25 1979:2.00 1991:3.35 2000:5.15 2008:5.85 2009:6.55 2010:7.25",
    "KS": "1979:1.60 1991:2.65 2010:7.25",
    "KY": "1968:0.75 1976:1.60 1979:2.00 1980:2.15 1988:3.35 1991:3.80 1992:4.25 2000:5.15 2008:5.85 2009:6.55 2010:7.25",
    "MA": "1968:1.60 1972:1.75 1976:2.10 1979:2.90 1980:3.10 1981:3.35 1988:3.65 1991:3.75 1992:4.25 1996:4.75 1997:5.25 2000:6.00 2001:6.75 2007:7.50 2008:8.00 2015:9.00 2016:10.00 2017:11.00 2019:12.00 2020:12.75 2021:13.50 2022:14.25 2023:15.00",
    "MD": "1968:1.15 1970:1.30 1972:1.60 1976:2.30 1979:2.90 1980:3.10 1981:3.35 1991:3.80 1992:4.25 1997:4.75 1998:5.15 2007:6.15 2009:6.55 2010:7.25 2015:8.25 2016:8.75 2018:9.25 2019:10.10 2020:11.00 2021:11.75 2022:12.50 2023:13.25 2024:15.00",
    "ME": "1968:1.40 1970:1.60 1972:1.80 1976:2.30 1979:2.90 1980:3.10 1981:3.35 1988:3.65 1991:3.85 1992:4.25 1997:4.75 1998:5.15 2002:5.75 2003:6.25 2005:6.35 2006:6.50 2007:6.75 2008:7.00 2009:7.25 2010:7.50 2017:9.00 2018:10.00 2019:11.00 2020:12.00 2021:12.15 2022:12.75 2023:13.80 2024:14.15 2025:14.65 2026:15.10 2027:15.70",
    "MI": "1968:1.25 1972:1.60 1976:2.20 1979:2.90 1980:3.10 1981:3.35 1998:5.15 2007:6.95 2008:7.15 2009:7.40 2014:8.15 2016:8.50 2017:8.90 2018:9.25 2020:9.65 2022:9.87 2023:10.10 2024:10.33 2025:10.56 2026:13.73 2027:15.00",
    "MN": "1968:1.15 1972:1.60 1976:1.80 1979:2.30 1980:2.90 1981:3.10 1988:3.55 1991:4.25 1998:5.15 2006:6.15 2014:8.00 2015:9.00 2016:9.50 2018:9.65 2019:9.86 2020:10.00 2021:10.08 2022:10.33 2023:10.59 2024:10.85 2025:11.13 2026:11.41 2027:11.87",
    "MO": "1991:3.80 1992:4.25 1997:4.75 1998:5.15 2007:6.50 2008:6.65 2009:7.05 2010:7.25 2013:7.35 2014:7.50 2015:7.65 2017:7.70 2018:7.85 2019:8.60 2020:9.45 2021:10.30 2022:11.15 2023:12.00 2024:12.30 2025:13.75 2026:15.00",
    "MT": "1972:1.60 1976:1.80 1979:2.00 1988:3.35 1991:3.80 1992:4.25 1997:4.75 1998:5.15 2007:6.15 2008:6.25 2009:6.90 2010:7.25 2011:7.35 2012:7.65 2013:7.80 2014:7.90 2015:8.05 2017:8.15 2018:8.30 2019:8.50 2020:8.65 2021:8.75 2022:9.20 2023:9.95 2024:10.30 2025:10.55 2026:10.85 2027:11.20",
    "NC": "1968:1.00 1970:1.25 1972:1.45 1976:2.00 1979:2.50 1980:2.75 1981:2.90 1988:3.35 1992:3.80 1994:4.25 1998:5.15 2007:6.15 2009:6.55 2010:7.25",
    "ND": "1968:1.25 1970:1.45 1976:2.30 1980:3.10 1991:3.40 1992:4.25 1997:4.75 1998:5.15 2008:5.85 2009:6.55 2010:7.25",
    "NE": "1968:1.00 1976:1.60 1988:3.35 1992:4.25 1998:5.15 2008:5.85 2009:6.55 2010:7.25 2015:8.00 2016:9.00 2023:10.50 2024:12.00 2025:13.50 2026:15.00 2027:15.26",
    "NH": "1968:1.40 1970:1.60 1976:2.30 1979:2.90 1980:3.10 1981:3.35 1988:3.55 1991:3.85 1992:4.25 1997:4.75 1998:5.15 2008:6.50 2009:7.25",
    "NJ": "1968:1.40 1970:1.50 1976:2.20 1979:2.50 1980:3.10 1981:3.35 1991:3.80 1992:4.25 1994:5.05 2000:5.15 2006:6.15 2007:7.15 2010:7.25 2014:8.25 2015:8.38 2017:8.44 2018:8.60 2019:8.85 2020:11.00 2021:12.00 2022:13.00 2023:14.13 2024:15.13 2025:15.49 2026:15.92 2027:16.48",
    "NM": "1968:1.40 1970:1.60 1976:2.00 1979:2.30 1980:2.65 1981:2.90 1988:3.35 1994:4.25 2004:5.15 2008:6.50 2009:7.50 2020:9.00 2021:10.50 2022:11.50 2023:12.00",
    "NV": "1968:1.25 1970:1.30 1972:1.60 1976:2.30 1979:2.75 1988:3.35 1991:3.80 1992:4.25 1997:4.75 1998:5.15 2007:6.15 2008:6.33 2009:6.85 2010:7.55 2011:8.25 2021:9.00 2022:9.75 2023:10.50 2024:11.25 2025:12.00",
    "NY": "1968:1.60 1972:1.85 1976:2.30 1979:2.90 1980:3.10 1981:3.35 1991:3.80 1992:4.25 2001:5.15 2005:6.00 2006:6.75 2007:7.15 2010:7.25 2014:8.00 2015:8.75 2016:9.00 2017:9.70 2018:10.40 2019:11.10 2020:11.80 2021:12.50 2022:13.20 2023:14.20 2024:15.00 2025:15.50 2026:16.00",
    "OH": "1968:1.25 1976:1.60 1979:2.30 1991:3.80 1992:4.25 2007:6.85 2008:7.00 2009:7.30 2011:7.40 2012:7.70 2013:7.85 2014:7.95 2015:8.10 2017:8.15 2018:8.30 2019:8.55 2020:8.70 2021:8.80 2022:9.30 2023:10.10 2024:10.45 2025:10.70 2026:11.00 2027:11.40",
    "OK": "1968:1.00 1972:1.40 1976:1.80 1979:2.00 1981:3.10 1988:3.35 1991:3.80 1992:4.25 1997:4.75 1998:5.15 2008:5.85 2009:6.55 2010:7.25",
    "OR": "1968:1.25 1976:2.30 1980:2.90 1981:3.10 1988:3.35 1991:4.75 1997:5.50 1998:6.00 2000:6.50 2003:6.90 2004:7.05 2005:7.25 2006:7.50 2007:7.80 2008:7.95 2009:8.40 2011:8.50 2012:8.80 2013:8.95 2014:9.10 2015:9.25 2016:9.75 2018:10.25 2019:10.75 2020:11.25 2021:12.00 2022:12.75 2023:13.50 2024:14.20 2025:14.70 2026:15.05 2027:15.55",
    "PA": "1968:1.15 1970:1.30 1972:1.60 1976:2.20 1979:2.90 1980:3.10 1981:3.35 1991:3.80 1992:4.25 1997:4.75 1998:5.15 2007:6.25 2008:7.15 2010:7.25",
    "RI": "1968:1.40 1970:1.60 1976:2.30 1980:2.65 1981:2.90 1988:3.65 1991:4.25 1992:4.45 1997:5.15 2000:5.65 2001:6.15 2004:6.75 2007:7.40 2013:7.75 2014:8.00 2015:9.00 2016:9.60 2018:10.10 2019:10.50 2021:11.50 2022:12.25 2023:13.00 2024:14.00 2025:15.00 2026:16.00 2027:17.00",
    "SD": "1970:1.00 1976:2.00 1979:2.30 1988:2.80 1991:3.80 1992:4.25 1998:5.15 2008:5.85 2009:6.55 2010:7.25 2015:8.50 2016:8.55 2017:8.65 2018:8.85 2019:9.10 2020:9.30 2021:9.45 2022:9.95 2023:10.80 2024:11.20 2025:11.50 2026:11.85 2027:12.30",
    "TX": "1972:1.40 1988:3.35 2002:5.15 2008:5.85 2009:6.55 2010:7.25",
    "UT": "1968:1.15 1972:1.35 1976:1.70 1979:2.45 1980:2.60 1981:2.75 1991:3.80 1992:4.25 1997:4.75 1998:5.15 2008:5.85 2009:6.55 2010:7.25",
    "VA": "1976:2.00 1979:2.35 1981:2.65 1992:3.65 1994:4.25 1997:4.75 1998:5.15 2008:5.85 2009:6.55 2010:7.25 2022:11.00 2023:12.00 2025:12.41 2026:12.77 2027:13.75",
    "VT": "1968:1.40 1970:1.60 1976:2.30 1979:2.90 1980:3.10 1981:3.35 1988:3.55 1991:3.85 1992:4.25 1996:4.75 1997:5.00 1998:5.25 2000:5.75 2001:6.25 2004:6.75 2005:7.00 2006:7.25 2007:7.53 2008:7.68 2009:8.06 2011:8.15 2012:8.46 2013:8.60 2014:8.73 2015:9.15 2016:9.60 2017:10.00 2018:10.50 2019:10.78 2020:10.96 2021:11.75 2022:12.55 2023:13.18 2024:13.67 2025:14.01 2026:14.42 2027:14.91",
    "WA": "1968:1.60 1976:2.30 1991:4.25 1996:4.90 2000:6.50 2001:6.72 2002:6.90 2003:7.01 2004:7.16 2005:7.35 2006:7.63 2007:7.93 2008:8.07 2009:8.55 2011:8.67 2012:9.04 2013:9.19 2014:9.32 2015:9.47 2017:11.00 2018:11.50 2019:12.00 2020:13.50 2021:13.69 2022:14.49 2023:15.74 2024:16.28 2025:16.66 2026:17.13 2027:17.73",
    "WI": "1968:1.25 1970:1.30 1972:1.45 1976:2.10 1979:2.80 1980:3.00 1981:3.25 1988:3.35 1991:3.80 1994:4.25 1997:4.75 1998:5.15 2006:5.70 2007:6.50 2010:7.25",
    "WV": "1968:1.00 1972:1.20 1976:2.00 1979:2.20 1981:2.75 1988:3.35 1992:3.80 1994:4.25 1998:4.75 2000:5.15 2007:5.85 2008:6.55 2009:7.25 2015:8.00 2016:8.75",
    "WY": "1968:1.20 1970:1.30 1972:1.50 1976:1.60 2002:5.15",
}
NO_LAW = ["AL", "LA", "MS", "SC", "TN"]

ALSO = {
    "NY": "New York City, Long Island and Westchester County have a higher minimum, $17.00.",
    "OR": "The Portland area has a higher minimum, $16.80, and rural counties a lower one, $14.55.",
}

MONTHS = "January February March April May June July August September October November December".split()


def expand(spec, first=Y0, last=YEAR):
    pts = dict((int(p.split(":")[0]), float(p.split(":")[1])) for p in spec.split())
    out, cur = [], None
    for y in range(first, last + 1):
        cur = pts.get(y, cur)
        out.append(cur)
    return out


def find(o, key):
    if isinstance(o, dict):
        if o.get("id") == key:
            return o
        for v in o.values():
            r = find(v, key)
            if r:
                return r
    elif isinstance(o, list):
        for v in o:
            r = find(v, key)
            if r:
                return r
    return None


def obs(o):
    return dict((d, v) for d, v in (o.get("observations") or o.get("obs") or o.get("data")))


def deflators():
    """Factor that turns each January's dollars into the latest month's dollars; 1 for YEAR."""
    s = json.load(open(os.path.join(ROOT, "data", "series.json")))
    c = json.load(open(os.path.join(ROOT, "data", "companions.json")))
    nom, real = obs(find(s, "min_wage")), obs(find(c, "min_wage_real"))
    latest = max(real)
    out = []
    for y in range(Y0, YEAR + 1):
        d = "%d-01-01" % y
        out.append(round(real[d] / nom[d], 4) if d in real and d <= latest else 1.0)
    return out, MONTHS[int(latest[5:7]) - 1] + " " + latest[:4]


def poverty():
    src = open(os.path.join(ROOT, "fetch_fred.py"), encoding="utf-8").read()
    m = re.search(r"^POVERTY_THRESHOLDS\s*=\s*(\{.*?^\})", src, re.S | re.M)
    t = ast.literal_eval(m.group(1))
    y = max(t)
    return {"year": y, "p1": t[y][0], "p2": t[y][1], "p4": t[y][3]}


def incomes(files, old):
    if not files:
        if not old:
            sys.exit("No incomes: pass --income files the first time.")
        return old["inc_y0"], old["us_inc"], dict((k, v["i"]) for k, v in old["states"].items())
    rows = {}
    for f in files:
        with open(f, newline="") as fh:
            r = list(csv.reader(fh))
        for c in range(1, len(r[0])):
            sid = r[0][c].strip()
            ab = "US" if sid == "MEHOINUSA646N" else sid[len("MEHOINUS"):len("MEHOINUS") + 2]
            rows[ab] = dict((int(x[0][:4]), int(round(float(x[c])))) for x in r[1:] if x[c] not in ("", "."))
    y0 = min(rows["US"]); yn = max(rows["US"])
    ser = lambda ab: [rows[ab].get(y) for y in range(y0, yn + 1)]
    return y0, ser("US"), dict((ab, ser(ab)) for ab in rows if ab != "US")


def main():
    files = sys.argv[sys.argv.index("--income") + 1:] if "--income" in sys.argv else []
    old = json.load(open(OUT)) if os.path.exists(OUT) else None
    st = json.load(open(os.path.join(ROOT, "assets", "states.json")))
    fed = expand(FEDERAL)
    defl, dollars = deflators()
    inc_y0, us_inc, inc = incomes(files, old)
    states = {}
    for ab, info in sorted(st["states"].items()):
        if ab in NO_LAW:
            own = None
        else:
            own = expand(RATES[ab])
        eff = [max(fed[i], own[i] or 0) if own else fed[i] for i in range(len(fed))]
        row = {"name": info["name"], "e": eff, "r": st["col"]["states"][ab][0], "i": inc[ab]}
        if own is None:
            row["law"] = 0
        elif own[-1] < fed[-1]:
            row["own"] = own[-1]
        if ab in ALSO:
            row["also"] = ALSO[ab]
        states[ab] = row
    missing = [ab for ab in RATES if ab not in states] + [ab for ab in states if ab not in RATES and ab not in NO_LAW]
    if missing:
        sys.exit("States out of step with assets/states.json: %s" % missing)
    out = {"generated": datetime.date.today().isoformat(), "year": YEAR, "y0": Y0, "dollars": dollars,
           "fed": fed, "defl": defl, "pov": poverty(), "rpp_year": st["col"]["year"],
           "inc_y0": inc_y0, "us_inc": us_inc, "states": states,
           "note": "Minimum wage on January 1 of each year, dollars an hour: the higher of the state's own rate and the federal one (e). Sources and caveats in tools/make_minwage.py."}
    with open(OUT, "w") as f:
        json.dump(out, f, separators=(",", ":"))
    top = sorted(((v["e"][-1], k) for k, v in states.items()), reverse=True)[:5]
    print("wrote", os.path.relpath(OUT, ROOT), os.path.getsize(OUT), "bytes;", YEAR, "top:", top,
          "; at federal:", sum(1 for v in states.values() if v["e"][-1] == fed[-1]), "; dollars:", dollars,
          "; income", inc_y0, "to", inc_y0 + len(us_inc) - 1, "; poverty", out["pov"])


if __name__ == "__main__":
    main()
