import json

import pytest

import crime

FAKE = {
    "data_end": "2026-06-30", "recent_years": [2023, 2024, 2025], "source": "test",
    "unknown_time_types": [{"code": "26A", "offense": "False pretenses, swindle", "why": []}],
    "city": {"total_recent": 1000, "top_offenses": [], "yearly": {},
             "timing": {"all": {"peak_hour": 18, "peak_day": "Sat", "window_start": 17, "window_share_pct": 17.0,
                                "by_hour": [10] * 24, "by_day": [10] * 7, "total": 240}},
             "timing_by_offense": {"Theft from motor vehicle": {"peak_hour": 19, "peak_day": "Fri", "window_start": 18, "window_share_pct": 22.0,
                                                                "by_hour": [1] * 18 + [20, 20, 20] + [1] * 3, "by_day": [5] * 7, "total": 81}}},
    "neighborhoods": {},
    "zips": {},
}
PROFILE = {"total_recent": 500, "groups_recent": {"violent": 50, "property": 300, "other": 150},
           "top_offenses": [{"offense": "Theft from motor vehicle", "code": "23F", "count": 200}],
           "over_represented": [{"offense": "Theft from motor vehicle", "count": 200, "quotient": 2.5}],
           "top_premises": [{"premise": "Parking Lot, Garage", "count": 150}], "per_year": {"2025": {"all": 170}},
           "timing": {"all": {"peak_hour": 22, "peak_day": "Sun", "window_start": 20, "window_share_pct": 18.0,
                              "by_hour": [5] * 24, "by_day": [10] * 7, "total": 120}},
           "timing_by_offense": {"Theft from motor vehicle": {"peak_hour": 19, "peak_day": "Fri", "window_start": 18, "window_share_pct": 22.0,
                                                              "by_hour": [5] * 24, "by_day": [10] * 7, "total": 120}}}
for n in ("Neartown - Montrose", "Midtown", "Greater Uptown", "Spring Branch East", "Spring Branch West"):
    FAKE["neighborhoods"][n] = PROFILE
FAKE["zips"]["77002"] = PROFILE


@pytest.fixture(autouse=True)
def fake(tmp_path, monkeypatch):
    p = tmp_path / "agent.json"
    p.write_text(json.dumps(FAKE))
    monkeypatch.setattr(crime, "AGENT", p)
    crime.data.cache_clear()


@pytest.mark.parametrize("q,want", [("Montrose", "Neartown - Montrose"), ("midtown", "Midtown"), ("Galleria", "Greater Uptown"),
                                    ("77002", "77002"), ("Midtonw", "Midtown")])
def test_resolve_area(q, want):
    assert crime.resolve_area(q)[1] == want


def test_ambiguous_and_unknown_areas():
    with pytest.raises(ValueError, match="several"):
        crime.resolve_area("Spring Branch")
    with pytest.raises(ValueError, match="Unknown area"):
        crime.resolve_area("Atlantis")
    with pytest.raises(ValueError, match="ZIP 99999"):
        crime.resolve_area("99999")


def test_everyday_crime_names():
    assert crime.when_is_crime_highest("Midtown", "car break-ins")["crime"] == "Theft from motor vehicle"
    r = crime.when_is_crime_highest("Houston", "car break-ins")
    assert r["busiest_3_hours"] == "6 pm to 9 pm" and r["caution"].startswith("Only 81")


def test_default_time_crimes_are_explained():
    with pytest.raises(ValueError, match="default time"):
        crime.when_is_crime_highest("Midtown", "swindle")


def test_groups_citywide_and_area():
    assert crime.when_is_crime_highest("Houston", "all")["busiest_day"] == "Saturday"
    assert crime.when_is_crime_highest("77002", "all")["busiest_3_hours"] == "8 pm to 11 pm"


def test_every_answer_carries_the_caveat():
    for r in (crime.area_summary("Midtown"), crime.when_is_crime_highest("Midtown"), crime.compare_areas("Midtown", "77002"),
              crime.city_overview(), crime.list_areas()):
        assert "Counts are not risk" in r["note"] and r["period"] == "2023-2025"


def test_no_incident_level_fields_in_real_output():
    """The real agent file holds aggregates only: no coordinates, street numbers or incident ids."""
    from pathlib import Path
    real = Path(__file__).parent.parent / "results" / "agent.json"
    if not real.exists():
        pytest.skip("run analyze.py first")
    text = real.read_text()
    for bad in ('"lat"', '"lon"', '"block"', '"incident"', "Map Latitude", "streetnumber"):
        assert bad not in text


REGION = {"recent_years": [2023, 2024, 2025],
          "reference": {"Texas": {"V": {"2025": 3.5}, "P": {"2025": 18.1}}},
          "units": {n: {"kind": k, "population_2025": pop, "small": pop < 10000, "complete": True,
                        "rate_recent": {"V": v, "P": 10.0}, "change_2019_2025_pct": {"V": None, "P": -5.0}}
                    for n, k, pop, v in [("Pearland", "city", 130000, 1.0), ("Sugar Land", "city", 110000, 0.7),
                                         ("Southside Place", "city", 1900, 0.5), ("Unincorporated Harris County", "county", 2178000, 4.5)]}}


@pytest.fixture
def region(tmp_path, monkeypatch):
    p = tmp_path / "region.json"
    p.write_text(json.dumps(REGION))
    monkeypatch.setattr(crime, "REGION", p)
    crime.region.cache_clear()


def test_region_compare_and_aliases(region):
    r = crime.region_crime_rates(["pearland", "Cypress", "Southside Place"])
    a, b, c = r["places"]
    assert a["place"] == "Pearland" and b["place"] == "Unincorporated Harris County" and "Not a city" in b["note_on_place"]
    assert "covers" in b and "caution" in c
    assert r["for_reference"]["Texas"]["violent_per_1000_2025"] == 3.5


def test_region_all_sorted_and_unknown(region):
    rows = crime.region_crime_rates()["places"]
    assert rows[0]["place"] == "Unincorporated Harris County"
    with pytest.raises(crime.AnswerError, match="No regional data"):
        crime.region_crime_rates(["Austin"])
