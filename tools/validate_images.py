#!/usr/bin/env python3
"""Validate data/images.json against data/players.json. Stdlib only.

Empty/null card or portrait is valid (fallback). Publication-approved
classifications for resolver URLs are licensed and ea_promo only;
user_supplied is not automatically licensed for public redistribution and
unverified is never approved. A record carrying an image URL under
user_supplied/unverified is therefore an error in this manifest: it would
otherwise look like an approved publication asset.
"""
import argparse, json, re, sys, tempfile
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
SOURCE_TYPES = {"licensed", "ea_promo", "user_supplied", "unverified"}
APPROVED = {"licensed", "ea_promo"}
FIELDS = {"card", "portrait", "source", "source_type", "verified_at"}
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

def load_json_no_dupes(path):
    dupes = []
    def hook(pairs):
        obj = {}
        for k, v in pairs:
            if k in obj:
                dupes.append(k)
            obj[k] = v
        return obj
    data = json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=hook)
    return data, dupes

def player_ids(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    players = data["players"] if isinstance(data, dict) else data
    return [p["id"] for p in players]

def valid_url(v):
    if not isinstance(v, str) or not v.strip() or any(c.isspace() for c in v):
        return False
    if v.startswith("images/") and v.endswith(".webp") and ".." not in v and " " not in v:
        return True
    u = urlparse(v)
    return u.scheme in {"http", "https"} and bool(u.netloc) and "." in u.netloc

def validate(images_path, players_path):
    errors, warnings = [], []
    try:
        data, dupes = load_json_no_dupes(images_path)
    except Exception as e:
        return [f"invalid JSON: {e}"], warnings, {}
    for d in sorted(set(dupes)):
        errors.append(f"duplicate key: {d}")
    if not isinstance(data, dict) or not isinstance(data.get("records"), dict):
        return errors + ["top level must be an object with a records object"], warnings, {}
    if not isinstance(data.get("_meta"), dict):
        warnings.append("missing _meta documentation object")
    ids = player_ids(players_path)
    if len(ids) != len(set(ids)):
        errors.append("players.json contains duplicate stable IDs")
    known = set(ids)
    records = data["records"]
    for sid, rec in records.items():
        if sid not in known:
            errors.append(f"{sid}: unknown player ID")
        if not isinstance(rec, dict):
            errors.append(f"{sid}: record must be an object"); continue
        extra = set(rec) - FIELDS
        missing = FIELDS - set(rec)
        if extra: errors.append(f"{sid}: unknown fields {sorted(extra)}")
        if missing: errors.append(f"{sid}: missing fields {sorted(missing)}")
        st = rec.get("source_type")
        if st not in SOURCE_TYPES:
            errors.append(f"{sid}: invalid source_type {st!r}")
        for f in ("card", "portrait"):
            v = rec.get(f)
            if v is None or v == "":
                continue
            if not valid_url(v):
                errors.append(f"{sid}: malformed {f} URL {v!r}")
            if st not in APPROVED:
                errors.append(f"{sid}: {f} URL present but source_type {st!r} is not publication-approved")
        src = rec.get("source")
        if src is not None and (not isinstance(src, str) or not src.strip()):
            errors.append(f"{sid}: source must be non-empty text or null")
        if (rec.get("card") or rec.get("portrait")) and not src:
            errors.append(f"{sid}: image URL requires source metadata")
        if st in APPROVED and not src:
            errors.append(f"{sid}: approved classification requires source metadata")
        va = rec.get("verified_at")
        if va is not None:
            if not isinstance(va, str) or not DATE_RE.match(va):
                errors.append(f"{sid}: verified_at must be YYYY-MM-DD or null")
            else:
                try: date.fromisoformat(va)
                except ValueError: errors.append(f"{sid}: invalid verified_at date {va!r}")
    stats = {"players": len(ids), "records": len(records),
             "with_card": sum(1 for r in records.values() if isinstance(r, dict) and r.get("card")),
             "with_portrait": sum(1 for r in records.values() if isinstance(r, dict) and r.get("portrait"))}
    return errors, warnings, stats

def self_test():
    base = {"_meta": {}, "records": {}}
    cases = []
    def case(name, mutate, should_fail=True):
        import copy
        d = copy.deepcopy(base); mutate(d); cases.append((name, d, should_fail))
    ok = {"card": None, "portrait": None, "source": "EA promo", "source_type": "ea_promo", "verified_at": None}
    case("valid empty ea_promo", lambda d: d["records"].update({"bale-rw-124": dict(ok)}), False)
    case("unknown id", lambda d: d["records"].update({"nope-1": dict(ok)}))
    case("bad source type", lambda d: d["records"].update({"bale-rw-124": {**ok, "source_type": "official"}}))
    case("malformed url", lambda d: d["records"].update({"bale-rw-124": {**ok, "card": "notaurl"}}))
    case("unverified with url", lambda d: d["records"].update({"bale-rw-124": {**ok, "source_type": "unverified", "card": "https://example.com/a.webp"}}))
    case("user_supplied with url", lambda d: d["records"].update({"bale-rw-124": {**ok, "source_type": "user_supplied", "card": "https://example.com/a.webp"}}))
    case("missing source metadata", lambda d: d["records"].update({"bale-rw-124": {**ok, "source": None, "card": "https://example.com/a.webp"}}))
    case("bad date", lambda d: d["records"].update({"bale-rw-124": {**ok, "verified_at": "17-12-2026"}}))
    case("missing field", lambda d: d["records"].update({"bale-rw-124": {"card": None}}))
    failures = []
    players = ROOT / "data" / "players.json"
    for name, data, should_fail in cases:
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(data, f); path = f.name
        errors, _, _ = validate(path, players)
        if bool(errors) != should_fail:
            failures.append(f"{name}: expected fail={should_fail}, errors={errors}")
    # duplicate-key raw JSON
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        f.write('{"_meta":{},"records":{"bale-rw-124":%s,"bale-rw-124":%s}}' % (json.dumps(ok), json.dumps(ok))); path = f.name
    errors, _, _ = validate(path, players)
    if not any("duplicate" in e for e in errors):
        failures.append(f"duplicate key not detected: {errors}")
    return failures

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--images", default=str(ROOT / "data" / "images.json"))
    ap.add_argument("--players", default=str(ROOT / "data" / "players.json"))
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    errors, warnings, stats = validate(a.images, a.players)
    for w in warnings: print("WARNING:", w)
    for e in errors: print("ERROR:", e)
    print("stats:", stats)
    if a.self_test:
        failures = self_test()
        for f in failures: print("SELF-TEST FAILURE:", f)
        print(f"self-tests: {'PASS' if not failures else 'FAIL'}")
        if failures: return 1
    print("VALID" if not errors else "INVALID")
    return 1 if errors else 0

if __name__ == "__main__":
    sys.exit(main())
