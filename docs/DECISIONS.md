# Decisions, deviations from spec, and findings

Dated log. Newest findings at the bottom of each section.

## Findings (open questions from SPEC §8)

### F1. adsb.lol coverage at mainland Chinese gateways is effectively nil; HKG has improved over time (2026-10-30)
Probe days 2025-03-12 and 2026-10-28, freighter departures per airport (`qc/coverage_airport_day.csv`):

| Airport | Departures (any evidence) | Ground roll observed | Usable takeoffs |
|---|---|---|---|
| PVG / CAN / CGO / CTU | 24–28 / 7–15 / 1–2 / 2 | **0** | 0 |
| SZX | 16–30 (seen climbing ~5,000 ft) | 0 | 0 |
| HKG, 2025-03-12 | 97 | **0** | 0 |
| HKG, 2026-10-28 | 107 | **94** | 36 |
| ANC | ~130 | ~all | 112–200 |
| JFK / ATL / LAX (2026) | 30 / 15 / 55 | ~all | 27 / 14 / 45 |

Mainland departures are only known via the callsign route DB (F4) or because they're seen
climbing out far from the field. A one-snapshot check of the ADS-B Exchange free sample
(2025-03-01) shows ADSBx sees ~10–14 aircraft on the ground at HKG and some at SZX, but
PVG/CAN are still sparse there too.

