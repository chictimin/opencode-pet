'use strict';
/**
 * 데이터 소스 = 플러그형 프로바이더.
 *
 * 이 앱이 요구하는 데이터 모델은 단 하나: "워커 N개, 각자 상태".
 * 따라서 OpenCode 뿐 아니라 상태를 가진 워커 집합을 노출하는
 * 어떤 플랫폼이든(다른 AI 오케스트레이터, CI 잡, 잡 큐, k8s 파드 등)
 * 프로바이더만 붙이면 동일하게 시각화된다.
 *
 * 공통 워커 모델:
 *   { id, session, name, state, updatedAt, task }
 *
 * state 는 stateMap 으로 플랫폼 고유 상태 → 표준 상태로 정규화:
 *   working | executing | researching | idle | waiting | error
 *
 * 프로바이더 종류(config.json 의 source.type):
 *   opencode-json : 폴더 내 *.json (OpenCode .omo/run-continuation)
 *   json-file     : 워커 배열이 담긴 단일 JSON 파일
 *   http          : JSON 을 반환하는 HTTP 엔드포인트 폴링
 *   command       : 주기적으로 실행해 stdout(JSON) 파싱 (kubectl/gh/celery 등)
 *   log-tail      : 로그 파일을 정규식으로 파싱
 */
const fs = require('fs');
const path = require('path');
const { execFile } = require('child_process');

// ---- 공통 정규화 -----------------------------------------------------------

// 다양한 응답 형태를 워커 배열로 강제
function coerceArray(data) {
  if (Array.isArray(data)) return data;
  if (!data || typeof data !== 'object') return [];
  if (Array.isArray(data.workers)) return data.workers;
  if (Array.isArray(data.items)) return data.items;
  if (Array.isArray(data.jobs)) return data.jobs;
  // OpenCode 형태: { sessionID, sources: { name: {state,...} } }
  if (data.sources && typeof data.sources === 'object') {
    const s = data.sessionID || data.session || 'session';
    return Object.entries(data.sources).map(([name, info]) => ({
      session: s, name, state: (info && info.state) || 'idle',
      updatedAt: (info && info.updatedAt) || data.updatedAt || null,
    }));
  }
  return Object.values(data);
}

function normalize(items, stateMap) {
  const map = stateMap || {};
  return (items || []).map((it) => {
    const name = it.name || it.agent || it.title || it.worker || it.id || 'worker';
    const session = it.session || it.sessionID || it.sessionId || it.group || it.pipeline || name;
    let state = String(it.state || it.status || it.phase || it.conclusion || 'idle').toLowerCase();
    if (map[state]) state = map[state];
    return {
      id: String(it.id || `${session}:${name}`),
      session: String(session),
      name: String(name),
      state,
      updatedAt: it.updatedAt || it.time_updated || it.updated_at || it.startedAt || null,
      task: it.task || it.summary || it.message || it.step || null,
    };
  });
}

// ---- 개별 프로바이더 -------------------------------------------------------

function readOpencode(dir) {
  let files = [];
  try { files = fs.readdirSync(dir).filter((f) => f.endsWith('.json')); }
  catch (_) { return []; }
  const out = [];
  for (const f of files) {
    try {
      const data = JSON.parse(fs.readFileSync(path.join(dir, f), 'utf8'));
      const items = coerceArray(data);
      if (items.length === 0) {
        const s = data.sessionID || path.basename(f, '.json');
        out.push({ session: s, name: s, state: 'idle', updatedAt: data.updatedAt || null });
      } else {
        for (const it of items) { it.id = it.id || `${it.session}:${it.name}`; out.push(it); }
      }
    } catch (_) { /* skip bad file */ }
  }
  return out;
}

function readJsonFile(p) {
  try { return coerceArray(JSON.parse(fs.readFileSync(p, 'utf8'))); }
  catch (_) { return []; }
}

async function readHttp(url, headers) {
  if (!url) return [];
  const res = await fetch(url, { headers: headers || {} });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return coerceArray(await res.json());
}

function readCommand(command, cwd) {
  return new Promise((resolve) => {
    if (!command) return resolve([]);
    execFile('/bin/sh', ['-c', command], { cwd: cwd || undefined, maxBuffer: 4 * 1024 * 1024 },
      (err, stdout) => {
        if (err) { console.error('[pet] command error:', err.message); return resolve([]); }
        try { resolve(coerceArray(JSON.parse(stdout))); }
        catch (e) { console.error('[pet] command JSON parse failed'); resolve([]); }
      });
  });
}

function readLogTail(p, pattern) {
  // pattern: 이름/상태를 named group 으로 캡처. 예: "(?<name>\\S+).*state=(?<state>\\w+)"
  try {
    const txt = fs.readFileSync(p, 'utf8');
    const re = new RegExp(pattern, 'g');
    const latest = new Map();
    let m;
    while ((m = re.exec(txt)) !== null) {
      const g = m.groups || {};
      if (g.name) latest.set(g.name, { name: g.name, state: g.state || 'idle', updatedAt: g.time || null });
    }
    return Array.from(latest.values());
  } catch (_) { return []; }
}

// ---- 팩토리 + 폴링 ---------------------------------------------------------

