# 보고서(eda_report.html) 가설별 그림. 색: 수도권 파랑·비수도권 주황, 분야 색은 지도와 같음(응급 빨강·분만 보라·소아 청록).
import sys,os,io,base64; sys.path.insert(0,os.path.dirname(__file__))
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, numpy as np
from matplotlib import font_manager as fm
fm.fontManager.addfont('/System/Library/Fonts/AppleSDGothicNeo.ttc')
plt.rcParams['font.family']=['Apple SD Gothic Neo','DejaVu Sans']; plt.rcParams['axes.unicode_minus']=False   # 마이너스 기호(−)는 한글 글꼴에 없어 DejaVu Sans로 대체
CM,CN='#4c72b0','#dd8452'; FC={'em':'#c62828','de':'#6a2a9a','pe':'#0f857d'}
INK,MUT,GRID='#1d2939','#667085','#e4e7ec'
F=[('em','응급'),('de','분만'),('pe','소아')]
def b64(fig):
    b=io.BytesIO(); fig.savefig(b,format='png',dpi=130,bbox_inches='tight'); plt.close(fig); return base64.b64encode(b.getvalue()).decode()
def jit(n,rng): return rng.uniform(-0.18,0.18,n)
def clean(a,axis='y'):
    a.grid(axis=axis,color=GRID,lw=.8); a.set_axisbelow(True); a.spines[['top','right']].set_visible(False)
    a.spines[['left','bottom']].set_color('#98a2b3'); a.tick_params(colors=MUT)
def P(p): return 'p<0.001' if p<0.001 else f'p={p:.3f}'
def M(x,d=2): return ('−' if x<0 else '')+f'{abs(x):.{d}f}'   # 마이너스 기호 통일(보고서 표와 같음)

# ---------- H1 ----------
def fig_h1(df):
    """H1-①: 분야별 수도권·비수도권 분포 (상자 + 시군구 점, ◆ 평균, 점선 30%)"""
    rng=np.random.default_rng(1)
    fig,ax=plt.subplots(1,3,figsize=(12,4.4),sharey=True)
    for a,(k,nm) in zip(ax,F):
        for i,(g,c) in enumerate([(1,CM),(0,CN)]):
            v=df[df.m==g]['vr_'+k].values
            a.boxplot([v],positions=[i],widths=0.5,showfliers=False,patch_artist=True,boxprops=dict(facecolor=c,alpha=.25,edgecolor=c),whiskerprops=dict(color=c),capprops=dict(color=c),medianprops=dict(color=INK))
            a.scatter(i+jit(len(v),rng),v,s=9,color=c,alpha=.6,lw=0)
            a.scatter([i],[v.mean()],marker='D',color=INK,s=36,zorder=5)
        a.axhline(30,ls='--',color='#98a2b3',lw=1); a.text(-0.48,31,'취약 기준 30%',fontsize=8.5,color=MUT,ha='left',va='bottom',bbox=dict(facecolor='white',edgecolor='none',pad=1,alpha=.85),zorder=6)
        a.set_xticks([0,1]); a.set_xticklabels([f'수도권\n(n={int((df.m==1).sum())})',f'비수도권\n(n={int((df.m==0).sum())})'])
        a.set_title(nm,fontsize=13,fontweight='bold',color=FC[k]); clean(a)
    ax[0].set_ylabel('접근성취약인구율(%)')
    return b64(fig)
