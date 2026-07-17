import {
  Application, Assets, Texture, Rectangle,
  AnimatedSprite, Sprite, Container, Graphics, Text,
} from '../node_modules/pixi.js/dist/pixi.min.mjs';

// ---- config ----------------------------------------------------------------
const CHAR_NAMES = [
  'sisyphus', 'junior', 'librarian', 'build', 'oracle', 'explore',
  'atlas', 'prometheus', 'metis', 'momus', 'designer',
];
const SHEETS = { idle: 2, working: 4, error: 3 };
const CELL = 32;

// 코지룸 디자인 좌표계 (cozy_room.png 크기)
const ROOM_W = 320, ROOM_H = 240;
// 펫 착석 자리: 앞 2자리는 책상(작업), 나머지는 러그/협탁(휴식)
const SEATS = [
  { x: 82,  y: 182, desk: true },   // 책상 1
  { x: 172, y: 182, desk: true },   // 책상 2
  { x: 116, y: 214 },               // 러그
  { x: 152, y: 214 },               // 러그
  { x: 188, y: 214 },               // 러그
  { x: 224, y: 214 },               // 러그
  { x: 264, y: 196 },               // 협탁 옆
  { x: 44,  y: 200 },               // 화분 옆
];
const PET_SCALE = 1.15;

// worker.state -> { sheet, speed, label, active }
const STATE_MAP = {
  working:     { sheet: 'working', speed: 0.18, label: 'typing…',   active: true },
  executing:   { sheet: 'working', speed: 0.22, label: 'running…',  active: true },
  running:     { sheet: 'working', speed: 0.22, label: 'running…',  active: true },
  build:       { sheet: 'working', speed: 0.20, label: 'building…', active: true },
  researching: { sheet: 'working', speed: 0.12, label: 'reading…',  active: true },
  error:       { sheet: 'error',   speed: 0.14, label: 'oops!',     active: true },
  failed:      { sheet: 'error',   speed: 0.14, label: 'oops!',     active: true },
  idle:        { sheet: 'idle',    speed: 0.05, label: 'idle',      active: false },
  waiting:     { sheet: 'idle',    speed: 0.05, label: 'waiting…',  active: false },
};
function mapState(s) { return STATE_MAP[(s || 'idle').toLowerCase()] || STATE_MAP.idle; }

// agent-roles.json (에이전트명 → 역할 → 캐릭터). 로드 실패 시 내장 기본값 사용.
let ROLES = {
  roleToChar: {
    planner: 'prometheus', consultant: 'metis', reviewer: 'momus',
    orchestrator: 'atlas', lead: 'sisyphus', executor: 'junior',
    builder: 'build', architect: 'oracle', explorer: 'explore',
    researcher: 'librarian', designer: 'designer',
  },
  agentToRole: {
    prometheus: 'planner', metis: 'consultant', momus: 'reviewer', atlas: 'orchestrator',
    'sisyphus-junior': 'executor', sisyphus: 'lead', junior: 'executor',
    hephaestus: 'builder', oracle: 'architect', explore: 'explorer',
    librarian: 'researcher', 'visual-engineering': 'designer', frontend: 'designer',
    'multimodal-looker': 'researcher', 'background-task': 'executor', build: 'builder',
  },
  fallbackRole: 'executor',
};

async function loadRoles() {
  try {
    const r = await fetch('../agent-roles.json');
    if (!r.ok) return;
    const j = await r.json();
    if (j.roleToChar) ROLES.roleToChar = j.roleToChar;
    if (j.agentToRole) ROLES.agentToRole = j.agentToRole;
    if (j.fallbackRole) ROLES.fallbackRole = j.fallbackRole;
  } catch (_) { /* 기본값 유지 */ }
}

// 에이전트명 → 역할: agentToRole 키를 부분일치, 더 구체적인(긴) 키 우선
function roleOf(name) {
  const n = String(name || '').toLowerCase();
  const keys = Object.keys(ROLES.agentToRole).sort((a, b) => b.length - a.length);
  for (const k of keys) if (n.includes(k)) return ROLES.agentToRole[k];
  return ROLES.fallbackRole;
}

