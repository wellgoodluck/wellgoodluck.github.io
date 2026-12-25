#!/usr/bin/env python3
"""
Fetch the Economy in Context indicator set from FRED and write data/series.json
(the tiles) and data/companions.json (overlay series for the detail page).

Standard library only. Needs FRED_API_KEY in the environment.
Usage:  python3 fetch_fred.py [output-path]      (default: data/series.json)

Data: FRED, Federal Reserve Bank of St. Louis (https://fred.stlouisfed.org).
Every value is the current vintage as published by the source agency; past
months are revised, so figures here can differ from first-print headlines.
"""

import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone
from statistics import mean

API = os.environ.get("FRED_API_BASE", "https://api.stlouisfed.org/fred").rstrip("/")
API_KEY = os.environ.get("FRED_API_KEY", "").strip()

# ---------------------------------------------------------------------------
# The indicator set. Order here is the order on the page.
#
#   series   FRED series id for the history (with any FRED-side transform)
#   params   extra query params: units (chg, pc1), frequency, aggregation_method
#   freq     observation spacing of the *fetched* history: m / q / w / d
#   latest   optional second series used only for the headline value, when the
#            history series lags (e.g. monthly average vs. daily close)
#   display  how the page formats values: scale divides the raw value, then
#            decimals/prefix/suffix apply; signed adds a leading + on positives;
#            clip [lo, hi] (raw units) keeps one freak reading from flattening the
#            chart — clipped points are marked and labeled, never hidden;
#            adjust "cpi" (prices of things) bases the typical range and the
#            "higher than" sentence on the inflation-adjusted history, in dollars
#            of the latest reading's month, because a raw price only trends up.
#            The headline, comparisons and chart stay as charged.
#            year "calendar": a yearly (freq a) tile whose years are calendar
#            years, labeled "2025"; without it yearly readings read "FY 2025".
#            wide True: when the tile's section has an odd number of tiles, this
#            tile spans both columns at the top of the section on desktop
#            (index.html). Ignored when the count is even. An odd section with
#            no flag widens its last tile.
#   added    YYYY-MM-DD the tile first went live; revised: the date its definition last changed (not a data
#            refresh). The pages show a "New" or "Revised" label for 14 days after it (Nov 8; index.html freshLabel).
#   agency   who publishes the data, short form, from the series' Source on FRED; the
#            charts' credit line reads "Data: <agency> via FRED · economyincontext.org"
# ---------------------------------------------------------------------------
TILES = [
    # ---- Jobs -------------------------------------------------------------
    {
        "id": "payrolls",
        "agency": "BLS",
        "section": "Jobs",
        "title": "Jobs added",
        "subtitle": "Nonfarm payrolls, change from the month before",
        "series": "PAYEMS",
        "params": {"units": "chg", "observation_start": "1939-02-01"},
        "freq": "m",
        "display": {"scale": 1, "decimals": 0, "suffix": "K", "signed": True,
                    "unit": "thousands of jobs", "clip": [-1500, 1500], "wide": True},
        "note": "Seasonally adjusted. The first two prints for any month are revised.",
    },
    {
        "id": "unemployment",
        "agency": "BLS",
        "section": "Jobs",
        "title": "Unemployment rate",
        "subtitle": "Share of the labor force looking for work",
        "series": "UNRATE",
        "params": {"observation_start": "1948-01-01"},
        "freq": "m",
        "display": {"scale": 1, "decimals": 1, "suffix": "%", "signed": False,
                    "unit": "percent"},
        "note": "Seasonally adjusted, from the monthly household survey.",
    },
    {
        # A computed tile (Nov 3): job openings divided by the number of unemployed, same month. Computed tiles
        # are built before the companions are fetched, so the "series_ratio" op fetches its two inputs itself.
        "id": "openings_ratio",
        "added": "2026-11-03",
        "agency": "BLS",
        "section": "Jobs",
        "title": "Openings per job seeker",
        "subtitle": "Unfilled jobs for each person looking for work, monthly",
        "series": "JTSJOL",
        "params": {},
        "freq": "m",
        "computed": {"op": "series_ratio", "a": "JTSJOL", "b": "UNEMPLOY", "start": "2000-12-01"},
        "display": {"scale": 1, "decimals": 2, "suffix": "", "signed": False,
                    "unit": "job openings per unemployed person"},
        "note": "Job openings from the Bureau of Labor Statistics' survey of employers (JOLTS, JTSJOL), divided by the number of unemployed people from its household survey (UNEMPLOY), for the same month; both seasonally adjusted. Openings are counted since December 2000 and come out about a month after the unemployment figures, so the latest month here trails the jobs report. A reading of 1.0 means one open job for every person looking. The hires, quits and layoffs rates are on the chart page.",
    },
    {
        "id": "claims",
        "agency": "Labor Department",
        "section": "Jobs",
        "title": "New jobless claims",
        "subtitle": "First-time unemployment filings, 4-week average",
        "series": "IC4WSA",
        "params": {"observation_start": "1967-01-01"},
        "freq": "w",
        "display": {"scale": 1000, "decimals": 0, "suffix": "K", "signed": False,
                    "unit": "claims per week", "clip": [0, 700000]},
        "note": "Seasonally adjusted. Weekly, so it moves before the monthly jobs numbers do.",
    },
    {
        "id": "pay",
        "agency": "BLS",
        "section": "Jobs",
        "title": "Hourly pay",
        "subtitle": "Average hourly earnings, change from a year ago",
        "series": "AHETPI",
        "params": {"units": "pc1", "observation_start": "1965-01-01"},
        "freq": "m",
        "display": {"scale": 1, "decimals": 1, "suffix": "%", "signed": False,
                    "unit": "percent, year over year"},
        "note": "Production and nonsupervisory workers, about four-fifths of private employment; seasonally adjusted. An average, so it jumps when low-paid jobs disappear, as in 2020.",
    },
    {
        "id": "health_jobs",
        "added": "2026-11-02",
        "agency": "BLS",
        "section": "Jobs",
        "title": "Health care jobs",
        "subtitle": "Jobs added in health care over the past 12 months",
        "series": "CES6562000101",
        "params": {"units": "ch1", "observation_start": "1990-01-01"},
        "freq": "m",
        "display": {"scale": 1, "decimals": 0, "suffix": "K", "signed": True,
                    "unit": "thousands of jobs, change from a year earlier", "clip": [-600, 800]},
        "note": "Hospitals, doctors' and dentists' offices, outpatient centers, home health care, and nursing and residential care; seasonally adjusted. Social assistance, such as child care, is not included. Revised with the rest of the payroll numbers.",
    },
    {
        "id": "newspaper_jobs",
        "added": "2026-11-04",
        "agency": "BLS",
        "section": "Jobs",
        "title": "Newspaper jobs",
        "subtitle": "People employed by newspaper publishers, yearly",
        "series": "IPUJN511110W200000000",
        "params": {"observation_start": "1987-01-01"},
        "freq": "a",
        "display": {"scale": 1, "decimals": 0, "suffix": "K", "signed": False,
                    "unit": "thousands of jobs", "year": "calendar"},
        "note": "Everyone working for newspaper publishers, from reporters to printing, ad sales and delivery, including the self-employed; a person with jobs at two papers counts twice. Online-only outlets were counted in a separate industry until the 2022 industry codes grouped them with publishers of the same kind. From the BLS productivity program; each year posts the following spring. Magazine and broadcasting jobs are on the chart page.",
    },
    # ---- Jobs: behind "More numbers" (Nov 8). "more": True puts a tile behind its section's reveal on the
    # almanac and in All N numbers; it is otherwise a tile like any other (its own chart page, rank and range).
    {
        "id": "prime_age_employment",
        "added": "2026-11-09",   # launch day; the New label runs 14 days from here
        "agency": "BLS",
        "section": "Jobs",
        "more": True,
        "title": "Prime-age employment",
        "subtitle": "Share of people aged 25 to 54 who have a job, monthly",
        "series": "LNS12300060",
        "params": {"observation_start": "1948-01-01"},
        "freq": "m",
        "display": {"scale": 1, "decimals": 1, "suffix": "%", "signed": False,
                    "unit": "percent of people aged 25 to 54"},
        "note": "From the household survey, seasonally adjusted. Counting only these ages keeps the number from moving as the population ages and people retire, and it needs no judgment about who is looking for work. Also on the unemployment chart page as a companion line.",
    },
    {
        "id": "sahm_rule",
        "added": "2026-11-09",   # launch day; the New label runs 14 days from here
        "agency": "Claudia Sahm via FRED",
        "section": "Jobs",
        "more": True,
        "title": "Sahm rule",
        "subtitle": "How far unemployment's three-month average sits above its low of the past year, as first published",
        "series": "SAHMREALTIME",
        "params": {"observation_start": "1959-12-01"},
        "freq": "m",
        "display": {"scale": 1, "decimals": 2, "suffix": " pts", "signed": False,
                    "unit": "percentage points"},
        "note": "The three-month average unemployment rate minus its lowest three-month average of the prior 12 months, using each month's figures as first published. It reached 0.50 within four months of the start of every recession since 1970, and twice without one: for a month in late 1976, and in 2024. It describes the job market now; it is not a forecast.",
    },
    {
        # Dec 25: the federal minimum wage, a monthly Labor Department series on FRED. A price-style tile (adjust "cpi"):
        # the headline and chart are the wage as set, the range and the sentence its buying power in today's dollars.
        # Soft: if FRED drops or renames the series the tile is skipped, not the run. FRED posts each month about a
        # month late, so the latest reading trails the calendar; the rate itself has not changed since July 2009.
        "id": "min_wage",
        "added": "2026-12-25",
        "soft": True,
        "agency": "Labor Department",
        "section": "Jobs",
        "more": True,
        "title": "Federal minimum wage",
        "subtitle": "The lowest hourly pay federal law allows for most jobs, monthly",
        "series": "FEDMINNFRWG",
        "params": {"observation_start": "1938-10-01"},
        "freq": "m",
        "display": {"scale": 1, "decimals": 2, "prefix": "$", "signed": False, "unit": "dollars an hour",
                    "adjust": "cpi", "as_word": "as set", "noun": "the minimum wage"},
        "note": "Not seasonally adjusted. The Labor Department's rate for nonfarm workers covered by the Fair Labor Standards Act, in force at the end of each month; it has been $7.25 since July 24, 2009. Most states set a higher minimum, and where a state and the federal rate both apply the higher one governs. Tipped workers, some farm workers and a few other groups can legally be paid less. The chart shows the wage as set; the range and the comparison above it are adjusted for inflation.",
    },
    # ---- Prices -----------------------------------------------------------
    {
        "id": "cpi",
        "agency": "BLS",
        "section": "Prices",
        "title": "Inflation",
        "subtitle": "Consumer prices, change from a year ago",
        "series": "CPIAUCSL",
        "params": {"units": "pc1", "observation_start": "1948-01-01"},
        "freq": "m",
        "display": {"scale": 1, "decimals": 1, "suffix": "%", "signed": False,
                    "unit": "percent, year over year", "wide": True},
        "note": "All items, all urban consumers (CPI-U), seasonally adjusted.",
    },
    {
        "id": "core_cpi",
        "agency": "BLS",
        "section": "Prices",
        "title": "Core inflation",
        "subtitle": "Consumer prices excluding food and energy, change from a year ago",
        "series": "CPILFESL",
        "params": {"units": "pc1", "observation_start": "1958-01-01"},
        "freq": "m",
        "display": {"scale": 1, "decimals": 1, "suffix": "%", "signed": False,
                    "unit": "percent, year over year"},
        "note": "Strips out the two most volatile groups to show the underlying trend.",
    },
    {
        "id": "rent",
        "added": "2026-11-03",
        "agency": "BLS",
        "section": "Prices",
        "title": "Rent",
        "subtitle": "Rent of primary residence (CPI), change from a year ago",
        "series": "CUSR0000SEHA",
        "params": {"units": "pc1", "observation_start": "1948-01-01"},
        "freq": "m",
        "display": {"scale": 1, "decimals": 1, "suffix": "%", "signed": False,
                    "unit": "percent, year over year"},
        "note": "What renters pay across all leases, not just new ones, so it trails asking rents by about a year. Seasonally adjusted.",
    },
    # ---- Prices: behind "More numbers" (Nov 8) ------------------------------
    {
        "id": "medical_care",
        "added": "2026-11-09",   # launch day; the New label runs 14 days from here
        "agency": "BLS",
        "section": "Prices",
        "more": True,
        "title": "Medical care",
        "subtitle": "Medical care prices (CPI), change from a year ago",
        "series": "CPIMEDSL",
        "params": {"units": "pc1", "observation_start": "1947-01-01"},
        "freq": "m",
        "display": {"scale": 1, "decimals": 1, "suffix": "%", "signed": False,
                    "unit": "percent, year over year"},
        "note": "Doctors, hospitals, prescription drugs, other medical goods and health insurance, as households pay for them out of pocket and through premiums, seasonally adjusted. What employers pay toward premiums is not in it.",
    },
    {
        # Not on FRED: fetched from the BLS public data API (see fetch_bls). Year-over-year change computed here.
        "id": "car_insurance",
        "added": "2026-11-09",   # launch day; the New label runs 14 days from here
        "agency": "BLS",
        "provider": "bls",
        "section": "Prices",
        "more": True,
        "title": "Car insurance",
        "subtitle": "Motor vehicle insurance prices (CPI), change from a year ago",
        "series": "CUUR0000SETE",
        "params": {"units": "pc1", "observation_start": "1950-01-01"},
        "freq": "m",
        "display": {"scale": 1, "decimals": 1, "suffix": "%", "signed": False,
                    "unit": "percent, year over year"},
        "note": "What households pay for auto insurance policies, priced for the same coverage over time. Not seasonally adjusted; the change from a year earlier is computed here from the BLS index.",
    },
    {
        "id": "child_care",
        "added": "2026-11-09",   # launch day; the New label runs 14 days from here
        "agency": "BLS",
        "provider": "bls",
        "section": "Prices",
        "more": True,
        "title": "Child care",
        "subtitle": "Day care and preschool prices (CPI), change from a year ago",
        "series": "CUUR0000SEEB03",
        "params": {"units": "pc1", "observation_start": "1990-01-01"},
        "freq": "m",
        "display": {"scale": 1, "decimals": 1, "suffix": "%", "signed": False,
                    "unit": "percent, year over year"},
        "note": "Tuition and fees at day care centers and preschools. Not seasonally adjusted; the change from a year earlier is computed here from the BLS index. Care by relatives and nannies is not included.",
    },
    {
        "id": "used_cars",
        "added": "2026-11-09",   # launch day; the New label runs 14 days from here
        "agency": "BLS",
        "section": "Prices",
        "more": True,
        "title": "Used cars",
        "subtitle": "Used car and truck prices (CPI), change from a year ago",
        "series": "CUSR0000SETA02",
        "params": {"units": "pc1", "observation_start": "1953-01-01"},
        "freq": "m",
        "display": {"scale": 1, "decimals": 1, "suffix": "%", "signed": False,
                    "unit": "percent, year over year", "clip": [-30, 50]},
        "note": "Prices of used cars and trucks bought by households, seasonally adjusted, built largely from dealer sales data. A car sold privately between two households is not counted.",
    },
    # ---- Growth & rates ---------------------------------------------------
    {
        "id": "gdp",
        "agency": "BEA",
        "section": "Growth & rates",
        "title": "Economic growth",
        "subtitle": "Real GDP, quarterly change at an annual rate",
        "series": "A191RL1Q225SBEA",
        "params": {"observation_start": "1947-04-01"},
        "freq": "q",
        "display": {"scale": 1, "decimals": 1, "suffix": "%", "signed": True,
                    "unit": "percent, annualized", "clip": [-15, 15], "wide": True},
        "note": "Inflation-adjusted. Each quarter is revised twice after its first estimate.",
    },
    {
        "id": "fed_funds",
        "agency": "Federal Reserve Board",
        "section": "Growth & rates",
        "title": "Fed funds rate",
        "subtitle": "The Federal Reserve's policy rate, monthly average",
        "series": "FEDFUNDS",
        "params": {"observation_start": "1954-07-01"},
        "freq": "m",
        "display": {"scale": 1, "decimals": 2, "suffix": "%", "signed": False,
                    "unit": "percent"},
        "note": "Effective rate: what banks actually paid to borrow overnight.",
    },
    {
        "id": "ten_year",
        "agency": "Federal Reserve Board",
        "section": "Growth & rates",
        "title": "10-year Treasury yield",
        "subtitle": "What the U.S. government pays to borrow for ten years",
        "series": "GS10",
        "params": {"observation_start": "1953-04-01"},
        "freq": "m",
        "latest": {"series": "DGS10", "params": {"sort_order": "desc", "limit": "10"}},
        "display": {"scale": 1, "decimals": 2, "suffix": "%", "signed": False,
                    "unit": "percent"},
        "note": "History is the monthly average; the headline is the latest daily close.",
    },
    # ---- Growth & rates: behind "More numbers" (Nov 8) ----------------------
    {
        "id": "real_retail",
        "added": "2026-11-09",   # launch day; the New label runs 14 days from here
        "agency": "Census Bureau and the St. Louis Fed",
        "section": "Growth & rates",
        "more": True,
        "title": "Retail sales",
        "subtitle": "Store and restaurant sales after inflation, change from a year ago",
        "series": "RRSFS",
        "params": {"units": "pc1", "observation_start": "1992-01-01"},
        "freq": "m",
        "display": {"scale": 1, "decimals": 1, "suffix": "%", "signed": True,
                    "unit": "percent, year over year", "clip": [-25, 35]},
        "note": "Census Bureau retail and food services sales, adjusted for inflation by the St. Louis Fed using the CPI, seasonally adjusted. Retail and food services sales equal about two-fifths of consumer spending by dollars, though the two don't line up exactly; services such as rent, health care and travel are not in it. The latest month is an advance estimate, revised twice.",
    },
    {
        "id": "productivity_growth",
        "added": "2026-11-09",   # launch day; the New label runs 14 days from here
        "agency": "BLS",
        "section": "Growth & rates",
        "more": True,
        "title": "Productivity",
        "subtitle": "Output per hour worked, change from a year ago, quarterly",
        "series": "OPHNFB",
        "params": {"units": "pc1", "observation_start": "1947-01-01"},
        "freq": "q",
        "display": {"scale": 1, "decimals": 1, "suffix": "%", "signed": True,
                    "unit": "percent, year over year"},
        "note": "Nonfarm business sector, seasonally adjusted. Over long periods pay has tended to follow it, though not year to year. Also on the economic growth chart page as a companion line.",
    },
    # ---- Housing ----------------------------------------------------------
    {
        "id": "housing_starts",
        "agency": "Census Bureau and HUD",
        "section": "Housing",
        "title": "Housing starts",
        "subtitle": "New homes begun, annual rate",
        "series": "HOUST",
        "params": {"observation_start": "1959-01-01"},
        "freq": "m",
        "display": {"scale": 1000, "decimals": 2, "suffix": "M", "signed": False,
                    "unit": "millions of units per year"},
        "note": "Seasonally adjusted annual rate: the month's pace, if it continued all year.",
    },
    {
        "id": "mortgage",
        "agency": "Freddie Mac",
        "section": "Housing",
        "title": "30-year mortgage rate",
        "subtitle": "Average fixed rate on new mortgages, weekly",
        "series": "MORTGAGE30US",
        "params": {"observation_start": "1971-04-02"},
        "freq": "w",
        "display": {"scale": 1, "decimals": 2, "suffix": "%", "signed": False,
                    "unit": "percent"},
        "note": "Freddie Mac's weekly survey of lenders.",
    },
    {
        # Nov 6: FHFA's purchase-only index (public domain on FRED), not Case-Shiller, which S&P does not allow
        # to be republished without permission (see the About page).
        "id": "home_prices",
        "added": "2026-11-06",
        "agency": "FHFA",
        "section": "Housing",
        "title": "Home prices",
        "subtitle": "Prices of single-family houses, change from a year ago",
        "series": "HPIPONM226S",
        "params": {"units": "pc1", "observation_start": "1991-01-01"},
        "freq": "m",
        "display": {"scale": 1, "decimals": 1, "suffix": "%", "signed": False,
                    "unit": "percent, year over year"},
        "note": "The Federal Housing Finance Agency's purchase-only index: each house is compared with its own earlier sale, so the figure tracks prices rather than which homes happened to sell. Covers houses bought with loans that Fannie Mae or Freddie Mac acquired, so jumbo-loan, cash and most FHA purchases are not counted. Seasonally adjusted.",
    },
    {
        # Nov 6, from a reader's suggestion. No free national foreclosure series is on FRED; this is the
        # longest free national read on missed mortgage payments.
        "id": "mortgage_delinquency",
        "added": "2026-11-06",
        "agency": "Federal Reserve Board",
        "section": "Housing",
        "title": "Mortgage delinquency",
        "subtitle": "Share of home loans held by banks that are 30 or more days behind, quarterly",
        "series": "DRSFRMACBS",
        "params": {"observation_start": "1991-01-01"},
        "freq": "q",
        "display": {"scale": 1, "decimals": 2, "suffix": "%", "signed": False,
                    "unit": "percent of loans"},
        "note": "Single-family mortgages on commercial banks' own books, by dollar amount: loans 30 or more days past due plus loans the bank has stopped counting interest on. Loans sold into Fannie Mae, Freddie Mac and Ginnie Mae securities, which include most FHA loans, are not counted, so this is a partial view. Seasonally adjusted; each quarter is published about two months after it ends.",
    },
    # ---- Household finances (Nov 8) ---------------------------------------
    {
        "id": "saving_rate",
        "added": "2026-11-09",   # launch day; the New label runs 14 days from here
        "agency": "BEA",
        "section": "Household finances",
        "title": "Saving rate",
        "subtitle": "Share of after-tax income households save, monthly",
        "series": "PSAVERT",
        "params": {"observation_start": "1959-01-01"},
        "freq": "m",
        "display": {"scale": 1, "decimals": 1, "suffix": "%", "signed": False,
                    "unit": "percent of disposable income", "clip": [0, 20]},
        "note": "Personal saving as a share of disposable personal income, seasonally adjusted. It is what is left after spending and interest, so paying down a loan counts as saving and capital gains do not. Revised often, sometimes by a point or more.",
    },
    {
        "id": "card_delinquency",
        "added": "2026-11-09",   # launch day; the New label runs 14 days from here
        "agency": "Federal Reserve Board",
        "section": "Household finances",
        "title": "Credit card delinquency",
        "subtitle": "Share of credit card balances at banks 30 or more days behind, quarterly",
        "series": "DRCCLACBS",
        "params": {"observation_start": "1991-01-01"},
        "freq": "q",
        "display": {"scale": 1, "decimals": 2, "suffix": "%", "signed": False,
                    "unit": "percent of balances"},
        "note": "Credit card loans on commercial banks' books, by dollar amount, 30 or more days past due plus loans the bank has stopped counting interest on. Seasonally adjusted; each quarter is published about two months after it ends.",
    },
    {
        "id": "debt_payments",
        "added": "2026-11-09",   # launch day; the New label runs 14 days from here
        "agency": "Federal Reserve Board",
        "section": "Household finances",
        "title": "Debt payments",
        "subtitle": "Mortgage and consumer loan payments as a share of after-tax income, quarterly",
        "series": "TDSP",
        "params": {"observation_start": "2005-01-01"},
        "freq": "q",
        "display": {"scale": 1, "decimals": 1, "suffix": "%", "signed": False,
                    "unit": "percent of disposable income"},
        "note": "Required principal and interest on mortgages and consumer loans, against disposable personal income, seasonally adjusted. An estimate; the Federal Reserve moved it to a method built on credit bureau records with its 2024 releases and now publishes it only from 2005, so its history is short.",
    },
    {
        "id": "median_income",
        "added": "2026-11-09",   # launch day; the New label runs 14 days from here
        "agency": "Census Bureau",
        "section": "Household finances",
        "title": "Median household income",
        "subtitle": "Half of households earn more and half less, in today's dollars, yearly",
        "series": "MEHOINUSA672N",
        "params": {"observation_start": "1984-01-01"},
        "freq": "a",
        "display": {"scale": 1, "decimals": 0, "prefix": "$", "signed": False,
                    "unit": "dollars, adjusted for inflation", "year": "calendar"},
        "note": "From the Census Bureau's Current Population Survey, money income before taxes, adjusted for inflation by the Census Bureau (C-CPI-U). Each year posts the following September. Breaks in the survey in 2013 and 2017 make small year-to-year changes around them uncertain.",
    },
    {
        # A computed tile (Dec 10): a Social Security check that rose only by each year's cost-of-living adjustment
        # (SS_COLA), set at SSA's estimate of the average retired-worker benefit after the January 2026 COLA ($2,072)
        # and traced back to 1975 and forward. No FRED series of its own; "series" names the CPI page its source
        # line links to, since the check's real value is figured against the CPI. The grid ends with the latest
        # CPI month, so the range and sentence (in today's dollars, adjust "cpi") always have a price level to use.
        "id": "social_security",
        "added": "2026-12-10",
        "agency": "SSA and BLS",
        "section": "Household finances",
        "title": "A Social Security check",
        "subtitle": "A typical retirement check raised only by each year's cost-of-living adjustment, monthly",
        "series": "CPIAUCSL",
        "params": {},
        "freq": "m",
        "computed": {"op": "cola_check", "through": "CPIAUCSL", "anchor_month": "2026-01", "anchor_dollars": 2072},
        "display": {"scale": 1, "decimals": 0, "prefix": "$", "signed": False, "unit": "dollars a month",
                    "adjust": "cpi", "as_word": "as paid", "noun": "the check"},
        "note": "Computed: $2,072 a month in January 2026, the Social Security Administration's estimate of the average retired worker's benefit after that year's 2.8% cost-of-living adjustment, carried back to 1975 and forward by each year's adjustment from SSA's table, in the month the higher check arrives (July through 1982, January since 1984). The real average check rises a little faster, because people who retire later start with larger benefits. The adjustment follows the consumer price index for urban wage earners (CPI-W); the range and the sentence here compare the check with prices overall (CPI-U). Before any Medicare premium is taken out: the chart's second line subtracts the standard Part B premium.",
    },
    # ---- Government and trade ---------------------------------------------
    {
        "id": "deficit",
        "agency": "OMB and the St. Louis Fed",
        "section": "Government and trade",
        "title": "Federal deficit",
        "subtitle": "What Washington borrowed in the fiscal year, as a share of the economy",
        "series": "FYFSGDA188S",
        "params": {"observation_start": "1929-01-01"},
        "freq": "a",
        # FRED publishes this as surplus (+) or deficit (−). It is shown the way it is reported, a deficit as a
        # positive number, so "Federal deficit: 5.8%" reads as it sounds; the rare surplus years fall below zero.
        "flip": True,
        "display": {"scale": 1, "decimals": 1, "suffix": "%", "signed": False,
                    "unit": "percent of GDP", "sense": "deficit-up", "flipped": True},
        "note": "Fiscal years end September 30. Shown as a positive number, the way deficits are reported (FRED lists them as negative); the rare surplus years fall below zero.",
    },
    {
        "id": "debt",
        "agency": "OMB and the St. Louis Fed",
        "section": "Government and trade",
        "title": "Federal debt",
        "subtitle": "Debt held by the public, as a share of the economy",
        "series": "FYGFGDQ188S",
        "params": {"observation_start": "1970-01-01"},
        "freq": "q",
        "display": {"scale": 1, "decimals": 1, "suffix": "%", "signed": False,
                    "unit": "percent of GDP", "wide": True},
        "note": "Excludes the debt the government owes its own trust funds. The level, not the yearly change; the deficit is the change.",
    },
    {
        "id": "trade",
        "agency": "Census Bureau and BEA",
        "section": "Government and trade",
        "title": "Trade balance",
        "subtitle": "Goods and services: exports minus imports, monthly; below zero is a deficit",
        "series": "BOPGSTB",
        "params": {"observation_start": "1992-01-01"},
        "freq": "m",
        "display": {"scale": 1000, "decimals": 1, "prefix": "$", "suffix": "B", "signed": True,
                    "unit": "billions of dollars", "clip": [-150000, 20000], "sense": "deficit"},
        "note": "Seasonally adjusted. Negative means the country bought more from abroad than it sold.",
    },
    # ---- Government and trade: behind "More numbers" (Nov 8) ----------------
    {
        # A computed tile: customs duties as a percent of the value of goods imported, both from the GDP accounts
        # (quarterly, seasonally adjusted annual rates). Tariffs are charged on goods, so services are left out.
        "id": "effective_tariff",
        "added": "2026-11-09",   # launch day; the New label runs 14 days from here
        "agency": "BEA",
        "section": "Government and trade",
        "more": True,
        "title": "Effective tariff rate",
        "subtitle": "Customs duties collected as a share of the value of goods imported, quarterly",
        "series": "B235RC1Q027SBEA",
        "params": {},
        "freq": "q",
        "computed": {"op": "series_ratio", "a": "B235RC1Q027SBEA", "b": "A255RC1Q027SBEA", "k": 100, "start": "1959-01-01"},
        "display": {"scale": 1, "decimals": 1, "suffix": "%", "signed": False,
                    "unit": "percent of goods imports"},
        "note": "Computed: federal customs duties (B235RC1Q027SBEA) divided by imports of goods (A255RC1Q027SBEA), both from BEA's GDP accounts. The rate actually collected, after exemptions and trade deals, so it runs well below the rates announced on paper.",
    },
    {
        "id": "interest_share",
        "added": "2026-11-09",   # launch day; the New label runs 14 days from here
        "agency": "BEA",
        "section": "Government and trade",
        "more": True,
        "title": "Interest share of revenue",
        "subtitle": "Federal interest payments as a share of federal revenue, quarterly",
        "series": "A091RC1Q027SBEA",
        "params": {},
        "freq": "q",
        "computed": {"op": "series_ratio", "a": "A091RC1Q027SBEA", "b": "FGRECPT", "k": 100, "start": "1947-01-01"},
        "display": {"scale": 1, "decimals": 1, "suffix": "%", "signed": False,
                    "unit": "percent of federal revenue"},
        "note": "Computed: federal interest payments (A091RC1Q027SBEA) divided by federal current receipts (FGRECPT), both from BEA's GDP accounts at seasonally adjusted annual rates. Receipts include payroll taxes. A budget-year figure from the Treasury will differ somewhat.",
    },
    {
        "id": "dollar",
        "added": "2026-11-09",   # launch day; the New label runs 14 days from here
        "agency": "Federal Reserve Board",
        "section": "Government and trade",
        "more": True,
        "title": "Value of the dollar",
        "subtitle": "Broad trade-weighted dollar, change from a year ago, monthly average",
        "series": "DTWEXBGS",
        "params": {"units": "pc1", "frequency": "m", "aggregation_method": "avg", "observation_start": "2006-01-01"},
        "freq": "m",
        "display": {"scale": 1, "decimals": 1, "suffix": "%", "signed": True,
                    "unit": "percent, year over year"},
        "note": "Against the currencies of the country's main trading partners, weighted by trade. A rise means the dollar buys more abroad. The index begins in 2006, so its history is short; the year-over-year change begins in 2007. Also on the trade balance chart page as a companion line.",
    },
    # ---- What things cost -------------------------------------------------
    # BLS average prices (collected for the CPI) and EIA's weekly pump survey.
    # Not seasonally adjusted. adjust "cpi": see the display notes above.
    {
        "id": "gas",
        "agency": "EIA",
        "section": "What things cost",
        "title": "Gasoline",
        "subtitle": "Regular, U.S. average pump price per gallon, weekly",
        "series": "GASREGW",
        "params": {"observation_start": "1990-08-20"},
        "freq": "w",
        "display": {"scale": 1, "decimals": 2, "prefix": "$", "signed": False,
                    "unit": "dollars per gallon", "adjust": "cpi", "wide": True},
        "note": "Not seasonally adjusted. EIA's weekly survey of retail stations, all formulations. The chart shows the price as charged; the range and the comparison above it are adjusted for inflation.",
    },
    {
        "id": "electricity",
        "agency": "BLS",
        "section": "What things cost",
        "title": "Electricity",
        "subtitle": "U.S. average price per kilowatt-hour, the unit on a power bill, monthly",
        "series": "APU000072610",
        "params": {"observation_start": "1978-11-01"},
        "freq": "m",
        "display": {"scale": 0.01, "decimals": 1, "suffix": "¢", "signed": False,
                    "unit": "cents per kilowatt-hour", "csv_unit": "dollars per kilowatt-hour", "adjust": "cpi"},
        "note": "Not seasonally adjusted. BLS average price across U.S. cities, collected for the CPI. The chart shows the price as charged; the range and the comparison above it are adjusted for inflation.",
    },
    {
        # A computed tile (Nov 2): built from the two tiles above after they are fetched, not from a FRED
        # series of its own. "series" names the FRED page its source line links to; "computed" says how.
        "id": "drive_cost",
        "added": "2026-11-02",
        "agency": "EIA and BLS",
        "section": "What things cost",
        "title": "Electric mile vs. gas mile",
        "subtitle": "What a mile costs on electricity as a share of what it costs on gasoline, at 3.5 miles per kWh and 27.1 mpg, monthly",
        "series": "APU000072610",
        "params": {},
        "freq": "m",
        "computed": {"op": "per_mile_ratio", "gas": "gas", "electricity": "electricity", "mpg": 27.1, "mi_per_kwh": 3.5},
        "display": {"scale": 1, "decimals": 0, "suffix": "%", "signed": False,
                    "unit": "percent of the cost of a mile on gasoline"},
        "note": "Computed from the almanac's two fuel prices: the BLS average electricity price (APU000072610) divided by 3.5 miles per kilowatt-hour, against the EIA average gasoline price (GASREGW, averaged over each month) divided by 27.1 miles per gallon, the efficiency figures the Electric Vehicles article uses for a typical EV and a typical gas car. A reading of 35% means a mile on electricity at home costs about a third of a mile on gasoline; public fast charging costs two to three times the home rate. A ratio of two prices needs no inflation adjustment. Both lines are on the chart page, in cents per mile.",
    },
    {
        "id": "natural_gas",
        "added": "2026-11-02",
        "agency": "BLS",
        "section": "What things cost",
        "title": "Natural gas",
        "subtitle": "Piped utility gas, U.S. average price per therm (about 100 cubic feet), monthly",
        "series": "APU000072620",
        "params": {"observation_start": "1978-11-01"},
        "freq": "m",
        "display": {"scale": 1, "decimals": 2, "prefix": "$", "signed": False,
                    "unit": "dollars per therm", "adjust": "cpi"},
        "note": "Not seasonally adjusted. BLS average price across U.S. cities, collected for the CPI; all piped gas, including taxes and the fuel and purchased-gas adjustments on the bill. The chart shows the price as charged; the range and the comparison above it are adjusted for inflation.",
    },
    {
        "id": "eggs",
        "agency": "BLS",
        "section": "What things cost",
        "title": "Eggs",
        "subtitle": "Grade A large, U.S. average price per dozen, monthly",
        "series": "APU0000708111",
        "params": {"observation_start": "1980-01-01"},
        "freq": "m",
        "display": {"scale": 1, "decimals": 2, "prefix": "$", "signed": False,
                    "unit": "dollars per dozen", "adjust": "cpi"},
        "note": "Not seasonally adjusted. BLS average price across U.S. cities, collected for the CPI. The chart shows the price as charged; the range and the comparison above it are adjusted for inflation.",
    },
    {
        "id": "milk",
        "agency": "BLS",
        "section": "What things cost",
        "title": "Milk",
        "subtitle": "Whole, U.S. average price per gallon, monthly",
        "series": "APU0000709112",
        "params": {"observation_start": "1995-07-01"},
        "freq": "m",
        "display": {"scale": 1, "decimals": 2, "prefix": "$", "signed": False,
                    "unit": "dollars per gallon", "adjust": "cpi"},
        "note": "Not seasonally adjusted. BLS average price across U.S. cities, collected for the CPI; whole milk only, since July 1995. The chart shows the price as charged; the range and the comparison above it are adjusted for inflation.",
    },
    {
        "id": "bread",
        "added": "2026-11-02",
        "agency": "BLS",
        "section": "What things cost",
        "title": "Bread",
        "subtitle": "White, U.S. average price per pound, monthly",
        "series": "APU0000702111",
        "params": {"observation_start": "1980-01-01"},
        "freq": "m",
        "display": {"scale": 1, "decimals": 2, "prefix": "$", "signed": False,
                    "unit": "dollars per pound", "adjust": "cpi"},
        "note": "Not seasonally adjusted. BLS average price across U.S. cities, collected for the CPI; packaged white bread of any loaf size, priced per pound. The chart shows the price as charged; the range and the comparison above it are adjusted for inflation.",
    },
    {
        "id": "coffee",
        "agency": "BLS",
        "section": "What things cost",
        "title": "Coffee",
        "subtitle": "Ground roast, U.S. average price per pound, monthly",
        "series": "APU0000717311",
        "params": {"observation_start": "1980-01-01"},
        "freq": "m",
        "display": {"scale": 1, "decimals": 2, "prefix": "$", "signed": False,
                    "unit": "dollars per pound", "adjust": "cpi"},
        "note": "Not seasonally adjusted. BLS average price across U.S. cities, collected for the CPI. The chart shows the price as charged; the range and the comparison above it are adjusted for inflation.",
    },
    {
        "id": "ground_beef",
        "agency": "BLS",
        "section": "What things cost",
        "title": "Ground beef",
        "subtitle": "100% beef, U.S. average price per pound, monthly",
        "series": "APU0000703112",
        "params": {"observation_start": "1984-01-01"},
        "freq": "m",
        "display": {"scale": 1, "decimals": 2, "prefix": "$", "signed": False,
                    "unit": "dollars per pound", "adjust": "cpi"},
        "note": "Not seasonally adjusted. BLS average price across U.S. cities, collected for the CPI. Sirloin steak is on the chart page. The chart shows the price as charged; the range and the comparison above it are adjusted for inflation.",
    },
    {
        "id": "chicken",
        "added": "2026-11-02",
        "agency": "BLS",
        "section": "What things cost",
        "title": "Whole chicken",
        "subtitle": "Fresh, U.S. average price per pound, monthly",
        "series": "APU0000706111",
        "params": {"observation_start": "1980-01-01"},
        "freq": "m",
        "display": {"scale": 1, "decimals": 2, "prefix": "$", "signed": False,
                    "unit": "dollars per pound", "adjust": "cpi"},
        "note": "Not seasonally adjusted. BLS average price across U.S. cities, collected for the CPI; fresh whole broiler-fryers, priced per pound with bone and skin. Boneless breast is on the chart page. The chart shows the price as charged; the range and the comparison above it are adjusted for inflation.",
    },
    # ---- Farm prices (staged Nov 10) ----------------------------------------
    # Fetched every run but kept out of series.json until SHOW_FARM_TILES is True (see below). "soft": a tile
    # that fails to fetch is dropped with a message and the run goes on. Crop prices are the IMF's monthly
    # benchmarks (Primary Commodity Prices), converted from dollars per metric ton to the unit farmers use.
    {
        "id": "corn",
        "added": "2026-11-10",
        "soft": True,
        "agency": "IMF",
        "section": "Farm prices",
        "title": "Corn",
        "subtitle": "U.S. No. 2 yellow at Gulf of Mexico export ports, price per bushel, monthly",
        "series": "PMAIZMTUSDM",
        "params": {"observation_start": "1992-01-01"},
        "freq": "m",
        "display": {"scale": 39.3679, "decimals": 2, "prefix": "$", "signed": False,
                    "unit": "dollars per bushel", "csv_unit": "dollars per metric ton", "adjust": "cpi"},
        "note": "The IMF's benchmark corn price: U.S. No. 2 yellow, prompt shipment, free on board at Gulf of Mexico ports, from USDA's Grain and Feed Market News; a monthly average, converted from dollars per metric ton at 39.37 bushels a ton. A local elevator's price differs from this export-port price by location, season and freight. Not seasonally adjusted. The chart shows the price as charged; the range and the comparison above it are adjusted for inflation.",
    },
    {
        "id": "soybeans",
        "added": "2026-11-10",
        "soft": True,
        "agency": "IMF",
        "section": "Farm prices",
        "title": "Soybeans",
        "subtitle": "Chicago futures, nearest contract, price per bushel, monthly",
        "series": "PSOYBUSDM",
        "params": {"observation_start": "1992-01-01"},
        "freq": "m",
        "display": {"scale": 36.7437, "decimals": 2, "prefix": "$", "signed": False,
                    "unit": "dollars per bushel", "csv_unit": "dollars per metric ton", "adjust": "cpi"},
        "note": "The IMF's benchmark soybean price: the Chicago Board of Trade futures contract nearest to delivery, No. 2 yellow; a monthly average, converted from dollars per metric ton at 36.74 bushels a ton. A local elevator's price differs from the futures price by location, season and freight. Not seasonally adjusted. The chart shows the price as charged; the range and the comparison above it are adjusted for inflation.",
    },
    {
        "id": "cattle",
        "added": "2026-11-10",
        "soft": True,
        "agency": "BLS",
        "section": "Farm prices",
        "title": "Cattle",
        "subtitle": "Prices for slaughter steers and heifers, producer price index, change from a year ago, monthly",
        "series": "WPU013101",
        "params": {"units": "pc1", "observation_start": "1960-01-01"},
        "freq": "m",
        "display": {"scale": 1, "decimals": 1, "suffix": "%", "signed": True,
                    "unit": "percent, year over year"},
        "note": "The BLS producer price index for slaughter steers and heifers, the fed cattle sold to packers: what sellers are paid, as an index, so the tile shows its change from a year earlier. Not seasonally adjusted. Calves and feeder cattle, which most cow-calf farms sell, usually move in the same direction but by different amounts.",
    },
    {
        "id": "fertilizer",
        "added": "2026-11-10",
        "soft": True,
        "agency": "BLS",
        "section": "Farm prices",
        "title": "Nitrogen fertilizer",
        "subtitle": "Producer price index for nitrogen fertilizer makers, change from a year ago, monthly",
        "series": "PCU325311325311",
        "params": {"units": "pc1", "observation_start": "1976-12-01"},
        "freq": "m",
        "display": {"scale": 1, "decimals": 1, "suffix": "%", "signed": True,
                    "unit": "percent, year over year"},
        "note": "The BLS producer price index for nitrogenous fertilizer manufacturing: what makers of ammonia, urea and other nitrogen fertilizers are paid, as an index, so the tile shows its change from a year earlier. Not seasonally adjusted. What a farmer pays at the dealer follows it with a lag and adds freight and the dealer's costs.",
    },
    {
        "id": "wheat",
        "added": "2026-11-10",
        "soft": True,
        "more": True,
        "agency": "IMF",
        "section": "Farm prices",
        "title": "Wheat",
        "subtitle": "U.S. No. 1 hard red winter at Kansas City, price per bushel, monthly",
        "series": "PWHEAMTUSDM",
        "params": {"observation_start": "1992-01-01"},
        "freq": "m",
        "display": {"scale": 36.7437, "decimals": 2, "prefix": "$", "signed": False,
                    "unit": "dollars per bushel", "csv_unit": "dollars per metric ton", "adjust": "cpi"},
        "note": "The IMF's benchmark wheat price: U.S. No. 1 hard red winter, ordinary protein, Kansas City, from USDA's Grain and Feed Market News; a monthly average, converted from dollars per metric ton at 36.74 bushels a ton. Other classes of wheat, and local elevators, price differently. Not seasonally adjusted. The chart shows the price as charged; the range and the comparison above it are adjusted for inflation.",
    },
    {
        "id": "cotton",
        "added": "2026-11-10",
        "soft": True,
        "more": True,
        "agency": "IMF",
        "section": "Farm prices",
        "title": "Cotton",
        "subtitle": "World price, the Cotlook A index, cents per pound, monthly",
        "series": "PCOTTINDUSDM",
        "params": {"observation_start": "1992-01-01"},
        "freq": "m",
        "display": {"scale": 1, "decimals": 0, "suffix": "¢", "signed": False,
                    "unit": "cents per pound", "adjust": "cpi"},
        "note": "The IMF's benchmark cotton price: the Cotlook A index, compiled by Cotton Outlook, the average of the cheapest five of a set of internationally traded cottons (Middling 1-3/32 inch); a monthly average. U.S. growers sell against New York futures and local terms, which move with it but not by the same amounts. Not seasonally adjusted. The chart shows the price as charged; the range and the comparison above it are adjusted for inflation.",
    },
    {
        "id": "diesel",
        "added": "2026-11-10",
        "soft": True,
        "more": True,
        "agency": "EIA",
        "section": "Farm prices",
        "title": "Diesel",
        "subtitle": "No. 2 diesel, U.S. average pump price per gallon, weekly",
        "series": "GASDESW",
        "params": {"observation_start": "1994-03-21"},
        "freq": "w",
        "display": {"scale": 1, "decimals": 2, "prefix": "$", "signed": False,
                    "unit": "dollars per gallon", "adjust": "cpi"},
        "note": "Not seasonally adjusted. EIA's weekly survey of retail stations, on-highway diesel, taxes included. Diesel a farm burns off the road is exempt from the federal fuel tax in this price, so a farm pays less than this, though it moves with it. The chart shows the price as charged; the range and the comparison above it are adjusted for inflation.",
    },
]

