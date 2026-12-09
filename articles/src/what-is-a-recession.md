---
title: What a Recession Is, and Why Nobody Can Tell You When One Starts
dek: The official call comes from a committee of economists, months after the fact, and "two quarters of falling GDP" is a rule of thumb it doesn't use. Before the call there are warning lights. Since 2022 all three have gone off, and no recession followed.
date: 2026-10-29
kind: concept
explains: sahm_rule
label: Recessions
hook: who calls one, and the warning lights before the call
order: 8
updated: 2026-12-07
also: economic slowdown
---

## In one sentence

A recession is a significant decline in economic activity that spreads across the economy and lasts more than a few months, as dated, month by month and long after the fact, by the Business Cycle Dating Committee of the National Bureau of Economic Research, a private nonprofit.

No law defines the word and no agency declares one. The committee judges three things: how deep the decline is, how widely it spreads and how long it lasts, and a lot of one can partly make up for less of another. It watches six monthly measures: real personal income less government transfers, payroll jobs, employment from the household survey, real consumer spending, inflation-adjusted manufacturing and trade sales, and industrial production. There is no formula. Lately it has leaned most on income and payroll jobs. The peak it names is the last month of the expansion; the trough is the last month of the recession.

## The analogy

A drought. One dry month is just a dry month. Nobody can say a drought began in May until June, July and August have also come up dry, and the official declaration arrives after farmers have already lost a crop.

The committee works the same way. It waits until a decline is deep, broad and long enough that later revisions won't undo it, which takes months:

<table><thead><tr><th>Recession</th><th>Peak</th><th>Peak announced</th><th>Trough</th><th>Trough announced</th></tr></thead><tbody><tr><td>1981–82</td><td>July 1981</td><td>Jan. 6, 1982 (6 months later)</td><td>Nov. 1982</td><td>July 8, 1983 (8 months)</td></tr><tr><td>1990–91</td><td>July 1990</td><td>Apr. 25, 1991 (9 months)</td><td>Mar. 1991</td><td>Dec. 22, 1992 (21 months)</td></tr><tr><td>2001</td><td>Mar. 2001</td><td>Nov. 26, 2001 (8 months)</td><td>Nov. 2001</td><td>July 17, 2003 (20 months)</td></tr><tr><td>2007–09</td><td>Dec. 2007</td><td>Dec. 1, 2008 (12 months)</td><td>June 2009</td><td>Sept. 20, 2010 (15 months)</td></tr><tr><td>2020</td><td>Feb. 2020</td><td>June 8, 2020 (4 months)</td><td>Apr. 2020</td><td>July 19, 2021 (15 months)</td></tr></tbody></table>

Twice, in 1991 and 2020, the recession was already over when its start was announced. In 2001 the announcement came in what turned out to be its last month. The almanac's gray recession bars come from this record, so they always arrive late.

## Why two quarters isn't the rule

"Two quarters in a row of falling GDP" is a newspaper rule of thumb, not the definition, and the committee says plainly that it doesn't use it. It usually agrees with the committee, but not always, in both directions.

**Recessions without two down quarters.** In today's data, 10 of the 12 recessions since 1948 had at least two consecutive quarters of falling real GDP. The two that didn't are 1960–61 and 2001. In 2001 output fell, rose, fell and rose: −1.3%, +2.5%, −1.6% and +1.1% at annual rates. Jobs were falling every month, and the committee called it.

**Two down quarters without a recession.** In 2022 the first estimates showed GDP falling at a 1.4% rate in the first quarter and, by late July, 0.9% in the second, with the first revised to −1.6%. Over the same six months employers added about 2.5 million jobs and unemployment fell from 4.0% to 3.6%. Much of the first-quarter drop came from a jump in imports, weaker exports and businesses rebuilding inventories more slowly, items that swing GDP without telling you much about jobs or spending. Revised data now show the first quarter at −1.0% and the second at +0.6%: by current figures, there were never two. The committee never called a 2022 recession.

GDP has two other problems as a recession clock. It comes quarterly and is revised for years (see [Revisions and vintages](revisions-and-vintages.html)), and it measures output from the spending side only. The committee gives equal weight to the income side, gross domestic income, which often tells a different story in the same quarter.

## How it reaches your kitchen table

**Jobs, first and longest.** A recession is felt mostly as layoffs, and unemployment keeps rising after the recession has officially ended. It went from 5.0% to 10.0% in 2007–09, peaking in October 2009, four months after the trough. In 2001 it went from 4.4% to 6.3%, peaking in June 2003, a year and a half after the recession ended. In 2020 it jumped from 3.5% to 14.8% in two months.

