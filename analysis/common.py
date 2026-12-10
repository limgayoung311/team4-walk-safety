import re,json,sys,os
sys.path.insert(0,os.path.dirname(__file__))
import hm
S=hm.S
def site():
    h=open(S+'/in/orig.html',encoding='utf-8').read()
    m=re.search(r'<script type="application/json" id="dat">(.*?)</script>',h,re.S)
    return h,json.loads(m.group(1)),m
SIDO={'강원특별자치도':'강원도','전북특별자치도':'전라북도'}
def key(r,yr):
    s=SIDO.get(r['s'],r['s']); n=r['n']
    if n=='군위군': return ('대구광역시','군위군(2024)') if yr>=2024 else ('경상북도','군위군(2019-2023)')
    return (s,n)
def getv(H,ind,yr,r):
    d=H[ind][yr]; k=key(r,yr)
    if k not in d:
        # 군위 fallback any
        for kk in d:
            if kk[1].startswith(r['n']) and r['n']=='군위군': return d[kk]
        raise KeyError((ind,yr,k))
    v=d[k]
    try: return float(v)
    except: return None
