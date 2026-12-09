"""Query functions behind the MCP server. They read results/agent.json (aggregates only).

Every answer carries the period, source and a reminder that counts are not risk.
"""
import difflib
import json
import os
import re
from functools import lru_cache
from pathlib import Path

try:
    from mcp.server.mcpserver.exceptions import ToolError as _Base
except ImportError:          # the functions also work without the MCP library
    _Base = Exception


class AnswerError(_Base, ValueError):
    """A question the data can't answer; the message is shown to the user."""

AGENT = Path(os.environ.get("HCM_AGENT", Path(__file__).parent / "results" / "agent.json"))
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
SHORT = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

# Everyday names for places, mapped to the city's super neighborhood names.
PLACE_ALIASES = {
    "galleria": "Greater Uptown", "uptown": "Greater Uptown", "montrose": "Neartown - Montrose",
    "heights": "Greater Heights", "the heights": "Greater Heights", "river oaks": "Afton Oaks / River Oaks Area",
    "medical center": "Medical Center Area", "tmc": "Medical Center Area", "texas medical center": "Medical Center Area",
    "third ward": "Greater Third Ward", "fifth ward": "Greater Fifth Ward", "rice village": "University Place",
    "upper kirby": "Greenway / Upper Kirby Area",
    "hobby": "Greater Hobby Area", "iah": "IAH / Airport Area", "bush airport": "IAH / Airport Area",
    "energy corridor": "Eldridge / West Oaks", "washington avenue": "Washington Avenue Coalition / Memorial Park",
    "memorial park": "Washington Avenue Coalition / Memorial Park", "greenspoint": "Greater Greenspoint",
    "nrg": "Astrodome Area", "astrodome": "Astrodome Area",
}

# Everyday names for offenses, mapped to HPD's NIBRS descriptions.
CRIME_ALIASES = {
    "car break-in": "Theft from motor vehicle", "car break-ins": "Theft from motor vehicle", "break-ins": "Theft from motor vehicle",
    "car burglary": "Theft from motor vehicle", "smash and grab": "Theft from motor vehicle",
    "car theft": "Motor vehicle theft", "stolen car": "Motor vehicle theft", "stolen cars": "Motor vehicle theft",
    "catalytic converter": "Theft of motor vehicle parts or accessory", "catalytic converters": "Theft of motor vehicle parts or accessory",
    "burglary": "Burglary, Breaking and Entering", "home burglary": "Burglary, Breaking and Entering", "break in": "Burglary, Breaking and Entering",
    "assault": "Simple assault", "aggravated assault": "Aggravated Assault", "shooting": "Aggravated Assault", "shootings": "Aggravated Assault",
    "robbery": "Robbery", "mugging": "Robbery", "muggings": "Robbery", "shoplifting": "Shoplifting",
    "vandalism": "Destruction, damage, vandalism", "graffiti": "Destruction, damage, vandalism",
    "dui": "Driving under the influence", "dwi": "Driving under the influence", "drunk driving": "Driving under the influence",
    "drugs": "Drug, narcotic violations", "trespassing": "Trespass of real property", "threats": "Intimidation",
    "guns": "Weapon law violations", "weapons": "Weapon law violations",
}
GROUPS = {"all": "all", "any": "all", "crime": "all", "violent": "violent", "violent crime": "violent",
          "property": "property", "property crime": "property"}


@lru_cache(maxsize=1)
def data():
    if not AGENT.exists():
        raise AnswerError(f"{AGENT} not found: run analyze.py first (see README).")
    return json.loads(AGENT.read_text())


def _meta(extra=None):
    d = data()
    note = ("Offenses reported to the Houston Police Department in "
            f"{d['recent_years'][0]}-{d['recent_years'][-1]}. Counts are not risk: areas with stores, offices, "
            "nightlife or highways draw many visitors, and many crimes go unreported.")
    return {"period": f"{d['recent_years'][0]}-{d['recent_years'][-1]}", "source": d["source"], "note": extra + " " + note if extra else note}


