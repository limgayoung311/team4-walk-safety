import sys,os,re,json; sys.path.insert(0,os.path.dirname(__file__))
from common import site, hm, getv
from analysis import run, pf
from build import frame
import figs, numpy as np
S=hm.S
res,df=run(2024); res23,df23=run(2023)
H=hm.load()
html,D,mm=site()
def f1(x): return f'{x:.1f}'
def f2(x): return f'{x:.2f}'
def sg(x,d=1): return ('−' if x<0 else '')+f'{abs(x):.{d}f}'
def tbl(head,rows): return '<table><thead><tr>'+''.join(f'<th>{h}</th>' for h in head)+'</tr></thead><tbody>'+''.join('<tr>'+''.join(f'<td>{c}</td>' for c in r)+'</tr>' for r in rows)+'</tbody></table>'
# ---------- 1. data JSON ----------
R=D['regions']
for c,r in R.items():
    g=lambda k,yr=2024: (lambda v: None if v is None else round(v,2))(getv(H,k,yr,r))
    vr=[g('지역응급의료센터 (30분) 접근성 취약 인구율'),g('분만가능기관 (60분) 접근성 취약 인구율'),g('소아청소년과가 개설된 병원 (60분) 접근성 취약 인구율')]
    tri=[g('지역응급의료센터 (30분) TRI'),g('분만 (60분) TRI'),g('소아청소년과 (60분) TRI')]
    inn=[g('지역응급의료센터 RI'),g('분만 RI'),g('소아청소년과 RI')]
    r['vr'],r['tri'],r['inn']=vr,tri,inn
    r['vr23']=[g('지역응급의료센터 (30분) 접근성 취약 인구율',2023),g('분만가능기관 (60분) 접근성 취약 인구율',2023),g('소아청소년과가 개설된 병원 (60분) 접근성 취약 인구율',2023)]
    r['ev']={'em':{'vuln30':vr[0],'vuln_er':g('응급의료기관 (30분) 접근성 취약 인구율'),'vuln_reg60':g('권역응급의료센터 (60분) 접근성 취약 인구율'),'dens':g('면적 당 응급의료기관 수')},
             'de':{'vuln60':vr[1],'vuln_ob':g('산부인과가 개설된 병원 (60분) 접근성 취약 인구율'),'vuln_hr':g('권역모자의료센터 (90분) 접근성 취약 인구율'),'births':g('분만 건수'),'fert':g('가임여성인구 비율'),'spec':g('인구 당 산부인과 전문의 수(전체 의료기관)'),'dens':g('면적 당 분만가능기관 수')},
             'pe':{'vuln60':vr[2],'spec':g('인구 당 소아청소년과 전문의 수(전체 의료기관)'),'kids':g('소아청소년인구 비율')}}
    cx=r.get('ctx',{}); cx.update({'pop':g('인구수'),'area':g('면적'),'old':g('노인인구 비율')}); r['ctx']=cx
