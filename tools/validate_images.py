#!/usr/bin/env python3
"""Validate data/images.json against data/players.json. Stdlib only.

Publication rule: resolver-approved portraits are relative
images/<stable_id>.webp paths only (or a declared duplicate-reuse path).
External hotlinks are rejected. Licensed records must carry clean
attribution, licence + canonical licence-deed URL, source URL, verified_at
and identity status/evidence. Credits in index.html are checked when an
index path is supplied. Local binary checks are opt-in (--check-files)
because WebP files may live outside this checkout.
"""
import argparse, hashlib, html, json, re, struct, sys, tempfile
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
SOURCE_TYPES = {"licensed", "ea_promo", "user_supplied", "unverified"}
APPROVED = {"licensed", "ea_promo"}
FIELDS = {"card", "portrait", "source", "source_type", "verified_at",
          "attribution", "licence", "licence_url", "source_url",
          "identity_status", "identity_evidence", "duplicate_of", "sha256"}
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
REL_RE = re.compile(r"^images/([a-z0-9-]+)\.webp$")
LIC_RE = re.compile(r"^CC (BY(?:-SA)?) ([0-9.]+)(?: ([A-Z]{2}))?$")
SHA_RE = re.compile(r"^[0-9a-f]{64}$")

def load_json_no_dupes(path):
    dupes = []
    def hook(pairs):
        obj = {}
        for k, v in pairs:
            if k in obj: dupes.append(k)
            obj[k] = v
        return obj
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=hook), dupes

