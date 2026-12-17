#!/usr/bin/env python3
"""Extract inline JS data from Sohag FC Database index.html WITHOUT executing JS.

Stdlib only. Locates `const NAME = <literal>` declarations, extracts the literal
with a balanced-bracket scanner (string-aware), then parses it with a small
recursive-descent parser for JSON-like JS literals (single/double-quoted strings,
unquoted object keys, numbers, true/false/null). Anything that is not a plain
literal is reported as not extracted, with the reason.

Field meanings for player arrays were verified from index.html itself:
  const P=[[...],...].map((a,i)=>({id:i,name:a[0],pos:a[1],ovr:a[2],pac:a[3],
    sho:a[4],pas:a[5],dri:a[6],def:a[7],phy:a[8],f2p:!!a[9],det:a[10]||0,
    shard:a[11]||0}));
GK note: for GK cards the six main stats are displayed as DIV/HAN/KIC/REF/SPD/POS
mapped onto pac/sho/pas/dri/def/phy respectively (see SIX() in index.html).
det = detailed sub-stats array (28 values outfield, 33 for GK incl. GK attrs)
or 0/absent when only estimated sub-stats are available.
"""
import hashlib, json, re, sys, unicodedata
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "index.html"
DATA = ROOT / "data"

# ---------- balanced-bracket scanner ----------
def scan_literal(src, start):
    """src[start] is '[' or '{'. Return (literal_text, end_index_exclusive)."""
    pairs = {"[": "]", "{": "}"}
    stack, i, n = [], start, len(src)
    while i < n:
        c = src[i]
        if c in "\"'`":  # string / template literal
            q, i = c, i + 1
            while i < n:
                if src[i] == "\\":
                    i += 2; continue
                if src[i] == q:
                    i += 1; break
                i += 1
            continue
        if c in pairs:
            stack.append(pairs[c])
        elif c in "]}":
            if not stack or stack.pop() != c:
                raise ValueError(f"unbalanced bracket at {i}")
            if not stack:
                return src[start:i + 1], i + 1
        i += 1
    raise ValueError("unterminated literal")

# ---------- JS-literal parser (no eval) ----------
class Lit:
    def __init__(self, s): self.s, self.i, self.n = s, 0, len(s)
    def ws(self):
        while self.i < self.n and self.s[self.i] in " \t\r\n":
            self.i += 1
    def peek(self):
        self.ws(); return self.s[self.i] if self.i < self.n else ""
    def parse(self):
        v = self.value(); self.ws()
        if self.i != self.n:
            raise ValueError(f"trailing content at {self.i}: {self.s[self.i:self.i+40]!r}")
        return v
    def value(self):
        c = self.peek()
        if c == "[": return self.array()
        if c == "{": return self.obj()
        if c in "\"'": return self.string()
        m = re.match(r"-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?", self.s[self.i:])
        if m:
            self.i += m.end()
            t = m.group(0)
            return float(t) if ("." in t or "e" in t or "E" in t) else int(t)
        for kw, val in (("true", True), ("false", False), ("null", None), ("undefined", None)):
            if self.s.startswith(kw, self.i):
                self.i += len(kw); return val
        raise ValueError(f"non-literal token at {self.i}: {self.s[self.i:self.i+40]!r}")
    def array(self):
        self.i += 1; out = []
        if self.peek() == "]": self.i += 1; return out
        while True:
            out.append(self.value())
            c = self.peek()
            if c == ",": self.i += 1; continue
            if c == "]": self.i += 1; return out
            raise ValueError(f"expected , or ] at {self.i}")
    def obj(self):
        self.i += 1; out = {}
        if self.peek() == "}": self.i += 1; return out
        while True:
            c = self.peek()
            if c in "\"'":
                k = self.string()
            else:
                m = re.match(r"[A-Za-z_$][\w$]*", self.s[self.i:])
                if not m: raise ValueError(f"bad object key at {self.i}")
                k = m.group(0); self.i += m.end()
            if self.peek() != ":": raise ValueError(f"expected : at {self.i}")
            self.i += 1
            out[k] = self.value()
            c = self.peek()
            if c == ",": self.i += 1; continue
            if c == "}": self.i += 1; return out
            raise ValueError(f"expected , or }} at {self.i}")
    def string(self):
        q = self.s[self.i]; self.i += 1; out = []
        while self.i < self.n:
            c = self.s[self.i]
            if c == "\\":
                nxt = self.s[self.i + 1]
                esc = {"n": "\n", "t": "\t", "r": "\r", "b": "\b", "f": "\f",
                       "/": "/", "\\": "\\", "'": "'", '"': '"'}
                if nxt == "u":
                    out.append(chr(int(self.s[self.i + 2:self.i + 6], 16))); self.i += 6
                elif nxt in esc:
                    out.append(esc[nxt]); self.i += 2
                else:
                    out.append(nxt); self.i += 2
                continue
            if c == q:
                self.i += 1; return "".join(out)
            out.append(c); self.i += 1
        raise ValueError("unterminated string")

