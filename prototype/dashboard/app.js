// TimeFold prototype dashboard.
// ADR 0002: GTS, all tubes share synopsis ratio k: S_j = floor(S_j^MO * k + 0.5)
// ADR 0003: blending = average of objects whose mask covers the pixel; no mask -> background
// ADR 0004: per synopsis frame, background of the period with the largest object area
// ADR 0007: filters (category, colour, direction, size, ROI) and click -> info + original clip
"use strict";

const COLOR_SWATCH = ["#111", "#f4f4f4", "#888", "#d33", "#f80", "#ec0", "#3a3", "#36c", "#83c", "#f8b", "#853"];

const S = {
  man: null, tubes: [], W: 0, H: 0, fps: 30,
  k: 1, t: 0, playing: true, speed: 1, showLabels: true,
  filters: { category: new Set(), color: new Set(), direction: new Set(), size: new Set(), roi: null },
  selected: null, lastPick: null, roiMode: false, drag: null,
};

const SIZE_LABELS = ["小", "中小", "中大", "大"];
const filterItems = {};

const $ = (id) => document.getElementById(id);

async function loadJSON(p) { const r = await fetch(p); if (!r.ok) throw new Error(p); return r.json(); }
async function loadBitmap(p) {
  const b = await (await fetch(p)).blob();
  return createImageBitmap(b, { premultiplyAlpha: "none", colorSpaceConversion: "none" });
}

// ---------------- WebGL ----------------
let gl, progAccum, progComp, quadBuf, accumTex, accumFbo, floatOK;

function compile(vs, fs) {
  const mk = (type, src) => {
    const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
    return s;
  };
  const p = gl.createProgram();
  gl.attachShader(p, mk(gl.VERTEX_SHADER, vs)); gl.attachShader(p, mk(gl.FRAGMENT_SHADER, fs));
  gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
  return p;
}

const VS_ACCUM = `#version 300 es
in vec2 a_pos;
uniform vec4 u_dst; uniform vec4 u_src; uniform vec2 u_texSize; uniform vec2 u_video;
out vec2 v_uv;
void main() {
  vec2 p = u_dst.xy + a_pos * u_dst.zw;
  gl_Position = vec4(p.x / u_video.x * 2.0 - 1.0, 1.0 - p.y / u_video.y * 2.0, 0.0, 1.0);
  v_uv = (u_src.xy + a_pos * u_src.zw) / u_texSize;
}`;
const FS_ACCUM = `#version 300 es
precision highp float;
in vec2 v_uv; uniform sampler2D u_tex; uniform float u_weight;
out vec4 o;
void main() {
  vec4 c = texture(u_tex, v_uv);
  float a = c.a * u_weight;
  o = vec4(c.rgb * a, a);
}`;
const VS_FULL = `#version 300 es
in vec2 a_pos; out vec2 v_uv;
void main() { v_uv = a_pos; gl_Position = vec4(a_pos * 2.0 - 1.0, 0.0, 1.0); }`;
const FS_COMP = `#version 300 es
precision highp float;
in vec2 v_uv; uniform sampler2D u_acc; uniform sampler2D u_bg0; uniform sampler2D u_bg1; uniform float u_mix;
out vec4 o;
void main() {
  vec4 acc = texture(u_acc, v_uv);
  vec2 buv = vec2(v_uv.x, 1.0 - v_uv.y);
  vec3 bg = mix(texture(u_bg0, buv).rgb, texture(u_bg1, buv).rgb, u_mix);
  float n = acc.a;
  vec3 col = n > 0.001 ? acc.rgb / n : bg;      // ADR 0003: average over covering masks
  o = vec4(mix(bg, col, clamp(n, 0.0, 1.0)), 1.0);
}`;

function makeTexture(src) {
  const tex = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D, tex);
  gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
  gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, src);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  return tex;
}