# The 15 numbers added Nov 8. Until launch they are fetched every run but written only to series-staged.json
# (beside series.json, the same shape with every tile), which no page reads; series.json keeps the 30 tiles the
# live pages were built for. LAUNCH: set SHOW_NEW_TILES = True, in the same upload as the new index.html and chart.html.
NEW_TILES = {"prime_age_employment", "sahm_rule", "medical_care", "car_insurance", "child_care", "used_cars",
             "real_retail", "productivity_growth", "saving_rate", "card_delinquency", "debt_payments", "median_income",
             "effective_tariff", "interest_share", "dollar"}
SHOW_NEW_TILES = True

# The Farm prices section (staged Nov 10), the same way: fetched every run and written to series-staged.json, kept out
# of series.json and its summary while SHOW_FARM_TILES is False. Launched Nov 10 with the You Run a Farm path.
FARM_TILES = {"corn", "soybeans", "cattle", "fertilizer", "wheat", "cotton", "diesel"}
SHOW_FARM_TILES = True

# ---------------------------------------------------------------------------
# Companion series: shown only on the detail page (chart.html) as overlays on
# one or more tiles. Same shape as a tile entry, minus section/title/note, plus
#   for      tile ids this companion can be drawn on (same units as that tile)
#   label    legend text on the detail page
#   why      one line shown beside the overlay toggle
# They never appear on the main page. A companion that fails to fetch is
# skipped with a warning; the tiles still publish.
# ---------------------------------------------------------------------------
COMPANIONS = [
    {
        "id": "pce",
        "label": "PCE inflation",
        "for": ["cpi"],
        "series": "PCEPI",
        "params": {"units": "pc1", "observation_start": "1960-01-01"},
        "freq": "m",
        "why": "The Fed's 2% target is set on this index, not the CPI. It usually runs a few tenths lower.",
    },
    {
        "id": "core_pce",
        "label": "Core PCE inflation",
        "for": ["core_cpi"],
        "series": "PCEPILFE",
        "params": {"units": "pc1", "observation_start": "1960-01-01"},
        "freq": "m",
        "why": "The Fed's preferred measure of underlying inflation; its 2% target applies here.",
    },
    {
        "id": "core_cpi_on_cpi",
        "label": "Core CPI (ex food and energy)",
        "for": ["cpi"],
        "series": "CPILFESL",
        "params": {"units": "pc1", "observation_start": "1958-01-01"},
        "freq": "m",
        "why": "When headline and core diverge, food or energy prices are doing the work.",
    },
    {
        "id": "cpi_on_core",
        "label": "Headline CPI (all items)",
        "for": ["core_cpi"],
        "series": "CPIAUCSL",
        "params": {"units": "pc1", "observation_start": "1948-01-01"},
        "freq": "m",
        "why": "The all-items index, including food and energy.",
    },
    {
        "id": "ppi",
        "label": "Producer prices (PPI final demand), change from a year ago",
        "for": ["cpi", "core_cpi"],
        "series": "PPIFIS",
        "params": {"units": "pc1", "observation_start": "2009-11-01"},
        "freq": "m",
        "why": "What domestic producers are paid for goods, services and construction sold to final buyers, seasonally adjusted. Prices from the seller's side: taxes, subsidies and distribution costs can open a gap with the CPI, and part of what it covers, such as exports, government purchases and new equipment, never reaches a store shelf. The index starts in November 2009, so the change from a year earlier starts in November 2010.",
    },
    {
        "id": "cpi_shelter",
        "label": "Shelter (CPI), change from a year ago",
        "for": ["cpi", "core_cpi", "rent"],
        "series": "CUSR0000SAH1",
        "params": {"units": "pc1", "observation_start": "1954-01-01"},
        "freq": "m",
        "why": "About a third of the index: rent, plus what homeowners would pay to rent their own homes. It lags new-lease rents by about a year, so it kept inflation up through 2023 after asking rents had cooled.",
    },
    {
        "id": "cpi_rent",
        "label": "Rent of primary residence (CPI), change from a year ago",
        "for": ["cpi", "core_cpi"],
        "series": "CUSR0000SEHA",
        "params": {"units": "pc1", "observation_start": "1948-01-01"},
        "freq": "m",
        "why": "What renters actually pay, averaged over all leases, not just new ones. The renter's own inflation line.",
    },
    {
        "id": "restaurant_prices",
        "label": "Restaurant meals (CPI, food away from home), change from a year ago",
        "for": ["cpi", "core_cpi"],
        "series": "CUSR0000SEFV",
        "params": {"units": "pc1", "observation_start": "1953-01-01"},
        "freq": "m",
        "why": "Meals and snacks bought away from home: full-service and fast-food restaurants, plus food at work, school and vending machines. Seasonally adjusted. By the restaurant industry's own estimate food is only about a third of a restaurant's costs and labor another third, so menu prices follow wages more than grocery prices.",
    },
    {
        "id": "hires_rate",
        "label": "Hires rate (JOLTS)",
        "for": ["unemployment"],
        "series": "JTSHIR",
        "params": {"observation_start": "2000-12-01"},
        "freq": "m",
        "why": "Hires in the month as a share of employment. Low hiring with low layoffs is the 'frozen' job market: hard to lose a job, hard to find one. Published since December 2000.",
    },
    {
        "id": "quits_rate",
        "label": "Quits rate (JOLTS)",
        "for": ["unemployment"],
        "series": "JTSQUR",
        "params": {"observation_start": "2000-12-01"},
        "freq": "m",
        "why": "Workers leaving voluntarily as a share of employment. People quit when they are confident of the next job; a falling quits rate is confidence draining out.",
    },
    {
        "id": "layoffs_rate",
        "label": "Layoffs and discharges rate (JOLTS)",
        "for": ["unemployment"],
        "series": "JTSLDR",
        "params": {"observation_start": "2000-12-01"},
        "freq": "m",
        "why": "Involuntary separations as a share of employment. The monthly counterpart of weekly jobless claims.",
    },
    {
        "id": "productivity",
        "label": "Labor productivity, change from a year ago",
        "for": ["gdp"],
        "series": "OPHNFB",
        "params": {"units": "pc1", "observation_start": "1947-01-01"},
        "freq": "q",
        "why": "Output per hour worked in the nonfarm business sector. The number where technology shows up, usually years after the investment. Note the 1995\u20132004 run.",
    },
    {
        "id": "u6",
        "label": "U-6 (incl. part-time for economic reasons and marginally attached)",
        "for": ["unemployment"],
        "series": "U6RATE",
        "params": {"observation_start": "1994-01-01"},
        "freq": "m",
        "why": "The broadest official measure of slack. Only published since 1994.",
    },
    {
        "id": "prime_age_epop",
        "label": "Prime-age (25–54) employment-to-population ratio",
        "for": ["unemployment"],
        "series": "LNS12300060",
        "params": {"observation_start": "1948-01-01"},
        "freq": "m",
        "why": "Share of 25–54-year-olds with a job. Sidesteps arguments about who counts as 'looking for work'. Different scale: read it against its own level, not the unemployment rate's.",
    },
    {
        "id": "nrou",
        "label": "CBO estimate of the natural rate of unemployment",
        "for": ["unemployment"],
        "series": "NROU",
        "params": {"observation_start": "1949-01-01"},
        "freq": "q",
        "why": "The Congressional Budget Office's estimate of the rate consistent with stable inflation. An estimate, revised over time.",
    },
    {
        "id": "sahm",
        "label": "Sahm rule indicator",
        "for": ["unemployment"],
        "series": "SAHMREALTIME",
        "params": {"observation_start": "1959-12-01"},
        "freq": "m",
        "why": "3-month average unemployment rate minus its low of the prior 12 months, as first published each month. It reached 0.5 within four months of the start of every recession since 1970, and twice without one: for a month in late 1976, and in 2024.",
    },
    {
        "id": "household_employment",
        "label": "Household survey employment, change from month before",
        "for": ["payrolls"],
        "series": "CE16OV",
        "params": {"units": "chg", "observation_start": "1948-02-01"},
        "freq": "m",
        "why": "The other monthly jobs count, from the survey of households rather than employers. Noisier, and it counts the self-employed.",
    },
    {
        "id": "continuing_claims",
        "label": "Continuing claims",
        "for": ["claims"],
        "series": "CCSA",
        "params": {"observation_start": "1967-01-07"},
        "freq": "w",
        "why": "People still collecting benefits, not just newly filing. Different scale: it runs several times larger than initial claims.",
    },
    {
        "id": "single_family_starts",
        "label": "Single-family starts",
        "for": ["housing_starts"],
        "series": "HOUST1F",
        "params": {"observation_start": "1959-01-01"},
        "freq": "m",
        "why": "Starts of one-unit homes only. The rest of the total is apartments, which move on a different cycle.",
    },
    {
        "id": "cpi_index",
        "label": "Consumer price index",
        "for": [],
        "series": "CPIAUCSL",
        "params": {"observation_start": "1947-01-01"},
        "freq": "m",
        "why": "Used to compute the price level.",
    },
    {
        "id": "wages",
        "label": "Average hourly earnings, change from a year ago",
        "for": ["cpi", "core_cpi", "rent"],
        "series": "AHETPI",
        "params": {"units": "pc1", "observation_start": "1965-01-01"},
        "freq": "m",
        "why": "Pay for production and nonsupervisory workers, about four-fifths of private employment. When this line is above inflation, typical paychecks are gaining ground.",
    },
    {
        "id": "cpi_on_pay",
        "label": "Inflation (CPI, all items)",
        "for": ["pay"],
        "series": "CPIAUCSL",
        "params": {"units": "pc1", "observation_start": "1965-01-01"},
        "freq": "m",
        "why": "Prices, the other half of a paycheck. When this line is above pay growth, an hour of work buys less than it did a year before.",
    },
    {
        "id": "premiums",
        "label": "Health insurance premiums (PPI), change from a year ago",
        "for": ["cpi", "core_cpi", "pay"],
        "series": "PCU524114524114",
        "params": {"units": "pc1", "observation_start": "2002-12-01"},
        "freq": "m",
        "why": "What health insurers charge for the same policies, from the Producer Price Index for health insurance carriers: the whole premium, the employer's share included; plans employers pay for themselves are not covered. Not seasonally adjusted, so most of each year's change shows up in January. It is not the CPI's health insurance index, which tracks what insurers keep after paying claims (adjusted for medical prices) and can fall while premiums rise. The index starts in December 2002, so the change from a year earlier starts in December 2003.",
    },
    {
        "id": "receipts",
        "label": "Federal receipts, share of GDP",
        "for": ["deficit"],
        "series": "FYFRGDA188S",
        "params": {"observation_start": "1929-01-01"},
        "freq": "a",
        "why": "Taxes and other revenue. The deficit is this minus outlays; when people argue about the deficit they are arguing about which of these two lines to move.",
    },
    {
        "id": "outlays",
        "label": "Federal outlays, share of GDP",
        "for": ["deficit"],
        "series": "FYONGDA188S",
        "params": {"observation_start": "1929-01-01"},
        "freq": "a",
        "why": "Spending, including interest on the debt. Compare with receipts.",
    },
    {
        "id": "interest_gdp",
        "label": "Interest on the debt, share of GDP",
        "for": ["debt", "deficit"],
        "series": "FYOIGDA188S",
        "params": {"observation_start": "1940-01-01"},
        "freq": "a",
        "why": "What the debt costs each year. Set by the level of the debt and the interest rate, not by this year's deficit.",
    },
    {
        "id": "gross_debt",
        "label": "Gross federal debt, share of GDP (incl. trust funds)",
        "for": ["debt"],
        "series": "GFDEGDQ188S",
        "params": {"observation_start": "1966-01-01"},
        "freq": "q",
        "why": "The larger figure often quoted. Includes what the government owes its own Social Security and Medicare trust funds.",
    },
    {
        "id": "trade_goods",
        "label": "Goods balance only",
        "for": ["trade"],
        "series": "BOPGTB",
        "params": {"observation_start": "1992-01-01"},
        "freq": "m",
        "why": "Merchandise alone. The U.S. runs a deficit in goods and a surplus in services; the headline is the sum.",
    },
    {
        "id": "trade_services",
        "label": "Services balance only",
        "for": ["trade"],
        "series": "BOPSTB",
        "params": {"observation_start": "1992-01-01"},
        "freq": "m",
        "why": "Software, finance, travel, education, royalties. The part of trade that is usually in surplus.",
    },
    {
        "id": "dollar_index",
        "label": "Dollar index (trade-weighted, broad)",
        "for": ["trade"],
        "series": "DTWEXBGS",
        "params": {"observation_start": "2006-01-01", "frequency": "m", "aggregation_method": "avg"},
        "freq": "m",
        "why": "A stronger dollar makes imports cheaper and exports dearer, and tends to widen the deficit with a lag. Different scale: an index, 2006 = 100.",
    },
    {
        "id": "mortgage_monthly",
        "label": "30-year mortgage rate, monthly average",
        "for": [],
        "series": "MORTGAGE30US",
        "params": {"observation_start": "1971-04-01", "frequency": "m", "aggregation_method": "avg"},
        "freq": "m",
        "why": "Used to compute the mortgage spread.",
    },
    {
        "id": "mortgage_15yr",                      # Nov 11: the payment tool's 15-year starting rate (tools/build_articles.py reads it)
        "label": "15-year mortgage rate, weekly average",
        "for": [],
        "series": "MORTGAGE15US",
        "params": {"observation_start": "2024-01-01"},
        "freq": "w",
        "why": "Used by the payment tool for its 15-year starting rate.",
    },
    {
        "id": "uempmed",
        "label": "Median weeks unemployed",
        "for": ["unemployment"],
        "series": "UEMPMED",
        "params": {"observation_start": "1967-07-01"},
        "freq": "m",
        "why": "How long the typical unemployed person has been looking so far. It rises when jobs are scarce and falls when they are plentiful. Different scale: weeks.",
        "panel": "own", "display": {"scale": 1, "decimals": 1, "suffix": " wks"},
    },
    # Health care and social assistance in the 12 largest metro areas (Census Bureau, Vintage 2025), as change from a year
    # earlier, all in one shared sub-panel on the health care jobs chart (panel "group:hc_metros"), beside the national figure.
    # Miami (8th) has no such series from BLS; Chicago is its core division. Ids stay stable: health_jobs_ie predates the group.
    {
        "id": "hc_metro_us", "label": "United States, all areas", "for": ["health_jobs"],
        "series": "CES6562000001", "params": {"units": "pc1", "observation_start": "1990-01-01"}, "freq": "m",
        "why": "The whole country, seasonally adjusted: health care and social assistance, the same measure as the metro lines, so the fair comparison for them.",
        "group": "Metro areas", "panel": "group:hc_metros", "panel_title": "Health care and social assistance jobs, change from a year earlier",
        "group_note": "The 12 largest metro areas by population (Census Bureau estimates for 2025), each against its own level a year earlier, so areas of any size line up on one scale, beside the same measure for the whole country. Miami (8th) is left out: BLS doesn't publish this series for that metro. Chicago is its core division, the part BLS publishes. Health care and social assistance together, because that is what BLS publishes for metro areas; the tile above counts health care alone. Metro figures aren't seasonally adjusted, arrive about two weeks after the national ones and are revised each March.",
        "display": {"scale": 1, "decimals": 1, "suffix": "%", "signed": True},
    },
    {
        "id": "hc_metro_nyc", "label": "New York area", "for": ["health_jobs"],
        "series": "SMU36356206562000001", "params": {"units": "pc1", "observation_start": "1990-01-01"}, "freq": "m",
        "why": "The New York–Newark–Jersey City metro area (NY, NJ), 1st by population.",
        "group": "Metro areas", "panel": "group:hc_metros", "panel_title": "Health care and social assistance jobs, change from a year earlier",
        "display": {"scale": 1, "decimals": 1, "suffix": "%", "signed": True},
    },
    {
        "id": "hc_metro_la", "label": "Los Angeles area", "for": ["health_jobs"],
        "series": "SMU06310806562000001", "params": {"units": "pc1", "observation_start": "1990-01-01"}, "freq": "m",
        "why": "The Los Angeles–Long Beach–Anaheim metro area (CA), 2nd by population.",
        "group": "Metro areas", "panel": "group:hc_metros", "panel_title": "Health care and social assistance jobs, change from a year earlier",
        "display": {"scale": 1, "decimals": 1, "suffix": "%", "signed": True},
    },
    {
        "id": "hc_metro_chi", "label": "Chicago area (core division)", "for": ["health_jobs"],
        "series": "SMU17169846562000001", "params": {"units": "pc1", "observation_start": "1990-01-01"}, "freq": "m",
        "why": "The Chicago–Naperville–Schaumburg division, the core of the Chicago metro area (3rd by population). BLS doesn't publish this series for the whole metro.",
        "group": "Metro areas", "panel": "group:hc_metros", "panel_title": "Health care and social assistance jobs, change from a year earlier",
        "display": {"scale": 1, "decimals": 1, "suffix": "%", "signed": True},
    },
    {
        "id": "hc_metro_dfw", "label": "Dallas–Fort Worth area", "for": ["health_jobs"],
        "series": "SMU48191006562000001", "params": {"units": "pc1", "observation_start": "1990-01-01"}, "freq": "m",
        "why": "The Dallas–Fort Worth–Arlington metro area (TX), 4th by population.",
        "group": "Metro areas", "panel": "group:hc_metros", "panel_title": "Health care and social assistance jobs, change from a year earlier",
        "display": {"scale": 1, "decimals": 1, "suffix": "%", "signed": True},
    },
    {
        "id": "hc_metro_hou", "label": "Houston area", "for": ["health_jobs"],
        "series": "SMU48264206562000001", "params": {"units": "pc1", "observation_start": "1990-01-01"}, "freq": "m",
        "why": "The Houston–Pasadena–The Woodlands metro area (TX), 5th by population.",
        "group": "Metro areas", "panel": "group:hc_metros", "panel_title": "Health care and social assistance jobs, change from a year earlier",
        "display": {"scale": 1, "decimals": 1, "suffix": "%", "signed": True},
    },
    {
        "id": "hc_metro_atl", "label": "Atlanta area", "for": ["health_jobs"],
        "series": "SMU13120606562000001", "params": {"units": "pc1", "observation_start": "1990-01-01"}, "freq": "m",
        "why": "The Atlanta–Sandy Springs–Roswell metro area (GA), 6th by population.",
        "group": "Metro areas", "panel": "group:hc_metros", "panel_title": "Health care and social assistance jobs, change from a year earlier",
        "display": {"scale": 1, "decimals": 1, "suffix": "%", "signed": True},
    },
    {
        "id": "hc_metro_dc", "label": "Washington, D.C., area", "for": ["health_jobs"],
        "series": "SMU11479006562000001", "params": {"units": "pc1", "observation_start": "1990-01-01"}, "freq": "m",
        "why": "The Washington–Arlington–Alexandria metro area (DC, VA, MD, WV), 7th by population.",
        "group": "Metro areas", "panel": "group:hc_metros", "panel_title": "Health care and social assistance jobs, change from a year earlier",
        "display": {"scale": 1, "decimals": 1, "suffix": "%", "signed": True},
    },
    {
        "id": "hc_metro_phl", "label": "Philadelphia area", "for": ["health_jobs"],
        "series": "SMU42379806562000001", "params": {"units": "pc1", "observation_start": "1990-01-01"}, "freq": "m",
        "why": "The Philadelphia–Camden–Wilmington metro area (PA, NJ, DE, MD), 9th by population.",
        "group": "Metro areas", "panel": "group:hc_metros", "panel_title": "Health care and social assistance jobs, change from a year earlier",
        "display": {"scale": 1, "decimals": 1, "suffix": "%", "signed": True},
    },
    {
        "id": "hc_metro_phx", "label": "Phoenix area", "for": ["health_jobs"],
        "series": "SMU04380606562000001", "params": {"units": "pc1", "observation_start": "1990-01-01"}, "freq": "m",
        "why": "The Phoenix–Mesa–Chandler metro area (AZ), 10th by population.",
        "group": "Metro areas", "panel": "group:hc_metros", "panel_title": "Health care and social assistance jobs, change from a year earlier",
        "display": {"scale": 1, "decimals": 1, "suffix": "%", "signed": True},
    },
    {
        "id": "hc_metro_bos", "label": "Boston area", "for": ["health_jobs"],
        "series": "SMU25144606562000001", "params": {"units": "pc1", "observation_start": "1990-01-01"}, "freq": "m",
        "why": "The Boston–Cambridge–Newton metro area (MA, NH), 11th by population.",
        "group": "Metro areas", "panel": "group:hc_metros", "panel_title": "Health care and social assistance jobs, change from a year earlier",
        "display": {"scale": 1, "decimals": 1, "suffix": "%", "signed": True},
    },
    {
        "id": "health_jobs_ie", "label": "Riverside–San Bernardino area", "for": ["health_jobs"],
        "series": "SMU06401406562000001", "params": {"units": "pc1", "observation_start": "1990-01-01"}, "freq": "m",
        "why": "The Riverside–San Bernardino–Ontario metro area (CA), the Inland Empire, 12th by population.",
        "group": "Metro areas", "panel": "group:hc_metros", "panel_title": "Health care and social assistance jobs, change from a year earlier",
        "display": {"scale": 1, "decimals": 1, "suffix": "%", "signed": True},
    },
    {
        "id": "wti",
        "label": "Crude oil (WTI), dollars per barrel",
        "for": [],
        "series": "WTISPLC",
        "params": {"observation_start": "1946-01-01"},
        "freq": "m",
        "why": "Used to compute crude oil in today's dollars.",
    },
    {
        "id": "customs_duties",
        "label": "Customs duties collected",
        "for": [],
        "series": "B235RC1Q027SBEA",
        "params": {"observation_start": "1959-01-01"},
        "freq": "q",
        "why": "Used to compute the effective tariff rate.",
    },
    {
        "id": "goods_imports",
        "label": "Imports of goods",
        "for": [],
        "series": "A255RC1Q027SBEA",
        "params": {"observation_start": "1959-01-01"},
        "freq": "q",
        "why": "Used to compute the effective tariff rate.",
    },
    {
        "id": "gs3m",
        "label": "3-month Treasury yield, monthly average",
        "for": [],
        "series": "GS3M",
        "params": {"observation_start": "1981-09-01"},
        "freq": "m",
        "why": "Used to compute the 10-year minus 3-month spread.",
    },
    # Series read only by the live figures in article text (tools/figures.py), offered on no chart.
    # All tagged Public Domain: Citation Requested on FRED (checked Oct 30, 2026).
    # pay_level, rent_level and home_price_level also give the chart pages their levels for "Show it as" (chart.html
    # SHOW_AS), so they are kept from the series' first month (Nov 6); the article figures and household lines read
    # only 2019 on, so the longer history changes none of them.
    {"id": "pay_level", "label": "Average hourly earnings, production and nonsupervisory workers, dollars",
     "for": [], "series": "AHETPI", "params": {"observation_start": "1964-01-01"}, "freq": "m",
     "why": "Used for pay since 2019 in article text, and for hourly pay as paid, in today's dollars and as an index on its chart page."},
    {"id": "unemployed", "label": "Unemployed people, thousands", "for": [], "series": "UNEMPLOY",
     "params": {"observation_start": "2015-01-01"}, "freq": "m", "why": "Used for the unemployed count in article text."},
    {"id": "openings", "label": "Job openings, thousands (JOLTS)", "for": [], "series": "JTSJOL",
     "params": {"observation_start": "2000-12-01"}, "freq": "m", "why": "Used for openings per unemployed person in article text."},
    {"id": "hires_level", "label": "Hires, thousands (JOLTS)", "for": [], "series": "JTSHIL",
     "params": {"observation_start": "2015-01-01"}, "freq": "m", "why": "Used for the number of hires in article text."},
    {"id": "uempmean", "label": "Average weeks unemployed", "for": [], "series": "UEMPMEAN",
     "params": {"observation_start": "2015-01-01"}, "freq": "m", "why": "Used for search length in article text."},
    {"id": "long_term_share", "label": "Share of the unemployed out of work 27 weeks or more", "for": [], "series": "LNS13025703",
     "params": {"observation_start": "2015-01-01"}, "freq": "m", "why": "Used for long-term unemployment in article text."},
    {"id": "rent_level", "label": "CPI, rent of primary residence, index", "for": [], "series": "CUSR0000SEHA",
     "params": {"observation_start": "1981-01-01"}, "freq": "m",
     "why": "Used for rent since 2019 in article text, and for rent as reported and as an index on its chart page. The seasonally adjusted index begins in 1981."},
    {"id": "home_price_level", "label": "FHFA purchase-only house price index, level", "for": [], "series": "HPIPONM226S",
     "params": {"observation_start": "1991-01-01"}, "freq": "m",
     "why": "Used for home prices since 2019 on the home prices tile (Nov 6), and for home prices as reported and as an index on its chart page."},
    # Not seasonally adjusted levels for the "Has It Kept Up With Prices?" tool (Nov 8): BLS's own CPI Inflation
    # Calculator and BLS annual averages use the not seasonally adjusted CPI-U, these figures are never revised (seasonal
    # factors are, every February), and they reach back further. BLS series, all tagged Public Domain: Citation Requested
    # on FRED (checked Nov 8, 2026). Offered on no chart; read only by tools/build_articles.py for data/tool-prices.json.
    {"id": "cpi_nsa", "label": "CPI-U, all items, U.S. city average, not seasonally adjusted, index", "for": [],
     "series": "CPIAUCNS", "params": {"observation_start": "1913-01-01"}, "freq": "m",
     "why": "Prices in the Has It Kept Up With Prices? tool."},
    {"id": "rent_nsa", "label": "CPI-U, rent of primary residence, not seasonally adjusted, index", "for": [],
     "series": "CUUR0000SEHA", "params": {"observation_start": "1914-12-01"}, "freq": "m",
     "why": "Rent in the Has It Kept Up With Prices? tool."},
    {"id": "pay_nsa", "label": "Average hourly earnings, production and nonsupervisory workers, not seasonally adjusted, dollars",
     "for": [], "series": "CEU0500000008", "params": {"observation_start": "1964-01-01"}, "freq": "m",
     "why": "Pay in the Has It Kept Up With Prices? tool."},
    # Nov 19: not seasonally adjusted CPI components for "What's My Own Inflation Rate?" (tools/figures.py myrate_lines;
    # tools/build_articles.py writes each line's 12-month change onto the tool's mount). BLS series via FRED, public domain.
    # Only the 12-month change at the latest month with a reading a year earlier is used, so a short history is enough.
    # Car insurance and child care come from the car_insurance and child_care tiles (BLS API), not from here.
    {"id": "food_home_nsa", "label": "CPI-U, food at home, not seasonally adjusted, index", "for": [],
     "series": "CUUR0000SAF11", "params": {"observation_start": "2015-01-01"}, "freq": "m",
     "why": "Groceries in the What's My Own Inflation Rate? tool."},
    {"id": "food_away_nsa", "label": "CPI-U, food away from home, not seasonally adjusted, index", "for": [],
     "series": "CUUR0000SEFV", "params": {"observation_start": "2015-01-01"}, "freq": "m",
     "why": "Eating out in the What's My Own Inflation Rate? tool."},
    {"id": "elec_nsa", "label": "CPI-U, electricity, not seasonally adjusted, index", "for": [],
     "series": "CUUR0000SEHF01", "params": {"observation_start": "2015-01-01"}, "freq": "m",
     "why": "Electricity in the What's My Own Inflation Rate? tool."},
    {"id": "pipedgas_nsa", "label": "CPI-U, utility (piped) gas service, not seasonally adjusted, index", "for": [],
     "series": "CUUR0000SEHF02", "params": {"observation_start": "2015-01-01"}, "freq": "m",
     "why": "Natural gas in the What's My Own Inflation Rate? tool."},
    {"id": "water_nsa", "label": "CPI-U, water and sewer and trash collection services, not seasonally adjusted, index", "for": [],
     "series": "CUUR0000SEHG", "params": {"observation_start": "2015-01-01"}, "freq": "m",
     "why": "Water, sewer and trash in the What's My Own Inflation Rate? tool."},
    {"id": "phone_nsa", "label": "CPI-U, telephone services, not seasonally adjusted, index", "for": [],
     "series": "CUUR0000SEED", "params": {"observation_start": "2015-01-01"}, "freq": "m",
     "why": "Phone service in the What's My Own Inflation Rate? tool."},
    {"id": "gasoline_nsa", "label": "CPI-U, gasoline (all types), not seasonally adjusted, index", "for": [],
     "series": "CUUR0000SETB01", "params": {"observation_start": "2015-01-01"}, "freq": "m",
     "why": "Gasoline in the What's My Own Inflation Rate? tool."},
    {"id": "carrepair_nsa", "label": "CPI-U, motor vehicle maintenance and repair, not seasonally adjusted, index", "for": [],
     "series": "CUUR0000SETD", "params": {"observation_start": "2015-01-01"}, "freq": "m",
     "why": "Car repairs in the What's My Own Inflation Rate? tool."},
    {"id": "transit_nsa", "label": "CPI-U, public transportation, not seasonally adjusted, index", "for": [],
     "series": "CUUR0000SETG", "params": {"observation_start": "2015-01-01"}, "freq": "m",
     "why": "Buses, trains and flights in the What's My Own Inflation Rate? tool."},
    {"id": "medical_nsa", "label": "CPI-U, medical care, not seasonally adjusted, index", "for": [],
     "series": "CPIMEDNS", "params": {"observation_start": "2015-01-01"}, "freq": "m",
     "why": "Doctor, dentist and prescriptions in the What's My Own Inflation Rate? tool."},
    {"id": "apparel_nsa", "label": "CPI-U, apparel, not seasonally adjusted, index", "for": [],
     "series": "CPIAPPNS", "params": {"observation_start": "2015-01-01"}, "freq": "m",
     "why": "Clothing and shoes in the What's My Own Inflation Rate? tool."},
    {"id": "oer_nsa", "label": "CPI-U, owners' equivalent rent of residences, not seasonally adjusted, index", "for": [],
     "series": "CUUR0000SEHC", "params": {"observation_start": "2015-01-01"}, "freq": "m",
     "why": "The homeowner lines under the What's My Own Inflation Rate? results."},
    # Nov 19: two rates the tools start from. Federal Reserve Board series (H.15 and G.19) via FRED, public domain.
    {"id": "tbill_3mo", "label": "3-month Treasury yield, weekly average, investment basis, percent", "for": [],
     "series": "WGS3MO", "params": {"observation_start": "2024-01-01"}, "freq": "w",
     "why": "The Treasury bill button on the savings tool."},
    {"id": "car_loan_rate", "label": "Finance rate on 60-month new-car loans at commercial banks, percent", "for": [],
     "series": "RIFLPBCIANM60NM", "params": {"observation_start": "2015-01-01"}, "freq": "m",
     "why": "The car ownership tool's starting loan rate (published every third month; the other months are blank)."},
    # Levels kept only for "Show it as" on the chart pages (chart.html SHOW_AS), offered as no companion line (Nov 6):
    # each tile's own form is a change, and these are the levels it is the change of. BLS and BEA series, all tagged
    # Public Domain: Citation Requested on FRED (checked Nov 6, 2026).
    {"id": "core_cpi_index", "label": "CPI less food and energy, index", "for": [], "series": "CPILFESL",
     "params": {"observation_start": "1957-01-01"}, "freq": "m",
     "why": "Used for core inflation as reported and as an index on its chart page."},
    {"id": "payrolls_level", "label": "All employees, total nonfarm, thousands", "for": [], "series": "PAYEMS",
     "params": {"observation_start": "1939-01-01"}, "freq": "m",
     "why": "Used for total jobs as reported and as an index on the jobs added chart page."},
    {"id": "health_jobs_level", "label": "All employees, health care, thousands", "for": [], "series": "CES6562000101",
     "params": {"observation_start": "1990-01-01"}, "freq": "m",
     "why": "Used for health care jobs as reported and as an index on its chart page."},
    # Per-person views (Nov 22): the U.S. population for housing starts per 1,000 people; real GDP and real GDP per
    # person as a change from a year ago, in one shared panel under the growth chart (the gap is population growth);
    # median personal income, rebased with median household income below.
    {"id": "population_monthly", "label": "U.S. population, thousands", "for": [],
     "series": "POPTHM", "params": {"observation_start": "1959-01-01"}, "freq": "m",
     "why": "Used for housing starts per 1,000 people. BEA's monthly estimate of the U.S. population: the resident population plus armed forces stationed overseas."},
    {"id": "gdp_yoy", "label": "Real GDP, change from a year ago", "for": ["gdp"],
     "series": "GDPC1", "params": {"units": "pc1", "observation_start": "1948-01-01"}, "freq": "q",
     "why": "The whole economy's output, adjusted for inflation, against the same quarter a year earlier. Set against the per-person line, the gap between them is roughly how fast the population grew. Different scale: percent, year over year.",
     "panel": "group:gdp_per_person", "panel_title": "Change from a year ago", "display": {"scale": 1, "decimals": 1, "suffix": "%", "clip": [-10, 14]}},
    {"id": "gdp_per_person_yoy", "label": "Real GDP per person, change from a year ago", "for": ["gdp"],
     "series": "A939RX0Q048SBEA", "params": {"units": "pc1", "observation_start": "1948-01-01"}, "freq": "q",
     "why": "Real GDP divided by the population (BEA), against the same quarter a year earlier: whether output is growing faster than the number of people sharing it. Different scale: percent, year over year.",
     "panel": "group:gdp_per_person", "display": {"scale": 1, "decimals": 1, "suffix": "%"}},
    {"id": "median_personal_income", "label": "Median personal income, dollars", "for": [],
     "series": "MEPAINUSA672N", "params": {"observation_start": "1974-01-01"}, "freq": "a",
     "why": "Used for the per-person line on the median household income chart. Census Bureau, people 15 and older with income, in the same inflation-adjusted dollars as household income."},
    {"id": "gdp_real_level", "label": "Real gross domestic product, billions of chained 2017 dollars, at a yearly rate", "for": [],
     "series": "GDPC1", "params": {"observation_start": "1947-01-01"}, "freq": "q",
     "why": "Used for real GDP as reported, as an index and its change from a year ago on the economic growth chart page."},
    {"id": "eci_wages", "label": "Employment Cost Index, private wages and salaries, change from a year ago (not seasonally adjusted)",
     "for": [], "series": "CIU2020000000000I", "params": {"units": "pc1", "observation_start": "2002-01-01"}, "freq": "q",
     "why": "Used for the ECI line on the hourly pay page; not seasonally adjusted, as BLS headlines it."},
    {"id": "fafh_level", "label": "CPI, food away from home, index", "for": [], "series": "CUSR0000SEFV",
     "params": {"observation_start": "2018-01-01"}, "freq": "m", "why": "Used for restaurant prices in article text (Nov 2)."},
    {"id": "restaurant_jobs", "label": "All employees, food services and drinking places, thousands", "for": [],
     "series": "CES7072200001", "params": {"observation_start": "2018-01-01"}, "freq": "m",
     "why": "Used for restaurant employment in article text (Nov 2)."},
    # A second cut of the same item, priced in the same unit, drawn on the tile's own axis (Nov 2).
    {"id": "chicken_breast", "label": "Boneless chicken breast, as charged", "for": ["chicken"],
     "series": "APU0000FF1101", "params": {"observation_start": "2006-01-01"}, "freq": "m",
     "why": "The pricier cut: boneless and skinless, so none of the pound is bone. BLS has priced it since 2006."},
    {"id": "sirloin", "label": "Sirloin steak, as charged", "for": ["ground_beef"],
     "series": "APU0000703613", "params": {"observation_start": "1989-01-01"}, "freq": "m",
     "why": "The upscale cut: boneless USDA Choice sirloin steak. BLS has priced it since 1989."},
    # Other news employers, counted the same way as the newspaper tile (BLS productivity program, yearly,
    # thousands of jobs, self-employed included), so they share its axis.
    {"id": "periodical_jobs", "label": "Magazine and periodical publishers", "for": ["newspaper_jobs"],
     "series": "IPUJN51112W200000000", "params": {"observation_start": "1987-01-01"}, "freq": "a",
     "why": "Everyone employed by magazine, journal and newsletter publishers, counted the same way as the newspaper line. Most periodicals are not news publications."},
    {"id": "broadcast_jobs", "label": "Radio and TV broadcasting", "for": ["newspaper_jobs"],
     "series": "IPUJN5151W200000000", "params": {"observation_start": "1987-01-01"}, "freq": "a",
     "why": "Everyone employed by radio and TV stations and networks, counted the same way as the newspaper line: newsrooms, but also entertainment programming, ad sales and engineering. Cable networks such as CNN are not included."},
    # The minimum wage chart (Dec 25): how many hourly workers are paid the federal minimum or less, yearly since 1979.
    {
        "id": "min_wage_share",
        "label": "Hourly workers paid the federal minimum or less",
        "for": ["min_wage"],
        "series": "LEU0203127200A",
        "params": {"observation_start": "1979-01-01"},
        "freq": "a",
        "why": "The share of workers paid by the hour whose reported hourly pay was at or below the federal minimum, from the Bureau of Labor Statistics' household survey, yearly since 1979. It peaked at 15.1% in 1980 and 1981. Tips, overtime and commissions are not counted, so many of those below the minimum are tipped workers. Workers in states with a higher minimum are mostly above the federal one. Different scale: percent of hourly-paid workers.",
        "panel": "own", "panel_title": "Share of hourly-paid workers", "display": {"scale": 1, "decimals": 1, "suffix": "%"},
    },
]

