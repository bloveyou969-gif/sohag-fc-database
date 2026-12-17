#!/usr/bin/env python3
"""TOP META PLAYERS Stage 2 + Two-Category Stage A — offline deterministic rankings generator.

Reads data/players.json, data/meta.json, data/info.json and
data/methodology.json; writes data/meta-rankings.json (top 25 per
position per mode). No UI, no network, stdlib only.

Methodology v1.0 (approved 17 Dec 2026):
  CoreScore = sum(weight[position][mode][category] * categoryValue)
  MetaRating = clamp(50 + (CoreScore - 125) * 1.6, 0, 100)
Identical calculation for every card. EXACT/PROVISIONAL confidence and
verified characteristics are display context only and never affect
score or order. Ties: unrounded CoreScore -> OVR -> stable ID.
CF is architecture-only: no natural CF ranking is published until
natural CF cards exist.

Stage A categories: OPEN META (all eligible) and F2P META.
Acquisition C2: data/acquisition.json is the authoritative source for
restricted eligibility. F2P META = only records classified F2P
(189 legacy_flag records preserved); PREMIUM META = only records
classified PREMIUM, kept unpublished while zero verified PREMIUM
records exist. UNKNOWN/missing records never enter restricted
rankings. Acquisition is an eligibility filter only and never affects
rating or order. Existing top-level "rankings" (OPEN) and OPEN/F2P
category output kept value-identical for Stage 3/B UI compatibility.

No-churn: if data_hash, methodology_hash, acquisition_hash and
generator_version match the existing output, the file (including
generated_at) is left untouched unless --force. A generator or
acquisition change regenerates once.
"""
import argparse
import hashlib
import json
import statistics
import sys
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
CATS = ["pac", "sho", "pas", "dri", "def", "phy"]
GENERATOR_VERSION = "acquisitionC2-1"
CATEGORIES = ("OPEN", "F2P", "PREMIUM")
RESTRICTED_CATEGORIES = ("F2P", "PREMIUM")


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def acquisition_classification(records, player_id):
    """Authoritative restricted eligibility; missing record = UNKNOWN."""
    rec = records.get(player_id)
    if not rec:
        return "UNKNOWN"
    cls = rec.get("classification", "UNKNOWN")
    return cls if cls in ("F2P", "PREMIUM", "UNKNOWN") else "UNKNOWN"


def core_score(player, weights):
    return sum(player[c] * weights[c] for c in CATS)


def meta_rating(core, scale):
    raw = scale["anchor_rating"] + (core - scale["anchor_core"]) * scale["slope"]
    return max(scale["min"], min(scale["max"], raw))


def tier_label(rating, tiers):
    for t in tiers:
        if rating >= t["min"]:
            return t["label"]
    return tiers[-1]["label"]


def sort_key(entry):
    # Unrounded CoreScore desc, OVR desc (genuine ties only), stable ID asc.
    # Confidence is deliberately absent: EXACT gets no ranking advantage.
    return (-entry["_core_unrounded"], -entry["ovr"], entry["id"])


def context_for(player, meta, info):
    key = f"{player['name']}|{player['pos']}|{player['ovr']}"
    m = meta.get(key, {})
    i = info.get(key, {})
    ctx = {
        "skill_moves": i.get("sm", m.get("sm")),
        "weak_foot": i.get("wf", m.get("wf")),
        "preferred_foot": i.get("sf"),
        "work_rates": i.get("wr"),
        "height_cm": i.get("h"),
        "weight_kg": i.get("w"),
        "playstyles": i.get("ps"),
        "alt_positions": i.get("alt", m.get("alt")),
        "nation": m.get("nat"),
        "club": m.get("club"),
        "program": m.get("prog"),
    }
    known = sum(1 for v in ctx.values() if v is not None)
    # Omit null fields for file size; absence = unknown (documented in
    # methodology.json context_fields). Completeness stays explicit.
    ctx = {k: v for k, v in ctx.items() if v is not None}
    ctx["completeness"] = f"{known}/11 context fields verified"
    return ctx