def fig_h1b(res):
    """H1-②: 효과크기(rank-biserial r)와 취약 30% 이상 시군구 비율(Fisher 보조검정)"""
    h1=res['h1']
    fig,(a1,a2)=plt.subplots(1,2,figsize=(12,3.4),gridspec_kw=dict(width_ratios=[1,1.25]))
    y=np.arange(3)[::-1]
    for yi,d,(k,_) in zip(y,h1,F):
        a1.plot([0,d['r']],[yi,yi],color=FC[k],lw=2); a1.scatter([d['r']],[yi],color=FC[k],s=60,zorder=3)
        a1.text(d['r']-0.03,yi+0.18,f"r={M(d['r'])}  (Holm {P(d['p'])})",ha='left',fontsize=9.5,color=INK)
    a1.axvline(0,color='#98a2b3',lw=1); a1.set_xlim(-1,0.15); a1.set_ylim(-.6,2.7)
    for x,l in [(-.1,'작음'),(-.3,'중간'),(-.5,'큼')]: a1.axvline(x,color=GRID,lw=.8,ls=':'); a1.text(x,-.55,l,fontsize=8,color=MUT,ha='center')
    a1.set_yticks(y); a1.set_yticklabels([d['f'] for d in h1]); clean(a1,'x')
    a1.set_xlabel('rank-biserial r  (음수 = 수도권 취약률이 더 낮음)'); a1.set_title('① 효과크기 (Mann-Whitney U)',fontsize=11.5,loc='left')
    w=.36; x=np.arange(3)
    for j,(g,c,l) in enumerate([(0,CM,'수도권'),(1,CN,'비수도권')]):
        v=[d['s30'][g]*100 for d in h1]
        bars=a2.bar(x+(j-.5)*w,v,w-.04,color=c,label=l)
        for b,vv,d in zip(bars,v,h1): a2.text(b.get_x()+b.get_width()/2,vv+1,f"{vv:.0f}%\n({d['c30'][g]}곳)",ha='center',fontsize=8.5,color=INK)
    for xi,d in zip(x,h1): a2.text(xi,max(d['s30'])*100+14,f"Fisher Holm {P(d['fp'])}",ha='center',fontsize=9,color=INK if d['fp']<.05 else MUT,fontweight='bold' if d['fp']<.05 else 'normal')
    a2.set_xticks(x); a2.set_xticklabels([d['f'] for d in h1]); a2.set_ylim(0,max(max(d['s30']) for d in h1)*100+24)
    a2.set_ylabel('취약인구율 30% 초과 시군구 비율(%)'); a2.legend(frameon=False,loc='upper right'); clean(a2)
    a2.set_title('② 취약(30% 초과) 시군구 비율 (보조 검정)',fontsize=11.5,loc='left')
    fig.tight_layout(); return b64(fig)