# Derived series, computed here from the fetched data so the page never has to
# align two calendars. op: diff = a - b on matching dates; avg3 = trailing
# 3-period mean of a.
# ---------------------------------------------------------------------------
# Extra series used only for the "in household terms" line on each tile.
# Latest value only; each fails soft and the line it feeds drops that clause.
# ---------------------------------------------------------------------------
EXTRAS = [
    {"id": "median_home_price", "series": "MSPUS", "label": "Median sales price of houses sold",
     "params": {"observation_start": "2015-01-01"}},
    {"id": "card_rate", "series": "TERMCBCCALLNS", "label": "Average credit card interest rate, all accounts",
     "params": {"observation_start": "2015-01-01"}},
    {"id": "tbill_3m", "series": "DTB3", "label": "3-month Treasury bill",
     "params": {"observation_start": "2015-01-01"}},
    {"id": "labor_force", "series": "CLF16OV", "label": "Civilian labor force",
     "params": {"observation_start": "2015-01-01"}},
    {"id": "population", "series": "POPTHM", "label": "U.S. population",
     "params": {"observation_start": "2015-01-01"}},
    {"id": "gross_debt_dollars", "series": "FYGFDPUN", "label": "Federal debt held by the public, dollars",
     "params": {"observation_start": "2015-01-01"}},
    {"id": "nominal_gdp", "series": "GDP", "label": "Nominal GDP, billions, annual rate",
     "params": {"observation_start": "2015-01-01"}},
    # The deficit tile (FYFSGDA188S) divides by calendar-year GDP, so a fiscal year's share of GDP
    # appears only once that calendar year's GDP is complete, about four months after the year
    # closes. The dollar figure arrives in October; the household line reports it in the gap.
    {"id": "deficit_dollars", "series": "FYFSD", "label": "Federal surplus or deficit, millions of dollars, fiscal year",
     "params": {"observation_start": "2015-01-01"}},
    # FOMC Summary of Economic Projections, longer-run medians (quarterly; dated by meeting).
    {"id": "fomc_longrun_ffr", "series": "FEDTARMDLR", "label": "FOMC longer-run Fed funds rate, median",
     "params": {"observation_start": "2012-01-01"}},
    {"id": "fomc_longrun_unrate", "series": "UNRATEMDLR", "label": "FOMC longer-run unemployment rate, median",
     "params": {"observation_start": "2012-01-01"}},
]