function initGL(canvas) {
  gl = canvas.getContext("webgl2", { premultipliedAlpha: false, antialias: false });
  if (!gl) throw new Error("WebGL2 not supported");
  floatOK = !!gl.getExtension("EXT_color_buffer_float");
  progAccum = compile(VS_ACCUM, FS_ACCUM);
  progComp = compile(VS_FULL, FS_COMP);
  quadBuf = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, quadBuf);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([0, 0, 1, 0, 0, 1, 1, 1]), gl.STATIC_DRAW);
  accumTex = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D, accumTex);
  gl.texImage2D(gl.TEXTURE_2D, 0, floatOK ? gl.RGBA16F : gl.RGBA, S.W, S.H, 0, gl.RGBA,
    floatOK ? gl.HALF_FLOAT : gl.UNSIGNED_BYTE, null);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
  accumFbo = gl.createFramebuffer();
  gl.bindFramebuffer(gl.FRAMEBUFFER, accumFbo);
  gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, accumTex, 0);
  gl.bindFramebuffer(gl.FRAMEBUFFER, null);
}

function bindQuad(prog) {
  const loc = gl.getAttribLocation(prog, "a_pos");
  gl.bindBuffer(gl.ARRAY_BUFFER, quadBuf);
  gl.enableVertexAttribArray(loc);
  gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
}

// ---------------- data ----------------
async function load() {
  S.man = await loadJSON("asset/manifest.json");
  const idx = await loadJSON("asset/tubes/index.json");
  S.colors = idx.colors; S.directions = idx.directions;
  S.W = S.man.source.width; S.H = S.man.source.height; S.fps = S.man.source.fps;
  S.tau0 = S.man.arrangement.tau0; S.tauEnd = S.man.arrangement.tau_end;
  const name = S.man.source.path.split("/").pop();
  $("source-info").textContent = `${name} · ${S.W}×${S.H} · ${fmtTime(S.man.source.frames)} 原始影片`;
  $("source-info").title = `${name}｜${S.man.source.frames} 幀｜${idx.tubes.length} 個 Tube｜τ0=${S.tau0}｜τ_end=${S.tauEnd}`;
  for (const c of ["gl", "overlay"]) { $(c).width = S.W; $(c).height = S.H; }
  console.log("tf: manifest ok"); initGL($("gl")); console.log("tf: gl ok float=" + floatOK);
  S.bg = [];
  for (const p of S.man.background_periods) S.bg.push(makeTexture(await loadBitmap("asset/" + p.image)));
  console.log("tf: bg ok");
  S.tubes = await Promise.all(idx.tubes.map(async (t) => {
    const detail = await loadJSON(`asset/tubes/${String(t.id).padStart(4, "0")}.json`);
    const bitmaps = await Promise.all(t.atlas.map((a) => loadBitmap("asset/tubes/" + a.file)));
    const pick = bitmaps.map((bm) => {           // CPU copy for click picking (mask alpha)
      const c = new OffscreenCanvas(bm.width, bm.height); const x = c.getContext("2d");
      x.drawImage(bm, 0, 0); return x.getImageData(0, 0, bm.width, bm.height);
    });
    const byRel = new Map();
    for (const o of detail.frames) {
      const r = o.frame - t.start_frame;
      if (!byRel.has(r)) byRel.set(r, []);
      byRel.get(r).push(o);
    }
    return { ...t, frames: detail.frames, byRel, tex: bitmaps.map(makeTexture), pages: t.atlas, pick };
  }));
  $("loading").classList.add("loaded");
}

// ---------------- GTS + filters ----------------
const startOf = (tb) => Math.floor(tb.s_mo * S.k + 0.5);       // ADR 0002

function matches(tb) {
  const f = S.filters, a = tb.attributes;
  if (f.category.size && !f.category.has(a.category)) return false;
  if (f.color.size && !f.color.has(a.color)) return false;
  if (f.direction.size && !f.direction.has(a.direction)) return false;
  if (f.size.size && !f.size.has(a.size_level)) return false;
  if (f.roi) {                                                   // ADR 0007: centre ever inside ROI
    const r = f.roi;
    if (!tb.frames.some((o) => { const cx = (o.bbox[0] + o.bbox[2]) / 2, cy = (o.bbox[1] + o.bbox[3]) / 2;
      return cx >= r.x0 && cx <= r.x1 && cy >= r.y0 && cy <= r.y1; })) return false;
  }
  return true;
}

