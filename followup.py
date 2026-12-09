"""Questions 8-12 in PLAN.md. Reads data/ (HPD files and FBI downloads), writes results/followup.json
(aggregates only)."""
import json
import math
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

import analyze

ROOT = Path(__file__).parent
REG = ROOT / "data" / "region"
FULL = range(2019, 2026)


def sundays(year, month):
    d = date(year, month, 1)
    first = d + timedelta(days=(6 - d.weekday()) % 7)
    return [first + timedelta(weeks=i) for i in range(5) if (first + timedelta(weeks=i)).month == month]


def poisson_ratio(a1, a2, c1, c2):
    """Difference-in-differences ratio (a2/a1)/(c2/c1) with a 95% interval."""
    if min(a1, a2, c1, c2) == 0:
        return None
    lr = math.log(a2 / a1) - math.log(c2 / c1)
    se = math.sqrt(1 / a1 + 1 / a2 + 1 / c1 + 1 / c2)
    return {"ratio": round(math.exp(lr), 3), "low": round(math.exp(lr - 1.96 * se), 3), "high": round(math.exp(lr + 1.96 * se), 3),
            "counts": {"treated_before": a1, "treated_after": a2, "control_before": c1, "control_after": c2}}


# 11. darkness -----------------------------------------------------------------------------------
CONTROL_HOURS = set(range(10, 16)) | set(range(20, 24)) | set(range(0, 4))


def darkness(rows):
    out = {}
    tests = {"fall": (lambda y: sundays(y, 11)[0], {17, 18}), "spring": (lambda y: sundays(y, 3)[1], {19})}
    crimes = {"robbery": {"120"}, "aggravated_assault": {"13A"}, "car_break_ins": {"23F"}}
    for season, (change_day, treated) in tests.items():
        for crime, codes in crimes.items():
            a1 = a2 = c1 = c2 = 0
            per_year = []
            for y in FULL:
                ch = change_day(y)
                ya = Counter()
                for r in rows:
                    if r["code"] not in codes or r["hour"] is None:
                        continue
                    delta = (r["date"] - ch).days
                    if not -21 <= delta < 21:
                        continue
                    after = delta >= 0
                    grp = "t" if r["hour"] in treated else "c" if r["hour"] in CONTROL_HOURS else None
                    if grp:
                        ya[(grp, after)] += r["n"]
                a1 += ya[("t", False)]; a2 += ya[("t", True)]; c1 += ya[("c", False)]; c2 += ya[("c", True)]
                per_year.append({"year": y, "change": ch.isoformat(), **{f"{g}_{'after' if a else 'before'}": n for (g, a), n in ya.items()}})
            res = poisson_ratio(a1, a2, c1, c2)
            if res:
                res["effect"] = res["ratio"] > 1 and res["low"] > 1 if season == "fall" else res["ratio"] < 1 and res["high"] < 1
            out[f"{season}_{crime}"] = {**(res or {}), "treated_hours": sorted(treated), "per_year": per_year}
    return out


# 9. catalytic converters --------------------------------------------------------------------------
def converters(rows):
    monthly = defaultdict(Counter)
    for r in rows:
        if r["code"] in ("23G", "23F"):
            monthly[r["date"].strftime("%Y-%m")][r["code"]] += r["n"]

    def total(code, start, end):
        return sum(c[code] for m, c in monthly.items() if start <= m <= end)

    g_b, g_a = total("23G", "2022-07", "2023-06"), total("23G", "2023-07", "2024-06")
    f_b, f_a = total("23F", "2022-07", "2023-06"), total("23F", "2023-07", "2024-06")
    post = (g_a / g_b) / (f_a / f_b) - 1
    g_h1, g_h2 = total("23G", "2022-01", "2022-06"), total("23G", "2023-01", "2023-06")
    f_h1, f_h2 = total("23F", "2022-01", "2022-06"), total("23F", "2023-01", "2023-06")
    # plan: the 6 months before the law vs the 6 months before that. Same-season comparison is cleaner, so the
    # adjacent-halves version from the plan is reported as the rule, and a same-months-a-year-earlier check alongside.
    g_p1, g_p2 = total("23G", "2022-07", "2022-12"), total("23G", "2023-01", "2023-06")
    f_p1, f_p2 = total("23F", "2022-07", "2022-12"), total("23F", "2023-01", "2023-06")
    pre = (g_p2 / g_p1) / (f_p2 / f_p1) - 1
    pre_yoy = (g_h2 / g_h1) / (f_h2 / f_h1) - 1
    consistent = post <= -0.25 and not (pre < 0 and abs(pre) >= 0.5 * abs(post))
    return {"law_date": "2023-07-01",
            "parts_before": g_b, "parts_after": g_a, "break_ins_before": f_b, "break_ins_after": f_a,
            "parts_change_pct": round(100 * (g_a / g_b - 1), 1), "break_ins_change_pct": round(100 * (f_a / f_b - 1), 1),
            "relative_change_pct": round(100 * post, 1), "pre_trend_relative_pct": round(100 * pre, 1),
            "pre_trend_same_months_year_earlier_pct": round(100 * pre_yoy, 1), "consistent_with_effect": consistent,
            "monthly": [{"month": m, "parts": monthly[m]["23G"], "break_ins": monthly[m]["23F"]} for m in sorted(monthly)]}


