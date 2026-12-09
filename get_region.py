"""Download regional data into data/region/ (not committed):

- monthly violent and property offenses and covered population for each agency, 2019-2025, from the FBI's
  Crime Data Explorer (needs a free api.data.gov key in .env as FBI_API_KEY)
- city limits and county boundaries from the Census Bureau's TIGERweb service
"""
import json
import os
import time
from pathlib import Path

import requests

ROOT = Path(__file__).parent
OUT = ROOT / "data" / "region"
CDE = "https://api.usa.gov/crime/fbi/cde"
TIGER = "https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb"

# name shown on the page -> (FBI agency id, Census city names covered)
CITIES = {
    "Houston": ("TXHPD0000", ["Houston"]),
    "Pasadena": ("TX1011500", ["Pasadena"]), "Pearland": ("TX0201000", ["Pearland"]),
    "Sugar Land": ("TX0790500", ["Sugar Land"]), "Baytown": ("TX1010100", ["Baytown"]),
    "League City": ("TX0840800", ["League City"]), "Katy": ("TX1012700", ["Katy"]),
    "Missouri City": ("TX0790100", ["Missouri City"]), "Conroe": ("TX1700100", ["Conroe"]),
    "Deer Park": ("TX1010400", ["Deer Park"]), "La Porte": ("TX1011300", ["La Porte"]),
    "Friendswood": ("TX0840300", ["Friendswood"]), "Webster": ("TX1012500", ["Webster"]),
    "Humble": ("TX1010900", ["Humble"]), "Tomball": ("TX1012300", ["Tomball"]),
    "Jersey Village": ("TX1011200", ["Jersey Village"]), "Stafford": ("TX0790400", ["Stafford"]),
    "Richmond": ("TX0790200", ["Richmond"]), "Rosenberg": ("TX0790300", ["Rosenberg"]),
    "Galena Park": ("TX1010600", ["Galena Park"]), "Jacinto City": ("TX1011100", ["Jacinto City"]),
    "Bellaire": ("TX1010200", ["Bellaire"]), "West University Place": ("TX1012600", ["West University Place"]),
    "Southside Place": ("TX1012000", ["Southside Place"]),
    "Memorial Villages": ("TX1012400", ["Bunker Hill Village", "Piney Point Village", "Hunters Creek Village"]),
    "Hedwig Village": ("TX1014100", ["Hedwig Village"]), "Spring Valley Village": ("TX1012100", ["Spring Valley Village"]),
}
# county -> sheriff's agency id; constables are found by name in the FBI's agency list
COUNTIES = {"Harris": "TX1010000", "Fort Bend": "TX0790000", "Montgomery": "TX1700000",
            "Brazoria": "TX0200000", "Galveston": "TX0840000"}


def api_key():
    key = os.environ.get("FBI_API_KEY")
    env = ROOT / ".env"
    if not key and env.exists():
        for line in env.read_text().splitlines():
            if line.startswith("FBI_API_KEY="):
                key = line.split("=", 1)[1].strip()
    if not key:
        raise SystemExit("Set FBI_API_KEY in .env (free key from https://api.data.gov/signup/).")
    return key


def cde(path, key, **params):
    for attempt in range(5):
        try:
            r = requests.get(f"{CDE}/{path}", params={**params, "API_KEY": key}, timeout=90)
        except requests.RequestException as e:          # timeouts and dropped connections: wait and retry
            print(f"  retrying {path} after {type(e).__name__}", flush=True)
            time.sleep(10 * (attempt + 1))
            continue
        if r.status_code == 429 or r.status_code >= 500:
            time.sleep(10 * (attempt + 1))
            continue
        if r.status_code != 200:
            raise SystemExit(f"FBI API returned {r.status_code} for {path}")   # never echo the key-bearing URL
        time.sleep(0.4)
        return r.json()
    raise SystemExit(f"FBI API kept failing for {path}")


def tiger(layer, where):
    r = requests.get(f"{TIGER}/{layer}/query", timeout=120, params={
        "where": where, "outFields": "NAME,BASENAME,GEOID", "outSR": 4326, "f": "geojson"})
    r.raise_for_status()
    return r.json()


def main():
    key = api_key()
    OUT.mkdir(parents=True, exist_ok=True)
    agencies = cde("agency/byStateAbbr/TX", key)
    (OUT / "tx_agencies.json").write_text(json.dumps(agencies))
    flat = [a for lst in agencies.values() for a in lst]
    units = {name: {"kind": "city", "oris": [ori], "places": places} for name, (ori, places) in CITIES.items()}
    for county, sheriff in COUNTIES.items():
        constables = [a["ori"] for a in flat if a["agency_name"].startswith(f"{county} County Constable")]
        units[f"Unincorporated {county} County"] = {"kind": "county", "county": county, "oris": [sheriff, *constables], "sheriff": sheriff}
    data = {}
    oris = sorted({o for u in units.values() for o in u["oris"]})
    for i, ori in enumerate(oris, 1):
        data[ori] = {code: cde(f"summarized/agency/{ori}/{code}", key, **{"from": "01-2019", "to": "12-2025"}) for code in ("V", "P")}
        print(f"{i}/{len(oris)} {ori}")
    (OUT / "agency_monthly.json").write_text(json.dumps(data))
    (OUT / "units.json").write_text(json.dumps(units, indent=1))

    names = sorted({p for u in units.values() for p in u.get("places", [])})
    quoted = ",".join("'" + n.replace("'", "''") + "'" for n in names)
    (OUT / "places.geojson").write_text(json.dumps(tiger("Places_CouSub_ConCity_SubMCD/MapServer/4", f"STATE='48' AND BASENAME IN ({quoted})")))
    cn = ",".join(f"'{c} County'" for c in COUNTIES)
    counties = tiger("State_County/MapServer/1", f"STATE='48' AND NAME IN ({cn})")
    (OUT / "counties.geojson").write_text(json.dumps(counties))
    # every incorporated place touching these counties, to cut out of the unincorporated areas
    xs = [c for f in counties["features"] for ring in (f["geometry"]["coordinates"] if f["geometry"]["type"] == "Polygon" else [r for p in f["geometry"]["coordinates"] for r in p]) for c in ring]
    bbox = f"{min(x for x, _ in xs)},{min(y for _, y in xs)},{max(x for x, _ in xs)},{max(y for _, y in xs)}"
    r = requests.get(f"{TIGER}/Places_CouSub_ConCity_SubMCD/MapServer/4/query", timeout=180, params={
        "where": "STATE='48'", "geometry": bbox, "geometryType": "esriGeometryEnvelope", "inSR": 4326, "spatialRel": "esriSpatialRelIntersects",
        "outFields": "NAME,BASENAME,GEOID", "outSR": 4326, "f": "geojson"})
    r.raise_for_status()
    (OUT / "all_places.geojson").write_text(r.text)
    print("done:", len(oris), "agencies,", len(names), "city names,", len(r.json()["features"]), "incorporated places in the area")


if __name__ == "__main__":
    main()