function visibleTubes() { return S.tubes.filter(matches); }
function duration() {
  const v = visibleTubes();
  return v.length ? Math.max(...v.map((tb) => startOf(tb) + tb.length)) : 1;
}

function objectsAt(frame) {
  const out = [];
  for (const tb of visibleTubes()) {
    const rel = frame - startOf(tb);
    const objs = tb.byRel.get(rel);
    if (objs) for (const o of objs) out.push({ tb, o });
  }
  return out;
}

// ---------------- render ----------------
let bgState = { cur: 0, prev: 0, mix: 1 };

function chooseBackground(objs) {               // ADR 0004: majority by object area, crossfade
  if (S.bg.length < 2) return { b0: 0, b1: 0, mix: 0 };
  const area = new Map();
  for (const { tb, o } of objs) area.set(tb.background_period, (area.get(tb.background_period) || 0) + o.area);
  let best = bgState.cur, bestA = -1;
  for (const [p, a] of area) if (a > bestA) { best = p; bestA = a; }
  if (best !== bgState.cur) bgState = { prev: bgState.cur, cur: best, mix: 0 };
  bgState.mix = Math.min(1, bgState.mix + 0.08);
  return { b0: bgState.prev, b1: bgState.cur, mix: bgState.mix };
}

function render() {
  const frame = Math.floor(S.t);
  const objs = objectsAt(frame);
  gl.bindFramebuffer(gl.FRAMEBUFFER, accumFbo);
  gl.viewport(0, 0, S.W, S.H);
  gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
  gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE);
  gl.useProgram(progAccum); bindQuad(progAccum);
  const u = (n) => gl.getUniformLocation(progAccum, n);
  gl.uniform2f(u("u_video"), S.W, S.H);
  for (const { tb, o } of objs) {
    const page = tb.pages[o.page];
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, tb.tex[o.page]);
    gl.uniform1i(u("u_tex"), 0);
    gl.uniform4f(u("u_dst"), o.bbox[0], o.bbox[1], o.atlas[2], o.atlas[3]);
    gl.uniform4f(u("u_src"), o.atlas[0], o.atlas[1], o.atlas[2], o.atlas[3]);
    gl.uniform2f(u("u_texSize"), page.width, page.height);
    gl.uniform1f(u("u_weight"), S.selected && S.selected !== tb ? 0.3 : 1.0);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  }
  gl.disable(gl.BLEND);
  gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  gl.viewport(0, 0, S.W, S.H);
  gl.useProgram(progComp); bindQuad(progComp);
  const c = (n) => gl.getUniformLocation(progComp, n);
  const bg = chooseBackground(objs);
  gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, accumTex); gl.uniform1i(c("u_acc"), 0);
  gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, S.bg[bg.b0]); gl.uniform1i(c("u_bg0"), 1);
  gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, S.bg[bg.b1]); gl.uniform1i(c("u_bg1"), 2);
  gl.uniform1f(c("u_mix"), bg.mix);
  gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  drawOverlay(objs);
}

function fmtTime(frame) {
  const s = frame / S.fps, m = Math.floor(s / 60);
  return `${m}:${(s - m * 60).toFixed(1).padStart(4, "0")}`;
}

function fmtLength(frame) {
  const seconds = frame / S.fps;
  return seconds >= 60 ? fmtTime(frame) : `${seconds.toFixed(1)} 秒`;
}