def mortgage_payment(principal, rate_pct, years=30):
    r = rate_pct / 100 / 12
    n = years * 12
    return principal * r / (1 - (1 + r) ** -n)


def household_lines(tiles_out, companions_out, extras):
    """Attach {"text", "sources"} to each tile: the reading restated in household terms.
    Every figure comes from data already fetched; a missing input drops that clause, or the line."""
    T = {t["id"]: t for t in tiles_out}
    C = {c["id"]: c["observations"] for c in companions_out}
    X = extras
    EN = "\u2013"

    def cur(tid): return T[tid]["context"]["current"]["value"]
    def base(tid): return T[tid]["context"]["baseline_2015_19"]
    def year_ago(tid):
        ya = T[tid]["context"].get("year_ago"); return ya["value"] if ya else None
    def latest(cid): return C[cid][-1][1] if C.get(cid) else None
    def extra(eid): return X[eid]["value"] if eid in X else None
    def src(*eids): return [{"series": X[e]["series"], "url": X[e]["url"]} for e in eids if e in X]
    def money(v): return f"${v:,.0f}"
    def cents(v): return f"${v:,.2f}"
    def big(v):
        v = round(v / 1000) * 1000
        return f"{v / 1e6:.1f} million" if v >= 1e6 else f"{v:,.0f}"

    lines = {}
    try:
        lines["payrolls"] = (f"At this month's pace the economy adds about {big(12 * cur('payrolls') * 1000)} jobs a year. "
                             f"The 2015{EN}19 pace was about {big(12 * base('payrolls') * 1000)} a year.", [])
    except Exception: pass
    try:
        lf = extra("labor_force"); k = round(100 / cur("unemployment"))
        n = cur("unemployment") / 100 * lf * 1000 if lf else None
        txt = (f"About {n / 1e6:.1f} million people are looking for work, one in {k} of everyone in the labor force." if n
               else f"One in {k} of everyone in the labor force is looking for work.")
        lines["unemployment"] = (txt, src("labor_force"))
    except Exception: pass
    try:
        c, b = cur("claims"), base("claims"); pct = (c / b - 1) * 100
        lines["claims"] = (f"About {big(c)} people filed for unemployment benefits in an average week, "
                           f"{abs(pct):.0f}% {'below' if pct < 0 else 'above'} the 2015{EN}19 norm of about {big(b)}.", [])
    except Exception: pass
    try:
        # Pay against prices for the same month; the jobs report usually lands before that month's CPI.
        p, pd = cur("pay"), T["pay"]["context"]["current"]["date"]
        cpi_by_month = {month_key(d): v for d, v in T["cpi"]["observations"]}
        infl = cpi_by_month.get(month_key(pd))
        month = lambda d: datetime.strptime(d, "%Y-%m-%d").strftime("%B")
        if infl is not None:
            lead = f"In {month(pd)} pay was up {p:.1f}% from a year earlier and prices {infl:.1f}%"
        else:
            infl, cd = cur("cpi"), T["cpi"]["context"]["current"]["date"]
            lead = f"Pay in {month(pd)} was up {p:.1f}% from a year earlier; prices, last measured in {month(cd)}, were up {infl:.1f}%"
        real = ((1 + p / 100) / (1 + infl / 100) - 1) * 100
        lines["pay"] = (lead + (f", so an hour of work bought about {abs(real):.1f}% {'more' if real > 0 else 'less'} than a year before."
                                if abs(real) >= 0.05 else ", so an hour of work bought about what it did a year before."),
                        [{"series": "CPIAUCSL", "url": "https://fred.stlouisfed.org/series/CPIAUCSL"}])
    except Exception: pass
    try:
        # Health care's share of all jobs added over the same 12 months. The payrolls tile holds
        # monthly changes, so twelve of them, ending in the same month, sum to the 12-month change.
        h, hd = cur("health_jobs"), T["health_jobs"]["context"]["current"]["date"]
        pay_m = {month_key(d): v for d, v in T["payrolls"]["observations"]}
        def months_back(d, n):
            y, m = int(d[:4]), int(d[5:7])
            out = []
            for _ in range(n):
                out.append(f"{y:04d}-{m:02d}"); m -= 1
                if m == 0: y, m = y - 1, 12
            return out
        def total_12m(d):
            ks = months_back(d, 12)
            return sum(pay_m[k] for k in ks) if all(k in pay_m for k in ks) else None
        p = total_12m(hd)
        jobs = lambda v: f"{abs(round(v * 1000, -2)):,.0f}"
        mon = datetime.strptime(hd, "%Y-%m-%d").strftime("%B")
        if p is not None:
            if h > 0 and p > 0 and h <= p:
                txt = (f"Of the {jobs(p)} jobs the country added in the 12 months to {mon}, "
                       f"health care added {jobs(h)}, or {round(100 * h / p)}%.")
            elif h > 0 and p > 0:
                txt = (f"In the 12 months to {mon}, health care added {jobs(h)} jobs, more than the {jobs(p)} "
                       f"the whole country added, so every other industry together lost {jobs(h - p)}.")
            elif h > 0:
                txt = (f"In the 12 months to {mon}, health care added {jobs(h)} jobs while the country as a whole "
                       + (f"lost {jobs(p)}." if p < 0 else "added none."))
            else:
                txt = (f"In the 12 months to {mon}, health care " + (f"lost {jobs(h)} jobs" if h < 0 else "added no jobs")
                       + (f"; the country as a whole {'added' if p > 0 else 'lost'} {jobs(p)}." if p != 0
                          else "; the country's total was unchanged."))
            # The same share in 2015-19, from the averages of both 12-month changes.
            hb = [v for d, v in T["health_jobs"]["observations"] if "2015-01" <= d[:7] <= "2019-12"]
            pb = [total_12m(d) for d, _ in T["health_jobs"]["observations"] if "2015-01" <= d[:7] <= "2019-12"]
            if hb and pb and None not in pb and mean(pb) > 0:
                txt += f" In 2015{EN}19 its share was about {round(100 * mean(hb) / mean(pb))}%."
            lines["health_jobs"] = (txt, [{"series": "PAYEMS", "url": "https://fred.stlouisfed.org/series/PAYEMS"}])
    except Exception: pass
    try:
        # Newspaper jobs (yearly, thousands): the latest year against 2019 and against the series' peak.
        ob = [(d[:4], v) for d, v in T["newspaper_jobs"]["observations"]]
        yr, v = ob[-1]
        k = lambda x: f"{round(x) * 1000:,}"
        txt = f"In {yr} newspaper publishers employed about {k(v)} people"
        v19 = dict(ob).get("2019")
        if v19 is not None and yr > "2019":
            txt += (", about the same as in 2019." if round(v) == round(v19)
                    else f", {'down' if v < v19 else 'up'} from about {k(v19)} in 2019.")
        else:
            txt += "."
        py, pv = max(ob, key=lambda p: p[1])
        txt += (f" That is the most since {ob[0][0]}." if py == yr
                else f" The most since {ob[0][0]} was about {k(pv)}, in {py}.")
        lines["newspaper_jobs"] = (txt, [])
    except Exception: pass
    try:
        pl = latest("price_level")
        lines["cpi"] = (f"What cost $100 a year ago costs {cents(100 * (1 + cur('cpi') / 100))} now."
                        + (f" What cost $100 in 2019 costs {cents(pl)}." if pl else ""), [])
    except Exception: pass
    try:
        lines["core_cpi"] = (f"Leaving out food and energy, what cost $100 a year ago costs {cents(100 * (1 + cur('core_cpi') / 100))} now.", [])
    except Exception: pass
    try:
        # A round $1,000 rent, as electricity prices 1,000 kWh: a reference, not a typical rent.
        txt = f"Across all leases, a rent that was $1,000 a month a year ago is about {money(1000 * (1 + cur('rent') / 100))} now."
        rl, pl_ = C.get("rent_level") or [], C.get("pay_level") or []
        r19 = [v for d, v in rl if d.startswith("2019-")]
        p19 = [v for d, v in pl_ if d.startswith("2019-")]
        srcs = []
        if len(r19) == 12 and len(p19) == 12:
            r_up, p_up = (rl[-1][1] / mean(r19) - 1) * 100, (pl_[-1][1] / mean(p19) - 1) * 100
            txt += f" Since 2019 rents are up {r_up:.0f}% and hourly pay {p_up:.0f}%."
            srcs = [{"series": "AHETPI", "url": "https://fred.stlouisfed.org/series/AHETPI"}]
        lines["rent"] = (txt, srcs)
    except Exception: pass
    try:
        g = cur("gdp"); q = ((1 + g / 100) ** 0.25 - 1) * 100
        lines["gdp"] = (f"In the quarter itself the economy grew {q:.1f}%; \u201c{g:.1f}%\u201d is that pace continued for a full year.", [])
    except Exception: pass
    try:
        tb, cc = extra("tbill_3m"), extra("card_rate")
        lines["fed_funds"] = ("Money market funds and online savings follow it within days"
                              + (f" (3-month Treasury bills pay {tb:.1f}%)" if tb is not None else "") + "; credit cards within a statement"
                              + (f" (the average card charges {cc:.1f}%)" if cc is not None else "") + "; mortgages only through the 10-year yield.",
                              src("tbill_3m", "card_rate"))
    except Exception: pass
    try:
        sp = latest("mortgage_minus_ten")
        lines["ten_year"] = (f"Borrowing $1,000 for ten years costs the Treasury {money(10 * cur('ten_year'))} a year at this yield, "
                             f"{money(10 * base('ten_year'))} at the 2015{EN}19 average."
                             + (f" Mortgage rates run about {sp:.1f} points above it." if sp is not None else ""), [])
    except Exception: pass
    try:
        sf = latest("single_family_starts"); tot = cur("housing_starts")
        if sf is not None:
            lines["housing_starts"] = (f"At this pace, about {big(sf * 1000)} houses and {big((tot - sf) * 1000)} apartments get started in a year.", [])
    except Exception: pass
    try:
        mp = extra("median_home_price"); r = cur("mortgage"); ya = year_ago("mortgage"); b = base("mortgage")
        loan = 0.8 * mp if mp else 400000.0
        lead = f"On the median home sold ({money(mp)}), a mortgage with 20% down costs" if mp else "A $400,000 mortgage costs"
        lines["mortgage"] = (f"{lead} {money(mortgage_payment(loan, r))} a month at this rate"
                             + (f", {money(mortgage_payment(loan, ya))} at a year ago's rate" if ya else "")
                             + f", and {money(mortgage_payment(loan, b))} at the 2015{EN}19 average. Principal and interest only.",
                             src("median_home_price"))
    except Exception: pass
    try:
        # A round $400,000 house, as the rent line uses a round $1,000: a reference, not a typical price.
        txt = (f"Comparing each house with its own earlier sale, one that sold for $400,000 a year ago "
               f"would sell for about {money(round(400000 * (1 + cur('home_prices') / 100), -3))} now.")
        hl, pl_ = C.get("home_price_level") or [], C.get("pay_level") or []
        h19 = [v for d, v in hl if d.startswith("2019-")]
        p19 = [v for d, v in pl_ if d.startswith("2019-")]
        srcs = []
        if len(h19) == 12 and len(p19) == 12:
            h_up, p_up = (hl[-1][1] / mean(h19) - 1) * 100, (pl_[-1][1] / mean(p19) - 1) * 100
            txt += f" Since 2019 home prices are up {h_up:.0f}% and hourly pay {p_up:.0f}%."
            srcs = [{"series": "AHETPI", "url": "https://fred.stlouisfed.org/series/AHETPI"}]
        lines["home_prices"] = (txt, srcs)
    except Exception: pass
    try:
        # "1 in N" for the latest quarter, the series' peak and its low, all from the tile's own history.
        ob = T["mortgage_delinquency"]["observations"]
        hi_d, hi_v = max(ob, key=lambda o: o[1]); lo_d, lo_v = min(ob, key=lambda o: o[1])
        lines["mortgage_delinquency"] = (
            f"About 1 in {round(100 / cur('mortgage_delinquency'))} home loans on banks' books is at least a month behind. "
            f"At the peak, in {hi_d[:4]}, it was about 1 in {round(100 / hi_v)}; at the low, in {lo_d[:4]}, about 1 in {round(100 / lo_v)}.", [])
    except Exception: pass

    try:
        rc, ol = latest("receipts"), latest("outlays")
        d_ = cur("deficit")
        # the deficit tile is shown positive (see TILES): above zero is a deficit
        txt = (f"Of every dollar the government spent, about {round(d_ / ol * 100)}\u00a2 was borrowed." if ol and d_ > 0
               else f"The government took in more than it spent, a surplus of {-d_:.1f}% of GDP." if d_ <= 0 else "")
        if txt and d_ > 0:
            txt += f" The deficit was {d_:.1f}% of GDP; the 2015{EN}19 average was {base('deficit'):.1f}%."
        if txt:
            srcs = []
            # A newer fiscal year in dollars (FYFSD dates are fiscal-year ends) than the tile's share of GDP
            dd, fy_tile = X.get("deficit_dollars"), int(T["deficit"]["context"]["current"]["date"][:4])
            if dd and int(dd["date"][:4]) > fy_tile:
                fy, v, pv = int(dd["date"][:4]), dd["value"], dd.get("previous")
                def tril(m): return f"${abs(m) / 1e6:.2f} trillion"
                word = "deficit" if v < 0 else "surplus"
                txt += f" Fiscal {fy}'s {word} is already reported: {tril(v)}"
                if pv and int(pv["date"][:4]) == fy - 1 and v < 0 and pv["value"] < 0:
                    txt += f", {'up' if abs(v) > abs(pv['value']) else 'down'} from {tril(pv['value'])} in fiscal {fy - 1}"
                txt += f". As a share of GDP it appears here once full-year {fy} GDP is published, in early {fy + 1}."
                srcs = src("deficit_dollars")
            lines["deficit"] = (txt, srcs)
    except Exception: pass
    try:
        ig = latest("interest_gdp"); pop = extra("population"); gd = extra("gross_debt_dollars"); ng = extra("nominal_gdp")
        parts = []
        if gd and pop:
            parts.append(f"The debt held by the public comes to about {money(gd * 1e6 / (pop * 1000))} per person.")
        if ig is not None:
            parts.append(f"Interest on it costs about {ig:.1f}% of GDP a year" + (f", roughly {money(ig / 100 * ng * 1e9 / (pop * 1000))} per person." if pop and ng else "."))
        if parts:
            lines["debt"] = (" ".join(parts), src("gross_debt_dollars", "population", "nominal_gdp"))
    except Exception: pass
    try:
        tr = cur("trade"); pop = extra("population")
        if pop:
            lines["trade"] = (f"At this month's pace the country buys about {money(-tr * 1e6 * 12 / (pop * 1000))} more from abroad per person each year than it sells.", src("population"))
    except Exception: pass

    # What things cost: the price now, a year ago, and the 2019 average, which is also
    # restated in today's dollars (the price level, 2019 = 100, for the latest reading's month).
    def price_level_for(d):
        pl = C.get("price_level") or []
        by_month = {month_key(x): v for x, v in pl}
        return by_month.get(month_key(d), pl[-1][1] if pl else None)
    def average_in(tid, year):
        vals = [v for d, v in T[tid]["observations"] if d.startswith(f"{year}-")]
        return mean(vals) if vals else None
    def price(v): return cents(v) if v < 20 else money(v)
    cpi_src = [{"series": "CPIAUCSL", "url": "https://fred.stlouisfed.org/series/CPIAUCSL"}]
    price_lines = {   # tile id: (opening, how the 2019 figure is named, quantity)
        "gas": ("Filling a 15-gallon tank costs", "a tank", 15),
        "electricity": ("At this price, 1,000 kilowatt-hours cost", "the same 1,000 kilowatt-hours", 1000),
        "eggs": ("A dozen costs", "a dozen", 1),
        "milk": ("A gallon costs", "a gallon", 1),
        "ground_beef": ("A pound costs", "a pound", 1),
        "coffee": ("A pound costs", "a pound", 1),
        "natural_gas": ("At this price, 50 therms cost", "the same 50 therms", 50),
        "bread": ("A pound costs", "a pound", 1),
        "chicken": ("A pound costs", "a pound", 1),
    }
    price_lines.update({   # Farm prices (Nov 10): the same template, in the quantities a farm sells or buys
        "corn": ("At the Gulf, 1,000 bushels bring", "the same 1,000 bushels", 1000 / 39.3679),
        "soybeans": ("On Chicago futures, 1,000 bushels bring", "the same 1,000 bushels", 1000 / 36.7437),
        "wheat": ("At Kansas City, 1,000 bushels bring", "the same 1,000 bushels", 1000 / 36.7437),
        "cotton": ("At the world price, a 480-pound bale brings", "a bale", 4.8),
        "diesel": ("At the pump, 100 gallons cost", "the same 100 gallons", 100),
    })
    for tid, (opening, noun, qty) in price_lines.items():
        if tid not in T:
            continue
        try:
            now = qty * cur(tid)
            txt = f"{opening} {price(now)}"
            ya = year_ago(tid)
            if ya:
                ya *= qty
                txt += (f", up from {price(ya)} a year ago" if now > ya * 1.005 else
                        f", down from {price(ya)} a year ago" if now < ya * 0.995 else ", about the same as a year ago")
            txt += "."
            y19 = average_in(tid, 2019)
            if y19:
                y19 *= qty
                pl = price_level_for(T[tid]["context"]["current"]["date"])
                txt += f" In 2019 {noun} averaged {price(y19)}" + (f", about {price(y19 * pl / 100)} in today's dollars." if pl else ".")
            lines[tid] = (txt, cpi_src)
        except Exception: pass
    # A second cut, from its companion, when it is priced for the same month as the tile (Nov 2).
    other_cut = {   # tile id: (companion id, series, how the line names it)
        "chicken": ("chicken_breast", "APU0000FF1101", "Boneless breast runs"),
        "ground_beef": ("sirloin", "APU0000703613", "Sirloin steak runs"),
    }
    for tid, (cid, series, words) in other_cut.items():
        if tid not in lines or not C.get(cid):
            continue
        try:
            d, v = C[cid][-1]
            if month_key(d) != month_key(T[tid]["context"]["current"]["date"]):
                continue
            text, sources = lines[tid]
            lines[tid] = (text + f" {words} {price(v)} a pound.",
                          sources + [{"series": series, "url": f"https://fred.stlouisfed.org/series/{series}"}])
        except Exception: pass

    # Electric mile vs. gas mile (Nov 2): the year's fuel bill three ways, at the two tiles' latest prices.
    # Rounded to $10 as the Electric Vehicles article's worked example is; the hybrid is a round 50-mpg reference.
    try:
        g, e = T["gas"]["context"]["current"], T["electricity"]["context"]["current"]
        miles, mpg, mi_per_kwh, hybrid_mpg = 15000, 27.1, 3.5, 50
        gd, ed = to_date(g["date"]), to_date(e["date"])
        ten = lambda v: money(round(v / 10) * 10)
        lines["drive_cost"] = (
            f"At gasoline's {cents(g['value'])} a gallon (the week ending {gd.strftime('%B')} {gd.day}) and {e['value'] * 100:.1f}¢ "
            f"per kilowatt-hour ({ed.strftime('%B')}), driving 15,000 miles a year costs about {ten(miles / mpg * g['value'])} on gasoline "
            f"at 27.1 mpg, about {ten(miles / hybrid_mpg * g['value'])} in a 50-mpg hybrid, and about {ten(miles / mi_per_kwh * e['value'])} "
            f"on electricity at home at 3.5 miles per kilowatt-hour.",
            [{"series": "GASREGW", "url": "https://fred.stlouisfed.org/series/GASREGW"}])
    except Exception: pass

    # A Social Security check (Dec 10): what the standard Part B premium takes from the check now, and, once the
    # next COLA and premium are in the two typed tables but not yet paid, what arrives after both change.
    try:
        t = T["social_security"]
        d = t["context"]["current"]["date"]
        check = t["context"]["current"]["value"]
        net = dict(C["social_security_net"]).get(d) if C.get("social_security_net") else None
        if net is not None:
            prem = check - net
            txt = (f"Of a {money(check)} check in {to_date(d).strftime('%B %Y')}, {cents(prem)} goes to the standard "
                   f"Medicare Part B premium, leaving {money(net)}.")
            y = int(d[:4])
            nxt = y + 1
            cola = SS_COLA.get(y)                       # keyed by the year SSA lists; paid the following January
            if cola is not None and nxt in PART_B_PREMIUM and d[5:7] != "01":
                new_check = check * (1 + cola / 100)
                new_prem = min(PART_B_PREMIUM[nxt], prem + (new_check - check)) if PART_B_PREMIUM[nxt] > prem else PART_B_PREMIUM[nxt]
                dp = new_prem - prem
                txt += (f" In January {nxt} the {cola:g}% cost-of-living raise adds {money(new_check - check)} and the premium "
                        + (f"rises {cents(dp)}" if dp > 0.005 else f"falls {cents(-dp)}" if dp < -0.005 else "stays the same")
                        + f", so {money(new_check - new_prem)} arrives.")
            lines["social_security"] = (txt, [
                {"series": "SSA COLA table", "url": "https://www.ssa.gov/oact/cola/colaseries.html"},
                {"series": "CMS Part B premium", "url": "https://www.cms.gov/newsroom/fact-sheets/2027-medicare-parts-b-premiums-deductibles"}])
    except Exception: pass

    # The federal minimum wage (Dec 25): a full-time year's pay beside the latest poverty lines in the typed table.
    try:
        w = cur("min_wage")
        y = max(POVERTY_THRESHOLDS)
        one, four = POVERTY_THRESHOLDS[y][0], POVERTY_THRESHOLDS[y][3]
        lines["min_wage"] = (
            f"A full-time year at {cents(w)} an hour, 2,080 hours, pays {money(FULL_TIME_HOURS * w)} before taxes. "
            f"The poverty line in {y} was {money(one)} for one person under 65 and {money(four)} for a family of four.",
            [{"series": "Census poverty thresholds",
              "url": "https://www.census.gov/data/tables/time-series/demo/income-poverty/historical-poverty-thresholds.html"}])
    except Exception: pass

    # Openings per job seeker (Nov 3): the two counts behind the ratio, the ratio per 10 job seekers, the same month
    # a year earlier (exactly that month; none when it is missing, as October 2025 is), and the 2019 average.
    try:
        t = T["openings_ratio"]
        d = t["context"]["current"]["date"]
        r = t["context"]["current"]["value"]
        o, u = dict(C["openings"]).get(d), dict(C["unemployed"]).get(d)
        per10 = lambda v: int(v * 10 + 0.5)
        obs = dict((x, v) for x, v in t["observations"])
        ya = obs.get(f"{int(d[:4]) - 1}{d[4:]}")
        r19 = [v for x, v in t["observations"] if x.startswith("2019")]
        n, m = per10(r), (per10(ya) if ya is not None else None)
        month = f"{to_date(d).strftime('%B')} {d[:4]}"
        mil = lambda v: f"{v / 1000:.1f} million"
        if n == 10:
            count = "about one opening for every job seeker"
            unit = " for every 10"
        else:
            count = f"about {n} openings for every 10 job seekers"
            unit = ""
        if m is None:
            change = ""
        elif m == n:
            change = ", the same as a year earlier"
        else:
            change = f", {'up' if n > m else 'down'} from {m}{unit} a year earlier"
        text = f"In {month} there were {mil(o)} open jobs and {mil(u)} people looking for work, {count}{change}."
        if len(r19) == 12:
            text += f" In 2019 there were about {per10(sum(r19) / 12)}{unit}."
        lines["openings_ratio"] = (text, [{"series": "UNEMPLOY", "url": "https://fred.stlouisfed.org/series/UNEMPLOY"}])
    except Exception: pass

    # ---- Nov 8: the household lines for the tiles added behind "More numbers" and in Household finances.
    # Same rules as above: every figure comes from fetched data; a missing input drops the line.
    def cpi_same_month(tid):
        d = T[tid]["context"]["current"]["date"]
        return {month_key(x): v for x, v in T["cpi"]["observations"]}.get(month_key(d)) if "cpi" in T else None
    def updown(v, up="up", down="down"): return up if v >= 0 else down
    try:
        v, b = cur("prime_age_employment"), base("prime_age_employment")
        txt = f"About {round(v)} of every 100 people aged 25 to 54 have a job."
        if b is not None:
            txt += f" In 2015{EN}19 it was about {round(b)}."
        lines["prime_age_employment"] = (txt, [])
    except Exception: pass
    try:
        v = cur("sahm_rule")
        where = ("at its low of the past year" if round(v, 2) <= 0
                 else f"{v:.2f} points above its low of the past year")
        lines["sahm_rule"] = (f"Unemployment's three-month average is {where}; "
                              f"the line that has come with recessions is 0.50.", [])
    except Exception: pass
    for tid in ("medical_care", "car_insurance", "child_care", "used_cars"):
        try:
            v = cur(tid)
            if tid == "car_insurance":
                txt = f"A policy that cost $1,500 a year ago costs about ${round(1500 * (1 + v / 100), -1):,.0f} now."
            elif tid == "child_care":
                txt = f"Care that cost $1,000 a month a year ago costs about ${round(1000 * (1 + v / 100)):,.0f} now."
            elif tid == "used_cars":
                txt = f"A used car that sold for $25,000 a year ago would sell for about ${round(25000 * (1 + v / 100), -2):,.0f} now."
            else:
                txt = f"Medical care that cost $100 a year ago costs ${100 + v:,.2f} now."
            c = cpi_same_month(tid)
            if c is not None:
                txt += f" Prices overall rose {c:.1f}% over the same 12 months." if c >= 0 else f" Prices overall fell {abs(c):.1f}% over the same 12 months."
            lines[tid] = (txt, [{"series": "CPIAUCSL", "url": "https://fred.stlouisfed.org/series/CPIAUCSL"}] if c is not None else [])
        except Exception: pass
    try:
        v = cur("real_retail")
        txt = (f"After taking out inflation, shoppers spent {abs(v):.1f}% {updown(v, 'more', 'less')} in stores and restaurants "
               f"than a year earlier." if abs(v) >= 0.05 else
               "After taking out inflation, shoppers spent about what they did a year earlier in stores and restaurants.")
        b = base("real_retail")
        if b is not None:
            txt += f" The 2015{EN}19 average was {b:+.1f}% a year."
        lines["real_retail"] = (txt, [])
    except Exception: pass
    try:
        v, b = cur("productivity_growth"), base("productivity_growth")
        txt = f"An hour of work produced {abs(v):.1f}% {updown(v, 'more', 'less')} than a year earlier."
        if b is not None:
            txt += f" In 2015{EN}19 it grew about {b:.1f}% a year."
        lines["productivity_growth"] = (txt, [])
    except Exception: pass
    try:
        v, b = cur("saving_rate"), base("saving_rate")
        txt = f"Households saved about {round(v)}¢ of every dollar left after taxes."
        if b is not None:
            txt += f" In 2015{EN}19 it was about {round(b)}¢."
        lines["saving_rate"] = (txt, [])
    except Exception: pass
    try:
        v, b = cur("card_delinquency"), base("card_delinquency")
        mx = T["card_delinquency"]["context"]["max"]
        txt = f"About 1 in {round(100 / v)} dollars owed on bank credit cards is at least a month behind."
        txt += f" At the peak, in {mx['date'][:4]}, it was about 1 in {round(100 / mx['value'])}"
        txt += f"; in 2015{EN}19, about 1 in {round(100 / b)}." if b else "."
        lines["card_delinquency"] = (txt, [])
    except Exception: pass
    try:
        v = cur("debt_payments")
        mx = T["debt_payments"]["context"]["max"]
        txt = f"Mortgage and consumer-loan payments take about {round(v)}¢ of every dollar left after taxes."
        txt += f" The most since 2005 was about {round(mx['value'])}¢, in {mx['date'][:4]}."
        lines["debt_payments"] = (txt, [])
    except Exception: pass
    try:
        ob = T["median_income"]["observations"]
        y, v = ob[-1][0][:4], ob[-1][1]
        v19 = dict((d[:4], x) for d, x in ob).get("2019")
        txt = f"Half of households took in more than ${round(v, -1):,.0f} in {y} and half less."
        if v19 is not None and y > "2019":
            txt += f" In 2019 the middle household took in ${round(v19, -1):,.0f} in {y} dollars."
        lines["median_income"] = (txt, [])
    except Exception: pass
    try:
        v, b = cur("effective_tariff"), base("effective_tariff")
        txt = f"Tariffs collected came to about {v:.1f}¢ on every dollar of goods brought into the country."
        if b is not None:
            txt += f" In 2015{EN}19 it was about {b:.1f}¢."
        lines["effective_tariff"] = (txt, [])
    except Exception: pass
    try:
        v, b = cur("interest_share"), base("interest_share")
        txt = f"Of every dollar the federal government took in, about {round(v)}¢ went to interest on its debt."
        if b is not None:
            txt += f" In 2015{EN}19 it was about {round(b)}¢."
        lines["interest_share"] = (txt, [])
    except Exception: pass
    try:
        v = cur("dollar")
        if abs(v) < 0.05:
            txt = "The dollar buys about as much foreign currency as a year earlier."
        else:
            txt = (f"The dollar buys {abs(v):.1f}% {updown(v, 'more', 'less')} foreign currency than a year earlier, "
                   f"which makes imports and trips abroad {updown(v, 'cheaper', 'dearer')} and exports {updown(v, 'dearer', 'cheaper')}.")
        lines["dollar"] = (txt, [])
    except Exception: pass

    # Farm prices (Nov 10): the two indexes, as a change from a year ago, then the change the year before.
    farm_index = {"cattle": "Fed cattle sold for", "fertilizer": "Nitrogen fertilizer makers were paid"}
    for tid, opening in farm_index.items():
        if tid not in T:
            continue
        try:
            v, ya = cur(tid), year_ago(tid)
            txt = (f"{opening} about the same as a year earlier" if abs(v) < 0.5 else
                   f"{opening} {abs(v):.1f}% {updown(v, 'more', 'less')} than a year earlier")
            if ya is not None:
                txt += (", after little change the year before." if abs(ya) < 0.5 else
                        f", after {'a rise' if ya > 0 else 'a fall'} of {abs(ya):.1f}% the year before.")
            else:
                txt += "."
            lines[tid] = (txt, [])
        except Exception: pass

    for t in tiles_out:
        if t["id"] in lines:
            text, sources = lines[t["id"]]
            t["household"] = {"text": text, "sources": sources}


