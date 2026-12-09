# Houston crime map

Where, when and what: 1.9 million offenses reported to the Houston Police Department since 2019, mapped by
neighborhood, plus Houston compared with 26 suburbs and five counties' unincorporated areas. Includes an MCP
server so you can ask Claude about it in plain English.

**[See the map and results →](https://etrnalb.github.io/houston-crime-map/)** · [Findings](FINDINGS.md) · [Plan](PLAN.md)

Headlines:

- Violent offenses in Houston fell 14% from 2019 to 2025, after a 2020 peak.
- Half of all offenses happen on 3.5% of street blocks.
- Violent crime peaks from 8 to 11 pm, on Sundays and Saturdays; 45% happens at a home.
- Per resident, Houston's violent crime rate is three times the Texas rate; most suburbs are at or below it.
- Darker evenings bring more robberies: +20% when the clocks go back, −33% when they go forward.
- Burglary rose about 50% during each of three disasters (Uri, the 2024 derecho, Beryl).
- Houston police solve 69% of murders but 16% of robberies and about 5% of burglaries and thefts.

## Ask it in plain English

The MCP server answers questions like:

- "When are car break-ins worst in Midtown?"
- "What's most common in 77002?"
- "Compare Montrose and the Heights."
- "How does Pearland compare with Sugar Land and The Woodlands?"

It understands everyday names for places (the Galleria, the Heights, Cypress, The Woodlands) and crimes (car
break-ins, catalytic converters, muggings). It reads only aggregated results, never individual incidents, and
every answer says what period it covers and that counts are not risk.

| Tool | What it answers |
|---|---|
| `area_summary` | Most common offenses in a neighborhood or ZIP, what's over-represented, yearly trend |
| `when_is_crime_highest` | Busiest and quietest hours and days, for a crime and an area |
| `compare_areas` | Two neighborhoods or ZIPs side by side |
| `city_overview` | Citywide totals and trend |
| `region_crime_rates` | Rates per 1,000 residents for Houston, its suburbs and unincorporated areas |
| `list_areas` | Neighborhood names and ZIP codes |

The aggregated results are in the repository, so the server works without downloading anything:

```bash
python3 -m venv .venv && .venv/bin/pip install "mcp==2.3.0"
claude mcp add houston-crime -- "$PWD/.venv/bin/python" "$PWD/server.py"
```

## Rebuild from the source data

```bash
.venv/bin/pip install requests shapely pytest
.venv/bin/python get_data.py     # HPD files and neighborhood boundaries (~260 MB, into data/)
.venv/bin/python analyze.py      # results/results.json and results/agent.json
.venv/bin/python get_region.py   # FBI data and Census boundaries; needs a free key from
                                 # https://api.data.gov/signup/ in .env as FBI_API_KEY
.venv/bin/python region.py       # results/region.json and site/region.js
.venv/bin/python get_followup.py # FBI clearances and victim-offender relationships
.venv/bin/python followup.py     # questions 8-12: results/followup.json
.venv/bin/python export.py       # site/data.js and site/areas.js
.venv/bin/python -m pytest -q tests
```

## Data and privacy

- [HPD NIBRS public data](https://www.houstontx.gov/police/cs/monthly-crime-data-by-street-and-police-beat),
  [City of Houston super neighborhoods](https://services.arcgis.com/NummVBqZSIJKUeVR/arcgis/rest/services/COH_Super_Neighborhoods_view/FeatureServer), the FBI's
  [Crime Data Explorer](https://cde.ucr.cjis.gov/) and Census Bureau [TIGERweb](https://tigerweb.geo.census.gov/) boundaries.
- HPD's records include street numbers and coordinates that can point at a home, so nothing here shows
  individual incidents or addresses: the map and the agent use neighborhood, ZIP and city totals only. Raw data
  stays in `data/`, which isn't committed.
- Reported crime is not all crime, and a count is not a risk. See the limits on the page.
