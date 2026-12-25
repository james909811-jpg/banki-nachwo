/* 반키 낮춰 — 클라이언트 스크립트 (의존성 0)
   - 최고 편안 음 상태(localStorage) · 자동 키 판정 · 필터/정렬
   - Web Audio API 로컬 마이크 피치 검출 (음성 서버 전송 0)
   - 노래방 예약 영수증 (localStorage · 복사 · Web Share API)
*/
(function () {
  'use strict';

  var MIN_MIDI = 57;   // A3
  var MAX_MIDI = 84;   // C6
  var DEFAULT_MIDI = 66; // F#4
  var NOTES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'];
  var STORE_COMFORT = 'banki_comfort_v1';
  var STORE_RECEIPT = 'banki_receipt_v1';

  var ICON_UP = '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 14l6-6 6 6"/></svg>';
  var ICON_DOWN = '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 10l6 6 6-6"/></svg>';
  var ICON_TRASH = '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13"/></svg>';

  // ---------- 유틸 ----------
  function $(sel, root) { return (root || document).querySelector(sel); }
  function $all(sel, root) {
    var list = (root || document).querySelectorAll(sel);
    return Array.prototype.slice.call(list);
  }
  function midiToNote(m) { return NOTES[((m % 12) + 12) % 12] + (Math.floor(m / 12) - 1); }
  function midiToHz(m) { return 440 * Math.pow(2, (m - 69) / 12); }
  function hzLabel(m) {
    var h = midiToHz(m);
    return h >= 100 ? Math.round(h) + 'Hz' : h.toFixed(1) + 'Hz';
  }
  function clampMidi(m) {
    m = Math.round(Number(m));
    if (isNaN(m)) return DEFAULT_MIDI;
    if (m < MIN_MIDI) return MIN_MIDI;
    if (m > MAX_MIDI) return MAX_MIDI;
    return m;
  }
  function pad2(n) { return n < 10 ? '0' + n : String(n); }
  function readStore(k, fb) {
    try {
      var v = window.localStorage.getItem(k);
      return v === null ? fb : v;
    } catch (e) { return fb; }
  }
  function writeStore(k, v) {
    try { window.localStorage.setItem(k, v); } catch (e) { /* 사생활 보호 모드 등 */ }
  }

  /* 서버(build_site.py)의 verdict() 와 반드시 같은 규칙 */
  function verdictFor(refMidi, comfortMidi) {
    var d = refMidi - comfortMidi;
    if (d <= 0) {
      return {
        cls: 'ok',
        label: '원키 딱 맞음!',
        sub: d === 0 ? '딱 맞아요' : '+' + (-d) + '키 여유',
        key: d >= -1 ? '원키' : '원키 (+' + (-d) + '키 여유)',
        diff: d
      };
    }
    if (d <= 3) {
      return { cls: 'adjust', label: '-' + d + '키 내리세요', sub: '노래방 리모컨에서 키 ↓', key: '-' + d + '키', diff: d };
    }
    if (d <= 6) {
      return { cls: 'adjust', label: '-' + d + '키 내리세요', sub: '또는 옥타브 ↓', key: '-' + d + '키', diff: d };
    }
    return { cls: 'caution', label: '초고음 주의', sub: '-' + d + '키 필요 · 다른 곡 추천', key: '-' + d + '키(또는 옥타브↓)', diff: d };
  }

  // ---------- 상태 ----------
  var state = {
    comfort: clampMidi(readStore(STORE_COMFORT, DEFAULT_MIDI)),
    genre: 'all',
    filter: 'all',
    query: '',
    sort: 'near',
    receipt: [],
    recording: false,
    micStarting: false
  };
  try {
    var stored = JSON.parse(readStore(STORE_RECEIPT, '[]'));
    if (Object.prototype.toString.call(stored) === '[object Array]') {
      state.receipt = stored.filter(function (x) {
        return x && typeof x.refMidi === 'number' && x.slug && x.song;
      });
    }
  } catch (e) { state.receipt = []; }

  // ---------- 토스트 ----------
  var toastTimer = null;
  function showToast(msg) {
    var t = $('#toast');
    if (!t) return;
    t.textContent = msg;
    t.hidden = false;
    if (toastTimer) window.clearTimeout(toastTimer);
    toastTimer = window.setTimeout(function () { t.hidden = true; }, 2400);
  }

  // ---------- 복사 ----------
  function fallbackCopy(text) {
    var ta = document.createElement('textarea');
    ta.value = text;
    ta.setAttribute('readonly', '');
    ta.style.position = 'fixed';
    ta.style.top = '0';
    ta.style.left = '-9999px';
    document.body.appendChild(ta);
    ta.select();
    var ok = false;
    try { ok = document.execCommand('copy'); } catch (e) { ok = false; }
    document.body.removeChild(ta);
    return ok;
  }
  function copyText(text, cb) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(function () {
        cb(true);
      }, function () {
        cb(fallbackCopy(text));
      });
    } else {
      cb(fallbackCopy(text));
    }
  }

  // ---------- 카드 업데이트 ----------
  function updateCard(card) {
    var ref = parseInt(card.getAttribute('data-midi'), 10);
    if (isNaN(ref)) return;
    var v = verdictFor(ref, state.comfort);
    card._v = v;
    card.setAttribute('data-vcls', v.cls);
    var verdictEl = card.querySelector('[data-verdict]');
    if (verdictEl) verdictEl.setAttribute('data-cls', v.cls);
    var labelEl = card.querySelector('[data-verdict-label]');
    if (labelEl) labelEl.textContent = v.label;
    var subEl = card.querySelector('[data-verdict-sub]');
    if (subEl) subEl.textContent = v.sub;
    card.setAttribute('data-copy',
      card.getAttribute('data-artist') + ' - ' + card.getAttribute('data-song') +
      ' · 추천 키: ' + v.key + ' (참고 최고음 ' + card.getAttribute('data-note') + ')');
  }

  function updateComfortUI() {
    var c = state.comfort;
    var note = midiToNote(c);
    var hz = hzLabel(c);

    $all('[data-comfort-slider]').forEach(function (el) {
      el.value = String(c);
      el.setAttribute('aria-valuetext', note);
    });
    var els;
    els = $all('[data-comfort-note]'); els.forEach(function (el) { el.textContent = note; });
    els = $all('[data-comfort-hz]'); els.forEach(function (el) { el.textContent = hz; });
    var big = $('#comfortNoteBig'); if (big) big.textContent = note;
    var bigHz = $('#comfortHzBig'); if (bigHz) bigHz.textContent = hz;
    var ro = $('#comfortReadout'); if (ro) ro.textContent = note + ' · ' + hz;
    var rc = $('#receiptComfort'); if (rc) rc.textContent = note;
    var rch = $('#receiptComfortHz'); if (rch) rch.textContent = hz;

    $all('[data-comfort-midi]').forEach(function (btn) {
      var m = parseInt(btn.getAttribute('data-comfort-midi'), 10);
      btn.setAttribute('aria-pressed', m === c ? 'true' : 'false');
    });

    $all('[data-song-card]').forEach(updateCard);
    applyFilterSort();
    updatePersonalBadge();
    renderReceipt();
  }

  /* 내 음역으로 부를 수 있는 한 줄 요약: 원키 딱 맞음 N곡 · 2키 내림 이내 M곡 · TOP 1 가수 */
  function updatePersonalBadge() {
    var badge = $('#personalBadge');
    var grid = $('#songGrid');
    if (!badge || !grid) return;
    var cards = $all('[data-song-card]', grid);
    if (!cards.length) return;
    var ok = 0, within = 0, best = null, bestRank = 999;
    cards.forEach(function (card) {
      if (!card._v) updateCard(card);
      var d = card._v.diff;
      if (d <= 0) {
        ok += 1;
        var r = parseInt(card.getAttribute('data-best-rank'), 10);
        if (!isNaN(r) && r < bestRank) { bestRank = r; best = card; }
      }
      if (d <= 2) within += 1;
    });
    var cEl = $('#pbComfort'); if (cEl) cEl.textContent = midiToNote(state.comfort);
    var oEl = $('#pbOk'); if (oEl) oEl.textContent = String(ok);
    var wEl = $('#pbWithin'); if (wEl) wEl.textContent = String(within);
    var tEl = $('#pbTop');
    if (tEl) {
      while (tEl.firstChild) tEl.removeChild(tEl.firstChild);
      if (best) {
        var a = document.createElement('a');
        a.href = best.getAttribute('data-href') || (best.querySelector('.card-name a') ? best.querySelector('.card-name a').getAttribute('href') : '#');
        a.textContent = best.getAttribute('data-artist') + ' 「' + best.getAttribute('data-song') + '」';
        tEl.appendChild(a);
      } else {
        tEl.textContent = '–';
      }
    }
  }

  function setComfort(m) {
    var c = clampMidi(m);
    if (c === state.comfort) { updateComfortUI(); return; }
    state.comfort = c;
    writeStore(STORE_COMFORT, String(c));
    updateComfortUI();
  }

  // ---------- 필터 · 정렬 ----------
  function applyFilterSort() {
    var grid = $('#songGrid');
    if (!grid) return;
    var cards = $all('[data-song-card]', grid);
    cards.forEach(function (card) {
      if (!card._v) updateCard(card);
      var v = card._v;
      var genres = (card.getAttribute('data-genres') || '').split(' ');
      var showGenre = state.genre === 'all' || genres.indexOf(state.genre) !== -1;
      var showVerdict = state.filter === 'all' || v.cls === state.filter;
      var hay = ((card.getAttribute('data-artist') || '') + ' ' + (card.getAttribute('data-song') || '')).toLowerCase();
      var showQuery = !state.query || hay.indexOf(state.query) !== -1;
      card.hidden = !(showGenre && showVerdict && showQuery);
    });
    cards.sort(function (a, b) {
      var sa = a._v ? Math.abs(a._v.diff) : 99;
      var sb = b._v ? Math.abs(b._v.diff) : 99;
      var ra = parseInt(a.getAttribute('data-best-rank'), 10) || 99;
      var rb = parseInt(b.getAttribute('data-best-rank'), 10) || 99;
      if (state.sort === 'rank') {
        if (ra !== rb) return ra - rb;
        return sa - sb;
      }
      if (sa !== sb) return sa - sb;
      return ra - rb;
    });
    cards.forEach(function (card) { grid.appendChild(card); });
    var visible = cards.filter(function (c) { return !c.hidden; }).length;
    var countEl = $('#resultCount');
    if (countEl) countEl.textContent = visible + '곡';
    var noRes = $('#noResults');
    if (noRes) noRes.hidden = visible !== 0;
  }

  // ---------- 영수증 ----------
  function saveReceipt() {
    writeStore(STORE_RECEIPT, JSON.stringify(state.receipt));
  }
  function isInReceipt(slug) {
    for (var i = 0; i < state.receipt.length; i++) {
      if (state.receipt[i].slug === slug) return true;
    }
    return false;
  }
  function receiptAsText() {
    var lines = [];
    lines.push('반키 낮춰 · 노래방 예약 영수증');
    lines.push('내 최고 편안 음: ' + midiToNote(state.comfort) + ' (' + hzLabel(state.comfort) + ')');
    lines.push('--------------------------------');
    if (!state.receipt.length) {
      lines.push('(아직 담은 곡이 없습니다)');
    }
    state.receipt.forEach(function (item, i) {
      var v = verdictFor(item.refMidi, state.comfort);
      lines.push(pad2(i + 1) + '. ' + item.artist + ' - ' + item.song + ' [' + v.key + ' / ' + v.label + ']');
      lines.push('    참고 최고음 ' + item.note + ' · 내 키 기준 ' + v.label);
    });
    lines.push('--------------------------------');
    lines.push('총 ' + state.receipt.length + '곡 · 출처: GenRank.com (2026년 12월 20일 주 · 방법론 v7.2)');
    return lines.join('\n');
  }
  function syncAddButtons() {
    $all('[data-add-btn]').forEach(function (btn) {
      var card = btn.closest ? btn.closest('[data-song-card]') : null;
      if (!card) return;
      var slug = card.getAttribute('data-slug');
      var inList = isInReceipt(slug);
      btn.textContent = inList ? '담김 ✓' : '예약 담기';
      btn.setAttribute('aria-pressed', inList ? 'true' : 'false');
    });
  }
  function renderReceipt() {
    var list = $('#receiptList');
    if (!list) return;
    while (list.firstChild) list.removeChild(list.firstChild);
    var empty = $('#receiptEmpty');
    if (empty) empty.hidden = state.receipt.length > 0;
    state.receipt.forEach(function (item, idx) {
      var v = verdictFor(item.refMidi, state.comfort);
      var li = document.createElement('li');
      li.className = 'receipt-item';

      var main = document.createElement('div');
      main.className = 'ri-main';
      main.textContent = pad2(idx + 1) + '  ' + item.artist + ' — ' + item.song;

      var key = document.createElement('div');
      key.className = 'ri-key';
      key.appendChild(document.createTextNode(v.label + ' · '));
      var kb = document.createElement('b');
      kb.textContent = v.key;
      key.appendChild(kb);
      key.appendChild(document.createTextNode(' (참고 최고음 ' + item.note + ')'));

      var acts = document.createElement('div');
      acts.className = 'ri-actions';
      var up = document.createElement('button');
      up.type = 'button'; up.className = 're-btn'; up.innerHTML = ICON_UP;
      up.setAttribute('aria-label', item.artist + ' 위로 옮기기');
      up.disabled = idx === 0;
      up.addEventListener('click', function () { moveItem(idx, -1); });
      var down = document.createElement('button');
      down.type = 'button'; down.className = 're-btn'; down.innerHTML = ICON_DOWN;
      down.setAttribute('aria-label', item.artist + ' 아래로 옮기기');
      down.disabled = idx === state.receipt.length - 1;
      down.addEventListener('click', function () { moveItem(idx, 1); });
      var rm = document.createElement('button');
      rm.type = 'button'; rm.className = 're-btn'; rm.innerHTML = ICON_TRASH;
      rm.setAttribute('aria-label', item.artist + ' 영수증에서 빼기');
      rm.addEventListener('click', function () { removeItem(idx); });
      acts.appendChild(up); acts.appendChild(down); acts.appendChild(rm);

      li.appendChild(main); li.appendChild(key); li.appendChild(acts);
      list.appendChild(li);
    });
    var cnt = $('#receiptCount');
    if (cnt) cnt.textContent = state.receipt.length + '곡';
    var tot = $('#receiptTotal');
    if (tot) tot.textContent = String(state.receipt.length);
    var dateEl = $('#receiptDate');
    if (dateEl) {
      var d = new Date();
      dateEl.textContent = d.getFullYear() + '-' + pad2(d.getMonth() + 1) + '-' + pad2(d.getDate());
    }
    syncAddButtons();
  }
  function moveItem(idx, dir) {
    var j = idx + dir;
    if (j < 0 || j >= state.receipt.length) return;
    var tmp = state.receipt[idx];
    state.receipt[idx] = state.receipt[j];
    state.receipt[j] = tmp;
    saveReceipt();
    renderReceipt();
  }
  function removeItem(idx) {
    state.receipt.splice(idx, 1);
    saveReceipt();
    renderReceipt();
    showToast('영수증에서 뺐어요');
  }
  function openReceipt(open) {
    var panel = $('#receiptPanel');
    var toggle = $('#receiptToggle');
    if (!panel || !toggle) return;
    panel.hidden = !open;
    toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
  }
  function addToReceipt(card) {
    var slug = card.getAttribute('data-slug');
    if (isInReceipt(slug)) {
      showToast('이미 영수증에 담긴 곡이에요');
      return;
    }
    state.receipt.push({
      slug: slug,
      artist: card.getAttribute('data-artist'),
      song: card.getAttribute('data-song'),
      note: card.getAttribute('data-note'),
      refMidi: parseInt(card.getAttribute('data-midi'), 10)
    });
    saveReceipt();
    renderReceipt();
    var toggle = $('#receiptToggle');
    if (toggle) {
      toggle.classList.remove('bump');
      // reflow 후 다시 추가해 애니메이션 재생
      void toggle.offsetWidth;
      toggle.classList.add('bump');
    }
    showToast('영수증에 담았어요 · 총 ' + state.receipt.length + '곡');
  }

  // ---------- 마이크 피치 검출 (Web Audio API, 로컬 전용) ----------
  var mic = {
    stream: null,
    ctx: null,
    analyser: null,
    buf: null,
    raf: 0,
    samples: [],
    lastAnalyze: 0,
    lastMidi: -1,
    stableCount: 0,
    active: false
  };

  function micSupported() {
    return !!(navigator.mediaDevices && navigator.mediaDevices.getUserMedia &&
      (window.AudioContext || window.webkitAudioContext));
  }
  function setMicFallback(msg) {
    var fb = $('#micFallback');
    if (fb) { fb.textContent = msg; fb.hidden = false; }
  }
  function setMicStatus(msg) {
    var st = $('#micStatus');
    if (st) st.textContent = msg;
  }
  function setMeter(onCount, locked) {
    var meter = $('#ledMeter');
    if (!meter) return;
    var bars = meter.children;
    for (var i = 0; i < bars.length; i++) {
      if (i < onCount) bars[i].className = 'on';
      else bars[i].className = '';
    }
    meter.className = locked ? 'led-meter locked' : 'led-meter';
  }

  /* 정규화 자기상관(autocorrelation) 기반 단음(흥얼거림) 피치 검출: 70~1000Hz */
  function detectPitch(buf, sampleRate) {
    var SIZE = buf.length;
    var rms = 0, i, j;
    for (i = 0; i < SIZE; i++) { rms += buf[i] * buf[i]; }
    rms = Math.sqrt(rms / SIZE);
    if (rms < 0.012) return 0;

    var minLag = Math.floor(sampleRate / 1000); // 1000Hz
    var maxLag = Math.floor(sampleRate / 70);   // 70Hz
    if (minLag < 2) minLag = 2;
    if (maxLag > SIZE - 2) maxLag = SIZE - 2;

    var corr = new Float32Array(maxLag + 2);
    var bestVal = 0, bestLag = -1;
    for (var lag = minLag; lag <= maxLag; lag++) {
      var sum = 0;
      var n = SIZE - lag;
      for (j = 0; j < n; j++) { sum += buf[j] * buf[j + lag]; }
      corr[lag] = sum / n;
      if (corr[lag] > bestVal) { bestVal = corr[lag]; bestLag = lag; }
    }
    if (bestLag < 0 || bestVal <= 0) return 0;
    // 신뢰도 게이트: 주기 신호의 자기상관이 평균 제곱 에너지 대비 너무 낮으면 잡음으로 본다
    if (bestVal < 0.42 * rms * rms) return 0;

    // 배음(옥타브) 오류 방지: 최대 상관의 85% 이상인 첫 번째 골짜기-봉우리(lag) 선택
    var chosen = bestLag;
    for (var l = minLag + 1; l <= bestLag; l++) {
      if (corr[l] >= 0.85 * bestVal && corr[l] >= corr[l - 1] && corr[l] >= corr[l + 1]) {
        chosen = l;
        break;
      }
    }
    // 포물선 보간
    var x1 = corr[chosen - 1], x2 = corr[chosen], x3 = corr[chosen + 1];
    var denom = (x1 + x3 - 2 * x2);
    var shift = 0;
    if (Math.abs(denom) > 1e-9) shift = 0.5 * (x1 - x3) / denom;
    if (shift > 1) shift = 1;
    if (shift < -1) shift = -1;
    var T = chosen + shift;
    if (T <= 0) return 0;
    var hz = sampleRate / T;
    if (hz < 70 || hz > 1000) return 0;
    return hz;
  }

  function resetLiveDisplay() {
    var n = $('#liveNote'); if (n) n.textContent = '--';
    var h = $('#liveHz'); if (h) h.textContent = '0';
    var c = $('#liveCents'); if (c) c.textContent = '대기 중';
    setMeter(0, false);
  }

  function micLoop() {
    if (!mic.active || !mic.analyser) return;
    mic.raf = window.requestAnimationFrame(micLoop);
    var now = window.performance && performance.now ? performance.now() : Date.now();
    if (now - mic.lastAnalyze < 55) return;
    mic.lastAnalyze = now;

    mic.analyser.getFloatTimeDomainData(mic.buf);
    var hz = detectPitch(mic.buf, mic.ctx.sampleRate);
    var noteEl = $('#liveNote');
    var hzEl = $('#liveHz');
    var centsEl = $('#liveCents');
    if (!hz) {
      if (centsEl) centsEl.textContent = '소리를 조금 더 크게…';
      return;
    }
    var midiFloat = 69 + 12 * Math.log(hz / 440) / Math.LN2;
    var nearest = Math.round(midiFloat);
    var cents = Math.round((midiFloat - nearest) * 100);
    var noteName = midiToNote(Math.max(36, Math.min(96, nearest)));
    if (noteEl) noteEl.textContent = noteName;
    if (hzEl) hzEl.textContent = String(Math.round(hz));
    if (centsEl) {
      centsEl.textContent = (cents === 0 ? '정확!' : (cents > 0 ? '+' : '') + cents + ' cents') + ' · ' + noteName;
    }
    // LED 미터: A3~C6 범위에서 현재 음 위치
    var pos = (nearest - MIN_MIDI) / (MAX_MIDI - MIN_MIDI);
    var on = Math.max(1, Math.min(24, Math.round(pos * 24)));
    if (mic.lastMidi === nearest) mic.stableCount += 1;
    else { mic.lastMidi = nearest; mic.stableCount = 0; }
    setMeter(on, mic.stableCount >= 4);

    // 안정적인 구간의 샘플만 판정 후보로 수집 (80~1000Hz, A2~C7 범위)
    if (midiFloat >= 45 && midiFloat <= 96) {
      mic.samples.push(midiFloat);
      if (mic.samples.length > 900) mic.samples.shift();
    }
  }

  function stopMic(applyResult) {
    var wasActive = mic.active;
    mic.active = false;
    if (mic.raf) { window.cancelAnimationFrame(mic.raf); mic.raf = 0; }
    if (mic.stream) {
      try { mic.stream.getTracks().forEach(function (t) { t.stop(); }); } catch (e) {}
      mic.stream = null;
    }
    if (mic.ctx) {
      try { mic.ctx.close(); } catch (e) {}
      mic.ctx = null;
    }
    mic.analyser = null;

    var btn = $('#micBtn');
    var label = $('#micBtnLabel');
    if (btn) btn.setAttribute('aria-pressed', 'false');
    if (label) label.textContent = '한 소절 흥얼거리기';
    state.recording = false;

    if (!wasActive) return;
    if (!applyResult) {
      setMicStatus('마이크를 껐어요. 아래 프리셋·슬라이더로 계속 설정할 수 있습니다.');
      return;
    }
    if (mic.samples.length < 12) {
      setMicStatus('소리를 잘 못 들었어요. 마이크에 조금 더 가까이 대고 다시 시도하거나, 프리셋·슬라이더로 설정하세요.');
      return;
    }
    var sorted = mic.samples.slice().sort(function (a, b) { return a - b; });
    var median = sorted[Math.floor(sorted.length / 2)];
    var picked = clampMidi(median);
    setComfort(picked);
    var noteName = midiToNote(picked);
    var cents2 = $('#liveCents'); if (cents2) cents2.textContent = '판정 완료 · ' + noteName;
    var noteEl = $('#liveNote'); if (noteEl) noteEl.textContent = noteName;
    var hzEl = $('#liveHz'); if (hzEl) hzEl.textContent = String(Math.round(midiToHz(picked)));
    setMicStatus('판정 완료: 내 최고 편안 음 ' + noteName + ' (' + hzLabel(picked) + '). 슬라이더로 미세 조정할 수 있습니다.');
    showToast('내 최고 편안 음을 ' + noteName + '(으)로 설정했어요');
  }

  function startMic() {
    if (mic.active || state.micStarting) return;
    if (!micSupported()) {
      setMicFallback('이 브라우저에서는 마이크 입력을 쓸 수 없어요. 프리셋·슬라이더로 바로 판정 가능합니다.');
      setMicStatus('마이크 없이도 프리셋·슬라이더로 바로 판정 가능합니다.');
      return;
    }
    state.micStarting = true;
    var btn = $('#micBtn');
    if (btn) btn.setAttribute('aria-pressed', 'true');
    var label = $('#micBtnLabel');
    if (label) label.textContent = '듣는 중… 다시 누르면 판정';
    setMicStatus('마이크를 켜는 중이에요… 브라우저가 권한을 물으면 [허용]을 눌러 주세요.');
    var fb = $('#micFallback'); if (fb) fb.hidden = true;

    navigator.mediaDevices.getUserMedia({
      audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: false }
    }).then(function (stream) {
      state.micStarting = false;
      var AC = window.AudioContext || window.webkitAudioContext;
      mic.ctx = new AC();
      if (mic.ctx.state === 'suspended' && mic.ctx.resume) mic.ctx.resume();
      mic.stream = stream;
      var source = mic.ctx.createMediaStreamSource(stream);
      mic.analyser = mic.ctx.createAnalyser();
      mic.analyser.fftSize = 2048;
      mic.analyser.smoothingTimeConstant = 0.2;
      mic.buf = new Float32Array(mic.analyser.fftSize);
      source.connect(mic.analyser);
      // 처리 보장용 제로 게인 출력 (스피커로 소리가 나가지 않아 하울링 0)
      var silentGain = mic.ctx.createGain ? mic.ctx.createGain() : null;
      if (silentGain) {
        silentGain.gain.value = 0;
        mic.analyser.connect(silentGain);
        silentGain.connect(mic.ctx.destination);
      }
      mic.samples = [];
      mic.lastMidi = -1;
      mic.stableCount = 0;
      mic.active = true;
      state.recording = true;
      mic.raf = window.requestAnimationFrame(micLoop);
      setMicStatus('듣는 중! 「아~」 또는 좋아하는 노래 한 소절을 편하게 흥얼거린 뒤 버튼을 다시 누르세요. 음성은 서버로 전송되지 않아요.');
    }).catch(function (err) {
      state.micStarting = false;
      state.recording = false;
      if (btn) btn.setAttribute('aria-pressed', 'false');
      if (label) label.textContent = '한 소절 흥얼거리기';
      var name = err && err.name ? err.name : '';
      var msg;
      if (name === 'NotAllowedError' || name === 'PermissionDeniedError' || name === 'SecurityError') {
        msg = '마이크 권한이 거부됐어요. 주소창의 자물쇠(사이트 설정)에서 마이크를 [허용]으로 바꾸거나, 프리셋·슬라이더로 바로 판정 가능합니다.';
      } else if (name === 'NotFoundError' || name === 'DevicesNotFoundError') {
        msg = '마이크를 찾을 수 없어요. 이어폰 마이크를 꽂거나, 프리셋·슬라이더로 바로 판정 가능합니다.';
      } else if (name === 'NotReadableError' || name === 'TrackStartError') {
        msg = '다른 앱이나 탭이 마이크를 쓰고 있어요. 그 앱을 닫고 다시 시도하거나, 프리셋·슬라이더로 바로 판정 가능합니다.';
      } else if (window.location.protocol !== 'https:' && window.location.hostname !== 'localhost' && window.location.hostname !== '127.0.0.1') {
        msg = '마이크는 HTTPS(또는 localhost)에서만 켤 수 있어요. 프리셋·슬라이더로 바로 판정 가능합니다.';
      } else {
        msg = '마이크를 켜지 못했어요' + (name ? ' (' + name + ')' : '') + '. 프리셋·슬라이더로 바로 판정 가능합니다.';
      }
      setMicFallback(msg);
      setMicStatus('마이크 없이도 프리셋·슬라이더로 바로 판정 가능합니다.');
      resetLiveDisplay();
    });
  }

  function toggleMic() {
    if (state.micStarting) return;
    if (mic.active) stopMic(true);
    else startMic();
  }

  // ---------- 데이터 상태 안내 (느린 응답 · 오프라인/API 오류 · 다시 시도) ----------
  var dataState = { req: 0, slowTimer: 0, hardTimer: 0 };

  function dataUrl() {
    var s = document.querySelector('script[src*="assets/app.js"]');
    if (s && s.src) return s.src.replace(/assets\/app\.js(\?.*)?$/, 'data/banki.json');
    return 'data/banki.json';
  }
  function setDataStatus(kind, msg, showRetry) {
    var box = $('#dataStatus');
    var txt = $('#dataStatusText');
    var btn = $('#dataRetry');
    if (!box || !txt) return;
    if (kind === 'ok') {
      box.hidden = true;
      box.setAttribute('data-kind', 'ok');
      return;
    }
    box.hidden = false;
    box.setAttribute('data-kind', kind);
    txt.textContent = msg;
    if (btn) btn.hidden = !showRetry;
  }
  function clearDataTimers() {
    if (dataState.slowTimer) { window.clearTimeout(dataState.slowTimer); dataState.slowTimer = 0; }
    if (dataState.hardTimer) { window.clearTimeout(dataState.hardTimer); dataState.hardTimer = 0; }
  }
  function loadData() {
    if (!window.fetch || !window.JSON) return;
    var myReq = ++dataState.req;
    clearDataTimers();
    setDataStatus('ok', '', false);
    dataState.slowTimer = window.setTimeout(function () {
      if (myReq !== dataState.req) return;
      setDataStatus('slow', '데이터 응답이 느립니다… 잠시만 기다려 주세요', false);
    }, 1500);
    var ctrl = window.AbortController ? new AbortController() : null;
    dataState.hardTimer = window.setTimeout(function () {
      if (ctrl) { try { ctrl.abort(); } catch (e) {} }
    }, 9000);
    fetch(dataUrl(), ctrl ? { signal: ctrl.signal, cache: 'no-store' } : { cache: 'no-store' })
      .then(function (res) {
        if (!res.ok) throw new Error('HTTP ' + res.status);
        return res.json();
      })
      .then(function (json) {
        if (myReq !== dataState.req) return;
        clearDataTimers();
        if (!json || typeof json !== 'object' || !json.meta || !json.meta.week_start) throw new Error('BAD_JSON');
        setDataStatus('ok', '', false);
      })
      .catch(function () {
        if (myReq !== dataState.req) return;
        clearDataTimers();
        setDataStatus('error', '저장된 정적 화면으로 표시 중입니다. 최신 데이터를 다시 불러오려면 새로고침 또는 [다시 시도]를 눌러 주세요.', true);
      });
  }

  // ---------- 이벤트 연결 ----------
  function bindEvents() {
    // 프리셋
    document.addEventListener('click', function (ev) {
      var t = ev.target;
      var preset = t.closest ? t.closest('[data-comfort-midi]') : null;
      if (preset) {
        setComfort(parseInt(preset.getAttribute('data-comfort-midi'), 10));
        return;
      }
      var tab = t.closest ? t.closest('[data-genre-tab]') : null;
      if (tab) {
        state.genre = tab.getAttribute('data-genre-tab');
        $all('[data-genre-tab]').forEach(function (b) {
          b.setAttribute('aria-pressed', b === tab ? 'true' : 'false');
        });
        applyFilterSort();
        return;
      }
      var chip = t.closest ? t.closest('[data-verdict-filter]') : null;
      if (chip) {
        state.filter = chip.getAttribute('data-verdict-filter');
        $all('[data-verdict-filter]').forEach(function (b) {
          b.setAttribute('aria-pressed', b === chip ? 'true' : 'false');
        });
        applyFilterSort();
        return;
      }
      var resetBtn = t.closest ? t.closest('#resetFilters') : null;
      if (resetBtn) {
        state.genre = 'all'; state.filter = 'all'; state.query = '';
        $all('[data-genre-tab]').forEach(function (b) {
          b.setAttribute('aria-pressed', b.getAttribute('data-genre-tab') === 'all' ? 'true' : 'false');
        });
        $all('[data-verdict-filter]').forEach(function (b) {
          b.setAttribute('aria-pressed', b.getAttribute('data-verdict-filter') === 'all' ? 'true' : 'false');
        });
        var searchEl = $('#songSearch');
        if (searchEl) searchEl.value = '';
        applyFilterSort();
        showToast('필터를 초기화했어요');
        return;
      }
      if (t.closest && t.closest('#dataRetry')) { loadData(); return; }
      var copyBtn = t.closest ? t.closest('[data-copy-btn]') : null;
      if (copyBtn) {
        var card = copyBtn.closest('[data-song-card]');
        if (!card) return;
        var text = card.getAttribute('data-copy') || '';
        var original = copyBtn.getAttribute('data-label') || copyBtn.textContent;
        copyBtn.setAttribute('data-label', original);
        copyText(text, function (ok) {
          if (ok) {
            copyBtn.textContent = '복사됨 ✓';
            showToast(text);
            window.setTimeout(function () { copyBtn.textContent = original; }, 1500);
          } else {
            showToast('복사에 실패했어요. 길게 눌러 선택해 복사해 주세요.');
          }
        });
        return;
      }
      var addBtn = t.closest ? t.closest('[data-add-btn]') : null;
      if (addBtn) {
        var card2 = addBtn.closest('[data-song-card]');
        if (card2) addToReceipt(card2);
        return;
      }
    });

    // 슬라이더 · 검색 (메인·가수 페이지 공통)
    document.addEventListener('input', function (ev) {
      var t = ev.target;
      if (t && t.matches && t.matches('[data-comfort-slider]')) {
        setComfort(parseInt(t.value, 10));
        return;
      }
      if (t && t.id === 'songSearch') {
        state.query = String(t.value || '').trim().toLowerCase();
        applyFilterSort();
      }
    });
    document.addEventListener('change', function (ev) {
      var t = ev.target;
      if (t && t.id === 'sortSelect') {
        state.sort = t.value;
        applyFilterSort();
      }
    });

    // 마이크 버튼
    document.addEventListener('click', function (ev) {
      var t = ev.target;
      if (t.closest && t.closest('#micBtn')) { toggleMic(); return; }
      if (t.closest && t.closest('#receiptToggle')) {
        var panel = $('#receiptPanel');
        openReceipt(panel ? panel.hidden : false);
        return;
      }
      if (t.closest && t.closest('#receiptClose')) { openReceipt(false); return; }
      if (t.closest && t.closest('#receiptCopy')) {
        if (!state.receipt.length) { showToast('영수증이 비어 있어요. [예약 담기]로 곡을 먼저 담아 주세요.'); return; }
        copyText(receiptAsText(), function (ok) {
          showToast(ok ? '영수증 전체 텍스트를 복사했어요' : '복사에 실패했어요');
        });
        return;
      }
      if (t.closest && t.closest('#receiptShare')) {
        if (!state.receipt.length) { showToast('영수증이 비어 있어요. [예약 담기]로 곡을 먼저 담아 주세요.'); return; }
        var text = receiptAsText();
        if (navigator.share) {
          navigator.share({ title: '반키 낮춰 · 노래방 예약 영수증', text: text }).then(function () {
            showToast('영수증을 공유했어요');
          }, function (err) {
            if (!err || err.name !== 'AbortError') {
              copyText(text, function (ok) { showToast(ok ? '공유 대신 복사했어요' : '공유하지 못했어요'); });
            }
          });
        } else {
          copyText(text, function (ok) { showToast(ok ? '공유 기능이 없어 복사했어요' : '공유하지 못했어요'); });
        }
        return;
      }
      if (t.closest && t.closest('#receiptClear')) {
        var btn = t.closest('#receiptClear');
        if (!state.receipt.length) { showToast('영수증이 이미 비어 있어요'); return; }
        if (btn.getAttribute('data-armed') === '1') {
          state.receipt = [];
          saveReceipt();
          renderReceipt();
          btn.setAttribute('data-armed', '0');
          btn.textContent = '비우기';
          showToast('영수증을 비웠어요');
        } else {
          btn.setAttribute('data-armed', '1');
          btn.textContent = '한 번 더 누르면 비움';
          window.setTimeout(function () {
            if (btn.getAttribute('data-armed') === '1') {
              btn.setAttribute('data-armed', '0');
              btn.textContent = '비우기';
            }
          }, 3000);
        }
        return;
      }
    });

    document.addEventListener('keydown', function (ev) {
      if (ev.key === 'Escape') {
        var panel = $('#receiptPanel');
        if (panel && !panel.hidden) openReceipt(false);
      }
    });
  }

  function init() {
    bindEvents();
    updateComfortUI();
    loadData();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
