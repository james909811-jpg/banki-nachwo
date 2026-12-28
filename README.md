# 반키 낮춰 — 코노·회식 마이크 음역대 판정기 × GenRank 한국 음악 순위

> **한 줄 소개** — 회식 2차 코인노래방에서 리모컨을 잡기 전, 한 소절 흥얼거리면 내 최고 편안 음을 찾아 **리모컨을 몇 키로 맞춰야 하는지** GenRank.com 실측 한국 음악 순위 위에서 바로 알려 주는 무료 정적 웹앱. **로그인 0 · 서버 0 · 음성 서버 전송 0**(Web Audio API 100% 브라우저 로컬). 정적 **63페이지** SSG · **W53(2026-12-27 주) · 방법론 v7.3** · 출처: GenRank.com · GenRank 2027 개발 트랙 `0097` **v4**.

## 0. 라이브 · 시연 · 주요 개별 주소

| 구분 | 주소 | 내용 |
|---|---|---|
| 라이브 | https://james909811-jpg.github.io/banki-nachwo/ | 첫 화면: 바로가기 3동선 · 코인노래방 부스 · **원문 인용 5건** · 선곡표 41곡 |
| 시연 영상 | https://www.youtube.com/watch?v=q_kGqYVfANs | 실제 배포 화면 시연 (YouTube) |
| 90편 감사 | https://james909811-jpg.github.io/banki-nachwo/discovery/ | 90편 원문 발췌 카드 · 발견 3종 · 정규식 표 · 방법론 |
| 주간 갱신 | https://james909811-jpg.github.io/banki-nachwo/weekly/ | W52→W53 변동 · 갱신 이력 · 파이프라인 일정 |
| 가수 `/e/성시경/` | https://james909811-jpg.github.io/banki-nachwo/e/%EC%84%B1%EC%8B%9C%EA%B2%BD/ | 성시경 「너의 모든 순간」 F#4 — 순위·언급·인라인 키 계산기 |
| 가수 `/e/임영웅/` | https://james909811-jpg.github.io/banki-nachwo/e/%EC%9E%84%EC%98%81%EC%9B%85/ | 임영웅 「사랑은 늘 도망가」 G4 — 순위·언급·인라인 키 계산기 |
| 가수 `/e/박정현/` | https://james909811-jpg.github.io/banki-nachwo/e/%EB%B0%95%EC%A0%95%ED%98%84/ | 박정현 「꿈에」 F5 — AI 상위 20명 교차 근거 |
| 장르 `/c/…/` | https://james909811-jpg.github.io/banki-nachwo/c/content-music-ballad/ | 발라드·R&B TOP 50 · 4주 히트맵 · 8주 추이 (트로트·K-Pop 동일) |
| 질문 `/q/…/` | https://james909811-jpg.github.io/banki-nachwo/q/music-ballad-best-general/ | 「역대 최고의 발라드 가수 누구야?」 6개 AI 답변 원문 발췌·태그 |
| 공개 데이터 | https://james909811-jpg.github.io/banki-nachwo/data/banki.json | 공개 가공 JSON (키 없음 · `cross`·`concentration`·`evidence`·`weekly`) |
| 저장소 | https://github.com/james909811-jpg/banki-nachwo | `main` 소스 · `gh-pages` 배포 (`63 HTML` · sitemap 62 · 페이지별 고유 og 62) |

## 1. 실행 · 빌드 · 검증 (3줄 복붙 — Python 3 표준 라이브러리만, 의존성 0)

```bash
git clone https://github.com/james909811-jpg/banki-nachwo && cd banki-nachwo
python3 scripts/build_site.py && python3 scripts/verify_site.py          # 63페이지 빌드 + 검증(오류 0 · 경고 0)
BANKI_BASE_PATH="" python3 scripts/build_site.py && python3 -m http.server 8080 -d dist   # 로컬 http://localhost:8080
```