**Consequence (spec's day-2 decision point):** the weight index's primary measurement is
**ANC departures** (CN/HK → ANC → US through-flights, same cargo + 2nd-leg fuel), plus HKG for
whatever period adsb.lol covers it, plus US/EU departures for control lanes. Tier 1 counts for
mainland origins depend on route-DB inference. A coverage-sampling ingest (1st & 15th of every
month, 2024-01 → now) is running to map exactly when each airport becomes usable.

**Update 2026-11-30: coverage-sampling result (issue #6).** 67 sample days (1st & 15th of
each month, 2024-01-01 → 2026-10-15; adsb.lol never published 2025-06-01), 12,678 usable
takeoffs. Chart: `figures/01_coverage_by_month.png` / `.html`; per airport-month numbers in
`data/processed/qc/coverage_airport_month.csv`. "Usable" = passed every takeoff-segment check.
Threshold N = 5 usable takeoffs/day. The event window is 2025-02 → 2025-11 (both de minimis dates ±3 months).

| Airport | First month ≥ N | Months ≥ N since then | Median/day, event window | Median/day, last 6 months |
|---|---|---|---|---|
| PVG / CAN / SZX / CGO / CTU / TFU | never | 0 | 0 | 0 |
| **HKG (VHHH)** | **2026-02** | 9/9 | **0** | 35.8 |
| **ANC (PANC)** | 2024-06 | 26/29 | **96.5** | 89.0 |
| LAX / JFK / ATL | 2024-05 / 2024-04 / 2024-07 | 26/30 / 31/31 / 27/28 | 30.2 / 19.8 / 12.0 | 30.5 / 19.8 / 12.0 |
| ORD / DFW / ONT | 2025-06 / 2025-07 / 2024-02 | 15/17 / 14/16 / 21/33 | 7.8 / 3.0 / 6.5 | 12.2 / 13.5 / 24.8 |
| MEM / CVG / SDF / MIA / LCK | 2024-01 / 2026-06 / 2026-05 / 2026-09 / never | 14/34 / 3/5 / 2/6 / 1/2 / 0 | 7.5 / 0 / 0 / 0 / 0 | 0.8 / 5.0 / 0.5 / 0 / 0 |
| AMS (EHAM) | 2024-01 | 32/34 | 10.8 | 13.0 |
| LUX / FRA / LEJ / LGG | 2025-03 / 2025-02 / 2025-07 / 2025-07 | 8/20 / 4/21 / 4/16 / 4/16 | 6.8 / 4.2 / 0.2 / 1.2 | 0 / 0.8 / 6.0 / 2.5 |
| BKK (VTBS) | 2024-02 | 23/33 | 9.2 | 9.8 |
| ICN (RKSI) | 2025-08 | 10/15 | 0.5 | 0.5 |
| TPE / NRT / SIN | never | 0 | 0 | 0 |

**Decision.** (1) Mainland China origins are not measurable from free data at any point in
2024–2026: no ground rolls are seen. The zero-departures risk is a coverage gap, not a
pipeline bug, and Tier 1 counts for these origins rest on route-DB / far-airborne inference.
(2) HKG ground coverage starts in February 2026, after both de minimis events, so free data
cannot give an HKG weight series for the event study. (3) ANC is usable from mid-2024 at about 90–100
takeoffs/day and covers both events, so it stays the primary measurement. (4) Among controls,
AMS, LAX, JFK and ATL are stable through the event window. The FedEx/UPS hubs (MEM, SDF, CVG) and
LUX/FRA/LEJ/LGG are patchy. #8 covers the hub rejects. (5) For #1: ADS-B Exchange history only
pays off if it gives ground coverage at HKG (and ideally PVG/CAN/SZX) for 2025. Check its
free sample for those airports in a 2025 month before buying.

**Update 2026-11-30: ADS-B Exchange free-sample check (issue #1).** ADSBx publishes free traces
for the 1st of each month (samples.adsbexchange.com). For 2025-05-01 and 2025-08-01 we took
every target-type hex in its `operations-ax-v2` file at our airports (~600 aircraft/day) and ran
their `trace_full` files through the same ingest → identify → takeoffs → audit pipeline and
thresholds. Usable takeoffs/day (departures seen / seen on the ground / usable):

| Airport | adsb.lol 05-01 | ADSBx 05-01 | adsb.lol 08-01 | ADSBx 08-01 |
|---|---|---|---|---|
| **HKG (VHHH)** | 79 / 0 / **0** | 92 / 87 / **46** | 60 / 0 / **0** | 95 / 91 / **60** |
| ANC (PANC) | 137 / 113 / 98 | 131 / 115 / 97 | 131 / 109 / 89 | 119 / 109 / 84 |
| PVG / CAN / SZX | 0 usable | 0 usable | 0 usable | 0 usable |
| SDF (KSDF) | 132 / 0 / 0 | 132 / 127 / 33 | – | – |
| CVG (KCVG) | 47 / 3 / 0 | 46 / 44 / 26 | – | – |
| MEM (KMEM) | 135 / 114 / 2 | 134 / 128 / 2 | – | – |

**Decision.** (1) ADSBx history makes HKG measurable around both de minimis events; ANC agrees
between sources, so the comparison is fair. (2) It does not help mainland China. Scope any ADSBx
request to HKG 2024–2025, with SDF/CVG as optional extras. (3) SDF/CVG gaps are adsb.lol
coverage. MEM is seen on the ground by both sources but almost every takeoff is rejected
(mostly `few_roll_points`), so MEM is our reject rules (#8), not coverage.

**Update 2026-11-30: untracked North American hubs.** Matching ANC freighter departures on the
two ADSBx days to a North American landing within 10 h (106 of 216 matched; the rest land after
the UTC day ends) put ~83% at tracked airports (ORD 41%, JFK 13%, MIA/DFW/MEM/SDF ~6% each).
SEA and IND took ~3% each, YYZ/OAK/EWR/RFD ~2% each, GDL/YHM/HSV/GSP ~1%. **Decision:** add
KIND, KSEA, KOAK, KEWR and KRFD to `airports.us_dest`; they are picked up by the next full ingest
(#2). YYZ/YHM are left out unless a CANADA lane is wanted.

### F2. readsb `on_ground` cannot be used to detect liftoff
The transponder switches from surface to airborne messages at ~90 kt (median `gs_switch` 89–96 kt
for every type) on a speed rule, while the real liftoff is ~150–170 kt. Taking that switch as
liftoff gave V_LOF ≈ 90 kt and 450 m rolls. Liftoff is now found by fitting a hinge to vertical
rate after the switch (`takeoff/segment.py`). That gives physically sensible values (median TAS at
liftoff: 777F 168 kt, 747-8F 165, 747-400F 156, 767F 157, MD-11F 170; observed roll from 30 kt
1.4–2.0 km). Barometric rate lag biases t_lof slightly late, by about the same amount within a
type, so it mostly cancels in the within-type index. The time to the switch is still useful as
the start of the roll.

### F3. Sample interval at well-covered airports is ~1–2 s, not 5 s
At ANC/JFK/HKG(2026) the median roll interval is 1.0–2.0 s. Per-flight ρV² band from liftoff
timing alone is ~±2.5%. Within-type IQR of ρV² is ~±10%, so the signal-to-noise per flight is usable.

### F4. Callsign route database fills unseen origins
About half of ANC-bound freighter legs are first picked up at cruise west of Alaska, so their
Asian origin is never seen. vradarserver/standing-data routes (e.g. `GTI8904 ZSPD-PANC-KORD`)
fill these, **only when the route contains the endpoint we did observe** (the snapshot has stale
entries, e.g. `CAO1005 ZSPD-EBLG-LEMD` seen flying to ANC). ~230–245 legs/day are filled
this way (`origin_how = route_db`). Caveat: the DB is a current snapshot. TODO: pin historical
versions from the repo's git history for 2024–25 legs.

## Decisions / deviations

* **D1 Stream, don't store, tarballs.** The full archive is ~3 TB (~3–4 GB/day). `ingest` streams
  GitHub release parts straight into `tarfile` and records per-part sha256 + byte counts in each
  day's `manifest.json`. "Never re-download" holds for the filtered output: a day with a manifest
  is skipped. Re-filtering with a wider capture means re-streaming.
* **D2 Capture by type, not all aircraft near airports.** Spec §4.1 keeps any aircraft near a
  target airport below 10k ft. We keep only target types (B744/B748/B77L/B77F/B763/A332/A333/MD11)
  near target airports, plus the whitelist. All points < 10k ft are kept; above that, 1 per 60 s.
  ~1.2–1.4k aircraft and 20–30 MB per day. Freighter status is decided later, so we can re-identify
  without re-downloading.
* **D3 Liftoff = vertical-rate hinge** (see F2). `on_ground` only bounds the roll start.
* **D4 Freighter identification is layered** (`identify/aircraft.py`): curated CSV > model string
  regex > freighter-only type (MD11) or B77L-unless-passenger-operator > all-cargo operator by
  dominant callsign prefix. adsb.lol's `desc` doesn't separate 777F from 777-200LR, and the
  OpenSky DB is incomplete (e.g. ~13 Atlas 747s). Mixed-operator 747/777 airframes go to
  `data/ref/review/freighter_review.csv` for a human.
* **D5 Airports for endpoint assignment = scheduled-service large/medium airports** (plus targets).
  Otherwise military fields next to hubs (VHSK by HKG) capture approaches.
* **D6 Lanes use through-origin/destination** across tech stops at ANC (≤ 6 h turn), so
  PVG→ANC→ORD counts once as CN_HK→US in Tier 1. Tier 2 measures each departure: an ANC
  departure's lane is its *through-origin* region → destination region.
* **D7 Local hour is solar (lon/15)**, not civil time zone. Good enough for a time-of-day control.
* **D8 Event dates verified**: EO 14256 ended de minimis for China/HK effective 2 May 2025;
  EO 14324 suspended it globally effective 29 Aug 2025.

## Next steps
1. Finish the coverage-sampling ingest and plot usable-departures-per-airport by month (Chart 1).
2. Fix `few_roll_points` rejects at KCVG/KSDF/KMEM (ground samples sparse → maybe use
   airborne-mode samples as the roll).
3. Ferry/positioning sanity test (spec §4.5).
4. T-100 ingest (`ingest/t100.py`); coverage-rate check vs BTS departures.
5. Wire the event study into the CLI; full-window ingest once the human decisions below are made.