# ---- "In short": one plain paragraph per section, from the same figures the tiles show -------------------------
# Templates, not prose: every number is a tile's current reading or its rank in its own history, and the only words
# that are not numbers are the connectives ("but", "and well above"). No adjectives of judgment ("soaring", "healthy").
# A missing input drops its clause; a section with nothing to say gets no paragraph. Shown under each section heading
# on the almanac (data/series.json "summaries").

def rank_words(pct_below, higher_word="higher", lower_word="lower"):
    """"higher than in three-quarters of months", from a percentile, in the fractions people say; None near the middle."""
    p = pct_below
    if p is None: return None
    if 40 <= p <= 60: return "near the middle of its history"
    hi = p >= 50
    share = p if hi else 100 - p
    frac = ("nearly all" if share >= 97 else "nine-tenths" if share >= 88 else "seven-eighths" if share >= 85 else
            "four-fifths" if share >= 78 else "three-quarters" if share >= 70 else "two-thirds" if share >= 63 else "most")
    return f"{higher_word if hi else lower_word} than in {frac}" + ("" if frac == "nearly all" else " of")


def section_summaries(tiles_out):
    T = {t["id"]: t for t in tiles_out}
    EN = "\u2013"
    def ctx(tid):
        t = T[tid]; return t.get("context_real") if t["display"].get("adjust") and t.get("context_real") else t["context"]
    def cur(tid): return ctx(tid)["current"]["value"]
    def since(tid): return str(ctx(tid)["since"])[:4]
    def noun(tid): return {"a": "years", "q": "quarters", "w": "weeks", "d": "days"}.get(T[tid]["freq"], "months")
    def rank(tid, hi="higher", lo="lower"):
        r = rank_words(ctx(tid)["percentile_below"], hi, lo)
        if r is None or r.startswith("near"): return r
        return f"{r} {noun(tid)}" if r.endswith("nearly all") else f"{r} {noun(tid)} since {since(tid)}"
    def record(tid):
        c = ctx(tid); return "the highest on record" if c.get("highest_since") is None else "the lowest on record" if c.get("lowest_since") is None else None
    def lowest_since_year(tid):
        c = ctx(tid); v = c.get("lowest_since"); return (str(v)[:4] if v and int(str(v)[:4]) < int(since(tid)) + 200 and int(str(v)[:4]) <= int(c["current"]["date"][:4]) - 1 else None)
    def highest_since_year(tid):
        c = ctx(tid); v = c.get("highest_since"); return (str(v)[:4] if v and int(str(v)[:4]) <= int(c["current"]["date"][:4]) - 1 else None)
    def month(tid):
        d = ctx(tid)["current"]["date"]; return datetime.strptime(d[:7], "%Y-%m").strftime("%B")
    def pct(v, nd=1): return f"{v:.{nd}f}%"
    out = {}

    # Jobs
    try:
        cl = []
        p = cur("payrolls"); r = rank("payrolls", "more", "fewer")
        hiring = f"{abs(p) * 1000:,.0f} jobs {'added' if p >= 0 else 'lost'} in {month('payrolls')}" + (f", {r}" if r else "")
        slow = ctx("payrolls")["percentile_below"] < 40
        cl.append(("Hiring is slow (" if slow else "Hiring is steady (" if ctx("payrolls")["percentile_below"] <= 60 else "Hiring is strong (") + hiring + ")")
        losing = []
        ls = lowest_since_year("claims"); rc = record("claims")
        if rc: losing.append(f"new jobless claims are {rc}")
        elif ls: losing.append(f"new jobless claims are the lowest since {ls}")
        else:
            r = rank("claims"); losing.append(f"new jobless claims are {r}" if r else f"new jobless claims are {cur('claims') / 1000:,.0f},000 a week")
        r = rank("unemployment")
        losing.append(f"unemployment, at {pct(cur('unemployment'))}, is {r}" if r else f"unemployment is {pct(cur('unemployment'))}")
        few = ctx("claims")["percentile_below"] < 40 and ctx("unemployment")["percentile_below"] < 40
        text = cl[0] + (" but few people are losing work: " if slow and few else "; " if few else " and ") + losing[0] + ", and " + losing[1] + "."
        if "openings_ratio" in T:
            o = cur("openings_ratio"); text += f" There are about {round(o * 10)} openings for every 10 people looking."
        if "pay" in T and "cpi" in T:
            pay, cpi = cur("pay"), cur("cpi"); gap = pay - cpi
            text += f" Pay is up {pct(pay)} from a year ago, " + ("a little behind prices." if -1 <= gap < -0.2 else "well behind prices." if gap < -1 else "about even with prices." if gap <= 0.2 else "a little ahead of prices." if gap <= 1 else "well ahead of prices.")
        if "health_jobs" in T and T["health_jobs"].get("household"):
            import re as _re
            m = _re.search(r"health care added [\d,]+, or (\d+)%", T["health_jobs"]["household"]["text"])
            if m:
                sh = int(m.group(1)); words = "three-quarters" if sh >= 72 else "two-thirds" if sh >= 62 else "half" if sh >= 45 else "a third" if sh >= 28 else None
                if words: text += f" {words.capitalize()} of the year's new jobs were in health care."
        out["Jobs"] = text
    except Exception as e:
        print(f"summary Jobs skipped: {e}", file=sys.stderr, flush=True)

    # Prices
    try:
        c, b = cur("cpi"), ctx("cpi")["baseline_2015_19"]; r = rank("cpi")
        ratio = c / b if b else None
        mult = ("more than double" if ratio and ratio >= 2 else "about double" if ratio and ratio >= 1.8 else "well above" if ratio and ratio >= 1.3 else "about" if ratio and 0.8 <= ratio <= 1.2 else "below" if ratio else None)
        text = f"Inflation is {pct(c)}" + (f", {r}" if r else "") + (f" and {mult} the 2015{EN}19 average" if mult else "") + "; "
        r2 = rank("core_cpi"); text += f"leaving out food and energy it is {pct(cur('core_cpi'))}" + (f", {r2}" if r2 else "") + "."
        if "rent" in T:
            rr = rank("rent"); prev = T["rent"]["context"].get("year_ago"); rv = cur("rent")
            slower = prev and rv < prev["value"] - 0.5
            text += f" Rent is rising {'more slowly than it was, ' if slower else ''}{pct(rv)} a year" + (f", {rr}" if rr else "") + "."
        out["Prices"] = text
    except Exception as e:
        print(f"summary Prices skipped: {e}", file=sys.stderr, flush=True)

    # Growth & rates
    try:
        g = cur("gdp"); r = rank("gdp", "faster", "slower")
        text = f"The economy grew at a {pct(g)} annual pace last quarter" + (f", {r}" if r else "") + "."
        ff = cur("fed_funds"); rf = rank("fed_funds"); ty = cur("ten_year"); hs = highest_since_year("ten_year"); rt = record("ten_year") or (f"the highest since {hs}" if hs else rank("ten_year"))
        if rf and r and rf == r: rf = "near the middle too" if rf.startswith("near") else rf
        text += f" The Fed's rate, {pct(ff, 2)}, is " + (rf if rf else "unchanged") + (", but" if rt and ("highest" in rt or "lowest" in rt) else ", and") + f" the 10-year Treasury yield, {pct(ty, 2)}, is {rt}, which is what sets mortgage rates."
        out["Growth & rates"] = text
    except Exception as e:
        print(f"summary Growth skipped: {e}", file=sys.stderr, flush=True)

    # Housing
    try:
        hs_ = cur("housing_starts"); r = rank("housing_starts")
        text = f"Builders started homes at a {hs_ / 1000:.2f} million-a-year pace in {month('housing_starts')}" + (f", {r}" if r else "") + "."
        m = cur("mortgage"); rm = rank("mortgage"); b = ctx("mortgage")["baseline_2015_19"]
        text += f" The 30-year mortgage rate, {pct(m, 2)}, " + (f"is {rm}" if rm else "") + (f" and well above the {pct(b)} of 2015{EN}19" if b and m - b >= 1.5 else f" and above the {pct(b)} of 2015{EN}19" if b and m - b >= 0.5 else "")
        hh = T["mortgage"].get("household", {}).get("text", "")
        import re as _re
        mm = _re.search(r"costs (\$[\d,]+) a month at this rate.*?(\$[\d,]+) at the 2015", hh)
        if mm: text += f": the payment on the median home is about {mm.group(1)} a month, against {mm.group(2)} at the 2015{EN}19 rate"
        text += "."
        # Nov 6: home prices and delinquency, each its own clause so either can drop alone.
        if "home_prices" in T:
            try:
                hp = cur("home_prices")
                rh = rank("home_prices", "faster", "slower") if hp > 0 else rank("home_prices")
                text += (f" Home prices were {'up' if hp >= 0 else 'down'} {pct(abs(hp))} from a year earlier in {month('home_prices')}"
                         + (f", {rh}" if rh else "") + ".")
            except Exception as e:
                print(f"summary Housing: home prices skipped: {e}", file=sys.stderr, flush=True)
        if "mortgage_delinquency" in T:
            try:
                dq = cur("mortgage_delinquency"); rd_ = rank("mortgage_delinquency")
                qn = ["first", "second", "third", "fourth"][(int(ctx("mortgage_delinquency")["current"]["date"][5:7]) - 1) // 3]
                text += (f" At banks, {pct(dq, 2)} of home loans were at least a month behind in the {qn} quarter"
                         + (f", {rd_}" if rd_ else "") + ".")
            except Exception as e:
                print(f"summary Housing: delinquency skipped: {e}", file=sys.stderr, flush=True)
        out["Housing"] = text
    except Exception as e:
        print(f"summary Housing skipped: {e}", file=sys.stderr, flush=True)

    # Household finances (Nov 8): each clause its own try, so any one can drop alone.
    try:
        parts = []
        try:
            v = cur("saving_rate"); r = rank("saving_rate")
            parts.append(f"Households saved {pct(v)} of their after-tax income in {month('saving_rate')}" + (f", {r}" if r else "") + ".")
        except Exception as e:
            print(f"summary Household: saving skipped: {e}", file=sys.stderr, flush=True)
        try:
            v = cur("card_delinquency"); r = rank("card_delinquency")
            qn = ["first", "second", "third", "fourth"][(int(ctx("card_delinquency")["current"]["date"][5:7]) - 1) // 3]
            parts.append(f"At banks, {pct(v, 2)} of credit card balances were at least a month behind in the {qn} quarter" + (f", {r}" if r else "") + ".")
        except Exception as e:
            print(f"summary Household: cards skipped: {e}", file=sys.stderr, flush=True)
        try:
            v = cur("debt_payments"); r = rank("debt_payments")
            parts.append(f"Mortgage and loan payments took {pct(v)} of after-tax income" + (f", {r}" if r else "") + ".")
        except Exception as e:
            print(f"summary Household: payments skipped: {e}", file=sys.stderr, flush=True)
        try:
            v = cur("median_income"); y = ctx("median_income")["current"]["date"][:4]
            rc = record("median_income"); r = rc or rank("median_income")
            parts.append(f"The middle household took in ${v:,.0f} in {y}" + (f", {r}" if r else "") + ".")
        except Exception as e:
            print(f"summary Household: income skipped: {e}", file=sys.stderr, flush=True)
        try:   # Dec 10: the check's buying power, ranked in today's dollars (ctx is context_real for this tile)
            v = T["social_security"]["context"]["current"]["value"]; r = rank("social_security", "more", "less")
            if r:
                parts.append(f"A Social Security check raised only by its cost-of-living adjustments came to ${v:,.0f} in {month('social_security')}; "
                             f"after inflation it bought {r}.")
        except Exception as e:
            print(f"summary Household: social security skipped: {e}", file=sys.stderr, flush=True)
        if parts:
            out["Household finances"] = " ".join(parts)
    except Exception as e:
        print(f"summary Household skipped: {e}", file=sys.stderr, flush=True)

    # Government and trade
    try:
        d = cur("deficit"); rd = rank("deficit", "larger", "smaller"); fy = ctx("deficit")["current"]["date"][:4]
        text = f"The federal deficit was {pct(d)} of GDP in fiscal {fy}" + (f", {rd}" if rd else "") + "; "
        dv = cur("debt"); rec_d = record("debt"); near = ctx("debt")["percentile_below"] >= 95
        text += f"the debt, at {dv:.0f}% of GDP, is " + ("at its record" if rec_d == "the highest on record" else "near its record" if near else (rank("debt") or "")) + "; "
        tv = cur("trade"); rec_t = record("trade"); tm = month("trade")
        text += f"the trade deficit, ${abs(tv) / 1000:.1f} billion in {tm}, is " + ("the widest on record" if rec_t == "the lowest on record" else (rank("trade", "narrower", "wider") or "")) + "."
        out["Government and trade"] = text
    except Exception as e:
        print(f"summary Government skipped: {e}", file=sys.stderr, flush=True)

    # What things cost
    try:
        goods = [("ground_beef", "ground beef"), ("coffee", "coffee"), ("eggs", "eggs"), ("milk", "milk"), ("bread", "bread"), ("chicken", "chicken"), ("natural_gas", "natural gas"), ("electricity", "electricity")]
        high, low, ordinary = [], [], []
        for tid, name in goods:
            if tid not in T: continue
            pb = ctx(tid)["percentile_below"]
            (high if pb >= 85 else low if pb <= 15 else ordinary).append(name)
        def lst(xs): return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]
        parts = []
        if high: parts.append(f"{lst(high)} {'are' if len(high) > 1 else 'is'} near the highest {'they have' if len(high) > 1 else 'it has'} ever been")
        if "gas" in T:
            gp = cur("gas"); ya = T["gas"]["context"].get("year_ago"); pb = ctx("gas")["percentile_below"]
            word = "high" if pb >= 70 else "low" if pb <= 30 else "ordinary"
            parts.append(f"gasoline is {word} (${gp:.2f}" + (f", {'up' if ya and gp > ya['value'] else 'down'} from ${ya['value']:.2f} a year ago" if ya and abs(gp - ya['value']) >= 0.05 else "") + ")")
        if low: parts.append(f"{lst(low)} {'are' if len(low) > 1 else 'is'} near the lowest {'they have' if len(low) > 1 else 'it has'} been")
        if ordinary: parts.append(f"{lst(ordinary)} {'are' if len(ordinary) > 1 else 'is'} ordinary")
        text = "After inflation, " + lst(parts) + "." if parts else ""
        if "drive_cost" in T:
            share = cur("drive_cost")
            frac = "about a quarter" if share < 30 else "about a third" if share < 40 else "about half" if share < 60 else "about two-thirds" if share < 75 else "about as much as"
            text += f" Driving a mile on home electricity costs {frac} {'of ' if frac != 'about as much as' else ''}driving it on gasoline."
        if text: out["What things cost"] = text
    except Exception as e:
        print(f"summary What things cost skipped: {e}", file=sys.stderr, flush=True)

    # Farm prices (Nov 10): the crop prices and diesel after inflation, by the same bins, then the two indexes.
    try:
        goods = [("corn", "corn"), ("soybeans", "soybeans"), ("wheat", "wheat"), ("cotton", "cotton"), ("diesel", "diesel")]
        high, low, ordinary = [], [], []
        for tid, name in goods:
            if tid not in T: continue
            pb = ctx(tid)["percentile_below"]
            (high if pb >= 85 else low if pb <= 15 else ordinary).append(name)
        def lst(xs): return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]
        def be(xs): return "are" if len(xs) > 1 else "is"
        parts = []
        if high: parts.append(f"{lst(high)} {be(high)} near the highest since {since(high[0]) if len(high) == 1 else 'their records here began'}")
        if low: parts.append(f"{lst(low)} {be(low)} near the lowest since {since(low[0]) if len(low) == 1 else 'their records here began'}")
        if ordinary: parts.append(f"{lst(ordinary)} {be(ordinary)} ordinary")
        text = ("After inflation, " + lst(parts) + ".") if parts else ""
        idx = []
        for tid, name in (("cattle", "cattle prices"), ("fertilizer", "nitrogen fertilizer")):
            if tid not in T: continue
            v = cur(tid)
            idx.append(f"{name} {'are' if tid == 'cattle' else 'is'} " + ("about where they were a year ago" if tid == "cattle" and abs(v) < 0.5 else
                       "about where it was a year ago" if abs(v) < 0.5 else f"{'up' if v > 0 else 'down'} {abs(v):.1f}% from a year ago"))
        if idx:
            sent = lst(idx)
            text += (" " if text else "") + sent[0].upper() + sent[1:] + "."
        if text: out["Farm prices"] = text
    except Exception as e:
        print(f"summary Farm prices skipped: {e}", file=sys.stderr, flush=True)
    return out


