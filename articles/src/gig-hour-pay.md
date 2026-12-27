---
title: What Does a Gig Hour Pay?
title_tag: Gig Pay Calculator: What Does a Gig Hour Pay After Miles and Tax?
dek: An app shows what a week of driving or delivering brought in. It doesn't show what the miles cost or the tax that comes due later. Enter one week and see what was left for each hour.
date: 2027-01-22
release: 2027-01-22
kind: tool
also: gig pay calculator, rideshare earnings calculator, delivery driver pay, uber driver pay, doordash pay, net hourly pay
more_tools: take-home-per-hour, car-ownership-cost
---

<div class="mt-mount" data-tool="gig"><p class="rb-noscript">This tool needs JavaScript. The section How it's worked out, below, explains the arithmetic.</p></div>
<script src="../assets/moneytools.js?v=20261226a"></script>

## How it's worked out

What the apps paid plus tips is what the week brought in. Divided by your hours online, that is the hourly figure before costs.

The miles are charged at the cost per mile you enter. Left blank, that is the [IRS standard mileage rate](https://www.irs.gov/tax-professionals/standard-mileage-rates), {{fig gig_rate else="76 cents"}} a mile for {{fig gig_rate_months else="July to December 2026"}}. The IRS bases the rate on a yearly study of what it costs to run a car, and a driver who uses it doesn't separately deduct gas, repairs, tires, insurance, registration or the car's loss of value. A paid-off older car can cost less a mile than the rate and a newer financed one more. [What Does It Cost to Own a Car?](/tools/car-ownership-cost.html) works out your own figure.

Whether the full rate is the right cost for app driving is disputed. A [2024 University of California, Berkeley study](https://laborcenter.berkeley.edu/gig-passenger-and-delivery-driver-pay-in-five-metro-areas/) of driver pay charged every mile at the IRS rate. App companies objected to the rate, and to counting waiting time, [when the study came out](https://www.sfexaminer.com/news/technology/california-gig-drivers-make-below-minimum-wage-study-shows/article_5127a56a-1896-11ef-9f69-1b903bf38d46.html).

Self-employment tax is Social Security and Medicare tax. At a job the worker and the employer each pay half; a self-employed person pays both halves, [15.3%](https://www.irs.gov/businesses/small-businesses-self-employed/self-employment-tax-social-security-and-medicare-taxes) in all, figured on [92.35%](https://www.irs.gov/taxtopics/tc554) of what is left after business costs. That works out to about 14.1%.

This tool figures the tax with the standard mileage rate, [one of two methods the IRS allows](https://www.irs.gov/taxtopics/tc510). Under that method the deduction is the miles times the IRS rate, whatever the car really cost, so the tax line uses the IRS rate even when you enter your own cost per mile. The other method, actual expenses, isn't covered here.

What's left for the week is what it brought in, less the miles, your other costs and the tax. That amount is divided by your hours online, by your hours on trips if you enter them, and by your miles.

The tool leaves out four things. No self-employment tax is due on less than $400 of net earnings in a year. Part of the tax can be taken off income before income tax is figured, which lowers income tax a little. The Social Security part of the tax stops above a yearly earnings cap. And a week that loses money lowers the tax owed on other weeks; this tool shows no tax for that week and stops there.

Whether waiting time counts as work is disputed too, so the tool shows the week both ways when you enter both kinds of hours.

The example week is made up. Nothing you type is saved or sent anywhere. A link carries your numbers only if you copy one with them.

## Read more

- [The Tax Bill Nobody Withheld: Gig Work and Side Hustles](gig-work-taxes.html): why gig pay turns into a tax bill, and how to set money aside for it.
- [You work for a wage](you-work-for-a-wage.html): the numbers that reach a paycheck.

{{due 2027-01-04 "IRS 2027 business mileage rate: add it to IRS_MILEAGE in tools/figures.py (the gig-hour tool and this page read it), and check the Social Security earnings cap sentence"}}
