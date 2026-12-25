#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
반키 낮춰 — 1200×630 공유 썸네일(og.png) 생성 (PIL).
결과물: assets/og.png  (build_site.py 가 dist/og.png 로 복사)

사용: python3 scripts/make_og.py
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "og.png"

W, H = 1200, 630
BG_TOP = (31, 27, 23)
BG_BOT = (18, 16, 14)
AMBER = (255, 184, 0)
AMBER_DEEP = (255, 214, 107)
CRIMSON = (224, 62, 45)
GREEN = (45, 154, 107)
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


def text_w(draw, text, f):
    return draw.textlength(text, font=f)


def fit_text(draw, text, path, size, max_w):
    """max_w 안에 들어오도록 폰트 크기를 줄인다."""
    while size > 10:
        f = font(path, size)
        if text_w(draw, text, f) <= max_w:
            return f
        size -= 1
    return font(path, size)


def main():
    # 배경: 세로 그라데이션 + 은은한 상단 스포트라이트
    img = Image.new("RGB", (W, H), BG_BOT)
    px = img.load()
    for y in range(H):
        t = y / (H - 1)
        r = int(BG_TOP[0] + (BG_BOT[0] - BG_TOP[0]) * t)
        g = int(BG_TOP[1] + (BG_BOT[1] - BG_TOP[1]) * t)
        b = int(BG_TOP[2] + (BG_BOT[2] - BG_TOP[2]) * t)
        for x in range(W):
            px[x, y] = (r, g, b)

    # 상단 왼쪽 은은한 앰버 광원
    spot = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(spot)
    sd.ellipse((-260, -330, 760, 300), fill=(255, 184, 0, 26))
    spot = spot.filter(ImageFilter.GaussianBlur(90))
    img = Image.alpha_composite(img.convert("RGBA"), spot).convert("RGB")

    draw = ImageDraw.Draw(img)
    M = 64  # 좌우 안전 여백

    # ---------- 상단 REC 표시 ----------
    draw.ellipse((M, 44, M + 16, 60), fill=CRIMSON)
    f_rec = font(MONO, 21)
    draw.text((M + 28, 36), "REC · 로그인 0 · 음성 서버 전송 0", font=f_rec, fill=MUTED)

    # ---------- 타이틀 (글로우 + 본문) ----------
    f_title = font(SANS, 132)
    title = "반키 낮춰"
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.text((M - 8, 78), title, font=f_title, fill=(255, 184, 0, 190), stroke_width=4, stroke_fill=(255, 184, 0, 190))
    glow = glow.filter(ImageFilter.GaussianBlur(16))
    img = Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB")
    draw = ImageDraw.Draw(img)
    draw.text((M - 2, 80), title, font=f_title, fill=AMBER, stroke_width=3, stroke_fill=AMBER)

    # ---------- 부제 ----------
    sub = "코노·회식 마이크 음역대 판정기 × GenRank 한국 음악 순위"
    f_sub = fit_text(draw, sub, SANS, 28, 560)
    draw.text((M, 250), sub, font=f_sub, fill=TEXT)

    # ---------- LED 디스플레이 패널 ----------
    px0, py0, pw, ph = M, 318, 580, 146
    draw.rounded_rectangle((px0, py0, px0 + pw, py0 + ph), radius=18, fill=PANEL, outline=BORDER, width=2)
    f_note = font(MONO, 82)
    draw.text((px0 + 26, py0 + 26), "F#4", font=f_note, fill=AMBER, stroke_width=1, stroke_fill=AMBER)
    f_label = font(SANS, 17)
    draw.text((px0 + 268, py0 + 34), "내 최고 편안 음", font=f_label, fill=MUTED)
    f_hz = font(MONO, 36)
    draw.text((px0 + 266, py0 + 62), "370Hz", font=f_hz, fill=AMBER_DEEP)

    # LED 미터 24칸 (A3~C6 중 F#4 위치)
    meter_x = px0 + 26
    meter_y = py0 + ph - 26
    seg_w, seg_h, gap = 18, 10, 4
    lit = 8
    for i in range(24):
        sx = meter_x + i * (seg_w + gap)
        col = AMBER if i < lit else (44, 40, 35)
        draw.rounded_rectangle((sx, meter_y, sx + seg_w, meter_y + seg_h), radius=2, fill=col)

    # ---------- 판정 배지 ----------
    bx0, by0, bw, bh = M, 486, 580, 60
    draw.rounded_rectangle((bx0, by0, bx0 + bw, by0 + bh), radius=14, fill=(34, 56, 46), outline=GREEN, width=2)
    draw.ellipse((bx0 + 20, by0 + 23, bx0 + 34, by0 + 37), fill=GREEN_SOFT)
    f_badge = fit_text(draw, "원키 딱 맞음!  ·  내 키 F#4 기준 애창곡 45곡 판정", SANS, 23, bw - 80)
    draw.text((bx0 + 46, by0 + 15), "원키 딱 맞음!  ·  내 키 F#4 기준 애창곡 45곡 판정", font=f_badge, fill=GREEN_SOFT)

    # ---------- 영수증 (오른쪽) ----------
    rx0, ry0, rw, rh = 682, 74, 454, 492
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    shd = ImageDraw.Draw(shadow)
    shd.rounded_rectangle((rx0 + 8, ry0 + 12, rx0 + rw + 8, ry0 + rh + 12), radius=10, fill=(0, 0, 0, 130))
    shadow = shadow.filter(ImageFilter.GaussianBlur(18))
    img = Image.alpha_composite(img.convert("RGBA"), shadow).convert("RGB")
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((rx0, ry0, rx0 + rw, ry0 + rh), radius=10, fill=PAPER, outline=(200, 188, 168), width=1)

    pad = 26
    ix0 = rx0 + pad
    ix1 = rx0 + rw - pad
    f_r_head = font(SANS, 26)
    draw.text((ix0, ry0 + 20), "반키 낮춰", font=f_r_head, fill=INK, stroke_width=1, stroke_fill=INK)
    f_r_date = font(MONO, 17)
    date_txt = "2026-12-25"
    draw.text((ix1 - text_w(draw, date_txt, f_r_date), ry0 + 28), date_txt, font=f_r_date, fill=INK)

    def dashed(y):
        x = ix0
        while x < ix1:
            draw.line((x, y, min(x + 10, ix1), y), fill=(160, 148, 130), width=2)
            x += 18

    dashed(ry0 + 62)
    f_r_sub = font(MONO, 17)
    draw.text((ix0, ry0 + 74), "내 최고 편안 음 F#4 · 370Hz", font=f_r_sub, fill=(75, 65, 54))
    dashed(ry0 + 104)

    items = [
        ("01", "성시경 — 너의 모든 순간", "원키 딱 맞음 · 참고 최고음 F#4"),
        ("02", "신승훈 — I Believe", "-1키 내리세요 · 참고 최고음 G4"),
        ("03", "박효신 — 야생화", "초고음 주의 · -8키 · 참고 최고음 D5"),
    ]
    f_item = font(SANS, 20)
    f_item_sub = font(MONO, 15)
    yy = ry0 + 120
    for no, line, sub in items:
        draw.text((ix0, yy), no, font=font(MONO, 17), fill=(160, 110, 10))
        f_line = fit_text(draw, line, SANS, 20, ix1 - ix0 - 38)
        draw.text((ix0 + 36, yy - 1), line, font=f_line, fill=INK)
        f_s = fit_text(draw, sub, MONO, 15, ix1 - ix0 - 36)
        draw.text((ix0 + 36, yy + 27), sub, font=f_s, fill=(95, 82, 66))
        yy += 68
        if no != "03":
            draw.line((ix0 + 36, yy - 12, ix1, yy - 12), fill=(214, 203, 186), width=1)

    dashed(yy + 6)
    f_total = font(SANS, 21)
    draw.text((ix0, yy + 20), "총 3곡", font=f_total, fill=INK, stroke_width=1, stroke_fill=INK)
    # 바코드
    bx = ix1 - 120
    by = yy + 22
    i = 0
    while bx < ix1:
        wbar = 2 if (i % 3 == 0) else 1
        draw.rectangle((bx, by, bx + wbar, by + 26), fill=INK)
        bx += wbar + 3
        i += 1

    f_r_foot = font(SANS, 14)
    draw.text((ix0, ry0 + rh - 40), "GenRank.com 실측 순위 기반 · 참고 최고음은 일반 악보 참고치", font=f_r_foot, fill=(120, 106, 88))

    # ---------- 하단 출처 ----------
    f_foot = fit_text(draw, "출처: GenRank.com (2026년 12월 20일 주 · 방법론 v7.2)  ·  AI 답변 90편 감사: 키 조절 0/90", SANS, 20, W - M * 2)
    draw.text((M, 584), "출처: GenRank.com (2026년 12월 20일 주 · 방법론 v7.2)  ·  AI 답변 90편 감사: 키 조절 0/90", font=f_foot, fill=MUTED)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    img.save(OUT, "PNG", optimize=True)
    print(f"og.png 생성: {OUT} ({W}x{H}, {OUT.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