def resolve_area(area):
    """Return ('zip'|'neighborhood', key) for a ZIP code, neighborhood name or common place name."""
    d = data()
    q = (area or "").strip()
    if re.fullmatch(r"\d{5}", q):
        if q in d["zips"]:
            return "zip", q
        raise AnswerError(f"No data for ZIP {q}: it is outside HPD's area or had fewer than 300 offenses in the period.")
    low = q.lower()
    names = list(d["neighborhoods"])
    if low in PLACE_ALIASES and PLACE_ALIASES[low] in d["neighborhoods"]:
        return "neighborhood", PLACE_ALIASES[low]
    for n in names:
        if n.lower() == low:
            return "neighborhood", n
    hits = [n for n in names if low and low in n.lower()]
    if len(hits) == 1:
        return "neighborhood", hits[0]
    if len(hits) > 1:
        raise AnswerError(f"'{area}' matches several neighborhoods: {', '.join(hits)}. Pick one.")
    close = difflib.get_close_matches(q.title(), names, n=3, cutoff=0.6)
    if len(close) == 1:
        return "neighborhood", close[0]
    hint = f" Did you mean: {', '.join(close)}?" if close else " Use list_areas to see the names, or give a ZIP code."
    raise AnswerError(f"Unknown area '{area}'.{hint}")


def _profile(area):
    kind, key = resolve_area(area)
    d = data()
    return kind, key, (d["zips"] if kind == "zip" else d["neighborhoods"])[key]


def _label(kind, key):
    return f"ZIP {key}" if kind == "zip" else key


def resolve_crime(crime, available):
    """Map an everyday crime name to an offense name in `available`."""
    low = (crime or "").strip().lower()
    target = CRIME_ALIASES.get(low) or CRIME_ALIASES.get(low.rstrip("s"))
    for name in available:
        if name.lower() == low or (target and name == target):
            return name
    hits = [n for n in available if low and low in n.lower()]
    if len(hits) == 1:
        return hits[0]
    close = difflib.get_close_matches(crime, list(available), n=1, cutoff=0.5)
    return close[0] if close else None


def _hour(h):
    return f"{h % 12 or 12} {'am' if h < 12 else 'pm'}"


def _window(start):
    return f"{_hour(start)} to {_hour((start + 3) % 24)}"


def _timing_answer(t):
    by_hour, total = t["by_hour"], t["total"]
    quiet = min(range(24), key=lambda h: by_hour[h] + by_hour[(h + 1) % 24] + by_hour[(h + 2) % 24])
    out = {"busiest_3_hours": _window(t["window_start"]), "share_in_busiest_3_hours_pct": t["window_share_pct"],
           "quietest_3_hours": _window(quiet), "peak_hour": _hour(t["peak_hour"]), "busiest_day": DAYS[SHORT.index(t["peak_day"][:3])],
           "offenses_with_known_time": total}
    if "by_day" in t:
        out["share_by_day_pct"] = {DAYS[i]: round(100 * n / total, 1) for i, n in enumerate(t["by_day"])}
    if total < 100:
        out["caution"] = f"Only {total} offenses: treat the pattern as rough."
    return out


# ---------------------------------------------------------------------------------------- tools

def list_areas(search: str = "") -> dict:
    """List Houston super neighborhoods (named areas like Midtown or Alief) and ZIP codes with data.

    Args:
        search: optional text to filter names, e.g. "spring branch". Leave empty for all.
    """
    d = data()
    s = search.lower().strip()
    return {"neighborhoods": [n for n in d["neighborhoods"] if s in n.lower()],
            "zips": [z for z in d["zips"] if not s or z.startswith(s)],
            "aliases": {k: v for k, v in PLACE_ALIASES.items() if not s or s in k},
            **_meta()}


def area_summary(area: str) -> dict:
    """What crime is most common in a Houston area, how it compares with the city, and the yearly trend.

    Args:
        area: a neighborhood name ("Midtown", "Montrose", "Galleria") or a ZIP code ("77002").
    """
    kind, key, p = _profile(area)
    g = p["groups_recent"]
    return {"area": _label(kind, key), "offenses": p["total_recent"],
            "violent": g.get("violent", 0), "property": g.get("property", 0), "other": g.get("other", 0),
            "most_common": [{"offense": o["offense"], "count": o["count"], "pct": round(100 * o["count"] / p["total_recent"], 1)} for o in p["top_offenses"][:6]],
            "more_common_here_than_citywide": [{"offense": o["offense"], "count": o["count"], "times_city_share": o["quotient"]} for o in p["over_represented"][:5]],
            "where_it_happens": p["top_premises"][:4],
            "per_year": p["per_year"], **_meta("The latest year may be partial; see data_end.")} | {"data_end": data()["data_end"]}