# 10. disasters ------------------------------------------------------------------------------------
EVENTS = [("Winter Storm Uri", date(2021, 2, 14), date(2021, 2, 20)),
          ("Houston derecho", date(2024, 5, 16), date(2024, 5, 22)),
          ("Hurricane Beryl", date(2024, 7, 8), date(2024, 7, 21))]
GROUPS = {"all": lambda c: True, "violent": lambda c: c in analyze.VIOLENT, "burglary": lambda c: c == "220",
          "theft": lambda c: c.startswith("23"), "car_break_ins": lambda c: c == "23F"}


def disasters(rows):
    daily = defaultdict(Counter)
    for r in rows:
        for g, f in GROUPS.items():
            if f(r["code"]):
                daily[r["date"]][g] += r["n"]

    def ratio(start, end, g):
        days = (end - start).days + 1
        inside = sum(daily[start + timedelta(d)][g] for d in range(days)) / days
        before = sum(daily[start - timedelta(d)][g] for d in range(1, 29)) / 28
        return inside / before if before else None, inside, before

    out = []
    for name, start, end in EVENTS:
        ev = {"event": name, "start": start.isoformat(), "end": end.isoformat(), "groups": {}}
        for g in GROUPS:
            r, inside, before = ratio(start, end, g)
            others = [ratio(start.replace(year=y), end.replace(year=y), g)[0] for y in FULL if y != start.year]
            normal = sum(others) / len(others)
            rel = r / normal - 1
            ev["groups"][g] = {"per_day_during": round(inside, 1), "per_day_28_before": round(before, 1), "ratio": round(r, 3),
                               "usual_ratio": round(normal, 3), "vs_usual_pct": round(100 * rel, 1),
                               "verdict": "rise" if rel >= 0.2 else "fall" if rel <= -0.2 else "no clear change"}
        out.append(ev)
    return out


# 8. clearances, 12. relationships (FBI) -------------------------------------------------------------
REL_GROUPS = {
    "family or partner": {"Child", "Parent", "Spouse", "Sibling", "In-law", "Ex-Spouse", "Stepchild", "Stepparent", "Grandchild", "Grandparent",
                          "Stepsibling", "Foster Child", "Foster Parent", "Common-Law Spouse", "Other Family Member", "Boyfriend/Girlfriend",
                          "Homosexual Relationship", "Child of Boyfriend or Girlfriend", "Ex-Relationship (Ex-Boyfriend/Girlfriend)"},
    "otherwise known": {"Friend", "Employee", "Employer", "Neighbor", "Acquaintance", "Otherwise Known", "Babysittee",
                        "Cohabitant (non-intimate relationship)"},
    "stranger": {"Stranger"},
    "unknown": {"Relationship Unknown"},
}
# "Offender" (victim was also an offender, e.g. mutual combat) is left out of all groups.


