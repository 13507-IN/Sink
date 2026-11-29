const state = {
  videoForms: [],
  stylePacks: {},
  sceneTypes: [],
  exportPresets: [],
  selectedTemplate: "product_promo",
  selectedForm: "screen_tour",
  selectedStyle: "auto_brand",
  variation: 0,
  siteCategory: "",
  accentTouched: false,
  logoId: null,
  imageIds: [],
  recordingId: null,
  highlightClips: [],
  importedMeta: { features: [], problem_hook: "", cta_text: "Try it free today" },
  imageCache: {},
  scenes: [],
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
  modeBtns: document.querySelectorAll(".mode-btn"),
  modeScreenshots: document.getElementById("modeScreenshots"),
  modeRecording: document.getElementById("modeRecording"),
  scrapeUrl: document.getElementById("scrapeUrl"),
  scrapeBtn: document.getElementById("scrapeBtn"),
  rawBrief: document.getElementById("rawBrief"),
  parseTextBtn: document.getElementById("parseTextBtn"),
  imageUpload: document.getElementById("imageUpload"),
  uploadedThumbs: document.getElementById("uploadedThumbs"),
  recordingUpload: document.getElementById("recordingUpload"),
  recordingDropLabel: document.getElementById("recordingDropLabel"),
  recordingStatus: document.getElementById("recordingStatus"),
  clipList: document.getElementById("clipList"),
  buildFromClipsBtn: document.getElementById("buildFromClipsBtn"),
  videoFormGrid: document.getElementById("videoFormGrid"),
  styleRow: document.getElementById("styleRow"),
  productName: document.getElementById("productName"),
  tagline: document.getElementById("tagline"),
  ctaUrl: document.getElementById("ctaUrl"),
  aspectRatio: document.getElementById("aspectRatio"),
  quality: document.getElementById("quality"),
  accentColor: document.getElementById("accentColor"),
  logoUpload: document.getElementById("logoUpload"),
  clearLogoBtn: document.getElementById("clearLogoBtn"),
  newSceneKind: document.getElementById("newSceneKind"),
  addSceneBtn: document.getElementById("addSceneBtn"),
  remixScenesBtn: document.getElementById("remixScenesBtn"),
  rebuildScenesBtn: document.getElementById("rebuildScenesBtn"),
  sceneList: document.getElementById("sceneList"),
  sfxEnabled: document.getElementById("sfxEnabled"),
  musicEnabled: document.getElementById("musicEnabled"),
  beatSync: document.getElementById("beatSync"),
  bpmBadge: document.getElementById("bpmBadge"),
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
  timelineTrack: document.getElementById("timelineTrack"),
  timelinePlayhead: document.getElementById("timelinePlayhead"),
  exportPresetRow: document.getElementById("exportPresetRow"),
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

function playLiveSfx(kind) {
  if (!els.sfxEnabled.checked) return;
  try {
    if (!state.audioCtx) state.audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    const ctx = state.audioCtx;
    if (ctx.state === "suspended") ctx.resume();
    const now = ctx.currentTime;
    if (kind === "pop") {
      const o = ctx.createOscillator();
      const g = ctx.createGain();
      o.frequency.setValueAtTime(380, now);
      o.frequency.exponentialRampToValueAtTime(880, now + 0.07);
      g.gain.setValueAtTime(0.15, now);
      g.gain.exponentialRampToValueAtTime(0.001, now + 0.08);
      o.connect(g).connect(ctx.destination);
      o.start(now);
      o.stop(now + 0.085);
    } else if (kind === "click") {
      const o = ctx.createOscillator();
      const g = ctx.createGain();
      o.type = "triangle";
      o.frequency.setValueAtTime(1400, now);
      o.frequency.exponentialRampToValueAtTime(280, now + 0.04);
      g.gain.setValueAtTime(0.2, now);
      g.gain.exponentialRampToValueAtTime(0.001, now + 0.045);
      o.connect(g).connect(ctx.destination);
      o.start(now);
      o.stop(now + 0.05);
    } else if (kind === "key") {
      const o = ctx.createOscillator();
      const g = ctx.createGain();
      o.type = "square";
      o.frequency.setValueAtTime(1850, now);
      g.gain.setValueAtTime(0.05, now);
      g.gain.exponentialRampToValueAtTime(0.001, now + 0.025);
      o.connect(g).connect(ctx.destination);
      o.start(now);
      o.stop(now + 0.03);
    } else if (kind === "snap") {
      const o = ctx.createOscillator();
      const g = ctx.createGain();
      o.type = "sine";
      o.frequency.setValueAtTime(2100, now);
      o.frequency.exponentialRampToValueAtTime(600, now + 0.03);
      g.gain.setValueAtTime(0.12, now);
      g.gain.exponentialRampToValueAtTime(0.001, now + 0.035);
      o.connect(g).connect(ctx.destination);
      o.start(now);
      o.stop(now + 0.04);
    } else if (kind === "slide_in") {
      const o = ctx.createOscillator();
      const g = ctx.createGain();
      o.type = "sine";
      o.frequency.setValueAtTime(210, now);
      o.frequency.exponentialRampToValueAtTime(620, now + 0.16);
      g.gain.setValueAtTime(0.11, now);
      g.gain.exponentialRampToValueAtTime(0.001, now + 0.18);
      o.connect(g).connect(ctx.destination);
      o.start(now);
      o.stop(now + 0.19);
    } else if (kind === "bass_drop") {
      const o = ctx.createOscillator();
      const g = ctx.createGain();
      o.frequency.setValueAtTime(135, now);
      o.frequency.exponentialRampToValueAtTime(42, now + 0.25);
      g.gain.setValueAtTime(0.24, now);
      g.gain.exponentialRampToValueAtTime(0.001, now + 0.30);
      o.connect(g).connect(ctx.destination);
      o.start(now);
      o.stop(now + 0.32);
    } else if (kind === "sparkle") {
      [2093, 2637, 3136].forEach((freq, i) => {
        const o = ctx.createOscillator();
        const g = ctx.createGain();
        o.frequency.setValueAtTime(freq, now + i * 0.028);
        g.gain.setValueAtTime(0.06, now + i * 0.028);
        g.gain.exponentialRampToValueAtTime(0.001, now + i * 0.028 + 0.12);
        o.connect(g).connect(ctx.destination);
        o.start(now + i * 0.028);
        o.stop(now + i * 0.028 + 0.13);
      });
    } else if (kind === "notification") {
      [784, 987.77].forEach((freq, i) => {
        const o = ctx.createOscillator();
        const g = ctx.createGain();
        o.frequency.setValueAtTime(freq, now + i * 0.075);
        g.gain.setValueAtTime(0.13, now + i * 0.075);
        g.gain.exponentialRampToValueAtTime(0.001, now + i * 0.075 + 0.16);
        o.connect(g).connect(ctx.destination);
        o.start(now + i * 0.075);
        o.stop(now + i * 0.075 + 0.18);
      });
    } else if (kind === "ding") {
      const o = ctx.createOscillator();
      const g = ctx.createGain();
      o.frequency.setValueAtTime(880, now);
      g.gain.setValueAtTime(0.14, now);
      g.gain.exponentialRampToValueAtTime(0.001, now + 0.42);
      o.connect(g).connect(ctx.destination);
      o.start(now);
      o.stop(now + 0.44);
    } else if (kind === "chime") {
      [587.33, 880].forEach((freq, i) => {
        const o = ctx.createOscillator();
        const g = ctx.createGain();
        o.frequency.setValueAtTime(freq, now + i * 0.08);
        g.gain.setValueAtTime(0.14, now + i * 0.08);
        g.gain.exponentialRampToValueAtTime(0.001, now + i * 0.08 + 0.32);
        o.connect(g).connect(ctx.destination);
        o.start(now + i * 0.08);
        o.stop(now + i * 0.08 + 0.34);
      });
    } else if (kind === "whoosh") {
      const len = Math.floor(ctx.sampleRate * 0.22);
      const buf = ctx.createBuffer(1, len, ctx.sampleRate);
      const d = buf.getChannelData(0);
      for (let i = 0; i < len; i++) d[i] = (Math.random() * 2 - 1) * Math.sin((i / len) * Math.PI);
      const src = ctx.createBufferSource();
      src.buffer = buf;
      const f = ctx.createBiquadFilter();
      f.type = "bandpass";
      f.frequency.setValueAtTime(500, now);
      f.frequency.exponentialRampToValueAtTime(1600, now + 0.22);
      const g = ctx.createGain();
      g.gain.setValueAtTime(0.15, now);
      src.connect(f).connect(g).connect(ctx.destination);
      src.start(now);
    }
  } catch {
    // ignore autoplay restriction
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
      rebuildScenesFromForm();
    });
    els.uploadedThumbs.appendChild(box);
  });
}

function renderHighlightClips() {
  els.clipList.innerHTML = "";
  if (!state.highlightClips.length) {
    els.buildFromClipsBtn.classList.add("hidden");
    return;
  }
  els.buildFromClipsBtn.classList.remove("hidden");
  state.highlightClips.forEach((clip, idx) => {
    if (clip.thumb_id) loadImageToCache(clip.thumb_id);
    const row = document.createElement("div");
    row.className = "clip-row";
    row.innerHTML = `
      <input type="checkbox" ${clip.enabled !== false ? "checked" : ""} />
      <img src="${clip.thumb_id ? `/uploads/${clip.thumb_id}` : ""}" alt="Clip preview" />
      <div>
        <input type="text" value="${esc(clip.label)}" placeholder="Step label" />
        <small class="hint">${clip.start_sec.toFixed(1)}s – ${clip.end_sec.toFixed(1)}s · Activity ${clip.activity_score} · Zoom (${Math.round(clip.focus_x * 100)}%, ${Math.round(clip.focus_y * 100)}%)</small>
      </div>
      <span class="meta-pill">${clip.duration.toFixed(1)}s</span>
    `;
    row.querySelector('input[type="checkbox"]').addEventListener("change", (ev) => {
      clip.enabled = ev.target.checked;
    });
    row.querySelector('input[type="text"]').addEventListener("input", (ev) => {
      clip.label = ev.target.value;
    });
    els.clipList.appendChild(row);
  });
}

function renderFormCards() {
  els.videoFormGrid.innerHTML = "";
  state.videoForms.forEach((vf) => {
    const card = document.createElement("button");
    card.type = "button";
    card.className = `style-card ${vf.id === state.selectedForm ? "active" : ""}`;
    card.innerHTML = `<strong>${vf.name}</strong><small>${vf.description}</small>`;
    card.addEventListener("click", () => {
      state.selectedForm = vf.id;
      if (vf.id === "craft_collage" && state.stylePacks.paper_craft) {
        state.selectedStyle = "paper_craft";
        state.accentTouched = false;
        els.accentColor.value = state.stylePacks.paper_craft.accent;
        renderStyleCards();
      }
      renderFormCards();
      rebuildScenesFromForm();
    });
    els.videoFormGrid.appendChild(card);
  });
}