function drawOverlay(objs) {
  const ctx = $("overlay").getContext("2d");
  ctx.clearRect(0, 0, S.W, S.H);
  ctx.font = "bold 13px -apple-system, sans-serif";
  if (S.showLabels) {
    const seen = new Set();
    for (const { tb, o } of objs) {
      if (seen.has(tb)) continue; seen.add(tb);
      if (S.selected && S.selected !== tb) continue;
      const txt = fmtTime(o.frame);
      const x = o.bbox[0], y = Math.max(14, o.bbox[1] - 3);
      ctx.fillStyle = "rgba(0,0,0,.55)"; ctx.fillRect(x - 2, y - 13, ctx.measureText(txt).width + 4, 16);
      ctx.fillStyle = "#fff"; ctx.fillText(txt, x, y);
    }
  }
  if (S.selected) {
    for (const { tb, o } of objs) if (tb === S.selected) {
      ctx.strokeStyle = "#f2b134"; ctx.lineWidth = 2;
      ctx.strokeRect(o.bbox[0] - 2, o.bbox[1] - 2, o.bbox[2] - o.bbox[0] + 4, o.bbox[3] - o.bbox[1] + 4);
    }
  }
  const r = S.drag || S.filters.roi;
  if (r) {
    ctx.strokeStyle = "#4fc3f7"; ctx.setLineDash([6, 4]); ctx.lineWidth = 2;
    ctx.strokeRect(r.x0, r.y0, r.x1 - r.x0, r.y1 - r.y0); ctx.setLineDash([]);
  }
}

// ---------------- loop ----------------
let lastTs = null;
function tick(ts) {
  const dur = duration();
  if (S.playing && lastTs !== null) {
    S.t += ((ts - lastTs) / 1000) * S.fps * S.speed;
    if (S.t >= dur) S.t = 0;
  }
  lastTs = ts;
  if (S.t >= dur) S.t = 0;
  render();
  updateTransport(dur);
  requestAnimationFrame(tick);
}

function updateTransport(dur = duration()) {
  const frame = Math.floor(S.t);
  $("scrub").max = Math.max(0, dur - 1);
  $("scrub").value = Math.min(frame, dur - 1);
  $("clock").textContent = `${fmtTime(frame)} / ${fmtTime(dur)}`;
  $("frame-count").textContent = `第 ${frame + 1} / ${dur} 幀`;
}

// ---------------- UI ----------------
function chips(id, group, items, set, onChange) {
  filterItems[group] = items;
  const box = $(id); box.innerHTML = "";
  for (const it of items) {
    const el = document.createElement("button");
    el.type = "button";
    el.className = "chip";
    el.dataset.group = group;
    el.dataset.value = String(it.value);
    el.setAttribute("aria-pressed", "false");
    el.innerHTML = (it.swatch ? `<span class="sw" style="background:${it.swatch}"></span>` : "") + it.label;
    el.onclick = () => { set.has(it.value) ? set.delete(it.value) : set.add(it.value);
      syncChips(); onChange(); };
    box.appendChild(el);
  }
}

function syncChips() {
  document.querySelectorAll(".chip").forEach((el) => {
    const group = el.dataset.group;
    const value = ["color", "direction", "size"].includes(group) ? +el.dataset.value : el.dataset.value;
    const on = S.filters[group].has(value);
    el.classList.toggle("on", on);
    el.setAttribute("aria-pressed", String(on));
  });
}

function activeFilterCount() {
  const f = S.filters;
  return f.category.size + f.color.size + f.direction.size + f.size.size + (f.roi ? 1 : 0);
}

function updateActiveFilters() {
  const box = $("active-filters");
  box.innerHTML = "";
  const add = (label, remove) => {
    const el = document.createElement("button");
    el.type = "button"; el.className = "active-tag"; el.textContent = label;
    el.title = `移除「${label}」條件`;
    el.onclick = () => { remove(); syncChips(); updateCounts(); };
    box.appendChild(el);
  };
  for (const group of ["category", "color", "direction", "size"]) {
    const label = { category: "類別", color: "顏色", direction: "方向", size: "大小" }[group];
    const items = filterItems[group] || [];
    for (const value of S.filters[group]) {
      const item = items.find((it) => it.value === value);
      add(`${label}：${item ? item.label : value}`, () => S.filters[group].delete(value));
    }
  }
  if (S.filters.roi) add("ROI 區域", clearRoi);
  if (!box.children.length) box.innerHTML = '<span class="empty-filter">尚未套用條件</span>';
}

