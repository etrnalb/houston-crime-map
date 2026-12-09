# Houston crime map: findings

Data: 1,928,785 offenses reported to the Houston Police Department, January 2019 to June 2026
([HPD NIBRS files](https://www.houstontx.gov/police/cs/monthly-crime-data-by-street-and-police-beat)), placed in
the City of Houston's 88 super neighborhoods (97.3% had a usable location). Regional comparison: each agency's
reports to the FBI ([Crime Data Explorer](https://cde.ucr.cjis.gov/)). Plan written first: [PLAN.md](PLAN.md).
Page: https://etrnalb.github.io/houston-crime-map/

## Answers

1. **Rising or falling? Falling, after a 2020 peak.** Violent offenses: 26,506 (2019), 30,881 (2020), 22,681
   (2025): −14% from 2019. Property −9%, all offenses −8%. Car break-ins −27%; intimidation +29%.
2. **Concentration:** half of offenses (2023–2025) on 3.5% of the 57,452 street blocks with any offense; the
   top 5% of blocks have 57%. The top 10% of neighborhoods (9 of 88) have 26.5%.
3. **When:** all offenses peak 5–8 pm, busiest day Saturday. Violent (murder, robbery, aggravated assault)
   8–11 pm, Sundays then Saturdays. Drunk driving 37% between midnight and 3 am; shoplifting 2–5 pm; car
   break-ins 6–9 pm, Fridays.
4. **What is most common where:** mostly the same mix everywhere. The most over-represented offenses are
   police-initiated (prostitution and buying sex in Westwood and Eastex-Jensen, 10–21× their city share). Among
   crimes with victims: car break-ins in the Fourth Ward (5×), pocket-picking downtown (4×).
5. **Where:** 45% of violent offenses at a home or apartment, 18% on a street. Property: homes 28%, parking lots
   and garages 28%.
6. **Seasons:** violent offenses peak in May (82 a day), 18% above February (69). Property varies 8%.
7. **Region (2023–2025, per 1,000 residents a year):** Houston 10.5 violent and 42.4 property, three times the
   Texas violent rate (3.5 in 2025). 21 of 26 suburbs are at or below the Texas rate; Sugar Land 0.7, League City
   0.9, Pearland 1.0. Unincorporated Harris County 4.5, up 7% since 2019 while Houston fell 18%. Humble (9.2) and
   Webster (5.0) are small cities with large commercial areas.

8. **How often are crimes solved?** (FBI clearances, 2023–2025.) Houston: murder 69% (Texas 63%), rape 23%, robbery
   16% (suburbs 28%, Texas 25%), aggravated assault 32% (suburbs 58%, Texas 41%), burglary 6%, theft 4%, motor
   vehicle theft 6%.
9. **Catalytic converter law (SB 224, 1 July 2023): can't be separated from the existing trend.** Car parts thefts
   fell 29% in the 12 months after against 4% for car break-ins (−26% relative, past the 25% bar), but the same
   relative drop (−28%) happened in the six months before the law.
10. **Disasters: burglary rises.** Burglaries per day against the usual pattern: Uri +49%, derecho +58%, Beryl +55%.
    During Uri everything else fell (theft −38%, car break-ins −42%, violent −24%); the derecho and Beryl showed
    no other clear change.
11. **Darkness raises robberies.** End of daylight saving (5–7 pm turns dark): robbery +20% (95% interval +0.6% to
    +44%), aggravated assault +24%, car break-ins +10%. Start (7–8 pm turns light): robbery −33%, assault −16%,
    car break-ins −15%. All six tests in the predicted direction with intervals excluding zero.
12. **Victims and offenders.** Where the relationship is known, Houston victims knew the offender in 58% of murders,
    69% of rapes, 55% of aggravated assaults and 9% of robberies; elsewhere in the region 75%, 95%, 83% and 39%.

## Checks

- Yearly files don't overlap (no offense is dated outside its file's year); 21 exact duplicate rows dropped.
- Houston measured two ways: the FBI's 2025 violent count (21,424) is within 6% of HPD's own file (22,681); the
  FBI's definition leaves out fondling.

## Changes from the plan, and why

- **Rule for unknown times, applied as written**, leaves out 25 offense types, including all sexual assaults. So
  "violent" timing covers murder, robbery and aggravated assault only. Some theft and burglary types have noon
  spikes below the threshold; the page says their noon peaks may be partly estimated times.
- **Police-initiated offenses are labelled** in the over-represented table (prostitution, drugs, weapons,
  drunk driving), because they show enforcement as much as crime. Not in the plan.
- **Region: change since 2019 shown only when both years have 20 or more offenses.** Added after seeing
  Southside Place at −100% and Spring Valley Village at +291% from a handful of offenses, and Tomball at zero
  in 2019 (missing, not quiet).
- **Region: all agencies passed the 36-month rule.** Constables carry no population of their own, so their
  reporting can't be checked the same way; they are added to the sheriff as planned.
- **The map has no basemap.** The free basemap provider now needs an API key; the neighborhood shapes are drawn
  on their own.
- **Question 9's pre-trend rule** compares the 6 months before the law with the 6 months before that, as planned.
  These are different seasons; the same comparison a year apart (first halves of 2022 and 2023) shows an even
  larger earlier drop (−52% relative), so the verdict doesn't depend on it.
- **Question 12 is shown by crime type**, not as one overall share: relationships are counted per victim–offender
  pair, which over-weights robberies with several offenders.
- **FBI download:** made it retry timeouts and resume after one run failed on a timeout.
- **The latest months aren't treated as a trend.** The first half of 2026 is 18% below the first half of 2025,
  but late reports may still be added.
