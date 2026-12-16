# 유출입(2023) 결과를 사이트에 반영: 지도 카드 '실제 이용 지역', H3 하위 절, 데이터 탭
import sys,os,re,json; sys.path.insert(0,os.path.dirname(__file__))
from flows import load, summary
from build import frame
import pandas as pd
src,dst=sys.argv[1],sys.argv[2]
html=open(src,encoding='utf-8').read()
m=re.search(r'<script type="application/json" id="dat">(.*?)</script>',html,re.S); D=json.loads(m.group(1))
F,R=load(); df=frame(2023)
from scipy import stats
TH={'em':20,'de':40,'pe':40}; FR={}
for _k in ['em','de','pe']:
    _d=F[_k]; _s=summary(_d); _t=_s.total
    _s['far']=(_d[_d.km>TH[_k]].groupby('res').n.sum().reindex(_t.index).fillna(0)/_t*100)
    _s['out']=100-df['tri_'+_k]; _z=_s[df['vr_'+_k].reindex(_s.index)==0]
    _rt=stats.spearmanr(_z['타시도'],_z.out); _rs=stats.spearmanr(_z['서울'],_z.out)
    FR[_k]=dict(n=len(_z),out=_z.out.mean(),far=_z.far.mean(),th=TH[_k],inn=_z['관내'].mean(),sido=_z['시도내타지역'].mean(),ta=_z['타시도'].mean(),seoul=_z['서울'].mean(),
        rho_ta=_rt[0],p_ta=_rt[1],rho_se=_rs[0],p_se=_rs[1])
for k in ['em','de','pe']:
    d=F[k]; s=summary(d)
    for c in D['regions']:
        r=D['regions'][c]; r.setdefault('fl',{})
        if c not in s.index: r['fl'][k]=None; continue
        x=s.loc[c]; dd=d[(d.res==c)&(d.fac!=c)].sort_values('n',ascending=False).head(3)
        r['fl'][k]={'t':int(x.total),'in':round(x['관내'],1),'sd':round(x['시도내타지역'],1),'ta':round(x['타시도'],1),'se':round(x['서울'],1),
                    'top':[[f,round(n/x.total*100,1),round(km)] for f,n,km in dd[['fac','n','km']].values]}
new=json.dumps(D,ensure_ascii=False,separators=(',',':'))
html=html[:m.start(1)]+new+html[m.end(1):]
# --- 카드: 실제 이용 지역 ---
JS=r"""
 var fl=r.fl&&r.fl[f.k];
 if(fl){h+='<div class="x-fh"><b>실제 입원한 지역</b> <span class="x-mut">(2023 유출입, 입원 '+fl.t.toLocaleString()+'건)</span></div>';
  h+='<div class="x-flbar">'+[['관내',fl.in,'#344054'],['같은 시도 타 시군구',fl.sd,'#98a2b3'],['타 시도',fl.ta,'#e08a3c']].map(function(q){return '<span style="width:'+q[1]+'%;background:'+q[2]+'" title="'+q[0]+' '+q[1]+'%"></span>';}).join('')+'</div>';
  h+='<div class="x-mut" style="font-size:11.5px">관내 '+fl.in+'% · 같은 시도 타 시군구 '+fl.sd+'% · 타 시도 '+fl.ta+'%'+(r.s.indexOf('서울')<0?' (서울 '+fl.se+'%)':'')+'</div>';
  if(fl.top.length)h+='<div style="font-size:12px;margin-top:3px">관외 상위: '+fl.top.map(function(t){return esc(R[t[0]]?R[t[0]].f:t[0])+' <b>'+t[1]+'%</b> <span class="x-mut">('+t[2]+'km)</span>';}).join(' · ')+'</div>';}
 var own=FAC[f.k]"""
assert html.count(" var own=FAC[f.k]")==1
html=html.replace(" var own=FAC[f.k]",JS,1)
html=html.replace('</style>','.x-flbar{display:flex;height:9px;border-radius:5px;overflow:hidden;background:#eef1f6;margin:3px 0}.x-flbar span{display:block;height:100%}\n</style>',1)
# --- H3 하위 절 ---
def f1(x): return f'{x:.1f}'
nm={'em':'응급','de':'분만','pe':'소아'}
rows=''.join(f"<tr><td>{nm[k]}</td><td>{v['n']}</td><td>{f1(v['out'])}</td><td>{f1(v['inn'])} / {f1(v['sido'])} / {f1(v['ta'])}</td><td>{f1(v['seoul'])}</td><td>{v['th']}km: {f1(v['far'])}</td><td>{v['rho_ta']:+.2f}{'' if v['p_ta']<0.05 else ' (n.s.)'}</td><td>{v['rho_se']:+.2f}{'' if v['p_se']<0.05 else ' (n.s.)'}</td></tr>" for k,v in FR.items())
name=lambda c:R[c]['f']
def top(k,q):
    c=[c for c in R if R[c]['f'].endswith(q)][0]; d=F[k][F[k].res==c].sort_values('n',ascending=False); t=d.n.sum()
    return c,', '.join(f"{name(f).split(' ',1)[1] if f[:2]==c[:2] else name(f)} {n/t*100:.0f}%({km:.0f}km)" for f,n,km in d[['fac','n','km']].values[:3])
cases=[('de','강원특별자치도 속초시'),('de','충청북도 진천군'),('pe','강원특별자치도 동해시'),('pe','충청북도 진천군'),('em','부산광역시 금정구'),('em','경기도 안산시 상록구')]
crow=''
for k,q in cases:
    c,t=top(k,q); crow+=f"<tr><td>{nm[k]}</td><td>{q}</td><td>{f1(df.loc[c,'tri_'+k])}</td><td>{t}</td></tr>"