// 전역 opencode.db 를 python3 헬퍼로 읽어 워커 배열 반환 (네이티브 의존성 없음)
function readOpencodeDb(dbPath, dirFilter) {
  const script = path.join(__dirname, '..', 'tools', 'omo-sessions.py');
  const args = [`"${script}"`, `"${dbPath}"`];
  if (dirFilter) args.push(`"${dirFilter}"`);
  return readCommand(`python3 ${args.join(' ')}`);
}

function createProvider(source) {
  const src = source || {};
  const type = src.type || 'opencode-json';
  switch (type) {
    case 'opencode-json': return { type, poll: async () => readOpencode(src.dir) };
    case 'opencode-db':   return { type, poll: async () => readOpencodeDb(src.db, src.dir) };
    case 'json-file':     return { type, poll: async () => readJsonFile(src.path) };
    case 'http':          return { type, poll: async () => readHttp(src.url, src.headers) };
    case 'command':       return { type, poll: async () => readCommand(src.command, src.cwd) };
    case 'log-tail':      return { type, poll: async () => readLogTail(src.path, src.pattern) };
    default: throw new Error('unknown source type: ' + type);
  }
}

// updatedAt(ISO 문자열/epoch초/epochms) → epoch ms
function parseTime(t) {
  if (t == null) return null;
  if (typeof t === 'number') return t < 1e12 ? t * 1000 : t;
  const n = Date.parse(t);
  return isNaN(n) ? null : n;
}

// 최근성(recency) 기반 활성 판정 — 자동 감지의 핵심.
// activeWindowMs 안에 갱신된 세션만 활성 유지, 지나면 idle(또는 숨김).
function applyActivity(workers, activeWindowMs, hideInactive) {
  if (!activeWindowMs) return workers;
  const now = Date.now();
  const out = [];
  for (let w of workers) {
    const ts = parseTime(w.updatedAt);
    const stale = ts != null && (now - ts) > activeWindowMs;
    if (stale) {
      if (hideInactive) continue;
      w = Object.assign({}, w, { state: 'idle' });
    }
    out.push(w);
  }
  return out;
}

// agent-roles.json → (name)=>role 함수
function makeRoleOf(roles) {
  const a2r = (roles && roles.agentToRole) || {};
  const fb = (roles && roles.fallbackRole) || 'executor';
  const keys = Object.keys(a2r).sort((a, b) => b.length - a.length); // 구체적(긴) 키 우선
  return (name) => {
    const n = String(name || '').toLowerCase();
    for (const k of keys) if (n.includes(k)) return a2r[k];
    return fb;
  };
}

/**
 * 워커 생애주기 정책:
 *   - activeMs 내 활동 → working, 그 뒤 → idle(방에는 남음)
 *   - exitMs 넘게 무활동 → 방에서 퇴장(목록에서 제거)
 *   - 리드(leadRole)는 유휴여도 항상 1명 상주(가장 최근 것). init 화면 = 리드만.
 */
function applyLifecycle(workers, opts) {
  const o = opts || {};
  const activeMs = o.activeMs || 20000;
  const exitMs = o.exitMs || 60000;
  const roleOf = o.roleOf || (() => 'executor');
  const leadRole = o.leadRole || 'lead';
  const alwaysShowLead = o.alwaysShowLead !== false;
  const now = Date.now();

  const ann = workers.map((w) => {
    const ts = parseTime(w.updatedAt);
    const age = ts == null ? Infinity : now - ts;
    return { w, age, role: roleOf(w.name), state: age <= activeMs ? (w.state || 'working') : 'idle' };
  });

  const out = [];
  for (const a of ann) {
    if (a.role === leadRole) continue;             // 리드는 아래서 따로
    if (a.age <= exitMs) out.push(Object.assign({}, a.w, { state: a.state }));
  }
  const leads = ann.filter((a) => a.role === leadRole).sort((x, y) => x.age - y.age);
  if (alwaysShowLead) {
    if (leads[0]) out.unshift(Object.assign({}, leads[0].w, { state: leads[0].state })); // 최근 리드 1명 상주
  } else {
    for (const a of leads) if (a.age <= exitMs) out.push(Object.assign({}, a.w, { state: a.state }));
  }
  return out;
}

// opts: { intervalMs, stateMap, activeMs, exitMs, roleOf, alwaysShowLead }
function startPolling(provider, opts, onUpdate) {
  const o = opts || {};
  let stopped = false, last = '';
  const tick = async () => {
    if (stopped) return;
    let workers = [];
    try { workers = normalize(await provider.poll(), o.stateMap); }
    catch (e) { console.error('[pet] poll error:', e.message); }
    workers = applyLifecycle(workers, o);
    workers.sort((a, b) => String(b.updatedAt).localeCompare(String(a.updatedAt)));
    const j = JSON.stringify(workers);
    if (j !== last) { last = j; onUpdate(workers); }
  };
  tick();
  const timer = setInterval(tick, o.intervalMs || 1500);
  return () => { stopped = true; clearInterval(timer); };
}

// 하위호환/테스트용
function readWorkers(dir) { return normalize(readOpencode(dir), {}); }

module.exports = { createProvider, startPolling, normalize, coerceArray, applyActivity, applyLifecycle, makeRoleOf, parseTime, readWorkers };
