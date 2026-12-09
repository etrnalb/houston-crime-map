# Houston crime map: plan

Written 9 December 2026, before any analysis. Checked so far: one year's file (2026), to learn the fields
and data quirks below. Any change made after seeing results will be listed in FINDINGS.md.

## Data

- **Offenses:** Houston Police Department NIBRS public files, one CSV per year, 2019 to 2026
  ([source](https://www.houstontx.gov/police/cs/monthly-crime-data-by-street-and-police-beat)). Fields:
  offense type, date, hour, beat, premise, street number and name, ZIP, map coordinates. Each row is an
  offense with a count; counts are summed. The 2026 file ends 30 June 2026 (HPD publishes with a lag).
- **Areas:** the City of Houston's 88 super neighborhoods (named areas like Midtown or Downtown) and ZIP codes.
  Offenses are placed in super neighborhoods by their coordinates.
- **Scope:** offenses recorded by HPD, which polices the City of Houston. Unincorporated Harris County
  (Sheriff's Office) publishes no incident data.

## Groups

- **Violent:** murder (09A), rape and other sexual assault (11A–11D), robbery (120), aggravated assault (13A).
  This follows the FBI's violent-crime definition.
- **Property:** burglary (220), all theft (23A–23H), motor vehicle theft (240), arson (200), vandalism (290).
- **Other:** everything else (simple assault, intimidation, drugs, fraud, trespass…), reported but not grouped.

## Questions

1. **Is crime in Houston rising or falling?** Offenses per month, 2019 to June 2026, for violent and property
   crime and the five most common offenses. Report the change from 2019 to 2025 (full years).
2. **How concentrated is it?** Share of all offenses in the top 10% of super neighborhoods, and in the top 5%
   of street blocks (hundred-block of street number plus street name; blocks are never named or mapped).
3. **When is it highest?** Hour × weekday for each group, citywide and per super neighborhood. Report each
   group's peak hour and peak day, and the riskiest 3-hour window.
   **Rule for unknown times:** HPD records some offenses at midnight or noon when the true time is unknown.
   For each offense type, if the share at hour 0 is more than twice the average of hours 23 and 1, that type is
   left out of all timing results, and the page says which types were left out. Same rule for hour 12, compared
   with hours 11 and 13.
4. **What is most common where?** For each super neighborhood, its top offenses and each offense type's
   location quotient: its share of the area's offenses divided by its share citywide. Report types with a
   quotient of 2 or more and at least 50 offenses in 2023–2025.
5. **Where does it happen?** Top premises (residence, parking lot, street, store…) for each group.
6. **Does it change with the seasons?** Offenses per day by month of year, 2019–2025, for each group.

Unless stated, area results use 2023–2025 (three recent full years).

## The map

Super neighborhoods shaded by offenses in 2023–2025, filterable by group and offense type. Individual incidents
are never shown, because the coordinates and street numbers can point at a home.

## The agent

An MCP server answering plain-English questions with numbers ("when are car break-ins worst in Midtown?",
"what's most common in 77002?"). It reads only the aggregated results, never the raw incidents, and states
the period and the limits with each answer.

## Added 9 December 2026: the Houston region

Written before downloading the regional data. Surrounding agencies publish no incident-level data, so the region
is compared at the level of whole cities and counties, using the FBI's Crime Data Explorer (monthly offense
counts and covered population for each agency, 2019 to 2025).

**Areas:** the City of Houston (HPD, using the FBI's figures so it is measured the same way as the rest); 26
suburban police departments (Pasadena, Pearland, Sugar Land, Baytown, League City, Katy, Missouri City, Conroe,
Deer Park, La Porte, Friendswood, Webster, Humble, Tomball, Jersey Village, Stafford, Richmond, Rosenberg,
Galena Park, Jacinto City, Bellaire, West University Place, Southside Place, Memorial Villages, Hedwig Village,
Spring Valley Village); and the unincorporated parts of Harris, Fort Bend, Montgomery, Brazoria and Galveston
counties (sheriff plus constables). Boundaries: Census Bureau city limits; unincorporated area = county minus
all incorporated cities.

**Measures:** violent and property offenses (FBI definitions) per 1,000 residents, averaged over 2023–2025;
change from 2019 to 2025.

**Rules:**
- An agency is included only if it reported all 36 months of 2023–2025; otherwise it is shown as "incomplete".
- Cities under 10,000 residents are marked "small": a few offenses swing their rates.
- Unincorporated areas: sheriff and constable offenses are added together and divided by the sheriff's covered
  population. Constables also work inside some cities, so these rates may be slightly high.
- Cities with large shopping, office or industrial areas draw visitors, which raises their per-resident rates;
  the page says so and doesn't rank places as safe or dangerous.
- No times of day or neighborhoods for the suburbs: the FBI data doesn't have them.

## Added 9 December 2026: five follow-up questions

Written before running any of them.

8. **How often do crimes get solved?** Clearance rate (offenses cleared by arrest or "exceptional means" divided
   by offenses, same year, FBI data) for murder, rape, robbery, aggravated assault, burglary, larceny and motor
   vehicle theft, 2023–2025, for Houston, each suburb and each unincorporated county area. Report Houston against
   the suburbs combined and against Texas. A clearance can belong to an offense from an earlier year, so single
   small agencies can exceed 100%; agencies with fewer than 20 offenses of a type get no rate for it.
9. **Did the 2023 catalytic converter law work?** SB 224 made catalytic converter theft a state jail felony from
   1 July 2023 ([DPS](https://www.dps.texas.gov/section/texas-metals-program/88th-legislation-session-2023)).
   HPD's category is "theft of motor vehicle parts or accessories" (23G), which includes converters and other
   parts. Compare the 12 months after with the 12 months before, against theft from motor vehicles (23F) as a
   control for general car crime. Rule: the law is "consistent with an effect" only if 23G falls at least 25% more
   than 23F, **and** 23G was not already falling: its relative change from the 6 months before that to the
   6 months just before the law must be less than half the post-law change. Otherwise "can't separate from the
   existing trend". Scrap-metal prices also fell in 2023, which this design can't rule out.
10. **What happens to crime during a disaster?** Three events: Winter Storm Uri (14–20 February 2021), the
    Houston derecho (16–22 May 2024) and Hurricane Beryl (8–21 July 2024, the main outage period). For all
    offenses, violent, burglary, theft and car break-ins: offenses per day in the window divided by the 28 days
    before. The same calendar window in the other years (2019–2025) gives the usual ratio, to remove seasonality.
    Rule: a **rise** or **fall** is reported only if the event-year ratio is at least 20% above or below the
    other years' average ratio. Limit: fewer people can report crime during outages; HPD records occurrence dates,
    so late reports still count, but some offenses may never be reported.
11. **Does darkness cause robberies?** At the end of daylight saving time (first Sunday of November) the hours
    5–7 pm switch from daylight or dusk to dark, while daytime hours (10 am–4 pm) and night hours (8 pm–4 am)
    stay the same. Robberies (HPD) in the 3 weeks after each change against the 3 weeks before, 2019–2025:
    difference-in-differences ratio = (5–7 pm after ÷ before) ÷ (control hours after ÷ before), with a 95%
    interval from the Poisson counts. Rule: darkness **raises robberies** if the ratio is above 1 and the interval
    excludes 1. Secondary: the spring change (7–8 pm becomes light), and the same test for aggravated assault and
    car break-ins.
12. **How much violent crime is between people who know each other?** FBI victim–offender relationships for
    murder, rape, robbery and aggravated assault, 2023–2025, for Houston and for the suburbs and unincorporated
    areas combined. Groups: family or partner, otherwise known (friend, acquaintance, neighbor, employer...),
    stranger, unknown. Report shares of known relationships and the unknown share separately.

## Limits to state

- Reported crime only. Many offenses (especially theft and sexual assault) are under-reported, and reporting
  rates differ by area and by crime.
- **Counts are not risk.** No resident or daytime population is available for super neighborhoods, so areas are
  compared by count and by mix, not by rate. Areas with stores, offices, nightlife or highways draw many
  visitors and show more offenses. HPD itself advises against raw comparisons between areas. The page won't call
  any area "dangerous".
- Times are when the offense occurred as recorded; some are estimates.
- 2026 covers January to June only.
