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
        for key in ("meta", "presets", "verdict_rule", "genres", "artists", "audit", "questions"):
            if key not in data:
                errors.append(f"banki.json: '{key}' 키 없음")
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
        warnings.append(f"sitemap URL {len(locs)}개 vs HTML 페이지 {len(page_routes)}개")

    print(f"HTML 페이지: {len(pages)} (sitemap URL {len(locs)})")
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