D['h3']={k:{'a':x['a'],'b':x['b'],'mb':x['mb']} for k,x in zip(['em','de','pe'],res['h3r'])}
D['year']=2024
newjson=json.dumps(D,ensure_ascii=False,separators=(',',':'))
html=html[:mm.start(1)]+newjson+html[mm.end(1):]
# ---------- 2. header ----------
html=html.replace('<title>필수의료 접근성 지역 격차 — EDA 프로토타입</title>','<title>필수의료 접근성 지역 격차 — EDA 프로토타입 (2024)</title>')
html=re.sub(r'<header>.*?</header>','<header><h1>공공데이터 기반 필수의료 접근성의 지역 격차 분석</h1><p>응급·분만·소아 · 전국 시군구 250곳(수도권 77 / 비수도권 173) · 국립중앙의료원 헬스맵 2024 기준 · 김하림 · 오정은 · 임가영 · 정유정</p></header>',html,flags=re.S)
# ---------- 3. 연구 개요 ----------
h1,h2,h3,h3r,it=res['h1'],res['h2'],res['h3'],res['h3r'],res['inter']
rr=[d['r'] for d in h1]
ITP='&lt;0.001' if it['p']<0.001 else '='+format(it['p'],'.3f')
GMIN=f1(min(d['gap'] for d in h3)); GMAX=f1(max(d['gap'] for d in h3)); W0=f2(h2[0]['W'])
OV=f'''<section class="tab" id="t-ov">
<h2>01. 연구 배경</h2>
<div class="box"><b>필수의료의 정의.</b> 국민의 생명·건강과 직결되며 시급성·중대성에 따라 국가의 정책적 지원이 필요한 의료 <span class="note">(필수의료 강화 지원 및 지역 간 의료격차 해소를 위한 특별법 제2조·제3조; 보건복지부, 2023)</span>
<div class="grid2" style="margin-top:10px"><div><b>법적 배경</b><br>지역필수의료법에 따라 구체적인 필수의료 분야는 보건복지부장관이 정한다 (2027년 3월 11일 시행 예정).</div>
<div><b>선정 근거</b><br>법에 따른 세부 분야 확정 전이므로, 정부의 기존 의료취약지 관리 및 필수의료 지원대책을 근거로 <b>응급·분만·소아</b>를 선정했다.</div></div></div>
<h3>응급·분만·소아의 의료접근성이 중요한 이유</h3>
<p class="note" style="margin-top:0">적시에 필요한 의료서비스를 이용할 수 있는 환경은 환자의 건강과 의료이용에 중요하다.</p>
<div class="ov3">
<div class="box" style="border-top:4px solid var(--em)"><b style="color:var(--em)">응급의료</b><div class="note">급성심정지 환자 내원 직후 사망률 (지역 응급의료체계 수준별)</div>
<div class="kv"><span>우수</span><b>26.5%</b></div><div class="kv"><span>양호</span><b>30.9%</b></div><div class="kv"><span>취약</span><b>33.3%</b></div><div class="note">정태욱 (2024), p.63 Table 5</div></div>
<div class="box" style="border-top:4px solid var(--de)"><b style="color:var(--de)">분만의료</b><ul style="margin:6px 0 0;padding-left:18px"><li>안전한 분만 환경</li><li>분만진료의 지역 간 격차</li><li>고위험 임산부의 치료시설 접근성 부족</li></ul><div class="note">보건복지부 (2023), pp.3, 6</div></div>
<div class="box" style="border-top:4px solid var(--pe)"><b style="color:var(--pe)">소아의료</b><div class="note">아동·청소년의 생존</div><div style="margin-top:6px">접근성취약인구율 <b>10%p 증가</b> 시<br>사망률 <b>8% 증가</b></div><div class="note">Kang et al. (2024), p.2 Table 1</div></div></div>
<div class="box" style="background:#14213d;color:#fff">의료접근성은 환자의 건강과 생존에 관련되므로 <b>지역별·분야별 분석</b>이 필요하다.</div>
<details><summary>추가 배경 근거 (발표 자료에는 없음 · 이전 버전 사이트 내용)</summary><ul style="font-size:13px">
<li><b>공급 감소.</b> 분만의료기관은 2018~2021년 567곳에서 487곳으로(−14.1%), 소아청소년과 의원은 2017~2022년 3,308곳에서 3,247곳으로 줄었다(보건복지부, 2023). 김혜란 외(2026)는 2025년 기준 분만 가능 기관 348곳, 77개 시군구(약 30%)에 분만 가능 병원이 없다고 보고한다.</li>
<li><b>접근성과 건강 결과.</b> 응급의료 접근성은 환자 예후와 응급의료비에 영향을 주고(김연진·이태진, 2020), 모자의료센터까지 거리가 먼 지역에서 사망 지표가 높았다(신한수 외, 2024). 소아청소년과 전문의는 인구 기준과 면적 기준의 불평등 정도가 크게 다르다(김은석, 2026).</li>
<li><b>정책상 취약 기준.</b> 분만취약지는 60분 내 접근 불가 인구 30% 이상이면서 기준시간 내 이용률 30% 미만인 지역이다. 취약지 지표를 접근성과 의료이용 두 축으로 본 문헌은 곽미영 외(2016)이다.</li></ul></details>
<h2>02. 연구 목적</h2>
<div class="box"><b>지역별·분야별 접근성 격차를 검증한다</b><div class="note">분석 단위: 전국 시·군·구 | 연구 대상 분야: 응급·분만·소아</div>
<div class="ov3" style="margin-top:8px"><div class="box"><b>01 지역 간 비교</b><br>수도권과 비수도권의 접근성취약인구율 차이 검증</div><div class="box"><b>02 분야 간 비교</b><br>세 분야의 접근성취약인구율 비교 및 상대적 취약 분야 확인</div><div class="box"><b>03 이용과의 관계</b><br>물리적 접근성과 기준시간 내 의료이용률 간 관련성 분석</div></div>
<b>최종 목표</b> | 통계분석 결과를 지도와 그래프로 시각화하여 지역 의료격차를 직관적으로 전달</div>
<h2>03. 연구 지표 — 접근성의 조작적 정의</h2>
<div class="box">접근성취약인구율을 분석 지표로 사용하고, 접근성 점수는 지도 표시용으로 변환한다 (정태욱, 2024의 응급 지표 변환 방식 참고).<div style="font-size:18px;font-weight:800;margin:8px 0">접근성 점수 = 100 − 접근성취약인구율(%)</div></div>
{tbl(['분야','기준 시설','기준시간','대상 인구(분모)','이동수단','헬스맵 취약인구율 지표','기준시간 내 이용률 지표'],[
['<b style="color:var(--em)">응급</b>','지역응급의료센터','30분','전체 인구','자가용(응급 기준)','83. 지역응급의료센터(30분) 접근성 취약 인구율 (BBB02)','120. 지역응급의료센터(30분) TRI (CAB02)'],
['<b style="color:var(--de)">분만</b>','분만가능기관<br><span class="note">연 분만 50건 이상 또는 분만취약지 지원사업 기관</span>','60분','가임여성(15–49세)','자가용+대중교통','93. 분만가능기관(60분) 접근성 취약 인구율 (BBD01)','152. 분만(60분) TRI (CAD01)'],
['<b style="color:var(--pe)">소아</b>','2차 소아의료기관<br><span class="note">소아청소년과 연 입원 50건 이상 병원급 이상</span>','60분','소아청소년(0–19세)','자가용+대중교통','89. 소아청소년과가 개설된 병원(60분) 접근성 취약 인구율 (BBC04)','147. 소아청소년과(60분) TRI (CAC04)']])}
<p class="note">※ 분야별 기준시간 및 대상 인구가 다르므로 동일한 이동시간의 비교는 아니다. 지표 정의는 「헬스맵 주제도 분석 지표정의서」 기준. 발표 자료의 '분만실'은 지표정의서상 '분만가능기관'에 해당한다.</p>
<h2>04. 연구가설 및 검증 방법</h2>
{tbl(['가설','검증 방법','시각화','결과 (헬스맵 2024, n=250)'],[
['<b>H1.</b> 수도권과 비수도권 사이에 필수의료 접근성 차이가 있는가?<br>→ 세 분야(응급·분만·소아) 모두 수도권과 비수도권의 접근성취약인구율에 차이가 있다.','분야별 Mann-Whitney U (Holm 보정), 효과크기 rank-biserial r','수도권·비수도권 비교 그래프 및 지역별 지도',f'<span class="ok">세 분야 모두 지지</span> (Holm p&lt;0.001, r = {sg(min(rr),2)} ~ {sg(max(rr),2)})'],
['<b>H2.</b> 응급·분만·소아 중 어느 분야가 상대적으로 취약한가?<br>→ 분야에 따라 접근성취약인구율에 차이가 있다. 가장 취약한 분야는 사후검정으로 도출한다.','Friedman 검정 + Wilcoxon 부호순위 사후검정 (Holm)','분야별 비교 그래프 및 분야별 색상 지도',f'<span class="ok">지지</span> · 응급 &gt; 분만 &gt; 소아 순으로 취약 (Kendall W={W0})'],
['<b>H3.</b> 접근성이 높은 지역은 기준시간 내 의료이용률도 높은가?<br>→ 접근이 가능한 지역이라도 실제 이용률은 낮을 수 있다. 접근성과 이용률의 관계는 분야별로 다르다.','Spearman 상관 + 분야별 회귀(이용률 ~ 취약인구율 + 수도권, HC3) + 분야×취약율 상호작용','산점도 및 회귀선, 접근성과 이용률 비교',f'<span class="ok">지지</span> · 접근성 점수가 이용률보다 평균 {GMIN}~{GMAX}%p 높고, 기울기가 분야별로 다름(상호작용 p{ITP})']])}
<h2>05. 사용 데이터셋</h2>
<p class="note" style="margin-top:0">분석 단위: 전국 250개 시·군·구 (수도권 77개 / 비수도권 173개)</p>
{tbl(['데이터','내용','활용','가설','사이트 반영 상태'],[
['<a target="_blank" href="https://www.data.go.kr/data/15154171/fileData.do">국립중앙의료원 헬스맵</a>','지역별 모니터링 지표 (주제도 분석 지표 2019–2024)','접근성취약인구율, 기준시간 내 의료이용률','H1–H3','<span class="ok">반영 · 2024년 값</span>'],
['<a target="_blank" href="https://www.data.go.kr/data/15129688/fileData.do">SGIS 행정구역 경계</a>','시·군·구 경계 및 행정구역 코드','수도권 구분, 데이터 병합, 지도 구현','H1–H3','<span class="warn">지도 경계는 kr-admin-geojson 사용 중 (SGIS로 교체 필요)</span>'],
['<a target="_blank" href="https://www.data.go.kr/data/15159865/fileData.do">보건복지부 고시·공고</a>','분야별 의료취약지 지정 명단','정부 지정 여부 표시 (보조 정보)','지도','<span class="warn">미반영 · 지정 명단 파일 필요</span>'],
['<a target="_blank" href="https://www.data.go.kr/data/15160285/fileData.do">의료기관 정보 · 분만 가능 기관 목록</a>','기관 유형 및 지역별 의료공급 자료','의료공급 요인 탐색 (선택 확장)','보조 분석','<span class="warn">2023년 목록 (지도 카드의 대체 기관)</span>']])}
<h2>06. 구현 방식 — 가설 검증 결과의 시각화</h2>
<div class="box">지역별·분야별 접근성 차이와 의료이용 양상을 확인하는 웹 지도 (「지도 EDA」 탭)<ul>
<li><b>H1 지역 간 비교</b> — 수도권·비수도권 강조 보기, 수도권 경계선, 집단별 평균 표 (패널 ②)</li>
<li><b>H2 분야 간 비교</b> — 응급·분만·소아 선택(복수 선택 시 분야별 점 표시), 분야별 점수 카드와 '분야 격차형' 표시 (패널 ①, 지역 카드)</li>
<li><b>H3 접근성과 이용</b> — 접근성 점수와 기준시간 내 이용률 산점도(회귀선 포함, 패널 ④), '접근 양호·이용 저조' 지역 표시 (패널 ③)</li></ul>
<span class="note">통계 검정은 별도 분석 코드로 수행하고, 웹 지도는 결과 확인에 활용한다.</span></div>
<h2>07. 참고문헌</h2>
<div class="box"><ol style="font-size:13px">
<li>필수의료 강화 지원 및 지역 간 의료격차 해소를 위한 특별법, 법률 제21439호 (2026), 제2조·제3조.</li>
<li>보건복지부. (2023). 필수의료 지원대책: 중증·응급, 분만, 소아진료 중심으로 (pp. 1–3, 6–7). <a target="_blank" href="https://www.mohw.go.kr/board.es?mid=a10503010100&bid=0027&act=view&list_no=374812">링크</a></li>
<li>정태욱. (2024). 지역 응급의료체계 자원과 접근성이 병원 밖 급성심정지 환자의 응급실 내원 직후 사망에 미치는 영향. 한국산학기술학회논문지, 25(3), 55–72. <a target="_blank" href="https://doi.org/10.5762/KAIS.2024.25.3.55">https://doi.org/10.5762/KAIS.2024.25.3.55</a></li>
<li>Kang, M., Choe, Y. J., Min, H. S., Kim, S., &amp; Choe, S.-A. (2024). Timely access to secondary pediatric services in Korea: A key to reducing child and adolescent mortality. <i>Epidemiology and Health, 46</i>, e2024059. <a target="_blank" href="https://doi.org/10.4178/epih.e2024059">https://doi.org/10.4178/epih.e2024059</a></li>
<li>국립중앙의료원. 헬스맵 주제도 분석 지표정의서 (2026.05.27) 및 주제도 분석 지표 2019–2024 (0825 수정본).</li></ol>
<details><summary>추가 참고문헌 (발표 자료 외)</summary><ol style="font-size:13px">
<li>김연진, 이태진 (2020). 지역별 응급의료 접근성이 환자의 예후 및 응급의료비 지출에 미치는 영향. 보건행정학회지 30(3):399-408. <a target="_blank" href="https://doi.org/10.4332/KJHPA.2020.30.3.399">링크</a></li>
<li>신한수, 윤아리, 박주원, 서지우 (2024). 모자의료센터 접근성과 모자보건의료 지표와의 연관성. 보건사회연구 45(2):377-395. <a target="_blank" href="https://www.kihasa.re.kr/hswr/assets/pdf/1573/journal-45-2-377.pdf">링크</a></li>
<li>김은석 (2026). 소아청소년과 전문의 분포의 이중 불평등. 보건행정학회지 36(2):229-245. <a target="_blank" href="https://www.kci.go.kr/kciportal/ci/sereArticleSearch/ciSereArtiView.kci?sereArticleSearchBean.artiId=ART003353575">링크</a></li>
<li>김혜란, 김기연, 서지우 (2026). 일본의 주산기 의료체계 분석과 한국에의 시사점. 보건사회연구 46(1):532-551. <a target="_blank" href="https://www.kihasa.re.kr/hswr/assets/pdf/1664/journal-46-1-532.pdf">링크</a></li>
<li>곽미영 외 (2016). 분야별 의료 취약지 선정지표 개발 및 적용. 보건행정학회지. <a target="_blank" href="https://koreascience.kr/article/JAKO201607457887629.pdf">링크</a></li></ol></details></div>
</section>
'''
html=re.sub(r'<section class="tab" id="t-ov">.*?</section>\n',lambda m:OV,html,flags=re.S)
# ---------- 4. 데이터 탭 ----------
ind23=frame(2023)
em_site=[r for r in R.values()]
DT=f'''<section class="tab" id="t-dt">
<h2>데이터 변수 점검 (헬스맵 2024)</h2>
{tbl(['필요 변수','출처','상태'],[
['시군구 코드(연결 키)','시군구 경계(SIG_CD) ↔ 헬스맵 시도명+시군구명','<span class="ok">250/250 연결</span> · 헬스맵은 코드 없이 이름만 제공 → 시도명(강원도·전라북도 구명칭)+시군구명으로 매칭. 군위군은 2019–2023 경북, 2024 대구로 분리 표기 → 2024는 대구 군위군 사용'],
['수도권 구분','시도명','<span class="ok">서울·인천·경기=1 → 수도권 77, 비수도권 173</span>'],
['응급 접근성취약인구율','헬스맵 83 (BBB02)','<span class="ok">지역응급의료센터 30분, 분모 전체 인구, 자가용</span>'],
['분만 접근성취약인구율','헬스맵 93 (BBD01)','<span class="ok">분만가능기관 60분, 분모 가임여성(15–49세)</span>'],
['소아 접근성취약인구율','헬스맵 89 (BBC04)','<span class="ok">소아청소년과 개설 병원(연 입원 50건 이상) 60분, 분모 0–19세</span>'],
['기준시간 내 이용률(TRI)','헬스맵 120·152·147','<span class="ok">결측 없음 (250/250)</span>'],
['관내 이용률(RI)','헬스맵 191(지역응급의료센터 RI)·223(분만 RI)·218(소아청소년과 RI)','<span class="ok">결측 없음</span>'],
['설명변수','헬스맵 2: 인구밀도·노인인구비율·재정자립도·면적당 기관 수·인구당 전문의·가임여성/소아청소년 비율','<span class="ok">2024 결측 없음</span> · 도서산간 비율은 2023까지만 제공 → 지도 카드에 미사용'],
['지정병원(공급) 목록','기관정보.csv(응급 408곳), 분만가능 의료기관 목록(418곳), 소아(864곳)','<span class="warn">2023년 목록 그대로 · 지도 카드의 ’가까운 대체 의료기관’에만 사용. 2024 목록으로 교체 필요</span>'],
['의료취약지 지정 명단','보건복지부 고시','<span class="warn">미반영 (발표 자료 05의 ’정부 지정 여부 표시’)</span>'],
['기준 연도','헬스맵 주제도 분석 지표 2019–2024 (0825 수정)','<span class="ok">2024 확정</span> · 이동시간 기준 격자인구·요양기관 현황 2024.12, 이용률은 2024 청구(심사 ~2025.06)']])}
<h2>이전 버전(2023)과의 차이</h2>
<div class="box"><ul>
<li>이전 사이트의 분만·소아 값은 헬스맵 2023 값과 일치했지만, <b>응급 취약인구율은 250곳 중 49곳이 헬스맵 2023(0825 수정본)과 달랐다</b>(예: 경기 동두천시 20.0 vs 86.8, 전남 순천시 4.9 vs 94.0, 강원 원주시 2.5 vs 99.5). 응급 기준시간 내 이용률·관내 이용률도 다른 파일 기준이었다. 이번 버전은 세 분야 모두 같은 헬스맵 파일에서 가져왔다.</li>
<li>2023→2024 시군구 평균 취약인구율: 응급 {f1(ind23.vr_em.mean())}→{f1(df.vr_em.mean())}%, 분만 {f1(ind23.vr_de.mean())}→{f1(df.vr_de.mean())}%, 소아 {f1(ind23.vr_pe.mean())}→{f1(df.vr_pe.mean())}% (같은 파일 기준).</li></ul></div>
<h2>EDA 점검 메모</h2>
<div class="box"><ul>
<li>값이 0%인 시군구가 많아(수도권 {round(min(d['z'][0] for d in h1)*100)}~{round(max(d['z'][0] for d in h1)*100)}%) 정규성이 기각된다. 그래서 t-검정 대신 비모수 검정을 썼다.</li>
<li>2024년 자료도 250곳 전부에 값이 있어 '자료 없음' 사례는 없다. 지도 탭의 결측 처리는 실제 결측 데이터로 시험하지 못했다.</li>
<li>분석 재현: <code>analysis_2024/analysis.py</code> (헬스맵 엑셀 → 시군구 병합 → H1~H3 → 회귀 → RF → 공간자기상관). 2023을 넣으면 이전 사이트의 분만·소아 결과가 재현된다.</li></ul></div>
</section>
'''
html=re.sub(r'<section class="tab" id="t-dt">.*?</section>\n',lambda m:DT,html,flags=re.S)
# ---------- 5. 검정 결과 ----------
P=lambda p:'&lt;0.001' if p<0.001 else f'{p:.3f}'
h1rows=[[d['f'],f"{f1(d['mm'])} / {f1(d['md'])}",f"{f1(d['nm_'])} / {f1(d['nd'])}",f"{d['c30'][0]} / {d['c30'][1]}",f"{round(d['z'][0]*100)}% / {round(d['z'][1]*100)}%",P(d['p']),P(d['fp']),sg(d['r'],2)] for d in h1]
m30=', '.join(n.split(' ',1)[1] if n.startswith('경기') else n.replace('인천광역시 ','인천 ') for n,_ in res['h1_metro30'])
fsig=[d['f'] for d in h1 if d['fp']<0.05]; fns=[d for d in h1 if d['fp']>=0.05]
FNS='·'.join(d['f']+'(Holm p='+format(d['fp'],'.3f')+')' for d in fns)
h2rows=[[d['g'],d['n'],f1(d['chi']),P(d['p']),f2(d['W']),' / '.join(f2(x) for x in d['rk'])] for d in h2]
h2prows=[[d['pair'],sg(d['md']),sg(d['mdd'],2),sg(d['r'],2),P(d['p'])] for d in res['h2p']]
sens=res['sens']
srows=[[s['lab'],f1(s['mean']),f1(s['chi']),P(s['p']),f2(s['W']),' / '.join(f2(x) for x in s['rk'])] for s in sens]
h3rows=[[d['f'],f1(d['acc']),f1(d['tri']),f1(d['gap']),P(d['p']),f2(d['rho']),f"{f1(d['gm'])} / {f1(d['gn'])}",P(d['gp'])] for d in h3]
h3rrows=[[d['f'],f"{f2(d['b'])} ({f2(d['bl'])} ~ {f2(d['bh'])})",P(d['bp']),f"{f1(d['mb'])} ({f2(d['ml'])} ~ {f2(d['mh'])})",P(d['mp']),f2(d['r2']),d['n0'],f"{f1(d['t0'])} / {f1(d['t0m'])}"] for d in h3r]
sl=it['sl']
ems=[d for d in h3r if d['f']=='응급'][0]
cmp_rows=[]
for k,nm in [('em','응급'),('de','분만'),('pe','소아')]:
    for g,gn in [(1,'수도권'),(0,'비수도권')]:
        a=ind23[ind23.m==g]['vr_'+k].mean(); b=df[df.m==g]['vr_'+k].mean(); cmp_rows.append([nm,gn,f1(a),f1(b),sg(b-a)])
