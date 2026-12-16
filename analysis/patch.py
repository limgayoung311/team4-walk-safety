# -*- coding: utf-8 -*-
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
# 계수 표기: 마이너스 기호(−) 통일, 2자리로 0.00이 되는 작은 값은 유효숫자 1개가 나올 때까지 자릿수를 늘림
def cf(x,d=2):
    while d<5 and x!=0 and round(abs(x),d)==0: d+=1
    return sg(x,d)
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
html=html.replace('<title>필수의료 접근성 지역 격차 — EDA 프로토타입</title>','<title>필수의료 접근성 지역 격차</title>')
html=re.sub(r'<header>.*?</header>','<header><h1>공공데이터 기반 필수의료 접근성의 지역 격차 분석</h1><p>응급·분만·소아 · 전국 시군구 250곳(수도권 77 / 비수도권 173) · 국립중앙의료원 헬스맵 2024 기준 · 김하림 · 오정은 · 임가영 · 정유정</p></header>',html,flags=re.S)
# ---------- 3. 연구 개요 ----------
h1,h2,h3,h3r,it=res['h1'],res['h2'],res['h3'],res['h3r'],res['inter']
rr=[d['r'] for d in h1]
ITP='&lt;0.001' if it['p']<0.001 else '='+format(it['p'],'.3f')
itm=res['inter_m']; ITM='&lt;0.001' if itm['p']<0.001 else '='+format(itm['p'],'.3f')
# H3 '분야별로 다르다'의 근거: 기울기 차이(분야×취약률)와 수도권 효과 차이(분야×수도권)
H3SUM=(f'기울기가 분야별로 다름(분야×취약률 p{ITP})' if it['p']<0.05 else f'기울기는 분야 간 비슷(p{ITP})하고, 수도권 이점이 분만·소아에만 있음(분야×수도권 p{ITM})')
W0=f2(h2[0]['W'])
FSIG='·'.join(d['f'] for d in h1 if d['fp']<0.05) or '어느 분야도 아닌 경우'
T0MIN=f1(min(d['t0'] for d in h3r)); T0MAX=f1(max(d['t0'] for d in h3r))
from analysis import is0, vul
# 취약인구율 0%(반올림 0.00%)이면서 이용률 30% 미만인 시군구 수 (H3 분석 대상 = 새로 접근 가능해진 지역 제외)
LT30=[(n,int((df[is0(df['vr_'+k])&~df['h3x_'+k]]['tri_'+k]<30).sum())) for n,k in zip(['응급','분만','소아'],['em','de','pe'])]
LT30N=sum(c for _,c in LT30)
OV=f'''<section class="tab" id="t-ov">
<div class="box" style="background:#f6f8fc">이 보고서는 <b>연구 배경 → 가설과 검증 방법 → 검정 결과</b> 순서로 구성했다. 검정 결과와 가설별 그림은 「검정 결과」 탭에 있고, <a href="eda_map.html">시·군·구 접근성 지도</a>는 결과를 지역별로 찾아보는 탐색적 자료분석(EDA) 도구다.</div>
<h2>01. 연구 배경</h2>
<ol class="bg5">
<li><b>정책이 이 세 분야를 우선 대상으로 삼았다.</b> 보건복지부 「필수의료 지원대책」(2023.1.31)은 중증·응급, 분만, 소아진료를 대상으로 전 국민이 골든타임 안에 거주지 인근에서 24시간 필수의료를 받는 체계를 목표로 한다. 응급은 '적기에 긴급하게 제공해야 하는 분야', 분만·소아는 '인구 감소로 적정 공급이 어려운 분야'로 구분한다.</li>
<li><b>접근 시간이 길수록 결과가 나빠진다.</b> 응급의료 접근성은 환자 예후와 응급의료비 지출에 영향을 준다(김연진·이태진, 2020). 분만취약지 거주 여성은 유산율(4.6% vs 3.6%)과 부적절한 산전관리 비율(7.2% vs 4.4%)이 더 높았고(Kwak et al., 2019), 모자의료센터까지 거리가 먼 지역에서 사망 지표가 높았다(신한수 외, 2024; 모성사망비만 유의).</li>
<li><b>공급이 줄고 지역별로 고르지 않다.</b> 분만의료기관은 2018~2021년 567곳 → 487곳(−14.1%), 소아청소년과 의원은 2017~2022년 3,308곳 → 3,247곳으로 줄었고, 소아청소년과 전공의 확보율은 68.2%(2020) → 27.5%(2022)로 떨어졌다(보건복지부, 2023). 분만 가능 병원이 없는 시군구가 77곳(약 30%)이라는 보고가 있다(김혜란 외, 2026). 이 연구 자료(헬스맵 2024 BAC04 '면적 당 분만가능기관 수', 연 분만 50건 이상 의료기관 기준 — 분만취약지 지원사업 기관은 포함되지 않음)로는 관내에 이런 기관이 없는 시군구가 {res['deliv']['n0']}곳({res['deliv']['n0']*100/250:.1f}%)이다(기준이 달라 수치가 다름, 부록 참고). 비수도권만의 문제도 아니어서, 서울 동작구는 2018~2024년 의원급 분만 청구가 없었다(SBS Biz, 2026.10.01; 보조 근거).</li>
<li><b>접근(잠재)과 이용(실현)은 다르다.</b> Penchansky &amp; Thomas(1981)는 접근을 다차원 개념으로, Guagliardo(2004)는 잠재적 접근과 실현된 접근을 구분했다. 곽미영 외(2016)는 취약지 지표를 접근성과 의료이용 두 축으로 확정했고, 정부의 분만취약지 기준도 60분 내 접근 불가 인구 30% 이상과 해당 기관 이용률 30% 미만을 함께 본다.</li>
<li><b>연구 공백.</b> 선행연구는 한 분야를 넓은 지역 단위로 보거나, 시군구 단위로 여러 분야를 보더라도 취약지를 <b>골라내는 것</b>이 목적이었다. 김연진·이태진(2020)은 응급만 16개 시·도 단위로 분석했고, 시군구 단위 지역 변수와 응급의료 취약지를 반영하지 못한 것을 한계로 밝혔다. 곽미영 외(2016)는 시군구 단위에서 응급실·분만실·소아과 등을 같은 지표(60분 내 접근 불가 인구, 이용률)로 보고 2차 의료취약지 36곳을 선정했으며, 수도권과 광역시 인근에는 취약지가 거의 없다고 서술했지만 지역 간 차이를 통계적으로 비교하지는 않았다. 최신 자료(헬스맵 2024)로 시군구 250곳 전체에서 ① 수도권과 비수도권의 차이, ② 응급·분만·소아 분야 간 차이, ③ 접근성과 실제 이용의 관계를 함께 검정하고, 그 결과를 지역별로 찾아볼 수 있는 지도로 공개한 국내 연구는 이번 문헌 탐색에서 확인하지 못했다(탐색 범위의 한계). 이 연구와 지도 사이트는 이 공백을 채우려는 것이다.</li></ol>
<details><summary>배경 근거 더 보기 (필수의료 정의·분야별 사례)</summary>
<div class="box"><b>필수의료의 정의.</b> 국민의 생명·건강과 직결되며 시급성·중대성에 따라 국가의 정책적 지원이 필요한 의료 <span class="note">(필수의료 강화 지원 및 지역 간 의료격차 해소를 위한 특별법 제2조·제3조; 보건복지부, 2023)</span>
<div class="grid2" style="margin-top:10px"><div><b>법적 배경</b><br>지역필수의료법에 따라 구체적인 필수의료 분야는 보건복지부장관이 정한다 (2027년 3월 11일 시행 예정).</div>
<div><b>선정 근거</b><br>법에 따른 세부 분야 확정 전이므로, 정부의 기존 의료취약지 관리 및 필수의료 지원대책을 근거로 <b>응급·분만·소아</b>를 선정했다.</div></div></div>
<h3>응급·분만·소아의 의료접근성이 중요한 이유</h3>
<p class="note" style="margin-top:0">적시에 필요한 의료서비스를 이용할 수 있는 환경은 환자의 건강과 의료이용에 중요하다.</p>
<div class="ov3">
<div class="box" style="border-top:4px solid var(--em)"><b style="color:var(--em)">응급의료</b><div class="note">급성심정지 환자 내원 직후 사망률 (지역 응급의료체계 수준별)</div>
<div class="kv"><span>우수</span><b>26.5%</b></div><div class="kv"><span>양호</span><b>30.9%</b></div><div class="kv"><span>취약</span><b>33.3%</b></div><div class="note">정태욱 (2024), p. 63, Table 5</div></div>
<div class="box" style="border-top:4px solid var(--de)"><b style="color:var(--de)">분만의료</b><ul style="margin:6px 0 0;padding-left:18px"><li>안전한 분만 환경</li><li>분만진료의 지역 간 격차</li><li>고위험 임산부의 치료시설 접근성 부족</li></ul><div class="note">보건복지부 (2023), pp. 3, 6</div></div>
<div class="box" style="border-top:4px solid var(--pe)"><b style="color:var(--pe)">소아의료</b><div class="note">아동·청소년의 생존</div><div style="margin-top:6px">접근성취약인구율 <b>10%p 증가</b> 시<br>사망률 <b>8% 증가</b></div><div class="note">Kang et al. (2024), p. 2, Table 1</div></div></div>
<div class="box" style="background:#14213d;color:#fff">의료접근성은 환자의 건강과 생존에 관련되므로 <b>지역별·분야별 분석</b>이 필요하다.</div></details>
<h2>02. 연구 목적</h2>
<div class="box"><b>지역별·분야별 접근성 격차를 검증한다</b><div class="note">분석 단위: 전국 시·군·구 | 연구 대상 분야: 응급·분만·소아</div>
<div class="ov3" style="margin-top:8px"><div class="box"><b>01 지역 간 비교</b><br>수도권과 비수도권의 접근성취약인구율 차이 검증</div><div class="box"><b>02 분야 간 비교</b><br>세 분야의 접근성취약인구율 비교 및 상대적 취약 분야 확인</div><div class="box"><b>03 이용과의 관계</b><br>물리적 접근성과 기준시간 내 의료이용률 간 관련성 분석</div></div>
<b>탐색(선택 확장)</b> | 인구밀도·노인인구비율·재정자립도·의료기관 밀도 등 의료 공급·지역 요인과의 관련성 확인<br>
<b>분석 원칙</b> | 검증·재현 가능한 분석으로 격차의 크기와 양상을 보여 주고, 결과는 그래프와 지도로 전달한다.</div>
<h2>03. 연구 지표 — 접근성의 조작적 정의</h2>
<div class="box">접근성취약인구율을 분석 지표로 사용하고, 접근성 점수는 지도 표시용으로 변환한다 (정태욱, 2024의 응급 지표 변환 방식 참고).<div style="font-size:18px;font-weight:800;margin:8px 0">접근성 점수 = 100 − 접근성취약인구율(%)</div></div>
{tbl(['분야','기준 시설','기준시간','대상 인구(분모)','이동수단','헬스맵 취약인구율 지표','기준시간 내 이용률 지표'],[
['<b style="color:var(--em)">응급</b>','지역응급의료센터','30분','전체 인구','자가용(응급 기준)','83. 지역응급의료센터(30분) 접근성 취약 인구율 (BBB02)','120. 지역응급의료센터(30분) TRI (CAB02)'],
['<b style="color:var(--de)">분만</b>','분만가능기관<br><span class="note">연 분만 50건 이상 또는 분만취약지 지원사업 기관</span>','60분','가임여성(15–49세)','자가용+대중교통','93. 분만가능기관(60분) 접근성 취약 인구율 (BBD01)','152. 분만(60분) TRI (CAD01)'],
['<b style="color:var(--pe)">소아</b>','2차 소아의료기관<br><span class="note">소아청소년과 연 입원 50건 이상 병원급 이상</span>','60분','소아청소년(0–19세)','자가용+대중교통','89. 소아청소년과가 개설된 병원(60분) 접근성 취약 인구율 (BBC04)','147. 소아청소년과(60분) TRI (CAC04)']])}
<p class="note">※ 분야별 기준시간 및 대상 인구가 다르므로 동일한 이동시간의 비교는 아니다. 지표 정의는 「헬스맵 주제도 분석 지표정의서」 기준. 이 보고서와 지도에서 '분만 병원'은 지표정의서상 '분만가능기관'을 가리킨다. 단, H3 보조 분석 ②의 유출입 자료는 '분만실' 진료시설 분류를 써서 정의가 다르다.</p>
<h2>04. 연구가설 및 검증 방법</h2>
{tbl(['가설','검증 방법','보조·민감도 분석','결과 (헬스맵 2024, n=250)'],[
['<b>H1.</b> 세 분야(응급·분만·소아) 모두 수도권과 비수도권의 접근성취약인구율에 차이가 있다.','분야별 Shapiro-Wilk 정규성 확인 → Mann-Whitney U, 다중비교 Holm 보정, 효과크기 rank-biserial r','취약인구율 30% 초과 시군구 비율을 Fisher 정확검정으로 비교 (Holm)',f'<span class="ok">세 분야 모두 지지</span> (Holm p&lt;0.001, r = {sg(min(rr),2)} ~ {sg(max(rr),2)}). 보조 Fisher 검정은 {FSIG}만 유의'],
['<b>H2.</b> 분야에 따라 접근성취약인구율에 차이가 있다. 어느 분야가 가장 취약한지는 사후검정으로 도출한다(사전에 특정 분야를 가정하지 않음).','Friedman 검정(시군구 대응 반복측정) + Wilcoxon 부호순위 사후검정(Holm), Kendall W','응급 지표를 지역응급의료센터 30분 / 응급의료기관 30분 / 권역응급의료센터 60분으로 바꿔 결론 유지 여부 확인',f'<span class="ok">지지</span> · 응급 &gt; 분만 &gt; 소아 (Kendall W={W0}). <span class="warn">응급 기준을 모든 응급의료기관(30분)으로 넓히면 응급·분만 차이가 유의하지 않음 → ‘응급이 가장 취약’은 응급 기준 정의에 일부 민감(권역 60분 기준에서는 유지)</span>'],
['<b>H3.</b> 접근이 가능한 지역이라도 실제 이용률은 낮을 수 있다. 접근성과 이용률의 관계는 분야별로 다르다.','분야별 Spearman 상관 + 분야별 회귀(기준시간 내 이용률 ~ 취약인구율 + 수도권 여부, HC3 강건 표준오차), 분야 간 차이는 통합모형의 상호작용항(분야×취약인구율 = 기울기 차이, 분야×수도권 = 수도권 이점 차이, 시군구 군집 표준오차)으로 검정','취약인구율 0%인 시군구의 이용률 분포(기술통계). 척도가 달라 두 값의 차이는 직접 검정하지 않고 관계로 본다.<br><b>탐색:</b> 접근 양호·이용 저조 지역의 의료 자원 특성 비교(Fisher, 인구밀도 보정 로지스틱), 유출입으로 본 실제 입원 지역',(f'<span class="ok">지지</span> · ' if it['p']<0.05 else f'<span class="warn">부분 지지</span> · ')+f'취약 0% 시군구 이용률 평균 {T0MIN}~{T0MAX}%(30% 미만 {LT30N}곳, 기술통계), {H3SUM}']])}
<p class="note"><b>H3 설정 근거.</b> 접근성(거주 인구 비율)과 이용률(입원 재원일수 비율)은 척도가 달라 두 값의 차이를 대응 검정으로 해석하기 어렵다. 그래서 H3는 두 지표의 <b>관계</b>와 그 관계의 분야별 차이를 검정하고, '접근 가능하지만 이용이 낮은 지역'은 기술통계로 제시한다.</p>
<p class="note"><b>탐색(선택 확장).</b> 분야별 OLS(HC3)에 수도권 여부·인구밀도·노인인구비율·재정자립도·분야별 기관 밀도 등을 넣고 VIF로 다중공선성, 랜덤포레스트(5겹 교차검증)로 변수 중요도, 잔차 Moran's I로 공간자기상관을 확인한다. 분만 시설 유무에 따른 비교는 산모 개인 자료가 없어, 관내 분만 기관(연 분만 50건 이상) 없음/있음 시군구의 분만 취약인구율 비교로 대체한다.</p>
<h2>05. 사용 데이터셋</h2>
<p class="note" style="margin-top:0">분석 단위: 전국 250개 시·군·구 (수도권 77개 / 비수도권 173개)</p>
{tbl(['데이터','내용','활용','가설','사이트 반영 상태'],[
['<a target="_blank" href="https://www.data.go.kr/data/15154171/fileData.do">국립중앙의료원 헬스맵</a>','지역별 모니터링 지표 (주제도 분석 지표 2019–2024)','접근성취약인구율, 기준시간 내 의료이용률','H1–H3','<span class="ok">반영 · 2024년 값</span>'],
['<a target="_blank" href="https://github.com/vuski/admdongkor">행정동 경계 (vuski/admdongkor)</a>','행정동 경계 HangJeongDong_ver20231231 (통계청 SGIS 행정구역 기반 가공, CC BY 4.0)','수도권 구분, 데이터 병합, 지도 구현','H1–H3','<span class="warn">지도 경계는 kr-admin-geojson 사용 중 (SGIS로 교체 필요)</span>'],
['<a target="_blank" href="https://www.data.go.kr/data/15159865/fileData.do">보건복지부 고시·공고</a>','분야별 의료취약지 지정 명단','정부 지정 여부 표시 (보조 정보)','지도','<span class="ok">반영 · 지도 툴팁·카드의 ✔</span> · 응급 고시 제2024-261호(2024.12, 98곳), 분만 공고 제2026-144호(2025년 기준, 108곳), 소아 공고 제2026-145호(2025년 기준, 22곳)'],
['<a target="_blank" href="https://www.data.go.kr/data/15160285/fileData.do">의료기관 정보 · 분만 가능 기관 목록</a>','응급의료기관·분만가능기관·소아청소년과 개설 병원 위치 (2023)','지도 카드의 가까운 대체 의료기관 (참고용, 검정에는 쓰지 않음)','지도','<span class="warn">2023년 목록 사용(한계)</span> · 지도 카드의 대체 기관(참고용)']])}
<p class="note"><b>자료 기준.</b> 이 보고서의 검정은 <b>헬스맵 주제도 분석 지표 2019–2024 엑셀의 2024년 값</b>으로 했다. 연구 설계 단계에서 쓴 「지역별 모니터링 지표.csv」는 기준연도가 2023이며(분만·소아 취약인구율은 헬스맵 2023년 값과 250곳 모두 같고, 응급은 50곳이 다름), 2024년 값과는 분야별 110곳 이상 다르다. 기관 목록·유출입은 2023년 기준이고, 정부 지정 의료취약지 명단은 응급 2024.12, 분만·소아 2025년 기준이다. 분석 단위가 시군구라 생태학적 오류 때문에 인과로 해석하지 않으며, 평균은 인구 가중 없이 시군구 단순평균이다.</p>
<h2>06. 가설별 시각화 — 무엇을 어떤 그림으로 보여 주나</h2>
<p class="note" style="margin-top:0">모든 그림은 「검정 결과」 탭의 해당 가설 아래에 있다. 통계 검정은 분석 코드(<code>analysis/analysis.py</code>)로 하고, 지도는 개별 지역을 찾아보는 EDA 도구로 쓴다.</p>
{tbl(['가설','그림이 답하는 질문','보고서 그림 (검정과 1:1 대응)','읽는 법','지도에서 확인'],[
['<b>H1</b> 지역 간','수도권과 비수도권의 취약인구율 분포가 다른가? 차이는 얼마나 큰가?','H1-① 분야별 상자+점 그림 (수도권 / 비수도권, 30% 기준선)<br>H1-② 효과크기 r 점 그림 + 취약(30% 초과) 시군구 비율 막대 (Fisher)','상자·점이 위에 있을수록 취약. r이 −1에 가까울수록 수도권이 일관되게 낮음. 막대 위 p가 굵으면 보조 검정도 유의','분야 1개 선택 → 색(점수 낮을수록 진함)과 파란 수도권 경계선, 요약의 수도권·비수도권 평균<br>‘비교 보기 → 수도권 vs 비수도권’ 탭: 취약·보통·양호 비율 막대'],
['<b>H2</b> 분야 간','어느 분야가 가장 취약한가? 같은 시군구 안에서도 그런가? 응급 기준을 바꾸면?','H2-① 세 분야 분포 상자 그림<br>H2-② 짝지은 비교 막대 (같은 시군구에서 어느 분야가 더 취약한 비율)<br>H2-③ 민감도: 응급 기준 3가지의 평균순위 점 그림','②는 진한 회색이 길수록 앞 분야가 더 취약. ③에서 가장 오른쪽 점이 가장 취약한 분야이며, 기준에 따라 바뀌면 결론이 민감하다는 뜻','분야 복수 선택 → 색 = 70점 미만인 분야 수, 요약의 ‘하나라도 70점 미만’ 비율'],
['<b>H3</b> 접근–이용','접근이 좋아도 이용률이 낮은 곳이 있는가? 접근성과 이용률의 관계가 분야마다 다른가?','H3-① 분야별 산점도 (x 취약인구율, y 기준시간 내 이용률, 수도권/비수도권 회귀선)<br>H3-② 분야별 기울기와 95% CI (기울기 차이 검정)<br>H3-③ 취약 0% 시군구의 이용률 분포<br>H3-④ (탐색) 접근 양호·이용 저조 지역과 나머지 지역의 의료 자원 지표 비교','①에서 x=0 세로줄의 점이 아래로 퍼질수록 ‘접근 가능·이용 저조’. ②에서 점 = 기울기, 막대 = 95% CI. 기울기 차이가 유의한지는 제목의 p로 본다(막대가 크게 겹치면 차이가 뚜렷하지 않음). 차이(점수−이용률)는 척도가 달라 검정하지 않는다. ④에서 주황 점이 회색 점보다 오른쪽이면 이용 저조 지역에 그 특성이 더 흔함(★ = 인구밀도 보정 후에도 유의)','‘이용률 함께 보기’ → 접근 양호(70점↑)·이용률 30% 미만 지역 주황 빗금, 지역 카드의 실제 입원 지역(유출입)<br>‘비교 보기 → 이용률 낮은 이유’ 탭: 같은 지역과 이유 후보를 2×2 표·4색 지도로 (H3-④와 같은 정의)'],
['탐색','공급·지역 요인 중 무엇이 취약인구율과 관련되나?','영향요인 회귀 계수표 · RF 변수 중요도 (부록)','계수 부호와 CI. VIF가 크면 해당 계수는 해석하지 않음','—']])}
<h2>07. 참고문헌</h2>
<div class="box"><ol style="font-size:13px">
<li>필수의료 강화 지원 및 지역 간 의료격차 해소를 위한 특별법, 법률 제21439호 (2026), 제2조·제3조.</li>
<li>보건복지부. (2023). 필수의료 지원대책: 중증·응급, 분만, 소아진료 중심으로. <a target="_blank" href="https://epts.kdi.re.kr/polcTmsesSrvc/them?SEARCH_CTE_SEQ=74775">https://epts.kdi.re.kr/polcTmsesSrvc/them?SEARCH_CTE_SEQ=74775</a></li>
<li>정태욱. (2024). 지역 응급의료체계 자원과 접근성이 병원 밖 급성심정지 환자의 응급실 내원 직후 사망에 미치는 영향. 한국산학기술학회논문지, 25(3), 55–72. <a target="_blank" href="https://doi.org/10.5762/KAIS.2024.25.3.55">https://doi.org/10.5762/KAIS.2024.25.3.55</a></li>
<li>Kang, M., Choe, Y. J., Min, H. S., Kim, S., &amp; Choe, S.-A. (2024). Timely access to secondary pediatric services in Korea: A key to reducing child and adolescent mortality. <i>Epidemiology and Health, 46</i>, e2024059. <a target="_blank" href="https://doi.org/10.4178/epih.e2024059">https://doi.org/10.4178/epih.e2024059</a></li>
<li>국립중앙의료원. (2026). 헬스맵 주제도 분석 지표정의서(2026.05.27) 및 주제도 분석 지표 2019–2024(0825 수정본).</li></ol>
<details open><summary>선행연구 및 배경 자료</summary><ol style="font-size:13px">
<li>Penchansky, R., &amp; Thomas, J. W. (1981). The concept of access: Definition and relationship to consumer satisfaction. <i>Medical Care, 19</i>(2), 127–140. <a target="_blank" href="https://doi.org/10.1097/00005650-198102000-00001">https://doi.org/10.1097/00005650-198102000-00001</a></li>
<li>Guagliardo, M. F. (2004). Spatial accessibility of primary care: Concepts, methods and challenges. <i>International Journal of Health Geographics, 3</i>, 3. <a target="_blank" href="https://doi.org/10.1186/1476-072X-3-3">https://doi.org/10.1186/1476-072X-3-3</a></li>
<li>Kwak, M. Y., Lee, S. M., Lee, T. H., Eun, S. J., Lee, J. Y., &amp; Kim, Y. (2019). Accessibility of prenatal care can affect inequitable health outcomes of pregnant women living in obstetric care underserved areas: A nationwide population-based study. <i>Journal of Korean Medical Science, 34</i>(1), e8. <a target="_blank" href="https://doi.org/10.3346/jkms.2019.34.e8">https://doi.org/10.3346/jkms.2019.34.e8</a></li>
<li>우형준. (2026, 10월 1일). 서울 동작구도 7년째 분만 '0건'…수도권까지 번진 분만 공백. <i>SBS Biz</i>. <a target="_blank" href="https://biz.sbs.co.kr/article/20000337747">https://biz.sbs.co.kr/article/20000337747</a> <span class="note">(보조 근거)</span></li>
<li>김연진, 이태진. (2020). 지역별 응급의료 접근성이 환자의 예후 및 응급의료비 지출에 미치는 영향. <i>보건행정학회지, 30</i>(3), 399–408. <a target="_blank" href="https://doi.org/10.4332/KJHPA.2020.30.3.399">https://doi.org/10.4332/KJHPA.2020.30.3.399</a></li>
<li>신한수, 윤아리, 박주원, 서지우. (2024). 모자의료센터 접근성과 모자보건의료 지표와의 연관성. <i>보건사회연구, 45</i>(2), 377–395. <a target="_blank" href="https://www.kihasa.re.kr/hswr/assets/pdf/1573/journal-45-2-377.pdf">https://www.kihasa.re.kr/hswr/assets/pdf/1573/journal-45-2-377.pdf</a></li>
<li>김혜란, 김기연, 서지우. (2026). 일본의 주산기 의료체계 분석과 한국에의 시사점. <i>보건사회연구, 46</i>(1), 532–551. <a target="_blank" href="https://www.kihasa.re.kr/hswr/assets/pdf/1664/journal-46-1-532.pdf">https://www.kihasa.re.kr/hswr/assets/pdf/1664/journal-46-1-532.pdf</a></li>
<li>곽미영, 이태호, 홍현석, 나백주, 김윤. (2016). 분야별 의료 취약지 선정지표 개발 및 적용. <i>보건행정학회지, 26</i>(4), 315–324. <a target="_blank" href="https://doi.org/10.4332/KJHPA.2016.26.4.315">https://doi.org/10.4332/KJHPA.2016.26.4.315</a></li></ol></details></div>
</section>
'''
html=re.sub(r'<section class="tab" id="t-ov">.*?</section>\n',lambda m:OV,html,flags=re.S)
# ---------- 4. 데이터 탭 ----------
ind23=frame(2023)
from flows import load as _fl, summary as _fs
_F,_=_fl(); RIC={k:_fs(_F[k])['관내'].reindex(ind23.index).corr(ind23['inn_'+k]) for k in ['em','de','pe']}
em_site=[r for r in R.values()]
# 2023 자료(유출입·기관 목록) 사용 근거: 2023 유출입 ↔ 2024 RI, 취약인구율 2023 ↔ 2024 안정성
from scipy import stats as _st
def _yr(k,nm):
    a=ind23['vr_'+k]; b=df['vr_'+k].reindex(a.index); d=b-a
    c24=_fs(_F[k])['관내'].reindex(df.index).corr(df['inn_'+k])
    return c24,(d.abs()<=5).mean(),[nm,f"{RIC[k]:.3f} / {c24:.3f}",f2(_st.spearmanr(a,b)[0]),f"{int((d.abs()>5).sum())}곳 ({(d.abs()>5).mean()*100:.0f}%)",f"{int((vul(a)!=vul(b)).sum())}곳"]