def extract(src, name):
    m = re.search(rf"\bconst\s+{re.escape(name)}\s*=\s*", src)
    if not m:
        return None, "declaration not found"
    start = m.end()
    if start >= len(src) or src[start] not in "[{":
        return None, f"value is not an array/object literal (starts {src[start:start+30]!r})"
    try:
        text, _ = scan_literal(src, start)
        return Lit(text).parse(), None
    except Exception as e:  # noqa: BLE001 - report, don't crash whole run
        return None, str(e)

def slug(name, pos, ovr):
    base = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    base = re.sub(r"[^a-zA-Z0-9]+", "-", base).strip("-").lower()
    return f"{base}-{pos.lower()}-{ovr}"

def main():
    raw = INDEX.read_bytes()
    src = raw.decode("utf-8")
    sha = hashlib.sha256(raw).hexdigest()
    DATA.mkdir(exist_ok=True)

    wanted = ["P", "META", "INFO", "LABELS", "MAIN_SKILL", "ADV_SKILLS",
              "GK_ADV", "FORM", "ATTR", "REC_ADV"]
    got, failed = {}, {}
    for name in wanted:
        val, err = extract(src, name)
        if err: failed[name] = err
        else: got[name] = val
    for req in ("P", "META", "INFO"):
        if req not in got:
            print(f"FATAL: {req} not extracted: {failed.get(req)}"); return 1

    labels = got.get("LABELS") or []
    players, seen_slug = [], Counter()
    for idx, a in enumerate(got["P"]):
        rec = {"legacy_index": idx}
        if isinstance(a, list) and len(a) >= 9:
            rec.update(name=a[0], pos=a[1], ovr=a[2], pac=a[3], sho=a[4],
                       pas=a[5], dri=a[6], **{"def": a[7]}, phy=a[8],
                       f2p=bool(a[9]) if len(a) > 9 else False,
                       substats=a[10] if len(a) > 10 and a[10] else None,
                       shard=a[11] if len(a) > 11 and a[11] else 0)
            s = slug(str(a[0]), str(a[1]), a[2])
            seen_slug[s] += 1
            rec["id"] = s if seen_slug[s] == 1 else f"{s}-{idx}"
        else:
            rec.update(raw=a, id=f"invalid-{idx}")
        players.append(rec)

    def dump(fname, obj):
        p = DATA / fname
        p.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
        return p

    files = {}
    files["players.json"] = dump("players.json", {
        "_meta": {"source": "index.html const P", "field_notes":
                  "pac/sho/pas/dri/def/phy; for GK displayed as DIV/HAN/KIC/REF/SPD/POS. "
                  "substats null = estimated in UI. shard 0 = no verified shard cost. "
                  "legacy_index = original array order (share-link compatibility). "
                  "id = slug name-pos-ovr; duplicates suffixed with legacy_index."},
        "players": players})
    files["meta.json"] = dump("meta.json", got["META"])
    files["info.json"] = dump("info.json", got["INFO"])
    if labels: files["labels.json"] = dump("labels.json", labels)
    skills = {k: got[k] for k in ("MAIN_SKILL", "ADV_SKILLS", "GK_ADV", "ATTR", "REC_ADV") if k in got}
    if skills: files["skills.json"] = dump("skills.json", skills)
    if "FORM" in got: files["formations.json"] = dump("formations.json", got["FORM"])

    # ---------- integrity checks ----------
    pos_counts = Counter(p.get("pos") for p in players)
    key_counts = Counter(f"{p.get('name')}|{p.get('pos')}|{p.get('ovr')}" for p in players)
    dup_keys = {k: c for k, c in key_counts.items() if c > 1}
    slug_dups = {k: c for k, c in seen_slug.items() if c > 1}
    invalid = [p["legacy_index"] for p in players if "raw" in p]
    bad_fields = []
    for p in players:
        if "raw" in p: continue
        for f in ("name", "pos"):
            if not isinstance(p[f], str) or not p[f]: bad_fields.append((p["legacy_index"], f))
        for f in ("ovr", "pac", "sho", "pas", "dri", "def", "phy"):
            if not isinstance(p[f], (int, float)): bad_fields.append((p["legacy_index"], f))
    sub_len = Counter(len(p["substats"]) if p.get("substats") else 0 for p in players)
    gk_sub = Counter(len(p["substats"]) if p.get("substats") else 0
                     for p in players if p.get("pos") == "GK")
    meta, info = got["META"], got["INFO"]
    pkeys = set(key_counts)
    shard_n = sum(1 for p in players if p.get("shard"))
    f2p_n = sum(1 for p in players if p.get("f2p"))
    alt_n = sum(1 for v in meta.values() if isinstance(v, dict) and v.get("alt"))
    nat_n = sum(1 for v in meta.values() if isinstance(v, dict) and v.get("nat"))
    prog_n = sum(1 for v in meta.values() if isinstance(v, dict) and v.get("prog"))
    extracted_at = datetime.now(timezone.utc).isoformat()

    manifest = {
        "extracted_at_utc": extracted_at, "source_file": "index.html",
        "source_sha256": sha, "source_bytes": len(raw),
        "live_commit_at_extraction": "a9a4af7",
        "counts": {"players": len(players), "by_position": dict(sorted(pos_counts.items())),
                   "meta_keys": len(meta), "info_keys": len(info),
                   "labels": len(labels), "shard_cost_known": shard_n, "f2p_tagged": f2p_n,
                   "with_substats": sum(1 for p in players if p.get("substats")),
                   "duplicate_name_pos_ovr_keys": len(dup_keys)},
        "extracted": sorted(got), "not_extracted": failed,
        "files": {k: v.stat().st_size for k, v in files.items()},
    }
    files["manifest.json"] = dump("manifest.json", manifest)

    lines = [
        "# Sohag FC Database — Data Integrity Report", "",
        f"- Extracted: {extracted_at} (UTC) from `index.html` (sha256 `{sha}`, {len(raw)} bytes)",
        f"- Live commit at extraction: `a9a4af7`", "",
        "## Counts", "",
        f"- Total players: **{len(players)}** (expected 2371: {'OK' if len(players)==2371 else 'MISMATCH'})",
        "- By position: " + ", ".join(f"{k} {v}" for k, v in sorted(pos_counts.items())),
        f"- META keys: {len(meta)} | INFO keys: {len(info)} | LABELS: {len(labels)}",
        f"- With exact sub-stats: {sum(1 for p in players if p.get('substats'))} "
        f"(lengths: {dict(sorted(sub_len.items()))}; GK lengths: {dict(sorted(gk_sub.items()))})",
        f"- Shard cost known: {shard_n} | F2P-tagged: {f2p_n}",
        f"- META coverage: nation {nat_n}, program {prog_n}, alt positions {alt_n}", "",
        "## Duplicates & validity", "",
        f"- Duplicate name|pos|ovr keys: **{len(dup_keys)}**"
        + (": " + "; ".join(f"{k} ×{c}" for k, c in sorted(dup_keys.items())) if dup_keys else ""),
        f"- Duplicate slugs (id suffixed with legacy_index): {len(slug_dups)}"
        + (": " + "; ".join(f"{k} ×{c}" for k, c in sorted(slug_dups.items())) if slug_dups else ""),
        f"- Structurally invalid player rows: {len(invalid)} {invalid[:20]}",
        f"- Missing/invalid required fields: {len(bad_fields)} {bad_fields[:20]}",
        f"- META keys not matching any player: {len(set(meta)-pkeys)} {sorted(set(meta)-pkeys)[:20]}",
        f"- INFO keys not matching any player: {len(set(info)-pkeys)} {sorted(set(info)-pkeys)[:20]}",
        f"- Players with META entry: {len(pkeys & set(meta))} / {len(players)}",
        f"- Players with INFO entry: {len(pkeys & set(info))} / {len(players)}", "",
        "## Extraction coverage", "",
        f"- Extracted: {', '.join(sorted(got))}",
        f"- Not extracted: {failed if failed else 'none'}",
        "- Not attempted (not plain data literals / not needed Phase 1): PHOTOS "
        "(base64 images), GRADS, REC_WHY, SUBCATS/GKCATS/EST_* (UI grouping/estimate "
        "constants), all functions and HTML-embedded content (codes, events, drafts "
        "text live partly in markup/render code).", "",
        "## Uncertainties", "",
        "- GK main stats reuse pac/sho/pas/dri/def/phy slots, displayed DIV/HAN/KIC/REF/SPD/POS.",
        "- substats: 28 values outfield; GK arrays are longer (33, incl. GK attributes). "
        "Order follows LABELS; GK indices 28-32 are GK Diving/Handling/Kicking/Reflexes/Positioning.",
        "- shard=0 means no verified cost recorded, not free. f2p flag is as recorded in source.",
        "- Duplicate name|pos|ovr rows are distinct cards in source; slug id alone is not "
        "unique for them, hence legacy_index suffix. legacy_index is the share-link key today.",
    ]
    (DATA / "INTEGRITY_REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=1))
    return 0

if __name__ == "__main__":
    sys.exit(main())