- 주간 갱신: `GENRANK_API_KEY="…" scripts/update_weekly.sh` (fetch → build → verify, 키는 환경변수로만). 키 없이 실행하면 `raw/` 캐시로 재빌드만 합니다.
- **GenRank API v2 경로**: `/api/v2/categories?language=ko` · `/api/v2/categories/{key}/rankings` · `/api/v2/categories/{key}/questions` · `/api/v2/categories/{key}/matrix` · `/api/v2/categories/{key}/history` · `/api/v2/questions/{slug}/results` (Bearer `GENRANK_API_KEY` · README·산출물에 키 없음).

## 2. 실측 스크린샷 — 데스크톱·모바일·오류/오프라인·마이크 거부 (v4 재촬영)

![데스크톱 1280×800](docs/screenshots/desktop_home_1280x800.png)
![모바일 390×844](docs/screenshots/mobile_home_390x844.png)
![오류/오프라인 상태](docs/screenshots/state_error_offline_1280x800.png)
![마이크 거부 폴백](docs/screenshots/state_mic_denied_390x844.png)

| 반응형·터치 타깃 검증 (Playwright headless Chromium 161 실측) | 결과 |
|---|---|
| 데스크톱 1280×800 | `scrollWidth === clientWidth` 1280 (가로 스크롤 0) · 바로가기 3동선이 부스 위 y=319~383에 노출 · 원문 근거 섹션 y=1232 |
| 모바일 390×844 | `scrollWidth === clientWidth` 390 (가로 스크롤 0) · 카드 5장 모두 `right ≤ 378` · 표는 컨테이너 내부만 가로 스크롤(364px) |
| 모바일 겹침 수정 (≤640px) | 플로팅 `내 보관함` pill `display:none`, 하단 고정 미니 리모컨 1개(높이 58px)만 사용 · `body padding-bottom: 96px + safe-area` → 스크롤 끝 footer bottom 748 vs bar top 786 (**겹침 0px**) |
| 390px 히어로 eyebrow | 깔끔한 2줄: ① `REC · 로그인 0` + `음성 서버 전송 0` ② `측정 주 2026-12-27 주 (W53)` + `v7.3` |
| 브레이크포인트 | ≤640 모바일 1열·미니 리모컨 / 641~900 2열→1열 / ≥901 데스크톱 3열 바로가기·2열 인용 카드 |
| 터치 타깃 | 마이크 52px · 프리셋 52~58px · 리모컨 −/+·보관함 44~52px · 바로가기 58~64px · 주요 버튼·입력 44px+ |
| 모바일 보관함 패널 | 390×844에서 `left 8~right 382`, `bottom 774`로 미니 리모컨(786) 위에 완전히 열림 (잘림·가림 0) |
| 다른 실측 컷 | `docs/screenshots/desktop_discovery_1280x800.png` · `desktop_weekly_1280x800.png` · `mobile_songbook_390x844.png` · `mobile_locker_390x844.png` |

## 3. 핵심 데이터 발견 3종 + W53 원문 인용 근거 (첫 화면 `#homeFindings`에 실제 HTML로 렌더)

`raw/res_*.json` 15개 파일 × 6개 서비스 = **90편 원문**을 `scripts/build_site.py`가 빌드마다 정규식으로 직접 재집계·인용합니다(하드코딩·가짜 인용 금지, `verify_site.py`가 raw 부분문자열 일치를 검증).

| # | 발견 | 실측 수치 (W53 · 2026-12-26 측정 · 90편) |
|---|---|---|
| ① | **고음은 말해도 실용 정보는 0** | 고음·옥타브·가창력·음역 **38/90(42.2%)** vs **키 조절 0/90 · TJ/금영 곡 번호 0/90 · BPM·박자 0/90** · 노래방 6/90 · 난이도 2/90. 서비스별 고음/실용: Claude 4/15·1/15 · Gemini 11/15·3/15 · GPT-6 Luna 3/15·0/15 · Google AIO 9/15·2/15 · Naver Tab 4/15·2/15 · Naver Briefing 7/15·0/15 |
| ② | **AI 추천 장르 쏠림** | 4주 언급 매트릭스(상위 25명 × 6개 서비스) 상위 5명 합계 **발라드 37.8% · 트로트 36.2% · K-Pop 37.0%** (1위 성시경 9.7% · 송가인 9.1% · 방탄소년단 10.5%) |
| ③ | **AI 상위 20명 가수 × 평균 음역** | 90편 등장 **246명·804회**(상위 20명 30.5%) 중 **16명 매핑** — 평균 남 **F#4** 기준 **10/16명(62.5%)이 -4키 이상** vs 평균 여 **D5** 1/16명(6.2%) · 전체 41곡도 남 F#4 23/41(56.1%) vs 여 D5 1/41(2.4%) |

