/* 반키 낮춰 v3 — 클라이언트 스크립트 (의존성 0)
   - 마이크 피치 검출(Web Audio API · 로컬) · 최고 편안 음 상태(localStorage)
   - 리모컨 키 조절 다이얼(♭5~♯3) → 선곡표 실시간 「지금 부를 수 있음 / 더 내려야 함」
   - 오늘 밤 3곡 세트 뽑기 (GenRank API v2 응답 data/banki.json 기반 · 카톡용 한 줄 복사)
   - 내 음역대 프로필(날짜별 기록 · 지난 측정 대비 변동) · 내 단골 애창곡 보관함(내 편한 키 · 성공 메모)
   - 데이터 로딩/지연/실패/오프라인 안내 · 다시 시도 · 빈 결과 · 마이크 권한 거부 폴백
*/
(function () {
  'use strict';

  var MIN_MIDI = 57;   // A3
  var MAX_MIDI = 84;   // C6
  var DEFAULT_MIDI = 66; // F#4
  var SHIFT_MIN = -5;
  var SHIFT_MAX = 3;
  var NOTES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'];
  var STORE_COMFORT = 'banki_comfort_v1';
  var STORE_RECEIPT = 'banki_receipt_v1';
  var STORE_SHIFT = 'banki_shift_v1';
  var STORE_PROFILE = 'banki_profile_v1';
  var STORE_SEEN_WEEK = 'banki_seen_week_v1';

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
  function clampShift(s) {
    s = Math.round(Number(s));
    if (isNaN(s)) return 0;
    if (s < SHIFT_MIN) return SHIFT_MIN;
    if (s > SHIFT_MAX) return SHIFT_MAX;
    return s;
  }
  function pad2(n) { return n < 10 ? '0' + n : String(n); }
  function todayStr() {
    var d = new Date();
    return d.getFullYear() + '-' + pad2(d.getMonth() + 1) + '-' + pad2(d.getDate());
  }
  function daysBetween(a, b) {
    var da = new Date(a + 'T00:00:00'), db = new Date(b + 'T00:00:00');
    return Math.round((db - da) / 86400000);
  }
  function readStore(k, fb) {
    try {
      var v = window.localStorage.getItem(k);
      return v === null ? fb : v;
    } catch (e) { return fb; }
  }
  function writeStore(k, v) {
    try { window.localStorage.setItem(k, v); } catch (e) { /* 사생활 보호 모드 등 */ }
  }
  function shiftText(s) {
    if (s === 0) return '원키';
    return (s < 0 ? '♭' + (-s) : '♯' + s) + ' (' + (s < 0 ? (-s) + '키 내림' : s + '키 올림') + ')';
  }
  function shiftShort(s) {
    if (s === 0) return '원키';
    return s < 0 ? '♭' + (-s) : '♯' + s;
  }
  function escHtml(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c];
    });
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

  /* 리모컨을 shift 키로 맞췄을 때 지금 바로 부를 수 있는지 */
  function fitFor(need, shift) {
    var eff = need + shift; // shift 는 반음(음수 = 내림)
    if (eff <= 0) return { ok: true, cls: 'fit', text: '지금 설정 OK', deficit: 0 };
    return { ok: false, cls: eff <= 3 ? 'more' : 'far', deficit: eff, text: '-' + eff + '키 더 내려야' };
  }

  // ---------- 상태 ----------
  var state = {
    comfort: clampMidi(readStore(STORE_COMFORT, DEFAULT_MIDI)),
    shift: clampShift(readStore(STORE_SHIFT, 0)),
    genre: 'all',
    filter: 'all',
    query: '',
    sort: 'near',
    receipt: [],
    profile: [],
    api: null,
    setlist: [],
    recording: false,
    micStarting: false
  };
  try {
    var stored = JSON.parse(readStore(STORE_RECEIPT, '[]'));
    if (Object.prototype.toString.call(stored) === '[object Array]') {
      state.receipt = stored.filter(function (x) {
        return x && typeof x.refMidi === 'number' && x.slug && x.song;
      }).map(function (x) {
        return {
          slug: x.slug, artist: x.artist, song: x.song, note: x.note, refMidi: x.refMidi,
          myKey: (typeof x.myKey === 'number' ? x.myKey : null),
          memo: (typeof x.memo === 'string' ? x.memo : '')
        };
      });
    }
  } catch (e) { state.receipt = []; }
  try {
    var prof = JSON.parse(readStore(STORE_PROFILE, '[]'));
    if (Object.prototype.toString.call(prof) === '[object Array]') {
      state.profile = prof.filter(function (x) { return x && typeof x.midi === 'number' && x.date; });
    }
  } catch (e) { state.profile = []; }

  // ---------- 토스트 ----------
  var toastTimer = null;
  function showToast(msg) {
    var t = $('#toast');
    if (!t) return;
    t.textContent = msg;
    t.hidden = false;
    if (toastTimer) window.clearTimeout(toastTimer);
    toastTimer = window.setTimeout(function () { t.hidden = true; }, 2600);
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
  function shareOrCopy(title, text, okMsg) {
    if (navigator.share) {
      navigator.share({ title: title, text: text }).then(function () {
        showToast(okMsg || '공유했어요');
      }, function (err) {
        if (!err || err.name !== 'AbortError') {
          copyText(text, function (ok) { showToast(ok ? '공유 대신 복사했어요' : '공유하지 못했어요'); });
        }
      });
    } else {
      copyText(text, function (ok) { showToast(ok ? '공유 기능이 없어 복사했어요' : '공유하지 못했어요'); });
    }
  }

  // ---------- 카드 업데이트 ----------
  function updateCard(card) {
    var ref = parseInt(card.getAttribute('data-midi'), 10);
    if (isNaN(ref)) return;
    var v = verdictFor(ref, state.comfort);
    var fit = fitFor(v.diff, state.shift);
    card._v = v;
    card._fit = fit;
    card.setAttribute('data-vcls', v.cls);
    card.setAttribute('data-fit', fit.ok ? '1' : '0');
    var verdictEl = card.querySelector('[data-verdict]');
    if (verdictEl) {
      verdictEl.setAttribute('data-cls', v.cls);
      verdictEl.setAttribute('data-fit', fit.ok ? '1' : '0');
    }
    var labelEl = card.querySelector('[data-verdict-label]');
    if (labelEl) labelEl.textContent = v.label;
    var subEl = card.querySelector('[data-verdict-sub]');
    if (subEl) subEl.textContent = v.sub;
    var fitEl = card.querySelector('[data-remote-fit]');
    if (fitEl) {
      fitEl.hidden = false;
      fitEl.textContent = fit.ok
        ? '◆ 리모컨 ' + shiftShort(state.shift) + '로 OK'
        : (fit.ok ? '' : '◆ ' + fit.text);
      fitEl.setAttribute('data-fit-cls', fit.cls);
    }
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
    var mr = $('#mrComfort'); if (mr) mr.textContent = note;

    $all('[data-comfort-midi]').forEach(function (btn) {
      var m = parseInt(btn.getAttribute('data-comfort-midi'), 10);
      btn.setAttribute('aria-pressed', m === c ? 'true' : 'false');
    });

    $all('[data-song-card]').forEach(updateCard);
    applyFilterSort();
    updatePersonalBadge();
    updateRemoteResult();
    updateProfileUI();
    renderReceipt();
  }

  function updateShiftUI() {
    var s = state.shift;
    var kev = $('#remoteKeyValue'); if (kev) kev.textContent = String(s);
    var ket = $('#remoteKeyText'); if (ket) ket.textContent = shiftText(s);
    var sr = $('#shiftReadout'); if (sr) sr.textContent = shiftShort(s);
    var rs = $('#receiptShift'); if (rs) rs.textContent = shiftShort(s);
    var mr = $('#mrKey'); if (mr) mr.textContent = shiftShort(s);
    $all('.key-stop[data-shift]').forEach(function (b) {
      b.setAttribute('aria-pressed', parseInt(b.getAttribute('data-shift'), 10) === s ? 'true' : 'false');
    });
    var db = $('#keyDownBtn'); if (db) db.disabled = s <= SHIFT_MIN;
    var ub = $('#keyUpBtn'); if (ub) ub.disabled = s >= SHIFT_MAX;
    var md = $('#mrDown'); if (md) md.disabled = s <= SHIFT_MIN;
    var mu = $('#mrUp'); if (mu) mu.disabled = s >= SHIFT_MAX;
    var screen = $('.remote-screen'); if (screen) screen.setAttribute('data-cur', (s > 0 ? '+' : '') + String(s));
  }

  function updateRemoteResult() {
    var el = $('#remoteResult');
    if (!el) return;
    var cards = $all('[data-song-card]', $('#songGrid') || document);
    if (!cards.length) return;
    var fit = 0;
    cards.forEach(function (card) {
      if (!card._fit) updateCard(card);
      if (card._fit.ok) fit += 1;
    });
    el.innerHTML = '리모컨 <b>' + escHtml(shiftText(state.shift)) + '</b> 설정에서 바로 부를 수 있는 곡 <b>' + fit + '/' + cards.length + '</b>곡';
    var qf = $('#quickFitCount');
    if (qf) qf.textContent = String(fit);
  }

  function setShift(s) {
    var v = clampShift(s);
    if (v === state.shift) { updateShiftUI(); return; }
    state.shift = v;
    writeStore(STORE_SHIFT, String(v));
    updateShiftUI();
    $all('[data-song-card]').forEach(updateCard);
    applyFilterSort();
    updateRemoteResult();
    renderReceipt();
  }

  /* 내 음역으로 부를 수 있는 한 줄 요약 + AI 상위 20명 교차 */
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
    // AI 상위 20명(대표곡 매핑) 중 내 음역 원키 OK 인원
    var crossEl = $('#pbCrossOk');
    if (crossEl && state.api && state.api.cross && state.api.cross.items) {
      var mapped = state.api.cross.items.filter(function (it) { return it.mapped; });
      var okc = mapped.filter(function (it) { return it.ref_midi - state.comfort <= 0; }).length;
      crossEl.textContent = okc + '/' + mapped.length;
    }
  }

  function setComfort(m, source) {
    var c = clampMidi(m);
    if (c === state.comfort) { updateComfortUI(); return; }
    state.comfort = c;
    writeStore(STORE_COMFORT, String(c));
    if (source === 'mic' || source === 'manual') addProfileEntry(source);
    updateComfortUI();
  }

  // ---------- 음역대 프로필 (날짜별 기록 · 변동 추적) ----------
  function saveProfile() {
    writeStore(STORE_PROFILE, JSON.stringify(state.profile.slice(-24)));
  }
  function addProfileEntry(source) {
    var t = todayStr();
    var last = state.profile.length ? state.profile[state.profile.length - 1] : null;
    if (last && last.date === t && last.midi === state.comfort) {
      return false;
    }
    state.profile.push({ date: t, midi: state.comfort, note: midiToNote(state.comfort), source: source || 'manual' });
    if (state.profile.length > 24) state.profile = state.profile.slice(-24);
    saveProfile();
    updateProfileUI();
    return true;
  }
  function updateProfileUI() {
    var note = midiToNote(state.comfort);
    var hz = hzLabel(state.comfort);
    var pn = $('#profileNote'); if (pn) pn.textContent = note;
    var ph = $('#profileHz'); if (ph) ph.textContent = hz;
    var pd = $('#profileDelta');
    var pt = $('#profileHistoryText');
    var phEl = $('#profileHistory');
    if (!pd || !pt || !phEl) return;
    var today = todayStr();
    var prof = state.profile;
    var prev = null;
    for (var i = prof.length - 1; i >= 0; i--) {
      if (prof[i].date !== today) { prev = prof[i]; break; }
    }
    if (!prof.length) {
      pd.textContent = '첫 기록 전';
      pd.className = 'profile-delta';
      pt.textContent = '마이크로 재거나 프리셋을 고르면 [오늘 음역으로 기록]으로 남길 수 있어요. 기록이 2번 이상 쌓이면 지난 측정 대비 몇 키 올랐는지 보여 드립니다.';
      phEl.innerHTML = '';
      return;
    }
    if (prev) {
      var d = state.comfort - prev.midi;
      var days = Math.max(1, daysBetween(prev.date, today));
      var txt = d === 0 ? '변동 없음' : (d > 0 ? '▲ ' + d + '키 올라감' : '▼ ' + (-d) + '키 내려감');
      pd.textContent = txt + ' · ' + days + '일 전 ' + prev.note + ' → 오늘 ' + note;
      pd.className = 'profile-delta ' + (d > 0 ? 'is-up' : d < 0 ? 'is-down' : 'is-same');
      pt.textContent = days + '일 전 측정 ' + prev.note + ' 기준. 지난번보다 ' + (d === 0 ? '같은 음역이에요.' : (d > 0 ? d + '키 올라갔어요. ▲' : (-d) + '키 내려갔어요. ▼'));
    } else {
      pd.textContent = '오늘 ' + note + ' 기록됨';
      pd.className = 'profile-delta is-same';
      pt.textContent = '지난 측정 기록이 아직 없어요. 다음에 다시 재면 오늘 ' + note + ' 대비 변동을 보여 드립니다.';
    }
    var chips = '';
    prof.slice(-8).forEach(function (p, idx, arr) {
      var isLast = idx === arr.length - 1;
      chips += '<span class="ph-chip' + (isLast ? ' is-now' : '') + '"><span class="mono">' + escHtml(p.note) + '</span><small class="mono">' + escHtml(p.date.slice(5)) + '</small></span>';
    });
    phEl.innerHTML = chips;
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
      var showVerdict = state.filter === 'all' ||
        (state.filter === 'fit' ? (card._fit && card._fit.ok) : v.cls === state.filter);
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

  // ---------- 3곡 세트 뽑기 ----------
  function shufflePick(arr, n) {
    var a = arr.slice();
    for (var i = a.length - 1; i > 0; i--) {
      var j = Math.floor(Math.random() * (i + 1));
      var t = a[i]; a[i] = a[j]; a[j] = t;
    }
    return a.slice(0, n);
  }
  function artistPool() {
    // API 응답(data/banki.json) 우선, 없으면 정적 카드에서 복원
    if (state.api && state.api.artists && state.api.artists.length) {
      return state.api.artists.map(function (a) {
        var pr = (a.ranks && a.ranks.length) ? a.ranks.slice().sort(function (x, y) { return x.rank - y.rank; })[0] : { rank: 99, genre_short: '' };
        return { slug: a.slug, artist: a.display, song: a.song, note: a.ref_note, ref_midi: a.ref_midi, path: a.path, rank: pr.rank, genre_short: pr.genre_short };
      });
    }
    return $all('[data-song-card]', $('#songGrid') || document).map(function (c) {
      return {
        slug: c.getAttribute('data-slug'), artist: c.getAttribute('data-artist'), song: c.getAttribute('data-song'),
        note: c.getAttribute('data-note'), ref_midi: parseInt(c.getAttribute('data-midi'), 10),
        path: c.getAttribute('data-href'), rank: parseInt(c.getAttribute('data-best-rank'), 10) || 99, genre_short: ''
      };
    });
  }
  function drawSetlist(randomize) {
    var pool = artistPool();
    if (!pool.length) return;
    pool.sort(function (a, b) { return a.rank - b.rank; });
    var comfort = state.comfort;
    var ok = pool.filter(function (a) { return a.ref_midi - comfort <= 0; });
    var near = pool.filter(function (a) { var d = a.ref_midi - comfort; return d >= 1 && d <= 3; });
    var easy = pool.filter(function (a) { return a.ref_midi - comfort <= -2; });
    function pick(list, fallback, exclude) {
      var cand = (list.length ? list : fallback).filter(function (a) { return exclude.indexOf(a.slug) === -1; });
      if (!cand.length) cand = fallback.filter(function (a) { return exclude.indexOf(a.slug) === -1; });
      if (!cand.length) cand = fallback;
      var top = cand.slice(0, Math.min(6, cand.length));
      if (randomize) return top[Math.floor(Math.random() * top.length)];
      return top[0];
    }
    var used = [];
    var opening = pick(ok, pool, used); used.push(opening.slug);
    var climax = pick(near, ok.length > 1 ? ok : pool, used); used.push(climax.slug);
    var closing = pick(easy, ok.length ? ok : pool, used); used.push(closing.slug);
    var roles = ['오프닝', '클라이맥스', '마무리'];
    var chosen = [opening, climax, closing];
    state.setlist = chosen.map(function (a, i) {
      var v = verdictFor(a.ref_midi, comfort);
      return { role: roles[i], slug: a.slug, artist: a.artist, song: a.song, note: a.note, ref_midi: a.ref_midi, key: v.key, label: v.label, cls: v.cls, path: a.path, rank: a.rank, genre_short: a.genre_short };
    });
    var ol = $('#setList');
    if (ol) {
      ol.innerHTML = state.setlist.map(function (it, i) {
        return '<li class="set-item set-item--' + it.cls + '" data-set-item>' +
          '<span class="set-no mono">' + pad2(i + 1) + '</span>' +
          '<span class="set-role">' + escHtml(it.role) + '</span>' +
          '<span class="set-song"><a href="' + escHtml(it.path) + '">' + escHtml(it.artist) + '</a> <span class="set-title">「' + escHtml(it.song) + '」</span></span>' +
          '<span class="set-key mono">' + escHtml(it.key) + '</span>' +
          '<span class="set-meta mono muted">#' + it.rank + (it.genre_short ? ' ' + escHtml(it.genre_short) : '') + ' · 최고음 ' + escHtml(it.note) + '</span></li>';
      }).join('');
    }
    var src = $('#setSource');
    if (src) {
      var wk = document.body.getAttribute('data-week-label') || '';
      src.textContent = (state.api ? 'GenRank API v2 응답(data/banki.json) 기반' : '정적 빌드 데이터 기반') +
        ' · ' + (document.body.getAttribute('data-week') || '') + ' · ' + wk;
    }
  }
  function setlistLineText() {
    if (!state.setlist.length) return '';
    var parts = state.setlist.map(function (it, i) {
      return (i + 1) + '. ' + it.artist + ' ' + it.song + ' (' + it.key + ')';
    });
    return '[반키 낮춰] 오늘 밤 3곡 세트 | 내 음역 ' + midiToNote(state.comfort) +
      ' · 리모컨 ' + shiftShort(state.shift) + ' | ' + parts.join(' | ');
  }

  // ---------- 보관함 · 예약 영수증 ----------
  function saveReceipt() {
    writeStore(STORE_RECEIPT, JSON.stringify(state.receipt));
  }
  function isInReceipt(slug) {
    for (var i = 0; i < state.receipt.length; i++) {
      if (state.receipt[i].slug === slug) return true;
    }
    return false;
  }
  function itemKeyLabel(item) {
    if (typeof item.myKey === 'number') return shiftShort(item.myKey) + ' 메모';
    return '';
  }
  /* 카톡용 한 줄: 보관함 곡을 한 줄로 */
  function kakaoLineText() {
    var head = '[반키 낮춰] 내 음역 ' + midiToNote(state.comfort) + ' · 리모컨 ' + shiftShort(state.shift);
    if (!state.receipt.length) return head + ' | 아직 담은 곡이 없어요';
    var parts = state.receipt.map(function (item, i) {
      var v = verdictFor(item.refMidi, state.comfort);
      var key = (typeof item.myKey === 'number') ? shiftShort(item.myKey) : v.key;
      var memo = item.memo ? '·' + item.memo : '';
      return (i + 1) + '. ' + item.artist + ' ' + item.song + ' [' + key + memo + ']';
    });
    return head + ' | ' + parts.join(' | ');
  }
  function receiptAsText() {
    var lines = [];
    lines.push('반키 낮춰 · 내 단골 애창곡 보관함 & 오늘 예약 영수증');
    lines.push('내 최고 편안 음: ' + midiToNote(state.comfort) + ' (' + hzLabel(state.comfort) + ') · 리모컨 ' + shiftText(state.shift));
    lines.push('--------------------------------');
    if (!state.receipt.length) {
      lines.push('(아직 담은 곡이 없습니다)');
    }
    state.receipt.forEach(function (item, i) {
      var v = verdictFor(item.refMidi, state.comfort);
      lines.push(pad2(i + 1) + '. ' + item.artist + ' - ' + item.song + ' [' + v.key + ' / ' + v.label + ']');
      var extra = '    참고 최고음 ' + item.note;
      if (typeof item.myKey === 'number') extra += ' · 내 편한 키 ' + shiftText(item.myKey);
      if (item.memo) extra += ' · 메모: ' + item.memo;
      lines.push(extra);
    });
    lines.push('--------------------------------');
    var wk = document.body.getAttribute('data-week-label') || '';
    lines.push('총 ' + state.receipt.length + '곡 · 출처: GenRank.com (' + wk.replace(' 측정 주', ' 주') + ' · 방법론 v' + (document.body.getAttribute('data-methodology') || '7.3') + ')');
    return lines.join('\n');
  }
  function syncAddButtons() {
    $all('[data-add-btn]').forEach(function (btn) {
      var card = btn.closest ? btn.closest('[data-song-card]') : null;
      if (!card) return;
      var slug = card.getAttribute('data-slug');
      var inList = isInReceipt(slug);
      btn.textContent = inList ? '담김 ✓' : '보관함 담기';
      btn.setAttribute('aria-pressed', inList ? 'true' : 'false');
    });
  }
  function shiftOptionsHtml(selected) {
    var out = '<option value="">내 편한 키 선택</option>';
    for (var s = SHIFT_MIN; s <= SHIFT_MAX; s++) {
      out += '<option value="' + s + '"' + (selected === s ? ' selected' : '') + '>' + shiftShort(s) + '</option>';
    }
    return out;
  }
  function renderReceipt() {
    var list = $('#receiptList');
    if (list) {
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
        rm.setAttribute('aria-label', item.artist + ' 보관함에서 빼기');
        rm.addEventListener('click', function () { removeItem(idx); });
        acts.appendChild(up); acts.appendChild(down); acts.appendChild(rm);

        // 내 편한 키 + 성공 메모 (보관함 v3)
        var fields = document.createElement('div');
        fields.className = 'ri-fields';
        var sel = document.createElement('select');
        sel.className = 'ri-mykey';
        sel.setAttribute('aria-label', item.artist + ' 내 편한 키');
        sel.innerHTML = shiftOptionsHtml(typeof item.myKey === 'number' ? item.myKey : null);
        sel.addEventListener('change', function () {
          item.myKey = sel.value === '' ? null : parseInt(sel.value, 10);
          saveReceipt();
          renderLocker();
        });
        var memo = document.createElement('input');
        memo.type = 'text';
        memo.className = 'ri-memo';
        memo.maxLength = 60;
        memo.placeholder = '성공 메모 (예: ♭2에서 후렴 성공)';
        memo.value = item.memo || '';
        memo.setAttribute('aria-label', item.artist + ' 성공 메모');
        memo.addEventListener('input', function () {
          item.memo = memo.value;
          saveReceipt();
          renderLocker();
        });
        fields.appendChild(sel); fields.appendChild(memo);

        li.appendChild(main); li.appendChild(key); li.appendChild(acts); li.appendChild(fields);
        list.appendChild(li);
      });
    }
    var cnt = $('#receiptCount');
    if (cnt) cnt.textContent = state.receipt.length + '곡';
    var tot = $('#receiptTotal');
    if (tot) tot.textContent = String(state.receipt.length);
    var dateEl = $('#receiptDate');
    if (dateEl) dateEl.textContent = todayStr();
    syncAddButtons();
    renderLocker();
  }
  function renderLocker() {
    var ul = $('#lockerList');
    var empty = $('#lockerEmpty');
    var cnt = $('#lockerCount');
    var mr = $('#mrOpen');
    if (cnt) cnt.textContent = state.receipt.length + '곡';
    var qlc = $('#quickLockerCount');
    if (qlc) qlc.textContent = String(state.receipt.length);
    if (mr) mr.textContent = state.receipt.length ? '보관함 ' + state.receipt.length : '곡 찾기';
    if (!ul) return;
    while (ul.firstChild) ul.removeChild(ul.firstChild);
    if (empty) empty.hidden = state.receipt.length > 0;
    state.receipt.forEach(function (item, idx) {
      var v = verdictFor(item.refMidi, state.comfort);
      var li = document.createElement('li');
      li.className = 'locker-item';
      var myKey = (typeof item.myKey === 'number') ? '<span class="lk-key mono">MY ' + escHtml(shiftShort(item.myKey)) + '</span>' : '';
      var memo = item.memo ? '<span class="lk-memo">' + escHtml(item.memo) + '</span>' : '';
      li.innerHTML = '<span class="lk-no mono">' + pad2(idx + 1) + '</span>' +
        '<span class="lk-main"><b>' + escHtml(item.artist) + '</b> 「' + escHtml(item.song) + '」 ' + myKey + memo + '</span>' +
        '<span class="lk-now mono">' + escHtml(v.key) + '</span>';
      ul.appendChild(li);
    });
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
    showToast('보관함에서 뺐어요');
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
      showToast('이미 보관함에 담긴 곡이에요');
      return;
    }
    state.receipt.push({
      slug: slug,
      artist: card.getAttribute('data-artist'),
      song: card.getAttribute('data-song'),
      note: card.getAttribute('data-note'),
      refMidi: parseInt(card.getAttribute('data-midi'), 10),
      myKey: null,
      memo: ''
    });
    saveReceipt();
    renderReceipt();
    var toggle = $('#receiptToggle');
    if (toggle) {
      toggle.classList.remove('bump');
      void toggle.offsetWidth;
      toggle.classList.add('bump');
    }
    showToast('보관함에 담았어요 · 총 ' + state.receipt.length + '곡');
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

    var minLag = Math.floor(sampleRate / 1000);
    var maxLag = Math.floor(sampleRate / 70);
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
    if (bestVal < 0.42 * rms * rms) return 0;

    var chosen = bestLag;
    for (var l = minLag + 1; l <= bestLag; l++) {
      if (corr[l] >= 0.85 * bestVal && corr[l] >= corr[l - 1] && corr[l] >= corr[l + 1]) {
        chosen = l;
        break;
      }
    }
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
    var pos = (nearest - MIN_MIDI) / (MAX_MIDI - MIN_MIDI);
    var on = Math.max(1, Math.min(24, Math.round(pos * 24)));
    if (mic.lastMidi === nearest) mic.stableCount += 1;
    else { mic.lastMidi = nearest; mic.stableCount = 0; }
    setMeter(on, mic.stableCount >= 4);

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
    setComfort(picked, 'mic');
    addProfileEntry('mic');
    var noteName = midiToNote(picked);
    var cents2 = $('#liveCents'); if (cents2) cents2.textContent = '판정 완료 · ' + noteName;
    var noteEl = $('#liveNote'); if (noteEl) noteEl.textContent = noteName;
    var hzEl = $('#liveHz'); if (hzEl) hzEl.textContent = String(Math.round(midiToHz(picked)));
    setMicStatus('판정 완료: 내 최고 편안 음 ' + noteName + ' (' + hzLabel(picked) + '). 오늘 날짜로 프로필에 기록했어요. 슬라이더로 미세 조정할 수 있습니다.');
    showToast('내 최고 편안 음을 ' + noteName + '(으)로 설정하고 기록했어요');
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

  // ---------- 데이터 상태 안내 (로딩 스켈레톤 · 느린 응답 · 실패/오프라인 · 다시 시도) ----------
  var dataState = { req: 0, slowTimer: 0, hardTimer: 0 };
  var netDemo = ''; // ?net=error|slow|offline 상태 시뮬레이션 (테스트·검증용). 다시 시도 시 'ok'로 해제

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
  function netDemoMode() {
    if (netDemo) return netDemo === 'ok' ? '' : netDemo;
    var m = /[?&]net=(offline|error|slow)/.exec(window.location.search || '');
    return m ? m[1] : '';
  }
  function loadData() {
    if (!window.fetch || !window.JSON) return;
    var myReq = ++dataState.req;
    clearDataTimers();
    var demo = netDemoMode();
    if (demo === 'offline') {
      setDataStatus('offline', '오프라인 상태입니다. 저장된 정적 화면으로 계속 사용할 수 있어요 — 순위·키 판정·보관함은 그대로 동작하고, 온라인이 되면 자동으로 최신 주간 데이터를 다시 확인합니다.', false);
      return;
    }
    if (navigator.onLine === false) {
      setDataStatus('offline', '오프라인 상태입니다. 저장된 정적 화면으로 계속 사용할 수 있어요 — 순위·키 판정·보관함은 그대로 동작하고, 온라인이 되면 자동으로 최신 주간 데이터를 다시 확인합니다.', false);
      return;
    }
    setDataStatus('loading', '최신 주간 실측 데이터(data/banki.json)를 불러오는 중…', false);
    dataState.slowTimer = window.setTimeout(function () {
      if (myReq !== dataState.req) return;
      setDataStatus('slow', '데이터 응답이 느립니다… 잠시만 기다려 주세요. 정적 화면은 이미 사용할 수 있습니다.', false);
    }, 1500);
    if (demo === 'error') {
      window.setTimeout(function () {
        if (myReq !== dataState.req) return;
        clearDataTimers();
        setDataStatus('error', '데이터 요청에 실패했습니다. 저장된 정적 화면으로 표시 중입니다. [다시 시도]를 누르거나 새로고침해 주세요.', true);
      }, 600);
      return;
    }
    if (demo === 'slow') {
      window.setTimeout(function () {
        if (myReq !== dataState.req) return;
        clearDataTimers();
        setDataStatus('slow', '데이터 응답이 느립니다… 잠시만 기다려 주세요. 정적 화면은 이미 사용할 수 있습니다.', false);
      }, 1500);
      return;
    }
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
        state.api = json;
        setDataStatus('ok', '', false);
        drawSetlist(false);
        updatePersonalBadge();
        updateRemoteResult();
      })
      .catch(function (err) {
        if (myReq !== dataState.req) return;
        clearDataTimers();
        var reason = err && err.name === 'AbortError'
          ? '응답 시간이 9초를 넘어 요청을 멈췄습니다.'
          : (navigator.onLine === false ? '네트워크가 끊겨 있습니다.' : '데이터 요청에 실패했습니다.');
        setDataStatus('error', reason + ' 저장된 정적 화면으로 표시 중입니다. [다시 시도]를 누르거나 새로고침해 주세요.', true);
      });
  }

  // ---------- 주간 갱신 알림 배지 ----------
  function checkWeekBadge() {
    var cur = document.body.getAttribute('data-week');
    if (!cur) return;
    var seen = readStore(STORE_SEEN_WEEK, null);
    var badge = $('#weekNewBadge');
    if (seen && seen !== cur) {
      if (badge) {
        var newCount = 0;
        if (state.api && state.api.weekly && state.api.weekly.new) {
          Object.keys(state.api.weekly.new).forEach(function (k) { newCount += state.api.weekly.new[k].length; });
        }
        badge.textContent = 'NEW · 이번 주 ' + cur + ' 갱신' + (newCount ? ' · TOP 50 신규 ' + newCount + '명' : '');
        badge.hidden = false;
      }
      showToast('이번 주 GenRank ' + cur + ' 데이터로 갱신됐어요');
    }
    writeStore(STORE_SEEN_WEEK, cur);
  }

  // ---------- 이벤트 연결 ----------
  function bindEvents() {
    document.addEventListener('click', function (ev) {
      var t = ev.target;
      var preset = t.closest ? t.closest('[data-comfort-midi]') : null;
      if (preset) {
        setComfort(parseInt(preset.getAttribute('data-comfort-midi'), 10), 'manual');
        return;
      }
      var stop = t.closest ? t.closest('.key-stop') : null;
      if (stop) {
        setShift(parseInt(stop.getAttribute('data-shift'), 10));
        return;
      }
      if (t.closest && t.closest('#keyDownBtn')) { setShift(state.shift - 1); return; }
      if (t.closest && t.closest('#keyUpBtn')) { setShift(state.shift + 1); return; }
      if (t.closest && t.closest('#mrDown')) { setShift(state.shift - 1); return; }
      if (t.closest && t.closest('#mrUp')) { setShift(state.shift + 1); return; }
      if (t.closest && t.closest('#mrOpen')) {
        if (state.receipt.length) { openReceipt(true); return; }
        var res = $('#results');
        if (res && res.scrollIntoView) res.scrollIntoView({ behavior: 'smooth', block: 'start' });
        return;
      }
      if (t.closest && t.closest('#quickResultsBtn')) {
        if (ev.preventDefault) ev.preventDefault();
        state.genre = 'all'; state.filter = 'fit'; state.query = '';
        $all('[data-genre-tab]').forEach(function (b) {
          b.setAttribute('aria-pressed', b.getAttribute('data-genre-tab') === 'all' ? 'true' : 'false');
        });
        $all('[data-verdict-filter]').forEach(function (b) {
          b.setAttribute('aria-pressed', b.getAttribute('data-verdict-filter') === 'fit' ? 'true' : 'false');
        });
        var searchElQ = $('#songSearch');
        if (searchElQ) searchElQ.value = '';
        applyFilterSort();
        var resQ = $('#results');
        if (resQ && resQ.scrollIntoView) resQ.scrollIntoView({ behavior: 'smooth', block: 'start' });
        return;
      }
      if (t.closest && t.closest('#quickLockerBtn')) {
        if (state.receipt.length) {
          if (ev.preventDefault) ev.preventDefault();
          openReceipt(true);
        }
        return;
      }
      if (t.closest && t.closest('#profileSaveBtn')) {
        var added = addProfileEntry('manual');
        showToast(added ? '오늘 음역 ' + midiToNote(state.comfort) + '(으)로 기록했어요' : '오늘 이미 같은 음역으로 기록돼 있어요');
        return;
      }
      if (t.closest && t.closest('#lockerOpenBtn')) {
        openReceipt(true);
        return;
      }
      if (t.closest && t.closest('#setDrawBtn')) {
        drawSetlist(true);
        showToast('오늘 밤 3곡 세트를 새로 뽑았어요');
        return;
      }
      if (t.closest && t.closest('#setCopyBtn')) {
        var lineTxt = setlistLineText();
        if (!lineTxt) { showToast('아직 세트가 없어요'); return; }
        copyText(lineTxt, function (ok) { showToast(ok ? '3곡 세트를 카톡용 한 줄로 복사했어요' : '복사에 실패했어요'); });
        return;
      }
      if (t.closest && t.closest('#setShareBtn')) {
        var lineTxt2 = setlistLineText();
        if (!lineTxt2) { showToast('아직 세트가 없어요'); return; }
        shareOrCopy('반키 낮춰 · 오늘 밤 3곡 세트', lineTxt2, '3곡 세트를 공유했어요');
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
      if (t.closest && t.closest('#dataRetry')) { netDemo = 'ok'; loadData(); return; }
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
      if (t.closest && t.closest('#micBtn')) { toggleMic(); return; }
      if (t.closest && t.closest('#receiptToggle')) {
        var panel = $('#receiptPanel');
        openReceipt(panel ? panel.hidden : false);
        return;
      }
      if (t.closest && t.closest('#receiptClose')) { openReceipt(false); return; }
      if (t.closest && t.closest('#receiptCopy')) {
        if (!state.receipt.length) { showToast('보관함이 비어 있어요. [보관함 담기]로 곡을 먼저 담아 주세요.'); return; }
        copyText(kakaoLineText(), function (ok) {
          showToast(ok ? '보관함을 카톡용 한 줄로 복사했어요' : '복사에 실패했어요');
        });
        return;
      }
      if (t.closest && t.closest('#receiptShare')) {
        if (!state.receipt.length) { showToast('보관함이 비어 있어요. [보관함 담기]로 곡을 먼저 담아 주세요.'); return; }
        shareOrCopy('반키 낮춰 · 내 단골 애창곡 보관함', receiptAsText(), '보관함을 공유했어요');
        return;
      }
      if (t.closest && t.closest('#receiptClear')) {
        var btn = t.closest('#receiptClear');
        if (!state.receipt.length) { showToast('보관함이 이미 비어 있어요'); return; }
        if (btn.getAttribute('data-armed') === '1') {
          state.receipt = [];
          saveReceipt();
          renderReceipt();
          btn.setAttribute('data-armed', '0');
          btn.textContent = '비우기';
          showToast('보관함을 비웠어요');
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
    document.addEventListener('keydown', function (ev) {
      if (ev.key === 'Escape') {
        var panel = $('#receiptPanel');
        if (panel && !panel.hidden) openReceipt(false);
      }
    });
    window.addEventListener('offline', function () {
      setDataStatus('offline', '오프라인 상태입니다. 저장된 정적 화면으로 계속 사용할 수 있어요.', false);
    });
    window.addEventListener('online', function () {
      loadData();
    });
  }

  function init() {
    bindEvents();
    updateShiftUI();
    updateComfortUI();
    drawSetlist(false);
    checkWeekBadge();
    loadData();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
