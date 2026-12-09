"""Regional comparison (see 'the Houston region' in PLAN.md). Reads data/region/, writes results/region.json
and site/region.js (aggregates and simplified boundaries only)."""
import json
from collections import defaultdict
from pathlib import Path

import shapely
from shapely.geometry import mapping, shape
from shapely.ops import unary_union

ROOT = Path(__file__).parent
IN = ROOT / "data" / "region"
YEARS = range(2019, 2026)
RECENT = (2023, 2024, 2025)
SMALL = 10_000


def series(resp, which="actuals"):
    """Return (agency name, {MM-YYYY: value}) for the agency (not Texas or the US)."""
    block = resp["offenses"][which]
    for k, v in block.items():
        if k.endswith(" Offenses") and not k.startswith(("Texas", "United States")):
            return k[:-len(" Offenses")], v
    return None, {}


def yearly(d):
    out = defaultdict(float)
    for m, v in d.items():
        if v is not None:
            out[int(m[3:])] += v
    return out


def main():
    data = json.loads((IN / "agency_monthly.json").read_text())
    units = json.loads((IN / "units.json").read_text())
    res = {"units": {}, "recent_years": list(RECENT)}

    # Texas and US rates, per 1,000 a year (monthly rates are per 100,000)
    any_ori = next(iter(data.values()))
    for code in ("V", "P"):
        rates = any_ori[code]["offenses"]["rates"]
        for area in ("Texas", "United States"):
            y = yearly(rates[f"{area} Offenses"])
            res.setdefault("reference", {}).setdefault(area, {})[code] = {yr: round(y[yr] / 100, 2) for yr in YEARS}

    for name, u in units.items():
        counts = {code: defaultdict(float) for code in ("V", "P")}
        reported, pop = {}, {}
        for ori in u["oris"]:
            for code in ("V", "P"):
                ag, act = series(data[ori][code])
                for yr, n in yearly(act).items():
                    counts[code][yr] += n
        head = u["oris"][0]                 # the city's police or the county sheriff
        ag, _ = series(data[head]["V"])
        p = data[head]["V"]["populations"]
        for yr in YEARS:
            ms = [f"{m:02d}-{yr}" for m in range(1, 13)]
            pop[yr] = sum(p["population"][ag].get(m) or 0 for m in ms) / 12
            reported[yr] = sum(1 for m in ms if (p.get("participated_population", {}).get(ag, {}).get(m) or 0) > 0)
        complete = all(reported[y] == 12 for y in RECENT)
        rate = {code: {yr: round(1000 * counts[code][yr] / pop[yr], 2) if pop[yr] else None for yr in YEARS} for code in ("V", "P")}
        recent = {code: round(sum(rate[code][y] for y in RECENT) / 3, 2) if complete else None for code in ("V", "P")}
        # Added after seeing the results (FINDINGS.md): a change is shown only if both years have 20+ offenses,
        # because a handful of offenses swings small towns' rates, and an agency with none in 2019 wasn't reporting.
        change = {code: round(100 * (rate[code][2025] / rate[code][2019] - 1), 1)
                  if counts[code][2019] >= 20 and counts[code][2025] >= 20 else None for code in ("V", "P")}
        res["units"][name] = {"kind": u["kind"], "population_2025": round(pop[2025]), "small": pop[2025] < SMALL, "complete": complete,
                              "agencies": len(u["oris"]), "counts": {c: {y: int(counts[c][y]) for y in YEARS} for c in counts},
                              "rate": rate, "rate_recent": recent, "change_2019_2025_pct": change}

    # boundaries
    places = json.loads((IN / "places.geojson").read_text())["features"]
    by_base = defaultdict(list)
    for f in places:
        by_base[f["properties"]["BASENAME"]].append(shape(f["geometry"]))
    allp = unary_union([shape(f["geometry"]) for f in json.loads((IN / "all_places.geojson").read_text())["features"]])
    counties = {f["properties"]["BASENAME"]: shape(f["geometry"]) for f in json.loads((IN / "counties.geojson").read_text())["features"]}
    feats = []
    for name, u in units.items():
        if u["kind"] == "city":
            geom = unary_union([g for b in u["places"] for g in by_base.get(b, [])])
            missing = [b for b in u["places"] if b not in by_base]
            if missing:
                print("no boundary for", missing)
        else:
            geom = counties[u["county"]].difference(allp)
        geom = geom.buffer(0.0008).buffer(-0.0008)        # close hairline slivers between annexed pieces (display only)
        geom = shapely.set_precision(geom.simplify(0.002 if u["kind"] == "county" else 0.0008, preserve_topology=True), 0.0001)
        feats.append({"type": "Feature", "properties": {"name": name}, "geometry": mapping(geom)})
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / "region.json").write_text(json.dumps(res, indent=1))
    (ROOT / "site" / "region.js").write_text("const REGION = " + json.dumps(res, separators=(",", ":")) + ";\nconst REGION_SHAPES = " +
                                             json.dumps({"type": "FeatureCollection", "features": feats}, separators=(",", ":")) + ";\n")

    print("reference per 1,000:", {a: {c: v[c][2025] for c in v} for a, v in res["reference"].items()})
    rows = sorted(res["units"].items(), key=lambda kv: -(kv[1]["rate_recent"]["V"] or 0))
    for n, u in rows:
        print(f"{n:32s} pop {u['population_2025']:>9,}  violent {u['rate_recent']['V']:>5}  property {u['rate_recent']['P']:>6}  "
              f"chg V {str(u['change_2019_2025_pct']['V']):>6}% P {str(u['change_2019_2025_pct']['P']):>6}%{'  SMALL' if u['small'] else ''}{'' if u['complete'] else '  INCOMPLETE'}")
    print("region.js", round((ROOT / "site" / "region.js").stat().st_size / 1e3), "KB")


if __name__ == "__main__":
    main()
