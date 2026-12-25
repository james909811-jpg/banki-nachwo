#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
반키 낮춰 — GenRank API v2 실측 데이터 갱신 스크립트 (표준 라이브러리만)

- 환경변수 GENRANK_API_KEY 만 읽습니다. 키는 절대 출력·저장하지 않습니다.
- 10 requests/minute 제한을 지키기 위해 요청 사이에 기본 6.1초 간격을 둡니다.
- 실패하면 기존 raw/ 캐시를 그대로 유지하고, 응답의 error code 를 출력한 뒤 exit 1.
- 성공한 파일만 임시파일 → 원자적 교체로 갱신합니다.

사용:
    GENRANK_API_KEY=... python3 scripts/fetch_genrank.py
    python3 scripts/fetch_genrank.py --spacing 6.1 --raw-dir raw

갱신 대상 (사이트가 읽는 파일 이름과 동일):
    categories_music.json                         GET /categories?language=ko&limit=1000
    q_content-music-{ballad,trot,kpop}.json       GET /categories/{key}/questions?language=ko&limit=200
    rank_content-music-{...}.json                 GET /categories/{key}/rankings?language=ko&limit=50
    hist_{ballad,trot,kpop}.json                  GET /categories/{key}/history?language=ko&weeks=8&top=14
    mat_{ballad,trot,kpop}.json                   GET /categories/{key}/matrix?language=ko&limit=25
    res_{question_slug}.json                      GET /questions/{slug}/results?language=ko
