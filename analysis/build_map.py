# 새 지도 페이지(site/eda_map.html)와 보고서 페이지(site/eda_report.html)를 만든다.
#   입력: analysis/.cache/s3.html  (patch.py → geo.py → flowpatch.py 결과, 2024 EDA 사이트)
#         site/data/data.js        (build_site_data.py 결과 — 정부 지정 의료취약지 명단)
#   사용: python build_map.py
import os,re,json
A=os.path.dirname(os.path.abspath(__file__)); REPO=os.path.dirname(A)
src=open(os.path.join(A,'.cache','s3.html'),encoding='utf-8').read()
D=json.loads(re.search(r'<script type="application/json" id="dat">(.*?)</script>',src,re.S).group(1))
metro=re.search(r"var METRO_D='([^']*)';",src).group(1)

# 정부 지정 의료취약지 (팀 data.js: em/bun/so, 군위 코드 47720 → 27720)
t=open(os.path.join(REPO,'site','data','data.js'),encoding='utf-8').read()
T=json.loads(t[t.index('{'):].split(';\n')[0])['regions']
T={('27720' if k=='47720' else k):v for k,v in T.items()}
assert set(T)==set(D['regions']),set(T)^set(D['regions'])

# 의료 자원 지표(비교 창 '이용률 낮은 이유' 탭의 B 변수). 계산은 reasons.py (보고서 H3 보조 분석과 같은 값)
import sys; sys.path.insert(0,A)
from reasons import qvalues
QV=qvalues(D['regions'])

R={}
for c,r in D['regions'].items():
    o=T[c]['official']
    R[c]={k:r[k] for k in ['n','s','f','x','y','lat','lon','m','vr','tri','inn','ev','ctx','vr23','fl'] if k in r}
    R[c]['off']={'em':o['em'],'de':o['bun'],'pe':o['so']}
    if T[c].get('bun_grade'): R[c]['grade']=T[c]['bun_grade']
    R[c]['q']=QV[c]
miss={k:sum(1 for c in R if R[c]['q'][k] is None) for k in R[next(iter(R))]['q']}
assert all(v<=5 for v in miss.values()),miss
out={'regions':R,'paths':D['paths'],'sido':D['sido'],'metro':metro,'fac':D['fac'],'year':D['year']}
js=json.dumps(out,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
tpl=open(os.path.join(A,'eda_map_template.html'),encoding='utf-8').read()
page=tpl.replace('__DATA__',js)
open(os.path.join(REPO,'site','eda_map.html'),'w',encoding='utf-8').write(page)

# 보고서: 기존 2024 EDA 사이트에서 지도 탭을 숨기고 연구 개요부터 보이게
rep=src.replace('<title>','<title>연구 개요·검정 결과 — ',1)
rep=rep.replace('<button class="tabbtn on" data-t="t-map">','<button class="tabbtn" data-t="t-map" style="display:none">',1)
rep=rep.replace('<section class="tab on" id="t-map">','<section class="tab" id="t-map" style="display:none">',1)
rep=rep.replace('<button class="tabbtn" data-t="t-ov">','<a class="tabbtn" href="eda_map.html" style="text-decoration:none">← 지도로 돌아가기</a><button class="tabbtn on" data-t="t-ov">',1)
rep=rep.replace('<section class="tab" id="t-ov">','<section class="tab on" id="t-ov">',1)
assert rep.count('style="display:none"')>=2 and 'eda_map.html' in rep
open(os.path.join(REPO,'site','eda_report.html'),'w',encoding='utf-8').write(rep)
print('map',len(page),'report',len(rep),'official em/de/pe',[sum(R[c]['off'][k] for c in R) for k in ['em','de','pe']])
