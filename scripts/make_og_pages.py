#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
반키 낮춰 — 페이지별 1200×630 공유 그림(og/{key}.png) 생성 (PIL).

dist/data/pages_meta.json (build_site.py 가 생성) 을 읽어
모든 페이지에 그 페이지 제목·설명이 들어간 고유 og 이미지를 만듭니다.
결과물: assets/og/{key}.png (커밋) + dist/og/{key}.png (현재 빌드 복사)

사용:
    python3 scripts/build_site.py        # dist/data/pages_meta.json 생성
    python3 scripts/make_og_pages.py     # assets/og/*.png 생성
    python3 scripts/build_site.py        # dist/og/*.png 포함 재빌드
"""
import json
import os
import re
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
DIST = Path(os.environ.get("BANKI_DIST_DIR") or (ROOT / "dist"))
OUT_DIR = ROOT / "assets" / "og"

W, H = 1200, 630
BG_TOP = (31, 27, 23)
BG_BOT = (18, 16, 14)
AMBER = (255, 184, 0)
AMBER_DEEP = (255, 214, 107)
CRIMSON = (224, 62, 45)
GREEN_SOFT = (123, 224, 176)
PAPER = (246, 239, 226)
INK = (28, 24, 20)
TEXT = (243, 238, 230)
MUTED = (184, 175, 164)
PANEL = (14, 12, 11)
BORDER = (53, 48, 42)

SANS_CANDIDATES = [
    "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansKR-Regular.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]
MONO_CANDIDATES = [
    "/usr/share/fonts/pickle-hwp/NotoSansMonoCJKkr-Regular.ttf",
    "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
]


def pick_font(cands):
    for c in cands:
        if Path(c).exists():
            return c
    raise FileNotFoundError("폰트를 찾을 수 없습니다: " + str(cands))


SANS = pick_font(SANS_CANDIDATES)
MONO = pick_font(MONO_CANDIDATES)
_font_cache = {}


def font(path, size):
    key = (path, size)
    if key not in _font_cache:
        _font_cache[key] = ImageFont.truetype(path, size)
    return _font_cache[key]


def fit_font(draw, text, path, size, max_w, min_size=16):
    while size > min_size:
        f = font(path, size)
        if draw.textlength(text, font=f) <= max_w:
            return f
        size -= 1
    return font(path, size)


def wrap_title(draw, text, path, max_size, max_w, max_lines=3):
    """제목을 max_w 안에 들어오도록 줄바꿈 + 폰트 크기 자동 축소."""
    text = re.sub(r"\s+", " ", text).strip()
    size = max_size
    while size >= 30:
        f = font(path, size)
        lines, cur = [], ""
        for word in text.split(" "):
            cand = (cur + " " + word).strip()
            if draw.textlength(cand, font=f) <= max_w:
                cur = cand
            else:
                if cur:
                    lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        # 단어 하나가 너무 길면 강제 분할
        fixed = []
        for ln in lines:
            if draw.textlength(ln, font=f) <= max_w:
                fixed.append(ln)
            else:
                chunk = ""
                for ch in ln:
                    if draw.textlength(chunk + ch, font=f) <= max_w:
                        chunk += ch
                    else:
                        fixed.append(chunk)
                        chunk = ch
                if chunk:
                    fixed.append(chunk)
        if len(fixed) <= max_lines:
            return f, fixed
        size -= 4
    return font(path, 30), fixed[:max_lines]


def make_one(item, img_base):
    key = item["key"]
    title = item.get("title", "반키 낮춰")
    desc = item.get("description", "")
    path = item.get("path", "/")
    week = item.get("week", "")

    img = img_base.copy()
    draw = ImageDraw.Draw(img)
    M = 64

    # 상단 eyebrow
    draw.ellipse((M, 44, M + 16, 60), fill=CRIMSON)
    f_rec = font(MONO, 20)
    draw.text((M + 28, 37), "반키 낮춰 · 코노·회식 마이크 음역대 판정기 × GenRank", font=f_rec, fill=MUTED)

    # 페이지 제목 (줄바꿈)
    max_w = W - M * 2
    f_title, lines = wrap_title(draw, title, SANS, 74, max_w, max_lines=3)
    y = 96
    for ln in lines:
        draw.text((M - 2, y), ln, font=f_title, fill=AMBER, stroke_width=2, stroke_fill=AMBER)
        y += int(f_title.size * 1.2)
    if y < 220:
        y = 240

    # 설명 2줄
    if desc:
        f_desc = font(SANS, 24)
        dlines, cur = [], ""
        for word in desc.split(" "):
            cand = (cur + " " + word).strip()
            if draw.textlength(cand, font=f_desc) <= max_w:
                cur = cand
            else:
                if cur:
                    dlines.append(cur)
                cur = word
        if cur:
            dlines.append(cur)
        for ln in dlines[:3]:
            draw.text((M, y), ln, font=f_desc, fill=TEXT)
            y += 34

    # 하단 LED 바 (영수증 종이 띠 + 페이지 경로)
    by = H - 116
    draw.rounded_rectangle((M, by, W - M, by + 58), radius=12, fill=PANEL, outline=BORDER, width=2)
    f_path = font(MONO, 19)
    draw.text((M + 20, by + 17), "james909811-jpg.github.io/banki-nachwo" + path, font=f_path, fill=AMBER_DEEP)
    if week:
        f_wk = fit_font(draw, week, SANS, 18, 300)
        tw = draw.textlength(week, font=f_wk)
        draw.text((W - M - 20 - tw, by + 18), week, font=f_wk, fill=MUTED)

    # 하단 출처
    f_foot = font(SANS, 17)
    draw.text((M, H - 44), "출처: GenRank.com 실측 API v2 · AI 답변 90편 감수 · 로그인 0 · 음성 서버 전송 0", font=f_foot, fill=MUTED)

    out = OUT_DIR / f"{key}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, "PNG", optimize=True)
    return out


def base_image():
    img = Image.new("RGB", (W, H), BG_BOT)
    px = img.load()
    for y in range(H):
        t = y / (H - 1)
        r = int(BG_TOP[0] + (BG_BOT[0] - BG_TOP[0]) * t)
        g = int(BG_TOP[1] + (BG_BOT[1] - BG_TOP[1]) * t)
        b = int(BG_TOP[2] + (BG_BOT[2] - BG_TOP[2]) * t)
        for x in range(W):
            px[x, y] = (r, g, b)
    spot = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(spot)
    sd.ellipse((-260, -330, 760, 300), fill=(255, 184, 0, 26))
    spot = spot.filter(ImageFilter.GaussianBlur(90))
    img = Image.alpha_composite(img.convert("RGBA"), spot).convert("RGB")
    # 오른쪽 아래 사선 스트라이프 장식 (부스 벽 느낌 · 반투명 레이어)
    stripes = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(stripes)
    for i in range(10):
        x0 = W - 420 + i * 46
        d.line((x0, H, x0 + 180, 0), fill=(255, 184, 0, 20), width=2)
    img = Image.alpha_composite(img.convert("RGBA"), stripes).convert("RGB")
    return img


def main():
    meta_path = DIST / "data" / "pages_meta.json"
    if not meta_path.exists():
        raise SystemExit("dist/data/pages_meta.json 가 없습니다. 먼저 python3 scripts/build_site.py 를 실행하세요.")
    items = json.loads(meta_path.read_text(encoding="utf-8"))
    base = base_image()
    made = 0
    for it in items:
        make_one(it, base)
        made += 1
    print(f"페이지별 og 이미지 {made}개 생성 → {OUT_DIR}")


if __name__ == "__main__":
    main()