function pickChar(worker) {
  const role = roleOf(worker.name);
  const char = ROLES.roleToChar[role];
  if (char && CHAR_NAMES.includes(char)) return char;
  let h = 0;
  for (let i = 0; i < worker.id.length; i++) h = (h * 31 + worker.id.charCodeAt(i)) >>> 0;
  return CHAR_NAMES[h % CHAR_NAMES.length];
}

// ---- pixi setup ------------------------------------------------------------
const stageEl = document.getElementById('stage');
const logEl = document.getElementById('log');
const app = new Application();

const anims = {};
const envTex = {};

function showError(msg) {
  const d = document.createElement('div');
  d.style.cssText = 'position:absolute;inset:0;padding:10px;color:#b23;font:11px monospace;white-space:pre-wrap;overflow:auto;z-index:99';
  d.textContent = 'renderer error:\n' + msg;
  stageEl.appendChild(d);
}
window.addEventListener('error', (e) => showError(e.message + '\n' + (e.error && e.error.stack || '')));
window.addEventListener('unhandledrejection', (e) => showError('promise: ' + (e.reason && (e.reason.stack || e.reason.message) || e.reason)));

async function loadAssets() {
  for (const name of CHAR_NAMES) {
    anims[name] = {};
    for (const [sheet, count] of Object.entries(SHEETS)) {
      const base = await Assets.load(`../assets/sprites/characters/${name}_${sheet}.png`);
      base.source.scaleMode = 'nearest';
      const frames = [];
      for (let i = 0; i < count; i++) {
        frames.push(new Texture({ source: base.source, frame: new Rectangle(i * CELL, 0, CELL, CELL) }));
      }
      anims[name][sheet] = frames;
    }
  }
  const room = await Assets.load('../assets/sprites/env/cozy_room.png');
  room.source.scaleMode = 'nearest';
  envTex.cozy_room = room;
}

// ---- room scene ------------------------------------------------------------
let roomLayer, petLayer, overlayLayer, roomScale = 1;

function buildRoom() {
  if (!roomLayer) {
    roomLayer = new Container();
    const bg = new Sprite(envTex.cozy_room);
    bg.width = ROOM_W; bg.height = ROOM_H; bg.roundPixels = true;
    roomLayer.addChild(bg);
    petLayer = new Container();
    roomLayer.addChild(petLayer);
    app.stage.addChild(roomLayer);
    overlayLayer = new Container();     // 텍스트는 화면 스케일로(선명)
    app.stage.addChild(overlayLayer);
  }
  layoutRoom();
}

function layoutRoom() {
  // 스테이지 실제 픽셀 크기에서 직접 계산 (app.screen 은 초기에 부정확할 수 있음)
  const W = stageEl.clientWidth, H = stageEl.clientHeight;
  if (!W || !H) return;
  if (app.renderer.width !== W || app.renderer.height !== H) app.renderer.resize(W, H);
  const s = Math.min(W / ROOM_W, H / ROOM_H);   // letterbox: 항상 창 안에 들어옴
  roomScale = s;
  roomLayer.scale.set(s);
  roomLayer.x = Math.round((W - ROOM_W * s) / 2); // 가로 중앙
  roomLayer.y = 0;                                // 위에 딱 붙임(상단 여백 제거) — 남는 세로 여백은 아래로
  for (const ent of entities.values()) positionOverlay(ent);
}

function toScreen(rx, ry) {
  return { x: roomLayer.x + rx * roomScale, y: roomLayer.y + ry * roomScale };
}

// ---- entities --------------------------------------------------------------
const entities = new Map();
const lastState = new Map();

