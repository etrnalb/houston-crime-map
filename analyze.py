"""Answer the questions in PLAN.md from data/ and write aggregate results to results/.

results/results.json  numbers for the page (citywide and per super neighborhood)
results/agent.json    per-area aggregates the MCP server answers from (super neighborhoods and ZIP codes)
Neither contains individual incidents, street numbers or coordinates.
"""
import csv
import json
import os
import re
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

import shapely
from shapely.geometry import shape

ROOT = Path(__file__).parent
DATA = Path(os.environ.get("HCM_DATA", ROOT / "data"))
OUT = ROOT / "results"
FIRST, LAST = date(2019, 1, 1), date(2026, 6, 30)
RECENT = (2023, 2024, 2025)           # area results use these three full years
FULL_YEARS = range(2019, 2026)

VIOLENT = {"09A", "11A", "11B", "11C", "11D", "120", "13A"}
PROPERTY = {"220", "23A", "23B", "23C", "23D", "23E", "23F", "23G", "23H", "240", "200", "290"}
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def group_of(code):
    return "violent" if code in VIOLENT else "property" if code in PROPERTY else "other"


def norm(key):
    """'RMSOccurrenceDate' and 'Occurrence Date' -> 'occurrencedate'."""
    k = re.sub(r"[^a-z]", "", key.lower())
    return {"rmsoccurrencedate": "occurrencedate", "rmsoccurrencehour": "occurrencehour", "streetno": "streetnumber",
            "suffix": "streetsuffix"}.get(k, k)


def parse_date(s):
    """'2026-01-01', '1/1/2019' or '1/1/2019 12:00:00 AM'."""
    s = s.split(" ")[0]
    try:
        if "/" in s:
            m, d, y = map(int, s.split("/"))
            return date(y, m, d)
        return date.fromisoformat(s[:10])
    except ValueError:
        return None


def load():
    """Yield one dict per offense row, deduplicated across yearly files."""
    seen = set()
    for f in sorted(DATA.glob("nibrs_*.csv")):
        with open(f, encoding="utf-8-sig", errors="replace", newline="") as fh:
            for raw in csv.DictReader(fh):
                r = {norm(k): (v or "").strip() for k, v in raw.items() if k}
                d = parse_date(r["occurrencedate"])
                if d is None:
                    continue
                if not FIRST <= d <= LAST:
                    continue
                key = (r["incident"], r["nibrsclass"], r["occurrencedate"], r["streetname"])
                if key in seen:
                    continue
                seen.add(key)
                try:
                    hour = int(r["occurrencehour"])
                    hour = hour if 0 <= hour <= 23 else None
                except ValueError:
                    hour = None
                try:
                    lat, lon = float(r["maplatitude"]), float(r["maplongitude"])
                    ok = 29 < lat < 30.5 and -96 < lon < -94.5
                except ValueError:
                    ok = False
                try:
                    n = max(1, int(float(r["offensecount"] or 1)))
                except ValueError:
                    n = 1
                num = re.match(r"\d+", r["streetnumber"])
                yield {"date": d, "hour": hour, "code": r["nibrsclass"].upper(), "desc": r["nibrsdescription"], "n": n,
                       "premise": r["premise"] or "Unknown", "zip": r["zipcode"][:5] if re.fullmatch(r"\d{5}.*", r["zipcode"]) else "",
                       "block": f"{int(num.group()) // 100}|{r['streetname'].upper()}|{r['streettype'].upper()}" if num and r["streetname"] else "",
                       "lat": lat if ok else None, "lon": lon if ok else None}


def assign_areas(rows, areas_path):
    feats = json.loads(areas_path.read_text())["features"]
    polys = [shape(f["geometry"]) for f in feats]
    fix = {"Iah / Airport Area": "IAH / Airport Area", "Macgregor": "MacGregor"}
    names = [fix.get(t, t) for t in (f["properties"]["SNBNAME"].title() for f in feats)]
    idx = [i for i, r in enumerate(rows) if r["lat"] is not None]
    pts = shapely.points([rows[i]["lon"] for i in idx], [rows[i]["lat"] for i in idx])
    tree = shapely.STRtree(polys)
    pi, ai = tree.query(pts, predicate="within")
    for p, a in zip(pi, ai):
        rows[idx[p]]["area"] = names[a]
    return names