**Raises, a year or two later.** Pay growth slows as job seekers outnumber openings. Hourly pay was rising about 3.8% a year in 2008; by October 2012 it was 1.2%.

**Prices and rates: down.** Recessions usually cool inflation, sometimes past zero. Consumer prices were up 5.5% from a year earlier in July 2008 and down 2.0% a year later. The Fed cuts: from 5.25% in mid-2007 to nearly zero by December 2008, and from about 1.6% to nearly zero in March 2020. Savings and money-market yields fall with it within weeks; mortgage rates follow the 10-year yield, which usually falls too.

**Not evenly.** Most people keep their jobs in a recession. The cost lands hard on the ones who don't, and on people trying to get their first job or change jobs. See [You're Looking for Work](you-are-looking-for-work.html).

## The warning lights

Because the official call comes so late, people watch indicators that have turned before or at the start of past recessions. Three are on the almanac's charts.

**The Sahm rule: unemployment's direction.** Take the three-month average of the unemployment rate and compare it with its lowest three-month average of the previous year. A rise of half a point or more is the signal. Claudia Sahm, then an economist at the Federal Reserve Board, designed it in 2019 not as a forecast but as a trigger for automatic stimulus payments, so that relief could start without waiting for the committee. In the real-time version on FRED, built from the unemployment figures as first published, it crossed 0.5 within four months of the start of every recession since 1970. It also crossed twice without one: for one month in late 1976, and in 2024, when the July figure, released August 2, put it at 0.53. It peaked at 0.57 in August and fell back below 0.5 by October. In {{v sahm period else="September 2026"}} it read {{v sahm fmt=num2 else="0.00"}}.

{{chart id=unemployment range=50y ov=sahm,sahm_threshold caption="Unemployment rate with the Sahm indicator and its 0.5 threshold. The indicator crosses the line at or just after the start of each recession, and in 2024 without one."}}

**Jobless claims: layoffs, weekly.** New claims for unemployment benefits arrive every Thursday, so they move first. A common rule watches for the four-week average to rise about 50,000 above its low of the past year. By this site's count, using the four-week average since 1967, that happened within about a year of the start of all eight recessions since, and about ten other times when no recession followed, among them after Hurricane Katrina in 2005 and in mid-2023. Claims catch layoffs, not a freeze in hiring, so they can stay low in a weakening market (see [What jobless claims are](what-are-jobless-claims.html)). The four-week average was about {{v claims fmt=thousands}} in {{v claims period}}, {{fig claims_history_pos}}.

{{chart id=claims range=50y caption="New jobless claims, four-week average, with recessions shaded. Each recession starts with a rise; so do several false alarms."}}

**The yield curve: what bond buyers expect.** The 10-year Treasury yield minus the 3-month yield is normally positive, because lenders want more to tie money up for longer. When it falls below zero, an "inverted" curve, bond buyers expect the Fed to cut rates, usually because they expect a slowdown. The Federal Reserve Bank of New York turns the spread into a probability of recession twelve months ahead. On October 2026's spread it gave 12.4% for October 2027; on the spring 2023 spread its formula gave about 70%. Since the daily series begins in 1982, the curve first inverted 11 to 23 months before each of the four recession peaks, and gave one false alarm, five days in 1998. Then came the inversion of 2022–24: from October 25, 2022 to December 12, 2024, 534 trading days, by far the longest in the series (the next, in 2006–07, lasted 217), and as deep as −1.89 points on May 4, 2023. It dipped below zero briefly several times in 2025. On October 29, 2026 it stood at +0.80 points. {{due 2026-12-14 "New York Fed's monthly recession probability (the 12.4% above); its Prob_Rec.pdf still showed the October spread on Dec 7"}} The almanac's line is the monthly average, computed from the Fed's 10-year and 3-month yields; FRED publishes the daily series as T10Y3M.

{{chart id=ten_year range=50y ov=ten_minus_3m height=720 caption="The 10-year Treasury yield, with the 10-year minus 3-month spread in the panel underneath. Below the zero line, the curve is inverted."}}

