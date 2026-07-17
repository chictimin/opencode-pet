'use strict';
const { app, BrowserWindow, ipcMain, screen } = require('electron');
const path = require('path');
const { createProvider, startPolling, makeRoleOf } = require('./datasource');

let win = null;
let stopPolling = null;

function loadConfig() {
  const fs = require('fs');
  try {
    return JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'config.json'), 'utf8'));
  } catch (_) {
    return {};
  }
}

const fs = require('fs');
const os = require('os');

function firstExisting(cands) {
  for (const c of cands) { try { if (fs.existsSync(c)) return c; } catch (_) {} }
  return null;
}

// 전역 opencode.db 자동 탐지 (mode=auto) — 모든 프로젝트 세션이 여기 모임
function resolveGlobalDb(given) {
  if (given) return given;
  const home = os.homedir();
  return firstExisting([
    path.join(home, '.local', 'share', 'opencode', 'opencode.db'),
    path.join(process.env.XDG_DATA_HOME || '', 'opencode', 'opencode.db'),
  ]) || path.join(home, '.local', 'share', 'opencode', 'opencode.db');
}

/**
 * watch 설정 → { source, activeWindowMs, hideInactive, label }
 *   auto    : 전역 저장소 폴링 + 최근성 → 프로젝트 무관 자동 감지
 *   project : <projectDir>/.omo/run-continuation 만 감시
 *   manual  : config.source 를 그대로 사용 (http/command 등 타 플랫폼)
 */
function loadRolesCfg() {
  try { return JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'agent-roles.json'), 'utf8')); }
  catch (_) { return {}; }
}

function resolveWatch(cfg) {
  const w = Object.assign(
    { mode: 'auto', globalStore: '', projectDir: '', activeWindowMs: 20000, exitWindowMs: 60000, alwaysShowLead: true },
    (cfg && cfg.watch) || {}
  );
  let source, label;
  if (w.mode === 'manual') {
    source = Object.assign({ type: 'opencode-json' }, (cfg && cfg.source) || {});
    label = `manual:${source.type}`;
  } else if (w.mode === 'project') {
    const db = resolveGlobalDb(w.globalStore);
    const base = w.projectDir || process.cwd();
    source = { type: 'opencode-db', db, dir: base };   // 해당 프로젝트 세션만
    label = `project:${base}`;
  } else { // auto — 전역 opencode.db, 프로젝트 무관
    const db = resolveGlobalDb(w.globalStore);
    source = { type: 'opencode-db', db };
    label = `auto:${db}`;
  }
  return {
    source, label, mode: w.mode,
    activeWindowMs: w.activeWindowMs, exitWindowMs: w.exitWindowMs, alwaysShowLead: w.alwaysShowLead,
  };
}

// 방은 4:3(320x240). 크롬(타이틀바 26 + 로그 60 = 86px)을 더해 창 비율 산출.
const CHROME_H = 86;
const BASE_W = 400;
const BASE_H = Math.round(BASE_W * 3 / 4) + CHROME_H;   // 스테이지 4:3 → 386
const ASPECT = BASE_W / BASE_H;

function createWindow() {
  const { workAreaSize } = screen.getPrimaryDisplay();
  const W = BASE_W, H = BASE_H;
  win = new BrowserWindow({
    width: W,
    height: H,
    x: workAreaSize.width - W - 24,
    y: workAreaSize.height - H - 24,
    minWidth: 300,
    minHeight: Math.round(300 / ASPECT),
    frame: false,
    transparent: true,
    resizable: true,
    alwaysOnTop: true,
    hasShadow: false,
    backgroundColor: '#00000000',
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: false,
    },
  });
  win.setAspectRatio(ASPECT);   // 리사이즈 시 비율 고정 → 방 비율 유지

  win.loadFile(path.join(__dirname, '..', 'src', 'index.html'));

  const cfg = loadConfig();
  const watch = resolveWatch(cfg);
  const interval = cfg.pollIntervalMs || 1500;
  const provider = createProvider(watch.source);
  const roleOf = makeRoleOf(loadRolesCfg());
  console.log('[opencode-pet] watch:', watch.mode, '→', watch.label, `(active<${watch.activeWindowMs}ms, exit>${watch.exitWindowMs}ms)`);

  win.webContents.on('did-finish-load', () => {
    win.webContents.send('meta', { mode: watch.mode, source: watch.label });
    stopPolling = startPolling(provider, {
      intervalMs: interval,
      stateMap: cfg.stateMap,
      activeMs: watch.activeWindowMs,
      exitMs: watch.exitWindowMs,
      alwaysShowLead: watch.alwaysShowLead,
      roleOf,
    }, (workers) => {
      if (win && !win.isDestroyed()) win.webContents.send('workers:update', workers);
    });
  });

  win.on('closed', () => { win = null; });
}

ipcMain.on('window:close', () => { if (win) win.close(); });
ipcMain.on('window:minimize', () => { if (win) win.minimize(); });
ipcMain.on('window:pin', (_e, pinned) => { if (win) win.setAlwaysOnTop(!!pinned); });

app.whenReady().then(createWindow);
app.on('window-all-closed', () => {
  if (stopPolling) stopPolling();
  if (process.platform !== 'darwin') app.quit();
});
app.on('activate', () => {
  if (BrowserWindow.getAllWindows().length === 0) createWindow();
});