f_h1,f_h2,f_h3=figs.fig_h1(df),figs.fig_h2(df),figs.fig_h3(df,res)
def exp_block(e):
    rows=''.join(f'<tr><td>{a}</td><td>{f2(b)}</td><td>{f2(l)} ~ {f2(h)}</td><td>{P(p)}</td></tr>' for a,b,l,h,p in e['coef'])
    top=', '.join(f'{a} {v:.0f}%' for a,v in e['top'])
    return f"<details><summary>{e['f']} 영향요인 (OLS, HC3) — R²={f2(e['r2'])}, 조정 R²={f2(e['ar2'])}, RF 교차검증 R²={f2(e['cv'])}, 최대 VIF={f1(e['vif'])}, 잔차 Moran's I={f2(e['moran'])} (p={e['mp']:.3f})</summary><table><thead><tr><th>변수</th><th>계수</th><th>95% CI</th><th>p</th></tr></thead><tbody>{rows}</tbody></table><p class='note'>RF 순열 중요도 상위(상대 %): {top}</p></details>"
dv=res['deliv']
DVP='&lt;0.001' if dv['p']<0.001 else '='+format(dv['p'],'.3f')
RS=f'''<section class="tab" id="t-rs">
<p class="x-note">모든 수치는 헬스맵 주제도 분석 지표 <b>2024년</b> 값, 시군구 n=250 (수도권 77 / 비수도권 173) 기준. p값은 양측 검정.</p>
<h2>H1. 수도권 vs 비수도권</h2>
{tbl(['분야','수도권 평균 / 중앙값','비수도권 평균 / 중앙값','30% 이상 시군구 수(수도/비수도)','0%인 시군구 비율','Mann-Whitney p (Holm)','30% 이상 비율 Fisher p (Holm)','rank-biserial r'],h1rows)}
<img class="fig" alt="H1 분포" src="data:image/png;base64,{f_h1}">
<p class="note">세 분야 모두 수도권의 취약인구율이 낮다(응급 r={sg(h1[0]['r'],2)}). 단, 수도권에도 응급 30% 이상인 곳이 {len(res['h1_metro30'])}곳 있다({m30}). 30% 이상 비율의 Fisher 검정은 {'·'.join(fsig) if fsig else '어느 분야도'} 유의하고, {FNS}는 유의하지 않았다. 2023년에는 분만도 유의했다(Holm p=0.028).</p>
<h3>2023 → 2024 집단별 평균 취약인구율(%) 변화</h3>
{tbl(['분야','구분','2023','2024','변화(%p)'],cmp_rows)}
<h2>H2. 분야 간 차이</h2>
{tbl(['집단','n','Friedman χ²(df=2)','p','Kendall W','평균순위 응급/분만/소아'],h2rows)}
{tbl(['쌍(전체 n=250)','평균 차이(%p)','중앙값 차이(%p)','효과크기 r (짝지은 rank-biserial)','Wilcoxon p (Holm)'],h2prows)}
<img class="fig" alt="H2 분포" src="data:image/png;base64,{f_h2}" style="max-width:620px">
<p class="note">사후검정 결과 세 쌍 모두 유의하다. <b>가장 취약한 분야는 응급</b>이고 분만, 소아 순이다. 다만 응급만 30분 기준이고 분만·소아는 60분 기준이며 대상 인구도 달라, 결과는 응급 기준에 따라 달라진다.</p>
<h3>민감도: 응급 기준 대체</h3>
{tbl(['응급 기준 대체','응급 평균 취약율(%)','Friedman χ²','p','W','평균순위 응급/분만/소아'],srows)}
<p class="note">응급의료기관(30분) 기준에서는 응급 평균이 {f1(sens[0]['mean'])}%로 내려가 분만({f1(res['means']['de'])}%)보다 낮아지지만, 평균순위는 응급이 여전히 가장 높다. 권역응급의료센터(60분) 기준에서는 평균순위가 응급 {f2(sens[1]['rk'][0])}, 분만 {f2(sens[1]['rk'][1])}로 <b>분만이 가장 높아진다</b>. '응급이 가장 취약'하다는 결론은 지역응급의료센터 30분 기준에 의존한다.</p>
<h2>H3. 접근성과 실제 이용</h2>
{tbl(['분야','접근성(100−취약율) 평균','기준시간내 이용률 평균','평균 격차(%p)','대응 Wilcoxon p (Holm)','Spearman ρ','격차 수도/비수도 평균','격차 비교 Mann-Whitney p'],h3rows)}
{tbl(['분야','취약율 계수 b (95% CI, HC3)','p','수도권 계수 (95% CI)','p','R²','취약율 0% 시군구 수','그 지역 이용률 평균 / 중앙값'],h3rrows)}
<p class="note">분야×취약율 상호작용 Wald χ²({it['df']})={f1(it['chi'])}, p={P(it['p'])} (시군구 군집 표준오차). 통합모형 기울기: 응급 {sg(sl['em'],2)}, 분만 {sg(sl['de'],2)}, 소아 {sg(sl['pe'],2)}</p>
<img class="fig" alt="H3 산점도" src="data:image/png;base64,{f_h3}">
<div class="box"><ul>
<li>접근성이 높은 지역일수록 이용률도 높다(Spearman {f2(min(d['rho'] for d in h3))}~{f2(max(d['rho'] for d in h3))}). 취약율이 1%p 오르면 기준시간 내 이용률이 약 {f2(min(-d['b'] for d in h3r))}~{f2(max(-d['b'] for d in h3r))}%p 낮아진다.</li>
<li>취약율이 0%인 지역에서도 평균 이용률은 응급 {f1(h3r[0]['t0'])}%, 분만 {f1(h3r[1]['t0'])}%, 소아 {f1(h3r[2]['t0'])}%로 100%에 못 미친다. 응급은 기울기가 가장 완만하다(상호작용 유의).</li>
<li>취약율을 같게 놓으면 분만·소아는 수도권의 이용률이 더 높다(+{f1(h3r[2]['mb'])}~+{f1(h3r[1]['mb'])}%p). 응급은 +{f1(ems['mb'])}%p로 유의하지 않았다(p={ems['mp']:.3f}; 2023년에는 유의).</li>
<li>접근성−이용률 격차는 분만·소아에서 비수도권이 더 크지만, 응급은 수도권이 더 크다({f1(h3[0]['gm'])} vs {f1(h3[0]['gn'])}%p).</li>
<li><b>해석 주의:</b> 취약인구율과 기준시간 내 이용률은 같은 기준시간·기관 정의에 기반한 지표라 기계적 상관이 있을 수 있다. 또 이용률의 분모는 입원 재원일수(실제 이용자)이고 취약인구율의 분모는 거주 인구라 단위가 다르다. 시군구 단위 분석이므로 개인 수준의 인과로 해석할 수 없다.</li></ul></div>
<h2>부록 · 탐색: 영향요인 회귀 (발표 자료 외)</h2>
{''.join(exp_block(e) for e in res['ex'])}
<p class="note">인구밀도를 통제해도 수도권 계수는 양(+)이다. "수도권이라서 낮다"보다 "인구밀도가 높은 곳에서 낮다"가 더 정확한 해석이다. 분만 모형은 다중공선성이 커서(VIF {f1(res['ex'][1]['vif'])}) 기관 밀도 계수의 부호를 해석하면 안 된다. 기관밀도: 응급=면적당 응급의료기관, 분만=면적당 분만가능기관, 소아=면적당 종합병원. 공간자기상관은 시군구 중심점 기준 최근접 6곳 가중치로 계산했다(인접 경계 기준 아님).</p>
<h3>분만가능기관 유무별 비교 (지역 단위)</h3>
<p class="note">관내 분만가능기관이 없는 {dv['n0']}개 시군구의 평균 분만 취약인구율은 {f1(dv['v0'])}%, 있는 {dv['n1']}개는 {f1(dv['v1'])}%였다(Mann-Whitney p{DVP}; 헬스맵 '면적 당 분만가능기관 수' &gt; 0 기준).</p>
</section>
'''
html=re.sub(r'<section class="tab" id="t-rs">.*?</section>\n',lambda m:RS,html,flags=re.S)
# ---------- 6. map tab text + panel ④ ----------
html=html.replace('(2023 기준, 시군구 250곳)','(헬스맵 2024 기준, 시군구 250곳)')
P4='''<div class="x-panel"><h4>④ 접근성과 이용률 (H3)</h4>
<div class="x-2" style="margin-top:0"><div><div class="x-mut">분야</div><select id="x-sf"><option value="0">응급</option><option value="1">분만</option><option value="2">소아</option></select></div><div class="x-hint" style="margin:0">점 클릭 = 지역 선택<br>선 = 수도권 여부 통제 회귀</div></div>
<div id="x-sc"></div></div>
<div id="x-cards"></div>'''
html=html.replace('<div id="x-cards"></div>',P4,1)
html=html.replace("{k:'de',name:'분만',color:'#6a2a9a',crit:'분만실 60분'","{k:'de',name:'분만',color:'#6a2a9a',crit:'분만가능기관 60분 · 가임여성 기준'")
html=html.replace("{k:'pe',name:'소아',color:'#0f857d',crit:'소아청소년과 60분'","{k:'pe',name:'소아',color:'#0f857d',crit:'2차 소아의료기관 60분 · 0–19세 기준'")
html=html.replace("crit:'지역응급의료센터 30분'","crit:'지역응급의료센터 30분 · 전체 인구 기준'")
html=html.replace("var EL=[['vuln_er','응급실 30분 기준 취약율(%)'],['vuln_reg60','권역응급 60분 기준 취약율(%)'],['vuln_ob','산부인과 60분 기준 취약율(%)'],['vuln_hr','고위험분만 90분 기준 취약율(%)'],['dens','100㎢당 기관 수'],['spec','인구 10만 명당 전문의 수'],['kids','소아 인구비율(%)'],['fert','가임여성 비율(%)']];",
 "var EL=[['vuln_er','응급의료기관 30분 기준 취약율(%)'],['vuln_reg60','권역응급의료센터 60분 기준 취약율(%)'],['vuln_ob','산부인과 개설 병원 60분 기준 취약율(%)'],['vuln_hr','권역모자의료센터 90분 기준 취약율(%)'],['dens','면적당 기관 수(응급의료기관/분만가능기관)'],['births','분만 건수(건)'],['spec','인구 10만 명당 전문의 수'],['kids','소아청소년 인구비율(%)'],['fert','가임여성 비율(%)']];")
