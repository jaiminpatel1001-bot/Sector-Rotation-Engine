"""Standalone interactive HTML research report. No scripts or data leave the browser."""
from __future__ import annotations
from collections import Counter
from html import escape as esc
from math import cos, sin, pi
from statistics import mean

from rotation import PERIODS

COLORS={"Leading":"#53e2b0","Improving":"#71c7ff","Weakening":"#f3c66b",
        "Lagging":"#ff8196","No data":"#8190a5","Insufficient history":"#8190a5"}
SHORT={"Banking & Financial Services":"Finance","Automobile & Transportation":"Mobility",
       "Technology & Communication":"Technology","Healthcare & Pharmaceuticals":"Healthcare",
       "Energy & Power":"Energy","Industrial, Defence & Infrastructure":"Industrials",
       "Metals, Chemicals & Materials":"Materials","Consumption & Services":"Consumption",
       "Agriculture & Textiles":"Agri & textile"}


def fmt(v, suffix="", sign=False, digits=2):
    return "—" if v is None else f"{v:+.{digits}f}{suffix}" if sign else f"{v:.{digits}f}{suffix}"


def metric(v, suffix="%", sign=True):
    tag="pos" if v is not None and v>0 and sign else "neg" if v is not None and v<0 and sign else ""
    return f'<span class="{tag}">{fmt(v,suffix,sign)}</span>'


def chart(values, days, label, color="#71c7ff"):
    if not values:
        return '<div class="empty">No aligned data available</div>'
    lo=min(min(values),100);hi=max(max(values),100);pad=max((hi-lo)*.08,.1);lo-=pad;hi+=pad
    y=lambda v: 130-105*(v-lo)/(hi-lo)
    points=" ".join(f"{52+i*410/max(len(values)-1,1):.1f},{y(v):.1f}" for i,v in enumerate(values))
    ticks="".join(f'<line x1="52" x2="462" y1="{y(v):.1f}" y2="{y(v):.1f}" stroke="#22394c"/><text x="46" y="{y(v)+4:.1f}" text-anchor="end">{v:.1f}</text>' for v in (lo+pad,(lo+hi)/2,hi-pad))
    return f'<svg viewBox="0 0 480 156" role="img" aria-label="{esc(label)}"><g fill="#a7bccd" font-size="10">{ticks}<text x="52" y="150">{days[0]}</text><text x="462" y="150" text-anchor="end">{days[-1]}</text></g><line x1="52" x2="462" y1="{y(100):.1f}" y2="{y(100):.1f}" stroke="#8ba5b6" stroke-dasharray="4 5"/><polyline points="{points}" fill="none" stroke="{color}" stroke-width="2.1" vector-effect="non-scaling-stroke"><title>{esc(label)}; latest {values[-1]:.2f}</title></polyline></svg>'


