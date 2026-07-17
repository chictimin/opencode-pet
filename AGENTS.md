# AGENTS.md — OpenCode Desktop Pet

이 문서는 **opencode-pet** 프로젝트에서 AI 에이전트들이 공통으로 따르는 규칙. 새 세션 시작 시 먼저 읽을 것.

---

## OVERVIEW

OpenCode 세션 워커(에이전트)들의 실시간 작업 상태를 **픽셀 아트 데스크탑 펫**(Mini Cozy Room)으로 시각화하는 Electron 앱.

- **스택**: Electron + PixiJS v8 + Vite (데이터 소스: datasource.js — SQLite/JSON/HTTP/Command)
- **사양**: `planning/PRD-opencode-desktop-pet.md` | **비주얼**: `planning/VISUAL-CONCEPT.md`

---

## STRUCTURE

```
opencode-pet/
├── electron/              # 메인 프로세스 (CommonJS)
│   ├── main.js            #   Electron 윈도우, IPC, 폴링 루프
│   ├── preload.js         #   contextBridge (petAPI 노출)
│   └── datasource.js      #   플러그형 데이터 프로바이더 팩토리
├── src/                   # 렌더러 프로세스 (ESM)
│   ├── index.html         #   타이틀바 + PixiJS 스테이지 + 로그 패널
│   ├── renderer.js        #   PixiJS 씬 (배경/캐릭터/애니메이션/말풍선)
│   └── style.css          #   윈도우/스테이지 스타일
├── tools/                 # 유틸리티 스크립트
│   ├── gen_sprites.py     #   PIL 픽셀 아트 생성기 (P0 에셋 소스)
│   ├── gen_iso_room.py    #   (실험용) isometric 룸 생성
│   ├── omo-sessions.py    #   opencode.db SQLite → JSON 변환
│   └── watch-source.js    #   CLI 데이터 감시 (GUI 없이 검증)
├── assets/sprites/        # 스프라이트 에셋 (PNG)
│   ├── characters/        #   6종 × idle/working/error
│   ├── env/               #   cozy_room.png (320x240) + 개별 가구
│   ├── furniture/         #   (구식, 참조 전용)
│   ├── floors/            #   (구식, 참조 전용)
│   └── walls/             #   (구식, 참조 전용)
├── .omo/run-continuation/ # 구식 로컬 스냅샷 (현재 미사용)
├── config.json            # 앱 설정 (watch mode, polling, stateMap)
├── agent-roles.json       # 에이전트명 → 역할 → 캐릭터 2단 매핑
└── planning/              # PRD/컨셉 문서 + 블로그 초안 (코드와 무관)
    ├── blog/                  #   블로그 초안
    ├── PRD-opencode-desktop-pet.md
    ├── VISUAL-CONCEPT.md
    └── CHARACTER-CONCEPT.md   #   VISUAL-CONCEPT.md로 병합 완료 (참조 전용)
```

---

## WHERE TO LOOK

| 목적 | 파일 | 비고 |
|------|------|------|
| 제품 전체 사양 | `planning/PRD-opencode-desktop-pet.md` | 진실의 원천 |
| 비주얼·캐릭터·애니메이션 | `planning/VISUAL-CONCEPT.md` | 색상, 레이아웃, 스프라이트 포맷 |
| 데이터 수집 로직 | `electron/datasource.js` | `createProvider()`, 폴링, 상태 정규화 |
| Electron 윈도우/IPC | `electron/main.js` | 프레임리스, 투명, 폴링 시작 |
| PixiJS 렌더링 | `src/renderer.js` | 배경 로딩, 캐릭터 좌석배정, 상태→애니메이션 매핑 |
| 스프라이트 제너레이터 | `tools/gen_sprites.py` | PIL 기반. 시트 포맷 유지하며 내용 교체 |
| 설정 | `config.json` | `watch.mode`, `pollIntervalMs`, `stateMap` |
| 에이전트→캐릭터 매핑 | `agent-roles.json` | `agentToRole` + `roleToChar` |
| 프로젝트 로컬 컨벤션 | `CLAUDE.md` | 모듈 시스템, 데이터소스, 디버깅 노하우 |

---

## CODE MAP

> 프로젝트 핵심 심볼. `electron/` = CommonJS, `src/` = ESM.

