#!/usr/bin/env python3
"""Validate data/acquisition.json against data/players.json.

Standard library only. Acquisition classification is eligibility evidence only;
it never changes Meta Rating. f2p:false in players.json means unclassified,
never verified PREMIUM. Market-only availability remains UNKNOWN.
"""
import argparse
import copy
import json
import sys
import tempfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLASSIFICATIONS = {"F2P", "PREMIUM", "UNKNOWN"}
CONFIDENCES = {"verified", "reported", "legacy_flag"}
AVAILABILITY = {"current", "expired", "unknown"}
METHOD_TYPES = {
    "event_reward", "exchange", "shard_exchange", "star_pass_free",
    "star_pass_paid", "store_pack", "fc_points_purchase", "market",
    "login_reward", "other_verified",
}
FREE_METHODS = {
    "event_reward", "exchange", "shard_exchange", "star_pass_free",
    "login_reward",
}
PAID_METHODS = {"star_pass_paid", "store_pack", "fc_points_purchase"}


def load_json_no_duplicates(path, errors, label):
    duplicates = []

    def hook(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                duplicates.append(key)
            obj[key] = value
        return obj

    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"),
                          object_pairs_hook=hook)
    except Exception as exc:  # JSON / IO errors are validation errors
        errors.append(f"{label}: cannot parse JSON: {exc}")
        return None
    for key in duplicates:
        errors.append(f"{label}: duplicate JSON key {key!r}")
    return data


def valid_date(value):
    if not isinstance(value, str):
        return False
    try:
        date.fromisoformat(value)
        return len(value) == 10
    except ValueError:
        return False