def unknown_time_types(rows):
    """Plan rule: a type is left out of timing if hour 0 (or 12) has > 2x the mean of its neighbours."""
    hours = defaultdict(Counter)
    for r in rows:
        if r["hour"] is not None and r["date"].year in FULL_YEARS:
            hours[r["code"]][r["hour"]] += r["n"]
    out = {}
    for code, h in hours.items():
        reasons = []
        for spike, a, b in ((0, 23, 1), (12, 11, 13)):
            base = (h[a] + h[b]) / 2
            if h[spike] > 2 * base:
                reasons.append(f"hour {spike}: {h[spike]} vs {base:.0f}")
        if reasons:
            out[code] = reasons
    return out


def grid(rs):
    g = [[0] * 24 for _ in range(7)]
    for r in rs:
        g[r["date"].weekday()][r["hour"]] += r["n"]
    return g


def peaks(g):
    by_hour = [sum(g[d][h] for d in range(7)) for h in range(24)]
    by_day = [sum(row) for row in g]
    total = sum(by_hour) or 1
    w = max(range(24), key=lambda h: by_hour[h] + by_hour[(h + 1) % 24] + by_hour[(h + 2) % 24])
    w_share = (by_hour[w] + by_hour[(w + 1) % 24] + by_hour[(w + 2) % 24]) / total
    return {"peak_hour": max(range(24), key=lambda h: by_hour[h]), "peak_day": DAYS[max(range(7), key=lambda d: by_day[d])],
            "window_start": w, "window_share_pct": round(100 * w_share, 1), "by_hour": by_hour, "by_day": by_day, "total": total}


def area_profile(rs, city_share, timed):
    """Aggregates for one area (super neighborhood or ZIP), recent years only."""
    rec = [r for r in rs if r["date"].year in RECENT]
    by_code = Counter()
    desc = {}
    for r in rec:
        by_code[r["code"]] += r["n"]
        desc[r["code"]] = r["desc"]
    total = sum(by_code.values())
    groups = Counter()
    for c, n in by_code.items():
        groups[group_of(c)] += n
    per_year = {y: Counter() for y in range(FIRST.year, LAST.year + 1)}
    for r in rs:
        per_year[r["date"].year][group_of(r["code"])] += r["n"]
        per_year[r["date"].year]["all"] += r["n"]
    lq = []
    for c, n in by_code.items():
        if n >= 50 and city_share.get(c) and total:
            q = (n / total) / city_share[c]
            if q >= 2:
                lq.append({"code": c, "offense": desc[c], "count": n, "quotient": round(q, 1)})
    timing = {}
    t_rows = [r for r in rec if r["hour"] is not None and r["code"] not in timed]
    for name, sel in (("all", lambda r: True), ("violent", lambda r: r["code"] in VIOLENT), ("property", lambda r: r["code"] in PROPERTY)):
        g = grid([r for r in t_rows if sel(r)])
        if sum(map(sum, g)) >= 30:
            timing[name] = {**peaks(g), "grid": g}
    by_type_time = {}
    for c, n in by_code.most_common(15):
        if c in timed:
            continue
        g = grid([r for r in t_rows if r["code"] == c])
        if sum(map(sum, g)) >= 30:
            p = peaks(g)
            by_type_time[desc[c]] = {k: p[k] for k in ("peak_hour", "peak_day", "window_start", "window_share_pct", "by_hour", "by_day", "total")}
    prem = Counter()
    for r in rec:
        prem[r["premise"]] += r["n"]
    return {"total_recent": total, "groups_recent": dict(groups),
            "top_offenses": [{"offense": desc[c], "code": c, "count": n} for c, n in by_code.most_common(10)],
            "over_represented": sorted(lq, key=lambda x: -x["quotient"]),
            "top_premises": [{"premise": p, "count": n} for p, n in prem.most_common(5)],
            "per_year": {y: dict(c) for y, c in per_year.items() if c},
            "timing": timing, "timing_by_offense": by_type_time}


