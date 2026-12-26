"""Sector Rotation Engine v0.2: transparent, offline, benchmark-aligned research."""
from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
from datetime import date, timedelta
from math import isfinite, sin, ceil
from pathlib import Path
from random import Random
from statistics import mean, median

ROOT = Path(__file__).resolve().parent
PERIODS = {"1D": 1, "1W": 5, "1M": 21, "3M": 63, "6M": 126, "1Y": 252}
MARKET = {
    "NIFTY50": "Nifty 50", "NIFTY500": "Nifty 500 (CNX 500)",
    "BANKNIFTY": "Bank Nifty", "NIFTYMIDCAP150": "Nifty Midcap 150",
    "NIFTYSMALLCAP250": "Nifty Smallcap 250", "NIFTYMICROCAP250": "Nifty Microcap 250",
}


@dataclass(frozen=True)
class Group:
    id: str
    category: str
    name: str
    kind: str


@dataclass(frozen=True)
class Membership:
    primary: str
    themes: tuple[str, ...] = ()


@dataclass(frozen=True)
class Bar:
    close: float
    volume: float | None = None


def load_groups(path=ROOT / "data/industry_groups.csv"):
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        rows = [Group(**row) for row in csv.DictReader(f)]
    if len({g.id for g in rows}) != len(rows) or any(g.kind not in ("primary", "theme") for g in rows):
        raise ValueError("Group IDs must be unique; kind must be primary or theme")
    return rows


def load_memberships(path, groups):
    kinds = {g.id: g.kind for g in groups}
    out = {}
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not {"symbol", "primary_group"} <= set(reader.fieldnames or []):
            raise ValueError("Membership CSV needs symbol,primary_group,themes (optional)")
        for row in reader:
            sym, primary = row["symbol"].strip(), row["primary_group"].strip().zfill(2)
            themes = tuple(dict.fromkeys(v.strip().zfill(2) for v in (row.get("themes") or "").split("|") if v.strip()))
            if not sym or sym in out or kinds.get(primary) != "primary" or any(kinds.get(t) != "theme" for t in themes):
                raise ValueError(f"Invalid or duplicate membership: {row}")
            out[sym] = Membership(primary, themes)
    return out


def load_bars(path):
    out = {}
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not {"date", "symbol", "close"} <= set(reader.fieldnames or []):
            raise ValueError("Price CSV needs date,symbol,close; volume is optional")
        for line, row in enumerate(reader, 2):
            sym, d = row["symbol"].strip(), date.fromisoformat(row["date"].strip())
            close = float(row["close"])
            raw = (row.get("volume") or "").strip()
            volume = float(raw) if raw else None
            if not sym or not isfinite(close) or close <= 0 or (volume is not None and (not isfinite(volume) or volume < 0)):
                raise ValueError(f"Invalid price or volume on line {line}")
            series = out.setdefault(sym, {})
            if d in series:
                raise ValueError(f"Duplicate observation on line {line}: {sym} {d}")
            series[d] = Bar(close, volume)
    return out


def ret(values, n, end=None):
    end = len(values) - 1 if end is None else end
    if end < n:
        return None
    return 100 * (values[end] / values[end - n] - 1)


def relative(values, benchmark, n, end=None):
    end = len(values) - 1 if end is None else end
    if end < n:
        return None
    return 100 * ((values[end] / values[end - n]) / (benchmark[end] / benchmark[end - n]) - 1)


def phase(strength, momentum):
    if strength is None or momentum is None:
        return "Insufficient history"
    if strength >= 0:
        return "Leading" if momentum >= 0 else "Weakening"
    return "Improving" if momentum >= 0 else "Lagging"


def basket(closes):
    """Equal-weight daily rebalanced index, base 100, excluding transaction costs."""
    if not closes:
        return []
    levels = [100.0]
    for i in range(1, len(closes[0])):
        levels.append(levels[-1] * mean(v[i] / v[i-1] for v in closes))
    return levels


def daily_rotation(values, benchmark, end):
    rs = relative(values, benchmark, 21, end)
    prior = relative(values, benchmark, 21, end-5)
    momentum = None if rs is None or prior is None else rs-prior
    return rs, momentum, phase(rs, momentum)


def volume_ratio(bars):
    if len(bars) < 21 or any(b.volume is None for b in bars[-21:]):
        return None
    baseline = mean(b.volume for b in bars[-21:-1])
    return bars[-1].volume / baseline if baseline else None