function renderStyleCards() {
  els.styleRow.innerHTML = "";
  Object.values(state.stylePacks).forEach((sp) => {
    const card = document.createElement("button");
    card.type = "button";
    card.className = `style-card ${sp.id === state.selectedStyle ? "active" : ""}`;
    card.innerHTML = `<strong><span class="swatch" style="background:${sp.accent}"></span>${sp.name}</strong><small>${sp.description}</small>`;
    card.addEventListener("click", () => {
      state.selectedStyle = sp.id;
      state.accentTouched = false;
      els.accentColor.value = sp.accent;
      renderStyleCards();
      schedulePreviewRefresh();
    });
    els.styleRow.appendChild(card);
  });
}

const SCENE_COLORS = {
  brand_wipe: "#FFE600",
  kinetic_statement: "#38BDF8",
  showcase_3d: "#F59E0B",
  ui_explode: "#EC4899",
  card_pop: "#A7F3A0",
  feature_ticker: "#F472B6",
  split_compare: "#FB923C",
  logo_parade: "#C084FC",
  code_snippet: "#2DD4BF",
  browser_sim: "#60A5FA",
  screenshot_scroll: "#818CF8",
  bento_grid: "#34D399",
  video_clip: "#FBBF24",
  typing_cta: "#F87171",
};

function renderExportPresets() {
  if (!els.exportPresetRow) return;
  els.exportPresetRow.innerHTML = "";
  (state.exportPresets || []).forEach((p) => {
    const b = document.createElement("button");
    b.type = "button";
    const active = els.aspectRatio.value === p.aspect_ratio && els.quality.value === p.quality;
    b.className = `preset-pill ${active ? "active" : ""}`;
    b.textContent = `${p.name} (${p.aspect_ratio} ${p.quality.toUpperCase()})`;
    b.addEventListener("click", async () => {
      els.aspectRatio.value = p.aspect_ratio;
      els.quality.value = p.quality;
      renderExportPresets();
      await rebuildScenesFromForm();
    });
    els.exportPresetRow.appendChild(b);
  });
}

function renderTimelineTrack() {
  if (!els.timelineTrack) return;
  const sb = state.storyboard;
  els.timelineTrack.querySelectorAll(".timeline-block").forEach((el) => el.remove());
  if (!sb || !sb.scenes.length) return;
  const total = Math.max(0.1, sb.total_duration);
  sb.scenes.forEach((sc, idx) => {
    const blk = document.createElement("button");
    blk.type = "button";
    blk.className = "timeline-block";
    blk.style.flex = `${sc.duration / total} 0 0`;
    blk.style.background = SCENE_COLORS[sc.kind] || "#94A3B8";
    blk.title = `#${idx + 1} ${sc.kind} (${sc.duration.toFixed(1)}s)`;
    blk.textContent = `${idx + 1}. ${sc.kind.replace("_", " ")} (${sc.duration.toFixed(1)}s)`;
    blk.addEventListener("click", () => {
      state.playTime = sc.start_time + 0.04;
      state.firedSfx.clear();
      drawFrame(state.playTime);
    });
    els.timelineTrack.insertBefore(blk, els.timelinePlayhead);
  });
}

