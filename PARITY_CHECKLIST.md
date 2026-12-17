# Sohag FC Database — Feature Parity Checklist

Baseline: live commit `a9a4af7`, 17 Dec 2026. Every redesign phase must pass
all items before pushing. Verify on mobile viewport (~390px) and desktop.
Data baseline: 2,371 players (CAM/CB/CDM/CM/GK/LB/LW/RB/RW 240 each, ST 172,
RM 21, LM 18), META 437, INFO 90, shard costs 158, F2P tags 189, exact
sub-stats 1,169. See `data/INTEGRITY_REPORT.md`.

## 1. Player Database
- [ ] Players section loads, count text shows 2,371 found, cards render with OVR/pos/name/6 stats/tags
- [ ] "Show more" pagination reveals further cards; tier colours (legend/elite/gold/silver) intact
- [ ] Verify: open site, compare count + first cards (Bale RW 124 first) with baseline

## 2. Player Search and Advanced Filters
- [ ] Hero + players search with live suggestions, accent-insensitive (e.g. "mbappe"), tap opens detail, keyboard nav works
- [ ] Filters: position, F2P toggle, min OVR, min PAC, shard budget, nation, program, min skill moves, min weak foot; clear-advanced resets
- [ ] Sorts incl. F2P Value; count updates with filters
- [ ] Verify: search "Bale", filter LW + F2P on, set min OVR 123 — results non-empty and sensible

## 3. Top 10 Players
- [ ] Top 10 tabs per position + F2P; rows show avatar/name/pos/OVR/PAC/SHO/DRI; tap opens detail
- [ ] Verify: LW tab top entries match baseline (Ribéry/Ronaldinho/Rivaldo/Nedvěd 124 tier)

## 4. Player Comparison
- [ ] Pick two players, compare main + detailed stats, winner highlighting; skill boosts reflected
- [ ] Verify: compare Bale vs Bergkamp; numbers match their detail pages

## 5. Squad Builder
- [ ] 7 formations (4-3-3, 4-2-1-3, 4-2-3-1, 4-1-2-1-2, 3-5-2, 5-3-2, 4-4-2), switching remaps players
- [ ] Picker: alt positions included, search, F2P toggle, sorts; drag-swap and tap-tap swap; remove player
- [ ] Presets Best Possible / Best F2P / Sohag Signature; Team OVR breakdown + badges 0–3; position-fit chips
- [ ] Best F2P XI duplicate-free, Team OVR 124, 580,450 shards (baseline)
- [ ] Poster download 1080×1350
- [ ] Verify: load Best F2P preset, check XI/OVR/shards; swap two slots; download poster

## 6. Rank 6 + Level 30 Simulator
- [ ] Detail: rank 0–6 (+1 OVR/rank), training 0–30 slider (stats estimate labelled), one-click ⚡ MAX = Rank 6 + Lv30, skill points unspent
- [ ] Skill tree: main skill Lv1 +10 / Lv2 +20, advanced +20 each, Rank 6 = main Lv2 + 4 advanced; recommended build + reset; green boosts live
- [ ] Global MAX toggle; reset to base; estimates stay labelled EST
- [ ] Verify: open Bale, MAX, spend points via recommended build, reset; GK card uses GK tree

## 7. Shard Exchanges
- [ ] Exchanges list by value/budget/position from 158 verified costs, dated note present
- [ ] Verify: section renders, top value entries plausible, tap-through to player works

## 8. Draft Database
- [ ] Drafts section: Winter Wonders Draft A + Shape Shifters pools, guarantees, odds-not-published note, WINTERWONDERFUL voucher note
- [ ] Verify: pools match current event data; card tap opens detail

## 9. Redeem Codes
- [ ] ELMINUTO116, WINTERWONDERFUL, SNOWBALLFIGHT (may-be-expired) with copy buttons; redeem.fcm.ea.com link
- [ ] Verify: copy button copies exact code

## 10. Live Events
- [ ] Events section current (Winter Wonders, Shape Shifters Week 2, TOTY voting), EA promo photos + credit
- [ ] Trending / Latest / F2P Value strips render
- [ ] Verify: dates/details match latest verified event state before each push

## 11. Squad Sharing
- [ ] Share link encodes formation + XI; opening it restores the same squad (legacy index links from baseline must still resolve)
- [ ] Named squads save/load in localStorage
- [ ] Verify: build XI, copy link, open in fresh tab/private window, XI identical; save + reload named squad

## Cross-cutting
- [ ] No console errors; splash, sticky nav, footer/socials/giveaway intact
- [ ] Player count and per-position counts unchanged unless data update is the approved change
- [ ] Estimates labelled; no invented mechanics/prices; EA photo credit retained
- [ ] Mobile: no overlap/clipping in grid, modal, picker, pitch at ~390px

