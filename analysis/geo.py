# 행정동 경계(HangJeongDong_ver20231231.geojson) → 시군구·시도·수도권 경계 SVG 경로로 교체
import sys,os,re,json; sys.path.insert(0,os.path.dirname(__file__))
import numpy as np
from shapely.geometry import shape, MultiPolygon, Polygon
from shapely.ops import unary_union
from shapely import set_precision
src,geo,dst=sys.argv[1],sys.argv[2],sys.argv[3]
html=open(src,encoding='utf-8').read()
m=re.search(r'<script type="application/json" id="dat">(.*?)</script>',html,re.S); D=json.loads(m.group(1)); R=D['regions']
# 기존 지도 투영(등장방형) 복원: 기존 좌표의 lon/lat ↔ x/y 회귀
lon=np.array([r['lon'] for r in R.values()]);lat=np.array([r['lat'] for r in R.values()])
ax,bx=np.polyfit(lon,[r['x'] for r in R.values()],1); ay,by=np.polyfit(lat,[r['y'] for r in R.values()],1)
G=json.load(open(geo,encoding='utf-8'))
by_sgg={}
for f in G['features']:
    by_sgg.setdefault(f['properties']['sgg'],[]).append(shape(f['geometry']).buffer(0))
TOL=0.0012  # 도 단위 단순화(약 0.2px)
def dissolve(gs): return unary_union(gs).buffer(0)
def to_d(g,minpx=0.15):
    polys=[g] if isinstance(g,Polygon) else list(getattr(g,'geoms',[]))
    out=[]
    for p in polys:
        for ring in [p.exterior]+list(p.interiors):
            c=np.asarray(ring.coords); xs=ax*c[:,0]+bx; ys=ay*c[:,1]+by
            if (xs.max()-xs.min())*(ys.max()-ys.min())<minpx: continue
            pts=[]; last=None
            for x,y in zip(xs,ys):
                t=(round(x,1),round(y,1))
                if t!=last: pts.append(t); last=t
            if len(pts)<3: continue
            out.append('M'+'L'.join(f'{x:g},{y:g}' for x,y in pts)+'Z')
    return ''.join(out)
sgg={c:dissolve(gs) for c,gs in by_sgg.items()}
assert set(sgg)==set(R), (set(sgg)^set(R))
P={}
for c,g in sgg.items():
    s=g.simplify(TOL,preserve_topology=True)
    P[c]=to_d(s)
    rp=g.representative_point(); R[c]['x']=round(ax*rp.x+bx,1); R[c]['y']=round(ay*rp.y+by,1)
D['paths']=P
sido={}
for c,g in sgg.items(): sido.setdefault(c[:2],[]).append(g)
SD={k:dissolve(v) for k,v in sido.items()}
D['sido']=''.join(to_d(g.boundary.parent if False else g.simplify(TOL*1.5,preserve_topology=True),minpx=2) for g in SD.values())
metro=dissolve([SD['11'],SD['28'],SD['41']]).simplify(TOL*2,preserve_topology=True)
# 수도권 경계는 큰 외곽만(작은 섬 제외)
metro_d=to_d(metro,minpx=40)
new=json.dumps(D,ensure_ascii=False,separators=(',',':'))
html=html[:m.start(1)]+new+html[m.end(1):]
html=re.sub(r"var METRO_D='[^']*';","var METRO_D='"+metro_d+"';",html,count=1)
for a,b in [('시군구 경계: kr-admin-geojson','시군구 경계: 행정동 경계 HangJeongDong_ver20231231(vuski/admdongkor, CC BY 4.0, 2023.12.31 기준)를 시군구 단위로 병합'),
 ('<span class="warn">지도 경계는 kr-admin-geojson 사용 중 (SGIS로 교체 필요)</span>','<span class="ok">반영 · 행정동 경계(2023.12.31 기준) 3,525개를 시군구 코드(sgg) 기준 250개로 병합</span>'),
 ('시군구 경계(SIG_CD) ↔ 헬스맵 시도명+시군구명','행정동 경계 sgg 코드(5자리) ↔ 헬스맵 시도명+시군구명')]:
    assert a in html, a
    html=html.replace(a,b)
open(dst,'w',encoding='utf-8').write(html)
print('paths chars',sum(map(len,P.values())),'sido',len(D['sido']),'metro',len(metro_d),'total',len(html))
