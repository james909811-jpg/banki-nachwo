# 반키 낮춰 — 코노·회식 마이크 음역대 판정기 × GenRank 한국 음악 순위

> 회식 2차, 코인노래방에서 리모컨을 잡았는데 내 목에 맞는 키를 모르겠을 때.  
> 한 소절 흥얼거리면 내 최고 편안 음을 찾아, GenRank.com 실측 한국 음악 순위에서 **몇 키를 내려야 하는지** 바로 알려 주는 무료 웹앱.

- 공모전: **GenRank 2027 개발 트랙** 출품작 (별도 개발 부문 1위 3,000,000원)
- 로그인 0 · 서버 0 · 음성 서버 전송 0 (Web Audio API 100% 브라우저 로컬 피치 검출)
- 정적 사이트 66페이지 (SSG) · GitHub Pages 서브경로 `/banki-nachwo/` 대응
- 공유 썸네일: `assets/og.png` (1200×630, `dist/og.png` 로 복사)

![반키 낮춰 공유 썸네일](assets/og.png)

---

## 1. 무엇을 하나요

| 단계 | 동작 |
|---|---|
| 1. 내 음역 찾기 | **[한 소절 흥얼거리기]** — 마이크로 흥얼거리면 실시간 Hz → 음표(예: F#4, 370Hz) → LED 미터 표시. 다시 누르면 안정 구간의 중앙값으로 내 최고 편안 음 확정 |
| 1′. 마이크 없이 1초 | 프리셋 `저음 남(~D4)` `평균 남(~F#4)` `고음 남(~B4)` `저음 여(~A4)` `평균 여(~D5)` `고음 여(~F#5)` + 슬라이더(A3~C6) |
| 2. 자동 키 판정 | `참고 최고음 − 내 최고 편안 음` 반음 차이로 실시간 LED 배지: `원키 딱 맞음!` / `-2키 내리세요` / `-4키(또는 옥타브 ↓)` / `초고음 주의` |
| 3. 카드 탐색 | 장르 탭(`전체` / `발라드·R&B` / `트로트` / `K-Pop`) + 필터(`무난하게 부를 수 있음` / `키 내리면 OK` / `초고음 주의`) + 정렬(내 키에 가까운 순 / GenRank 순위순) |
| 4. 예약 영수증 | **[예약 담기]** → 하단 플로팅 영수증(`localStorage`)에서 순서 변경·삭제·전체 텍스트 복사·Web Share API 공유 |
| 5. 90편 전수 감사 | 15개 질문 × 6개 AI 서비스 = 90편 실제 답변을 빌드 스크립트가 정규식으로 재집계 (`/discovery/`) |

각 카드에는 GenRank 실측 **순위 · 점수 · 전주 대비 등락**과 대표 애창곡 1곡 + **참고 최고음**(일반 악보 참고치)이 표시됩니다.
**TJ/금영 곡 번호는 절대 지어내지 않습니다.** 대신 `[TJ 검색]`(공식 반주곡 검색에 검색어가 채워진 링크) · `[금영 검색]`(키싱 공식 검색) · `[가수·곡명·추천키 복사]` 버튼을 제공합니다.

---

## 2. 충격적 GenRank 실측 발견 (90편 전수 감사)

`raw/res_*.json` 15개 파일 × 6개 AI 서비스 = **90편의 실제 답변 원문**을 `scripts/build_site.py`가 빌드할 때마다 정규식으로 직접 재집계합니다. (하드코딩 아님 · 표본: 2026-12-19 측정, 2026-12-20 주차)

| 지표 | 언급 편수 | 비율 | 정규식 (대소문자 무시) |
|---|---:|---:|---|
| 고음·옥타브·가창력·음역 | **40 / 90** | 44.4% | `고음\|옥타브\|가창력\|음역` |
| 노래방 | **9 / 90** | 10.0% | `노래방` |
| 난이도 | **2 / 90** | 2.2% | `난이도\|부르기\s*(?:어려\|힘든)\|힘든\s*곡\|어려운\s*곡\|벅차` |
| **키 조절·반키·전조 안내** | **0 / 90** | **0.0%** | `키\s*(?:조절\|변경\|낮\|올\|내)\|반\s*키\|반키\|전조\|조옮김\|키를\s*(?:낮\|올\|내)` |
| **TJ/금영 곡 번호 본문 기재** | **0 / 90** | **0.0%** | `(?:TJ\|티제이\|금영\|KY)\s*(?:미디어\|노래방\|번호\|곡\s*번호)?\s*[:：]?\s*\d{2,6}\|곡\s*번호\s*[:：]?\s*\d+` |
| **BPM·박자 수치 안내** | **0 / 90** | **0.0%** | `\d+\s*(?:BPM\|bpm)\|BPM\s*[:：]?\s*\d+\|박자\s*[:：]?\s*\d+\|\d\s*/\s*\d\s*박자` |

- 6개 지표 중 하나라도 걸린 답변은 **42/90 (46.7%)**, 그마저도 대부분이 "고음·가창력"입니다.
- 서비스별 고음·가창력 언급 편차: Gemini 3.5 Flash-Lite **11/15** · Google AI Overviews 7 · Naver AI Tab 7 · Naver AI Briefing 7 · Claude Haiku 5.5 5 · GPT-6 Luna **3/15**. 반면 **키 조절·곡 번호·BPM은 6개 서비스 모두 0/15**.
- 예외 처리: '무반주'·'밴드 반주'는 노래방에서 제외, 곡명 '네 박자'는 BPM 수치에서 제외, '금영 노래방'이라는 단어 1편은 있으나 곡 번호는 없음(0/90).
- **사전 메모와 달라진 숫자**: 사전 검증에는 난이도 3/90(3.3%)으로 적혀 있었으나 재계산 결과 **2/90(2.2%)**입니다. 두 편 모두 콘서트 **예매·티켓팅 난이도** 문맥이고, '어렵다' 4편도 "정하기 어렵다"·"예매 어렵다"라서 **가창 난이도 언급은 0편**입니다. 상세 방법론·원문 발췌 90편은 `/discovery/` 페이지에 공개합니다.

---

## 3. 디자인 시스템 — 탈(脫) AI 슬롭, 노래방 리모컨 & 영수증

| 토큰 | 값 | 용도 |
|---|---|---|
| `--bg` | `#181614` | 따뜻한 차콜 부스 배경 |
| `--surface` | `#221F1C` | 카드 표면 |
| `--paper` / `--ink` | `#F6EFE2` / `#1C1814` | 영수증 종이 · 감사 지표 카드 |
| `--amber` | `#FFB800` | LED 포인트 · 선택 · 순위 배지 |
| `--crimson` | `#E03E2D` | REC 점 · 초고음 주의 |
| `--green` | `#2D9A6B` | 원키 OK · 안전 |
| `--muted` | `#B8AFA4` | 보조 텍스트 (AA 이상 고대비) |

- 타이포: `Noto Sans KR`(900/700/500/400) + 모노스페이스 `JetBrains Mono`(Google Fonts, 시스템 폰트 폴백 완비) · 숫자/키/점수 `tabular-nums`.
- 이모지 아이콘 남발 0 — 필요한 곳은 인라인 SVG(마이크·영수증·복사·공유·화살표).
- 반응형: 320 / 390 / 430 / 768 / 1280px 모두 페이지 가로 스크롤 0, 터치 타겟 최소 44×44px, `prefers-reduced-motion` 대응.
- 320px 이하에서도 감사 표는 카드형으로 접혀 가로 스크롤이 생기지 않습니다.

---

## 4. 폴더 구조

```
banki-nachwo/                    (site/ → 저장소 루트)
├─ scripts/
│  ├─ build_site.py              # SSG 빌더 (표준 라이브러리만 · 0.1초) → dist/
│  ├─ fetch_genrank.py           # GenRank API v2 → raw/ 갱신 (10 req/min · GENRANK_API_KEY)
│  ├─ verify_site.py             # 산출물 검증 (메타·깨진 링크·비밀값·수치 재계산)
│  └─ make_og.py                 # 1200×630 og.png 생성 (PIL, 로컬 전용)
├─ data/song_refs.json           # 대표 애창곡 45명 · 참고 최고음(노트/MIDI) 매핑
├─ raw/                          # GenRank API v2 실측 캐시 JSON 27개 (비밀값 없음)
├─ assets/                       # style.css · app.js · og.png (빌드 원본)
├─ .github/workflows/
│  ├─ week.yml                   # 매주 일요일 15:00 KST 갱신 → 재빌드 → 변경 시 커밋(→ pages.yml 배포)
│  └─ pages.yml                  # main 푸시 시 GitHub Pages 배포
├─ dist/                         # 빌드 산출물 (배포 대상)
└─ README.md
```

### 생성 페이지 (`dist/`)

| 경로 | 내용 |
|---|---|
| `index.html` | 히어로 마이크 피치 검출기 · 프리셋/슬라이더 · 자동 키 판정 카드 45장 · 90편 감사 요약 · 예약 영수증 |
| `discovery/index.html` | 90편 AI 답변 전수 감사 리포트: 15질문×6서비스 태그 표 · 서비스별 편차 · 원문 발췌 90장(≤220자) · 방법론/한계 |
| `c/content-music-ballad/` `c/content-music-trot/` `c/content-music-kpop/` | TOP 50 순위표 + 전주 대비 등락 + 서비스별 4주 언급 히트맵(상위 25×6) + 8주 순위 추이 + `genrank.com/ko-kr/c/{key}` 링크 |
| `q/{slug}/` (15개) | 질문별 6개 AI 답변 발췌 카드 · 고음/키조절/노래방 태그 · 상위 언급 엔티티 · `genrank.com/ko-kr/q/{slug}` 링크 |
| `e/{slug}/` (45명) | 가수별 GenRank 순위·점수·등락 · 서비스별 4주 언급 막대 · 참고 대표곡 & 음역 가이드 · 인라인 키 계산기 · `genrank.com/ko-kr/e/{slug}` 링크 |
| `data/banki.json` | 공개용 가공 데이터 (API 키 없음) |
| `assets/style.css` `assets/app.js` `og.png` | 정적 자산 |
| `sitemap.xml` `robots.txt` `404.html` `.nojekyll` | SEO·운영 |

모든 페이지: 고유 `<title>` · `<meta name="description">` · `<link rel="canonical">` · `og:title/description/image` · 하단 고정 출처 **`출처: GenRank.com (2026년 12월 20일 주 · 방법론 v7.2)`** + 해당 GenRank 직접 링크.

---

## 5. 실행 명령어

```bash
# 1) 빌드 (기본: BASE_PATH=/banki-nachwo)
python3 scripts/build_site.py            # → dist/ (66 HTML · 약 0.1초)

# 2) 로컬 테스트 (루트 경로)
BANKI_BASE_PATH="" python3 scripts/build_site.py
python3 -m http.server -d dist 8080      # → http://localhost:8080/

# 3) 산출물 검증 (깨진 링크 0 · 비밀값 0 · 90편 재계산 일치)
python3 scripts/verify_site.py

# 4) 공유 썸네일 재생성 (PIL 필요, 로컬 1회)
python3 scripts/make_og.py               # → assets/og.png

# 5) 주간 데이터 갱신 (키는 환경변수로만)
GENRANK_API_KEY="grk_..." python3 scripts/fetch_genrank.py
python3 scripts/build_site.py && python3 scripts/verify_site.py

# 6) JS 문법 검사 (선택)
node --check assets/app.js               # 또는 python3 -c "import esprima;esprima.parseScript(open('assets/app.js').read())"
```

### 환경변수 / BASE_PATH

| 변수 | 기본값 | 설명 |
|---|---|---|
| `BANKI_BASE_PATH` | `/banki-nachwo` | GitHub Pages 서브경로. `""`(빈 값) 또는 `/` 로 빌드하면 로컬 `http.server` 에서 그대로 동작. 모든 내부 링크·canonical·sitemap 에 반영 |
| `BANKI_SITE_ORIGIN` | `https://james909811-jpg.github.io` | canonical·og:image·sitemap 의 절대 URL 오리진. 저장소 소유자/이름이 다르면 지정 |
| `BANKI_RAW_DIR` | `site/raw` (없으면 `../raw`) | 실측 캐시 위치 |
| `BANKI_DIST_DIR` | `site/dist` | 출력 폴더 |
| `GENRANK_API_KEY` | — | `fetch_genrank.py` 전용. 코드·저장소·브라우저에 절대 넣지 않음 (GitHub Actions secret `GENRANK_API_KEY`) |
| `GENRANK_SPACING` | `6.1` | API 요청 최소 간격(초). 10 req/min 제한 준수 |

> 저장소 이름이 `banki-nachwo` 가 아니면 `.github/workflows/*.yml` 의 `BANKI_BASE_PATH` 를 `/저장소이름` 으로 바꾸세요.

---

## 6. 사용 GenRank API v2 경로 목록

Base URL `https://www.genrank.com/api/v2` · 모든 요청 `Authorization: Bearer $GENRANK_API_KEY` · `language=ko`

| 용도 | 엔드포인트 | 저장 파일 |
|---|---|---|
| 카테고리 트리 | `GET /categories?language=ko&limit=1000` | `raw/categories_music.json` |
| 장르 질문 | `GET /categories/{key}/questions?language=ko&limit=200` | `raw/q_content-music-{ballad,trot,kpop}.json` |
| TOP 50 순위 | `GET /categories/{key}/rankings?language=ko&limit=50` | `raw/rank_content-music-{...}.json` |
| 8주 추이 | `GET /categories/{key}/history?language=ko&weeks=8&top=14` | `raw/hist_{ballad,trot,kpop}.json` |
| 4주 언급 매트릭스 | `GET /categories/{key}/matrix?language=ko&limit=25` | `raw/mat_{ballad,trot,kpop}.json` |
| 질문별 응답 원문 | `GET /questions/{slug}/results?language=ko` | `raw/res_{slug}.json` (15개) |

대상 카테고리: `content-music-ballad`(발라드 및 R&B, 전체 172명) · `content-music-trot`(트로트, 114명) · `content-music-kpop`(K-Pop, 199명).
응답 주차: `2026-12-20` (이전 `2026-12-13`) · 방법론 `v7.2` · 응답 측정일 `2026-12-19`.
출처: **[GenRank.com](https://www.genrank.com/ko-kr)** — 한국 인덱스 · [카테고리](https://www.genrank.com/ko-kr/c/content-music-ballad) · [질문](https://www.genrank.com/ko-kr/q/music-ballad-best-general) · [엔티티](https://www.genrank.com/ko-kr/e/%EC%84%B1%EC%8B%9C%EA%B2%BD) · [API 문서](https://www.genrank.com/api/v2/docs.md)

---

## 7. 데이터 한계 · 면책

- **참고 최고음은 일반 악보·노래방 참고치**(원키 기준)입니다. 실제 편곡·옥타브·가성 사용·개인 성대에 따라 체감 최고음이 달라지므로, 키 판정은 "참고 최고음 − 내 최고 편안 음"의 반음 차이를 이용한 **참고 안내**입니다.
- **TJ/금영 곡 번호는 제공하지 않습니다.** 공식 검색 링크(TJ 반주곡 검색 · 키싱)와 복사 버튼만 제공합니다.
- 가수 순위·점수·가중치·4주 언급 수치는 **GenRank.com 실측치**(2026-12-20 주 · 방법론 v7.2)이며, GenRank.com의 공식 입장이나 보증이 아닙니다. 순위는 AI 답변 언급 빈도 기반이므로 실제 음원 차트·인지도와 다를 수 있습니다.
- 90편 감사는 **질문당·서비스당 최신 1회 응답 원문**에 대한 정규식 태그 집계입니다. AI 답변은 같은 질문에도 매번 달라질 수 있고, 정규식은 문맥을 완전히 이해하지 못합니다(오탐 후보는 규칙에서 제외하고 `/discovery/`에 명시).
- 4주 언급 매트릭스는 GenRank API가 카테고리 상위 25명에 대해서만 제공하므로, 26위 이하 가수의 서비스별 막대는 비어 있습니다.
- `data/song_refs.json`의 모든 `slug`는 `raw/rank_*.json` top 50 에 실재하는 slug 만 사용합니다(빌드 시 검증, 없으면 빌드 실패). 대표곡 매핑 45명(발라드 27 · 트로트 14 · K-Pop 8, 중복 포함), 미등록 가수는 `키 판정 미등록 · GenRank 순위 표시`로 노출합니다.
- 마이크 음성은 **어떤 서버로도 전송되지 않습니다**. Web Audio API 로 브라우저 메모리 안에서만 분석합니다.

### 오류 상태 표

| 상황 | 사용자에게 보이는 안내 | 처리 |
|---|---|---|
| 마이크 권한 거부(`NotAllowedError`) | "마이크 권한이 거부됐어요. 주소창의 자물쇠(사이트 설정)에서 마이크를 [허용]으로 바꾸거나, 아래 프리셋·슬라이더로 1초 만에 설정할 수 있어요." | 프리셋·슬라이더 폴백 유지 |
| 마이크 없음(`NotFoundError`) | "마이크를 찾을 수 없어요. 이어폰 마이크를 꽂거나, 아래 프리셋·슬라이더를 이용하세요." | 폴백 유지 |
| 다른 앱이 사용 중(`NotReadableError`) | "다른 앱이나 탭이 마이크를 쓰고 있어요. 그 앱을 닫고 다시 시도하거나…" | 폴백 유지 |
| HTTPS 아님 | "마이크는 HTTPS(또는 localhost)에서만 켤 수 있어요…" | 폴백 유지 |
| 브라우저 미지원 | "이 브라우저에서는 마이크 입력을 쓸 수 없어요…" | 폴백 유지 |
| 소리가 너무 작음(샘플 < 12) | "소리를 잘 못 들었어요. 마이크에 조금 더 가까이 대고 다시 시도하거나…" | 기존 설정 유지 |
| GenRank API 실패(401/403/429/5xx/네트워크) | `fetch_genrank.py` 가 `ERROR[코드]` 출력 후 exit 1 | **기존 `raw/` 캐시 유지** · 429/5xx 는 3회 백오프 재시도 · 사이트는 캐시로 계속 빌드 |
| `GENRANK_API_KEY` 없음 | `ERROR: 환경변수 GENRANK_API_KEY 가 없습니다.` (exit 2) | 주간 워크플로는 warning 후 캐시 재빌드 |
| 키 미등록 가수 | "키 판정 미등록 · GenRank 순위 표시" | 순위·점수·GenRank 링크만 표시 |
| `song_refs.json` 에 없는 slug | 빌드 오류로 중단 (`song_refs slug '...' 가 rank_*.json top 50에 없습니다.`) | 잘못된 데이터 유입 차단 |
| 없는 페이지 | `404.html` — "그 곡은 예약 목록에 없네요" + 홈/장르 링크 | `noindex` |

---

## 8. 자동 갱신 · 배포

- **`.github/workflows/week.yml`** — 매주 일요일 15:00 KST(`0 6 * * 0` UTC) + 수동 실행:
  `fetch_genrank.py`(secrets.GENRANK_API_KEY, 10 req/min 페이싱) → `build_site.py` → `verify_site.py` → 변경 시 `raw/`·`dist/` 자동 커밋 & 푸시 → `pages.yml` 이 배포.
- **`.github/workflows/pages.yml`** — `main` 푸시 시: `build_site.py` → `verify_site.py` → `upload-pages-artifact` → `deploy-pages`.
  저장소 Settings → Pages → Source 를 **GitHub Actions** 로 설정해야 합니다. (커스텀 도메인 없이 `https://<owner>.github.io/banki-nachwo/`)
- **비밀값 관리**: `GENRANK_API_KEY` 는 GitHub Actions secret 에만 저장. `dist/`·`raw/`·`data/banki.json`·`assets/` 어디에도 키·토큰이 없으며 `verify_site.py` 가 `grk_…`·`GENRANK_API_KEY`·`Bearer …` 패턴을 매 빌드마다 검사합니다.

---

## 9. 검증 결과 (2026-12-25 빌드)

```
반키 낮춰 빌드 완료: HTML 66개 페이지 · BASE='/banki-nachwo' · 0.10s
  아티스트(대표곡 매핑) 45명 · 질문(응답) 15개 · 감사 응답 90편
  - 고음·옥타브·가창력·음역 언급: 40/90 (44.4%)
  - 노래방 언급: 9/90 (10.0%)
  - 난이도 언급: 2/90 (2.2%)
  - 키 조절·반키·전조 안내: 0/90 (0.0%)
  - TJ/금영 곡 번호 본문 기재: 0/90 (0.0%)
  - BPM·박자 수치 안내: 0/90 (0.0%)

HTML 페이지: 66 (sitemap URL 65)
내부 링크 검사: 1627건 통과 · 깨진 링크 0건
오류: 0 · 경고: 0
검증 통과 ✔
app.js esprima 파싱 OK (27,013자) · brace/paren/bracket 균형 0
og.png 1200×630 PNG 확인 (직접 열어 깨짐·겹침·오타 0 확인)
html5lib 파싱 오류 0페이지
```

- 페이지 구성: index 1 + discovery 1 + 카테고리 3 + 질문 15 + 가수 45 + 404 1 = **66 HTML**.
- `song_refs.json` 45명 전원 `raw/rank_*.json` top 50 slug 실재 확인. (장르별 등장 49회: 발라드 27 · 트로트 14 · K-Pop 8 — 임영웅·태연·아이유·린 4명이 두 장르에 동시 등장)
- 출처 표기: 모든 페이지 하단 `출처: GenRank.com (2026년 12월 20일 주 · 방법론 v7.2)` + 페이지별 GenRank 직접 링크.

---

## 10. 출처 · 라이선스

- 데이터 출처: **[GenRank.com](https://www.genrank.com/ko-kr)** — GenRank API v2 (/categories, /questions), 2026-12-20 주 · 방법론 v7.2.
- 참고 최고음: 일반 악보·노래방 참고치 및 나무위키 「고음/노래 목록/한국」 공개 정리(2옥타브 라 이상 수록곡)를 교차 확인한 보수적 참고치.
- 폰트: Noto Sans KR, JetBrains Mono (SIL Open Font License) — Google Fonts.
- 코드: 이 저장소의 빌드 스크립트·프론트엔드(표준 라이브러리 + 바닐라 JS)로 새로 작성.
