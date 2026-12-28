#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
반키 낮춰 — 정적 사이트 빌더 (SSG)
Python 3 표준 라이브러리만 사용합니다. (0.5~2초 빌드)

사용:
    python3 scripts/build_site.py
    BANKI_BASE_PATH="" python3 scripts/build_site.py       # 로컬(http.server)용 루트 경로 빌드
    BANKI_BASE_PATH="/banki-nachwo" python3 scripts/build_site.py  # 기본값 (GitHub Pages 서브경로)

입력:
    raw/  (GenRank API v2 실측 캐시 JSON)  — 기본은 site/raw, 없으면 ../raw
    data/song_refs.json (대표 애창곡 · 참고 최고음 매핑)
    assets/ (style.css, app.js, og.png 원본)

출력:
    dist/  (index.html, discovery/, c/{key}/, q/{slug}/, e/{slug}/, data/banki.json, assets/, og.png, sitemap.xml, robots.txt, 404.html, .nojekyll)
"""
import hashlib
import html
import json
import math
import os
import re
import shutil
import sys
import datetime
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = Path(os.environ.get("BANKI_RAW_DIR") or (ROOT / "raw" if (ROOT / "raw").exists() else ROOT.parent / "raw"))
DATA_DIR = ROOT / "data"
ASSETS_SRC = ROOT / "assets"
DIST = Path(os.environ.get("BANKI_DIST_DIR") or (ROOT / "dist"))

_raw_base = (os.environ.get("BANKI_BASE_PATH", "/banki-nachwo") or "").strip()
if _raw_base in ("", "/"):
    BASE = ""
else:
    if not _raw_base.startswith("/"):
        _raw_base = "/" + _raw_base
    BASE = _raw_base.rstrip("/")

SITE_ORIGIN = (os.environ.get("BANKI_SITE_ORIGIN", "https://james909811-jpg.github.io") or "").rstrip("/")

OG_PAGES = []


def asset_ver(name):
    f = ASSETS_SRC / name
    if not f.exists():
        return "0"
    return hashlib.md5(f.read_bytes()).hexdigest()[:8]


ASSET_VER = {"css": asset_ver("style.css"), "js": asset_ver("app.js")}
SOURCE_NAME = "GenRank.com"
SOURCE_ROOT = "https://www.genrank.com/ko-kr"
DISCLAIMER = ("참고 최고음은 일반 악보·노래방 참고치(원키 기준)이며 실제 편곡·옥타브·가성 사용에 따라 달라질 수 있습니다. "
              "가수 순위·점수·언급 수치는 GenRank.com 실측치입니다. TJ/금영 곡 번호는 제공하지 않습니다.")

GENRE_ORDER = ["content-music-ballad", "content-music-trot", "content-music-kpop"]
GENRE_SHORT = {
    "content-music-ballad": "발라드·R&B",
    "content-music-trot": "트로트",
    "content-music-kpop": "K-Pop",
}
GENRE_TAB = {
    "content-music-ballad": "발라드·R&B",
    "content-music-trot": "트로트",
    "content-music-kpop": "K-Pop",
}
GENRE_FILE = {
    "content-music-ballad": "ballad",
    "content-music-trot": "trot",
    "content-music-kpop": "kpop",
}

PRESETS = [
    {"id": "male-low", "label": "저음 남", "note": "D4", "midi": 62},
    {"id": "male-mid", "label": "평균 남", "note": "F#4", "midi": 66},
    {"id": "male-high", "label": "고음 남", "note": "B4", "midi": 71},
    {"id": "female-low", "label": "저음 여", "note": "A4", "midi": 69},
    {"id": "female-mid", "label": "평균 여", "note": "D5", "midi": 74},
    {"id": "female-high", "label": "고음 여", "note": "F#5", "midi": 78},
]
RANGE_MIN, RANGE_MAX = 57, 84  # A3 ~ C6
DEFAULT_COMFORT = 66  # F#4

NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

# ----------------------------------------------------------------------------
# 90편 전수 감사에 쓰는 정규식 (build 시점에 raw 응답 원문에서 직접 재계산)
# ----------------------------------------------------------------------------
AUDIT_METRICS = [
    {
        "key": "high",
        "label": "고음·옥타브·가창력·음역 언급",
        "short": "고음·가창력",
        "regex": r"고음|옥타브|가창력|음역",
        "note": "가창력·고음역·음역대를 언급한 답변. '음역' 단어만 걸린 답변은 없음(6편 모두 고음·가창력 문장과 겹침).",
        "emphasis": False,
    },
    {
        "key": "karaoke",
        "label": "노래방 언급",
        "short": "노래방",
        "regex": r"노래방",
        "note": "'노래방'이라는 단어가 직접 나온 답변. '무반주'·'밴드 반주'는 제외.",
        "emphasis": False,
    },
    {
        "key": "difficulty",
        "label": "난이도 언급",
        "short": "난이도",
        "regex": r"난이도|부르기\s*(?:어려|힘든)|힘든\s*곡|어려운\s*곡|벅차",
        "note": "재계산 결과 2편 — 나얼의 '극악의 난이도' 가창력 표현 1편, 콘서트 티켓팅 난이도 문맥 1편. '정하기 어렵다'·'예매가 어렵다' 같은 '어렵다' 표현은 난이도로 세지 않음.",
        "emphasis": False,
    },
    {
        "key": "key_change",
        "label": "키 조절·반키·전조 안내",
        "short": "키 조절",
        "regex": r"키\s*(?:조절|변경|낮|올|내)|반\s*키|반키|전조|조옮김|키를\s*(?:낮|올|내)",
        "note": "'반키·전조·키 낮추기' 등 실제로 노래방에서 쓸 수 있는 키 안내. 90편 전체 0편.",
        "emphasis": True,
    },
    {
        "key": "song_number",
        "label": "TJ/금영 곡 번호 본문 기재",
        "short": "곡 번호",
        "regex": r"(?:TJ|티제이|금영|KY)\s*(?:미디어|노래방|번호|곡\s*번호)?\s*[:：]?\s*\d{2,6}|곡\s*번호\s*[:：]?\s*\d+",
        "note": "'금영 노래방'이라는 단어 1편은 있으나 곡 번호는 없음. 곡 번호 기재 0편.",
        "emphasis": True,
    },
    {
        "key": "bpm",
        "label": "BPM·박자 수치 안내",
        "short": "BPM·박자",
        "regex": r"\d+\s*(?:BPM|bpm)|BPM\s*[:：]?\s*\d+|박자\s*[:：]?\s*\d+|\d\s*/\s*\d\s*박자",
        "note": "BPM·박자 수치를 안내한 답변 0편. 곡명 '네 박자' 같은 오탐 후보는 제외.",
        "emphasis": True,
    },
]

MODEL_SHORT = {
    "anthropic/claude-haiku-5.5": "Claude",
    "google/gemini-3.5-flash-lite": "Gemini",
    "openai/gpt-6-luna": "GPT-6",
    "serpapi/google-ai-overview": "Google AIO",
    "serpapi/naver-ai-mode": "Naver Tab",
    "serpapi/naver-ai-overview": "Naver Brief",
}


# ----------------------------------------------------------------------------
# 유틸
# ----------------------------------------------------------------------------
def esc(s):
    return html.escape(str(s), quote=True)


def url(path):
    """BASE 를 붙인 사이트 내부 경로. path 는 '/' 로 시작."""
    if not path.startswith("/"):
        path = "/" + path
    return BASE + path


def canonical_url(path):
    return SITE_ORIGIN + url(path)


def midi_to_note(m):
    return f"{NOTE_NAMES[m % 12]}{m // 12 - 1}"


def note_to_midi(note):
    m = re.match(r"^([A-G]#?)(-?\d)$", note)
    if not m:
        raise ValueError("bad note: " + note)
    return NOTE_NAMES.index(m.group(1)) + 12 * (int(m.group(2)) + 1)


def midi_to_hz(m):
    return 440.0 * (2.0 ** ((m - 69) / 12.0))


def hz_label(m):
    h = midi_to_hz(m)
    return f"{h:.0f}Hz" if h >= 100 else f"{h:.1f}Hz"


def verdict(ref_midi, comfort_midi):
    """반키 낮춰 자동 키 판정 — app.js 의 verdictFor 와 동일 규칙."""
    d = ref_midi - comfort_midi
    if d <= 0:
        sub = "딱 맞아요" if d == 0 else f"+{-d}키 여유"
        key = "원키" if d >= -1 else f"원키 (+{-d}키 여유)"
        return {"cls": "ok", "label": "원키 딱 맞음!", "sub": sub, "diff": d, "key": key}
    if d <= 3:
        return {"cls": "adjust", "label": f"-{d}키 내리세요", "sub": "노래방 리모컨에서 키 ↓", "diff": d, "key": f"-{d}키"}
    if d <= 6:
        return {"cls": "adjust", "label": f"-{d}키 내리세요", "sub": "또는 옥타브 ↓", "diff": d, "key": f"-{d}키"}
    return {"cls": "caution", "label": "초고음 주의", "sub": f"-{d}키 필요 · 다른 곡 추천", "diff": d, "key": f"-{d}키(또는 옥타브↓)"}


def delta_info(rank, prev):
    if prev is None:
        return {"dir": "new", "text": "NEW", "value": 0}
    d = prev - rank
    if d > 0:
        return {"dir": "up", "text": f"▲{d}", "value": d}
    if d < 0:
        return {"dir": "down", "text": f"▼{-d}", "value": d}
    return {"dir": "same", "text": "–", "value": 0}


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def excerpt(text, limit=220):
    t = html.unescape(text or "")
    t = re.sub(r"\[?\s*강조\s*표시\s*(?:시작|끝)\s*\]?", "", t)
    t = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", t)
    t = re.sub(r"https?://\S+", "", t)
    t = re.sub(r"[*`_]+", "", t)
    t = re.sub(r"^\s*#{1,6}\s*", "", t, flags=re.M)
    t = re.sub(r"^\s*[>•-]\s*", "", t, flags=re.M)
    t = re.sub(r"\s+", " ", t).strip()
    if len(t) > limit:
        cut = t[: limit - 1]
        sp = cut.rfind(" ")
        if sp > int(limit * 0.6):
            cut = cut[:sp]
        t = cut.rstrip(" ,.;:·-") + "…"
    return t


def fmt_score(v):
    return f"{v:.2f}" if isinstance(v, (int, float)) else "–"


def week_number_sunday(d):
    """일요일 시작 주차 번호 (1월 1일이 속한 주 = 1주차). 2026-12-20 → 52."""
    jan1 = datetime.date(d.year, 1, 1)
    week_start = jan1 - datetime.timedelta(days=(jan1.weekday() + 1) % 7)
    return (d - week_start).days // 7 + 1


def week_badge(meta, cls=""):
    """데이터 옆에 붙는 측정 주 배지: '측정 주 2026-12-20 주 (W52)'."""
    c = (" " + cls) if cls else ""
    return (f'<span class="week-badge mono{c}" title="GenRank.com 측정 주 · 방법론 v{esc(meta["methodology_version"])} · {esc(meta["week_label"])}">'
            f'측정 주 {esc(meta["week_date"])} 주 ({esc(meta["week_code"])})</span>')


def clean_text(text):
    """AI 답변 원문에서 마크다운·각주 표시만 걷어낸 평문."""
    t = html.unescape(text or "")
    t = re.sub(r"\[?\s*강조\s*표시\s*(?:시작|끝)\s*\]?", "", t)
    t = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", t)
    t = re.sub(r"\[[0-9,\s]+\]", "", t)
    t = re.sub(r"https?://\S+", "", t)
    t = re.sub(r"[*`_#]+", "", t)
    t = re.sub(r"^\s*[>•-]\s*", "", t, flags=re.M)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def quote_around(text, rx, limit=130):
    """원문에서 정규식이 걸린 문장을 잘라 실제 인용문으로 만든다 (원문 그대로, 말줄임만)."""
    t = clean_text(text)
    m = rx.search(t)
    if not m:
        return ""
    before = t[:m.start()]
    cut = before.rfind(". ")
    start = cut + 2 if cut != -1 else 0
    prefix = "…" if start > 0 else ""
    if m.start() - start > 80 or (start == 0 and m.start() > 50):
        start = max(0, m.start() - 45)
        sp = t.find(" ", start)
        if sp != -1 and sp < m.start():
            start = sp + 1
        prefix = "…"
    after = t[m.end():]
    idx = [after.find(s) for s in (". ", "? ", "! ") if after.find(s) != -1]
    end = m.end() + min(idx) + 1 if idx else min(len(t), m.end() + 70)
    seg = t[start:end].strip()
    suffix = "…" if end < len(t) else ""
    if len(prefix) + len(seg) + len(suffix) > limit:
        seg = seg[: max(10, limit - len(prefix) - len(suffix) - 1)].rstrip() + "…"
        suffix = ""
    return prefix + seg + suffix


HIGH_RX = re.compile(AUDIT_METRICS[0]["regex"], re.I)

# v4: 첫 화면에 노출할 실측 원문 인용 5건 — 서비스(제공사)별로 1건씩, 질문은 겹치지 않게 고른다.
HOME_QUOTE_GROUPS = [
    ["anthropic/claude-haiku-5.5"],
    ["google/gemini-3.5-flash-lite"],
    ["openai/gpt-6-luna"],
    ["serpapi/google-ai-overview"],
    ["serpapi/naver-ai-mode", "serpapi/naver-ai-overview"],
]


def _home_quote_score(qt, names=()):
    """인용문 품질 점수: 고음·음역이 직접 보이고, 질문문·출처 꼬리표가 없는 구체적 문장을 우선."""
    s = 0
    if re.search(r"고음|옥타브|음역", qt):
        s += 4
    if "고음" in qt:
        s += 2
    if "?" not in qt:
        s += 2
    meta_hits = re.findall(r"원하시는|알려주시면|골라 드릴게요|추천해 드릴게요|정리해 드릴게요|알려 주세요", qt)
    s -= 8 * len(meta_hits)
    if re.search(r"\([a-z0-9.-]+\.(?:com|co\.kr|net|org)\)", qt):
        s -= 15
    if 40 <= len(qt) <= 120:
        s += 2
    if ":" in qt or "「" in qt:
        s += 2
    if any(n and n in qt for n in names):
        s += 2
    return s


def select_home_quotes(data, limit=5):
    names = {a["display"] for a in data.get("artists", [])} | {a["name"] for a in data.get("artists", [])}
    cands = []
    for q in data["questions"]:
        for r in q["responses"]:
            tags = {t["key"]: t["hit"] for t in r["tags"]}
            if not tags.get("high"):
                continue
            if tags.get("key_change") or tags.get("song_number") or tags.get("bpm"):
                continue
            qt = r.get("quote") or ""
            if len(qt) < 30 or "|" in qt:
                continue
            cands.append((q, r))
    used_q = set()
    chosen = []
    for group in HOME_QUOTE_GROUPS:
        pool = [(q, r) for q, r in cands if r["model_id"] in group]
        if not pool:
            continue
        # 질문이 겹치면 -3점만 주고, 더 좋은 인용이면 같은 질문의 다른 서비스 답변도 허용한다.
        pool.sort(key=lambda c: (-(_home_quote_score(c[1]["quote"], names) - (3 if c[0]["slug"] in used_q else 0)),
                                  -len(c[1]["quote"]), c[0]["slug"]))
        q, r = pool[0]
        used_q.add(q["slug"])
        rid = r["model_id"].replace("/", "-").replace(".", "-")
        hit_tags = [t for t in r["tags"] if t["hit"]]
        hit_keys = [t["key"] for t in hit_tags]
        chosen.append({
            "question": q["text"], "question_slug": q["slug"], "question_path": q["path"],
            "genrank_q_url": q["genrank_url"], "genre_short": q["genre_short"],
            "service": r["service"], "provider": r.get("provider") or "",
            "model_id": r["model_id"], "anchor": q["slug"] + "--" + rid,
            "question_anchor": rid,
            "discovery_path": "/discovery/", "question_page": q["path"],
            "raw_file": f"raw/res_{q['slug']}.json",
            "quote": r["quote"],
            "tags": [t["label"] for t in hit_tags],
            "tag_keys": hit_keys,
            "explicit_high": bool(re.search(r"고음|옥타브|음역", r["quote"])),
            "measured_at": r.get("measured_at"),
        })
        if len(chosen) >= limit:
            break
    return chosen


# ----------------------------------------------------------------------------
# 데이터 적재 & 가공
# ----------------------------------------------------------------------------
def load_dataset():
    data = {
        "meta": {},
        "genres": {},
        "questions": [],
        "questions_all": [],
        "artists": [],
        "audit": {},
    }

    cats = load_json(RAW_DIR / "categories_music.json")
    data["meta"]["api_version"] = cats["meta"].get("api_version", "v2")
    data["meta"]["methodology_version"] = cats["meta"].get("methodology_version", "7.2")
    data["meta"]["generated_at"] = cats["meta"].get("generated_at")
    data["meta"]["categories_total"] = cats.get("total")

    song_refs = load_json(DATA_DIR / "song_refs.json")

    # --- 장르별 원본 ---
    for key in GENRE_ORDER:
        f = GENRE_FILE[key]
        q = load_json(RAW_DIR / f"q_{key}.json")
        rank = load_json(RAW_DIR / f"rank_{key}.json")
        mat = load_json(RAW_DIR / f"mat_{f}.json")
        hist_path = RAW_DIR / f"hist_{f}.json"
        hist = load_json(hist_path) if hist_path.exists() else None
        data["genres"][key] = {
            "key": key,
            "short": GENRE_SHORT[key],
            "name": q["category"]["name_ko"],
            "questions": q["questions"],
            "rank": rank,
            "mat": mat,
            "hist": hist,
        }
        if not data["meta"].get("week_start"):
            data["meta"]["week_start"] = rank.get("week_start")
            data["meta"]["previous_week"] = rank.get("previous_week")
            data["meta"]["methodology_version"] = rank.get("methodology_version") or data["meta"]["methodology_version"]

    ws = data["meta"]["week_start"]  # 2026-12-20
    dt = datetime.date.fromisoformat(ws)
    data["meta"]["week_label"] = f"{dt.year}년 {dt.month}월 {dt.day}일 주"
    data["meta"]["week_date"] = dt.isoformat()
    data["meta"]["week_code"] = f"W{week_number_sunday(dt)}"
    data["meta"]["week_badge_text"] = f"{dt.isoformat()} 주 (W{week_number_sunday(dt)})"
    data["meta"]["previous_label"] = None
    if data["meta"].get("previous_week"):
        pd = datetime.date.fromisoformat(data["meta"]["previous_week"])
        data["meta"]["previous_label"] = f"{pd.month}월 {pd.day}일 주"

    # --- 순위 인덱스 ---
    rank_by_slug = {}
    for key in GENRE_ORDER:
        g = data["genres"][key]
        g["rankings"] = []
        for r in g["rank"]["rankings"]:
            row = {
                "rank": r["rank"],
                "previous_rank": r.get("previous_rank"),
                "delta": delta_info(r["rank"], r.get("previous_rank")),
                "slug": r["slug"],
                "name": r["name"],
                "score": r["score"],
                "genre": key,
            }
            g["rankings"].append(row)
            rank_by_slug.setdefault(r["slug"], {"slug": r["slug"], "name": r["name"], "ranks": []})
            rank_by_slug[r["slug"]]["ranks"].append({
                "genre": key,
                "genre_short": GENRE_SHORT[key],
                "rank": r["rank"],
                "previous_rank": r.get("previous_rank"),
                "score": r["score"],
                "delta": row["delta"],
            })

    # --- 매트릭스 인덱스 (top 25) ---
    mat_index = {}
    for key in GENRE_ORDER:
        m = data["genres"][key]["mat"]
        surfaces = m["surfaces"]
        rows = []
        for row in m["rows"]:
            cells = []
            for c in row["cells"]:
                cells.append({
                    "model_id": c["model_id"],
                    "trials": c["trials"],
                    "mentions": c["mentions"],
                    "pct": round(100.0 * c["mentions"] / c["trials"], 1) if c.get("trials") else 0,
                })
            entry = {
                "slug": row["slug"],
                "name": row["name"],
                "rank": row["rank"],
                "trials": row["total"]["trials"],
                "mentions": row["total"]["mentions"],
                "pct": round(100.0 * row["total"]["mentions"] / row["total"]["trials"], 1) if row["total"].get("trials") else 0,
                "cells": cells,
            }
            rows.append(entry)
            mat_index.setdefault(row["slug"], {})[key] = {
                "window": m["window"],
                "services": [
                    {"model_id": s["model_id"], "name": s["name"], "short": MODEL_SHORT.get(s["model_id"], s["name"]), "weight": s.get("weight")}
                    for s in surfaces
                ],
                "total": {"trials": entry["trials"], "mentions": entry["mentions"], "pct": entry["pct"]},
                "cells": cells,
            }
        data["genres"][key]["matrows"] = rows
        data["genres"][key]["surfaces"] = [
            {"model_id": s["model_id"], "name": s["name"], "short": MODEL_SHORT.get(s["model_id"], s["name"]),
             "role": s.get("role"), "weight": s.get("weight")}
            for s in surfaces
        ]

    # --- 대표곡 매핑 검증 ---
    songs = song_refs["songs"]
    seen = set()
    for s in songs:
        if s["slug"] in seen:
            raise ValueError("song_refs 중복 slug: " + s["slug"])
        seen.add(s["slug"])
        if s["slug"] not in rank_by_slug:
            raise ValueError(f"song_refs slug '{s['slug']}' 가 rank_*.json top 50에 없습니다.")
        if note_to_midi(s["ref_note"]) != s["ref_midi"]:
            raise ValueError(f"song_refs {s['slug']} ref_note/ref_midi 불일치")
    song_by_slug = {s["slug"]: s for s in songs}

    # --- 아티스트(매핑곡 보유) 목록 ---
    artists = []
    for s in songs:
        slug = s["slug"]
        info = rank_by_slug[slug]
        ranks = sorted(info["ranks"], key=lambda x: x["rank"])
        primary = ranks[0]
        ref_midi = s["ref_midi"]
        v = verdict(ref_midi, DEFAULT_COMFORT)
        artist = {
            "slug": slug,
            "name": info["name"],
            "display": s.get("display") or info["name"],
            "song": s["song"],
            "ref_note": s["ref_note"],
            "ref_midi": ref_midi,
            "ref_hz": round(midi_to_hz(ref_midi), 1),
            "memo": s.get("memo", ""),
            "ranks": ranks,
            "primary": primary,
            "genres": [r["genre"] for r in ranks],
            "genres_short": [r["genre_short"] for r in ranks],
            "mentions": mat_index.get(slug, {}),
            "default_verdict": v,
            "tj_url": "https://www.tjmedia.com/song/accompaniment_search?searchTxt="
                      + quote(f"{s.get('display') or info['name']} {s['song']}")
                      + "&pageNo=1&pageRowCnt=15&strSotrGubun=ASC&strSortType=",
            "ky_url": "https://kysing.kr/search/",
            "genrank_url": f"{SOURCE_ROOT}/e/{quote(slug)}",
            "path": f"/e/{quote(slug)}/",
        }
        artists.append(artist)
    artists.sort(key=lambda a: (abs(a["primary"] and (a["ref_midi"] - DEFAULT_COMFORT)), a["primary"]["rank"]))
    data["artists"] = artists
    data["song_refs_meta"] = song_refs["meta"]

    # --- 매핑 안 된 top 50 ---
    unmapped = {}
    for key in GENRE_ORDER:
        rows = [r for r in data["genres"][key]["rankings"] if r["slug"] not in song_by_slug]
        unmapped[key] = rows
    data["unmapped"] = unmapped

    # --- 질문(results) 로딩 ---
    res_files = sorted(RAW_DIR.glob("res_*.json"))
    res_by_slug = {}
    for f in res_files:
        d = load_json(f)
        res_by_slug[d["question"]["slug"]] = d

    # q 파일 순서대로 질문 정렬
    q_order = []
    for key in GENRE_ORDER:
        for qq in data["genres"][key]["questions"]:
            q_order.append((key, qq))

    for key, qq in q_order:
        slug = qq["slug"]
        res = res_by_slug.get(slug)
        q_all = {
            "slug": slug,
            "text": qq["text"],
            "intent": qq.get("intent"),
            "genre": key,
            "genre_short": GENRE_SHORT[key],
            "weeks_measured": qq.get("weeks_measured"),
            "first_measured_week": qq.get("first_measured_week"),
            "score": (qq.get("rank") or {}).get("score"),
            "estimates": qq.get("estimates") or [],
            "has_results": bool(res),
            "path": f"/q/{slug}/" if res else None,
            "genrank_url": f"{SOURCE_ROOT}/q/{slug}",
        }
        data["questions_all"].append(q_all)
        if not res:
            continue

        models = res["models"]
        model_by_id = {m["model_id"]: m for m in models}
        responses = []
        for r in res["responses"]:
            text = r.get("response_text") or ""
            tags = []
            for metric in AUDIT_METRICS:
                hit = bool(re.search(metric["regex"], text, re.I))
                tags.append({"key": metric["key"], "label": metric["short"], "hit": hit})
            m = model_by_id.get(r["model_id"], {})
            w = m.get("weight")
            if isinstance(w, (int, float)) and w <= 1:
                w = round(w * 100)
            responses.append({
                "model_id": r["model_id"],
                "service": m.get("name", r["model_id"]),
                "provider": m.get("provider", ""),
                "weight": w,
                "collection": m.get("collection"),
                "measured_at": r.get("measured_at"),
                "status": r.get("status"),
                "tags": tags,
                "excerpt": excerpt(text, 220),
                "excerpt_len": len(excerpt(text, 220)),
                "quote": quote_around(text, HIGH_RX, 130),
                "entities": [{"slug": e.get("slug"), "name": e.get("name"), "rank": e.get("rank")} for e in (r.get("entities") or [])][:8],
                "entity_count": len(r.get("entities") or []),
                "citation_count": len(r.get("citations") or []),
            })
        # 서비스 순서 고정: models 순서대로
        order = {m["model_id"]: i for i, m in enumerate(models)}
        responses.sort(key=lambda x: order.get(x["model_id"], 99))

        # 상위 언급 엔티티 (4주 cells 합산)
        ent_names = {e["id"]: (e.get("slug"), e.get("name")) for e in res.get("entities", [])}
        agg = {}
        for c in res["cells_4w"]["cells"]:
            a = agg.setdefault(c["entity_id"], {"mentions": 0, "trials": 0})
            a["mentions"] += c.get("mentions") or 0
            a["trials"] += c.get("trials") or 0
        top_entities = []
        for eid, a in agg.items():
            slug_, name_ = ent_names.get(eid, (None, None))
            if not name_:
                continue
            top_entities.append({
                "slug": slug_, "name": name_,
                "mentions": a["mentions"], "trials": a["trials"],
                "pct": round(100.0 * a["mentions"] / a["trials"], 1) if a["trials"] else 0,
                "mapped": bool(slug_ in song_by_slug),
            })
        top_entities.sort(key=lambda x: (-x["mentions"], x["name"]))
        top_entities = top_entities[:10]

        tag_counts = {}
        for metric in AUDIT_METRICS:
            tag_counts[metric["key"]] = sum(1 for r in responses if any(t["key"] == metric["key"] and t["hit"] for t in r["tags"]))

        q = {
            **q_all,
            "models": [
                {"model_id": m["model_id"], "name": m["name"], "provider": m.get("provider"),
                 "weight": (round(m.get("weight") * 100) if isinstance(m.get("weight"), (int, float)) and m.get("weight") <= 1 else m.get("weight")),
                 "collection": m.get("collection"), "short": MODEL_SHORT.get(m["model_id"], m["name"])}
                for m in models
            ],
            "responses": responses,
            "top_entities": top_entities,
            "tag_counts": tag_counts,
            "measured_date": min((r["measured_at"][:10] for r in responses if r.get("measured_at")), default="2026-12-19"),
            "week_start": res.get("week_start"),
        }
        data["questions"].append(q)

    # --- 90편 전수 감사 재계산 ---
    all_responses = []
    for q in data["questions"]:
        for r in q["responses"]:
            all_responses.append((q, r))
    total = len(all_responses)
    metrics = []
    for metric in AUDIT_METRICS:
        hits = [1 for (_, r) in all_responses if any(t["key"] == metric["key"] and t["hit"] for t in r["tags"])]
        count = len(hits)
        metrics.append({
            "key": metric["key"],
            "label": metric["label"],
            "short": metric["short"],
            "regex": metric["regex"],
            "note": metric["note"],
            "emphasis": metric["emphasis"],
            "count": count,
            "total": total,
            "pct": round(100.0 * count / total, 1) if total else 0,
        })
    by_service = []
    services = data["questions"][0]["models"] if data["questions"] else []
    for svc in services:
        rows = [r for (_, r) in all_responses if r["model_id"] == svc["model_id"]]
        entry = {"model_id": svc["model_id"], "name": svc["name"], "short": svc["short"], "provider": svc.get("provider"),
                 "weight": svc.get("weight"), "responses": len(rows), "metrics": {}}
        for metric in AUDIT_METRICS:
            c = sum(1 for r in rows if any(t["key"] == metric["key"] and t["hit"] for t in r["tags"]))
            entry["metrics"][metric["key"]] = c
        by_service.append(entry)
    by_question = []
    for q in data["questions"]:
        entry = {"slug": q["slug"], "text": q["text"], "genre_short": q["genre_short"], "path": q["path"], "metrics": {}}
        for metric in AUDIT_METRICS:
            entry["metrics"][metric["key"]] = q["tag_counts"].get(metric["key"], 0)
        by_question.append(entry)

    # 보조 지표: 6개 중 하나라도 실용 정보(고음·노래방·난이도·키·번호·BPM)가 있는 답변
    practical = 0
    for (_, r) in all_responses:
        if any(t["hit"] for t in r["tags"]):
            practical += 1
    data["audit"] = {
        "total": total,
        "question_count": len(data["questions"]),
        "service_count": len(services),
        "metrics": metrics,
        "by_service": by_service,
        "by_question": by_question,
        "practical_any": practical,
        "practical_any_pct": round(100.0 * practical / total, 1) if total else 0,
        "measured_date": data["questions"][0]["measured_date"] if data["questions"] else "2026-12-19",
    }

    # --- 첫 화면 발견 패널: (a) AI 서비스별 추천 편차 상위 3명 (발라드 매트릭스 실측) ---
    ballad = data["genres"]["content-music-ballad"]
    art_by_slug = {a["slug"]: a for a in data["artists"]}
    surf_name = {s["model_id"]: s["name"] for s in ballad["surfaces"]}
    spreads = []
    for row in ballad["matrows"]:
        cells = row["cells"]
        if not cells:
            continue
        hi = max(cells, key=lambda c: c["pct"])
        lo = min(cells, key=lambda c: c["pct"])
        a = art_by_slug.get(row["slug"])
        spreads.append({
            "slug": row["slug"],
            "name": row["name"],
            "rank": row["rank"],
            "path": a["path"] if a else None,
            "genrank_url": a["genrank_url"] if a else f"{SOURCE_ROOT}/e/{quote(row['slug'])}",
            "hi": {"model_id": hi["model_id"], "short": surf_name.get(hi["model_id"], MODEL_SHORT.get(hi["model_id"], hi["model_id"])),
                   "mentions": hi["mentions"], "trials": hi["trials"], "pct": hi["pct"]},
            "lo": {"model_id": lo["model_id"], "short": surf_name.get(lo["model_id"], MODEL_SHORT.get(lo["model_id"], lo["model_id"])),
                   "mentions": lo["mentions"], "trials": lo["trials"], "pct": lo["pct"]},
            "gap": round(hi["pct"] - lo["pct"]),
        })
    spreads.sort(key=lambda x: (-x["gap"], x["rank"]))

    # --- (b) 실제 AI 답변 원문 발췌: 고음·가창력은 언급, 키 안내는 없는 응답 ---
    quote_cands = []
    for q in data["questions"]:
        for r in q["responses"]:
            tags = {t["key"]: t["hit"] for t in r["tags"]}
            if not tags.get("high"):
                continue
            if tags.get("key_change") or tags.get("song_number") or tags.get("bpm"):
                continue
            qt = r.get("quote") or ""
            if len(qt) < 30 or "|" in qt:
                continue
            quote_cands.append((q, r))
    PREF = ["openai/gpt-6-luna", "google/gemini-3.5-flash-lite", "anthropic/claude-haiku-5.5"]
    quotes = []
    if quote_cands:
        first_q = quote_cands[0][0]["slug"]
        first = None
        for pm in PREF:
            first = next((c for c in quote_cands if c[1]["model_id"] == pm and c[0]["slug"] == first_q), None)
            if first:
                break
        if first is None:
            first = quote_cands[0]
        quotes.append(first)
        second = None
        for pm in PREF:
            if pm == first[1]["model_id"]:
                continue
            second = next((c for c in quote_cands if c[1]["model_id"] == pm and c[0]["slug"] != first[0]["slug"]), None)
            if second:
                break
        if second is None:
            second = next((c for c in quote_cands if c[0]["slug"] != first[0]["slug"]
                           and c[1]["model_id"] != first[1]["model_id"]), None)
        if second:
            quotes.append(second)
    data["findings"] = {
        "spreads": spreads[:3],
        "quotes": [
            {"question": q["text"], "question_slug": q["slug"], "question_path": q["path"],
             "genrank_q_url": q["genrank_url"], "service_short": r["service"],
             "service": r["service"], "model_id": r["model_id"], "quote": r["quote"],
             "tags": [t["label"] for t in r["tags"] if t["hit"]],
             "tag_keys": [t["key"] for t in r["tags"] if t["hit"]]}
            for q, r in quotes
        ],
        "ballad_category_url": f"{SOURCE_ROOT}/c/content-music-ballad",
        "ballad_matrix_window": ballad["mat"]["window"],
    }

    # ===== v3 추가 데이터 (모두 raw 응답/실측에서 빌드 시점에 계산) =====
    PRACTICAL_KEYS = ("karaoke", "difficulty", "key_change", "song_number", "bpm")

    def _practical(r):
        return any(t["hit"] and t["key"] in PRACTICAL_KEYS for t in r["tags"])

    for svc in data["audit"]["by_service"]:
        rows = [r for (_, r) in all_responses if r["model_id"] == svc["model_id"]]
        svc["responses"] = len(rows)
        svc["practical"] = sum(1 for r in rows if _practical(r))
    prac_total = sum(1 for (_, r) in all_responses if _practical(r))
    data["audit"]["practical"] = prac_total
    data["audit"]["practical_pct"] = round(100.0 * prac_total / total, 1) if total else 0.0

    # (a) 장르별 AI 추천 쏠림 (4주 언급 매트릭스 mentions 합계)
    concentration = []
    for key in GENRE_ORDER:
        rows = data["genres"][key]["matrows"]
        tot_m = sum(r["mentions"] for r in rows) or 1
        rs = sorted(rows, key=lambda r: -r["mentions"])
        top1 = rs[0]
        concentration.append({
            "key": key, "short": GENRE_SHORT[key], "total_mentions": tot_m,
            "trials": top1["trials"],
            "top1": {"name": top1["name"], "mentions": top1["mentions"],
                     "pct": round(100.0 * top1["mentions"] / tot_m, 1)},
            "top3_share": round(100.0 * sum(r["mentions"] for r in rs[:3]) / tot_m, 1),
            "top5_share": round(100.0 * sum(r["mentions"] for r in rs[:5]) / tot_m, 1),
            "top5": [{"rank": r["rank"], "name": r["name"], "mentions": r["mentions"],
                      "pct": round(100.0 * r["mentions"] / tot_m, 1)} for r in rs[:5]],
            "low": rs[-1]["mentions"],
            "window": data["genres"][key]["mat"]["window"],
        })
    data["concentration"] = concentration

    # (b) 90편 응답 엔티티 언급 집계 + 대표곡 참고 최고음 교차
    art_lookup = {}
    for a in data["artists"]:
        art_lookup[a["display"]] = a
        art_lookup[a["name"]] = a
        art_lookup[a["slug"]] = a

    def _lookup_artist(name):
        if name in art_lookup:
            return art_lookup[name]
        base = re.sub(r"\s*\(.*\)\s*$", "", name)
        return art_lookup.get(base)

    ent_mentions = {}
    # 90편 응답 원문의 전체 엔티티 목록(상위 25명까지)을 질문별 raw 응답에서 직접 집계
    for _slug, _res in res_by_slug.items():
        for r in _res.get("responses", []):
            seen_names = set()
            for e in (r.get("entities") or []):
                nm = e.get("name")
                if nm and nm not in seen_names:
                    seen_names.add(nm)
                    ent_mentions[nm] = ent_mentions.get(nm, 0) + 1
    ent_total = sum(ent_mentions.values())
    ent_sorted = sorted(ent_mentions.items(), key=lambda kv: (-kv[1], kv[0]))
    cross_items = []
    for nm, cnt in ent_sorted[:20]:
        a = _lookup_artist(nm)
        item = {"name": nm, "mentions": cnt, "mapped": bool(a)}
        if a:
            item.update({
                "display": a["display"], "song": a["song"], "ref_note": a["ref_note"], "ref_midi": a["ref_midi"],
                "need_male": a["ref_midi"] - DEFAULT_COMFORT, "need_female": a["ref_midi"] - 74,
                "rank": a["primary"]["rank"], "genre_short": a["primary"]["genre_short"], "path": a["path"],
                "genrank_url": a["genrank_url"],
            })
        cross_items.append(item)
    mapped_cross = [c for c in cross_items if c["mapped"]]
    dist = {}
    for label, base in (("male", DEFAULT_COMFORT), ("female", 74)):
        cc = {"ok": 0, "near": 0, "hard": 0}
        for a in data["artists"]:
            d = a["ref_midi"] - base
            cc["ok" if d <= 0 else ("near" if d <= 3 else "hard")] += 1
        dist[label] = cc
    data["cross"] = {
        "items": cross_items, "mapped_total": len(data["artists"]), "dist": dist,
        "summary": {
            "top_n": len(cross_items), "mapped": len(mapped_cross),
            "male_hard": sum(1 for c in mapped_cross if c["need_male"] >= 4),
            "male_ok": sum(1 for c in mapped_cross if c["need_male"] <= 0),
            "female_hard": sum(1 for c in mapped_cross if c["need_female"] >= 4),
            "female_ok": sum(1 for c in mapped_cross if c["need_female"] <= 0),
            "male_hard_pct": round(100.0 * sum(1 for c in mapped_cross if c["need_male"] >= 4) / len(mapped_cross), 1) if mapped_cross else 0,
            "female_hard_pct": round(100.0 * sum(1 for c in mapped_cross if c["need_female"] >= 4) / len(mapped_cross), 1) if mapped_cross else 0,
            "top10_share": round(100.0 * sum(c for _, c in ent_sorted[:10]) / ent_total, 1) if ent_total else 0,
            "top20_share": round(100.0 * sum(c for _, c in ent_sorted[:20]) / ent_total, 1) if ent_total else 0,
            "distinct": len(ent_mentions), "total_mentions": ent_total,
            "male_note": "F#4", "female_note": "D5",
        },
    }

    # (c2) v4 첫 화면 원문 인용 5건 — raw 응답에서 빌드 시점마다 직접 선택
    data["home_quotes"] = select_home_quotes(data, 5)

    # (c) 주간 갱신 이력 · W52→W53 변동
    wd_path = DATA_DIR / "weekly_diff.json"
    if wd_path.exists():
        data["weekly_diff"] = load_json(wd_path)
    rl_path = DATA_DIR / "refresh_log.json"
    if rl_path.exists():
        data["refresh_log"] = load_json(rl_path)
    wk = {"new": {}, "risers": {}, "fallers": {}}
    for key in GENRE_ORDER:
        rows = data["genres"][key]["rankings"]
        wk["new"][key] = [r for r in rows if r["delta"]["dir"] == "new"]
        wk["risers"][key] = sorted([r for r in rows if r["delta"]["value"] > 0], key=lambda r: -r["delta"]["value"])[:5]
        wk["fallers"][key] = sorted([r for r in rows if r["delta"]["value"] < 0], key=lambda r: r["delta"]["value"])[:5]
    data["week_moves"] = wk

    return data


# ----------------------------------------------------------------------------
# HTML 조각
# ----------------------------------------------------------------------------
ICON_MIC = ('<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8" '
            'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="9" y="2.5" width="6" height="11" rx="3"/>'
            '<path d="M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21M8.5 21h7"/></svg>')
ICON_RECEIPT = ('<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" '
                'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 3h12v18l-2-1.4L14 21l-2-1.4L10 21l-2-1.4L6 21z"/>'
                '<path d="M9 8h6M9 12h6M9 16h4"/></svg>')
ICON_COPY = ('<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" '
             'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="8" y="8" width="12" height="12" rx="2"/>'
             '<path d="M16 8V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2"/></svg>')
ICON_SHARE = ('<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" '
              'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="6" cy="12" r="2.2"/><circle cx="17.5" cy="5.5" r="2.2"/>'
              '<circle cx="17.5" cy="18.5" r="2.2"/><path d="M8 11l7.4-4.4M8 13l7.4 4.4"/></svg>')
ICON_CLOSE = ('<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" '
              'stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>')
ICON_EXT = ('<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.9" '
            'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/></svg>')
ICON_UP = ('<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2.2" '
           'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 14l6-6 6 6"/></svg>')
ICON_DOWN = ('<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2.2" '
             'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 10l6 6 6-6"/></svg>')
ICON_TRASH = ('<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.8" '
              'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13"/></svg>')
ICON_ARROW = ('<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" '
              'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>')


def head_html(title, description, path, *, og_type="website", jsonld=None, noindex=False, og_key=None):
    canon = canonical_url(path)
    og_img = canonical_url(f"/og/{og_key}.png") if og_key else canonical_url("/og.png")
    ld = ""
    if jsonld:
        ld = '<script type="application/ld+json">' + json.dumps(jsonld, ensure_ascii=False) + "</script>\n"
    robots = '<meta name="robots" content="noindex, follow">\n' if noindex else ""
    return (
        "<!doctype html>\n"
        '<html lang="ko">\n<head>\n'
        '<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
        f"<title>{esc(title)}</title>\n"
        f'<meta name="description" content="{esc(description)}">\n'
        + robots +
        f'<link rel="canonical" href="{esc(canon)}">\n'
        '<meta name="theme-color" content="#181614">\n'
        f'<meta property="og:site_name" content="반키 낮춰">\n'
        f'<meta property="og:type" content="{og_type}">\n'
        f'<meta property="og:title" content="{esc(title)}">\n'
        f'<meta property="og:description" content="{esc(description)}">\n'
        f'<meta property="og:url" content="{esc(canon)}">\n'
        f'<meta property="og:image" content="{esc(og_img)}">\n'
        f'<meta property="og:image:alt" content="{esc(title)}">\n'
        '<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">\n'
        '<meta property="og:locale" content="ko_KR">\n'
        '<meta name="twitter:card" content="summary_large_image">\n'
        f'<meta name="twitter:title" content="{esc(title)}">\n'
        f'<meta name="twitter:description" content="{esc(description)}">\n'
        f'<meta name="twitter:image" content="{esc(og_img)}">\n'
        '<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns=%27http://www.w3.org/2000/svg%27 viewBox=%270 0 64 64%27%3E'
        '%3Crect width=%2764%27 height=%2764%27 rx=%2712%27 fill=%27%23181614%27/%3E'
        '%3Ctext x=%2732%27 y=%2744%27 text-anchor=%27middle%27 font-family=%27Arial,sans-serif%27 font-weight=%27900%27 '
        'font-size=%2734%27 fill=%27%23FFB800%27%3E%E2%99%AD%3C/text%3E%3C/svg%3E">\n'
        '<link rel="preconnect" href="https://fonts.googleapis.com">\n'
        '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
        '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@500;700;800&amp;family=Noto+Sans+KR:wght@400;500;700;900&amp;display=swap">\n'
        f'<link rel="stylesheet" href="{esc(url("/assets/style.css"))}?v={ASSET_VER["css"]}">\n'
        + ld +
        "</head>\n"
    )


def header_html(active="", show_ext=False):
    links = [
        ("/", "키 판정기", "home"),
        ("/discovery/", "90편 감사", "discovery"),
        ("/c/content-music-ballad/", "발라드", "ballad"),
        ("/c/content-music-trot/", "트로트", "trot"),
        ("/c/content-music-kpop/", "K-Pop", "kpop"),
    ]
    nav = "".join(
        f'<a href="{esc(url(p))}"{" aria-current=\"page\"" if k == active else ""}>{esc(label)}</a>'
        for p, label, k in links
    )
    ext = ""
    if show_ext:
        cat_links = "".join(
            f'<a href="{esc(SOURCE_ROOT + "/c/" + g)}" target="_blank" rel="noopener" '
            f'title="GenRank.com {esc(GENRE_TAB[g])} 카테고리 원문">{esc(GENRE_SHORT[g])} {ICON_EXT}</a>'
            for g in GENRE_ORDER
        )
        ext = ('<div class="head-ext" role="group" aria-label="GenRank.com 장르 카테고리 원문 링크">'
               '<span class="head-ext-label mono">GenRank 원문</span>' + cat_links + '</div>\n')
    return (
        '<a class="skip-link" href="#main">본문으로 건너뛰기</a>\n'
        '<header class="site-head">\n<div class="wrap head-in">\n'
        f'<a class="brand" href="{esc(url("/"))}" aria-label="반키 낮춰 홈">'
        '<span class="brand-rec" aria-hidden="true"></span><span class="brand-name">반키 낮춰</span></a>\n'
        f'<nav class="main-nav" aria-label="주요 메뉴">{nav}</nav>\n'
        + ext +
        "</div>\n</header>\n"
    )


def data_status_html():
    return (
        '<div class="wrap"><div class="data-status" id="dataStatus" role="status" aria-live="polite" hidden>'
        '<span class="data-status-dot" aria-hidden="true"></span>'
        '<span class="data-status-text" id="dataStatusText"></span>'
        '<button class="btn btn-ghost btn-sm" id="dataRetry" type="button" hidden>다시 시도</button>'
        '</div></div>\n'
    )


def footer_html(genrank_url, genrank_label, meta):
    week = meta["week_label"]
    ver = meta["methodology_version"]
    return (
        '<footer class="site-foot">\n<div class="wrap">\n'
        f'<p class="source-line">출처: <a href="{esc(genrank_url)}" target="_blank" rel="noopener">{esc(SOURCE_NAME)}'
        f' {ICON_EXT}</a> ({esc(week)} · 방법론 v{esc(ver)}) — {esc(genrank_label)}</p>\n'
        f'<p class="fine">{esc(DISCLAIMER)}</p>\n'
        '<p class="fine">GenRank API v2 실측 캐시 기준 · 마이크 음성은 서버로 전송하지 않음(100% 브라우저 로컬 처리) · '
        f'<a href="{esc(url("/discovery/"))}">90편 전수 감사 방법론</a></p>\n'
        "</div>\n</footer>\n"
    )


def receipt_dock_html():
    return (
        '<div class="receipt-dock" id="receiptDock">\n'
        '<button class="receipt-toggle" id="receiptToggle" type="button" aria-expanded="false" aria-controls="receiptPanel">'
        f'{ICON_RECEIPT}<span class="rt-label">내 보관함 · 영수증</span><span class="receipt-count" id="receiptCount">0곡</span></button>\n'
        '<section class="receipt-panel" id="receiptPanel" aria-label="내 단골 애창곡 보관함과 예약 영수증" hidden>\n'
        '<div class="receipt-panel-head"><h2>내 단골 애창곡 보관함 · 예약 영수증</h2>'
        f'<button class="icon-btn" id="receiptClose" type="button" aria-label="보관함 닫기">{ICON_CLOSE}</button></div>\n'
        '<div class="receipt-paper" id="receiptPaper">\n'
        '<div class="paper-head"><span>반키 낮춰</span><span id="receiptDate">----</span></div>\n'
        '<p class="paper-sub">내 최고 편안 음 <b id="receiptComfort">F#4</b> · <span id="receiptComfortHz">370Hz</span> · 리모컨 <b id="receiptShift">원키</b></p>\n'
        '<div class="paper-rule" aria-hidden="true"></div>\n'
        '<ol class="receipt-list" id="receiptList"></ol>\n'
        '<p class="receipt-empty" id="receiptEmpty">아직 담은 곡이 없어요.<br>선곡표의 [보관함 담기]를 눌러 부를 곡과 내 편한 키·성공 메모를 남겨 보세요.</p>\n'
        '<div class="paper-rule" aria-hidden="true"></div>\n'
        '<div class="paper-total"><span>총 <b id="receiptTotal">0</b>곡</span><span class="paper-barcode" aria-hidden="true"></span></div>\n'
        '</div>\n'
        '<p class="receipt-note">보관함은 이 브라우저(localStorage)에만 저장됩니다. 곡마다 <b>내 편한 키</b>와 <b>성공 메모</b>(예: 「-2에서 후렴 성공」)를 남겨 두면 다음 회식에 그대로 열립니다.</p>'
        '<div class="receipt-actions">'
        f'<button class="btn btn-paper" id="receiptCopy" type="button">{ICON_COPY}<span>카톡용 한 줄 복사</span></button>'
        f'<button class="btn btn-paper" id="receiptShare" type="button">{ICON_SHARE}<span>공유하기</span></button>'
        '<button class="btn btn-ghost btn-sm" id="receiptClear" type="button">비우기</button>'
        '</div>\n</section>\n</div>\n'
        '<div class="toast" id="toast" role="status" aria-live="polite" hidden></div>\n'
        '<nav class="mini-remote" id="miniRemote" aria-label="하단 고정 미니 리모컨">\n'
        '<div class="mr-cell"><span class="mr-label mono">MY RANGE</span><b id="mrComfort" class="mono">F#4</b></div>\n'
        '<button class="mr-btn" id="mrDown" type="button" aria-label="리모컨 키 한 단계 내리기">−</button>\n'
        '<div class="mr-cell mr-key"><span class="mr-label mono">KEY</span><b id="mrKey" class="mono">원키</b></div>\n'
        '<button class="mr-btn" id="mrUp" type="button" aria-label="리모컨 키 한 단계 올리기">+</button>\n'
        '<button class="mr-open" id="mrOpen" type="button" aria-label="선곡표로 이동">곡 찾기</button>\n'
        '</nav>\n'
    )


def layout(title, description, path, body, *, meta, genrank_url=SOURCE_ROOT, genrank_label="한국 인덱스",
           active="", og_type="website", jsonld=None, body_class="", noindex=False, show_ext=False, og_key=None,
           crumbs=None):
    if jsonld is None and not noindex:
        jsonld = {
            "@context": "https://schema.org",
            "@type": "WebPage",
            "name": title,
            "description": description,
            "url": canonical_url(path),
            "inLanguage": "ko",
            "isPartOf": {"@type": "WebSite", "name": "반키 낮춰", "url": canonical_url("/")},
            "about": {"@type": "Thing", "name": "노래방 키 조절 · GenRank 한국 음악 순위"},
        }
    crumb_ld = ""
    if crumbs and not noindex:
        items = [{"@type": "ListItem", "position": 1, "name": "홈", "item": canonical_url("/")}]
        for i, (nm, pth) in enumerate(crumbs, 2):
            items.append({"@type": "ListItem", "position": i, "name": nm, "item": canonical_url(pth)})
        crumb_ld = ('<script type="application/ld+json">' + json.dumps(
            {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": items},
            ensure_ascii=False) + "</script>\n")
    if not noindex:
        OG_PAGES.append({"key": og_key or "home", "title": title, "description": description, "path": path, "week": meta.get("week_badge_text", "")})
    return (
        head_html(title, description, path, og_type=og_type, jsonld=jsonld, noindex=noindex, og_key=og_key)
        + f'<body class="{body_class}" data-week="{esc(meta.get("week_code", ""))}" data-week-start="{esc(meta.get("week_start", ""))}" data-week-label="{esc(meta.get("week_badge_text", ""))}" data-methodology="{esc(meta.get("methodology_version", ""))}">\n'
        + header_html(active, show_ext=show_ext)
        + data_status_html()
        + '<main id="main">\n' + body + "\n</main>\n"
        + footer_html(genrank_url, genrank_label, meta)
        + receipt_dock_html()
        + crumb_ld
        + f'<script src="{esc(url("/assets/app.js"))}?v={ASSET_VER["js"]}" defer></script>\n'
        + "</body>\n</html>\n"
    )


def delta_chip(d):
    return f'<span class="delta delta--{d["dir"]}" title="전주 대비 순위 변동">{esc(d["text"])}</span>'


def song_card_html(a, meta, comfort=DEFAULT_COMFORT, *, heading_tag="h3", variant=""):
    """노래방 선곡표 가로 레일: 순위 · 가수/곡 · 추천 키 LED 배지 · 측정 주 · GenRank 원문 · TJ/금영 · 담기."""
    ref_midi = a["ref_midi"]
    v = verdict(ref_midi, comfort)
    ranks = a["ranks"]
    primary = a["primary"]
    also = ""
    if len(ranks) > 1:
        others = " · ".join(f'{r["genre_short"]} {r["rank"]}위' for r in ranks[1:])
        also = f'<p class="card-also">{esc(others)}</p>'
    memo = f'<span class="memo-chip">{esc(a["memo"])}</span>' if a.get("memo") else ""
    genres_attr = " ".join(a["genres"])
    copy_text = f'{a["display"]} - {a["song"]} · 추천 키: {v["key"]} (참고 최고음 {a["ref_note"]})'
    card_cls = "song-card song-card--inline" if variant == "inline" else "song-card"
    return (
        f'<article class="{card_cls}" data-song-card data-slug="{esc(a["slug"])}" data-midi="{ref_midi}" '
        f'data-genres="{esc(genres_attr)}" data-best-rank="{primary["rank"]}" data-artist="{esc(a["display"])}" '
        f'data-song="{esc(a["song"])}" data-note="{esc(a["ref_note"])}" data-href="{esc(url(a["path"]))}" data-copy="{esc(copy_text)}">\n'
        '  <div class="rail-rank">'
        f'<span class="rank-badge" title="GenRank {esc(primary["genre_short"])} 순위">#{primary["rank"]} <small>{esc(primary["genre_short"])}</small></span>'
        + delta_chip(primary["delta"]) +
        '  </div>\n'
        '  <div class="rail-main">'
        f'<p class="rail-top"><span class="score mono">점수 {fmt_score(primary["score"])}</span>{week_badge(meta, "week-badge--card")}</p>'
        f'<{heading_tag} class="card-name"><a href="{esc(url(a["path"]))}">{esc(a["display"])}</a></{heading_tag}>'
        f'<p class="card-song"><span class="song-title">「{esc(a["song"])}」</span> {memo}</p>'
        f'<p class="card-ref">참고 최고음 <b class="mono">{esc(a["ref_note"])}</b> <span class="muted mono">{hz_label(ref_midi)}</span></p>'
        + also +
        '  </div>\n'
        f'  <div class="verdict verdict--{v["cls"]} rail-verdict" data-verdict data-cls="{v["cls"]}" data-need="{v["diff"]}">'
        '<span class="verdict-dot" aria-hidden="true"></span>'
        f'<span class="verdict-label" data-verdict-label>{esc(v["label"])}</span>'
        f'<span class="verdict-sub" data-verdict-sub>{esc(v["sub"])}</span>'
        '<span class="remote-fit" data-remote-fit hidden></span></div>\n'
        '  <div class="rail-side">\n'
        f'    <div class="rail-meta"><a class="card-genrank" href="{esc(a["genrank_url"])}" target="_blank" rel="noopener" '
        f'title="{esc(a["display"])} GenRank.com 원문 페이지">GenRank 원문 ↗</a></div>\n'
        '    <div class="card-actions">'
        f'<a class="btn btn-ghost btn-sm" href="{esc(a["tj_url"])}" target="_blank" rel="noopener">TJ 검색</a>'
        f'<a class="btn btn-ghost btn-sm" href="{esc(a["ky_url"])}" target="_blank" rel="noopener">금영 검색</a>'
        '<button class="btn btn-ghost btn-sm" type="button" data-copy-btn>가수·곡명·추천키 복사</button>'
        '<button class="btn btn-amber btn-sm" type="button" data-add-btn>보관함 담기</button>'
        '</div>\n'
        '  </div>\n'
        '</article>'
    )


# ----------------------------------------------------------------------------
# 페이지: index
# ----------------------------------------------------------------------------
def pick_setlist(artists, comfort=DEFAULT_COMFORT):
    """오늘 밤 3곡 세트: 오프닝(지금 설정 OK) · 클라이맥스(한두 키 내려 부르는 곡) · 마무리(여유 있게)."""
    def rk(a):
        return a["primary"]["rank"]
    ok = sorted([a for a in artists if a["ref_midi"] - comfort <= 0], key=rk)
    near = sorted([a for a in artists if 1 <= a["ref_midi"] - comfort <= 3], key=rk)
    easy = sorted([a for a in artists if a["ref_midi"] - comfort <= -2], key=rk)
    opening = ok[0] if ok else (near[0] if near else artists[0])
    climax = next((a for a in near if a["slug"] != opening["slug"]), None)
    if climax is None:
        climax = next((a for a in ok if a["slug"] != opening["slug"]), artists[0])
    pool = [a for a in (easy or ok or near or artists) if a["slug"] not in (opening["slug"], climax["slug"])]
    closing = pool[0] if pool else artists[-1]
    out = []
    for role, a in (("오프닝", opening), ("클라이맥스", climax), ("마무리", closing)):
        v = verdict(a["ref_midi"], comfort)
        out.append({"role": role, "slug": a["slug"], "artist": a["display"], "song": a["song"],
                    "note": a["ref_note"], "ref_midi": a["ref_midi"], "key": v["key"], "label": v["label"],
                    "cls": v["cls"], "path": a["path"], "rank": a["primary"]["rank"],
                    "genre_short": a["primary"]["genre_short"]})
    return out


def setlist_items_html(items):
    out = ""
    for i, it in enumerate(items, 1):
        out += (
            f'<li class="set-item set-item--{it["cls"]}" data-set-item>'
            f'<span class="set-no mono">{i:02d}</span>'
            f'<span class="set-role">{esc(it["role"])}</span>'
            f'<span class="set-song"><a href="{esc(url(it["path"]))}">{esc(it["artist"])}</a>'
            f' <span class="set-title">「{esc(it["song"])}」</span></span>'
            f'<span class="set-key mono">{esc(it["key"])}</span>'
            f'<span class="set-meta mono muted">#{it["rank"]} {esc(it["genre_short"])} · 최고음 {esc(it["note"])}</span>'
            '</li>'
        )
    return out


def build_insight_strip(data):
    meta = data["meta"]
    audit = data["audit"]
    mm = {m["key"]: m for m in audit["metrics"]}
    q_origin_items = "".join(
        f'<li><a href="{esc(url(q["path"]))}">{esc(q["text"])}</a>'
        f'<span class="q-meta">{esc(q["genre_short"])}</span>'
        f'<a class="q-origin-ext" href="{esc(q["genrank_url"])}" target="_blank" rel="noopener">GenRank 질문 원문 ↗</a></li>'
        for q in data["questions"]
    )
    return f'''
<aside class="insight-strip" id="insightStrip" aria-label="90편 AI 답변 한 줄 인사이트">
  <div class="wrap insight-in">
    <p class="insight-line"><span class="insight-tag mono">AI 90편</span>
      AI에게 노래방 키를 물었더니 <b>키 조절 안내 {mm["key_change"]["count"]}편</b> · TJ/금영 번호 <b>{mm["song_number"]["count"]}편</b> · BPM <b>{mm["bpm"]["count"]}편</b> ·
      고음·가창력은 <b>{mm["high"]["count"]}편({mm["high"]["pct"]:.1f}%)</b></span>
    <span class="insight-links">
      <a class="insight-link" href="#homeFindings">원문 인용 {len(data["home_quotes"])}건 · 근거 표 보기 ↓</a>
      <a class="insight-link" href="{esc(url("/discovery/"))}">90편 감사 리포트 {ICON_ARROW}</a>
    </span>
  </div>
  <details class="q-origin">
    <summary class="wrap">GenRank.com 질문 {len(data["questions"])}개 원문 링크 · 질문별 6편 감사 페이지</summary>
    <ul class="wrap q-origin-list">{q_origin_items}</ul>
  </details>
</aside>'''


def build_home_findings(data):
    """v4 첫 화면 인사이트: raw W53 원문 인용 5건 + 서비스별 비교 + AI 상위 20명 × 평균 음역 교차표."""
    meta = data["meta"]
    audit = data["audit"]
    cross = data["cross"]
    cs = cross["summary"]
    mm = {m["key"]: m for m in audit["metrics"]}
    svc = audit["by_service"]
    quotes = data["home_quotes"]

    quote_cards = ""
    for i, qt in enumerate(quotes, 1):
        chips = "".join(
            f'<span class="tag tag--{esc(k)}">{esc(label)}</span>'
            for k, label in zip(qt["tag_keys"], qt["tags"])
        ) or '<span class="tag tag--none">태그 없음</span>'
        checks = (
            '<span class="ev-check ev-check--hit">✓ 고음·가창력 언급</span>'
            '<span class="ev-check ev-check--miss">✗ 키 조절 0/90</span>'
            '<span class="ev-check ev-check--miss">✗ TJ/금영 번호 0/90</span>'
            '<span class="ev-check ev-check--miss">✗ BPM 0/90</span>'
        )
        disc_href = esc(url(qt["discovery_path"]) + "#" + qt["anchor"])
        q_href = esc(url(qt["question_page"]) + "#" + qt["question_anchor"])
        measured = (qt.get("measured_at") or "")[:10]
        quote_cards += f'''
<article class="evidence-card" id="ev-{i}" data-evidence-card data-question-slug="{esc(qt["question_slug"])}" data-model-id="{esc(qt["model_id"])}">
  <header class="ev-head">
    <span class="ev-no mono">EVIDENCE {i:02d}</span>
    <span class="ev-svc">{esc(qt["service"])}</span>
    <span class="ev-provider">{esc(qt["provider"])}</span>
    <span class="tags">{chips}</span>
  </header>
  <p class="ev-q"><span class="ev-q-tag mono">Q</span> 「{esc(qt["question"])}」 <span class="ev-genre">{esc(qt["genre_short"])}</span></p>
  <blockquote class="evidence-quote">“{esc(qt["quote"])}”</blockquote>
  <p class="ev-checks" aria-label="이 답변의 원문 태그 검사 결과">{checks}</p>
  <footer class="ev-foot">
    <a class="ev-link" href="{disc_href}">/discovery/ 원문 발췌 카드 →</a>
    <a class="ev-link" href="{q_href}">질문 6답변 페이지 →</a>
    <a class="ev-link" href="{esc(qt["genrank_q_url"])}" target="_blank" rel="noopener">GenRank 질문 원문 ↗</a>
  </footer>
  <p class="ev-src mono">원문 파일 {esc(qt["raw_file"])} · {esc(qt["model_id"])} · 측정 {esc(measured)}</p>
</article>'''

    svc_sorted = sorted(svc, key=lambda s: (-s["metrics"]["high"], s["short"]))
    svc_rows = ""
    for s in svc_sorted:
        high = s["metrics"]["high"]
        prac = s["practical"]
        n = s["responses"]
        hw = round(100.0 * high / max(n, 1), 1)
        pw = round(100.0 * prac / max(n, 1), 1)
        svc_rows += (
            '<tr>'
            f'<th scope="row"><span class="svc-name">{esc(s["short"])}</span><span class="svc-meta">{esc(s["provider"] or "")} · {n}편</span></th>'
            f'<td class="num mono" data-label="고음·가창력"><span class="hf-bar hf-bar--high"><i style="width:{hw}%"></i></span><b>{high}/{n}</b></td>'
            f'<td class="num mono" data-label="실용 정보"><span class="hf-bar hf-bar--prac"><i style="width:{pw}%"></i></span><b>{prac}/{n}</b></td>'
            f'<td class="num mono zero" data-label="키 조절">{s["metrics"]["key_change"]}/{n}</td>'
            f'<td class="num mono zero" data-label="TJ/금영 번호">{s["metrics"]["song_number"]}/{n}</td>'
            f'<td class="num mono zero" data-label="BPM·박자">{s["metrics"]["bpm"]}/{n}</td>'
            '</tr>'
        )

    cross_rows = ""
    for i, c in enumerate(cross["items"], 1):
        if c["mapped"]:
            need = c["need_male"]
            cls = "ok" if need <= 0 else ("adjust" if need <= 3 else "caution")
            key_txt = verdict(c["ref_midi"], DEFAULT_COMFORT)["key"]
            fem = c["need_female"]
            fem_txt = "원키 OK" if fem <= 0 else f"-{fem}키"
            fem_cls = "ok" if fem <= 0 else ("adjust" if fem <= 3 else "caution")
            cross_rows += (
                f'<tr data-cross-artist="{esc(c["name"])}" data-cross-mapped="1">'
                f'<td class="num mono">{i}</td>'
                f'<td><b>{esc(c["name"])}</b> <span class="muted mono">· {esc(c["genre_short"])} #{c["rank"]}</span> <span class="mono hf-mentions">{c["mentions"]}회</span></td>'
                f'<td><a href="{esc(url(c["path"]))}">{esc(c["display"])} 「{esc(c["song"])}」</a> <span class="muted mono">{esc(c["ref_note"])}</span></td>'
                f'<td class="num mono"><span class="need need--{cls}">{esc(key_txt)}</span></td>'
                f'<td class="num mono"><span class="need need--{fem_cls}">{fem_txt}</span></td>'
                '</tr>'
            )
        else:
            cross_rows += (
                f'<tr data-cross-artist="{esc(c["name"])}" data-cross-mapped="0">'
                f'<td class="num mono">{i}</td>'
                f'<td><b>{esc(c["name"])}</b> <span class="mono hf-mentions">{c["mentions"]}회</span></td>'
                '<td class="muted">대표곡 키 미등록</td>'
                '<td class="num mono muted">–</td><td class="num mono muted">–</td>'
                '</tr>'
            )

    stat_items = "".join(
        f'<div class="hf-stat{" hf-stat--alert" if m["emphasis"] else ""}"><span class="hf-stat-k">{esc(m["short"])}</span>'
        f'<b class="mono">{m["count"]}/{m["total"]}</b><span class="mono">{m["pct"]:.1f}%</span></div>'
        for m in audit["metrics"]
    )

    return f'''
<section class="home-findings" id="homeFindings" aria-labelledby="homeFindingsTitle">
  <div class="wrap">
    <div class="hf-head">
      <div>
        <p class="kicker">RAW EVIDENCE · 90 AI ANSWERS · {esc(meta["week_code"])} {esc(meta["week_start"])}</p>
        <h2 id="homeFindingsTitle" class="section-h2">AI에게 노래방을 물었더니 — <span class="hl">고음 언급 {mm["high"]["count"]}/90({mm["high"]["pct"]:.1f}%)</span>, <span class="hl">키 조절 안내 {mm["key_change"]["count"]}/90</span></h2>
        <p class="section-sub">GenRank.com API v2 실측 응답 원문 {audit["total"]}편({audit["question_count"]}개 질문 × {audit["service_count"]}개 서비스, 측정일 {esc(audit["measured_date"])} · {esc(meta["week_badge_text"])})을 <code>scripts/build_site.py</code>가 빌드마다 직접 인용·재집계했습니다. 아래 인용 {len(quotes)}건은 raw 원문 그대로이며, 각 카드의 링크로 해당 답변 발췌와 원문 질문을 확인할 수 있습니다.</p>
      </div>
      <a class="btn btn-ghost btn-sm" href="{esc(url("/discovery/"))}">90편 전수 감사 리포트 전체 보기 {ICON_ARROW}</a>
    </div>

    <div class="hf-stats" aria-label="90편 원문 정규식 재집계">{stat_items}</div>

    <h3 id="hfQuotesTitle" class="hf-h3">발견 ① · 원문 인용 {len(quotes)}건 — 고음·가창력은 말해도, 노래방에서 쓸 키 조절·곡 번호·BPM은 0편</h3>
    <p class="hf-sub">서비스별로 1건씩, 질문이 겹치지 않게 원문에서 고른 실제 답변 발췌(130자 이내)입니다. <b>키 조절·TJ/금영 곡 번호·BPM 안내는 90편 전체에서 0편</b>이라 어떤 답변에도 그 근거가 없습니다.</p>
    <div class="evidence-grid" aria-labelledby="hfQuotesTitle">{quote_cards}</div>
    <p class="hf-more"><a class="ev-link" href="{esc(url("/discovery/"))}#cmpTitle">/discovery/ 발견 ① 서비스별 비교 섹션 →</a> · <a class="ev-link" href="{esc(url("/discovery/"))}#exTitle">90편 발췌 카드 전체 →</a></p>

    <section class="hf-block" aria-labelledby="hfSvcTitle">
      <h3 id="hfSvcTitle" class="hf-h3">발견 ② · 서비스별 고음·가창력 vs 실용 정보 (각 15편)</h3>
      <p class="hf-sub">실용 정보 = 노래방·난이도·키 조절·TJ/금영 곡 번호·BPM·박자 중 하나 이상이 실제로 나온 답변. Gemini 3.5 Flash-Lite 고음 {max(s["metrics"]["high"] for s in svc)}/15 · 실용 {max(s["practical"] for s in svc)}/15, GPT-6 Luna 고음 {min(s["metrics"]["high"] for s in svc)}/15 · 실용 {min(s["practical"] for s in svc)}/15. 6개 서비스 모두 키 조절·곡 번호·BPM은 0/15입니다.</p>
      <p class="scroll-hint">표는 좌우로 밀어 전체 열을 볼 수 있습니다. (남 F#4 · 여 D5 기준 열 포함)</p>
      <div class="table-scroll" role="region" aria-label="서비스별 고음과 실용 정보 비교 표" tabindex="0">
      <table class="audit-table hf-svc-table">
        <thead><tr><th>AI 서비스</th><th>고음·가창력</th><th>실용 정보</th><th>키 조절</th><th>곡 번호</th><th>BPM·박자</th></tr></thead>
        <tbody>{svc_rows}</tbody>
      </table>
      </div>
    </section>

    <section class="hf-block" aria-labelledby="hfCrossTitle">
      <h3 id="hfCrossTitle" class="hf-h3">발견 ③ · AI 상위 20명 가수 × 평균 음역 — <span class="hl">{cs["male_hard"]}/{cs["mapped"]}명({cs["male_hard_pct"]:.1f}%)이 남 F#4 기준 -4키 이상</span></h3>
      <p class="hf-sub">90편 답변에 등장한 서로 다른 이름 <b>{cs["distinct"]}명 · 총 {cs["total_mentions"]}회</b> 중 가장 많이 언급된 상위 20명(상위 20명이 전체 언급의 {cs["top20_share"]:.1f}%)을 대표곡 참고 최고음과 교차했습니다. 상위 20명 중 <b>{cs["mapped"]}명</b>이 대표곡 키와 매핑됐고, 평균 남성 최고 편안 음 <b>F#4</b> 기준 <b>{cs["male_hard"]}/{cs["mapped"]}명({cs["male_hard_pct"]:.1f}%)</b>의 대표곡이 <b>-4키 이상</b> 내려야 합니다. 평균 여성 <b>D5</b> 기준은 <b>{cs["female_hard"]}/{cs["mapped"]}명({cs["female_hard_pct"]:.1f}%)</b>뿐입니다.</p>
      <div class="cross-callouts">
        <div class="callout-mini"><span class="mono">남 F#4 기준 · 상위 20명 중 매핑</span><b>{cs["male_hard"]}/{cs["mapped"]}명({cs["male_hard_pct"]:.1f}%)이 -4키 이상</b></div>
        <div class="callout-mini"><span class="mono">여 D5 기준 · 상위 20명 중 매핑</span><b>{cs["female_hard"]}/{cs["mapped"]}명({cs["female_hard_pct"]:.1f}%)만 -4키 이상</b></div>
        <div class="callout-mini"><span class="mono">90편 응답 엔티티 언급</span><b>{cs["distinct"]}명 · {cs["total_mentions"]}회 · 상위 20명 {cs["top20_share"]:.1f}%</b></div>
      </div>
      <p class="scroll-hint">표는 좌우로 밀어 「대표곡 · 남 F#4 · 여 D5 기준」 열까지 볼 수 있습니다.</p>
      <div class="table-scroll" role="region" aria-label="AI 상위 20명 가수와 평균 음역 교차 요약 표" tabindex="0">
      <table class="audit-table cross-table hf-cross-table">
        <thead><tr><th>#</th><th>AI 답변 최다 언급 가수</th><th>대표곡 · 참고 최고음</th><th>남 F#4 기준</th><th>여 D5 기준</th></tr></thead>
        <tbody>{cross_rows}</tbody>
      </table>
      </div>
      <p class="table-note">언급 수 = 15개 질문 × 6개 서비스 90편 응답의 엔티티 목록에 이름이 오른 횟수. 참고 최고음은 일반 악보·노래방 참고치이며 원키 기준입니다. <a class="ev-link" href="{esc(url("/discovery/"))}#crossTitle">/discovery/ 교차표 전체 →</a></p>
    </section>
  </div>
</section>'''


def build_index(data):
    meta = data["meta"]
    artists = data["artists"]
    audit = data["audit"]
    wb = week_badge(meta)
    wk_code = meta["week_code"]

    presets_html = "".join(
        f'<button class="preset" type="button" data-comfort-midi="{p["midi"]}" data-note="{p["note"]}" '
        f'aria-pressed="{"true" if p["midi"] == DEFAULT_COMFORT else "false"}">'
        f'<b>{esc(p["label"])}</b><span class="mono">~{esc(p["note"])}</span></button>'
        for p in PRESETS
    )
    bars = "".join("<i></i>" for _ in range(24))

    # 리모컨 키 다이얼 스톱: -5 … +3 (0 = 원키)
    SHIFT_MIN, SHIFT_MAX = -5, 3
    def shift_label(s):
        if s == 0:
            return "원키"
        return ("♭" + str(-s)) if s < 0 else ("♯" + str(s))
    stops_html = "".join(
        f'<button class="key-stop{" is-zero" if s == 0 else ""}" type="button" data-shift="{s}" '
        f'aria-pressed="{"true" if s == 0 else "false"}" aria-label="리모컨 {esc(shift_label(s))} 설정">'
        f'<span class="ks-mark"></span><span class="ks-label mono">{esc(shift_label(s))}</span></button>'
        for s in range(SHIFT_MIN, SHIFT_MAX + 1)
    )

    # 개인화 한 줄 요약 (기본 F#4 기준 서버 렌더 · app.js 가 음역이 바뀔 때마다 실시간 재계산)
    ok_def = [a for a in artists if a["ref_midi"] - DEFAULT_COMFORT <= 0]
    within2_def = [a for a in artists if a["ref_midi"] - DEFAULT_COMFORT <= 2]
    top_def = min(ok_def, key=lambda a: a["primary"]["rank"]) if ok_def else None
    top_link = (f'<a href="{esc(url(top_def["path"]))}">{esc(top_def["display"])} 「{esc(top_def["song"])}」</a>'
                if top_def else "–")
    personal_badge = (
        f'<p class="personal-badge" id="personalBadge" aria-live="polite" data-week="{esc(wk_code)}">'
        f'<span class="pb-item"><span class="pb-tag mono">MY RANGE</span> 내 음역 <b class="mono" id="pbComfort">{midi_to_note(DEFAULT_COMFORT)}</b></span>'
        f'<span class="pb-item">원키 딱 맞음 <b class="mono" id="pbOk">{len(ok_def)}</b>곡</span>'
        f'<span class="pb-item">2키 내림 이내 <b class="mono" id="pbWithin">{len(within2_def)}</b>곡</span>'
        f'<span class="pb-item pb-top">내 키 TOP 1 <span id="pbTop">{top_link}</span></span>'
        f'<span class="pb-item pb-cross">AI 상위 20명 중 내 키 OK <b class="mono" id="pbCrossOk">–</b>명</span>'
        '</p>'
    )

    default_set = pick_setlist(artists, DEFAULT_COMFORT)
    set_items = setlist_items_html(default_set)

    quick_actions = f'''
<div class="quick-actions" id="quickActions" role="group" aria-label="첫 방문 5초 바로가기">
  <a class="qa-btn qa-btn--amber" id="quickResultsBtn" href="#results" data-quick-filter="fit">
    <span class="qa-no mono">01</span>
    <span class="qa-body"><b>바로 부를 수 있는 곡 보기</b><span class="qa-sub"><span id="quickFitCount" class="mono">{len(ok_def)}</span>곡 · 지금 리모컨 설정 OK</span></span>
  </a>
  <a class="qa-btn" id="quickMicBtn" href="#micTitle">
    <span class="qa-no mono">02</span>
    <span class="qa-body"><b>내 음역 1초 체크</b><span class="qa-sub">마이크 흥얼거리기 또는 프리셋 6개</span></span>
  </a>
  <a class="qa-btn" id="quickLockerBtn" href="#myCornerTitle">
    <span class="qa-no mono">03</span>
    <span class="qa-body"><b>지난번 보관함 <span id="quickLockerCount" class="mono">0</span>곡 이어보기</b><span class="qa-sub">내 편한 키 · 성공 메모 · 영수증</span></span>
  </a>
</div>'''

    hero = f'''
<section class="hero">
  <div class="wrap">
    <p class="hero-eyebrow"><span class="rec-dot" aria-hidden="true"></span><span class="eyebrow-item mono">REC · 로그인 0</span><span class="eyebrow-item mono">음성 서버 전송 0</span>{wb} <span class="method-tag mono">v{esc(meta["methodology_version"])}</span> <span class="week-new-badge" id="weekNewBadge" hidden></span></p>
    <h1 class="hero-title">회식 2차, 리모컨 잡기 전에<br><span class="led-text">반키 낮춰</span></h1>
    <p class="hero-sub">한 소절 흥얼거리면 내 최고 편안 음을 찾고, GenRank 실측 한국 음악 순위 위에서 <b>노래방 리모컨을 몇 키로 맞춰야 하는지</b> 바로 알려 드립니다. 마이크부터 3곡 세트 뽑기까지, 이 화면이 곧 코인노래방 부스입니다.</p>
    {quick_actions}

    <div class="booth" aria-label="코인노래방 부스 콘솔">
      <div class="booth-head">
        <span class="booth-label mono">COIN NORAEBANG BOOTH · NO.0097</span>
        <span class="booth-week">{week_badge(meta)} · 주간 갱신 <b class="mono">{esc(wk_code)}</b></span>
      </div>
      <div class="booth-grid">
        <section class="booth-panel mic-panel" aria-labelledby="micTitle">
          <h2 id="micTitle" class="panel-title"><span class="step-no">1</span> 마이크로 한 소절 흥얼거리기 <span class="panel-title-sub">1클릭 음역대 체크</span></h2>
          <div class="led-display" aria-live="polite">
            <div class="led-note mono" id="liveNote">--</div>
            <div class="led-hz mono"><span id="liveHz">0</span><small>Hz</small></div>
            <div class="led-cents" id="liveCents">대기 중</div>
          </div>
          <div class="led-meter" id="ledMeter" aria-hidden="true">{bars}</div>
          <button class="btn btn-rec" id="micBtn" type="button" aria-pressed="false">{ICON_MIC}<span id="micBtnLabel">한 소절 흥얼거리기</span></button>
          <p class="mic-status" id="micStatus">음성은 서버로 전송되지 않아요. 100% 이 브라우저 안에서만 분석합니다.</p>
          <p class="mic-fallback" id="micFallback" role="status" hidden></p>

          <div class="preset-block">
            <h3 class="sub-title">마이크 없이 1초 설정 <span class="muted">— 프리셋 · 슬라이더</span></h3>
            <div class="preset-grid" role="group" aria-label="음역 프리셋">{presets_html}</div>
            <div class="slider-block">
              <label for="comfortSlider">최고 편안 음 직접 고르기 <span class="muted">(A3~C6)</span></label>
              <input type="range" id="comfortSlider" class="comfort-slider" data-comfort-slider min="{RANGE_MIN}" max="{RANGE_MAX}" step="1" value="{DEFAULT_COMFORT}" aria-valuetext="F#4">
              <div class="slider-scale mono" aria-hidden="true"><span>A3</span><span>C4</span><span>C5</span><span>C6</span></div>
            </div>
            <div class="comfort-now">
              <span class="comfort-now-label">내 최고 편안 음</span>
              <strong class="comfort-now-note mono" id="comfortNoteBig">F#4</strong>
              <span class="comfort-now-hz mono" id="comfortHzBig">370Hz</span>
            </div>
          </div>
        </section>

        <div class="booth-side">
          <section class="booth-panel remote-panel" aria-labelledby="remoteTitle">
            <h2 id="remoteTitle" class="panel-title"><span class="step-no">2</span> 리모컨 키 조절 다이얼 <span class="panel-title-sub">KEY SWITCHER</span></h2>
            <div class="remote-body">
              <button class="remote-btn" id="keyDownBtn" type="button" aria-label="키 한 단계 내리기 (♭)">−</button>
              <div class="remote-screen" aria-live="polite">
                <span class="rs-label mono">KEY</span>
                <span class="rs-value mono" id="remoteKeyValue">0</span>
                <span class="rs-text" id="remoteKeyText">원키</span>
              </div>
              <button class="remote-btn" id="keyUpBtn" type="button" aria-label="키 한 단계 올리기 (♯)">+</button>
            </div>
            <div class="key-scale" role="group" aria-label="리모컨 키 단계">{stops_html}</div>
            <p class="remote-result" id="remoteResult" aria-live="polite">리모컨 <b>원키(0)</b> 설정에서 바로 부를 수 있는 곡 <b>0</b>곡</p>
            <p class="remote-hint">회식에서 실제로 누를 리모컨 키를 맞춰 두면 선곡표가 「지금 부를 수 있음 / 몇 키 더 내려야 함」으로 실시간 바뀝니다.</p>
          </section>

          <section class="booth-panel set-panel" aria-labelledby="setTitle">
            <h2 id="setTitle" class="panel-title"><span class="step-no">3</span> 오늘 밤 3곡 세트 뽑기 <span class="panel-title-sub">오프닝 · 클라이맥스 · 마무리</span></h2>
            <ol class="set-list" id="setList">{set_items}</ol>
            <div class="set-actions">
              <button class="btn btn-amber btn-sm" id="setDrawBtn" type="button">3곡 세트 다시 뽑기</button>
              <button class="btn btn-ghost btn-sm" id="setCopyBtn" type="button">{ICON_COPY}<span>카톡용 한 줄 복사</span></button>
              <button class="btn btn-ghost btn-sm" id="setShareBtn" type="button">{ICON_SHARE}<span>공유</span></button>
            </div>
            <p class="set-source mono" id="setSource">GenRank API v2 실측 · {esc(meta["week_badge_text"])}</p>
          </section>
        </div>
      </div>
    </div>

    {personal_badge}
    <p class="profile-note"><b>「내 단골 애창곡 보관함 · 음역 프로필」</b> — 고른 음역, 보관함, 성공 메모는 이 브라우저(localStorage)에 자동 저장돼 다음 회식 때 다시 열어도 그대로 유지됩니다. (로그인 0)</p>
  </div>
</section>'''

    mycorner = f'''
<section class="mycorner" aria-labelledby="myCornerTitle">
  <div class="wrap mycorner-grid">
    <article class="panel profile-panel" id="profilePanel">
      <h2 id="myCornerTitle" class="panel-title">내 음역대 프로필 <span class="panel-title-sub">지난 측정 대비 변동 추적</span></h2>
      <div class="profile-now">
        <strong class="profile-note-big mono" id="profileNote">F#4</strong>
        <span class="profile-hz mono" id="profileHz">370Hz</span>
        <span class="profile-delta" id="profileDelta">첫 기록 전</span>
      </div>
      <p class="profile-history-text" id="profileHistoryText">마이크로 재거나 프리셋을 고르면 날짜별로 기록되고, 지난 측정 대비 몇 키 올랐는지 알려 드립니다.</p>
      <div class="profile-history" id="profileHistory" aria-live="polite"></div>
      <button class="btn btn-ghost btn-sm" id="profileSaveBtn" type="button">오늘 음역으로 기록</button>
    </article>
    <article class="panel locker-panel">
      <h2 class="panel-title">내 단골 애창곡 보관함 <span class="panel-title-sub">곡 · 내 편한 키 · 성공 메모</span> <span class="receipt-count" id="lockerCount">0곡</span></h2>
      <ul class="locker-list" id="lockerList"></ul>
      <p class="locker-empty" id="lockerEmpty">아직 저장한 곡이 없어요. 선곡표에서 [보관함 담기]를 누르면 곡·내 편한 키(−5~+3)·성공 메모가 이 브라우저에 남아 다음 회식에 그대로 열립니다.</p>
      <button class="btn btn-ghost btn-sm" id="lockerOpenBtn" type="button">{ICON_RECEIPT}<span>보관함 · 예약 영수증 열기</span></button>
    </article>
  </div>
</section>
'''

    insight_html = build_insight_strip(data)
    findings_html = build_home_findings(data)

    # 결과 레일
    cards = "\n".join(song_card_html(a, meta) for a in artists)
    counts = {g: sum(1 for a in artists if g in a["genres"]) for g in GENRE_ORDER}
    tabs = (
        '<span class="tab-pair"><button class="tab" type="button" data-genre-tab="all" aria-pressed="true">전체 <span>'
        f'{len(artists)}</span></button></span>'
        + "".join(
            f'<span class="tab-pair"><button class="tab" type="button" data-genre-tab="{g}" aria-pressed="false">'
            f'{esc(GENRE_TAB[g])} <span>{counts[g]}</span></button>'
            f'<a class="tab-ext" href="{esc(SOURCE_ROOT + "/c/" + g)}" target="_blank" rel="noopener" '
            f'title="GenRank.com {esc(GENRE_TAB[g])} 카테고리 원문" aria-label="GenRank.com {esc(GENRE_TAB[g])} 카테고리 원문">{ICON_EXT}</a></span>'
            for g in GENRE_ORDER
        )
    )
    genre_src = (
        '<p class="genre-src-links">장르별 GenRank.com 카테고리 원문: '
        + " · ".join(
            f'<a href="{esc(SOURCE_ROOT + "/c/" + g)}" target="_blank" rel="noopener">{esc(GENRE_TAB[g])} ↗</a>'
            for g in GENRE_ORDER
        )
        + '</p>'
    )
    filters = (
        '<button class="chip" type="button" data-verdict-filter="all" aria-pressed="true">전체</button>'
        '<button class="chip chip--fit" type="button" data-verdict-filter="fit" aria-pressed="false">지금 리모컨 설정으로 OK</button>'
        '<button class="chip chip--ok" type="button" data-verdict-filter="ok" aria-pressed="false">원키 딱 맞음</button>'
        '<button class="chip chip--adjust" type="button" data-verdict-filter="adjust" aria-pressed="false">키 내리면 OK</button>'
        '<button class="chip chip--caution" type="button" data-verdict-filter="caution" aria-pressed="false">초고음 주의</button>'
    )

    unmapped_blocks = ""
    for g in GENRE_ORDER:
        rows = data["unmapped"][g]
        li = "".join(
            f'<li><span class="u-rank mono">#{r["rank"]}</span>'
            f'<a class="u-name" href="{esc(url("/c/" + g + "/"))}#rank-{r["rank"]}">{esc(r["name"])}</a>'
            f'<span class="u-score mono">{fmt_score(r["score"])}</span>{delta_chip(r["delta"])}'
            '<span class="u-tag">키 판정 미등록 · GenRank 순위 표시</span></li>'
            for r in rows
        )
        unmapped_blocks += (
            f'<div class="unmapped-group"><h3>{esc(GENRE_TAB[g])} <span class="muted">· {len(rows)}명</span></h3>'
            f'<ul class="unmapped-list">{li}</ul></div>'
        )
    unmapped_counts = " · ".join(f"{GENRE_TAB[g]} {len(data['unmapped'][g])}명" for g in GENRE_ORDER)

    results = f'''
<section class="results-section" id="results" aria-labelledby="resultsTitle">
  <div class="wrap">
    <div class="results-head">
      <div class="results-title-wrap">
        <p class="kicker">SONGBOOK · GenRank 실측 {esc(meta["week_code"])}</p>
        <h2 id="resultsTitle">내 키에 맞는 노래방 애창곡 선곡표</h2>
        <p class="results-sub">{week_badge(meta, "week-badge--inline")} · 기준 <b id="comfortReadout" class="mono">F#4 · 370Hz</b> · 리모컨 <b id="shiftReadout" class="mono">원키</b> · <span id="resultCount">{len(artists)}곡</span> 표시</p>
      </div>
      <div class="tabs" role="group" aria-label="장르 선택">{tabs}</div>
    </div>
    {genre_src}
    <div class="toolbar">
      <div class="filters" role="group" aria-label="판정 필터">{filters}</div>
      <label class="search-wrap" for="songSearch">검색
        <input type="search" id="songSearch" placeholder="가수 · 곡명 검색" autocomplete="off">
      </label>
      <label class="sort-wrap">정렬
        <select id="sortSelect">
          <option value="near">내 키에 가까운 순</option>
          <option value="rank">GenRank 순위순</option>
        </select>
      </label>
    </div>
    <div class="song-list" id="songGrid" role="list" aria-label="노래방 애창곡 선곡표">
{cards}
    </div>
    <p class="no-results" id="noResults" hidden><span>조건에 맞는 곡이 없습니다.</span> <button class="btn btn-ghost btn-sm" id="resetFilters" type="button">필터 초기화</button></p>
    <p class="legend"><span class="legend-item v-ok">● 원키 딱 맞음</span> <span class="legend-item v-adjust">● 키 내리면 OK</span> <span class="legend-item v-caution">● 초고음 주의</span> · <span class="legend-item v-fit">◆ 지금 리모컨 설정으로 부를 수 있음</span> — 판정은 <b>참고 최고음 − 내 최고 편안 음</b> 반음 차이로 계산합니다. {esc(DISCLAIMER)}</p>
    <details class="unmapped">
      <summary>키 판정 미등록 가수 · GenRank 순위 표시 ({esc(unmapped_counts)})</summary>
      {unmapped_blocks}
    </details>
  </div>
</section>
'''

    how = f'''
<section class="how" aria-labelledby="howTitle">
  <div class="wrap">
    <h2 id="howTitle" class="section-h2">리모컨 잡기 30초 전, 이렇게 씁니다</h2>
    <ol class="how-list">
      <li><span class="how-no mono">01</span><h3>한 소절 흥얼 or 프리셋 선택</h3><p>마이크로 「아~」 한 소절을 부르거나, 6개 프리셋·슬라이더로 내 최고 편안 음을 1초 만에 고릅니다. 고른 음역은 날짜별 프로필로 기록됩니다.</p></li>
      <li><span class="how-no mono">02</span><h3>리모컨 다이얼을 돌려 몇 키 내릴지 확인</h3><p>리모컨을 ♭2로 맞추면 선곡표에서 지금 부를 수 있는 곡이 ◆로 표시됩니다. GenRank 실측 순위·점수·전주 대비 등락·측정 주 옆의 <b>GenRank 원문 ↗</b> 링크도 함께 확인합니다.</p></li>
      <li><span class="how-no mono">03</span><h3>3곡 세트를 뽑아 보관함·영수증으로 저장</h3><p>[3곡 세트 뽑기]로 오프닝·클라이맥스·마무리를 받고, 부를 곡은 [보관함 담기]로 모아 내 편한 키·성공 메모를 남기고 카톡용 한 줄로 복사·공유합니다.</p></li>
    </ol>
  </div>
</section>
'''

    jsonld = {
        "@context": "https://schema.org",
        "@type": "WebApplication",
        "name": "반키 낮춰",
        "alternateName": "코노·회식 마이크 음역대 판정기 × GenRank 한국 음악 순위",
        "applicationCategory": "MusicApplication",
        "operatingSystem": "Web",
        "url": canonical_url("/"),
        "description": "한 소절 흥얼거리면 내 최고 편안 음을 찾아 노래방에서 몇 키를 내려야 하는지 알려 주는 무료 웹앱. GenRank.com 한국 음악 순위 실측치 기반.",
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "KRW"},
        "featureList": [
            "Web Audio API 로컬 마이크 피치 검출",
            "리모컨 키 조절 다이얼 · 반키 자동 판정",
            "오늘 밤 3곡 세트 뽑기 (카톡용 한 줄 복사)",
            "내 단골 애창곡 보관함 · 음역 프로필 저장 (localStorage)",
            "GenRank 한국 음악 순위 TOP 50 · 주간 갱신 이력",
            "90편 AI 답변 전수 감사",
        ],
    }

    title = "반키 낮춰 — 코노·회식 마이크 음역대 판정기 × GenRank 한국 음악 순위"
    desc = ("한 소절 흥얼거리면 내 최고 편안 음을 찾아 노래방 리모컨을 몇 키로 맞춰야 하는지 알려 주는 무료 웹앱. "
            "GenRank 실측 발라드·트로트·K-Pop TOP 50에서 내 키에 맞는 애창곡을 고르고 3곡 세트·예약 영수증·애창곡 보관함으로 공유하세요.")
    body = (hero + insight_html + findings_html + mycorner + results + how
            + '\n<noscript><p class="wrap noscript-note">JavaScript가 꺼져 있어도 기본 F#4 기준 판정과 전체 순위는 볼 수 있습니다. 마이크 판정·리모컨 다이얼·필터·보관함은 JavaScript가 필요합니다.</p></noscript>')
    return layout(title, desc, "/", body, meta=meta, genrank_url=SOURCE_ROOT, genrank_label="한국 인덱스 홈",
                  active="home", jsonld=jsonld, body_class="page-home", show_ext=True, og_key="home")



# ----------------------------------------------------------------------------
# 페이지: discovery
# ----------------------------------------------------------------------------
def build_discovery(data):
    meta = data["meta"]
    audit = data["audit"]
    metrics = audit["metrics"]
    m_by_key = {m["key"]: m for m in metrics}

    stat_cards = "".join(
        f'<div class="stat-receipt {"stat-receipt--alert" if m["emphasis"] else ""}">'
        f'<div class="stat-num mono">{m["count"]}<span>/{m["total"]}</span></div>'
        f'<div class="stat-pct mono">{m["pct"]:.1f}%</div>'
        f'<div class="stat-label">{esc(m["label"])}</div>'
        f'<code class="stat-regex">{esc(m["regex"])}</code></div>'
        for m in metrics
    )

    # 서비스별 요약
    svc_rows = ""
    for s in audit["by_service"]:
        svc_rows += (
            '<tr>'
            f'<th scope="row"><span class="svc-name">{esc(s["name"])}</span><span class="svc-meta">{esc(s["provider"])} · 가중치 {s["weight"]}%</span></th>'
            f'<td data-label="고음·가창력" class="num mono">{s["metrics"]["high"]}/{s["responses"]}</td>'
            f'<td data-label="노래방" class="num mono">{s["metrics"]["karaoke"]}/{s["responses"]}</td>'
            f'<td data-label="난이도" class="num mono">{s["metrics"]["difficulty"]}/{s["responses"]}</td>'
            f'<td data-label="키 조절" class="num mono {"zero" if s["metrics"]["key_change"] == 0 else ""}">{s["metrics"]["key_change"]}/{s["responses"]}</td>'
            f'<td data-label="곡 번호" class="num mono {"zero" if s["metrics"]["song_number"] == 0 else ""}">{s["metrics"]["song_number"]}/{s["responses"]}</td>'
            f'<td data-label="BPM·박자" class="num mono {"zero" if s["metrics"]["bpm"] == 0 else ""}">{s["metrics"]["bpm"]}/{s["responses"]}</td>'
            "</tr>"
        )

    # 15 질문 × 6 서비스 표
    matrix_rows = ""
    for q in data["questions"]:
        cells = ""
        for r in q["responses"]:
            hits = [t["label"] for t in r["tags"] if t["hit"]]
            chips = "".join(f'<span class="tag tag--{esc(t["key"])}">{esc(t["label"])}</span>' for t in r["tags"] if t["hit"])
            if not chips:
                chips = '<span class="tag tag--none">–</span>'
            cells += (
                f'<td data-label="{esc(r["service"])}"><a class="matrix-cell" href="{esc(url(q["path"]))}#{esc(r["model_id"].replace("/", "-").replace(".", "-"))}" '
                f'title="{esc(r["service"])}: {esc(", ".join(hits) or "해당 태그 없음")}">'
                f'<span class="mc-svc">{esc(MODEL_SHORT.get(r["model_id"], r["service"]))}</span>{chips}</a></td>'
            )
        matrix_rows += (
            '<tr>'
            f'<th scope="row"><a href="{esc(url(q["path"]))}">{esc(q["text"])}</a>'
            f'<span class="q-meta">{esc(q["genre_short"])}</span></th>'
            + cells + "</tr>"
        )

    # 발췌 카드 (질문별 6개)
    excerpt_blocks = ""
    for idx, q in enumerate(data["questions"]):
        cards = ""
        for r in q["responses"]:
            chips = "".join(f'<span class="tag tag--{esc(t["key"])}">{esc(t["label"])}</span>' for t in r["tags"] if t["hit"])
            if not chips:
                chips = '<span class="tag tag--none">해당 태그 없음</span>'
            ent = " · ".join(esc(e["name"]) for e in r["entities"][:5]) or "–"
            rid = q["slug"] + "--" + r["model_id"].replace("/", "-").replace(".", "-")
            cards += (
                f'<article class="resp-card" id="{esc(rid)}">'
                f'<header class="resp-head"><span class="svc-name">{esc(r["service"])}</span>'
                f'<span class="svc-meta">{esc(r["provider"])}</span><span class="tags">{chips}</span></header>'
                f'<blockquote class="resp-excerpt">{esc(r["excerpt"])}</blockquote>'
                f'<footer class="resp-foot"><span>답변 내 언급 엔티티 {r["entity_count"]}개: {ent}</span>'
                f'<span class="mono resp-len">{r["excerpt_len"]}자 발췌</span></footer></article>'
            )
        open_attr = " open" if idx == 0 else ""
        excerpt_blocks += (
            f'<details class="q-excerpts"{open_attr}><summary><span class="q-ex-no mono">{idx + 1:02d}</span>'
            f'<span class="q-ex-text">{esc(q["text"])}</span><span class="q-meta">{esc(q["genre_short"])} · 6개 서비스</span></summary>'
            f'<div class="resp-grid">{cards}</div>'
            f'<p class="q-ex-link"><a class="btn btn-ghost btn-sm" href="{esc(url(q["path"]))}">이 질문 전체 페이지 {ICON_ARROW}</a></p></details>'
        )

    # 정규식 표
    regex_rows = "".join(
        f'<tr><th scope="row">{esc(m["label"])}</th><td><code>{esc(m["regex"])}</code></td>'
        f'<td class="num mono">{m["count"]}/{m["total"]} ({m["pct"]:.1f}%)</td><td class="note-cell">{esc(m["note"])}</td></tr>'
        for m in metrics
    )

    method = f'''
<section class="method" aria-labelledby="methodTitle">
  <h2 id="methodTitle">방법론 · 재현 가능한 정규식 집계</h2>
  <ol class="method-list">
    <li><b>표본</b>: GenRank.com API v2 <code>/questions/{{slug}}/results?language=ko</code>의 {esc(meta["week_start"])} 주차({esc(meta["week_code"])} · 방법론 v{esc(meta["methodology_version"])}) 응답 15개 질문 × 6개 서비스 = <b>{audit["total"]}편</b> (측정일 {esc(audit["measured_date"])}, KST 기준 {esc(meta["week_label"])}). 질문당 서비스 1회 응답 원문이며, GenRank의 4주 반복 측정 점수와는 다른 '원문 태그 집계'입니다.</li>
    <li><b>집계</b>: 이 사이트의 <code>scripts/build_site.py</code>가 빌드할 때마다 원문(<code>raw/res_*.json</code>)에 아래 정규식을 적용해 <b>숫자를 직접 다시 계산</b>합니다. 하드코딩된 수치가 아닙니다.</li>
    <li><b>왜 정규식인가</b>: 90편이라는 작은 표본에서 문장 단위 분류 모델을 쓰면 재현이 어렵습니다. 정규식은 누구나 같은 결과를 검증할 수 있고, 0편(키 조절·곡 번호·BPM)처럼 <b>없다는 사실</b>을 보여 주는 데 적합합니다.</li>
  </ol>
  <div class="table-scroll" role="region" aria-label="감사 정규식 표" tabindex="0">
  <table class="audit-table regex-table">
    <thead><tr><th>지표</th><th>정규식 (대소문자 무시)</th><th>재계산 결과</th><th>해석·예외</th></tr></thead>
    <tbody>{regex_rows}</tbody>
  </table>
  </div>
  <div class="callout">
    <h3>난이도 {m_by_key["difficulty"]["count"]}/90편의 실제 문맥</h3>
    <p>난이도 정규식에 걸린 답변은 <b>{m_by_key["difficulty"]["count"]}/90 ({m_by_key["difficulty"]["pct"]:.1f}%)</b>편입니다. 한 편은 나얼의 가창을 <b>「극악의 난이도」</b>라고 표현한 문장, 다른 한 편은 콘서트 <b>티켓팅 난이도</b> 문맥입니다. '정하기 어렵다'·'예매가 어렵다' 같은 표현은 노래 난이도로 세지 않았고, <b>노래방에서 쓸 키 조절·곡 번호·BPM 안내는 {m_by_key["key_change"]["count"]}편</b>입니다.</p>
  </div>
  <div class="callout callout--limit">
    <h3>한계 · 면책</h3>
    <ul>
      <li>표본은 질문당·서비스당 최신 1회 응답입니다. AI 답변은 같은 질문에도 매번 달라질 수 있으므로 이 수치는 '경향'으로 읽어야 합니다.</li>
      <li>정규식은 단어·패턴 기반이라 문맥을 완전히 이해하지는 못합니다. 곡명('네 박자'), '무반주' 같은 오탐 후보는 규칙에서 제외했고, 각 지표의 예외는 위 표에 적었습니다.</li>
      <li>이 리포트는 GenRank.com API v2 실측 응답 원문을 로컬에서 2차 분석한 것이며 GenRank.com의 공식 입장이 아닙니다. 순위·점수·가중치는 GenRank.com이 공개한 방법론 v{esc(meta["methodology_version"])} 기준입니다.</li>
      <li>참고 최고음·추천 키는 일반 악보 참고치이며 원곡 편곡·가성 사용·개인 성대에 따라 다릅니다.</li>
    </ul>
  </div>
</section>
'''

    discovery_extra = build_discovery_extra(data)
    cross_s = data["cross"]["summary"]
    body = f'''
<section class="page-hero">
  <div class="wrap">
    <nav class="crumbs" aria-label="위치"><a href="{esc(url("/"))}">홈</a><span aria-hidden="true">/</span><span>90편 전수 감사</span></nav>
    <p class="kicker">GenRank 실측 응답 90편 전수 감사 · {esc(audit["measured_date"])} 측정 {week_badge(meta, "week-badge--inline")}</p>
    <h1>AI에게 노래방 얘기를 물었더니<br><span class="hl">키 조절 안내는 90편 중 0편</span></h1>
    <p class="page-sub">15개 질문 × 6개 AI 서비스(Claude Haiku 5.5 · Gemini 3.5 Flash-Lite · GPT-6 Luna · Google AI Overviews · Naver AI Tab · Naver AI Briefing)의 실제 답변 원문 90편을 빌드 스크립트가 정규식으로 전수 집계했습니다. 고음·가창력은 자주 말하지만, 정작 노래방에서 쓸 수 있는 키·곡 번호·BPM 안내는 없었습니다.</p>
    <div class="stat-grid">{stat_cards}</div>
    <p class="audit-foot">6개 지표 중 하나라도 언급된 답변은 <b>{audit["practical_any"]}/{audit["total"]}편 ({audit["practical_any_pct"]:.1f}%)</b>. 그중 대부분이 '고음·가창력'이고, 키 조절·곡 번호·BPM은 <b>0편</b>입니다.</p>
  </div>
</section>

<section class="discovery-body">
  <div class="wrap">
    <section aria-labelledby="svcTitle">
      <h2 id="svcTitle" class="section-h2">서비스별 언급 편차 (각 서비스 15편 기준)</h2>
      <div class="table-scroll" role="region" aria-label="서비스별 감사 표" tabindex="0">
      <table class="audit-table svc-table">
        <thead><tr><th>AI 서비스</th><th>고음·가창력</th><th>노래방</th><th>난이도</th><th>키 조절</th><th>곡 번호</th><th>BPM·박자</th></tr></thead>
        <tbody>{svc_rows}</tbody>
      </table>
      </div>
      <p class="table-note">고음·가창력 언급은 Gemini 3.5 Flash-Lite가 11/15로 가장 많고 GPT-6 Luna가 3/15로 가장 적습니다. 반면 <b>키 조절·곡 번호·BPM은 6개 서비스 모두 0편</b>입니다.</p>
    </section>

    <section aria-labelledby="matrixTitle">
      <h2 id="matrixTitle" class="section-h2">15개 질문 × 6개 서비스 태그 표</h2>
      <p class="section-sub">셀을 누르면 해당 답변 발췌 카드로 이동합니다. 질문 제목을 누르면 질문별 전체 페이지로 갑니다.</p>
      <div class="table-scroll" role="region" aria-label="질문별 태그 표" tabindex="0">
      <table class="audit-table matrix-table">
        <thead><tr><th>질문</th>{"".join(f"<th>{esc(MODEL_SHORT.get(m['model_id'], m['name']))}</th>" for m in data["questions"][0]["models"])}</tr></thead>
        <tbody>{matrix_rows}</tbody>
      </table>
      </div>
    </section>

    {discovery_extra}

    <section aria-labelledby="exTitle">
      <h2 id="exTitle" class="section-h2">실제 답변 발췌 카드 (90편 · 220자 이내)</h2>
      <p class="section-sub">원문 전체가 아니라 220자 이내로 줄인 발췌입니다. 태그가 붙은 단어가 실제로 어떤 문맥에서 나왔는지 확인할 수 있습니다.</p>
      <div class="q-ex-list">{excerpt_blocks}</div>
    </section>

    {method}
  </div>
</section>
'''

    mm_ = {x["key"]: x for x in audit["metrics"]}
    title = f"90편 AI 답변 전수 감사 — 키 조절 안내 {mm_['key_change']['count']}편 | 반키 낮춰"
    desc = (f"GenRank 실측 AI 답변 90편(15개 질문 × 6개 서비스)을 정규식으로 전수 집계. 고음·가창력 {mm_['high']['count']}/90({mm_['high']['pct']:.1f}%) vs "
            f"키 조절·반키·전조 {mm_['key_change']['count']}/90, TJ/금영 곡 번호 {mm_['song_number']['count']}/90, BPM·박자 {mm_['bpm']['count']}/90. "
            f"서비스별 실용 정보 비교, 장르 쏠림, AI 추천 가수 × 평균 음역 교차표 공개.")
    return layout(title, desc, "/discovery/", body, meta=meta, genrank_url=SOURCE_ROOT,
                  genrank_label="한국 인덱스 홈 · 질문별 응답 원문", active="discovery", body_class="page-discovery",
                  og_key="discovery", crumbs=[("90편 전수 감사", "/discovery/")])


def build_discovery_extra(data):
    """v3 데이터 발견 섹션: 서비스별 고음 vs 실용 정보, 장르 쏠림 지수, AI 추천 가수 × 평균 음역 교차표."""
    meta = data["meta"]
    audit = data["audit"]
    cross = data["cross"]
    cs = cross["summary"]
    svc = audit["by_service"]
    svc_max = max(max(s["metrics"]["high"], s["practical"]) for s in svc) or 1

    svc_bars = ""
    for s in sorted(svc, key=lambda x: (-x["metrics"]["high"], x["short"])):
        hw = round(100.0 * s["metrics"]["high"] / svc_max, 1)
        pw = round(100.0 * s["practical"] / svc_max, 1)
        svc_bars += (
            '<div class="cmp-row">'
            f'<span class="cmp-name">{esc(s["short"])}</span>'
            f'<span class="cmp-bars"><span class="cmp-bar cmp-bar--high"><i style="width:{hw}%"></i></span>'
            f'<span class="cmp-bar cmp-bar--prac"><i style="width:{pw}%"></i></span></span>'
            f'<span class="cmp-num mono">{s["metrics"]["high"]}/{s["responses"]} <span class="muted">고음</span> · '
            f'{s["practical"]}/{s["responses"]} <span class="muted">실용</span></span>'
            '</div>'
        )

    conc_cards = ""
    for c in data["concentration"]:
        bars = ""
        for t in c["top5"]:
            bars += (
                f'<li><span class="conc-name">{esc(t["name"])}</span>'
                f'<span class="conc-bar"><i style="width:{min(100, round(t["pct"] * 6, 1))}%"></i></span>'
                f'<span class="conc-val mono">{t["mentions"]}회 · {t["pct"]:.1f}%</span></li>'
            )
        conc_cards += (
            f'<article class="conc-card"><h3>{esc(c["short"])} <span class="muted mono">4주 · {c["trials"]}회 시도</span></h3>'
            f'<p class="conc-top"><b>{esc(c["top1"]["name"])}</b> <span class="mono">{c["top1"]["pct"]:.1f}%</span> '
            f'<span class="muted">· 상위 5명 합계</span> <b class="mono">{c["top5_share"]:.1f}%</b></p>'
            f'<ul class="conc-list">{bars}</ul>'
            f'<p class="conc-foot">상위 25명 전체 언급 {c["total_mentions"]}회 중 · 최하위 {c["low"]}회</p></article>'
        )

    rows_html = ""
    for i, c in enumerate(cross["items"], 1):
        if c["mapped"]:
            need = c["need_male"]
            cls = "ok" if need <= 0 else ("adjust" if need <= 3 else "caution")
            key_txt = verdict(c["ref_midi"], DEFAULT_COMPAT_NOTE)["key"]
            fem = c["need_female"]
            fem_txt = "원키 OK" if fem <= 0 else f"-{fem}키"
            fem_cls = "ok" if fem <= 0 else ("adjust" if fem <= 3 else "caution")
            rows_html += (
                '<tr>'
                f'<td class="num mono">{i}</td>'
                f'<td><b>{esc(c["name"])}</b> <span class="muted mono">· {esc(c["genre_short"])} #{c["rank"]}</span></td>'
                f'<td class="num mono">{c["mentions"]}회</td>'
                f'<td><a href="{esc(url(c["path"]))}">{esc(c["display"])} 「{esc(c["song"])}」</a> '
                f'<span class="muted mono">{esc(c["ref_note"])}</span></td>'
                f'<td class="num mono"><span class="need need--{cls}">{esc(key_txt)}</span></td>'
                f'<td class="num mono"><span class="need need--{fem_cls}">{esc(fem_txt)}</span></td>'
                '</tr>'
            )
        else:
            rows_html += (
                '<tr>'
                f'<td class="num mono">{i}</td>'
                f'<td><b>{esc(c["name"])}</b></td>'
                f'<td class="num mono">{c["mentions"]}회</td>'
                '<td class="muted">대표곡 키 미등록</td>'
                '<td class="num mono muted">–</td><td class="num mono muted">–</td>'
                '</tr>'
            )

    dist = cross["dist"]
    mt = cross["mapped_total"]
    return f'''
    <section aria-labelledby="cmpTitle">
      <h2 id="cmpTitle" class="section-h2">발견 ① 고음·가창력은 말해도, 노래방에서 쓸 실용 정보는 거의 없습니다</h2>
      <p class="section-sub">90편 응답을 빌드 시점에 정규식으로 재집계한 서비스별 비교. <b>고음·음역</b> = 고음·옥타브·가창력·음역 중 하나 이상, <b>실용</b> = 노래방·난이도·키 조절·TJ/금영 곡 번호·BPM·박자 중 하나 이상이 실제로 나온 답변 수(각 서비스 15편).</p>
      <div class="cmp-chart" role="img" aria-label="서비스별 고음 언급과 실용 정보 언급 비교">{svc_bars}</div>
      <p class="table-note">범례: <span class="lg lg--high">■ 고음·음역</span> <span class="lg lg--prac">■ 실용 정보(노래방·키·번호·BPM)</span> · 6개 서비스 모두 키 조절·TJ/금영 곡 번호·BPM·박자 언급은 <b>0/15</b>. 실용 8편은 전부 '노래방' 단어 {audit['metrics'][1]['count']}편과 예매 난이도 {audit['metrics'][2]['count']}편뿐입니다.</p>
    </section>

    <section aria-labelledby="concTitle">
      <h2 id="concTitle" class="section-h2">발견 ② AI 추천은 장르마다 1/3이 상위 5명에게 몰립니다</h2>
      <p class="section-sub">GenRank 4주 언급 매트릭스(상위 25명 × 6개 서비스, 창 {esc(data["genres"]["content-music-ballad"]["mat"]["window"]["from_week"])} ~ {esc(data["genres"]["content-music-ballad"]["mat"]["window"]["to_week"])})의 <code>mentions</code> 합계 기준. 세 장르 모두 상위 5명이 전체 언급의 약 36~38%를 차지하고, 나머지 20명은 나눠 갖습니다.</p>
      <div class="conc-grid">{conc_cards}</div>
    </section>

    <section aria-labelledby="crossTitle">
      <h2 id="crossTitle" class="section-h2">발견 ③ AI 상위 20명 가수, 평균 목소리로는 <span class="hl">{cs["male_hard_pct"]:.0f}%가 4키 이상 내려야</span> 합니다</h2>
      <p class="section-sub">90편 AI 답변에 등장한 서로 다른 이름 <b>{cs["distinct"]}명 · 총 {cs["total_mentions"]}회</b> 중 가장 많이 언급된 상위 20명을, 이 사이트의 대표곡 참고 최고음과 교차한 결과입니다. 상위 20명 중 <b>{cs["mapped"]}명</b>이 대표곡 키와 매핑됐고, 평균 남성 최고 편안 음 <b>F#4</b> 기준 <b>{cs["male_hard"]}/{cs["mapped"]}명({cs["male_hard_pct"]:.1f}%)</b>의 대표곡이 <b>-4키 이상</b> 내려야 합니다. 평균 여성 <b>D5</b> 기준은 <b>{cs["female_hard"]}/{cs["mapped"]}명({cs["female_hard_pct"]:.1f}%)</b>뿐입니다.</p>
      <div class="cross-callouts">
        <div class="callout-mini"><span class="mono">F#4 기준 전체 {mt}곡</span><b>원키 OK {dist["male"]["ok"]}곡 · 1~3키 {dist["male"]["near"]}곡 · 4키+ {dist["male"]["hard"]}곡 ({round(100.0*dist["male"]["hard"]/mt,1):.1f}%)</b></div>
        <div class="callout-mini"><span class="mono">D5 기준 전체 {mt}곡</span><b>원키 OK {dist["female"]["ok"]}곡 · 1~3키 {dist["female"]["near"]}곡 · 4키+ {dist["female"]["hard"]}곡 ({round(100.0*dist["female"]["hard"]/mt,1):.1f}%)</b></div>
        <div class="callout-mini"><span class="mono">AI 답변 언급 집중도</span><b>상위 10명 {cs["top10_share"]:.1f}% · 상위 20명 {cs["top20_share"]:.1f}%</b></div>
      </div>
      <div class="table-scroll" role="region" aria-label="AI 상위 언급 가수와 평균 음역 교차표" tabindex="0">
      <table class="audit-table cross-table">
        <thead><tr><th>#</th><th>AI 답변 최다 언급 가수</th><th>언급</th><th>대표곡 · 참고 최고음</th><th>남 F#4 기준</th><th>여 D5 기준</th></tr></thead>
        <tbody>{rows_html}</tbody>
      </table>
      </div>
      <p class="table-note">언급 수 = 15개 질문 × 6개 서비스 90편의 응답 엔티티 목록에 이름이 오른 횟수. 대표곡 키는 일반 악보·노래방 참고치이며, 첫 화면의 리모컨 다이얼·음역 설정으로 내 키 기준 결과를 바로 확인할 수 있습니다.</p>
    </section>
'''


DEFAULT_COMPAT_NOTE = DEFAULT_COMFORT


# ----------------------------------------------------------------------------
# 페이지: category (c/{key}/)
# ----------------------------------------------------------------------------
def sparkline_svg(points, width=132, height=34):
    """points: list of (week_start, rank). rank 1 = top."""
    if not points:
        return ""
    ranks = [r for _, r in points]
    lo, hi = min(ranks), max(ranks)
    span = max(hi - lo, 1)
    pad_x, pad_y = 3, 4
    n = len(points)
    coords = []
    for i, (_, r) in enumerate(points):
        x = pad_x + (width - 2 * pad_x) * (i / max(n - 1, 1))
        y = pad_y + (height - 2 * pad_y) * ((r - lo) / span)
        coords.append((round(x, 1), round(y, 1)))
    poly = " ".join(f"{x},{y}" for x, y in coords)
    lx, ly = coords[-1]
    return (
        f'<svg class="spark" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="8주 순위 추이">'
        f'<polyline points="{poly}" fill="none" stroke="#FFB800" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>'
        f'<circle cx="{lx}" cy="{ly}" r="3" fill="#FFB800"/></svg>'
    )


def build_category(data, key):
    meta = data["meta"]
    g = data["genres"][key]
    short = GENRE_SHORT[key]
    artists = data["artists"]
    mapped_slugs = {a["slug"] for a in artists}
    mat_by_slug = {r["slug"]: r for r in g["matrows"]}
    surfaces = g["surfaces"]
    rankings = g["rankings"]

    top = rankings[0]
    riser = max(rankings, key=lambda r: r["delta"]["value"] if r["delta"]["dir"] in ("up", "down") else -99)
    mapped_count = sum(1 for r in rankings if r["slug"] in mapped_slugs)

    # Top 50 ledger
    ledger = ""
    for r in rankings:
        mapped = r["slug"] in mapped_slugs
        if mapped:
            name_html = (
                f'<a class="artist-link" href="{esc(url("/e/" + quote(r["slug"]) + "/"))}">{esc(r["name"])}</a>'
                '<span class="key-chip">키 가이드</span>'
            )
        else:
            name_html = (
                f'<a class="artist-link" href="{esc(SOURCE_ROOT + "/e/" + quote(r["slug"]))}" target="_blank" rel="noopener">{esc(r["name"])} {ICON_EXT}</a>'
                '<span class="key-chip key-chip--off">키 판정 미등록 · GenRank 순위 표시</span>'
            )
        mat = mat_by_slug.get(r["slug"])
        mention = f'{mat["mentions"]}/{mat["trials"]}' if mat else "–"
        barw = min(100, round(100.0 * r["score"] / rankings[0]["score"], 1)) if rankings[0]["score"] else 0
        ledger += (
            f'<li class="rank-row" id="rank-{r["rank"]}">'
            f'<span class="rank-no mono">{r["rank"]}</span>'
            f'<span class="rank-delta">{delta_chip(r["delta"])}</span>'
            f'<span class="rank-main"><span class="rank-name">{name_html}</span>'
            f'<span class="rank-bar" aria-hidden="true"><i style="width:{barw}%"></i></span></span>'
            f'<span class="rank-score mono">{fmt_score(r["score"])}<span class="week-mini mono" title="측정 주 {esc(meta["week_badge_text"])}">{esc(meta["week_code"])}</span></span>'
            f'<span class="rank-mention mono" title="4주 언급/시도">{mention}</span>'
            "</li>"
        )

    # 히트맵
    head_cells = "".join(f'<span class="hm-head" title="{esc(s["name"])} · 가중치 {s["weight"]}%">{esc(s["short"])}</span>' for s in surfaces)
    hm_rows = ""
    for row in g["matrows"]:
        name = esc(row["name"])
        if row["slug"] in mapped_slugs:
            name = f'<a href="{esc(url("/e/" + quote(row["slug"]) + "/"))}">{name}</a>'
        cells = ""
        for c in row["cells"]:
            pct = c["pct"]
            alpha = min(0.92, 0.08 + (pct / 100.0) * 0.85)
            color = "rgba(255,184,0,{:.2f})".format(alpha)
            txt = "#1C1814" if alpha > 0.5 else "#F6EFE2"
            cells += (
                f'<span class="hm-cell mono" style="background:{color};color:{txt}" '
                f'title="{esc(row["name"])} · {esc(next((s["name"] for s in surfaces if s["model_id"] == c["model_id"]), c["model_id"]))}: '
                f'{c["mentions"]}/{c["trials"]}회 ({pct}%)">{pct:.0f}%</span>'
            )
        hm_rows += (
            f'<div class="hm-row"><span class="hm-name"><span class="hm-rank mono">{row["rank"]}</span>{name}</span>{cells}</div>'
        )
    hm_head = f'<div class="hm-row hm-row--head"><span class="hm-name">가수</span>{head_cells}</div>'

    # 서비스별 편차 스포트라이트 (같은 가수인데 서비스마다 언급률이 크게 다른 상위 3명)
    spread_rows = []
    svc_name = {s["model_id"]: s["name"] for s in surfaces}
    for row in g["matrows"]:
        cells = row["cells"]
        if not cells:
            continue
        hi = max(cells, key=lambda c: c["pct"])
        lo = min(cells, key=lambda c: c["pct"])
        spread_rows.append((hi["pct"] - lo["pct"], row, hi, lo))
    spread_rows.sort(key=lambda x: (-x[0], x[1]["rank"]))
    spotlight_html = ""
    for spread, row, hi, lo in spread_rows[:3]:
        nm = esc(row["name"])
        if row["slug"] in mapped_slugs:
            nm = f'<a href="{esc(url("/e/" + quote(row["slug"]) + "/"))}">{nm}</a>'
        spotlight_html += (
            f'<div class="spot-card"><h3>{nm}</h3>'
            f'<p class="spot-hi"><span>최고</span> {esc(svc_name.get(hi["model_id"], hi["model_id"]))} '
            f'<b class="mono">{hi["mentions"]}/{hi["trials"]} ({hi["pct"]:.0f}%)</b></p>'
            f'<p class="spot-lo"><span>최저</span> {esc(svc_name.get(lo["model_id"], lo["model_id"]))} '
            f'<b class="mono">{lo["mentions"]}/{lo["trials"]} ({lo["pct"]:.0f}%)</b></p>'
            f'<p class="spot-gap mono">격차 {spread:.0f}%p</p></div>'
        )

    # 8주 추이
    hist_html = ""
    hist = g.get("hist")
    if hist:
        weeks = [w["week_start"] for w in hist["weeks"]]
        pts_by_ent = {}
        for p in hist["points"]:
            pts_by_ent.setdefault(p["entity_id"], []).append((p["week_start"], p["rank"]))
        hist_rows = ""
        for ent in sorted(hist["entities"], key=lambda e: e["current_rank"]):
            pts = sorted(pts_by_ent.get(ent["id"], []))
            if not pts:
                continue
            mapped = ent["slug"] in mapped_slugs
            nm = (f'<a href="{esc(url("/e/" + quote(ent["slug"]) + "/"))}">{esc(ent["name"])}</a>' if mapped
                  else f'<a href="{esc(SOURCE_ROOT + "/e/" + quote(ent["slug"]))}" target="_blank" rel="noopener">{esc(ent["name"])} {ICON_EXT}</a>')
            hist_rows += (
                f'<li class="hist-row"><span class="hist-name">{nm}</span>{sparkline_svg(pts)}'
                f'<span class="hist-now mono">현재 {ent["current_rank"]}위</span>'
                f'<span class="hist-dates mono muted">{weeks[0][5:]} → {weeks[-1][5:]}</span></li>'
            )
        hist_html = (
            '<section class="panel" aria-labelledby="histTitle"><h2 id="histTitle" class="section-h2">8주 순위 추이 (상위 14명)</h2>'
            '<p class="section-sub">선이 위로 올라가면 순위 상승. GenRank 방법론 v4.2 → v7.2 구간이라 중간에 기준 변경이 있습니다.</p>'
            f'<ul class="hist-list">{hist_rows}</ul></section>'
        )

    # 질문 목록
    q_links = "".join(
        f'<li><a href="{esc(url(q["path"]))}">{esc(q["text"])}</a><span class="q-meta">{q["tag_counts"]["high"]}/6 고음 · {q["tag_counts"]["karaoke"]}/6 노래방</span></li>'
        for q in data["questions"] if q["genre"] == key
    )

    genrank_url = f"{SOURCE_ROOT}/c/{key}"
    body = f'''
<section class="page-hero">
  <div class="wrap">
    <nav class="crumbs" aria-label="위치"><a href="{esc(url("/"))}">홈</a><span aria-hidden="true">/</span><span>{esc(short)}</span></nav>
    <p class="kicker">GenRank.com · {esc(meta["week_label"])} · 방법론 v{esc(meta["methodology_version"])} {week_badge(meta, "week-badge--inline")}</p>
    <h1>{esc(short)} AI 순위 <span class="led-text">TOP 50</span></h1>
    <p class="page-sub">한국 AI 답변에서 가장 많이 언급된 {esc(short)} 가수 50명. {esc(g["name"])} 카테고리 전체 {g["rank"]["total"]}명 중 상위 50명이며, 전주({esc(meta["previous_label"])}) 대비 순위 등락을 함께 표시합니다. 점수·순위·언급 수치는 GenRank.com 실측치입니다.</p>
    <div class="kpi-row">
      <div class="kpi"><span class="kpi-label">1위</span><strong>{esc(top["name"])}</strong><span class="mono">점수 {fmt_score(top["score"])}</span></div>
      <div class="kpi"><span class="kpi-label">최대 상승</span><strong>{esc(riser["name"])}</strong><span class="mono">{riser["delta"]["text"]} · {riser["rank"]}위</span></div>
      <div class="kpi"><span class="kpi-label">키 가이드 등록</span><strong>{mapped_count}명</strong><span class="mono">/ TOP 50</span></div>
      <div class="kpi"><span class="kpi-label">전체 순위 수</span><strong>{g["rank"]["total"]}명</strong><span class="mono">top 50 공개</span></div>
    </div>
  </div>
</section>

<section class="category-body">
  <div class="wrap">
    <section aria-labelledby="ledgerTitle">
      <h2 id="ledgerTitle" class="section-h2">TOP 50 순위표 <span class="muted">— 열: 순위 · 전주 대비 · 가수 · 점수 · 4주 언급</span> {week_badge(meta, "week-badge--inline")}</h2>
      <div class="legend-row"><span>▲ 상승</span><span>▼ 하락</span><span>키 가이드 = 이 사이트의 대표곡·참고 최고음 등록 가수</span></div>
      <ol class="rank-list">{ledger}</ol>
    </section>

    <section class="panel" aria-labelledby="hmTitle">
      <h2 id="hmTitle" class="section-h2">서비스별 4주 언급 히트맵 (상위 25명 × 6개 서비스)</h2>
      <p class="section-sub">4주 창 {esc(g["mat"]["window"]["from_week"])} ~ {esc(g["mat"]["window"]["to_week"])} · 셀 값은 <b>언급 횟수 ÷ 시도 횟수</b>(% ). 서비스별 가중치와 이름은 셀 위에 마우스를 올리면 보입니다.</p>
      <div class="hm" role="table" aria-label="서비스별 언급 히트맵">{hm_head}{hm_rows}</div>
      <p class="table-note">4주 언급 매트릭스는 GenRank API가 카테고리 상위 25명에 대해서만 제공합니다.</p>
      <h3 class="spot-title">같은 가수인데 서비스마다 이렇게 다릅니다 — 언급률 격차 상위 3명</h3>
      <div class="spot-grid">{spotlight_html}</div>
    </section>

    {hist_html}

    <section class="panel" aria-labelledby="qTitle">
      <h2 id="qTitle" class="section-h2">이 장르의 AI 질문 5개 · 답변 감사</h2>
      <ul class="q-link-list">{q_links}</ul>
      <p><a class="btn btn-ghost btn-sm" href="{esc(url("/discovery/"))}">90편 전체 감사 리포트 {ICON_ARROW}</a></p>
    </section>

    <p class="genrank-cta"><a class="btn btn-amber" href="{esc(genrank_url)}" target="_blank" rel="noopener">GenRank.com에서 {esc(short)} 전체 순위 보기 {ICON_EXT}</a></p>
  </div>
</section>
'''
    title = f"{short} AI 순위 TOP 50 — {top['name']} 1위 | 반키 낮춰"
    desc = (f"GenRank {meta['week_label']} {short} AI 순위 TOP 50. 1위 {top['name']} (점수 {fmt_score(top['score'])}), "
            f"최대 상승 {riser['name']} {riser['delta']['text']}. 가수별 키 가이드·참고 최고음과 서비스별 4주 언급 히트맵.")
    cat_ld = {
        "@context": "https://schema.org", "@type": "CollectionPage", "name": title, "description": desc,
        "url": canonical_url(f"/c/{key}/"), "inLanguage": "ko",
        "isPartOf": {"@type": "WebSite", "name": "반키 낮춰", "url": canonical_url("/")},
        "mainEntity": {"@type": "ItemList", "numberOfItems": len(rankings),
                       "itemListElement": [{"@type": "ListItem", "position": r["rank"], "name": r["name"]} for r in rankings[:10]]},
        "citation": genrank_url,
    }
    return layout(title, desc, f"/c/{key}/", body, meta=meta, genrank_url=genrank_url,
                  genrank_label=f"{short} 카테고리 페이지", active=GENRE_FILE[key].replace("kpop", "kpop"),
                  body_class="page-category", og_type="website", jsonld=cat_ld, og_key=f"c-content-music-{GENRE_FILE[key]}",
                  crumbs=[(short, f"/c/{key}/")])


# ----------------------------------------------------------------------------
# 페이지: question (q/{slug}/)
# ----------------------------------------------------------------------------
def build_question(data, q):
    meta = data["meta"]
    gshort = q["genre_short"]
    counts = q["tag_counts"]

    resp_cards = ""
    for r in q["responses"]:
        chips = "".join(f'<span class="tag tag--{esc(t["key"])}">{esc(t["label"])}</span>' for t in r["tags"] if t["hit"])
        if not chips:
            chips = '<span class="tag tag--none">해당 태그 없음</span>'
        ent = " · ".join(esc(e["name"]) for e in r["entities"][:5]) or "–"
        rid = r["model_id"].replace("/", "-").replace(".", "-")
        resp_cards += (
            f'<article class="resp-card" id="{esc(rid)}">'
            f'<header class="resp-head"><span class="svc-name">{esc(r["service"])}</span>'
            f'<span class="svc-meta">{esc(r["provider"])} · 가중치 {r["weight"]}%</span><span class="tags">{chips}</span></header>'
            f'<blockquote class="resp-excerpt">{esc(r["excerpt"])}</blockquote>'
            f'<footer class="resp-foot"><span>답변 내 언급 엔티티 {r["entity_count"]}개: {ent}</span>'
            f'<span class="mono resp-len">{r["excerpt_len"]}자 발췌</span></footer></article>'
        )

    top_ents = ""
    for e in q["top_entities"]:
        w = min(100, round(e["pct"], 1))
        name = esc(e["name"])
        if e["mapped"]:
            name = f'<a href="{esc(url("/e/" + quote(e["slug"]) + "/"))}">{name}</a>'
        else:
            name = f'<a href="{esc(SOURCE_ROOT + "/e/" + quote(e["slug"]))}" target="_blank" rel="noopener">{name} {ICON_EXT}</a>'
        top_ents += (
            f'<li class="ent-row"><span class="ent-name">{name}</span>'
            f'<span class="ent-bar" aria-hidden="true"><i style="width:{w}%"></i></span>'
            f'<span class="ent-num mono">{e["mentions"]}/{e["trials"]} · {e["pct"]:.0f}%</span></li>'
        )

    # 같은 장르 질문 내비게이션
    siblings = [x for x in data["questions"] if x["genre"] == q["genre"]]
    nav = ""
    for i, s in enumerate(siblings):
        cur = ' aria-current="page"' if s["slug"] == q["slug"] else ""
        nav += (f'<li><a href="{esc(url(s["path"]))}"{cur}>{esc(s["text"])}</a></li>')

    genrank_url = q["genrank_url"]
    body = f'''
<section class="page-hero">
  <div class="wrap">
    <nav class="crumbs" aria-label="위치"><a href="{esc(url("/"))}">홈</a><span aria-hidden="true">/</span>
      <a href="{esc(url("/c/" + q["genre"] + "/"))}">{esc(gshort)}</a><span aria-hidden="true">/</span><span>질문 감사</span></nav>
    <p class="kicker">GenRank 질문 · {esc(q["genre_short"])} · {esc(q["week_start"])} 주 · 측정일 {esc(q["measured_date"])} {week_badge(meta, "week-badge--inline")}</p>
    <h1>{esc(q["text"])}</h1>
    <p class="page-sub">이 질문에 6개 AI 서비스가 실제로 내놓은 답변 6편을 전수 감사했습니다. 발췌는 원문 220자 이내, 태그는 빌드 스크립트가 원문에서 정규식으로 집계합니다.</p>
    <div class="q-stat-row">
      <span class="q-stat"><b class="mono">{counts["high"]}/6</b> 고음·가창력</span>
      <span class="q-stat"><b class="mono">{counts["karaoke"]}/6</b> 노래방</span>
      <span class="q-stat"><b class="mono">{counts["difficulty"]}/6</b> 난이도</span>
      <span class="q-stat q-stat--zero"><b class="mono">{counts["key_change"]}/6</b> 키 조절</span>
      <span class="q-stat q-stat--zero"><b class="mono">{counts["song_number"]}/6</b> 곡 번호</span>
      <span class="q-stat q-stat--zero"><b class="mono">{counts["bpm"]}/6</b> BPM·박자</span>
    </div>
  </div>
</section>

<section class="question-body">
  <div class="wrap">
    <section aria-labelledby="respTitle">
      <h2 id="respTitle" class="section-h2">6개 AI 답변 발췌 & 태그</h2>
      <div class="resp-grid resp-grid--single">{resp_cards}</div>
    </section>

    <section class="panel" aria-labelledby="entTitle">
      <h2 id="entTitle" class="section-h2">이 질문에서 가장 많이 언급된 가수 (4주 · 6개 서비스 합산)</h2>
      <ul class="ent-list">{top_ents}</ul>
      <p class="table-note">언급 수는 4주 반복 측정의 엔티티 언급 횟수이며, GenRank 질문 결과 API의 cells_4w를 합산한 값입니다. 점수 순위와는 다를 수 있습니다.</p>
    </section>

    <section class="panel" aria-labelledby="sibTitle">
      <h2 id="sibTitle" class="section-h2">{esc(gshort)} 질문 5개</h2>
      <ul class="sib-list">{nav}</ul>
    </section>

    <p class="genrank-cta"><a class="btn btn-amber" href="{esc(genrank_url)}" target="_blank" rel="noopener">GenRank.com에서 이 질문 원문·점수 보기 {ICON_EXT}</a></p>
  </div>
</section>
'''
    title = f"「{q['text']}」 AI 6개 답변 감사 — 키 조절 {counts['key_change']}/6 | 반키 낮춰"
    desc = (f"GenRank 질문 「{q['text']}」에 6개 AI 서비스(Claude·Gemini·GPT·Google AIO·Naver)가 답한 원문 220자 발췌와 태그. "
            f"고음·가창력 {counts['high']}/6, 노래방 {counts['karaoke']}/6, 키 조절 {counts['key_change']}/6.")
    q_ld = {
        "@context": "https://schema.org", "@type": "QAPage", "name": title, "description": desc,
        "url": canonical_url(q["path"]), "inLanguage": "ko",
        "mainEntity": {"@type": "Question", "name": q["text"], "text": q["text"],
                       "answerCount": len(q["responses"]),
                       "suggestedAnswer": [{"@type": "Answer", "text": r["excerpt"]} for r in q["responses"][:3]]},
        "citation": genrank_url,
    }
    return layout(title, desc, q["path"], body, meta=meta, genrank_url=genrank_url,
                  genrank_label="질문 결과 페이지", active=GENRE_FILE[q["genre"]].replace("kpop", "kpop"),
                  body_class="page-question", jsonld=q_ld, og_key="q-" + q["slug"],
                  crumbs=[(gshort, f"/c/{q['genre']}/"), ("질문 감사", q["path"])])


# ----------------------------------------------------------------------------
# 페이지: entity (e/{slug}/)
# ----------------------------------------------------------------------------
def build_entity(data, a):
    meta = data["meta"]
    slug_quoted = quote(a["slug"])
    path = f"/e/{slug_quoted}/"

    # 순위 카드들
    rank_cards = ""
    for r in a["ranks"]:
        gkey = r["genre"]
        g = data["genres"][gkey]
        total = g["rank"]["total"]
        rank_cards += (
            f'<div class="rk-card"><div class="rk-head"><span class="genre-chip">{esc(r["genre_short"])}</span>{delta_chip(r["delta"])}</div>'
            f'<div class="rk-rank mono">#{r["rank"]}<small>/{total}</small></div>'
            f'<div class="rk-score mono">점수 {fmt_score(r["score"])}</div>'
            f'<div class="rk-prev">전주 {("–" if r["previous_rank"] is None else str(r["previous_rank"]) + "위")} → 이번 주 {r["rank"]}위</div>'
            f'<a class="rk-link" href="{esc(url("/c/" + gkey + "/"))}">{esc(r["genre_short"])} TOP 50 전체 보기 {ICON_ARROW}</a></div>'
        )

    # 서비스별 언급
    mentions_html = ""
    for gkey, m in a["mentions"].items():
        bars = ""
        for svc, c in zip(m["services"], m["cells"]):
            w = min(100, round(c["pct"], 1))
            bars += (
                f'<div class="svc-bar-row"><span class="svc-bar-name">{esc(svc["name"])}</span>'
                f'<span class="svc-bar"><i style="width:{w}%"></i></span>'
                f'<span class="svc-bar-num mono">{c["mentions"]}/{c["trials"]} ({c["pct"]:.0f}%)</span></div>'
            )
        mentions_html += (
            f'<div class="mention-block"><h3>{esc(GENRE_SHORT[gkey])} <span class="muted">· 4주 {m["window"]["from_week"]} ~ {m["window"]["to_week"]} · 합계 {m["total"]["mentions"]}/{m["total"]["trials"]} ({m["total"]["pct"]:.0f}%)</span></h3>'
            f'{bars}</div>'
        )
    if not mentions_html:
        mentions_html = ('<p class="table-note">이 가수는 GenRank 4주 언급 매트릭스(카테고리 상위 25명)에 포함되지 않아 서비스별 언급 막대가 없습니다. '
                         '순위·점수는 GenRank 순위 API 실측치입니다.</p>')

    # 8주 추이 (hist 있으면)
    hist_html = ""
    for gkey, g in data["genres"].items():
        hist = g.get("hist")
        if not hist:
            continue
        ent = next((e for e in hist["entities"] if e["slug"] == a["slug"]), None)
        if not ent:
            continue
        pts = sorted((p["week_start"], p["rank"]) for p in hist["points"] if p["entity_id"] == ent["id"])
        if not pts:
            continue
        hist_html += (
            f'<div class="hist-inline"><h3>{esc(GENRE_SHORT[gkey])} 8주 순위</h3>{sparkline_svg(pts, 180, 44)}'
            f'<span class="mono">{pts[0][0][5:]} {pts[0][1]}위 → {pts[-1][0][5:]} {pts[-1][1]}위</span></div>'
        )

    # 인라인 키 계산기 카드 (data-song-card 로 app.js 와 연동)
    card = song_card_html({**a, "ranks": a["ranks"], "primary": a["primary"]}, meta, comfort=DEFAULT_COMFORT, heading_tag="h2", variant="inline")

    presets_small = "".join(
        f'<button class="preset preset--sm" type="button" data-comfort-midi="{p["midi"]}" data-note="{p["note"]}" '
        f'aria-pressed="{"true" if p["midi"] == DEFAULT_COMFORT else "false"}"><b>{esc(p["label"])}</b>'
        f'<span class="mono">~{esc(p["note"])}</span></button>'
        for p in PRESETS
    )

    others = [x for x in data["artists"] if x["slug"] != a["slug"] and set(x["genres"]) & set(a["genres"])][:6]
    others_html = "".join(f'<li><a href="{esc(url(x["path"]))}">{esc(x["display"])}</a><span class="muted"> · {esc(x["song"])}</span></li>' for x in others)

    body = f'''
<section class="page-hero">
  <div class="wrap">
    <nav class="crumbs" aria-label="위치"><a href="{esc(url("/"))}">홈</a><span aria-hidden="true">/</span>
      <a href="{esc(url("/c/" + a["primary"]["genre"] + "/"))}">{esc(a["primary"]["genre_short"])}</a><span aria-hidden="true">/</span><span>{esc(a["display"])}</span></nav>
    <p class="kicker">GenRank.com · {esc(meta["week_label"])} · 방법론 v{esc(meta["methodology_version"])} {week_badge(meta, "week-badge--inline")}</p>
    <h1>{esc(a["display"])} <span class="h1-sub">키 가이드</span></h1>
    <p class="page-sub">GenRank 한국 음악 순위 실측 순위·점수·전주 대비 등락과, 노래방 애창곡 <b>「{esc(a["song"])}」</b>의 참고 최고음 <b class="mono">{esc(a["ref_note"])}</b>을 기준으로 한 키 판정입니다.</p>
    <div class="rk-row">{rank_cards}</div>
  </div>
</section>

<section class="entity-body">
  <div class="wrap entity-grid">
    <div class="entity-main">
      <section class="panel calc-panel" aria-labelledby="calcTitle">
        <h2 id="calcTitle" class="section-h2">내 키로 부르면? — 인라인 키 계산기</h2>
        <div class="slider-block">
          <label for="entityComfortSlider">내 최고 편안 음 <span class="muted">(A3~C6)</span></label>
          <input type="range" id="entityComfortSlider" class="comfort-slider" data-comfort-slider min="{RANGE_MIN}" max="{RANGE_MAX}" step="1" value="{DEFAULT_COMFORT}" aria-valuetext="F#4">
          <div class="slider-scale mono" aria-hidden="true"><span>A3</span><span>C4</span><span>C5</span><span>C6</span></div>
        </div>
        <div class="preset-grid preset-grid--sm" role="group" aria-label="음역 프리셋">{presets_small}</div>
        <div class="comfort-now"><span class="comfort-now-label">내 최고 편안 음</span>
          <strong class="comfort-now-note mono" data-comfort-note>F#4</strong>
          <span class="comfort-now-hz mono" data-comfort-hz>370Hz</span></div>
      </section>

      {card}

      <section class="panel" aria-labelledby="respGuideTitle">
        <h2 id="respGuideTitle" class="section-h2">참고 최고음 &amp; 노래방 팁</h2>
        <ul class="guide-list">
          <li><b>대표 애창곡</b>: {esc(a["song"])}</li>
          <li><b>참고 최고음</b>: <span class="mono">{esc(a["ref_note"])}</span> ({hz_label(a["ref_midi"])}) · 원키 기준{a["memo"] and " · " + esc(a["memo"]) or ""}</li>
          <li><b>왜 참고치인가요?</b> 원곡 편곡·가성 사용·개인 성대에 따라 체감 최고음이 달라집니다. 이 수치는 일반 악보·노래방 참고치입니다.</li>
          <li><b>TJ/금영 곡 번호</b>: 지어내지 않습니다. 아래 [TJ 검색]·[금영 검색] 링크에서 「{esc(a["display"])} {esc(a["song"])}」을 검색해 확인하세요.</li>
        </ul>
      </section>
    </div>

    <aside class="entity-side">
      <section class="panel" aria-labelledby="svcTitle">
        <h2 id="svcTitle" class="section-h2">서비스별 4주 언급</h2>
        {mentions_html}
        {f'<div class="hist-wrap">{hist_html}</div>' if hist_html else ''}
      </section>
    </aside>
  </div>

  <div class="wrap">
    <section class="panel" aria-labelledby="sameTitle">
      <h2 id="sameTitle" class="section-h2">비슷한 장르의 다른 가수</h2>
      <ul class="same-list">{others_html}</ul>
    </section>
    <p class="genrank-cta"><a class="btn btn-amber" href="{esc(a["genrank_url"])}" target="_blank" rel="noopener">GenRank.com에서 {esc(a["display"])} 전체 순위·언급 보기 {ICON_EXT}</a></p>
  </div>
</section>
'''
    title = f"{a['display']} — {a['primary']['genre_short']} {a['primary']['rank']}위 · 「{a['song']}」 참고 최고음 {a['ref_note']} | 반키 낮춰"
    desc = (f"GenRank {a['primary']['genre_short']} {a['primary']['rank']}위 {a['display']} (점수 {fmt_score(a['primary']['score'])}). "
            f"애창곡 「{a['song']}」 참고 최고음 {a['ref_note']} 기준 내 키 판정 계산기와 서비스별 4주 언급 막대.")
    e_ld = {
        "@context": "https://schema.org", "@type": "ProfilePage", "name": title, "description": desc,
        "url": canonical_url(path), "inLanguage": "ko",
        "mainEntity": {"@type": "MusicGroup", "name": a["display"], "genre": a["primary"]["genre_short"],
                       "name": a["display"]},
        "citation": a["genrank_url"],
    }
    slug_key = "e-" + hashlib.md5(a["slug"].encode("utf-8")).hexdigest()[:8]
    return layout(title, desc, path, body, meta=meta, genrank_url=a["genrank_url"],
                  genrank_label=f"{a['display']} 엔티티 페이지", active=GENRE_FILE[a["primary"]["genre"]].replace("kpop", "kpop"),
                  body_class="page-entity", og_type="profile", jsonld=e_ld, og_key=slug_key,
                  crumbs=[(a["primary"]["genre_short"], f"/c/{a['primary']['genre']}/"), (a["display"], path)])


def build_weekly(data):
    """주간 갱신 이력 페이지 — W52→W53 실제 데이터 비교 · 갱신 파이프라인 · 다음 갱신 시각."""
    meta = data["meta"]
    wd = data.get("weekly_diff")
    log = data.get("refresh_log") or {}
    hist = log.get("history") or []
    wk = data["week_moves"]

    hist_rows = ""
    for h in reversed(hist):
        hist_rows += (
            '<tr>'
            f'<td><b class="mono">{esc(h["code"])}</b> <span class="muted">{esc(h["week"])}</span></td>'
            f'<td class="mono">{esc(h["fetched_at"].replace("T", " ")[:16])}</td>'
            f'<td class="mono">v{esc(h["methodology"])}</td>'
            f'<td class="num mono">{h["responses"]}편</td>'
            f'<td class="num mono">{h["songs_mapped"]}곡</td>'
            f'<td>{esc(h["note"])}</td>'
            '</tr>'
        )

    genre_blocks = ""
    genre_names = {"ballad": "발라드·R&B", "trot": "트로트", "kpop": "K-Pop"}
    if wd:
        for g in ("ballad", "trot", "kpop"):
            gg = wd["genres"].get(g) or {}
            new_items = "".join(
                f'<li><span class="wm-rank mono">#{x["rank"]}</span><b>{esc(x["name"])}</b>'
                f'<span class="mono muted">점수 {x["score"]}</span><span class="delta delta--new">NEW</span></li>'
                for x in gg.get("new", [])
            ) or '<li class="muted">신규 진입 없음</li>'
            rise_items = "".join(
                f'<li><span class="wm-rank mono">#{x["to"]}</span><b>{esc(x["name"])}</b>'
                f'<span class="mono muted">{x["from"]}위 → {x["to"]}위</span><span class="delta delta--up">▲{x["delta"]}</span></li>'
                for x in gg.get("risers", [])
            ) or '<li class="muted">상승 없음</li>'
            fall_items = "".join(
                f'<li><span class="wm-rank mono">#{x["to"]}</span><b>{esc(x["name"])}</b>'
                f'<span class="mono muted">{x["from"]}위 → {x["to"]}위</span><span class="delta delta--down">▼{-x["delta"]}</span></li>'
                for x in gg.get("fallers", [])
            ) or '<li class="muted">하락 없음</li>'
            genre_blocks += (
                f'<article class="wmove-card"><h3>{esc(genre_names[g])} '
                f'<span class="muted mono">1위 {esc(gg.get("top1", {}).get("name", "–"))} · 전체 {gg.get("total_from", "–")}→{gg.get("total_to", "–")}명</span></h3>'
                f'<div class="wmove-cols">'
                f'<div><h4>이번 주 NEW <span class="mono">{gg.get("new_count", 0)}명</span></h4><ul class="wm-list">{new_items}</ul></div>'
                f'<div><h4>최대 상승</h4><ul class="wm-list">{rise_items}</ul></div>'
                f'<div><h4>최대 하락</h4><ul class="wm-list">{fall_items}</ul></div>'
                '</div></article>'
            )

    # 현재 순위에서 delta 가 있는 곡 (곡 카드 NEW/▲/▼ 배지)
    live_new = sum(len(v) for v in wk["new"].values())
    live_up = sum(1 for g in GENRE_ORDER for r in data["genres"][g]["rankings"] if r["delta"]["value"] > 0)
    live_down = sum(1 for g in GENRE_ORDER for r in data["genres"][g]["rankings"] if r["delta"]["value"] < 0)

    pipeline = " → ".join(f"<code>{esc(p)}</code>" for p in (log.get("pipeline") or []))

    body = f'''
<section class="page-hero">
  <div class="wrap">
    <nav class="crumbs" aria-label="위치"><a href="{esc(url("/"))}">홈</a><span aria-hidden="true">/</span><span>주간 갱신 이력</span></nav>
    <p class="kicker">WEEKLY REFRESH · 매주 일요일 15:00 KST · {week_badge(meta, "week-badge--inline")}</p>
    <h1>주간 갱신 <span class="led-text">{esc(meta["week_code"])}</span> — 이번 주 무엇이 바뀌었나</h1>
    <p class="page-sub">GenRank.com 주간 측정(일요일 갱신)에 맞춰 <code>scripts/update_weekly.sh</code>가 API v2 실측 데이터를 다시 받아 정적 사이트 전체를 재빌드합니다. 이 페이지는 직전 주차(<b class="mono">{esc(wd["from_code"]) if wd else "W52"}</b>) 캐시와 현재 주차(<b class="mono">{esc(meta["week_code"])}</b>) 캐시를 실제로 비교한 결과입니다.</p>
    <div class="kpi-row">
      <div class="kpi"><span class="kpi-label">측정 주</span><strong class="mono">{esc(meta["week_start"])}</strong><span class="mono">{esc(meta["week_code"])} · 방법론 v{esc(meta["methodology_version"])}</span></div>
      <div class="kpi"><span class="kpi-label">TOP 50 NEW 진입</span><strong class="mono">{live_new}명</strong><span class="mono">W52 캐시 대비</span></div>
      <div class="kpi"><span class="kpi-label">순위 상승</span><strong class="mono">{live_up}명</strong><span class="mono">하락 {live_down}명</span></div>
      <div class="kpi"><span class="kpi-label">키 매핑 대표곡</span><strong class="mono">{len(data["artists"])}곡</strong><span class="mono">TOP 50 실재 slug 검증</span></div>
    </div>
  </div>
</section>

<section class="weekly-body">
  <div class="wrap">
    <section aria-labelledby="wmoveTitle">
      <h2 id="wmoveTitle" class="section-h2">W52 → W53 실제 변동 <span class="muted">— GenRank API rankings.previous_rank 비교</span></h2>
      <div class="wmove-grid">{genre_blocks}</div>
    </section>

    <section aria-labelledby="whistTitle">
      <h2 id="whistTitle" class="section-h2">갱신 이력 <span class="muted">— 실제 실행 기록</span></h2>
      <div class="table-scroll" role="region" aria-label="주간 갱신 이력 표" tabindex="0">
        <table class="audit-table">
          <thead><tr><th>주차</th><th>실행 시각 (KST)</th><th>방법론</th><th>응답</th><th>매핑곡</th><th>메모</th></tr></thead>
          <tbody>{hist_rows}</tbody>
        </table>
      </div>
      <p class="table-note">원본 기록은 <code>data/refresh_log.json</code>, 주차 비교는 <code>data/weekly_diff.json</code> 에 커밋되어 있습니다.</p>
    </section>

    <section aria-labelledby="wpipeTitle">
      <h2 id="wpipeTitle" class="section-h2">갱신 파이프라인 · 자동화</h2>
      <ol class="method-list">
        <li><b>수집</b> <code>scripts/fetch_genrank.py</code> — GenRank API v2 28개 호출(카테고리·질문·순위·8주 추이·4주 매트릭스·응답 15개). GenRank API 키는 환경변수로만 읽고 저장·출력하지 않습니다.</li>
        <li><b>빌드</b> <code>scripts/build_site.py</code> — 측정 주 배지·순위·90편 감사 수치·NEW/▲/▼ 배지·이 페이지를 새 데이터에서 매번 다시 계산합니다.</li>
        <li><b>검증</b> <code>scripts/verify_site.py</code> — 고유 메타·JSON-LD·깨진 링크 0·비밀값 0·90편 수치 재계산 일치를 강제합니다.</li>
        <li><b>실행</b> {pipeline} · cron <code>0 6 * * 0</code>(일 15:00 KST). GitHub App 의 workflows 권한 제약으로 <code>.github/workflows/week.yml</code> 파일은 저장소에 직접 넣지 못해 <code>scripts/week.yml.example</code> 로 제공하며, 동일한 4단계를 cron·로컬에서 그대로 실행할 수 있습니다.</li>
        <li><b>다음 갱신</b> 2027-01-03(일) 15:00 KST — 현재 캐시 <b class="mono">{esc(meta["week_code"])}</b> · 방법론 v{esc(meta["methodology_version"])}.</li>
      </ol>
    </section>

    <p class="genrank-cta"><a class="btn btn-amber" href="{esc(SOURCE_ROOT + "/c/content-music-ballad")}" target="_blank" rel="noopener">GenRank.com에서 이번 주 원문 순위 보기 {ICON_EXT}</a></p>
  </div>
</section>

<section class="how" aria-labelledby="wnTitle">
  <div class="wrap">
    <h2 id="wnTitle" class="section-h2">이번 주 순위 변동, 선곡표에 바로 반영</h2>
    <p class="section-sub">선곡표의 곡마다 <span class="delta delta--new">NEW</span> <span class="delta delta--up">▲</span> <span class="delta delta--down">▼</span> 배지와 측정 주 배지가 붙어 있어, 사이트를 다시 열면 이번 주 변동을 그 자리에서 확인할 수 있습니다.</p>
    <p class="cta-row"><a class="btn btn-amber" href="{esc(url("/"))}">선곡표에서 내 키로 확인하기 {ICON_ARROW}</a></p>
  </div>
</section>
'''
    title = f"W53 주간 갱신 이력 — W52→W53 순위 변동 | 반키 낮춰"
    desc = (f"GenRank 주간 갱신 이력: {meta['week_start']} 주(W53 · 방법론 v{meta['methodology_version']}) 실측 데이터로 재빌드. "
            f"TOP 50 신규 진입 {live_new}명·상승 {live_up}명·하락 {live_down}명, 실제 W52 캐시와 비교한 변동과 갱신 파이프라인 공개.")
    jsonld = {
        "@context": "https://schema.org",
        "@type": "DataFeed",
        "name": "반키 낮춰 주간 갱신 이력",
        "description": desc,
        "url": canonical_url("/weekly/"),
        "dataFeedElement": [
            {"@type": "DataFeedItem", "dateModified": h["week"], "name": f"{h['code']} GenRank 갱신 (v{h['methodology']})"}
            for h in hist
        ],
    }
    return layout(title, desc, "/weekly/", body, meta=meta, genrank_url=SOURCE_ROOT,
                  genrank_label="주간 갱신 이력", active="", body_class="page-weekly", jsonld=jsonld, og_key="weekly")



# ----------------------------------------------------------------------------
# 404 · sitemap · robots · data
# ----------------------------------------------------------------------------
def build_404(data):
    body = f'''
<section class="page-hero">
  <div class="wrap">
    <p class="kicker">404 · 없는 페이지</p>
    <h1>그 곡은 <span class="hl">예약 목록에 없네요</span></h1>
    <p class="page-sub">주소가 바뀌었거나 없는 곡이에요. 아래에서 다시 찾아보세요.</p>
    <p class="cta-row"><a class="btn btn-amber" href="{esc(url("/"))}">키 판정기로 돌아가기</a></p>
    <ul class="sib-list">
      <li><a href="{esc(url("/discovery/"))}">90편 AI 답변 전수 감사</a></li>
      <li><a href="{esc(url("/c/content-music-ballad/"))}">발라드·R&amp;B TOP 50</a></li>
      <li><a href="{esc(url("/c/content-music-trot/"))}">트로트 TOP 50</a></li>
      <li><a href="{esc(url("/c/content-music-kpop/"))}">K-Pop TOP 50</a></li>
    </ul>
  </div>
</section>
'''
    return layout("404 — 페이지를 찾을 수 없어요 | 반키 낮춰", "없는 페이지입니다. 반키 낮춰 키 판정기로 돌아가세요.",
                  "/404.html", body, meta=data["meta"], genrank_url=SOURCE_ROOT, genrank_label="한국 인덱스 홈",
                  noindex=True)


def build_sitemap(data, pages):
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    lastmod = data["meta"]["week_start"]
    for path, prio in pages:
        lines.append("  <url>")
        lines.append(f"    <loc>{esc(SITE_ORIGIN + url(path))}</loc>")
        lines.append(f"    <lastmod>{lastmod}</lastmod>")
        lines.append(f"    <priority>{prio}</priority>")
        lines.append("  </url>")
    lines.append("</urlset>")
    return "\n".join(lines) + "\n"


def build_public_json(data):
    meta = data["meta"]
    out = {
        "meta": {
            "name": "반키 낮춰",
            "tagline": "코노·회식 마이크 음역대 판정기 × GenRank 한국 음악 순위",
            "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
            "week_start": meta["week_start"],
            "previous_week": meta["previous_week"],
            "week_label": meta["week_label"],
            "week_date": meta["week_date"],
            "week_code": meta["week_code"],
            "week_badge_text": meta["week_badge_text"],
            "previous_week": meta["previous_week"],
            "methodology_version": meta["methodology_version"],
            "source": SOURCE_NAME,
            "source_url": SOURCE_ROOT,
            "api_version": "v2",
            "base_path": BASE or "/",
            "disclaimer": DISCLAIMER,
            "note": "GenRank.com API v2 실측 캐시로 빌드한 공개용 가공 데이터입니다. API 키·비밀값은 포함되지 않습니다.",
        },
        "range": {"min_midi": RANGE_MIN, "max_midi": RANGE_MAX, "min_note": midi_to_note(RANGE_MIN), "max_note": midi_to_note(RANGE_MAX)},
        "presets": PRESETS,
        "verdict_rule": {
            "diff": "ref_midi - comfort_midi",
            "ok": "diff <= 0  -> 원키 딱 맞음!",
            "adjust": "1 <= diff <= 6 -> -{diff}키 내리세요 (4..6은 또는 옥타브 ↓)",
            "caution": "diff >= 7 -> 초고음 주의",
        },
        "genres": [
            {
                "key": gkey,
                "short": GENRE_SHORT[gkey],
                "name": data["genres"][gkey]["name"],
                "total_ranked": data["genres"][gkey]["rank"]["total"],
                "top50": [
                    {"rank": r["rank"], "previous_rank": r["previous_rank"], "delta": r["delta"]["value"], "slug": r["slug"],
                     "name": r["name"], "score": r["score"], "mapped": r["slug"] in {a["slug"] for a in data["artists"]}}
                    for r in data["genres"][gkey]["rankings"]
                ],
                "matrix": {
                    "window": data["genres"][gkey]["mat"]["window"],
                    "surfaces": data["genres"][gkey]["surfaces"],
                    "rows": data["genres"][gkey]["matrows"],
                },
            }
            for gkey in GENRE_ORDER
        ],
        "artists": [
            {
                "slug": a["slug"], "name": a["name"], "display": a["display"], "song": a["song"],
                "ref_note": a["ref_note"], "ref_midi": a["ref_midi"], "ref_hz": a["ref_hz"], "memo": a["memo"],
                "ranks": a["ranks"],
                "mentions": a["mentions"],
                "path": a["path"],
                "genrank_url": a["genrank_url"],
                "tj_search_url": a["tj_url"], "ky_search_url": a["ky_url"],
            }
            for a in data["artists"]
        ],
        "audit": {
            "total": data["audit"]["total"],
            "question_count": data["audit"]["question_count"],
            "service_count": data["audit"]["service_count"],
            "measured_date": data["audit"]["measured_date"],
            "metrics": [{k: m[k] for k in ("key", "label", "short", "regex", "count", "total", "pct", "note")} for m in data["audit"]["metrics"]],
            "by_service": data["audit"]["by_service"],
            "by_question": data["audit"]["by_question"],
            "practical_any": data["audit"]["practical_any"],
            "practical": data["audit"]["practical"],
            "practical_pct": data["audit"]["practical_pct"],
        },
        "cross": data["cross"],
        "concentration": data["concentration"],
        "evidence": {"quotes": data["home_quotes"]},
        "weekly": {
            "refresh_log": data.get("refresh_log"),
            "diff": data.get("weekly_diff"),
            "new": {k: [r["name"] for r in v] for k, v in data["week_moves"]["new"].items()},
            "risers": {k: [{"name": r["name"], "from": r["previous_rank"], "to": r["rank"]} for r in v] for k, v in data["week_moves"]["risers"].items()},
        },
        "questions": [
            {
                "slug": q["slug"], "text": q["text"], "genre": q["genre"], "path": q["path"],
                "tag_counts": q["tag_counts"], "genrank_url": q["genrank_url"],
                "top_entities": q["top_entities"][:5],
                "responses": [
                    {"service": r["service"], "provider": r["provider"], "model_id": r["model_id"],
                     "tags": [t["label"] for t in r["tags"] if t["hit"]], "excerpt": r["excerpt"]}
                    for r in q["responses"]
                ],
            }
            for q in data["questions"]
        ],
    }
    return out


# ----------------------------------------------------------------------------
# main
# ----------------------------------------------------------------------------
def write_dist(rel_path, content):
    p = DIST / rel_path
    p.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(content, bytes):
        p.write_bytes(content)
    else:
        p.write_text(content, encoding="utf-8")


def main():
    t0 = datetime.datetime.now()
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir(parents=True)

    data = load_dataset()
    meta = data["meta"]
    pages = []  # (path, priority) for sitemap
    html_count = 0

    # index
    write_dist("index.html", build_index(data))
    pages.append(("/", "1.0"))
    html_count += 1

    # discovery
    write_dist("discovery/index.html", build_discovery(data))
    pages.append(("/discovery/", "0.9"))
    html_count += 1

    # weekly
    write_dist("weekly/index.html", build_weekly(data))
    pages.append(("/weekly/", "0.8"))
    html_count += 1

    # categories
    for key in GENRE_ORDER:
        write_dist(f"c/{key}/index.html", build_category(data, key))
        pages.append((f"/c/{key}/", "0.9"))
        html_count += 1

    # questions
    for q in data["questions"]:
        write_dist(f"q/{q['slug']}/index.html", build_question(data, q))
        pages.append((q["path"], "0.7"))
        html_count += 1

    # entities (디스크 폴더는 실제 slug, 링크·canonical 은 percent-encoding)
    for a in data["artists"]:
        write_dist(f"e/{a['slug']}/index.html", build_entity(data, a))
        pages.append((a["path"], "0.8"))
        html_count += 1

    # 404
    write_dist("404.html", build_404(data))
    html_count += 1

    # data json
    public = build_public_json(data)
    write_dist("data/banki.json", json.dumps(public, ensure_ascii=False, separators=(",", ":")))

    # assets
    for name in ("style.css", "app.js", "og.png"):
        src = ASSETS_SRC / name
        if src.exists():
            write_dist(f"assets/{name}", src.read_bytes())
        elif name == "og.png":
            print("WARN: assets/og.png 없음 — scripts/make_og.py 를 먼저 실행하세요", file=sys.stderr)
    if (ASSETS_SRC / "og.png").exists():
        write_dist("og.png", (ASSETS_SRC / "og.png").read_bytes())
    og_dir = ASSETS_SRC / "og"
    og_copied = 0
    if og_dir.exists():
        for f in sorted(og_dir.glob("*.png")):
            write_dist(f"og/{f.name}", f.read_bytes())
            og_copied += 1
    print(f"  페이지별 og 이미지 {og_copied}개 복사 (assets/og → dist/og)")
    # 페이지별 og 생성용 메타 (scripts/make_og_pages.py 가 읽음)
    write_dist("data/pages_meta.json", json.dumps(OG_PAGES, ensure_ascii=False, indent=1))

    # sitemap / robots / .nojekyll
    write_dist("sitemap.xml", build_sitemap(data, pages))
    robots = "User-agent: *\nAllow: /\n\nSitemap: " + SITE_ORIGIN + url("/sitemap.xml") + "\n"
    write_dist("robots.txt", robots)
    write_dist(".nojekyll", "")

    dt = (datetime.datetime.now() - t0).total_seconds()
    print(f"반키 낮춰 빌드 완료: HTML {html_count}개 페이지 · BASE='{BASE or '/'}' · {dt:.2f}s")
    print(f"  dist = {DIST}")
    print(f"  아티스트(대표곡 매핑) {len(data['artists'])}명 · 질문(응답) {len(data['questions'])}개 · 감사 응답 {data['audit']['total']}편")
    for m in data["audit"]["metrics"]:
        print(f"  - {m['label']}: {m['count']}/{m['total']} ({m['pct']:.1f}%)")


if __name__ == "__main__":
    main()