def fbi(units):
    from region import series
    if not (REG / "by_offense.json").exists():
        return None
    by_off = json.loads((REG / "by_offense.json").read_text())
    rels = json.loads((REG / "relationships.json").read_text())
    years = ("2023", "2024", "2025")

    def totals(ori, code):
        d = by_off[ori][code]["offenses"]["actuals"]
        off = clr = 0
        for k, v in d.items():
            n = sum(x or 0 for m, x in v.items() if m[3:] in years)
            if k.endswith(" Offenses") and not k.startswith(("Texas", "United States")):
                off += n
            elif k.endswith(" Clearances") and not k.startswith(("Texas", "United States")):
                clr += n
        return off, clr

    codes = ["HOM", "RPE", "ROB", "ASS", "BUR", "LAR", "MVT"]
    clear = {}
    for name, u in units.items():
        row = {}
        for c in codes:
            off = clr = 0
            for ori in u["oris"]:
                o, k = totals(ori, c)
                off += o; clr += k
            row[c] = {"offenses": off, "cleared": clr, "pct": round(100 * clr / off, 1) if off >= 20 else None}
        clear[name] = row
    suburbs = {}
    for c in codes:
        off = sum(clear[n][c]["offenses"] for n in units if n != "Houston")
        clr = sum(clear[n][c]["cleared"] for n in units if n != "Houston")
        suburbs[c] = {"offenses": off, "cleared": clr, "pct": round(100 * clr / off, 1)}
    # Texas clearance rate: clearances per 100k / offenses per 100k from any agency's reference series
    tx = {}
    any_ori = next(iter(by_off))
    for c in codes:
        rates = by_off[any_ori][c]["offenses"]["rates"]
        o = sum(v or 0 for m, v in rates["Texas Offenses"].items() if m[3:] in years)
        k = sum(v or 0 for m, v in rates["Texas Clearances"].items() if m[3:] in years)
        tx[c] = round(100 * k / o, 1) if o else None

    relationships = {}
    for label, names in (("Houston", ["Houston"]), ("Rest of the region", [n for n in units if n != "Houston"])):
        out = {}
        for code in ("09A", "11A", "120", "13A"):
            cnt = Counter()
            for n in names:
                for ori in units[n]["oris"]:
                    for rel, v in (rels.get(ori, {}).get(code) or {}).items():
                        for g, members in REL_GROUPS.items():
                            if rel in members:
                                cnt[g] += v or 0
            known = cnt["family or partner"] + cnt["otherwise known"] + cnt["stranger"]
            out[code] = {"pairs": sum(cnt.values()), "unknown_pct": round(100 * cnt["unknown"] / max(1, sum(cnt.values())), 1),
                         **{f"{g}_pct_of_known": round(100 * cnt[g] / known, 1) if known else None for g in ("family or partner", "otherwise known", "stranger")}}
        relationships[label] = out
    return {"clearance": clear, "clearance_suburbs": suburbs, "clearance_texas": tx, "relationships": relationships,
            "labels": {"HOM": "Murder", "RPE": "Rape", "ROB": "Robbery", "ASS": "Aggravated assault", "BUR": "Burglary",
                       "LAR": "Larceny (theft)", "MVT": "Motor vehicle theft", "09A": "Murder", "11A": "Rape", "120": "Robbery", "13A": "Aggravated assault"}}


def main():
    rows = list(analyze.load())
    units = json.loads((REG / "units.json").read_text())
    res = {"darkness": darkness(rows), "converters": converters(rows), "disasters": disasters(rows), "fbi": fbi(units)}
    (ROOT / "results" / "followup.json").write_text(json.dumps(res, indent=1))

    for k, v in res["darkness"].items():
        print("11", k, {x: v.get(x) for x in ("ratio", "low", "high", "effect")}, v.get("counts"))
    c = res["converters"]
    print("9", {k: v for k, v in c.items() if k != "monthly"})
    for e in res["disasters"]:
        print("10", e["event"], {g: (x["vs_usual_pct"], x["verdict"], x["per_day_during"], x["per_day_28_before"]) for g, x in e["groups"].items()})
    if res["fbi"]:
        f = res["fbi"]
        print("8 Houston", {c: f["clearance"]["Houston"][c]["pct"] for c in f["clearance"]["Houston"]})
        print("8 suburbs", {c: v["pct"] for c, v in f["clearance_suburbs"].items()}, "| Texas", f["clearance_texas"])
        for n in ("Pasadena", "Sugar Land", "Unincorporated Harris County", "Pearland"):
            print("8", n, {c: f["clearance"][n][c]["pct"] for c in f["clearance"][n]})
        for lab, v in f["relationships"].items():
            print("12", lab, v)


if __name__ == "__main__":
    main()
