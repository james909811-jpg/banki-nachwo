# 반키 낮춰 — 코노·회식 마이크 음역대 판정기 × GenRank 한국 음악 순위

> **한 줄 소개** — 회식 2차 코인노래방에서 리모컨을 잡기 전, 한 소절 흥얼거리면 내 최고 편안 음을 찾아 **몇 키를 내려야 하는지** GenRank.com 실측 한국 음악 순위 위에서 바로 알려 주는 무료 정적 웹앱.

- **배포 주소**: https://james909811-jpg.github.io/banki-nachwo/
- **소스 저장소**: https://github.com/james909811-jpg/banki-nachwo (`main` 소스 · `gh-pages` 배포)
- **데이터 출처**: **출처: GenRank.com** — GenRank API v2 실측치, 2026-12-20 주 (W52) · 방법론 v7.2
- **공모전**: GenRank 2027 개발 트랙 출품작 (`0097 반키 낮춰`)
- 로그인 0 · 서버 0 · 음성 서버 전송 0 (Web Audio API 100% 브라우저 로컬 피치 검출)
- 정적 사이트 66페이지 (SSG) · GitHub Pages 서브경로 `/banki-nachwo/`

![반키 낮춰 공유 썸네일](assets/og.png)

---

## 1. 서비스 소개