function updateCounts() {
  const n = visibleTubes().length;
  const conditions = activeFilterCount();
  $("match-count").textContent = `${n} / ${S.tubes.length}`;
  $("match-detail").textContent = conditions ? `個 Tube｜已套用 ${conditions} 個條件` : "個 Tube｜顯示全部";
  $("viewer-status").textContent = conditions ? `${n} 個 Tube 符合篩選` : `顯示全部 ${n} 個 Tube`;
  $("reset").disabled = conditions === 0;
  $("roi-clear").disabled = !S.filters.roi;
  updateActiveFilters();
  if (S.selected && !matches(S.selected)) closeInfo();
  if (S.t >= duration()) S.t = 0;
  updateRatio();
}

function updateRatio() {
  const dur = duration();
  const sourceFrames = S.man ? S.man.source.frames : dur;
  const saving = Math.max(0, Math.round((1 - dur / sourceFrames) * 100));
  const pct = Math.round(S.k * 100);
  $("ratio-value").textContent = pct === 0 ? "0% 最密" : pct === 100 ? "100% 最疏" : `${pct}% 疏`;
  $("ratio-info").innerHTML = `<span>目前濃縮 <strong>${fmtLength(dur)}</strong></span><span>相較原始縮短 <strong>${saving}%</strong></span><span>比例 <strong>k = ${S.k.toFixed(2)}</strong></span>`;
  if (S.man) {
    $("metric-source").textContent = fmtLength(sourceFrames);
    $("metric-synopsis").textContent = fmtLength(dur);
    $("metric-saving").textContent = `${saving}%`;
    $("metric-tubes").textContent = `${visibleTubes().length} / ${S.tubes.length}`;
  }
  updateTransport(dur);
}

function toVideo(ev) {
  const r = $("overlay").getBoundingClientRect();
  return { x: (ev.clientX - r.left) / r.width * S.W, y: (ev.clientY - r.top) / r.height * S.H };
}

function setRoiMode(on) {
  S.roiMode = on;
  if (!on) S.drag = null;
  $("roi-btn").classList.toggle("active", on);
  $("roi-btn").setAttribute("aria-pressed", String(on));
  $("roi-btn").innerHTML = on ? '<span aria-hidden="true">×</span> 取消框選' : '<span aria-hidden="true">⌗</span> 框選 ROI';
  $("roi-banner").hidden = !on;
  $("overlay").classList.toggle("roi-cursor", on);
}

function clearRoi() {
  S.filters.roi = null;
  $("roi-info").textContent = "尚未框選";
  $("roi-clear").disabled = true;
}

function pickAt(p) {                              // ADR 0007: mask under click, smallest area, cycle
  const hits = [];
  for (const { tb, o } of objectsAt(Math.floor(S.t))) {
    if (p.x < o.bbox[0] || p.x > o.bbox[0] + o.atlas[2] - 1 || p.y < o.bbox[1] || p.y > o.bbox[1] + o.atlas[3] - 1) continue;
    const img = tb.pick[o.page];
    const ax = o.atlas[0] + Math.floor(p.x - o.bbox[0]), ay = o.atlas[1] + Math.floor(p.y - o.bbox[1]);
    if (img.data[(ay * img.width + ax) * 4 + 3] > 127) hits.push({ tb, area: o.area });
  }
  if (!hits.length) return null;
  hits.sort((a, b) => a.area - b.area);
  const same = S.lastPick && Math.hypot(S.lastPick.x - p.x, S.lastPick.y - p.y) < 6;
  let i = 0;
  if (same) { const j = hits.findIndex((h) => h.tb === S.selected); i = j >= 0 ? (j + 1) % hits.length : 0; }
  S.lastPick = p;
  return hits[i].tb;
}