def analyze(groups, memberships, prices, benchmark_id="NIFTY500", min_members=2, min_coverage=.8):
    if benchmark_id not in prices:
        raise ValueError(f"Missing benchmark: {benchmark_id}")
    if any(s in MARKET or s == benchmark_id for s in memberships):
        raise ValueError("Market index or benchmark symbols cannot be stock constituents")
    if min_members < 1 or not 0 < min_coverage <= 1:
        raise ValueError("min_members must be positive; coverage must be in (0, 1]")
    days = sorted(prices[benchmark_id])[-253:]
    if len(days) < 2:
        raise ValueError("Benchmark needs at least two sessions; use 253 for all metrics")
    benchmark = [prices[benchmark_id][d].close for d in days]
    aligned = {s: [prices[s][d] for d in days] for s in memberships
               if s in prices and all(d in prices[s] for d in days)}
    closes = {s: [b.close for b in v] for s, v in aligned.items()}
    members = {g.id: [] for g in groups}
    for s, m in memberships.items():
        for gid in (m.primary, *m.themes):
            members[gid].append(s)
    rows, history = [], []
    for g in groups:
        mapped = sorted(members[g.id])
        eligible = [s for s in mapped if s in aligned]
        total, count = len(mapped), len(eligible)
        coverage = count / total if total else 0
        status = "Ready" if total and count >= min_members and coverage >= min_coverage else "Insufficient coverage"
        row = {"id": g.id, "category": g.category, "name": g.name, "kind": g.kind,
               "mapped": total, "eligible": count, "coverage": coverage * 100,
               "excluded": [s for s in mapped if s not in aligned], "status": status,
               "rank": None, "score": None, "phase": "No data", "momentum_pp": None,
               "returns": {k: None for k in PERIODS}, "relative": {k: None for k in PERIODS},
               "breadth": {str(n): None for n in (20, 50, 200)}, "volume_ratio": None,
               "volume_eligible": 0, "volume_surge_pct": None, "leaders": [],
               "levels": [], "ratio": [], "trail": []}
        if status == "Ready":
            levels = basket([closes[s] for s in eligible])
            row["levels"] = levels
            row["ratio"] = [100 * (v / b) / (levels[0] / benchmark[0]) for v,b in zip(levels, benchmark)]
            row["returns"] = {k: ret(levels, n) for k,n in PERIODS.items()}
            row["relative"] = {k: relative(levels, benchmark, n) for k,n in PERIODS.items()}
            rs, mom, p = daily_rotation(levels, benchmark, len(days)-1)
            row["momentum_pp"], row["phase"] = mom, p
            rs_map = row["relative"]
            if all(rs_map[k] is not None for k in ("1W","1M","3M")):
                row["score"] = .2*rs_map["1W"] + .4*rs_map["1M"] + .4*rs_map["3M"]
            for n in (20,50,200):
                if len(days) >= n:
                    row["breadth"][str(n)] = 100 * mean(closes[s][-1] > mean(closes[s][-n:]) for s in eligible)
            volumes = {s: volume_ratio(aligned[s]) for s in eligible}
            known = [v for v in volumes.values() if v is not None]
            row["volume_eligible"] = len(known)
            if known:
                row["volume_ratio"] = median(known)
                row["volume_surge_pct"] = 100*mean(v >= 1.5 for v in known)
            leaders = [{"symbol": s, "rs_3M": relative(closes[s], benchmark, 63),
                        "return_3M": ret(closes[s],63), "volume_ratio": volumes[s]} for s in eligible]
            row["leaders"] = sorted((l for l in leaders if l["rs_3M"] is not None),
                                    key=lambda l:(-l["rs_3M"],l["symbol"]))[:5]
            for end in range(26,len(days)):
                strength, momentum, p = daily_rotation(levels, benchmark, end)
                entry = {"date": days[end].isoformat(), "group_id": g.id, "strength": strength,
                         "momentum_pp": momentum, "phase": p}
                history.append(entry)
                row["trail"].append(entry)
        rows.append(row)
    # Themes can overlap primary groups. Rank separately to prevent duplicate breadth totals
    # and avoid interpreting overlapping baskets as unique capital allocation.
    for kind in ("primary", "theme"):
        ranked = sorted((r for r in rows if r["kind"] == kind and r["score"] is not None),
                        key=lambda r: (-r["score"],r["id"]))
        for i,r in enumerate(ranked,1):
            r["rank"] = i
    rows.sort(key=lambda r:(r["kind"] != "primary", r["rank"] is None, r["rank"] or 0, r["id"]))
    overview = []
    for sym, name in dict(MARKET, **({benchmark_id: benchmark_id} if benchmark_id not in MARKET else {})).items():
        series = prices.get(sym,{})
        if all(d in series for d in days):
            values = [series[d].close for d in days]
            overview.append({"symbol":sym,"name":name, "values":[100*v/values[0] for v in values],
                             "returns":{k:ret(values,n) for k,n in PERIODS.items()}})
        else:
            overview.append({"symbol":sym,"name":name,"values":[],
                             "returns":{k:None for k in PERIODS}})
    return rows, overview, history, days


