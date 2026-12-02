"""Generate synthetic support-case data for the Case & SLA Insights Power BI project.

Writes three CSV files next to this script, ready for the Dataverse Data Import Wizard:
  accounts.csv  -> Account (standard table, plus ep_sector, ep_region, ep_servicetier)
  agents.csv    -> ep_agent (custom table)
  cases.csv     -> ep_case  (custom table, lookups to Account and ep_agent by name)

All data is fictional. The seed is fixed, so every run produces the same files.
Run:  python3 generate_data.py
"""

import csv
import math
import os
import random
from datetime import datetime, timedelta

SEED = 20261201
START = datetime(2025, 12, 1)
END = datetime(2026, 11, 30, 23, 59)
CASE_COUNT = 1500
OUT = os.path.dirname(os.path.abspath(__file__))

rng = random.Random(SEED)

# ---------------------------------------------------------------- reference data
REGIONS = ["Central", "East", "West"]
TIERS = ["Standard", "Premium"]
INDUSTRIES = ["Healthcare", "Education", "Nonprofit", "Manufacturing", "Professional Services"]
ACCOUNT_WORDS_A = ["Northwind", "Bluebonnet", "Cedar", "Summit", "Lakeside", "Redwood", "Prairie",
                   "Harbor", "Ironwood", "Silverline", "Riverbend", "Granite", "Aspen", "Copperfield"]
ACCOUNT_WORDS_B = ["Health", "Academy", "Foundation", "Industries", "Partners", "Clinic", "Institute"]

CATEGORIES = ["Billing", "Technical", "Account Access", "Certification", "Membership"]
CATEGORY_WEIGHTS = [0.18, 0.34, 0.16, 0.20, 0.12]
PRIORITIES = ["High", "Normal", "Low"]
PRIORITY_WEIGHTS = [0.15, 0.60, 0.25]
ORIGINS = ["Email", "Phone", "Web", "Portal"]
ORIGIN_WEIGHTS = [0.35, 0.20, 0.15, 0.30]

# SLA targets in hours, by priority
FIRST_RESPONSE_HOURS = {"High": 1, "Normal": 4, "Low": 8}
RESOLVE_HOURS = {"High": 24, "Normal": 72, "Low": 120}

QUEUE_FOR_CATEGORY = {
    "Billing": "Billing",
    "Technical": "Tier 2",
    "Account Access": "Tier 1",
    "Certification": "Tier 1",
    "Membership": "Tier 1",
}

AGENTS = [
    ("Avery Collins", "Tier 1"), ("Jordan Reyes", "Tier 1"), ("Morgan Patel", "Tier 1"),
    ("Riley Chen", "Tier 1"), ("Casey Nguyen", "Tier 1"),
    ("Taylor Brooks", "Tier 2"), ("Quinn Foster", "Tier 2"), ("Drew Ramirez", "Tier 2"),
    ("Skyler Hayes", "Tier 2"),
    ("Jamie Ortiz", "Billing"), ("Rowan Kim", "Billing"), ("Parker Lane", "Billing"),
]


def weighted(options, weights):
    return rng.choices(options, weights=weights, k=1)[0]


def fmt(dt):
    return dt.strftime("%Y-%m-%d %H:%M") if dt else ""


# ---------------------------------------------------------------- accounts
names = set()
accounts = []
while len(accounts) < 40:
    name = f"{rng.choice(ACCOUNT_WORDS_A)} {rng.choice(ACCOUNT_WORDS_B)}"
    if name in names:
        continue
    names.add(name)
    accounts.append({
        "Account Name": name,
        "Sector": rng.choice(INDUSTRIES),
        "Region": rng.choice(REGIONS),
        "Service Tier": weighted(TIERS, [0.7, 0.3]),
    })
# Premium accounts raise more cases
account_weights = [2.0 if a["Service Tier"] == "Premium" else 1.0 for a in accounts]