def radar(rows):
    """Radial sector map: fixed angle is group ID; radius represents monthly relative return."""
    center=380
    all_rows=sorted(rows,key=lambda r:int(r["id"]))
    values=[abs(x["strength"]) for r in rows for x in r["trail"][-6:]]
    scale=max(1.0,*values) if values else 1.0
    radius=lambda v: 185+138*v/scale
    def xy(angle, rad):
        return center+rad*cos(angle),center+rad*sin(angle)
    def pos(angle,rad):
        x,y=xy(angle,rad);return f"{x:.1f}",f"{y:.1f}"
    grid="".join(f'<circle cx="380" cy="380" r="{r}" fill="none" stroke="{c}" stroke-width="{w}" stroke-dasharray="{dash}"/>' for r,c,w,dash in [(47,"#29435b",1,""),(116,"#29435b",1,"4 6"),(185,"#9bb7cd",1.2,"5 6"),(254,"#29435b",1,"4 6"),(323,"#29435b",1,"")])
    parts=[grid]; groups=[]
    for i,r in enumerate(all_rows):
        if not groups or groups[-1][0]!=r["category"]:
            groups.append([r["category"],i,i])
        else:
            groups[-1][2]=i
    for cat,start,end in groups:
        a=(start-.5)*2*pi/len(all_rows)-pi/2
        b=(end+.5)*2*pi/len(all_rows)-pi/2
        x,y=pos(a,329);u,v=pos(b,329);lx,ly=pos(a,42)
        parts.append(f'<path d="M{x} {y} A329 329 0 0 1 {u} {v}" stroke="#4b7896" stroke-width="3" fill="none"/><line x1="{lx}" y1="{ly}" x2="{x}" y2="{y}" stroke="#29435b" stroke-dasharray="3 5"/>')
        tx,ty=pos((a+b)/2,350)
        parts.append(f'<text x="{tx}" y="{ty}" fill="#b6cadb" text-anchor="middle" dominant-baseline="middle" font-size="10.5">{esc(SHORT.get(cat,cat))}</text>')
    for i,r in enumerate(all_rows):
        angle=i*2*pi/len(all_rows)-pi/2
        rs=r["relative"]["1M"]; trail=r["trail"]
        rr=radius(rs) if rs is not None else 185
        x,y=pos(angle,rr)
        p=r["phase"];color=COLORS[p]
        detail=f'{r["id"]} {r["name"]} | {p} | 1M RS {fmt(rs,"%",True)} | Momentum {fmt(r["momentum_pp"]," pp",True)}'
        # These arrows are same-industry RS changes, never capital transfer between industries.
        if len(trail)>=6:
            old=trail[-6]["strength"];ox,oy=pos(angle,radius(old))
            parts.append(f'<g class="radar-trail" data-group="{r["id"]}"><line x1="{ox}" y1="{oy}" x2="{x}" y2="{y}" stroke="{color}" stroke-opacity=".65" stroke-width="1.8" marker-end="url(#tip)"/><circle cx="{ox}" cy="{oy}" r="2.3" fill="none" stroke="{color}"/></g>')
        parts.append(f'<a href="#group-{r["id"]}" class="radar-dot" data-group="{r["id"]}" aria-label="{esc(detail)}"><title>{esc(detail)}</title><circle cx="{x}" cy="{y}" r="8" fill="{color}" stroke="#081421" stroke-width="1.5"/><text x="{x}" y="{y}" text-anchor="middle" dominant-baseline="central" font-size="7.6" fill="#061522" font-weight="700">{r["id"]}</text></a>')
    parts.append(f'<circle cx="380" cy="380" r="40" fill="#0a2032" stroke="#45647a"/><text x="380" y="374" text-anchor="middle" fill="#78dfff" font-size="17" font-weight="700">RS</text><text x="380" y="392" text-anchor="middle" fill="#adbed0" font-size="10">±{scale:.1f}%</text>')
    return '<svg viewBox="0 0 760 760" class="radar" role="img" aria-label="Circular sector relative-strength rotation radar; select a numbered group for details"><defs><marker id="tip" markerWidth="4" markerHeight="4" refX="3" refY="2" orient="auto"><path d="M0 0 L4 2 L0 4 Z" fill="#a3cddb"/></marker></defs><g>'+''.join(parts)+'</g></svg>'


def transition_panel(rows):
    counts=Counter()
    for r in rows:
        if r["kind"]=="primary" and len(r["trail"])>=6:
            counts[(r["trail"][-6]["phase"],r["trail"][-1]["phase"])]+=1
    phases=["Leading","Weakening","Lagging","Improving"]
    header="<tr><th>5 sessions ago → today</th>"+''.join(f'<th style="color:{COLORS[p]}">{p}</th>' for p in phases)+"</tr>"
    body="".join(f'<tr><th style="color:{COLORS[p]}">{p}</th>'+''.join(f'<td class="{ "changed" if p!=q and counts[p,q] else ""}">{counts[p,q]}</td>' for q in phases)+"</tr>" for p in phases)
    return '<div class="scroll"><table>'+header+body+'</table></div><p class="muted">Counts of primary groups changing phase, not monetary flows. Diagonal = unchanged phase.</p>'