def alt_suitability(player, ctx, mode_weights, scale, tiers):
    """Separate labelled calculation; never merged into natural rankings."""
    alts = ctx.get("alt_positions")
    if not alts:
        return None
    best = None
    for target in alts:
        if target not in mode_weights or target == player["pos"]:
            continue
        # GK<->outfield category meanings differ; do not compute across.
        if (player["pos"] == "GK") != (target == "GK"):
            continue
        core = core_score(player, mode_weights[target])
        rating = meta_rating(core, scale)
        cand = {
            "target_position": target,
            "core_score": round(core, 4),
            "meta_rating": round(rating, 1),
            "tier": tier_label(rating, tiers),
            "fit": "ALT",
            "estimated_position_fit_penalty_ovr": -2,
        }
        if best is None or cand["core_score"] > best["core_score"]:
            best = cand
    return best


def build(players, meta, info, meth, generated_at, data_hash, meth_hash,
          acquisition=None, acquisition_hash=None):
    acquisition = acquisition or {"_meta": {}, "records": {}}
    acq_records = acquisition.get("records", {})
    scale = meth["scale"]
    tiers = meth["tiers"]
    top_n = meth["published_ranking_size"]
    rankings = {}
    categories = {c: {} for c in CATEGORIES}
    distribution = {}
    for mode in meth["modes"]:
        weights = meth["weights"][mode]
        # Distribution over every card at its natural position.
        all_ratings = []
        tier_counts = Counter()
        for p in players:
            r = meta_rating(core_score(p, weights[p["pos"]]), scale)
            all_ratings.append(r)
            tier_counts[tier_label(r, tiers)] += 1
        distribution[mode] = {
            "count": len(all_ratings),
            "min": round(min(all_ratings), 1),
            "max": round(max(all_ratings), 1),
            "mean": round(statistics.mean(all_ratings), 1),
            "median": round(statistics.median(all_ratings), 1),
            "tiers": {t["label"]: tier_counts.get(t["label"], 0) for t in tiers},
        }
        rankings[mode] = {}
        for c in CATEGORIES:
            categories[c][mode] = {}
        for pos in meth["positions"]:
            natural = [p for p in players if p["pos"] == pos]
            if pos in meth.get("unpublished_positions", {}) or not natural:
                reason = meth.get("unpublished_positions", {}).get(
                    pos, "No natural-position cards in database.")
                rankings[mode][pos] = {
                    "published": False,
                    "reason": reason,
                    "natural_card_count": len(natural),
                    "players": [],
                }
                for c in CATEGORIES:
                    block = {
                        "published": False,
                        "reason": reason,
                        "natural_card_count": len(natural),
                        "eligible_count": 0,
                        "players": [],
                    }
                    if c == "PREMIUM":
                        block["published_count"] = 0
                    categories[c][mode][pos] = block
                continue
            entries = []
            for p in natural:
                core = core_score(p, weights[pos])
                rating = meta_rating(core, scale)
                ctx = context_for(p, meta, info)
                entries.append({
                    "_core_unrounded": core,
                    "_classification": acquisition_classification(acq_records, p["id"]),
                    "id": p["id"],
                    "name": p["name"],
                    "position": pos,
                    "ovr": p["ovr"],
                    "core_score": round(core, 4),
                    "meta_rating": round(rating, 1),
                    "tier": tier_label(rating, tiers),
                    "confidence": "EXACT" if p.get("substats") else "PROVISIONAL",
                    "categories": {c: p[c] for c in CATS},
                    "context": ctx,
                    "best_alt_suitability": alt_suitability(p, ctx, weights, scale, tiers),
                    "profile_route": f"#/player/{p['id']}",
                })
            entries.sort(key=sort_key)

            def publish(pool):
                out = []
                for idx, e in enumerate(pool[:top_n], start=1):
                    e = dict(e)
                    del e["_core_unrounded"]
                    del e["_classification"]
                    out.append({"rank": idx, **e})
                return out

            # OPEN = all eligible; identical to legacy "rankings".
            published = publish(entries)
            rankings[mode][pos] = {
                "published": True,
                "natural_card_count": len(natural),
                "published_count": len(published),
                "players": published,
            }
            categories["OPEN"][mode][pos] = {
                "published": True,
                "natural_card_count": len(natural),
                "eligible_count": len(entries),
                "published_count": len(published),
                "players": published,
            }
            # Restricted categories: acquisition classification is the
            # authoritative eligibility filter only; same sorted entries.
            for cat in RESTRICTED_CATEGORIES:
                pool = [e for e in entries if e["_classification"] == cat]
                if cat == "PREMIUM" and not pool:
                    categories[cat][mode][pos] = {
                        "published": False,
                        "reason": "PREMIUM META unpublished: zero verified PREMIUM acquisition records.",
                        "natural_card_count": len(natural),
                        "eligible_count": 0,
                        "published_count": 0,
                        "players": [],
                    }
                    continue
                cat_published = publish(pool)
                categories[cat][mode][pos] = {
                    "published": bool(pool),
                    **({} if pool else {
                        "reason": "No verified F2P natural-position cards in database."}),
                    "natural_card_count": len(natural),
                    "eligible_count": len(pool),
                    "published_count": len(cat_published),
                    "players": cat_published,
                }
    # Legacy field meaning preserved: verified_f2p_count/f2p_eligible_count
    # counted f2p:true eligibility in Stage A; the same 189 cards are the
    # migrated legacy F2P acquisition records. New explicit fields below
    # distinguish legacy from independently verified/reported.
    def cls_of(p):
        return acquisition_classification(acq_records, p["id"])
    def conf_of(p):
        return acq_records.get(p["id"], {}).get("confidence")
    verified_f2p = sum(1 for p in players if cls_of(p) == "F2P")
    f2p_legacy = sum(1 for p in players
                     if cls_of(p) == "F2P" and conf_of(p) == "legacy_flag")
    f2p_independent = sum(1 for p in players
                          if cls_of(p) == "F2P" and conf_of(p) == "verified")
    f2p_reported = sum(1 for p in players
                       if cls_of(p) == "F2P" and conf_of(p) == "reported")
    premium_total = sum(1 for p in players if cls_of(p) == "PREMIUM")
    premium_verified = sum(1 for p in players
                           if cls_of(p) == "PREMIUM" and conf_of(p) == "verified")
    premium_reported = sum(1 for p in players
                           if cls_of(p) == "PREMIUM" and conf_of(p) == "reported")
    unknown_count = sum(1 for p in players if cls_of(p) == "UNKNOWN")
    per_position_counts = {}
    for pos in meth["positions"]:
        natural = [p for p in players if p["pos"] == pos]
        per_position_counts[pos] = {
            "natural_card_count": len(natural),
            "OPEN_eligible_count": len(natural),
            "F2P_eligible_count": sum(1 for p in natural if cls_of(p) == "F2P"),
            "unclassified_count": sum(1 for p in natural if cls_of(p) == "UNKNOWN"),
            "PREMIUM_eligible_count": sum(1 for p in natural if cls_of(p) == "PREMIUM"),
            "UNKNOWN_count": sum(1 for p in natural if cls_of(p) == "UNKNOWN"),
            "F2P_legacy_count": sum(1 for p in natural
                                    if cls_of(p) == "F2P" and conf_of(p) == "legacy_flag"),
            "F2P_independently_verified_count": sum(
                1 for p in natural if cls_of(p) == "F2P" and conf_of(p) == "verified"),
            "F2P_reported_count": sum(1 for p in natural
                                      if cls_of(p) == "F2P" and conf_of(p) == "reported"),
        }
    return {
        "_meta": {
            "feature": "TOP META PLAYERS",
            "stage": 2,
            "generator_version": GENERATOR_VERSION,
            "categories": {
                "OPEN": "OPEN META — all eligible players.",
                "F2P": "F2P META — only players explicitly verified F2P (f2p:true).",
                "PREMIUM": "PREMIUM META — only acquisition records classified PREMIUM; unpublished while zero verified PREMIUM records exist.",
            },
            "verified_f2p_count": verified_f2p,
            "unclassified_count": unknown_count,
            "open_eligible_count": len(players),
            "f2p_eligible_count": verified_f2p,
            "acquisition": {
                "version": acquisition.get("_meta", {}).get("version"),
                "policy_version": acquisition.get("_meta", {}).get("policy_version"),
                "updated_at": acquisition.get("_meta", {}).get("updated_at"),
                "hash": acquisition_hash,
                "authoritative_for_restricted_eligibility": True,
                "f2p_total_count": verified_f2p,
                "f2p_legacy_count": f2p_legacy,
                "f2p_independently_verified_count": f2p_independent,
                "f2p_reported_count": f2p_reported,
                "premium_total_count": premium_total,
                "premium_verified_count": premium_verified,
                "premium_reported_count": premium_reported,
                "premium_published": premium_total > 0,
                "unknown_count": unknown_count,
                "note": "Legacy F2P records (legacy_flag) are migrated f2p:true flags, not independently re-verified. Independently verified/reported counts are separate. UNKNOWN/missing never enters F2P or PREMIUM.",
            },
            "acquisition_version": acquisition.get("_meta", {}).get("version"),
            "acquisition_hash": acquisition_hash,
            "f2p_legacy_count": f2p_legacy,
            "f2p_independently_verified_count": f2p_independent,
            "f2p_reported_count": f2p_reported,
            "premium_eligible_count": premium_total,
            "premium_verified_count": premium_verified,
            "unknown_count": unknown_count,
            "per_position_category_counts": per_position_counts,
            "generated_at": generated_at,
            "methodology_version": meth["version"],
            "data_hash": data_hash,
            "methodology_hash": meth_hash,
            "default_mode": meth["default_mode"],
            "modes": meth["modes"],
            "positions": meth["positions"],
            "published_ranking_size": top_n,
            "total_cards": len(players),
            "exact_substat_profiles": sum(1 for p in players if p.get("substats")),
            "provisional_profiles": sum(1 for p in players if not p.get("substats")),
            "note": "Rankings generated from database data by tools/meta_rankings.py. Statistical meta rating; no live gameplay data collected. Confidence/context never influence score or order. Tiers meaningful within position, not equivalent across positions.",
        },
        "distribution": distribution,
        "rankings": rankings,
        "categories": categories,
    }