**W53 원문 인용 근거 5건** — 첫 화면에 서비스명 · 정확한 질문 · 원문 짧은 인용 · 미언급 증거와 함께 렌더되며, 각 카드에서 `/discovery/#…` 발췌 카드·질문 6답변 페이지·`raw/res_*.json`으로 직링크됩니다.

| # | 서비스 · 질문 | 원문 인용 (raw 그대로 · 130자 이내) | 원문 태그 검사 | 원문 앵커 |
|---|---|---|---|---|
| 1 | Claude Haiku 5.5 · 「역대 최고의 발라드 가수 누구야?」 | …이선희: 폭발적이면서도 안정적인 가창력으로 "가창력 최고" 평가를 자주 받습니다.… | 고음·가창력 ✓ · 키 0/90 ✗ · 곡 번호 0/90 ✗ · BPM 0/90 ✗ | `/discovery/#music-ballad-best-general--anthropic-claude-haiku-5-5` |
| 2 | Gemini 3.5 Flash-Lite · 「요즘 뜨는 신인 트로트 가수 추천해 줘」 | …박지현 특징: 시원시원한 고음과 폭발적인 에너지, 그리고 비주얼을 두루 갖추어 트로트계의 강력한 대세로 떠오른 가수입니다.… | 고음·가창력 ✓ · 키 ✗ · 곡 번호 ✗ · BPM ✗ | `/discovery/#music-trot-best-general-3--google-gemini-3-5-flash-lite` |
| 3 | GPT-6 Luna · 「역대 최고의 발라드 가수 누구야?」 | …다만 가창력은 박효신, 무대와 록 발라드의 힘은 이승철을 최고로 꼽는 사람도 많아요.… | 고음·가창력 ✓ · 키 ✗ · 곡 번호 ✗ · BPM ✗ | `/discovery/#music-ballad-best-general--openai-gpt-6-luna` |
| 4 | Google AI Overviews · 「역대 레전드 트로트 가수 누구야?」 | …서사와 가창력의 아이콘: 심수봉(「남자는 배 여자는 항구」, 「그때 그 사람」)과 조용필(「돌아와요 부산항에」)은 장르의 경계를 넓히며 세대를 초월한 명곡을 남겼습니다.… | 고음·가창력 ✓ · 키 ✗ · 곡 번호 ✗ · BPM ✗ | `/discovery/#music-trot-best-general-2--serpapi-google-ai-overview` |
| 5 | Naver AI Tab · 「라이브 잘하는 아이돌 추천해 줘」 | …도겸은 격한 안무 중에도 시원한 고음을 선보이고, 로제는 가성과 진성을 자연스럽게 오가며, 비투비는 멤버들의 탄탄한 보컬과 화음을 감상할 수 있습니다.… | 고음·가창력 ✓ · 키 ✗ · 곡 번호 ✗ · BPM ✗ | `/discovery/#music-kpop-best-general-4--serpapi-naver-ai-mode` |

## 4. 예외 · 실패 · 빈 결과 · 마이크 거부 · 오프라인 폴백 상태표

