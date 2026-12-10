/* 지역별 필수의료 접근성 지도
 * 데이터: data/data.js  (analysis/build_site_data.py 로 생성)
 *   SITE_DATA.regions[code] = { sido, name, cap, rate:{em,em2,bun,so}, tri:{em,bun,so}, official:{...}, bun_grade }
 *   rate = 접근성취약인구율(%) — 기준 시간 안에 그 병원에 못 가는 주민 비율
 *   점수 = 100 − rate — 기준 시간 안에 갈 수 있는 주민 비율 (처음 사이트와 같은 계산)
 *   tri  = 기준시간 내 의료이용률(%) — 주민이 받은 진료 중 기준 시간 안 병원에서 받은 비율
 * 통계: data/stats.js (analysis/analyze_hypotheses.py 로 생성) — 2024년 결과를 쓴다
 *
 * 분야는 위쪽 버튼 한 곳에서만 고른다. 고른 분야는 카드·그래프·표·차이 보기에 모두 나란히 나온다.
 *
 * 연구가설 H1~H3 은 따로 섹션을 두지 않고 정보 안에 녹여 둔다.
 *   H1 수도권 vs 비수도권 → 패널의 «권역» 보기(한쪽만 진하게), 전국 카드 비교 블록, 지역 카드의 «○○권 평균»
 *   H2 분야 간 차이       → 전국 카드의 «세 분야 비교», 지역 카드의 «N개 분야 중 M개 70점 미만»
 *   H3 접근성과 실제 이용 → 패널의 «차이가 큰 지역만» 체크, 지역 카드의 점수·이용률·차이, 산점도
 */