def when_is_crime_highest(area: str = "Houston", crime: str = "all") -> dict:
    """When (hour of day, day of week) a crime is most and least common, in an area or citywide.

    Args:
        area: a neighborhood name, a ZIP code, or "Houston" for the whole city.
        crime: "all", "violent", "property", or a specific crime such as "car break-ins", "car theft",
            "robbery", "shoplifting", "burglary", "aggravated assault".
    """
    d = data()
    city = (area or "").strip().lower() in ("", "houston", "city", "citywide", "all")
    if city:
        label, timing, by_off = "Houston (citywide)", None, d["city"]["timing_by_offense"]
    else:
        kind, key, p = _profile(area)
        label, timing, by_off = _label(kind, key), p["timing"], p["timing_by_offense"]
    left_out = [t["offense"] for t in d["unknown_time_types"]]
    grp = GROUPS.get((crime or "all").strip().lower())
    if grp and not city:
        if grp not in timing:
            raise AnswerError(f"Too few {grp} offenses with a known time in {label} to show a pattern.")
        return {"area": label, "crime": grp, **_timing_answer(timing[grp]),
                **_meta("Offense types often recorded at a default time (sexual assaults, fraud and some others) are left out of timing.")}
    if grp and city:
        return {"area": label, "crime": grp, **_timing_answer(d["city"]["timing"][grp]),
                **_meta("Offense types often recorded at a default time (sexual assaults, fraud and some others) are left out of timing.")}
    name = resolve_crime(crime, by_off)
    if name is None:
        known = [t for t in left_out if crime.lower() in t.lower()]
        if known:
            raise AnswerError(f"'{known[0]}' is often recorded at a default time (midnight or noon), so its timing isn't reliable.")
        raise AnswerError(f"No timing for '{crime}' in {label}. Available: {', '.join(by_off)}.")
    return {"area": label, "crime": name, **_timing_answer(by_off[name]),
            **_meta("Times are when the offense occurred as recorded; some are estimates.")}


def compare_areas(area_a: str, area_b: str) -> dict:
    """Compare two Houston areas: offense counts, mix of crimes and busiest times.

    Args:
        area_a: neighborhood name or ZIP code.
        area_b: neighborhood name or ZIP code.
    """
    out = []
    for a in (area_a, area_b):
        kind, key, p = _profile(a)
        t = p["timing"].get("all")
        out.append({"area": _label(kind, key), "offenses": p["total_recent"], "violent": p["groups_recent"].get("violent", 0),
                    "property": p["groups_recent"].get("property", 0),
                    "top_3": [o["offense"] for o in p["top_offenses"][:3]],
                    "busiest_3_hours": _window(t["window_start"]) if t else None})
    return {"areas": out, **_meta("Different areas differ in size, population and visitors, so compare mix and timing more than totals.")}


def city_overview() -> dict:
    """Citywide totals for Houston: most common offenses and offenses per year since 2019."""
    d = data()
    return {"offenses_recent": d["city"]["total_recent"],
            "most_common": d["city"]["top_offenses"][:10], "per_year": d["city"]["yearly"], "data_end": d["data_end"],
            **_meta("The latest year is partial.")}


# ---------------------------------------------------------------------------------------- region

