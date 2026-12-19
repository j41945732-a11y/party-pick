# 🎉 PARTY PICK — 사다리타기 · 돌림판 룰렛 · 제비뽑기 · 랜덤 팀 나누기

모임·회식·점심 메뉴·순서·벌칙 결정을 1초에 끝내는 무료 뽑기 도구 4종. 설치 없이 브라우저에서 바로 실행되고, 입력한 명단과 설정은 이 브라우저(localStorage)에만 저장됩니다.

- **라이브**: https://j41945732-a11y.github.io/party-pick/
- **저장소**: https://github.com/j41945732-a11y/party-pick
- **허브**: https://j41945732-a11y.github.io/
- **빌드**: v1.0.0 · `2026-12-20a`

## 구성

| 파일 | 설명 |
|---|---|
| `index.html` | 단일 파일 앱 (HTML + CSS + JS, 외부 의존성 0) |
| `version.json` | 앱 버전·빌드·변경 메모 (페이지가 로드 시 비교해 새 버전이면 새로고침 안내) |
| `robots.txt` / `sitemap.xml` | 검색엔진 크롤링·사이트맵 |
| `og-image.png` | 1200×630 OpenGraph/Twitter 카드 이미지 |
| `qa/check.py` | Playwright 모바일(390×844) 로컬·라이브 전수 검증 스크립트 |
| `qa/make_og.py`, `qa/og.html` | OG 이미지 생성 |
| `shots/` | QA 스크린샷 (`ladder.png`, `roulette.png` 등) |

배포: `main` 브랜치와 `gh-pages` 브랜치를 모두 푸시하며, GitHub Pages는 `gh-pages` 브랜치 루트에서 제공됩니다.

## 기능 4종

### 🪜 사다리타기
- 참가 인원 2~8명 스테퍼, 참가자 이름·결과 인라인 편집
- 결과 프리셋 4종: 🎁 당첨/꽝 · ☕ 커피/통과 · 🔢 순서 1~N · 😈 벌칙/면제
- Canvas 가로줄(9단)을 `crypto.getRandomValues` 기반으로 매번 무작위 생성 (같은 단에 인접 가로줄 금지)
- **경로 추적 애니메이션**: 참가자별 색상 경로를 한 명씩 따라가며 이동 도트 표시, 완료 시 팡파레
- **전체 결과 보기** 즉시 표시, 결과 목록(`참가자 → 결과`)과 **결과 복사**(클립보드)
- 경로는 항상 전단사(참가자 N명 ↔ 결과 N개) — 결과가 겹치지 않음

### 🎡 돌림판 룰렛
- 항목별 색상 원판을 Canvas로 렌더 (최대 12개 항목, 색 대비 자동 계산)
- **회전 감속 물리 애니메이션**: 등감속 회전(3.9~4.5초, 5~7.6바퀴), 속도에 따라 음높이가 변하는 **틱틱 효과음**
- 정지 시 **당첨 팝업** + 팡파레, 최근 당첨 기록 칩
- 재추첨: 🔄 또 돌리기 · 🎯 당첨자 제외하고 다시(즉시 제외 후 자동 재추첨) · 닫기
- **당첨 항목 자동 제외** 토글, 제외/삭제한 항목은 ↩️ 되돌리기로 원래 위치에 복원
- 프리셋: 🍱 점심메뉴(8) · 😈 벌칙(6) · 🔢 순서(6), 항목 추가·편집·삭제

### 🎴 제비뽑기
- 전체 카드 2~12장, 당첨 카드 0~전체 개수 설정 (스테퍼)
- 카드를 한 장씩 터치하면 **3D 카드 뒤집기 애니메이션**(0.55초), 당첨은 골드 카드 + 팡파레
- 남은 카드·남은 당첨 안내, 모두 뒤집거나 당첨을 다 찾으면 요약 문구
- 🔄 새로 섞기(무작위 재배치), 📋 결과 복사, 덱·뒤집은 상태까지 localStorage에 유지