## Phase 2 verification — 17 Dec 2026 (local only, not pushed)
- Change: site fetches `data/players.json` + `data/meta.json` + `data/info.json`; embedded data remains instant fallback (offline / file:// / fetch failure / invalid data).
- Validation gate: exactly 2,371 players, unique stable IDs, legacy_index 0–2370 complete, required numeric fields; meta/info non-empty objects. Swap only if valid.
- Player shape preserved: numeric `id` = legacy_index for all existing index-based code; new `stable_id` string on every player (embedded fallback generates identical slugs — 0 mismatches vs JSON).
- Share links: new encoder writes `v2|formation|stable_id.-.…`; decoder accepts v2 and legacy `formation|base36index.…`. Old localStorage saves (`{name,formation,data}`) load through same decoder. Badges were never encoded (unchanged).
- Tests (node): all 6 inline scripts pass `node --check`; count/unique/legacy completeness pass; samples Bale RW 124 (det 28), Kahn GK 124 (det 33), duplicate Modrić CM 119 (stable_id suffixed) map correctly; v2 roundtrip + legacy decode + old-save decode pass with actual extracted enc/dec code.
- Local server: `/`, `data/players.json`, `data/meta.json`, `data/info.json` all HTTP 200.
- Limitation: no headless browser/jsdom available locally — DOM re-render after JSON swap not browser-verified; verify console `[Sohag FC Database] data source: data/*.json (2371 players)` and visual parity after push.
- Size: index.html 944,792 → 952,270 bytes (+7,478). No CSS/layout/visual changes.

## Phase 3 verification — 17 Dec 2026 (local only, not pushed)
- Change: CSS design system only. `:root` tokens (navy/surface/gold/blue/live/text/border, radii, shadows, spacing, font sizes, `--tap:40px`) with DESIGN SYSTEM comment block; most-repeated hard-coded colours/radii in the stylesheet refactored to `var(--…)` (181 var uses; e.g. `--gold` ×34 sites, radius-pill ×20). No data, section order, URLs or feature behaviour changed.
- Components: buttons/inputs/selects/nav/tabs/chips/maxchip share radius + 40px minimum tap target; gold `:focus-visible` ring; input focus ring; hover/active states; skill +/- and modal close enlarged to 40/44px.
- Mobile (≤640px): sticky nav single-row horizontal scroll (no wrap covering content); filter controls wrap with flexible widths; pitch slots `min(68px,19vw)` (62px ≤400px), pitch height 600/580px; `.pitch`/`.slot` `touch-action:pan-y` so vertical page scroll is not blocked (tap-tap swap unaffected; vertical drag-swap may now scroll instead — verify on device); modal sheet full-width with safe padding; tables scroll horizontally; grid min column capped at 100%.
- Small text raised: `.src-chip` 8.5px→10px, `.smeta`/`.fit-chip` 9px→10px.
- Accessibility: aria-labels added to back-to-top, badge +/-, all 4 MAX-chip templates; modal close label clarified; existing aria-labels (10), photo alt text (15), and `prefers-reduced-motion` rules (3 blocks) verified present. Total aria-labels now 17.
- Proof of no logic change: all 6 inline scripts identical to pre-Phase-3 backup after stripping the aria-label additions; HTML outside style/script likewise identical.
- Tests: `node --check` passes all 6 inline scripts; CSS braces balanced (503/503); 8 sections present; all protected-feature element IDs present; local server `/`, `data/players.json`, `data/meta.json`, `data/info.json` all HTTP 200; players.json still 2,371.
- Size: index.html 952,270 → 957,430 bytes (+5,160). Backup: `sohag-fc-database-backups/2026-12-17-phase3-pre/` (sha256 734e4a47…6385); new sha256 c391ad59…83a4.
- Limitation: no headless browser available locally — visual/mobile rendering not browser-verified; spot-check pitch, nav scroll, modal and filters at ~390px after push.

## Phase 4A verification (17 Dec 2026)
- Per-slot independent rank 0–6 / training 0–30 / skill allocation stored on each squad slot; global MAX is display-only precedence and never overwrites stored values.
- Customization panel on filled-slot tap: base→upgraded OVR, rank selector, training slider/steppers, skill points (= rank, main LVL2 before advanced), six attributes live (training EST + skill boosts), recommended/max/reset, replace/swap/remove/detail preserved.
- Team OVR: existing model ceil(avg effective base) + ceil(avg per-slot rank) + badges 0–3; alt −2 removed at slot Rank 6, OOP −4 EST unchanged; incomplete XI labelled "Projected Team OVR (incomplete n/11)" in header, panel and poster.
- Undo/redo: snapshot history (cap 50) for placement/replacement/removal/swap/formation/clear/presets/auto-fill/badges/rank/train/skill; buttons + Ctrl/Cmd+Z, Ctrl+Shift+Z / Ctrl+Y (ignored in inputs).
- Persistence: saves/share links now v3 `v3|formation|badges|stable_id~rank.train.skills,...`; decoder accepts legacy index, v2 stable-ID, and v3; old saves load with rank0/train0/no-skill defaults.
- Tests: node logic tests on extracted functions (independence, OVR math full 123 / partial projected 123 at 8/11, undo/redo, v3+legacy+v2 roundtrip, skill cap), all 6 inline scripts `node --check`, local server 200 for `/` + data JSON. No headless browser — mobile panel rendering not visually verified.

## Phase 5 verification — 17 Dec 2026 (local only, not pushed)
- Dedicated player profiles at `#/player/<stable_id>` (e.g. `#/player/bale-rw-124`) for all 2,371 cards; hash routing only, no generated HTML files, no framework, no data duplication.
- Router: direct load/refresh, back/forward via hashchange, legacy numeric `#/player/<index>` replaceState-redirects to stable ID, unknown/malformed ID → branded Player Not Found with live search suggestions + top players; `#squad=` links and section anchors preserved (router priority tested); leaving profile restores previous section, search, filters, F2P toggle, shown count and scroll.
- Profile: large card header (EA photo or initials avatar), name/OVR/position, nation/club/program when META exists; six main attributes + radar; grouped detailed sub-stats exact vs EST labelled; info (skill moves, weak foot, work rates, height/weight, playstyles, alt positions, F2P/shard) only from verified META/INFO, honest "not yet verified" otherwise — nothing invented.
- Simulator: rank 0–6, training 0–30, skill allocation, recommended/reset/one-click MAX, live updates; reuses modal RANKST/SP state and skillPanel markup (profile wrappers re-render profile instead of opening modal); independent from Phase 4A squad-slot customization (tested both directions).
- Discovery: related cards (same name), similar players, top alternatives by position — every card links to its profile.
- Integration: Add to Squad (first empty exact → alt → any slot; full squad alerts; undoable via Phase 4A history; default rank/training), Compare prefill, Favourites in localStorage `sg360_favs` with toggle + My Favourites strip on Players, Copy profile URL, Web Share API with clipboard fallback.
- Profile links added: player grid/compare/draft cards, Top 10 rows, Trending/Latest/F2P strips, exchanges rows, modal detail ("Open full profile"), modal similar players, squad customization panel ("Full profile"); existing card-tap modal behaviour unchanged.
- SEO/sharing: dynamic document.title + meta description per profile, restored on exit; site-wide OG tags preserved. `logo.jpg` still not in repo — binary cannot be pushed via current workflow; manual GitHub web upload remains the fix (not attempted).
- Data swap: JSON loader refresh now calls `__profileRefresh()` — open profile and favourites re-render with fresh player objects.
- Tests: node logic tests on extracted actual functions — 2,371/2,371 stable IDs resolve, 216 duplicate groups distinct, router cases (player/legacy numeric/squad/home/anchor/invalid/empty), profile URL construction, favourites roundtrip + corrupt-storage fallback, Add-to-Squad slot selection (exact/alt/any/full), simulator independence, legacy/v2/v3 decoders present — ALL PASS. All 7 inline scripts `node --check` OK; local server 200 for `/`, `data/players.json`, `meta.json`, `info.json`; 9 sections (8 + profile), protected IDs present.
- Size: index.html 967,979 → 991,078 bytes (+23,099). Backup: `sohag-fc-database-backups/2026-12-17-phase5-pre/` (sha256 077233ce…017b1); new sha256 bd4748a8…83ebfdc.
- Limitations: no headless browser locally — profile rendering/mobile layout logic-tested only, spot-check ≤640px after push; hash routes are not individually indexable and social crawlers see site-wide OG only (accepted Phase 5 trade-off).

## Phase 6 Stage A verification — 17 Dec 2026 (local only, not pushed)
- Core multi-player comparison only: compare up to 4 players (2 slots initially, add to max 4, remove slot down to 2, clear per slot). No radar overlay, no SOHAG PLAYER BATTLE, no compare/battle share routes (Stages B/C/D not started).
- Stable-ID selection: per-slot picker reuses suggestMatches; suggestions show name, position, OVR and stable_id so duplicate-name cards are individually selectable; typed legacy "Name OVR Pos" resolves only when unambiguous, otherwise an ambiguous message asks to pick the exact card.
- Independent customization per entry {stable_id,rank 0–6,train 0–30,skills[6]}: rank selector, training slider/steppers, skill allocation (points = rank, main LVL2 before advanced, recommended), reset + MAX per player, MAX all / Reset all. Compare state never touches squad slots or profile/modal RANKST/SP; global MAX does not override compare entries. Entry points sendCompare/pfCompare prefill first empty slot (adds a slot if under 4, replaces slot 1 only when full; already-present player is not duplicated).
- Calculations reused, no new formulas: upgraded OVR = base + rank; attributes = detail training factor ×(1+0.2·Lv/30) EST + skillBoostsAlloc boosts, capped 199.
- Six-category table (OVR + PAC/SHO/PAS/DRI/DEF/PHY, GK labels DIV/HAN/KIC/REF/SPD/POS when all GK) and grouped detailed sub-attribute tables with group averages; automatic winners with honest ties (🤝), delta vs best, bars. EXACT/EST badges per player; winners marked PROVISIONAL when exact and EST sub-stats are mixed (and six-category winners provisional while training estimate is applied). GK vs outfield shows both label sets with an incompatibility note and declares NO winners.
- Profile links per compared player (#/player/<stable_id>) in slot cards and table headers. Responsive: slot grid 4/2/1 columns, tables horizontal-scroll with sticky first column, tap targets ≥44px, navy/gold tokens.
- Data swap: JSON loader refresh now also calls __compareRefresh() — entries re-resolve by stable_id against fresh player objects, customization preserved.
- Tests: node logic tests on extracted pure helpers (33 pass, 0 fail) — 2/3/4 slots + add/remove limits, duplicate ambiguous vs stable-ID distinct, independence of rank/train/skills, skill lock/cap/trim rules, reset/MAX, winner/tie math, provisional exact/EST, GK-GK vs GK-outfield, OVR/main calc values, profile-link pattern, no squad/profile state refs, profile router + legacy/v2/v3 decoders present, no battle/compare routes. All 7 inline scripts `node --check` OK; CSS braces balanced 593/593; local server 200 for `/`, `data/players.json`, `meta.json`, `info.json`; 9 sections and protected IDs present (cmpA/cmpB rendered on first two slots, cmpGo/cmpOut/names preserved); players still 2,371.
- Size: index.html 991,078 → 1,010,385 bytes (+19,307). Backup: `sohag-fc-database-backups/2026-12-17-phase6a-pre/` (sha256 bd4748a8…83ebfdc); new sha256 686ac3eb…6b600.
- Limitations: no headless browser locally — compare rendering/mobile layout logic-tested only; spot-check picker suggestions, slot grid and sticky tables at ~390px after push. Replacing a player in a slot resets that entry's customization. Skill panel open state preserved across re-renders; training slider commits on release (onchange).

## Global Stats Display verification — 17 Dec 2026 (local only, not pushed)
- Separate documented change. Central helper `finalStat(base,train,boost)` / `finalStatValue` / `statBarPct` (STAT_SCALE 260): trained = round(base × (1+0.2·train/30)) existing EST factor, final = trained + boost, NO 199 cap anywhere (base 199 + boost 20 = 219). Base/training/boost remain separate internally; database values unchanged; Team OVR formula untouched; no tap-for-breakdown (deferred).
- Primary display is final value only: all `value +boost` split suffixes removed from detail modal + profile (main + sub-attributes); squad customization panel no longer shows base/+diff line. Compare (`cmpMainValue`) and squad (`slotMain`, team averages) already combined, now uncapped via the same helper; comparison winners use the same displayed finals.
- Skill boosts included ONLY where an actual allocation exists: modal/profile simulator, compare entries, squad slots. Database cards, Top 10, Trending/Latest/F2P strips, favourites, similar/discovery: base attributes without MAX, trained-only (boost=0 via `M()`) with global MAX — no invented recommended allocations; MAX toggle meaning preserved and now also re-renders strips/favourites/profile.
- Radar: dynamic scale min(260, max(190, values)) so >199 finals render without overflow and base polygon stays comparable. Bars (card/gbar/compare/team) use statBarPct (value/2.6, clamped 100%). Count-up animates to final value. GK DIV/HAN/KIC/REF/SPD/POS use the same helper. Exact vs EST and PROVISIONAL labels preserved.
- Before/after: van Basten Volley 167, Lv30 + Poacher Lv2 (+20): before `199 +20`, after `220`. Bale Acceleration 163 Lv30 + Inverted Winger Lv2: before `199 +20`, after `216`. Bale PAC 164: MAX off 164, MAX on trained-only 197.
- Tests: node logic tests on extracted helper — 42 pass, 0 fail (219 case, training+boost, train steps/clamp, MAX on/off, GK, bar/radar >199, all component paths call helper, modal+profile identical calls, no +boost templates, no 199 caps, EST labels, protected sections/IDs, profile+squad routes, independence, real Bale data). All 7 inline scripts `node --check` OK; local server 200 for `/`, `data/players.json`, `meta.json`, `info.json`.
- Size: index.html 1,010,385 → 1,011,101 bytes (+716). Backup: `sohag-fc-database-backups/2026-12-17-global-stats-pre/` (sha256 686ac3eb…6b600).
- Limitations: no headless browser locally — >199 bar/radar rendering and mobile layout logic-tested only; spot-check a maxed player modal/profile/compare/squad at ~390px after push. Trained values themselves are now uncapped too (e.g. base 167 Lv30 = 200 before boost), per the no-cap decision.

## Phase 6 Stage B1 verification — 17 Dec 2026 (local only, not pushed)
- Scope B1 only: skill-allocation visibility fix + multi-player radar + position compatibility. No SOHAG PLAYER ADVISOR/B2, no Battle/C, no compare/battle share routes/D.
- Skill visibility: collapsed `<details>` summary replaced by prominent full-width gold-outlined button (min-height 56px) with chevron (rotates when open), `aria-expanded`/`aria-controls`; hint text: Rank 0 "Raise Rank to earn skill points", unspent points "Tap to allocate • N unspent", all spent "All points allocated • Tap to adjust", open "Tap to collapse". Auto-expands only when rank increases and unspent points become available (rank selector, MAX, MAX all); manual collapse tracked per slot (`cmpManualClosedSkills`) and respected on later rank increases; per-slot open/closed preserved across re-renders; player change/clear/prefill resets that slot's UI state, add/remove slot clears compare UI state. Allocations remain independent per entry; existing skill calculations/limits unchanged.
- Multi-player radar: 2–4 players overlaid with token colours gold/blue/live-red/green, legend chips toggle hide/show per player (`aria-pressed`) plus Show all; values via centralized `finalStat()` through existing `cmpMainVals`, dynamic scale floor 190 cap 260 so >199 finals render without overflow; GK labels DIV/HAN/KIC/REF/SPD/POS when all GK; GK-vs-outfield shown as two separate radar panels (Goalkeepers / Outfield players) with explicit not-like-for-like notice, never overlaid. Radar re-renders with every customization change via `renderCompare()`.
- Position compatibility: target-position selector (GK/LB/CB/RB/LWB/RWB/CDM/CM/LM/RM/CAM/LW/RW/CF/ST, defaults to first compared player's position); per-player natural/alt/out-of-position using existing fit rules mirrored in `cmpPositionFit` (alt −2 EST, OOP −4 EST, GK mismatch −4, Rank 6 removes alt penalty), effective OVR = base + rank − penalty with EST labelling. No chemistry or extra bonuses.
- State independence: compare UI state only (`cmpOpenSkills`/`cmpManualClosedSkills`/`cmpRadarHidden`/`cmpTargetPos`); squad customization, profile simulator, database values, share-link decoders and Team OVR untouched (diff confined to compare CSS/JS).
- Tests: node logic tests on extracted helpers 40 pass / 0 fail (skill hints, auto-expand/manual-collapse state machine, 4-player independence, radar scale/points/visibility/colors, 219/220 finals, position-fit equivalence vs squad `posFit` incl. Rank 6 alt and GK mismatch, Stage A slot limits/ties/mixed-GK regression); extracted DOM-template tests 16 pass / 0 fail (rank-0 header, auto-expand, manual collapse respected, outfield/GK/mixed-separate/4-player radar HTML, legend hide/show-all, position cards alt/natural/Rank-6/OOP); all 7 inline scripts `node --check` OK; CSS braces balanced; local server 200 for `/`, `data/players.json`, `meta.json`, `info.json`; protected IDs/sections and profile/squad routes present; no Advisor/Battle/compare-share routes.
- Size: index.html 1,011,101 → 1,022,247 bytes (+11,146). Backup: `sohag-fc-database-backups/2026-12-17-phase6b1-pre/` (sha256 c55e927b…ec1c83); new sha256 582612a2…a774860.
- Limitations: no headless browser/screenshot tool available locally — radar/skill-button rendering and mobile layout logic-tested only; spot-check skill button discoverability, radar legend toggles and position panel at ~390px after push. Legend tap toggles hide/show (no separate long-press isolate gesture; hiding others achieves isolation).

## Compare Mobile Stage M1 verification — 17 Dec 2026 (local only, not pushed)
- Scope M1 only: compact horizontal player selector on mobile (≤760px). No M2/results-tab layout, no Advisor/B2, no Battle/C, no sharing routes/D; comparison results markup/layout untouched.
- Mobile selector: `.cmp6-slots` becomes horizontal scroll-snap row (mandatory, snap-stop always), each slot card `flex:0 0 86%` so the next card peeks; hidden scrollbar, `overscroll-behavior-x:contain`, `touch-action:pan-x pan-y` so vertical page scroll is not blocked; training slider `touch-action:pan-y` so horizontal drag adjusts training instead of swiping cards; `#sec-compare{overflow-x:clip}` prevents page-level horizontal overflow.
- Indicators: dot navigation (tap to go to player, gold pill for active) + counter "Player X of N" / "Add player"; final Add Player snap card shown when entries < 4 (hidden on desktop, as is the nav), tapping it adds a slot and moves to it.
- Scroll preservation: `cmpActiveSlot` state; `renderCompare()` restores scroll instantly (behavior auto) to the active card, smooth scrolling only for dot navigation; scroll listener updates active slot/dots without re-render; active slot clamped on add/remove, set on choose/prefill/add; deferred restore when compare section is hidden during render (e.g. profile prefill).
- All controls preserved per card: stable-ID picker (suggestions now in-flow on mobile, `position:static`, so never clipped by the scroller), Rank 0–6, Training slider/steppers, B1 gold skill button with auto-expand/manual-collapse per slot, MAX/Reset/Clear/Remove/Profile. Independent rank/training/skills unchanged; no formula, data, profile, squad, route or decoder changes.
- Desktop preservation: all new layout CSS inside `@media(max-width:760px)`; only desktop-visible additions are two `display:none` rules (nav/add-card); JS scroll logic guarded by mobile matchMedia.
- Tests: node logic tests on extracted pure helpers 28 pass / 0 fail (total cards/add-card visibility, active-slot clamp, active-from-scroll incl. max-scroll last card, restore target clamped, 360/390/430 step sanity, 4-player independence, skill hint/auto-expand/manual-collapse regression, add/remove limits, ties, mixed-GK); all 7 inline scripts `node --check` OK; CSS braces balanced; local server 200 for `/`, `data/players.json`, `meta.json`, `info.json`; protected IDs/sections present; diff vs backup confined to compare CSS/markup/JS (137 lines).
- Size: index.html 1,022,247 → 1,027,934 bytes (+5,687). Backup: `sohag-fc-database-backups/2026-12-17-compare-mobile-m1-pre/` (sha256 582612a2…a774860); new sha256 744f66e2…a4586085.
- Limitations: no headless browser locally — swipe/snap/slider gesture behaviour and 360/390/430 overflow verified by CSS logic, not rendering; on-device spot-check required after push (card swipe vs vertical scroll vs training slider, suggestion list, dots/counter, add-card).

## Compare Mobile M1 Typography Polish (17 Dec 2026, local, not yet pushed)
- Scope: balanced typography/spacing reductions ONLY inside existing `@media(max-width:760px)`, scoped to `#sec-compare`/`.cmp6-*`. Pure CSS additions (58 lines); removing the block restores the pre-change file byte-for-byte, proving desktop typography/layout unchanged. No JS, calculation, data, card-width (86%), swipe, control or functionality changes. No M2.
- Before → after (mobile): section h2 28→25px; section note 14→12.5px; top control buttons 14→13px (padding 9/12→8/11, min-height 44px kept); slot padding 14→12px, line-height 1.35; slot head min-height 58→50px, gap 10→8px, avatar 58→50px (font 22→19px); player name 19→17px (lh 1.15→1.12); OVR 30→26px, OVR small 11→10.5px; position badge 13→11.5px (padding 3/11→2/8); EXACT/EST badge 11→10.5px (padding 2/9→2/7); slot note/meta 14→12px (lh 1.35); picker margin 10→8px, input padding 12→10px (font stays 16px to avoid iOS focus zoom, min-height 44px); suggestion button ~16→14px (min-height 48→44px, padding 8/10→7/9), suggestion stable-id 11→10.5px; message 13→12px.
- Rank/Training/Skills: Rank label ~16→14px, rank note 14→12px, rank buttons 17→15px (padding 10/0→8/0, min-height 44px, gap 6→5px); Training label ~16→14px, training level 22→18px (min-width 74→58px), stepper buttons 15px/min 44px, EST note 14→12px; skill toggle min-height 56→52px (padding 12/14→10/12), skill title 16→14.5px, hint 13px (12px ≤640px)→12px, chevron 34→30px (font 22→19px); skill body padding 10→8px, skill card padding 13→10px, skill name 15→13.5px, skill attrs 11.5→11px (lh 1.5→1.4), pips 18→15px.
- Actions/nav/add-card: action buttons/links 14→13px (padding 10/13→8/10, min-height 44px, gap 8→6px); counter 13→12px; add-card ~16→15px, plus 44→38px, small ~14→12px.
- Results typography (mobile only, layout unchanged): panel padding 14→11px, panel h3 20→17px; radar labels 13→12px; legend buttons 14→13px (padding 9/13→7/10, min-height 44px); position label ~16→14px (select font stays 16px, padding 12→10px, min-height 44px), position card name ~16→14.5px, effective OVR 28→24px, card padding 12→10px; table cells ~16→13.5px (padding 10/8→8/7), stat value 19→17px, delta 11→10.5px.
- Readability floors: body-ish text ≥12px, metadata/badges ≥10.5px; all interactive buttons keep min-height 44px (skill toggle 52px).
- Tests: diff audit (block inside max-width:760 query, all selectors compare-scoped, scripts byte-identical, 86% card width unchanged, min font 10.5px, touch-target rules present, input/select font untouched); 360/390/430px card/peek width logic sanity; protected section IDs present; CSS braces balanced 698/698; all 7 inline scripts `node --check` OK; local server 200 for `/`, `data/players.json`, `meta.json`, `info.json`.
- Size: index.html 1,027,934 → 1,031,068 bytes (+3,134). Backup: `sohag-fc-database-backups/2026-12-17-compare-mobile-m1-typography-pre/` (sha256 744f66e2…a4586085); new sha256 011e1e3a…715fe6.
- Limitations: no headless browser locally — visual density at 360/390/430px verified by CSS values/logic, not rendering; on-device spot-check required after push.

## Compare Mobile M2 Horizontal Results Navigation (17 Dec 2026, local, not yet pushed)
- Scope: mobile (≤760px) comparison results become four swipeable tab panels immediately below the M1 selector: Overview (radar + legend + compact position-compatibility summary), Attributes (six categories PAC/SHO/PAS/DRI/DEF/PHY with winners), Sub-attributes (grouped tables, EXACT/EST/PROVISIONAL preserved), Position (full compatibility panel + target selector). No SOHAG PLAYER ADVISOR tab, no Stage C/Battle, no new scoring formulas.
- Architecture: `cmpTablesHtml` reuses existing `cmpRadarHtml`/`cmpPositionHtml`/table builders unchanged; parts are wrapped in `.cmp6-result-panel` sections. DOM order stays position → overview(radar) → attributes → sub, so desktop keeps the exact vertical layout (tab bar and summary `display:none`, panels `display:block`); mobile CSS flex `order` presents Overview/Attributes/Sub-attributes/Position in a scroll-snap row (100% panels, snap-stop always, contained overscroll, hidden scrollbar). Warning notes (mixed GK / PROVISIONAL) sit in a strip below the tab bar, visible on every tab.
- Position summary is compact and derived only from existing `cmpPositionFit` (name, pos badge, target, fit label, effective OVR) with a "Full position analysis →" button jumping to the Position tab; the full panel and target selector remain the single source in the Position tab. Summary hidden on desktop.
- Interaction/state: `cmpActiveTab` preserved across `renderCompare()` re-renders; `cmpRestoreTabScroll()` restores horizontal scroll instantly (`behavior:'auto'`) after every re-render (Rank/Training/Skills/MAX/target-position changes do not reset the tab), tap navigation smooth-scrolls, swipe updates the gold active tab + dots via scroll listener without re-rendering. Container height syncs to the active panel (`cmpSyncPanelHeight`, 0.25s transition, re-sync on scroll settle and window resize) so shorter panels do not leave tall blank space. Deferred restore when the compare section is hidden during render, mirroring M1.
- Pure helpers (in CMP6-PURE block): `CMP_RESULT_TABS`, `cmpClampTab`, `cmpTabFromScroll`, `cmpScrollLeftForTab`, `cmpTabIndex`. UI: `cmpTabsHtml`, `cmpUpdateTabs`, `cmpPanelStep`, `cmpSyncPanelHeight`, `cmpGoToTab`, `cmpRestoreTabScroll`, `cmpBindResize`, `cmpPositionSummaryHtml`; hooks `window.__compareMobileM2`.
- Preservation: M1 selector (86% cards, dots/counter, Add card, scroll restore) and M1 typography untouched; independent `cmpEntries`, rank/training/skill limits, `finalStat()`/Global Stats, radar legend toggles, position calculations, GK-vs-outfield separate radars + no winners, EXACT/EST/PROVISIONAL, profile routes, Squad Builder, share-link decoders and `data/*.json` untouched. Tables keep internal horizontal scrolling.
- Tests: 142 node logic/source tests pass (tab clamp/from-scroll/scroll-target/round-trip at 360/390/430px, panel content mapping, CSS confinement to the 760px query, desktop hidden/block rules, M1 helper + typography regression, 2/3/4-player independence, skill auto-expand/manual-collapse, winners/ties, mixed-GK, provisional, position-fit values, radar toggle, protected IDs, braces balanced); 40 render-simulation tests pass (extracted `cmpTablesHtml` with stubs: 2/3/4 players panel contents/markers/active tab, GK-vs-outfield separate radars + no trophies, all-GK DIV/REF labels); all 7 inline scripts `node --check` OK; local server 200 for `/`, `data/players.json`, `meta.json`, `info.json`; diff vs backup confined to compare CSS/JS (196 diff lines).
- Size: index.html 1,031,068 → 1,039,716 bytes (+8,648). Backup: `sohag-fc-database-backups/2026-12-17-compare-mobile-m2-pre/` (sha256 011e1e3a…715fe6); new sha256 d9fc0f6d…f9428d.
- Limitations: no headless browser locally — swipe/snap/height-sync gestures and 360/390/430px overflow verified by CSS/logic and render simulation, not real rendering; horizontal gestures starting inside a detailed table scroll the table first (by design, internal table scroll preserved); on-device spot-check required after push (tab tap/swipe sync, tab preservation after rank/training/skill/MAX/target changes, legend toggles, panel height transitions).

## Homepage H1 Design System Foundation (17 Dec 2026, local, not yet pushed)
- Semantic design tokens added as aliases of the established Phase 3 palette (no colour changes): `--bg/--bg-secondary/--bg-raised`, `--surface/--surface-raised`, `--card-surface/--card-surface-2`, `--accent/--accent-strong/--accent-soft/--accent-deep`, `--accent-2/--accent-2-soft`, `--text-primary/--text-secondary/--text-muted`, `--border/--border-strong`, `--hover-border/--hover-text`, `--focus/--focus-ring`, `--success/--warning/--error`, `--font-body/--font-display` (system condensed fallbacks, no external fonts), type scale `--fs-display/--fs-h2/--fs-h3/--fs-card-title/--fs-player-name/--fs-ovr/--fs-label/--fs-button`, `--tap-min:44px`, `--lh-body/--lh-heading`. Token audit: 74 tokens defined, zero conflicting redefinitions (`--gold2`/`--gold-2` identical alias retained).
- Typography hierarchy: hero display title, uppercase condensed H2 (clamp 22–28px), H3 display treatment outside Compare, player card name 22px (20px ≤760px), compare name 19px preserved, OVR 40px, labels 12px, buttons 15px; tabular numbers for OVR/hero stats/bar rows/table cells.
- Section heading pattern applied to all 13 major headings: `.sec-head` > eyebrow label + H2 (`.sec-desc`/`.sec-action` classes defined for optional description/right action); decorative emoji removed from major H2s, functional control icons untouched. No sections reordered or moved.
- Cards/controls standardized via tokens: card border/radius/padding/shadow/hover, primary/ghost/small/nav/tab/chip buttons ≥44px targets, inputs/selects ≥44px and 16px font (iOS zoom guard), gold focus-visible ring.
- Preservation: scripts byte-identical to backup; all 175 `.cmp6` CSS rules unchanged (M1/M2 intact, incl. 86% selector, 25px mobile compare H2, tab/slot helpers); section order/IDs unchanged; `data/*.json` untouched; no H2/layout restructuring.
- Tests: CSS braces 766/766; all 7 inline scripts `node --check` OK; heading emoji/eyebrow checks pass; M1/M2 pure-helper regression 18/18 pass at 360/390/430px widths; local server 200 for `/`, `data/players.json`, `data/meta.json`, `data/info.json`. index.html 1,039,716 → 1,045,097 bytes (+5,381). Backup: `sohag-fc-database-backups/2026-12-17-homepage-h1-pre/` (sha256 d9fc0f6d…f9428d); new sha256 08eaa0fc…edac6.
- Limitations: no headless browser locally — visual rendering/overflow at 360/390/430px/tablet/desktop verified by CSS values, clamp maths and specificity audit, not rendering; condensed display font depends on locally installed Roboto Condensed/Arial Narrow with system fallback; on-device spot-check required after push.

## Homepage H2 Hero + Header (17 Dec 2026, local, not yet pushed)
- Compressed sharper hero using H1 tokens: eyebrow "Sohag Gaming 360 presents", smaller 72px logo in brand row, one-line value proposition, prominent search (existing `heroQ`/`heroGo` + suggestions preserved, placeholder count now derived from `P.length`), primary actions Compare Players / Build Your Squad (`data-hero-go`, click existing nav destinations), existing chips retained minus duplicate squad chip, old hard-coded statbar removed. Badge reworded "DATABASE UPDATED 17 DEC 2026" (no live implication).
- SOHAG PLAYER SPOTLIGHT: featured player looked up at runtime in `P` by stable_id `bale-rw-124` (Bale 124 RW, Winter Wonders; existing EA promo photo from `PHOTOS`, no duplicated player data, no carousel). Shows base OVR/position/name/nation/club/program, top-3 standout base attributes derived from record (PAC 164, SHO 156, DRI 156), Lv30 values via existing `finalStatValue(attr,30,0)` labelled EST (197/187/187), Rank 6 potential 130 OVR = base 124 + 6 (existing mechanics, skill points excluded), EXACT SUB-STATS badge from `p.det` (EST branch tested), View Full Profile → `#/player/bale-rw-124`. Desktop: copy/search/actions left, spotlight right. Mobile (≤760px): single column, search/actions before spotlight in DOM, compact 92px photo (80px ≤400px).
- DATABASE INTELLIGENCE: compact panel under hero grid; all counts computed at runtime from `P` (total 2,371; exact sub-stat profiles `p.det` truthy = 1,169; estimated = total − exact = 1,202), "Rank 6 + Lv30 simulation available", database updated 17 Dec 2026 from verified site metadata (hero badge/footer). No hard-coded counts; no live-update claim. Re-rendered after data/*.json swap via `window.__heroRefresh` hook in Phase 2 `refresh()`.
- Header/nav declutter: logo left, destinations in `.nav-links` (Players/Top 10/Compare/Squad Builder/Exchanges/Drafts/Codes/Events, decorative emoji removed, all `data-sec` preserved), MAX toggle preserved right. Mobile: logo + MAX row, destinations in horizontally scrollable row with right-edge fade indicator.
- Preservation: no section reorder/restructure, no quick-action cards/discovery tabs/quick-filter chips/bottom nav (H3/H5 not started), section order/IDs unchanged, all `.cmp6` compare CSS lines unchanged vs backup (M1/M2 intact), calculations/routes/squad/decoders/MAX/`finalStat()` untouched, `data/*.json` untouched. Diff vs backup: +179/−13 lines confined to hero/nav CSS+markup, hero script, one refresh-hook line.
- Tests: 47 logic/render tests pass (spotlight derivation/record/attrs/Rank 6/EXACT+EST branches/profile link, intelligence counts 2371/1169/1202, search suggestions intact, action anchors, nav destinations, section order, cmp6 unchanged, CSS braces 857 balanced, DOM priority order, 360/390/430 mobile rules); all 8 inline scripts `node --check` OK; local server 200 for `/`, `data/players.json`, `meta.json`, `info.json`. index.html 1,045,097 → 1,056,619 bytes (+11,522). Backup: `sohag-fc-database-backups/2026-12-17-homepage-h2-pre/` (sha256 08eaa0fc…edac6); new sha256 6d09b642…0fe3.
- Limitations: no headless browser locally — hero/spotlight/nav rendering and 360/390/430px overflow verified by CSS values, DOM order and render simulation, not real rendering; on-device spot-check required after push (hero first screen, spotlight compactness, nav scroll fade, MAX toggle).
