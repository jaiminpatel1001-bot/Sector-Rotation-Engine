"""Transparent sector rotation research using aligned daily closing values."""
import argparse
import csv
import math
from datetime import date
from html import escape
from pathlib import Path

PERIODS = {'1D': 1, '1W': 5, '1M': 21, '3M': 63}

def load_prices(path):
    series = {}
    with open(path, newline='', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        if not {'date','symbol','close'} <= set(reader.fieldnames or []):
            raise ValueError('CSV must contain date,symbol,close')
        for row in reader:
            day = date.fromisoformat(row['date'].strip())
            name = row['symbol'].strip()
            close = float(row['close'])
            if not name or not math.isfinite(close) or close <= 0:
                raise ValueError(f'Invalid observation: {row}')
            values = series.setdefault(name, {})
            if day in values:
                raise ValueError(f'Duplicate observation: {name} {day}')
            values[day] = close
    return series

def analyze(series, benchmark, sectors=None):
    if benchmark not in series:
        raise ValueError(f'Benchmark {benchmark} missing')
    b = series[benchmark]
    dates = sorted(b)
    if len(dates) < 64:
        raise ValueError('At least 64 benchmark sessions required')
    days = dates[-64:]
    rows, skipped = [], []
    for name in sorted(sectors if sectors is not None else set(series)-{benchmark}):
        if name == benchmark:
            continue
        s = series.get(name, {})
        if any(d not in s for d in days):
            skipped.append(name)
            continue
        returns = {label: 100*(s[days[-1]]/s[days[-1-n]]-1) for label,n in PERIODS.items()}
        relative = {label: 100*((s[days[-1]]/s[days[-1-n]])/(b[days[-1]]/b[days[-1-n]])-1) for label,n in PERIODS.items()}
        # Relative strength = 21-session relative return. Momentum = change in that metric over five sessions.
        prior = 100*((s[days[-6]]/s[days[-27]])/(b[days[-6]]/b[days[-27]])-1)
        strength = relative['1M']
        momentum = strength-prior
        phase = ('Leading' if momentum >= 0 else 'Weakening') if strength >= 0 else ('Improving' if momentum >= 0 else 'Lagging')
        score = .2*relative['1W'] + .4*relative['1M'] + .4*relative['3M']
        rows.append({'symbol':name, **{f'return_{k}':v for k,v in returns.items()}, **{f'rs_{k}':v for k,v in relative.items()}, 'momentum_pp':momentum,'phase':phase,'score':score})
    rows.sort(key=lambda r: (-r['score'], r['symbol']))
    for i,r in enumerate(rows,1): r['rank']=i
    return rows, skipped, days[-1]

def write_csv(rows, path):
    fields = ['rank','symbol','phase','score','momentum_pp'] + [f'{p}_{k}' for p in ('return','rs') for k in PERIODS]
    with open(path,'w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader()
        for row in rows:
            w.writerow({k: round(v,4) if isinstance(v,float) else v for k,v in row.items()})

def dashboard(rows, skipped, asof, benchmark, series, label, output):
    colors={'Leading':'#5ee6ac','Weakening':'#f8ca72','Lagging':'#ff8293','Improving':'#78baff'}
    maxx=max([1]+[abs(r['rs_1M']) for r in rows])*1.2
    maxy=max([1]+[abs(r['momentum_pp']) for r in rows])*1.2
    dots=[]
    for r in rows:
        x=400+340*r['rs_1M']/maxx; y=180-125*r['momentum_pp']/maxy
        dots.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="7" fill="{colors[r["phase"]]}"><title>{escape(r["symbol"])}: RS {r["rs_1M"]:.2f}%, momentum {r["momentum_pp"]:.2f} pp</title></circle>')
    chart='<svg viewBox="0 0 800 360" role="img" aria-label="Relative strength versus momentum quadrant"><path d="M60 180 H740 M400 35 V320" stroke="#52647a" stroke-dasharray="5 5"/><g fill="#c8d4e4" font-size="15"><text x="65" y="28">Improving</text><text x="660" y="28">Leading</text><text x="65" y="340">Lagging</text><text x="650" y="340">Weakening</text><text x="410" y="195">0</text></g>'+''.join(dots)+'</svg>'
    keys=['return_1D','return_1W','return_1M','return_3M','rs_1W','rs_1M','rs_3M','momentum_pp','score']
    table=''.join('<tr><td>'+str(r['rank'])+'</td><td>'+escape(r['symbol'])+'</td><td style="color:'+colors[r['phase']]+'">'+r['phase']+'</td>'+''.join(f'<td class="{"pos" if r[k]>=0 else "neg"}">{r[k]:+.2f}</td>' for k in keys)+'</tr>' for r in rows)
    benchmark_dates=sorted(series[benchmark])[-64:]
    cards=[]
    for name in [benchmark]+[r['symbol'] for r in rows]:
        s=series[name]; vals=[100*s[d]/s[benchmark_dates[0]] for d in benchmark_dates]; low=min(vals); span=max(max(vals)-low,0.01)
        points=' '.join(f'{10+i*280/63:.1f},{100-80*(v-low)/span:.1f}' for i,v in enumerate(vals))
        cards.append(f'<article><strong>{escape(name)}</strong><small>63-session return: {vals[-1]-100:+.2f}%</small><svg viewBox="0 0 300 110" role="img" aria-label="Normalized price trend"><polyline points="{points}" fill="none" stroke="#78baff" stroke-width="2"/></svg></article>')
    html=f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Sector Rotation Engine</title><style>
    *{{box-sizing:border-box}} body{{margin:0;background:#0b1423;color:#e8eef7;font:15px system-ui,sans-serif}} main{{max-width:1300px;margin:auto;padding:28px}} h1{{font-size:clamp(24px,4vw,40px);margin:8px 0}} h2{{margin-top:30px}} .badge{{color:#78baff;letter-spacing:2px}} .note,small{{color:#aebed0}} .panel,article{{background:#132238;border:1px solid #263950;border-radius:12px;padding:18px}} .scroll{{overflow:auto}} table{{border-collapse:collapse;width:100%;white-space:nowrap}} th,td{{text-align:right;padding:12px;border-bottom:1px solid #263950}} th:nth-child(2),td:nth-child(2),th:nth-child(3),td:nth-child(3){{text-align:left}} .pos{{color:#5ee6ac}} .neg{{color:#ff8293}} .grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px}} small{{display:block;margin-top:8px}} svg{{width:100%;height:auto}} </style><main><div class="badge">OPEN RESEARCH / V0.1</div><h1>Sector Rotation Engine</h1><p class="note">{escape(label)} · As of {asof} · Benchmark: {escape(benchmark)} · {len(rows)} ranked · {len(skipped)} excluded</p><h2>Relative strength & momentum</h2><div class="panel">{chart}<p class="note">Horizontal: 21-session relative return (%). Vertical: five-session change (percentage points). Custom quadrant, not a proprietary RRG® calculation. Hover on points for labels.</p></div><h2>Sector leaderboard</h2><div class="panel scroll"><table><thead><tr><th>Rank</th><th>Symbol</th><th>Phase</th>{''.join('<th>'+escape(k)+'</th>' for k in keys)}</tr></thead><tbody>{table}</tbody></table></div><p class="note">Returns and relative returns in %. Momentum in percentage points. Score uses 20% weekly, 40% monthly and 40% quarterly relative return.</p><h2>Individual price trends</h2><div class="grid">{''.join(cards)}</div><p class="note">Charts normalized to 100 at the first observation; vertical scales vary. Excluded for incomplete benchmark-aligned history: {escape(', '.join(skipped) or 'None')}. Research only; no trading orders or investment recommendations.</p></main></html>'''
    output.write_text(html,encoding='utf-8')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',type=Path,default=Path('data/demo.csv'))
    p.add_argument('--benchmark',default='NIFTY500')
    p.add_argument('--sectors',nargs='+',help='Optional explicit sector symbols; otherwise all non-benchmark series are ranked')
    p.add_argument('--out',type=Path,default=Path('output'))
    p.add_argument('--label',default='User-supplied data (not independently verified)')
    a=p.parse_args(); series=load_prices(a.input); rows,skipped,asof=analyze(series,a.benchmark,a.sectors)
    if not rows: raise SystemExit('No eligible sectors; check input dates and symbols')
    a.out.mkdir(parents=True,exist_ok=True)
    label='SYNTHETIC DEMO — NOT LIVE MARKET DATA' if a.input.resolve()==Path(__file__).resolve().parent/'data'/'demo.csv' else a.label
    write_csv(rows,a.out/'rankings.csv'); dashboard(rows,skipped,asof,a.benchmark,series,label,a.out/'dashboard.html')
    print(f'{len(rows)} sectors ranked as of {asof}; {len(skipped)} excluded. Open {a.out / "dashboard.html"}')

if __name__=='__main__': main()