def validate(acquisition_path, players_path):
    errors = []
    acq = load_json_no_duplicates(acquisition_path, errors, "acquisition")
    players_doc = load_json_no_duplicates(players_path, errors, "players")
    if acq is None or players_doc is None:
        return errors, {}
    if not isinstance(acq, dict):
        return ["acquisition: top level must be an object"], {}
    meta = acq.get("_meta")
    records = acq.get("records")
    if not isinstance(meta, dict):
        errors.append("acquisition._meta: missing or not an object")
        meta = {}
    if not isinstance(records, dict):
        errors.append("acquisition.records: missing or not an object")
        records = {}
    for field in ("version", "policy_version", "updated_at", "counts", "policy"):
        if field not in meta:
            errors.append(f"acquisition._meta.{field}: required")
    if "updated_at" in meta and not valid_date(meta.get("updated_at")):
        errors.append("acquisition._meta.updated_at: must be YYYY-MM-DD")

    players = players_doc.get("players") if isinstance(players_doc, dict) else None
    if not isinstance(players, list):
        return errors + ["players.players: missing or not a list"], {}
    by_id = {}
    for player in players:
        pid = player.get("id")
        if pid in by_id:
            errors.append(f"players: duplicate stable ID {pid!r}")
        by_id[pid] = player

    counts = {"F2P": 0, "PREMIUM": 0, "UNKNOWN": 0}
    legacy = shard_methods = no_method = 0
    for pid, record in records.items():
        where = f"records[{pid!r}]"
        player = by_id.get(pid)
        if player is None:
            errors.append(f"{where}: stable player ID does not exist in players.json")
            continue
        if not isinstance(record, dict):
            errors.append(f"{where}: record must be an object")
            continue
        classification = record.get("classification")
        confidence = record.get("confidence")
        methods = record.get("methods")
        if classification not in CLASSIFICATIONS:
            errors.append(f"{where}.classification: invalid {classification!r}")
        else:
            counts[classification] += 1
        if confidence not in CONFIDENCES:
            errors.append(f"{where}.confidence: invalid {confidence!r}")
        if not isinstance(record.get("needs_review"), bool):
            errors.append(f"{where}.needs_review: must be boolean")
        if not isinstance(record.get("notes", ""), str):
            errors.append(f"{where}.notes: must be a string")
        if not isinstance(methods, list):
            errors.append(f"{where}.methods: must be a list")
            methods = []
        if not methods:
            no_method += 1

        method_types = []
        for i, method in enumerate(methods):
            mwhere = f"{where}.methods[{i}]"
            if not isinstance(method, dict):
                errors.append(f"{mwhere}: method must be an object")
                continue
            mtype = method.get("type")
            method_types.append(mtype)
            if mtype not in METHOD_TYPES:
                errors.append(f"{mwhere}.type: invalid {mtype!r}")
            if method.get("availability") not in AVAILABILITY:
                errors.append(
                    f"{mwhere}.availability: invalid {method.get('availability')!r}")
            mconf = method.get("confidence", confidence)
            if mconf not in CONFIDENCES:
                errors.append(f"{mwhere}.confidence: invalid {mconf!r}")
            # Evidence integrity: verified/reported methods need source,
            # evidence and a dated verification.
            if mconf in ("verified", "reported"):
                if not str(method.get("source") or "").strip():
                    errors.append(f"{mwhere}.source: required for {mconf} method")
                if not str(method.get("evidence") or "").strip():
                    errors.append(f"{mwhere}.evidence: required for {mconf} method")
                if not valid_date(method.get("verified_at")):
                    errors.append(
                        f"{mwhere}.verified_at: dated evidence required for {mconf} method")
            # Shard costs must exactly match the recorded database cost.
            # shard=0 means no verified cost recorded, never a free exchange.
            if mtype == "shard_exchange":
                shard_methods += 1
                cost = method.get("cost_shards")
                recorded = player.get("shard") or 0
                if not isinstance(cost, int) or isinstance(cost, bool) or cost <= 0:
                    errors.append(f"{mwhere}.cost_shards: must be a positive integer")
                elif recorded <= 0:
                    errors.append(
                        f"{mwhere}: fabricated shard exchange; players.json shard=0 "
                        "means no verified cost recorded")
                elif cost != recorded:
                    errors.append(
                        f"{mwhere}.cost_shards: {cost} does not match recorded "
                        f"players.json shard cost {recorded}")
            elif "cost_shards" in method:
                errors.append(f"{mwhere}.cost_shards: only valid for shard_exchange")

        has_free = any(t in FREE_METHODS for t in method_types)
        has_paid = any(t in PAID_METHODS for t in method_types)
        market_only = bool(method_types) and all(t == "market" for t in method_types)
        if market_only and classification != "UNKNOWN":
            errors.append(f"{where}: market-only availability must remain UNKNOWN")
        if classification == "F2P" and confidence in ("verified", "reported") and not has_free:
            errors.append(f"{where}: verified/reported F2P requires a documented free method")
        if classification == "PREMIUM":
            if confidence == "legacy_flag" or not has_paid or has_free:
                errors.append(
                    f"{where}: unsupported PREMIUM classification; requires verified/reported "
                    "paid method evidence and no documented free method")
        if has_free and classification == "PREMIUM":
            errors.append(
                f"{where}: documented free method takes eligibility priority; "
                "classification must be F2P, not PREMIUM")

        if confidence == "legacy_flag":
            legacy += 1
            if record.get("needs_review") is not True:
                errors.append(f"{where}: legacy_flag record must have needs_review=true")
            if not player.get("f2p"):
                errors.append(
                    f"{where}: legacy_flag record has no f2p:true flag in players.json")
            if classification != "F2P":
                errors.append(f"{where}: legacy_flag migration records must be F2P")
            for i, method in enumerate(methods):
                if isinstance(method, dict):
                    if method.get("verified_at") is not None:
                        errors.append(
                            f"{where}.methods[{i}].verified_at: legacy records must not "
                            "claim a verification date")
                    if method.get("availability") != "unknown":
                        errors.append(
                            f"{where}.methods[{i}].availability: legacy freshness is "
                            "unknown; must be 'unknown'")

    # Migration completeness: every legacy f2p:true card is accounted for.
    for player in players:
        if player.get("f2p") and player.get("id") not in records:
            errors.append(
                f"records: f2p:true card {player.get('id')!r} missing acquisition record")

    unknown_implicit = len(players) - len(records)
    summary = {
        "total_cards": len(players),
        "classified_records": len(records),
        "f2p": counts["F2P"],
        "premium": counts["PREMIUM"],
        "unknown_records": counts["UNKNOWN"],
        "unknown_implicit": unknown_implicit,
        "unknown_total": counts["UNKNOWN"] + unknown_implicit,
        "legacy_flag": legacy,
        "shard_exchange_methods": shard_methods,
        "records_without_methods": no_method,
    }
    declared = meta.get("counts") if isinstance(meta.get("counts"), dict) else {}
    expected_declared = {
        "total_cards": summary["total_cards"],
        "classified_records": summary["classified_records"],
        "f2p": summary["f2p"],
        "premium": summary["premium"],
        "unknown": summary["unknown_total"],
    }
    for key, value in expected_declared.items():
        if declared.get(key) != value:
            errors.append(
                f"acquisition._meta.counts.{key}: declared {declared.get(key)!r}, "
                f"computed {value}")
    return errors, summary