def player_ids(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    players = data["players"] if isinstance(data, dict) else data
    return [p["id"] for p in players]

def expected_licence_url(licence):
    if licence == "Public domain":
        return "https://creativecommons.org/publicdomain/mark/1.0/"
    if licence == "CC0":
        return "https://creativecommons.org/publicdomain/zero/1.0/"
    m = LIC_RE.match(licence or "")
    if not m: return None
    return (f"https://creativecommons.org/licenses/{m.group(1).lower()}/{m.group(2)}/"
            + (m.group(3).lower() + "/" if m.group(3) else ""))

def webp_dimensions(data):
    """Parse WebP dimensions from RIFF header (VP8X/VP8L/VP8), stdlib only."""
    if len(data) < 30 or data[:4] != b"RIFF" or data[8:12] != b"WEBP":
        return None
    chunk = data[12:16]
    if chunk == b"VP8X" and len(data) >= 30:
        w = int.from_bytes(data[24:27], "little") + 1
        h = int.from_bytes(data[27:30], "little") + 1
        return w, h
    if chunk == b"VP8L" and len(data) >= 25 and data[20] == 0x2f:
        b = int.from_bytes(data[21:25], "little")
        return (b & 0x3fff) + 1, ((b >> 14) & 0x3fff) + 1
    if chunk == b"VP8 " and len(data) >= 30:
        w = struct.unpack_from("<H", data, 26)[0] & 0x3fff
        h = struct.unpack_from("<H", data, 28)[0] & 0x3fff
        return w, h
    return None

def validate(images_path, players_path, index_path=None, images_dir=None, check_files=False):
    errors, warnings = [], []
    try:
        data, dupes = load_json_no_dupes(images_path)
    except Exception as e:
        return [f"invalid JSON: {e}"], warnings, {}
    for d in sorted(set(dupes)): errors.append(f"duplicate key: {d}")
    if not isinstance(data, dict) or not isinstance(data.get("records"), dict):
        return errors + ["top level must be an object with a records object"], warnings, {}
    if not isinstance(data.get("_meta"), dict):
        warnings.append("missing _meta documentation object")
    ids = player_ids(players_path)
    if len(ids) != len(set(ids)): errors.append("players.json contains duplicate stable IDs")
    known, records = set(ids), data["records"]
    index_text = None
    if index_path:
        try: index_text = Path(index_path).read_text(encoding="utf-8")
        except Exception as e: errors.append(f"cannot read index for credits check: {e}")
    sha_groups = {}
    for sid, rec in records.items():
        if sid not in known: errors.append(f"{sid}: unknown player ID")
        if not isinstance(rec, dict):
            errors.append(f"{sid}: record must be an object"); continue
        extra, missing = set(rec) - FIELDS, FIELDS - set(rec)
        if extra: errors.append(f"{sid}: unknown fields {sorted(extra)}")
        if missing: errors.append(f"{sid}: missing fields {sorted(missing)}")
        st = rec.get("source_type")
        if st not in SOURCE_TYPES: errors.append(f"{sid}: invalid source_type {st!r}")
        dup_of = rec.get("duplicate_of")
        if dup_of is not None:
            if dup_of == sid or dup_of not in records:
                errors.append(f"{sid}: duplicate_of {dup_of!r} must name another manifest record")
            elif records[dup_of].get("source_url") != rec.get("source_url"):
                errors.append(f"{sid}: duplicate_of source_url differs from {dup_of}")
        for f in ("card", "portrait"):
            v = rec.get(f)
            if v is None or v == "": continue
            m = REL_RE.match(v) if isinstance(v, str) else None
            if not m:
                errors.append(f"{sid}: {f} must be resolver-compatible relative images/<stable_id>.webp, external hotlinks rejected: {v!r}")
            elif m.group(1) != sid and m.group(1) != dup_of:
                errors.append(f"{sid}: {f} filename {m.group(1)!r} must equal stable ID or declared duplicate_of")
            if st not in APPROVED:
                errors.append(f"{sid}: {f} present but source_type {st!r} is not publication-approved")
        src = rec.get("source")
        if (rec.get("card") or rec.get("portrait") or st in APPROVED) and not (isinstance(src, str) and src.strip()):
            errors.append(f"{sid}: approved/image record requires source metadata")
        va = rec.get("verified_at")
        if va is not None:
            if not isinstance(va, str) or not DATE_RE.match(va):
                errors.append(f"{sid}: verified_at must be YYYY-MM-DD or null")
            else:
                try: date.fromisoformat(va)
                except ValueError: errors.append(f"{sid}: invalid verified_at date {va!r}")
        sha = rec.get("sha256")
        if sha is not None:
            if not isinstance(sha, str) or not SHA_RE.match(sha):
                errors.append(f"{sid}: sha256 must be 64 lowercase hex or null")
            else: sha_groups.setdefault(sha, []).append(sid)
        if dup_of in records and sha and records[dup_of].get("sha256") and sha != records[dup_of]["sha256"]:
            errors.append(f"{sid}: duplicate sha256 differs from {dup_of}")
        if st == "licensed":
            if not rec.get("portrait"): errors.append(f"{sid}: licensed record requires portrait path")
            for f in ("attribution", "licence", "licence_url", "source_url", "identity_evidence"):
                if not (isinstance(rec.get(f), str) and rec[f].strip()):
                    errors.append(f"{sid}: licensed record requires {f}")
            if not va: errors.append(f"{sid}: licensed record requires verified_at")
            exp = expected_licence_url(rec.get("licence") or "")
            if not exp: errors.append(f"{sid}: unrecognised licence {rec.get('licence')!r}")
            elif rec.get("licence_url") != exp:
                errors.append(f"{sid}: licence_url must be canonical deed {exp}")
            su = urlparse(rec.get("source_url") or "")
            if su.scheme != "https" or not su.netloc:
                errors.append(f"{sid}: source_url must be an https URL")
            if rec.get("identity_status") not in {"verified", "unverified"}:
                errors.append(f"{sid}: licensed identity_status must be verified or unverified")
            attr = rec.get("attribution") or ""
            if len(attr) > 120 or "http" in attr or "Unknown authorUnknown" in attr:
                errors.append(f"{sid}: attribution is not clean/readable")
            if index_text is not None and rec.get("portrait"):
                for label, needle in (("attribution", attr), ("licence deed link", rec.get("licence_url") or ""),
                                      ("source link", rec.get("source_url") or "")):
                    if needle and needle not in index_text and html.escape(needle) not in index_text:
                        errors.append(f"{sid}: credits missing {label} in index")
        if st == "ea_promo" and rec.get("identity_status") != "exact_featured_id":
            errors.append(f"{sid}: ea_promo identity_status must be exact_featured_id")
        if check_files and rec.get("portrait"):
            base = Path(images_dir) if images_dir else ROOT
            path = base / Path(rec["portrait"]).name if images_dir else base / rec["portrait"]
            if not path.is_file():
                errors.append(f"{sid}: portrait file missing: {path}")
            else:
                blob = path.read_bytes()
                if not blob: errors.append(f"{sid}: portrait file empty")
                if len(blob) > 60_000: warnings.append(f"{sid}: portrait {len(blob)} bytes exceeds 60KB target")
                dims = webp_dimensions(blob)
                if dims != (512, 640): errors.append(f"{sid}: portrait must be 512x640 WebP, parsed {dims}")
                if sha and hashlib.sha256(blob).hexdigest() != sha:
                    errors.append(f"{sid}: portrait sha256 mismatch")
    for sha, group in sha_groups.items():
        if len(group) > 1:
            roots = [x for x in group if not records[x].get("duplicate_of")]
            if len(roots) != 1:
                errors.append(f"duplicate sha256 {sha[:12]}… group {group} must declare duplicate_of down to one root")
    if index_text is not None:
        licensed = [r for r in records.values() if isinstance(r, dict) and r.get("source_type") == "licensed"]
        if licensed and "portrait-credits" not in index_text:
            errors.append("credits: portrait-credits section missing in index")
        if any("BY-SA" in (r.get("licence") or "") for r in licensed) and \
           "offered under the same respective CC BY-SA licence" not in index_text:
            errors.append("credits: CC BY-SA derivative notice missing in index")
        if "@media(max-width:700px){.portrait-credits ul{columns:1}}" not in index_text:
            errors.append("credits: mobile one-column rule missing in index")
    stats = {"players": len(ids), "records": len(records),
             "with_card": sum(1 for r in records.values() if isinstance(r, dict) and r.get("card")),
             "with_portrait": sum(1 for r in records.values() if isinstance(r, dict) and r.get("portrait")),
             "licensed": sum(1 for r in records.values() if isinstance(r, dict) and r.get("source_type") == "licensed")}
    return errors, warnings, stats

def _rec(**kw):
    r = {"card": None, "portrait": None, "source": "EA promo", "source_type": "ea_promo",
         "verified_at": None, "attribution": "EA", "licence": None, "licence_url": None,
         "source_url": None, "identity_status": "exact_featured_id",
         "identity_evidence": "exact ID", "duplicate_of": None, "sha256": None}
    r.update(kw); return r

def _licensed(sid="ronaldo-st-124", **kw):
    r = _rec(portrait=f"images/{sid}.webp", source="A via Wikimedia Commons, CC BY-SA 4.0",
             source_type="licensed", verified_at="2026-12-17", attribution="A",
             licence="CC BY-SA 4.0", licence_url="https://creativecommons.org/licenses/by-sa/4.0/",
             source_url="https://commons.wikimedia.org/wiki/File:X.jpg",
             identity_status="verified", identity_evidence="visual check", sha256="a" * 64)
    r.update(kw); return r

def self_test():
    import copy
    cases = []
    def case(name, records, should_fail=True, index=None):
        cases.append((name, {"_meta": {}, "records": records}, should_fail, index))
    case("valid ea_promo", {"bale-rw-124": _rec()}, False)
    case("valid licensed", {"ronaldo-st-124": _licensed()}, False)
    case("valid CC0 licensed", {"ronaldo-st-124": _licensed(
        licence="CC0", licence_url="https://creativecommons.org/publicdomain/zero/1.0/")}, False)
    case("valid CC BY 3.0 BR licensed", {"ronaldo-st-124": _licensed(
        licence="CC BY 3.0 BR", licence_url="https://creativecommons.org/licenses/by/3.0/br/")}, False)
    case("unknown id", {"nope-1": _rec()})
    case("bad source type", {"bale-rw-124": _rec(source_type="official")})
    case("external hotlink", {"ronaldo-st-124": _licensed(portrait="https://example.com/a.webp")})
    case("filename mismatch", {"ronaldo-st-124": _licensed(portrait="images/henry-st-124.webp")})
    case("declared duplicate reuse", {"ronaldo-st-124": _licensed(),
         "ronaldo-st-124-41": _licensed("ronaldo-st-124-41", portrait="images/ronaldo-st-124.webp",
                                        duplicate_of="ronaldo-st-124")}, False)
    case("undeclared duplicate hash", {"ronaldo-st-124": _licensed(),
         "ronaldo-st-124-41": _licensed("ronaldo-st-124-41")})
    case("unverified with portrait", {"bale-rw-124": _rec(source_type="unverified", portrait="images/bale-rw-124.webp")})
    case("missing licence", {"ronaldo-st-124": _licensed(licence=None)})
    case("wrong licence deed", {"ronaldo-st-124": _licensed(licence_url="https://example.com/")})
    case("missing identity evidence", {"ronaldo-st-124": _licensed(identity_evidence=None)})
    case("bad identity status", {"ronaldo-st-124": _licensed(identity_status="assumed")})
    case("dirty attribution", {"ronaldo-st-124": _licensed(attribution="https://profiles.example/123")})
    case("bad date", {"bale-rw-124": _rec(verified_at="17-12-2026")})
    case("missing field", {"bale-rw-124": {"card": None}})
    good_index = ('<details class="credit portrait-credits">A '
                  '<a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a> '
                  '<a href="https://commons.wikimedia.org/wiki/File:X.jpg">source</a> '
                  'offered under the same respective CC BY-SA licence</details>'
                  '<style>@media(max-width:700px){.portrait-credits ul{columns:1}}</style>')
    case("credits present", {"ronaldo-st-124": _licensed()}, False, good_index)
    case("credits missing", {"ronaldo-st-124": _licensed()}, True, "<html></html>")
    failures, players = [], ROOT / "data" / "players.json"
    for name, data, should_fail, index in cases:
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(data, f); path = f.name
        ipath = None
        if index is not None:
            with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False) as f:
                f.write(index); ipath = f.name
        errors, _, _ = validate(path, players, index_path=ipath)
        if bool(errors) != should_fail:
            failures.append(f"{name}: expected fail={should_fail}, errors={errors}")
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        f.write('{"_meta":{},"records":{"bale-rw-124":%s,"bale-rw-124":%s}}'
                % (json.dumps(_rec()), json.dumps(_rec()))); path = f.name
    errors, _, _ = validate(path, players)
    if not any("duplicate key" in e for e in errors):
        failures.append(f"duplicate key not detected: {errors}")
    # WebP header parser: synthetic VP8X 512x640
    blob = b"RIFF" + (22).to_bytes(4, "little") + b"WEBPVP8X" + (10).to_bytes(4, "little") \
        + b"\x00\x00\x00\x00" + (511).to_bytes(3, "little") + (639).to_bytes(3, "little")
    if webp_dimensions(blob) != (512, 640):
        failures.append(f"webp VP8X parse failed: {webp_dimensions(blob)}")
    return failures

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--images", default=str(ROOT / "data" / "images.json"))
    ap.add_argument("--players", default=str(ROOT / "data" / "players.json"))
    ap.add_argument("--index", default=str(ROOT / "index.html"),
                    help="index.html for credits check; pass empty string to skip")
    ap.add_argument("--images-dir", default=None,
                    help="directory containing portrait .webp files (for --check-files)")
    ap.add_argument("--check-files", action="store_true",
                    help="verify local portrait existence, 512x640 WebP header, size, sha256")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    errors, warnings, stats = validate(a.images, a.players,
                                       index_path=a.index or None,
                                       images_dir=a.images_dir, check_files=a.check_files)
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
