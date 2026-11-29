const DEMO_SCENES = [
  {
    id: "sc_intro",
    kind: "brand_wipe",
    duration: 2.5,
    transition: "color_wipe",
    headline: "AKIPOLY",
    subtext: "we create",
    highlight: "monopoly",
    badge: "NEW LAUNCH",
  },
  {
    id: "sc_tldr",
    kind: "kinetic_statement",
    duration: 2.8,
    transition: "color_wipe",
    badge: "TL;DR",
    headline: "the property-trading board game. with your friends.",
    highlight: "on arc.",
    subtext: "",
  },
  {
    id: "sc_cards",
    kind: "card_pop",
    duration: 3.1,
    transition: "wavy_curtain",
    badge: "GAMEPLAY",
    items: [
      { title: "buy", desc: "" },
      { title: "build", desc: "" },
      { title: "compete", desc: "" },
    ],
    stamp: "coming soon.",
  },
  {
    id: "sc_browser",
    kind: "browser_sim",
    duration: 4.5,
    transition: "color_wipe",
    headline: "can't wait? warm up.",
    badge: "arc testnet preview",
    sim_mode: "status_flip",
    browser_url: "akipoly.xyz/play",
    items: [
      { label: "mochi", before: "NOT READY", after: "READY" },
      { label: "taro", before: "NOT READY", after: "READY" },
      { label: "pixel", before: "NOT READY", after: "READY" },
      { label: "you", before: "NOT READY", after: "READY" },
    ],
    button_label: "higher",
    success_text: "verified on arc",
    hotspot_x: 0.58,
    hotspot_y: 0.48,
  },
  {
    id: "sc_waitlist",
    kind: "typing_cta",
    duration: 3.8,
    transition: "color_wipe",
    headline: "the waitlist",
    highlight: "hears first.",
    typing_placeholder: "you@example.com",
    typing_text: "hello@example.com",
    button_label: "JOIN THE WAITLIST",
    success_text: "You're in.",
  },
  {
    id: "sc_outro",
    kind: "brand_wipe",
    duration: 2.6,
    transition: "none",
    headline: "AKIPOLY",
    subtext: "join the waitlist",
    highlight: "akipoly.xyz",
    badge: "OUTRO",
  },
];

const state = {
  stylePacks: {},
  sceneTypes: [],
  selectedStyle: "neo_brutal",
  accentTouched: false,
  logoId: null,
  imageIds: [],
  imageCache: {},
  scenes: structuredClone(DEMO_SCENES),
  storyboard: null,
  playing: false,
  playTime: 0,
  lastTick: 0,
  firedSfx: new Set(),
  audioCtx: null,
  pollTimer: null,
};

const els = {
  templateTabs: document.getElementById("templateTabs"),
  scrapeUrl: document.getElementById("scrapeUrl"),
  scrapeBtn: document.getElementById("scrapeBtn"),
  rawBrief: document.getElementById("rawBrief"),
  parseTextBtn: document.getElementById("parseTextBtn"),
  styleRow: document.getElementById("styleRow"),
  productName: document.getElementById("productName"),
  aspectRatio: document.getElementById("aspectRatio"),
  quality: document.getElementById("quality"),
  ctaUrl: document.getElementById("ctaUrl"),
  accentColor: document.getElementById("accentColor"),
  logoUpload: document.getElementById("logoUpload"),
  clearLogoBtn: document.getElementById("clearLogoBtn"),
  imageUpload: document.getElementById("imageUpload"),
  uploadedThumbs: document.getElementById("uploadedThumbs"),
  newSceneKind: document.getElementById("newSceneKind"),
  addSceneBtn: document.getElementById("addSceneBtn"),
  rebuildScenesBtn: document.getElementById("rebuildScenesBtn"),
  sceneList: document.getElementById("sceneList"),
  sfxEnabled: document.getElementById("sfxEnabled"),
  musicEnabled: document.getElementById("musicEnabled"),
  musicStyle: document.getElementById("musicStyle"),
  voiceEnabled: document.getElementById("voiceEnabled"),
  voiceName: document.getElementById("voiceName"),
  voiceRate: document.getElementById("voiceRate"),
  rateVal: document.getElementById("rateVal"),
  previewCanvas: document.getElementById("previewCanvas"),
  playPauseBtn: document.getElementById("playPauseBtn"),
  scrubBar: document.getElementById("scrubBar"),
  timeLabel: document.getElementById("timeLabel"),
  durationBadge: document.getElementById("durationBadge"),
  loadSampleBtn: document.getElementById("loadSampleBtn"),
  renderBtn: document.getElementById("renderBtn"),
  jobStatusText: document.getElementById("jobStatusText"),
  progressFill: document.getElementById("progressFill"),
  videoResult: document.getElementById("videoResult"),
  outputVideo: document.getElementById("outputVideo"),
  downloadLink: document.getElementById("downloadLink"),
};

