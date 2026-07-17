# OpenCode Desktop Pet — POC

OpenCode 세션 워커를 **픽셀 아트 데스크탑 펫**으로 시각화하는 Electron 앱. PRD의 Phase 1(정적 배경 + 캐릭터 상태 애니메이션)을 실제 동작하는 형태로 구현한 개념 증명(POC)이다.

**비주얼 컨셉: Mini Cozy Room 감성** — 다크 오피스 대시보드 대신, 따뜻한 픽셀 방(달밤 창·러그·화분·플로어 램프·책장) 하나가 데스크탑 구석에 떠 있는 로파이 idler 스타일. 워커 펫들은 작업 중이면 책상에 앉아 타이핑하고, 쉴 때는 러그에서 뒹굴며 `zzz`를 띄운다.

## 결론: 바이브코딩으로 가능

가장 불확실했던 두 지점을 실물로 검증했다.

- **데이터 소스** — `.omo/run-continuation/*.json`을 폴링해 세션·워커·상태를 파싱. 실제 6개 세션 파일로 검증 완료(`electron/datasource.js`). PRD 원안인 `opencode.db`(SQLite)보다 의존성이 없고 스키마가 확인돼 채택.
- **렌더링 루프** — PixiJS v8로 정적 오피스 배경 + 캐릭터 idle/working/error 애니메이션 + 말풍선 + 활동 로그. 애셋 로딩·프레임 슬라이싱·상태 전환까지 코드로 구현.

나머지(Electron 투명·프레임리스 윈도우, IPC, 폴링)는 검증된 표준 패턴이라 리스크가 낮다.

## 실행

```bash
npm install          # electron + pixi.js
npm run gen-assets   # (선택) 스프라이트 재생성
npm start
```

우측 하단에 400x320 코지룸 창이 뜬다. 방은 창 크기에 맞춰 letterbox 스케일되며 펫 자리(책상 2 + 러그 3 + 협탁 1)는 항상 정렬을 유지한다. 타이틀바의 **demo** 체크박스를 켜면 실데이터와 무관하게 펫 6마리가 상태를 순환해 애니메이션을 눈으로 확인할 수 있다(실데이터는 대부분 `idle`이라 정적임).

> 이 POC 환경에서는 네트워크 제한으로 electron 바이너리가 설치되지 않았다. pixi.js는 설치·검증됨. 로컬에서 `npm install`로 electron만 받으면 바로 실행된다.

## 설정 (config.json)

모든 설정은 루트 `config.json` 한 곳. 코드는 안 건드린다. 핵심은 **무엇을 감시할지(`watch.mode`)**.

```json
{
  "watch": {
    "mode": "auto",
    "globalStore": "",
    "projectDir": "",
    "activeWindowMs": 20000,
    "hideInactive": false
  },
  "pollIntervalMs": 1500,
  "stateMap": { "running": "working", "queued": "waiting", "failed": "error" }
}
```

### 감지 방식 — 자동 vs 프로젝트 지정

| mode | 동작 | 언제 |
|---|---|---|
| `auto` (기본) | **전역 `~/.local/share/opencode/opencode.db`** 의 `session` 테이블을 폴링. **프로젝트 무관** — OMO가 어느 프로젝트에서 돌든 자동으로 잡힘 | 그냥 켜두고 아무 프로젝트나 OMO 돌리면 반응 |
| `project` | 같은 DB에서 `projectDir`(session.directory) 에 속한 세션만 | 특정 프로젝트 하나만 볼 때 |
| `manual` | 아래 `source` 블록 그대로 (http/command 등 타 플랫폼) | OMO 외 다른 소스 |

> 확인 완료: 전역엔 `run-continuation` 폴더가 없고, 모든 프로젝트의 세션이 **`opencode.db` 의 `session` 테이블**(`agent`, `parent_id`, `directory`, `time_updated`)에 집계된다. 그래서 auto 는 이 DB를 읽는다. 읽기는 `python3`(macOS 기본 탑재) + `tools/omo-sessions.py` 로 처리 — 네이티브 의존성 없음, DB는 read-only 로만 연다.