**What they say now.** As of late October 2026, none of the three is lit: the Sahm indicator is at zero, claims are low and the curve is upright. Growth was strong in the third quarter, at a 3.4% pace in the first estimate, raised on November 25 to [4.3%](https://www.bea.gov/data/gdp/gross-domestic-product), while hiring stayed thin (see [Growth Without Hiring](growth-without-hiring.html)). The lights describe the job market and the bond market's expectations. They can't see a shock from outside, an oil embargo or a virus, before it hits; the curve's 2019 inversion counts as a hit for 2020, though few think the bond market foresaw a pandemic. {{check sahm.value < 0.5 "none of the lights is lit: Sahm"}} {{check fig:claims_rule_last <= 2023-12-31 "none of the lights is lit: claims"}} {{check ten_minus_3m.value > 0 "none of the lights is lit: the curve"}} {{due 2026-12-24 "BEA's third estimate of Q3 GDP (Dec 23): 'raised on November 25 to 4.3%'"}}

## Where the analogy breaks

A drought comes down to one number, rainfall. A recession is a judgment across six measures with no formula, which is why careful people can look at the same months and disagree until the committee speaks, and sometimes after.

And a drought declaration does something: it releases aid. The committee's announcement triggers nothing. No federal program switches on when it speaks; extended unemployment benefits, for instance, turn on by each state's own unemployment rate. Closing that gap, with help that starts by itself when unemployment turns up, is the problem Sahm's rule was invented to solve.

## What people argue about

**Two quarters or the committee.** In July 2022, with a second down quarter about to be reported, the White House Council of Economic Advisers wrote that two quarters of falling GDP is neither the official definition nor how economists judge the business cycle, and that the broad measures (jobs, spending, production, income) were not signaling a recession. A week later Senators Tim Scott, Ted Cruz and Cynthia Lummis introduced a resolution affirming two consecutive quarters of falling GDP as the definition, and accused the administration of trying to redefine the word to avoid admitting a recession. Revisions have since removed the second down quarter and the committee never called one. Whether a definition nobody can apply until a year later serves the public better than a crude rule anyone can check is the part the revisions didn't settle.

**Whether the warning lights failed.** All three lit up in 2022–24 and no recession came. On the curve: Campbell Harvey, whose 1986 dissertation tied the yield curve to future economic growth, argued in March 2024 that calling it a false signal was premature, since recessions have usually started after the curve turns upright again, and that the curve can soften the downturn it predicts, because companies that see it trim investment and hiring early. By October 2024 he allowed that this might be the time it gives a false signal, in part because so many people now watch it. Two Federal Reserve Board economists, Eric Engstrom and Steven Sharpe, had argued in 2022 that the most-watched spread, 10-year minus 2-year, gives a muddled signal pushed around by risk premiums, and that a near-term spread tracking what markets expect the Fed to do over the next 18 months or so gives a cleaner one. Economists at the San Francisco Fed had argued earlier, in 2018, that a favorite reason for discounting an inversion, that the Fed's bond buying had pushed long-term rates down, doesn't hold up in the data. On unemployment: Sahm herself wrote in July 2024 that her rule was likely overstating the weakness, because immigration and the pandemic had swollen the number of people newly looking for work, and said in August that the U.S. was not in a recession despite the indicator bearing her name. Pascal Michaillat and Emmanuel Saez, of UC Santa Cruz and UC Berkeley, built a version from unemployment and job openings together and, on August 2024 data, put the chance that a recession had already begun at 48%. One side reads 2022–24 as the pandemic scrambling indicators built on older patterns; the other, as the indicators catching a real slowdown that was softened, by companies' early caution, as Harvey argues, or by the Fed's rate cuts in late 2024. The next recession will be the test.

## See also

- [What GDP is](what-is-gdp.html): the number the two-quarter rule uses, and why it is revised.
- [The unemployment rate](what-is-the-unemployment-rate.html) and [jobless claims](what-are-jobless-claims.html): two of the warning lights, in detail.
- [The 10-year Treasury yield](what-is-the-10-year-yield.html): the long end of the yield curve.
- [The Frozen Job Market](the-frozen-job-market.html): low layoffs, low hiring, and what that combination has meant before.
- The almanac's charts: [unemployment with the Sahm indicator](../chart.html?id=unemployment&ov=sahm,sahm_threshold), [jobless claims](../chart.html?id=claims), [the 10-year yield with the spread](../chart.html?id=ten_year&ov=ten_minus_3m).

## Sources

- [National Bureau of Economic Research, Business Cycle Dating](https://www.nber.org/research/business-cycle-dating), the definition and the six measures; [the committee's procedure, questions and answers](https://www.nber.org/research/business-cycle-dating/business-cycle-dating-procedure-frequently-asked-questions), on the two-quarter rule and GDI; [announcements](https://www.nber.org/research/business-cycle-dating/business-cycle-dating-committee-announcements) and [the chronology](https://www.nber.org/research/data/us-business-cycle-expansions-and-contractions).
- [FRED: Real GDP growth (A191RL1Q225SBEA)](https://fred.stlouisfed.org/series/A191RL1Q225SBEA), current figures for 2001 and 2022 and the count of recessions with two down quarters; [NBER recession months (USREC)](https://fred.stlouisfed.org/series/USREC).
- [BEA, GDP, first quarter 2022, advance estimate](https://www.bea.gov/news/2022/gross-domestic-product-first-quarter-2022-advance-estimate) and [second quarter 2022, advance estimate](https://www.bea.gov/news/2022/gross-domestic-product-second-quarter-2022-advance-estimate).
- [FRED: Unemployment rate (UNRATE)](https://fred.stlouisfed.org/series/UNRATE), [nonfarm payrolls (PAYEMS)](https://fred.stlouisfed.org/series/PAYEMS), [average hourly earnings (AHETPI)](https://fred.stlouisfed.org/series/AHETPI), [CPI (CPIAUCSL)](https://fred.stlouisfed.org/series/CPIAUCSL), [Fed funds rate (FEDFUNDS)](https://fred.stlouisfed.org/series/FEDFUNDS).
- [Claudia Sahm, "Direct Stimulus Payments to Individuals," The Hamilton Project, May 2019](https://www.hamiltonproject.org/papers/direct-stimulus-payments-to-individuals); [FRED: Real-time Sahm rule indicator (SAHMREALTIME)](https://fred.stlouisfed.org/series/SAHMREALTIME); [Sahm, "Sahm-thing more on the Sahm rule," July 26, 2024](https://stayathomemacro.substack.com/p/sahm-thing-more-on-the-sahm-rule); [Sahm, Bloomberg Opinion, August 7, 2024](https://www.bloomberg.com/opinion/articles/2024-08-07/the-sahm-rule-is-warning-of-recession-but-claudia-sahm-isn-t-sold).
- [Pascal Michaillat and Emmanuel Saez, "Has the Recession Started?" (2024)](https://arxiv.org/abs/2408.05856).
- [FRED: Initial claims, four-week average (IC4WSA)](https://fred.stlouisfed.org/series/IC4WSA), the basis for this site's count of claims signals.
- [FRED: 10-year (GS10)](https://fred.stlouisfed.org/series/GS10) and [3-month (GS3M)](https://fred.stlouisfed.org/series/GS3M) Treasury yields, and the daily spread [T10Y3M](https://fred.stlouisfed.org/series/T10Y3M), for the inversion dates.
- [Federal Reserve Bank of New York, The Yield Curve as a Leading Indicator](https://www.newyorkfed.org/research/capital_markets/ycfaq), and [its monthly probabilities](https://www.newyorkfed.org/medialibrary/media/research/capital_markets/Prob_Rec.pdf); [Arturo Estrella and Frederic Mishkin, "The Yield Curve as a Predictor of U.S. Recessions" (1996)](https://www.newyorkfed.org/research/current_issues/ci2-7.pdf).
- [Campbell Harvey, "Can the Fed Pull Off a Soft Landing?", CFA Institute, March 13, 2024](https://rpc.cfainstitute.org/blogs/enterprising-investor/2024/can-the-fed-pull-off-a-soft-landing); [NPR, October 23, 2024](https://www.npr.org/2024/10/23/nx-s1-5161599/are-we-saying-goodbye-to-the-flawless-record-of-this-recession-predictor).
- [Eric Engstrom and Steven Sharpe, "(Don't Fear) The Yield Curve, Reprise," FEDS Notes, March 2022](https://www.federalreserve.gov/econres/notes/feds-notes/dont-fear-the-yield-curve-reprise-20220325.html); [Michael Bauer and Thomas Mertens, "Information in the Yield Curve about Future Recessions," FRBSF Economic Letter, August 2018](https://www.frbsf.org/wp-content/uploads/el2018-20.pdf).
- [Council of Economic Advisers, "How Do Economists Determine Whether the Economy Is in a Recession?", July 21, 2022](https://bidenwhitehouse.archives.gov/cea/written-materials/2022/07/21/how-do-economists-determine-whether-the-economy-is-in-a-recession/); [Sen. Tim Scott, resolution on the definition of a recession, July 28, 2022](https://www.scott.senate.gov/media-center/press-releases/scott-cruz-and-lummis-introduce-resolution-affirming-historic-definition-of-a-recession).
- [U.S. Department of Labor, Extended Benefits](https://oui.doleta.gov/unemploy/extenben.asp), and [the trigger rules](https://www.dol.gov/agencies/eta/research/publications/extended-benefit-triggers): each state's insured or total unemployment rate.