function esc(s) {
  return String(s || "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

// --- Web Audio API live SFX for browser preview ---
function playLiveSfx(kind) {
  if (!els.sfxEnabled.checked) return;
  try {
    if (!state.audioCtx) state.audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    const ctx = state.audioCtx;
    if (ctx.state === "suspended") ctx.resume();
    const now = ctx.currentTime;

    if (kind === "pop") {
      const osc = ctx.createOscillator();
      const g = ctx.createGain();
      osc.type = "sine";
      osc.frequency.setValueAtTime(380, now);
      osc.frequency.exponentialRampToValueAtTime(880, now + 0.07);
      g.gain.setValueAtTime(0.16, now);
      g.gain.exponentialRampToValueAtTime(0.001, now + 0.08);
      osc.connect(g).connect(ctx.destination);
      osc.start(now);
      osc.stop(now + 0.085);
    } else if (kind === "click") {
      const osc = ctx.createOscillator();
      const g = ctx.createGain();
      osc.type = "triangle";
      osc.frequency.setValueAtTime(1400, now);
      osc.frequency.exponentialRampToValueAtTime(280, now + 0.04);
      g.gain.setValueAtTime(0.22, now);
      g.gain.exponentialRampToValueAtTime(0.001, now + 0.045);
      osc.connect(g).connect(ctx.destination);
      osc.start(now);
      osc.stop(now + 0.05);
    } else if (kind === "key") {
      const osc = ctx.createOscillator();
      const g = ctx.createGain();
      osc.type = "square";
      osc.frequency.setValueAtTime(1850, now);
      g.gain.setValueAtTime(0.05, now);
      g.gain.exponentialRampToValueAtTime(0.001, now + 0.025);
      osc.connect(g).connect(ctx.destination);
      osc.start(now);
      osc.stop(now + 0.03);
    } else if (kind === "chime") {
      [587.33, 880].forEach((freq, i) => {
        const osc = ctx.createOscillator();
        const g = ctx.createGain();
        osc.type = "sine";
        osc.frequency.setValueAtTime(freq, now + i * 0.08);
        g.gain.setValueAtTime(0.15, now + i * 0.08);
        g.gain.exponentialRampToValueAtTime(0.001, now + i * 0.08 + 0.32);
        osc.connect(g).connect(ctx.destination);
        osc.start(now + i * 0.08);
        osc.stop(now + i * 0.08 + 0.34);
      });
    } else if (kind === "whoosh") {
      const len = Math.floor(ctx.sampleRate * 0.22);
      const buf = ctx.createBuffer(1, len, ctx.sampleRate);
      const data = buf.getChannelData(0);
      for (let i = 0; i < len; i++) data[i] = (Math.random() * 2 - 1) * Math.sin((i / len) * Math.PI);
      const src = ctx.createBufferSource();
      src.buffer = buf;
      const filter = ctx.createBiquadFilter();
      filter.type = "bandpass";
      filter.frequency.setValueAtTime(500, now);
      filter.frequency.exponentialRampToValueAtTime(1600, now + 0.22);
      const g = ctx.createGain();
      g.gain.setValueAtTime(0.16, now);
      src.connect(filter).connect(g).connect(ctx.destination);
      src.start(now);
    }
  } catch {
    // ignore WebAudio autoplay restrictions
  }
}

function loadImageToCache(fileId) {
  if (!fileId || state.imageCache[fileId]) return;
  const im = new Image();
  im.src = `/uploads/${fileId}`;
  im.onload = () => drawFrame(state.playTime);
  state.imageCache[fileId] = im;
}

function renderThumbs() {
  els.uploadedThumbs.innerHTML = "";
  state.imageIds.forEach((id, idx) => {
    loadImageToCache(id);
    const box = document.createElement("div");
    box.className = "thumb";
    box.innerHTML = `<img src="/uploads/${id}" alt="Screenshot" /><button type="button" title="Remove">×</button>`;
    box.querySelector("button").addEventListener("click", () => {
      state.imageIds.splice(idx, 1);
      renderThumbs();
      renderSceneList();
      schedulePreviewRefresh();
    });
    els.uploadedThumbs.appendChild(box);
  });
}

function renderSceneList() {
  els.sceneList.innerHTML = "";
  state.scenes.forEach((sc, idx) => {
    const card = document.createElement("div");
    card.className = "scene-card";
    card.dataset.idx = String(idx);

    const typeInfo = state.sceneTypes.find((t) => t.id === sc.kind) || { name: sc.kind };
    const transOpts = ["color_wipe", "wavy_curtain", "slide_left", "crossfade", "none"]
      .map((tr) => `<option value="${tr}" ${sc.transition === tr ? "selected" : ""}>${tr.replace("_", " ")}</option>`)
      .join("");

    let bodyHtml = "";
    if (sc.kind === "brand_wipe") {
      bodyHtml = `
        <div class="field-grid three">
          <label class="field"><span>Big Title</span><input type="text" data-k="headline" value="${esc(sc.headline)}" /></label>
          <label class="field"><span>Subtitle / Prefix</span><input type="text" data-k="subtext" value="${esc(sc.subtext)}" /></label>
          <label class="field"><span>Sticker / URL Pill</span><input type="text" data-k="highlight" value="${esc(sc.highlight)}" /></label>
        </div>`;
    } else if (sc.kind === "kinetic_statement") {
      bodyHtml = `
        <div class="field-grid three">
          <label class="field"><span>Tag Pill</span><input type="text" data-k="badge" value="${esc(sc.badge)}" /></label>
          <label class="field"><span>Main Statement</span><input type="text" data-k="headline" value="${esc(sc.headline)}" /></label>
          <label class="field"><span>Tilted Sticker</span><input type="text" data-k="highlight" value="${esc(sc.highlight)}" /></label>
        </div>`;
    } else if (sc.kind === "card_pop") {
      const itemsTxt = (sc.items || []).map((i) => i.title || i.label || "").join(", ");
      bodyHtml = `
        <div class="field-grid">
          <label class="field"><span>Cards (comma-separated, up to 4)</span><input type="text" data-k="items_csv" value="${esc(itemsTxt)}" /></label>
          <label class="field"><span>Tilted Stamp</span><input type="text" data-k="stamp" value="${esc(sc.stamp)}" /></label>
        </div>`;
    } else if (sc.kind === "browser_sim") {
      const modeOpts = [
        ["status_flip", "Status Flip + Click"],
        ["screenshot_walkthrough", "Uploaded Screenshot Cursor Zoom"],
        ["metric_counter", "Animated Metric Counters"],
      ]
        .map(([v, l]) => `<option value="${v}" ${sc.sim_mode === v ? "selected" : ""}>${l}</option>`)
        .join("");
      const imgOpts = [`<option value="">(None / Default)</option>`]
        .concat(state.imageIds.map((id, i) => `<option value="${id}" ${sc.image_id === id ? "selected" : ""}>Screenshot #${i + 1}</option>`))
        .join("");
      const chosenImg = sc.image_id || state.imageIds[0];
      const hotspotHtml =
        sc.sim_mode === "screenshot_walkthrough" && chosenImg
          ? `<div class="hotspot-picker" title="Click where cursor should click & zoom"><img src="/uploads/${chosenImg}" /><div class="hotspot-dot" style="left:${(sc.hotspot_x || 0.55) * 100}%;top:${(sc.hotspot_y || 0.45) * 100}%"></div></div>`
          : "";
      bodyHtml = `
        <div class="field-grid three">
          <label class="field"><span>Simulation Mode</span><select data-k="sim_mode">${modeOpts}</select></label>
          <label class="field"><span>Header Line</span><input type="text" data-k="headline" value="${esc(sc.headline)}" /></label>
          <label class="field"><span>Browser URL</span><input type="text" data-k="browser_url" value="${esc(sc.browser_url)}" /></label>
        </div>
        <div class="field-grid three">
          <label class="field"><span>Action Button</span><input type="text" data-k="button_label" value="${esc(sc.button_label)}" /></label>
          <label class="field"><span>Success Badge</span><input type="text" data-k="success_text" value="${esc(sc.success_text)}" /></label>
          <label class="field"><span>Screenshot</span><select data-k="image_id">${imgOpts}</select></label>
        </div>
        ${hotspotHtml}`;
    } else if (sc.kind === "typing_cta") {
      bodyHtml = `
        <div class="field-grid three">
          <label class="field"><span>Headline</span><input type="text" data-k="headline" value="${esc(sc.headline)}" /></label>
          <label class="field"><span>Tilted Sticker</span><input type="text" data-k="highlight" value="${esc(sc.highlight)}" /></label>
          <label class="field"><span>Typed Text</span><input type="text" data-k="typing_text" value="${esc(sc.typing_text)}" /></label>
        </div>
        <div class="field-grid">
          <label class="field"><span>Button Text</span><input type="text" data-k="button_label" value="${esc(sc.button_label)}" /></label>
          <label class="field"><span>Success Morph Text</span><input type="text" data-k="success_text" value="${esc(sc.success_text)}" /></label>
        </div>`;
    }

    card.innerHTML = `
      <div class="scene-card-head">
        <span class="scene-badge">#${idx + 1} · ${esc(typeInfo.name)}</span>
        <div class="scene-actions">
          <label class="hint">Sec <input type="number" min="1.5" max="10" step="0.2" style="width:58px" data-k="duration" value="${sc.duration}" /></label>
          <select style="width:118px" data-k="transition" title="Exit transition">${transOpts}</select>
          <button type="button" class="btn btn-secondary btn-sm" data-act="jump">Preview</button>
          <button type="button" class="btn btn-secondary btn-sm" data-act="up">↑</button>
          <button type="button" class="btn btn-secondary btn-sm" data-act="down">↓</button>
          <button type="button" class="btn btn-danger btn-sm" data-act="del">✕</button>
        </div>
      </div>
      ${bodyHtml}
    `;

    card.querySelectorAll("input[data-k], select[data-k]").forEach((inp) => {
      inp.addEventListener("input", () => {
        const k = inp.dataset.k;
        if (k === "duration") sc.duration = Math.max(1.5, Number(inp.value) || 2.5);
        else if (k === "items_csv") {
          sc.items = inp.value
            .split(",")
            .map((s) => s.trim())
            .filter(Boolean)
            .slice(0, 4)
            .map((title) => ({ title, desc: "" }));
        } else {
          sc[k] = inp.value;
        }
        if (k === "sim_mode" || k === "image_id") renderSceneList();
        schedulePreviewRefresh();
      });
    });

    const picker = card.querySelector(".hotspot-picker");
    if (picker) {
      picker.addEventListener("click", (ev) => {
        const rect = picker.getBoundingClientRect();
        sc.hotspot_x = Math.min(0.9, Math.max(0.1, (ev.clientX - rect.left) / rect.width));
        sc.hotspot_y = Math.min(0.9, Math.max(0.1, (ev.clientY - rect.top) / rect.height));
        const dot = picker.querySelector(".hotspot-dot");
        dot.style.left = `${sc.hotspot_x * 100}%`;
        dot.style.top = `${sc.hotspot_y * 100}%`;
        schedulePreviewRefresh();
      });
    }

    card.querySelector('[data-act="jump"]').addEventListener("click", () => {
      const sb = state.storyboard;
      if (sb && sb.scenes[idx]) {
        state.playTime = sb.scenes[idx].start_time + 0.05;
        drawFrame(state.playTime);
      }
    });
    card.querySelector('[data-act="up"]').addEventListener("click", () => {
      if (idx > 0) {
        [state.scenes[idx - 1], state.scenes[idx]] = [state.scenes[idx], state.scenes[idx - 1]];
        renderSceneList();
        schedulePreviewRefresh();
      }
    });
    card.querySelector('[data-act="down"]').addEventListener("click", () => {
      if (idx < state.scenes.length - 1) {
        [state.scenes[idx + 1], state.scenes[idx]] = [state.scenes[idx], state.scenes[idx + 1]];
        renderSceneList();
        schedulePreviewRefresh();
      }
    });
    card.querySelector('[data-act="del"]').addEventListener("click", () => {
      if (state.scenes.length <= 1) return;
      state.scenes.splice(idx, 1);
      renderSceneList();
      schedulePreviewRefresh();
    });

    els.sceneList.appendChild(card);
  });
}

function buildPayload() {
  return {
    template: "product_promo",
    style_pack: state.selectedStyle,
    product_name: els.productName.value.trim() || "ClipForge",
    cta_url: els.ctaUrl.value.trim(),
    aspect_ratio: els.aspectRatio.value,
    quality: els.quality.value,
    accent_color: state.accentTouched ? els.accentColor.value : null,
    logo_id: state.logoId,
    image_ids: state.imageIds,
    scenes: state.scenes,
    voice_enabled: els.voiceEnabled.checked,
    voice_rate: Number(els.voiceRate.value),
    voice_name: els.voiceName.value || null,
    music_enabled: els.musicEnabled.checked,
    music_style: els.musicStyle.value,
    sfx_enabled: els.sfxEnabled.checked,
    fps: 30,
  };
}

let previewTimer = null;
function schedulePreviewRefresh() {
  clearTimeout(previewTimer);
  previewTimer = setTimeout(refreshPreview, 140);
}

async function refreshPreview() {
  try {
    const res = await fetch("/api/preview", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(buildPayload()),
    });
    if (!res.ok) return;
    const sb = await res.json();
    state.storyboard = sb;
    if (sb.logo_id) loadImageToCache(sb.logo_id);
    sb.scenes.forEach((s) => s.image_id && loadImageToCache(s.image_id));
    els.previewCanvas.width = sb.width;
    els.previewCanvas.height = sb.height;
    els.scrubBar.max = sb.total_duration;
    els.durationBadge.textContent = `${sb.total_duration.toFixed(1)}s · ${sb.width}×${sb.height}`;
    if (state.playTime > sb.total_duration) state.playTime = 0;
    drawFrame(state.playTime);
  } catch (err) {
    console.error(err);
  }
}

// --- 1:1 Canvas Motion-Graphics Renderer ---
const clamp01 = (x) => Math.max(0, Math.min(1, x));
const easeOutCubic = (t) => 1 - Math.pow(1 - clamp01(t), 3);
const easeOutBack = (t) => {
  const x = clamp01(t);
  const c1 = 1.70158;
  return 1 + (c1 + 1) * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2);
};
const easeInOut = (t) => {
  const x = clamp01(t);
  return x < 0.5 ? 2 * x * x : 1 - Math.pow(-2 * x + 2, 2) / 2;
};