**핵심 메커니즘 = 최근성(recency) 기반 생애주기.** 세션의 마지막 활동 시각(`part` 테이블 하트비트)으로 판정:

- `activeWindowMs`(20초) 안 활동 → **working** (자리에 등장/유지)
- 지남 → **idle** (방엔 남아있음, 유예)
- `exitWindowMs`(60초) 넘게 무활동 → **퇴장** (방에서 사라짐)
- `alwaysShowLead:true` → 리드(`ultraworker`)는 유휴여도 항상 1명 상주

그래서 화면 흐름은: **init = 리드만** → 워커가 활동 시작하면 자리 추가 → 멈추면 잠깐 idle로 보이다가 1분 무활동 시 퇴장. **미리 프로젝트 지정 없이**(auto) 전역 DB만 봐도 지금 도는 세션이 최근성으로 드러난다. 딱 한 프로젝트만 보려면 `project` + `projectDir`.

실제 `opencode.db`로 검증 완료: init 시 리드만, 활동 시작 시 working 추가, 35초 idle 유예, 70초 시 퇴장.

## 실제 OpenCode 로 확인하기 (`npm run watch`)

Electron GUI 없이도 데이터가 살아 움직이는지 터미널에서 바로 볼 수 있다.

```bash
npm run watch
```

`config.json` 을 그대로 읽어 폴링하고, 워커 상태가 바뀔 때마다 출력한다. 정규화 전 raw 상태값도 함께 보여줘서 OpenCode 가 실제로 쓰는 상태 어휘를 확인하고 `stateMap` 을 맞출 수 있다.

절차:

1. `config.json` `watch.mode` 확인 — `auto`(전역 자동 감지) 또는 `project`(+`projectDir`)
2. 이 앱 폴더에서 `npm run watch`
3. 다른 터미널에서 OMO 를 굴린다 (어느 프로젝트든 — auto 면 자동으로 잡힘)
4. 활성 세션이 `working` 으로 켜졌다가, 멈추면 `activeWindowMs` 뒤 `idle` 로 꺼지는지 확인

`npm start`(펫)와 워처는 동일한 watch 로직·최근성 판정을 쓴다.

> raw 상태값이 `working`/`idle` 외의 단어(예: `busy`, `running`)로 나오면, 그 단어를 `stateMap` 에 추가해 표준 상태로 매핑하면 된다. `npm start`(펫)도 동일한 파이프라인을 쓰므로 watch 에서 움직이면 펫도 움직인다.

## 다른 플랫폼에 적용하기

이 앱이 요구하는 데이터 모델은 **"워커 N개, 각자 상태"** 하나뿐이다. 데이터 소스는 플러그형 프로바이더(`electron/datasource.js`)로 추상화돼 있어, 상태를 노출하는 어떤 플랫폼이든 `config.json` 의 `source.type` 만 바꾸면 붙는다.

공통 워커 모델: `{ id, session, name, state, updatedAt, task }`
표준 상태: `working | executing | researching | idle | waiting | error`

| type | 용도 | 핵심 필드 |
|---|---|---|
| `opencode-json` | OpenCode `.omo/run-continuation/*.json` | `dir` |
| `json-file` | 워커 배열 JSON 파일 (아무 플랫폼이나 여기에 씀) | `path` |
| `http` | JSON 반환 엔드포인트 폴링 | `url`, `headers` |
| `command` | 주기 실행 후 stdout(JSON) 파싱 | `command`, `cwd` |
| `log-tail` | 로그 파일 정규식 파싱 | `path`, `pattern` |

필드는 유연하게 매핑된다: 이름은 `name/agent/title/worker`, 상태는 `state/status/phase/conclusion`, 응답은 배열 또는 `{workers:[]}/{items:[]}/{jobs:[]}` 를 모두 인식. 플랫폼 고유 상태어는 `stateMap` 으로 표준 상태에 매핑(키는 소문자).

### 예시

**GitHub Actions 잡** (gh CLI)
```json
{ "source": { "type": "command",
    "command": "gh run view $RUN_ID --json jobs -q '.jobs|map({name:.name,status:.status,conclusion:.conclusion})'" },
  "stateMap": { "in_progress": "working", "queued": "waiting", "success": "idle", "failure": "error" } }
```