_YR=[_yr(k,nm) for k,nm in [('em','응급'),('de','분만'),('pe','소아')]]
YR_TBL=tbl(['분야','유출입(2023) 관내 입원 비율 ↔ 헬스맵 관내 이용률(RI) 상관<br>2023 RI / 2024 RI','취약인구율 2023 ↔ 2024<br>순위상관(Spearman ρ)','1년 사이 5%p 넘게<br>바뀐 시군구','취약 기준(30% 초과)을<br>넘나든 시군구'],[y[2] for y in _YR])
YR_C=min(y[0] for y in _YR); YR_S=min(y[1] for y in _YR); YR_SX=max(y[1] for y in _YR)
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
['시군구 간 유출입','유출입_급성기입원·요양종별·응급의료기관 구분·진료과목·진료시설·질환.csv (2023, 거주지=지역2, 기관 소재지=지역1, 입원건수)','<span class="ok">250×250 연결</span> · 군위군 47720→27720 변환 · <span class="warn">2023년 자료 사용(한계)</span> · 2024년 유출입 자료가 없어 2023년 것을 씀. 2024 이용 양상과 거의 같음(아래 ‘2023 자료 사용 근거’ 참고)'],
['지정병원(공급) 목록','기관정보.csv(응급 408곳), 분만가능 의료기관 목록(418곳), 소아(864곳)','<span class="warn">2023년 목록 사용(한계)</span> · 지도 카드의 ‘가까운 대체 의료기관’(직선거리 참고용)에만 쓰고 검정에는 쓰지 않음. 2024년 기준 기관 목록 원자료를 확보하지 못해 2023년 목록을 그대로 둠'],
['의료취약지 지정 명단','팀 site/data/data.js (build_site_data.py, 보건복지부 고시 제2024-261호·공고 제2026-144호·제2026-145호 명단)','<span class="ok">250/250 연결 · 지도 툴팁·카드에 ✔ 표시</span> · 응급 98곳(2024.12)·분만 108곳(2025년 기준, A·B·C등급)·소아 22곳(2025년 기준) · 군위 47720→27720 변환'],
['기준 연도','헬스맵 주제도 분석 지표 2019–2024 (0825 수정)','<span class="ok">2024 확정</span> · 이동시간 기준 격자인구·기관: 응급 요양기관 현황 2024.12, 분만·소아 요양기관 현황 2025.6·운영현황조사 2025.11(지표정의서 95·99쪽), 이용률은 2024 청구(심사 ~2025.06)']])}
<h3>2023 자료 사용 근거</h3>
<p class="note" style="margin-top:0">시군구 간 유출입과 기관 목록은 2024년 자료를 구하지 못해 2023년 것을 쓴다. 유출입은 지도 카드의 「실제 입원한 지역」과 H3 보조 분석에, 기관 목록은 지도 카드의 대체 기관(참고용)에만 쓰고, 검정에 쓴 취약인구율·이용률은 모두 2024년 값이다. 2023 자료가 2024 상황을 대표할 수 있는지 아래처럼 확인했다.</p>
{YR_TBL}
<div class="box"><ul>
<li><b>유출입</b>: 2023 유출입으로 다시 계산한 관내 입원 비율은 헬스맵 2023 RI와 거의 같고, <b>2024 RI와도 상관이 {YR_C:.2f} 이상</b>이다. 응급은 RI 정의와 같게 지역응급의료센터 입원만 집계했다. 유출입은 입원 건수, RI는 입원 재원일수 기준이라 단위는 다르지만 값이 거의 일치해, 2023 유출입을 2024 이용 양상을 대표하는 자료로 보고 지도 카드의 「실제 입원한 지역」 근거로 쓴다.</li>
<li><b>접근성</b>: 취약인구율도 1년 사이 시군구 순위가 거의 그대로이고, 세 분야 모두 약 {YR_S*100:.0f}%({YR_S*100:.1f}~{YR_SX*100:.1f}%)의 시군구가 5%p 이내로만 바뀌었다. 크게 바뀐 곳은 기관이 새로 생기거나 없어진 곳으로 보이며, 새 기관이 생겨 취약인구율이 크게 낮아진 시군구는 이용률에 아직 반영되지 않았을 수 있어 H3 분석과 「이용률 낮은 이유」에서 뺐다.</li>
<li><b>검정 결론</b>: H1을 2023년 값으로 다시 검정해도 세 분야 모두 수도권이 덜 취약하다는 결론은 같다(보조 검정인 분만 30% 초과 비율 Fisher만 유의 경계).</li></ul></div>
<h2>EDA 점검 메모</h2>
<div class="box"><ul>
<li>값이 0%(소수 둘째 자리 반올림 0.00%, 지도의 100점과 같은 기준)인 시군구가 많아(수도권 {round(min(d['z'][0] for d in h1)*100)}~{round(max(d['z'][0] for d in h1)*100)}%) 분포가 0에 몰려 있다. Shapiro-Wilk 정규성 검정이 6개 집단(3분야×수도권/비수도권) 모두 기각되어(최대 p={max(max(d['sw']) for d in h1):.1e}) t-검정 대신 비모수 검정을 썼다.</li>
<li>분석 재현: <code>analysis/analysis.py</code> (헬스맵 엑셀 → 시군구 병합 → H1~H3 → 회귀 → RF → 공간자기상관).</li></ul></div>
</section>
'''
html=re.sub(r'<section class="tab" id="t-dt">.*?</section>\n',lambda m:DT,html,flags=re.S)
# ---------- 5. 검정 결과 ----------
P=lambda p:'&lt;0.001' if p<0.001 else f'{p:.3f}'
h1rows=[[d['f'],f"{d['sw'][0]:.1e} / {d['sw'][1]:.1e}",f"{f1(d['mm'])} / {f1(d['md'])}",f"{f1(d['nm_'])} / {f1(d['nd'])}",f"{d['c30'][0]} / {d['c30'][1]}",f"{round(d['z'][0]*100)}% / {round(d['z'][1]*100)}%",P(d['p']),P(d['fp']),sg(d['r'],2)] for d in h1]
m30=', '.join(n.replace('경기도 ','경기 ').replace('인천광역시 ','인천 ').replace('서울특별시 ','서울 ') for n,_ in res['h1_metro30'])
fsig=[d['f'] for d in h1 if d['fp']<0.05]; fns=[d for d in h1 if d['fp']>=0.05]
FNS='·'.join(d['f']+'(Holm p='+format(d['fp'],'.3f')+')' for d in fns)
h2rows=[[d['g'],d['n'],f1(d['chi']),P(d['p']),f2(d['W']),' / '.join(f2(x) for x in d['rk'])] for d in h2]
h2prows=[[d['pair'],sg(d['md']),sg(d['mdd'],2),sg(d['r'],2),P(d['p'])] for d in res['h2p']]
sens=res['sens']
# 민감도 문단의 서술 방향이 수치와 맞는지 확인 (값이 바뀌면 문장을 다시 써야 함)
assert sens[0]['ed_p']>=0.05 and sens[1]['ed_p']<0.05 and sens[1]['ed_r']>0 and sens[1]['mean']>res['means']['de'], 'H2 민감도 서술 확인 필요'
srows=[[s['lab'],f1(s['mean']),f1(s['chi']),P(s['p']),f2(s['W']),' / '.join(f2(x) for x in s['rk'])] for s in sens]
h3rows=[[d['f'],f2(d['rho']),f1(d['tri']),f"{r['n0']}곳",f"{f1(r['t0'])} / {f1(r['t0m'])}",f"{(df[is0(df['vr_'+k])&~df['h3x_'+k]]['tri_'+k]<30).sum()}곳"] for d,r,k in zip(h3,h3r,['em','de','pe'])]
LT30TXT=(('이용률 30% 미만인 곳도 '+', '.join(f'{n} {c}곳' for n,c in LT30 if c)+' 있다') if any(c for _,c in LT30) else '이용률 30% 미만인 곳은 없다')+'('+''.join(f'{n} 0곳, ' for n,c in LT30 if not c)+'그림 H3-③)'
h3rrows=[[d['f'],f"{sg(d['b'],2)} ({sg(d['bl'],2)}, {sg(d['bh'],2)})",P(d['bp']),f"{sg(d['mb'],1)} ({sg(d['ml'],1)}, {sg(d['mh'],1)})",P(d['mp']),f2(d['r2']),d['n0'],f"{f1(d['t0'])} / {f1(d['t0m'])}"] for d in h3r]
sl=it['sl']
ems=[d for d in h3r if d['f']=='응급'][0]
H3XTXT='; '.join(f"{nm} "+', '.join(v) for nm,v in res['h3x'].items() if v) or '해당 없음'
f_h1,f_h1b,f_h2,f_h2s,f_h3,f_h3b=figs.fig_h1(df),figs.fig_h1b(res),figs.fig_h2(df,res),figs.fig_h2s(res),figs.fig_h3(df,res),figs.fig_h3b(df,res)
de23=res23['h1'][1]; em23=res23['h3r'][0]
# ---- H3 보조 ①: 이용률이 낮은 이유 (지도 '이용률 낮은 이유' 탭과 같은 정의, reasons.py) ----
from reasons import h3_reasons, QB
RQ,RTH=h3_reasons(R,df); f_h3r=figs.fig_h3r(RQ)
def _th(k):
    t=RTH[k]; u='%' if k in ('g300','nicu','bo','bus') else ('병상' if k=='gb' else '명')
    v=f'{t:.1f}{u}' if u=='%' else f'{t:.2f} {u}'
    return {'g300':f'못 가는 주민 {v} 이상','nicu':f'못 가는 주민 {v} 이상','bo':f'입원의 {v} 이상','bus':f'이용 가능 주민 {v} 이하'}.get(k,f'인구 10만 명당 {v} 이하' if t>0 else '0 (종합병원 병상 없음)')
def _or(o): return f"{o['orr']:.1f} ({o['ol']:.1f}~{o['oh']:.1f}), {P(o['op'])}" if o.get('orr') else '—'
RQ_N=tbl(['분야','점수 70점↑ 시군구 (전체)','먼 병원 이용 (이용률 30% 미만)','그중 수도권'],[[f['f'],f['n'],f"{f['na']}곳 ({f['na']/f['n']*100:.0f}%)",f"{f['nm']}곳"] for f in RQ])
RQ_T=''.join(f"<h4 style='margin:12px 0 4px'>{f['f']} (먼 병원 이용 {f['na']}곳 vs 나머지 {f['n']-f['na']}곳)</h4>"+tbl(['이유 후보 (전국에서 가장 나쁜 1/3)','기준값','먼 병원 이용 지역 중','나머지 지역 중','Fisher p (분야 안 Holm)','인구밀도 보정 오즈비 (95% CI), p'],
  [[o['lab'],_th(o['k']),f"{o['pa']:.0f}% ({o['ba']}/{o['na']})",f"{o['pn']:.0f}% ({o['bn']}/{o['nn']})",P(o['ph']),('<b>'+_or(o)+'</b>') if o.get('orr') and o['op']<0.05 else _or(o)] for o in f['rows']]) for f in RQ if f['na']>=10)
RQ_EM=[f for f in RQ if f['na']<10]
RQ_FR='; '.join(f"{f['f']} "+', '.join(f['fresh']) for f in RQ if f['fresh']) or '해당 없음'
RQ_EMTXT=' '.join(f"{f['f']}은 먼 병원 이용 지역이 {f['na']}곳({', '.join(f['names'])})뿐이라 비율 비교·회귀를 하지 않았다." for f in RQ_EM)
def _lst(f,cond): return ', '.join(f"{figs.SHORT[o['k']]}" + (f"(OR {o['orr']:.1f})" if o.get('orr') else '') for o in f['rows'] if cond(o))
RQ_KEEP='; '.join(f"{f['f']}: "+(_lst(f,lambda o:o.get('orr') and o['op']<0.05) or '없음') for f in RQ if f['na']>=10)
RQ_GONE='; '.join(f"{f['f']}: "+(_lst(f,lambda o:o['ph']<0.05 and not (o.get('orr') and o['op']<0.05)) or '없음') for f in RQ if f['na']>=10)
RQ_NONE='; '.join(f"{f['f']}: "+(_lst(f,lambda o:o['ph']>=0.05) or '없음') for f in RQ if f['na']>=10)
RSN=f'''<h3>H3 보조 분석 ① — 접근은 되는데 이용률이 낮은 이유 (탐색)</h3>
<p class="note" style="margin-top:0">H3의 검정은 접근성과 이용률의 <b>관계</b>를 본다. 이 절은 그 관계에서 벗어난 '가까운 병원은 있는데 이용률이 낮은' 지역이 어떤 의료 자원 특성을 함께 갖는지 <b>기술</b>하는 탐색 분석이다. 가설을 검정하지 않으며 원인을 증명하지 않는다. 정의와 값은 지도의 <a href="eda_map.html">‘비교 보기 → 이용률 낮은 이유’</a> 탭과 같다(코드: <code>analysis/reasons.py</code>).</p>
<div class="box"><ul style="margin:0">
<li><b>먼 병원 이용</b>: 점수 70점 이상(취약인구율 30% 이하)인데 기준시간 내 이용률 30% 미만인 시군구. 정부 분만취약지 기준의 '이용률 30% 미만'을 접근 양호 지역에 적용한 것이다. 비교 대상(나머지)은 점수 70점 이상·이용률 30% 이상인 시군구다. 단, <b>2023년엔 취약인구율 30% 초과였다가 2024년에 30% 이하로 10%p 이상 낮아진 시군구</b>({RQ_FR})는 새 기관이 생긴 직후라 이용률(TRI)에 아직 반영되지 않았을 수 있어 두 집단 모두에서 뺐다.</li>
<li><b>이유 후보</b>: 헬스맵 2024 의료 자원 지표 6개(산부인과·소아청소년과 전문의는 해당 분야에만 써서 분야별 5개), 2023 유출입(다른 시군구 종합·상급종합병원 입원 비중), 대중교통(헬스맵 2024 ABC03 '15분 내 정류장 일 4회 이용 가능한 비율'). 전국 250곳 중 <b>가장 나쁜 1/3</b>이면 '해당'으로 본다.</li>
<li><b>검정</b>: 분야마다 2×2 표 Fisher 정확검정(분야 안 Holm 보정). 시골일수록 여러 지표가 함께 나빠지는 것을 걸러내려고 <b>인구밀도(log)를 넣은 로지스틱 회귀</b>(먼 병원 이용 ~ 이유 후보 + log 인구밀도)의 오즈비도 보고한다.</li></ul></div>
{RQ_N}
<figure><figcaption><b>그림 H3-④</b> 이유 후보별로, 먼 병원 이용 지역(주황)과 나머지 지역(회색) 중 그 지표가 전국에서 가장 나쁜 1/3인 비율. 오른쪽 숫자는 인구밀도 보정 오즈비, ★ = 보정 후에도 p&lt;0.05.</figcaption>
<img class="fig" alt="H3 보조: 이용률이 낮은 지역의 의료 자원 특성" src="data:image/png;base64,{f_h3r}"></figure>
{RQ_T}
<div class="box"><ul>
<li><b>먼 병원 이용 지역은 거의 모두 비수도권이다</b>({' · '.join(f"{f['f']} {f['na']}곳 중 수도권 {f['nm']}곳" for f in RQ)}). {RQ_EMTXT}</li>
<li><b>인구밀도를 보정해도 남는 특성</b> — {RQ_KEEP}. 가까운 분만가능기관·소아청소년과 병원은 있어도 <b>큰 종합병원·신생아 중환자실·전문의 같은 상위 진료 자원이 멀거나 적은 지역</b>에서 주민이 기준시간 밖의 병원으로 입원하는 양상과 맞는다(추정).</li>
<li><b>단순 비교에서는 차이가 있었지만 인구밀도 보정 후 사라진 특성</b> — {RQ_GONE}. 인구가 적은 군 지역의 일반적 특성이 함께 나타난 것으로 보는 편이 안전하다.</li>
<li><b>뚜렷한 차이가 없던 특성</b> — {RQ_NONE}. 특히 '다른 지역 큰 병원 입원 비중'(모든 질환, 2023)은 차이가 없어, 이용 저조가 전반적인 대형병원 선호만으로 설명되지는 않는다.</li>
<li><b>해석 주의:</b> 시군구 단위 동시 발생(생태학적) 분석이라 개인의 선택 이유를 알 수 없다. '큰 종합병원 60분 밖'과 기준시간 내 이용률은 둘 다 이동시간 모형에 기반해 일부 기계적으로 겹칠 수 있다. '나쁜 1/3' 경계는 임의 기준이며, 유출입은 2023년, 나머지 지표는 2024년 값이다. 실제 입원 지역은 아래 보조 분석 ②에서 확인한다.</li></ul></div>
'''
def exp_block(e):
    rows=''.join(f'<tr><td>{a}</td><td>{cf(b)}</td><td>{cf(l)}, {cf(h)}</td><td>{P(p)}</td></tr>' for a,b,l,h,p in e['coef'])
    top=', '.join(f'{a} {v:.0f}%' for a,v in e['top'])
    return f"<details><summary>{e['f']} 영향요인 (OLS, HC3, 종속변수: {e['f']} 접근성취약인구율 %) — R²={f2(e['r2'])}, 조정 R²={f2(e['ar2'])}, RF 교차검증 R²={f2(e['cv'])}, 최대 VIF={f1(e['vif'])}, 잔차 Moran's I={f2(e['moran'])} (p={e['mp']:.3f})</summary><table><thead><tr><th>변수</th><th>계수</th><th>95% CI</th><th>p</th></tr></thead><tbody>{rows}</tbody></table><p class='note'>RF 순열 중요도 상위(상대 %): {top}</p></details>"
dv=res['deliv']
_hv=[e for e in res['ex'] if e['vif']>10]
VIFTXT=(' · '.join(f"{e['f']} 모형(최대 VIF {f1(e['vif'])}, {max(e['vifs'],key=e['vifs'].get)})" for e in _hv)+'은 다중공선성이 커서(관례 기준 VIF&gt;10) 서로 겹치는 변수의 계수 크기·부호를 해석하지 않는다.') if _hv else ''
_mo=[e for e in res['ex'] if e['mp']<0.05]
MORTXT=(' · '.join(f"{e['f']} 모형은 잔차에 공간자기상관이 남아(Moran's I={f2(e['moran'])}, p={e['mp']:.3f})" for e in _mo)+' 표준오차가 과소 추정되었을 수 있다.') if _mo else '세 모형 모두 잔차 공간자기상관은 유의하지 않았다.'
DVP='&lt;0.001' if dv['p']<0.001 else '='+format(dv['p'],'.3f')
RS=f'''<section class="tab" id="t-rs">
<p class="x-note">모든 수치는 헬스맵 주제도 분석 지표 <b>2024년</b> 값, 시군구 n=250 (수도권 77 / 비수도권 173) 기준. p값은 양측 검정.</p>
<h2>H1. 수도권 vs 비수도권</h2>
<p class="hyp">세 분야 모두 수도권과 비수도권의 접근성취약인구율에 차이가 있다.</p>
{tbl(['분야','Shapiro-Wilk p (수도/비수도)','수도권 평균 / 중앙값','비수도권 평균 / 중앙값','30% 초과 시군구 수(수도/비수도)','0%인 시군구 비율','Mann-Whitney p (Holm)','30% 초과 비율 Fisher p (Holm)','rank-biserial r'],h1rows)}
<figure><figcaption><b>그림 H1-①</b> 분야별 수도권·비수도권 분포. 점 = 시군구, 상자 = 사분위, ◆ = 평균, 점선 = 취약 기준 30%.</figcaption>
<img class="fig" alt="H1 분포: 세 분야 모두 비수도권의 취약인구율 분포가 더 위에 있다" src="data:image/png;base64,{f_h1}"></figure>
<figure><figcaption><b>그림 H1-②</b> 왼쪽: 효과크기 rank-biserial r (−1에 가까울수록 수도권이 일관되게 낮음). 오른쪽: 취약인구율 30% 초과 시군구 비율과 Fisher 보조검정(굵은 글씨 = 유의).</figcaption>
<img class="fig" alt="H1 효과크기와 30% 이상 비율" src="data:image/png;base64,{f_h1b}"></figure>
<p class="note">6개 집단 모두 정규성이 기각되어 Mann-Whitney U를 썼다. 세 분야 모두 수도권의 취약인구율이 낮다(응급 r={sg(h1[0]['r'],2)}로 가장 큼). 단, 수도권에도 응급 30% 초과인 곳이 {len(res['h1_metro30'])}곳 있다({m30}). 30% 초과 비율의 Fisher 검정은 {'·'.join(fsig) if fsig else '어느 분야도'} 유의하고, {FNS}는 유의하지 않았다. 2023년 값으로 다시 검정해도 {'세 분야 모두 수도권이 덜 취약하다는 결론은 같았고' if all(d['p']<0.05 for d in res23['h1']) else '결론이 일부 달랐고'}, 보조 검정인 분만 30% 초과 비율 Fisher만 2023 Holm p={de23['fp']:.3f} → 2024 p={h1[1]['fp']:.3f}로 유의 경계에 걸쳐 있다. 연도별 자료 비교는 「데이터 변수 점검」 탭의 ‘2023 자료 사용 근거’에 있다.</p>
<h2>H2. 분야 간 차이</h2>
<p class="hyp">분야에 따라 접근성취약인구율에 차이가 있다. 가장 취약한 분야는 사후검정으로 도출한다.</p>
{tbl(['집단','n','Friedman χ²(df=2)','p','Kendall W','평균순위 응급/분만/소아'],h2rows)}
{tbl(['쌍(전체 n=250)','평균 차이(%p)','짝지은 차이의 중앙값(%p)','효과크기 r (짝지은 rank-biserial)','Wilcoxon p (Holm)'],h2prows)}
<figure><figcaption><b>그림 H2</b> ① 세 분야 분포(◆ 평균). ② 같은 시군구 안에서 두 분야를 비교했을 때 어느 쪽이 더 취약한지의 비율 — Friedman·Wilcoxon이 보는 '짝지은' 비교를 그대로 그린 것.</figcaption>
<img class="fig" alt="H2 분야별 분포와 짝지은 비교" src="data:image/png;base64,{f_h2}"></figure>
<p class="note">사후검정 결과 세 쌍 모두 유의하다. 지역응급의료센터 30분 기준에서 <b>가장 취약한 분야는 응급</b>이고 분만, 소아 순이다. 분만 vs 소아는 같은 값(대부분 둘 다 0%)인 시군구가 많아 차이가 작다.</p>
<h3>민감도: 응급 기준 대체</h3>
{tbl(['응급 기준 대체','응급 평균 취약률(%)','Friedman χ²','p','W','평균순위 응급/분만/소아'],srows)}
<figure><figcaption><b>그림 H2-③</b> 응급 기준을 바꿨을 때 분야별 Friedman 평균순위. 오른쪽일수록 취약하다. 오른쪽 글자는 평균순위와 응급·분만을 짝지어 비교한 Wilcoxon 결과를 함께 본 판정이다.</figcaption>
<img class="fig" alt="H2 민감도 분석" src="data:image/png;base64,{f_h2s}" style="max-width:760px"></figure>
<p class="note">응급 기준을 바꾸면 '응급이 가장 취약'하다는 결론의 강도가 달라진다. 응급의료기관(30분) 기준에서는 응급 평균이 {f1(sens[0]['mean'])}%로 내려가 분만({f1(res['means']['de'])}%)보다 낮아지고, 응급·분만을 짝지어 비교한 Wilcoxon 검정에서도 차이가 유의하지 않다(p={P(sens[0]['ed_p'])}, 보정 전). 권역응급의료센터(60분) 기준에서는 Friedman 평균순위가 응급 {f2(sens[1]['rk'][0])}·분만 {f2(sens[1]['rk'][1])}로 거의 같지만, 평균(응급 {f1(sens[1]['mean'])}% vs 분만 {f1(res['means']['de'])}%)과 짝지은 비교(r={f2(sens[1]['ed_r'])}, p={P(sens[1]['ed_p'])}, 보정 전)에서는 <b>응급이 더 취약</b>하다. 따라서 '분야 간 차이가 있다'는 H2는 세 기준 모두에서 유지되고, '응급이 가장 취약'하다는 순위는 응급의 기준 시설을 <b>모든 응급의료기관으로 가장 넓게 잡을 때만</b> 성립하지 않는다. 소아가 가장 덜 취약하다는 점은 세 기준에서 같다. 이 문단의 짝지은 Wilcoxon p는 다중비교 보정 전 값이다. 분야별 기준시간(30/60분)과 대상 인구가 달라 같은 이동시간 비교가 아니라는 점도 함께 밝힌다.</p>
<h2>H3. 접근성과 실제 이용</h2>
<p class="hyp">접근이 가능한 지역이라도 실제 이용률은 낮을 수 있다. 접근성과 이용률의 관계는 분야별로 다르다.</p>
<p class="note" style="margin-top:0"><b>분석 대상.</b> 2023년엔 취약인구율 30% 초과였다가 2024년에 30% 이하로 10%p 이상 낮아진 시군구는 새 기관이 생긴 직후라 이용률(TRI)에 아직 반영되지 않았을 수 있어 그 분야의 H3 분석(상관·회귀·상호작용·그림)에서 뺐다: {H3XTXT}. 분석 시군구 수는 응급 {h3r[0]['n']}, 분만 {h3r[1]['n']}, 소아 {h3r[2]['n']}곳이고, 아래 표의 평균도 이 분석 대상 기준이다(지도의 전국 평균은 250곳 전체라 소수 첫째 자리에서 조금 다를 수 있다). 취약인구율 0%는 소수 둘째 자리에서 반올림해 0.00%인 경우다.</p>
{tbl(['분야','Spearman ρ (접근성 점수, 이용률)','기준시간 내 이용률 평균(%, 분석 대상)','취약인구율 0% 시군구 (2024)','그 지역 이용률 평균 / 중앙값(%)','그중 이용률 30% 미만'],h3rows)}
{tbl(['분야','취약률 계수 b (95% CI, HC3)','p','수도권 계수 (95% CI)','p','R²'],[r[:6] for r in h3rrows])}
<p class="note">통합모형(이용률 ~ 취약률×분야 + 수도권×분야, 시군구 군집 표준오차): 기울기 차이(분야×취약률) Wald χ²({it['df']})={f1(it['chi'])}, p={P(it['p'])} · 수도권 효과 차이(분야×수도권) Wald χ²({itm['df']})={f1(itm['chi'])}, p{ITM}. 통합모형 기울기는 위 분야별 회귀와 같다(응급 {sg(sl['em'],2)}, 분만 {sg(sl['de'],2)}, 소아 {sg(sl['pe'],2)}).</p>
<figure><figcaption><b>그림 H3-①</b> 취약인구율(x)과 기준시간 내 이용률(y). 점 = 시군구, 선 = 수도권 여부를 통제한 분야별 회귀선(수도권 파랑·비수도권 주황). x=0 세로줄의 점이 아래로 퍼질수록 '접근 가능하지만 이용 저조'.</figcaption>
<img class="fig" alt="H3 산점도" src="data:image/png;base64,{f_h3}"></figure>
<figure><figcaption><b>그림 H3-②·③</b> ② 분야별 회귀 기울기와 95% 신뢰구간(제목의 p = 기울기 차이 검정). ③ 취약인구율 0%인 시군구의 이용률 분포(기술통계, 검정 아님).</figcaption>
<img class="fig" alt="H3 기울기와 취약 0% 지역 이용률" src="data:image/png;base64,{f_h3b}"></figure>
<div class="box"><ul>
<li>접근성이 좋은 지역일수록 이용률도 높다(Spearman {f2(min(d['rho'] for d in h3))}~{f2(max(d['rho'] for d in h3))}). 취약률이 1%p 오르면 기준시간 내 이용률이 약 {f2(min(-d['b'] for d in h3r))}~{f2(max(-d['b'] for d in h3r))}%p 낮아진다.</li>
<li><b>접근 가능해도 이용은 낮을 수 있다.</b> 취약률이 0%인 시군구에서도 평균 이용률은 응급 {f1(h3r[0]['t0'])}%, 분만 {f1(h3r[1]['t0'])}%, 소아 {f1(h3r[2]['t0'])}%로 100%에 못 미친다. {LT30TXT}.</li>
{f"<li><b>관계는 분야별로 다르다.</b> 기울기 차이가 유의하다(p={P(it['p'])}). 취약률을 같게 놓으면" if it['p']<0.05 else f"<li><b>관계는 분야별로 다르다 — 기울기가 아니라 수도권 이점에서.</b> 취약률이 오를 때 이용률이 떨어지는 정도(기울기)는 세 분야가 비슷하다({sg(sl['em'],2)}~{sg(min(sl.values()),2)}, 기울기 차이 p={P(it['p'])}). 차이는 수도권 효과에 있다(분야×수도권 p{ITM}). 취약률을 같게 놓으면"} 분만·소아는 수도권의 이용률이 더 높고(+{f1(h3r[2]['mb'])}~+{f1(h3r[1]['mb'])}%p), 응급은 +{f1(ems['mb'])}%p로 유의하지 않았다(p={ems['mp']:.3f}; 2023년 값으로는 p={em23['mp']:.3f}, 2022→2023 변화에 같은 제외 규칙 적용).</li>
<li><b>해석 주의:</b> 접근성(거주 인구 비율)과 이용률(입원 재원일수 비율)은 척도가 달라 두 값의 차이는 검정하지 않았다. 지도의 '접근성 점수 − 이용률'은 지역을 훑어보기 위한 참고값이다. 두 지표는 같은 기준시간·기관 정의에 기반해 기계적 상관이 있을 수 있고, 시군구 단위 분석이라 개인 수준의 인과로 해석할 수 없다. 이용률은 0~100 범위이고 취약인구율 0% 근처에 시군구가 몰려 산점도가 L자 모양이므로, 선형 회귀는 근사이며 기울기는 평균적 경향으로만 해석한다(회귀선이 0 아래로 내려가는 구간은 그리지 않았다).</li></ul></div>
{RSN}
<h2>부록 · 탐색: 영향요인 회귀</h2>
{''.join(exp_block(e) for e in res['ex'])}
<p class="note">세 모형의 종속변수는 분야별 접근성취약인구율(%)이다. <b>인구밀도를 같게 놓으면 수도권 계수는 오히려 양(+)이다</b>(같은 인구밀도라면 수도권이 더 취약). 즉 단순 비교(H1)에서 보인 수도권의 이점은 수도권의 높은 인구밀도로 설명된다. {VIFTXT} {MORTXT} 기관밀도: 응급=면적당 응급의료기관, 분만=면적당 분만가능기관, 소아=면적당 종합병원. 공간자기상관은 시군구 중심점 기준 최근접 6곳 가중치로 계산했다(인접 경계 기준 아님).</p>
<h3>관내 분만 기관(연 분만 50건 이상) 유무별 비교 (지역 단위)</h3>
<p class="note">관내에 연 분만 50건 이상 의료기관이 없는 {dv['n0']}개 시군구의 평균 분만 취약인구율은 {f1(dv['v0'])}%, 있는 {dv['n1']}개는 {f1(dv['v1'])}%였다(Mann-Whitney p{DVP}; 헬스맵 BAC04 '면적 당 분만가능기관 수' &gt; 0 기준 — 연 분만 50건 이상 의료기관만 세며 분만취약지 지원사업 기관은 포함되지 않는다).</p>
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
 "var EL=[['vuln_er','응급의료기관 30분 기준 취약률(%)'],['vuln_reg60','권역응급의료센터 60분 기준 취약률(%)'],['vuln_ob','산부인과 개설 병원 60분 기준 취약률(%)'],['vuln_hr','권역모자의료센터 90분 기준 취약률(%)'],['dens','면적당 기관 수(응급의료기관/분만가능기관)'],['births','분만 건수(건)'],['spec','인구 10만 명당 전문의 수'],['kids','소아청소년 인구비율(%)'],['fert','가임여성 비율(%)']];")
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
html=re.sub(r'<footer>.*?</footer>','<footer>대학 수업 조별 과제(P실무 4조) · 원자료: 국립중앙의료원 헬스맵 주제도 분석 지표 2019–2024(2024년 값 사용), 지표정의서(2026.05.27) · 기관 위치: 응급 기관정보·분만가능 의료기관 목록(2023) · 시군구 경계: kr-admin-geojson</footer>',html,flags=re.S)
# CSS additions
html=html.replace('</style>','.ov3{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}@media(max-width:900px){.ov3{grid-template-columns:1fr}}.ov3 .box{margin:0}\n.kv{display:flex;justify-content:space-between;border-bottom:1px dashed var(--line);padding:3px 0}\ncode{background:#eef2f8;padding:1px 5px;border-radius:4px;font-size:12px}\n.hyp{margin:-4px 0 10px;padding:8px 12px;border-left:4px solid #14213d;background:#f6f8fc;font-weight:600}\nfigure{margin:14px 0}figcaption{font-size:13px;color:#475467;margin-bottom:6px}\n.bg5{padding-left:20px}.bg5 li{margin:0 0 8px;line-height:1.6}\n</style>',1)
out=sys.argv[1]
open(out,'w',encoding='utf-8').write(html)
json.dump(res,open(S+'/res2024.json','w'),ensure_ascii=False,default=float)
print('written',len(html))
