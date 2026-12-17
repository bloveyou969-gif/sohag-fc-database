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