REGION = Path(os.environ.get("HCM_REGION", Path(__file__).parent / "results" / "region.json"))
# Well-known unincorporated communities -> the county area that covers them.
REGION_ALIASES = {
    "spring": "Unincorporated Harris County", "cypress": "Unincorporated Harris County", "channelview": "Unincorporated Harris County",
    "atascocita": "Unincorporated Harris County", "aldine": "Unincorporated Harris County", "crosby": "Unincorporated Harris County",
    "highlands": "Unincorporated Harris County", "huffman": "Unincorporated Harris County", "klein": "Unincorporated Harris County",
    "the woodlands": "Unincorporated Montgomery County", "woodlands": "Unincorporated Montgomery County",
    "porter": "Unincorporated Montgomery County", "magnolia": "Unincorporated Montgomery County",
    "cinco ranch": "Unincorporated Fort Bend County", "fresno": "Unincorporated Fort Bend County", "sienna": "Unincorporated Fort Bend County",
    "pecan grove": "Unincorporated Fort Bend County", "mission bend": "Unincorporated Fort Bend County",
    "bunker hill": "Memorial Villages", "piney point": "Memorial Villages", "hunters creek": "Memorial Villages",
    "west u": "West University Place", "harris county": "Unincorporated Harris County", "fort bend": "Unincorporated Fort Bend County",
    "montgomery county": "Unincorporated Montgomery County", "brazoria county": "Unincorporated Brazoria County",
    "galveston county": "Unincorporated Galveston County",
}


@lru_cache(maxsize=1)
def region():
    if not REGION.exists():
        raise AnswerError(f"{REGION} not found: run get_region.py and region.py first (see README).")
    return json.loads(REGION.read_text())


def _resolve_place(place):
    units = region()["units"]
    low = (place or "").strip().lower()
    if low in REGION_ALIASES:
        return REGION_ALIASES[low], low != REGION_ALIASES[low].lower()
    for n in units:
        if n.lower() == low:
            return n, False
    hits = [n for n in units if low and low in n.lower()]
    if len(hits) == 1:
        return hits[0], False
    close = difflib.get_close_matches(place.title(), list(units), n=1, cutoff=0.6)
    if close:
        return close[0], False
    raise AnswerError(f"No regional data for '{place}'. Covered: {', '.join(units)}. "
                      "Unincorporated communities like Spring, Cypress or The Woodlands count under their county.")


def _place_row(name, alias=False):
    u = region()["units"][name]
    yrs = region()["recent_years"]
    row = {"place": name, "residents_2025": u["population_2025"],
           "violent_per_1000_a_year": u["rate_recent"]["V"], "property_per_1000_a_year": u["rate_recent"]["P"],
           "violent_change_2019_2025_pct": u["change_2019_2025_pct"]["V"], "property_change_2019_2025_pct": u["change_2019_2025_pct"]["P"],
           "period": f"{yrs[0]}-{yrs[-1]} average"}
    fu = REGION.parent / "followup.json"
    if fu.exists():                                   # share of offenses cleared (solved), 2023-2025
        cl = json.loads(fu.read_text()).get("fbi", {}).get("clearance", {}).get(name)
        if cl:
            row["share_cleared_pct"] = {"murder": cl["HOM"]["pct"], "robbery": cl["ROB"]["pct"], "aggravated_assault": cl["ASS"]["pct"],
                                        "burglary": cl["BUR"]["pct"], "theft": cl["LAR"]["pct"], "motor_vehicle_theft": cl["MVT"]["pct"]}
    if u["small"]:
        row["caution"] = "Under 10,000 residents: a few offenses change the rate a lot."
    if u["kind"] == "county":
        row["covers"] = "Unincorporated areas only (sheriff and constables); cities inside the county are listed separately."
    if alias:
        row["note_on_place"] = f"Not a city with its own police; covered by {name}."
    return row


def region_crime_rates(places: list[str] | None = None) -> dict:
    """Crime rates per 1,000 residents for Houston, its suburbs and the unincorporated county areas, with Texas
    and US averages. Use it to compare cities, e.g. ["Pearland", "Sugar Land"], or leave empty for all.

    Args:
        places: city or community names (Pasadena, Katy, The Woodlands, Cypress, Spring...). Empty for all.
    """
    reg = region()
    rows = [_place_row(*_resolve_place(p)) for p in places] if places else \
        sorted((_place_row(n) for n in reg["units"]), key=lambda r: -(r["violent_per_1000_a_year"] or 0))
    ref = {a: {"violent_per_1000_2025": v["V"]["2025"], "property_per_1000_2025": v["P"]["2025"]} for a, v in reg["reference"].items()}
    return {"places": rows, "for_reference": ref, "source": "FBI Crime Data Explorer (agency reports to the FBI)",
            "note": ("Rates use residents, so cities with big shopping, office or industrial areas look higher than the risk to "
                     "residents. Reported crime only. Violent = murder, rape, robbery, aggravated assault.")}