| Symbol | 파일 | 역할 |
|--------|------|------|
| `main` | `electron/main.js` | Electron 앱 진입점, IPC 핸들러, 폴링 스케줄러 |
| `petAPI` (contextBridge) | `electron/preload.js` | renderer에 노출되는 안전한 API 객체 |
| `createProvider(source)` | `electron/datasource.js` | type별(opencode-db/json/http/command/log-tail) 프로바이더 팩토리 |
| `readOpencodeDb(db, dir)` | `electron/datasource.js` | python3 헬퍼로 SQLite 읽기 |
| `normalize(workers, stateMap)` | `electron/datasource.js` | 워커 배열 표준화 (이름/상태 정규화) |
| `applyLifecycle(workers, cfg)` | `electron/datasource.js` | 최근성 기반 생애주기 판정 (active/idle/exit) |
| `mapState(s)` | `src/renderer.js` | 상태 문자열 → 애니메이션 시트/속도 매핑 |
| `roleOf(name)` | `src/renderer.js` | 에이전트명 → 역할 (긴 키 우선 부분일치) |
| `pickChar(worker)` | `src/renderer.js` | worker → 캐릭터명 (역할 매핑 실패 시 해시) |
| `renderWorkers(data)` | `src/renderer.js` | 워커 배열을 받아 캐릭터 위치/애니메이션 갱신 |
| `main` | `tools/gen_sprites.py` | PIL 기반 모든 스프라이트 생성 |
| `main` | `tools/omo-sessions.py` | opencode.db → 워커 JSON stdout |
| `main` | `tools/watch-source.js` | config.json → CLI 감시 루프 |

---

## CONVENTIONS

> **주의**: 일반적인 모범 사례가 아닌, **이 프로젝트만의 규칙**만 기록.

### 모듈 시스템
- `electron/*.js`, `tools/*.js` → **CommonJS** (`require`/`module.exports`)
- `src/renderer.js` → **ESM** (`import`/`export`)
- 위치만 보고 모듈 시스템 판단. 섞어쓰지 말 것.

### 설정 파일 스타일
- `config.json`, `agent-roles.json`: 인라인 문서화를 위해 `_comment`, `_watch`, `_types` 접두사 키 사용
- 새 에이전트 추가 시 캐릭터 코드는 건드리지 않고 `agent-roles.json`에 매핑만 추가
- 부분일치 매칭: 반드시 긴 키 우선 정렬 (`sort((a,b) => b.length - a.length)`) - 짧은 키가 긴 키 가리는 버그 방지

### 데이터 레이어
- 전역 세션 DB: `~/.local/share/opencode/opencode.db` (session/part 테이블, time_updated는 epoch ms)
- `immutable=1` 금지 (WAL 미반영으로 stale 데이터). 대신 `mode=ro` 사용
- 주 데이터소스 = opencode.db (SQLite), `.omo/run-continuation/*.json`은 구식
- 생애주기 3요소: `activeWindowMs`, `exitWindowMs`, `alwaysShowLead`

### 렌더링
- PixiJS v8, `scaleMode: 'nearest'` (pixel art 필수)
- Electron 투명 윈도우: `setAspectRatio`로 리사이즈 비율 고정 (캐릭터 위치 보존)
- CSP `unsafe-eval` 필요 (PixiJS v8 셰이더에서 `new Function()` 사용)

### 커밋
- 메시지 끝 `Agent: <opencode | claude-code | cowork>` 꼬리표 (도구별 추적)
- 도구 전환 시 반드시 먼저 커밋

---

## ANTI-PATTERNS (금지)

- **작업 범위 이탈**: config 수정만 요청됐는데 캐릭터 로직까지 임의로 손대지 말 것
- **의존성 추가**: 새로운 npm 패키지 도입 전에 현재 스택(PixiJS v8, vanilla JS)으로 해결 가능한지 먼저 확인
- **SQLite 직접 쓰기**: `opencode.db`는 **읽기 전용**으로만 열 것. 다른 프로세스가 쓰는 DB.
- **캐릭터 좌석 하드코딩**: 좌석 배치는 `renderer.js`의 `POSITIONS` 배열로 관리. 개별 캐릭터 위치를 renderer에 하드코딩하지 말 것.

---

## COMMANDS

```bash
npm start          # Electron 앱 실행
npm run watch      # GUI 없이 데이터 감시 로직 CLI 확인
npm run gen-assets # PIL 스프라이트 재생성

# 스모크 테스트
node -c electron/*.js                          # CommonJS 문법 검증
node --check --input-type=module < src/renderer.js  # ESM 문법 검증
node -e 'require("./electron/datasource.js")'  # 데이터 레이어 단위 테스트
```

---

## NOTES

- 이 프로젝트 코드의 핵심은 **oh-my-openagent(OMO)** 멀티에이전트 오케스트레이션 — OpenCode 자체가 아님
- "idle만 뜨고 반응 없음"은 대부분 OpenCode(OMO)가 실행 중이 아닌 경우. 데이터소스 문제 vs 앱 미실행부터 구분할 것
- `assets/sprites/{furniture,floors,walls}`는 초기 임시 에셋. 현재 POC는 `characters/` + `env/`만 사용
- 60fps 목표. 캐릭터 6마리 + 말풍선 + 로그 — PixiJS v8은 부하 없음. 느리면 폴링/정규화 병목 의심
