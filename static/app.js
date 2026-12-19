const state = {
  videoForms: [],
  stylePacks: {},
  sceneTypes: [],
  exportPresets: [],
  selectedTemplate: "product_promo",
  inputMode: "screenshots",
  metaTemplates: [],
  selectedForm: "screen_tour",
  selectedStyle: "auto_brand",
  variation: 0,
  siteCategory: "",
  topicText: "",
  topicDomain: "auto",
  explainerLength: "standard",
  brainMode: "auto",
  llmModel: "",
  explainerData: null,
  ollamaStatus: null,
  voiceAudioLoaded: false,
  accentTouched: false,
  logoId: null,
  imageIds: [],
  imageCatalog: [],
  rawText: "",
  scrapedDossier: null,
  currentPlan: null,
  recordingId: null,
  customMusicId: null,
  customBpm: null,
  customBeats: [],
  customMusicName: "",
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
  modeExplainer: document.getElementById("modeExplainer"),
  modeRecording: document.getElementById("modeRecording"),
  explainerPresetRow: document.getElementById("explainerPresetRow"),
  ollamaStatusBadge: document.getElementById("ollamaStatusBadge"),
  pullOllamaBtn: document.getElementById("pullOllamaBtn"),
  refreshOllamaBtn: document.getElementById("refreshOllamaBtn"),
  brainMode: document.getElementById("brainMode"),
  llmModel: document.getElementById("llmModel"),
  explainerDomain: document.getElementById("explainerDomain"),
  explainerLength: document.getElementById("explainerLength"),
  explainerText: document.getElementById("explainerText"),
  buildExplainerBtn: document.getElementById("buildExplainerBtn"),
  explainerStatus: document.getElementById("explainerStatus"),
  explainerDigest: document.getElementById("explainerDigest"),
  nameFieldLabel: document.getElementById("nameFieldLabel"),
  taglineFieldLabel: document.getElementById("taglineFieldLabel"),
  ctaUrlField: document.getElementById("ctaUrlField"),
  scrapeUrl: document.getElementById("scrapeUrl"),
  scrapeBtn: document.getElementById("scrapeBtn"),
  rawBrief: document.getElementById("rawBrief"),
  parseTextBtn: document.getElementById("parseTextBtn"),
  imageUpload: document.getElementById("imageUpload"),
  uploadedThumbs: document.getElementById("uploadedThumbs"),
  planVideoBtn: document.getElementById("planVideoBtn"),
  useOllamaPolish: document.getElementById("useOllamaPolish"),
  planStatus: document.getElementById("planStatus"),
  videoPlanCard: document.getElementById("videoPlanCard"),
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
  customMusicUpload: document.getElementById("customMusicUpload"),
  clearCustomMusicBtn: document.getElementById("clearCustomMusicBtn"),
  customMusicStatus: document.getElementById("customMusicStatus"),
  socialMusicList: document.getElementById("socialMusicList"),
  refreshSocialMusicBtn: document.getElementById("refreshSocialMusicBtn"),
  voiceEnabled: document.getElementById("voiceEnabled"),
  captionsEnabled: document.getElementById("captionsEnabled"),
  voiceName: document.getElementById("voiceName"),
  voiceRate: document.getElementById("voiceRate"),
  rateVal: document.getElementById("rateVal"),
  previewCanvas: document.getElementById("previewCanvas"),
  playPauseBtn: document.getElementById("playPauseBtn"),
  voicePreviewBtn: document.getElementById("voicePreviewBtn"),
  previewVoiceAudio: document.getElementById("previewVoiceAudio"),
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

function isExplainerActive() {
  return state.inputMode === "explainer" || state.selectedTemplate === "topic_explainer";
}

function renderTemplateTabsGlobal() {
  if (!els.templateTabs || !state.metaTemplates.length) return;
  els.templateTabs.innerHTML = "";
  state.metaTemplates.forEach((tpl) => {
    const b = document.createElement("button");
    b.type = "button";
    const isActive = tpl.id === state.selectedTemplate;
    b.className = `tab-pill ${isActive ? "active" : ""} ${tpl.status !== "ready" ? "planned" : ""}`;
    b.textContent = tpl.status === "ready" ? tpl.name : `${tpl.name} (Soon)`;
    if (tpl.status !== "ready") b.disabled = true;
    else {
      b.addEventListener("click", async () => {
        state.selectedTemplate = tpl.id;
        if (tpl.id === "topic_explainer") {
          await setInputMode("explainer", true);
        } else {
          await setInputMode(state.inputMode === "recording" ? "recording" : "screenshots", true);
        }
      });
    }
    els.templateTabs.appendChild(b);
  });
}

async function setInputMode(m, rebuild = false) {
  state.inputMode = m;
  els.modeBtns.forEach((b) => b.classList.toggle("active", b.dataset.mode === m));
  els.modeScreenshots.classList.toggle("hidden", m !== "screenshots");
  if (els.modeExplainer) els.modeExplainer.classList.toggle("hidden", m !== "explainer");
  els.modeRecording.classList.toggle("hidden", m !== "recording");

  if (m === "explainer") {
    state.selectedTemplate = "topic_explainer";
    if (!String(state.selectedForm).startsWith("explainer_")) state.selectedForm = "explainer_workflow";
    if (state.selectedStyle === "auto_brand") state.selectedStyle = "blueprint_tech";
    if (els.nameFieldLabel) els.nameFieldLabel.textContent = "Topic Title";
    if (els.taglineFieldLabel) els.taglineFieldLabel.textContent = "Core Takeaway";
    if (els.ctaUrlField) els.ctaUrlField.classList.add("hidden");
  } else {
    if (state.selectedTemplate === "topic_explainer") state.selectedTemplate = "product_promo";
    if (String(state.selectedForm).startsWith("explainer_")) state.selectedForm = "orbit_3d";
    if (els.nameFieldLabel) els.nameFieldLabel.textContent = "Product / Brand Name";
    if (els.taglineFieldLabel) els.taglineFieldLabel.textContent = "Tagline";
    if (els.ctaUrlField) els.ctaUrlField.classList.remove("hidden");
  }

  renderTemplateTabsGlobal();
  renderFormCards();
  renderStyleCards();
  if (rebuild) await rebuildScenesFromForm();
}

function renderFormCards() {
  els.videoFormGrid.innerHTML = "";
  const expMode = isExplainerActive();
  const visible = state.videoForms.filter((vf) =>
    expMode ? vf.id.startsWith("explainer_") : !vf.id.startsWith("explainer_")
  );
  visible.forEach((vf) => {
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
  const expMode = isExplainerActive();
  Object.values(state.stylePacks)
    .filter((sp) => !(expMode && sp.id === "auto_brand"))
    .forEach((sp) => {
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
  flow_diagram: "#22D3EE",
  timeline_track: "#F59E0B",
  concept_map: "#34D399",
  chart_spotlight: "#818CF8",
  debate_split: "#FB7185",
  dot_matrix: "#FACC15",
  checklist_pop: "#4ADE80",
  counter_ticker: "#F97316",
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
    } else if (
      sc.kind === "flow_diagram" ||
      sc.kind === "timeline_track" ||
      sc.kind === "concept_map" ||
      sc.kind === "chart_spotlight" ||
      sc.kind === "checklist_pop" ||
      sc.kind === "counter_ticker"
    ) {
      const itemsTxt = (sc.items || []).map((i) => i.title || i.label || i.badge || "").join(", ");
      bodyHtml = `
        <div class="field-grid three">
          <label class="field"><span>Badge / Start</span><input type="text" data-k="badge" value="${esc(sc.badge)}" /></label>
          <label class="field"><span>Headline / Hub</span><input type="text" data-k="headline" value="${esc(sc.headline)}" /></label>
          <label class="field"><span>Items / Steps</span><input type="text" data-k="items_csv" value="${esc(itemsTxt)}" /></label>
        </div>`;
    } else if (sc.kind === "dot_matrix") {
      bodyHtml = `
        <div class="field-grid three">
          <label class="field"><span>Hero Number / Stat</span><input type="text" data-k="highlight" value="${esc(sc.highlight)}" /></label>
          <label class="field"><span>Headline</span><input type="text" data-k="headline" value="${esc(sc.headline)}" /></label>
          <label class="field"><span>Subtext / Note</span><input type="text" data-k="subtext" value="${esc(sc.subtext)}" /></label>
        </div>`;
    } else if (sc.kind === "debate_split") {
      bodyHtml = `
        <div class="field-grid three">
          <label class="field"><span>Headline</span><input type="text" data-k="headline" value="${esc(sc.headline)}" /></label>
          <label class="field"><span>Left Header</span><input type="text" data-k="subtext" value="${esc(sc.subtext)}" /></label>
          <label class="field"><span>Right Header</span><input type="text" data-k="highlight" value="${esc(sc.highlight)}" /></label>
        </div>`;
    }

    const narrHtml = (els.voiceEnabled && els.voiceEnabled.checked) || sc.narration
      ? `<label class="field scene-narration"><span>Voiceover Script</span><input type="text" data-k="narration" value="${esc(sc.narration || "")}" placeholder="Spoken narration line for this scene..." /></label>`
      : "";

    card.innerHTML = `
      <div class="scene-card-head">
        <span class="scene-badge">#${idx + 1} · ${esc(typeInfo.name)}</span>
        <div class="scene-actions">
          <label class="hint">Sec <input type="number" min="1.5" max="24" step="0.2" style="width:56px" data-k="duration" value="${sc.duration}" /></label>
          <select style="width:116px" data-k="transition">${transOpts}</select>
          <button type="button" class="btn btn-secondary btn-sm" data-act="jump">Preview</button>
          <button type="button" class="btn btn-secondary btn-sm" data-act="up">↑</button>
          <button type="button" class="btn btn-secondary btn-sm" data-act="down">↓</button>
          <button type="button" class="btn btn-danger btn-sm" data-act="del">✕</button>
        </div>
      </div>
      ${bodyHtml}
      ${narrHtml}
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
            .slice(0, 8)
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
    topic_text: (els.explainerText && els.explainerText.value.trim()) || state.topicText || "",
    topic_domain: (els.explainerDomain && els.explainerDomain.value) || state.topicDomain || "auto",
    explainer_length: (els.explainerLength && els.explainerLength.value) || state.explainerLength || "standard",
    brain_mode: (els.brainMode && els.brainMode.value) || state.brainMode || "auto",
    llm_model: (els.llmModel && els.llmModel.value) || state.llmModel || null,
    explainer_data: state.explainerData || null,
    captions_enabled: els.captionsEnabled ? els.captionsEnabled.checked : true,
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
    custom_music_id: state.customMusicId || null,
    custom_bpm: state.customBpm || null,
    custom_beats: state.customBeats || [],
    fps: 30,
  };
}

let previewTimer = null;
function schedulePreviewRefresh() {
  clearTimeout(previewTimer);
  previewTimer = setTimeout(refreshPreview, 140);
}

async function refreshPreview() {
  if (els.previewVoiceAudio && state.voiceAudioLoaded) {
    els.previewVoiceAudio.pause();
    state.voiceAudioLoaded = false;
  }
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
      const isCustom = Boolean(state.customMusicId && els.musicEnabled && els.musicEnabled.checked);
      const syncLabel = isCustom
        ? "Custom Beats Synced"
        : (els.beatSync && els.beatSync.checked && els.musicStyle.value !== "none" ? "Beat-Sync ON" : "Free timing");
      els.bpmBadge.textContent = `${Math.round(sb.bpm || 124)} BPM · ${syncLabel}`;
    }
    renderTimelineTrack();
    renderExportPresets();
    refreshSocialMusic();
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
  return theme.is_dark === true || theme.id === "dark_saas" || theme.id === "blueprint_tech";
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

function drawArrowHead(ctx, x1, y1, x2, y2, color, size = 10) {
  const ang = Math.atan2(y2 - y1, x2 - x1);
  ctx.fillStyle = color;
  ctx.beginPath();
  ctx.moveTo(x2, y2);
  ctx.lineTo(x2 - size * Math.cos(ang - 0.52), y2 - size * Math.sin(ang - 0.52));
  ctx.lineTo(x2 - size * Math.cos(ang + 0.52), y2 - size * Math.sin(ang + 0.52));
  ctx.closePath();
  ctx.fill();
}

function drawConceptIcon(ctx, kind, cx, cy, r, color, fillBg = null) {
  const rad = Math.max(8, r);
  const lw = Math.max(2, rad * 0.16);
  if (fillBg) {
    ctx.fillStyle = fillBg;
    ctx.beginPath();
    ctx.arc(cx, cy, rad * 1.35, 0, Math.PI * 2);
    ctx.fill();
  }
  ctx.strokeStyle = color;
  ctx.fillStyle = color;
  ctx.lineWidth = lw;
  ctx.lineCap = "round";
  ctx.lineJoin = "round";

  if (kind === "shield") {
    ctx.beginPath();
    ctx.moveTo(cx, cy - rad * 0.9);
    ctx.lineTo(cx + rad * 0.78, cy - rad * 0.55);
    ctx.lineTo(cx + rad * 0.68, cy + rad * 0.25);
    ctx.lineTo(cx, cy + rad * 0.92);
    ctx.lineTo(cx - rad * 0.68, cy + rad * 0.25);
    ctx.lineTo(cx - rad * 0.78, cy - rad * 0.55);
    ctx.closePath();
    ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(cx - rad * 0.36, cy + rad * 0.04);
    ctx.lineTo(cx - rad * 0.08, cy + rad * 0.34);
    ctx.lineTo(cx + rad * 0.42, cy - rad * 0.28);
    ctx.stroke();
  } else if (kind === "server") {
    [-0.48, 0, 0.48].forEach((ry) => {
      const y = cy + ry * rad;
      const rh = rad * 0.30;
      ctx.beginPath();
      ctx.roundRect(cx - rad * 0.78, y - rh / 2, rad * 1.56, rh, 3);
      ctx.stroke();
      ctx.beginPath();
      ctx.arc(cx - rad * 0.48, y, 2.2, 0, Math.PI * 2);
      ctx.fill();
    });
  } else if (kind === "scale") {
    ctx.beginPath();
    ctx.moveTo(cx, cy - rad * 0.75);
    ctx.lineTo(cx, cy + rad * 0.65);
    ctx.moveTo(cx - rad * 0.45, cy + rad * 0.72);
    ctx.lineTo(cx + rad * 0.45, cy + rad * 0.72);
    ctx.moveTo(cx - rad * 0.78, cy - rad * 0.42);
    ctx.lineTo(cx + rad * 0.78, cy - rad * 0.42);
    ctx.stroke();
    [-0.68, 0.68].forEach((sx) => {
      const px = cx + sx * rad;
      ctx.beginPath();
      ctx.moveTo(px, cy - rad * 0.42);
      ctx.lineTo(px - rad * 0.22, cy + rad * 0.14);
      ctx.lineTo(px + rad * 0.22, cy + rad * 0.14);
      ctx.closePath();
      ctx.stroke();
    });
  } else if (kind === "chart") {
    ctx.beginPath();
    ctx.moveTo(cx - rad * 0.75, cy - rad * 0.72);
    ctx.lineTo(cx - rad * 0.75, cy + rad * 0.72);
    ctx.lineTo(cx + rad * 0.8, cy + rad * 0.72);
    ctx.stroke();
    [[-0.42, 0.25], [0, 0.55], [0.42, 0.85]].forEach(([bx, frac]) => {
      const bh = rad * 1.15 * frac;
      ctx.fillRect(cx + bx * rad - rad * 0.12, cy + rad * 0.62 - bh, rad * 0.24, bh);
    });
  } else if (kind === "user") {
    ctx.beginPath();
    ctx.arc(cx, cy - rad * 0.44, rad * 0.34, 0, Math.PI * 2);
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(cx, cy + rad * 0.58, rad * 0.68, Math.PI * 1.12, Math.PI * 1.88);
    ctx.stroke();
  } else if (kind === "clock") {
    ctx.beginPath();
    ctx.arc(cx, cy, rad * 0.8, 0, Math.PI * 2);
    ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(cx, cy - rad * 0.48);
    ctx.lineTo(cx, cy);
    ctx.lineTo(cx + rad * 0.42, cy + rad * 0.2);
    ctx.stroke();
  } else if (kind === "bolt") {
    ctx.beginPath();
    ctx.moveTo(cx + rad * 0.12, cy - rad * 0.9);
    ctx.lineTo(cx - rad * 0.55, cy + rad * 0.08);
    ctx.lineTo(cx + rad * 0.05, cy + rad * 0.08);
    ctx.lineTo(cx - rad * 0.15, cy + rad * 0.9);
    ctx.lineTo(cx + rad * 0.55, cy - rad * 0.08);
    ctx.lineTo(cx - rad * 0.05, cy - rad * 0.08);
    ctx.closePath();
    ctx.fill();
  } else if (kind === "document") {
    ctx.beginPath();
    ctx.roundRect(cx - rad * 0.64, cy - rad * 0.82, rad * 1.28, rad * 1.64, 3);
    ctx.stroke();
    [-0.32, 0, 0.34].forEach((ly) => {
      ctx.beginPath();
      ctx.moveTo(cx - rad * 0.34, cy + ly * rad);
      ctx.lineTo(cx + rad * 0.34, cy + ly * rad);
      ctx.stroke();
    });
  } else if (kind === "globe") {
    ctx.beginPath();
    ctx.arc(cx, cy, rad * 0.8, 0, Math.PI * 2);
    ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(cx - rad * 0.78, cy);
    ctx.lineTo(cx + rad * 0.78, cy);
    ctx.stroke();
    ctx.beginPath();
    ctx.ellipse(cx, cy, rad * 0.38, rad * 0.8, 0, 0, Math.PI * 2);
    ctx.stroke();
  } else {
    ctx.beginPath();
    ctx.arc(cx, cy, rad * 0.48, 0, Math.PI * 2);
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(cx, cy, rad * 0.18, 0, Math.PI * 2);
    ctx.fill();
    for (let k = 0; k < 6; k++) {
      const ang = (k * Math.PI) / 3;
      ctx.beginPath();
      ctx.moveTo(cx + Math.cos(ang) * rad * 0.5, cy + Math.sin(ang) * rad * 0.5);
      ctx.lineTo(cx + Math.cos(ang) * rad * 0.82, cy + Math.sin(ang) * rad * 0.82);
      ctx.stroke();
    }
  }
}

function drawCaptionBar(ctx, sc, localT, sb) {
  const txt = (sc.narration || "").replace(/\s+/g, " ").trim();
  if (!txt) return;
  const { width: w, height: h, theme } = sb;
  const base = Math.min(w, h);
  const words = txt.split(" ");
  const chunkSize = w >= h ? 7 : 5;
  const speakSpan = Math.max(0.8, sc.duration - 0.35);
  const prog = clamp01((localT - 0.12) / speakSpan);
  const activeIdx = Math.min(words.length - 1, Math.floor(prog * words.length));
  const page = Math.floor(activeIdx / chunkSize);
  const pageWords = words.slice(page * chunkSize, (page + 1) * chunkSize);
  if (!pageWords.length) return;

  const fSize = Math.max(14, Math.round(base * 0.032));
  ctx.save();
  ctx.font = `700 ${fSize}px "Segoe UI", sans-serif`;
  const spaceW = ctx.measureText(" ").width + 2;
  const widths = pageWords.map((wd) => ctx.measureText(wd).width);
  const totalW = widths.reduce((a, b) => a + b, 0) + spaceW * Math.max(0, pageWords.length - 1);
  const padX = Math.max(18, w * 0.022);
  const padY = Math.max(9, h * 0.015);
  const pillW = Math.min(w * 0.92, totalW + padX * 2);
  const pillH = fSize + padY * 2;
  const px = (w - pillW) / 2;
  const py = h * 0.92 - pillH / 2;

  ctx.fillStyle = "rgba(10, 14, 24, 0.86)";
  ctx.strokeStyle = theme.accent;
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.roundRect(px, py, pillW, pillH, pillH / 2);
  ctx.fill();
  ctx.stroke();

  let curX = px + (pillW - totalW) / 2;
  const localActive = activeIdx - page * chunkSize;
  const hlTokens = new Set(
    String(sc.highlight || "")
      .toLowerCase()
      .split(/\s+/)
      .map((t) => t.replace(/[^a-z0-9]/g, ""))
      .filter((t) => t.length >= 3),
  );
  ctx.textAlign = "left";
  ctx.textBaseline = "middle";
  pageWords.forEach((wd, wi) => {
    const cleanTok = wd.toLowerCase().replace(/[^a-z0-9]/g, "");
    if (wi === localActive) ctx.fillStyle = theme.accent;
    else if (hlTokens.has(cleanTok) || (wd.startsWith("*") && wd.endsWith("*"))) ctx.fillStyle = theme.success || theme.accent;
    else ctx.fillStyle = "#F8FAFC";
    ctx.fillText(wd.replace(/^\*|\*$/g, "") || wd, curX, py + pillH / 2);
    curX += widths[wi] + spaceW;
  });
  ctx.restore();
}

function renderSceneToCtx(ctx, sb, sc, localT) {
  const { width: w, height: h, theme } = sb;
  const base = Math.min(w, h);
  const sh = theme.shadow_offset || 0;
  const bw = theme.border_width || 2;

  if (sc.kind === "flow_diagram") {
    const isCraft = isCraftTheme(theme);
    const isDark = isDarkTheme(theme);
    const tA = craftTime(localT, isCraft);
    drawPaper(ctx, w, h, theme, localT);
    drawWatermark(ctx, w, h, sb);
    const pal = theme.card_palette || [theme.accent];

    if (sc.badge) drawTiltedSticker(ctx, sc.badge.toUpperCase(), w * 0.16, h * 0.12, Math.max(11, Math.round(base * 0.022)), theme.accent, theme.accent_text, theme.border, sh, -1.8, easeOutBack(tA / 0.35));
    if (sc.headline) {
      ctx.font = `700 ${Math.max(15, Math.round(base * 0.035))}px "Segoe UI", sans-serif`;
      ctx.fillStyle = theme.text;
      ctx.textAlign = "left";
      ctx.textBaseline = "top";
      wrapLines(ctx, sc.headline, w * 0.64).slice(0, 2).forEach((ln, li) => ctx.fillText(ln, w * 0.30, h * 0.095 + li * Math.round(base * 0.044)));
    }

    const items = (sc.items || []).slice(0, 4);
    if (!items.length) items.push({ badge: "01", title: "Trigger", action: "sends", desc: "Initial request", icon: "user" }, { badge: "02", title: "Verify", action: "approves", desc: "Core check", icon: "shield" }, { badge: "03", title: "Deliver", action: "completes", desc: "Outcome", icon: "server" });
    const n = items.length;
    const coords = [];
    if (h > w) {
      const nw = w * 0.78, nh = h * 0.145, sy = h * 0.21;
      const gapY = Math.max(18, (h * 0.66 - n * nh) / Math.max(1, n - 1));
      for (let i = 0; i < n; i++) coords.push([(w - nw) / 2, sy + i * (nh + gapY), nw, nh]);
    } else if (n === 4) {
      const nw = w * 0.33, nh = h * 0.24, lx = w * 0.11, rx = w * 0.56, ty = h * 0.24, by = h * 0.57;
      coords.push([lx, ty, nw, nh], [rx, ty, nw, nh], [rx, by, nw, nh], [lx, by, nw, nh]);
    } else {
      const nw = w * (n === 3 ? 0.24 : 0.34), nh = h * 0.36, gapX = w * 0.065;
      const sx0 = (w - (n * nw + (n - 1) * gapX)) / 2;
      for (let i = 0; i < n; i++) coords.push([sx0 + i * (nw + gapX), h * 0.32, nw, nh]);
    }

    const activeIdx = Math.min(n - 1, Math.floor(clamp01((tA - 0.35) / Math.max(0.6, sc.duration - 0.65)) * n));
    for (let i = 0; i < n - 1; i++) {
      const connP = easeOutCubic((tA - (0.35 + i * 0.42)) / 0.45);
      if (connP <= 0.02) continue;
      const [x1, y1, w1, h1] = coords[i];
      const [x2, y2, w2, h2] = coords[i + 1];
      const cx1 = x1 + w1 / 2, cy1 = y1 + h1 / 2;
      const cx2 = x2 + w2 / 2, cy2 = y2 + h2 / 2;
      const pipeCol = i <= activeIdx ? theme.accent : theme.muted;
      ctx.strokeStyle = pipeCol;
      ctx.lineWidth = Math.max(4, base * 0.008);
      ctx.beginPath();
      ctx.moveTo(cx1, cy1);
      ctx.lineTo(cx1 + (cx2 - cx1) * connP, cy1 + (cy2 - cy1) * connP);
      ctx.stroke();

      if (connP > 0.45) {
        drawArrowHead(ctx, cx1, cy1, (cx1 + cx2) * 0.5 + (cx2 - cx1) * 0.14, (cy1 + cy2) * 0.5 + (cy2 - cy1) * 0.14, pipeCol, Math.max(9, base * 0.018));
        const pt = (localT * 1.15 + i * 0.3) % 1;
        ctx.fillStyle = theme.accent;
        ctx.strokeStyle = theme.surface;
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.arc(cx1 + (cx2 - cx1) * pt, cy1 + (cy2 - cy1) * pt, 6, 0, Math.PI * 2);
        ctx.fill();
        ctx.stroke();
        const actLbl = String(items[i].action || "next").slice(0, 16);
        if (actLbl) drawTiltedSticker(ctx, actLbl, (cx1 + cx2) / 2, (cy1 + cy2) / 2, Math.max(10, Math.round(base * 0.019)), theme.surface, theme.text, pipeCol, 0, 0, 1);
      }
    }

    items.forEach((item, i) => {
      const popP = easeOutBack((tA - (0.14 + i * 0.36)) / 0.42);
      if (popP <= 0.04) return;
      const [nx, ny, nw, nh] = coords[i];
      const isAct = i === activeIdx;
      const liftY = -6 * Math.sin(clamp01(popP) * Math.PI * 0.5) - (isAct ? 5 : 0);
      const bx = nx, by = ny + liftY;
      const nFill = isCraft && !isDark ? pal[i % pal.length] : theme.surface;
      drawBoxShadow(ctx, bx, by, nw, nh, 14, nFill, isAct ? theme.accent : theme.border, isAct ? 3 : bw, Math.max(2, sh));

      const icR = Math.max(14, Math.min(nw, nh) * 0.16);
      const icX = bx + icR + 18;
      const icY = by + (h > w ? nh / 2 : icR + 18);
      drawConceptIcon(ctx, item.icon || "gear", icX, icY, icR * 0.72, isAct ? theme.accent_text : theme.text, isAct ? theme.accent : pal[i % pal.length]);

      const tx = h > w || n === 4 ? icX + icR + 14 : bx + 16;
      const ty = h > w || n === 4 ? by + 18 : icY + icR + 14;
      const tw = Math.max(80, bx + nw - tx - 14);
      ctx.font = `700 ${Math.max(14, Math.round(base * 0.032))}px "Segoe UI", sans-serif`;
      ctx.fillStyle = isCraft && !isDark ? "#181410" : theme.text;
      ctx.textAlign = "left";
      ctx.textBaseline = "top";
      const tLines = wrapLines(ctx, String(item.title || `Step ${i + 1}`), tw).slice(0, 2);
      tLines.forEach((ln, li) => ctx.fillText(ln, tx, ty + li * base * 0.038));
      const descTop = ty + tLines.length * base * 0.038 + 4;
      ctx.font = `400 ${Math.max(12, Math.round(base * 0.022))}px "Segoe UI", sans-serif`;
      ctx.fillStyle = isCraft && !isDark ? "#41372D" : theme.muted;
      wrapLines(ctx, String(item.desc || ""), tw).slice(0, 2).forEach((ln, li) => ctx.fillText(ln, tx, descTop + li * base * 0.028));
      if (isCraft) drawTapeStrip(ctx, bx + nw / 2, by + 2, i % 2 === 0 ? -2 : 2, 42, 12);
    });
    return;
  }

  if (sc.kind === "timeline_track") {
    const isCraft = isCraftTheme(theme);
    const isDark = isDarkTheme(theme);
    const tA = craftTime(localT, isCraft);
    drawPaper(ctx, w, h, theme, localT);
    drawWatermark(ctx, w, h, sb);
    const pal = theme.card_palette || [theme.accent];

    if (sc.badge) drawTiltedSticker(ctx, sc.badge.toUpperCase(), w * 0.16, h * 0.12, Math.max(11, Math.round(base * 0.022)), theme.accent, theme.accent_text, theme.border, sh, 1.5, easeOutBack(tA / 0.35));
    if (sc.headline) {
      ctx.font = `700 ${Math.max(15, Math.round(base * 0.035))}px "Segoe UI", sans-serif`;
      ctx.fillStyle = theme.text;
      ctx.textAlign = "left";
      ctx.textBaseline = "top";
      wrapLines(ctx, sc.headline, w * 0.64).slice(0, 2).forEach((ln, li) => ctx.fillText(ln, w * 0.30, h * 0.095 + li * Math.round(base * 0.044)));
    }

    const items = (sc.items || []).slice(0, 4);
    if (!items.length) items.push({ badge: "PHASE 1", title: "Proposal", desc: "Introduced", icon: "document" }, { badge: "PHASE 2", title: "Review", desc: "Debated", icon: "scale" }, { badge: "PHASE 3", title: "Enacted", desc: "In effect", icon: "shield" });
    const n = items.length;
    const sweepP = easeOutCubic(tA / Math.max(0.8, sc.duration - 0.55));

    if (h > w) {
      const ax = w * 0.22, ys = h * 0.23, ye = h * 0.80;
      ctx.strokeStyle = theme.muted;
      ctx.lineWidth = 5;
      ctx.beginPath(); ctx.moveTo(ax, ys); ctx.lineTo(ax, ye); ctx.stroke();
      const curY = ys + (ye - ys) * sweepP;
      ctx.strokeStyle = theme.accent;
      ctx.lineWidth = 6;
      ctx.beginPath(); ctx.moveTo(ax, ys); ctx.lineTo(ax, curY); ctx.stroke();
      items.forEach((item, i) => {
        const frac = i / Math.max(1, n - 1);
        const my = ys + (ye - ys) * frac;
        if (sweepP < frac - 0.12) return;
        ctx.fillStyle = sweepP >= frac ? theme.accent : theme.surface;
        ctx.strokeStyle = theme.accent; ctx.lineWidth = 3;
        ctx.beginPath(); ctx.arc(ax, my, 10, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
        const cx = w * 0.31, cy = my - h * 0.065, cw = w * 0.62, ch = h * 0.13;
        drawBoxShadow(ctx, cx, cy, cw, ch, 12, theme.surface, theme.border, bw, Math.max(2, sh));
        ctx.font = `700 ${Math.max(11, Math.round(base * 0.022))}px "Segoe UI", sans-serif`; ctx.fillStyle = theme.accent; ctx.textAlign = "left"; ctx.textBaseline = "top";
        ctx.fillText(String(item.badge || ""), cx + 14, cy + 10);
        ctx.font = `700 ${Math.max(14, Math.round(base * 0.03))}px "Segoe UI", sans-serif`; ctx.fillStyle = theme.text;
        ctx.fillText(String(item.title || "").slice(0, 24), cx + 14, cy + 32);
      });
      return;
    }

    const axisY = h * 0.53, xs = w * 0.13, xe = w * 0.87;
    ctx.strokeStyle = theme.muted; ctx.lineWidth = 6;
    ctx.beginPath(); ctx.moveTo(xs, axisY); ctx.lineTo(xe, axisY); ctx.stroke();
    const curX = xs + (xe - xs) * sweepP;
    ctx.strokeStyle = theme.accent; ctx.lineWidth = 7;
    ctx.beginPath(); ctx.moveTo(xs, axisY); ctx.lineTo(curX, axisY); ctx.stroke();
    ctx.fillStyle = theme.accent;
    ctx.beginPath(); ctx.arc(curX, axisY, 9, 0, Math.PI * 2); ctx.fill();

    const cw = Math.min(w * 0.24, (xe - xs) / Math.max(1.6, n * 0.72));
    const ch = h * 0.22;
    items.forEach((item, i) => {
      const pop = easeOutBack((tA - (0.2 + i * 0.42)) / 0.4);
      if (pop <= 0.05) return;
      const frac = n === 1 ? 0.5 : i / (n - 1);
      const mx = xs + (xe - xs) * frac;
      const above = i % 2 === 0;
      const isCur = sweepP >= frac - 0.06;
      const dotR = 11 * Math.min(1.15, pop);
      ctx.fillStyle = isCur ? theme.accent : theme.surface;
      ctx.strokeStyle = theme.accent; ctx.lineWidth = 3;
      ctx.beginPath(); ctx.arc(mx, axisY, dotR, 0, Math.PI * 2); ctx.fill(); ctx.stroke();

      const cardY = above ? axisY - ch - h * 0.065 : axisY + h * 0.065;
      const cardX = Math.max(w * 0.04, Math.min(w - cw - w * 0.04, mx - cw / 2));
      ctx.strokeStyle = isCur ? theme.accent : theme.border; ctx.lineWidth = 3;
      ctx.beginPath(); ctx.moveTo(mx, above ? axisY - dotR : axisY + dotR); ctx.lineTo(mx, above ? cardY + ch : cardY); ctx.stroke();

      const cFill = isCraft && !isDark ? pal[i % pal.length] : theme.surface;
      drawBoxShadow(ctx, cardX, cardY, cw, ch, 12, cFill, isCur ? theme.accent : theme.border, isCur ? 3 : bw, Math.max(2, sh));
      drawConceptIcon(ctx, item.icon || "clock", cardX + 22, cardY + 24, Math.max(11, base * 0.018), isCur ? theme.accent_text : theme.text, isCur ? theme.accent : pal[i % pal.length]);
      ctx.font = `700 ${Math.max(11, Math.round(base * 0.021))}px "Segoe UI", sans-serif`;
      ctx.fillStyle = isDark ? theme.accent : theme.border; ctx.textAlign = "left"; ctx.textBaseline = "middle";
      ctx.fillText(String(item.badge || `0${i + 1}`).slice(0, 14), cardX + 44, cardY + 22);
      ctx.font = `700 ${Math.max(14, Math.round(base * 0.03))}px "Segoe UI", sans-serif`;
      ctx.fillStyle = isCraft && !isDark ? "#181410" : theme.text; ctx.textBaseline = "top";
      const tlTitle = wrapLines(ctx, String(item.title || ""), cw - 24).slice(0, 2);
      tlTitle.forEach((ln, li) => ctx.fillText(ln, cardX + 14, cardY + 42 + li * base * 0.036));
      const tlDescY = cardY + 42 + tlTitle.length * base * 0.036 + 4;
      ctx.font = `400 ${Math.max(11, Math.round(base * 0.021))}px "Segoe UI", sans-serif`;
      ctx.fillStyle = isCraft && !isDark ? "#41372D" : theme.muted;
      wrapLines(ctx, String(item.desc || ""), cw - 24).slice(0, 2).forEach((ln, li) => ctx.fillText(ln, cardX + 14, tlDescY + li * base * 0.026));
    });
    return;
  }

  if (sc.kind === "concept_map") {
    const isCraft = isCraftTheme(theme);
    const isDark = isDarkTheme(theme);
    const tA = craftTime(localT, isCraft);
    drawPaper(ctx, w, h, theme, localT);
    drawWatermark(ctx, w, h, sb);
    const pal = theme.card_palette || [theme.accent];

    if (sc.badge) drawTiltedSticker(ctx, sc.badge.toUpperCase(), w * 0.5, h * 0.11, Math.max(11, Math.round(base * 0.022)), theme.accent, theme.accent_text, theme.border, sh, -1.2, easeOutBack(tA / 0.35));
    const items = (sc.items || []).slice(0, 4);
    if (!items.length) items.push({ title: "Core Input", desc: "Starts flow", icon: "bolt" }, { title: "Validation", desc: "Applies rules", icon: "shield" }, { title: "Impact", desc: "Real outcome", icon: "chart" });
    const n = items.length;
    const hx = w / 2, hy = h * 0.52;
    const radX = w * (w >= h ? 0.33 : 0.28), radY = h * (w >= h ? 0.27 : 0.27);
    const cw = w * (w >= h ? 0.26 : 0.42), ch = h * (w >= h ? 0.17 : 0.16);
    const angles = n === 4 ? [-2.45, -0.68, 2.45, 0.68] : (n === 3 ? [-2.5, -0.64, Math.PI / 2] : [-Math.PI, 0]);

    items.forEach((_, i) => {
      const spokeP = easeOutCubic((tA - (0.28 + i * 0.24)) / 0.40);
      if (spokeP <= 0.02) return;
      const ang = angles[i % angles.length];
      const tx = hx + Math.cos(ang) * radX, ty = hy + Math.sin(ang) * radY;
      ctx.strokeStyle = isDark ? pal[i % pal.length] : theme.accent;
      ctx.lineWidth = Math.max(3, base * 0.006);
      ctx.beginPath(); ctx.moveTo(hx, hy); ctx.lineTo(hx + (tx - hx) * spokeP, hy + (ty - hy) * spokeP); ctx.stroke();
    });

    const hubP = easeOutBack(tA / 0.40);
    const hw = w * (w >= h ? 0.20 : 0.42), hh = h * 0.14;
    if (hubP > 0.05) {
      drawBoxShadow(ctx, hx - hw / 2, hy - hh / 2, hw, hh, 20, theme.accent, theme.border, Math.max(2, bw), Math.max(3, sh));
      ctx.font = `700 ${Math.max(15, Math.round(base * 0.035))}px "Segoe UI", sans-serif`;
      ctx.fillStyle = theme.accent_text; ctx.textAlign = "center"; ctx.textBaseline = "middle";
      const hLines = wrapLines(ctx, sc.headline || sb.product_name, hw - 24).slice(0, 2);
      hLines.forEach((ln, li) => ctx.fillText(ln, hx, hy + (li - (hLines.length - 1) / 2) * base * 0.044));
    }

    items.forEach((item, i) => {
      const cardP = easeOutBack((tA - (0.42 + i * 0.26)) / 0.38);
      if (cardP <= 0.05) return;
      const ang = angles[i % angles.length];
      const cxC = hx + Math.cos(ang) * radX, cyC = hy + Math.sin(ang) * radY;
      const bx = Math.max(w * 0.04, Math.min(w - cw - w * 0.04, cxC - cw / 2));
      const by = Math.max(h * 0.17, Math.min(h * 0.86 - ch, cyC - ch / 2));
      const colF = isCraft && !isDark ? pal[i % pal.length] : theme.surface;
      drawBoxShadow(ctx, bx, by, cw, ch, 14, colF, isDark ? pal[i % pal.length] : theme.border, bw, Math.max(2, sh));
      drawConceptIcon(ctx, item.icon || "gear", bx + 24, by + ch / 2, Math.max(11, base * 0.017), isDark ? theme.text : theme.accent_text, pal[i % pal.length]);
      ctx.font = `700 ${Math.max(13, Math.round(base * 0.029))}px "Segoe UI", sans-serif`;
      ctx.fillStyle = isCraft && !isDark ? "#181410" : theme.text; ctx.textAlign = "left"; ctx.textBaseline = "top";
      const cmTitle = wrapLines(ctx, String(item.title || ""), cw - 58).slice(0, 2);
      cmTitle.forEach((ln, li) => ctx.fillText(ln, bx + 48, by + 14 + li * base * 0.033));
      const cmDescY = by + 14 + cmTitle.length * base * 0.033 + 4;
      ctx.font = `400 ${Math.max(11, Math.round(base * 0.021))}px "Segoe UI", sans-serif`;
      ctx.fillStyle = isCraft && !isDark ? "#41372D" : theme.muted;
      wrapLines(ctx, String(item.desc || ""), cw - 58).slice(0, 2).forEach((ln, li) => ctx.fillText(ln, bx + 48, cmDescY + li * base * 0.025));
    });
    return;
  }

  if (sc.kind === "chart_spotlight") {
    const isCraft = isCraftTheme(theme);
    const tA = craftTime(localT, isCraft);
    drawPaper(ctx, w, h, theme, localT);
    drawWatermark(ctx, w, h, sb);
    const pal = theme.card_palette || [theme.accent];

    if (sc.badge) drawTiltedSticker(ctx, sc.badge.toUpperCase(), w * 0.16, h * 0.12, Math.max(11, Math.round(base * 0.022)), theme.accent, theme.accent_text, theme.border, sh, -1.5, easeOutBack(tA / 0.35));
    if (sc.headline) {
      ctx.font = `700 ${Math.max(15, Math.round(base * 0.034))}px "Segoe UI", sans-serif`;
      ctx.fillStyle = theme.text; ctx.textAlign = "left"; ctx.textBaseline = "middle";
      ctx.fillText(sc.headline.slice(0, 48), w * 0.30, h * 0.12);
    }

    const items = (sc.items || []).slice(0, 4);
    if (!items.length) items.push({ label: "Primary Metric", after: "80%", pct: 80, icon: "chart" });
    const px1 = w * 0.08, py1 = h * 0.21, pw = w * 0.84, ph = h * 0.63;
    drawBoxShadow(ctx, px1, py1, pw, ph, 18, theme.surface, theme.border, bw, Math.max(3, sh));

    const n = items.length;
    const rowH = Math.max(56, (ph - 40) / n);
    const bLeft = px1 + pw * 0.05, bRight = px1 + pw * 0.84, bSpan = Math.max(80, bRight - bLeft);
    items.forEach((item, i) => {
      const ry = py1 + 26 + i * rowH;
      const animP = easeOutCubic((tA - (0.22 + i * 0.24)) / 0.72);
      const pct = Math.min(100, Math.max(12, Number(item.pct || 65)));
      const bCol = i > 0 ? pal[i % pal.length] : theme.accent;
      drawConceptIcon(ctx, item.icon || "chart", bLeft + 12, ry + 14, Math.max(9, base * 0.017), theme.text);
      ctx.font = `700 ${Math.max(14, Math.round(base * 0.031))}px "Segoe UI", sans-serif`;
      ctx.fillStyle = theme.text; ctx.textAlign = "left"; ctx.textBaseline = "top";
      ctx.fillText(String(item.label || "").slice(0, 30), bLeft + 34, ry + 4);
      const ty = ry + 34, th = Math.max(18, base * 0.032);
      ctx.fillStyle = theme.bg_bottom;
      ctx.beginPath(); ctx.roundRect(bLeft, ty, bSpan, th, 9); ctx.fill();
      if (animP > 0.04) {
        ctx.fillStyle = bCol;
        ctx.beginPath(); ctx.roundRect(bLeft, ty, Math.max(14, bSpan * (pct / 100) * animP), th, 9); ctx.fill();
        if (animP > 0.35) {
          ctx.font = `700 ${Math.max(17, Math.round(base * 0.044))}px "Segoe UI", sans-serif`;
          ctx.fillStyle = bCol;
          ctx.fillText(String(item.after || `${Math.round(pct)}%`), bRight + 16, ty - 4);
        }
      }
    });
    return;
  }

  if (sc.kind === "debate_split") {
    const isCraft = isCraftTheme(theme);
    const isDark = isDarkTheme(theme);
    const tA = craftTime(localT, isCraft);
    drawPaper(ctx, w, h, theme, localT);
    drawWatermark(ctx, w, h, sb);
    if (sc.headline) {
      ctx.font = `700 ${Math.max(15, Math.round(base * 0.034))}px "Segoe UI", sans-serif`;
      ctx.fillStyle = theme.text; ctx.textAlign = "left"; ctx.textBaseline = "top";
      wrapLines(ctx, sc.headline, w * 0.78).slice(0, 2).forEach((ln, li) => ctx.fillText(ln, w * 0.11, h * 0.09 + li * base * 0.044));
    }
    const items = (sc.items || []).slice(0, 3);
    if (!items.length) items.push({ before: "Supporters view", after: "Critics concern" });
    const lHdr = (sc.subtext || "SIDE A").slice(0, 22), rHdr = (sc.highlight || "SIDE B").slice(0, 22);
    const lp = easeOutBack((tA - 0.15) / 0.42), rp = easeOutBack((tA - 0.38) / 0.42);
    const colW = w * (w >= h ? 0.40 : 0.84), colH = h * (w >= h ? 0.62 : 0.30);
    const lx1 = w * 0.08, ly1 = w >= h ? h * 0.22 : h * 0.20;
    const rx1 = w >= h ? w * 0.52 : w * 0.08, ry1 = w >= h ? h * 0.22 : h * 0.54;

    if (lp > 0.05) {
      const sx = (1 - Math.min(1, lp)) * -40;
      drawBoxShadow(ctx, lx1 + sx, ly1, colW, colH, 16, theme.surface, theme.accent, bw, Math.max(3, sh));
      ctx.font = `700 ${Math.max(11, Math.round(base * 0.022))}px "Segoe UI", sans-serif`;
      ctx.fillStyle = isDark ? theme.accent : theme.border; ctx.textAlign = "left"; ctx.textBaseline = "top";
      ctx.fillText(lHdr.toUpperCase(), lx1 + sx + 20, ly1 + 18);
    }
    if (rp > 0.05) {
      const sx = (1 - Math.min(1, rp)) * 40;
      drawBoxShadow(ctx, rx1 + sx, ry1, colW, colH, 16, theme.surface, theme.success, bw, Math.max(3, sh));
      ctx.font = `700 ${Math.max(11, Math.round(base * 0.022))}px "Segoe UI", sans-serif`;
      ctx.fillStyle = theme.success; ctx.textAlign = "left"; ctx.textBaseline = "top";
      ctx.fillText(rHdr.toUpperCase(), rx1 + sx + 20, ry1 + 18);
    }
    const rowGap = Math.max(56, (colH - 64) / Math.max(1, items.length));
    items.forEach((item, i) => {
      if (tA < 0.55 + i * 0.34) return;
      ctx.font = `700 ${Math.max(13, Math.round(base * 0.03))}px "Segoe UI", sans-serif`;
      ctx.fillStyle = theme.text; ctx.textAlign = "left"; ctx.textBaseline = "top";
      wrapLines(ctx, String(item.before || ""), colW - 40).slice(0, 2).forEach((ln, li) => ctx.fillText(ln, lx1 + 20, ly1 + 54 + i * rowGap + li * base * 0.036));
      wrapLines(ctx, String(item.after || ""), colW - 40).slice(0, 2).forEach((ln, li) => ctx.fillText(ln, rx1 + 20, ry1 + 54 + i * rowGap + li * base * 0.036));
    });
    drawTiltedSticker(ctx, "VS", w / 2, w >= h ? ly1 + colH / 2 : (ly1 + colH + ry1) / 2, Math.max(13, Math.round(base * 0.025)), theme.accent, theme.accent_text, theme.border, sh, -4, easeOutBack((tA - 0.32) / 0.36));
    return;
  }

  if (sc.kind === "dot_matrix") {
    const isCraft = isCraftTheme(theme);
    const isDark = isDarkTheme(theme);
    const tA = craftTime(localT, isCraft);
    drawPaper(ctx, w, h, theme, localT);
    drawWatermark(ctx, w, h, sb);

    if (sc.badge) {
      const bp = easeOutCubic((tA - 0.04) / 0.28);
      if (bp > 0.05) {
        const bwTxt = sc.badge.toUpperCase().slice(0, 28);
        ctx.font = `700 ${Math.max(11, Math.round(base * 0.022))}px "Segoe UI", sans-serif`;
        const pw = ctx.measureText(bwTxt).width + 24;
        const ph = Math.max(24, Math.round(base * 0.048));
        ctx.fillStyle = theme.accent;
        ctx.beginPath();
        ctx.roundRect(w * 0.09, h * 0.09, pw, ph, ph / 2);
        ctx.fill();
        ctx.fillStyle = theme.accent_text;
        ctx.textAlign = "left";
        ctx.textBaseline = "middle";
        ctx.fillText(bwTxt, w * 0.09 + 12, h * 0.09 + ph / 2);
      }
    }

    const rawVal = String(sc.highlight || sc.subtext || "910").trim();
    const digits = rawVal.replace(/\D/g, "");
    const targetNum = digits ? parseInt(digits, 10) : 910;
    const suffix = rawVal.replace(/\d/g, "").trim().slice(0, 6);
    const fillRatio = rawVal.includes("%") && targetNum <= 100
      ? targetNum / 100
      : (targetNum < 100 ? Math.min(0.95, Math.max(0.35, targetNum / 100)) : 0.72);
    const countP = easeOutCubic((tA - 0.14) / Math.max(0.8, Math.min(1.5, sc.duration * 0.55)));
    const statStr = `${Math.round(targetNum * countP)}${suffix}`;

    const heroSz = Math.max(36, Math.round(base * 0.14));
    ctx.font = `900 ${heroSz}px "Segoe UI", sans-serif`;
    ctx.fillStyle = theme.accent;
    ctx.textBaseline = "top";
    const sW = ctx.measureText(statStr).width;
    const statX = w >= h ? w * 0.09 : (w - sW) / 2;
    const statY = w >= h ? h * 0.18 : h * 0.16;
    ctx.textAlign = "left";
    ctx.fillText(statStr, statX, statY);

    const headTxt = (sc.headline || "Every single data point mapped & ranked").replace(/\*/g, "");
    const hMaxW = w >= h ? w * 0.36 : w * 0.80;
    const hSz = Math.max(18, Math.round(base * 0.048));
    ctx.font = `700 ${hSz}px "Segoe UI", sans-serif`;
    ctx.fillStyle = theme.text;
    const headLines = wrapLines(ctx, headTxt, hMaxW).slice(0, 3);
    const headX = w >= h ? w * 0.09 : w * 0.10;
    const headY = statY + heroSz + Math.max(14, base * 0.03);
    headLines.forEach((ln, li) => ctx.fillText(ln, headX, headY + li * (hSz + 6)));

    const gx1 = w >= h ? w * 0.49 : w * 0.10;
    const gy1 = w >= h ? h * 0.16 : h * 0.44;
    const gx2 = w >= h ? w * 0.92 : w * 0.90;
    const gy2 = w >= h ? h * 0.84 : h * 0.83;
    const cols = w >= h ? 14 : 12;
    const rows = 10;
    const totalCells = cols * rows;
    const activeTarget = Math.max(1, Math.round(totalCells * fillRatio * countP));
    const gap = Math.max(5, Math.min((gx2 - gx1) / cols, (gy2 - gy1) / rows) * 0.22);
    const cellSz = Math.max(8, Math.min((gx2 - gx1 - gap * (cols - 1)) / cols, (gy2 - gy1 - gap * (rows - 1)) / rows));
    const rad = Math.max(3, cellSz * 0.25);
    const ox = gx1 + ((gx2 - gx1) - (cols * cellSz + (cols - 1) * gap)) / 2;
    const oy = gy1 + ((gy2 - gy1) - (rows * cellSz + (rows - 1) * gap)) / 2;
    const idleCol = isDark ? "rgba(148, 163, 184, 0.22)" : "rgba(100, 116, 139, 0.18)";

    for (let idx = 0; idx < totalCells; idx++) {
      const r = Math.floor(idx / cols);
      const c = idx % cols;
      const cx = ox + c * (cellSz + gap);
      const cy = oy + r * (cellSz + gap);
      const isOn = idx < activeTarget;
      const isLead = idx === activeTarget - 1 && countP < 0.99;
      ctx.fillStyle = isLead ? theme.text : (isOn ? theme.accent : idleCol);
      ctx.beginPath();
      ctx.roundRect(cx, cy, cellSz, cellSz, rad);
      ctx.fill();
    }
    return;
  }

  if (sc.kind === "checklist_pop") {
    const isCraft = isCraftTheme(theme);
    const tA = craftTime(localT, isCraft);
    drawPaper(ctx, w, h, theme, localT);
    drawWatermark(ctx, w, h, sb);

    const hSz = Math.max(22, Math.round(base * 0.062));
    ctx.font = `700 ${hSz}px "Segoe UI", sans-serif`;
    ctx.fillStyle = theme.text;
    ctx.textAlign = "left";
    ctx.textBaseline = "top";
    wrapLines(ctx, (sc.headline || "Verified Checklist").replace(/\*/g, ""), w * 0.82).slice(0, 2).forEach((ln, li) => {
      ctx.fillText(ln, w * 0.09, h * 0.09 + li * (hSz + 4));
    });

    const rows = (sc.items && sc.items.length ? sc.items : [
      { badge: "STEP 01", title: "Core problem identified" },
      { badge: "STEP 02", title: "Automated workflow built" },
      { badge: "STEP 03", title: "Real-time validation" },
      { badge: "STEP 04", title: "Production launch shipped" },
    ]).slice(0, 6);

    const topY = h * 0.25;
    const botY = h * 0.86;
    const gap = Math.max(10, h * 0.018);
    const rowH = Math.min(base * 0.14, Math.max(44, (botY - topY - gap * (rows.length - 1)) / Math.max(1, rows.length)));
    const x1 = w * 0.09;
    const rowW = w * 0.82;

    rows.forEach((item, i) => {
      const enterT = 0.12 + i * 0.24;
      const checkT = enterT + 0.18;
      const pIn = easeOutBack((tA - enterT) / 0.34);
      if (pIn <= 0.04) return;
      const pCheck = easeOutBack((tA - checkT) / 0.22);
      const isChecked = pCheck > 0.35;
      const dy = (1 - Math.min(1, pIn)) * 26;
      const ry1 = topY + i * (rowH + gap) + dy;

      drawBoxShadow(ctx, x1, ry1, rowW, rowH, 14, theme.surface, isChecked ? theme.success : theme.border, bw, Math.max(2, sh));
      const tag = String(item.badge || `0${i + 1}`).toUpperCase().slice(0, 12);
      const title = String(item.title || item.text || `Item ${i + 1}`).slice(0, 44);

      ctx.font = `700 ${Math.max(11, Math.round(base * 0.022))}px "Segoe UI", sans-serif`;
      const tw = ctx.measureText(tag).width + 18;
      const thP = Math.max(22, rowH * 0.44);
      ctx.fillStyle = theme.accent;
      ctx.beginPath();
      ctx.roundRect(x1 + 16, ry1 + (rowH - thP) / 2, tw, thP, 8);
      ctx.fill();
      ctx.fillStyle = theme.accent_text;
      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      ctx.fillText(tag, x1 + 25, ry1 + rowH / 2);

      ctx.font = `700 ${Math.max(13, Math.round(base * 0.032))}px "Segoe UI", sans-serif`;
      ctx.fillStyle = theme.text;
      ctx.fillText(title, x1 + 16 + tw + 14, ry1 + rowH / 2);

      const chkCx = x1 + rowW - 30;
      const chkCy = ry1 + rowH / 2;
      const chkR = Math.max(11, rowH * 0.27 * Math.min(1.12, Math.max(0.3, pCheck)));
      if (isChecked) {
        ctx.fillStyle = theme.success;
        ctx.beginPath();
        ctx.arc(chkCx, chkCy, chkR, 0, Math.PI * 2);
        ctx.fill();
        ctx.strokeStyle = "#FFFFFF";
        ctx.lineWidth = Math.max(2, chkR * 0.24);
        ctx.lineCap = "round";
        ctx.lineJoin = "round";
        ctx.beginPath();
        ctx.moveTo(chkCx - chkR * 0.42, chkCy + chkR * 0.04);
        ctx.lineTo(chkCx - chkR * 0.12, chkCy + chkR * 0.36);
        ctx.lineTo(chkCx + chkR * 0.46, chkCy - chkR * 0.32);
        ctx.stroke();
      } else {
        ctx.strokeStyle = theme.muted;
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.arc(chkCx, chkCy, chkR, 0, Math.PI * 2);
        ctx.stroke();
      }
    });
    return;
  }

  if (sc.kind === "counter_ticker") {
    const isCraft = isCraftTheme(theme);
    const tA = craftTime(localT, isCraft);
    drawPaper(ctx, w, h, theme, localT);
    drawWatermark(ctx, w, h, sb);

    let stripItems = (sc.items || []).map((it) => String(it.badge || it.title || "").slice(0, 10)).filter(Boolean);
    if (stripItems.length < 3) stripItems = ["'19", "'20", "'21", "'22", "'23", "'24", "'25", "'26"];
    stripItems = stripItems.slice(0, 8);
    const totalN = stripItems.length;
    let startVal = 1;
    const rawHl = String(sc.highlight || "").trim();
    if (rawHl.includes("/")) {
      const p0 = parseInt(rawHl.split("/")[0].trim(), 10);
      if (!Number.isNaN(p0)) startVal = Math.max(1, Math.min(totalN, p0));
    }
    const prog = clamp01((tA - 0.16) / Math.max(0.8, Math.min(1.8, sc.duration * 0.62)));
    const activeIdx = Math.min(totalN - 1, Math.max(startVal - 1, Math.round((startVal - 1) + prog * (totalN - startVal))));

    const hSz = Math.max(22, Math.round(base * 0.062));
    ctx.font = `700 ${hSz}px "Segoe UI", sans-serif`;
    ctx.fillStyle = theme.text;
    ctx.textAlign = "left";
    ctx.textBaseline = "top";
    wrapLines(ctx, (sc.headline || "Every step accounted for").replace(/\*/g, ""), w * 0.84).slice(0, 2).forEach((ln, li) => {
      ctx.fillText(ln, w * 0.08, h * 0.11 + li * (hSz + 4));
    });

    const bigSz = Math.max(40, Math.round(base * 0.15));
    ctx.font = `900 ${bigSz}px "Segoe UI", sans-serif`;
    ctx.fillStyle = theme.accent;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(`${activeIdx + 1}/${totalN}`, w / 2, h * 0.43);

    if (sc.subtext) {
      ctx.font = `700 ${Math.max(15, Math.round(base * 0.034))}px "Segoe UI", sans-serif`;
      ctx.fillStyle = theme.muted;
      ctx.fillText(sc.subtext.slice(0, 60), w / 2, h * 0.56);
    }

    const pillGap = Math.max(8, w * 0.012);
    const pw = Math.max(36, (w * 0.86 - pillGap * (totalN - 1)) / totalN);
    const ph = Math.max(38, base * 0.088);
    const sxStart = (w - (pw * totalN + pillGap * (totalN - 1))) / 2;
    const sy1 = h * 0.72;
    ctx.font = `700 ${Math.max(12, Math.round(base * 0.023))}px "Segoe UI", sans-serif`;
    stripItems.forEach((lbl, i) => {
      const px1 = sxStart + i * (pw + pillGap);
      const isHit = i <= activeIdx;
      const isCur = i === activeIdx;
      const yOff = isCur ? -6 : 0;
      ctx.fillStyle = isCur ? theme.accent : theme.surface;
      ctx.strokeStyle = isHit ? theme.accent : theme.border;
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.roundRect(px1, sy1 + yOff, pw, ph, 12);
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = isCur ? theme.accent_text : (isHit ? theme.text : theme.muted);
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(lbl, px1 + pw / 2, sy1 + yOff + ph / 2);
    });
    return;
  }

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
    let heroSize = Math.max(34, Math.round(base * 0.145));
    ctx.font = `900 ${heroSize}px "Segoe UI", sans-serif`;
    const hwMeasure = ctx.measureText(sc.headline || "").width;
    if (hwMeasure > w * 0.88 && hwMeasure > 0) {
      heroSize = Math.max(24, Math.floor(heroSize * ((w * 0.88) / hwMeasure)));
      ctx.font = `900 ${heroSize}px "Segoe UI", sans-serif`;
    }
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

  if (sb.captions_enabled && sc.kind !== "brand_wipe" && sc.narration) {
    drawCaptionBar(ctx, sc, localT, sb);
  }
}

function tickLoop(ts) {
  if (!state.playing) return;
  const sb = state.storyboard;
  const total = sb ? sb.total_duration : 10;
  const prevT = state.playTime;
  if (state.voiceAudioLoaded && els.previewVoiceAudio && !els.previewVoiceAudio.paused && !els.previewVoiceAudio.ended) {
    state.playTime = els.previewVoiceAudio.currentTime;
  } else {
    const dt = state.lastTick ? (ts - state.lastTick) / 1000 : 0;
    state.lastTick = ts;
    state.playTime += dt;
  }
  if (state.playTime >= total) {
    state.playTime = 0;
    state.firedSfx.clear();
    if (state.voiceAudioLoaded && els.previewVoiceAudio) {
      els.previewVoiceAudio.currentTime = 0;
    }
  }
  if (sb && sb.sfx_events && !state.voiceAudioLoaded) {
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

function renderOllamaStatus(ol) {
  state.ollamaStatus = ol || { installed: false, running: false, models: [], recommended_model: "qwen2.5:1.5b" };
  if (els.llmModel) {
    const prev = els.llmModel.value;
    const models = state.ollamaStatus.models || [];
    els.llmModel.innerHTML = `<option value="">Auto-Pick (${esc(state.ollamaStatus.active_default || state.ollamaStatus.recommended_model || "best local")})</option>`;
    models.forEach((m) => {
      const opt = document.createElement("option");
      opt.value = m;
      opt.textContent = m;
      els.llmModel.appendChild(opt);
    });
    if (prev && models.includes(prev)) els.llmModel.value = prev;
  }
  if (els.ollamaStatusBadge) {
    if (state.ollamaStatus.running && (state.ollamaStatus.models || []).length) {
      els.ollamaStatusBadge.textContent = `🟢 Local AI Ready (${state.ollamaStatus.models.join(", ")})`;
      els.ollamaStatusBadge.style.borderColor = "#34D399";
    } else if (state.ollamaStatus.running) {
      const ps = state.ollamaStatus.pull_state || {};
      els.ollamaStatusBadge.textContent =
        ps.status === "pulling"
          ? `⏳ ${ps.message || "Downloading model..."}`
          : `🟡 Ollama running · No model downloaded yet`;
      els.ollamaStatusBadge.style.borderColor = "#F59E0B";
    } else if (state.ollamaStatus.installed) {
      els.ollamaStatusBadge.textContent = "🟡 Ollama installed — start Ollama app to use deep AI";
      els.ollamaStatusBadge.style.borderColor = "#F59E0B";
    } else {
      els.ollamaStatusBadge.textContent = "⚪ Ollama not detected · Using instant rule fallback";
      els.ollamaStatusBadge.style.borderColor = "";
    }
  }
  if (els.pullOllamaBtn) {
    const showPull = state.ollamaStatus.running && !(state.ollamaStatus.models || []).length;
    els.pullOllamaBtn.classList.toggle("hidden", !showPull);
  }
}

async function refreshOllamaStatus() {
  try {
    const r = await fetch("/api/ollama/status");
    if (r.ok) renderOllamaStatus(await r.json());
  } catch (_) {}
}

async function init() {
  const res = await fetch("/api/meta");
  const meta = await res.json();
  state.videoForms = meta.video_forms;
  state.stylePacks = meta.style_packs;
  state.sceneTypes = meta.scene_types;
  state.exportPresets = meta.export_presets || [];
  state.metaTemplates = meta.templates || [];
  renderOllamaStatus(meta.ollama);

  renderTemplateTabsGlobal();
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

  els.voiceName.innerHTML = "";
  const neuralVoices = meta.neural_voices || [];
  if (neuralVoices.length) {
    const ng = document.createElement("optgroup");
    ng.label = "Natural Neural Voices (Online · Video 1 & 2 Quality)";
    neuralVoices.forEach((nv) => {
      const opt = document.createElement("option");
      opt.value = nv.id;
      opt.textContent = nv.label;
      ng.appendChild(opt);
    });
    els.voiceName.appendChild(ng);
  }
  const winVoices = meta.voices || [];
  if (winVoices.length) {
    const wg = document.createElement("optgroup");
    wg.label = "Offline Windows Voices (Fallback)";
    winVoices.forEach((v) => {
      const opt = document.createElement("option");
      opt.value = v;
      opt.textContent = v;
      wg.appendChild(opt);
    });
    els.voiceName.appendChild(wg);
  }
  if (neuralVoices.length) {
    els.voiceName.value = neuralVoices[0].id;
  }

  await rebuildScenesFromForm();
  await refreshSocialMusic();
}

async function refreshSocialMusic() {
  if (!els.socialMusicList) return;
  try {
    const res = await fetch("/api/social-music", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        topic: (els.productName && els.productName.value.trim()) || "tech explainer",
        domain: isExplainerActive() ? ((els.explainerDomain && els.explainerDomain.value) || "tech_systems") : "tech_systems",
        bpm: (state.storyboard && state.storyboard.bpm) || state.customBpm || 118,
        aspect_ratio: (els.aspectRatio && els.aspectRatio.value) || "16:9",
      }),
    });
    if (!res.ok) return;
    const data = await res.json();
    els.socialMusicList.innerHTML = "";
    (data.suggestions || []).forEach((item) => {
      const row = document.createElement("div");
      row.className = "social-music-row";
      row.innerHTML = `
        <div class="sm-meta">
          <strong>${esc(item.platform)} · ${esc(item.mood)} <span class="meta-pill">${esc(item.bpm_fit)}</span></strong>
          <span class="sm-sub">Search: <code>${esc(item.search_query)}</code> — ${esc(item.why)}</span>
        </div>
        <button type="button" class="btn btn-secondary btn-sm">Copy Query</button>
      `;
      const btn = row.querySelector("button");
      btn.addEventListener("click", () => {
        if (navigator.clipboard) navigator.clipboard.writeText(item.search_query).catch(() => {});
        btn.textContent = "Copied!";
        setTimeout(() => { btn.textContent = "Copy Query"; }, 1200);
      });
      els.socialMusicList.appendChild(row);
    });
  } catch (_) {}
}

if (els.customMusicUpload) {
  els.customMusicUpload.addEventListener("change", async (ev) => {
    const f = ev.target.files[0];
    if (!f) return;
    if (els.customMusicStatus) els.customMusicStatus.textContent = `Uploading & detecting beats in ${f.name}...`;
    const fd = new FormData();
    fd.append("file", f);
    try {
      const res = await fetch("/api/upload", { method: "POST", body: fd });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Upload failed");
      state.customMusicId = data.file_id;
      state.customMusicName = f.name;
      const ma = data.music_analysis || {};
      state.customBpm = ma.bpm || 120;
      state.customBeats = ma.beat_times || [];
      if (els.musicEnabled) els.musicEnabled.checked = true;
      if (els.beatSync) els.beatSync.checked = true;
      if (els.clearCustomMusicBtn) els.clearCustomMusicBtn.classList.remove("hidden");
      if (els.customMusicStatus) {
        els.customMusicStatus.textContent = `Loaded ${f.name} · Detected ${Math.round(state.customBpm)} BPM (${state.customBeats.length} beats synced)`;
      }
      await refreshPreview();
    } catch (err) {
      if (els.customMusicStatus) els.customMusicStatus.textContent = `Error: ${err.message}`;
    }
  });
}

if (els.clearCustomMusicBtn) {
  els.clearCustomMusicBtn.addEventListener("click", async () => {
    state.customMusicId = null;
    state.customBpm = null;
    state.customBeats = [];
    state.customMusicName = "";
    if (els.customMusicUpload) els.customMusicUpload.value = "";
    els.clearCustomMusicBtn.classList.add("hidden");
    if (els.customMusicStatus) {
      els.customMusicStatus.textContent = 'Cleared custom track — using built-in Beat Style or "No Music".';
    }
    await refreshPreview();
  });
}

if (els.refreshSocialMusicBtn) {
  els.refreshSocialMusicBtn.addEventListener("click", refreshSocialMusic);
}

// Mode switcher
els.modeBtns.forEach((btn) => {
  btn.addEventListener("click", () => {
    setInputMode(btn.dataset.mode, true);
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
  els.captionsEnabled,
  els.voiceName,
].filter(Boolean).forEach((el) => el.addEventListener("input", () => {
  if (el === els.voiceEnabled) renderSceneList();
  schedulePreviewRefresh();
}));

els.accentColor.addEventListener("input", () => {
  state.accentTouched = true;
  schedulePreviewRefresh();
});

els.voiceRate.addEventListener("input", () => {
  const v = Number(els.voiceRate.value);
  els.rateVal.textContent = v > 0 ? `+${v}` : String(v);
  schedulePreviewRefresh();
});

els.playPauseBtn.addEventListener("click", () => {
  state.playing = !state.playing;
  els.playPauseBtn.textContent = state.playing ? "Pause" : "Play";
  if (state.playing) {
    state.lastTick = 0;
    state.firedSfx.clear();
    if (state.voiceAudioLoaded && els.previewVoiceAudio) {
      els.previewVoiceAudio.currentTime = state.playTime;
      els.previewVoiceAudio.play().catch(() => {});
    }
    requestAnimationFrame(tickLoop);
  } else if (els.previewVoiceAudio) {
    els.previewVoiceAudio.pause();
  }
});

if (els.voicePreviewBtn) {
  els.voicePreviewBtn.addEventListener("click", async () => {
    els.voicePreviewBtn.disabled = true;
    els.voicePreviewBtn.textContent = "Synthesizing...";
    try {
      const res = await fetch("/api/preview-voice", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(buildPayload(true)),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Voice synthesis failed");
      state.storyboard = data.storyboard;
      els.scrubBar.max = data.storyboard.total_duration;
      els.durationBadge.textContent = `${data.storyboard.total_duration.toFixed(1)}s · ${data.storyboard.width}×${data.storyboard.height}`;
      renderTimelineTrack();
      if (els.previewVoiceAudio) {
        els.previewVoiceAudio.src = data.audio_url;
        state.voiceAudioLoaded = true;
        state.playTime = 0;
        state.playing = true;
        els.playPauseBtn.textContent = "Pause";
        await els.previewVoiceAudio.play().catch(() => {});
        requestAnimationFrame(tickLoop);
      }
    } catch (err) {
      alert(err.message);
    } finally {
      els.voicePreviewBtn.disabled = false;
      els.voicePreviewBtn.textContent = "🔊 Preview Audio";
    }
  });
}

els.scrubBar.addEventListener("input", () => {
  state.playTime = Number(els.scrubBar.value);
  state.firedSfx.clear();
  if (state.voiceAudioLoaded && els.previewVoiceAudio) {
    els.previewVoiceAudio.currentTime = state.playTime;
  }
  drawFrame(state.playTime);
});

const EXPLAINER_SAMPLES = {
  hashing: `Hashing is the process of transforming any given key or a string of characters into another value. This is usually represented by a shorter, fixed-length value or key that makes it easier to find the original data. The most popular use for hashing is the implementation of hash tables. A hash function maps data of arbitrary size to fixed-size values called hash codes, digests, or hashes. It is a one-way mathematical function used in password storage, indexing, and data integrity verification.`,
  oauth: `How OAuth 2.0 Login Works
When you click Sign in with Google, the browser redirects you to the Authorization Server. Next, you approve requested scopes on the consent screen, which returns a temporary authorization code. Then your backend server swaps that code plus its client secret for an access token and ID token. Finally, the backend fetches protected profile data from the API without ever seeing your password. Unlike older password sharing, OAuth isolates credentials and reduces breach exposure by 85%.`,
  law: `How a Bill Becomes Law
First, a draft legislative bill is introduced in either house of Parliament or Congress by a minister or lawmaker. After the first reading, it moves to a committee for clause-by-clause scrutiny. Next, both chambers debate amendments and cast votes during final readings. However, supporters argue fast-track rules deliver urgent reforms, whereas critics warn rushing debates weakens public oversight. Once approved by majority vote in both houses, the President signs it into enforceable law nationwide.`,
  inflation: `Why Central Banks Raise Interest Rates
In 2022, global inflation surged above 8% as supply chains tightened and energy prices spiked. When consumer prices climb too fast, the central bank raises benchmark borrowing rates. Higher rates make home mortgages and business loans more expensive, which cools overall demand. Over 6 to 12 months, slower spending eases inflation pressure back toward a 2% target. On the other hand, rapid rate hikes also risk slowing economic growth and job creation.`,
};

function renderExplainerDigest(data) {
  if (!els.explainerDigest) return;
  const engLabel = data.used_llm
    ? `🧠 ${esc(data.engine || "Local Ollama")}`
    : `⚡ Rule Parser${data.llm_notice ? ` (${esc(data.llm_notice)})` : ""}`;
  const flowHtml = (data.workflow_steps || []).length
    ? `<div class="digest-chain">${data.workflow_steps
        .map((st, idx) => `<span class="digest-node">${esc(st.title)}</span>${idx < data.workflow_steps.length - 1 ? `<span class="digest-edge">—${esc(st.action || "next")}→</span>` : ""}`)
        .join("")}</div>`
    : "";
  const pillHtml = (data.pillars || []).length
    ? `<div class="hint">Key Ideas: ${data.pillars.map((p) => esc(p.title)).join(" · ")}</div>`
    : "";
  els.explainerDigest.innerHTML = `
    <div><strong>Understood:</strong> ${esc(data.topic)} <span class="meta-pill">${esc(data.domain.replace("_", " "))}</span> <span class="meta-pill">${engLabel}</span> → <strong>${esc(data.suggested_form.replace("explainer_", "").toUpperCase())}</strong></div>
    ${flowHtml}
    ${pillHtml}
  `;
  els.explainerDigest.classList.remove("hidden");
}

async function runExplainerBuild(rawText) {
  const txt = (rawText || "").trim();
  if (!txt) return;
  els.buildExplainerBtn.disabled = true;
  const brainMode = (els.brainMode && els.brainMode.value) || "auto";
  const llmModel = (els.llmModel && els.llmModel.value) || null;
  els.buildExplainerBtn.textContent = brainMode === "zero_llm" ? "Analyzing..." : "Thinking (Local AI)...";
  try {
    const domainHint = els.explainerDomain ? els.explainerDomain.value : "auto";
    const lengthPreset = els.explainerLength ? els.explainerLength.value : "standard";
    const res = await fetch("/api/parse-explainer", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        text: txt,
        domain_hint: domainHint,
        length_preset: lengthPreset,
        brain_mode: brainMode,
        llm_model: llmModel,
      }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Could not analyze text");

    state.topicText = txt;
    state.topicDomain = data.domain || domainHint;
    state.explainerLength = lengthPreset;
    state.brainMode = brainMode;
    state.llmModel = llmModel || "";
    state.explainerData = data;
    state.variation = 0;
    state.selectedTemplate = "topic_explainer";
    state.selectedForm = data.suggested_form || "explainer_workflow";
    state.selectedStyle = data.suggested_style || "blueprint_tech";
    state.accentTouched = false;
    await setInputMode("explainer", false);
    els.productName.value = data.topic || "Topic Explained";
    els.tagline.value = data.takeaway || "";
    els.ctaUrl.value = "";
    if (data.suggested_music) els.musicStyle.value = data.suggested_music;
    if (els.voiceEnabled) els.voiceEnabled.checked = true;
    if (els.captionsEnabled) els.captionsEnabled.checked = true;

    renderExplainerDigest(data);
    if (els.explainerStatus) {
      els.explainerStatus.textContent = data.used_llm
        ? `Local AI (${data.engine}) ready · playing preview →`
        : "Built with rule fallback · start/download Ollama model for deep AI";
    }
    await rebuildScenesFromForm();
    // Auto-start playback right on the first diagram scene so visual feedback is instant!
    const sb = state.storyboard;
    if (sb && sb.scenes && sb.scenes.length) {
      const diagIdx = sb.scenes.findIndex((s) => ["flow_diagram", "timeline_track", "concept_map", "debate_split", "chart_spotlight"].includes(s.kind));
      state.playTime = diagIdx >= 0 ? sb.scenes[diagIdx].start_time + 0.12 : 0;
      state.playing = true;
      state.lastTick = 0;
      state.firedSfx.clear();
      els.playPauseBtn.textContent = "Pause";
      drawFrame(state.playTime);
      requestAnimationFrame(tickLoop);
    }
  } catch (err) {
    alert(err.message);
  } finally {
    els.buildExplainerBtn.disabled = false;
    els.buildExplainerBtn.textContent = "Understand Text & Build Diagram Video";
  }
}

if (els.explainerText) {
  els.explainerText.addEventListener("input", () => {
    state.explainerData = null;
  });
}

if (els.refreshOllamaBtn) {
  els.refreshOllamaBtn.addEventListener("click", refreshOllamaStatus);
}

if (els.pullOllamaBtn) {
  els.pullOllamaBtn.addEventListener("click", async () => {
    const model = (state.ollamaStatus && state.ollamaStatus.recommended_model) || "qwen2.5:1.5b";
    els.pullOllamaBtn.disabled = true;
    els.pullOllamaBtn.textContent = `Downloading ${model}...`;
    try {
      await fetch("/api/ollama/pull", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ model }),
      });
      const pollId = setInterval(async () => {
        await refreshOllamaStatus();
        const st = state.ollamaStatus || {};
        if ((st.models || []).length || (st.pull_state && st.pull_state.status !== "pulling")) {
          clearInterval(pollId);
          els.pullOllamaBtn.disabled = false;
          els.pullOllamaBtn.textContent = `Download ${model} (Free Local AI)`;
        }
      }, 2000);
    } catch (err) {
      alert(err.message);
      els.pullOllamaBtn.disabled = false;
      els.pullOllamaBtn.textContent = `Download ${model} (Free Local AI)`;
    }
  });
}

if (els.buildExplainerBtn) {
  els.buildExplainerBtn.addEventListener("click", () => runExplainerBuild(els.explainerText.value));
}

if (els.explainerPresetRow) {
  els.explainerPresetRow.querySelectorAll("[data-exp-sample]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const sample = EXPLAINER_SAMPLES[btn.dataset.expSample] || "";
      if (els.explainerText) els.explainerText.value = sample;
      runExplainerBuild(sample);
    });
  });
}

els.addSceneBtn.addEventListener("click", () => {
  const kind = els.newSceneKind.value;
  const defaults = {
    flow_diagram: { kind, duration: 4.5, transition: "slide_left", badge: "WORKFLOW", headline: els.productName.value || "How It Works", items: [{ title: "Step 1", action: "triggers", desc: "Initial stage", icon: "user" }, { title: "Step 2", action: "verifies", desc: "Core rule", icon: "shield" }, { title: "Step 3", action: "completes", desc: "Final result", icon: "server" }], narration: "Here is how each step connects in order." },
    timeline_track: { kind, duration: 4.2, transition: "morph_circle", badge: "TIMELINE", headline: els.productName.value || "Key Stages", items: [{ badge: "STAGE 1", title: "Draft", desc: "First proposal", icon: "document" }, { badge: "STAGE 2", title: "Review", desc: "Formal check", icon: "scale" }, { badge: "STAGE 3", title: "Launch", desc: "Takes effect", icon: "bolt" }], narration: "Let us trace how this unfolds stage by stage." },
    concept_map: { kind, duration: 4.2, transition: "color_wipe", badge: "CORE PILLARS", headline: els.productName.value || "Core Idea", items: [{ title: "Speed", desc: "Cuts manual delay", icon: "bolt" }, { title: "Security", desc: "Isolates risk", icon: "shield" }, { title: "Scale", desc: "Works everywhere", icon: "globe" }], narration: "Three core ideas explain how it fits together." },
    chart_spotlight: { kind, duration: 4.0, transition: "color_wipe", badge: "DATA", headline: "Key figures in focus", items: [{ label: "Exposure Cut", after: "85%", pct: 85, icon: "shield" }, { label: "Inflation Peak", after: "8%", pct: 48, icon: "chart" }], narration: "Look at the numbers driving this shift." },
    debate_split: { kind, duration: 4.2, transition: "slide_left", badge: "PERSPECTIVES", headline: "Two Sides Compared", subtext: "Supporters Argue", highlight: "Critics Warn", items: [{ before: "Faster action", after: "Less oversight" }, { before: "Lower cost", after: "Narrower scope" }], narration: "Every policy choice brings clear trade-offs on both sides." },
    dot_matrix: { kind, duration: 3.4, transition: "zoom_through", badge: "KEY STAT", headline: "Total items analyzed & scored cleanly", highlight: "910", subtext: "High-impact insights identified", narration: "Over 910 data points compressed into crisp visual clarity." },
    checklist_pop: { kind, duration: 3.6, transition: "slide_left", badge: "VERIFIED", headline: "Everything Checked & Ready", items: [{ badge: "STEP 01", title: "Input validated cleanly" }, { badge: "STEP 02", title: "Core engine processed" }, { badge: "STEP 03", title: "Beat timing synced" }, { badge: "STEP 04", title: "Ready for export" }], narration: "Every single checkpoint clears automatically in seconds." },
    counter_ticker: { kind, duration: 3.4, transition: "morph_circle", badge: "PROGRESS", headline: "Every milestone ticked in sequence", highlight: "3/8", subtext: "Timeline complete across all releases", items: [{ badge: "'19" }, { badge: "'20" }, { badge: "'21" }, { badge: "'22" }, { badge: "'23" }, { badge: "'24" }, { badge: "'25" }, { badge: "'26" }], narration: "Tracking every stage from three of eight all the way to complete." },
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

function renderVideoPlan(plan) {
  if (!els.videoPlanCard || !plan) return;
  const eng = plan.used_llm
    ? `Ollama (${esc(plan.engine)})`
    : `NLP Director${plan.llm_notice ? ` (fallback)` : ""}`;
  const kwHtml = (plan.keywords || []).slice(0, 6).map((k) => `<span class="meta-pill">${esc(k)}</span>`).join(" ");
  const stepsHtml = (plan.plan_steps || [])
    .map(
      (s) =>
        `<div class="hint" style="margin-top:2px;"><strong>${s.step}. ${esc(s.purpose)}</strong> [${esc(s.kind)}] — ${esc(s.headline)}</div>`,
    )
    .join("");
  els.videoPlanCard.innerHTML = `
    <div><strong>Plan:</strong> ${esc(plan.arc_name)} · <span class="meta-pill">${esc(plan.site_category)}</span> <span class="meta-pill">${esc(eng)}</span></div>
    <div class="hint"><strong>Audience:</strong> ${esc(plan.audience)} · <strong>Tone:</strong> ${esc(plan.tone)} · <strong>Images:</strong> ${plan.images_used || 0}</div>
    <div class="hint">${esc(plan.why_this_plan || "")}</div>
    <div style="display:flex;flex-wrap:wrap;gap:4px;margin-top:2px;">${kwHtml}</div>
    <div style="margin-top:4px;">${stepsHtml}</div>
  `;
  els.videoPlanCard.classList.remove("hidden");
}

async function runVideoPlan(variationOverride = null) {
  if (variationOverride !== null) state.variation = variationOverride;
  if (els.planVideoBtn) {
    els.planVideoBtn.disabled = true;
    els.planVideoBtn.textContent = "Planning...";
  }
  if (els.planStatus) els.planStatus.textContent = "Analyzing keywords, evidence & picking a unique arc...";
  try {
    const res = await fetch("/api/plan-video", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        title: (els.productName && els.productName.value.trim()) || "Product",
        tagline: (els.tagline && els.tagline.value.trim()) || "",
        raw_text: state.rawText || "",
        cta_url: (els.ctaUrl && els.ctaUrl.value.trim()) || "",
        cta_text: (state.importedMeta && state.importedMeta.cta_text) || "Try it today",
        features: (state.importedMeta && state.importedMeta.features) || [],
        image_ids: state.imageIds || [],
        image_catalog: state.imageCatalog || [],
        dossier: state.scrapedDossier || null,
        mode: isExplainerActive() ? "explainer" : "product",
        variation: state.variation || 0,
        brain_mode: els.useOllamaPolish && els.useOllamaPolish.checked ? "auto" : "zero_llm",
        llm_model: (els.llmModel && els.llmModel.value) || null,
        aspect_ratio: (els.aspectRatio && els.aspectRatio.value) || "16:9",
      }),
    });
    const plan = await res.json();
    if (!res.ok) throw new Error(plan.detail || "Planning failed");
    state.currentPlan = plan;
    state.scrapedDossier = plan.dossier || state.scrapedDossier;
    state.siteCategory = plan.site_category || state.siteCategory;
    if (Array.isArray(plan.scenes) && plan.scenes.length) {
      state.scenes = plan.scenes;
      if (plan.suggested_style && !state.accentTouched) {
        state.selectedStyle = plan.suggested_style;
        renderStyleCards();
      }
      if (plan.suggested_music && els.musicStyle && !state.customMusicId) {
        els.musicStyle.value = plan.suggested_music;
      }
      renderSceneList();
      await refreshPreview();
    }
    renderVideoPlan(plan);
    if (els.planStatus) {
      els.planStatus.textContent = `Ready · ${plan.plan_steps.length} unique scenes planned (${plan.used_llm ? "Ollama" : "NLP"}).`;
    }
  } catch (err) {
    if (els.planStatus) els.planStatus.textContent = `Error: ${err.message}`;
  } finally {
    if (els.planVideoBtn) {
      els.planVideoBtn.disabled = false;
      els.planVideoBtn.textContent = "Generate Smart Plan & Script";
    }
  }
}

if (els.planVideoBtn) {
  els.planVideoBtn.addEventListener("click", () => {
    runVideoPlan((state.variation || 0) + 1);
  });
}

async function applyImported(data) {
  if (data.product_name) els.productName.value = data.product_name;
  if (data.tagline) els.tagline.value = data.tagline;
  if (data.cta_url !== undefined) els.ctaUrl.value = data.cta_url;
  state.variation = 0;
  state.siteCategory = data.site_category || "";
  state.rawText = data.raw_text || "";
  state.scrapedDossier = data.dossier || null;
  state.imageCatalog = data.image_catalog || [];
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
    // Merge scraped images while keeping any user-uploaded images too!
    const merged = [...state.imageIds];
    data.image_ids.forEach((id) => {
      if (!merged.includes(id)) merged.push(id);
    });
    state.imageIds = merged.slice(0, 8);
    renderThumbs();
  }
  if (data.video_plan) {
    state.currentPlan = data.video_plan;
    renderVideoPlan(data.video_plan);
    if (Array.isArray(data.video_plan.scenes) && data.video_plan.scenes.length) {
      state.scenes = data.video_plan.scenes;
      renderSceneList();
      await refreshPreview();
      return;
    }
  }
  await runVideoPlan(0);
}

if (els.remixScenesBtn) {
  els.remixScenesBtn.addEventListener("click", async () => {
    if (state.currentPlan || state.scrapedDossier) {
      await runVideoPlan((state.variation || 0) + 1);
      return;
    }
    state.variation = (state.variation + 1) % 3;
    await rebuildScenesFromForm();
  });
}

els.rebuildScenesBtn.addEventListener("click", rebuildScenesFromForm);

els.loadSampleBtn.addEventListener("click", async () => {
  state.selectedTemplate = "product_promo";
  await setInputMode("screenshots", false);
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
  const looksLikeProse = !/^[^\n]{1,60}:\s+/m.test(text) && text.split(/\s+/).length >= 16 && (text.match(/[.!?]/g) || []).length >= 2;
  if (looksLikeProse && els.explainerText) {
    els.explainerText.value = text;
    await runExplainerBuild(text);
    return;
  }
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
