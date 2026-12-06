# Gabay hubs: rules for the scheduled runs

The Gabay hubs (https://balita.dunong.org/gabay/) are lasting pages for topics people search all year. Each one lives in `guides.json`, and `scripts/build_guides.py` (run by `build_pages.py`) builds `gabay/<slug>.html`. The format is described at the top of `scripts/build_guides.py`.

## Rules for every edit
- Only facts from an official page (agency, LGU, Official Gazette) or a major news outlet that you opened yourself. Every section that states a fact lists its source in `"sources"` (`{"label", "url"}`, https only).
- Never guess numbers, dates, names, requirements, offices, hotlines or deadlines. If the source doesn't say, leave it out.
- Taglish, short sentences. When an English word is plural, don't put "mga" before it ("para sa pensioners", not "para sa mga pensioners").
- Never remove a hub and never change a published `"slug"` (it is the page URL).
- Keep the file's formatting (one-space indent, non-ASCII unescaped) and check it parses: `python3 -m json.tool guides.json > /dev/null`.
- Politically neutral: no officials' names in headings, no praise or blame.
- Dates that people act on (payouts, deadlines, application windows) also belong in the Kalendaryo: through the story's `"when"`, or in `calendar.json` for official nationwide dates.

## During a daily or midday run
When a NEW story you verified brings new official facts for one of the hubs (for example a new payout or release date, a new schedule, a changed amount, rule or requirement, an application window or deadline), in this same run:
1. Update the matching section of that hub in `guides.json` with the new facts and add the article to that section's `"sources"`. Replace outdated lines; don't stack old and new versions of the same fact. If something is announced but not yet dated, say so plainly.
2. If the story wouldn't be matched by the hub's `"keywords"`/`"categories"`, add `"guide": "<slug>"` to the story in `stories.json` so it is listed on the hub and links to it.
3. Don't change `"checked"` (only the monthly check sets it, after checking everything).
At most 3 hub edits per run. Mention them in the report ("Gabay na na-update: ...").

## During the monthly hub check
Check the hubs whose `"checkEvery"` is `"monthly"` and whose `"checked"` date is 25 or more days old, oldest first, at most 4 per run:
1. For each fact, open the source again, or search for newer official information (the agency's site and recent news). Fix anything that changed, add newer sources, and remove facts that are no longer true (for example a past year's schedule once the new one is out).
2. Add anything new and important that people would search for (a new program round, a new schedule, a new FAQ the news shows people are asking), with sources.
3. Set that hub's `"checked"` to today and `guides.json`'s `"updated"` to today.
4. Run `python3 scripts/build_pages.py`, check that guides.json parses and sitemap.xml parses as XML, and open each changed `gabay/<slug>.html` to confirm it reads well.

## Hubs and what to watch
- `holidays-2027`: new proclamations (Eid'l Fitr, Eid'l Adha, added special days), DOLE pay advisories; holidays themselves come from `calendar.json`. In late 2027 add a `holidays-2028` hub when the 2028 proclamation comes out (keep the 2027 page).
- `sss-gsis-pension`: SSS and GSIS release dates (especially early releases before holidays), December/13th month and cash gift announcements, pension increases, ACOP/APIR rules.
- `4ps`: grant amounts (watch for an official across-the-board increase), F1KD, conditions, targeting (PSA CBMS), grievance channels, scam warnings.
- `aics`: who can avail, requirements, process, guarantee letters vs cash, fixer and scam warnings.
- `tupad`: eligibility, wage (regional minimum wage), work days, how projects are run, DOLE fee and scam advisories, budget changes for the year.
- `philhealth`: YAKAP services (lab tests, medicines count, ₱20,000 GAMOT limit, clinic count), registration channels, premium rate/floor/ceiling for the year, Member Portal and eGovPH features, No Balance Billing rules, hotline numbers, PhilHealth scam advisories.
- `scholarships`: CHED BPMSP call (window, income cap, GWA rules, priority list), CMSP rates and call, Tulong Dunong amount and income cap, TES rules, DOST-SEI undergraduate cycle (application window, exam dates, qualifiers release, stipend), JLSS window and exam, Pisay NCE dates, CHED/DOST scam advisories. Put new official dates in calendar.json.
- Others as they are added (see `guides.json`).