function wrapLines(ctx, text, maxW) {
  const words = (text || "").split(/\s+/).filter(Boolean);
  if (!words.length) return [];
  const lines = [];
  let cur = words[0];
  for (let i = 1; i < words.length; i++) {
    const c = cur + " " + words[i];
    if (ctx.measureText(c).width <= maxW) cur = c;
    else {
      lines.push(cur);
      cur = words[i];
    }
  }
  lines.push(cur);
  return lines;
}

function drawBoxShadow(ctx, x, y, w, h, r, fill, border, bw, sh) {
  if (sh > 0) {
    ctx.fillStyle = border;
    ctx.beginPath();
    ctx.roundRect(x + sh, y + sh, w, h, r);
    ctx.fill();
  }
  ctx.fillStyle = fill;
  ctx.beginPath();
  ctx.roundRect(x, y, w, h, r);
  ctx.fill();
  if (bw > 0) {
    ctx.strokeStyle = border;
    ctx.lineWidth = bw;
    ctx.stroke();
  }
}

function drawTiltedSticker(ctx, text, cx, cy, size, fill, ink, border, sh, deg = -2.2, scale = 1) {
  if (scale <= 0.05 || !text) return;
  ctx.save();
  ctx.translate(cx, cy);
  ctx.rotate((deg * Math.PI) / 180);
  ctx.scale(scale, scale);
  ctx.font = `700 ${size}px "Segoe UI", sans-serif`;
  const tw = ctx.measureText(text).width;
  const bw = tw + size * 1.1;
  const bh = size * 1.65;
  drawBoxShadow(ctx, -bw / 2, -bh / 2, bw, bh, 8, fill, border, 2.5, Math.max(3, sh));
  ctx.fillStyle = ink;
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillText(text, 0, 1);
  ctx.restore();
}

function drawSparkle(ctx, cx, cy, r, fill, border, rot) {
  if (r < 3) return;
  ctx.save();
  ctx.translate(cx, cy);
  ctx.rotate(rot);
  ctx.beginPath();
  for (let i = 0; i < 8; i++) {
    const ang = (i * Math.PI) / 4;
    const rad = i % 2 === 0 ? r : r * 0.32;
    const px = Math.cos(ang) * rad;
    const py = Math.sin(ang) * rad;
    if (i === 0) ctx.moveTo(px, py);
    else ctx.lineTo(px, py);
  }
  ctx.closePath();
  ctx.fillStyle = fill;
  ctx.fill();
  ctx.strokeStyle = border;
  ctx.lineWidth = 2;
  ctx.stroke();
  ctx.restore();
}