def hashes():
    data_bytes = b"".join(
        (DATA / name).read_bytes()
        for name in ("players.json", "meta.json", "info.json"))
    return (sha256_bytes(data_bytes),
            sha256_bytes((DATA / "methodology.json").read_bytes()),
            sha256_bytes((DATA / "acquisition.json").read_bytes()))


def generate(generated_at, force=False):
    players = load_json(DATA / "players.json")["players"]
    meta = load_json(DATA / "meta.json")
    info = load_json(DATA / "info.json")
    meth = load_json(DATA / "methodology.json")
    acquisition = load_json(DATA / "acquisition.json")
    player_ids = {p["id"] for p in players}
    unknown_ids = sorted(set(acquisition.get("records", {})) - player_ids)
    assert not unknown_ids, f"acquisition IDs not in players.json: {unknown_ids[:5]}"
    assert len(player_ids) == len(players), "duplicate stable player IDs"
    # Weight sanity: every mode/position sums to 1.
    for mode, table in meth["weights"].items():
        for pos, w in table.items():
            total = sum(w[c] for c in CATS)
            assert abs(total - 1.0) < 1e-9, f"weights {mode}/{pos} sum {total}"
    data_hash, meth_hash, acq_hash = hashes()
    out_path = DATA / "meta-rankings.json"
    if out_path.exists() and not force:
        existing = load_json(out_path)
        em = existing.get("_meta", {})
        if (em.get("data_hash") == data_hash
                and em.get("methodology_hash") == meth_hash
                and em.get("acquisition_hash") == acq_hash
                and em.get("generator_version") == GENERATOR_VERSION):
            print(f"no-churn: hashes unchanged, keeping {out_path} "
                  f"(generated_at={em.get('generated_at')})")
            return existing, False
    result = build(players, meta, info, meth, generated_at, data_hash, meth_hash,
                   acquisition, acq_hash)
    text = json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n"
    out_path.write_text(text, encoding="utf-8")
    print(f"wrote {out_path} ({len(text.encode('utf-8'))} bytes, generated_at={generated_at})")
    return result, True


