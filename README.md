# 반키 낮춰 — 코노·회식 마이크 음역대 판정기 × GenRank 한국 음악 순위

> **한 줄 소개** — 회식 2차 코인노래방에서 리모컨을 잡기 전, 한 소절 흥얼거리면 내 최고 편안 음을 찾아 **리모컨을 몇 키로 맞춰야 하는지** GenRank.com 실측 한국 음악 순위 위에서 바로 알려 주는 무료 정적 웹앱.

- **배포 주소**: https://james909811-jpg.github.io/banki-nachwo/
- **소스 저장소**: https://github.com/james909811-jpg/banki-nachwo (`main` 소스 · `gh-pages` 배포)
- **데이터 출처**: **출처: GenRank.com** — GenRank API v2 실측치, **2026-12-27 주 (W53)** · 방법론 **v7.3**
- **공모전**: GenRank 2027 개발 트랙 출품작 (`0097 반키 낮춰`) · **v3 (2026-12-28)**
- 로그인 0 · 서버 0 · 음성 서버 전송 0 (Web Audio API 100% 브라우저 로컬 피치 검출)
- 정적 사이트 **63페이지** (SSG) · GitHub Pages 서브경로 `/banki-nachwo/`

![반키 낮춰 공유 썸네일](assets/og.png)

---

## 1. 서비스 소개 — 이 화면이 곧 코인노래방 부스입니다