SEC=f'''<h3>H3 보조 분석 ② — 유출입 자료로 본 실제 입원 지역: '취약 0%인데 이용률이 낮은' 곳 (2023)</h3>
<p class="note" style="margin-top:0">시군구 간 유출입(입원건수, 2023)을 헬스맵 2023 값과 맞췄다. 대상은 각 분야 취약인구율 0%인 시군구다. 분류: 응급=지역응급의료센터, 분만=분만실, 소아=소아청소년과 진료과목. 관내 비율은 헬스맵 관내이용률과 r=0.99로 일치했다.</p>
<table><thead><tr><th>분야</th><th>취약 0% 시군구 (2023)</th><th>기준시간 밖 이용(100−TRI, %)</th><th>입원 지역: 관내 / 같은 시도 타지역 / 타 시도 (%)</th><th>서울행(서울 외 거주, %)</th><th>직선거리 초과 비율(%)</th><th>ρ(기준시간 밖, 타 시도)</th><th>ρ(기준시간 밖, 서울행)</th></tr></thead><tbody>{rows}</tbody></table>
<div class="box"><ul>
<li><b>대부분 '가까운 거점 도시'로 간다.</b> 취약 0% 지역 주민의 입원은 관내 34~37%, 같은 시도의 다른 시군구 46~50%, 타 시도 14~17%였다. 서울행은 5~8%다.</li>
<li><b>기준시간 밖 이용이 많은 지역일수록 시도 밖·서울로 간다.</b> 타 시도 비중과의 상관이 세 분야 모두 크고(ρ {min(v['rho_ta'] for v in FR.values()):.2f}~{max(v['rho_ta'] for v in FR.values()):.2f}), 서울행 비중과의 상관은 소아({FR['pe']['rho_se']:.2f})·응급({FR['em']['rho_se']:.2f})에서 유의하고 분만은 유의하지 않았다. 소아·응급은 상급병원 선호나 의뢰, 분만은 인근 시도 거점 병원 이용으로 보인다(이유 자체는 자료에 없음).</li>
<li><b>거리만으로는 절반 정도만 설명된다.</b> 기준시간 밖 이용 비중(응급 {f1(FR['em']['out'])}%, 분만 {f1(FR['de']['out'])}%, 소아 {f1(FR['pe']['out'])}%)에 비해 직선거리로 먼 곳(응급 20km, 분만·소아 40km 초과) 입원은 {f1(FR['em']['far'])}%, {f1(FR['de']['far'])}%, {f1(FR['pe']['far'])}%였다. 나머지는 ① TRI가 <b>재원일수</b> 기준이라 먼 대형병원의 긴 입원이 더 크게 반영되거나, ② 대중교통 포함 이동시간 모형에서 가까운 거리도 기준시간을 넘거나, ③ 유출입은 의원급 포함·TRI는 병원급 이상(소아)이라 범위가 달라서일 수 있다.</li></ul></div>
<table><thead><tr><th>분야</th><th>이용률 저조 사례</th><th>TRI 2023(%)</th><th>주요 입원 지역 상위 3 (직선거리)</th></tr></thead><tbody>{crow}</tbody></table>
<p class="note">속초 분만은 68%가 강릉(61km)에서 입원하고 관내는 6%뿐이다. 목록상 분만가능기관이 있어 취약인구율은 0%지만, 실제 분만은 기준시간 경계의 강릉에서 이뤄진다. 반대로 진천·동해 소아, 부산 금정 응급은 주된 입원지가 6~28km로 가까운데도 TRI가 낮아, 지표 산출 방식(재원일수, 이동시간 모형, 대상 기관 범위)을 확인해야 한다. 지역 단위 자료라 개인의 선택 이유는 알 수 없다.</p>
'''
anchor='<h2>부록 · 탐색: 영향요인 회귀'
assert anchor in html
html=html.replace(anchor,SEC+anchor,1)
# --- 데이터 탭·데이터셋 표 ---
row_dt="<tr><td>시군구 간 유출입</td><td>유출입_급성기입원·요양종별·응급의료기관 구분·진료과목·진료시설·질환.csv (2023, 거주지=지역2, 기관 소재지=지역1, 입원건수)</td><td><span class=\"ok\">250×250 연결</span> · 군위군 47720→27720 변환 · <span class=\"warn\">2023년만 있어 2024 지표와는 연도가 다름</span></td></tr>"
html=html.replace("<tr><td>지정병원(공급) 목록</td>",row_dt+"<tr><td>지정병원(공급) 목록</td>",1)
row_ds="<tr><td>시군구 간 환자 유출입</td><td>거주지 → 입원 기관 소재지 입원건수 (2023)</td><td>'취약 0%·이용 저조' 지역의 실제 이용 지역 확인</td><td>H3 보조</td><td><span class=\"ok\">반영 · 지도 카드·H3</span></td></tr>"
html=re.sub(r'(<td><span class="warn">2023년 목록 사용\(한계\)</span> · 지도 카드의 대체 기관\(참고용\)</td></tr>)',r'\1'+row_ds.replace('\\','\\\\'),html,count=1)
assert '<tr><td>시군구 간 환자 유출입</td>' in html
html=html.replace('· 기관 위치: 응급 기관정보','· 유출입: 시군구 간 입원 유출입(2023) · 기관 위치: 응급 기관정보',1)
open(dst,'w',encoding='utf-8').write(html); print('ok',len(html))