# ---------- H2 ----------
def fig_h2(df,res):
    """H2-①: 세 분야 분포(상자) + ②: 짝지은 비교 — 같은 시군구에서 어느 분야가 더 취약한가"""
    rng=np.random.default_rng(2)
    fig,(a,b)=plt.subplots(1,2,figsize=(12,4.2),gridspec_kw=dict(width_ratios=[1,1.35]))
    for i,(k,nm) in enumerate(F):
        v=df['vr_'+k].values
        a.boxplot([v],positions=[i],widths=.5,showfliers=False,patch_artist=True,boxprops=dict(facecolor=FC[k],alpha=.25,edgecolor=FC[k]),whiskerprops=dict(color=FC[k]),capprops=dict(color=FC[k]),medianprops=dict(color=INK))
        a.scatter(i+jit(len(v),rng),v,s=7,color=FC[k],alpha=.35,lw=0)
        a.scatter([i],[v.mean()],marker='D',color=INK,s=36,zorder=5); a.text(i+.3,v.mean(),f'{v.mean():.1f}',fontsize=9,color=INK,va='center')
    a.set_xticks(range(3)); a.set_xticklabels([n for _,n in F]); a.set_ylabel('접근성취약인구율(%)'); clean(a)
    a.set_title(f'① 분야별 분포 (n={len(df)}, ◆ 평균)',fontsize=11.5,loc='left')
    pairs=[('응급','소아','vr_em','vr_pe'),('응급','분만','vr_em','vr_de'),('분만','소아','vr_de','vr_pe')]
    pv={'응급 − 소아':None}; pv={d['pair']:d['p'] for d in res['h2p']}
    key={('응급','소아'):'응급 − 소아',('응급','분만'):'응급 − 분만',('분만','소아'):'분만 − 소아'}
    for yi,(A,B,x,y) in enumerate(pairs[::-1]):
        d=df[x]-df[y]; s=[(d>0).mean()*100,(d==0).mean()*100,(d<0).mean()*100]
        left=0
        for v,c in zip(s,['#475467','#d0d5dd','#98a2b3']):
            b.barh(yi,v,left=left,color=c,height=.55,edgecolor='white',lw=2)
            if v>=7: b.text(left+v/2,yi,f'{v:.0f}%',ha='center',va='center',fontsize=9,color='white' if c!='#d0d5dd' else INK)
            left+=v
        b.text(101,yi,f'Holm {P(pv[key[(A,B)]])}',va='center',fontsize=9,color=INK)
    b.set_yticks(range(3)); b.set_yticklabels([f'{A} vs {B}' for A,B,_,_ in pairs[::-1]]); b.set_xlim(0,100)
    b.set_xlabel('시군구 비율(%)'); clean(b,'x')
    from matplotlib.patches import Patch
    b.legend(handles=[Patch(color='#475467',label='앞 분야가 더 취약'),Patch(color='#d0d5dd',label='같음(대부분 둘 다 0%)'),Patch(color='#98a2b3',label='뒤 분야가 더 취약')],frameon=False,loc='upper center',bbox_to_anchor=(.5,-.2),ncol=3,fontsize=9)
    b.set_title('② 같은 시군구 안에서 비교 (Wilcoxon 부호순위)',fontsize=11.5,loc='left')
    fig.tight_layout(); return b64(fig)
def h2s_label(rk,s=None):
    """민감도 행의 판정 글자. 평균순위 1위만 보지 않고 응급 vs 분만 짝지은 Wilcoxon(ed_p, ed_r>0 = 응급이 더 취약)도 확인"""
    top=F[int(np.argmax(rk))][1]
    if s is None: return f'가장 취약: {top}'
    if s['ed_p']>=0.05: return '응급·분만 차이 유의하지 않음'
    more='응급' if s['ed_r']>0 else '분만'
    if (s['ed_r']>0)!=(rk[0]>rk[1]): return f'{more}이 더 취약 (짝지은 비교·평균, 순위는 비슷)'
    return f'가장 취약: {top}'
def fig_h2s(res):
    """H2-③ 민감도: 응급 기준을 바꾸면 분야별 평균순위가 어떻게 바뀌나"""
    rows=[('지역응급의료센터 30분\n(본 분석)',res['h2'][0]['rk'],res['h2'][0]['W'],None)]+[(s['lab'].replace('(','\n(').replace('분)','분)'),s['rk'],s['W'],s) for s in res['sens']]
    fig,a=plt.subplots(figsize=(8.4,3.3))
    for yi,(lab,rk,W,s) in enumerate(rows[::-1]):
        a.plot([min(rk),max(rk)],[yi,yi],color=GRID,lw=6,solid_capstyle='round',zorder=1)
        for (k,nm),r in zip(F,rk): a.scatter([r],[yi],s=90,color=FC[k],edgecolor='white',lw=1.5,zorder=3)
        a.text(3.02,yi,f'{h2s_label(rk,s)}  (W={W:.2f})',va='center',fontsize=9.5,color=INK)
    a.set_yticks(range(len(rows))); a.set_yticklabels([r[0] for r in rows[::-1]],fontsize=9.5); a.set_xlim(1.2,3)
    a.set_xlabel('Friedman 평균순위 (3 = 가장 취약)'); clean(a,'x')
    a.legend(handles=[plt.Line2D([],[],marker='o',ls='',color=FC[k],label=nm,markersize=8) for k,nm in F],frameon=False,loc='lower left',ncol=3,fontsize=9,bbox_to_anchor=(0,1))
    return b64(fig)