**Kubernetes 파드** (kubectl + jq)
```json
{ "source": { "type": "command",
    "command": "kubectl get pods -o json | jq '[.items[]|{name:.metadata.name,phase:.status.phase}]'" },
  "stateMap": { "running": "working", "pending": "waiting", "failed": "error", "succeeded": "idle" } }
```

**Celery 워커** (inspect → json-file 로 덤프하거나 command)
```json
{ "source": { "type": "command",
    "command": "celery -A app inspect active --json | jq '[to_entries[]|{name:.key,status:(.value|length>0|if . then \"running\" else \"idle\" end)}]'" } }
```

**범용 HTTP** (다른 오케스트레이터가 로컬 API로 상태 노출)
```json
{ "source": { "type": "http", "url": "http://localhost:8787/workers" } }
```

**범용 파일** (내 오케스트레이터가 상태를 파일로 씀)
```json
{ "source": { "type": "json-file", "path": "/tmp/agents.json" } }
```

## 구조

```
electron/
  main.js         투명/프레임리스/always-on-top 윈도우, 데이터 폴링→IPC
  preload.js      contextBridge (petAPI)
  datasource.js   플러그형 프로바이더(opencode-json/json-file/http/command/log-tail) + 정규화
src/
  index.html      타이틀바 + 스테이지 + 로그 패널
  renderer.js     PixiJS 씬: 배경/캐릭터/애니메이션/말풍선/로그, demo 모드
  style.css
tools/
  gen_sprites.py  POC용 픽셀 아트 생성기 (PIL)
assets/sprites/
  characters/     6종 동물 캐릭터 × idle/working/error 시트 (32x32, 가로 프레임)
  env/            cozy_room.png (320x240 코지룸 배경) + 개별 소품
```

## 캐릭터 매핑

워커 이름/에이전트명 키워드로 캐릭터 배정, 없으면 안정적 해시. (상세: `planning/VISUAL-CONCEPT.md §11` 참조)

| 에이전트 | 캐릭터 | 종 |
|---|---|---|
| Sisyphus | sisyphus | 요크셔테리어(핑크 스웨터) |
| Sisyphus-Junior | junior | 골든 리트리버 |
| Search/Research | librarian | 앵무새(안경) |
| Build | build | 웰시코기 |
| Oracle/Architect | oracle | 올빼미(로브) |
| Explore/Scan | explore | 치즈태비 고양이 |

## 에셋에 대해

현재 스프라이트는 `tools/gen_sprites.py`로 만든 **컨셉 확인용 플레이스홀더**다. 시트 포맷(가로 프레임, 32x32)만 유지하면 아래 소스로 코드 변경 없이 교체 가능:

- itch.io CC0 팩 (PRD References 참고)
- PixelLab 생성물 (planning/VISUAL-CONCEPT.md 프롬프트 템플릿)

기존 `assets/sprites/{characters/char_*,floors,furniture,walls}`는 초기 임시 애셋이며 이 POC는 참조하지 않는다.

## 검증 상태

- ✅ `datasource.js` — 실제 6개 `.omo` 세션 파싱, 최신순 정렬
- ✅ main/preload/datasource — Node 문법 통과
- ✅ renderer.js — ESM 문법 통과, PixiJS v8 export 심볼 존재 확인
- ✅ 스프라이트 생성 및 시각 확인
- ⏳ Electron GUI 실기동 — 로컬 `npm install` 후 확인 필요

## 알려진 이슈 / 메모

- **CSP `unsafe-eval`** — PixiJS v8 WebGL 렌더러는 셰이더/유니폼 동기화 코드를 `new Function()`으로 생성하므로 `script-src`에 `'unsafe-eval'`이 필요하다. 로컬 파일만 로드하는 데스크탑 앱이라 위험 표면은 없다. eval을 아예 피하고 싶으면 프로덕션에서 `@pixi/unsafe-eval` 플러그인을 install하면 된다.

## 다음 단계 (Phase 2)

말풍선에 로그 기반 작업 요약 텍스트 주입, 캐릭터 구역 이동(walk cycle), 멀티 세션 전환 UI.