def validate():
    players = load_json(DATA / "players.json")["players"]
    meta = load_json(DATA / "meta.json")
    info = load_json(DATA / "info.json")
    meth = load_json(DATA / "methodology.json")
    acquisition = load_json(DATA / "acquisition.json")
    acq_records = acquisition.get("records", {})
    out = load_json(DATA / "meta-rankings.json")
    by_id = {p["id"]: p for p in players}
    failures = []

    def check(name, cond, detail=""):
        print(f"{'PASS' if cond else 'FAIL'}  {name} {detail}")
        if not cond:
            failures.append(name)

    # 1. Approved examples reproduce exactly.
    examples = [
        ("ronaldo-st-124", "ST", 154.48, 97.2, "EXACT"),
        ("drogba-st-122", "ST", 153.62, 95.8, "EXACT"),
        ("kempes-st-122", "ST", 153.52, 95.6, "PROVISIONAL"),
        ("cole-lb-122", "LB", 151.44, 92.3, "EXACT"),
    ]
    for pid, pos, exp_core, exp_rating, exp_conf in examples:
        p = by_id[pid]
        core = core_score(p, meth["weights"]["H2H"][pos])
        rating = round(meta_rating(core, meth["scale"]), 1)
        conf = "EXACT" if p.get("substats") else "PROVISIONAL"
        check(f"example {pid}", round(core, 2) == exp_core and rating == exp_rating and conf == exp_conf,
              f"core={core:.4f} rating={rating} conf={conf}")

    # 2. Distribution matches audit (H2H mean/median 65.9, tiers).
    h2h = out["distribution"]["H2H"]
    check("H2H distribution mean/median", h2h["mean"] == 65.9 and h2h["median"] == 65.9, str(h2h))
    check("H2H tier counts", h2h["tiers"] == {
        "Legendary Meta": 57, "Elite": 93, "Top Meta": 143, "Strong": 219,
        "Viable": 484, "Situational": 498, "Below Meta": 877}, str(h2h["tiers"]))
    check("VSA distribution", out["distribution"]["VSA"]["mean"] == 66.2
          and out["distribution"]["VSA"]["median"] == 66.3, str(out["distribution"]["VSA"]))
    check("Manager distribution", out["distribution"]["Manager"]["mean"] == 63.7
          and out["distribution"]["Manager"]["median"] == 63.6, str(out["distribution"]["Manager"]))

    # 3. CF unpublished in every mode; alt players never mixed in.
    for mode in meth["modes"]:
        cf = out["rankings"][mode]["CF"]
        check(f"CF unpublished {mode}", cf["published"] is False and cf["players"] == []
              and cf["natural_card_count"] == 0)

    # 4. Tie-breaking + EXACT-no-advantage (synthetic): equal core, PROVISIONAL
    #    with higher OVR must rank first; equal core+OVR falls to stable ID.
    synth = [
        {"_core_unrounded": 150.0, "ovr": 120, "id": "aaa-exact", "confidence": "EXACT"},
        {"_core_unrounded": 150.0, "ovr": 124, "id": "zzz-provisional", "confidence": "PROVISIONAL"},
        {"_core_unrounded": 150.0, "ovr": 124, "id": "mmm-provisional", "confidence": "PROVISIONAL"},
        {"_core_unrounded": 151.0, "ovr": 110, "id": "low-ovr-high-core", "confidence": "PROVISIONAL"},
    ]
    order = [e["id"] for e in sorted(synth, key=sort_key)]
    check("tie order core>ovr>id, EXACT no advantage",
          order == ["low-ovr-high-core", "mmm-provisional", "zzz-provisional", "aaa-exact"], str(order))

    # 5. Every published list: top-25 cap, ranks sequential, core descending
    #    (allowing equal-core OVR/ID order), natural position only.
    ok = True
    for mode in meth["modes"]:
        for pos, block in out["rankings"][mode].items():
            if not block["published"]:
                continue
            ps = block["players"]
            if len(ps) > 25 or [p["rank"] for p in ps] != list(range(1, len(ps) + 1)):
                ok = False
            if any(p["position"] != pos for p in ps):
                ok = False
            cores = [p["core_score"] for p in ps]
            if cores != sorted(cores, reverse=True):
                ok = False
    check("published lists shape/order/natural-only", ok)

    # 6. Categories: OPEN identical to legacy rankings; restricted pools
    #    only from acquisition classification; PREMIUM unpublished (0).
    cats = out.get("categories", {})
    check("categories present", set(cats) == {"OPEN", "F2P", "PREMIUM"})
    check("all 2371 stable IDs resolve, unique",
          len(by_id) == 2371 and len(players) == 2371
          and set(acq_records) <= set(by_id))
    check("missing acquisition record defaults UNKNOWN",
          acquisition_classification(acq_records, "no-such-id") == "UNKNOWN"
          and acquisition_classification({}, "ronaldo-st-124") == "UNKNOWN")
    open_identical = all(
        cats["OPEN"][mode][pos]["players"] == out["rankings"][mode][pos]["players"]
        for mode in meth["modes"] for pos in meth["positions"])
    check("OPEN players identical to legacy rankings", open_identical)
    f2p_ok = True
    for mode in meth["modes"]:
        for pos in meth["positions"]:
            block = cats["F2P"][mode][pos]
            if any(acquisition_classification(acq_records, pl["id"]) != "F2P"
                   for pl in block["players"]):
                f2p_ok = False
            if any(pl["position"] != pos for pl in block["players"]):
                f2p_ok = False
            cores = [pl["core_score"] for pl in block["players"]]
            if cores != sorted(cores, reverse=True):
                f2p_ok = False
            if [pl["rank"] for pl in block["players"]] != list(range(1, len(block["players"]) + 1)):
                f2p_ok = False
            # F2P order must be the OPEN order filtered to verified F2P
            # (within published OPEN top-25 overlap) and ratings unchanged.
            open_by_id = {pl["id"]: pl for pl in cats["OPEN"][mode][pos]["players"]}
            for pl in block["players"]:
                if pl["id"] in open_by_id and (
                        pl["core_score"] != open_by_id[pl["id"]]["core_score"]
                        or pl["meta_rating"] != open_by_id[pl["id"]]["meta_rating"]):
                    f2p_ok = False
    check("F2P only acquisition-F2P, natural-only, sorted, ratings unchanged", f2p_ok)
    for mode in meth["modes"]:
        for c in CATEGORIES:
            cf = cats[c][mode]["CF"]
            check(f"CF unpublished {c} {mode}",
                  cf["published"] is False and cf["players"] == [] and cf["eligible_count"] == 0)
    premium_ok = all(
        cats["PREMIUM"][mode][pos]["published"] is False
        and cats["PREMIUM"][mode][pos]["players"] == []
        and cats["PREMIUM"][mode][pos]["eligible_count"] == 0
        for mode in meth["modes"] for pos in meth["positions"])
    check("PREMIUM unpublished empty all modes/positions (0 verified)", premium_ok)
    restricted_ok = all(
        acquisition_classification(acq_records, pl["id"]) == cat
        for cat in RESTRICTED_CATEGORIES
        for mode in meth["modes"] for pos in meth["positions"]
        for pl in cats[cat][mode][pos]["players"])
    check("no UNKNOWN/missing player in restricted rankings", restricted_ok)
    m = out["_meta"]
    check("category counts metadata",
          m["total_cards"] == 2371 and m["verified_f2p_count"] == 189
          and m["unclassified_count"] == 2182 and m["open_eligible_count"] == 2371
          and m["f2p_eligible_count"] == 189
          and m["f2p_legacy_count"] == 189
          and m["f2p_independently_verified_count"] == 0
          and m["f2p_reported_count"] == 0
          and m["premium_eligible_count"] == 0
          and m["premium_verified_count"] == 0
          and m["unknown_count"] == 2182
          and m["acquisition"]["f2p_legacy_count"] == 189
          and m["acquisition"]["premium_published"] is False
          and sum(v["F2P_eligible_count"] for v in m["per_position_category_counts"].values()) == 189
          and sum(v["OPEN_eligible_count"] for v in m["per_position_category_counts"].values()) == 2371
          and sum(v["PREMIUM_eligible_count"] for v in m["per_position_category_counts"].values()) == 0
          and sum(v["UNKNOWN_count"] for v in m["per_position_category_counts"].values()) == 2182)
    check("generator version", m.get("generator_version") == GENERATOR_VERSION)

    # Rating invariance: synthetic classification flips (temp, in memory)
    # change eligibility only, never CoreScore/MetaRating/order in OPEN.
    import copy
    flipped = copy.deepcopy(acquisition)
    some_f2p = next(iter(flipped["records"]))
    flipped["records"][some_f2p] = {**flipped["records"][some_f2p],
                                    "classification": "PREMIUM", "confidence": "verified"}
    some_unknown = next(p["id"] for p in players if p["id"] not in flipped["records"])
    flipped["records"][some_unknown] = {"classification": "F2P", "confidence": "verified",
                                        "methods": [], "needs_review": False, "notes": "synthetic"}
    data_hash0, meth_hash0, acq_hash0 = hashes()
    rebuilt = build(players, meta, info, meth, out["_meta"]["generated_at"],
                    data_hash0, meth_hash0, flipped, acq_hash0)
    open_same = all(
        rebuilt["categories"]["OPEN"][mode][pos]["players"]
        == out["categories"]["OPEN"][mode][pos]["players"]
        for mode in meth["modes"] for pos in meth["positions"])
    ratings_same = True
    for cat in RESTRICTED_CATEGORIES:
        for mode in meth["modes"]:
            for pos in meth["positions"]:
                open_by_id = {pl["id"]: pl for pl in
                              rebuilt["categories"]["OPEN"][mode][pos]["players"]}
                for pl in rebuilt["categories"][cat][mode][pos]["players"]:
                    ref = open_by_id.get(pl["id"])
                    if ref and (pl["core_score"] != ref["core_score"]
                                or pl["meta_rating"] != ref["meta_rating"]):
                        ratings_same = False
    check("acquisition flips do not alter OPEN or any rating", open_same and ratings_same)

    # 7. Hashes in output match current inputs.
    data_hash, meth_hash, acq_hash = hashes()
    check("hashes current", out["_meta"]["data_hash"] == data_hash
          and out["_meta"]["methodology_hash"] == meth_hash
          and out["_meta"]["acquisition_hash"] == acq_hash
          and out["_meta"]["acquisition"]["hash"] == acq_hash
          and out["_meta"]["acquisition_version"] == acquisition["_meta"]["version"])
    check("counts", out["_meta"]["total_cards"] == 2371
          and out["_meta"]["exact_substat_profiles"] == 1169
          and out["_meta"]["provisional_profiles"] == 1202)

    print(f"\n{'ALL VALIDATION PASSED' if not failures else 'FAILURES: ' + str(failures)}")
    return 1 if failures else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--date", default=date.today().isoformat(),
                    help="generated_at date (YYYY-MM-DD); default today")
    ap.add_argument("--force", action="store_true",
                    help="regenerate even if hashes unchanged")
    ap.add_argument("--validate", action="store_true",
                    help="validate existing data/meta-rankings.json and exit")
    args = ap.parse_args()
    if args.validate:
        sys.exit(validate())
    generate(args.date, force=args.force)


if __name__ == "__main__":
    main()
