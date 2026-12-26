"""Local evidence-first stock classification. No scraping, network calls, or published member lists."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
from collections import defaultdict
from datetime import date
from math import isfinite
from pathlib import Path

from rotation import ROOT, MARKET, load_groups

EVIDENCE_FIELDS = ["symbol","activity_summary","revenue_pct","period_end","source_type","source_ref",
                   "verified_on","rights_basis","rights_note"]
REVIEW_FIELDS = ["symbol","primary_group","themes","review_status","reviewed_on","reviewer","reason"]
SUGGEST_FIELDS = ["symbol","suggested_primary","suggested_themes","status","matched_revenue_pct",
                  "period_end","evidence_rows","notes"]
SOURCE_TYPES = {"issuer_filing","issuer_website","own_research","authorized_data","fictional_demo"}
RIGHTS_BASES = {"own_factual_summary","authorized_local_use","fictional_demo"}
DISCLAIMER = "Local rights declarations and analyst reviews are not independent legal or factual verification."
RULES_PATH = ROOT / "data/classification_rules.csv"


def read_csv(path, required):
    with Path(path).open(encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        missing=set(required)-set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"Missing columns in {path}: {', '.join(sorted(missing))}")
        rows=[]
        for row in reader:
            if None in row:
                raise ValueError(f"Unexpected extra fields in {path} at line {reader.line_num}")
            rows.append({k:(v or "").strip() for k,v in row.items()})
        return rows


def normalize(s):
    return " ".join(re.findall(r"[a-z0-9]+",s.lower()))


def contains(activity, term):
    return f" {normalize(term)} " in f" {normalize(activity)} "


def load_rules(groups, path=RULES_PATH):
    rules={}
    ids={g.id for g in groups}
    for row in read_csv(path,["group_id","activity_terms"]):
        gid=row["group_id"].zfill(2)
        terms=tuple(t.strip() for t in row["activity_terms"].split("|") if t.strip())
        if gid in rules or gid not in ids or not terms or not all(normalize(t) for t in terms):
            raise ValueError(f"Invalid or duplicate rule: {gid}")
        rules[gid]=terms
    if set(rules)!=ids:
        raise ValueError("Classification rules must cover all industry group IDs")
    return rules


def validate_evidence(path):
    by_symbol=defaultdict(list)
    seen=set()
    for row in read_csv(path,EVIDENCE_FIELDS):
        sym=row["symbol"]
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._&-]{0,39}",sym) or sym in MARKET:
            raise ValueError(f"Invalid company symbol: {sym!r}")
        for key in ("activity_summary","source_ref","rights_note"):
            if not row[key]:
                raise ValueError(f"{sym}: missing {key}")
        if row["source_type"] not in SOURCE_TYPES or row["rights_basis"] not in RIGHTS_BASES:
            raise ValueError(f"{sym}: unsupported source or rights basis; do not use unlicensed lists")
        is_demo=row["source_type"]=="fictional_demo"
        if is_demo != (row["rights_basis"]=="fictional_demo") or is_demo != sym.startswith("DEMO_"):
            raise ValueError(f"{sym}: fictional demo records must use DEMO_ symbols and demo rights/source")
        period=date.fromisoformat(row["period_end"])
        verified=date.fromisoformat(row["verified_on"])
        if verified<period:
            raise ValueError(f"{sym}: verification date precedes reporting period")
        pct=float(row["revenue_pct"]) if row["revenue_pct"] else None
        if pct is not None and (not isfinite(pct) or not 0<=pct<=100):
            raise ValueError(f"{sym}: revenue share must be within 0–100 or blank")
        row["revenue_pct"]=pct
        key=(sym,normalize(row["activity_summary"]),row["period_end"])
        if key in seen:
            raise ValueError(f"{sym}: duplicate activity/period")
        seen.add(key)
        by_symbol[sym].append(row)
    for sym,rows in by_symbol.items():
        if len({r["period_end"] for r in rows})!=1:
            raise ValueError(f"{sym}: use one consistent reporting period")
        known=[r["revenue_pct"] for r in rows if r["revenue_pct"] is not None]
        if sum(known)>100.5:
            raise ValueError(f"{sym}: segment shares exceed 100%; use non-overlapping revenue segments")
    return dict(by_symbol)


def suggest(by_symbol, groups, rules):
    primary={g.id for g in groups if g.kind=="primary"}
    themes={g.id for g in groups if g.kind=="theme"}
    suggestions=[]
    for sym, rows in sorted(by_symbol.items()):
        scores=defaultdict(float)
        theme_matches=set()
        ambiguous=False
        missing=False
        for row in rows:
            matches=[gid for gid,terms in rules.items() if any(contains(row["activity_summary"],t) for t in terms)]
            theme_matches.update(set(matches)&themes)
            candidates=set(matches)&primary
            pct=row["revenue_pct"]
            if pct is None:
                missing=True
            if len(candidates)>1:
                ambiguous=True
            if len(candidates)==1 and pct is not None:
                scores[next(iter(candidates))]+=pct
        top=sorted(scores.items(),key=lambda pair:(-pair[1],pair[0]))
        best,pct=top[0] if top else ("",0)
        total=sum(r["revenue_pct"] or 0 for r in rows)
        complete=not missing and 99.5<=total<=100.5
        if not complete:
            status="REVIEW_INCOMPLETE_REVENUE"
        elif ambiguous:
            status="REVIEW_AMBIGUOUS_ACTIVITY"
        elif pct<=50:
            status="REVIEW_DIVERSIFIED_OR_UNMATCHED"
        else:
            status="SUGGESTION_ONLY"
        suggested=best if status=="SUGGESTION_ONLY" else ""
        suggestions.append({"symbol":sym,"suggested_primary":suggested,"suggested_themes":"|".join(sorted(theme_matches)),
                            "status":status,"matched_revenue_pct":round(pct,4),"period_end":rows[0]["period_end"],
                            "evidence_rows":len(rows),
                            "notes":"Keyword match only; human reviewer must confirm business activity, rights and theme relevance."})
    return suggestions


def write_csv(path, fields, rows):
    # Keep analyst inputs local. Escape formula prefixes in arbitrary text for spreadsheet users.
    def safe(v):
        return "'"+v if isinstance(v,str) and v.startswith(("=","+","-","@","\t","\r")) else v
    with Path(path).open("w",encoding="utf-8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({k:safe(row.get(k,"")) for k in fields})


def local_output(path):
    """Require new artifacts in the ignored local private_data folder."""
    path=Path(path).resolve()
    parent=(ROOT/"private_data").resolve()
    if path==parent or parent not in path.parents:
        raise ValueError("Write generated company data only below the repository's ignored private_data/ folder")
    path.mkdir(parents=True,exist_ok=True)
    return path


def build_mapping(evidence,reviews,groups):
    kinds={g.id:g.kind for g in groups}
    out,audit,omitted=[],[],[]
    seen=set()
    for row in reviews:
        sym=row["symbol"]
        if sym in seen or sym not in evidence:
            raise ValueError(f"{sym}: duplicate review or no source evidence")
        seen.add(sym)
        status=row["review_status"]
        if status not in ("approved","pending","excluded"):
            raise ValueError(f"{sym}: invalid review status")
        if status!="approved":
            omitted.append({"symbol":sym,"reason":f"Review status: {status}"})
            continue
        primary=row["primary_group"].zfill(2)
        themes=tuple(dict.fromkeys(t.strip().zfill(2) for t in row["themes"].split("|") if t.strip()))
        if kinds.get(primary)!="primary" or any(kinds.get(t)!="theme" for t in themes):
            raise ValueError(f"{sym}: exactly one valid primary and only valid theme IDs required")
        if not row["reviewer"] or not row["reason"]:
            raise ValueError(f"{sym}: approved decision requires reviewer and rationale")
        reviewed=date.fromisoformat(row["reviewed_on"])
        if reviewed<max(date.fromisoformat(r["verified_on"]) for r in evidence[sym]):
            raise ValueError(f"{sym}: review predates evidence verification")
        out.append({"symbol":sym,"primary_group":primary,"themes":"|".join(themes)})
        audit.append({"symbol":sym,"primary_group":primary,"themes":list(themes),
                      "review_status":"approved","reviewed_on":row["reviewed_on"],"reviewer":row["reviewer"],
                      "reason":row["reason"],"evidence":evidence[sym],"disclaimer":DISCLAIMER})
    for sym in sorted(set(evidence)-seen):
        omitted.append({"symbol":sym,"reason":"No review decision"})
    return sorted(out,key=lambda r:r["symbol"]),sorted(audit,key=lambda r:r["symbol"]),omitted


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage",choices=("suggest","build"))
    p.add_argument("--evidence",type=Path,required=True)
    p.add_argument("--reviews",type=Path,help="Required for build")
    p.add_argument("--out",type=Path,default=ROOT/"private_data/classification")
    args=p.parse_args()
    groups=load_groups()
    evidence=validate_evidence(args.evidence)
    rules=load_rules(groups)
    out=local_output(args.out)
    if args.stage=="suggest":
        suggestions=suggest(evidence,groups,rules)
        draft=out/"reviews.draft.csv"
        if draft.exists():
            raise FileExistsError(f"Review draft already exists; choose new output folder or preserve the original draft first: {draft}")
        write_csv(out/"suggestions.csv",SUGGEST_FIELDS,suggestions)
        # Never preapprove an automatic suggestion. Leave review decision pending.
        review=[{"symbol":r["symbol"],"primary_group":r["suggested_primary"],"themes":r["suggested_themes"],
                 "review_status":"pending","reviewed_on":"","reviewer":"","reason":""} for r in suggestions]
        write_csv(draft,REVIEW_FIELDS,review)
        print(f"{len(suggestions)} local suggestions; review every candidate. {draft}")
    else:
        if args.reviews is None:
            p.error("--reviews is required for build")
        mapping,audit,omitted=build_mapping(evidence,read_csv(args.reviews,REVIEW_FIELDS),groups)
        # Build files are local-only; these declarations record user's reviews but do not certify rights.
        write_csv(out/"memberships.csv",["symbol","primary_group","themes"],mapping)
        write_csv(out/"excluded.csv",["symbol","reason"],omitted)
        meta={"disclaimer":DISCLAIMER,"evidence_sha256":hashlib.sha256(args.evidence.read_bytes()).hexdigest(),
              "reviews_sha256":hashlib.sha256(args.reviews.read_bytes()).hexdigest(),
              "rules_sha256":hashlib.sha256(RULES_PATH.read_bytes()).hexdigest(),"approved":audit}
        (out/"audit.json").write_text(json.dumps(meta,indent=2,ensure_ascii=False),encoding="utf-8")
        print(f"{len(mapping)} reviewed mappings built, {len(omitted)} withheld; {out/'memberships.csv'}")
        print(DISCLAIMER)


if __name__=="__main__":
    main()