| 단계 | 동작 |
|---|---|
| 1. 마이크로 한 소절 | **[한 소절 흥얼거리기]** — 마이크로 흥얼거리면 실시간 Hz → 음표(예: F#4, 370Hz) → LED 미터. 다시 누르면 안정 구간 중앙값으로 내 최고 편안 음 확정 + **오늘 날짜로 프로필 기록** |
| 1′. 마이크 없이 1초 | 프리셋 `저음 남(~D4)` `평균 남(~F#4)` `고음 남(~B4)` `저음 여(~A4)` `평균 여(~D5)` `고음 여(~F#5)` + 슬라이더(A3~C6). 마이크 권한 거부·미지원·사용 중에도 프리셋으로 바로 판정 |
| 2. **리모컨 키 조절 다이얼** | `♭5 ♭4 ♭3 ♭2 ♭1 · 원키 · ♯1 ♯2 ♯3` 물리 리모컨 스타일 다이얼(− / + / 스톱 버튼). 다이얼을 ♭2로 맞추면 선곡표가 **`◆ 리모컨 ♭2로 OK` / `◆ -N키 더 내려야`** 로 실시간 갱신되고, 「이 설정에서 바로 부를 수 있는 곡 N/41곡」을 표시 |
| 3. **오늘 밤 3곡 세트 뽑기** | **오프닝 · 클라이맥스 · 마무리** 3곡을 GenRank API v2 응답(`data/banki.json`)에서 뽑아 티켓으로 표시. **[카톡용 한 줄 복사]**(`[반키 낮춰] 오늘 밤 3곡 세트 \| …`) · 공유 · 다시 뽑기 |
| 4. **내 음역대 프로필** | 마이크·프리셋으로 기록한 음역을 날짜별(localStorage)로 저장하고 **지난 측정 대비 변동**(`▲ 1키 올라감 · 6일 전 F#4 → 오늘 G4`) 추적. [오늘 음역으로 기록] 수동 기록 |
| 5. **내 단골 애창곡 보관함** | 선곡표 [보관함 담기] → 곡마다 **내 편한 키(♭5~♯3)** · **성공 메모**(예: 「♭2에서 후렴 성공」) · TJ/금영 메모란 · 순서 변경 · 카톡용 한 줄 복사 · 공유. localStorage에 남아 다음 회식에 그대로 |
| 6. 노래방 노래책 선곡표 | 카드 격자가 아닌 **ledger 행** 41장: 큰 순위 숫자 · 가수/곡 · 참고 최고음 · 추천 키 LED · **측정 주 `2026-12-27 주 (W53)`** · 전주 대비 `NEW/▲/▼` · **`GenRank 원문 ↗`** · TJ/금영 검색 · 복사 · 보관함 담기. 장르 탭 · 판정 필터(지금 리모컨 설정 OK / 원키 / 키 내림 / 초고음) · 검색 · 정렬 |
| 7. 주간 갱신 | 헤더·배지·`/weekly/` — **W52→W53 실제 변동**, 갱신 이력, 파이프라인. 새 주차를 처음 열면 `NEW · 이번 주 W53 갱신` 배지 |
| 8. 90편 전수 감사 | 한 줄 인사이트 띠 → **`/discovery/`** 상세 리포트 (첫 화면 상단 대시보드 제거) |

각 곡 카드에는 GenRank 실측 **순위 · 점수 · 전주 대비 등락 · 측정 주**와 대표 애창곡 1곡 + **참고 최고음**(일반 악보 참고치)이 표시됩니다.
**TJ/금영 곡 번호는 절대 지어내지 않습니다.** `[TJ 검색]`(공식 반주곡 검색 링크) · `[금영 검색]`(키싱 공식 검색) · `[가수·곡명·추천키 복사]` 버튼만 제공합니다.

### v3 화면 구성 (스크린샷 `docs/screenshots/`)

| 파일 | 내용 |
|---|---|
| `docs/screenshots/mobile_home_390x844.png` | 모바일 390×844 첫 화면 — 부스 콘솔 + 하단 고정 미니 리모컨 |
| `docs/screenshots/mobile_songbook_390x844.png` | 모바일 선곡표(노래책 행)·리모컨 적합 배지 |
| `docs/screenshots/mobile_locker_390x844.png` | 모바일 보관함(내 편한 키·성공 메모) |
| `docs/screenshots/desktop_home_1280x800.png` | 데스크톱 1280×800 첫 화면 |
| `docs/screenshots/desktop_discovery_1280x800.png` | `/discovery/` v3 발견 섹션(비교 막대·쏠림·교차표) |
| `docs/screenshots/desktop_weekly_1280x800.png` | `/weekly/` W52→W53 갱신 이력 |
| `docs/screenshots/state_error_offline_1280x800.png` | 데이터 실패/오프라인 안내 + [다시 시도] |
| `docs/screenshots/state_mic_denied_390x844.png` | 마이크 권한 거부 폴백 안내 |

---

## 2. 사용한 GenRank.com API v2 경로

Base URL `https://www.genrank.com/api/v2` · 모든 요청 `Authorization: Bearer $GENRANK_API_KEY` · `language=ko`
수집 스크립트: `scripts/fetch_genrank.py` (표준 라이브러리만 · 10 req/min 페이싱 · 응답을 `raw/` 에 JSON 으로 저장)

| # | 엔드포인트 (정확한 경로) | 저장 파일 | 어디에 쓰이나 |
|---|---|---|---|
| 1 | `GET /api/v2/categories?language=ko&limit=1000` | `raw/categories_music.json` | 카테고리 트리 · API/방법론 버전 · 장르 키 |
| 2 | `GET /api/v2/categories/{key}/rankings?language=ko&limit=50` | `raw/rank_content-music-{ballad,trot,kpop}.json` | 선곡표 41곡·TOP 50 순위·점수·전주 대비 등락·측정 주(`week_start`) |
| 3 | `GET /api/v2/categories/{key}/questions?language=ko&limit=200` | `raw/q_content-music-{ballad,trot,kpop}.json` | 질문 목록·질문 URL·홈 질문 원문 링크 |
| 4 | `GET /api/v2/categories/{key}/matrix?language=ko&limit=25` | `raw/mat_{ballad,trot,kpop}.json` | 서비스별 4주 언급 히트맵 · **장르 쏠림 지수** · 편차 스포트라이트 |
| 5 | `GET /api/v2/categories/{key}/history?language=ko&weeks=8&top=14` | `raw/hist_{ballad,trot,kpop}.json` | 8주 순위 추이 스파크라인 |
| 6 | `GET /api/v2/questions/{slug}/results?language=ko` | `raw/res_{slug}.json` (15개) | 90편 AI 답변 전수 감사 · **서비스별 실용 정보 비교** · **AI 상위 20명 × 평균 음역 교차표** |

- 대상 카테고리: `content-music-ballad`(발라드 및 R&B, 전체 227명) · `content-music-trot`(트로트, 118명) · `content-music-kpop`(K-Pop, 185명)
- 응답 주차: `2026-12-27` (W53, 이전 `2026-12-20` W52) · 방법론 `v7.3` · 응답 측정일 `2026-12-26`
- 공개 원문 페이지: 카테고리 `https://www.genrank.com/ko-kr/c/{category_key}` · 엔티티 `https://www.genrank.com/ko-kr/e/{slug}` · 질문 `https://www.genrank.com/ko-kr/q/{slug}`
- API 문서: https://www.genrank.com/api/v2/docs.md

---

## 3. 데이터 발견 요약 (v3 · `/discovery/` · 90편 실측치)

`raw/res_*.json` 15개 파일 × 6개 AI 서비스 = **90편의 실제 답변 원문**을 `scripts/build_site.py`가 빌드할 때마다 정규식으로 직접 재집계합니다. (하드코딩 아님 · 표본: 2026-12-26 측정, W53 · v7.3)

| 지표 | 언급 편수 | 비율 | 정규식 (대소문자 무시) |
|---|---:|---:|---|
| 고음·옥타브·가창력·음역 | **38 / 90** | 42.2% | `고음\|옥타브\|가창력\|음역` |
| 노래방 | **6 / 90** | 6.7% | `노래방` |
| 난이도 | **2 / 90** | 2.2% | `난이도\|부르기\s*(?:어려\|힘든)\|힘든\s*곡\|어려운\s*곡\|벅차` |
| **키 조절·반키·전조 안내** | **0 / 90** | **0.0%** | `키\s*(?:조절\|변경\|낮\|올\|내)\|반\s*키\|반키\|전조\|조옮김\|키를\s*(?:낮\|올\|내)` |
| **TJ/금영 곡 번호 본문 기재** | **0 / 90** | **0.0%** | `(?:TJ\|티제이\|금영\|KY)\s*(?:미디어\|노래방\|번호\|곡\s*번호)?\s*[:：]?\s*\d{2,6}\|곡\s*번호\s*[:：]?\s*\d+` |
| **BPM·박자 수치 안내** | **0 / 90** | **0.0%** | `\d+\s*(?:BPM\|bpm)\|BPM\s*[:：]?\s*\d+\|박자\s*[:：]?\s*\d+\|\d\s*/\s*\d\s*박자` |

### v3 새 발견 3가지 (`/discovery/`)

1. **서비스별 고음·음역 언급 vs 실용 정보 언급** — Gemini 3.5 Flash-Lite 고음 **11/15** · 실용 3/15, Google AI Overviews 9/15 · 2/15, Naver AI Briefing 7/15 · **0/15**, Claude Haiku 5.5 4/15 · 1/15, Naver AI Tab 4/15 · 2/15, GPT-6 Luna **3/15** · **0/15**. 실용 8편은 전부 '노래방' 단어 6편 + 예매 난이도 2편뿐. 6개 서비스 모두 키 조절·곡 번호·BPM은 0/15.
2. **장르별 AI 추천 쏠림 지수** (4주 언급 매트릭스 상위 25명 × 6개 서비스, 창 2026-12-06 ~ 2026-12-27) — 상위 5명 합계가 **발라드 37.8% · 트로트 36.2% · K-Pop 37.0%**, 1위는 성시경 9.7% · 송가인 9.1% · 방탄소년단 10.5%.
3. **AI 상위 20명 가수 × 평균 음역 교차표** — 90편 응답에 등장한 서로 다른 이름 **246명 · 총 804회**(상위 10명 17.2% · 상위 20명 30.5%) 중 상위 20명 가운데 **16명**이 대표곡 키와 매핑. 평균 남성 최고 편안 음 **F#4** 기준 **10/16명(62.5%)** 의 대표곡이 **-4키 이상** 내려야 하고(예: 아이유 「좋은 날」 F#5 → -12키, 박정현 「꿈에」 F5 → -11키), 평균 여성 **D5** 기준은 **1/16명(6.2%)** 뿐. 전체 41곡 기준으로도 남 F#4 **23/41(56.1%)** 가 4키+ vs 여 D5 1/41(2.4%).

- 상세 방법론·정규식 표·원문 발췌 90장·교차표 20행은 `/discovery/` 페이지에 공개합니다.

---

## 4. 주간 갱신 — W52 → W53 실제 실행 기록

| 주차 | 실행 시각 (KST) | 방법론 | 응답 | 매핑곡 | 비고 |
|---|---|---|---|---:|---|
| W52 `2026-12-20` | 2026-12-25 14:10 | v7.2 | 90편 | 45곡 | v1·v2 최초 수집 |
| **W53 `2026-12-27`** | **2026-12-28 11:36** | **v7.3** | 90편 | 41곡 | `fetch_genrank.py` 28회 호출 → 전체 재빌드·검증 · **v3 배포** |

- **W52→W53 변동** (`data/weekly_diff.json`, `/weekly/`): TOP 50 신규 진입 7명(최유리 #9, 이적 #24, 김아연 #27, 10cm #29, 이예지 #34, 이석훈 #46, 우효 #49) · 최대 상승 이승기 120→38위(▲82), 카더가든 94→36위(▲58), 트로트 김희재 93→41위(▲52) · 하락 최대 다수. 전체 순위 수 발라드 172→227, 트로트 114→118, K-Pop 199→185.
- **갱신 이력**: `data/refresh_log.json` · **선곡표·카테고리·가수·질문·감사 페이지 전부** 새 측정 주 배지 `측정 주 2026-12-27 주 (W53)` 로 자동 재계산.
- **자동화**: `scripts/update_weekly.sh` (fetch → build → verify) · `scripts/week.yml.example` (GitHub Actions `schedule: cron "0 6 * * 0"` = 일요일 15:00 KST) · cron 예시. GitHub App 에 `workflows` 권한이 없어 `.github/workflows/week.yml` 파일은 직접 푸시할 수 없고(실제 푸시 거부 확인), 그대로 복사해 쓰는 예시 파일을 `scripts/week.yml.example` 에 둡니다.

---

## 5. 에러 · 지연 · 빈 결과 처리 (안정성)

### 클라이언트 (`assets/app.js`) — 실제 UI와 코드에 모두 구현

| 상황 | 사용자에게 보이는 안내 | 처리 |
|---|---|---|
| `data/banki.json` 요청 직후 | 배너 `최신 주간 실측 데이터(data/banki.json)를 불러오는 중…` (LED 점멸 로딩 상태) | 정적 HTML 본문은 이미 완전하게 동작 |
| 응답 **1.5초 초과** | `데이터 응답이 느립니다… 잠시만 기다려 주세요. 정적 화면은 이미 사용할 수 있습니다.` | 응답 오면 배너 자동 닫힘 |
| 응답 **9초 타임아웃** (`AbortController`) | `응답 시간이 9초를 넘어 요청을 멈췄습니다. 저장된 정적 화면으로 표시 중입니다. [다시 시도]` | `[다시 시도]` → `loadData()` |
| `fetch` 실패 · 비정상 JSON · HTTP 오류 | `데이터 요청에 실패했습니다. 저장된 정적 화면으로 표시 중입니다. [다시 시도]` | `[다시 시도]` 버튼, 정적 화면 100% 유지 |
| **오프라인** (`offline` 이벤트 / `navigator.onLine === false`) | `오프라인 상태입니다. 저장된 정적 화면으로 계속 사용할 수 있어요 — 순위·키 판정·보관함은 그대로 동작하고, 온라인이 되면 자동으로 최신 주간 데이터를 다시 확인합니다.` | `online` 이벤트 → `loadData()` 자동 재시도 |
| 검색·필터(장르/판정/리모컨 OK/검색어) 결과 **0건** | `조건에 맞는 곡이 없습니다.` + `[필터 초기화]` | 장르 `전체`, 판정 `전체`, 검색어 지움, 정렬 유지 |
| 보관함이 비어 있음 | `아직 담은 곡이 없어요…` 빈 상태 + `0곡` | 홈 보관함 패널·하단 보관함 패널 양쪽에 표시. 비우기 버튼은 두 번 눌러 확인 |
| 새 주차 데이터 감지 | `NEW · 이번 주 W53 갱신 · TOP 50 신규 7명` 배지 + 토스트 | `localStorage`의 마지막 확인 주차와 비교 |
| 마이크 권한 거부(`NotAllowedError`) | `마이크 권한이 거부됐어요. … 프리셋·슬라이더로 바로 판정 가능합니다.` | 프리셋·슬라이더 폴백 유지 |
| 마이크 없음 / 다른 앱 사용 중 / HTTPS 아님 / 미지원 | 각각 `NotFoundError` · `NotReadableError` · HTTPS 안내 · `getUserMedia` 없음 안내 | 모두 동일 폴백 |
| 소리가 너무 작음(샘플 < 12) | `소리를 잘 못 들었어요…` | 기존 음역 유지 |
| JavaScript 꺼짐 | `<noscript>` 안내 | 정적 HTML 기본 F#4 판정·순위 표시 |
| 없는 페이지 | `404.html` — `그 곡은 예약 목록에 없네요` + 홈/장르 링크 | `noindex` |

### 수집 스크립트 (`scripts/fetch_genrank.py`)
- GenRank API 실패(401/403/429/5xx/네트워크/JSON) → `ERROR[코드]` 출력 후 exit 1 · **기존 `raw/` 캐시 유지** · 429/5xx 3회 백오프 재시도.
- `GENRANK_API_KEY` 없음 → `ERROR: 환경변수 GENRANK_API_KEY 가 없습니다.` (exit 2) · `update_weekly.sh` 는 캐시로 재빌드.
- **상태 시뮬레이션 테스트 훅**: `/?net=error` · `/?net=slow` · `/?net=offline` 로 네트워크 실패·지연·오프라인을 강제해 오류 UI와 [다시 시도] 동작을 검증할 수 있습니다(`?net=` 없이 열면 정상 동작).
- `song_refs.json` slug 가 TOP 50 에 없으면 빌드 중단(이번 W53 에서 4곡 제외 처리).
- 키 미등록 가수 → `키 판정 미등록 · GenRank 순위 표시` (순위·점수·GenRank 링크만 표시).

---

## 6. 검색 노출 · SEO (63페이지 전수 검증)

- **모든 페이지 고유** `<title>` · `<meta name="description">` · `<link rel="canonical">` · `og:title/description/url/image:alt` · twitter card.
- **전 페이지 JSON-LD 구조화 데이터**: `WebApplication`(홈) · `WebPage` · `BreadcrumbList`(하위 페이지) · `CollectionPage`(장르) · `QAPage`(질문 15) · `ProfilePage`(가수 41) · `DataFeed`(/weekly/).
- **페이지별 고유 공유 그림 62개** `/og/{key}.png` (1200×630, 제목·설명·경로·측정 주 자동 렌더, `scripts/make_og_pages.py`) + 대표 `og.png`.
- `sitemap.xml` 62 URL · `robots.txt` Allow + Sitemap · `404.html` noindex · `.nojekyll`.
- 정적 HTML 첫 응답에 모든 본문(부스 콘솔·41곡·발견·주간 이력) 포함(SSR).

---

## 7. 로컬 실행 및 검증 명령

```bash
# 1) 빌드 (기본: BASE_PATH=/banki-nachwo) → dist/ (63 HTML · 약 0.2초)
python3 scripts/build_site.py

# 2) 페이지별 og 이미지 생성 (PIL · 1회, 결과는 assets/og/ 에 커밋)
python3 scripts/make_og_pages.py && python3 scripts/build_site.py

# 3) 로컬 테스트 (루트 경로)
BANKI_BASE_PATH="" python3 scripts/build_site.py
python3 -m http.server -d dist 8080      # → http://localhost:8080/

# 4) 산출물 검증 — 고유 메타 63/63 · JSON-LD 전 페이지 · 페이지별 og:image 62/62 ·
#    깨진 링크 0 · 비밀값 0 · 90편 수치 재계산 · 카드 41장 측정 주/원문 링크 41/41
python3 scripts/verify_site.py

# 5) JS 문법 검사
python3 -c "import esprima;esprima.parseScript(open('assets/app.js',encoding='utf-8').read());print('OK')"

# 6) 주간 데이터 갱신 (키는 환경변수로만)
GENRANK_API_KEY="grk_..." bash scripts/update_weekly.sh
```

### 환경변수

| 변수 | 기본값 | 설명 |
|---|---|---|
| `BANKI_BASE_PATH` | `/banki-nachwo` | GitHub Pages 서브경로. `""` 로 빌드하면 로컬 루트에서 동작. 모든 내부 링크·canonical·sitemap·og:image 에 반영 |
| `BANKI_SITE_ORIGIN` | `https://james909811-jpg.github.io` | canonical·og:image·sitemap 절대 URL 오리진 |
| `BANKI_RAW_DIR` | `site/raw` | 실측 캐시 위치 |
| `BANKI_DIST_DIR` | `site/dist` | 출력 폴더 |
| `GENRANK_API_KEY` | — | `fetch_genrank.py` 전용. 코드·저장소·브라우저에 절대 넣지 않음 |
| `GENRANK_SPACING` | `6.1` | API 요청 최소 간격(초). 10 req/min 제한 준수 |

---

## 8. API 키 보안 원칙

- `GENRANK_API_KEY` 는 **환경변수로만** 읽습니다 (`scripts/fetch_genrank.py`). 코드·`raw/`·`data/`·`dist/`·README 어디에도 키를 적지 않습니다.
- `.gitignore` 에 `.env*`, `*.secret*`, `raw/*.secret*` 등록.
- `scripts/verify_site.py` 가 매 빌드마다 배포 산출물 전체(`.html/.json/.js/.css/.xml/.txt`)에서 `grk_…`, `GENRANK_API_KEY`, `Bearer …` 패턴을 검사해 **비밀값 0건**을 강제합니다.
- 마이크 음성은 어떤 서버로도 전송되지 않습니다(Web Audio API 로컬 처리). 입력한 음역·프로필·보관함은 브라우저 `localStorage` 에만 저장됩니다.

---

## 9. 폴더 구조 · 생성 페이지

```
banki-nachwo/                    (site/ → 저장소 루트)
├─ scripts/
│  ├─ build_site.py              # SSG 빌더 (표준 라이브러리만 · 0.2초) → dist/
│  ├─ fetch_genrank.py           # GenRank API v2 → raw/ 갱신 (GENRANK_API_KEY 환경변수)
│  ├─ update_weekly.sh           # 주간 자동 갱신: fetch → build → verify
│  ├─ week.yml.example           # GitHub Actions week.yml 예시 (workflows 권한 제약으로 예시 파일)
│  ├─ make_og.py                 # 1200×630 대표 og.png
│  ├─ make_og_pages.py           # 페이지별 1200×630 og/{key}.png 62개
│  ├─ verify_site.py             # 산출물 검증 (메타·JSON-LD·og·링크·비밀값·수치·주간)
├─ data/
│  ├─ song_refs.json             # 대표 애창곡 41명 · 참고 최고음(노트/MIDI)
│  ├─ weekly_diff.json           # W52→W53 실제 변동 비교
│  └─ refresh_log.json           # 주간 갱신 실행 이력
├─ raw/                          # GenRank API v2 실측 캐시 JSON 27개 (비밀값 없음)
├─ assets/                       # style.css · app.js · og.png · og/ (62 PNG)
├─ docs/screenshots/             # 모바일·데스크톱·상태별 실측 스크린샷
├─ dist/                         # 빌드 산출물 (gh-pages 배포 대상)
├─ CHANGELOG.md                  # v1→v2→v3 변경 이력
└─ README.md
```

| 경로 | 내용 |
|---|---|
| `index.html` | 부스 콘솔(마이크 튜너 · **리모컨 키 조절 다이얼** · **3곡 세트 티켓**) · 개인화 요약 · **내 음역대 프로필** · **내 단골 애창곡 보관함** · 인사이트 띠 · 노래책 선곡표 41장 · 보관함/영수증 패널 · 모바일 미니 리모컨 |
| `discovery/index.html` | 90편 전수 감사 + v3 발견 3종(서비스별 실용 정보 비교 · 장르 쏠림 · AI 상위 20명 × 평균 음역 교차표) · 정규식 표 · 원문 발췌 90장 |
| `weekly/index.html` | **주간 갱신 이력** — W52→W53 변동 · 갱신 로그 · 파이프라인 · 다음 갱신 시각 |
| `c/content-music-{ballad,trot,kpop}/` | TOP 50 순위표 · 히트맵 · 격차 스포트라이트 · 8주 추이 |
| `q/{slug}/` (15개) | 질문별 6개 AI 답변 발췌 카드 · 태그 · 상위 언급 엔티티 |
| `e/{slug}/` (41명) | 가수별 순위·점수·등락 · 서비스별 언급 · 참고 대표곡 & 인라인 키 계산기 |
| `data/banki.json` | 공개용 가공 데이터 (API 키 없음 · `cross`·`concentration`·`weekly` 포함) |
| `og/{key}.png` (62개) | 페이지별 공유 그림 |
| `sitemap.xml` `robots.txt` `404.html` `.nojekyll` | SEO·운영 |

---

## 10. 디자인 시스템 — 코인노래방 부스 & 노래책 (탈 AI 슬롭)

| 토큰 | 값 | 용도 |
|---|---|---|
| `--bg` | `#181614` | 따뜻한 차콜 부스 배경 |
| `--surface` / `--surface-2` | `#221F1C` / `#2A2622` | 패널 표면 |
| `--paper` / `--ink` | `#F6EFE2` / `#1C1814` | 영수증·보관함 종이 |
| `--amber` | `#FFB800` | LED 포인트 · 리모컨 키 · 순위 |
| `--crimson` | `#E03E2D` | REC 점 · 초고음/올림 주의 |
| `--green` | `#2D9A6B` | 원키 OK · 리모컨 설정 OK |
| `--muted` | `#B8AFA4` | 보조 텍스트(고대비) |

- **첫 화면 = 부스 콘솔**: 금속 테두리 `.booth` · 스트라이프 헤더 · 검은 LED 리모컨 스크린(`KEY −2`) · 원형 −/+ 버튼 · 9단 스톱 스위치 · 티켓형 3곡 세트.
- **선곡표 = 노래방 노래책 ledger**: 둥근 카드 격자·그라데이션 제거, 왼쪽 판정 색 띠, 큰 순위 숫자, 1px 구분선, 노래책 상·하단 amber 룰.
- 이모지 아이콘 0 — 인라인 SVG만 사용. 타이포 `Noto Sans KR`(400~900) + `JetBrains Mono`.
- **모바일 완성도 (390×844 실측)**: 가로 스크롤 `0px`, 모든 버튼·링크·스톱 ≥44px, 하단 고정 **미니 리모컨 바**(내 음역 · − KEY + · 보관함), 표는 카드로 변환, 보관함 패널 잘림 0. `prefers-reduced-motion` 대응.

---

## 11. 데이터 한계 · 면책

- **참고 최고음은 일반 악보·노래방 참고치**(원키 기준)입니다. 실제 편곡·옥타브·가성 사용·개인 성대에 따라 달라지며 키 판정은 「참고 최고음 − 내 최고 편안 음」 반음 차이를 이용한 **참고 안내**입니다.
- **TJ/금영 곡 번호는 제공하지 않습니다.** 공식 검색 링크와 복사 버튼만 제공합니다.
- 가수 순위·점수·언급·매트릭스 수치는 **GenRank.com 실측치**(2026-12-27 주 · 방법론 v7.3)이며 GenRank.com의 공식 입장이 아닙니다.
- 90편 감사는 질문당·서비스당 최신 1회 응답 원문에 대한 정규식 태그 집계이며, 오탐 후보는 규칙에서 제외해 `/discovery/` 에 명시했습니다.
- 4주 언급 매트릭스는 카테고리 상위 25명에 대해서만 제공됩니다.
- W53 에서 TOP 50 이 바뀌어 매핑곡 45→41곡(AKMU·임창정·윤하·박재정 제외). `data/song_refs.json` slug 는 `raw/rank_*.json` TOP 50 실재 slug 만 사용(빌드 검증).
- 측정 주 표기 `W53` 은 일요일 시작 주차 기준(`2026-12-27` → 2026년 53주차).

---

## 12. 검증 결과 (2026-12-28 v3 빌드)

```
반키 낮춰 빌드 완료: HTML 63개 페이지 · BASE='/banki-nachwo'
  아티스트(대표곡 매핑) 41명 · 질문(응답) 15개 · 감사 응답 90편
  - 고음·옥타브·가창력·음역 언급: 38/90 (42.2%)
  - 노래방 언급: 6/90 (6.7%)
  - 난이도 언급: 2/90 (2.2%)
  - 키 조절·반키·전조 안내: 0/90 (0.0%)
  - TJ/금영 곡 번호 본문 기재: 0/90 (0.0%)
  - BPM·박자 수치 안내: 0/90 (0.0%)

HTML 페이지: 63 (sitemap URL 62)
메타 검사: 고유 title 63 · 고유 description 63 · og:image·canonical 완비 63/63
첫 화면 카드: 41장 · 측정 주 배지 41/41 · GenRank 원문 링크 41/41
페이지별 고유 og:image: 62/62 · JSON-LD: 전 페이지 검사
내부 링크 검사: 1601건 통과 · 깨진 링크 0건
오류: 0 · 경고: 0
검증 통과 ✔
```

- 페이지 구성: index 1 + discovery 1 + weekly 1 + 카테고리 3 + 질문 15 + 가수 41 + 404 1 = **63 HTML**.
- `app.js` esprima 파싱 OK · html5lib 파싱 오류 0페이지 · `scripts/update_weekly.sh` 캐시 경로 실행 성공.

---

## 13. 출처 · 라이선스

- 데이터 출처: **[GenRank.com](https://www.genrank.com/ko-kr)** — GenRank API v2, 2026-12-27 주 (W53) · 방법론 v7.3.
- 참고 최고음: 일반 악보·노래방 참고치 및 나무위키 「고음/노래 목록/한국」 공개 정리를 교차 확인한 보수적 참고치.
- 폰트: Noto Sans KR, JetBrains Mono (SIL Open Font License) — Google Fonts.
- 코드: 빌드 스크립트·프론트엔드(표준 라이브러리 + 바닐라 JS)로 작성.