# ---- "In short" for the home page (Nov 6): four readings in a fixed order, from the same figures the tiles show ----------
# Same rules as section_summaries(): templates only, never a model. Every number is a tile's current reading (formatted as
# the tile formats it), its period, or its rank in its own history; the only other words are connectives and the fixed
# bins below. Fixed set and order: prices against pay, unemployment, the 30-year mortgage rate. A missing input drops its
# clause and its row; nothing at all means no "home" key, and the page shows no In short. Written to
# data/series.json summaries.home: the desktop paragraph as text and figure segments, and one clause per phone row.

def _half_up(x, nd):
    """x rounded to nd decimals the way the pages round (half away from zero, on the shortest decimal form)."""
    from decimal import Decimal, ROUND_HALF_UP
    q = Decimal(repr(abs(x))).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP)
    return float(q) * (-1 if x < 0 else 1)


def tile_share(pct_below):
    """The whole percent a tile's sentence prints ("Higher than 67% of months"): the share of the history below the
    reading, or above it for a reading in the lower half, kept between 1 and 99 (as contextSentence in index.html)."""
    v = pct_below if pct_below >= 50 else 100 - pct_below
    return int(min(99, max(1, _half_up(v, 0))))


# The share in words. Every band is true of every share in it: the bare fraction only at the whole percent nearest it
# (67, 75, 80, 90), "about" only from four points under it, "nearly" only within three points under it, "more than"
# only above it. So 63% is "about two-thirds" and 78% "more than three-quarters", never "four-fifths". Shares from 40%
# to 60% of the history never get here: they read "near the middle of its history".
FRACTION_WORDS = [            # (lowest share, highest share, words), shares as the whole percents the tiles print
    (60, 62, "more than half"),
    (63, 66, "about two-thirds"),
    (67, 67, "two-thirds"),
    (68, 71, "more than two-thirds"),
    (72, 74, "nearly three-quarters"),
    (75, 75, "three-quarters"),
    (76, 79, "more than three-quarters"),
    (80, 80, "four-fifths"),
    (81, 86, "more than four-fifths"),
    (87, 89, "nearly nine-tenths"),
    (90, 90, "nine-tenths"),
    (91, 96, "more than nine-tenths"),
    (97, 99, "nearly all"),
]


def fraction_words(share):
    for lo, hi, words in FRACTION_WORDS:
        if lo <= share <= hi:
            return words
    return None


def home_summary(tiles_out, today=None):
    """{"paragraph": [segment, …], "rows": {id: clause}, "order": [ids]} or None. A segment is a string or a figure,
    {"t": "3.7%", "id": "cpi", "name": "Inflation, 3.7%"}, which the page sets in bold as a link to that chart."""
    today = today or date.today()
    T = {t["id"]: t for t in tiles_out}
    EN = "–"
    MONTHS_LONG = ["January", "February", "March", "April", "May", "June", "July", "August", "September",
                   "October", "November", "December"]
    MONTHS = [m[:3] for m in MONTHS_LONG]

    def ctx(tid):
        return T[tid]["context"]                      # none of the four is a price tile, so never today's dollars

    def val(tid, v=None):
        d = T[tid]["display"]
        v = ctx(tid)["current"]["value"] if v is None else v
        nd = d.get("decimals", 0)
        return f"{abs(_half_up(v / (d.get('scale') or 1), nd)):.{nd}f}{d.get('suffix', '')}"

    def when(tid):
        """The reading's period: "September" (or "September 2025" when it is not this year), "Nov 5" for a week."""
        s = ctx(tid)["current"]["date"]
        y, m, dd = int(s[:4]), int(s[5:7]), int(s[8:10])
        if T[tid]["freq"] in ("w", "d"):
            return f"{MONTHS[m - 1]} {dd}" + (f", {y}" if y != today.year else "")
        return MONTHS_LONG[m - 1] + (f" {y}" if y != today.year else "")

    def noun(tid):
        return {"a": "years", "q": "quarters", "w": "weeks", "d": "days"}.get(T[tid]["freq"], "months")

    def rank(tid, hi_word, lo_word, hi_rec, lo_rec):
        """("rank words", where) with where in "high", "low", "middle", "record"."""
        c = ctx(tid)
        p = c["percentile_below"]
        if p >= 50 and c.get("highest_since") is None:
            return hi_rec, "record"
        if p < 50 and c.get("lowest_since") is None:
            return lo_rec, "record"
        if 40 <= p <= 60:
            return "near the middle of its history", "middle"
        words = fraction_words(tile_share(p))
        since = str(c["since"])[:4]
        of = " " if words == "nearly all" else " of "
        return f"{hi_word if p >= 50 else lo_word} than in {words}{of}{noun(tid)} since {since}", ("high" if p >= 50 else "low")

    def fig(tid, text, name):
        return {"t": text, "id": tid, "name": name}

    def cap(s):
        return s[:1].upper() + s[1:]

    sentences, rows, order = [], {}, []

    # 1. Prices, then pay against prices (one sentence when both are here)
    prices = None
    try:
        v = ctx("cpi")["current"]["value"]
        shown = _half_up(v, T["cpi"]["display"].get("decimals", 1))
        if shown > 0:
            r, _ = rank("cpi", "a faster rise", "a slower rise", "the fastest rise on record", "the slowest rise on record")
            r = r if not r.startswith("near") else "a rise near the middle of its history"
            prices = [f"prices in {when('cpi')} were ", fig("cpi", val("cpi"), f"Inflation, {val('cpi')}"), f" higher than a year earlier, {r}"]
        elif shown < 0:                                      # prices falling: "a fall larger than in …"
            r, _ = rank("cpi", "a fall smaller", "a fall larger", "the smallest fall on record", "the largest fall on record")
            prices = [f"prices in {when('cpi')} were ", fig("cpi", val("cpi"), f"Inflation, −{val('cpi')}"), f" lower than a year earlier, {r}"]
        else:                                                # 0.0% as printed: neither a rise nor a fall
            r, _ = rank("cpi", "higher", "lower", "the highest on record", "the lowest on record")
            prices = [f"prices in {when('cpi')} were unchanged from a year earlier, {r}"]
        rows["cpi"] = cap(r) + "."
        order.append("cpi")
    except Exception as e:                                   # noqa: BLE001
        print(f"home summary: prices skipped: {e}", file=sys.stderr, flush=True)
    pay = None
    try:
        pv = ctx("pay")["current"]["value"]
        r, _ = rank("pay", "faster", "slower", "the fastest on record", "the slowest on record")
        vs = None
        pay_month = ctx("pay")["current"]["date"][:7]
        cpi_then = next((v for d, v in T["cpi"]["observations"] if d[:7] == pay_month), None) if "cpi" in T else None
        if cpi_then is not None:                             # pay against prices in the same month, as the tiles print them
            gap = _half_up(pv, 1) - _half_up(cpi_then, 1)
            gap = round(gap, 1)
            vs = ("about the same as prices" if abs(gap) <= 0.2 else
                  ("a little ahead of prices" if gap > 0 else "a little behind prices") if abs(gap) <= 1.0 else
                  ("ahead of prices" if gap > 0 else "behind prices"))
        up = _half_up(pv, 1)
        dirn = "up " if up > 0 else "down " if up < 0 else ""
        pay = [f"pay in {when('pay')} was {dirn}" if dirn else f"pay in {when('pay')} was unchanged from a year earlier"]
        if dirn:
            pay.append(fig("pay", val("pay"), f"Hourly pay, {'−' if up < 0 else ''}{val('pay')}"))
        pay.append(f", {r}" + (f" and {vs}" if vs else ""))
        rows["pay"] = cap(r) + (f" and {vs}" if vs else "") + "."
        order.append("pay")
    except Exception as e:                                   # noqa: BLE001
        print(f"home summary: pay skipped: {e}", file=sys.stderr, flush=True)
    if prices and pay:
        sentences.append(prices + ["; "] + pay + ["."])
    elif prices or pay:
        sentences.append((prices or pay) + ["."])

    # 2. Unemployment
    try:
        r, _ = rank("unemployment", "higher", "lower", "the highest on record", "the lowest on record")
        sentences.append([f"unemployment in {when('unemployment')}, at ", fig("unemployment", val("unemployment"), f"Unemployment rate, {val('unemployment')}"), f", was {r}."])
        rows["unemployment"] = cap(r) + "."
        order.append("unemployment")
    except Exception as e:                                   # noqa: BLE001
        print(f"home summary: unemployment skipped: {e}", file=sys.stderr, flush=True)

    # 3. The 30-year mortgage rate, and the 2015–19 average beside it
    try:
        c = ctx("mortgage")
        r, _ = rank("mortgage", "higher", "lower", "the highest on record", "the lowest on record")
        m, b = c["current"]["value"], c.get("baseline_2015_19")
        base = None
        if b is not None:
            gap = _half_up(m, 2) - _half_up(b, 2)
            word = ("well above" if gap >= 1.5 else "above" if gap >= 0.5 else
                    "well below" if gap <= -1.5 else "below" if gap <= -0.5 else "about the same as")
            base = (f"{word} the ", fig("mortgage", val("mortgage", b), f"30-year mortgage rate, 2015 to 2019 average, {val('mortgage', b)}"), f" of 2015{EN}19")
        s = ["the 30-year mortgage rate was ", fig("mortgage", val("mortgage"), f"30-year mortgage rate, {val('mortgage')}"), f" on {when('mortgage')}, {r}"]
        if base:
            s += [" and " + base[0], base[1], base[2]]
        sentences.append(s + ["."])
        rows["mortgage"] = cap(r) + (f", {base[0]}{base[1]['t']}{base[2]}" if base else "") + "."
        order.append("mortgage")
    except Exception as e:                                   # noqa: BLE001
        print(f"home summary: mortgage skipped: {e}", file=sys.stderr, flush=True)

    if not sentences:
        return None
    para = []
    for s in sentences:
        s = list(s)
        s[0] = cap(s[0])
        if para:
            para.append(" ")
        para.extend(s)
    merged = []                                              # neighbouring strings joined, so the JSON stays small
    for seg in para:
        if isinstance(seg, str) and merged and isinstance(merged[-1], str):
            merged[-1] += seg
        else:
            merged.append(seg)
    return {"paragraph": merged, "rows": rows, "order": order}


# Social Security cost-of-living adjustments (Nov 9), typed from SSA's table at
# https://www.ssa.gov/oact/cola/colaseries.html (checked Nov 9, 2026). Keyed by the year SSA lists, which is the year
# the COLA takes effect: 1975-1982 with benefits payable for June (received in July), from 1983 with benefits payable
# for December (received the following January). 1999 is the 2.5% fixed by Public Law 106-554. Add one line each
# October when SSA announces the next COLA (the 2027 COLA, effective December 2026, is the 2026 row).
SS_COLA = {
    1975: 8.0, 1976: 6.4, 1977: 5.9, 1978: 6.5, 1979: 9.9, 1980: 14.3, 1981: 11.2, 1982: 7.4, 1983: 3.5,
    1984: 3.5, 1985: 3.1, 1986: 1.3, 1987: 4.2, 1988: 4.0, 1989: 4.7, 1990: 5.4, 1991: 3.7, 1992: 3.0,
    1993: 2.6, 1994: 2.8, 1995: 2.6, 1996: 2.9, 1997: 2.1, 1998: 1.3, 1999: 2.5, 2000: 3.5, 2001: 2.6,
    2002: 1.4, 2003: 2.1, 2004: 2.7, 2005: 4.1, 2006: 3.3, 2007: 2.3, 2008: 5.8, 2009: 0.0, 2010: 0.0,
    2011: 3.6, 2012: 1.7, 2013: 1.5, 2014: 1.7, 2015: 0.0, 2016: 0.3, 2017: 2.0, 2018: 2.8, 2019: 1.6,
    2020: 1.3, 2021: 5.9, 2022: 8.7, 2023: 3.2, 2024: 2.5, 2025: 2.8, 2026: 3.6,
}


def cola_index(through, base_start, base_end):
    """A Social Security benefit that rose by each COLA, by the month the higher check arrives, from January 1975
    through the month `through` (YYYY-MM-DD), rebased to the mean of base_start..base_end = 100. [(date, value)]"""
    steps = {}
    for y, pct in SS_COLA.items():
        when = f"{y}-07" if y <= 1982 else f"{y + 1}-01"   # the month the higher check is received
        steps[when] = 1 + pct / 100
    out, level, y, m = [], 1.0, 1975, 1
    end = through[:7]
    while f"{y:04d}-{m:02d}" <= end:
        key = f"{y:04d}-{m:02d}"
        level *= steps.get(key, 1.0)
        out.append((key + "-01", level))
        m += 1
        if m == 13:
            y, m = y + 1, 1
    base = [v for d, v in out if base_start <= d <= base_end]
    if not base:
        raise RuntimeError("base window empty")
    b = mean(base)
    return [(d, 100.0 * v / b) for d, v in out]


# The standard Medicare Part B premium, dollars a month (Dec 10), keyed by the year it starts: through 1983 the
# premium ran July to June (1983's from July to December), from 1984 the calendar year, so it changes in the same
# month as the COLA's higher check. Through 2020 from SSA's Appendix F, HI and SMI Premium Rates
# (https://www.ssa.gov/OP_Home/comp2/G-APP-F.html); 2021-2027 from CMS's yearly fact sheets and Federal Register
# notices (2027: $209.40, CMS, Nov 2026). Add one line each fall when CMS announces the next year's premium.
PART_B_PREMIUM = {
    1974: 6.70, 1975: 6.70, 1976: 7.20, 1977: 7.70, 1978: 8.20, 1979: 8.70, 1980: 9.60, 1981: 11.00, 1982: 12.20,
    1983: 12.20, 1984: 14.60, 1985: 15.50, 1986: 15.50, 1987: 17.90, 1988: 24.80, 1989: 27.90, 1990: 28.60,
    1991: 29.90, 1992: 31.80, 1993: 36.60, 1994: 41.10, 1995: 46.10, 1996: 42.50, 1997: 43.80, 1998: 43.80,
    1999: 45.50, 2000: 45.50, 2001: 50.00, 2002: 54.00, 2003: 58.70, 2004: 66.60, 2005: 78.20, 2006: 88.50,
    2007: 93.50, 2008: 96.40, 2009: 96.40, 2010: 110.50, 2011: 115.40, 2012: 99.90, 2013: 104.90, 2014: 104.90,
    2015: 104.90, 2016: 121.80, 2017: 134.00, 2018: 134.00, 2019: 135.50, 2020: 144.60, 2021: 148.50,
    2022: 170.10, 2023: 164.90, 2024: 174.70, 2025: 185.00, 2026: 202.90, 2027: 209.40,
}


def cola_check(through, anchor_month, anchor_dollars):
    """The social_security tile: a monthly benefit that changes only by each COLA (SS_COLA), in the month the
    higher check is received, from January 1975 through the month `through` (YYYY-MM-DD), scaled so the check
    received in anchor_month (YYYY-MM) is anchor_dollars. [(date, dollars)]"""
    idx = cola_index(through, "1975-01-01", "1975-01-01")        # January 1975 = 100
    at = dict((d[:7], v) for d, v in idx)
    if anchor_month not in at:
        raise RuntimeError(f"anchor month {anchor_month} outside the grid")
    k = anchor_dollars / at[anchor_month]
    return [(d, v * k) for d, v in idx]


def part_b_paid(check):
    """The standard Part B premium as it comes out of `check` (the cola_check history), month by month: the
    year's standard premium, except that it may not rise by more than the check's own COLA raise in dollars
    (the hold-harmless rule, Social Security Act section 1839(f)), which is what kept most people's premium at
    $96.40 in 2010-11 and $104.90 in 2016. Applied from 1975 for simplicity; before 2010 it never binds for a
    check this size. [(date, premium)]"""
    steps = {(f"{y}-07" if y <= 1983 else f"{y}-01"): p for y, p in PART_B_PREMIUM.items()}
    out, paid, prev_check = [], None, None
    for d, c in check:
        m = d[:7]
        if paid is None:                                     # the premium in force when the grid starts
            yr = int(m[:4]) if m[5:7] >= "07" or int(m[:4]) >= 1984 else int(m[:4]) - 1
            paid = PART_B_PREMIUM.get(yr, PART_B_PREMIUM[min(PART_B_PREMIUM)])
        elif m in steps:
            raise_ = max(0.0, c - prev_check)
            paid = min(steps[m], paid + raise_) if steps[m] > paid else steps[m]
        out.append((d, paid))
        prev_check = c
    return out


DERIVED = [
    {
        "id": "payrolls_3mo",
        "label": "3-month average",
        "for": ["payrolls"],
        "op": "avg3", "a": "payrolls", "freq": "m",
        "why": "Smooths the month-to-month noise; the first print of any month is revised twice.",
    },
    {
        "id": "real_fed_funds",
        "label": "Real Fed funds rate (minus core CPI inflation)",
        "for": ["fed_funds"],
        "op": "diff", "a": "fed_funds", "b": "core_cpi", "freq": "m",
        "why": "The policy rate after inflation. Above zero means money costs something in real terms; below zero, policy is loose whatever the headline rate says.",
    },
    {
        "id": "ten_minus_ff",
        "label": "10-year yield minus Fed funds rate",
        "for": ["ten_year", "fed_funds"],
        "op": "diff", "a": "ten_year", "b": "fed_funds", "freq": "m",
        "why": "The slope of the curve. It went below zero (an inverted curve) before each of the eight recessions since 1969, and also in 1966–67, 1998 and 2022–24 with no recession following; it dipped below zero again briefly in 2025.",
    },
    {
        "id": "price_level",
        "label": "Price level, 2019 average = 100",
        "for": ["cpi", "core_cpi"],
        "op": "rebase", "a": "cpi_index", "base_start": "2019-01-01", "base_end": "2019-12-31", "freq": "m",
        "why": "The index itself rather than its growth rate: what a 2019 dollar's worth of goods costs now. Inflation is the slope of this line; the line itself does not come back down.",
    },
    {
        "id": "real_wages",
        "label": "Real wage growth (hourly earnings minus CPI inflation)",
        "for": ["cpi", "core_cpi", "pay"],
        "op": "diff", "a": "wages", "b": "cpi", "freq": "m",
        "why": "Wage growth after inflation, as a simple difference. Above zero, pay is outrunning prices; below, prices are winning. Compares against headline CPI on both charts.",
    },
    {
        "id": "ten_minus_3m",
        "label": "10-year yield minus 3-month Treasury yield",
        "for": ["ten_year", "fed_funds"],
        "op": "diff", "a": "ten_year", "b": "gs3m", "freq": "m",
        "why": "The slope of the curve the New York Fed uses in its recession model (FRED publishes it daily as T10Y3M). It went below zero before each of the four recessions since the series begins in 1982, and stayed below zero from late 2022 through 2024 with no recession; its monthly average dipped just below zero several times in 2025. Different scale: percentage points; below the zero line, the curve is inverted.",
        "panel": "own", "display": {"scale": 1, "decimals": 1, "suffix": ""},
    },
    {
        "id": "mortgage_minus_ten",
        "label": "Mortgage rate minus 10-year yield",
        "for": ["mortgage"],
        "op": "diff", "a": "mortgage_monthly", "b": "ten_year", "freq": "m",
        "why": "The spread lenders charge over Treasuries. Normally 1.5–2 points; wider in stress, as in 2022–24.",
    },
    {
        "id": "oil_real",
        "label": "Crude oil (WTI) in today's dollars, per barrel",
        "for": ["cpi", "core_cpi", "gas"],
        "op": "deflate", "a": "wti", "b": "cpi_index", "freq": "m",
        "why": "The price of a barrel of West Texas Intermediate crude, restated with the CPI in dollars of the latest month. Before 1982 it is the posted price, which changed only a few times a decade until the 1970s. Different scale: dollars per barrel.",
        "panel": "own", "display": {"scale": 1, "decimals": 0, "prefix": "$"},
    },
    {
        "id": "tariff_rate",
        "label": "Effective tariff rate (customs duties ÷ imports of goods)",
        "for": ["trade"],
        "op": "ratio", "a": "customs_duties", "b": "goods_imports", "freq": "q",
        "why": "What tariffs collected per dollar of goods imported: the average rate actually paid, after exemptions and shifts in what is bought. Quarterly; different scale: percent.",
        "panel": "own", "display": {"scale": 1, "decimals": 1, "suffix": "%"},
    },
    # The two sides of the Electric mile vs. gas mile tile, in cents per mile, in one shared sub-panel (Nov 2).
    {
        "id": "gas_monthly",
        "label": "Gasoline, monthly average",
        "for": [],
        "op": "monthly_avg", "a": "gas", "freq": "m",
        "why": "The weekly pump price averaged over each calendar month; an input to the per-mile lines.",
    },
    {
        "id": "gas_per_mile",
        "label": "Gasoline, cents per mile at 27.1 mpg",
        "for": ["drive_cost"],
        "op": "scale", "a": "gas_monthly", "k": 100 / 27.1, "freq": "m",
        "why": "The monthly average pump price divided by 27.1 miles per gallon, the gas-car efficiency the Electric Vehicles article assumes. Different scale: cents per mile.",
        "panel": "group:per_mile", "panel_title": "Cents per mile", "display": {"scale": 1, "decimals": 1, "suffix": "¢"},
    },
    {
        "id": "elec_per_mile",
        "label": "Electricity at home, cents per mile at 3.5 miles per kWh",
        "for": ["drive_cost"],
        "op": "scale", "a": "electricity", "k": 100 / 3.5, "freq": "m",
        "why": "The BLS average residential electricity price divided by 3.5 miles per kilowatt-hour, a typical EV's efficiency. Public fast charging costs two to three times this. Different scale: cents per mile.",
        "panel": "group:per_mile", "panel_title": "Cents per mile", "display": {"scale": 1, "decimals": 1, "suffix": "¢"},
    },
    # The labor turnover rates under Openings per job seeker (Nov 3), in one shared sub-panel. Copies (scale by 1)
    # of the hires, quits and layoffs companions, which stay on the unemployment chart's own axis; here the tile's
    # scale is a ratio, so the rates need a panel of their own.
    {
        "id": "turnover_hires",
        "label": "Hires rate",
        "for": ["openings_ratio"],
        "op": "scale", "a": "hires_rate", "k": 1, "freq": "m",
        "why": "Hires in the month as a share of employment (JOLTS, JTSHIR). Low hiring with low layoffs is the 'frozen' job market: hard to lose a job, hard to find one. Different scale: percent of employment.",
        # the shared panel's clip comes from its first member: 0-6.5%, so the spring 2020 layoffs spike (8.6% in
        # March) is marked off the chart and the ordinary 1-4% range stays readable; hires peaked at 6.1% in May 2020
        "panel": "group:turnover", "panel_title": "Share of workers, each month", "display": {"scale": 1, "decimals": 1, "suffix": "%", "clip": [0, 6.5]},
    },
    {
        "id": "turnover_quits",
        "label": "Quits rate",
        "for": ["openings_ratio"],
        "op": "scale", "a": "quits_rate", "k": 1, "freq": "m",
        "why": "Workers leaving voluntarily as a share of employment (JOLTS, JTSQUR). People tend to quit when they expect to find the next job. Different scale: percent of employment.",
        "panel": "group:turnover", "panel_title": "Share of workers, each month", "display": {"scale": 1, "decimals": 1, "suffix": "%"},
    },
    {
        "id": "turnover_layoffs",
        "label": "Layoffs and discharges rate",
        "for": ["openings_ratio"],
        "op": "scale", "a": "layoffs_rate", "k": 1, "freq": "m",
        "why": "Involuntary separations as a share of employment (JOLTS, JTSLDR), the monthly counterpart of weekly jobless claims. Different scale: percent of employment.",
        "panel": "group:turnover", "panel_title": "Share of workers, each month", "display": {"scale": 1, "decimals": 1, "suffix": "%"},
    },
    # A Social Security check after Medicare (Dec 10): the social_security tile less the standard Part B premium as it
    # comes out of that check (part_b_paid: PART_B_PREMIUM with the hold-harmless limit), on the tile's own scale.
    {
        "id": "social_security_net",
        "label": "After the standard Medicare Part B premium",
        "for": ["social_security"],
        "op": "minus_part_b", "a": "social_security", "freq": "m",
        "why": "The same check with the standard Medicare Part B premium taken out, as Social Security does for most people on Medicare: $202.90 a month in 2026 and $209.40 in 2027. A premium rise can't cut the check below the year before (the hold-harmless rule), which kept most people's premium at $96.40 in 2010 and 2011 and $104.90 in 2016, when there was no cost-of-living adjustment. People with higher incomes pay more; Medicaid pays it for some people with low incomes; some Medicare Advantage plans charge a premium of their own as well.",
    },
    # Rent against a Social Security benefit and prices overall, all 2019 = 100, in one shared sub-panel under the
    # rent chart (Nov 9; the Asked to Move page). The benefit line steps up once a year from the typed COLA table.
    {
        "id": "rent_2019",
        "label": "Rent, 2019 average = 100",
        "for": ["rent"],
        "op": "rebase", "a": "rent_level", "base_start": "2019-01-01", "base_end": "2019-12-31", "freq": "m",
        "why": "The rent index itself (CUSR0000SEHA), so its rise since 2019 can be set against a benefit that rises with the COLA. Different scale: 2019 average = 100.",
        "panel": "group:rent_vs_ss", "panel_title": "2019 average = 100", "display": {"scale": 1, "decimals": 1, "suffix": ""},
    },
    {
        "id": "ss_benefit_2019",
        "label": "A Social Security benefit (COLAs only), 2019 average = 100",
        "for": ["rent"],
        "op": "cola_index", "a": "rent_level", "base_start": "2019-01-01", "base_end": "2019-12-31", "freq": "m",
        "why": "A benefit that rose by each year's cost-of-living adjustment and nothing else, stepping up in the month the higher check arrives (January since 1984). From SSA's published COLAs; Medicare premiums taken out of the check are not subtracted. Different scale: 2019 average = 100.",
        "panel": "group:rent_vs_ss", "panel_title": "2019 average = 100", "display": {"scale": 1, "decimals": 1, "suffix": ""},
    },
    {
        "id": "prices_2019_rent",
        "label": "Prices overall (CPI), 2019 average = 100",
        "for": ["rent"],
        "op": "scale", "a": "price_level", "k": 1, "freq": "m",
        "why": "The whole consumer price index on the same footing, for comparison: rent above this line has risen faster than prices in general. Different scale: 2019 average = 100.",
        "panel": "group:rent_vs_ss", "panel_title": "2019 average = 100", "display": {"scale": 1, "decimals": 1, "suffix": ""},
    },
    # Housing starts per 1,000 people (Nov 22): starts as a percent of the population, then per 1,000.
    {
        "id": "starts_pop_pct",
        "label": "Housing starts as a percent of the population",
        "for": [],
        "op": "ratio", "a": "housing_starts", "b": "population_monthly", "freq": "m",
        "why": "Used for housing starts per 1,000 people.",
    },
    {
        "id": "starts_per_1000",
        "label": "Homes started per 1,000 people, at a yearly pace",
        "for": ["housing_starts"],
        "op": "scale", "a": "starts_pop_pct", "k": 10, "freq": "m",
        "why": "Housing starts (HOUST, at a yearly pace) divided by the U.S. population (POPTHM): the same count of homes means less building per person when there are more people to house. The population figure arrives a little after starts, so the latest month or two can be missing. Different scale: homes per 1,000 people a year.",
        "panel": "own", "display": {"scale": 1, "decimals": 1, "suffix": ""},
    },
    # Median household and median personal income, both 1984 = 100, in one shared panel (Nov 22): households have
    # gotten smaller, so the two grow at different speeds.
    {
        "id": "household_income_1984",
        "label": "Median household income, 1984 = 100",
        "for": ["median_income"],
        "op": "rebase", "a": "median_income", "base_start": "1984-01-01", "base_end": "1984-12-31", "freq": "a",
        "why": "The tile itself (MEHOINUSA672N), as an index, so its growth can be set against income per person. Different scale: 1984 = 100.",
        "panel": "group:income_1984", "panel_title": "1984 = 100", "display": {"scale": 1, "decimals": 0, "suffix": ""},
    },
    {
        "id": "personal_income_1984",
        "label": "Median personal income, 1984 = 100",
        "for": ["median_income"],
        "op": "rebase", "a": "median_personal_income", "base_start": "1984-01-01", "base_end": "1984-12-31", "freq": "a",
        "why": "The middle income among people 15 and older who have any income (Census Bureau, MEPAINUSA672N), in the same inflation-adjusted dollars, as an index. Households have gotten smaller, and more women have incomes of their own, so a household's income and a person's can grow at different speeds. Different scale: 1984 = 100.",
        "panel": "group:income_1984", "display": {"scale": 1, "decimals": 0, "suffix": ""},
    },
    # The minimum wage against the poverty line (Dec 25): three lines in one shared sub-panel on the minimum wage chart.
    {
        "id": "min_wage_pov1",
        "label": "One person: a full-time year as a share of the poverty line",
        "for": ["min_wage"],
        "op": "pct_of_poverty", "a": "min_wage", "size": 1, "freq": "a",
        "why": "2,080 hours (40 hours a week for 52 weeks) at the federal minimum, averaged over the calendar year and before taxes and tax credits, divided by the Census Bureau's weighted average poverty threshold for one person under 65 that year. At 100% the year's pay equals the poverty line. Thresholds begin in 1959. Many minimum-wage workers are part-time, and the official poverty measure counts cash income before taxes, so the Earned Income Tax Credit and food assistance are not in it. Different scale: percent of the poverty line.",
        "panel": "group:min_wage_poverty", "panel_title": "A full-time year at the minimum wage, as a share of the poverty line",
        "display": {"scale": 1, "decimals": 0, "suffix": "%"},
    },
    {
        "id": "min_wage_pov2",
        "label": "Two people (householder under 65): a full-time year as a share of the poverty line",
        "for": ["min_wage"],
        "op": "pct_of_poverty", "a": "min_wage", "size": 2, "freq": "a",
        "why": "2,080 hours (40 hours a week for 52 weeks) at the federal minimum, averaged over the calendar year and before taxes and tax credits, divided by the Census Bureau's weighted average poverty threshold for two people with a householder under 65 that year. At 100% the year's pay equals the poverty line. Thresholds begin in 1959. Many minimum-wage workers are part-time, and the official poverty measure counts cash income before taxes, so the Earned Income Tax Credit and food assistance are not in it. Different scale: percent of the poverty line.",
        "panel": "group:min_wage_poverty", "panel_title": "A full-time year at the minimum wage, as a share of the poverty line",
        "display": {"scale": 1, "decimals": 0, "suffix": "%"},
    },
    {
        "id": "min_wage_pov4",
        "label": "Family of four: a full-time year as a share of the poverty line",
        "for": ["min_wage"],
        "op": "pct_of_poverty", "a": "min_wage", "size": 4, "freq": "a",
        "why": "2,080 hours (40 hours a week for 52 weeks) at the federal minimum, averaged over the calendar year and before taxes and tax credits, divided by the Census Bureau's weighted average poverty threshold for four people that year. At 100% the year's pay equals the poverty line. Thresholds begin in 1959. Many minimum-wage workers are part-time, and the official poverty measure counts cash income before taxes, so the Earned Income Tax Credit and food assistance are not in it. Different scale: percent of the poverty line.",
        "panel": "group:min_wage_poverty", "panel_title": "A full-time year at the minimum wage, as a share of the poverty line",
        "display": {"scale": 1, "decimals": 0, "suffix": "%"},
    },
]
# Each price tile also gets its inflation-adjusted line on the detail page: the same
# history the tile's range and "higher than" sentence are computed from.
for _t in TILES:
    if _t["display"].get("adjust") == "cpi":
        DERIVED.append({
            "id": _t["id"] + "_real",
            "label": "In today's dollars (adjusted for inflation)",
            "for": [_t["id"]],
            "op": "deflate", "a": _t["id"], "b": "cpi_index", "freq": _t["freq"],
            "why": f"The same {_t['display'].get('noun', 'the price')[4:]} with inflation taken out, in dollars of the latest reading's month, using the CPI. "
                   "The typical range and the comparison on the tile are computed from this line.",
        })