function renderSceneList() {
  els.sceneList.innerHTML = "";
  state.scenes.forEach((sc, idx) => {
    const card = document.createElement("div");
    card.className = "scene-card";
    const typeInfo = state.sceneTypes.find((t) => t.id === sc.kind) || { name: sc.kind };
    const transOpts = ["color_wipe", "wavy_curtain", "slide_left", "zoom_through", "morph_circle", "crossfade", "none"]
      .map((tr) => `<option value="${tr}" ${sc.transition === tr ? "selected" : ""}>${tr.replace("_", " ")}</option>`)
      .join("");
    const deviceOpts = [
      ["browser", "Browser Frame"],
      ["laptop", "Laptop Mockup"],
      ["phone", "Phone Mockup"],
    ]
      .map(([v, l]) => `<option value="${v}" ${(sc.device_frame || "browser") === v ? "selected" : ""}>${l}</option>`)
      .join("");
    const imgOpts = [`<option value="">(None / Auto)</option>`]
      .concat(state.imageIds.map((id, i) => `<option value="${id}" ${sc.image_id === id ? "selected" : ""}>Screenshot #${i + 1}</option>`))
      .join("");

    let bodyHtml = "";
    if (sc.kind === "brand_wipe") {
      bodyHtml = `
        <div class="field-grid three">
          <label class="field"><span>Big Title</span><input type="text" data-k="headline" value="${esc(sc.headline)}" /></label>
          <label class="field"><span>Subtitle</span><input type="text" data-k="subtext" value="${esc(sc.subtext)}" /></label>
          <label class="field"><span>Sticker / URL</span><input type="text" data-k="highlight" value="${esc(sc.highlight)}" /></label>
        </div>`;
    } else if (sc.kind === "kinetic_statement") {
      bodyHtml = `
        <div class="field-grid three">
          <label class="field"><span>Tag Pill</span><input type="text" data-k="badge" value="${esc(sc.badge)}" /></label>
          <label class="field"><span>Statement</span><input type="text" data-k="headline" value="${esc(sc.headline)}" /></label>
          <label class="field"><span>Sticker Highlight</span><input type="text" data-k="highlight" value="${esc(sc.highlight)}" /></label>
        </div>`;
    } else if (sc.kind === "card_pop") {
      const itemsTxt = (sc.items || []).map((i) => i.title || i.label || "").join(", ");
      bodyHtml = `
        <div class="field-grid">
          <label class="field"><span>Cards (comma-separated)</span><input type="text" data-k="items_csv" value="${esc(itemsTxt)}" /></label>
          <label class="field"><span>Tilted Stamp</span><input type="text" data-k="stamp" value="${esc(sc.stamp)}" /></label>
        </div>`;
    } else if (sc.kind === "feature_ticker") {
      const itemsTxt = (sc.items || []).map((i) => i.title || i.label || "").join(", ");
      bodyHtml = `
        <div class="field-grid three">
          <label class="field"><span>Badge</span><input type="text" data-k="badge" value="${esc(sc.badge)}" /></label>
          <label class="field"><span>Headline</span><input type="text" data-k="headline" value="${esc(sc.headline)}" /></label>
          <label class="field"><span>Ticker Pills (comma-separated)</span><input type="text" data-k="items_csv" value="${esc(itemsTxt)}" /></label>
        </div>`;
    } else if (sc.kind === "split_compare") {
      bodyHtml = `
        <div class="field-grid">
          <label class="field"><span>Comparison Headline</span><input type="text" data-k="headline" value="${esc(sc.headline)}" /></label>
          <label class="field"><span>After Side Screenshot</span><select data-k="image_id">${imgOpts}</select></label>
        </div>`;
    } else if (sc.kind === "logo_parade") {
      const itemsTxt = (sc.items || []).map((i) => i.title || i.label || "").join(", ");
      bodyHtml = `
        <div class="field-grid three">
          <label class="field"><span>Headline</span><input type="text" data-k="headline" value="${esc(sc.headline)}" /></label>
          <label class="field"><span>Badges (comma-separated)</span><input type="text" data-k="items_csv" value="${esc(itemsTxt)}" /></label>
          <label class="field"><span>Rating Badge</span><input type="text" data-k="subtext" value="${esc(sc.subtext)}" /></label>
        </div>`;
    } else if (sc.kind === "code_snippet") {
      bodyHtml = `
        <div class="field-grid">
          <label class="field"><span>Headline</span><input type="text" data-k="headline" value="${esc(sc.headline)}" /></label>
          <label class="field"><span>File Tab Name</span><input type="text" data-k="browser_url" value="${esc(sc.browser_url)}" /></label>
        </div>`;
    } else if (sc.kind === "showcase_3d") {
      const itemsTxt = (sc.items || []).map((i) => i.title || i.label || "").join(", ");
      bodyHtml = `
        <div class="field-grid three">
          <label class="field"><span>Header</span><input type="text" data-k="headline" value="${esc(sc.headline)}" /></label>
          <label class="field"><span>Callout Labels (comma-separated)</span><input type="text" data-k="items_csv" value="${esc(itemsTxt)}" /></label>
          <label class="field"><span>Screenshot</span><select data-k="image_id">${imgOpts}</select></label>
        </div>`;
    } else if (sc.kind === "ui_explode") {
      const itemsTxt = (sc.items || []).map((i) => i.title || i.label || "").join(", ");
      bodyHtml = `
        <div class="field-grid three">
          <label class="field"><span>Headline</span><input type="text" data-k="headline" value="${esc(sc.headline)}" /></label>
          <label class="field"><span>Slice Tags (comma-separated)</span><input type="text" data-k="items_csv" value="${esc(itemsTxt)}" /></label>
          <label class="field"><span>Source Screenshot</span><select data-k="image_id">${imgOpts}</select></label>
        </div>`;
    } else if (sc.kind === "screenshot_scroll") {
      bodyHtml = `
        <div class="field-grid four">
          <label class="field"><span>Header Label</span><input type="text" data-k="headline" value="${esc(sc.headline)}" /></label>
          <label class="field"><span>Callout Pill</span><input type="text" data-k="subtext" value="${esc(sc.subtext)}" /></label>
          <label class="field"><span>Device Frame</span><select data-k="device_frame">${deviceOpts}</select></label>
          <label class="field"><span>Screenshot</span><select data-k="image_id">${imgOpts}</select></label>
        </div>`;
    } else if (sc.kind === "bento_grid") {
      bodyHtml = `
        <div class="field-grid">
          <label class="field"><span>Showcase Headline</span><input type="text" data-k="headline" value="${esc(sc.headline)}" /></label>
          <label class="field"><span>Uses uploaded screenshots (${state.imageIds.length})</span><input type="text" disabled value="Multi-screenshot collage" /></label>
        </div>`;
    } else if (sc.kind === "video_clip") {
      bodyHtml = `
        <div class="field-grid three">
          <label class="field"><span>Step Title</span><input type="text" data-k="headline" value="${esc(sc.headline)}" /></label>
          <label class="field"><span>Device Frame</span><select data-k="device_frame">${deviceOpts}</select></label>
          <label class="field"><span>Source Range (s)</span><input type="text" disabled value="${(sc.clip_start || 0).toFixed(1)}s – ${(sc.clip_end || 3).toFixed(1)}s" /></label>
        </div>`;
    } else if (sc.kind === "browser_sim") {
      const modeOpts = [
        ["screenshot_walkthrough", "Screenshot Cursor Zoom"],
        ["status_flip", "Status Flip + Click"],
        ["metric_counter", "Animated Metric Counters"],
      ]
        .map(([v, l]) => `<option value="${v}" ${sc.sim_mode === v ? "selected" : ""}>${l}</option>`)
        .join("");
      const chosenImg = sc.image_id || state.imageIds[0];
      const hotspotHtml =
        sc.sim_mode === "screenshot_walkthrough" && chosenImg
          ? `<div class="hotspot-picker" title="Click where cursor should zoom"><img src="/uploads/${chosenImg}" /><div class="hotspot-dot" style="left:${(sc.hotspot_x || 0.55) * 100}%;top:${(sc.hotspot_y || 0.45) * 100}%"></div></div>`
          : "";
      bodyHtml = `
        <div class="field-grid four">
          <label class="field"><span>Mode</span><select data-k="sim_mode">${modeOpts}</select></label>
          <label class="field"><span>Device Frame</span><select data-k="device_frame">${deviceOpts}</select></label>
          <label class="field"><span>Header</span><input type="text" data-k="headline" value="${esc(sc.headline)}" /></label>
          <label class="field"><span>Screenshot</span><select data-k="image_id">${imgOpts}</select></label>
        </div>
        <div class="field-grid">
          <label class="field"><span>Browser URL</span><input type="text" data-k="browser_url" value="${esc(sc.browser_url)}" /></label>
          <label class="field"><span>Callout / Success Pill</span><input type="text" data-k="success_text" value="${esc(sc.success_text)}" /></label>
        </div>
        ${hotspotHtml}`;
    } else if (sc.kind === "typing_cta") {
      bodyHtml = `
        <div class="field-grid three">
          <label class="field"><span>Headline</span><input type="text" data-k="headline" value="${esc(sc.headline)}" /></label>
          <label class="field"><span>Sticker</span><input type="text" data-k="highlight" value="${esc(sc.highlight)}" /></label>
          <label class="field"><span>Typed Text</span><input type="text" data-k="typing_text" value="${esc(sc.typing_text)}" /></label>
        </div>`;
    }

    card.innerHTML = `
      <div class="scene-card-head">
        <span class="scene-badge">#${idx + 1} · ${esc(typeInfo.name)}</span>
        <div class="scene-actions">
          <label class="hint">Sec <input type="number" min="1.5" max="10" step="0.2" style="width:56px" data-k="duration" value="${sc.duration}" /></label>
          <select style="width:116px" data-k="transition">${transOpts}</select>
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
            .slice(0, 6)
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

function buildPayload(includeScenes = true) {
  return {
    template: state.selectedTemplate || "product_promo",
    video_form: state.selectedForm,
    style_pack: state.selectedStyle,
    variation: state.variation || 0,
    site_category: state.siteCategory || "",
    product_name: els.productName.value.trim() || "PulseDesk",
    tagline: els.tagline.value.trim(),
    problem_hook: state.importedMeta.problem_hook || "",
    features: state.importedMeta.features || [],
    cta_text: state.importedMeta.cta_text || "Try it free today",
    cta_url: els.ctaUrl.value.trim(),
    aspect_ratio: els.aspectRatio.value,
    quality: els.quality.value,
    accent_color: state.accentTouched ? els.accentColor.value : null,
    logo_id: state.logoId,
    image_ids: state.imageIds,
    recording_id: state.recordingId,
    highlight_clips: state.highlightClips.filter((c) => c.enabled !== false),
    scenes: includeScenes && state.scenes.length ? state.scenes : null,
    voice_enabled: els.voiceEnabled.checked,
    voice_rate: Number(els.voiceRate.value),
    voice_name: els.voiceName.value || null,
    music_enabled: els.musicEnabled.checked,
    music_style: els.musicStyle.value,
    beat_sync: els.beatSync ? els.beatSync.checked : true,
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
      body: JSON.stringify(buildPayload(true)),
    });
    if (!res.ok) return;
    const sb = await res.json();
    state.storyboard = sb;
    if (sb.logo_id) loadImageToCache(sb.logo_id);
    sb.scenes.forEach((s) => {
      if (s.image_id) loadImageToCache(s.image_id);
      (s.image_ids || []).forEach(loadImageToCache);
    });
    els.previewCanvas.width = sb.width;
    els.previewCanvas.height = sb.height;
    els.scrubBar.max = sb.total_duration;
    els.durationBadge.textContent = `${sb.total_duration.toFixed(1)}s · ${sb.width}×${sb.height}`;
    if (els.bpmBadge) {
      const syncLabel = els.beatSync && els.beatSync.checked && els.musicStyle.value !== "none" ? "Beat-Sync ON" : "Free timing";
      els.bpmBadge.textContent = `${Math.round(sb.bpm || 124)} BPM · ${syncLabel}`;
    }
    renderTimelineTrack();
    renderExportPresets();
    if (state.playTime > sb.total_duration) state.playTime = 0;
    drawFrame(state.playTime);
  } catch (err) {
    console.error(err);
  }
}

async function rebuildScenesFromForm() {
  const res = await fetch("/api/generate-scenes", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(buildPayload(false)),
  });
  if (res.ok) {
    const data = await res.json();
    state.scenes = data.scenes;
    renderSceneList();
    await refreshPreview();
  }
}

// --- 1:1 Canvas Motion Renderer ---
const clamp01 = (x) => Math.max(0, Math.min(1, x));
const easeOutCubic = (t) => 1 - Math.pow(1 - clamp01(t), 3);
const easeOutBack = (t) => {
  const x = clamp01(t);
  return 1 + 2.70158 * Math.pow(x - 1, 3) + 1.70158 * Math.pow(x - 1, 2);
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
  const bw = ctx.measureText(text).width + size * 1.1;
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

function isDarkTheme(theme) {
  return theme.is_dark === true || theme.id === "dark_saas";
}

function isCraftTheme(theme) {
  return theme.is_craft === true || theme.id === "paper_craft";
}

function craftTime(t, isCraft) {
  return isCraft ? Math.floor(t * 10) / 10 : t;
}

function drawTapeStrip(ctx, cx, cy, angleDeg = -28, len = 52, thick = 16) {
  ctx.save();
  ctx.translate(cx, cy);
  ctx.rotate((angleDeg * Math.PI) / 180);
  ctx.fillStyle = "rgba(246, 232, 192, 0.85)";
  ctx.strokeStyle = "rgba(196, 178, 134, 0.85)";
  ctx.lineWidth = 1.5;
  ctx.beginPath();
  ctx.rect(-len / 2, -thick / 2, len, thick);
  ctx.fill();
  ctx.stroke();
  ctx.restore();
}

function drawParticles(ctx, w, h, theme, localT, count = 14, onWipe = false) {
  const base = Math.min(w, h);
  const pal = onWipe ? [theme.surface, theme.wipe_text, ...(theme.card_palette || [])] : (theme.card_palette || [theme.accent]);
  for (let i = 0; i < count; i++) {
    const bx = ((i * 73) % 97) / 97;
    const by = ((i * 41) % 89) / 89;
    const vx = ((i % 5) - 2) * 0.012;
    const vy = -(0.028 + (i % 4) * 0.01);
    const sz = Math.max(2, base * (0.005 + (i % 3) * 0.0025));
    const px = (((bx + vx * localT + 0.015 * Math.sin(localT * 1.6 + i)) % 1 + 1) % 1) * w;
    const py = (((by + vy * localT) % 1 + 1) % 1) * h;
    ctx.save();
    ctx.globalAlpha = 0.22 + 0.25 * (0.5 + 0.5 * Math.sin(localT * 2.2 + i));
    ctx.fillStyle = pal[i % pal.length];
    ctx.strokeStyle = pal[i % pal.length];
    if (i % 3 === 0) {
      ctx.beginPath();
      ctx.arc(px, py, sz, 0, Math.PI * 2);
      ctx.fill();
    } else if (i % 3 === 1) {
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.arc(px, py, sz + 1, 0, Math.PI * 2);
      ctx.stroke();
    } else {
      ctx.translate(px, py);
      ctx.rotate(localT * 1.4 + i);
      ctx.fillRect(-sz, -sz, sz * 2, sz * 2);
    }
    ctx.restore();
  }
}

function drawGlowRing(ctx, cx, cy, baseR, colorHex, localT, intensity = 0.35) {
  const pulse = 1 + 0.09 * Math.sin(localT * 3.8);
  const r = baseR * 1.4 * pulse;
  ctx.save();
  const rg = ctx.createRadialGradient(cx, cy, 4, cx, cy, r);
  rg.addColorStop(0, colorHex);
  rg.addColorStop(1, "rgba(0,0,0,0)");
  ctx.globalAlpha = intensity;
  ctx.fillStyle = rg;
  ctx.beginPath();
  ctx.arc(cx, cy, r, 0, Math.PI * 2);
  ctx.fill();
  ctx.globalAlpha = intensity * 0.65;
  ctx.strokeStyle = colorHex;
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.arc(cx, cy, baseR * 1.15 * (1 + 0.05 * Math.cos(localT * 3)), 0, Math.PI * 2);
  ctx.stroke();
  ctx.restore();
}

function drawPaper(ctx, w, h, theme, localT = 0) {
  const g = ctx.createLinearGradient(0, 0, 0, h);
  g.addColorStop(0, theme.bg_top);
  g.addColorStop(1, theme.bg_bottom);
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, w, h);

  if (isDarkTheme(theme)) {
    const blobs = [
      [0.25 + 0.14 * Math.sin(localT * 0.85), 0.28 + 0.12 * Math.cos(localT * 0.7), theme.accent],
      [0.78 + 0.12 * Math.cos(localT * 0.65), 0.72 + 0.14 * Math.sin(localT * 0.9), theme.secondary || (theme.card_palette && theme.card_palette[1]) || theme.accent],
    ];
    blobs.forEach(([bx, by, col]) => {
      const rg = ctx.createRadialGradient(w * bx, h * by, 10, w * bx, h * by, Math.max(w, h) * 0.45);
      rg.addColorStop(0, col);
      rg.addColorStop(1, "rgba(0,0,0,0)");
      ctx.save();
      ctx.globalAlpha = 0.2;
      ctx.fillStyle = rg;
      ctx.fillRect(0, 0, w, h);
      ctx.restore();
    });
  }

  if (isCraftTheme(theme)) {
    ctx.strokeStyle = "rgba(155, 134, 98, 0.14)";
    ctx.lineWidth = 1;
    for (let y = 0; y < h; y += 18) {
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(w, y);
      ctx.stroke();
    }
  }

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

function drawBrowserShell(ctx, sb, sc, localT) {
  const { width: w, height: h, theme } = sb;
  const base = Math.min(w, h);
  const bw = theme.border_width || 2;
  const sh = theme.shadow_offset || 0;
  const device = sc.device_frame || "browser";
  const headY = h * 0.095;
  ctx.font = `700 ${Math.max(15, Math.round(base * 0.036))}px "Segoe UI", sans-serif`;
  ctx.fillStyle = theme.text;
  ctx.textAlign = "left";
  ctx.textBaseline = "middle";
  if (sc.headline) ctx.fillText(sc.headline, w * 0.08, headY);
  if (sc.badge) {
    ctx.font = `700 ${Math.max(11, Math.round(base * 0.022))}px "Segoe UI", sans-serif`;
    const pw = ctx.measureText(sc.badge).width + 24;
    const ph = 26;
    drawBoxShadow(ctx, w * 0.92 - pw, headY - ph / 2, pw, ph, ph / 2, theme.card_palette[0], theme.border, 2, 2);
    ctx.fillStyle = theme.accent_text;
    ctx.textAlign = "center";
    ctx.fillText(sc.badge, w * 0.92 - pw / 2, headY);
  }

  const floatY = (1 - easeOutCubic(localT / 0.4)) * h * 0.045;

  if (device === "laptop") {
    const lidX = w * 0.11;
    const lidW = w - 2 * lidX;
    const lidH = h * 0.67;
    const lidY = h * 0.185 + floatY + Math.sin(localT * 2.1) * 2.5;
    const bezel = Math.max(10, base * 0.02);
    drawBoxShadow(ctx, lidX, lidY, lidW, lidH, 14, "#181c26", "#4b5569", 2, Math.max(5, sh));
    ctx.fillStyle = "#0e1016";
    ctx.fillRect(w / 2 - lidW * 0.045, lidY + 2, lidW * 0.09, bezel - 2);
    ctx.fillStyle = "#38bdf8";
    ctx.beginPath();
    ctx.arc(w / 2, lidY + 6, 2, 0, Math.PI * 2);
    ctx.fill();
    const dpad = w * 0.045;
    drawBoxShadow(ctx, lidX - dpad, lidY + lidH + 2, lidW + dpad * 2, Math.max(11, h * 0.025), 5, "#94a3b8", "#475569", 2, 0);
    return [lidX + bezel, lidY + bezel + 2, lidW - 2 * bezel, lidH - 2 * bezel - 2];
  }

  if (device === "phone") {
    const phH = h * 0.75;
    const phW = Math.min(w * 0.78, Math.max(210, phH * 0.5));
    const phX = (w - phW) / 2;
    const phY = h * 0.18 + floatY;
    const bezel = Math.max(8, phW * 0.042);
    drawBoxShadow(ctx, phX, phY, phW, phH, 24, "#14161e", "#505a6e", 3, Math.max(5, sh));
    const islW = phW * 0.28;
    const islH = Math.max(10, phH * 0.032);
    ctx.fillStyle = "#080a0e";
    ctx.beginPath();
    ctx.roundRect(w / 2 - islW / 2, phY + bezel + 3, islW, islH, islH / 2);
    ctx.fill();
    return [phX + bezel, phY + bezel + islH + 8, phW - 2 * bezel, phH - 2 * bezel - islH - 12];
  }

  const bx = w * 0.08;
  const by = h * 0.19 + floatY;
  const bwp = w * 0.84;
  const bhp = h * 0.74;
  drawBoxShadow(ctx, bx, by, bwp, bhp, 10, theme.surface, theme.border, bw, sh);

  const barH = Math.max(26, bhp * 0.09);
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

  return [bx + 10, by + barH + 10, bwp - 20, bhp - barH - 20];
}

function renderSceneToCtx(ctx, sb, sc, localT) {
  const { width: w, height: h, theme } = sb;
  const base = Math.min(w, h);
  const sh = theme.shadow_offset || 0;
  const bw = theme.border_width || 2;

  if (sc.kind === "brand_wipe") {
    ctx.fillStyle = theme.wipe_bg;
    ctx.fillRect(0, 0, w, h);
    drawGlowRing(ctx, w / 2, h * 0.36, base * 0.24, theme.surface, localT, 0.35);
    drawParticles(ctx, w, h, theme, localT, 14, true);

    const spots = [
      [0.14, 0.30, theme.card_palette[2 % theme.card_palette.length]],
      [0.84, 0.24, theme.card_palette[1 % theme.card_palette.length]],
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
        drawTiltedSticker(ctx, sc.highlight, sx + pw + sc.highlight.length * base * 0.011 + 28, cy, stickerSize, theme.surface, theme.text, theme.border, sh, -1.8, Math.min(1.04, stp));
      } else {
        ctx.fillText(prefix, w / 2, cy);
      }
    }
    return;
  }

  drawPaper(ctx, w, h, theme, localT);
  drawParticles(ctx, w, h, theme, localT, 10, false);
  drawWatermark(ctx, w, h, sb);
  const tAnim = craftTime(localT, isCraftTheme(theme));

  if (sc.kind === "showcase_3d") {
    ctx.font = `700 ${Math.max(15, Math.round(base * 0.036))}px "Segoe UI", sans-serif`;
    ctx.fillStyle = theme.text;
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    if (sc.headline) ctx.fillText(sc.headline.slice(0, 52), w * 0.08, h * 0.1);
    if (sc.badge) {
      drawTiltedSticker(ctx, sc.badge, w * 0.85, h * 0.1, Math.max(11, Math.round(base * 0.022)), theme.accent, theme.accent_text, theme.border, 2, 0, 1);
    }

    const orbitP = easeInOut(clamp01(tAnim / Math.max(0.8, sc.duration)));
    const yawRad = ((-20 + 30 * orbitP) * Math.PI) / 180;
    const pitchRad = ((9 * Math.sin(orbitP * Math.PI)) * Math.PI) / 180;
    const enterSc = 0.84 + 0.16 * Math.min(1, easeOutBack(tAnim / 0.45));
    const cw = w * 0.66;
    const ch = h * 0.6;
    const scaleX = Math.max(0.45, Math.cos(yawRad)) * enterSc;
    const skewY = Math.sin(yawRad) * 0.14;
    const scaleY = Math.max(0.7, Math.cos(pitchRad)) * enterSc;
    const cx0 = w * 0.5;
    const cy0 = h * 0.56;

    const projPt = (nx, ny) => {
      const lx = (nx - 0.5) * cw;
      const ly = (ny - 0.5) * ch;
      return [cx0 + lx * scaleX, cy0 + lx * skewY + ly * scaleY];
    };

    ctx.save();
    ctx.translate(cx0, cy0);
    ctx.transform(scaleX, skewY, 0, scaleY, 0, 0);
    // Depth shadow
    ctx.fillStyle = "rgba(0,0,0,0.28)";
    ctx.beginPath();
    ctx.roundRect(-cw / 2 + 14, -ch / 2 + 22, cw, ch, 16);
    ctx.fill();
    drawBoxShadow(ctx, -cw / 2, -ch / 2, cw, ch, 16, theme.surface, theme.border, 3, 0);
    const barH = Math.max(26, ch * 0.095);
    ctx.fillStyle = theme.bg_bottom;
    ctx.beginPath();
    ctx.roundRect(-cw / 2, -ch / 2, cw, barH, [16, 16, 0, 0]);
    ctx.fill();
    const shot = sc.image_id ? state.imageCache[sc.image_id] : null;
    if (shot && shot.complete && shot.naturalWidth > 0) {
      ctx.save();
      ctx.beginPath();
      ctx.roundRect(-cw / 2 + 8, -ch / 2 + barH + 6, cw - 16, ch - barH - 14, 8);
      ctx.clip();
      const scF = Math.max((cw - 16) / shot.naturalWidth, (ch - barH - 14) / shot.naturalHeight);
      ctx.drawImage(shot, -cw / 2 + 8, -ch / 2 + barH + 6, shot.naturalWidth * scF, shot.naturalHeight * scF);
      ctx.restore();
    } else {
      for (let ki = 0; ki < 3; ki++) {
        const kw = (cw - 64) / 3;
        drawBoxShadow(ctx, -cw / 2 + 20 + ki * (kw + 12), -ch / 2 + barH + 24, kw, ch - barH - 48, 10, theme.card_palette[ki % theme.card_palette.length], theme.border, 2, 0);
      }
    }
    ctx.restore();

    if (isCraftTheme(theme)) {
      const [tx, ty] = projPt(0.06, 0.03);
      drawTapeStrip(ctx, tx, ty, -26, 48, 15);
    }

    const regions = sc.regions && sc.regions.length ? sc.regions : [{ cx: 0.28, cy: 0.36 }, { cx: 0.72, cy: 0.52 }, { cx: 0.48, cy: 0.74 }];
    const labels = (sc.items && sc.items.length ? sc.items.map((x) => x.title || x.label) : ["Live Analytics", "Instant Trigger", "Clean Workflow"]);
    regions.slice(0, 3).forEach((reg, pi) => {
      const pinP = easeOutCubic((tAnim - (0.35 + pi * 0.45)) / 0.42);
      if (pinP <= 0.05) return;
      const [sx, sy] = projPt(Math.min(0.86, Math.max(0.14, reg.cx || 0.5)), Math.min(0.86, Math.max(0.18, reg.cy || 0.5)));
      ctx.fillStyle = theme.accent;
      ctx.strokeStyle = theme.border;
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.arc(sx, sy, 6, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();

      const goLeft = sx < w * 0.5;
      const ex = Math.max(w * 0.14, Math.min(w * 0.86, sx + (goLeft ? -60 : 60)));
      const ey = Math.max(h * 0.22, Math.min(h * 0.88, sy + (pi % 2 === 0 ? -36 : 36)));
      const endX = Math.max(w * 0.08, Math.min(w * 0.92, ex + (goLeft ? -45 : 45)));
      ctx.strokeStyle = theme.accent;
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.moveTo(sx, sy);
      ctx.lineTo(sx + (ex - sx) * Math.min(1, pinP * 1.4), sy + (ey - sy) * Math.min(1, pinP * 1.4));
      if (pinP > 0.65) ctx.lineTo(ex + (endX - ex) * ((pinP - 0.65) / 0.35), ey);
      ctx.stroke();
      if (pinP > 0.82) {
        drawTiltedSticker(ctx, (labels[pi % labels.length] || "Module").slice(0, 24), endX + (goLeft ? -28 : 28), ey - 2, Math.max(12, Math.round(base * 0.023)), theme.surface, theme.text, theme.accent, Math.max(2, sh), goLeft ? -1.5 : 1.5, Math.min(1, (pinP - 0.82) * 5.5));
      }
    });
    return;
  }

  if (sc.kind === "ui_explode") {
    ctx.font = `700 ${Math.max(15, Math.round(base * 0.036))}px "Segoe UI", sans-serif`;
    ctx.fillStyle = theme.text;
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    if (sc.headline) ctx.fillText(sc.headline.slice(0, 52), w * 0.08, h * 0.1);

    const bx = w * 0.1;
    const by = h * 0.21;
    const bwp = w * 0.8;
    const bhp = h * 0.69;
    drawBoxShadow(ctx, bx, by, bwp, bhp, 12, theme.surface, theme.border, bw, Math.max(4, sh));
    const shot = sc.image_id ? state.imageCache[sc.image_id] : null;
    if (shot && shot.complete && shot.naturalWidth > 0) {
      ctx.save();
      ctx.globalAlpha = 0.42;
      ctx.drawImage(shot, bx + 4, by + 4, bwp - 8, bhp - 8);
      ctx.restore();
    }

    const regions = sc.regions && sc.regions.length ? sc.regions : [
      { x1: 0.08, y1: 0.16, x2: 0.48, y2: 0.56 },
      { x1: 0.52, y1: 0.24, x2: 0.92, y2: 0.66 },
      { x1: 0.22, y1: 0.54, x2: 0.72, y2: 0.9 },
    ];
    const labels = (sc.items && sc.items.length ? sc.items.map((x) => x.title || x.label) : ["Smart Card", "Key Control", "Live Output"]);

    const stickerQ = [];
    regions.slice(0, 3).forEach((reg, idx) => {
      const popP = easeOutBack((tAnim - (0.2 + idx * 0.38)) / 0.42);
      if (popP <= 0.05) return;
      const rx1 = Math.max(0.03, Math.min(0.75, reg.x1 || 0.1));
      const ry1 = Math.max(0.05, Math.min(0.75, reg.y1 || 0.15));
      const rx2 = Math.max(rx1 + 0.16, Math.min(0.97, reg.x2 || 0.5));
      const ry2 = Math.max(ry1 + 0.16, Math.min(0.95, reg.y2 || 0.55));
      const bpx = bx + rx1 * bwp;
      const bpy = by + ry1 * bhp;
      const bpw = Math.max(90, (rx2 - rx1) * bwp);
      const bph = Math.max(64, (ry2 - ry1) * bhp);
      const prog = Math.min(1.04, popP);
      const lift = 1 + 0.15 * prog;
      const lw = bpw * lift;
      const lh = bph * lift;
      const pushX = ((rx1 + rx2) / 2 - 0.5) * w * 0.06 * prog;
      const pushY = ((ry1 + ry2) / 2 - 0.5) * h * 0.05 * prog - 10 * prog;
      const lx = Math.max(18, Math.min(w - lw - 18, bpx - (lw - bpw) / 2 + pushX));
      const ly = Math.max(h * 0.18, Math.min(h - lh - 22, bpy - (lh - bph) / 2 + pushY));

      ctx.save();
      ctx.fillStyle = "rgba(0,0,0,0.42)";
      ctx.beginPath();
      ctx.roundRect(lx + 10, ly + 16, lw, lh, 10);
      ctx.fill();
      ctx.restore();

      if (shot && shot.complete && shot.naturalWidth > 0) {
        ctx.save();
        ctx.beginPath();
        ctx.roundRect(lx, ly, lw, lh, 8);
        ctx.clip();
        ctx.drawImage(shot, rx1 * shot.naturalWidth, ry1 * shot.naturalHeight, (rx2 - rx1) * shot.naturalWidth, (ry2 - ry1) * shot.naturalHeight, lx, ly, lw, lh);
        ctx.restore();
        ctx.strokeStyle = theme.accent;
        ctx.lineWidth = 3;
        ctx.beginPath();
        ctx.roundRect(lx, ly, lw, lh, 8);
        ctx.stroke();
      } else {
        drawBoxShadow(ctx, lx, ly, lw, lh, 10, theme.card_palette[idx % theme.card_palette.length], theme.accent, 3, 6);
        ctx.font = `700 ${Math.max(15, Math.round(base * 0.036))}px "Segoe UI", sans-serif`;
        ctx.fillStyle = theme.text;
        ctx.fillText(labels[idx % labels.length] || "Module", lx + 16, ly + lh / 2);
      }
      if (isCraftTheme(theme)) drawTapeStrip(ctx, lx + lw - 16, ly + 2, 24, 42, 13);
      stickerQ.push([(labels[idx % labels.length] || "Module").slice(0, 24), Math.min(w - 90, Math.max(90, lx + lw / 2)), Math.max(h * 0.18, ly - 6), idx, Math.min(1, easeOutBack((tAnim - (0.38 + idx * 0.38)) / 0.28))]);
    });
    stickerQ.forEach(([lbl, sx, sy, idx, scP]) => {
      drawTiltedSticker(ctx, lbl, sx, sy, Math.max(12, Math.round(base * 0.023)), theme.accent, theme.accent_text, theme.border, Math.max(2, sh), idx % 2 === 0 ? -1.8 : 1.8, scP);
    });
    return;
  }

  if (sc.kind === "kinetic_statement") {
    const padX = w * 0.1;
    const topY = h * 0.27;
    if (sc.badge) {
      drawTiltedSticker(ctx, sc.badge, padX + base * 0.08, topY, Math.max(12, Math.round(base * 0.025)), theme.card_palette[1 % theme.card_palette.length], theme.text, theme.border, Math.max(2, sh - 1), -2.5, Math.min(1, easeOutBack(localT / 0.3)));
    }
    const hSize = Math.max(22, Math.round(base * 0.068));
    ctx.font = `700 ${hSize}px "Segoe UI", sans-serif`;
    ctx.fillStyle = theme.text;
    ctx.textAlign = "left";
    ctx.textBaseline = "top";
    const lines = wrapLines(ctx, sc.headline, w - padX * 2).slice(0, 3);
    const totalChars = lines.reduce((a, l) => a + l.length, 0);
    let cy = topY + h * 0.085;
    if (totalChars > 0 && totalChars <= 56) {
      let idx = 0;
      for (const ln of lines) {
        for (let ci = 0; ci < ln.length; ci++) {
          const chDelay = 0.12 + (idx / totalChars) * 0.65;
          const chP = easeOutBack((localT - chDelay) / 0.2);
          if (chP > 0.04 && ln[ci] !== " ") {
            const cxPos = padX + ctx.measureText(ln.slice(0, ci)).width;
            const yBounce = (1 - Math.min(1.08, chP)) * base * 0.032;
            ctx.fillText(ln[ci], cxPos, cy + yBounce);
          }
          idx++;
        }
        cy += hSize * 1.24;
      }
    } else {
      const totalWords = lines.reduce((a, l) => a + l.split(" ").length, 0);
      const vis = Math.floor(clamp01((localT - 0.15) / 0.9) * (totalWords + 1));
      let cnt = 0;
      for (const ln of lines) {
        const shown = [];
        for (const wd of ln.split(" ")) {
          if (cnt < vis) shown.push(wd);
          cnt++;
        }
        if (shown.length) ctx.fillText(shown.join(" "), padX, cy);
        cy += hSize * 1.24;
      }
    }
    if (sc.highlight) {
      drawTiltedSticker(ctx, sc.highlight, w / 2, Math.min(h * 0.78, cy + h * 0.07), Math.max(18, Math.round(base * 0.044)), theme.accent, theme.accent_text, theme.border, sh, -2.2, Math.min(1.05, easeOutBack((localT - 0.72) / 0.35)));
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
      const ch = h * 0.31;
      const by = h * 0.27;
      items.forEach((it, i) => {
        const p = easeOutBack((localT - (0.18 + i * 0.32)) / 0.34);
        if (p <= 0.02) return;
        const s = Math.min(1.04, p);
        const sw = cw * s;
        const shh = ch * s;
        const cx = mx + i * (cw + gap) + (cw - sw) / 2;
        const cy = by + (ch - shh) / 2;
        const cardFill = theme.card_palette[i % theme.card_palette.length];
        drawBoxShadow(ctx, cx, cy, sw, shh, 12, cardFill, theme.border, bw, sh);
        ctx.font = `700 ${Math.max(18, Math.round(base * 0.05))}px "Segoe UI", sans-serif`;
        ctx.fillStyle = cardFill === theme.accent ? theme.accent_text : theme.text;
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
        drawBoxShadow(ctx, cx, cy, sw, shh, 12, theme.card_palette[i % theme.card_palette.length], theme.border, bw, sh);
        ctx.font = `700 ${Math.max(18, Math.round(base * 0.045))}px "Segoe UI", sans-serif`;
        ctx.fillStyle = theme.text;
        ctx.textAlign = "left";
        ctx.textBaseline = "middle";
        ctx.fillText(it.title || "", cx + w * 0.05, cy + shh / 2);
      });
      stampY = sy + n * (ch + gap) + h * 0.07;
    }
    if (sc.stamp) {
      drawTiltedSticker(ctx, sc.stamp, w / 2, Math.min(h * 0.86, stampY), Math.max(17, Math.round(base * 0.044)), theme.accent, theme.accent_text, theme.border, sh, -2.0, Math.min(1.05, easeOutBack((localT - (0.35 + n * 0.32)) / 0.35)));
    }
    return;
  }

  if (sc.kind === "feature_ticker") {
    if (sc.badge) {
      drawTiltedSticker(ctx, sc.badge, w / 2, h * 0.19, Math.max(13, Math.round(base * 0.026)), theme.accent, theme.accent_text, theme.border, Math.max(2, sh), -1.8, Math.min(1, easeOutBack(localT / 0.3)));
    }
    const hSize = Math.max(22, Math.round(base * 0.068));
    ctx.font = `700 ${hSize}px "Segoe UI", sans-serif`;
    ctx.fillStyle = theme.text;
    ctx.textAlign = "center";
    ctx.textBaseline = "top";
    const lines = wrapLines(ctx, sc.headline || "Built for speed, scale & craft", w * 0.82).slice(0, 2);
    lines.forEach((ln, li) => ctx.fillText(ln, w / 2, h * 0.27 + li * (hSize * 1.2)));

    let pills = (sc.items || []).map((i) => i.title || i.label).filter(Boolean);
    if (pills.length < 4) pills = [...pills, "Zero Setup", "Real-Time Sync", "Fast Export", "Auto Palette", "No Templates"];
    pills = pills.slice(0, 6);

    const pfSize = Math.max(14, Math.round(base * 0.034));
    ctx.font = `700 ${pfSize}px "Segoe UI", sans-serif`;
    const pillH = Math.max(36, base * 0.075);
    const padL = Math.max(32, base * 0.058);
    const padR = Math.max(18, base * 0.034);
    const gap = Math.max(14, base * 0.026);
    const meta = pills.map((t) => ({ txt: t, pw: ctx.measureText(t).width + padL + padR }));
    const cycleW = meta.reduce((a, m) => a + m.pw + gap, 0);

    [[h * 0.56, -1], [h * 0.72, 1]].forEach(([ry, dir], ri) => {
      const shift = ((localT * w * 0.19 * dir) % cycleW + cycleW) % cycleW;
      let x = dir > 0 ? -cycleW + shift : -shift;
      while (x < w + cycleW) {
        let cx = x;
        meta.forEach((m, pi) => {
          if (cx + m.pw > -20 && cx < w + 20) {
            const col = theme.card_palette[(pi + ri) % theme.card_palette.length];
            drawBoxShadow(ctx, cx, ry, m.pw, pillH, pillH / 2, col, theme.border, bw, Math.max(2, sh - 1));
            const tc = col === theme.accent ? theme.accent_text : theme.text;
            ctx.fillStyle = tc;
            ctx.beginPath();
            ctx.arc(cx + 18, ry + pillH / 2, 4, 0, Math.PI * 2);
            ctx.fill();
            ctx.textAlign = "left";
            ctx.textBaseline = "middle";
            ctx.fillText(m.txt, cx + padL, ry + pillH / 2 + 1);
          }
          cx += m.pw + gap;
        });
        x += cycleW;
      }
    });
    return;
  }

  if (sc.kind === "split_compare") {
    const sweep = easeInOut((localT - 0.35) / Math.max(0.6, sc.duration * 0.55));
    const splitX = w * (0.78 - 0.36 * sweep);
    const bx = w * 0.06;
    const by = h * 0.19;
    const bwP = w * 0.88;
    const bhP = h * 0.72;
    const pain = (sc.items && sc.items.length ? sc.items : [{ before: "Slow manual edits", after: "Instant motion" }, { before: "Static slides", after: "Live product scenes" }, { before: "Hours wasted", after: "Export in seconds" }]).slice(0, 3);

    // Left (Before) clipped
    ctx.save();
    ctx.beginPath();
    ctx.rect(0, 0, splitX, h);
    ctx.clip();
    drawBoxShadow(ctx, bx, by, bwP, bhP, 14, isDarkTheme(theme) ? "#22181e" : "#f3e8e8", "#b45a5f", 2, 0);
    ctx.font = `700 ${Math.max(12, Math.round(base * 0.023))}px "Segoe UI", sans-serif`;
    ctx.fillStyle = "#ef4444";
    ctx.textAlign = "left";
    ctx.fillText("BEFORE · MANUAL WORKFLOW", bx + 26, by + 30);
    pain.forEach((it, i) => {
      const ry = by + 72 + i * Math.max(50, bhP * 0.22);
      drawBoxShadow(ctx, bx + 26, ry, bwP * 0.62, 42, 8, theme.surface, theme.border, 1, 0);
      ctx.font = `400 ${Math.max(14, Math.round(base * 0.03))}px "Segoe UI", sans-serif`;
      ctx.fillStyle = theme.muted;
      ctx.fillText(`✕  ${it.before || it.title || "Slow step"}`, bx + 42, ry + 21);
    });
    ctx.restore();

    // Right (After) clipped
    ctx.save();
    ctx.beginPath();
    ctx.rect(splitX, 0, w - splitX, h);
    ctx.clip();
    drawBoxShadow(ctx, bx, by, bwP, bhP, 14, theme.surface, theme.accent, 3, 0);
    ctx.font = `700 ${Math.max(12, Math.round(base * 0.023))}px "Segoe UI", sans-serif`;
    ctx.fillStyle = theme.accent;
    ctx.textAlign = "right";
    ctx.fillText(`WITH ${sb.product_name.toUpperCase()}`, bx + bwP - 26, by + 30);
    const shot = sc.image_id ? state.imageCache[sc.image_id] : null;
    if (shot && shot.complete && shot.naturalWidth > 0) {
      ctx.save();
      ctx.beginPath();
      ctx.roundRect(bx + 20, by + 54, bwP - 40, bhP - 72, 8);
      ctx.clip();
      const scF = Math.max((bwP - 40) / shot.naturalWidth, (bhP - 72) / shot.naturalHeight);
      ctx.drawImage(shot, bx + 20, by + 54, shot.naturalWidth * scF, shot.naturalHeight * scF);
      ctx.restore();
    } else {
      ctx.textAlign = "left";
      pain.forEach((it, i) => {
        const ry = by + 72 + i * Math.max(50, bhP * 0.22);
        drawBoxShadow(ctx, bx + bwP * 0.35, ry, bwP * 0.61, 42, 8, theme.surface, theme.success, 2, 0);
        ctx.font = `700 ${Math.max(14, Math.round(base * 0.03))}px "Segoe UI", sans-serif`;
        ctx.fillStyle = theme.text;
        ctx.fillText(`✓  ${it.after || it.title || "Automated"}`, bx + bwP * 0.35 + 18, ry + 21);
      });
    }
    ctx.restore();

    if (sc.headline) {
      ctx.font = `700 ${Math.max(15, Math.round(base * 0.035))}px "Segoe UI", sans-serif`;
      ctx.fillStyle = theme.text;
      ctx.textAlign = "left";
      ctx.fillText(sc.headline.slice(0, 52), w * 0.08, h * 0.1);
    }
    ctx.strokeStyle = theme.accent;
    ctx.lineWidth = 4;
    ctx.beginPath();
    ctx.moveTo(splitX, h * 0.17);
    ctx.lineTo(splitX, h * 0.93);
    ctx.stroke();
    const kr = Math.max(13, base * 0.03);
    const ky = h * 0.55;
    ctx.fillStyle = theme.accent;
    ctx.strokeStyle = theme.border;
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(splitX, ky - kr);
    ctx.lineTo(splitX + kr, ky);
    ctx.lineTo(splitX, ky + kr);
    ctx.lineTo(splitX - kr, ky);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
    return;
  }

  if (sc.kind === "logo_parade") {
    drawGlowRing(ctx, w / 2, h * 0.52, base * 0.28, theme.accent, localT, 0.22);
    ctx.font = `700 ${Math.max(16, Math.round(base * 0.036))}px "Segoe UI", sans-serif`;
    ctx.fillStyle = theme.text;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(sc.headline || "Built for modern product teams", w / 2, h * 0.12);

    const defaults = ["Vercel", "Linear", "Stripe", "Raycast", "Figma", "Notion"];
    const brands = (sc.items && sc.items.length ? sc.items : defaults.map((t) => ({ title: t }))).slice(0, 6);
    while (brands.length < 6) brands.push({ title: defaults[brands.length % defaults.length] });

    const cols = w > h ? 3 : 2;
    const rows = w > h ? 2 : 3;
    const gx = w * 0.1;
    const gy = h * 0.23;
    const gw = w * 0.8;
    const gh = h * 0.5;
    const gap = Math.max(12, base * 0.025);
    const cw = (gw - gap * (cols - 1)) / cols;
    const ch = (gh - gap * (rows - 1)) / rows;

    brands.forEach((br, idx) => {
      const ri = Math.floor(idx / cols);
      const ci = idx % cols;
      const p = easeOutBack((localT - 0.12 - idx * 0.11) / 0.32);
      if (p <= 0.05) return;
      const scp = Math.min(1.03, p);
      const bwc = cw * scp;
      const bhc = ch * scp;
      const cx = gx + ci * (cw + gap) + (cw - bwc) / 2;
      const cy = gy + ri * (ch + gap) + (ch - bhc) / 2;
      drawBoxShadow(ctx, cx, cy, bwc, bhc, 12, theme.surface, theme.border, bw, sh);

      const icx = cx + Math.max(22, bwc * 0.22);
      const icy = cy + bhc / 2;
      const ir = Math.max(10, Math.min(bwc, bhc) * 0.22);
      ctx.fillStyle = theme.card_palette[idx % theme.card_palette.length];
      ctx.strokeStyle = theme.border;
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.arc(icx, icy, ir, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();

      ctx.font = `700 ${Math.max(14, Math.round(base * 0.032))}px "Segoe UI", sans-serif`;
      ctx.fillStyle = theme.text;
      ctx.textAlign = "left";
      ctx.fillText((br.title || br.label || "Team").slice(0, 14), icx + ir + 12, icy);
    });

    const starP = easeOutBack((localT - 0.55) / 0.32);
    if (starP > 0.05) {
      const cleanRating = (sc.subtext || `4.9/5 rated by ${sb.product_name} teams`).replace(/★/g, "").trim();
      drawTiltedSticker(ctx, `★ ${cleanRating}`, w / 2, h * 0.85, Math.max(13, Math.round(base * 0.026)), theme.accent, theme.accent_text, theme.border, sh, -1, Math.min(1.02, starP));
    }
    return;
  }

  if (sc.kind === "code_snippet") {
    ctx.font = `700 ${Math.max(15, Math.round(base * 0.036))}px "Segoe UI", sans-serif`;
    ctx.fillStyle = theme.text;
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    if (sc.headline) ctx.fillText(sc.headline.slice(0, 52), w * 0.08, h * 0.1);

    const ix = w * 0.08;
    const iy = h * 0.19;
    const iw = w * 0.84;
    const ih = h * 0.72;
    drawBoxShadow(ctx, ix, iy, iw, ih, 12, "#0f1420", "#334155", 2, Math.max(4, sh));
    const barH = Math.max(30, ih * 0.11);
    ctx.fillStyle = "#181f30";
    ctx.beginPath();
    ctx.roundRect(ix, iy, iw, barH, [12, 12, 0, 0]);
    ctx.fill();
    ["#ef4444", "#facc15", "#22c55e"].forEach((dc, di) => {
      ctx.fillStyle = dc;
      ctx.beginPath();
      ctx.arc(ix + 20 + di * 16, iy + barH / 2, 4.5, 0, Math.PI * 2);
      ctx.fill();
    });
    ctx.font = `700 ${Math.max(11, Math.round(base * 0.022))}px "Segoe UI", sans-serif`;
    ctx.fillStyle = "#cbd5e1";
    ctx.fillText(sc.browser_url || "index.ts", ix + 74, iy + barH / 2);

    const copyT = sc.duration * 0.68;
    const copied = localT >= copyT + 0.12;
    const cbW = Math.max(80, iw * 0.14);
    const cbH = Math.max(22, barH - 10);
    const cbX = ix + iw - cbW - 14;
    const cbY = iy + (barH - cbH) / 2;
    drawBoxShadow(ctx, cbX, cbY, cbW, cbH, 6, copied ? theme.success : theme.accent, theme.border, 0, 0);
    ctx.fillStyle = copied ? "#111827" : theme.accent_text;
    ctx.textAlign = "center";
    ctx.fillText(copied ? "Copied ✓" : "Copy", cbX + cbW / 2, cbY + cbH / 2);

    const slug = (sb.product_name || "app").toLowerCase().replace(/\s+/g, "-");
    const lines = (sc.items && sc.items.length ? sc.items.map((x) => x.title || "") : [
      `import { createClient } from "${slug}";`,
      "",
      `const app = createClient({ project: "${slug}" });`,
      "// Instant setup in 1 call",
      "const res = await app.run({ fast: true });",
      'console.log("Ready:", res.status);',
    ]).slice(0, 7);

    const mfSize = Math.max(12, Math.round(base * 0.024));
    ctx.font = `${mfSize}px Consolas, monospace`;
    const stepY = Math.max(24, (ih - barH - 30) / Math.max(6, lines.length));
    const rev = clamp01((localT - 0.2) / Math.max(0.6, sc.duration * 0.45)) * lines.length;
    lines.forEach((ln, li) => {
      if (li > rev) return;
      const ly = iy + barH + 28 + li * stepY;
      ctx.fillStyle = "#64748b";
      ctx.textAlign = "left";
      ctx.fillText(String(li + 1).padStart(2, " "), ix + 20, ly);
      const lim = li === Math.floor(rev) && rev < lines.length ? Math.max(1, Math.floor((rev - li) * ln.length)) : ln.length;
      const sub = ln.slice(0, lim);
      ctx.fillStyle = sub.trim().startsWith("//") ? "#94a3b8" : sub.includes("import") || sub.includes("const") ? "#c084fc" : "#e2e8f0";
      ctx.fillText(sub, ix + 58, ly);
    });

    const moveP = easeInOut((localT - sc.duration * 0.45) / Math.max(0.25, copyT - sc.duration * 0.45));
    drawCursor(ctx, ix + iw * 0.42 + (cbX + cbW * 0.5 - ix - iw * 0.42) * moveP, iy + ih * 0.62 + (cbY + cbH * 0.5 - iy - ih * 0.62) * moveP, Math.abs(localT - copyT) < 0.12, theme.accent);
    return;
  }

  if (sc.kind === "bento_grid") {
    ctx.font = `700 ${Math.max(15, Math.round(base * 0.036))}px "Segoe UI", sans-serif`;
    ctx.fillStyle = theme.text;
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    if (sc.headline) ctx.fillText(sc.headline.slice(0, 52), w * 0.08, h * 0.11);

    const imgs = (sc.image_ids || []).map((id) => state.imageCache[id]).filter((im) => im && im.complete && im.naturalWidth > 0);
    const gx = w * 0.08;
    const gy = h * 0.21;
    const gw = w * 0.84;
    const gh = h * 0.7;
    const gap = Math.max(10, base * 0.024);
    let slots = [];
    if (imgs.length >= 3 && w > h) {
      const lw = gw * 0.56;
      const rw = gw - lw - gap;
      const hh = (gh - gap) / 2;
      slots = [[gx, gy, lw, gh], [gx + lw + gap, gy, rw, hh], [gx + lw + gap, gy + hh + gap, rw, hh]];
    } else if (imgs.length >= 2) {
      if (w > h) {
        const cw = (gw - gap) / 2;
        slots = [[gx, gy, cw, gh], [gx + cw + gap, gy, cw, gh]];
      } else {
        const ch = (gh - gap) / 2;
        slots = [[gx, gy, gw, ch], [gx, gy + ch + gap, gw, ch]];
      }
    } else {
      slots = [[gx, gy, gw, gh]];
    }
    slots.forEach(([sx, sy, sw, shh], i) => {
      const p = easeOutBack((localT - i * 0.22) / 0.38);
      if (p <= 0.04) return;
      const scale = Math.min(1.02, p);
      const cw = sw * scale;
      const ch = shh * scale;
      const cx = sx + (sw - cw) / 2;
      const cy = sy + (shh - ch) / 2;
      drawBoxShadow(ctx, cx, cy, cw, ch, 12, theme.surface, theme.border, bw, sh);
      if (imgs[i]) {
        ctx.save();
        ctx.beginPath();
        ctx.roundRect(cx + 4, cy + 4, cw - 8, ch - 8, 8);
        ctx.clip();
        const scF = Math.max((cw - 8) / imgs[i].naturalWidth, (ch - 8) / imgs[i].naturalHeight);
        const dw = imgs[i].naturalWidth * scF;
        const dh = imgs[i].naturalHeight * scF;
        ctx.drawImage(imgs[i], cx + cw / 2 - dw / 2, cy + ch / 2 - dh / 2, dw, dh);
        ctx.restore();
      }
    });
    return;
  }

  if (sc.kind === "screenshot_scroll") {
    const [vx, vy, vw, vh] = drawBrowserShell(ctx, sb, sc, localT);
    const shot = sc.image_id ? state.imageCache[sc.image_id] : null;
    if (shot && shot.complete && shot.naturalWidth > 0) {
      const scrollP = easeInOut((localT - 0.35) / Math.max(0.5, sc.duration - 0.7));
      const zoom = 1 + 0.11 * Math.sin(scrollP * Math.PI);
      const zw = vw * zoom;
      const scaledH = Math.max(vh, shot.naturalHeight * (zw / shot.naturalWidth));
      const maxScroll = Math.max(0, scaledH - vh);
      const maxPanX = Math.max(0, zw - vw);
      const panX = maxPanX * (0.5 + 0.45 * Math.sin(scrollP * 2 * Math.PI));
      ctx.save();
      ctx.beginPath();
      ctx.rect(vx, vy, vw, vh);
      ctx.clip();
      ctx.drawImage(shot, vx - panX, vy - maxScroll * scrollP, zw, scaledH);
      ctx.restore();
      drawCursor(ctx, vx + vw * (0.76 - 0.08 * Math.sin(scrollP * Math.PI)), vy + vh * (0.28 + 0.45 * scrollP), false, theme.accent);
    }
    if (sc.subtext && localT > 0.35) {
      drawTiltedSticker(ctx, sc.subtext.slice(0, 38), vx + vw / 2, vy + vh - 26, Math.max(12, Math.round(base * 0.024)), theme.accent, theme.accent_text, theme.border, 3, -1, Math.min(1, easeOutBack((localT - 0.35) / 0.3)));
    }
    return;
  }

  if (sc.kind === "video_clip") {
    const [vx, vy, vw, vh] = drawBrowserShell(ctx, sb, sc, localT);
    const clipMeta = state.highlightClips.find((c) => Math.abs(c.start_sec - sc.clip_start) < 0.2);
    const thumb = clipMeta && clipMeta.thumb_id ? state.imageCache[clipMeta.thumb_id] : null;
    if (thumb && thumb.complete && thumb.naturalWidth > 0) {
      const zoomIn = easeInOut((localT - 0.35) / 0.65);
      const zoomOut = easeInOut((localT - (sc.duration - 0.6)) / 0.55);
      const zoom = 1 + 0.36 * Math.max(0, zoomIn - zoomOut);
      ctx.save();
      ctx.beginPath();
      ctx.rect(vx, vy, vw, vh);
      ctx.clip();
      const bs = Math.max(vw / thumb.naturalWidth, vh / thumb.naturalHeight);
      const dw = thumb.naturalWidth * bs * zoom;
      const dh = thumb.naturalHeight * bs * zoom;
      const dx = vx + vw / 2 - sc.hotspot_x * dw;
      const dy = vy + vh / 2 - sc.hotspot_y * dh;
      ctx.drawImage(thumb, Math.min(vx, Math.max(vx + vw - dw, dx)), Math.min(vy, Math.max(vy + vh - dh, dy)), dw, dh);
      ctx.restore();
    }
    return;
  }

  if (sc.kind === "browser_sim") {
    const [vx, vy, vw, vh] = drawBrowserShell(ctx, sb, sc, localT);
    const shot = sc.image_id ? state.imageCache[sc.image_id] : null;
    if (sc.sim_mode === "screenshot_walkthrough" && shot && shot.complete && shot.naturalWidth > 0) {
      const clickT = sc.duration * 0.36;
      const moveP = easeInOut((localT - 0.3) / Math.max(0.3, clickT - 0.3));
      const zoomP = easeInOut((localT - clickT) / 0.65);
      const drift = clamp01((localT - clickT - 0.65) / Math.max(0.5, sc.duration - clickT - 0.65));
      const zoom = 1 + 0.42 * zoomP + 0.05 * drift;
      const hx = Math.min(0.85, Math.max(0.15, sc.hotspot_x + 0.04 * Math.sin(drift * Math.PI)));
      ctx.save();
      ctx.beginPath();
      ctx.rect(vx, vy, vw, vh);
      ctx.clip();
      const baseScale = Math.max(vw / shot.naturalWidth, vh / shot.naturalHeight);
      const dw = shot.naturalWidth * baseScale * zoom;
      const dh = shot.naturalHeight * baseScale * zoom;
      const dx = vx + vw / 2 - hx * dw + (1 - zoomP) * (hx - 0.5) * vw;
      const dy = vy + vh / 2 - sc.hotspot_y * dh + (1 - zoomP) * (sc.hotspot_y - 0.5) * vh;
      ctx.drawImage(shot, Math.min(vx, Math.max(vx + vw - dw, dx)), Math.min(vy, Math.max(vy + vh - dh, dy)), dw, dh);
      ctx.restore();
      drawCursor(ctx, vx + vw * (0.85 + (sc.hotspot_x - 0.85) * moveP), vy + vh * (0.85 + (sc.hotspot_y - 0.85) * moveP), Math.abs(localT - clickT) < 0.14, theme.accent);
      if (localT > clickT + 0.22 && sc.success_text) {
        drawTiltedSticker(ctx, sc.success_text, vx + vw / 2, vy + vh - 26, Math.max(12, Math.round(base * 0.025)), theme.success, theme.text, theme.border, 3, -1, Math.min(1, easeOutBack((localT - clickT - 0.22) / 0.28)));
      }
    } else if (sc.sim_mode === "metric_counter") {
      const metrics = (sc.items && sc.items.length ? sc.items : [{ label: "Speed", after: "3.4x" }, { label: "Saved", after: "82%" }, { label: "Setup", after: "45s" }]).slice(0, 3);
      const gap = 12;
      const mw = (vw - gap * (metrics.length - 1)) / metrics.length;
      const mh = vh * 0.45;
      const my = vy + vh * 0.15;
      const prog = easeOutCubic((localT - 0.25) / 1.3);
      metrics.forEach((m, i) => {
        const mx = vx + i * (mw + gap);
        drawBoxShadow(ctx, mx, my, mw, mh, 8, theme.bg_top, theme.border, 2, 3);
        ctx.font = `700 ${Math.max(11, Math.round(base * 0.022))}px "Segoe UI", sans-serif`;
        ctx.fillStyle = theme.muted;
        ctx.textAlign = "left";
        ctx.fillText(m.label || m.title || "Metric", mx + 12, my + 20);
        ctx.font = `700 ${Math.max(18, Math.round(base * 0.05))}px "Segoe UI", sans-serif`;
        ctx.fillStyle = theme.text;
        ctx.fillText(prog > 0.82 ? (m.after || "98%") : `${Math.round(prog * 100)}%`, mx + 12, my + mh * 0.5);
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
  const clickT = sc.duration * 0.64;
  if (localT >= clickT + 0.16) drawGlowRing(ctx, w / 2, h * 0.59, base * 0.24, theme.success, localT, 0.42);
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
  if (els.timelineTrack) {
    els.timelineTrack.querySelectorAll(".timeline-block").forEach((b, idx) => b.classList.toggle("active", idx === curIdx));
    if (els.timelinePlayhead) {
      els.timelinePlayhead.style.left = `${clamp01(t / Math.max(0.1, sb.total_duration)) * 100}%`;
    }
  }
  els.scrubBar.value = t;
  els.timeLabel.textContent = `${t.toFixed(1)}s / ${sb.total_duration.toFixed(1)}s`;

  renderSceneToCtx(ctx, sb, sc, localT);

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
      } else if (sc.transition === "morph_circle") {
        const maxR = Math.hypot(w * 0.55, h * 0.55);
        const r = maxR * a;
        ctx.save();
        ctx.beginPath();
        ctx.arc(w / 2, h / 2, r, 0, Math.PI * 2);
        ctx.clip();
        renderSceneToCtx(ctx, sb, scenes[curIdx + 1], 0);
        ctx.restore();
        if (r >= 4 && r < maxR * 0.98) {
          ctx.strokeStyle = theme.accent;
          ctx.lineWidth = Math.max(3, Math.min(w, h) / 110);
          ctx.beginPath();
          ctx.arc(w / 2, h / 2, r, 0, Math.PI * 2);
          ctx.stroke();
        }
      } else if (sc.transition === "zoom_through" || sc.transition === "crossfade" || sc.transition === "slide_left") {
        ctx.save();
        ctx.globalAlpha = a;
        if (sc.transition === "zoom_through") {
          const sN = 0.86 + 0.14 * a;
          ctx.translate(w / 2, h / 2);
          ctx.scale(sN, sN);
          ctx.translate(-w / 2, -h / 2);
        } else if (sc.transition === "slide_left") {
          ctx.translate(w * (1 - a), 0);
        }
        renderSceneToCtx(ctx, sb, scenes[curIdx + 1], 0);
        ctx.restore();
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
  state.videoForms = meta.video_forms;
  state.stylePacks = meta.style_packs;
  state.sceneTypes = meta.scene_types;
  state.exportPresets = meta.export_presets || [];

  function renderTemplateTabs() {
    els.templateTabs.innerHTML = "";
    meta.templates.forEach((tpl) => {
      const b = document.createElement("button");
      b.type = "button";
      const isActive = tpl.id === state.selectedTemplate;
      b.className = `tab-pill ${isActive ? "active" : ""} ${tpl.status !== "ready" ? "planned" : ""}`;
      b.textContent = tpl.status === "ready" ? tpl.name : `${tpl.name} (Soon)`;
      if (tpl.status !== "ready") b.disabled = true;
      else {
        b.addEventListener("click", async () => {
          state.selectedTemplate = tpl.id;
          renderTemplateTabs();
          await rebuildScenesFromForm();
        });
      }
      els.templateTabs.appendChild(b);
    });
  }

  renderTemplateTabs();
  renderFormCards();
  renderStyleCards();
  renderExportPresets();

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

  await rebuildScenesFromForm();
}

// Mode switcher
els.modeBtns.forEach((btn) => {
  btn.addEventListener("click", () => {
    els.modeBtns.forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    const m = btn.dataset.mode;
    els.modeScreenshots.classList.toggle("hidden", m !== "screenshots");
    els.modeRecording.classList.toggle("hidden", m !== "recording");
  });
});

[
  els.productName,
  els.tagline,
  els.aspectRatio,
  els.quality,
  els.ctaUrl,
  els.sfxEnabled,
  els.musicEnabled,
  els.beatSync,
  els.musicStyle,
  els.voiceEnabled,
  els.voiceName,
].filter(Boolean).forEach((el) => el.addEventListener("input", schedulePreviewRefresh));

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
    kinetic_statement: { kind, duration: 2.8, transition: "zoom_through", badge: "TL;DR", headline: els.tagline.value || "Ship faster.", highlight: "zero AI cost." },
    showcase_3d: { kind, duration: 3.8, transition: "zoom_through", badge: "3D ORBIT", headline: "Inspect in true 3D perspective", browser_url: els.ctaUrl.value || "app.io", image_id: state.imageIds[0] || null, items: [{ title: "Live Analytics" }, { title: "Instant Trigger" }, { title: "Clean Workflow" }] },
    ui_explode: { kind, duration: 3.6, transition: "morph_circle", headline: "Real UI components sliced in Z-depth", image_id: state.imageIds[0] || null, items: [{ title: "Smart Card" }, { title: "Key Control" }, { title: "Live Output" }] },
    card_pop: { kind, duration: 3.1, transition: "wavy_curtain", items: [{ title: "step 1" }, { title: "step 2" }, { title: "step 3" }], stamp: "live now." },
    feature_ticker: { kind, duration: 3.0, transition: "slide_left", badge: "HIGHLIGHTS", headline: els.tagline.value || "Everything you need", items: [{ title: "Instant Sync" }, { title: "Smart Auto-Zoom" }, { title: "Beat-Sync Cuts" }, { title: "HD Export" }] },
    split_compare: { kind, duration: 3.4, transition: "morph_circle", headline: "Old Manual Way vs Automated Flow", image_id: state.imageIds[0] || null, items: [{ before: "Hours editing", after: "Auto built" }, { before: "Flat slides", after: "Real motion" }] },
    logo_parade: { kind, duration: 2.8, transition: "color_wipe", headline: "Built for modern teams", items: [{ title: "Vercel" }, { title: "Linear" }, { title: "Stripe" }, { title: "Figma" }, { title: "Raycast" }, { title: "Notion" }], subtext: "★★★★★ 4.9/5 rated" },
    code_snippet: { kind, duration: 3.8, transition: "slide_left", headline: "One-line integration", browser_url: `${(els.productName.value || "app").toLowerCase().replace(/\s+/g, "-")}.ts`, items: [] },
    screenshot_scroll: { kind, duration: 3.6, transition: "slide_left", headline: "Full Page Tour", subtext: "Smooth scroll", device_frame: "laptop", browser_url: els.ctaUrl.value || "app.io", image_id: state.imageIds[0] || null },
    bento_grid: { kind, duration: 3.6, transition: "slide_left", headline: els.tagline.value || "All in one view", image_ids: state.imageIds.slice(0, 3) },
    video_clip: { kind, duration: 3.2, transition: "slide_left", headline: "Key Action", device_frame: "browser", browser_url: els.ctaUrl.value || "app.io", video_id: state.recordingId, clip_start: 0, clip_end: 3, hotspot_x: 0.5, hotspot_y: 0.5 },
    browser_sim: { kind, duration: 3.8, transition: "color_wipe", headline: "watch it work.", badge: "live demo", device_frame: "laptop", sim_mode: state.imageIds.length ? "screenshot_walkthrough" : "status_flip", browser_url: els.ctaUrl.value || "app.io", button_label: "launch", success_text: "done!", image_id: state.imageIds[0] || null, hotspot_x: 0.55, hotspot_y: 0.45 },
    typing_cta: { kind, duration: 3.6, transition: "color_wipe", headline: "get started", highlight: "for free.", typing_placeholder: "you@company.com", typing_text: "hello@example.com", button_label: "JOIN NOW", success_text: "You're in." },
  };
  state.scenes.push({ id: `sc_${Date.now()}`, ...defaults[kind] });
  renderSceneList();
  schedulePreviewRefresh();
});

async function applyImported(data) {
  if (data.product_name) els.productName.value = data.product_name;
  if (data.tagline) els.tagline.value = data.tagline;
  if (data.cta_url !== undefined) els.ctaUrl.value = data.cta_url;
  state.variation = 0;
  state.siteCategory = data.site_category || "";
  state.importedMeta = {
    features: data.features || [],
    problem_hook: data.problem_hook || "",
    cta_text: data.cta_text || "Try it free today",
  };
  if (data.accent_color) {
    els.accentColor.value = data.accent_color;
    state.accentTouched = true;
  }
  if (data.suggested_form) {
    state.selectedForm = data.suggested_form;
    renderFormCards();
  }
  if (Array.isArray(data.image_ids) && data.image_ids.length) {
    state.imageIds = [...data.image_ids];
    renderThumbs();
  }
  await rebuildScenesFromForm();
}

if (els.remixScenesBtn) {
  els.remixScenesBtn.addEventListener("click", async () => {
    state.variation = (state.variation + 1) % 3;
    await rebuildScenesFromForm();
  });
}

els.rebuildScenesBtn.addEventListener("click", rebuildScenesFromForm);

els.loadSampleBtn.addEventListener("click", async () => {
  els.productName.value = "LinguaCamp";
  els.tagline.value = "Daily 5-minute spaced-repetition speaking drills.";
  els.ctaUrl.value = "linguacamp.app";
  state.selectedForm = "bento_showcase";
  state.selectedStyle = "editorial";
  state.variation = 0;
  state.siteCategory = "";
  state.accentTouched = false;
  state.importedMeta = {
    problem_hook: "Stop forgetting vocabulary after two days.",
    cta_text: "Start speaking today",
    features: [
      { title: "Real Dialogues", description: "Travel & work practice", badge: "01" },
      { title: "Smart Spacing", description: "Timed right before you forget", badge: "02" },
      { title: "Offline Mode", description: "Practice anywhere", badge: "03" },
    ],
  };
  renderFormCards();
  renderStyleCards();
  await rebuildScenesFromForm();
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
    await applyImported(data);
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
  await applyImported(data);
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
  if (state.imageIds.length >= 2 && state.selectedForm === "kinetic_launch") {
    state.selectedForm = "screen_tour";
    renderFormCards();
  }
  renderThumbs();
  await rebuildScenesFromForm();
});

els.recordingUpload.addEventListener("change", async () => {
  const f = els.recordingUpload.files[0];
  if (!f) return;
  els.recordingDropLabel.textContent = `Uploading ${f.name}...`;
  els.recordingStatus.textContent = "Analyzing visual activity & finding highlight moments...";
  try {
    const fd = new FormData();
    fd.append("file", f);
    const up = await fetch("/api/upload", { method: "POST", body: fd });
    const upData = await up.json();
    if (!up.ok) throw new Error(upData.detail || "Upload failed");

    state.recordingId = upData.file_id;
    const ar = await fetch("/api/analyze-recording", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ video_id: state.recordingId, max_clips: 4 }),
    });
    const analysis = await ar.json();
    if (!ar.ok) throw new Error(analysis.detail || "Analysis failed");

    state.highlightClips = (analysis.clips || []).map((c) => ({ ...c, enabled: true }));
    els.recordingDropLabel.textContent = `Uploaded: ${f.name} (${analysis.duration.toFixed(1)}s)`;
    els.recordingStatus.textContent = `Detected ${state.highlightClips.length} active moments (idle segments removed).`;
    renderHighlightClips();
    state.selectedForm = "screen_recording_reel";
    renderFormCards();
    await rebuildScenesFromForm();
  } catch (err) {
    els.recordingStatus.textContent = err.message;
    els.recordingDropLabel.textContent = "+ Upload Full Screen Recording (.mp4 / .webm / .mov)";
  }
});

els.buildFromClipsBtn.addEventListener("click", async () => {
  state.selectedForm = "screen_recording_reel";
  renderFormCards();
  await rebuildScenesFromForm();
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
      body: JSON.stringify(buildPayload(true)),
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