(function () {
  'use strict';

  var R = window.SITE_DATA.regions;
  var ST = window.SITE_STATS['2024'];
  var CODES = Object.keys(R);
  var ORDER = ['em', 'bun', 'so'];
  var F = {
    em: { label: '응급', time: '30분', hosp: '지역응급의료센터', who: '주민' },
    bun: { label: '분만', time: '60분', hosp: '분만 가능 병원', who: '15~49세 여성' },
    so: { label: '소아', time: '60분', hosp: '소아청소년과', who: '0~19세' }
  };
  // 기준선: 70점 = 기준 시간 안에 못 가는 인구 30% (정부가 취약지를 판단할 때 쓰는 조건)
  var LINE = 70;

  // fs = 켜 둔 분야들(여러 개 가능)
  // area = 권역 보기(all/cap/non), gapOn = «접근은 되는데 이용이 낮은 곳» 강조
  var state = { fs: ['em', 'bun', 'so'], sel: null, peek: {}, sortK: 'name', sortAsc: true, area: 'all', gapOn: false };
  // 이용 저조 기준: 접근성 점수 70점 이상(정부 접근성 기준 충족)인데 실제 이용률 30% 미만
  var USE_LOW = 30;

  // ── 값 ────────────────────────────────────────────────
  function score(c, f) { return 100 - R[c].rate[f]; }
  function tri(c, f) { return R[c].tri[f]; }
  function gap(c, f) { return score(c, f) - tri(c, f); }
  function low(c, f) { return score(c, f) < LINE; }
  function fmt(v) { return (Math.round(v * 10) / 10).toFixed(1); }
  function pf(p) { return p < 0.001 ? 'p<0.001' : 'p=' + p.toFixed(3); }
  function mean(a) { return a.reduce(function (s, x) { return s + x; }, 0) / a.length; }
  function fullName(c) { return R[c].sido + ' ' + R[c].name; }
  function stat(list, f) { return list.filter(function (x) { return x.field === f; })[0]; }
  function labels(fs) { return fs.map(function (x) { return F[x].label; }).join('·'); }
  function inArea(c) { return state.area === 'all' || (state.area === 'cap') === R[c].cap; }
  // 고른 분야 중 차이가 기준 이상인 분야 수
  // 숨은 취약지: 갈 수는 있는데(70점 이상) 실제 이용은 낮고(30% 미만), 그 분야 정부 지정 취약지가 아닌 곳
  // (분만은 정부가 이용률 30% 미만도 등급 기준으로 써서 이미 지정됨 → 정부 명단에서 빠진 곳만 «숨은» 곳)
  var HIDDEN = '숨은 취약지';
  var HIDDEN_DEF = '접근성 70점 이상 · 실제 이용률 30% 미만 · 정부 미지정';
  // 정부 지정인데 접근성 점수가 70점 이상인 경우, 데이터로 보이는 지정 이유(짧게). 모르면 ''
  //   응급: 정부는 권역응급의료센터 60분 기준도 함께 본다 / 분만: B등급 = 접근성·이용률 중 하나, C등급 = 인구·지원사업 기준
  var GRADE_SAY = {
    A: '60분 안에 못 가는 인구 30% 이상이면서 60분 안 분만 이용률도 30% 미만',
    B: '«60분 안에 못 가는 인구 30% 이상», «60분 안 분만 이용률 30% 미만» 중 하나에 해당',
    C: '거리·이용률 문제가 아니라, 분만 병원을 유지하기에 인구가 적은 시·군이거나 분만 지원사업 지역'
  };
  function offReason(c, f) {
    var r = R[c];
    if (!r.official[f]) return '';
    if (f === 'bun' && r.bun_grade === 'C') return '인구 기준';
    if (score(c, f) < LINE) return '';
    if (f === 'em' && 100 - r.rate.em2 < LINE) return '권역센터 60분 ' + fmt(100 - r.rate.em2) + '점';
    if (tri(c, f) < USE_LOW) return '이용률 30% 미만';
    return '';
  }
  function useLow(c, f) { return score(c, f) >= LINE && tri(c, f) < USE_LOW && !R[c].official[f]; }
  function gapCount(c) { return state.fs.filter(function (f) { return useLow(c, f); }).length; }
  // 권역 밖은 옅게. 이용 저조 보기는 지도를 지우지 않고, 해당 지역만 회색으로 돋보이게 한다
  function visible(c) { return inArea(c); }
  function hot(c) { return state.gapOn && inArea(c) && gapCount(c) > 0; }
  function lowCount(c) { return state.fs.filter(function (f) { return low(c, f); }).length; }

  var CAP = CODES.filter(function (c) { return R[c].cap; });
  var NON = CODES.filter(function (c) { return !R[c].cap; });
  var AGG = {};
  ORDER.forEach(function (f) {
    var m = function (cs, fn) { return mean(cs.map(function (c) { return fn(c, f); })); };
    var grp = function (cs) {
      return { score: m(cs, score), tri: m(cs, tri), gap: m(cs, gap), low: cs.filter(function (c) { return low(c, f); }).length, n: cs.length };
    };
    AGG[f] = grp(CODES);
    AGG[f].cap = grp(CAP);
    AGG[f].non = grp(NON);
  });

  // ── 색 ────────────────────────────────────────────────
  // 분야 하나: 분야 색(응급 빨강 · 분만 연분홍 · 소아 초록), 점수가 낮을수록 진하게
  // 구간(처음 사이트와 같음): 99 / 90 / 70(기준선) / 40 / 10점
  var BIN_MINS = [99, 90, 70, 40, 10, -1e9];
  var BIN_LABELS = ['99점 이상', '90~99점', '70~90점', '40~70점', '10~40점', '10점 미만'];
  var RAMPS = {
    em: ['#fdeceb', '#f8bdb8', '#f08a82', '#e04a3f', '#b52a22', '#7a1610'],
    bun: ['#fdf0f5', '#f9d3e2', '#f3abc7', '#e97fa8', '#cf4f86', '#9c2a5f'],
    so: ['#e9f6ee', '#bfe5cc', '#8ccfa5', '#4fae74', '#2b8550', '#155a32']
  };
  var KEY = { em: '#d23f35', bun: '#d9669a', so: '#2b8550' };
  // 여러 분야: 선택한 분야 중 70점 미만인 분야 수 (파랑)
  var COUNT_COLORS = ['#dde3ea', '#86b6ef', '#3987e5', '#184f95'];
  var NONE_COLOR = '#dde3ea';
  // 이용 저조 지역 — 회색(이용률과 같은 계열). 분야 하나면 한 색, 여러 개면 해당 분야 수만큼 진하게
  var GAP_COUNT = ['#f3f4f6', '#8a949f', '#5c6671', '#2f363e'];
  var HOT_ONE = '#5c6671';
  function scoreColor(f, s) {
    for (var i = 0; i < BIN_MINS.length; i++) if (s >= BIN_MINS[i]) return RAMPS[f][i];
    return RAMPS[f][5];
  }
  function dot(f) { return '<span class="fdot" style="background:' + KEY[f] + '"></span>'; }
  function fname(f) { return '<b class="fn" style="color:' + KEY[f] + '">' + F[f].label + '</b>'; }

  // ── 지도 ──────────────────────────────────────────────
  var map = L.map('map', { zoomSnap: 0.25, minZoom: 6, maxZoom: 11, zoomControl: false });
  L.control.zoom({ position: 'topright' }).addTo(map);
  map.attributionControl.setPrefix('Leaflet');
  map.attributionControl.addAttribution('경계: 통계청 SGIS / vuski/admdongkor (CC BY 4.0)');
  var layerByCode = {};

  function fillFor(c) {
    var n = state.fs.length;
    if (!n) return NONE_COLOR;
    if (hot(c)) return n === 1 ? HOT_ONE : GAP_COUNT[gapCount(c)];
    if (n === 1) return scoreColor(state.fs[0], score(c, state.fs[0]));
    return COUNT_COLORS[lowCount(c)];
  }
  function styleFor(feature) {
    var c = feature.properties.code, on = visible(c);
    // 고른 권역·조건에 안 맞는 곳은 옅게
    // 이용 저조 보기를 켜면 나머지 지역은 원래 색을 옅게 깔아 둔다(배경 역할)
    var bg = state.gapOn && on && !hot(c);
    var st = { fillColor: fillFor(c), fillOpacity: !on ? 0.13 : bg ? 0.28 : 1, color: '#ffffff', weight: on ? 0.7 : 0.4, opacity: on ? 1 : 0.6 };
    // 이용 저조 지역: 회색 + 검은 테두리로 돋보이게
    if (hot(c)) { st.color = '#111'; st.weight = 1.4; }
    if (c === state.sel) { st.color = '#111'; st.weight = 3; st.opacity = 1; }
    return st;
  }
  function tooltipHtml(c) {
    var fs = state.fs.length ? state.fs : ORDER;
    // 기본: 점수 + 정부 지정 여부(✔). «숨은 취약지»를 켜면 실제 이용률·차이와 숨은 취약지 표시를 덧붙인다
    var rows = fs.map(function (f) {
      var off = R[c].official[f];
      var h = '<tr><td>' + dot(f) + F[f].label + '</td><td class="tt-num"><b>' + fmt(score(c, f)) + '점</b></td>' +
        '<td class="tt-off' + (off ? ' on' : '') + '">' + (off ? '✔ 정부 지정' + (f === 'bun' && R[c].bun_grade ? '(' + R[c].bun_grade + ')' : '') +
          (offReason(c, f) ? ' <span class="tt-why">· ' + offReason(c, f) + '</span>' : '') : '미지정') + '</td>';
      if (state.gapOn) {
        h += '<td class="tt-num">이용 ' + fmt(tri(c, f)) + '%</td><td class="tt-num">차이 ' + fmt(gap(c, f)) + '</td>' +
          '<td>' + (useLow(c, f) ? '<span class="tt-hid">' + HIDDEN + '</span>' : '') + '</td>';
      }
      return h + '</tr>';
    }).join('');
    return '<b>' + fullName(c) + '</b> <span style="color:#7b8794">' + (R[c].cap ? '수도권' : '비수도권') + '</span>' +
      '<table class="tt">' + rows + '</table>';
  }
  var geo = L.geoJSON(window.SGG, {
    style: styleFor,
    onEachFeature: function (feature, layer) {
      var c = feature.properties.code;
      layerByCode[c] = layer;
      layer.bindTooltip(function () { return tooltipHtml(c); }, { sticky: true, direction: 'top', opacity: 0.97 });
      layer.on('mouseover', function () { if (c !== state.sel) layer.setStyle({ weight: 2, color: '#333', opacity: 1 }); });
      layer.on('mouseout', function () { geo.resetStyle(layer); });
      layer.on('click', function () { select(c); });
    }
  }).addTo(map);
  map.fitBounds(geo.getBounds(), { padding: [10, 10] });
  map.setMaxBounds(geo.getBounds().pad(0.3));
  // 수도권/비수도권 전체의 바깥 경계선: 권역 안 지역들의 변 중 이웃과 겹치지 않는 변만 모은다
  // (이웃 시·군·구끼리 경계 좌표가 정확히 같아서, 한 번만 나오는 변 = 권역의 바깥 테두리)
  function groupOutline(isCap) {
    var cnt = {};
    window.SGG.features.forEach(function (ft) {
      if (R[ft.properties.code].cap !== isCap) return;
      var g = ft.geometry, polys = g.type === 'Polygon' ? [g.coordinates] : g.coordinates;
      polys.forEach(function (p) {
        p.forEach(function (ring) {
          for (var i = 0; i < ring.length - 1; i++) {
            var a = ring[i].join(','), b = ring[i + 1].join(','), k = a < b ? a + '|' + b : b + '|' + a;
            if (cnt[k]) cnt[k].n++; else cnt[k] = { n: 1, s: [ring[i], ring[i + 1]] };
          }
        });
      });
    });
    var lines = [];
    Object.keys(cnt).forEach(function (k) {
      if (cnt[k].n === 1) lines.push(cnt[k].s.map(function (pt) { return [pt[1], pt[0]]; }));
    });
    return L.polyline(lines, { color: '#111', weight: 1.6, opacity: 0.9, interactive: false });
  }
  var OUTLINE = { cap: groupOutline(true), non: groupOutline(false) };
  function repaint() {
    geo.setStyle(styleFor);
    ['cap', 'non'].forEach(function (k) {
      if (state.area === k) OUTLINE[k].addTo(map); else OUTLINE[k].remove();
    });
    // 진하게 보이는 곳의 테두리가 옅은 곳에 가리지 않게 앞으로
    CODES.forEach(function (c) { if (visible(c)) layerByCode[c].bringToFront(); });
    CODES.forEach(function (c) { if (hot(c)) layerByCode[c].bringToFront(); });
    if (state.sel) layerByCode[state.sel].bringToFront();
    if (state.area !== 'all') OUTLINE[state.area].bringToFront();
  }

  // 범례: 처음엔 펼쳐 두고, 지도를 확대·이동하면 색 막대만 남긴 작은 칸으로 접는다. 누르면 다시 펼침
  var legendOpen = true;
  function renderLegend() {
    var n = state.fs.length, el = document.getElementById('legend'), h, bins, title, note, mini;
    el.classList.toggle('mini', !legendOpen);
    if (!n) {
      el.classList.remove('mini');
      el.innerHTML = '<h4 style="margin:0">위에서 분야를 하나 이상 고르세요</h4>';
      return;
    }
    // 이용 저조 지역(회색) 범례 — 기본 범례 아래에 덧붙인다
    var hotBins = !state.gapOn ? [] : n === 1
      ? [{ color: HOT_ONE, label: '해당 지역' }]
      : GAP_COUNT.slice(1, n + 1).map(function (col, i) { return { color: col, label: (i + 1) + '개 분야' }; });
    var hotHtml = !state.gapOn ? '' : '<div class="hot"><h5>검은 테두리 회색 = ' + HIDDEN + ' <span class="muted">(' + HIDDEN_DEF + ')</span>' +
      (n > 1 ? ' (해당 분야 수)' : '') + '</h5><div class="rows">' + hotBins.map(function (b) {
        return '<div class="row"><span class="sw hotsw" style="background:' + b.color + '"></span>' + b.label + '</div>';
      }).join('') + '</div></div>';
    if (n === 1) {
      var f1 = state.fs[0];
      bins = BIN_LABELS.map(function (l, i) { return { label: l, color: RAMPS[f1][i], mark: i === 3 }; });
      title = F[f1].label + ' 점수: ' + F[f1].time + ' 안에 ' + F[f1].hosp + '에 갈 수 있는 ' + F[f1].who + ' 비율';
      note = '점수가 낮을수록(진할수록) 취약 · 70점 = 못 가는 사람 30%';
      mini = '점수 높음→낮음';
    } else {
      bins = COUNT_COLORS.slice(0, n + 1).map(function (col, i) { return { color: col, label: i + '개' }; });
      title = '선택한 분야(' + labels(state.fs) + ') 중 70점 미만인 분야 수';
      note = '분야를 하나만 고르면 그 분야 색으로 점수가 보여요';
      mini = '70점 미만 0→' + n + '개';
    }
    var ramp = '<span class="ramp">' + bins.map(function (b) { return '<i style="background:' + b.color + '"></i>'; }).join('') + '</span>';
    if (!legendOpen) {
      h = '<button type="button" class="lg-tog" aria-expanded="false" title="범례 펼치기">' + ramp + '<span>' + mini + '</span>' +
        (state.gapOn ? '<span class="sw hotsw" style="background:#6b7785"></span><span>' + HIDDEN + '</span>' : '') + '<b>범례 ▾</b></button>';
    } else {
      h = '<button type="button" class="lg-tog lg-close" aria-expanded="true" title="범례 접기">접기 ▴</button>' +
        '<h4>' + title + (state.gapOn ? ' <span class="muted">(배경, 옅게)</span>' : '') + '</h4><div class="rows">' + bins.map(function (b) {
          return '<div class="row' + (b.mark ? ' mark' : '') + '"><span class="sw" style="background:' + b.color + (state.gapOn ? ';opacity:.35' : '') + '"></span>' + b.label + '</div>';
        }).join('') + '</div>' +
        (state.area !== 'all' ? '<div class="row"><span class="sw faded"></span>옅은 곳 = ' + (state.area === 'cap' ? '비수도권' : '수도권') + '</div>' : '') +
        '<div class="note">' + note + '</div>' + hotHtml;
    }
    el.innerHTML = h;
  }
  document.getElementById('legend').addEventListener('click', function (e) {
    if (!e.target.closest('.lg-tog')) return;
    legendOpen = !legendOpen;
    renderLegend();
  });
  function foldLegend() { if (legendOpen) { legendOpen = false; renderLegend(); } }

  // ── 패널 위 «지도에서 보기» 선택 ─────────────────────────
  function renderOpts() {
    var fs = state.fs, n = fs.length;
    var areaCodes = CODES.filter(inArea);
    var h = '<div class="opt-row"><span class="opt-lab">권역</span><div class="chips" role="radiogroup" aria-label="권역 보기">' +
      [['all', '전체'], ['cap', '수도권'], ['non', '비수도권']].map(function (a) {
        return '<button type="button" role="radio" data-area="' + a[0] + '" aria-checked="' + (state.area === a[0]) + '">' + a[1] + '</button>';
      }).join('') + '</div></div>';
    h += '<label class="opt-row chk"><input type="checkbox" id="gap-on"' + (state.gapOn ? ' checked' : '') + (n ? '' : ' disabled') + '>' +
      '<span>' + HIDDEN + '</span><em class="opt-def">' + HIDDEN_DEF + '</em></label>';
    // 지금 진하게 보이는 지역 요약 (고른 분야 각각)
    if (n && (state.area !== 'all' || state.gapOn)) {
      var areaName = state.area === 'all' ? '전국' : state.area === 'cap' ? '수도권' : '비수도권';
      var s = '<div class="opt-sum">';
      if (state.gapOn) {
        var shown = areaCodes.filter(function (c) { return gapCount(c) > 0; });
        var capN = shown.filter(function (c) { return R[c].cap; }).length;
        s += '<p>' + HIDDEN + ': ' + areaName + ' ' + areaCodes.length + '곳 중 <b>' + shown.length + '곳</b>' + (n > 1 ? ' (고른 분야 중 하나 이상)' : '') +
          (state.area === 'all' ? ' — 수도권 ' + capN + ' · 비수도권 ' + (shown.length - capN) : '') + '</p>';
        if (n > 1) s += '<p class="per">' + fs.map(function (f) {
          return dot(f) + F[f].label + ' <b>' + areaCodes.filter(function (c) { return useLow(c, f); }).length + '곳</b>';
        }).join(' · ') + '</p>';
        s += '<p class="muted small">갈 수 있는 병원은 있지만 주민 대부분이 기준 시간 밖 병원을 이용하는데, 정부 취약지 명단에는 없는 곳. ' +
          '분만은 정부가 이용률도 등급 기준으로 써서 해당하는 곳이 이미 모두 지정돼 있어요.</p>';
      } else {
        s += '<p>' + areaName + ' ' + areaCodes.length + '곳 · 평균 점수 (전국 평균)</p><p class="per">' + fs.map(function (f) {
          var A = AGG[f][state.area];
          return dot(f) + F[f].label + ' <b>' + fmt(A.score) + '점</b> <span class="muted">(' + fmt(AGG[f].score) + ')</span> · 70점 미만 ' + A.low + '곳';
        }).join('<br>') + '</p>';
      }
      h += s + '</div>';
    }
    document.getElementById('opts').innerHTML = '<h4>지도에서 보기</h4>' + h;
  }
  var opts = document.getElementById('opts');
  opts.addEventListener('click', function (e) {
    var a = e.target.closest('[data-area]');
    if (a) { state.area = a.getAttribute('data-area'); refreshAll(); }
  });
  opts.addEventListener('change', function (e) {
    if (e.target.id === 'gap-on') state.gapOn = e.target.checked;
    refreshAll();
  });

  // ── 작은 그래프 (SVG) ──────────────────────────────────
  function jit(c) { var h = 0; for (var i = 0; i < c.length; i++) h = (h * 31 + c.charCodeAt(i)) % 997; return h / 997 - 0.5; }

  // 산점도: 접근성 점수(x) vs 실제 이용률(y). 대각선 아래로 떨어진 만큼이 차이
  function scatter(f) {
    var W = 400, H = 260, l = 40, r = 10, t = 10, b = 36;
    var X = function (v) { return l + v / 100 * (W - l - r); };
    var Y = function (v) { return H - b - v / 100 * (H - t - b); };
    var s = '<svg class="chart" viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="' + F[f].label + ' 접근성 점수와 실제 이용률 산점도">';
    [0, 50, 100].forEach(function (v) {
      s += '<line x1="' + X(0) + '" x2="' + X(100) + '" y1="' + Y(v) + '" y2="' + Y(v) + '" stroke="#edf0f3"/>' +
        '<text x="' + (l - 6) + '" y="' + (Y(v) + 4) + '" font-size="11" text-anchor="end" fill="#7b8794">' + v + '</text>' +
        '<text x="' + X(v) + '" y="' + (H - b + 15) + '" font-size="11" text-anchor="middle" fill="#7b8794">' + v + '</text>';
    });
    s += '<line x1="' + X(LINE) + '" x2="' + X(LINE) + '" y1="' + Y(0) + '" y2="' + Y(100) + '" stroke="#c9d1da" stroke-dasharray="2 3"/>' +
      '<text x="' + (X(LINE) - 3) + '" y="' + (Y(100) + 10) + '" font-size="10" text-anchor="end" fill="#9aa5b1">70점</text>' +
      '<line x1="' + X(0) + '" y1="' + Y(0) + '" x2="' + X(100) + '" y2="' + Y(100) + '" stroke="#9aa5b1" stroke-dasharray="4 4"/>' +
      '<text x="' + (X(100) - 4) + '" y="' + (Y(100) + 14) + '" font-size="10.5" text-anchor="end" fill="#7b8794">점수만큼 이용하면 이 선</text>';
    CODES.forEach(function (c) {
      if (c === state.sel) return;
      var on = visible(c);
      s += '<circle class="dot" data-code="' + c + '" cx="' + X(score(c, f)).toFixed(1) + '" cy="' + Y(tri(c, f)).toFixed(1) + '" r="3.2" fill="' +
        (R[c].cap ? '#1c5cab' : '#e08a2e') + '" fill-opacity="' + (on ? 0.65 : 0.1) + '"><title>' + fullName(c) + ' — ' + fmt(score(c, f)) + '점, 실제 이용 ' + fmt(tri(c, f)) + '%</title></circle>';
    });
    if (state.sel) {
      var c = state.sel, x = X(score(c, f)), y = Y(tri(c, f)), right = x > W - 90;
      s += '<line x1="' + x + '" x2="' + x + '" y1="' + Y(score(c, f)) + '" y2="' + y + '" stroke="#52606d" stroke-width="2"/>' +
        '<circle cx="' + x + '" cy="' + y + '" r="6.5" fill="' + (R[c].cap ? '#1c5cab' : '#e08a2e') + '" stroke="#111" stroke-width="2"/>' +
        '<text x="' + (right ? x - 10 : x + 10) + '" y="' + (y - 8) + '" text-anchor="' + (right ? 'end' : 'start') +
        '" font-size="12" font-weight="800" fill="#111" stroke="#fff" stroke-width="3" paint-order="stroke">' + R[c].name + ' 차이 ' + fmt(gap(c, f)) + '</text>';
    }
    s += '<text x="' + ((l + W - r) / 2) + '" y="' + (H - 4) + '" font-size="11.5" text-anchor="middle" fill="#52606d">접근성 점수</text>' +
      '<text x="12" y="' + ((t + H - b) / 2) + '" font-size="11.5" text-anchor="middle" fill="#52606d" transform="rotate(-90 12 ' + ((t + H - b) / 2) + ')">실제 이용률(%)</text></svg>';
    return s;
  }
  var SC_KEY = '<div class="key"><span><i style="background:#1c5cab"></i>수도권</span><span><i style="background:#e08a2e"></i>비수도권</span><span>점을 누르면 그 지역 선택</span></div>';

  // 점 분포: 수도권·비수도권별 점수. ◆ = 평균, 점선 = 70점
  function strip(f) {
    var W = 400, H = 120, l = 64, r = 12;
    var X = function (v) { return l + v / 100 * (W - l - r); };
    var rows = [{ cap: true, y: 34, name: '수도권' }, { cap: false, y: 78, name: '비수도권' }];
    var s = '<svg class="chart" viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="수도권과 비수도권의 ' + F[f].label + ' 점수 분포">';
    s += '<line x1="' + X(LINE) + '" x2="' + X(LINE) + '" y1="12" y2="96" stroke="#9aa5b1" stroke-dasharray="3 3"/>' +
      '<text x="' + X(LINE) + '" y="10" font-size="10" text-anchor="middle" fill="#7b8794">70점</text>';
    rows.forEach(function (row) {
      var dim = state.area !== 'all' && (state.area === 'cap') !== row.cap;
      s += '<g opacity="' + (dim ? 0.25 : 1) + '"><text x="0" y="' + (row.y + 4) + '" font-size="12" font-weight="700" fill="' + (row.cap ? '#0d366b' : '#8a4b10') + '">' + row.name + '</text>';
      CODES.forEach(function (c) {
        if (R[c].cap !== row.cap) return;
        var on = c === state.sel;
        s += '<circle class="dot" data-code="' + c + '" cx="' + X(score(c, f)).toFixed(1) + '" cy="' + (row.y + jit(c) * 20).toFixed(1) + '" r="' + (on ? 6 : 3) +
          '" fill="' + (row.cap ? '#1c5cab' : '#e08a2e') + '" fill-opacity="' + (on ? 1 : 0.5) + '"' + (on ? ' stroke="#111" stroke-width="2"' : '') +
          '><title>' + fullName(c) + ' — ' + fmt(score(c, f)) + '점</title></circle>';
      });
      var m = row.cap ? AGG[f].cap.score : AGG[f].non.score, x = X(m);
      s += '<path d="M' + x + ' ' + (row.y - 8) + 'L' + (x + 7) + ' ' + row.y + 'L' + x + ' ' + (row.y + 8) + 'L' + (x - 7) + ' ' + row.y + 'Z" fill="#111"/></g>';
    });
    [0, 50, 100].forEach(function (v) { s += '<text x="' + X(v) + '" y="112" font-size="11" text-anchor="middle" fill="#7b8794">' + v + '점</text>'; });
    return s + '</svg>';
  }

  function peek(key, label, inner) {
    return '<details class="peek" data-peek="' + key + '"' + (state.peek[key] ? ' open' : '') + '><summary>' + label + '</summary><div>' + inner + '</div></details>';
  }
  // 접근성 점수(분야 색, 70점 선 표시) + 실제 이용률(회색) 막대
  function pairBars(sc, tr, f) {
    return '<div class="pbar sc"><span class="lab">접근성 점수</span><div class="track"><i style="width:' + Math.max(0, Math.min(100, sc)) + '%;background:' + KEY[f] +
      '"></i><b class="l70" title="70점"></b></div><span class="val">' + fmt(sc) + '점</span></div>' +
      '<div class="pbar use"><span class="lab">실제 이용률</span><div class="track"><i style="width:' + Math.max(0, Math.min(100, tr)) + '%"></i></div><span class="val">' + fmt(tr) + '%</span></div>';
  }

  // ── 오른쪽 카드: 전국 ───────────────────────────────────
  function renderNational() {
    var fs = state.fs, fr = ST.h2.friedman;
    var h = '<div class="ctitle"><h3>전국 한눈에</h3></div>' +
      '<p class="sub muted small" style="margin:2px 0 8px">점수 = 기준 시간 안에 갈 수 있는 비율 · 70점 미만 = 못 가는 사람 30% 이상 · 지도에서 지역을 누르면 그 지역 정보가 나와요</p>';

    // 70점 미만 지역 수 (처음 사이트의 «전국 한눈에»)
    var allLow = CODES.filter(function (c) { return fs.every(function (x) { return low(c, x); }); });
    h += '<div class="blk"><h4>70점 미만인 시·군·구<small>250곳 중</small></h4><div class="cntrow">' +
      fs.map(function (x) {
        return '<div style="border-top:4px solid ' + KEY[x] + '"><b>' + AGG[x].low + '<small>곳</small></b><span>' + F[x].label + ' (' + F[x].time + ')</span></div>';
      }).join('') + '</div>' +
      (fs.length > 1 ? '<p class="say">고른 ' + fs.length + '개 분야 모두 70점 미만인 곳: <b>' + allLow.length + '곳</b> — 그중 수도권 ' +
        allLow.filter(function (c) { return R[c].cap; }).length + '곳</p>' : '') + '</div>';

    // 접근성 점수 vs 실제 이용률 (H3) — 고른 분야마다 한 줄
    h += '<div class="blk"><h4>접근성 점수와 실제 이용률<small>전국 평균</small></h4>';
    fs.forEach(function (f) {
      var A = AGG[f];
      h += '<div class="fblk">' + fname(f) + pairBars(A.score, A.tri, f) +
        '<div class="gapline"><span class="gap-pill">차이 ' + fmt(A.gap) + '</span>수도권 ' + fmt(A.cap.gap) + ' · 비수도권 ' + fmt(A.non.gap) + '</div></div>';
    });
    h += '<p class="say">기준 시간 안에 갈 수 있는 곳에 살아도, 실제 진료는 더 먼 병원에서 받는 경우가 적지 않아요. ' +
      HIDDEN + '(' + HIDDEN_DEF + '): ' + fs.map(function (f) {
        return F[f].label + ' <b>' + CODES.filter(function (c) { return useLow(c, f); }).length + '곳</b>';
      }).join(' · ') + ' — 위 체크 항목을 켜면 지도에서 볼 수 있어요.</p>' +
      peek('sc', '지역별로 보기', fs.map(function (f) {
        var s3 = stat(ST.h3.fields, f);
        var capLine = s3.cap_coef.p < 0.05
          ? '점수가 같아도 수도권의 실제 이용률이 평균 ' + fmt(s3.cap_coef.b) + '%p 더 높아요(' + pf(s3.cap_coef.p) + ').'
          : '점수를 같게 놓고 보면 수도권·비수도권의 이용률 차이는 뚜렷하지 않아요(' + pf(s3.cap_coef.p) + ').';
        return '<div class="fchart">' + fname(f) + scatter(f) +
          '<p class="say">점수가 높을수록 실제 이용도 높지만(순위상관 ' + s3.spearman.toFixed(2) + '), 이용률이 점수보다 평균 <b>' + fmt(s3.gap_mean) + '</b> 낮아요. ' +
          '100점인 ' + s3.n_zero + '곳도 실제 이용은 평균 ' + fmt(s3.zero_tri_mean) + '%예요. ' + capLine + '</p>' +
          '<p class="statline">대응표본 Wilcoxon(Holm) ' + pf(s3.p_pair_holm) + ' · Spearman ρ=' + s3.spearman.toFixed(2) +
          ' · 회귀(이용률 ~ 취약인구율 + 수도권, HC3) 취약률 계수 ' + s3.rate_coef.b.toFixed(2) + ', 수도권 계수 ' + fmt(s3.cap_coef.b) + '(' + pf(s3.cap_coef.p) + '), R²=' + s3.r2.toFixed(2) +
          ' · 차이 수도권 vs 비수도권 Mann-Whitney ' + pf(s3.p_gap) + '</p></div>';
      }).join('') + SC_KEY +
        '<p class="statline">분야별 기울기 차이(상호작용) ' + pf(ST.h3.interaction.p) + '</p>' +
        '<p class="caution">두 숫자는 같은 기준 시간·기관 정의로 만들어져 관련이 높게 나올 수 있어요. 시·군·구 단위 결과예요.</p>') +
      '</div>';

    // 수도권 vs 비수도권 (H1) — 고른 분야마다 한 줄
    h += '<div class="blk"><h4>수도권과 비수도권<small>점수 평균 · 위 «권역»에서 한쪽만 진하게 볼 수 있어요</small></h4>' +
      '<table class="cmpt"><thead><tr><th></th><th>수도권 ' + CAP.length + '곳</th><th class="non">비수도권 ' + NON.length + '곳</th></tr></thead><tbody>' +
      fs.map(function (f) {
        var A = AGG[f];
        return '<tr><th>' + fname(f) + '</th><td><b>' + fmt(A.cap.score) + '</b>점<small>70점 미만 ' + A.cap.low + '곳</small></td>' +
          '<td class="non"><b>' + fmt(A.non.score) + '</b>점<small>70점 미만 ' + A.non.low + '곳</small></td></tr>';
      }).join('') + '</tbody></table>' +
      peek('st', '분포 보기', fs.map(function (f) {
        var s1 = stat(ST.h1, f);
        return '<div class="fchart">' + fname(f) + strip(f) +
          '<p class="statline">Mann-Whitney U(Holm 보정) ' + pf(s1.p_holm) + ' · 효과크기 r=' + s1.r.toFixed(2) +
          ' · 100점인 곳: 수도권 ' + Math.round(s1.cap_zero * 100) + '%, 비수도권 ' + Math.round(s1.non_zero * 100) + '%</p></div>';
      }).join('') + '<div class="key"><span>◆ 평균</span><span>점선 = 70점</span></div>' +
        '<p class="say">세 분야 모두 비수도권 점수가 더 낮고, 그 차이는 통계적으로 뚜렷해요.</p>') +
      '</div>';

    // 세 분야 비교 (H2) — 비교라서 항상 세 분야 모두
    var rank = ORDER.slice().sort(function (a, b) { return fr.all.mean_rank[b] - fr.all.mean_rank[a]; });
    h += '<div class="blk"><h4>세 분야 비교<small>점수 평균</small></h4><div class="bars">';
    ORDER.forEach(function (x) {
      h += '<div class="brow"><b style="color:' + KEY[x] + '">' + F[x].label + '</b>' +
        '<div class="track"><i style="width:' + AGG[x].score + '%;background:' + KEY[x] + '"></i></div><span class="val">' + fmt(AGG[x].score) + '점</span>' +
        '<span class="sub">70점 미만 ' + AGG[x].low + '곳 · ' + F[x].hosp + ' ' + F[x].time + '</span></div>';
    });
    h += '</div><p class="say">' + rank.map(function (x) { return F[x].label; }).join(' < ') + ' 순으로 점수가 낮아요(취약). 비수도권에서 분야 간 차이가 더 커요.</p>' +
      peek('h2', '자세히', '<p class="statline">Friedman χ²=' + fr.all.chi2.toFixed(1) + ', ' + pf(fr.all.p) + ', Kendall W=' + fr.all.W.toFixed(2) +
        ' (수도권 W=' + fr.cap.W.toFixed(2) + ', 비수도권 W=' + fr.non.W.toFixed(2) + ') · 사후검정 Wilcoxon 부호순위(Holm): ' +
        ST.h2.pairs.map(function (p) { return F[p.pair[0]].label + '–' + F[p.pair[1]].label + ' ' + pf(p.p_holm); }).join(', ') + '</p>' +
        '<p class="caution">분야마다 기준 시간과 대상 인구가 달라 «같은 거리» 비교는 아니에요.</p>') +
      '</div>';

    h += '<div class="blk"><h4>지역 예시</h4><div class="picks">' +
      [['11680', '서울 강남구'], ['51810', '강원 인제군'], ['46770', '전남 고흥군'], ['44180', '충남 보령시'], ['28110', '인천 중구']]
        .filter(function (p) { return R[p[0]]; })
        .map(function (p) { return '<button type="button" class="btn-lite pick" data-code="' + p[0] + '">' + p[1] + '</button>'; }).join('') +
      '</div></div>';
    document.getElementById('card').innerHTML = h;
  }

  // ── 오른쪽 카드: 지역 ───────────────────────────────────
  function fieldSay(c, f) {
    var s = score(c, f), g = gap(c, f);
    var head = s <= 0 ? F[f].time + ' 안에 갈 수 있는 ' + F[f].who + ' 없음' : F[f].who + ' ' + fmt(s) + '%가 ' + F[f].time + ' 안에 도착';
    var tail = useLow(c, f) ? HIDDEN + ' — 갈 수는 있지만 주민 대부분이 더 먼 병원을 이용하는데, 정부 취약지 명단에는 없어요.'
      : g >= 30 ? '갈 수는 있지만 실제 진료는 더 먼 병원에서 받는 경우가 많아요.'
      : s >= LINE && g < 15 ? '점수와 실제 이용이 비슷한 편이에요.' : '';
    return head + (tail ? ' · ' + tail : '');
  }
  function renderRegion(c) {
    var r = R[c], grp = r.cap ? 'cap' : 'non', grpName = r.cap ? '수도권' : '비수도권', fs = state.fs;
    var off = ORDER.filter(function (f) { return r.official[f]; });
    var lows = fs.filter(function (f) { return low(c, f); });
    var h = '<div class="ctitle"><h3>' + fullName(c) + '</h3><button type="button" class="btn-lite pick" data-code="">전국 보기</button></div>' +
      '<div class="tags"><span class="tag ' + grp + '">' + grpName + '</span>' +
      (off.length ? '<span class="tag flag">정부 지정 취약지: ' + off.map(function (f) { return F[f].label + (f === 'bun' && r.bun_grade ? '(' + r.bun_grade + '등급)' : ''); }).join('·') + '</span>' : '') +
      (r.name === '군위군' && r.sido === '대구' ? '<span class="tag">2023.7. 경북→대구 편입</span>' : '') + '</div>';

    // 요약: N개 분야 중 M개 70점 미만 (H2를 지역 단위로)
    h += lows.length
      ? '<p class="weak">' + fs.length + '개 분야 중 <b>' + lows.length + '개</b>(' + labels(lows) + ')가 70점 미만</p>'
      : '<p class="weak ok">' + (fs.length > 1 ? '고른 분야 모두' : F[fs[0]].label + '은(는)') + ' 70점 이상</p>';

    // 분야별: 점수 + 70점 배지 + 실제 이용률 + 차이 (H3) + 같은 권역 평균 (H1)
    fs.forEach(function (f) {
      var A = AGG[f][grp], s = score(c, f);
      h += '<div class="frow" style="border-left:5px solid ' + KEY[f] + '">' +
        '<div class="fhead"><span class="fname" style="color:' + KEY[f] + '">' + F[f].label + '</span><span class="fsub">' + F[f].hosp + ' ' + F[f].time + '</span>' +
        '<span class="fscore">' + fmt(s) + '<small>점</small></span>' +
        (s < LINE ? '<span class="badge on">70점 미만</span>' : '<span class="badge">70점 이상</span>') +
        (useLow(c, f) ? '<span class="badge uselow" title="' + HIDDEN_DEF + '">' + HIDDEN + '</span>' : '') + '</div>' +
        pairBars(s, tri(c, f), f) +
        '<div class="gapline"><span class="gap-pill">차이 ' + fmt(gap(c, f)) + '</span>' +
        '<span>' + grpName + ' 평균 ' + fmt(A.score) + '점 · 이용 ' + fmt(A.tri) + '%</span></div>' +
        '<p class="fsay">' + fieldSay(c, f) + '</p>' +
        (f === 'em' && s >= LINE && 100 - r.rate.em2 < LINE
          ? '<p class="fnote">ⓘ 지역응급센터는 가깝지만 권역응급의료센터(60분)는 ' + fmt(100 - r.rate.em2) + '점 — 정부 응급 취약지 기준은 권역센터도 함께 봐요' +
            (r.official.em ? ' (그래서 정부 지정)' : '') + '</p>' : '') +
        (f === 'bun' && r.official.bun && s >= LINE ? '<p class="fnote">ⓘ 정부 분만취약지 ' + r.bun_grade + '등급 — ' + GRADE_SAY[r.bun_grade] + '</p>' : '') +
        (f === 'em' && r.official.em && s >= LINE && !offReason(c, f) ? '<p class="fnote">ⓘ 정부 지정이지만 이 자료(2024)로는 지정 이유가 보이지 않아요 — 고시가 다른 해 자료나 다른 조건을 썼을 수 있어요</p>' : '') +
        '</div>';
    });

    // 전국 안에서의 위치 — 고른 분야마다 그래프
    h += '<div class="blk">' +
      peek('rsc', '전국 250곳 사이에서 보기', fs.map(function (f) {
        var lower = CODES.filter(function (x) { return score(x, f) < score(c, f); }).length;
        return '<div class="fchart">' + fname(f) + scatter(f) + '<p class="say">이 지역보다 ' + F[f].label + ' 점수가 낮은 곳은 ' + lower + '곳이에요.</p></div>';
      }).join('') + SC_KEY + '<p class="say">대각선에서 아래로 떨어진 만큼이 차이예요.</p>') +
      peek('rst', '수도권·비수도권 분포에서 보기', fs.map(function (f) { return '<div class="fchart">' + fname(f) + strip(f) + '</div>'; }).join('') +
        '<div class="key"><span>◆ 평균</span><span>점선 = 70점</span></div>') + '</div>';
    document.getElementById('card').innerHTML = h;
  }

  function renderCard() {
    if (!state.fs.length) {
      document.getElementById('card').innerHTML = '<div class="ctitle"><h3>' + (state.sel ? fullName(state.sel) : '전국') + '</h3></div>' +
        '<p class="say">위에서 응급·분만·소아 중 보고 싶은 분야를 하나 이상 골라 주세요.</p>';
      return;
    }
    if (state.sel) renderRegion(state.sel); else renderNational();
  }

  // ── 상태 변경 ─────────────────────────────────────────
  function syncFieldButtons() {
    document.getElementById('field-seg').classList.toggle('multi', state.fs.length > 1);
    document.querySelectorAll('#field-seg button').forEach(function (b) {
      b.setAttribute('aria-pressed', String(state.fs.indexOf(b.getAttribute('data-f')) >= 0));
    });
  }
  function refreshAll() { syncFieldButtons(); repaint(); renderLegend(); renderOpts(); renderCard(); renderTable(); }
  // 위쪽 버튼: 켜고 끄기(여러 개 가능) — 분야를 고르는 곳은 여기 한 군데
  function toggleField(f) {
    var i = state.fs.indexOf(f);
    if (i >= 0) state.fs.splice(i, 1);
    else {
      state.fs.push(f);
      state.fs.sort(function (a, b) { return ORDER.indexOf(a) - ORDER.indexOf(b); });
    }
    if (!/^(sido|name|cap|off)$/.test(state.sortK) && state.fs.indexOf(state.sortK.split(':')[1]) < 0) { state.sortK = 'name'; state.sortAsc = true; }
    refreshAll();
  }
  function select(c, opt) {
    var prev = state.sel;
    state.sel = c || null;
    if (prev && layerByCode[prev]) geo.resetStyle(layerByCode[prev]);
    repaint(); renderCard(); markTableRow();
    document.getElementById('q').value = state.sel ? fullName(state.sel) : '';
    if (state.sel && opt && opt.zoom) map.fitBounds(layerByCode[state.sel].getBounds(), { maxZoom: 8, padding: [120, 120] });
    if (!state.sel && opt && opt.zoom) map.fitBounds(geo.getBounds(), { padding: [10, 10] });
    // 주소 뒤 #r=지역코드 로 그 지역을 바로 열 수 있다(발표용)
    if (history.replaceState) history.replaceState(null, '', state.sel ? '#r=' + state.sel : location.pathname + location.search);
  }

  document.getElementById('field-seg').addEventListener('click', function (e) {
    var b = e.target.closest('button'); if (b) toggleField(b.getAttribute('data-f'));
  });

  var card = document.getElementById('card');
  card.addEventListener('click', function (e) {
    var pick = e.target.closest('.pick');
    if (pick) { select(pick.getAttribute('data-code'), { zoom: true }); return; }
    var d = e.target.closest('.dot');
    if (d) select(d.getAttribute('data-code'), { zoom: true });
  });
  // «자세히» 열림 상태를 기억
  card.addEventListener('toggle', function (e) {
    var d = e.target, k = d.getAttribute && d.getAttribute('data-peek');
    if (k) state.peek[k] = d.open;
  }, true);

  // ── 검색 ─────────────────────────────────────────────
  var byName = {};
  var dl = document.getElementById('region-list');
  CODES.forEach(function (c) {
    byName[fullName(c)] = c;
    var o = document.createElement('option'); o.value = fullName(c); dl.appendChild(o);
  });
  document.getElementById('q').addEventListener('change', function (e) {
    var v = e.target.value.trim(), c = byName[v];
    if (!c) {
      var hits = CODES.filter(function (x) { return R[x].name === v.replace(/\s/g, ''); });
      if (hits.length === 1) c = hits[0];
    }
    if (c) select(c, { zoom: true });
  });

  // ── 전체 표: 고른 분야마다 점수·이용률·차이 칸 ─────────────────
  function colVal(c, k) {
    if (k === 'sido') return R[c].sido;
    if (k === 'name') return R[c].name;
    if (k === 'cap') return R[c].cap ? 0 : 1;
    if (k === 'off') return -state.fs.filter(function (f) { return R[c].official[f]; }).length;
    var p = k.split(':'), f = p[1];
    return p[0] === 's' ? score(c, f) : p[0] === 't' ? tri(c, f) : gap(c, f);
  }
  function renderTable() {
    var fs = state.fs, k = state.sortK, dir = state.sortAsc ? 1 : -1;
    var th = function (key, text, cls, style) {
      return '<th data-k="' + key + '"' + (cls ? ' class="' + cls + '"' : '') + (style ? ' style="' + style + '"' : '') + '>' + text + '</th>';
    };
    document.querySelector('#tbl thead').innerHTML =
      '<tr>' + th('sido', '시·도') + th('name', '시·군·구') + th('cap', '구분') +
      fs.map(function (f) {
        var bd = 'border-top:3px solid ' + KEY[f];
        return th('s:' + f, F[f].label + ' 점수', 'num', bd) + th('t:' + f, '이용률(%)', 'num', bd) + th('g:' + f, '차이', 'num', bd);
      }).join('') + th('off', '정부 지정') + '</tr>';
    var rows = CODES.filter(visible).sort(function (a, b) {
      var x = colVal(a, k), y = colVal(b, k);
      return (x < y ? -1 : x > y ? 1 : 0) * dir;
    });
    document.getElementById('tbl-cap').textContent = rows.length + '곳' +
      (rows.length < CODES.length ? ' (위 «지도에서 보기»에서 고른 지역만)' : '');
    document.querySelector('#tbl tbody').innerHTML = rows.map(function (c) {
      return '<tr data-code="' + c + '"' + (hot(c) ? ' class="hotrow" title="' + HIDDEN + ' (' + HIDDEN_DEF + ')"' : '') + '><td>' + R[c].sido + '</td><td>' + R[c].name + '</td><td>' + (R[c].cap ? '수도권' : '비수도권') + '</td>' +
        fs.map(function (f) {
          var lo = low(c, f);
          return '<td class="num' + (lo ? ' on' : '') + '"' + (lo ? ' style="color:' + KEY[f] + '"' : '') + '>' + fmt(score(c, f)) + '</td>' +
            '<td class="num">' + fmt(tri(c, f)) + '</td><td class="num">' + fmt(gap(c, f)) + '</td>';
        }).join('') +
        '<td>' + labels(fs.filter(function (f) { return R[c].official[f]; })) + '</td></tr>';
    }).join('');
    document.querySelectorAll('#tbl th').forEach(function (t) {
      t.classList.toggle('sorted', t.getAttribute('data-k') === k);
      t.classList.toggle('asc', t.getAttribute('data-k') === k && state.sortAsc);
    });
    markTableRow();
  }
  function markTableRow() {
    document.querySelectorAll('#tbl tbody tr').forEach(function (tr) { tr.classList.toggle('sel', tr.getAttribute('data-code') === state.sel); });
  }
  document.querySelector('#tbl thead').addEventListener('click', function (e) {
    var t = e.target.closest('th'); if (!t) return;
    var k = t.getAttribute('data-k');
    state.sortAsc = state.sortK === k ? !state.sortAsc : true;
    state.sortK = k;
    renderTable();
  });
  document.querySelector('#tbl tbody').addEventListener('click', function (e) {
    var tr = e.target.closest('tr'); if (!tr) return;
    select(tr.getAttribute('data-code'), { zoom: true });
    window.scrollTo({ top: 0, behavior: 'smooth' });
  });

  // ── 시작 ─────────────────────────────────────────────
  syncFieldButtons();
  renderLegend();
  renderOpts();
  renderCard();
  renderTable();
  var m = /#r=(\d+)/.exec(location.hash);
  if (m && R[m[1]]) select(m[1], { zoom: true });
  // 처음 화면을 맞추는 이동이 끝난 뒤부터, 확대·이동하면 범례를 접는다
  setTimeout(function () { map.on('zoomstart dragstart', foldLegend); }, 600);
})();