function drawCursor(ctx, x, y, clicking, accent) {
  ctx.save();
  if (clicking) {
    ctx.strokeStyle = accent;
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.arc(x, y, 16, 0, Math.PI * 2);
    ctx.stroke();
  }
  const s = clicking ? 0.88 : 1;
  ctx.translate(x, y);
  ctx.scale(s, s);
  ctx.beginPath();
  ctx.moveTo(0, 0);
  ctx.lineTo(0, 22);
  ctx.lineTo(6, 17);
  ctx.lineTo(10, 25);
  ctx.lineTo(14, 23);
  ctx.lineTo(10, 15);
  ctx.lineTo(17, 15);
  ctx.closePath();
  ctx.fillStyle = "#fff";
  ctx.fill();
  ctx.strokeStyle = "#111";
  ctx.lineWidth = 2;
  ctx.stroke();
  ctx.restore();
}

function drawPaper(ctx, w, h, theme) {
  const g = ctx.createLinearGradient(0, 0, 0, h);
  g.addColorStop(0, theme.bg_top);
  g.addColorStop(1, theme.bg_bottom);
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, w, h);
  ctx.fillStyle = theme.dot_color;
  const step = Math.max(22, Math.floor(Math.min(w, h) / 22));
  for (let x = step / 2; x < w; x += step) {
    for (let y = step / 2; y < h; y += step) {
      ctx.fillRect(x - 1, y - 1, 2, 2);
    }
  }
}

function drawWatermark(ctx, w, h, sb) {
  const base = Math.min(w, h);
  const pad = Math.max(14, Math.round(base * 0.032));
  const sz = Math.max(18, Math.round(base * 0.036));
  const logo = sb.logo_id ? state.imageCache[sb.logo_id] : null;
  if (logo && logo.complete && logo.naturalWidth > 0) {
    ctx.drawImage(logo, pad, pad, sz, sz);
  } else {
    ctx.fillStyle = sb.theme.accent;
    ctx.strokeStyle = sb.theme.border;
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.roundRect(pad, pad, sz, sz, 4);
    ctx.fill();
    ctx.stroke();
  }
  ctx.font = `700 ${Math.max(13, Math.round(base * 0.028))}px "Segoe UI", sans-serif`;
  ctx.fillStyle = sb.theme.text;
  ctx.textAlign = "left";
  ctx.textBaseline = "middle";
  ctx.fillText((sb.product_name || "").toLowerCase(), pad + sz + 8, pad + sz / 2);
}