# ---------- H3 ----------
def fig_h3(df,res):
    """H3-①: 취약인구율과 기준시간 내 이용률 (점=시군구, 선=수도권 여부 통제 회귀)"""
    fig,ax=plt.subplots(1,3,figsize=(12,4.3),sharey=True)
    for a,(k,nm),r in zip(ax,F,res['h3r']):
        for g,c,lab in [(1,CM,'수도권'),(0,CN,'비수도권')]:
            d=df[(df.m==g)&~df['h3x_'+k]]; a.scatter(d['vr_'+k],d['tri_'+k],s=12,color=c,alpha=.6,lw=0,label=lab)
            x=np.linspace(0,100,50); y=r['a']+r['b']*x+r['mb']*g; ok=y>=0
            a.plot(x[ok],y[ok],color=c,lw=2)
        a.set_title(nm,fontsize=13,fontweight='bold',color=FC[k]); a.set_xlabel('접근성취약인구율(%)'); a.set_xlim(-3,103); a.set_ylim(-3,103)
        a.text(98,96,f"기울기 {M(r['b'])}\n수도권 {'+' if r['mb']>=0 else ''}{r['mb']:.1f}%p ({P(r['mp'])})",ha='right',va='top',fontsize=9,color=INK)
        clean(a,'both')
    ax[0].set_ylabel('기준시간 내 의료이용률(%)')
    fig.legend(handles=[plt.Line2D([],[],color=c,lw=2,marker='o',markersize=6,label=l) for c,l in [(CM,'파란색 = 수도권 (점: 시군구, 선: 회귀선)'),(CN,'주황색 = 비수도권 (점: 시군구, 선: 회귀선)')]],
               frameon=False,loc='lower center',ncol=2,fontsize=10.5,bbox_to_anchor=(.5,-.06))
    fig.tight_layout(rect=(0,.06,1,1)); return b64(fig)
def fig_h3b(df,res):
    """H3-②: 분야별 기울기(95% CI) — 관계가 분야별로 다른가 / ③ 취약 0% 시군구의 이용률 분포"""
    rng=np.random.default_rng(3)
    fig,(a,b)=plt.subplots(1,2,figsize=(12,3.8),gridspec_kw=dict(width_ratios=[1,1.3]))
    y=np.arange(3)[::-1]
    for yi,r,(k,nm) in zip(y,res['h3r'],F):
        a.plot([r['bl'],r['bh']],[yi,yi],color=FC[k],lw=2.5); a.scatter([r['b']],[yi],color=FC[k],s=60,zorder=3)
        a.text(r['bh']+.01,yi,f"{M(r['b'])} ({M(r['bl'])}, {M(r['bh'])})",va='center',fontsize=9,color=INK)
    it=res['inter']
    a.set_yticks(y); a.set_yticklabels([n for _,n in F]); a.set_xlim(-1,-.55); clean(a,'x')
    a.set_xlabel('취약률 1%p 증가 시 이용률 변화(%p)'); a.set_title(f"② 분야별 기울기 · 기울기 차이 {P(it['p'])}",fontsize=11.5,loc='left')
    for i,(k,nm) in enumerate(F):
        z=df[(df['vr_'+k]<0.005)&~df['h3x_'+k]]   # 0% = 반올림 0.00% (analysis.is0와 같음)
        for j,(g,c) in enumerate([(1,CM),(0,CN)]):
            v=z[z.m==g]['tri_'+k].values; pos=i+(j-.5)*.38
            if len(v)==0: continue
            b.boxplot([v],positions=[pos],widths=.3,showfliers=False,patch_artist=True,boxprops=dict(facecolor=c,alpha=.25,edgecolor=c),whiskerprops=dict(color=c),capprops=dict(color=c),medianprops=dict(color=INK))
            b.scatter(pos+rng.uniform(-.08,.08,len(v)),v,s=8,color=c,alpha=.6,lw=0)
        b.text(i,3,f'n={len(z)}',ha='center',fontsize=8.5,color=MUT)
    b.axhline(30,ls='--',color='#98a2b3',lw=1); b.text(2.62,31,'이용률 30%',fontsize=8.5,color=MUT,ha='right')
    b.set_xticks(range(3)); b.set_xticklabels([n for _,n in F]); b.set_ylim(0,102); b.set_ylabel('기준시간 내 의료이용률(%)'); clean(b)
    b.legend(handles=[plt.Line2D([],[],marker='s',ls='',color=CM,label='수도권'),plt.Line2D([],[],marker='s',ls='',color=CN,label='비수도권')],frameon=False,loc='lower right',fontsize=9)
    b.set_title('③ 취약인구율 0%(접근 가능) 시군구의 이용률',fontsize=11.5,loc='left')
    fig.tight_layout(); return b64(fig)

