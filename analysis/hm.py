import openpyxl,re,json,pickle,os
# 경로: 레포 기준 (analysis/ 의 상위 폴더)
REPO=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
XLSX=os.path.join(REPO,'data','healthmap','헬스맵 주제도 분석 지표_2019-2024_0825수정.xlsx')
ORIG=os.path.join(REPO,'site','EDA 프로토타입 (원본 2023).html')   # 시군구 좌표·기관 목록 출처
FLOWS=os.path.join(REPO,'data','flows')
S=os.path.join(REPO,'analysis','.cache')   # 중간 산출물(캐시)
os.makedirs(S,exist_ok=True)
def load():
    pk=S+'/hm.pkl'
    if os.path.exists(pk): return pickle.load(open(pk,'rb'))
    wb=openpyxl.load_workbook(XLSX,read_only=True,data_only=True)
    out={}  # out[indicator_name][year] = {(sido,sgg):val}
    for ws in wb.worksheets[1:]:
        rows=list(ws.iter_rows(values_only=True))
        hdr=rows[1]; yrs=rows[4]
        # sigungu block: after rows labeled 중진료권; find row where col0 startswith '시군구'
        start=[i for i,r in enumerate(rows) if r[0] and str(r[0]).startswith('시군구')][0]
        cur=None
        for ci in range(3,len(hdr)):
            if hdr[ci]: cur=re.sub(r'^\d+\.\s*','',str(hdr[ci]).strip())
            if cur is None or yrs[ci] is None: continue
            d=out.setdefault(cur,{}).setdefault(int(yrs[ci]),{})
            for r in rows[start:]:
                if r[1] is None or r[2] is None: continue
                d[(r[1].strip(),r[2].strip())]=r[ci]
            d[('전국','전국')]=rows[6][ci]
    pickle.dump(out,open(pk,'wb'))
    return out