function renderSceneToCtx(ctx, sb, sc, localT) {
  const { width: w, height: h, theme } = sb;
  const base = Math.min(w, h);
  const sh = theme.shadow_offset || 0;
  const bw = theme.border_width || 2;

  if (sc.kind === "brand_wipe") {
    ctx.fillStyle = theme.wipe_bg;
    ctx.fillRect(0, 0, w, h);
    const spots = [
      [0.14, 0.30, theme.card_palette[2]],
      [0.84, 0.24, theme.card_palette[1]],
      [0.18, 0.72, theme.card_palette[0]],
      [0.85, 0.68, theme.surface],
    ];
    spots.forEach(([sx, sy, col], i) => {
      const sp = easeOutBack((localT - i * 0.08) / 0.35);
      const pulse = 1 + 0.14 * Math.sin(localT * 4.5 + i);
      drawSparkle(ctx, w * sx, h * sy, Math.max(4, base * 0.038 * sp * pulse), col, theme.border, localT * 0.8 + i);
    });
    const tp = clamp01(easeOutBack(localT / 0.42));
    const ty = h * 0.32 + (1 - tp) * h * 0.05;
    const heroSize = Math.max(34, Math.round(base * 0.145));
    ctx.font = `900 ${heroSize}px "Segoe UI", sans-serif`;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    if (sh > 0) {
      ctx.fillStyle = theme.surface;
      ctx.fillText(sc.headline, w / 2 + sh, ty + sh);
    }
    ctx.fillStyle = theme.wipe_text;
    ctx.fillText(sc.headline, w / 2, ty);

    const cy = ty + heroSize * 1.02;
    ctx.font = `700 ${Math.max(15, Math.round(base * 0.036))}px "Segoe UI", sans-serif`;
    if (sc.is_outro) {
      if (sc.subtext) ctx.fillText(sc.subtext, w / 2, cy);
      const pill = sc.highlight || sb.cta_url || "try today";
      const pp = easeOutBack((localT - 0.32) / 0.35);
      if (pp > 0.05) {
        const pw = Math.min(w * 0.82, ctx.measureText(pill).width + w * 0.1);
        const ph = base * 0.11;
        ctx.save();
        ctx.translate(w / 2, cy + base * 0.13);
        ctx.scale(Math.min(1.04, pp), Math.min(1.04, pp));
        drawBoxShadow(ctx, -pw / 2, -ph / 2, pw, ph, 12, theme.surface, theme.border, 3, Math.max(4, sh));
        ctx.fillStyle = theme.text;
        ctx.fillText(pill, 0, 1);
        ctx.restore();
      }
    } else if (localT > 0.22) {
      const prefix = sc.subtext || "introducing";
      const pw = ctx.measureText(prefix).width;
      const stickerSize = Math.max(15, Math.round(base * 0.036));
      if (sc.highlight) {
        const total = pw + 24 + sc.highlight.length * base * 0.022;
        const sx = w / 2 - total / 2;
        ctx.textAlign = "left";
        ctx.fillStyle = theme.wipe_text;
        ctx.fillText(prefix, sx, cy);
        const stp = easeOutBack((localT - 0.45) / 0.3);
        drawTiltedSticker(
          ctx,
          sc.highlight,
          sx + pw + (sc.highlight.length * base * 0.011) + 28,
          cy,
          stickerSize,
          theme.surface,
          theme.text,
          theme.border,
          sh,
          -1.8,
          Math.min(1.04, stp)
        );
      } else {
        ctx.fillText(prefix, w / 2, cy);
      }
    }
    return;
  }

  drawPaper(ctx, w, h, theme);
  drawWatermark(ctx, w, h, sb);

  if (sc.kind === "kinetic_statement") {
    const padX = w * 0.1;
    const topY = h * 0.30;
    if (sc.badge) {
      drawTiltedSticker(
        ctx,
        sc.badge,
        padX + base * 0.06,
        topY,
        Math.max(12, Math.round(base * 0.025)),
        theme.card_palette[1],
        theme.text,
        theme.border,
        Math.max(2, sh - 1),
        -2.5,
        Math.min(1, easeOutBack(localT / 0.3))
      );
    }
    const hSize = Math.max(22, Math.round(base * 0.068));
    ctx.font = `700 ${hSize}px "Segoe UI", sans-serif`;
    ctx.fillStyle = theme.text;
    ctx.textAlign = "left";
    ctx.textBaseline = "top";
    const lines = wrapLines(ctx, sc.headline, w - padX * 2).slice(0, 3);
    const totalWords = lines.reduce((a, l) => a + l.split(" ").length, 0);
    const vis = Math.floor(clamp01((localT - 0.15) / 0.95) * (totalWords + 1));
    let cnt = 0;
    let cy = topY + h * 0.07;
    for (const ln of lines) {
      const shown = [];
      for (const wd of ln.split(" ")) {
        if (cnt < vis) shown.push(wd);
        cnt++;
      }
      if (shown.length) ctx.fillText(shown.join(" "), padX, cy);
      cy += hSize * 1.24;
    }
    if (sc.highlight) {
      const stp = easeOutBack((localT - 0.78) / 0.35);
      drawTiltedSticker(
        ctx,
        sc.highlight,
        w / 2,
        Math.min(h * 0.78, cy + h * 0.06),
        Math.max(18, Math.round(base * 0.044)),
        theme.accent,
        theme.accent_text,
        theme.border,
        sh,
        -2.2,
        Math.min(1.05, stp)
      );
    }
    return;
  }

  if (sc.kind === "card_pop") {
    const items = (sc.items && sc.items.length ? sc.items : [{ title: "build" }, { title: "launch" }, { title: "grow" }]).slice(0, 4);
    const n = items.length;
    const land = w > h;
    let stampY = h * 0.72;
    if (land) {
      const gap = w * 0.025;
      const mx = w * 0.08;
      const cw = (w - mx * 2 - gap * (n - 1)) / n;
      const ch = h * 0.3;
      const by = h * 0.28;
      items.forEach((it, i) => {
        const p = easeOutBack((localT - (0.18 + i * 0.32)) / 0.34);
        if (p <= 0.02) return;
        const s = Math.min(1.04, p);
        const sw = cw * s;
        const shh = ch * s;
        const cx = mx + i * (cw + gap) + (cw - sw) / 2;
        const cy = by + (ch - shh) / 2;
        drawBoxShadow(ctx, cx, cy, sw, shh, 12, theme.card_palette[i % 4], theme.border, bw, sh);
        ctx.font = `700 ${Math.max(18, Math.round(base * 0.05))}px "Segoe UI", sans-serif`;
        ctx.fillStyle = theme.text;
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(it.title || "", cx + sw / 2, cy + shh / 2);
      });
      stampY = by + ch + h * 0.14;
    } else {
      const mx = w * 0.1;
      const cw = w - mx * 2;
      const ch = h * 0.13;
      const gap = h * 0.025;
      const sy = h * 0.22;
      items.forEach((it, i) => {
        const p = easeOutBack((localT - (0.18 + i * 0.32)) / 0.34);
        if (p <= 0.02) return;
        const s = Math.min(1.04, p);
        const sw = cw * s;
        const shh = ch * s;
        const cx = mx + (cw - sw) / 2;
        const cy = sy + i * (ch + gap) + (ch - shh) / 2;
        drawBoxShadow(ctx, cx, cy, sw, shh, 12, theme.card_palette[i % 4], theme.border, bw, sh);
        ctx.font = `700 ${Math.max(18, Math.round(base * 0.045))}px "Segoe UI", sans-serif`;
        ctx.fillStyle = theme.text;
        ctx.textAlign = "left";
        ctx.textBaseline = "middle";
        ctx.fillText(it.title || "", cx + w * 0.05, cy + shh / 2);
      });
      stampY = sy + n * (ch + gap) + h * 0.07;
    }
    if (sc.stamp) {
      const stp = easeOutBack((localT - (0.35 + n * 0.32)) / 0.35);
      drawTiltedSticker(
        ctx,
        sc.stamp,
        w / 2,
        Math.min(h * 0.86, stampY),
        Math.max(17, Math.round(base * 0.044)),
        theme.accent,
        theme.accent_text,
        theme.border,
        sh,
        -2.0,
        Math.min(1.05, stp)
      );
    }
    return;
  }

  if (sc.kind === "browser_sim") {
    const headY = h * 0.11;
    ctx.font = `700 ${Math.max(15, Math.round(base * 0.036))}px "Segoe UI", sans-serif`;
    ctx.fillStyle = theme.text;
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    if (sc.headline) ctx.fillText(sc.headline, w * 0.08, headY);
    if (sc.badge) {
      ctx.font = `700 ${Math.max(11, Math.round(base * 0.022))}px "Segoe UI", sans-serif`;
      const pw = ctx.measureText(sc.badge).width + 24;
      const ph = 26;
      drawBoxShadow(ctx, w * 0.92 - pw, headY - ph / 2, pw, ph, ph / 2, theme.card_palette[1], theme.border, 2, 2);
      ctx.fillStyle = theme.text;
      ctx.textAlign = "center";
      ctx.fillText(sc.badge, w * 0.92 - pw / 2, headY);
    }

    const bx = w * 0.08;
    const by = h * 0.19 + (1 - easeOutCubic(localT / 0.4)) * h * 0.04;
    const bwp = w * 0.84;
    const bhp = h * 0.74;
    drawBoxShadow(ctx, bx, by, bwp, bhp, 10, theme.surface, theme.border, bw, sh);

    const barH = Math.max(26, bhp * 0.095);
    ctx.fillStyle = theme.bg_bottom;
    ctx.beginPath();
    ctx.roundRect(bx, by, bwp, barH, [10, 10, 0, 0]);
    ctx.fill();
    ctx.strokeStyle = theme.border;
    ctx.lineWidth = bw;
    ctx.stroke();

    ["#ef4444", "#facc15", "#22c55e"].forEach((dc, di) => {
      ctx.fillStyle = dc;
      ctx.beginPath();
      ctx.arc(bx + 16 + di * 16, by + barH / 2, 5, 0, Math.PI * 2);
      ctx.fill();
    });
    ctx.font = `400 ${Math.max(11, Math.round(base * 0.022))}px "Segoe UI", sans-serif`;
    ctx.fillStyle = theme.muted;
    ctx.textAlign = "center";
    ctx.fillText(sc.browser_url || "", bx + bwp / 2, by + barH / 2);

    const vx = bx + 12;
    const vy = by + barH + 12;
    const vw = bwp - 24;
    const vh = bhp - barH - 24;

    const shot = sc.image_id ? state.imageCache[sc.image_id] : null;
    if (sc.sim_mode === "screenshot_walkthrough" && shot && shot.complete && shot.naturalWidth > 0) {
      const clickT = sc.duration * 0.36;
      const moveP = easeInOut((localT - 0.3) / Math.max(0.3, clickT - 0.3));
      const zoomP = easeInOut((localT - clickT) / 0.65);
      const zoom = 1 + 0.42 * zoomP;

      ctx.save();
      ctx.beginPath();
      ctx.rect(vx, vy, vw, vh);
      ctx.clip();
      const baseScale = Math.max(vw / shot.naturalWidth, vh / shot.naturalHeight);
      const dw = shot.naturalWidth * baseScale * zoom;
      const dh = shot.naturalHeight * baseScale * zoom;
      const dx = vx + vw / 2 - sc.hotspot_x * dw + (1 - zoomP) * (sc.hotspot_x - 0.5) * vw;
      const dy = vy + vh / 2 - sc.hotspot_y * dh + (1 - zoomP) * (sc.hotspot_y - 0.5) * vh;
      ctx.drawImage(shot, Math.min(vx, Math.max(vx + vw - dw, dx)), Math.min(vy, Math.max(vy + vh - dh, dy)), dw, dh);
      ctx.restore();

      const curX = vx + vw * (0.85 + (sc.hotspot_x - 0.85) * moveP);
      const curY = vy + vh * (0.85 + (sc.hotspot_y - 0.85) * moveP);
      drawCursor(ctx, curX, curY, Math.abs(localT - clickT) < 0.14, theme.accent);
      if (localT > clickT + 0.25) {
        drawTiltedSticker(ctx, `✓ ${sc.success_text}`, vx + vw / 2, vy + vh - 26, Math.max(12, Math.round(base * 0.025)), theme.success, theme.text, theme.border, 3, -1, Math.min(1, easeOutBack((localT - clickT - 0.25) / 0.28)));
      }
    } else if (sc.sim_mode === "metric_counter") {
      const metrics = (sc.items && sc.items.length ? sc.items : [{ label: "Speed", after: "3.4x" }, { label: "Saved", after: "82%" }, { label: "Setup", after: "45s" }]).slice(0, 3);
      const gap = 12;
      const mw = (vw - gap * (metrics.length - 1)) / metrics.length;
      const mh = vh * 0.45;
      const my = vy + vh * 0.12;
      const prog = easeOutCubic((localT - 0.25) / 1.4);
      metrics.forEach((m, i) => {
        const mx = vx + i * (mw + gap);
        drawBoxShadow(ctx, mx, my, mw, mh, 8, theme.bg_top, theme.border, 2, 3);
        ctx.font = `700 ${Math.max(11, Math.round(base * 0.022))}px "Segoe UI", sans-serif`;
        ctx.fillStyle = theme.muted;
        ctx.textAlign = "left";
        ctx.fillText(m.label || m.title || "Metric", mx + 12, my + 20);
        ctx.font = `700 ${Math.max(18, Math.round(base * 0.05))}px "Segoe UI", sans-serif`;
        ctx.fillStyle = theme.text;
        ctx.fillText(prog > 0.8 ? (m.after || "98%") : `${Math.round(prog * 100)}%`, mx + 12, my + mh * 0.5);
        ctx.fillStyle = theme.bg_bottom;
        ctx.fillRect(mx + 12, my + mh - 22, mw - 24, 10);
        ctx.fillStyle = i === 0 ? theme.success : theme.accent;
        ctx.fillRect(mx + 12, my + mh - 22, (mw - 24) * prog, 10);
      });
    } else {
      const rows = (sc.items && sc.items.length ? sc.items : [{ label: "step 1", before: "PENDING", after: "READY" }, { label: "step 2", before: "PENDING", after: "READY" }]).slice(0, 4);
      const rowH = Math.min(48, (vh * 0.56) / rows.length);
      rows.forEach((r, i) => {
        const ry = vy + 10 + i * (rowH + 9);
        const ready = localT >= 0.55 + i * 0.28;
        drawBoxShadow(ctx, vx + 8, ry, vw - 16, rowH, 8, theme.bg_top, theme.border, 2, 2);
        ctx.font = `700 ${Math.max(12, Math.round(base * 0.024))}px "Segoe UI", sans-serif`;
        ctx.fillStyle = theme.text;
        ctx.textAlign = "left";
        ctx.fillText(r.label || r.title || "", vx + 20, ry + rowH / 2);
        const stTxt = ready ? (r.after || "READY") : (r.before || "PENDING");
        const sw = ctx.measureText(stTxt).width + 18;
        drawBoxShadow(ctx, vx + vw - 20 - sw, ry + 6, sw, rowH - 12, 5, ready ? theme.success : theme.bg_bottom, theme.border, 2, 0);
        ctx.fillStyle = theme.text;
        ctx.textAlign = "center";
        ctx.fillText(stTxt, vx + vw - 20 - sw / 2, ry + rowH / 2);
      });

      const btnT = sc.duration * 0.62;
      const clicked = localT >= btnT;
      const btnW = Math.min(vw - 40, vw * 0.44);
      const btnH = 42;
      const btnX = vx + (vw - btnW) / 2;
      const btnY = vy + vh - btnH - 12;
      const press = Math.abs(localT - btnT) < 0.12 ? 3 : 0;
      drawBoxShadow(ctx, btnX + press, btnY + press, btnW, btnH, 8, clicked ? theme.success : theme.accent, theme.border, 2, press ? 0 : 4);
      ctx.font = `700 ${Math.max(12, Math.round(base * 0.024))}px "Segoe UI", sans-serif`;
      ctx.fillStyle = clicked ? theme.text : theme.accent_text;
      ctx.textAlign = "center";
      ctx.fillText(clicked ? `✓ ${sc.success_text}` : sc.button_label, btnX + press + btnW / 2, btnY + press + btnH / 2);

      const moveP = easeInOut((localT - 0.8) / Math.max(0.3, btnT - 0.8));
      drawCursor(ctx, vx + vw * 0.2 + (btnX + btnW * 0.55 - vx - vw * 0.2) * moveP, vy + vh * 0.25 + (btnY + btnH * 0.55 - vy - vh * 0.25) * moveP, Math.abs(localT - btnT) < 0.12, theme.accent);
    }
    return;
  }

  // typing_cta
  const hSize = Math.max(22, Math.round(base * 0.068));
  ctx.font = `700 ${hSize}px "Segoe UI", sans-serif`;
  ctx.fillStyle = theme.text;
  ctx.textBaseline = "middle";
  const headY = h * 0.28;
  if (sc.highlight) {
    const hw = ctx.measureText(sc.headline).width;
    const hx = Math.max(24, w / 2 - hw / 2 - w * 0.1);
    ctx.textAlign = "left";
    ctx.fillText(sc.headline, hx, headY);
    drawTiltedSticker(ctx, sc.highlight, hx + hw + sc.highlight.length * base * 0.015 + 22, headY, Math.max(17, Math.round(base * 0.044)), theme.accent, theme.accent_text, theme.border, sh, -2, Math.min(1.05, easeOutBack((localT - 0.15) / 0.3)));
  } else {
    ctx.textAlign = "center";
    ctx.fillText(sc.headline, w / 2, headY);
  }

  const clickT = sc.duration * 0.64;
  if (localT >= clickT + 0.16) {
    const pop = Math.min(1.04, easeOutBack((localT - clickT - 0.16) / 0.34));
    const cw = Math.min(w * 0.52, Math.max(260, w * 0.42)) * pop;
    const ch = h * 0.24 * pop;
    if (cw > 30) {
      drawBoxShadow(ctx, w / 2 - cw / 2, h * 0.59 - ch / 2, cw, ch, 12, theme.success, theme.border, bw, sh);
      ctx.fillStyle = theme.text;
      ctx.beginPath();
      ctx.arc(w / 2, h * 0.59 - ch * 0.16, Math.max(14, ch * 0.16), 0, Math.PI * 2);
      ctx.fill();
      ctx.font = `700 ${Math.max(14, Math.round(ch * 0.16))}px "Segoe UI", sans-serif`;
      ctx.fillStyle = theme.success;
      ctx.textAlign = "center";
      ctx.fillText("✓", w / 2, h * 0.59 - ch * 0.15);
      ctx.font = `700 ${Math.max(18, Math.round(base * 0.05))}px "Segoe UI", sans-serif`;
      ctx.fillStyle = theme.text;
      ctx.fillText(sc.success_text || "You're in.", w / 2, h * 0.59 + ch * 0.2);
    }
  } else {
    const boxW = Math.min(w * 0.78, 640);
    const inH = Math.max(44, h * 0.1);
    const btnW = Math.max(150, boxW * 0.34);
    const inW = w > h ? boxW - btnW - 14 : boxW;
    const ix = (w - (w > h ? boxW : inW)) / 2;
    const iy = h * 0.49;

    ctx.font = `700 ${Math.max(11, Math.round(base * 0.022))}px "Segoe UI", sans-serif`;
    ctx.fillStyle = theme.muted;
    ctx.textAlign = "left";
    ctx.fillText("EMAIL ADDRESS", ix, iy - 14);
    drawBoxShadow(ctx, ix, iy, inW, inH, 8, theme.surface, theme.border, 2, 3);

    const typeEnd = sc.duration * 0.46;
    const tp = clamp01((localT - 0.42) / Math.max(0.3, typeEnd - 0.42));
    const shown = (sc.typing_text || "").slice(0, Math.round(tp * (sc.typing_text || "").length));
    const caret = Math.floor(localT * 3) % 2 === 0 ? "|" : "";
    ctx.font = `400 ${Math.max(14, Math.round(base * 0.032))}px "Segoe UI", sans-serif`;
    ctx.fillStyle = shown ? theme.text : theme.muted;
    ctx.fillText(shown ? shown + caret : sc.typing_placeholder, ix + 14, iy + inH / 2);

    const bx = w > h ? ix + inW + 14 : ix;
    const by = w > h ? iy : iy + inH + 14;
    const bwBtn = w > h ? btnW : inW;
    const press = Math.abs(localT - clickT) < 0.12 ? 3 : 0;
    drawBoxShadow(ctx, bx + press, by + press, bwBtn, inH, 8, theme.accent, theme.border, 2, press ? 0 : 4);
    ctx.font = `700 ${Math.max(11, Math.round(base * 0.023))}px "Segoe UI", sans-serif`;
    ctx.fillStyle = theme.accent_text;
    ctx.textAlign = "center";
    ctx.fillText(sc.button_label, bx + press + bwBtn / 2, by + press + inH / 2);

    const moveP = easeInOut((localT - typeEnd) / Math.max(0.25, clickT - typeEnd));
    drawCursor(ctx, ix + inW * 0.35 + (bx + bwBtn * 0.5 - ix - inW * 0.35) * moveP, iy - 28 + (by + inH * 0.55 - iy + 28) * moveP, Math.abs(localT - clickT) < 0.12, theme.accent);
  }
}