# ---------------------------------------------------------------- agents
agents = []
for i, (name, team) in enumerate(AGENTS):
    agents.append({
        "Agent Name": name,
        "Team": team,
        "Hire Date": fmt(datetime(2019 + i % 6, 1 + (i * 5) % 12, 1 + (i * 7) % 27)).split(" ")[0],
    })
agents_by_team = {}
for a in agents:
    agents_by_team.setdefault(a["Team"], []).append(a["Agent Name"])


# ---------------------------------------------------------------- cases
def staffing_factor(dt):
    """Slower handling in July and August 2026 (summer staffing gap), so the
    report has a real story to find."""
    return 1.8 if dt.year == 2026 and dt.month in (7, 8) else 1.0


def lognormal_hours(median, spread):
    return median * math.exp(rng.gauss(0, spread))


total_minutes = int((END - START).total_seconds() // 60)
cases = []
for n in range(1, CASE_COUNT + 1):
    # Weekday business hours are busier
    while True:
        opened = START + timedelta(minutes=rng.randrange(total_minutes))
        weekday_ok = opened.weekday() < 5 or rng.random() < 0.25
        hours_ok = 7 <= opened.hour <= 19 or rng.random() < 0.2
        if weekday_ok and hours_ok:
            break

    category = weighted(CATEGORIES, CATEGORY_WEIGHTS)
    priority = weighted(PRIORITIES, PRIORITY_WEIGHTS)
    origin = weighted(ORIGINS, ORIGIN_WEIGHTS)
    queue = QUEUE_FOR_CATEGORY[category]
    # Some Tier 1 cases escalate to Tier 2
    if queue == "Tier 1" and rng.random() < 0.12:
        queue = "Tier 2"
    account = rng.choices(accounts, weights=account_weights, k=1)[0]
    agent = rng.choice(agents_by_team[queue])
    slow = staffing_factor(opened) * (1.4 if queue == "Tier 2" else 1.0)

    fr_target = FIRST_RESPONSE_HOURS[priority]
    rs_target = RESOLVE_HOURS[priority]
    first_response_by = opened + timedelta(hours=fr_target)
    resolve_by = opened + timedelta(hours=rs_target)

    first_response = opened + timedelta(hours=lognormal_hours(fr_target * 0.55 * slow, 0.6))
    resolve_hours = lognormal_hours(rs_target * 0.5 * slow, 0.7)
    resolved = opened + timedelta(hours=resolve_hours)

    status = "Resolved"
    if rng.random() < 0.03:
        status = "Cancelled"
    # Recent cases are often still open, so the backlog page has data
    days_before_end = (END - opened).days
    if resolved > END or (days_before_end < 21 and rng.random() < 0.45 * (1 - days_before_end / 21)):
        status = "Active"
        resolved = None
    if first_response > END:
        first_response = None

    csat = ""
    if status == "Resolved" and rng.random() < 0.55:  # not every customer answers the survey
        met = resolved <= resolve_by
        base = 4.4 if met else 3.1
        csat = str(max(1, min(5, round(rng.gauss(base, 0.8)))))

    cases.append({
        "Case Number": f"CAS-{n:05d}",
        "Title": f"{category} request from {account['Account Name']}",
        "Account": account["Account Name"],
        "Agent": agent,
        "Category": category,
        "Priority": priority,
        "Origin": origin,
        "Queue": queue,
        "Case Status": status,
        "Opened On": fmt(opened),
        "First Response By": fmt(first_response_by),
        "First Response On": fmt(first_response),
        "Resolve By": fmt(resolve_by),
        "Resolved On": fmt(resolved) if status == "Resolved" else "",
        "CSAT": csat,
    })

cases.sort(key=lambda c: c["Opened On"])
for i, c in enumerate(cases, start=1):  # number cases in the order they were opened
    c["Case Number"] = f"CAS-{i:05d}"


def write(name, rows):
    path = os.path.join(OUT, name)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"{name}: {len(rows)} rows")


write("accounts.csv", accounts)
write("agents.csv", agents)
write("cases.csv", cases)