"""
import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API_BASE = "https://www.genrank.com/api/v2"
LANGUAGE = "ko"
GENRES = [
    ("content-music-ballad", "ballad"),
    ("content-music-trot", "trot"),
    ("content-music-kpop", "kpop"),
]
# 결과(res_*.json)를 갱신할 질문 15개 — raw/res_*.json 파일명에서 자동 발견 + 기본 목록
DEFAULT_RESULT_SLUGS = [
    "music-ballad-best-general",
    "music-ballad-best-general-2",
    "music-ballad-best-general-3",
    "music-ballad-best-general-4",
    "music-ballad-best-general-5",
    "music-trot-best-general",
    "music-trot-best-general-2",
    "music-trot-best-general-3",
    "music-trot-best-general-4",
    "music-trot-best-general-5",
    "music-kpop-best-general",
    "music-kpop-best-general-2",
    "music-kpop-best-general-4",
    "music-kpop-best-general-5",
    "popular-k-pop-artists-ko",
]


class FetchError(Exception):
    def __init__(self, message, code=""):
        Exception.__init__(self, message)
        self.code = code


def http_json(url, api_key, timeout=40):
    req = urllib.request.Request(url, headers={
        "Authorization": "Bearer " + api_key,
        "Accept": "application/json",
        "User-Agent": "banki-nachwo-fetch/1.0 (https://github.com/james909811-jpg/banki-nachwo)",
    })
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw)
    except urllib.error.HTTPError as e:
        body = ""
        try:
            body = e.read().decode("utf-8", "ignore")
        except Exception:
            pass
        code, message = "", ""
        try:
            j = json.loads(body)
            code = str(j.get("code") or "")
            message = str(j.get("error") or "")
        except Exception:
            message = body[:200].strip()
        raise FetchError(f"HTTP {e.code} code={code or 'UNKNOWN'} {message}".strip(), code or f"HTTP_{e.code}")
    except urllib.error.URLError as e:
        raise FetchError(f"네트워크 오류: {e.reason}", "NETWORK_ERROR")
    except ValueError as e:
        raise FetchError(f"JSON 파싱 오류: {e}", "BAD_JSON")


def fetch_with_retry(url, api_key, spacing, max_retries=3):
    last = None
    for attempt in range(max_retries):
        try:
            return http_json(url, api_key)
        except FetchError as e:
            last = e
            if e.code in ("HTTP_429", "RATE_LIMITED") or e.code.startswith("HTTP_5"):
                wait = spacing * (attempt + 2)
                print(f"  ! {e} → {wait:.0f}초 후 재시도 ({attempt + 1}/{max_retries})", file=sys.stderr)
                time.sleep(wait)
                continue
            raise
    raise last


class Pacer:
    """요청 간 최소 spacing 초 유지 (10 req/min = 6초)"""
    def __init__(self, spacing):
        self.spacing = spacing
        self.last = 0.0
        self.count = 0

    def wait(self):
        now = time.monotonic()
        delta = now - self.last
        if self.last and delta < self.spacing:
            time.sleep(self.spacing - delta)
        self.last = time.monotonic()
        self.count += 1


def save_atomic(path, obj):
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")
    os.replace(tmp, path)


def discover_result_slugs(raw_dir):
    slugs = []
    for p in sorted(raw_dir.glob("res_*.json")):
        slug = p.stem[len("res_"):]
        if slug not in slugs:
            slugs.append(slug)
    if not slugs:
        slugs = list(DEFAULT_RESULT_SLUGS)
    for s in DEFAULT_RESULT_SLUGS:
        if s not in slugs:
            # 기본 목록 중 캐시에 없던 질문도 갱신 대상에 포함
            slugs.append(s)
    return slugs


def main():
    ap = argparse.ArgumentParser(description="GenRank API v2 → raw/ 갱신")
    ap.add_argument("--raw-dir", default=str(Path(__file__).resolve().parent.parent / "raw"))
    ap.add_argument("--spacing", type=float, default=float(os.environ.get("GENRANK_SPACING", "6.1")),
                    help="요청 간 최소 간격(초). 기본 6.1초 = 10 req/min 이하")
    ap.add_argument("--dry-run", action="store_true", help="네트워크 요청 없이 갱신 대상 경로만 출력")
    args = ap.parse_args()

    raw_dir = Path(args.raw_dir)
    if args.dry_run:
        print("DRY-RUN (요청 없음)")
        print("GET /categories?language=ko&limit=1000 → categories_music.json")
        for key, short in GENRES:
            print(f"GET /categories/{key}/questions → q_{key}.json")
            print(f"GET /categories/{key}/rankings → rank_{key}.json")
            print(f"GET /categories/{key}/history → hist_{short}.json")
            print(f"GET /categories/{key}/matrix → mat_{short}.json")
        for slug in discover_result_slugs(raw_dir):
            print(f"GET /questions/{slug}/results → res_{slug}.json")
        return

    api_key = (os.environ.get("GENRANK_API_KEY") or "").strip()
    if not api_key:
        print("ERROR: 환경변수 GENRANK_API_KEY 가 없습니다. (키는 절대 파일에 저장하지 마세요)", file=sys.stderr)
        sys.exit(2)

    raw_dir.mkdir(parents=True, exist_ok=True)
    pacer = Pacer(args.spacing)
    results = []  # (file, ok/err)

    def fetch_to(filename, path):
        pacer.wait()
        url = API_BASE + path
        print(f"GET {path.split('?')[0]}")
        data = fetch_with_retry(url, api_key, args.spacing)
        save_atomic(raw_dir / filename, data)
        results.append((filename, "ok"))

    try:
        # 1) 카테고리 트리
        fetch_to("categories_music.json", "/categories?language=" + LANGUAGE + "&limit=1000")

        # 2) 장르별 질문·순위·8주 추이·언급 매트릭스
        for key, short in GENRES:
            fetch_to(f"q_{key}.json", f"/categories/{key}/questions?language={LANGUAGE}&limit=200")
            fetch_to(f"rank_{key}.json", f"/categories/{key}/rankings?language={LANGUAGE}&limit=50")
            fetch_to(f"hist_{short}.json", f"/categories/{key}/history?language={LANGUAGE}&weeks=8&top=14")
            fetch_to(f"mat_{short}.json", f"/categories/{key}/matrix?language={LANGUAGE}&limit=25")

        # 3) 질문별 응답 원문 (90편 감사·질문 페이지)
        for slug in discover_result_slugs(raw_dir):
            fetch_to(f"res_{slug}.json", f"/questions/{urllib.parse.quote(slug)}/results?language={LANGUAGE}")

    except FetchError as e:
        print(f"ERROR[{e.code}]: {e}", file=sys.stderr)
        print("기존 raw/ 캐시는 유지됩니다. (성공한 파일까지만 갱신됨)", file=sys.stderr)
        print(f"완료 {sum(1 for _, s in results if s == 'ok')}개 / 요청 {pacer.count}회", file=sys.stderr)
        sys.exit(1)

    print(f"OK: {len(results)}개 파일 갱신 · 요청 {pacer.count}회 · 간격 {args.spacing}초")


if __name__ == "__main__":
    main()