function showInfo(tb) {
  if (!tb) return;
  setPlaying(false);
  S.selected = tb;
  const a = tb.attributes;
  $("info").hidden = false;
  $("empty-info").hidden = true;
  $("info-id").textContent = `#${tb.id}`;
  const available = visibleTubes();
  const position = available.indexOf(tb);
  $("tube-position").textContent = position >= 0 ? `${position + 1} / ${available.length}` : "—";
  $("tube-prev").disabled = available.length < 2;
  $("tube-next").disabled = available.length < 2;
  const rows = [
    ["原始時間", `${fmtTime(tb.start_frame)} – ${fmtTime(tb.end_frame)}`],
    ["長度", `${tb.length} 幀（${(tb.length / S.fps).toFixed(1)} 秒）`],
    ["類別", a.category],
    ["顏色", S.colors[a.color]],
    ["方向", a.direction === null ? "（幾乎沒有移動）" : S.directions[a.direction]],
    ["大小", SIZE_LABELS[a.size_level]],
    ["濃縮位置", `第 ${startOf(tb) + 1} 幀開始`],
  ];
  $("info-list").innerHTML = rows.map(([k, v]) => `<dt>${k}</dt><dd>${v}</dd>`).join("");
  const v = $("clip");
  const t0 = Math.max(0, tb.start_frame / S.fps - 2), t1 = tb.end_frame / S.fps + 2;
  $("clip-range").textContent = `${fmtTime(t0 * S.fps)} – ${fmtTime(t1 * S.fps)}`;
  if (!v.src) v.src = "asset/preview/source.mp4";
  v.ontimeupdate = () => { if (v.currentTime >= t1) v.currentTime = t0; };
  const start = () => { v.currentTime = t0; v.play().catch(() => {}); };
  if (v.readyState >= 1) start(); else v.onloadedmetadata = start;
}

function closeInfo() {
  S.selected = null;
  $("info").hidden = true;
  $("empty-info").hidden = false;
  $("clip").pause();
}

function stepSelected(offset) {
  const available = visibleTubes();
  if (!available.length) return;
  const current = Math.max(0, available.indexOf(S.selected));
  showInfo(available[(current + offset + available.length) % available.length]);
}

function setPlaying(on) {
  S.playing = on;
  $("play").textContent = on ? "Ⅱ" : "▶";
  $("play").setAttribute("aria-label", on ? "暫停" : "播放");
}

let toastTimer;
function showToast(message) {
  const toast = $("toast");
  toast.textContent = message; toast.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { toast.hidden = true; }, 1800);
}