# ---------------------------------------------------------------------------
# FHFA National Mortgage Database (Nov 6): the site's first source outside FRED.
# A nationally representative 5% sample of all U.S. first-lien mortgages, so it
# covers Fannie/Freddie, FHA/VA and everything else, unlike the bank-held FRED
# series. Quarterly from 2002, published about three months after each quarter
# (Q2 2026 on Sep 30, 2026); the latest two quarters are preliminary and usually
# revised up. Values are shares of loans by count, to one decimal. The 30-89, 90+
# and foreclosure categories do not overlap, so 90+ plus foreclosure is the
# "seriously behind" share. One zip at a stable URL, read with the standard library.
#
# Stored as companions with "for": [] (fetched and committed, not drawn anywhere
# yet). If FHFA can't be reached, the previous run's values are carried forward
# from data/companions.json with a "stale_since" date, so nothing disappears.
# FHFA's NMDB terms ask that users cite it with a disclaimer that the analysis is
# the user's own and not FHFA's; whatever displays these must carry that.
# ---------------------------------------------------------------------------
NMDB_FILE = ("https://www.fhfa.gov/document/d/nmdb/"
             "nmdb-mortgage-performance-statistics-national-census-areas-quarterly.zip")
NMDB_PAGE = "https://www.fhfa.gov/data/national-mortgage-database-aggregate-statistics"
NMDB_SERIES = [   # (companion id, FHFA SERIESID, label)
    ("nmdb_30_89", "P3089DL", "Mortgages 30 to 89 days past due, share of all mortgages (FHFA NMDB)"),
    ("nmdb_90", "P90DL", "Mortgages 90 or more days past due, share of all mortgages (FHFA NMDB)"),
    ("nmdb_foreclosure", "PFORECL", "Mortgages in foreclosure, bankruptcy or deed in lieu, share of all mortgages (FHFA NMDB)"),
    ("nmdb_forbearance", "PFORB", "Mortgages in forbearance, share of all mortgages (FHFA NMDB)"),
]
NMDB_PREVIOUS = os.environ.get("NMDB_PREVIOUS", "data/companions.json")   # last committed copy, for carry-forward
NMDB_UA = "EconomyInContext-data-refresh/1.0 (+https://economyincontext.org)"


def nmdb_quarter_date(period):
    """'2026Q2' -> '2026-04-01', the first month of the quarter, as FRED dates quarterly series."""
    y, q = period.strip().upper().split("Q")
    return f"{int(y):04d}-{(int(q) - 1) * 3 + 1:02d}-01"


def parse_nmdb(zip_bytes):
    """{FHFA SERIESID: [(date, value), ...]} for the nation, all mortgages, from the zip's one CSV.
    Columns are read by header name: FHFA's CSV order has differed from its data dictionary."""
    import csv, io, zipfile
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as z:
        names = [n for n in z.namelist() if n.lower().endswith(".csv")]
        if not names:
            raise RuntimeError("no CSV in the NMDB zip")
        text = z.read(names[0]).decode("utf-8-sig")
    want = {code for _, code, _ in NMDB_SERIES}
    out = {code: [] for code in want}
    for row in csv.DictReader(io.StringIO(text)):
        if (row.get("GEOLEVEL") != "National" or row.get("MARKET") != "All Mortgages"
                or row.get("SERIESID") not in want or row.get("SUPPRESSED", "0").strip() != "0"):
            continue
        v = (row.get("VALUE1") or "").strip()
        if v:
            out[row["SERIESID"]].append((nmdb_quarter_date(row["PERIOD"]), float(v)))
    for code in out:
        out[code].sort()
    return out


def fetch_nmdb():
    """Companion records for NMDB_SERIES. Never raises: on any failure it returns the previous
    run's records (marked stale) or nothing, and says so in the log."""
    try:
        req = urllib.request.Request(NMDB_FILE, headers={"User-Agent": NMDB_UA})
        with urllib.request.urlopen(req, timeout=90) as r:
            body, last_mod = r.read(), r.headers.get("Last-Modified", "")
        series = parse_nmdb(body)
        # Sanity checks before anything replaces the committed copy.
        latest = max((obs[-1][0] for obs in series.values() if obs), default="")
        for cid, code, _ in NMDB_SERIES:
            obs = series[code]
            if code != "PFORB" and len(obs) < 80:          # forbearance only starts in 2019Q4
                raise RuntimeError(f"{code}: only {len(obs)} quarters")
            if any(not (0 <= v <= 25) for _, v in obs):
                raise RuntimeError(f"{code}: value out of range")
        if latest < (date.today() - timedelta(days=730)).isoformat():
            raise RuntimeError(f"latest quarter {latest} is over two years old")
        recs = []
        for cid, code, label in NMDB_SERIES:
            recs.append({
                "id": cid, "label": label, "for": [], "freq": "q",
                "why": "FHFA National Mortgage Database, national, all mortgages. Fetched for the mortgage tiles (Nov 6); not drawn yet.",
                "source": {"agency": "Federal Housing Finance Agency", "dataset": "National Mortgage Database (NMDB) aggregate statistics",
                           "series": code, "url": NMDB_PAGE, "file": NMDB_FILE, "last_modified": last_mod,
                           "units": "percent of loans (count)", "decimals": 1,
                           "note": "Latest two quarters are preliminary. Share of active first-lien mortgages at quarter end."},
                "observations": [[d, v] for d, v in series[code]],
            })
        print(f"nmdb            FHFA NMDB: {len(recs)} series through {latest[:7]} (file {last_mod or 'no date'})", flush=True)
        return recs
    except Exception as e:
        print(f"nmdb            FHFA NMDB fetch failed: {e}", file=sys.stderr, flush=True)
        try:
            with open(NMDB_PREVIOUS, encoding="utf-8") as f:
                prev = [c for c in json.load(f).get("companions", []) if str(c.get("id", "")).startswith("nmdb_")]
        except Exception:
            prev = []
        for c in prev:
            c.setdefault("stale_since", date.today().isoformat())   # set once, so a failing streak doesn't churn commits
        print(f"nmdb            carried forward {len(prev)} series from {NMDB_PREVIOUS}" if prev
              else "nmdb            nothing to carry forward", file=sys.stderr, flush=True)
        return prev

# ---------------------------------------------------------------------------
# First prints: what each month's figure was when it was first reported, from
# ALFRED (FRED's vintage archive). History never changes, so it is kept in
# data/firstprints.json and only missing months are fetched: one request per
# month, capped per run, so the backfill completes over a few scheduled runs.
#
#   tile       tile id whose current-vintage history this sits beside
#   series     the FRED series; the tile's own transform (units) is applied
#              at the original release date, which reproduces the headline
#              exactly (e.g. the jobs figure as first announced)
# ---------------------------------------------------------------------------
FIRST_PRINTS = [
    {"id": "payrolls_first", "tile": "payrolls", "label": "Jobs added, as first reported",
     "why": "The number announced on jobs day, before the two later revisions. The gap to the current line is the revision."},
    {"id": "gdp_first", "tile": "gdp", "label": "GDP growth, advance estimate",
     "why": "The first of three estimates for each quarter. Revisions of a full point are not unusual."},
    {"id": "unemployment_first", "tile": "unemployment", "label": "Unemployment rate, as first reported",
     "why": "Rarely revised by more than 0.1 point; here mainly to show that."},
    {"id": "cpi_first", "tile": "cpi", "label": "Inflation, as first reported",
     "why": "Seasonal factors are recalculated each February, so past months shift slightly."},
]
FIRST_PRINTS_STORE = os.environ.get("FIRST_PRINTS_STORE", "data/firstprints.json")   # in the repo, committed each run
FIRST_PRINTS_PER_RUN = int(os.environ.get("FIRST_PRINTS_PER_RUN", "400"))
ALFRED_EARLIEST = "1776-07-04"              # FRED's sentinel for "from the first vintage"
ALFRED_LATEST = "9999-12-31"

RECESSIONS_SERIES = "USREC"       # NBER recession months, 1 = recession
RECESSIONS_START = "1939-01-01"

BASELINE_START = date(2015, 1, 1)  # pre-pandemic comparison window
BASELINE_END = date(2019, 12, 31)

# ---------------------------------------------------------------------------
# HTTP
# ---------------------------------------------------------------------------
def fred_get(endpoint, params, retries=4):
    q = dict(params)
    q["api_key"] = API_KEY
    q["file_type"] = "json"
    url = f"{API}/{endpoint}?{urllib.parse.urlencode(q)}"
    last_err = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "economyincontext.org fetcher"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")[:300]
            last_err = f"HTTP {e.code} for {endpoint} {params.get('series_id')}: {body}"
            if e.code in (400, 404):      # bad series or params — retrying won't help
                break
        except Exception as e:           # network blip, timeout
            last_err = f"{type(e).__name__}: {e}"
        time.sleep(2 * (attempt + 1))
    raise RuntimeError(last_err)


def get_observations(series_id, params):
    data = fred_get("series/observations", {"series_id": series_id, **params})
    out = []
    for o in data.get("observations", []):
        v = o.get("value", ".")
        if v in (".", "", None):
            continue
        out.append((o["date"], float(v)))
    if params.get("sort_order") == "desc":
        out.reverse()
    return out


def get_series_info(series_id):
    data = fred_get("series", {"series_id": series_id})
    s = data["seriess"][0]
    return {
        "title": s.get("title"),
        "units": s.get("units"),
        "frequency": s.get("frequency"),
        "seasonal_adjustment": s.get("seasonal_adjustment_short"),
        "last_updated": s.get("last_updated"),
    }


# ---------------------------------------------------------------------------
# BLS public data API (Nov 8): two CPI indexes that FRED does not carry (car insurance, child care).
# A tile with "provider": "bls" is fetched here instead of from FRED. Needs BLS_API_KEY (free, from
# data.bls.gov/registrationEngine/); with a key the API serves 20 years per request and 500 requests a day.
# The year-over-year change ("units": "pc1") is computed here from the index. Fails soft: a BLS tile that
# cannot be fetched is dropped with a message and the rest of the site publishes.
# ---------------------------------------------------------------------------
BLS_API = os.environ.get("BLS_API_BASE", "https://api.bls.gov/publicAPI/v2/timeseries/data/").rstrip("/") + "/"
BLS_KEY = os.environ.get("BLS_API_KEY", "").strip()


def bls_get_index(series_id, start_year, retries=3):
    """[(YYYY-MM-01, value)] for a monthly BLS series, ascending, from start_year to this year."""
    if not BLS_KEY:
        raise RuntimeError("BLS_API_KEY is not set")
    this_year = date.today().year
    by_date = {}
    y0 = start_year
    while y0 <= this_year:
        y1 = min(y0 + 19, this_year)
        body = json.dumps({"seriesid": [series_id], "startyear": str(y0), "endyear": str(y1),
                           "registrationkey": BLS_KEY}).encode("utf-8")
        last_err = None
        for attempt in range(retries):
            try:
                req = urllib.request.Request(BLS_API, data=body, headers={
                    "Content-Type": "application/json", "User-Agent": "economyincontext.org fetcher"})
                with urllib.request.urlopen(req, timeout=30) as resp:
                    data = json.load(resp)
                if data.get("status") != "REQUEST_SUCCEEDED":
                    raise RuntimeError("; ".join(data.get("message") or []) or data.get("status"))
                for o in data["Results"]["series"][0].get("data", []):
                    per, val = o.get("period", ""), o.get("value", "")
                    if not per.startswith("M") or per == "M13":       # M13 is the annual average
                        continue
                    try:
                        by_date[f"{o['year']}-{per[1:]}-01"] = float(val)
                    except ValueError:                                  # "-" marks a month not published
                        continue
                last_err = None
                break
            except Exception as e:
                last_err = f"{type(e).__name__}: {e}"
                time.sleep(2 * (attempt + 1))
        if last_err:
            raise RuntimeError(f"BLS {series_id} {y0}-{y1}: {last_err}")
        y0 = y1 + 1
        time.sleep(0.5)
    return sorted(by_date.items())


def yoy_percent(obs):
    """Percent change from the same month a year earlier; months with no reading a year before are left out."""
    by_month = {month_key(d): v for d, v in obs}
    out = []
    for d, v in obs:
        prev = by_month.get(f"{int(d[:4]) - 1}{d[4:7]}")
        if prev:
            out.append((d, 100.0 * (v / prev - 1)))
    return out


def fetch_bls_tile(t):
    """A BLS tile's history and a source block shaped like FRED's, for the page's source line."""
    start = int(t["params"].get("observation_start", "1950-01-01")[:4])
    idx = bls_get_index(t["series"], start - (1 if t["params"].get("units") == "pc1" else 0))
    obs = yoy_percent(idx) if t["params"].get("units") == "pc1" else idx
    obs = [(d, v) for d, v in obs if d >= t["params"].get("observation_start", "0000")]
    if len(obs) < 3:
        raise RuntimeError("not enough observations")
    return obs, {
        "series": t["series"],
        "label": "BLS " + t["series"],
        "url": f"https://data.bls.gov/timeseries/{t['series']}",
        "fred_title": t["subtitle"],
        "fred_units": "Index 1982-1984=100" if "SEEB03" not in t["series"] else "Index Dec 1990=100",
        "frequency": "Monthly",
        "seasonal_adjustment": "NSA",
        "last_updated": date.today().isoformat(),
        "transform": t["params"].get("units", "lin"),
    }


# ---------------------------------------------------------------------------
# Context math
# ---------------------------------------------------------------------------
def to_date(s):
    return datetime.strptime(s, "%Y-%m-%d").date()


def context_for(obs, freq):
    """obs: list of (date_str, value), ascending. Returns the context block."""
    if len(obs) < 3:
        raise RuntimeError("not enough observations")
    values = [v for _, v in obs]
    cur_date, cur = obs[-1]
    prev_date, prev = obs[-2]

    # The reading closest to one calendar year before the current one (date-based,
    # so a missing week or an irregular calendar never shifts the comparison).
    cd = to_date(cur_date)
    try:
        target = cd.replace(year=cd.year - 1)
    except ValueError:                      # Feb 29
        target = cd.replace(year=cd.year - 1, day=28)
    year_ago = min(obs[:-1], key=lambda o: abs((to_date(o[0]) - target).days))
    if abs((to_date(year_ago[0]) - target).days) > 45:
        year_ago = None

    history = values[:-1]                       # everything before the current reading
    below = sum(1 for v in history if v < cur)
    equal = sum(1 for v in history if v == cur)
    pct_below = 100.0 * (below + 0.5 * equal) / len(history)

    base_vals = [v for d, v in obs if BASELINE_START <= to_date(d) <= BASELINE_END]
    baseline = mean(base_vals) if base_vals else None
    # The 2015–19 average's own rank in the same history: the range strip places its tick by rank, as it does
    # the dot. The almanac can rank as-charged series itself, but not the today's-dollars history of a price.
    base_pct = None
    if baseline is not None:
        b_below = sum(1 for v in history if v < baseline)
        b_equal = sum(1 for v in history if v == baseline)
        base_pct = 100.0 * (b_below + 0.5 * b_equal) / len(history)

    lo_i = min(range(len(obs)), key=lambda i: obs[i][1])
    hi_i = max(range(len(obs)), key=lambda i: obs[i][1])

    # Typical range: 5th–95th percentile of the whole history, so one freak
    # month (April 2020) doesn't stretch the range strip to uselessness.
    ranked = sorted(values)
    p5 = ranked[int(0.05 * (len(ranked) - 1))]
    p95 = ranked[int(0.95 * (len(ranked) - 1))]
    # the median of the whole history: the range strip ranks readings, so the median is always at its center,
    # and labeling it shows the bar is a ranking, not a ruler (the chart's median line uses the same history)
    n = len(ranked)
    med = ranked[n // 2] if n % 2 else (ranked[n // 2 - 1] + ranked[n // 2]) / 2

    # "Highest since …" / "lowest since …": the most recent earlier date whose
    # value was at least (at most) the current one.
    highest_since = None
    lowest_since = None
    for d, v in reversed(obs[:-1]):
        if highest_since is None and v >= cur:
            highest_since = d
        if lowest_since is None and v <= cur:
            lowest_since = d
        if highest_since and lowest_since:
            break

    return {
        "current": {"date": cur_date, "value": cur},
        "previous": {"date": prev_date, "value": prev},
        "year_ago": {"date": year_ago[0], "value": year_ago[1]} if year_ago else None,
        "percentile_below": round(pct_below, 1),
        "since": obs[0][0],
        "baseline_2015_19": round(baseline, 4) if baseline is not None else None,
        "baseline_percentile": round(base_pct, 1) if base_pct is not None else None,
        "min": {"date": obs[lo_i][0], "value": obs[lo_i][1]},
        "max": {"date": obs[hi_i][0], "value": obs[hi_i][1]},
        "typical_low": round(p5, 4),
        "typical_high": round(p95, 4),
        "median": round(med, 4),
        "highest_since": highest_since,   # None means this is the highest on record
        "lowest_since": lowest_since,     # None means this is the lowest on record
    }


def first_release_dates(series_id, params):
    """{observation_date: date it was first published}, from ALFRED's initial-release view.
    Observations older than the archive itself all carry the archive's first vintage
    date; those are unknowable and dropped."""
    q = {k: v for k, v in params.items() if k not in ("units", "frequency", "aggregation_method")}
    q.update({"output_type": "4", "realtime_start": ALFRED_EARLIEST, "realtime_end": ALFRED_LATEST})
    data = fred_get("series/observations", {"series_id": series_id, **q})
    rel = {}
    for o in data.get("observations", []):
        if o.get("value", ".") in (".", "", None):
            continue
        rel[o["date"]] = o["realtime_start"]
    if not rel:
        return {}
    earliest = min(rel.values())
    return {d: r for d, r in rel.items() if r != earliest}


def value_at_vintage(series_id, params, obs_date, vintage):
    """The transformed value for obs_date as it stood on the vintage date (None if absent)."""
    q = dict(params)
    q.update({"observation_start": obs_date, "observation_end": obs_date,
              "realtime_start": vintage, "realtime_end": vintage})
    data = fred_get("series/observations", {"series_id": series_id, **q})
    for o in data.get("observations", []):
        if o.get("value", ".") not in (".", "", None):
            return float(o["value"])
    return None


def update_first_prints(path, tiles_by_id):
    """Load data/firstprints.json, fetch up to FIRST_PRINTS_PER_RUN missing months, save.
    Returns the list of companion entries to publish. Never raises."""
    store = {}
    try:
        with open(path, encoding="utf-8") as f:
            store = json.load(f).get("series", {})
    except (OSError, ValueError):
        store = {}
    per_series = max(1, FIRST_PRINTS_PER_RUN // max(1, len(FIRST_PRINTS)))
    for fp in FIRST_PRINTS:
        budget = per_series
        t = tiles_by_id.get(fp["tile"])
        if not t:
            continue
        entry = store.setdefault(fp["id"], {"observations": {}, "complete": False})
        have = entry["observations"]
        try:
            rel = first_release_dates(t["series"], t["params"])
            time.sleep(0.4)
        except Exception as e:
            print(f"{fp['id']:16s} release dates failed: {e}", file=sys.stderr, flush=True)
            continue
        missing = sorted((d for d in rel if d not in have), reverse=True)   # newest first: recent revisions matter most
        fetched = 0
        for d in missing:
            if budget <= 0:
                break
            try:
                v = value_at_vintage(t["series"], t["params"], d, rel[d])
                time.sleep(0.5)                 # FRED allows 120 requests a minute
            except Exception as e:
                print(f"{fp['id']:16s} {d}: {e}", file=sys.stderr, flush=True)
                break
            budget -= 1
            fetched += 1
            have[d] = None if v is None else round(v, 3)
        entry["complete"] = all(d in have for d in rel)
        entry["as_of"] = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        print(f"{fp['id']:16s} first prints: {len(have)} held, {fetched} fetched, "
              f"{len(missing) - fetched} to go", flush=True)
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"note": "First-release values from ALFRED, fetched incrementally. Do not edit.",
                       "series": store}, f, separators=(",", ":"), sort_keys=True)
    except OSError as e:
        print(f"could not write {path}: {e}", file=sys.stderr, flush=True)
    out = []
    for fp in FIRST_PRINTS:
        entry = store.get(fp["id"])
        t = tiles_by_id.get(fp["tile"])
        if not entry or not t:
            continue
        obs = sorted((d, v) for d, v in entry["observations"].items() if v is not None)
        if len(obs) < 3:
            continue
        out.append({
            "id": fp["id"], "label": fp["label"], "for": [fp["tile"]], "freq": t["freq"],
            "why": fp["why"] + ("" if entry.get("complete") else " History is still being backfilled; earlier months arrive over the next few days."),
            "source": {"series": t["series"], "url": f"https://alfred.stlouisfed.org/series?seid={t['series']}",
                       "fred_title": "ALFRED vintages of " + t["series"], "transform": t["params"].get("units", "lin")},
            "observations": [[d, v] for d, v in obs],
        })
    return out


