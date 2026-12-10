# 헬스맵 2024 재분석 코드

1. `in/hm.xlsx` ← 헬스맵 주제도 분석 지표_2019-2024_0825수정.xlsx
2. `in/orig.html` ← 이전 사이트(시군구 경계·좌표·기관 목록을 여기서 읽음)
3. `pip install openpyxl pandas numpy scipy statsmodels scikit-learn matplotlib`
4. `python analysis.py 2024` → 검정 결과 출력 (2023을 넣으면 이전 사이트 분만·소아 결과 재현)
5. `python patch.py out.html` → 2024 사이트 생성

지표: 응급 83(BBB02)/120 TRI/191 RI, 분만 93(BBD01)/152 TRI/223 RI, 소아 89(BBC04)/147 TRI/218 RI
6. `python geo.py out.html HangJeongDong_ver20231231.geojson out_geo.html` → 행정동 경계를 시군구로 병합해 지도 경계 교체
7. `python flowpatch.py out_geo.html out_flow.html` → 유출입 CSV(in3/, cp949) 분석 결과를 지도 카드·H3에 반영 (지역2=거주지, 지역1=기관 소재지)