assert "분만가능기관 60분" in html and "권역모자의료센터 90분" in html
# vr23 change row in card
html=html.replace(""" h+='<tr><td class="l">접근성−이용률(%p)</td>""",""" if(r.vr23&&nn(r.vr23[j]))h+='<tr><td class="l">2023 취약인구율(%)</td><td>'+fmt(r.vr23[j])+' <span class="x-df">(2024 '+sg(vr-r.vr23[j])+')</span></td><td></td><td></td></tr>';
 h+='<tr><td class="l">접근성−이용률(%p)</td>""",1)
SC=r'''
/* ④ 산점도 (H3) */
var sf=0;
function scatter(){var el=$('x-sc');if(!el)return;var j=sf,W=330,Hh=230,L=34,B=28,T=8,Rr=8,pw=W-L-Rr,ph=Hh-T-B;
 function X(v){return L+v/100*pw;}function Y(v){return T+(1-v/100)*ph;}
 var s='<svg viewBox="0 0 '+W+' '+Hh+'" style="width:100%;height:auto;display:block" id="x-scs">';
 for(var t=0;t<=100;t+=25){s+='<line x1="'+X(t)+'" x2="'+X(t)+'" y1="'+T+'" y2="'+(T+ph)+'" stroke="#eef1f6"/><line x1="'+L+'" x2="'+(L+pw)+'" y1="'+Y(t)+'" y2="'+Y(t)+'" stroke="#eef1f6"/>'
  +'<text x="'+X(t)+'" y="'+(Hh-14)+'" font-size="9" text-anchor="middle" fill="#667085">'+t+'</text><text x="'+(L-4)+'" y="'+(Y(t)+3)+'" font-size="9" text-anchor="end" fill="#667085">'+t+'</text>';}
 s+='<text x="'+(L+pw/2)+'" y="'+(Hh-2)+'" font-size="9.5" text-anchor="middle" fill="#344054">접근성 점수 (100−취약인구율)</text>';
 s+='<text transform="translate(9,'+(T+ph/2)+') rotate(-90)" font-size="9.5" text-anchor="middle" fill="#344054">기준시간 내 이용률(%)</text>';
 var k=FI[j].k,cf=D.h3&&D.h3[k];
 if(cf){[[1,'#1565c0'],[0,'#e08a3c']].forEach(function(g){var pts=[];for(var a=0;a<=100;a+=2){var vr=100-a,y=cf.a+cf.b*vr+cf.mb*g[0];if(y>=0&&y<=100)pts.push(X(a).toFixed(1)+','+Y(y).toFixed(1));}
  if(pts.length>1)s+='<polyline points="'+pts.join(' ')+'" fill="none" stroke="'+g[1]+'" stroke-width="1.8" opacity=".9"/>';});}
 var selPt='';
 codes.forEach(function(c){var r=R[c];if(!nn(r.vr[j])||!nn(r.tri[j]))return;var ing=inGroup(r),fl=isFlag(c,j);
  var cx=X(100-r.vr[j]).toFixed(1),cy=Y(r.tri[j]).toFixed(1),col=r.m?'#1565c0':'#e08a3c';
  var p='<circle data-c="'+c+'" cx="'+cx+'" cy="'+cy+'" r="'+(c===sel?5:2.6)+'" fill="'+col+'" fill-opacity="'+(ing?0.6:0.08)+'" stroke="'+(c===sel?'#000':(fl&&st.fl?'#e65100':'none'))+'" stroke-width="'+(c===sel?1.6:1)+'" style="cursor:pointer"><title>'+esc(r.f)+' · 점수 '+(100-r.vr[j]).toFixed(1)+' · 이용률 '+r.tri[j].toFixed(1)+'%</title></circle>';
  if(c===sel)selPt=p;else s+=p;});
 s+=selPt+'</svg>';
 s+='<div class="x-row" style="font-size:11px"><span><span class="x-d" style="background:#1565c0;border-radius:50%"></span>수도권</span><span><span class="x-d" style="background:#e08a3c;border-radius:50%"></span>비수도권</span><span class="x-mut">주황 테두리 = 접근 양호·이용 저조</span></div>';
 el.innerHTML=s;}
$('x-sc').addEventListener('click',function(e){var c=e.target.getAttribute&&e.target.getAttribute('data-c');if(c)select(c,true);});
$('x-sf').addEventListener('change',function(){sf=Number(this.value);scatter();});
'''
html=html.replace("/* 컨트롤 */",SC+"\n/* 컨트롤 */",1)
# call scatter on update & select; sync default field with first checked
html=html.replace("drawDots();legend(idx,ramp);updateTop();groupStats(idx);flist(idx);renderCards();}","drawDots();legend(idx,ramp);updateTop();groupStats(idx);flist(idx);renderCards();if(idx.length&&idx.indexOf(sf)<0){sf=idx[0];$('x-sf').value=String(sf);}scatter();}",1)
html=html.replace("renderCards();updateTop();var s=$('x-side')","renderCards();updateTop();scatter();var s=$('x-side')",1)
assert html.count('scatter();')>=3 and '2023 취약인구율' in html
# function hoisting: scatter declared inside initMap after update() calls; update() is called at end -> fine since function decl hoisted; but 'var sf' must be defined before first update() -> update() is at end, OK.
# footer
html=re.sub(r'<footer>.*?</footer>','<footer>EDA 프로토타입 · 원자료: 국립중앙의료원 헬스맵 주제도 분석 지표 2019–2024(2024년 값 사용), 지표정의서(2026.05.27) · 기관 위치: 응급 기관정보·분만가능 의료기관 목록(2023) · 시군구 경계: kr-admin-geojson</footer>',html,flags=re.S)
# CSS additions
html=html.replace('</style>','.ov3{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}@media(max-width:900px){.ov3{grid-template-columns:1fr}}.ov3 .box{margin:0}\n.kv{display:flex;justify-content:space-between;border-bottom:1px dashed var(--line);padding:3px 0}\ncode{background:#eef2f8;padding:1px 5px;border-radius:4px;font-size:12px}\n</style>',1)
out=sys.argv[1]
open(out,'w',encoding='utf-8').write(html)
json.dump(res,open(S+'/res2024.json','w'),ensure_ascii=False,default=float)
print('written',len(html))