### 👥 랜덤 팀 나누기
- 이름 목록을 줄바꿈·쉼표(`,` `、` `;`)로 입력 — 인원 수 실시간 표시, 예시 채우기
- 팀 수 2~4팀 선택 → `crypto` 기반 편향 없는 Fisher–Yates 셔플 후 라운드로빈 분배(팀 크기 최대 1명 차이)
- 팀별 색상 카드(A·B·C·D팀, 인원 배지, 멤버 칩) 생성
- 📋 **결과 텍스트 원터치 복사** — 단체 채팅방에 붙여넣기 좋은 형식

## 공통 기능

- **WebAudio 효과음**: 외부 파일 없이 오실레이터로 합성. 돌림판 틱(속도 연동)·당첨 팡파레·카드 뒤집기·셔플·클릭. 헤더의 🔊/🔇 버튼으로 즉시 음소거(설정 저장)
- **3종 테마**: ☀️ 낮 / 🌇 노을 / 🌙 밤 — CSS 변수 기반, Canvas 색상도 테마에 맞춰 즉시 다시 그림
- **localStorage 저장**: `partypick:v1` 키에 테마·음소거·활성 탭·사다리 명단/결과/가로줄/추적 상태·룰렛 항목/프리셋/제외/기록·제비뽑기 덱/뒤집기·팀 명단/팀 수/결과 저장
- **SEO**: title·description·keywords·canonical·OpenGraph·Twitter Card·JSON-LD(`WebApplication`)·robots.txt·sitemap.xml·`og-image.png`
- **수익화/연결**: 하단 `AD SLOT` 자리(`data-ad-slot="bottom"`), 허브 링크(`https://j41945732-a11y.github.io/`)
- **버전 확인**: `version.json`의 build가 다르면 상단에 새로고침 안내
- **접근성/모바일**: 390×844 우선 모바일 레이아웃, 가로 넘침 없음, 버튼 `aria-pressed`/탭 `role=tab`/모달 `aria-modal`

## 검증 (Playwright · 390×844 · ko-KR)

```bash
# 로컬 (내장 HTTP 서버 자동 기동)
LD_LIBRARY_PATH=/workspace/qa-one-line-budget/debs/root/usr/lib/x86_64-linux-gnu \
  python3 qa/check.py

# 라이브
LD_LIBRARY_PATH=/workspace/qa-one-line-budget/debs/root/usr/lib/x86_64-linux-gnu \
  python3 qa/check.py https://j41945732-a11y.github.io/party-pick/ live
```

검증 항목: 정적 파일(version/robots/sitemap/og-image), SEO·OG·JSON-LD, 사다리 편집·프리셋·인원 2↔8·랜덤 가로줄·경로 추적 애니메이션·전단사 결과·전체 보기·복사, 테마 3종 전환·캔버스 재렌더, 룰렛 프리셋·항목 편집/추가/삭제/복원·회전 감속·틱/팡파레 오디오·당첨 팝업·제외 재추첨·자동 제외 토글, 제비뽑기 카드 수/당첨 수·6장 뒤집기·당첨 2/꽝 4 일치·결과 복사·새로 섞기, 팀 나누기 줄바꿈/쉼표 파싱·3팀/4팀 크기 공정성·이름 중복 없음·결과 복사·잘못된 입력 토스트, 음소거 시 오디오 0회·해제 시 재생, 새로고침 후 상태 유지, 콘솔/페이지 에러 0, 가로 넘침 없음.

| 실행 | 결과 | 결과 파일 |
|---|---|---|
| 로컬 (`http://127.0.0.1:<port>/`) | **127/127 PASSED** | `qa/results-local.json` |
| 라이브 (`https://j41945732-a11y.github.io/party-pick/`) | **127/127 PASSED** | `qa/results-live.json` |

스크린샷: `shots/ladder.png`(라이브), `shots/roulette.png`(라이브), 그 외 `shots/local-*.png`, `shots/live-*.png`.
