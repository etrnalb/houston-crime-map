"""Download FBI data for questions 8 and 12 into data/region/ (not committed):
clearances by offense for every regional agency, and victim-offender relationships for violent offenses."""
import json

from get_region import OUT, api_key, cde

SUMMARY = {"HOM": "Murder", "RPE": "Rape", "ROB": "Robbery", "ASS": "Aggravated assault",
           "BUR": "Burglary", "LAR": "Larceny", "MVT": "Motor vehicle theft"}
NIBRS = {"09A": "Murder", "11A": "Rape", "120": "Robbery", "13A": "Aggravated assault"}


def main():
    key = api_key()
    units = json.loads((OUT / "units.json").read_text())
    oris = sorted({o for u in units.values() for o in u["oris"]})
    part = OUT / "followup_partial.json"               # progress, so an interrupted run resumes
    saved = json.loads(part.read_text()) if part.exists() else {"by_offense": {}, "relationships": {}}
    by_offense, relationships = saved["by_offense"], saved["relationships"]
    for i, ori in enumerate(oris, 1):
        if ori in by_offense and ori in relationships:
            continue
        by_offense[ori] = {c: cde(f"summarized/agency/{ori}/{c}", key, **{"from": "01-2019", "to": "12-2025"}) for c in SUMMARY}
        relationships[ori] = {}
        for c in NIBRS:
            d = cde(f"nibrs/agency/{ori}/{c}", key, **{"from": "01-2023", "to": "12-2025", "type": "victim"})
            relationships[ori][c] = d.get("victim", {}).get("relationship", {})
        part.write_text(json.dumps({"by_offense": by_offense, "relationships": relationships}))
        print(f"{i}/{len(oris)} {ori}", flush=True)
    (OUT / "by_offense.json").write_text(json.dumps(by_offense))
    (OUT / "relationships.json").write_text(json.dumps(relationships))


if __name__ == "__main__":
    main()
