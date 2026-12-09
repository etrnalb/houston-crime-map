// Page text. Numbers are copied from results/results.json (HPD data to 30 June 2026); re-check them if
// the analysis is re-run.
const ENFORCEMENT = ["40A", "40B", "40C", "35A", "35B", "520", "90D"];   // offenses mostly found by police activity

const TEXT = {
  "intro": "1.93 million offenses reported to the Houston Police Department from January 2019 to June 2026, mapped by neighborhood: is crime rising, where is it concentrated, what is most common where, and when it happens. The questions and rules were written down before the analysis.",
  "tiles": `
    <div class="card"><b>−14%</b>violent offenses in 2025 compared with 2019</div>
    <div class="card"><b>3.5%</b>of street blocks account for half of all offenses</div>
    <div class="card"><b>8–11 pm</b>busiest three hours for violent crime; Sundays and Saturdays most of all</div>
    <div class="card"><b>45%</b>of violent offenses happen at a home or apartment</div>`,

  "a-trend": "<b>Falling, after a 2020 peak.</b> Violent offenses rose 17% from 2019 to 2020 (26,506 to 30,881), then fell; 2025 had 22,681, 14% below 2019. Property crime fell 9% and all offenses 8%. Car break-ins fell the most (−27%), while intimidation (threats) rose 29%.",
  "n-trend": "Violent means murder, rape and other sexual assault, robbery and aggravated assault (the FBI's definition). The first half of 2026 shows 18% fewer offenses than the first half of 2025, but the latest months may still grow as late reports are added, so that isn't counted as a trend.",

  "a-conc": "<b>Very concentrated at the street level, less so by neighborhood.</b> Half of all offenses in 2023–2025 happened on just 3.5% of street blocks that had any offense, and the busiest 5% of blocks had 57%. By neighborhood, the busiest 10% (9 of 88) had 26.5% of offenses: Alief, Sharpstown, Mid West, Northside/Northline, Greater Uptown, Greater Greenspoint, Downtown, Brays Oaks and Golfcrest/Bellfort/Reveille.",
  "n-conc": "A block is a hundred-block of a street (for example, the 5300 block of a road); blocks are never named or mapped here. The neighborhoods with the most offenses are mostly large and populous (like Alief and Sharpstown) or draw many visitors (Greater Uptown has the Galleria, and Downtown has offices and events), so these are counts, not rates.",

  "a-when": "<b>Evenings and weekends, but it depends on the crime.</b> All offenses together peak from 5 to 8 pm, and Saturday is the busiest day. Violent crime peaks later, from 8 to 11 pm, and on Sundays and Saturdays. The most time-bound offense is drunk driving: 37% between midnight and 3 am. Shoplifting peaks in the afternoon (2 to 5 pm), and car break-ins in the evening (6 to 9 pm, busiest on Fridays).",
  "n-when": "Following the rule set before the analysis, 25 offense types are left out of all timing because many of their records sit at a default time (midnight or noon), meaning the real time was unknown. They include all sexual assaults, fraud and identity theft. So \"violent\" timing here covers murder, robbery and aggravated assault only. Some theft and burglary types have smaller noon spikes below the rule's threshold, so their noon peaks may be partly estimated times.",

  "a-where": "<b>Mostly the same everywhere; the exceptions are mostly policing.</b> Car break-ins, assault and theft top the list in most neighborhoods. The offenses most concentrated in single neighborhoods are prostitution and buying sex (in Westwood and Eastex-Jensen, 10–21 times their citywide share), which are found by police operations, so they show where police ran stings. Among crimes with victims, car break-ins stand out in the Fourth Ward (5 times its share) and pocket-picking downtown (4 times).",
  "n-where": "\"Times its city share\" compares an offense's share of a neighborhood's offenses with its share citywide, for offenses with at least 50 cases in 2023–2025. The Medical Center Area's high shares of sexual assaults may reflect where they are reported, such as hospitals, rather than where they happened. Police-initiated offenses (prostitution, drugs, weapons, drunk driving) reflect enforcement as much as crime.",

  "a-prem": "<b>At home and in parking lots.</b> 45% of violent offenses happen at a home or apartment, and 18% on a street. Property crime is split between homes (28%) and parking lots and garages (28%), which is where most car break-ins happen.",

  "a-season": "<b>A little, for violent crime.</b> Violent offenses peak in May at 82 a day, 18% more than in February (69). Property crime barely changes through the year (8% between its highest and lowest months).",

  "agent": `
    <p class="q">When are car break-ins worst in Midtown?</p>
    <p>9 pm to midnight (31% of them), and Saturdays most of all. The quietest hours are 4 to 7 am. Based on 2,585 car break-ins with a known time in 2023–2025.</p>
    <p class="q">What's most common in 77002?</p>
    <p>Car break-ins (13%), simple assault (11%) and other offenses (10%) of 18,730 offenses. More common than citywide: obscene material (7×), prostitution (5×), pocket-picking (3.6×).</p>
    <p class="q">When do robberies happen in Houston?</p>
    <p>Most often 7 to 10 pm (18% of robberies) and on Saturdays; least often 6 to 9 am.</p>
    <p class="muted" style="margin:10px 0 0">Every answer also states the period, the source, and that counts are not risk. <a href="https://github.com/etrnalb/houston-crime-map#ask-it-in-plain-english">Set it up ↗</a></p>`,

  "limits": `
    <li>Offenses reported to HPD in the City of Houston only. Unincorporated Harris County, and cities like Pasadena or Bellaire, aren't included.</li>
    <li>Reported crime is not all crime. Theft and sexual assault in particular are under-reported, and reporting differs between areas.</li>
    <li>Counts are not risk. There is no resident or daytime population for neighborhoods, so this page compares counts and mixes, not rates, and doesn't call any area safe or dangerous. HPD itself advises against raw comparisons between areas.</li>
    <li>Times are as recorded, and some are estimates. Offense types with many default times are left out of timing.</li>
    <li>2.8% of offenses had no usable location and are missing from neighborhood results.</li>
    <li>2026 covers January to June only, and recent months may grow as late reports are added.</li>`,
};