# The Census Bureau's weighted average poverty thresholds, dollars a year (Dec 25), for the minimum wage chart's
# "share of the poverty line" lines: 1 = one person under 65, 2 = two people (householder under 65), 3 = three
# people, 4 = four people. From Census historical poverty Table 1, "Weighted Average Poverty Thresholds for Families
# of Specified Size: 1959 to 2025" (hstpov1.xlsx, read Dec 25, 2026), which rounds to $10 from 2005 on.
# https://www.census.gov/data/tables/time-series/demo/income-poverty/historical-poverty-thresholds.html
# Add one line each September when the Census Bureau publishes the year before.
POVERTY_THRESHOLDS = {
    1959: (1503, 1952, 2324, 2973), 1960: (1526, 1982, 2359, 3022), 1961: (1545, 2005, 2383, 3054),
    1962: (1562, 2027, 2412, 3089), 1963: (1581, 2052, 2442, 3128), 1964: (1601, 2079, 2473, 3169),
    1965: (1626, 2114, 2514, 3223), 1966: (1674, 2175, 2588, 3317), 1967: (1722, 2238, 2661, 3410),
    1968: (1797, 2333, 2774, 3553), 1969: (1893, 2458, 2924, 3743), 1970: (2010, 2604, 3099, 3968),
    1971: (2098, 2716, 3229, 4137), 1972: (2168, 2808, 3339, 4275), 1973: (2307, 2984, 3548, 4540),
    1974: (2562, 3312, 3936, 5038), 1975: (2797, 3617, 4293, 5500), 1976: (2959, 3826, 4540, 5815),
    1977: (3152, 4072, 4833, 6191), 1978: (3392, 4383, 5201, 6662), 1979: (3778, 4878, 5784, 7412),
    1980: (4290, 5537, 6565, 8414), 1981: (4729, 6111, 7250, 9287), 1982: (5019, 6487, 7693, 9862),
    1983: (5180, 6697, 7938, 10180), 1984: (5400, 6983, 8277, 10610), 1985: (5593, 7231, 8573, 10990),
    1986: (5701, 7372, 8737, 11200), 1987: (5909, 7641, 9056, 11610), 1988: (6155, 7958, 9435, 12090),
    1989: (6451, 8343, 9885, 12670), 1990: (6800, 8794, 10420, 13360), 1991: (7086, 9165, 10860, 13920),
    1992: (7299, 9443, 11190, 14340), 1993: (7518, 9728, 11520, 14760), 1994: (7710, 9976, 11820, 15140),
    1995: (7929, 10260, 12160, 15570), 1996: (8163, 10560, 12520, 16040), 1997: (8350, 10810, 12800, 16400),
    1998: (8480, 10970, 13000, 16660), 1999: (8667, 11210, 13290, 17030), 2000: (8959, 11590, 13740, 17600),
    2001: (9214, 11920, 14130, 18100), 2002: (9359, 12110, 14350, 18390), 2003: (9573, 12380, 14680, 18810),
    2004: (9827, 12710, 15070, 19310), 2005: (10160, 13150, 15580, 19970), 2006: (10490, 13570, 16080, 20610),
    2007: (10790, 13950, 16530, 21200), 2008: (11200, 14490, 17160, 22030), 2009: (11160, 14440, 17100, 21950),
    2010: (11340, 14680, 17370, 22320), 2011: (11700, 15140, 17920, 23020), 2012: (11950, 15450, 18280, 23490),
    2013: (12120, 15680, 18550, 23840), 2014: (12320, 15930, 18850, 24230), 2015: (12330, 15950, 18870, 24260),
    2016: (12490, 16150, 19110, 24560), 2017: (12750, 16490, 19520, 25090), 2018: (13060, 16890, 19990, 25700),
    2019: (13300, 17200, 20340, 26170), 2020: (13470, 17410, 20590, 26500), 2021: (14100, 18230, 21560, 27740),
    2022: (15230, 19680, 23280, 29950), 2023: (15850, 20490, 24230, 31200), 2024: (16320, 21100, 24950, 32130),
    2025: (16750, 21650, 25590, 32970),
}
FULL_TIME_HOURS = 2080   # 40 hours a week, 52 weeks


def pct_of_poverty(wage, size):
    """A full-time year at an hourly wage as a percent of the poverty threshold for a family of `size` (1-4): for
    each calendar year with all twelve months of `wage` [(date, dollars an hour)] and a threshold, 2,080 hours at
    the year's average wage over that year's threshold, dated January 1. [(date, percent)]"""
    by_year = {}
    for d, v in wage:
        by_year.setdefault(int(d[:4]), []).append(v)
    out = []
    for y in sorted(by_year):
        th = POVERTY_THRESHOLDS.get(y)
        if th and len(by_year[y]) == 12:
            out.append((f"{y}-01-01", 100.0 * FULL_TIME_HOURS * mean(by_year[y]) / th[size - 1]))
    if len(out) < 3:
        raise RuntimeError("inputs do not overlap")
    return out


def month_key(d):
    return d[:7]


def deflate(obs, cpi):
    """A price history restated in dollars of its latest reading's month, using the CPI.
    Each reading is scaled by its own month's index. Months after the latest CPI use the
    latest CPI (so the newest readings equal their prices as charged); a month missing
    inside the CPI's span (October 2025 was never published) uses the average of its
    neighbors. Readings before the CPI begins are dropped."""
    months = sorted((month_key(d), v) for d, v in cpi)
    if len(months) < 2:
        raise RuntimeError("no CPI")
    by_month = dict(months)
    first, last = months[0][0], months[-1][0]
    keys = [m for m, _ in months]

    def index_at(m):
        if m in by_month:
            return by_month[m]
        if m > last:
            return months[-1][1]
        if m < first:
            return None
        i = next(k for k, km in enumerate(keys) if km > m)      # neighbors around the gap
        return (months[i - 1][1] + months[i][1]) / 2

    base = index_at(month_key(obs[-1][0]))
    out = []
    for d, v in obs:
        c = index_at(month_key(d))
        if c:
            out.append((d, v * base / c))
    if len(out) < 3:
        raise RuntimeError("inputs do not overlap")
    return out


def derive(spec, by_id):
    """Compute a derived series from already-fetched ones. Returns [(date, value)]."""
    a = by_id.get(spec["a"])
    if not a:
        raise RuntimeError(f"missing input {spec['a']}")
    if spec["op"] == "avg3":
        vals = [v for _, v in a]
        return [(a[i][0], mean(vals[i - 2:i + 1])) for i in range(2, len(a))]
    if spec["op"] == "rebase":
        base = [v for d, v in a if spec["base_start"] <= d <= spec["base_end"]]
        if not base:
            raise RuntimeError("base window empty")
        m = mean(base)
        return [(d, 100.0 * v / m) for d, v in a]
    if spec["op"] == "diff":
        b = by_id.get(spec["b"])
        if not b:
            raise RuntimeError(f"missing input {spec['b']}")
        # Align on year-month: both inputs are monthly (or monthly-aggregated).
        bm = {month_key(d): v for d, v in b}
        out = [(d, v - bm[month_key(d)]) for d, v in a if month_key(d) in bm]
        if len(out) < 3:
            raise RuntimeError("inputs do not overlap")
        return out
    if spec["op"] == "deflate":
        b = by_id.get(spec["b"])
        if not b:
            raise RuntimeError(f"missing input {spec['b']}")
        return deflate(a, b)
    if spec["op"] == "ratio":
        # a as a percent of b, matched on the same date (both inputs share a frequency)
        b = by_id.get(spec["b"])
        if not b:
            raise RuntimeError(f"missing input {spec['b']}")
        bd = dict(b)
        out = [(d, 100.0 * v / bd[d]) for d, v in a if bd.get(d)]
        if len(out) < 3:
            raise RuntimeError("inputs do not overlap")
        return out
    if spec["op"] == "monthly_avg":
        return monthly_average(a)
    if spec["op"] == "scale":
        return [(d, v * spec["k"]) for d, v in a]
    if spec["op"] == "minus_part_b":
        # Dec 10: the check with the standard Part B premium taken out (part_b_paid)
        return [(d, v - p) for (d, v), (_, p) in zip(a, part_b_paid(a))]
    if spec["op"] == "pct_of_poverty":
        # Dec 25: a full-time year at wage a against the poverty line for a family of spec["size"]
        return pct_of_poverty(a, spec["size"])
    if spec["op"] == "cola_index":
        # typed COLAs (SS_COLA), on a monthly grid ending with input a's latest month
        return cola_index(a[-1][0], spec["base_start"], spec["base_end"])
    raise RuntimeError(f"unknown op {spec['op']}")


def monthly_average(obs):
    """Weekly or daily readings averaged by calendar month, dated the first of the month."""
    by_month = {}
    for d, v in obs:
        by_month.setdefault(month_key(d), []).append(v)
    return [(m + "-01", mean(vs)) for m, vs in sorted(by_month.items())]


def compute_tile(spec, by_id):
    """A tile's history computed from other tiles' histories (see the drive_cost tile). Returns [(date, value)]."""
    if spec["op"] == "cola_check":
        # Dec 10: the social_security tile, on a monthly grid ending with the latest month of the FRED series
        # `through` (the CPI index, not the cpi tile: a change from a year ago can lack the latest month, as
        # October 2026 does, October 2025 never having been published)
        through = get_observations(spec["through"], {"observation_start": "2020-01-01"})
        time.sleep(0.4)
        if not through:
            raise RuntimeError("missing input")
        return cola_check(through[-1][0], spec["anchor_month"], spec["anchor_dollars"])
    if spec["op"] == "per_mile_ratio":
        gas, elec = by_id.get(spec["gas"]), by_id.get(spec["electricity"])
        if not gas or not elec:
            raise RuntimeError("missing input")
        g = dict(monthly_average(gas))
        out = [(d, 100.0 * (v / spec["mi_per_kwh"]) / (g[d] / spec["mpg"])) for d, v in elec if g.get(d)]
        if len(out) < 3:
            raise RuntimeError("inputs do not overlap")
        return out
    if spec["op"] == "series_ratio":
        # a / b for two FRED series fetched here (they are not tiles), matched on the same date (Nov 3:
        # openings per job seeker). A month either series lacks is left out.
        params = {"observation_start": spec.get("start", "1776-07-04")}
        a = get_observations(spec["a"], params)
        time.sleep(0.4)
        b = dict(get_observations(spec["b"], params))
        time.sleep(0.4)
        k = spec.get("k", 1)                  # 100 for a percent (Nov 8: the tariff and interest-share tiles)
        out = [(d, k * v / b[d]) for d, v in a if b.get(d)]
        if len(out) < 3:
            raise RuntimeError("inputs do not overlap")
        return out
    raise RuntimeError(f"unknown op {spec['op']}")


def release_calendar(series_ids):
    """The last and next three scheduled release dates of every FRED release behind the given series,
    for the weekly check of what came out. Each failure is noted and skipped; never raises."""
    today = date.today().isoformat()
    releases = {}
    for sid in series_ids:
        try:
            r = fred_get("series/release", {"series_id": sid})["releases"][0]
        except Exception as e:
            print(f"  calendar: no release for {sid} ({e})", file=sys.stderr, flush=True)
            continue
        time.sleep(0.5)                        # FRED allows about 120 requests a minute
        rel = releases.setdefault(r["id"], {"id": r["id"], "name": r.get("name"), "link": r.get("link"), "series": []})
        rel["series"].append(sid)
    for rel in releases.values():
        try:
            data = fred_get("release/dates", {"release_id": rel["id"], "include_release_dates_with_no_data": "true",
                                              "sort_order": "desc", "limit": 400})
            ds = sorted({d["date"] for d in data.get("release_dates", [])})
            past = [d for d in ds if d <= today]
            rel["last"] = past[-1] if past else None
            rel["next"] = [d for d in ds if d > today][:3]
        except Exception as e:
            rel["error"] = str(e)[:160]
        time.sleep(0.5)
    out = sorted(releases.values(), key=lambda r: (r.get("next") or ["9999-12-31"])[0])
    return {"generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "releases": out}


def recession_spans(obs):
    """USREC 0/1 monthly -> [[start, end], ...] where end is the last month in recession."""
    spans, start, last = [], None, None
    for d, v in obs:
        if v >= 0.5 and start is None:
            start = d
        if v < 0.5 and start is not None:
            spans.append([start, last])
            start = None
        last = d
    if start is not None:
        spans.append([start, last])
    return spans


# ---------------------------------------------------------------------------
def main():
    out_path = sys.argv[1] if len(sys.argv) > 1 else "data/series.json"
    if not API_KEY:
        print("FRED_API_KEY is not set", file=sys.stderr)
        sys.exit(2)

    tiles_out = []
    for t in TILES:
        if "computed" in t:                     # built from other tiles once they are all fetched (below)
            tiles_out.append({"id": t["id"], "_spec": t})
            continue
        if t.get("provider") == "bls":          # BLS public API, not FRED (Nov 8); fail soft
            print(f"{t['id']:16s} {t['series']} (BLS)", flush=True)
            try:
                obs, source = fetch_bls_tile(t)
            except Exception as e:
                print(f"{t['id']:16s} BLS tile skipped: {e}", file=sys.stderr, flush=True)
                continue
            tiles_out.append({
                "id": t["id"], "section": t["section"], **({"more": True} if t.get("more") else {}),
                **{k: t[k] for k in ("added", "revised") if k in t},
                "agency": t.get("agency", ""), "title": t["title"], "subtitle": t["subtitle"], "note": t["note"],
                "freq": t["freq"], "display": t["display"], "source": source, "headline": None,
                "context": context_for(obs, t["freq"]),
                "observations": [[d, round(v, 3)] for d, v in obs],
            })
            continue
        print(f"{t['id']:16s} {t['series']}", flush=True)
        try:
            obs = get_observations(t["series"], t["params"])
            if t.get("flip"):                   # shown with the sign people use (see the deficit tile)
                obs = [(d, -v) for d, v in obs]
            time.sleep(0.4)
            info = get_series_info(t["series"])
            time.sleep(0.4)
            ctx = context_for(obs, t["freq"])
        except Exception as e:
            if not t.get("soft"):               # the original tiles still fail the run, as before
                raise
            print(f"{t['id']:16s} skipped (soft): {e}", file=sys.stderr, flush=True)   # Nov 10
            continue

        headline = None
        if "latest" in t:
            lt = t["latest"]
            lobs = get_observations(lt["series"], lt["params"])
            time.sleep(0.4)
            if lobs:
                headline = {"series": lt["series"], "date": lobs[-1][0], "value": lobs[-1][1],
                            "url": f"https://fred.stlouisfed.org/series/{lt['series']}"}

        tiles_out.append({
            "id": t["id"],
            "section": t["section"],
            **({"more": True} if t.get("more") else {}),   # behind its section's "More numbers" reveal (Nov 8)
            **{k: t[k] for k in ("added", "revised") if k in t},   # the New / Revised label (Nov 8)
            "agency": t.get("agency", ""),
            "title": t["title"],
            "subtitle": t["subtitle"],
            "note": t["note"],
            "freq": t["freq"],
            "display": t["display"],
            "source": {
                "series": t["series"],
                "url": f"https://fred.stlouisfed.org/series/{t['series']}",
                "fred_title": info["title"],
                "fred_units": info["units"],
                "frequency": info["frequency"],
                "seasonal_adjustment": info["seasonal_adjustment"],
                "last_updated": info["last_updated"],
                "transform": t["params"].get("units", "lin"),
            },
            "headline": headline,
            "context": ctx,
            "observations": [[d, round(v, 3)] for d, v in obs],
        })

    # Computed tiles (Nov 2): their history comes from other tiles' histories. Fail soft: a computed tile
    # that can't be built is dropped with a message; its inputs would already have failed the run.
    by_id = {t["id"]: t["observations"] for t in tiles_out if "observations" in t}
    for i, t in enumerate(tiles_out):
        spec = t.get("_spec")
        if not spec:
            continue
        try:
            obs = compute_tile(spec["computed"], by_id)
            print(f"{spec['id']:16s} computed from {', '.join(v for k, v in spec['computed'].items() if isinstance(v, str) and k not in ('op', 'start'))} ({len(obs)} obs)", flush=True)
            info = get_series_info(spec["series"])
            time.sleep(0.4)
        except Exception as e:
            print(f"{spec['id']:16s} computed tile skipped: {e}", file=sys.stderr, flush=True)
            tiles_out[i] = None
            continue
        by_id[spec["id"]] = obs
        tiles_out[i] = {
            "id": spec["id"], "section": spec["section"], **({"more": True} if spec.get("more") else {}),
            **{k: spec[k] for k in ("added", "revised") if k in spec},
            "agency": spec.get("agency", ""),
            "title": spec["title"], "subtitle": spec["subtitle"], "note": spec["note"],
            "freq": spec["freq"], "display": spec["display"], "computed": spec["computed"],
            "source": {
                "series": spec["series"],
                "url": f"https://fred.stlouisfed.org/series/{spec['series']}",
                "fred_title": info["title"], "fred_units": info["units"], "frequency": info["frequency"],
                "seasonal_adjustment": info["seasonal_adjustment"], "last_updated": info["last_updated"],
                "transform": "computed",
            },
            "headline": None,
            "context": context_for(obs, spec["freq"]),
            "observations": [[d, round(v, 3)] for d, v in obs],
        }
    tiles_out = [t for t in tiles_out if t]

    # Companion series for the detail page. Tolerant: one bad series is skipped.
    today = date.today().isoformat()
    companions_out = []
    for c in COMPANIONS:
        print(f"{c['id']:16s} {c['series']} (companion)", flush=True)
        try:
            params = dict(c["params"])
            params.setdefault("observation_end", today)   # NROU is projected years ahead
            obs = get_observations(c["series"], params)
            time.sleep(0.4)
            info = get_series_info(c["series"])
            time.sleep(0.4)
            if len(obs) < 3:
                raise RuntimeError("not enough observations")
        except Exception as e:
            print(f"  skipped: {e}", file=sys.stderr, flush=True)
            continue
        by_id[c["id"]] = obs
        companions_out.append({
            "id": c["id"], "label": c["label"], "for": c["for"], "why": c["why"], "freq": c["freq"],
            **{k: c[k] for k in ("panel", "display", "panel_title", "group", "group_note") if k in c},
            "source": {
                "series": c["series"],
                "url": f"https://fred.stlouisfed.org/series/{c['series']}",
                "fred_title": info["title"], "fred_units": info["units"],
                "frequency": info["frequency"], "last_updated": info["last_updated"],
                "transform": c["params"].get("units", "lin"),
            },
            "observations": [[d, round(v, 3)] for d, v in obs],
        })

    # Price tiles: the typical range and the "higher than" sentence come from the
    # inflation-adjusted history; the headline, comparisons and chart stay as charged.
    # Without the CPI the tile falls back to its raw history.
    for t in tiles_out:
        if t["display"].get("adjust") != "cpi":
            continue
        try:
            t["context_real"] = context_for(deflate(by_id[t["id"]], by_id["cpi_index"]), t["freq"])
        except Exception as e:
            print(f"{t['id']:16s} inflation-adjusted context skipped: {e}", file=sys.stderr, flush=True)

    for dv in DERIVED:
        try:
            obs = derive(dv, by_id)
        except Exception as e:
            print(f"{dv['id']:16s} skipped: {e}", file=sys.stderr, flush=True)
            continue
        print(f"{dv['id']:16s} derived ({len(obs)} obs)", flush=True)
        by_id[dv["id"]] = obs                   # so a later derived series can build on this one (Nov 2)
        companions_out.append({
            "id": dv["id"], "label": dv["label"], "for": dv["for"], "why": dv["why"], "freq": dv["freq"],
            "derived": {k: dv[k] for k in ("op", "a", "b", "k") if k in dv},
            **{k: dv[k] for k in ("panel", "display", "panel_title", "group", "group_note") if k in dv},
            "observations": [[d, round(v, 3)] for d, v in obs],
        })

    # First prints from ALFRED, incremental.
    try:
        companions_out.extend(update_first_prints(FIRST_PRINTS_STORE, {t["id"]: t for t in TILES}))
    except Exception as e:                     # belt and braces: never let this stage fail the run
        print(f"first prints skipped: {e}", file=sys.stderr, flush=True)

    # FHFA National Mortgage Database (not FRED). fetch_nmdb() never raises; the extra guard is belt and braces.
    try:
        nmdb = fetch_nmdb()
        companions_out.extend(nmdb)
        by_id.update({c["id"]: [tuple(o) for o in c["observations"]] for c in nmdb})
    except Exception as e:
        print(f"nmdb skipped: {e}", file=sys.stderr, flush=True)

    # Extra series for the household line on each tile. Latest value only; fail soft.
    extras = {}
    for x in EXTRAS:
        print(f"{x['id']:16s} {x['series']} (extra)", flush=True)
        try:
            obs = get_observations(x["series"], x["params"])
            time.sleep(0.4)
            if not obs:
                raise RuntimeError("no observations")
            extras[x["id"]] = {"series": x["series"], "label": x["label"], "date": obs[-1][0], "value": obs[-1][1],
                               "url": f"https://fred.stlouisfed.org/series/{x['series']}"}
            if len(obs) > 1:
                extras[x["id"]]["previous"] = {"date": obs[-2][0], "value": obs[-2][1]}
        except Exception as e:
            print(f"  skipped: {e}", file=sys.stderr, flush=True)
    try:
        household_lines(tiles_out, companions_out, extras)
    except Exception as e:
        print(f"household lines skipped: {e}", file=sys.stderr, flush=True)
    summaries = {}
    try:
        summaries = section_summaries(tiles_out)      # after the household lines, which two of them read
    except Exception as e:
        print(f"summaries skipped: {e}", file=sys.stderr, flush=True)
    try:                                              # the home page's In short (a missing input drops its clause)
        home = home_summary(tiles_out)
        if home:
            summaries["home"] = home
    except Exception as e:
        print(f"home summary skipped: {e}", file=sys.stderr, flush=True)

    print("recessions      USREC", flush=True)
    rec = get_observations(RECESSIONS_SERIES, {"observation_start": RECESSIONS_START})

    # Release calendar for the weekly article check: which releases came out and which are next.
    calendar = None
    try:
        ids = ([t["series"] for t in TILES if t.get("provider") != "bls"] + [c["series"] for c in COMPANIONS]
               + [x["series"] for x in EXTRAS])
        print("calendar        FRED release dates", flush=True)
        calendar = release_calendar(list(dict.fromkeys(ids)))
        print(f"  {len(calendar['releases'])} releases", flush=True)
    except Exception as e:                     # never let the calendar fail the run
        print(f"calendar skipped: {e}", file=sys.stderr, flush=True)

    payload = {
        "generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "attribution": "Source: FRED, Federal Reserve Bank of St. Louis. Underlying data from "
                       "the Bureau of Labor Statistics, Bureau of Economic Analysis, Census Bureau, "
                       "Energy Information Administration, Federal Reserve Board, Freddie Mac, the NBER and the International Monetary Fund. "
                       "Car insurance and child care prices from the BLS public data API.",
        "baseline": {"label": "2015–19 average", "start": BASELINE_START.isoformat(),
                     "end": BASELINE_END.isoformat()},
        "recessions": recession_spans(rec),
        "extras": extras,
        "calendar": calendar,
        "summaries": summaries,
        "tiles": tiles_out,
    }

    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    # Before launch (see SHOW_NEW_TILES): every tile goes to series-staged.json; series.json leaves out the new ones,
    # and the summary of the section only they fill, so the live pages see exactly what they saw before.
    staged_path = os.path.join(os.path.dirname(out_path) or ".", "series-staged.json")
    with open(staged_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, separators=(",", ":"), ensure_ascii=False)
    print(f"wrote {staged_path} ({os.path.getsize(staged_path)/1024:.0f} KB, {len(tiles_out)} indicators, staged)")
    hidden = (set() if SHOW_NEW_TILES else NEW_TILES) | (set() if SHOW_FARM_TILES else FARM_TILES)
    hidden_sections = (set() if SHOW_NEW_TILES else {"Household finances"}) | (set() if SHOW_FARM_TILES else {"Farm prices"})
    if hidden:
        payload = dict(payload, tiles=[t for t in tiles_out if t["id"] not in hidden],
                       summaries={k: v for k, v in summaries.items() if k not in hidden_sections})
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, separators=(",", ":"), ensure_ascii=False)
    size = os.path.getsize(out_path)
    print(f"wrote {out_path} ({size/1024:.0f} KB, {len(payload['tiles'])} indicators)")

    # Companions go in their own file so the main page never downloads them.
    comp_path = os.path.join(os.path.dirname(out_path) or ".", "companions.json")
    with open(comp_path, "w", encoding="utf-8") as f:
        json.dump({"generated": payload["generated"], "companions": companions_out},
                  f, separators=(",", ":"), ensure_ascii=False)
    print(f"wrote {comp_path} ({os.path.getsize(comp_path)/1024:.0f} KB, {len(companions_out)} companion series)")


if __name__ == "__main__":
    main()