def synthetic(groups, sessions=275):
    """Synthetic demo: five fictional companies per primary group; no actual prices."""
    rng = Random(20261227)
    days, d = [], date(2025,11,17)
    while len(days)<sessions:
        if d.weekday()<5:
            days.append(d)
        d += timedelta(days=1)
    memberships, prices = {}, {}
    theme_sources = {"16":{"10","11","14","22"}, "21":{"19","20"},
                     "25":{"23","24","45"}, "55":{"44","45","46","48","56"}}
    for j,sym in enumerate(MARKET):
        p=1000.; values={}
        for i,d in enumerate(days):
            p *= 1+.0006+j*.00005+.0004*sin(i/7)+rng.uniform(-.0015,.0015)
            values[d]=Bar(p)
        prices[sym]=values
    for g in groups:
        if g.kind != "primary":
            continue
        gi=int(g.id)
        for j in range(5):
            sym=f"DEMO_{g.id}_{j+1:02}"
            themes=tuple(t for t, sources in theme_sources.items() if g.id in sources and j in (0,1,2))
            memberships[sym]=Membership(g.id,themes)
            p=100+j*12+gi; values={}
            for i,d in enumerate(days):
                trend=.0005+.0012*sin(gi*.52)+.002*sin(i/36+gi*.41)+.00013*j
                p*=1+trend+rng.uniform(-.009,.009)
                v=(10000+gi*230+j*2000)*(1+rng.random()*.8)
                if i==len(days)-1 and (gi+j)%5==0:
                    v*=1.9
                values[d]=Bar(round(p,4),round(v))
            prices[sym]=values
    return memberships,prices


def export_csv(rows, history, overview, out):
    out.mkdir(parents=True,exist_ok=True)
    fields=["id","category","name","kind","status","rank","score","phase","momentum_pp",
            "mapped","eligible","coverage","volume_eligible","volume_ratio","volume_surge_pct"]
    metrics=[f"{p}_{k}" for p in ("return","rs") for k in PERIODS]+[f"above_{n}dma_pct" for n in (20,50,200)]
    def rounded(v):
        return round(v,4) if isinstance(v,float) else v
    def write(name, fieldnames, records):
        # Prevent formula interpretation for user-supplied text in spreadsheet software.
        def safe(v):
            return "'" + v if isinstance(v,str) and v.startswith(("=","+","-","@","\t","\r")) else rounded(v)
        with (out/name).open("w",encoding="utf-8",newline="") as f:
            w=csv.DictWriter(f,fieldnames=fieldnames); w.writeheader()
            for record in records:
                w.writerow({k:safe(record.get(k)) for k in fieldnames})
    flat=[]
    for r in rows:
        rec={k:r[k] for k in fields}
        rec.update({f"return_{k}":v for k,v in r["returns"].items()})
        rec.update({f"rs_{k}":v for k,v in r["relative"].items()})
        rec.update({f"above_{n}dma_pct":v for n,v in r["breadth"].items()})
        flat.append(rec)
    write("rankings.csv",fields+metrics,flat)
    write("rotation_history.csv",["date","group_id","strength","momentum_pp","phase"],history)
    write("leaders.csv",["group_id","symbol","rs_3M","return_3M","volume_ratio"],
          (dict(l,group_id=r["id"]) for r in rows for l in r["leaders"]))
    write("market_overview.csv",["symbol","name",*PERIODS],(dict(symbol=o["symbol"],name=o["name"],**o["returns"]) for o in overview))
    write("coverage.csv",["group_id","excluded_symbol"],
          ({"group_id":r["id"],"excluded_symbol":s} for r in rows for s in r["excluded"]))


def main():
    from rotation_report import render
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--prices",type=Path)
    p.add_argument("--memberships",type=Path)
    p.add_argument("--benchmark",default="NIFTY500")
    p.add_argument("--min-members",type=int,default=2)
    p.add_argument("--min-coverage",type=float,default=.8)
    p.add_argument("--out",type=Path,default=Path("output"))
    args=p.parse_args()
    if bool(args.prices)!=bool(args.memberships):
        p.error("Supply both --prices and --memberships; omit both for synthetic demo")
    groups=load_groups()
    if args.prices:
        memberships=load_memberships(args.memberships,groups)
        prices=load_bars(args.prices)
        label="USER-SUPPLIED DATA — accuracy and licensing not independently verified"
    else:
        memberships,prices=synthetic(groups)
        label="SYNTHETIC DEMO — all companies, prices and volumes fictional"
    rows,overview,history,days=analyze(groups,memberships,prices,args.benchmark,args.min_members,args.min_coverage)
    export_csv(rows,history,overview,args.out)
    render(rows,overview,days,args.benchmark,label,args.out/"dashboard.html")
    print(f"{sum(r['status']=='Ready' for r in rows)}/{len(rows)} industry groups have coverage; {len(days)} benchmark sessions; open {args.out/'dashboard.html'}")


if __name__=="__main__":
    main()