def main():
    rows = list(load())
    names = assign_areas(rows, DATA / "super_neighborhoods.geojson")
    print(f"{sum(r['n'] for r in rows):,} offenses in {len(rows):,} rows; "
          f"{sum(1 for r in rows if 'area' in r) / len(rows):.1%} placed in a super neighborhood")
    desc = {}
    for r in rows:
        desc[r["code"]] = r["desc"]

    # 1. trend
    monthly = defaultdict(Counter)
    for r in rows:
        m = r["date"].strftime("%Y-%m")
        monthly[m]["all"] += r["n"]
        monthly[m][group_of(r["code"])] += r["n"]
        monthly[m][r["code"]] += r["n"]
    yearly = defaultdict(Counter)
    for r in rows:
        yearly[r["date"].year][group_of(r["code"])] += r["n"]
        yearly[r["date"].year]["all"] += r["n"]
        yearly[r["date"].year][r["code"]] += r["n"]
    top5 = [c for c, _ in Counter({c: sum(yearly[y][c] for y in FULL_YEARS) for c in desc}).most_common(5)]
    change = {k: round(100 * (yearly[2025][k] / yearly[2019][k] - 1), 1) for k in ["all", "violent", "property", *top5]}

    # 2. concentration
    rec = [r for r in rows if r["date"].year in RECENT]
    area_tot = Counter()
    for r in rec:
        if "area" in r:
            area_tot[r["area"]] += r["n"]
    k10 = max(1, round(len(names) * 0.10))
    in_areas = sum(area_tot.values())
    block_tot = Counter()
    for r in rec:
        if r["block"]:
            block_tot[r["block"]] += r["n"]
    k5 = max(1, round(len(block_tot) * 0.05))
    conc = {"areas": len(names), "top10pct_areas": k10,
            "top10pct_area_share_pct": round(100 * sum(n for _, n in area_tot.most_common(k10)) / in_areas, 1),
            "top_areas": [{"area": a, "count": n} for a, n in area_tot.most_common(k10)],
            "blocks": len(block_tot), "top5pct_blocks": k5,
            "top5pct_block_share_pct": round(100 * sum(n for _, n in block_tot.most_common(k5)) / sum(block_tot.values()), 1),
            "blocks_with_any_pct_of_total": None}
    # share of blocks holding half of all offenses
    acc, half, need = 0, sum(block_tot.values()) / 2, 0
    for _, n in block_tot.most_common():
        acc += n; need += 1
        if acc >= half:
            break
    conc["blocks_for_half_pct"] = round(100 * need / len(block_tot), 1)

    # 3. timing
    timed = unknown_time_types(rows)
    t_rec = [r for r in rec if r["hour"] is not None and r["code"] not in timed]
    timing = {}
    for name, sel in (("all", lambda r: True), ("violent", lambda r: r["code"] in VIOLENT),
                      ("property", lambda r: r["code"] in PROPERTY), ("other", lambda r: group_of(r["code"]) == "other")):
        g = grid([r for r in t_rec if sel(r)])
        timing[name] = {**peaks(g), "grid": g}
    rec_counts = Counter()
    for r in rec:
        rec_counts[r["code"]] += r["n"]
    timing_types = {}
    for c, _ in rec_counts.most_common(20):
        if c not in timed:
            p = peaks(grid([r for r in t_rec if r["code"] == c]))
            timing_types[desc[c]] = {k: p[k] for k in ("peak_hour", "peak_day", "window_start", "window_share_pct", "by_hour", "by_day", "total")}

    # 4 + map. per-area profiles
    city_total = sum(rec_counts.values())
    city_share = {c: n / city_total for c, n in rec_counts.items()}
    by_area, by_zip = defaultdict(list), defaultdict(list)
    for r in rows:
        if "area" in r:
            by_area[r["area"]].append(r)
        if r["zip"]:
            by_zip[r["zip"]].append(r)
    areas = {a: area_profile(by_area[a], city_share, timed) for a in sorted(names)}
    zips = {z: area_profile(rs, city_share, timed) for z, rs in sorted(by_zip.items())
            if sum(r["n"] for r in rs if r["date"].year in RECENT) >= 300}
    map_counts = {a: {"all": p["total_recent"], **p["groups_recent"],
                      **{o["code"]: o["count"] for o in p["top_offenses"]}} for a, p in areas.items()}
    map_types = [{"code": c, "offense": desc[c]} for c, _ in rec_counts.most_common(12)]
    for a, p in areas.items():
        for t in map_types:
            map_counts[a].setdefault(t["code"], sum(r["n"] for r in by_area[a] if r["date"].year in RECENT and r["code"] == t["code"]))

    # 5. premises
    prem = {g: Counter() for g in ("violent", "property", "other")}
    for r in rec:
        prem[group_of(r["code"])][r["premise"]] += r["n"]
    premises = {g: [{"premise": p, "count": n, "pct": round(100 * n / sum(c.values()), 1)} for p, n in c.most_common(8)] for g, c in prem.items()}

    # 6. seasons
    season = {g: [0] * 12 for g in ("all", "violent", "property")}
    for r in rows:
        if r["date"].year in FULL_YEARS:
            season["all"][r["date"].month - 1] += r["n"]
            if group_of(r["code"]) in season:
                season[group_of(r["code"])][r["date"].month - 1] += r["n"]
    days_in = [31, 28.25, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    seasons = {g: [round(v / (days_in[i] * len(FULL_YEARS)), 1) for i, v in enumerate(vals)] for g, vals in season.items()}

    res = {"data_end": LAST.isoformat(), "recent_years": list(RECENT),
           "offenses_total": sum(r["n"] for r in rows),
           "placed_in_area_pct": round(100 * sum(r["n"] for r in rows if "area" in r) / sum(r["n"] for r in rows), 1),
           "monthly": [{"month": m, **{k: monthly[m][k] for k in ["all", "violent", "property", *top5]}} for m in sorted(monthly)],
           "yearly": {y: {k: yearly[y][k] for k in ["all", "violent", "property", *top5]} for y in sorted(yearly)},
           "top5": [{"code": c, "offense": desc[c]} for c in top5], "change_2019_2025_pct": change,
           "concentration": conc,
           "unknown_time_types": [{"code": c, "offense": desc.get(c, c), "why": w} for c, w in sorted(timed.items())],
           "timing": timing, "timing_by_offense": timing_types,
           "map_types": map_types, "map_counts": map_counts,
           "areas": {a: {k: p[k] for k in ("total_recent", "groups_recent", "top_offenses", "over_represented", "top_premises", "timing")} for a, p in areas.items()},
           "premises": premises, "seasons": seasons}
    OUT.mkdir(exist_ok=True)
    (OUT / "results.json").write_text(json.dumps(res, separators=(",", ":")))
    agent = {"data_end": LAST.isoformat(), "recent_years": list(RECENT), "source": "Houston Police Department NIBRS public data",
             "unknown_time_types": res["unknown_time_types"],
             "city": {"total_recent": city_total, "timing_by_offense": timing_types,
                      "timing": {g: {k: v for k, v in t.items() if k != "grid"} for g, t in timing.items()},
                      "top_offenses": [{"offense": desc[c], "code": c, "count": n} for c, n in rec_counts.most_common(15)],
                      "yearly": res["yearly"]},
             "neighborhoods": areas, "zips": zips}
    (OUT / "agent.json").write_text(json.dumps(agent, separators=(",", ":")))

    print("1 yearly:", {y: (v["all"], v["violent"], v["property"]) for y, v in res["yearly"].items()})
    print("1 change 2019->2025:", {desc.get(k, k): v for k, v in change.items()})
    print("2", {k: v for k, v in conc.items() if k != "top_areas"}, [x["area"] for x in conc["top_areas"]])
    print("3 unknown-time types:", [(x["code"], x["offense"]) for x in res["unknown_time_types"]])
    for g, t in timing.items():
        print(f"3 {g}: peak hour {t['peak_hour']}, peak day {t['peak_day']}, window {t['window_start']}-{t['window_start'] + 3} ({t['window_share_pct']}%)")
    for o, t in timing_types.items():
        print(f"   {o}: peak {t['peak_hour']}h {t['peak_day']}, window {t['window_start']}h {t['window_share_pct']}%")
    print("5", {g: [(p["premise"], p["pct"]) for p in v[:4]] for g, v in premises.items()})
    print("6", seasons)
    print("sizes:", round((OUT / "results.json").stat().st_size / 1e6, 2), "MB,", round((OUT / "agent.json").stat().st_size / 1e6, 2), "MB; zips", len(zips))


if __name__ == "__main__":
    main()