function bindUI() {
  $("play").onclick = () => setPlaying(!S.playing);
  $("scrub").oninput = (e) => { S.t = +e.target.value; updateTransport(); };
  $("speed").onchange = (e) => { S.speed = +e.target.value; };
  $("ratio").oninput = (e) => {
    S.k = +e.target.value / 1000; updateRatio();
    if (S.selected) $("info-list").lastElementChild.textContent = `第 ${startOf(S.selected) + 1} 幀開始`;
  };
  $("labels").onchange = (e) => { S.showLabels = e.target.checked; };
  const f = S.filters;
  const cats = [...new Set(S.tubes.map((t) => t.attributes.category))];
  chips("f-category", "category", cats.map((c) => ({ label: c, value: c })), f.category, updateCounts);
  chips("f-color", "color", S.colors.map((c, i) => ({ label: c, value: i, swatch: COLOR_SWATCH[i] })), f.color, updateCounts);
  chips("f-direction", "direction", S.directions.map((d, i) => ({ label: d, value: i })), f.direction, updateCounts);
  chips("f-size", "size", SIZE_LABELS.map((d, i) => ({ label: d, value: i })), f.size, updateCounts);
  $("reset").onclick = () => {
    for (const k of ["category", "color", "direction", "size"]) f[k].clear();
    clearRoi(); setRoiMode(false); syncChips();
    updateCounts();
  };
  $("roi-btn").onclick = () => setRoiMode(!S.roiMode);
  $("roi-cancel").onclick = () => setRoiMode(false);
  $("roi-clear").onclick = () => { clearRoi(); updateCounts(); };
  $("info-close").onclick = closeInfo;
  $("tube-prev").onclick = () => stepSelected(-1);
  $("tube-next").onclick = () => stepSelected(1);
  const ov = $("overlay");
  ov.onpointerdown = (e) => {
    if (S.roiMode) {
      const p = toVideo(e);
      S.drag = { x0: p.x, y0: p.y, x1: p.x, y1: p.y, ox: p.x, oy: p.y };
      ov.setPointerCapture(e.pointerId);
    }
  };
  ov.onpointermove = (e) => {
    if (!S.drag) return; const p = toVideo(e), d = S.drag;
    Object.assign(d, { x0: Math.min(d.ox, p.x), y0: Math.min(d.oy, p.y), x1: Math.max(d.ox, p.x), y1: Math.max(d.oy, p.y) });
  };
  ov.onpointerup = (e) => {
    if (S.drag) {
      const d = S.drag; S.drag = null;
      if (d.x1 - d.x0 > 4 && d.y1 - d.y0 > 4) {
        f.roi = { x0: d.x0, y0: d.y0, x1: d.x1, y1: d.y1 };
        $("roi-info").textContent = `已框選 ${Math.round(d.x1 - d.x0)} × ${Math.round(d.y1 - d.y0)} px`;
        setRoiMode(false); updateCounts(); showToast("ROI 篩選已套用");
      } else {
        showToast("請拖曳出較大的框選範圍");
      }
      return;
    }
    if (S.roiMode) return;
    const tb = pickAt(toVideo(e));
    if (tb) showInfo(tb); else closeInfo();
  };
  ov.onpointercancel = () => { S.drag = null; };
  document.addEventListener("keydown", (e) => {
    const tag = e.target.tagName;
    if (["INPUT", "SELECT", "BUTTON", "VIDEO", "TEXTAREA"].includes(tag) || e.target.isContentEditable) return;
    if (e.key === "Escape" && S.roiMode) { setRoiMode(false); showToast("已取消 ROI 框選"); return; }
    if (e.code === "Space") { e.preventDefault(); setPlaying(!S.playing); return; }
    if (e.key === "ArrowLeft" || e.key === "ArrowRight") {
      e.preventDefault(); setPlaying(false);
      const delta = (e.shiftKey ? 10 : 1) * (e.key === "ArrowLeft" ? -1 : 1);
      S.t = Math.max(0, Math.min(duration() - 1, Math.floor(S.t) + delta));
      render(); updateTransport();
    }
  });
  syncChips(); updateCounts(); setPlaying(S.playing);
}

async function shotMode(q) {                    // verification helper: ?shot=name&t=..&k=..&sel=..
  S.playing = false; S.t = +(q.get("t") || 0); S.k = q.has("k") ? +q.get("k") : 1;
  $("ratio").value = S.k * 1000; updateRatio();
  if (q.has("sel")) showInfo(S.tubes.find((tb) => tb.id === +q.get("sel")));
  if (q.has("color")) { S.filters.color.add(+q.get("color")); syncChips(); updateCounts(); }
  render();
  const c = document.createElement("canvas"); c.width = S.W; c.height = S.H;
  const x = c.getContext("2d"); x.drawImage($("gl"), 0, 0); x.drawImage($("overlay"), 0, 0);
  await fetch("/__shot?name=" + q.get("shot"), { method: "POST", body: c.toDataURL("image/png") });
}

load().then(() => { console.log("tf: tubes ok"); bindUI();
  const q = new URLSearchParams(location.search);
  if (q.has("shot")) return shotMode(q);
  requestAnimationFrame(tick); })
  .catch((e) => {
    const loading = $("loading");
    loading.innerHTML = `<strong style="color:#ff8f87">無法載入濃縮畫面</strong><small>${e.message || e}</small>`;
    console.error(e);
  });