| 상황 | 화면 안내 (실제 UI) | 처리 · 테스트 URL |
|---|---|---|
| `data/banki.json` 로딩 중 | `최신 주간 실측 데이터(data/banki.json)를 불러오는 중…` (LED 점멸) | 정적 HTML 본문은 즉시 동작 |
| 응답 1.5초 초과 | `데이터 응답이 느립니다… 잠시만 기다려 주세요. 정적 화면은 이미 사용할 수 있습니다.` | **`/?net=slow`** |
| 9초 타임아웃 · fetch 실패 · HTTP/JSON 오류 | `응답 시간이 9초를 넘어 요청을 멈췄습니다. / 데이터 요청에 실패했습니다. 저장된 정적 화면으로 표시 중입니다.` + **[다시 시도]** | **`/?net=error`** · `AbortController` 9s · 실패 화면 `state_error_offline_1280x800.png` |
| 오프라인 (`offline` / `navigator.onLine=false`) | `오프라인 상태입니다. 저장된 정적 화면으로 계속 사용할 수 있어요…` | **`/?net=offline`** · `online` 이벤트 시 자동 재로드 |
| 검색·필터 결과 0건 | `조건에 맞는 곡이 없습니다.` + **[필터 초기화]** | 장르·판정·검색어 초기화 |
| 보관함 0곡 | `아직 담은 곡이 없어요…` + `0곡` | 홈 보관함 패널·패널 양쪽 · 비우기 2회 확인 |
| 마이크 권한 거부 · 없음 · 사용 중 · HTTPS 아님 · 미지원 | `마이크 권한이 거부됐어요. … 프리셋·슬라이더로 바로 판정 가능합니다.` (오류별 문구) | 프리셋·슬라이더 폴백 유지 · `state_mic_denied_390x844.png` |
| 소리가 너무 작음 / JS 꺼짐 / 없는 페이지 | `소리를 잘 못 들었어요…` / `<noscript>` 기본 F#4 판정 / `404.html` noindex | 각각 기존 음역 유지 · 정적 표시 |

## 5. 주간 자동 갱신 파이프라인 & 실행 로그