# ---------- H3 보조: 이용률이 낮은 이유 ----------
CA,CR='#c2410c','#98a2b3'   # 먼 병원 이용 / 가까운 병원 이용 (지도 '이용률 낮은 이유' 탭의 주황·회색 계열)
SHORT={'g300':'큰 종합병원(300병상↑) 60분 밖','sp':'전문의 적음','gb':'종합병원 병상 적음','ob':'산부인과 전문의 적음',
       'pd':'소아청소년과 전문의 적음','nicu':'신생아 중환자실 90분 밖','bo':'다른 지역 큰 병원 입원 많음','bus':'대중교통 불편'}
def fig_h3r(out):
    """H3-④: '먼 병원 이용' 지역과 나머지 지역에서 각 이유 후보가 '나쁜 1/3'인 비율 (분만·소아). ★ = 인구밀도 보정 후에도 유의"""
    F2=[f for f in out if f['na']>=10]
    fig,ax=plt.subplots(1,len(F2),figsize=(12,4.2),sharex=True)
    for a,f in zip(np.atleast_1d(ax),F2):
        rows=sorted(f['rows'],key=lambda o:o['pa']-o['pn'])
        for yi,o in enumerate(rows):
            a.plot([o['pn'],o['pa']],[yi,yi],color=GRID,lw=5,solid_capstyle='round',zorder=1)
            a.scatter([o['pn']],[yi],s=70,color=CR,edgecolor='white',lw=1.5,zorder=3)
            a.scatter([o['pa']],[yi],s=70,color=CA,edgecolor='white',lw=1.5,zorder=3)
            sig=o.get('orr') and o.get('op',1)<0.05
            a.text(102,yi,(f"OR {o['orr']:.1f}" if o.get('orr') else '')+(' ★' if sig else ''),va='center',fontsize=9,color=INK if sig else MUT,fontweight='bold' if sig else 'normal')
        a.set_yticks(range(len(rows))); a.set_yticklabels([SHORT[o['k']] for o in rows],fontsize=9.5); a.set_xlim(0,100)
        a.set_title(f"{f['f']} — 먼 병원 이용 {f['na']}곳 vs 나머지 {f['n']-f['na']}곳",fontsize=11.5,loc='left',color=FC[f['k']]); clean(a,'x')
        a.set_xlabel('해당 지표가 전국에서 가장 나쁜 1/3인 시군구 비율(%)')
    np.atleast_1d(ax)[0].legend(handles=[plt.Line2D([],[],marker='o',ls='',color=CA,label='먼 병원 이용 (점수 70↑·이용률 30% 미만)',markersize=8),plt.Line2D([],[],marker='o',ls='',color=CR,label='나머지 (점수 70↑·이용률 30%↑)',markersize=8)],frameon=False,loc='lower left',bbox_to_anchor=(0,1.08),ncol=2,fontsize=9)
    fig.tight_layout(); return b64(fig)