def self_test(acquisition_path, players_path):
    """Deliberately invalid records in temp files; real files untouched."""
    base = json.loads(Path(acquisition_path).read_text(encoding="utf-8"))
    players = json.loads(Path(players_path).read_text(encoding="utf-8"))["players"]
    some_id = next(iter(base["records"]))
    unclassified = next(p["id"] for p in players if not p["f2p"])
    zero_shard = next(p["id"] for p in players if not p["shard"])
    cases = []

    def case(name, mutate):
        doc = copy.deepcopy(base)
        mutate(doc)
        cases.append((name, doc))

    case("unknown stable ID", lambda d: d["records"].update(
        {"no-such-player": copy.deepcopy(d["records"][some_id])}))
    case("invalid classification", lambda d: d["records"][some_id].update(
        classification="PAID"))
    case("invalid confidence", lambda d: d["records"][some_id].update(
        confidence="certain"))
    case("invalid method type", lambda d: d["records"][some_id].update(methods=[
        {"type": "magic", "availability": "unknown"}]))
    case("invalid availability", lambda d: d["records"][some_id].update(methods=[
        {"type": "event_reward", "availability": "forever"}]))
    case("fabricated shard cost", lambda d: d["records"][some_id].update(methods=[
        {"type": "shard_exchange", "cost_shards": 999999,
         "availability": "unknown", "confidence": "legacy_flag",
         "verified_at": None}]))
    def zero_shard_case(d):
        d["records"][zero_shard] = {
            "classification": "F2P", "confidence": "legacy_flag",
            "needs_review": True, "notes": "invalid test",
            "methods": [{"type": "shard_exchange", "cost_shards": 1000,
                         "availability": "unknown", "confidence": "legacy_flag",
                         "verified_at": None}]}
    case("shard exchange where shard=0", zero_shard_case)
    case("verified method without evidence", lambda d: d["records"][some_id].update(
        confidence="verified", methods=[{
            "type": "event_reward", "availability": "current",
            "confidence": "verified", "source": "", "evidence": "",
            "verified_at": None}]))
    case("unsupported PREMIUM", lambda d: d["records"].update({unclassified: {
        "classification": "PREMIUM", "confidence": "legacy_flag",
        "needs_review": True, "notes": "invalid test", "methods": []}}))
    case("market-only classified F2P", lambda d: d["records"][some_id].update(
        confidence="verified", methods=[{
            "type": "market", "availability": "current", "confidence": "verified",
            "source": "test", "evidence": "test 2026-12-17",
            "verified_at": "2026-12-17"}]))
    case("legacy claiming verification date", lambda d: d["records"][some_id].update(
        methods=[{"type": "shard_exchange",
                  "cost_shards": next(p["shard"] for p in players
                                      if p["id"] == some_id) or 1,
                  "availability": "unknown", "confidence": "legacy_flag",
                  "verified_at": "2026-12-17"}]))

    failures = []
    with tempfile.TemporaryDirectory() as tmp:
        for name, doc in cases:
            path = Path(tmp) / "acquisition.json"
            path.write_text(json.dumps(doc), encoding="utf-8")
            errors, _ = validate(path, players_path)
            status = "caught" if errors else "NOT CAUGHT"
            print(f"self-test {name}: {status}" + (f" ({errors[0]})" if errors else ""))
            if not errors:
                failures.append(name)
        # Duplicate raw JSON key detection.
        path = Path(tmp) / "dup.json"
        path.write_text('{"_meta": {}, "_meta": {}, "records": {}}', encoding="utf-8")
        errors, _ = validate(path, players_path)
        caught = any("duplicate JSON key" in e for e in errors)
        print(f"self-test duplicate JSON key: {'caught' if caught else 'NOT CAUGHT'}")
        if not caught:
            failures.append("duplicate JSON key")
    return failures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--acquisition", default=str(ROOT / "data" / "acquisition.json"))
    parser.add_argument("--players", default=str(ROOT / "data" / "players.json"))
    parser.add_argument("--self-test", action="store_true",
                        help="also run deliberately-invalid record tests in temp files")
    args = parser.parse_args()

    errors, summary = validate(args.acquisition, args.players)
    if summary:
        print("Acquisition validation summary:")
        for key, value in summary.items():
            print(f"  {key}: {value}")
    if errors:
        print(f"\n{len(errors)} error(s):", file=sys.stderr)
        for error in errors:
            print(f"  ERROR: {error}", file=sys.stderr)
        return 1
    print("Acquisition validation: PASS")
    if args.self_test:
        failures = self_test(args.acquisition, args.players)
        if failures:
            print(f"Self-test FAILURES: {failures}", file=sys.stderr)
            return 1
        print("Acquisition validator self-test: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