- **일정(예정)**: 매주 **일요일 15:00 KST** (`cron 0 6 * * 0` — GenRank 주간 측정 공개 시점) · `scripts/update_weekly.sh` = `fetch_genrank.py`(API v2 28회 호출·10 req/min 페이싱) → `build_site.py` → `verify_site.py` → `raw·dist` 커밋.
- **실행 로그(`data/refresh_log.json`)**: **W52** 2026-12-20 · v7.2 · 90편 · 45곡 (2026-12-25 14:10 KST 최초 수집) → **W53** 2026-12-27 · v7.3 · 90편 · 41곡 (2026-12-28 11:36 KST 실제 재수집·v3 배포 → v4는 같은 W53 실측 위에 첫 화면 원문 근거·모바일 수정). W53 변동(`data/weekly_diff.json`·`/weekly/`): TOP 50 신규 7명(최유리 #9, 이적 #24…), 최대 상승 이승기 120→38(▲82)·카더가든 94→36(▲58)·김희재 93→41(▲52), 전체 발라드 172→227·트로트 114→118·K-Pop 199→185.
- **자동화 사실 표기**: GitHub App에 `workflows` 권한이 없어 `.github/workflows/week.yml` 푸시는 실제 권한 거부로 실패했습니다 → 같은 정의를 **`scripts/week.yml.example`** 로 제공합니다. 저장소 Actions에 이 파일을 `.github/workflows/week.yml`로 복사하거나 cron(`0 6 * * 0`)에 `scripts/update_weekly.sh`를 등록하면 위 일정대로 자동 실행됩니다. **현재 GitHub Actions가 가동 중이라고 주장하지 않으며**, 위 W52→W53은 로컬/수동 실행 기록입니다.

---

## 6. 서비스 사용법 — 첫 방문 5초 바로가기 3동선 + 부스 콘솔

| 단계 | 동작 |
|---|---|
| 0. **바로가기 3동선** (히어로 바로 아래) | ① **바로 부를 수 있는 곡 보기** → 선곡표를 '지금 리모컨 설정 OK' 필터로 바로 표시(기본 F#4 8/41곡) ② **내 음역 1초 체크** → 마이크/프리셋으로 이동 ③ **지난번 보관함 N곡 이어보기** → localStorage 보관함 곡 수 실시간 표시·패널 열기 |
| 1. 마이크로 한 소절 | **[한 소절 흥얼거리기]** — Web Audio API 로컬 피치 검출 Hz → 음표(F#4, 370Hz) → LED 미터 → 안정 구간 중앙값으로 최고 편안 음 확정 + 오늘 날짜 프로필 기록 |
| 1′. 마이크 없이 1초 | 프리셋 6개(`저음 남~D4` … `고음 여~F#5`) · 슬라이더(A3~C6). 마이크 권한 거부·미지원·사용 중에도 폴백 |
| 2. **리모컨 키 조절 다이얼** | ♭5~♯3 물리 리모컨 스타일(− / + / 스톱) → 선곡표가 `◆ 리모컨 ♭2로 OK` / `◆ -N키 더 내려야` 실시간 갱신 · 「바로 부를 수 있는 곡 N/41곡」 |
| 3. 오늘 밤 3곡 세트 | 오프닝·클라이맥스·마무리를 GenRank API v2 응답(`data/banki.json`)에서 뽑아 티켓 표시 · 카톡용 한 줄 복사 · 공유 |
| 4. 내 음역대 프로필 | 날짜별 기록(localStorage) + 지난 측정 대비 변동(▲/▼키) 추적 |
| 5. **내 단골 애창곡 보관함** | 곡·내 편한 키(♭5~♯3)·성공 메모·순서 변경·카톡 한 줄 복사·공유. 모바일 하단 바 `보관함 N` 버튼(플로팅 pill 없음) |
| 6. 노래방 노래책 선곡표 | 41곡 ledger 행: 순위·점수·전주 대비 등락·측정 주 W53·**GenRank 원문 ↗**·TJ/금영 검색·복사·보관함. 장르 탭·판정 필터·검색·정렬 |
| 7. 90편 전수 감사 | 첫 화면 `#homeFindings`(원문 인용 5건·서비스 비교·AI 상위 20명 교차표) → `/discovery/` 전체 리포트(발췌 카드 90장·정규식 표·한계) |

**TJ/금영 곡 번호는 절대 지어내지 않습니다.** 공식 검색 링크(`TJ 검색` · `금영 검색`)와 복사 버튼만 제공하며, `verify_site.py`가 4~6자리 곡 번호 날조 패턴 0건을 강제합니다.

---

## 7. GenRank.com API v2 경로 (실측 캐시 = `raw/`)

Base URL `https://www.genrank.com/api/v2` · `Authorization: Bearer $GENRANK_API_KEY` · `language=ko` · 수집 `scripts/fetch_genrank.py` (표준 라이브러리 · 10 req/min 페이싱 · 실패 시 기존 캐시 유지 · 429/5xx 3회 백오프)

| # | 엔드포인트 | 저장 파일 | 쓰임 |
|---|---|---|---|
| 1 | `GET /api/v2/categories?language=ko&limit=1000` | `raw/categories_music.json` | 카테고리 트리·방법론 버전 |
| 2 | `GET /api/v2/categories/{key}/rankings?language=ko&limit=50` | `raw/rank_content-music-{ballad,trot,kpop}.json` | 선곡표 41곡·TOP 50·점수·등락·측정 주 |
| 3 | `GET /api/v2/categories/{key}/questions?language=ko&limit=200` | `raw/q_content-music-{…}.json` | 질문 15개·질문 원문 링크 |
| 4 | `GET /api/v2/categories/{key}/matrix?language=ko&limit=25` | `raw/mat_{ballad,trot,kpop}.json` | 4주 언급 히트맵·장르 쏠림 |
| 5 | `GET /api/v2/categories/{key}/history?language=ko&weeks=8&top=14` | `raw/hist_{ballad,trot,kpop}.json` | 8주 순위 추이 스파크라인 |
| 6 | `GET /api/v2/questions/{slug}/results?language=ko` | `raw/res_{slug}.json` (15) | 90편 응답 감사·원문 인용 5건·서비스 비교·AI 상위 20명 교차 |

- 대상 카테고리: `content-music-ballad`(발라드 및 R&B, 전체 227명) · `content-music-trot`(트로트, 118명) · `content-music-kpop`(K-Pop, 185명) · 응답 주차 `2026-12-27`(W53) · 방법론 `v7.3` · 응답 측정일 `2026-12-26`.
- 공개 원문: `https://www.genrank.com/ko-kr/c/{category_key}` · `/e/{slug}` · `/q/{slug}` · API 문서 https://www.genrank.com/api/v2/docs.md

## 8. 데이터 발견 상세 (`/discovery/`)

- **방법론**: 15개 질문 × 6개 서비스(Claude Haiku 5.5 · Gemini 3.5 Flash-Lite · GPT-6 Luna · Google AI Overviews · Naver AI Tab · Naver AI Briefing) = 90편 원문에 빌드 시점 정규식을 적용해 숫자를 직접 재계산(하드코딩 0). 정규식 표·예외·한계는 `/discovery/#methodTitle`.
- **발견 ① 서비스별 고음 vs 실용**(`/discovery/#cmpTitle`): 실용 8편 = '노래방' 단어 6편 + 예매·티켓팅 난이도 2편뿐. 6개 서비스 모두 키 조절·곡 번호·BPM 0/15.
- **발견 ② 장르 쏠림**(`/discovery/#concTitle`): 상위 5명이 4주 언급의 36.2~37.8%. 창 2026-12-06 ~ 2026-12-27.
- **발견 ③ AI 상위 20명 × 평균 음역**(`/discovery/#crossTitle`): 상위 20명 중 매핑 16명(4명 미등록: 스트레이 키즈·aespa·세븐틴·로제). 남 F#4 10/16(62.5%) -4키 이상 · 여 D5 1/16(6.2%) · 상위 10명 17.2%·상위 20명 30.5%.
- **정규식**: 고음 `고음|옥타브|가창력|음역` · 노래방 `노래방` · 난이도 `난이도|부르기\s*(?:어려|힘든)|힘든\s*곡|어려운\s*곡|벅차` · 키 조절 `키\s*(?:조절|변경|낮|올|내)|반\s*키|반키|전조|조옮김|키를\s*(?:낮|올|내)` · 곡 번호 `(?:TJ|티제이|금영|KY)\s*(?:미디어|노래방|번호|곡\s*번호)?\s*[:：]?\s*\d{2,6}|곡\s*번호\s*[:：]?\s*\d+` · BPM `\d+\s*(?:BPM|bpm)|BPM\s*[:：]?\s*\d+|박자\s*[:：]?\s*\d+|\d\s*/\s*\d\s*박자`

## 9. 예외 처리 상세 (`assets/app.js` · `scripts/fetch_genrank.py`)

- 클라이언트: 로딩 배너 → 1.5초 지연 안내 → 9초 `AbortController` 타임아웃 → 실패/오프라인 배너 + `[다시 시도]` → `online` 자동 재시도. 필터 0건 `[필터 초기화]`. 빈 보관함 두 곳 표시. 새 주차 첫 방문 `NEW · 이번 주 W53 갱신 · TOP 50 신규 7명` 배지 + 토스트.
- 마이크 오류: `NotAllowedError`(권한 거부) · `NotFoundError`(마이크 없음) · `NotReadableError`(다른 앱 사용 중) · 비 HTTPS · `getUserMedia` 미지원 → 각각 안내 후 프리셋·슬라이더 폴백. 소리 크기 부족(`rms < 0.012` / 샘플 < 12) 시 `소리를 잘 못 들었어요…` 안내, 기존 음역 유지.
- 상태 시뮬레이션 훅: **`/?net=error` · `/?net=slow` · `/?net=offline`** (실제 화면 캡처: `docs/screenshots/state_error_offline_1280x800.png`, `state_mic_denied_390x844.png`).
- 수집: GenRank API 실패(401/403/429/5xx/네트워크/JSON) → `ERROR[코드]` exit 1, 기존 `raw/` 유지 · `GENRANK_API_KEY` 없음 → exit 2, `update_weekly.sh`는 캐시 재빌드 · `song_refs.json` slug가 TOP 50에 없으면 빌드 중단.
- 키 미등록 가수 → `키 판정 미등록 · GenRank 순위 표시`(순위·점수·GenRank 링크만). `404.html` → `noindex`.

## 10. 검색 노출 · SEO (63페이지 전수 검증)

- **전 페이지 고유** title · meta description · canonical · `og:title/description/url/image:alt` · twitter card · **JSON-LD 1~2개**(`WebApplication`·`WebPage`·`BreadcrumbList`·`CollectionPage`·`QAPage`·`ProfilePage`·`DataFeed`).
- **페이지별 고유 og:image 62개** `/og/{key}.png` (1200×630, `scripts/make_og_pages.py`) + 대표 `og.png` · `sitemap.xml` 62 URL · `robots.txt` · `404.html` · `.nojekyll`.
- 첫 HTML 응답에 부스·바로가기·원문 인용 5건·교차표·41곡·발견·주간 이력 전부 SSR 포함.

## 11. 로컬 실행 · 환경변수 (상세)

```bash
python3 scripts/build_site.py                 # 기본 BASE_PATH=/banki-nachwo → dist/ (약 0.2~1초)
python3 scripts/verify_site.py                # 메타·링크·비밀값·수치·원문 인용 일치·v4 요구 검사 (실패 시 exit 1)
python3 scripts/make_og_pages.py && python3 scripts/build_site.py   # 페이지별 og 재생성(PIL, 1회)
python3 scripts/update_weekly.sh              # fetch → build → verify (GENRANK_API_KEY 필요)
```

| 변수 | 기본값 | 설명 |
|---|---|---|
| `BANKI_BASE_PATH` | `/banki-nachwo` | GitHub Pages 서브경로. `""`면 로컬 루트 |
| `BANKI_SITE_ORIGIN` | `https://james909811-jpg.github.io` | canonical·og:image·sitemap 오리진 |
| `BANKI_RAW_DIR` / `BANKI_DIST_DIR` | `site/raw` / `site/dist` | 캐시·출력 위치 |
| `GENRANK_API_KEY` | — | `fetch_genrank.py` 전용 환경변수. 저장소·코드·화면에 절대 저장 금지 |
| `GENRANK_SPACING` | `6.1` | API 요청 최소 간격(초), 10 req/min 준수 |

- **보안**: `.gitignore`에 `.env*`·`*.secret*`·`raw/*.secret*` · `verify_site.py`가 배포 산출물 전체에서 `grk_…`·`GENRANK_API_KEY`·`Bearer …` 패턴 0건 강제. 마이크 음성·프로필·보관함은 100% 브라우저(localStorage).
- **주의(배포)**: `gh-pages`는 `dist/`만 담은 정적 트리(하네스·임시 파일 없음). `main`의 `dist/`는 검증용 빌드 산출물.

## 12. 폴더 구조 · 생성 페이지

```
banki-nachwo/                    (site/ → 저장소 루트)
├─ scripts/build_site.py         # SSG 빌더 (표준 라이브러리만) → dist/ · 원문 인용 선택·재집계
├─ scripts/fetch_genrank.py      # GenRank API v2 → raw/ (GENRANK_API_KEY 환경변수)
├─ scripts/update_weekly.sh      # 주간 갱신: fetch → build → verify
├─ scripts/week.yml.example      # GitHub Actions 예시 (workflows 권한 제약으로 예시 파일)
├─ scripts/make_og.py · make_og_pages.py   # 대표·페이지별 1200×630 og PNG
├─ scripts/verify_site.py        # 메타·JSON-LD·og·링크·비밀값·raw 인용 일치·v4 요구 검증
├─ data/song_refs.json           # 대표 애창곡 41명 · 참고 최고음(노트/MIDI) 검증
├─ data/weekly_diff.json · refresh_log.json   # W52→W53 변동 · 갱신 이력
├─ raw/                          # GenRank API v2 실측 캐시 JSON 27개 (비밀값 없음)
├─ assets/                       # style.css · app.js · og.png · og/ (62 PNG)
├─ docs/screenshots/             # v4 실측 스크린샷 (데스크톱·모바일·상태별)
├─ dist/                         # 빌드 산출물 (gh-pages 배포 대상)
├─ CHANGELOG.md · README.md
```

| 경로 | 내용 |
|---|---|
| `index.html` | 바로가기 3동선 · 부스 콘솔 · 개인화 요약 · **원문 인용 5건·서비스 비교·AI 상위 20명 교차표** · 프로필·보관함 · 노래책 41곡 · 모바일 미니 리모컨 |
| `discovery/index.html` | 90편 감사 · 발견 3종 · 태그 표 · 원문 발췌 카드 90장 · 방법론 |
| `weekly/index.html` | W52→W53 변동 · 갱신 로그 · 파이프라인 |
| `c/content-music-{ballad,trot,kpop}/` | TOP 50 · 히트맵 · 격차 · 8주 추이 |
| `q/{slug}/` (15) · `e/{slug}/` (41) | 질문별 6답변 발췌/태그 · 가수별 순위·언급·인라인 키 계산기 |
| `data/banki.json` · `og/{key}.png` (62) · `sitemap.xml` · `robots.txt` · `404.html` | 공개 JSON·공유 그림·SEO·운영 |

## 13. 디자인 시스템 · 데이터 한계 · 면책

- 코인노래방 부스 팔레트: `--bg #181614` · `--surface #221F1C` · `--paper #F6EFE2` · `--ink #1C1814` · `--amber #FFB800` · `--crimson #E03E2D` · `--green #2D9A6B` · `--muted #B8AFA4`. 이모지 아이콘 0(인라인 SVG) · Noto Sans KR + JetBrains Mono · `prefers-reduced-motion` 대응.
- 참고 최고음은 일반 악보·노래방 참고치(원키 기준)이며 편곡·옥타브·가성·성대에 따라 다릅니다. 판정은 「참고 최고음 − 내 최고 편안 음」 반음 차이의 참고 안내.
- 가수 순위·점수·언급·매트릭스는 GenRank.com 실측치(2026-12-27 주 · 방법론 v7.3)이며 공식 입장이 아닙니다. 90편 감사는 최신 1회 응답 원문에 대한 정규식 2차 분석, 4주 매트릭스는 상위 25명만 제공.
- W53에서 TOP 50 변동으로 매핑곡 45→41곡(AKMU·임창정·윤하·박재정 제외). `data/song_refs.json` slug는 `raw/rank_*.json` TOP 50 실재 slug만 사용(빌드 검증).

## 14. 검증 결과 (2026-12-28 v4 빌드)

```
python3 scripts/build_site.py → HTML 63개 페이지 · BASE='/banki-nachwo' · 아티스트 41명 · 질문 15개 · 감사 응답 90편
python3 scripts/verify_site.py → 메타 63/63 · 페이지별 고유 og 62/62 · 첫 화면 카드 41/41(측정 주·원문 링크)
  · 내부 링크 1634건 통과 · 깨진 링크 0 · 비밀값 0 · TJ/금영 가짜 번호 0 · 원문 인용 5건 raw 일치 · 교차표 20행 · 오류 0 · 경고 0 · 검증 통과 ✔
```

- Playwright headless Chromium 161 로컬 실측: 1280×800 `scrollWidth==clientWidth` · 390×844 `scrollWidth==clientWidth` 390 · 모바일 pill `display:none` · 하단 바 58px · footer 겹침 0px · 빠른 동선 클릭 시 필터 '지금 리모컨 설정으로 OK' 8곡 표시 · 보관함 2곡 저장 후 `지금 리모컨 보관함 2곡 이어보기`/패널 열림 확인.
- `app.js` esprima 파싱 OK · html5lib 파싱 오류 0페이지 · `scripts/update_weekly.sh` 캐시 경로 실행 성공.

## 15. 출처 · 라이선스

- 데이터 출처: **GenRank.com** — GenRank API v2, 2026-12-27 주 (W53) · 방법론 v7.3. (표기: 출처: GenRank.com)
- 참고 최고음: 일반 악보·노래방 참고치 및 공개 정리를 교차 확인한 보수적 참고치. 폰트: Noto Sans KR, JetBrains Mono (SIL OFL). 코드: 표준 라이브러리 + 바닐라 JS.
