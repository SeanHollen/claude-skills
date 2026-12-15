---
name: date-planner
description: Plan a multi-stop date itinerary with verified venues, timing, weather, transport and costs. Use for date ideas or a specified date and time window.
---

# Plan a date

Read private defaults from `~/.config/agent-skills/date-planner.md` and profile.md and venues.md in `~/code/date-planner/` if available. Keep personal details out of shared output. Ask for missing location or preferences.

## 1. Get the inputs
From his message take: date + time window, starting location, and anything about her (low-key vs
high-maintenance, interests, first date or not, food/drink limits). If date or time window is
missing, ask (one AskUserQuestion, short). Otherwise don't interrogate; assume:
- Use the requested start and end locations or private defaults.
- Follow the local budget and dietary preferences.

## 2. Check the conditions
- Weather for that evening (Open-Meteo, no key):
  Use the local forecast template with the date and approximate area of the outing.
  Cold/rain → indoor stops, short walk or none, cozy spots (fireplaces, covered heated patios).
- Events on that day near the route: follow `~/code/events-agent/CLAUDE.md` (`./ev list` for that
  date, `--after` the start hour, small `--miles`). Use one only if it's interactive and talkable
  (tasting, trivia, game night, pop-up, live acoustic music in a bar), never a seated show.

## 3. Design the arc (2-4 stops)
- **Opening: seated or doing something together.** Never start with a walk. Good openers: a
  cocktail bar with booths, a wine bar, an activity bar (bocce, darts, shuffleboard, arcade bar,
  axe throwing, mini golf bar, pottery/paint-and-sip, cooking class, tasting room).
- Vary the middle stops and finish near the preferred endpoint. Apply private venue exclusions, transit and closing preferences.

## 4. Verify every place (WebSearch, standard mode; send searches in parallel)
For each pick confirm: still open (not closed), hours on that weekday cover the slot, whether a
reservation is needed (link it), price level, and the vibe: lighting, noise, **where to sit**
(booths, bar corner, patio fire pit). Drop anything bright, loud or exposed. Prefer places with
recent reviews describing them as cozy/dim/intimate.

## 5. Answer
Short, phone-friendly, no long prose. In this order:

1. One line: total target cost, and what was cut/chosen to fit it.
2. **To do now** — checkbox list: bookings (with link on its own line), things to ask her,
   things to bring/buy, weather/clothing, no drinking before driving if he drives.
3. **Itinerary** — one block per stop. Start from his home with a "leave by" time. **Never assume
   he already has anything**: every item to get before the date (flowers, etc.) is its own
   errand stop on the route (grocery store/florist with its own lot, verified address, price,
   Apple Maps link), placed so the timing still works.
   **<time range> · <what you do at Place>** · **<price>** (always: per-item cost, or "free")
   <full street address>
   <Apple Maps link on its own line, plain text: https://maps.apple.com/?q=<name>&address=<address, URL-encoded>>
   **Parking** (only stops he drives to; none for stops he walks to from the last garage or from home): research it closely and give a reliable garage or lot,
   never street parking: name, full address, Saturday/evening rate, hours, walk minutes to the
   venue, and its own Apple Maps link (that's the link he navigates to). Prefer city/public
   garages with lots of spaces and posted rates; give a backup garage/lot for busy areas. Skip the
   research only when the venue obviously has its own lot (mall, park lot), and say "own lot".
   Optional one short line: where to sit / tip / access note.
   Include pickup and "park at home" as stops too (price "—" or parking cost).
4. **Total:** sum of the item prices, plus any optional extras (e.g. her Uber home).
Swaps/backups only if short (one line). Sources list at the very end if web search was used.
For elaborate multi-option plans, offer a tappable Artifact (source in
`~/code/artifacts/date-plan-<label>/`). Never book or pay without the user asking.

## 6. Save and learn
- Save the plan to `~/code/date-planner/plans/YYYY-MM-DD-<label>.md`, commit (local git).
- If he states a new preference, update `profile.md`. When he reports how it went, add verdicts
  to `venues.md` and the plan file, and use them next time (repeat winners, rotate variety, avoid
  repeating the exact same plan with the same person).