function drawFrame(t) {
  const sb = state.storyboard;
  if (!sb || !sb.scenes.length) return;
  const ctx = els.previewCanvas.getContext("2d");
  const { width: w, height: h, scenes, theme } = sb;

  let curIdx = scenes.length - 1;
  for (let i = 0; i < scenes.length; i++) {
    if (t < scenes[i].start_time + scenes[i].duration) {
      curIdx = i;
      break;
    }
  }
  const sc = scenes[curIdx];
  const localT = Math.max(0, t - sc.start_time);

  els.sceneList.querySelectorAll(".scene-card").forEach((n, idx) => n.classList.toggle("active", idx === curIdx));
  els.scrubBar.value = t;
  els.timeLabel.textContent = `${t.toFixed(1)}s / ${sb.total_duration.toFixed(1)}s`;

  renderSceneToCtx(ctx, sb, sc, localT);

  // Transition overlay
  const transDur = 0.34;
  if (curIdx < scenes.length - 1 && sc.transition !== "none") {
    const left = sc.start_time + sc.duration - t;
    if (left >= 0 && left < transDur) {
      const a = easeInOut(1 - left / transDur);
      if (sc.transition === "color_wipe") {
        ctx.fillStyle = theme.wipe_bg;
        if (a < 0.5) ctx.fillRect(0, 0, w * a * 2, h);
        else {
          renderSceneToCtx(ctx, sb, scenes[curIdx + 1], 0);
          ctx.fillStyle = theme.wipe_bg;
          ctx.fillRect(w * (a - 0.5) * 2, 0, w, h);
        }
      } else if (sc.transition === "wavy_curtain") {
        if (a >= 0.5) renderSceneToCtx(ctx, sb, scenes[curIdx + 1], 0);
        ctx.fillStyle = theme.curtain_color || "#111";
        const yc = h * (1.15 - a * 1.3);
        const amp = Math.max(14, h * 0.04);
        ctx.beginPath();
        ctx.moveTo(0, yc);
        for (let x = 0; x <= w; x += 16) ctx.lineTo(x, yc + Math.sin(x / Math.max(40, w / 9) + a * 4) * amp);
        if (a < 0.5) {
          ctx.lineTo(w, h);
          ctx.lineTo(0, h);
        } else {
          ctx.lineTo(w, 0);
          ctx.lineTo(0, 0);
        }
        ctx.closePath();
        ctx.fill();
      }
    }
  }
}