| 단계 | 동작 |
|---|---|
| 1. 내 음역 찾기 | **[한 소절 흥얼거리기]** — 마이크로 흥얼거리면 실시간 Hz → 음표(예: F#4, 370Hz) → LED 미터 표시. 다시 누르면 안정 구간의 중앙값으로 내 최고 편안 음 확정 |
| 1′. 마이크 없이 1초 | 프리셋 `저음 남(~D4)` `평균 남(~F#4)` `고음 남(~B4)` `저음 여(~A4)` `평균 여(~D5)` `고음 여(~F#5)` + 슬라이더(A3~C6). 마이크 권한 거부·미지원 브라우저에서도 **프리셋·슬라이더로 바로 판정 가능** |
| 2. 자동 키 판정 | `참고 최고음 − 내 최고 편안 음` 반음 차이로 실시간 LED 배지: `원키 딱 맞음!` / `-2키 내리세요` / `-4키(또는 옥타브 ↓)` / `초고음 주의` |
| 2′. 개인화 한 줄 요약 | 판정기 아래에 실시간 배지 — `내 음역 F#4 기준 · 원키 딱 맞음 8곡 · 2키 내림 이내 16곡 · TOP 1 가수 성시경 「너의 모든 순간」`. 음역을 바꾸면 즉시 다시 계산 |
| 3. 노래방 선곡표 | 다크 노래방 선곡표 가로 레일 45장: 순위 · 가수/곡 · **추천 키 LED 배지** · **측정 주 `2026-12-20 주 (W52)`** · **`GenRank 원문 ↗`** · TJ/금영 검색 · 예약 담기. 장르 탭(`전체`/`발라드·R&B`/`트로트`/`K-Pop`) · 판정 필터 · 검색 · 정렬 |
| 4. 예약 영수증 | **[예약 담기]** → 하단 플로팅 영수증(`localStorage`)에서 순서 변경·삭제·전체 텍스트 복사·Web Share API 공유. 고른 음역·영수증은 브라우저에 자동 저장돼 **다음 회식 때 다시 열어도 그대로 유지** |
| 5. 90편 전수 감사 | 첫 화면(키 판정기 바로 아래) **실측 발견 패널** + `/discovery/` 상세 리포트 — 15개 질문 × 6개 AI 서비스 = 90편 실제 답변을 빌드 스크립트가 정규식으로 재집계 |

각 곡 카드에는 GenRank 실측 **순위 · 점수 · 전주 대비 등락 · 측정 주**와 대표 애창곡 1곡 + **참고 최고음**(일반 악보 참고치)이 표시됩니다.
**TJ/금영 곡 번호는 절대 지어내지 않습니다.** 대신 `[TJ 검색]`(공식 반주곡 검색에 검색어가 채워진 링크) · `[금영 검색]`(키싱 공식 검색) · `[가수·곡명·추천키 복사]` 버튼을 제공합니다.

### 첫 화면 실측 발견 패널 (`/` — 키 판정기 바로 아래, 곡 목록 위)

1. **6개 지표 실측** — `고음·가창력 40/90 (44.4%)` vs `키 조절·반키 0/90 (0.0%)` · `TJ/금영 곡 번호 0/90 (0.0%)` · `BPM·박자 0/90 (0.0%)`. 측정 주 `2026-12-20 주 (W52)` 표기, 각 숫자 카드에 `집계 기준`(/discovery/) · `원문 ↗`(GenRank 카테고리) 출처 링크.
2. **AI 6개 서비스 추천 편차 (발라드 4주 언급 매트릭스 실측, 격차 상위 3명)** — `성시경` Naver AI Briefing **12/20(60%)** vs GPT-6 Luna **3/20(15%)** (격차 **45%p**) · `박효신` Naver AI Briefing **8/20(40%)** vs GPT-6 Luna **0/20(0%)** (**40%p**) · `이선희` Claude Haiku 5.5 **8/20(40%)** vs Gemini 3.5 Flash-Lite **0/20(0%)** (**40%p**). 각 가수 GenRank 원문(`/ko-kr/e/{slug}`) 링크 포함.
3. **실제 AI 답변 원문 발췌 2개** — GPT-6 Luna(「역대 최고의 발라드 가수 누구야?」) · Gemini 3.5 Flash-Lite(「요즘 인기 있는 발라드 가수 추천해 줘」)의 원문에서 고음·가창력이 나온 문장을 그대로 인용. 두 답변 모두 키 조절·반키·곡 번호·BPM 언급 없음(90편 전체 0건).
4. **GenRank 질문 15개 원문 링크** — 질문별 감사 페이지(`/q/{slug}/`)와 GenRank 질문 원문(`/ko-kr/q/{slug}`) 링크를 접기 패널로 함께 노출.

---

## 2. 사용한 GenRank.com API v2 경로

Base URL `https://www.genrank.com/api/v2` · 모든 요청 `Authorization: Bearer $GENRANK_API_KEY` · `language=ko`
수집 스크립트: `scripts/fetch_genrank.py` (표준 라이브러리만 · 10 req/min 페이싱 · 응답을 `raw/` 에 JSON 으로 저장)

| # | 엔드포인트 (정확한 경로) | 저장 파일 | 어디에 쓰이나 |
|---|---|---|---|
| 1 | `GET /api/v2/categories?language=ko&limit=1000` | `raw/categories_music.json` | 카테고리 트리 · API 버전/방법론 버전(`api_version`, `methodology_version`) · 장르 키 확인 |
| 2 | `GET /api/v2/categories/{key}/rankings?language=ko&limit=50` | `raw/rank_content-music-{ballad,trot,kpop}.json` | 첫 화면 선곡표 45곡의 순위·점수·전주 대비 등락, 장르 TOP 50 차트, 가수 페이지 순위 카드, 측정 주(`week_start`) |
| 3 | `GET /api/v2/categories/{key}/questions?language=ko&limit=200` | `raw/q_content-music-{ballad,trot,kpop}.json` | 질문 15개 목록·질문 URL, 첫 화면 질문 원문 링크, 질문별 감사 페이지 |
| 4 | `GET /api/v2/categories/{key}/matrix?language=ko&limit=25` | `raw/mat_{ballad,trot,kpop}.json` | 첫 화면 **서비스별 추천 편차 패널**(성시경 45%p · 박효신 40%p · 이선희 40%p), 장르 히트맵, 가수 페이지 서비스별 4주 언급 막대 |
| 5 | `GET /api/v2/categories/{key}/history?language=ko&weeks=8&top=14` | `raw/hist_{ballad,trot,kpop}.json` | 장르·가수 페이지 8주 순위 추이 스파크라인 |
| 6 | `GET /api/v2/questions/{slug}/results?language=ko` | `raw/res_{slug}.json` (15개) | 90편 AI 답변 전수 감사(`/discovery/`·첫 화면 발견 패널), 질문별 6개 서비스 답변 발췌·태그, 원문 인용 |

- 대상 카테고리: `content-music-ballad`(발라드 및 R&B, 전체 172명) · `content-music-trot`(트로트, 114명) · `content-music-kpop`(K-Pop, 199명)
- 응답 주차: `2026-12-20` (W52, 이전 `2026-12-13`) · 방법론 `v7.2` · 응답 측정일 `2026-12-19`
- 공개 원문 페이지(사이트가 거는 직접 링크의 실제 URL 형식):
  - 카테고리 `https://www.genrank.com/ko-kr/c/{category_key}` — 예: `/ko-kr/c/content-music-ballad`
  - 엔티티 `https://www.genrank.com/ko-kr/e/{slug}` — 예: `/ko-kr/e/%EC%84%B1%EC%8B%9C%EA%B2%BD` (성시경)
  - 질문 `https://www.genrank.com/ko-kr/q/{slug}` — 예: `/ko-kr/q/music-ballad-best-general`
- API 문서: https://www.genrank.com/api/v2/docs.md

---

## 3. 데이터 발견 요약 (90편 실측치)

`raw/res_*.json` 15개 파일 × 6개 AI 서비스 = **90편의 실제 답변 원문**을 `scripts/build_site.py`가 빌드할 때마다 정규식으로 직접 재집계합니다. (하드코딩 아님 · 표본: 2026-12-19 측정, 2026-12-20 주차 W52)

| 지표 | 언급 편수 | 비율 | 정규식 (대소문자 무시) |
|---|---:|---:|---|
| 고음·옥타브·가창력·음역 | **40 / 90** | 44.4% | `고음\|옥타브\|가창력\|음역` |
| 노래방 | **9 / 90** | 10.0% | `노래방` |
| 난이도 | **2 / 90** | 2.2% | `난이도\|부르기\s*(?:어려\|힘든)\|힘든\s*곡\|어려운\s*곡\|벅차` |
| **키 조절·반키·전조 안내** | **0 / 90** | **0.0%** | `키\s*(?:조절\|변경\|낮\|올\|내)\|반\s*키\|반키\|전조\|조옮김\|키를\s*(?:낮\|올\|내)` |
| **TJ/금영 곡 번호 본문 기재** | **0 / 90** | **0.0%** | `(?:TJ\|티제이\|금영\|KY)\s*(?:미디어\|노래방\|번호\|곡\s*번호)?\s*[:：]?\s*\d{2,6}\|곡\s*번호\s*[:：]?\s*\d+` |
| **BPM·박자 수치 안내** | **0 / 90** | **0.0%** | `\d+\s*(?:BPM\|bpm)\|BPM\s*[:：]?\s*\d+\|박자\s*[:：]?\s*\d+\|\d\s*/\s*\d\s*박자` |

- 6개 지표 중 하나라도 걸린 답변은 **42/90 (46.7%)**, 그마저도 대부분이 "고음·가창력"입니다. (난이도 2편은 모두 콘서트 예매·티켓팅 난이도 문맥 → 가창 난이도 언급은 0편)
- 서비스별 고음·가창력 언급 편차: Gemini 3.5 Flash-Lite **11/15** · Google AI Overviews 7 · Naver AI Tab 7 · Naver AI Briefing 7 · Claude Haiku 5.5 5 · GPT-6 Luna **3/15**. 반면 **키 조절·곡 번호·BPM은 6개 서비스 모두 0/15**.
- 서비스별 추천 편차(발라드 4주 언급 매트릭스, 20회 시도 기준): 성시경 Naver AI Briefing 12/20(60%) vs GPT-6 Luna 3/20(15%) **45%p**, 박효신 Naver AI Briefing 8/20(40%) vs GPT-6 Luna 0/20(0%) **40%p**, 이선희 Claude Haiku 5.5 8/20(40%) vs Gemini 3.5 Flash-Lite 0/20(0%) **40%p**.
- 예외 처리: '무반주'·'밴드 반주'는 노래방에서 제외, 곡명 '네 박자'는 BPM 수치에서 제외, '금영 노래방'이라는 단어 1편은 있으나 곡 번호는 없음(0/90).
- 상세 방법론·정규식 표·원문 발췌 90장은 `/discovery/` 페이지에 공개합니다.

---

## 4. 로컬 실행 및 검증 명령

```bash
# 1) 빌드 (기본: BASE_PATH=/banki-nachwo)
python3 scripts/build_site.py            # → dist/ (66 HTML · 약 0.1초)

# 2) 로컬 테스트 (루트 경로)
BANKI_BASE_PATH="" python3 scripts/build_site.py
python3 -m http.server -d dist 8080      # → http://localhost:8080/

# 3) 산출물 검증
#    고유 title/description/og:image·canonical 66/66 · 깨진 링크 0 · 비밀값 0 ·
#    TJ/금영 가짜 번호 0 · 90편 수치 재계산 일치 · 카드별 GenRank 원문 링크·측정 주 배지 45/45
python3 scripts/verify_site.py

# 4) JS 문법 검사
python3 -c "import esprima;esprima.parseScript(open('assets/app.js',encoding='utf-8').read());print('OK')"
#   또는 node --check assets/app.js

# 5) 공유 썸네일 재생성 (PIL 필요, 로컬 1회)
python3 scripts/make_og.py               # → assets/og.png

# 6) 주간 데이터 갱신 (키는 환경변수로만)
GENRANK_API_KEY="grk_..." bash scripts/update_weekly.sh
```

### 환경변수 / BASE_PATH

| 변수 | 기본값 | 설명 |
|---|---|---|
| `BANKI_BASE_PATH` | `/banki-nachwo` | GitHub Pages 서브경로. `""`(빈 값) 또는 `/` 로 빌드하면 로컬 `http.server` 에서 그대로 동작. 모든 내부 링크·canonical·sitemap 에 반영 |
| `BANKI_SITE_ORIGIN` | `https://james909811-jpg.github.io` | canonical·og:image·sitemap 의 절대 URL 오리진 |
| `BANKI_RAW_DIR` | `site/raw` (없으면 `../raw`) | 실측 캐시 위치 |
| `BANKI_DIST_DIR` | `site/dist` | 출력 폴더 |
| `GENRANK_API_KEY` | — | `fetch_genrank.py` 전용. 코드·저장소·브라우저에 절대 넣지 않음 (환경변수로만) |
| `GENRANK_SPACING` | `6.1` | API 요청 최소 간격(초). 10 req/min 제한 준수 |

---

## 5. 주간 자동 갱신 — `scripts/update_weekly.sh`

GenRank 주간 측정(일요일 갱신)에 맞춰 `fetch_genrank.py → build_site.py → verify_site.py` 를 한 번에 실행하는 **실행 가능한 스크립트**입니다. 측정 주 배지(`W52`)와 발견 패널 수치도 새 `raw/` 에서 자동 재계산됩니다.

```bash
# 직접 실행
GENRANK_API_KEY="grk_..." bash scripts/update_weekly.sh

# cron 예시 — 매주 일요일 15:00 KST (06:00 UTC)
0 6 * * 0  cd /path/to/banki-nachwo && GENRANK_API_KEY="$(cat ~/.config/genrank_api_key)" bash scripts/update_weekly.sh >> ~/banki-weekly.log 2>&1
```

- `GENRANK_API_KEY` 가 없으면 기존 `raw/` 캐시로 재빌드·검증만 하고 exit 0.
- `fetch_genrank.py` 가 실패하면 기존 `raw/` 캐시를 그대로 두고 재빌드·검증을 계속합니다.

### GitHub Actions `week.yml` 예시

저장소의 `.github/workflows/` 에는 워크플로 파일을 포함하지 않았습니다(GitHub App `workflows` 권한 제약). 대신 **`scripts/week.yml.example`** 에 그대로 복사해 쓰는 `week.yml` 예시가 있습니다.

```yaml
# .github/workflows/week.yml  ← scripts/week.yml.example 복사
name: weekly-genrank-refresh
on:
  schedule:
    - cron: "0 6 * * 0"   # 매주 일요일 15:00 KST
  workflow_dispatch:
permissions:
  contents: write
jobs:
  refresh:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.x" }
      - name: GenRank API v2 → raw/ → dist/ → 검증
        env:
          GENRANK_API_KEY: ${{ secrets.GENRANK_API_KEY }}
          GENRANK_SPACING: "6.1"
        run: bash scripts/update_weekly.sh
      - name: 변경 시 커밋 · 푸시
        run: |
          git config user.name "github-actions[bot]"
          git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
          git add raw dist
          git diff --cached --quiet || git commit -m "chore: weekly GenRank data refresh"
          git push
```

배포는 `gh-pages` 브랜치 루트의 정적 파일을 GitHub Pages(legacy)가 그대로 서빙합니다. 로컬에서 갱신 후 배포하려면 `git subtree split --prefix=dist -b gh-pages && git push --force origin gh-pages`.

---

## 6. 에러 · 폴백 처리 안내

### 클라이언트 (`assets/app.js`)

| 상황 | 사용자에게 보이는 안내 | 처리 |
|---|---|---|
| `data/banki.json` 응답이 **1.5초 초과** | 배너: **`데이터 응답이 느립니다… 잠시만 기다려 주세요`** | 정적 HTML 본문은 그대로 표시, 응답 오면 배너 자동 닫힘 |
| `fetch` 실패 · 오프라인 · 비정상 JSON · 9초 타임아웃 | 배너: **`저장된 정적 화면으로 표시 중입니다. 최신 데이터를 다시 불러오려면 새로고침 또는 [다시 시도]를 눌러 주세요.`** + **[다시 시도]** 버튼 | `[다시 시도]` → `loadData()` 재시도. 정적 HTML(45곡·판정·영수증)은 항상 동작 |
| 검색·필터(장르/판정/검색어) 결과 **0건** | **`조건에 맞는 곡이 없습니다.`** + **[필터 초기화]** 버튼 | 초기화 → 장르 `전체`, 판정 `전체`, 검색어 지움, 정렬 유지 |
| 마이크 권한 거부(`NotAllowedError`) | "마이크 권한이 거부됐어요. 주소창의 자물쇠(사이트 설정)에서 마이크를 [허용]으로 바꾸거나, 프리셋·슬라이더로 바로 판정 가능합니다." | 프리셋·슬라이더 폴백 유지 |
| 마이크 없음(`NotFoundError`) | "마이크를 찾을 수 없어요. 이어폰 마이크를 꽂거나, 프리셋·슬라이더로 바로 판정 가능합니다." | 폴백 유지 |
| 다른 앱이 사용 중(`NotReadableError`) | "다른 앱이나 탭이 마이크를 쓰고 있어요. 그 앱을 닫고 다시 시도하거나, 프리셋·슬라이더로 바로 판정 가능합니다." | 폴백 유지 |
| HTTPS 아님 | "마이크는 HTTPS(또는 localhost)에서만 켤 수 있어요. 프리셋·슬라이더로 바로 판정 가능합니다." | 폴백 유지 |
| 브라우저 미지원(`getUserMedia` 없음) | "이 브라우저에서는 마이크 입력을 쓸 수 없어요. 프리셋·슬라이더로 바로 판정 가능합니다." | 폴백 유지 |
| 소리가 너무 작음(샘플 < 12) | "소리를 잘 못 들었어요. 마이크에 조금 더 가까이 대고 다시 시도하거나…" | 기존 설정 유지 |
| JavaScript 꺼짐 | `<noscript>` 안내 | 정적 HTML의 기본 F#4 판정·순위는 표시 |
| 없는 페이지 | `404.html` — "그 곡은 예약 목록에 없네요" + 홈/장르 링크 | `noindex` |

### 수집 스크립트 (`scripts/fetch_genrank.py`)

| 상황 | 처리 |
|---|---|
| GenRank API 실패(401/403/429/5xx/네트워크/JSON 오류) | `ERROR[코드]` 출력 후 exit 1 · **기존 `raw/` 캐시 유지** · 429/5xx 는 3회 백오프 재시도 · 사이트는 캐시로 계속 빌드 |
| `GENRANK_API_KEY` 없음 | `ERROR: 환경변수 GENRANK_API_KEY 가 없습니다.` (exit 2) · `update_weekly.sh` 는 캐시로 재빌드 |
| `song_refs.json` 에 없는 slug | 빌드 오류로 중단 (`song_refs slug '...' 가 rank_*.json top 50에 없습니다.`) |
| 키 미등록 가수 | "키 판정 미등록 · GenRank 순위 표시" — 순위·점수·GenRank 링크만 표시 |

---

## 7. API 키 보안 원칙

- `GENRANK_API_KEY` 는 **환경변수로만** 읽습니다 (`scripts/fetch_genrank.py`). 코드·`raw/`·`data/`·`dist/`·README 어디에도 키를 적지 않습니다.
- `.gitignore` 에 `.env*`, `*.secret*`, `raw/*.secret*` 등을 등록해 두었습니다.
- `scripts/verify_site.py` 가 매 빌드마다 배포 산출물 전체(`.html/.json/.js/.css/.xml/.txt`)에서 `grk_…`, `GENRANK_API_KEY`, `Bearer …` 패턴을 검사해 **비밀값 0건**을 강제합니다.
- 브라우저로 내려가는 공개 데이터 `dist/data/banki.json` 에는 순위·점수·언급 수치·발췌만 담기고 API 키·요청 헤더·원본 응답 메타의 비밀값은 포함되지 않습니다.
- 마이크 음성은 어떤 서버로도 전송되지 않습니다(Web Audio API 로컬 처리). 입력한 음역·영수증은 브라우저 `localStorage` 에만 저장됩니다.

---

## 8. 폴더 구조 · 생성 페이지

```
banki-nachwo/                    (site/ → 저장소 루트)
├─ scripts/
│  ├─ build_site.py              # SSG 빌더 (표준 라이브러리만 · 0.1초) → dist/
│  ├─ fetch_genrank.py           # GenRank API v2 → raw/ 갱신 (10 req/min · GENRANK_API_KEY)
│  ├─ update_weekly.sh           # 주간 자동 갱신: fetch → build → verify (cron/GitHub Actions 용)
│  ├─ week.yml.example           # GitHub Actions week.yml 예시 (복사해서 .github/workflows/ 에)
│  ├─ verify_site.py             # 산출물 검증 (고유 메타·깨진 링크·비밀값·수치 재계산·카드 링크)
│  └─ make_og.py                 # 1200×630 og.png 생성 (PIL, 로컬 전용)
├─ data/song_refs.json           # 대표 애창곡 45명 · 참고 최고음(노트/MIDI) 매핑
├─ raw/                          # GenRank API v2 실측 캐시 JSON 27개 (비밀값 없음)
├─ assets/                       # style.css · app.js · og.png (빌드 원본)
├─ dist/                         # 빌드 산출물 (배포 대상)
└─ README.md
```

| 경로 | 내용 |
|---|---|
| `index.html` | 히어로 마이크 피치 검출기 · 프리셋/슬라이더 · 개인화 한 줄 요약 · **실측 발견 패널** · 선곡표 레일 45장(측정 주·GenRank 원문·TJ/금영·담기) · 예약 영수증 |
| `discovery/index.html` | 90편 AI 답변 전수 감사 리포트: 15질문×6서비스 태그 표 · 서비스별 편차 · 원문 발췌 90장(≤220자) · 방법론/한계 |
| `c/content-music-ballad/` `c/content-music-trot/` `c/content-music-kpop/` | TOP 50 순위표(+행별 `W52` 측정 주) · 전주 대비 등락 · 서비스별 4주 언급 히트맵(상위 25×6) · 격차 스포트라이트 · 8주 순위 추이 · `genrank.com/ko-kr/c/{key}` 링크 |
| `q/{slug}/` (15개) | 질문별 6개 AI 답변 발췌 카드 · 고음/키조절/노래방 태그 · 상위 언급 엔티티 · 측정 주 배지 · `genrank.com/ko-kr/q/{slug}` 링크 |
| `e/{slug}/` (45명) | 가수별 GenRank 순위·점수·등락 · 서비스별 4주 언급 막대 · 참고 대표곡 & 음역 가이드 · 인라인 키 계산기 · 측정 주 배지 · `genrank.com/ko-kr/e/{slug}` 링크 |
| `data/banki.json` | 공개용 가공 데이터 (API 키 없음) |
| `assets/style.css` `assets/app.js` `og.png` | 정적 자산 |
| `sitemap.xml` `robots.txt` `404.html` `.nojekyll` | SEO·운영 |

모든 66개 페이지: **고유 `<title>` · 고유 `<meta name="description">` · `<link rel="canonical">` · `og:title/description/image`** · 하단 고정 출처 **`출처: GenRank.com (2026년 12월 20일 주 · 방법론 v7.2)`** + 페이지별 GenRank 직접 링크.

---

## 9. 디자인 시스템 — 탈(脫) AI 슬롭, 노래방 리모컨 & 영수증

| 토큰 | 값 | 용도 |
|---|---|---|
| `--bg` | `#181614` | 따뜻한 차콜 부스 배경 |
| `--surface` | `#221F1C` | 패널·선곡표 레일 표면 |
| `--paper` / `--ink` | `#F6EFE2` / `#1C1814` | 영수증 종이 · 감사 지표 카드 |
| `--amber` | `#FFB800` | LED 포인트 · 선택 · 순위 배지 · 측정 주 |
| `--crimson` | `#E03E2D` | REC 점 · 초고음 주의 |
| `--green` | `#2D9A6B` | 원키 OK · 안전 |
| `--muted` | `#B8AFA4` | 보조 텍스트 (AA 이상 고대비) |

- **곡 목록은 카드 격자가 아닌 가로형 노래방 선곡표 레일**: `#순위 LED · Δ등락 · 가수 「곡」 · 참고 최고음` | `추천 키 LED 배지` | `측정 주 (W52) · GenRank 원문 ↗` + TJ/금영/복사/예약 담기.
- 이모지 아이콘 남발 0 — 인라인 SVG(마이크·영수증·복사·공유·화살표·외부 링크).
- 타이포: `Noto Sans KR`(900/700/500/400) + `JetBrains Mono`(500/700/800), 숫자/키/점수 `tabular-nums`.
- 모바일(`≤640px`): 2열 축소 레일(순위·곡명 → 판정 배지 → 출처·버튼), 12px 여백, 모든 버튼·링크 터치 타깃 **≥44px**, 검색창·정렬은 가로 100%. 320 / 390 / 430 / 768 / 1280px 페이지 가로 스크롤 0, `prefers-reduced-motion` 대응.

---

## 10. 데이터 한계 · 면책

- **참고 최고음은 일반 악보·노래방 참고치**(원키 기준)입니다. 실제 편곡·옥타브·가성 사용·개인 성대에 따라 달라지므로 키 판정은 "참고 최고음 − 내 최고 편안 음"의 반음 차이를 이용한 **참고 안내**입니다.
- **TJ/금영 곡 번호는 제공하지 않습니다.** 공식 검색 링크(TJ 반주곡 검색 · 키싱)와 복사 버튼만 제공합니다.
- 가수 순위·점수·가중치·4주 언급 수치는 **GenRank.com 실측치**(2026-12-20 주 · 방법론 v7.2)이며, GenRank.com의 공식 입장이나 보증이 아닙니다.
- 90편 감사는 질문당·서비스당 최신 1회 응답 원문에 대한 정규식 태그 집계입니다. 정규식은 문맥을 완전히 이해하지 못하며, 오탐 후보는 규칙에서 제외해 `/discovery/` 에 명시했습니다.
- 4주 언급 매트릭스는 GenRank API가 카테고리 상위 25명에 대해서만 제공하므로, 26위 이하 가수의 서비스별 막대는 비어 있습니다.
- `data/song_refs.json` 의 모든 `slug` 는 `raw/rank_*.json` top 50 에 실재하는 slug 만 사용합니다(빌드 시 검증). 대표곡 매핑 45명(발라드 27 · 트로트 14 · K-Pop 8, 중복 포함).
- 측정 주 표기 `W52` 는 일요일 시작 주차(1월 1일이 속한 주 = 1주차) 기준입니다 — `2026-12-20` → 2026년 52번째 주.

---

## 11. 검증 결과 (2026-12-25 빌드)

```
반키 낮춰 빌드 완료: HTML 66개 페이지 · BASE='/banki-nachwo' · 0.07s
  아티스트(대표곡 매핑) 45명 · 질문(응답) 15개 · 감사 응답 90편
  - 고음·옥타브·가창력·음역 언급: 40/90 (44.4%)
  - 노래방 언급: 9/90 (10.0%)
  - 난이도 언급: 2/90 (2.2%)
  - 키 조절·반키·전조 안내: 0/90 (0.0%)
  - TJ/금영 곡 번호 본문 기재: 0/90 (0.0%)
  - BPM·박자 수치 안내: 0/90 (0.0%)

HTML 페이지: 66 (sitemap URL 65)
메타 검사: 고유 title 66 · 고유 description 66 · og:image·canonical 완비 66/66
첫 화면 카드: 45장 · 측정 주 배지 45/45 · GenRank 원문 링크 45/45
내부 링크 검사: 1655건 통과 · 깨진 링크 0건
오류: 0 · 경고: 0
검증 통과 ✔
```

- 페이지 구성: index 1 + discovery 1 + 카테고리 3 + 질문 15 + 가수 45 + 404 1 = **66 HTML**.
- `app.js` esprima 파싱 OK · html5lib 파싱 오류 0페이지 · `scripts/update_weekly.sh` 캐시 경로 실행 성공.

---

## 12. 출처 · 라이선스

- 데이터 출처: **[GenRank.com](https://www.genrank.com/ko-kr)** — GenRank API v2, 2026-12-20 주 (W52) · 방법론 v7.2.
- 참고 최고음: 일반 악보·노래방 참고치 및 나무위키 「고음/노래 목록/한국」 공개 정리(2옥타브 라 이상 수록곡)를 교차 확인한 보수적 참고치.
- 폰트: Noto Sans KR, JetBrains Mono (SIL Open Font License) — Google Fonts.
- 코드: 이 저장소의 빌드 스크립트·프론트엔드(표준 라이브러리 + 바닐라 JS)로 새로 작성.
