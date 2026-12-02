<!--
DRAFT: do not publish until you've built the report yourself.
When it's done:
  1. Replace every TODO with what you actually built and found.
  2. Copy your best screenshot to ~/code/portfolio/public/case-sla-overview.png
  3. Save this file (without this comment) as ~/code/portfolio/content/projects/case-sla-insights.md
  4. Push to main; the site redeploys automatically.
-->
---
title: Case and SLA insights in Power BI over Dataverse
client: Personal project, synthetic data
summary: A Power BI report on Dataverse support-case data that tracks SLA compliance, backlog, agent workload, and customer satisfaction, with drill-through to individual cases and row-level security by region.
role: Designer and developer: Dataverse data model, Power BI model, DAX, and report
platform: [Power BI, DAX, Power Query, Dataverse, Power Platform]
year: "2026"
url: https://github.com/epetersendev/case-sla-insights
order: 3
---

![The Overview page of the Case and SLA insights report](/case-sla-overview.png)

## The problem

Support teams on Dynamics 365 and Dataverse usually know their open case count, but not
whether they're keeping their SLA promises, where the backlog is building, or how missed SLAs
affect customer satisfaction. I built a report that answers those questions from the case
data itself.

## What I built

- **A Dataverse data model** in its own solution: custom Case and Agent tables, Account
  extended with region and service tier, choice columns for category, priority, origin,
  queue, and status, and SLA target and actual dates on every case. 1,500 synthetic cases
  covering 12 months.
- **A Power BI model** connected to Dataverse in Import mode, with a proper date table and two
  date relationships (opened and resolved). The resolved relationship is inactive and turned
  on with `USERELATIONSHIP`, so "cases opened" and "cases resolved" can share one timeline.
- **DAX measures** for first response and resolution SLA %, backlog at the end of any period,
  average and median resolution time, CSAT, and month-over-month change.
- **Three report pages:** an executive overview, a backlog and workload page for team leads,
  and a drill-through page that lists the individual cases behind any number.
- **Row-level security by region**, so a regional manager sees only their accounts.

## Key decisions

- **Import mode over DirectQuery.** The data is small and refreshed daily, so Import gives
  fast visuals and full DAX support. TODO: one sentence on when you'd switch.
- **A fixed "as of" date for case aging**, so screenshots and demos stay consistent; a live
  report would use the refresh time instead.
- **A custom Case table instead of the standard one**, so the project runs in any Dataverse
  environment, with or without the Customer Service app.

## What the report shows

- TODO: the July–August SLA drop in your own words, with the numbers from your report.
- TODO: which queue or priority drove it (check the Backlog & workload page).
- TODO: how CSAT tracks with missed SLAs.

## Source

The Dataverse solution, data generator, DAX, and Power BI file are on
[GitHub](https://github.com/epetersendev/case-sla-insights). All data is fictional.
