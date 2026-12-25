#!/usr/bin/env bash
# 반키 낮춰 — 주간 자동 갱신 스크립트
#   GenRank API v2 → raw/ → build_site.py → dist/ → verify_site.py(검증)
#
# 사용:
#   GENRANK_API_KEY="..." scripts/update_weekly.sh
#   (키는 환경변수로만 읽습니다. 파일·저장소·화면에 절대 쓰지 않습니다.)
#
# cron 예시 (매주 일요일 15:00 KST = 06:00 UTC):
#   0 6 * * 0  cd /path/to/banki-nachwo && GENRANK_API_KEY="$(cat ~/.config/genrank_api_key)" scripts/update_weekly.sh >> ~/banki-weekly.log 2>&1
#
# GitHub Actions 예시는 scripts/week.yml.example 참고 (.github/workflows/week.yml).
set -euo pipefail
cd "$(dirname "$0")/.."

PY="${PYTHON:-python3}"
echo "[update_weekly] start $(date -u +%Y-%m-%dT%H:%M:%SZ)"

if [ -z "${GENRANK_API_KEY:-}" ]; then
  echo "[update_weekly] GENRANK_API_KEY 환경변수가 없습니다 — 기존 raw/ 캐시로 재빌드만 진행합니다." >&2
  "$PY" scripts/build_site.py
  "$PY" scripts/verify_site.py
  echo "[update_weekly] done (cache only) $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  exit 0
fi

# 1) GenRank API v2 실측 데이터 → raw/ (10 req/min 페이싱 · 실패 시 기존 캐시 유지)
if ! "$PY" scripts/fetch_genrank.py --spacing "${GENRANK_SPACING:-6.1}"; then
  echo "[update_weekly] fetch 실패 — 기존 raw/ 캐시로 계속 빌드합니다." >&2
fi

# 2) 정적 사이트 재빌드 → dist/ (측정 주 W배지·발견 패널 수치도 자동 재계산)
"$PY" scripts/build_site.py

# 3) 산출물 검증 (고유 메타·깨진 링크·비밀값·TJ/금영 가짜 번호·90편 수치 재계산)
"$PY" scripts/verify_site.py

echo "[update_weekly] done $(date -u +%Y-%m-%dT%H:%M:%SZ)"