def details(r,days):
    gid=r["id"]
    phase=r["phase"]
    out=f'<details id="group-{gid}" data-detail="{gid}"><summary><span class="groupid">{gid}</span> {esc(r["name"])} <span class="phase" style="color:{COLORS[phase]}">{phase}</span></summary><div class="detailbody">'
    out+=f'<p class="muted">{esc(r["category"])} · {r["kind"].title()} · Coverage {r["eligible"]}/{r["mapped"]} · {esc(r["status"])}</p>'
    if not r["levels"]:
        return out+'<p class="empty">Insufficient aligned constituent data. Map eligible stocks and provide a complete benchmark-aligned history.</p></div></details>'
    out+='<div class="charts"><figure><figcaption>Equal-weight industry price index (base 100)</figcaption>'+chart(r["levels"],days,"Industry index")+'</figure><figure><figcaption>Industry / benchmark ratio (base 100)</figcaption>'+chart(r["ratio"],days,"Relative strength ratio","#53e2b0")+'</figure></div>'
    if r["trail"]:
        strength,momentum,prior=r["trail"][-1]["strength"],r["trail"][-1]["momentum_pp"],r["trail"][-6 if len(r["trail"])>=6 else 0]["phase"]
        out+=f'<p>21-session relative return {metric(strength)} · 5-session change {metric(momentum," pp")} · Previous phase: {esc(prior)}</p>'
        recent=r["trail"][-10:]
        out+='<div class="phasebar">'+''.join(f'<span title="{x["date"]}: {x["phase"]}" style="border-color:{COLORS[x["phase"]]}"><small>{x["date"][5:]}</small><b style="color:{COLORS[x["phase"]]}">{x["phase"]}</b></span>' for x in recent)+'</div>'
    out+='<h4>Top five constituents — 63-session relative return</h4><div class="scroll"><table><tr><th>Symbol</th><th>3M return</th><th>3M relative</th><th>Volume / 20D</th></tr>'
    for l in r["leaders"]:
        out+=f'<tr><td>{esc(l["symbol"])}</td><td>{metric(l["return_3M"])}</td><td>{metric(l["rs_3M"])}</td><td>{fmt(l["volume_ratio"],"x")}</td></tr>'
    out+='</table></div>'
    if not r["leaders"]:
        out+='<p class="muted">Leadership requires at least 64 benchmark sessions.</p>'
    if r["excluded"]:
        out+='<p class="muted">Excluded stocks: '+esc(", ".join(r["excluded"]))+'</p>'
    return out+'</div></details>'


