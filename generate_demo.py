"""Generate deterministic artificial prices; no real market data."""
import csv, math, random
from datetime import date,timedelta
from pathlib import Path

def generate(path):
    rng=random.Random(42)
    names={'NIFTY500':(.0005,.0000),'NIFTY IT':(.0002,.0012),'NIFTY AUTO':(.0018,-.0005),'NIFTY BANK':(.0007,.0004),'NIFTY PHARMA':(-.0001,.0015),'NIFTY METAL':(.0014,-.0018),'NIFTY FMCG':(-.0005,-.0003),'NIFTY REALTY':(.0016,.0010),'NIFTY ENERGY':(.0003,-.0010)}
    prices={n:1000 for n in names}; d=date(2026,8,3); count=0
    with open(path,'w',newline='',encoding='utf-8') as f:
        w=csv.writer(f); w.writerow(['date','symbol','close'])
        while count<100:
            if d.weekday()<5:
                for n,(drift,change) in names.items():
                    prices[n]*=1+drift+change*(count/99-.5)+.004*math.sin(count/9)+rng.uniform(-.004,.004)
                    w.writerow([d.isoformat(),n,round(prices[n],4)])
                count+=1
            d+=timedelta(days=1)
if __name__=='__main__': generate(Path(__file__).parent/'data'/'demo.csv')