function tickLoop(ts) {
  if (!state.playing) return;
  const dt = state.lastTick ? (ts - state.lastTick) / 1000 : 0;
  state.lastTick = ts;
  const prevT = state.playTime;
  state.playTime += dt;
  const sb = state.storyboard;
  const total = sb ? sb.total_duration : 10;
  if (state.playTime >= total) {
    state.playTime = 0;
    state.firedSfx.clear();
  }
  if (sb && sb.sfx_events) {
    sb.sfx_events.forEach((ev, i) => {
      if (!state.firedSfx.has(i) && ev.time >= prevT && ev.time <= state.playTime) {
        state.firedSfx.add(i);
        playLiveSfx(ev.kind);
      }
    });
  }
  drawFrame(state.playTime);
  requestAnimationFrame(tickLoop);
}

async function init() {
  const res = await fetch("/api/meta");
  const meta = await res.json();
  state.stylePacks = meta.style_packs;
  state.sceneTypes = meta.scene_types;

  els.templateTabs.innerHTML = "";
  meta.templates.forEach((tpl) => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = `tab-pill ${tpl.status === "ready" ? "active" : "planned"}`;
    b.textContent = tpl.status === "ready" ? tpl.name : `${tpl.name} (Soon)`;
    if (tpl.status !== "ready") b.disabled = true;
    els.templateTabs.appendChild(b);
  });

  els.styleRow.innerHTML = "";
  Object.values(meta.style_packs).forEach((sp) => {
    const card = document.createElement("button");
    card.type = "button";
    card.className = `style-card ${sp.id === state.selectedStyle ? "active" : ""}`;
    card.innerHTML = `<strong><span class="swatch" style="background:${sp.accent}"></span>${sp.name}</strong><small>${sp.description}</small>`;
    card.addEventListener("click", () => {
      state.selectedStyle = sp.id;
      state.accentTouched = false;
      els.accentColor.value = sp.accent;
      els.styleRow.querySelectorAll(".style-card").forEach((c) => c.classList.remove("active"));
      card.classList.add("active");
      schedulePreviewRefresh();
    });
    els.styleRow.appendChild(card);
  });

  els.newSceneKind.innerHTML = "";
  meta.scene_types.forEach((st) => {
    const opt = document.createElement("option");
    opt.value = st.id;
    opt.textContent = st.name;
    els.newSceneKind.appendChild(opt);
  });

  (meta.voices || []).forEach((v) => {
    const opt = document.createElement("option");
    opt.value = v;
    opt.textContent = v;
    els.voiceName.appendChild(opt);
  });

  renderThumbs();
  renderSceneList();
  await refreshPreview();
}