function makeEntity(char, seat) {
  const anim = new AnimatedSprite(anims[char].idle);
  anim.anchor.set(0.5, 1);
  anim.scale.set(PET_SCALE);
  anim.animationSpeed = 0.05;
  anim.roundPixels = true;
  anim.x = seat.x; anim.y = seat.y;
  anim.play();
  petLayer.addChild(anim);

  const label = new Text({ text: '', style: { fontFamily: 'monospace', fontSize: 10, fill: 0x6b4f34, fontWeight: 'bold' } });
  label.anchor.set(0.5, 0);
  overlayLayer.addChild(label);

  const bubble = new Container();
  const bg = new Graphics();
  const btxt = new Text({ text: '', style: { fontFamily: 'monospace', fontSize: 10, fill: 0x6b4f34 } });
  btxt.anchor.set(0.5, 0.5);
  bubble.addChild(bg); bubble.addChild(btxt);
  bubble.visible = false;
  overlayLayer.addChild(bubble);

  const zzz = new Text({ text: 'z z z', style: { fontFamily: 'monospace', fontSize: 9, fill: 0x9c8564 } });
  zzz.anchor.set(0.5, 1); zzz.visible = false;
  overlayLayer.addChild(zzz);

  return { anim, label, bubble, bg, btxt, zzz, char, seat };
}

function drawBubble(ent, text) {
  ent.btxt.text = text;
  const w = Math.max(30, ent.btxt.width + 12), h = 17;
  ent.bg.clear();
  ent.bg.roundRect(-w / 2, -h / 2, w, h, 6).fill(0xfff8ec).stroke({ width: 1, color: 0x8a6a45 });
  ent.bg.moveTo(-4, h / 2).lineTo(4, h / 2).lineTo(0, h / 2 + 5).lineTo(-4, h / 2).fill(0xfff8ec);
  ent.btxt.position.set(0, 0);
}

function positionOverlay(ent) {
  const foot = toScreen(ent.seat.x, ent.seat.y);
  const headY = ent.seat.y - CELL * PET_SCALE;
  const head = toScreen(ent.seat.x, headY);
  ent.label.position.set(foot.x, foot.y + 2);
  ent.bubble.position.set(head.x, head.y - 6);
  ent.zzz.position.set(head.x + 10, head.y);
}

function setState(ent, char, state) {
  const m = mapState(state);
  ent.anim.textures = anims[char][m.sheet];
  ent.anim.animationSpeed = m.speed;
  ent.anim.gotoAndPlay(0);
  if (m.active) {
    drawBubble(ent, m.label);
    ent.bubble.visible = true;
    ent.zzz.visible = false;
  } else {
    ent.bubble.visible = false;
    ent.zzz.visible = true;   // 쉬는 중엔 zzz
  }
}

// ---- render workers --------------------------------------------------------
let currentWorkers = [];
function renderWorkers(workers) {
  currentWorkers = workers || [];
  const list = currentWorkers.slice(0, SEATS.length);
  const seen = new Set();

  list.forEach((w, i) => {
    seen.add(w.id);
    const char = pickChar(w);
    const seat = SEATS[i];
    let ent = entities.get(w.id);
    if (!ent || ent.char !== char) {
      if (ent) destroyEntity(ent);
      ent = makeEntity(char, seat);
      entities.set(w.id, ent);
      lastState.set(w.id, null);
    }
    ent.seat = seat;
    ent.anim.x = seat.x; ent.anim.y = seat.y;
    ent.label.text = w.name.length > 14 ? w.name.slice(0, 13) + '…' : w.name;
    positionOverlay(ent);

    const key = char + ':' + w.state;
    if (lastState.get(w.id) !== key) {
      setState(ent, char, w.state);
      pushLog(w.name, w.state);
      lastState.set(w.id, key);
    }
  });

  for (const [id, ent] of entities) {
    if (!seen.has(id)) { destroyEntity(ent); entities.delete(id); lastState.delete(id); }
  }
}

function destroyEntity(ent) {
  ent.anim.destroy();
  ent.label.destroy(); ent.bubble.destroy({ children: true }); ent.zzz.destroy();
}