def render(rows,overview,days,benchmark,label,path):
    ready=sum(r["status"]=="Ready" for r in rows)
    phases=Counter(r["phase"] for r in rows if r["kind"]=="primary")
    cards="".join(f'<article class="market"><h3>{esc(o["name"])}</h3><div class="big">{metric(o["returns"]["1D"])}</div><div class="muted">1D · 1M {metric(o["returns"]["1M"])} · 1Y {metric(o["returns"]["1Y"])}</div>{chart(o["values"],days,o["name"])}</article>' for o in overview)
    categories=list(dict.fromkeys(r["category"] for r in sorted(rows,key=lambda r:r["id"])))
    options="".join(f'<option value="{esc(c)}">{esc(c)}</option>' for c in categories)
    group_options="".join(f'<option value="{r["id"]}">{r["id"]} · {esc(r["name"])}</option>' for r in sorted(rows,key=lambda r:r["id"]))
    heads=["Rank","Industry","Phase","Score",*PERIODS,*("RS "+k for k in PERIODS),"Momentum (pp)","Above 20DMA","Above 50DMA","Above 200DMA","Median vol","Surge ≥1.5x","Coverage"]
    table_head="".join(f'<th><button class="sort" data-col="{i}">{esc(h)} ↕</button></th>' for i,h in enumerate(heads))
    def cell(v,suffix="%",sign=True):
        return f'<td data-value="{"" if v is None else v}">{metric(v,suffix,sign)}</td>'
    body=[]
    for r in rows:
        p=r["phase"];gid=r["id"]
        row=f'<tr data-id="{gid}" data-cat="{esc(r["category"])}" data-phase="{p}" data-kind="{r["kind"]}" data-name="{esc(r["name"].lower())}"><td data-value="{r["rank"] or ""}">{r["rank"] or "—"}</td><td><a class="jump" href="#group-{gid}">{gid} · {esc(r["name"])}</a><small>{r["kind"].title()}</small></td><td style="color:{COLORS[p]}">{p}</td>'
        row+=cell(r["score"],"",True)
        row+="".join(cell(v) for v in r["returns"].values())+"".join(cell(v) for v in r["relative"].values())
        row+=cell(r["momentum_pp"],"",True)+"".join(cell(v,"%",False) for v in r["breadth"].values())+cell(r["volume_ratio"],"x",False)+cell(r["volume_surge_pct"],"%",False)
        row+=f'<td data-value="{r["coverage"]}">{r["eligible"]}/{r["mapped"]}</td></tr>'
        body.append(row)
    legend="".join(f'<span><i style="background:{COLORS[p]}"></i>{p} <b>{phases[p]}</b></span>' for p in ("Leading","Improving","Weakening","Lagging"))
    category_summary=[]
    for c in categories:
        values=[r["momentum_pp"] for r in rows if r["category"]==c and r["kind"]=="primary" and r["momentum_pp"] is not None]
        if values:
            category_summary.append((c,mean(values),len(values)))
    category_summary.sort(key=lambda v:-v[1])
    moves="".join(f'<div class="move"><span>{esc(SHORT.get(c,c))}<small> {n} groups</small></span><b>{metric(v," pp")}</b></div>' for c,v,n in category_summary)
    detail_html="".join(details(r,days) for r in sorted(rows,key=lambda r:r["id"]))
    html="""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Sector Rotation Engine · v0.2</title><style>
:root{color-scheme:dark;--bg:#081321;--panel:#0e2030;--border:#254158;--text:#e7f3fc;--muted:#9eb4c8;--cyan:#71c7ff}*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;background:var(--bg);color:var(--text);font:14px/1.5 system-ui,sans-serif}main{max-width:1600px;margin:auto;padding:26px}h1{font-size:clamp(27px,4vw,43px);letter-spacing:-1.5px;margin:0}h2{font-size:22px;margin:28px 0 12px}h3{font-size:15px;margin:0 0 5px}h4{margin:16px 0 8px}.muted,small{color:var(--muted)}.top{display:flex;align-items:flex-start;justify-content:space-between;gap:14px;flex-wrap:wrap}.label{background:#132b40;border:1px solid #31506b;border-radius:6px;padding:10px;color:#ffd28c;font-weight:600;margin:14px 0}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px}.panel,.market,details{background:var(--panel);border:1px solid var(--border);border-radius:12px;padding:16px}.big{font-size:24px;font-weight:700;font-variant-numeric:tabular-nums}.pos{color:#53e2b0}.neg{color:#ff8196}svg{width:100%;height:auto;display:block}.radar{max-height:730px}.radar-dot:focus circle,.radar-dot:hover circle{stroke:#fff;stroke-width:3}.radar-trail{pointer-events:none}.radar-layout{display:grid;grid-template-columns:minmax(380px,1.65fr) minmax(280px,1fr);gap:16px}.radar-layout>.panel{min-width:0}.legend{display:flex;flex-wrap:wrap;gap:12px;font-size:12px}.legend span{display:flex;align-items:center;gap:6px}.legend i{width:9px;height:9px;border-radius:50%}.move{display:flex;justify-content:space-between;gap:10px;padding:9px 0;border-bottom:1px solid var(--border)}.move small{display:block}.scroll{overflow:auto}table{width:100%;border-collapse:collapse;white-space:nowrap;font-variant-numeric:tabular-nums}th,td{padding:9px 10px;border-bottom:1px solid var(--border);text-align:right}th:first-child,td:first-child,th:nth-child(2),td:nth-child(2){text-align:left}th{color:#bfd0de;font-size:12px}th button{padding:0;border:0;color:inherit;background:none;cursor:pointer;font:inherit}th button:hover{text-decoration:underline}td small{display:block;font-size:11px}.filters{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:12px}select,input{background:#091929;color:var(--text);border:1px solid #34536d;border-radius:6px;padding:9px;max-width:100%;font:inherit}input{min-width:220px}a{color:#9cd8ff;text-decoration:none}a:hover{text-decoration:underline}.phase{float:right;font-size:12px;margin-left:8px}.groupid{display:inline-block;font-size:11px;color:#92bfdc;margin-right:6px}.empty{padding:25px;text-align:center;color:var(--muted)}details{margin:8px 0;padding:0}summary{padding:14px 16px;cursor:pointer;font-weight:600}.detailbody{padding:0 16px 16px}.charts{display:grid;grid-template-columns:1fr 1fr;gap:12px}figure{margin:0;background:#091929;border-radius:8px;padding:10px;min-width:0}figcaption{font-weight:600;margin-bottom:6px}.phasebar{display:flex;gap:5px;overflow:auto}.phasebar span{border-top:3px solid;padding:6px;background:#091929;flex:1;min-width:82px}.phasebar small,.phasebar b{display:block;font-size:11px}.changed{background:#19374a}.exports{display:flex;gap:12px;flex-wrap:wrap}.disabled{opacity:.2}.market svg{margin-top:10px}.rule{margin:15px 0;border:0;border-top:1px solid var(--border)}@media(max-width:850px){main{padding:13px}.radar-layout,.charts{grid-template-columns:1fr}.panel{padding:12px}.radar{max-height:none}}@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
</style></head><body><main>"""
    html+=f'<header class="top"><div><h1>Sector Rotation Engine</h1><p class="muted">v0.2 · Indian equity research · {days[-1]} · {esc(benchmark)} benchmark</p></div><div><b>{ready}/{len(rows)} groups with coverage</b><div class="muted">{len(days)} aligned sessions</div></div></header><div class="label">{esc(label)}</div>'
    html+='<h2>Market overview</h2><div class="grid">'+cards+'</div>'
    html+='<h2>Rotation radar</h2><div class="radar-layout"><section class="panel"><div class="legend">'+legend+'</div>'+radar(rows)+'<p class="muted">Fixed angle = industry group. Dashed middle ring = zero 21-session relative return. Further outward = outperforming; inward = underperforming. Hollow dot and arrow show the same group five sessions ago → today. Click a numbered group to open its charts.</p><label for="radarSelect">Highlight an industry</label> <select id="radarSelect"><option value="">All 81 groups</option>'+group_options+'</select></section><section class="panel"><h3>Leadership migration</h3>'+moves+'<p class="muted">Mean change in monthly relative return, in percentage points, over five sessions. Primary groups only; each group equally weighted.</p><hr class="rule"><h3>Phase transitions</h3>'+transition_panel(rows)+'<p class="label">This is a price-based rotation proxy, not measured cash flow or institutional trading.</p></section></div>'
    html+='<h2>Industry leaderboard</h2><div class="panel"><div class="filters"><input id="query" type="search" placeholder="Search industry or ID" aria-label="Search industry or ID"><select id="category" aria-label="Category"><option value="">All categories</option>'+options+'</select><select id="kind" aria-label="Group type"><option value="">Primary + themes</option><option value="primary">Primary groups</option><option value="theme">Themes only</option></select><select id="phase" aria-label="Phase"><option value="">All phases</option>'+''.join(f'<option>{p}</option>' for p in COLORS)+'</select></div><p id="resultCount" class="muted"></p><div class="scroll"><table id="leaderboard"><thead><tr>'+table_head+'</tr></thead><tbody>'+''.join(body)+'</tbody></table></div><p class="muted">Rank within group type; primary and theme ranks are separate. “RS” = relative return vs benchmark. Volume surge denominator = constituents with valid volume history. Missing metrics show —.</p></div>'
    html+='<h2>Individual industry & ratio charts</h2>'+detail_html
    html+='<h2>Research exports</h2><div class="panel exports"><a href="rankings.csv">Rankings CSV</a><a href="market_overview.csv">Market overview CSV</a><a href="leaders.csv">Top constituents CSV</a><a href="rotation_history.csv">Rotation history CSV</a><a href="coverage.csv">Excluded constituents CSV</a></div><p class="muted">Educational research. Not exchange-owned index values, investment advice, institutional money flow, or live quotes. The synthetic universe does not represent actual NSE members. Read the methodology before using your own data.</p></main>'
    html+="""<script>
const $=s=>document.querySelector(s), all=s=>Array.from(document.querySelectorAll(s));
const table=$('#leaderboard'),body=table.tBodies[0],rows=all('#leaderboard tbody tr');
function filter(){const q=$('#query').value.trim().toLowerCase(),cat=$('#category').value,kind=$('#kind').value,p=$('#phase').value;let count=0;for(const r of rows){const visible=(!q||r.dataset.name.includes(q)||r.dataset.id.includes(q))&&(!cat||r.dataset.cat===cat)&&(!kind||r.dataset.kind===kind)&&(!p||r.dataset.phase===p);r.hidden=!visible;if(visible)count++}$('#resultCount').textContent=count+' / '+rows.length+' groups'}
for(const s of ['#query','#category','#kind','#phase'])$(s).addEventListener('input',filter);filter();
let sortCol=-1,asc=true;for(const btn of all('.sort'))btn.addEventListener('click',()=>{let col=+btn.dataset.col;asc=sortCol===col?!asc:true;sortCol=col;let val=r=>r.cells[col].dataset.value??r.cells[col].textContent;let numeric=col!==1&&col!==2;let sorted=rows.slice().sort((a,b)=>{let av=val(a),bv=val(b);if(av===''||bv==='')return av===''?(bv===''?0:1):-1;return (numeric?(+av)-(+bv):av.localeCompare(bv))*(asc?1:-1)});for(const r of sorted)body.append(r)});
function openGroup(id){const d=document.getElementById('group-'+id);if(d){d.open=true;d.scrollIntoView({block:'start'})}}
for(const a of all('.jump,.radar-dot'))a.addEventListener('click',()=>{const id=a.getAttribute('href').split('-').pop();openGroup(id)});
function highlight(){const id=$('#radarSelect').value;for(const el of all('.radar-dot,.radar-trail'))el.classList.toggle('disabled',!!id&&el.dataset.group!==id)}
$('#radarSelect').addEventListener('change',highlight);
if(location.hash.startsWith('#group-'))openGroup(location.hash.slice(7));
</script></body></html>"""
    path.write_text(html,encoding="utf-8")
