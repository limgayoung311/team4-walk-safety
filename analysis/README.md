# 헬스맵 2024 재분석 · 지도 사이트 생성 코드

레포 안의 자료만으로 돌아갑니다 (중간 산출물은 `analysis/.cache/`).

```bash
pip install openpyxl pandas numpy scipy statsmodels scikit-learn matplotlib shapely
cd analysis
python analysis.py 2024                       # 검정 결과 출력 (2023을 넣으면 이전 사이트 결과 재현)
python patch.py .cache/s1.html                # 2024 EDA 사이트 (data/healthmap 엑셀 + 원본 2023 사이트 좌표·기관 목록)
python geo.py .cache/s1.html ../data/boundary/HangJeongDong_ver20231231.geojson .cache/s2.html   # 시군구 경계
python flowpatch.py .cache/s2.html .cache/s3.html   # 유출입(data/flows, cp949) 반영
python build_map.py                           # → site/eda_map.html (지도), site/eda_report.html (연구 개요·검정 결과)
```

- 지도 화면 디자인: `eda_map_template.html` (데이터는 `__DATA__` 자리에 들어감)
- 정부 지정 의료취약지 명단은 `site/data/data.js`(build_site_data.py 결과)에서 가져옴
- 지표: 응급 83(BBB02)/120 TRI/191 RI, 분만 93(BBD01)/152 TRI/223 RI, 소아 89(BBC04)/147 TRI/218 RI
- 유출입: 지역2=거주지, 지역1=의료기관 소재지
