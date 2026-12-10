import sys,os,io,base64; sys.path.insert(0,os.path.dirname(__file__))
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, numpy as np
from matplotlib import font_manager as fm
fm.fontManager.addfont('/System/Library/Fonts/AppleSDGothicNeo.ttc')
plt.rcParams['font.family']='Apple SD Gothic Neo'; plt.rcParams['axes.unicode_minus']=False
CM,CN='#4c72b0','#dd8452'; FC={'em':'#c62828','de':'#6a2a9a','pe':'#0f857d'}
F=[('em','응급'),('de','분만'),('pe','소아')]
def b64(fig):
    b=io.BytesIO(); fig.savefig(b,format='png',dpi=130,bbox_inches='tight'); plt.close(fig); return base64.b64encode(b.getvalue()).decode()
def jit(n,rng): return rng.uniform(-0.18,0.18,n)
def fig_h1(df):
    rng=np.random.default_rng(1)
    fig,ax=plt.subplots(1,3,figsize=(12,4.6),sharey=True)
    for a,(k,nm) in zip(ax,F):
        for i,(g,c) in enumerate([(1,CM),(0,CN)]):
            v=df[df.m==g]['vr_'+k].values
            a.boxplot([v],positions=[i],widths=0.5,showfliers=False,patch_artist=True,boxprops=dict(facecolor=c,alpha=.3),medianprops=dict(color='k'))
            a.scatter(i+jit(len(v),rng),v,s=9,color=c,alpha=.6,lw=0)
            a.scatter([i],[v.mean()],marker='D',color='k',s=40,zorder=5)
        a.axhline(30,ls='--',color='#888',lw=1)
        a.set_xticks([0,1]); a.set_xticklabels([f'수도권\n(n={int((df.m==1).sum())})',f'비수도권\n(n={int((df.m==0).sum())})'])
        a.set_title(nm,fontsize=13,fontweight='bold'); a.grid(axis='y',alpha=.3); a.spines[['top','right']].set_visible(False)
    ax[0].set_ylabel('접근성취약인구율(%)')
    fig.suptitle('H1. 분야별 수도권·비수도권 분포 (◆ 평균, 점선 30%) · 헬스맵 2024',fontsize=13,y=1.02)
    return b64(fig)
def fig_h2(df):
    rng=np.random.default_rng(2)
    fig,a=plt.subplots(figsize=(6.2,4.4))
    for i,(k,nm) in enumerate(F):
        v=df['vr_'+k].values
        a.boxplot([v],positions=[i],widths=.5,showfliers=False,patch_artist=True,boxprops=dict(facecolor=FC[k],alpha=.35),medianprops=dict(color='k'))
        a.scatter(i+jit(len(v),rng),v,s=7,color='#555',alpha=.35,lw=0)
        a.scatter([i],[v.mean()],marker='D',color='k',s=40,zorder=5)
    a.set_xticks(range(3)); a.set_xticklabels([n for _,n in F]); a.set_ylabel('접근성취약인구율(%)')
    a.grid(axis='y',alpha=.3); a.spines[['top','right']].set_visible(False)
    a.set_title(f'H2. 분야별 분포 (n={len(df)}, ◆ 평균) · 헬스맵 2024',fontsize=12)
    return b64(fig)
def fig_h3(df,res):
    fig,ax=plt.subplots(1,3,figsize=(12,4.4),sharey=True)
    for a,(k,nm),r in zip(ax,F,res['h3r']):
        for g,c,lab in [(1,CM,'수도권'),(0,CN,'비수도권')]:
            d=df[df.m==g]; a.scatter(d['vr_'+k],d['tri_'+k],s=12,color=c,alpha=.65,lw=0,label=lab)
            x=np.linspace(0,100,50); y=r['a']+r['b']*x+r['mb']*g; ok=y>=0
            a.plot(x[ok],y[ok],color=c,lw=2)
        a.set_title(nm,fontsize=13,fontweight='bold'); a.set_xlabel('접근성취약인구율(%)'); a.set_xlim(-3,103); a.set_ylim(-3,103)
        a.grid(alpha=.3); a.spines[['top','right']].set_visible(False)
    ax[0].set_ylabel('기준시간 내 의료이용률(%)'); ax[0].legend(frameon=False,loc='lower left')
    fig.suptitle('H3. 취약인구율과 기준시간 내 의료이용률 (선: 수도권 여부 통제 회귀, 0 미만 구간 생략) · 헬스맵 2024',fontsize=12.5,y=1.02)
    return b64(fig)
