#!/usr/bin/env node
'use strict';
/**
 * CLI 워처 — Electron GUI 없이 감지가 되는지 확인한다. `npm run watch`
 *
 * config.json 의 watch 설정을 앱(main.js)과 동일하게 해석한다:
 *   auto    : 전역 저장소 폴링 + 최근성 → 프로젝트 무관 자동 감지
 *   project : 특정 프로젝트의 .omo/run-continuation 만
 *   manual  : config.source 그대로 (http/command 등)
 *
 * 상태가 바뀌면 출력. raw 상태값도 함께 보여줘서 stateMap 을 맞출 수 있다.
 */
const fs = require('fs');
const os = require('os');
const path = require('path');
const { createProvider, normalize, applyLifecycle, makeRoleOf } = require('../electron/datasource');

function loadConfig() {
  try { return JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'config.json'), 'utf8')); }
  catch (_) { return {}; }
}
function loadRolesCfg() {
  try { return JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'agent-roles.json'), 'utf8')); }
  catch (_) { return {}; }
}
function firstExisting(c) { for (const x of c) { try { if (fs.existsSync(x)) return x; } catch (_) {} } return null; }
function resolveGlobalDb(given) {
  if (given) return given;
  const home = os.homedir();
  return firstExisting([
    path.join(home, '.local', 'share', 'opencode', 'opencode.db'),
    path.join(process.env.XDG_DATA_HOME || '', 'opencode', 'opencode.db'),
  ]) || path.join(home, '.local', 'share', 'opencode', 'opencode.db');
}
function resolveWatch(cfg) {
  const w = Object.assign({ mode: 'auto', globalStore: '', projectDir: '', activeWindowMs: 20000, exitWindowMs: 60000, alwaysShowLead: true }, cfg.watch || {});
  let source, label;
  if (w.mode === 'manual') { source = Object.assign({ type: 'opencode-json' }, cfg.source || {}); label = `manual:${source.type}`; }
  else if (w.mode === 'project') { const b = w.projectDir || process.cwd(); source = { type: 'opencode-db', db: resolveGlobalDb(w.globalStore), dir: b }; label = `project:${b}`; }
  else { const db = resolveGlobalDb(w.globalStore); source = { type: 'opencode-db', db }; label = `auto:${db}`; }
  return { source, label, mode: w.mode, activeWindowMs: w.activeWindowMs, exitWindowMs: w.exitWindowMs, alwaysShowLead: w.alwaysShowLead };
}

const cfg = loadConfig();
const watch = resolveWatch(cfg);
const interval = cfg.pollIntervalMs || 1500;
const provider = createProvider(watch.source);
const roleOf = makeRoleOf(loadRolesCfg());
const lifeOpts = { activeMs: watch.activeWindowMs, exitMs: watch.exitWindowMs, alwaysShowLead: watch.alwaysShowLead, roleOf };

const C = { dim: '\x1b[2m', b: '\x1b[1m', g: '\x1b[32m', y: '\x1b[33m', r: '\x1b[31m', c: '\x1b[36m', x: '\x1b[0m' };
const stateColor = (s) => ({ working: C.g, executing: C.g, researching: C.c, error: C.r, waiting: C.y, idle: C.dim }[s] || '');

console.log(`${C.b}[watch]${C.x} mode=${C.c}${watch.mode}${C.x} → ${watch.label}`);
console.log(`${C.b}[watch]${C.x} poll=${interval}ms · active<${watch.activeWindowMs}ms · exit>${watch.exitWindowMs}ms · Ctrl+C 로 종료\n`);

let last = '';
async function tick() {
  let raw = [];
  try { raw = await provider.poll(); } catch (e) { console.error(C.r + '[poll error] ' + e.message + C.x); return; }
  let workers = normalize(raw, cfg.stateMap);
  workers = applyLifecycle(workers, lifeOpts);
  workers.sort((a, b) => String(b.updatedAt).localeCompare(String(a.updatedAt)));
  const sig = JSON.stringify(workers.map((w) => w.id + w.state));
  if (sig === last) return;
  last = sig;

  const t = new Date().toTimeString().slice(0, 8);
  console.log(`${C.dim}${t}${C.x}  활성/표시 워커 ${workers.length}개`);
  workers.forEach((w) => {
    console.log(`   ${C.b}${w.name}${C.x}  ${stateColor(w.state)}${w.state}${C.x}`);
  });
  console.log('');
}
tick();
setInterval(tick, interval);
