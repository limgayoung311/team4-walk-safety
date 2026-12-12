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

# 의료 자원 지표(비교 창 '이용률 낮은 이유' 탭의 B 변수). 헬스맵 2024, hm.py가 만든 캐시를 그대로 읽는다.
import pickle,csv
H=pickle.load(open(os.path.join(A,'.cache','hm.pkl'),'rb'))
QI={'sp':'인구 당 전체 전문의 수(급성기 의료기관)','ob':'인구 당 산부인과 전문의 수(급성기 의료기관)',
    'pd':'인구 당 소아청소년과 전문의 수(급성기 의료기관)','gb':'인구 당 종합병원 병상 수',
    'g300':'300병상 이상 종합병원 (60분) 접근성 취약 인구율','nicu':'신생아 중환자실 (90분) 접근성 취약 인구율'}
SIDO={'강원특별자치도':'강원도','전북특별자치도':'전라북도'}
def hkey(r): return ('대구광역시','군위군(2024)') if r['n']=='군위군' else (SIDO.get(r['s'],r['s']),r['n'])
def hv(k,r):
    v=H[QI[k]][2024].get(hkey(r))
    return round(float(v),2) if isinstance(v,(int,float)) else None
# 다른 시·군·구의 종합병원·상급종합병원에 입원한 비중(2023, 질환 전체). 지역2=거주지, 지역1=의료기관 소재지
tot,big={},{}
with open(os.path.join(REPO,'data','flows','유출입_요양종별.csv'),encoding='cp949') as f:
    for x in csv.DictReader(f):
        res,fac=x['지역2'],x['지역1']; res='27720' if res=='47720' else res; fac='27720' if fac=='47720' else fac
        n=float(x['입원건수'] or 0); tot[res]=tot.get(res,0)+n
        if x['중분류'] in ('상급종합병원','종합병원') and fac!=res: big[res]=big.get(res,0)+n

R={}
for c,r in D['regions'].items():
    o=T[c]['official']
    R[c]={k:r[k] for k in ['n','s','f','x','y','lat','lon','m','vr','tri','inn','ev','ctx','vr23','fl'] if k in r}
    R[c]['off']={'em':o['em'],'de':o['bun'],'pe':o['so']}
    if T[c].get('bun_grade'): R[c]['grade']=T[c]['bun_grade']
    q={k:hv(k,r) for k in QI}
    q['bo']=round(big.get(c,0)*100/tot[c],1) if tot.get(c) else None
    q['bus']=(r.get('ctx') or {}).get('bus')
    R[c]['q']=q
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
