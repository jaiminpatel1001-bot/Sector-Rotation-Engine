"""Regenerate the README's static SVG from the fictional v0.2 data."""
import re
from pathlib import Path
from rotation import load_groups, synthetic, analyze
from rotation_report import radar, COLORS


def main():
    groups=load_groups()
    memberships, prices=synthetic(groups)
    rows, *_=analyze(groups,memberships,prices)
    s=radar(rows).replace('<svg ', '<svg xmlns="http://www.w3.org/2000/svg" ',1)
    s=s.replace('viewBox="0 0 760 760"','viewBox="0 -44 760 844" width="760" height="844"')
    s=re.sub(r'<a href="[^"]+"','<g',s).replace('</a>','</g>')
    s=s.replace('<defs>','<rect x="0" y="-44" width="760" height="844" rx="18" fill="#081321"/><text x="380" y="-13" text-anchor="middle" font-family="sans-serif" font-size="21" font-weight="700" fill="#e7f3fc">SECTOR ROTATION RADAR / 81 GROUPS</text><defs>',1)
    s=s.replace('<g>','<g font-family="sans-serif">',1)
    legend=''.join(f'<circle cx="{120+i*150}" cy="780" r="5" fill="{COLORS[n]}"/><text x="{131+i*150}" y="784" fill="#b6cadb" font-size="12" font-family="sans-serif">{n}</text>' for i,n in enumerate(("Leading","Improving","Weakening","Lagging")))
    s=s.replace('</svg>','<text x="380" y="752" fill="#9eb4c8" text-anchor="middle" font-size="12" font-family="sans-serif">Synthetic demo · inward/outward = 21-session relative strength · not cash flow</text>'+legend+'</svg>')
    (Path(__file__).resolve().parent/'docs/rotation-radar.svg').write_text(s,encoding='utf-8')


if __name__=='__main__':
    main()