[
  els.productName,
  els.aspectRatio,
  els.quality,
  els.ctaUrl,
  els.sfxEnabled,
  els.musicEnabled,
  els.musicStyle,
  els.voiceEnabled,
  els.voiceName,
].forEach((el) => el.addEventListener("input", schedulePreviewRefresh));

els.accentColor.addEventListener("input", () => {
  state.accentTouched = true;
  schedulePreviewRefresh();
});

els.voiceRate.addEventListener("input", () => {
  const v = Number(els.voiceRate.value);
  els.rateVal.textContent = v > 0 ? `+${v}` : String(v);
});

els.playPauseBtn.addEventListener("click", () => {
  state.playing = !state.playing;
  els.playPauseBtn.textContent = state.playing ? "Pause" : "Play";
  if (state.playing) {
    state.lastTick = 0;
    state.firedSfx.clear();
    requestAnimationFrame(tickLoop);
  }
});

els.scrubBar.addEventListener("input", () => {
  state.playTime = Number(els.scrubBar.value);
  state.firedSfx.clear();
  drawFrame(state.playTime);
});

els.addSceneBtn.addEventListener("click", () => {
  const kind = els.newSceneKind.value;
  const defaults = {
    brand_wipe: { kind, duration: 2.5, transition: "color_wipe", headline: els.productName.value.toUpperCase(), subtext: "built for", highlight: "speed" },
    kinetic_statement: { kind, duration: 2.8, transition: "color_wipe", badge: "TL;DR", headline: "Ship your product launch in seconds.", highlight: "zero AI cost." },
    card_pop: { kind, duration: 3.1, transition: "wavy_curtain", items: [{ title: "step 1" }, { title: "step 2" }, { title: "step 3" }], stamp: "live now." },
    browser_sim: { kind, duration: 4.2, transition: "color_wipe", headline: "watch it work.", badge: "live demo", sim_mode: state.imageIds.length ? "screenshot_walkthrough" : "status_flip", browser_url: els.ctaUrl.value || "app.io", button_label: "launch", success_text: "done!", image_id: state.imageIds[0] || null, hotspot_x: 0.55, hotspot_y: 0.45 },
    typing_cta: { kind, duration: 3.6, transition: "color_wipe", headline: "get started", highlight: "for free.", typing_placeholder: "you@company.com", typing_text: "hello@example.com", button_label: "JOIN NOW", success_text: "You're in." },
  };
  state.scenes.push({ id: `sc_${Date.now()}`, ...defaults[kind] });
  renderSceneList();
  schedulePreviewRefresh();
});

async function autoBuildFromProduct(imported) {
  if (imported.product_name) els.productName.value = imported.product_name;
  if (imported.cta_url !== undefined) els.ctaUrl.value = imported.cta_url;
  if (imported.accent_color) {
    els.accentColor.value = imported.accent_color;
    state.accentTouched = true;
  }
  if (Array.isArray(imported.image_ids) && imported.image_ids.length) {
    state.imageIds.push(...imported.image_ids);
    renderThumbs();
  }
  const req = {
    ...buildPayload(),
    scenes: null,
    tagline: imported.tagline || "",
    problem_hook: imported.problem_hook || "",
    features: imported.features || [],
    cta_text: imported.cta_text || "Try it today",
  };
  const res = await fetch("/api/generate-scenes", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(req),
  });
  if (res.ok) {
    const data = await res.json();
    state.scenes = data.scenes;
    renderSceneList();
    await refreshPreview();
  }
}

els.rebuildScenesBtn.addEventListener("click", () => autoBuildFromProduct({ product_name: els.productName.value }));

els.loadSampleBtn.addEventListener("click", () => {
  els.productName.value = "akipoly";
  els.ctaUrl.value = "akipoly.xyz";
  state.selectedStyle = "neo_brutal";
  state.accentTouched = false;
  els.accentColor.value = "#FFE600";
  state.scenes = structuredClone(DEMO_SCENES);
  renderSceneList();
  refreshPreview();
});

els.scrapeBtn.addEventListener("click", async () => {
  const url = els.scrapeUrl.value.trim();
  if (!url) return;
  els.scrapeBtn.disabled = true;
  els.scrapeBtn.textContent = "Importing...";
  try {
    const res = await fetch("/api/scrape", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Import failed");
    await autoBuildFromProduct(data);
  } catch (err) {
    alert(err.message);
  } finally {
    els.scrapeBtn.disabled = false;
    els.scrapeBtn.textContent = "Import URL";
  }
});

els.parseTextBtn.addEventListener("click", async () => {
  const text = els.rawBrief.value.trim();
  if (!text) return;
  const res = await fetch("/api/parse-text", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text }),
  });
  const data = await res.json();
  if (!res.ok) return alert(data.detail || "Parse failed");
  await autoBuildFromProduct(data);
});

els.logoUpload.addEventListener("change", async () => {
  const f = els.logoUpload.files[0];
  if (!f) return;
  const fd = new FormData();
  fd.append("file", f);
  const res = await fetch("/api/upload", { method: "POST", body: fd });
  if (res.ok) {
    const d = await res.json();
    state.logoId = d.file_id;
    loadImageToCache(d.file_id);
    els.clearLogoBtn.classList.remove("hidden");
    schedulePreviewRefresh();
  }
});

els.clearLogoBtn.addEventListener("click", () => {
  state.logoId = null;
  els.clearLogoBtn.classList.add("hidden");
  schedulePreviewRefresh();
});

els.imageUpload.addEventListener("change", async () => {
  for (const file of els.imageUpload.files) {
    const fd = new FormData();
    fd.append("file", file);
    const res = await fetch("/api/upload", { method: "POST", body: fd });
    if (res.ok) {
      const data = await res.json();
      state.imageIds.push(data.file_id);
    }
  }
  els.imageUpload.value = "";
  renderThumbs();
  renderSceneList();
  schedulePreviewRefresh();
});

els.renderBtn.addEventListener("click", async () => {
  clearInterval(state.pollTimer);
  els.renderBtn.disabled = true;
  els.videoResult.classList.add("hidden");
  els.progressFill.style.width = "4%";
  els.jobStatusText.textContent = "Submitting render job...";

  try {
    const res = await fetch("/api/render", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(buildPayload()),
    });
    const { job_id } = await res.json();

    state.pollTimer = setInterval(async () => {
      const jr = await fetch(`/api/jobs/${job_id}`);
      const job = await jr.json();
      els.progressFill.style.width = `${job.progress || 0}%`;
      els.jobStatusText.textContent = job.message || job.status;
      if (job.status === "done") {
        clearInterval(state.pollTimer);
        els.renderBtn.disabled = false;
        els.outputVideo.src = job.video_url;
        els.downloadLink.href = job.video_url;
        els.downloadLink.download = `${(els.productName.value || "launch").toLowerCase().replace(/\s+/g, "-")}.mp4`;
        els.videoResult.classList.remove("hidden");
      } else if (job.status === "error") {
        clearInterval(state.pollTimer);
        els.renderBtn.disabled = false;
      }
    }, 600);
  } catch (err) {
    els.renderBtn.disabled = false;
    els.jobStatusText.textContent = err.message;
  }
});

init();