// ---- activity log ----------------------------------------------------------
const logRows = [];
function pushLog(name, state) {
  const t = new Date().toTimeString().slice(0, 8);
  const cls = /error|fail/i.test(state) ? 's-error'
    : /work|exec|run|build|research/i.test(state) ? 's-working' : '';
  logRows.unshift(`<div class="row"><span class="t">${t}</span> <span class="n">${name}</span> · <span class="${cls}">${state}</span></div>`);
  if (logRows.length > 10) logRows.pop();
  logEl.innerHTML = logRows.join('');
}

// ---- data sources ----------------------------------------------------------
let realWorkers = [];
let demo = false;
let demoTimer = null;
const DEMO_STATES = ['working', 'idle', 'researching', 'error', 'executing', 'waiting'];
function startDemo() {
  const base = [
    { id: 'demo:sisyphus', session: 'ses_demo', name: 'Sisyphus - ultraworker' },
    { id: 'demo:atlas',    session: 'ses_demo', name: 'Atlas' },
    { id: 'demo:junior',   session: 'ses_demo', name: 'Sisyphus-Junior' },
    { id: 'demo:prometheus', session: 'ses_demo', name: 'Prometheus' },
    { id: 'demo:oracle',   session: 'ses_demo', name: 'Oracle' },
    { id: 'demo:librarian',session: 'ses_demo', name: 'librarian' },
    { id: 'demo:explore',  session: 'ses_demo', name: 'Explore' },
    { id: 'demo:looker',   session: 'ses_demo', name: 'multimodal-looker' },
  ];
  let step = 0;
  const roll = () => {
    renderWorkers(base.map((b, i) => ({ ...b, state: DEMO_STATES[(step + i) % DEMO_STATES.length] })));
    step++;
  };
  roll();
  demoTimer = setInterval(roll, 2500);
}
function stopDemo() {
  if (demoTimer) clearInterval(demoTimer);
  demoTimer = null;
  renderWorkers(realWorkers);
}

// ---- ambient (zzz bob) -----------------------------------------------------
function ambient(ticker) {
  const t = performance.now() / 400;
  let i = 0;
  for (const ent of entities.values()) {
    if (ent.zzz.visible) { ent.zzz.y += Math.sin(t + i) * 0.15; ent.zzz.alpha = 0.5 + 0.4 * (0.5 + 0.5 * Math.sin(t + i)); }
    i++;
  }
}

// ---- boot ------------------------------------------------------------------
async function boot() {
  await app.init({
    background: 0x000000, backgroundAlpha: 0, antialias: false,
    resolution: window.devicePixelRatio || 1, autoDensity: true,
  });
  stageEl.appendChild(app.canvas);

  await loadRoles();
  await loadAssets();
  buildRoom();               // layoutRoom() 이 stageEl 기준으로 리사이즈+배치까지 처리
  app.ticker.add(ambient);

  // 초기/리사이즈 모두 처리 (ResizeObserver 는 관찰 시작 시 1회 즉시 발화)
  const ro = new ResizeObserver(() => layoutRoom());
  ro.observe(stageEl);

  if (window.petAPI) {
    window.petAPI.onWorkers((workers) => { realWorkers = workers; if (!demo) renderWorkers(workers); });
    window.petAPI.onMeta((meta) => console.log('[pet] watch:', meta.mode, '→', meta.source));
  } else {
    demo = true; document.getElementById('demoToggle').checked = true; startDemo();
  }

  document.getElementById('demoToggle').addEventListener('change', (e) => {
    demo = e.target.checked;
    if (demo) startDemo(); else stopDemo();
  });
  const pin = document.getElementById('pinBtn');
  pin.classList.add('active');
  pin.addEventListener('click', () => {
    const on = !pin.classList.contains('active');
    pin.classList.toggle('active', on);
    window.petAPI && window.petAPI.setPin(on);
  });
  document.getElementById('minBtn').addEventListener('click', () => window.petAPI && window.petAPI.minimize());
  document.getElementById('closeBtn').addEventListener('click', () => window.petAPI && window.petAPI.close());
}

boot().catch((e) => showError((e && (e.stack || e.message)) || String(e)));
