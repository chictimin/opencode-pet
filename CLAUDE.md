# CLAUDE.md

## 커맨드

- `npm start` - Electron 앱 실행
- `npm run watch` - GUI 없이 데이터 감시 로직만 CLI로 확인
- `npm run gen-assets` - PIL로 캐릭터/방 스프라이트 재생성 (`tools/gen_sprites.py`)

## 스모크 테스트 (GUI 없이 검증)
- `node -c electron/*.js` - CommonJS 파일 문법 검증 (수정 후 표준 체크)
- `node --check --input-type=module < src/renderer.js` - renderer.js는 ESM이라 `-c` 대신 stdin + `--input-type=module` 필요
- `node -e '...'`로 `electron/datasource.js`의 함수(createProvider/normalize/applyActivity/applyLifecycle)를 직접 require해서 단위 테스트 - Electron 안 띄우고 데이터 레이어만 검증 가능
- `timeout N npm run --silent watch 2>&1 | head -N` - `tools/watch-source.js`로 감지 로직만 빠르게 확인
- `sqlite3 "file:opencode.db?mode=ro&immutable=1"` - opencode.db 조회 시 `immutable=1` 없으면 WAL 미반영으로 stale 데이터가 나옴

## 코드 스타일
- `electron/*.js`, `tools/*.js`는 CommonJS / `src/renderer.js`만 ESM - 파일 위치별로 모듈 시스템이 다름
- `config.json`, `agent-roles.json`은 `_comment`, `_watch`, `_types` 언더스코어 접두 키로 인라인 문서화하는 컨벤션
- 에이전트 이름 → role → 캐릭터 2단 매핑(`agent-roles.json`) - 새 에이전트 추가 시 캐릭터 코드는 건드리지 않고 매핑만 추가
- 부분일치 매칭 시 반드시 긴 키 우선 정렬(`sort((a,b)=>b.length-a.length)`) - 짧은 키가 긴 키를 가리는 버그 방지

## 환경/설정
- 전역 세션 DB는 `~/.local/share/opencode/opencode.db` (모든 프로젝트 공용, `session`/`part` 테이블, `time_updated`는 epoch ms)
- `config.json`의 `watch.mode`: `auto`(전역 DB 자동감지) / `project`(특정 디렉토리만) / `manual`(source 직접 지정)
- `.omo/run-continuation/*.json`은 구식 로컬 스냅샷 - 실제 핵심 데이터소스는 `opencode.db` 폴링
- 생애주기 정책 3요소: `activeWindowMs`(기본 20s), `exitWindowMs`(기본 60s), `alwaysShowLead`
- Electron 창을 frameless+transparent로 만들 때 `setAspectRatio`로 리사이즈 비율을 고정하지 않으면 캐릭터 위치가 깨짐
- pixi.js가 내부적으로 eval을 사용하므로 CSP에 `unsafe-eval` 필요

## 주의사항
- 이 프로젝트의 핵심은 opencode 자체가 아니라 "oh-my-openagent(OMO)" 멀티에이전트 오케스트레이션 - 혼동하지 말 것
- "idle만 뜨고 반응 없음"은 버그가 아니라 opencode 자체가 실행 중이 아닌 경우가 많음 - 데이터소스 문제인지 앱 미실행인지부터 구분
- 작업 범위(예: config 수정만 요청됨)를 벗어나 인접 영역(캐릭터 로직 등)까지 임의로 손대지 않기
