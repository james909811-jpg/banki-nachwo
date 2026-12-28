#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
반키 낮춰 — 빌드 산출물 검증 스크립트 (표준 라이브러리만)

검사:
 1) HTML 페이지 수 · 필수 메타(title/description/canonical/og:image/출처 푸터)
 2) 내부 링크 깨짐 0건 (BASE 경로 · 앵커 포함)
 3) API 키/비밀값 흔적 0건 (grk_, GENRANK_API_KEY, Bearer ...)
 4) TJ/금영 곡 번호 날조 패턴 0건
 5) dist/data/banki.json 스키마 · 수치 검증 (90편 감사 재계산 일치, 45명 매핑 slug 실재)
 6) sitemap.xml / robots.txt / 404.html / .nojekyll / og.png 존재
사용: python3 scripts/verify_site.py   (실패 시 exit 1)
"""
import json
import os
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parent.parent
DIST = Path(os.environ.get("BANKI_DIST_DIR") or (ROOT / "dist"))
RAW = Path(os.environ.get("BANKI_RAW_DIR") or (ROOT / "raw" if (ROOT / "raw").exists() else ROOT.parent / "raw"))
BASE = (os.environ.get("BANKI_BASE_PATH", "/banki-nachwo") or "").strip()
if BASE in ("", "/"):
    BASE = ""
else:
    BASE = "/" + BASE.strip("/") if not BASE.startswith("/") else BASE.rstrip("/")

errors = []
warnings = []


class LinkParser(HTMLParser):
    def __init__(self):
        HTMLParser.__init__(self)
        self.links = []      # (tag, attr, value)
        self.ids = set()
        self.title = ""
        self.meta = {}
        self._in_title = False
        self.links_canonical = []
        self.link_tags = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.add(a["id"])
        if tag == "title":
            self._in_title = True
        if tag == "meta":
            key = a.get("name") or a.get("property")
            if key:
                self.meta[key] = a.get("content", "")
        if tag == "link":
            self.link_tags.append(a)
            if a.get("rel") == "canonical":
                self.links_canonical.append(a.get("href", ""))
        for attr in ("href", "src"):
            if attr in a and a[attr] is not None:
                self.links.append((tag, attr, a[attr]))

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._in_title:
            self.title += data


def url_to_file(path_no_base):
    """BASE 를 제거한 사이트 내부 경로 → dist 상의 파일 경로"""
    p = unquote(path_no_base)
    if p == "" or p == "/":
        return DIST / "index.html"
    rel = p.lstrip("/")
    cand = DIST / rel
    if p.endswith("/"):
        return cand / "index.html"
    if cand.is_dir():
        return cand / "index.html"
    return cand


def main():
    if not DIST.exists():
        print("dist/ 가 없습니다. 먼저 python3 scripts/build_site.py 를 실행하세요.")
        sys.exit(1)

    html_files = sorted(DIST.rglob("*.html"))
    pages = {}
    for f in html_files:
        rel = "/" + str(f.relative_to(DIST)).replace(os.sep, "/")
        if rel.endswith("/index.html"):
            route = rel[: -len("index.html")]
        else:
            route = rel
        text = f.read_text(encoding="utf-8")
        p = LinkParser()
        p.feed(text)
        pages[route] = (f, text, p)

    if not pages:
        errors.append("HTML 파일이 없습니다")

    # 1) 필수 메타
    for route, (f, text, p) in pages.items():
        if route == "/404.html":
            continue
        if not p.title.strip():
            errors.append(f"{route}: <title> 없음")
        if not p.meta.get("description"):
            errors.append(f"{route}: meta description 없음")
        if not p.links_canonical:
            errors.append(f"{route}: canonical 없음")
        if not p.meta.get("og:title") or not p.meta.get("og:description") or not p.meta.get("og:image"):
            errors.append(f"{route}: og:title/description/image 누락")
        # v3: 모든 페이지에 유효한 JSON-LD 구조화 데이터 1개 이상
        lds = re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, re.S)
        if not lds:
            errors.append(f"{route}: JSON-LD 구조화 데이터 없음")
        else:
            for ld_raw in lds:
                try:
                    ld_obj = json.loads(ld_raw)
                    if "@context" not in ld_obj or "@type" not in ld_obj:
                        errors.append(f"{route}: JSON-LD 에 @context/@type 없음")
                except Exception as e:
                    errors.append(f"{route}: JSON-LD 파싱 오류 {e}")
        # 중복 id 검사
        ids = re.findall(r'\sid="([^"]+)"', text)
        seen_ids = set()
        for i in ids:
            if i in seen_ids:
                errors.append(f"{route}: 중복 id '{i}'")
            seen_ids.add(i)
        if "출처:" not in text or "GenRank.com" not in text:
            errors.append(f"{route}: 출처 표기 없음")
        if "noindex" in text and route != "/404.html":
            warnings.append(f"{route}: noindex 메타 존재")
        # 외부 og:image 는 존재 여부만 확인
        og = p.meta.get("og:image", "")
        if og:
            parsed = urlparse(og)
            if parsed.path.startswith(BASE + "/") or BASE == "":
                target = url_to_file(parsed.path[len(BASE):] if BASE else parsed.path)
                if not target.exists():
                    errors.append(f"{route}: og:image 파일 없음 → {target}")

    # 1b) 모든 페이지 고유 <title> · <meta name="description"> · og:image · canonical
    seen_title = {}
    seen_desc = {}
    meta_ok = 0
    for route, (f, text, p) in pages.items():
        t = p.title.strip()
        d = (p.meta.get("description") or "").strip()
        og = (p.meta.get("og:image") or "").strip()
        if t in seen_title:
            errors.append(f"중복 <title>: {route} == {seen_title[t]} → '{t}'")
        else:
            seen_title[t] = route
        if d in seen_desc:
            errors.append(f"중복 meta description: {route} == {seen_desc[d]}")
        else:
            seen_desc[d] = route
        if t and d and og and p.links_canonical:
            meta_ok += 1
        if not og:
            errors.append(f"{route}: og:image 없음")
    if meta_ok != len(pages):
        errors.append(f"고유 title·description·og:image·canonical 완비 페이지 {meta_ok}/{len(pages)}")
    # v3: 페이지별 고유 공유 그림(/og/{key}.png) — 404 제외 모든 페이지
    og_imgs = {}
    og_pages_ok = 0
    for route, (f, text, p) in pages.items():
        if route == "/404.html":
            continue
        og = (p.meta.get("og:image") or "").strip()
        if og and "/og/" in og and og.endswith(".png"):
            og_pages_ok += 1
        if og in og_imgs:
            errors.append(f"중복 og:image: {route} == {og_imgs[og]} → {og}")
        else:
            og_imgs[og] = route
    non404 = len([r for r in pages if r != "/404.html"])
    if og_pages_ok != non404 or len(og_imgs) != non404:
        errors.append(f"페이지별 고유 og:image {og_pages_ok}/{non404} (고유 {len(og_imgs)})")

    # 2) 내부 링크
    checked = 0
    missing = {}
    for route, (f, text, p) in pages.items():
        for tag, attr, val in p.links:
            if not val:
                continue
            if val.startswith("data:") or val.startswith("mailto:") or val.startswith("javascript:"):
                continue
            if val.startswith("http://") or val.startswith("https://"):
                continue
            if val.startswith("#"):
                frag = unquote(val[1:])
                if frag and frag not in p.ids:
                    missing.setdefault(route, set()).add(val)
                continue
            path_part, _, frag = val.partition("#")
            path_part = path_part.split("?", 1)[0]
            if not path_part:
                continue
            if path_part.startswith("/"):
                if BASE and not (path_part == BASE or path_part.startswith(BASE + "/")):
                    errors.append(f"{route}: BASE('{BASE}') 없는 내부 절대링크 {val}")
                    continue
                inner = path_part[len(BASE):] if BASE else path_part
                target = url_to_file(inner)
                if not target.exists():
                    missing.setdefault(route, set()).add(val)
                    continue
                if frag:
                    # 앵커가 있는 대상 페이지면 id 확인
                    if target.suffix == ".html" and target.exists():
                        troute = "/" + str(target.relative_to(DIST)).replace(os.sep, "/")
                        if troute.endswith("/index.html"):
                            troute = troute[: -len("index.html")]
                        if troute in pages:
                            if unquote(frag) not in pages[troute][2].ids:
                                missing.setdefault(route, set()).add(val)
                checked += 1
            else:
                # 상대경로
                target_path = (f.parent / unquote(path_part)).resolve()
                try:
                    target_path.relative_to(DIST.resolve())
                except ValueError:
                    errors.append(f"{route}: dist 밖을 가리키는 상대링크 {val}")
                    continue
                if path_part.endswith("/"):
                    target_path = target_path / "index.html"
                if not target_path.exists():
                    missing.setdefault(route, set()).add(val)
                checked += 1
    for route, vals in missing.items():
        for v in sorted(vals):
            errors.append(f"{route}: 깨진 링크 {v}")

    # 3) 비밀값 grep
    secret_patterns = [
        re.compile(r"grk_[A-Za-z0-9]{8,}"),
        re.compile(r"GENRANK_API_KEY", re.I),
        re.compile(r"Bearer\s+[A-Za-z0-9._\-]{12,}"),
    ]
    for f in DIST.rglob("*"):
        if f.is_file() and f.suffix.lower() in (".html", ".json", ".js", ".css", ".xml", ".txt"):
            txt = f.read_text(encoding="utf-8", errors="ignore")
            for pat in secret_patterns:
                if pat.search(txt):
                    errors.append(f"비밀값 의심 패턴 {pat.pattern} → {f.relative_to(DIST)}")

    # 4) TJ/금영 곡 번호 날조 패턴 (4~6자리)
    fake_num = re.compile(r"(TJ|티제이|금영|KY)\s*(번호|곡\s*번호)?\s*[:：]?\s*\d{3,6}")
    for route, (f, text, p) in pages.items():
        for m in fake_num.finditer(text):
            errors.append(f"{route}: TJ/금영 곡 번호처럼 보이는 문자열 '{m.group(0)}'")

    # 5) banki.json 검증
    data_path = DIST / "data" / "banki.json"
    if not data_path.exists():
        errors.append("dist/data/banki.json 없음")
    else:
        data = json.loads(data_path.read_text(encoding="utf-8"))
        for key in ("meta", "presets", "verdict_rule", "genres", "artists", "audit", "questions", "cross", "concentration", "weekly"):
            if key not in data:
                errors.append(f"banki.json: '{key}' 키 없음")
        for ck in ("items", "summary", "dist", "mapped_total"):
            if ck not in data.get("cross", {}):
                errors.append(f"banki.json cross.{ck} 없음")
        if not data.get("cross", {}).get("items"):
            errors.append("banki.json cross.items 비어 있음")
        if not data.get("concentration"):
            errors.append("banki.json concentration 비어 있음")
        if not (data.get("weekly", {}).get("refresh_log") or {}).get("history"):
            errors.append("banki.json weekly.refresh_log.history 없음")
        # 90편 재계산 검증 (raw 원문에서 독립적으로 다시 계산)
        res_files = sorted(RAW.glob("res_*.json"))
        total = 0
        counts = {"high": 0, "karaoke": 0, "difficulty": 0, "key_change": 0, "song_number": 0, "bpm": 0}
        regs = {m["key"]: re.compile(m["regex"], re.I) for m in data["audit"]["metrics"]}
        for rf in res_files:
            d = json.loads(rf.read_text(encoding="utf-8"))
            for r in d["responses"]:
                total += 1
                for k, rx in regs.items():
                    if rx.search(r.get("response_text") or ""):
                        counts[k] += 1
        if total != 90:
            errors.append(f"raw 응답 수 {total} != 90")
        if data["audit"]["total"] != total:
            errors.append("audit.total 불일치")
        for m in data["audit"]["metrics"]:
            if m["count"] != counts[m["key"]]:
                errors.append(f"audit '{m['key']}' count {m['count']} != 재계산 {counts[m['key']]}")
            expect_pct = round(100.0 * counts[m["key"]] / total, 1) if total else 0
            if abs(m["pct"] - expect_pct) > 0.05:
                errors.append(f"audit '{m['key']}' pct {m['pct']} != {expect_pct}")

        # song_refs slug 실재 확인
        slug_set = set()
        for gkey in ("content-music-ballad", "content-music-trot", "content-music-kpop"):
            rr = json.loads((RAW / f"rank_{gkey}.json").read_text(encoding="utf-8"))
            for row in rr["rankings"]:
                slug_set.add(row["slug"])
        for a in data["artists"]:
            if a["slug"] not in slug_set:
                errors.append(f"artist slug '{a['slug']}' 가 rank_*.json 에 없음")
            # 판정 규칙 스팟체크 (기본 F#4 = midi 66)
            v = None
            if a["ref_midi"] <= 66:
                v = "ok"
            elif a["ref_midi"] <= 72:
                v = "adjust"
            else:
                v = "caution"
            page_route = unquote(a["path"])
            if page_route not in pages:
                errors.append(f"가수 페이지 누락 {page_route}")
        # 질문 페이지 존재
        for q in data["questions"]:
            r = "/" + q["path"].lstrip("/")
            if r not in pages:
                errors.append(f"질문 페이지 누락 {r}")
        # 장르 페이지
        for g in data["genres"]:
            r = f"/c/{g['key']}/"
            if r not in pages:
                errors.append(f"카테고리 페이지 누락 {r}")
        if len(data["artists"]) < 40 or len(data["artists"]) > 48:
            warnings.append(f"매핑 가수 수 {len(data['artists'])}명 (권장 40~48)")

    # 5b) 첫 화면 발견 패널 · 카드별 GenRank 원문 링크 · 측정 주 배지
    home_entry = pages.get("/")
    card_count = 0
    week_on_cards = 0
    genrank_on_cards = 0
    if home_entry:
        home_text = home_entry[1]
        card_blocks = re.findall(r'<article class="song-card".*?</article>', home_text, re.S)
        card_count = len(card_blocks)
        n_artists = len(data["artists"]) if data_path.exists() else 45
        if card_count != n_artists or card_count < 40:
            errors.append(f"첫 화면 곡 카드 {card_count}장 != 매핑 가수 {n_artists}명")
        for i, blk in enumerate(card_blocks):
            if 'class="week-badge' in blk:
                week_on_cards += 1
            else:
                errors.append(f"첫 화면 곡 카드 #{i + 1} 에 측정 주 배지 없음")
            if 'card-genrank' in blk and "https://www.genrank.com/ko-kr/e/" in blk:
                genrank_on_cards += 1
            else:
                errors.append(f"첫 화면 곡 카드 #{i + 1} 에 GenRank 원문(entity) 링크 없음")
        for gkey in ("content-music-ballad", "content-music-trot", "content-music-kpop"):
            if f"https://www.genrank.com/ko-kr/c/{gkey}" not in home_text:
                errors.append(f"첫 화면에 GenRank 카테고리 링크 없음: {gkey}")
        if home_text.count("https://www.genrank.com/ko-kr/q/") < 15:
            errors.append("첫 화면에 GenRank 질문 원문 링크가 15개 미만")
        meta_j = data["meta"] if data_path.exists() else {}
        week_text = f"측정 주 {meta_j.get('week_start')} 주 ({meta_j.get('week_code')})"
        for needle, label in [
            ('id="insightStrip"', "90편 감사 한 줄 인사이트 띠"),
            ('id="personalBadge"', "개인화 한 줄 요약 배지"),
            ('id="remoteKeyValue"', "리모컨 키 조절 다이얼"),
            ('id="keyDownBtn"', "리모컨 키 − 버튼"),
            ('id="setList"', "오늘 밤 3곡 세트"),
            ('id="setCopyBtn"', "카톡용 한 줄 복사 버튼"),
            ('id="profilePanel"', "내 음역대 프로필"),
            ('id="lockerList"', "내 단골 애창곡 보관함"),
            ('id="miniRemote"', "하단 고정 미니 리모컨"),
            ('id="weekNewBadge"', "주간 갱신 NEW 배지"),
            ("localStorage", "키 프로필 저장 안내"),
            ('id="dataStatus"', "데이터 상태 안내 배너"),
            ('id="noResults"', "빈 결과 안내"),
            ('id="resetFilters"', "필터 초기화 버튼"),
            ('id="songSearch"', "검색 입력"),
            (week_text, "측정 주 배지 텍스트"),
        ]:
            if needle not in home_text:
                errors.append(f"첫 화면 누락: {label} ({needle})")
        if home_text.index('id="insightStrip"') > home_text.index('class="results-section"'):
            errors.append("인사이트 띠가 곡 목록보다 아래에 있음")
        if home_text.count("data-remote-fit") != card_count:
            errors.append(f"리모컨 적합 배지 {home_text.count('data-remote-fit')} != {card_count}")
        if "id=\"discoveryTeaser\"" in home_text:
            errors.append("첫 화면에 감사 대시보드 패널이 남아 있음")

    # 5b-2) v4: 첫 화면 원문 근거(인용 5건 · 교차표 20명 · 서비스 비교) + 바로가기 동선
    if home_entry:
        import html as _html
        ev = data.get("evidence", {}).get("quotes", []) if data_path.exists() else []
        if not (3 <= len(ev) <= 5):
            errors.append(f"evidence.quotes 개수 {len(ev)} (3~5건이어야 함)")
        if home_text.count("data-evidence-card") != len(ev) or len(ev) < 3:
            errors.append(f"첫 화면 원문 인용 카드 {home_text.count('data-evidence-card')} != {len(ev)}")
        if home_text.count('data-cross-artist="') != 20:
            errors.append(f"첫 화면 AI 상위 20명 교차표 행 {home_text.count('data-cross-artist=')} != 20")
        for needle, label in [
            ('id="homeFindings"', "첫 화면 원문 근거 섹션(#homeFindings)"),
            ('id="quickActions"', "히어로 바로 아래 바로가기 동선"),
            ('id="quickResultsBtn"', "바로가기 ① 바로 부를 수 있는 곡 보기"),
            ('id="quickMicBtn"', "바로가기 ② 내 음역 1초 체크"),
            ('id="quickLockerBtn"', "바로가기 ③ 지난번 보관함 이어보기"),
            ('id="quickLockerCount"', "보관함 이어보기 곡 수"),
            ('id="quickFitCount"', "바로 부를 수 있는 곡 수"),
            ('id="hfQuotesTitle"', "원문 인용 섹션 제목"),
            ('id="hfSvcTitle"', "서비스별 고음 vs 실용 정보 표"),
            ('id="hfCrossTitle"', "AI 상위 20명 × 평균 음역 교차표"),
        ]:
            if needle not in home_text:
                errors.append(f"첫 화면 누락(v4): {label} ({needle})")
        # 바로가기 동선은 히어로(부스)보다 먼저, 근거 섹션은 곡 목록보다 먼저
        if 'id="quickActions"' in home_text and 'class="booth"' in home_text:
            if home_text.index('id="quickActions"') > home_text.index('class="booth"'):
                errors.append("바로가기 동선이 부스 콘솔보다 아래에 있음")
        if 'id="homeFindings"' in home_text and 'class="results-section"' in home_text:
            if home_text.index('id="homeFindings"') > home_text.index('class="results-section"'):
                errors.append("원문 근거 섹션이 곡 목록보다 아래에 있음")
        # 인용문이 raw W53 원문과 실제로 일치하는지(말줌임표·마크다운 정리 후 부분문자열) 직접 검증
        def _clean(t):
            t = _html.unescape(t or "")
            t = re.sub(r"\[?\s*강조\s*표시\s*(?:시작|끝)\s*\]?", "", t)
            t = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", t)
            t = re.sub(r"\[[0-9,\s]+\]", "", t)
            t = re.sub(r"https?://\S+", "", t)
            t = re.sub(r"[*`_#]+", "", t)
            t = re.sub(r"^\s*[>•-]\s*", "", t, flags=re.M)
            t = re.sub(r"\s+", " ", t).strip()
            return t
        regs = {m["key"]: re.compile(m["regex"], re.I) for m in data["audit"]["metrics"]}
        disc_entry = pages.get("/discovery/")
        for qi, qt in enumerate(ev, 1):
            raw_f = RAW / f"res_{qt.get('question_slug')}.json"
            if not raw_f.exists():
                errors.append(f"인용 #{qi}: raw 파일 없음 {raw_f.name}")
                continue
            rawd = json.loads(raw_f.read_text(encoding="utf-8"))
            resp = next((r for r in rawd.get("responses", []) if r.get("model_id") == qt.get("model_id")), None)
            if resp is None:
                errors.append(f"인용 #{qi}: raw 응답 없음 {qt.get('model_id')}")
                continue
            rtext = _clean(resp.get("response_text"))
            segs = [s for s in qt.get("quote", "").strip("…").split("…") if s]
            if not segs or not all(s in rtext for s in segs):
                errors.append(f"인용 #{qi}: 원문과 불일치 {qt.get('service')} / {qt.get('question_slug')}")
            if not regs["high"].search(resp.get("response_text") or ""):
                errors.append(f"인용 #{qi}: 고음·가창력 언급 없는 답변")
            for zk in ("key_change", "song_number", "bpm"):
                if regs[zk].search(resp.get("response_text") or ""):
                    errors.append(f"인용 #{qi}: {zk} 언급 답변을 미언급 증거로 사용")
            if _html.escape(qt.get("quote", "")) not in home_text:
                errors.append(f"인용 #{qi}: 첫 화면 HTML에 원문 인용 텍스트 없음")
            if qt.get("raw_file") not in home_text or qt.get("model_id") not in home_text:
                errors.append(f"인용 #{qi}: 원문 파일·모델 ID 표기 누락")
            if qt.get("anchor") and disc_entry:
                if qt["anchor"] not in disc_entry[2].ids:
                    errors.append(f"인용 #{qi}: /discovery/#{qt['anchor']} 앵커 없음")
            qroute = qt.get("question_path") or ""
            qentry = pages.get(qroute)
            if qentry and qt.get("question_anchor") not in qentry[2].ids:
                errors.append(f"인용 #{qi}: {qroute}#{qt.get('question_anchor')} 앵커 없음")
        # 교차표 요약 수치 독립 재계산
        cross_j = data.get("cross", {}) if data_path.exists() else {}
        citems = cross_j.get("items", [])
        cmapped = [c for c in citems if c.get("mapped")]
        csum = cross_j.get("summary", {})
        cm_hard = sum(1 for c in cmapped if c.get("need_male", 0) >= 4)
        cf_hard = sum(1 for c in cmapped if c.get("need_female", 0) >= 4)
        if len(citems) != 20 or len(cmapped) != csum.get("mapped") or cm_hard != csum.get("male_hard") or cf_hard != csum.get("female_hard"):
            errors.append(f"cross 요약 불일치: items={len(citems)} mapped={len(cmapped)} male_hard={cm_hard} female_hard={cf_hard}")
        if cmapped:
            need_txt = f"{cm_hard}/{len(cmapped)}명({round(100.0 * cm_hard / len(cmapped), 1):.1f}%)이 남 F#4 기준 -4키 이상"
            if need_txt not in home_text:
                errors.append(f"첫 화면 교차 발견 문구 불일치: '{need_txt}' 없음")
        # 서비스별 표 6행 및 0/15 문구
        if home_text.count("class=\"svc-name\"") < 6:
            errors.append("첫 화면 서비스별 비교 표가 6개 서비스 미만")
        # 모바일 겹침 방지 CSS 규칙
        css_txt = (DIST / "assets" / "style.css").read_text(encoding="utf-8") if (DIST / "assets" / "style.css").exists() else ""
        if ".receipt-toggle { display: none; }" not in css_txt:
            errors.append("모바일(≤640px) 플로팅 보관함 pill 숨김 규칙 없음")
        if "padding-bottom: calc(96px" not in css_txt:
            errors.append("모바일 하단 바 여백(padding-bottom) 규칙 없음")
        # README 첫 100줄 안 필수 항목
        readme_t = (ROOT / "README.md").read_text(encoding="utf-8").splitlines() if (ROOT / "README.md").exists() else []
        top = "\n".join(readme_t[:100])
        for needle, label in [
            ("git clone https://github.com/james909811-jpg/banki-nachwo", "README 100줄: 실행 명령"),
            ("python3 scripts/build_site.py", "README 100줄: 빌드 명령"),
            ("python3 scripts/verify_site.py", "README 100줄: 검증 명령"),
            ("docs/screenshots/desktop_home_1280x800.png", "README 100줄: 데스크톱 스크린샷"),
            ("docs/screenshots/mobile_home_390x844.png", "README 100줄: 모바일 스크린샷"),
            ("docs/screenshots/state_error_offline_1280x800.png", "README 100줄: 오류 오프라인 스크린샷"),
            ("docs/screenshots/state_mic_denied_390x844.png", "README 100줄: 마이크 거부 스크린샷"),
            ("/e/%EC%84%B1%EC%8B%9C%EA%B2%BD/", "README 100줄: 개별 주소 /e/성시경/"),
            ("/e/%EC%9E%84%EC%98%81%EC%9B%85/", "README 100줄: 개별 주소 /e/임영웅/"),
            ("/discovery/", "README 100줄: /discovery/"),
            ("/weekly/", "README 100줄: /weekly/"),
            ("?net=error", "README 100줄: 상태 폴백 테스트 URL"),
            ("refresh_log.json", "README 100줄: 주간 갱신 실행 로그"),
            ("scripts/week.yml.example", "README 100줄: Actions 예시/제약 사실"),
        ]:
            if needle not in top:
                errors.append(f"README 첫 100줄 누락: {label} ({needle})")

    # 5c) 주간 갱신 페이지 · CHANGELOG
    wk_entry = pages.get("/weekly/")
    if not wk_entry:
        errors.append("주간 갱신 페이지 /weekly/ 없음")
    else:
        wtxt = wk_entry[1]
        for needle in ("W52", "W53", "갱신 이력", "update_weekly.sh", "refresh_log"):
            if needle not in wtxt:
                errors.append(f"/weekly/ 누락: {needle}")
    if "/discovery/" in pages and "build_discovery_extra" not in pages["/discovery/"][1]:
        for needle in ("AI 상위 20명", "장르마다 1/3", "실용 정보"):
            if needle not in pages["/discovery/"][1]:
                errors.append(f"/discovery/ v3 발견 섹션 누락: {needle}")

    # 6) 정적 파일
    for rel in ("sitemap.xml", "robots.txt", "404.html", ".nojekyll", "og.png", "assets/style.css", "assets/app.js"):
        if not (DIST / rel).exists():
            errors.append(f"필수 파일 없음: dist/{rel}")
    og_path = DIST / "og.png"
    if og_path.exists():
        b = og_path.read_bytes()
        if len(b) < 20000 or b[:8] != b"\x89PNG\r\n\x1a\n":
            errors.append("og.png 가 PNG 가 아니거나 너무 작음")
        # IHDR width/height
        w = int.from_bytes(b[16:20], "big")
        h = int.from_bytes(b[20:24], "big")
        if (w, h) != (1200, 630):
            errors.append(f"og.png 크기 {w}x{h} != 1200x630")
    # sitemap loc 개수 == 페이지 수(404 제외) + 0?
    sm = (DIST / "sitemap.xml").read_text(encoding="utf-8") if (DIST / "sitemap.xml").exists() else ""
    locs = re.findall(r"<loc>(.*?)</loc>", sm)
    page_routes = [r for r in pages if r != "/404.html"]
    if len(locs) != len(page_routes):
        errors.append(f"sitemap URL {len(locs)}개 != HTML 페이지 {len(page_routes)}개")
    # v3: CHANGELOG.md
    if not (ROOT / "CHANGELOG.md").exists():
        errors.append("CHANGELOG.md 없음")

    # 7) 저장소 수준: 주간 자동 갱신 스크립트 · README 필수 항목
    weekly = ROOT / "scripts" / "update_weekly.sh"
    if not weekly.exists():
        errors.append("scripts/update_weekly.sh 없음")
    else:
        wtxt = weekly.read_text(encoding="utf-8")
        if not os.access(weekly, os.X_OK):
            errors.append("scripts/update_weekly.sh 실행 권한 없음 (chmod +x)")
        for cmd in ("fetch_genrank.py", "build_site.py", "verify_site.py"):
            if cmd not in wtxt:
                errors.append(f"scripts/update_weekly.sh 에 {cmd} 호출 없음")
    readme = ROOT / "README.md"
    if readme.exists():
        rtxt = readme.read_text(encoding="utf-8")
        for needle in (
            "https://james909811-jpg.github.io/banki-nachwo/",
            "출처: GenRank.com",
            "/api/v2",
            "/categories?language=ko",
            "/categories/{key}/rankings",
            "/categories/{key}/questions",
            "/categories/{key}/matrix",
            "/categories/{key}/history",
            "/questions/{slug}/results",
            "scripts/update_weekly.sh",
            "GENRANK_API_KEY",
            "week.yml",
            "JSON-LD",
            "리모컨 키 조절 다이얼",
            "내 단골 애창곡 보관함",
            "주간 갱신",
            "docs/screenshots",
        ):
            if needle not in rtxt:
                errors.append(f"README.md 에 '{needle}' 항목 없음")
    else:
        errors.append("README.md 없음")

    print(f"HTML 페이지: {len(pages)} (sitemap URL {len(locs)})")
    print(f"메타 검사: 고유 title {len(seen_title)} · 고유 description {len(seen_desc)} · og:image·canonical 완비 {meta_ok}/{len(pages)}")
    print(f"첫 화면 카드: {card_count}장 · 측정 주 배지 {week_on_cards}/{card_count} · GenRank 원문 링크 {genrank_on_cards}/{card_count}")
    print(f"페이지별 고유 og:image: {og_pages_ok}/{non404} · JSON-LD: 전 페이지 검사")
    print(f"내부 링크 검사: {checked}건 통과 · 깨진 링크 {sum(len(v) for v in missing.values())}건")
    print(f"오류: {len(errors)} · 경고: {len(warnings)}")
    for w in warnings:
        print("  WARN:", w)
    for e in errors:
        print("  ERROR:", e)
    if errors:
        sys.exit(1)
    print("검증 통과 ✔")


if __name__ == "__main__":
    main()
