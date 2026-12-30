import { onLanguageChange, setUiLanguage, tr, uiLanguage, uiLocale } from "./i18n.js";
import { animationFields, backgroundMode, backgroundOptions, chartFields, chartKey, chartQueries, chartStatus, defaultGradient, gradientFields, gradientPreview, gradientStops, regionChartKey } from "./charts.js";
import { appThumbnail, appVisibilityStatuses, inAppRotation, manualAppEnabled, newVisibilityCondition,
  rememberedThumbnails, rememberThumbnail, visibilityRuleFields, volumeControls } from "./dashboard.js";
import { appSettingsForm, appSettingsList, appSettingsLoading } from "./app-settings.js";
import { copyRules, defaultRuleValue, maxRules, newRegionRule, numericState, regionRuleForm, regionRules, resolveRules, ruleActions } from "./region-rules.js";
import { WIDTH, HEIGHT, drawClock, drawDraft, drawIconBitmap, iconSizes, rasterFonts } from "./pixels.js";
import { appTimeFields, displayControls, displayPage, emptyPlan, emptyPowerControl, newRule, planRuleSummary, powerForm,
  ruleForms, sensorForm, timingDialog } from "./display-panel.js";
import { indicatorFields, indicatorRuleFields, indicatorRuleLimit, indicatorsPage, initialIndicator, newIndicatorGradient,
  newIndicatorRule } from "./indicator-panel.js";
import { emptyChannel, newNotificationWindow, notificationDocument, notificationTabs, speechSound, warningFields, warningFromRecord, warningPage } from "./warning-panel.js";
import { assignedRotaryMode, bindingFields, controlsPage, deviceKeys, gestureNames, inputResult, recentInputs, rotaryProfile } from "./controls-panel.js";
import { diagnosticsPage, diagnosticLinks, diagnosticSummary, diagnosticHistory } from "./diagnostics-panel.js";
import { filterTemplates, layoutDocument, layoutExportOptions, layoutHub, layoutMapping, nativeImportForm, templateExample, validLayoutSource } from "./templates-panel.js";
import { backupPage, backupPreview } from "./backup-panel.js";
import { offlineIcons, iconPicker, iconTiles, iconCandidate, rasterizeGif, rasterizeIcon, searchIconify, fetchIconify } from "./icons-panel.js";
import { IconDesigner } from "./icon-designer.js";
import { featuredIcons, homeIconCategories, loadSharedOfflineIcons, smallStatusIcons } from "./offline-icons.js";
import { layoutBudget } from "./editor-budget.js";
import { matchesWords, sourceMatches, sourcePicker, workspaceMatches, workspaceSearch } from "./workspace-search.js";
import { entityField, entityName, entityValue, stateLabel, stateOptions, updateEntityFields } from "./entity-fields.js";
import { profileFields } from "./controls-panel.js";
import { colorPaletteDialog, editorColorField, iconButton, syncTextUnitFields, textUnitFields, uiIcon } from "./ui.js";

import { appRuleFields, attributeOptions, options, readingFields, scrollFields } from "./studio-fields.js";

const command = "tc002_control_center/command";
const stylesheet = new URL("./panel.css", import.meta.url).href;
const copy = (value) => structuredClone(value);
const sameOrder = (a, b) => a.length === b.length && a.every((key, index) => key === b[index]);
const slotKey = (row) => `${row.slot ?? ""}/${row.name}`;
const clamp = (number, min, max) => Math.max(min, Math.min(max, number));
const arrowMoves = new Map([["ArrowLeft", [-1, 0]], ["ArrowRight", [1, 0]], ["ArrowUp", [0, -1]], ["ArrowDown", [0, 1]]]);
const moveBox = ([x, y, width, height], dx, dy) => [clamp(x + dx, 0, WIDTH - width), clamp(y + dy, 0, HEIGHT - height), width, height];
const editorHistoryLimit = 30;
let elementNames;
onLanguageChange(() => {
  elementNames = { text: "Text", bar: tr("Balken"), chart: tr("Diagramm"), icon: "Icon", line: tr("Trennlinie") };
});
let powerSources;
onLanguageChange(() => {
  powerSources = { manual: tr("Manuelle Änderung"), schedule: tr("Wochenzeitplan"), motion: tr("Bewegungssensor"), entity: tr("Entitätszustand") };
});
let deliveryLabels;
onLanguageChange(() => {
  deliveryLabels = { disabled: tr("Deaktiviert"), off: tr("Ausgeschaltet"), outside: tr("Ausserhalb des Zeitfensters"),
  showing: tr("Auf der Uhr"), screen_off: tr("Display ist aus"), ready: tr("Bereit"), muted: tr("Stumm"), played: tr("Abgespielt") };
});
const layerIcons = { text: ["format-text", "T"], bar: ["progress-helper", "▬"], chart: ["chart-line", "⌁"],
  icon: ["image-outline", "▧"], line: ["minus", "−"] };
const layerTitle = (region, states) => region.bitmap?.name || states?.[region.entity]?.attributes?.friendly_name ||
  region.entity || region.text || (region.type === "line" ? (region.box[2] < region.box[3] ? tr("Senkrecht") : tr("Waagrecht")) : tr("Ohne Entität"));
const escape = (value) => String(value ?? "").replace(/[&<>"']/g, (char) => ({
  "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
})[char]);
const handles = [["nw", 0, 0], ["n", 50, 0], ["ne", 100, 0], ["w", 0, 50],
  ["e", 100, 50], ["sw", 0, 100], ["s", 50, 100], ["se", 100, 100]];
const timingNames = ["appDurationMs", "transitionDurationMs", "transitionEffect"];
let fontNames;
onLanguageChange(() => {
  fontNames = {
  small: tr("Klassisch klein"), large: tr("Klassisch gross"),
  "matrix-light6": "Light · 5 px", "matrix-light6x": "Matrix Light 6X",
  "matrix-light8": "Matrix Light 8", "matrix-light8x": "Light · 8 px", "matrix-light8x6": "Matrix Light 8×6",
  "matrix-chunky6": "Chunky · 5 px", "matrix-chunky6x": "Chunky · 6 px",
  "matrix-chunky8": "Matrix Chunky 8", "matrix-chunky8x": "Chunky · 8 px", "matrix-chunky8x6": "Chunky · 7 px",
  "chunky-display-10": "Chunky · 10 px", "chunky-display-12": "Chunky · 12 px",
  "chunky-display-14": "Chunky · 14 px", "chunky-display-16": "Chunky · 16 px",
};
});
let fontGroups;
onLanguageChange(() => {
  fontGroups = [
  ["Chunky", ["matrix-chunky6", "matrix-chunky6x", "matrix-chunky8x6", "matrix-chunky8x"]],
  [tr("Chunky gross"), Object.keys(rasterFonts)],
  ["Matrix Light", ["matrix-light6", "matrix-light8x"]],
];
});

function paintFontExample(canvas, font) {
  drawDraft(canvas, {background: "#121417", regions: [{id: "specimen", type: "text", entity: "",
    font, box: [0, 0, WIDTH, HEIGHT], color: "#f3f6fa", align: "center", text: rasterFonts[font] ? "24°C" : "Aa 24°", scroll: false}]},
    {}, 0);
}
let orderControls;
onLanguageChange(() => {
  orderControls = `<ul id="rotation-order" class="app-grid" aria-label="${tr("Apps in Rotationsreihenfolge")}"></ul>
  <div id="order-actions" class="editor-actions" hidden><p id="order-status" class="muted" role="status"></p>
    <button data-action="order-cancel">${tr("Verwerfen")}</button>
    <button class="primary" data-action="order-save">${tr("Reihenfolge speichern")}</button></div>`;
});

function resizeIconRegion(region, size) {
  region.icon_size = size;
  const [x, y, width, height] = region.box;
  const nextWidth = Math.max(width, size), nextHeight = Math.max(height, size);
  region.box = [clamp(x - Math.floor((nextWidth - width) / 2), 0, WIDTH - nextWidth),
    clamp(y - Math.floor((nextHeight - height) / 2), 0, HEIGHT - nextHeight), nextWidth, nextHeight];
}

const newRegionId = () => `element-${crypto.getRandomValues(new Uint32Array(2)).join("-")}`;

function regionOf(type) {
  const id = newRegionId();
  if (type === "line") return { id, type, box: [10, 7, 32, 1], color: "#B8BED1", entity: "" };
  if (type === "chart") {
    return { id, type, box: [0, 8, 52, 8], color: "#74DCCC", entity: "",
      chart_type: "line", window: 360, scale: "auto" };
  }
  if (type === "bar") {
    return { id, type, box: [3, 12, 46, 3], color: "#74DCCC", track: "#202A38", entity: "", min: 0, max: 100 };
  }
  return { id, type, box: [0, 0, 52, 8], color: "#FFFFFF", entity: "", text: "", font: "matrix-light6",
    scroll: true, show_unit: true, align: "center", decimals: null };
}

function panelChrome() {
  return `<header class="top"><div class="identity">
          <div class="logo" aria-hidden="true">${uiIcon("dots-grid", "▦")}</div>
          <h1>TC002 Control Center</h1>
        </div><div class="section-buttons top-tools">
          <button type="button" class="with-icon search-trigger" data-action="workspace-search" aria-keyshortcuts="Control+K Meta+K">
            ${uiIcon("magnify", "⌕")} ${tr("Schnellzugriff")} <kbd>Ctrl+K</kbd></button>
          <button id="connection" class="badge connection-link" data-action="diagnostics" title="${tr("Verbindungsdiagnose öffnen")}">${tr("Verbindung prüfen")}</button>
        </div></header>
        <nav class="tabs" aria-label="${tr("Bereich")}">
          <button class="with-icon" data-action="overview">${uiIcon("view-grid-outline", "▦")} ${tr("Übersicht &amp; Apps")}</button>
          <button class="with-icon" data-action="warnings">${uiIcon("bell-outline", "♢")} ${tr("Benachrichtigungen & Indikatoren")}</button>
          <button class="with-icon" data-action="display">${uiIcon("calendar-clock", "◷")} ${tr("Display &amp; Zeitpläne")}</button>
          <button class="with-icon" data-action="controls">${uiIcon("knob", "◉")} ${tr("Tasten &amp; Drehknopf")}</button>
          <details class="device-menu"><summary class="with-icon">${uiIcon("dots-vertical", "⋮")}<span>${tr("Gerät")}</span></summary><div>
            <button class="with-icon" data-action="app-config-list">${uiIcon("apps", "▦")} ${tr("Uhr-Apps")}</button>
            <button class="with-icon" data-action="diagnostics">${uiIcon("stethoscope", "◇")} ${tr("Diagnose")}</button>
            <button class="with-icon" data-action="backup">${uiIcon("backup-restore", "↶")} ${tr("Sicherung")}</button>
          </div></details></nav>`;
}

class TC002ControlCenterPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this.page = "overview";
    this.data = { apps: {}, inventory: [] };
    this.draft = null;
    this.resetEditorHistory();
    this.key = null;
    this.revision = 0;
    this.dirty = false;
    this.busy = false;
    this.stateEpoch = 0;
    this.hasStatus = false;
    this.indicatorDrafts = new Map();
    this.indicatorRuleDrafts = new Map();
    this.zoom = 100;
    this.canvasView = "edit";
    this.scrollStarts = new Map();
    this.chartPreview = new Map();
    this.chartLoading = false;
    this.thumbnailDevice = null;
    this.thumbnails = new Map();
    this.thumbnailSample = null;
    this.appQuery = "";
    this.volumeDraft = null;
    this.appConfig = null;
    this.appConfigChanges = new Map();
    this.appConfigBusy = false;
    this.orderDraft = null;
    this.orderRejected = false;
    this.timingDraft = null;
    this.durationEdits = new Map();
    this.dragSlot = null;
    this.dragLayer = null;
    this.planDraft = null;
    this.planRevision = 0;
    this.manualBrightness = null;
    this.warningDraft = null;
    this.warningLayout = null;
    this.warningRevision = 0;
    this.warningScroll = new Map();
    this.warningDirty = false;
    this.sounds = null;
    this.soundsLoading = false;
    this.soundsError = "";
    this.controlsDraft = null;
    this.controlsRevision = 0;
    this.layoutShare = null;
    this.layoutScroll = new Map();
    this.layoutBusy = false;
    this.restoreFile = null;
    this.restoreChoices = {};
    this.iconLibrary = {};
    this.onlineIcons = {};
    this.iconEdit = null;
    this.iconEditRule = null;
    this.selectedInput = "knob";
    this.programUndo = null;
    try {
      const preset = JSON.parse(localStorage.getItem("tc002-rule-preset"));
      this.rulePreset = Array.isArray(preset) ? preset : [];
    } catch { this.rulePreset = []; }
    this.iconPicked = null;
    this.iconBusy = false;
    this.root = this.shadowRoot;
    this.root.innerHTML = `<link rel="stylesheet" href="${stylesheet}">
      <div class="shell">
        <div id="panel-chrome">${panelChrome()}</div>
        <div id="notice" class="notice" role="status" aria-live="polite"></div>
        <main id="content"></main>
        <dialog class="panel-dialog" id="panel-dialog" aria-labelledby="dialog-title" aria-describedby="dialog-description"></dialog>
        <dialog class="panel-dialog" id="entity-dialog" aria-labelledby="entity-dialog-title" aria-describedby="entity-dialog-description"></dialog>
      </div>`;
    this.root.addEventListener("click", (event) => this.onClick(event));
    this.root.getElementById("panel-dialog").addEventListener("cancel", (event) => {
      if (this.appConfigBusy && this.appConfig) event.preventDefault();
      if (this.busy && (this.root.getElementById("timing-actions") || this.root.getElementById("app-times"))) event.preventDefault();
    });
    this.root.getElementById("panel-dialog").addEventListener("close", (event) => {
      if (this.root.getElementById("timing-actions")) this.timingDraft = null;
      if (!event.currentTarget.open && event.currentTarget.querySelector("#app-times") && this.appTimes) {
        const { key, slot } = this.appTimes;
        const buttons = [...this.root.querySelectorAll('[data-action="app-times-open"]')];
        (buttons.find((button) => button.dataset.key === key && button.closest("[data-tile-id]")?.dataset.tileId === slot) ||
          buttons.find((button) => button.dataset.key === key))?.focus({ preventScroll: true });
        this.appTimes = null;
      }
      if (!event.currentTarget.open && this.paletteTrigger) {
        this.paletteTrigger.focus({ preventScroll: true });
        this.paletteTrigger = null;
      }
    });
    this.root.addEventListener("input", (event) => this.onInput(event));
    this.root.addEventListener("focusout", (event) => {
      if (this.editorHistory.group === event.target) this.editorHistory.group = null;
    });
    this.root.addEventListener("keydown", (event) => {
      if (this.onWorkspaceKey(event)) return;
      if (event.key === "Enter" && event.target.id === "icon-filter") {
        event.preventDefault();
        this.root.querySelector("#icon-results button")?.focus();
      }
      this.onEditorKey(event);
    });
    this.root.addEventListener("change", (event) => {
      if (event.target.id === "layout-file" && event.target.files[0]) this.openLayoutFile(event.target.files[0]);
      if (event.target.id === "backup-file" && event.target.files[0]) this.openBackupFile(event.target.files[0]);
      if (event.target.id === "icon-upload" && event.target.files[0]) this.openIconFile(event.target.files[0]);
    });
    this.root.addEventListener("pointerdown", (event) => this.startDrag(event));
    this.root.addEventListener("pointermove", (event) => this.moveDrag(event));
    this.root.addEventListener("lostpointercapture", (event) => this.finishDrag(event));
    this.root.addEventListener("dragstart", (event) => {
      if (event.target.closest("[data-layer-grip]")) this.startLayerDrag(event);
      else this.startSlotDrag(event);
    });
    this.root.addEventListener("dragover", (event) => {
      if (this.dragLayer) this.dragOverLayer(event);
      else this.dragOverSlot(event);
    });
    this.root.addEventListener("drop", (event) => {
      if (this.dragLayer) this.dropLayer(event);
      else this.dropSlot(event);
    });
    this.root.addEventListener("dragend", () => {
      this.endLayerDrag();
      this.endSlotDrag();
    });
  }

  set hass(value) {
    const previousStates = this._hass?.states;
    this._hass = value;
    const language = uiLanguage(value);
    setUiLanguage(language);
    if (this.lang !== language) {
      this.lang = language;
      this.root.getElementById("panel-chrome").innerHTML = panelChrome();
      if (this.isConnected) {
        this.root.getElementById("entity-dialog").close();
        this.root.getElementById("panel-dialog").close();
        this.renderPage();
        this.refresh();
      }
    }
    const dark = value?.themes?.darkMode;
    this.style.colorScheme = typeof dark === "boolean" ? (dark ? "dark" : "light") : "";
    if (value?.states !== previousStates) {
      this.renderSelectedReading();
      updateEntityFields(this.root, value?.states || {});
    }
  }

  connectedCallback() {
    this.renderPage();
    this.refresh();
    this.statusTimer = setInterval(() => this.refresh(), 4000);
    this.frameTimer = setInterval(() => this.frame(), 2000);
    this.previewTimer = setInterval(() => this.paint(), 100);
  }

  disconnectedCallback() {
    clearInterval(this.statusTimer);
    clearInterval(this.frameTimer);
    clearInterval(this.previewTimer);
    clearTimeout(this.chartPreviewTimer);
    clearTimeout(this.programUndoTimer);
    if (this.root.getElementById("panel-dialog").open) this.root.getElementById("panel-dialog").close();
  }

  call(action, fields = {}) {
    return this._hass.callWS({ type: command, action, language: this.lang || "en", ...fields });
  }

  openWorkspaceSearch() {
    if (this.busy || this.root.querySelector("dialog[open]")) return;
    this.showLayoutDialog(workspaceSearch);
    this.renderWorkspaceSearch();
    this.root.getElementById("workspace-query").focus();
  }

  renderWorkspaceSearch() {
    const query = this.root.getElementById("workspace-query");
    this.root.getElementById("workspace-results").innerHTML = workspaceMatches(query.value, this.data.apps,
      this.data.inventory, this.data.templates || {}, escape);
  }

  onWorkspaceKey(event) {
    if (event.isComposing) return false;
    if ((event.ctrlKey || event.metaKey) && !event.altKey && !event.shiftKey && event.key.toLowerCase() === "k" &&
        !this.root.querySelector("dialog[open]") && !this.busy) {
      event.preventDefault();
      event.stopPropagation();
      this.openWorkspaceSearch();
      return true;
    }
    const picker = event.target.closest(".workspace-search, .editor-source-picker");
    if (!picker) return false;
    const input = picker.querySelector('input[type="search"]');
    const results = [...picker.querySelectorAll("[data-workspace-result], [data-source-result]")];
    if (event.key === "Enter" && event.target === input) {
      event.preventDefault();
      results[0]?.click();
      return true;
    }
    if (!["ArrowUp", "ArrowDown"].includes(event.key) || !results.length) return false;
    const controls = [input, ...results];
    const index = controls.indexOf(event.target);
    if (index < 0) return false;
    event.preventDefault();
    const offset = event.key === "ArrowUp" ? -1 : 1;
    controls[(index + offset + controls.length) % controls.length].focus();
    return true;
  }

  renderSourcePicker() {
    const query = this.root.getElementById("editor-source-query");
    const filter = this.root.getElementById("entity-picker-filter");
    const { markup, feedback } = sourceMatches(this._hass?.states || {}, query.value, filter.value,
      this.entityPicker.field.value.trim(), escape);
    this.root.getElementById("editor-source-results").innerHTML = markup;
    const status = this.root.getElementById("entity-picker-feedback");
    if (status.textContent !== feedback) status.textContent = feedback;
  }

  openEntityPicker(button, field, filter, clearLabel) {
    if (!field || field.disabled) return;
    const dialog = this.root.getElementById("entity-dialog");
    this.entityPicker = { button, field };
    dialog.innerHTML = sourcePicker(filter, clearLabel);
    this.renderSourcePicker();
    button.focus({ preventScroll: true });
    dialog.showModal();
    this.root.getElementById("editor-source-query").focus();
  }

  async refresh() {
    if (!this._hass || this.refreshing || this.busy || document.hidden) return;
    this.refreshing = true;
    const epoch = this.stateEpoch;
    let reloadEditor = false;
    try {
      const data = await this.call("state", this.data.apps_version ? { apps_version: this.data.apps_version } : {});
      if (epoch !== this.stateEpoch) return;
      const former = this.data.apps[this.key];
      this.data = { ...data, apps: data.apps ?? this.data.apps };
      const current = this.data.apps[this.key];
      if (current && this.revision !== current.revision) {
        if (!this.dirty) {
          reloadEditor = true;
          this.applyRecord({ key: this.key, record: current });
          if (!this.selectedRegion) this.selected = this.layoutDraft.regions[0]?.id;
        } else if (former?.operation === "publish" && !current.operation &&
                   JSON.stringify(former.draft) === JSON.stringify(current.draft)) {
          this.revision = current.revision;
        }
      }
      this.hasStatus = true;
    } catch (error) {
      if (epoch !== this.stateEpoch) return;
      this.hasStatus = false;
      this.notice(error.message || tr("Home Assistant ist nicht erreichbar."), true);
    } finally {
      this.refreshing = false;
    }
    this.renderStatus();
    if (this.page === "overview") this.renderOverviewData();
    else if (this.page === "display") this.renderDisplay();
    else if (this.page === "indicators") this.renderIndicators();
    else if (this.page === "warnings") this.renderWarnings();
    else if (this.page === "controls") this.renderControls();
    else if (this.page === "diagnostics") this.renderDiagnostics();
    else if (this.page === "backup") this.renderBackup();
    else {
      if (reloadEditor) this.renderWorkspace();
      else if (this.draft) this.updateButtons();
      this.scheduleChartPreview();
      this.renderSelectedReading();
    }
    this.renderVisibilityReadings();
    updateEntityFields(this.root, this._hass?.states || {});
  }

  async frame() {
    const canvas = this.root.getElementById("clock-frame");
    if (!this._hass || !canvas || this.waitingFrame || document.hidden || !this.hasStatus) return;
    this.waitingFrame = true;
    const epoch = this.stateEpoch;
    try {
      const frame = await this.call("screen");
      if (epoch !== this.stateEpoch) return;
      const currentCanvas = this.root.getElementById("clock-frame");
      if (currentCanvas !== canvas) return;
      if (!drawClock(canvas, frame)) throw new Error(tr("Ungültiges Uhrbild"));
      this.latestFrame = frame;
      this.latestFrameAt = new Date();
      if ("active" in frame) {
        this.data.active = frame.active;
        this.updateActiveName();
      }
      this.observeAppThumbnail(frame);
      this.paintAppThumbnails();
      this.root.getElementById("frame-caption").textContent = frame.transitioning ? tr("App-Wechsel") : tr("Livebild");
    } catch {
      const caption = this.root.getElementById("frame-caption");
      if (caption && epoch === this.stateEpoch) {
        caption.textContent = this.latestFrameAt ? tr("Letztes Bild · {0}", this.latestFrameAt.toLocaleTimeString(uiLocale())) : tr("Kein Livebild");
      }
    } finally {
      this.waitingFrame = false;
    }
  }

  renderStatus() {
    const badge = this.root.getElementById("connection");
    let [label, status] = [tr("Verbindung prüfen"), ""];
    if (this.data.error?.code === "offline") [label, status] = [tr("Uhr offline"), "error"];
    else if (this.data.error) [label, status] = [this.data.error.message, "error"];
    else if (this.data.broker_connected === false) [label, status] = [tr("Home Assistant ohne MQTT"), "error"];
    else if (this.data.mqtt && this.data.mqtt !== "connected") [label, status] = [tr("Uhr ohne MQTT"), "error"];
    else if (this.data.online === true) [label, status] = [tr("MQTT verbunden"), "good"];
    else if (this.data.online === false) [label, status] = [tr("MQTT meldet Uhr offline"), "error"];
    else if (this.data.firmware) [label, status] = [tr("Uhr erreichbar · warte auf MQTT"), ""];
    if (!this.hasStatus && this.data.firmware) [label, status] = [tr("Home Assistant nicht erreichbar"), "error"];
    badge.textContent = label;
    badge.dataset.status = status;
    const frame = this.root.getElementById("frame-caption");
    if (frame && (!this.hasStatus || this.data.error?.code === "offline") && this.latestFrameAt) {
      frame.textContent = tr("Letztes Bild · {0}", this.latestFrameAt.toLocaleTimeString(uiLocale()));
    }
  }

  renderPage() {
    for (const tab of this.root.querySelectorAll(".tabs button")) {
      if (tab.dataset.action === (this.page === "indicators" ? "warnings" : this.page)) tab.setAttribute("aria-current", "page");
      else tab.removeAttribute("aria-current");
    }
    const content = this.root.getElementById("content");
    if (this.page === "overview") {
      content.innerHTML = `<div class="dashboard"><section class="surface dashboard-live" aria-labelledby="dashboard-live-title">
        <div class="live-layout">
          <div class="live-display"><div class="screen clock-bezel"><div class="screen-viewport"><canvas id="clock-frame" width="52" height="16" aria-label="${tr("Bildschirm der Uhr")}"></canvas>
            <div class="grid-overlay live-grid" aria-hidden="true"></div></div>
            </div><div class="clock-telemetry"><span id="frame-caption">${tr("Warte auf Uhrbild")}</span><span>${uiIcon("battery", "▯")} <span class="sr-only">${tr("Akkustand")}</span><strong id="live-battery"></strong></span>
              <span><span class="sr-only">Firmware</span><strong id="live-firmware"></strong></span></div></div>
          <div class="live-info"><div class="live-summary">
            <h2 id="dashboard-live-title">${tr("Auf der Uhr")}</h2><strong id="active-app"></strong><small id="live-mode" class="muted"></small>
              <button class="text-button" id="live-warning-open" data-action="live-warning" hidden>${tr("Benachrichtigung öffnen")}</button></div>
          <div class="overview-controls" role="group" aria-label="${tr("Uhr steuern")}">
            <small id="live-power-state" class="muted"></small>
            ${displayControls}${volumeControls}</div>
          </div>
        </div></section>
        <section class="dashboard-apps" aria-labelledby="dashboard-apps-title"><div class="surface-header"><h2 id="dashboard-apps-title">${tr("Apps verwalten")}</h2>
        <div class="section-buttons">
          <button data-action="rotation-resume" class="with-icon" hidden>${uiIcon("play", "▶")} ${tr("Fortsetzen")}</button>
          <button class="with-icon" data-action="program-timing">${uiIcon("swap-horizontal", "↔")} ${tr("Dauer &amp; Übergang")}</button>
          <button class="with-icon" data-action="layout-library">${uiIcon("folder-open-outline", "▱")} ${tr("Vorlagen")}</button>
          <button data-action="new" class="primary with-icon">${uiIcon("plus", "+")} ${tr("Neue App")}</button>
        </div></div><div class="app-finder"><label class="search-box">${uiIcon("magnify", "⌕")}<span class="sr-only">${tr("Apps und Entwürfe suchen")}</span>
          <input id="app-query" type="search" placeholder="${tr("Apps und Entwürfe suchen")}" value="${escape(this.appQuery)}"></label>
          <span id="app-search-feedback" class="muted" role="status" hidden></span></div>
        ${this.draft && this.dirty && !this.warningLayout ? `<div class="surface resume-editor">
          <div><strong>${escape(this.draft.name || tr("Unbenannte App"))}</strong><small class="muted">${tr("Ungespeicherte Änderungen")}</small></div>
          <button class="with-icon" data-action="editor-resume">${uiIcon("pencil-outline", "✎")} ${tr("Entwurf fortsetzen")}</button>
        </div>` : ""}
        <p id="app-search-empty" class="muted empty-state" hidden>${tr("Keine passenden Apps oder Entwürfe.")}</p>
        <div id="program-undo" class="program-undo" hidden><button class="with-icon" data-action="order-undo">${uiIcon("undo", "↶")} ${tr("Rückgängig")}</button></div>
        <div id="rotation-results">
        <div class="app-section-title"><h3>Rotation <span id="rotation-count"></span></h3><span id="rotation-mode" class="muted"></span></div>
        ${orderControls}
        </div>
        <section id="hidden-apps" class="dashboard-section" hidden><h3>${tr("Ausgeblendete Apps")} <span id="hidden-count"></span></h3>
          <ul id="rotation-hidden" class="app-grid" aria-label="${tr("Ausgeblendete Apps")}"></ul></section>
        <section id="dashboard-drafts" class="dashboard-section" hidden><h3>${tr("Entwürfe")}</h3>
          <ul id="dashboard-draft-list" class="app-grid" aria-label="${tr("App-Entwürfe")}"></ul></section></section></div>`;
      if (this.latestFrame) drawClock(this.root.getElementById("clock-frame"), this.latestFrame);
      this.renderOverviewData();
      this.frame();
    } else if (this.page === "display") {
      content.innerHTML = displayPage;
      this.renderDisplay();
    } else if (this.page === "indicators") {
      content.innerHTML = notificationTabs(this.page) + indicatorsPage();
      this.renderIndicators();
    } else if (this.page === "warnings") {
      content.innerHTML = notificationTabs(this.page) + warningPage;
      this.renderWarnings(true);
    } else if (this.page === "controls") {
      content.innerHTML = controlsPage;
      this.renderControls(true);
    } else if (this.page === "diagnostics") {
      content.innerHTML = diagnosticsPage;
      this.renderDiagnostics();
    } else if (this.page === "backup") {
      content.innerHTML = backupPage;
      this.renderBackup(true);
    } else {
      content.innerHTML = `<div class="editor">
        <div class="section-buttons editor-nav"><button class="with-icon" data-action="${this.warningLayout ? "warning-layout-back" : "overview"}">
          ${uiIcon("arrow-left", "←")} ${this.warningLayout ? tr("Zur Benachrichtigung") : tr("Übersicht &amp; Apps")}</button>
          <button class="with-icon" data-action="layout-library">${uiIcon("folder-open-outline", "▱")} ${tr("Vorlagen")}</button>
          ${this.draft ? `<div class="compact-editor-jumps" role="group" aria-label="${tr("Zum Editorbereich springen")}">
            <button class="with-icon" data-action="editor-jump-preview">${uiIcon("eye-outline", "◉")} ${tr("Zum Display")}</button>
            <button class="with-icon" data-action="editor-jump-properties">${uiIcon("tune-variant", "≡")} ${tr("Eigenschaften")}</button>
          </div>` : ""}</div>
        <section class="surface studio-tools" id="workspace"></section>
        <div class="studio-center">
          <section class="surface preview-area" id="preview-area" aria-labelledby="editor-app-title" hidden></section>
          <section class="surface studio-app-settings" id="editor-settings-area" hidden></section>
        </div>
        <aside class="surface inspector" id="inspector"></aside>
      </div>`;
      this.renderWorkspace();
    }
    this.renderStatus();
  }

  renderDiagnostics() {
    const history = this.root.getElementById("diagnostics-history");
    if (!history) return;
    const diagnostics = this.data.diagnostics || {};
    this.root.getElementById("diagnostic-links").innerHTML = diagnosticLinks(diagnostics, escape);
    const deviceLink = this.root.getElementById("diagnostic-device-url");
    deviceLink.hidden = !/^http:\/\//.test(this.data.device_url || "");
    if (!deviceLink.hidden) deviceLink.href = this.data.device_url;
    this.root.getElementById("diagnostic-sync").innerHTML = diagnosticSummary(diagnostics, escape);
    const signature = JSON.stringify(diagnostics.history || []);
    if (history.dataset.signature !== signature) {
      history.dataset.signature = signature;
      history.innerHTML = diagnosticHistory(diagnostics.history || [], escape);
    }
    this.root.querySelector('[data-action="diagnostics-sync"]').disabled = this.busy || !this.hasStatus;
  }

  renderBackup(rebuild = false) {
    const pane = this.root.getElementById("backup-preview");
    if (!pane) return;
    const status = this.data.backup || {};
    const staged = this.restoreFile;
    this.root.getElementById("backup-pending").hidden = !status.pending;
    this.root.getElementById("backup-previous").hidden = status.pending || !status.previous;
    pane.hidden = status.pending || !staged;
    if (rebuild) {
      pane.innerHTML = staged
        ? backupPreview(staged.inspection, staged.name, this._hass?.states || {}, this.restoreChoices, escape) : "";
    }
    const locked = this.busy || !this.hasStatus;
    this.root.getElementById("backup-file").disabled = locked || Boolean(status.pending);
    for (const button of this.root.querySelectorAll('[data-action^="backup-"]')) {
      const action = button.dataset.action;
      button.disabled = locked || (action === "backup-restore" && Boolean(status.pending)) ||
        (action === "backup-restore" && staged?.inspection.references.some((item) => item.required && !this.restoreChoices[item.key]));
    }
    for (const field of pane.querySelectorAll("[data-backup-reference]")) field.disabled = locked;
  }

  async openBackupFile(file) {
    if (this.busy) return;
    this.restoreFile = null;
    this.restoreChoices = {};
    if (file.size > 32 * 1024 * 1024) {
      this.renderBackup(true);
      this.notice(tr("Die Sicherung ist grösser als 32 MiB."), true);
      return;
    }
    this.busy = true;
    this.renderBackup(true);
    try {
      const text = (await file.text()).replace(/^\uFEFF/, "");
      let inspection;
      let source;
      if (text.length <= 262144) {
        const shared = JSON.parse(text);
        inspection = await this.call("backup_preview", { shared });
        source = { shared };
      } else {
        let progress = {};
        for (let start = 0; start < text.length;) {
          let end = Math.min(start + 262144, text.length);
          const last = text.charCodeAt(end - 1);
          if (end < text.length && last >= 0xD800 && last <= 0xDBFF) end--;
          progress = await this.call("backup_upload", { ...source, backup_part: text.slice(start, end),
            backup_final: end === text.length });
          source = { backup_token: progress.token };
          start = end;
        }
        inspection = progress.inspection;
      }
      this.restoreFile = { source, inspection, name: file.name };
      this.restoreChoices = Object.fromEntries(inspection.references.map((item) => [item.key, item.suggestion || ""]));
      this.notice("");
    } catch (error) {
      this.notice(error instanceof SyntaxError ? tr("Die Datei enthält kein gültiges JSON.") : error.message || tr("Die Sicherung konnte nicht gelesen werden."), true);
    } finally {
      this.busy = false;
      this.root.getElementById("backup-file").value = "";
      this.renderBackup(true);
    }
  }

  async performBackup(action) {
    if (action === "backup-clear") {
      this.restoreFile = null;
      this.restoreChoices = {};
      this.renderBackup(true);
      return;
    }
    const restoring = action === "backup-restore" || action === "backup-rollback";
    const configurationOnly = action === "backup-restore" && this.restoreFile?.inspection.scope === "configuration";
    const packageFile = action === "backup-restore" && this.restoreFile?.inspection.scope === "package";
    if (restoring && !packageFile && !await this.confirmChange(
      action === "backup-rollback" ? tr("Vorherigen Stand wiederherstellen?") : tr("Sicherung wiederherstellen?"),
      configurationOnly ? tr("Die Home-Assistant-Konfiguration wird ersetzt und veröffentlichte Apps werden auf die Uhr übertragen. Danach greifen die wiederhergestellten Regeln. Ungespeicherte Änderungen gehen verloren.") :
        tr("Die gespeicherte Konfiguration wird ersetzt. Gesicherte Uhr-Einstellungen werden auf die Uhr übertragen. Ungespeicherte Änderungen gehen verloren."),
      tr("Wiederherstellen"),
    )) return;
    this.stateEpoch++;
    this.busy = true;
    this.renderBackup();
    try {
      if (action === "backup-download") {
        const include_entities = this.root.querySelector('[name="backup-privacy"]:checked').value === "original";
        const backup_include_native = this.root.getElementById("backup-include-native").checked;
        const data = await this.call("backup_export", { include_entities, backup_include_native });
        const created = new Date(data.created).toISOString().slice(0, 10);
        this.downloadJson(data, tr("TC002-Sicherung-{0}.json", created));
        this.notice(backup_include_native && data.config.native === null
          ? tr("Home-Assistant-Konfiguration gesichert. Aktuelle Uhr-Einstellungen waren nicht verfügbar.")
          : tr("Sicherung wurde zum Download bereitgestellt."));
      } else {
        const args = action === "backup-restore"
          ? { ...this.restoreFile.source, restore_choices: this.restoreChoices } : {};
        this.data = await this.call(action.replace("-", "_"), args);
        this.restoreFile = null;
        this.restoreChoices = {};
        if (packageFile) {
          this.notice(tr("App-Paket als Entwurf importiert."));
          this.renderBackup(true);
          return;
        }
        this.indicatorDrafts.clear();
        this.indicatorRuleDrafts.clear();
        this.draft = this.key = this.warningDraft = this.warningLayout = this.planDraft = this.controlsDraft =
          this.orderDraft = this.timingDraft = null;
        this.resetEditorHistory();
        this.orderRejected = this.dirty = this.warningDirty = false;
        this.durationEdits.clear();
        this.manualBrightness = null;
        this.notice(tr("Sicherung wiederhergestellt."));
      }
    } catch (error) {
      this.notice(error.message || tr("Die Sicherung konnte nicht verarbeitet werden."), true);
    } finally {
      this.busy = false;
      this.renderBackup(true);
      this.refresh();
    }
  }

  async syncDiagnostics() {
    this.stateEpoch++;
    this.busy = true;
    this.renderDiagnostics();
    try {
      this.data = await this.call("sync_now");
      this.notice(this.data.error?.message || tr("Uhr und Home Assistant abgeglichen."), Boolean(this.data.error));
    } catch (error) {
      this.notice(error.message || tr("Der Abgleich ist fehlgeschlagen."), true);
    } finally {
      this.busy = false;
      this.renderStatus();
      this.renderDiagnostics();
    }
  }

  renderControls(reset = false) {
    const form = this.root.getElementById("input-bindings");
    if (!form) return;
    const settings = this.data.controls || {};
    this.renderProfiles();
    const profile = this.root.getElementById("controls-active-profile");
    if (profile) profile.textContent = this.data.profiles?.active_inputs ?
      tr("Aktives Tastenprofil · {0}", this.data.profiles.active_inputs) : tr("Individuelle Tastenbelegung");
    const kitchen = this.root.getElementById("kitchen-controls");
    const timer = this.data.kitchen_timer || { seconds: 300 };
    const timerSignature = JSON.stringify([timer, this.busy]);
    if (kitchen.dataset.signature !== timerSignature) {
      kitchen.dataset.signature = timerSignature;
      kitchen.innerHTML = `<p>${timer.until ? `<strong id="kitchen-countdown" aria-label="${tr("Restzeit")}" role="timer"></strong>
        <span class="muted">${tr("Endet um {0}", new Date(timer.until * 1000).toLocaleTimeString(uiLocale()))}</span>` :
        tr("{0} min", Math.round(timer.seconds / 60))}</p><div class="section-buttons">
        <button data-action="kitchen-action" data-key="timer_shorter" ${timer.until ? "disabled" : ""}>−1 min</button>
        <button data-action="kitchen-action" data-key="timer_longer" ${timer.until ? "disabled" : ""}>+1 min</button>
        <button data-action="kitchen-action" data-key="timer_start_stop">${tr(timer.until ? "Stoppen" : "Starten")}</button></div>`;
    }
    this.paintKitchenTimer();
    const present = new Map(this.data.inventory.filter((row) => row.editable && row.present !== false).map((row) => [row.name, row]));
    const apps = this.planApps().filter(([key]) => present.has(key))
      .map(([key, title]) => [key, present.get(key).inLoop ? title : tr("{0} · aktuell ausgeblendet", title)]);
    const signature = JSON.stringify([settings.revision, apps, this.selectedInput]);
    if (reset || (!this.controlsDraft && form.dataset.signature !== signature)) {
      form.dataset.signature = signature;
      const bindings = this.controlsDraft || settings.bindings || {};
      form.innerHTML = bindingFields(bindings, apps, this._hass?.states || {}, escape, this.selectedInput);
      this.root.getElementById("input-device").innerHTML = deviceKeys(this.selectedInput, bindings);
    }
    this.root.querySelector(".rotary-presets").hidden = this.selectedInput !== "knob";
    const shownBindings = this.controlsDraft || settings.bindings || {};
    for (const button of this.root.querySelectorAll('[data-action="inputs-profile"]')) {
      const matches = Object.entries(rotaryProfile(button.dataset.key)).every(([gesture, binding]) =>
        shownBindings[gesture]?.action === binding.action && !shownBindings[gesture]?.target);
      button.setAttribute("aria-pressed", String(matches));
    }
    const saveBar = this.root.getElementById("inputs-save-bar");
    saveBar.hidden = !this.controlsDraft;
    const locked = this.busy || !this.hasStatus;
    for (const control of this.root.querySelectorAll("[data-input-action], [data-input-target], #inputs-save-bar button, [data-action='inputs-profile']")) {
      control.disabled = locked;
    }
    const rotary = this.root.getElementById("rotary-mode-status");
    const rotaryMode = assignedRotaryMode(settings.bindings, settings.rotary_mode);
    this.root.getElementById("inputs-current-rotary").textContent = this.hasStatus ?
      rotaryMode || (settings.blocked === false ? tr("Firmware") : tr("Unbelegt")) : "—";
    rotary.hidden = !this.hasStatus || settings.bindings?.knob?.action !== "cycle_knob";
    rotary.textContent = tr("Nach 5 s zurück zu Apps");
    const recent = this.root.getElementById("input-recent");
    const events = JSON.stringify(settings.recent || []);
    if (recent.dataset.events !== events) {
      recent.dataset.events = events;
      recent.innerHTML = recentInputs(settings.recent || [], escape);
    }
    const latest = settings.recent?.[0];
    this.root.getElementById("inputs-current-last").textContent = latest ? gestureNames[latest.gesture] || latest.gesture : "—";
    this.root.getElementById("inputs-current-result").textContent = latest ? inputResult(latest.status) : tr("Noch keine Eingabe");
    const mode = this.root.querySelector('[data-action="inputs-navigation"]');
    const status = this.root.getElementById("input-navigation-status");
    mode.hidden = typeof settings.blocked !== "boolean";
    mode.disabled = locked || !this.clockReady();
    mode.textContent = settings.blocked ? tr("Zur Firmware-Bedienung") : tr("Eigene Steuerung aktivieren");
    this.root.getElementById("inputs-current-navigation").textContent = this.hasStatus && !mode.hidden ?
      (settings.blocked ? tr("Eigene Steuerung") : tr("Firmware")) : tr("Unbekannt");
    status.textContent = mode.hidden ? tr("Die Uhr meldet derzeit keinen Sperrstatus.") :
      settings.blocked ? tr("Firmware-Navigation gesperrt") :
        Object.values(settings.bindings || {}).some(({ action }) => action && action !== "none") ?
          tr("Eigene Belegungen laufen zusätzlich") : tr("Standardbedienung aktiv.");
  }

  editInput(input) {
    if (!this.controlsDraft) {
      this.controlsDraft = copy(this.data.controls?.bindings || {});
      this.controlsRevision = this.data.controls?.revision ?? 0;
    }
    const key = input.dataset.inputAction || input.dataset.inputTarget;
    const step = input.dataset.inputStep;
    if (input.dataset.inputAction) {
      const binding = { action: input.value, target: "" };
      if (step !== undefined) this.controlsDraft[key].actions[Number(step)] = binding;
      else if (input.value === "none") delete this.controlsDraft[key];
      else this.controlsDraft[key] = input.value === "sequence" ?
        { ...binding, actions: [{ action: "none", target: "" }, { action: "none", target: "" }] } : binding;
      this.renderControls(true);
      const selector = step === undefined ? `[data-input-action="${key}"]:not([data-input-step])` :
        `[data-input-action="${key}"][data-input-step="${step}"]`;
      this.root.querySelector(selector)?.focus();
    } else {
      const binding = step === undefined ? this.controlsDraft[key] : this.controlsDraft[key].actions[Number(step)];
      binding.target = input.value;
      this.renderControls();
    }
  }

  renderProfiles() {
    const section = this.root.getElementById("input-profiles");
    if (!section) return;
    const names = this.data.profiles?.inputs || [];
    const active = this.data.profiles?.active_inputs;
    const signature = JSON.stringify([names, active]);
    if (section.dataset.signature !== signature) {
      section.dataset.signature = signature;
      section.innerHTML = profileFields(names, active, escape);
    }
    for (const button of section.querySelectorAll("button")) button.disabled = this.busy || !this.hasStatus || Boolean(this.controlsDraft);
  }

  async performProfileOrTimer(action, button) {
    if (this.busy || !this.hasStatus) return;
    let command = action;
    let fields = {};
    if (action.startsWith("profile-")) {
      const section = this.root.getElementById("input-profiles");
      const operation = action.slice(8);
      const key = section.querySelector(operation === "save" ? "[data-profile-name]" : "[data-profile-select]")?.value.trim();
      if (!key) {
        section.querySelector("[data-profile-name]")?.focus();
        return;
      }
      if (operation === "delete" && !await this.confirmChange(tr("Profil entfernen?"), key, tr("Entfernen"))) return;
      command = "profile";
      fields = { key, profile_action: operation };
    } else {
      command = "kitchen_timer";
      fields = { key: button.dataset.key };
    }
    this.busy = true;
    this.stateEpoch++;
    try {
      this.data = await this.call(command, fields);
      this.notice(tr("Gespeichert"));
    } catch (error) {
      this.notice(error.message, true);
    } finally {
      this.busy = false;
      if (this.page === "controls") this.renderControls(true);
      else this.renderOverviewData();
      this.refresh();
    }
  }

  async performControls(action) {
    if (action === "inputs-cancel") {
      this.controlsDraft = null;
      this.renderControls(true);
      return;
    }
    const navigation = action === "inputs-navigation";
    const expected = this.data.controls?.blocked;
    if (navigation && expected === false && !await this.confirmChange(
      tr("Standardbedienung sperren?"),
      tr("Die Pfeiltasten wechseln keine Apps mehr und der Drehknopf steuert die Uhr lokal nicht mehr. Die Sperre lässt sich hier wieder ausschalten."),
      tr("Sperren"),
    )) return;
    const data = navigation ? { enabled: !expected, expected_blocked: expected } :
      { bindings: this.controlsDraft, revision: this.controlsRevision };
    this.stateEpoch++;
    this.busy = true;
    this.renderControls();
    try {
      this.data = await this.call(navigation ? "inputs_navigation" : "inputs_save", data);
      if (!navigation) this.controlsDraft = null;
      this.notice(navigation ? tr("Standardbedienung auf der Uhr angepasst.") : tr("Belegung gespeichert."));
    } catch (error) {
      this.notice(error.message || tr("Die Eingaben konnten nicht angepasst werden."), true);
    } finally {
      this.busy = false;
      this.renderControls(true);
      this.refresh();
    }
  }

  renderOverviewData() {
    const batteryLabel = this.root.getElementById("live-battery");
    if (!batteryLabel) return;
    const device = this.data.preview_device;
    if (device !== this.thumbnailDevice) {
      this.thumbnailDevice = device;
      this.thumbnails = device ? rememberedThumbnails(device) : new Map();
      this.thumbnailSample = this.observedThumbnail = null;
    }
    const battery = this.data.battery == null ? "—" : `${this.data.battery} %`;
    const power = this.data.charging == null ? "" : this.data.charging ? " · USB" : tr(" · Akku");
    batteryLabel.textContent = battery + power;
    this.root.getElementById("live-firmware").textContent = this.data.firmware || "—";
    this.renderRotationData();
    this.renderDisplayControls();
    this.renderVolume();
    this.scheduleChartPreview();
  }

  renderVolume() {
    const field = this.root.querySelector("[data-dashboard-volume]");
    if (!field) return;
    const volume = this.data.display?.volume;
    field.value = this.volumeDraft ?? volume ?? 50;
    field.disabled = this.busy || !this.clockReady() || volume == null;
    this.root.getElementById("dashboard-volume-label").textContent = volume == null ? "—" : `${field.value} %`;
    const save = this.root.querySelector('[data-action="display-volume"]');
    save.hidden = this.volumeDraft == null || this.volumeDraft === volume;
    save.disabled = field.disabled;
  }

  observeAppThumbnail(frame) {
    const active = frame.active;
    const device = this.thumbnailDevice;
    const valid = device && frame.app_preview === true && !this.data.apps[active]?.published &&
      this.data.inventory.some((app) => app.name === active && app.present && app.editable) &&
      frame.width === 52 && frame.height === 16 && frame.pixels?.length === 832 && frame.pixels.some(Boolean);
    const last = this.thumbnailSample;
    this.thumbnailSample = valid ? active : null;
    if (!valid || last !== active) this.observedThumbnail = null;
    if (!valid || last !== active) return;
    if (this.observedThumbnail === active && this.thumbnails.has(active)) return;
    this.observedThumbnail = active;
    rememberThumbnail(device, this.thumbnails, active, frame.pixels);
  }

  paintAppThumbnails() {
    for (const thumb of this.root.querySelectorAll("[data-thumb]")) {
      const key = thumb.dataset.thumb;
      const record = this.data.apps[key];
      const layout = record?.published || record?.draft;
      const pixels = this.thumbnails.get(key);
      const canvas = thumb.querySelector("canvas");
      canvas.hidden = !layout && !pixels;
      thumb.firstElementChild.hidden = !canvas.hidden;
      if (layout) drawDraft(canvas, this.styledLayout(layout), this._hass?.states || {}, 0, this.data.scroll, new Map(), this.chartPreview, this.data.display_colors);
      else if (pixels) drawClock(canvas, { width: 52, height: 16, pixels });
    }
  }

  updateActiveName() {
    const label = this.root.getElementById("active-app");
    if (!label) return;
    const { active, display } = this.data;
    label.textContent = this.appName(active) || "—";
    for (const badge of this.root.querySelectorAll("[data-current-app]")) {
      badge.hidden = badge.dataset.currentApp !== active || display?.power === false;
    }
    const mode = this.root.getElementById("live-mode");
    const openWarning = this.root.getElementById("live-warning-open");
    const warning = this.data.warnings?.[active];
    const rotation = this.data.rotation?.running;
    const power = display?.power;
    mode.textContent = warning ? tr("Benachrichtigung") : power === false ? "" :
      rotation === false ? tr("Rotation pausiert") : rotation ? tr("Rotation läuft") : tr("Verbindung wird geprüft");
    openWarning.hidden = !warning;
    openWarning.dataset.key = warning ? active : "";
    const source = powerSources[display?.source];
    this.root.getElementById("live-power-state").textContent = typeof power === "boolean"
      ? [power ? tr("Display an") : tr("Display aus"), source].filter(Boolean).join(" · ") : tr("Display-Status unbekannt");
    const rows = this.rotationRows().filter((row) => row.inLoop);
    const activeIndex = rows.findIndex((row) => row.name === active);
    if (!warning && power && rotation && activeIndex >= 0 && rows.length > 1 &&
        rows.findLastIndex((row) => row.name === active) === activeIndex) {
      mode.textContent = tr("Danach laut Rotation · {0}", this.appName(rows[(activeIndex + 1) % rows.length].name));
    }
  }

  appName(key) {
    if (key && key === this.data.timer_view_app) return tr("Küchentimer");
    if (!key) return "";
    return this.data.apps[key]?.published?.name || this.data.warnings?.[key]?.layout.name ||
      this.data.inventory.find((app) => app.name === key)?.title || key;
  }

  renderWarnings(reset = false) {
    const list = this.root.getElementById("warning-list");
    if (!list) return;
    const warnings = Object.values(this.data.warnings || {});
    const states = this.data.warning_states || {};
    const deliveries = this.data.warning_delivery || {};
    const selected = this.warningDraft?.id;
    const existing = this.data.warnings?.[selected];
    const isActive = (warning) => warning.enabled && states[warning.id]?.started != null && !states[warning.id].ended;
    const isShowing = (warning) => deliveries[warning.id]?.display === "showing";
    const active = warnings.filter(isActive).sort((left, right) => Number(isShowing(right)) - Number(isShowing(left)));
    const now = this.root.getElementById("notification-now");
    const liveSignature = JSON.stringify([this.hasStatus, active.map(({ id, layout }) => [id, layout.name, deliveries[id]])]);
    if (now.dataset.signature !== liveSignature) {
      now.dataset.signature = liveSignature;
      now.innerHTML = this.hasStatus && active.length ? active.map(({ id, layout }) => {
        const delivery = deliveries[id] || {};
        const key = escape(id);
        return `<article class="alert-live">
          <span class="activity-icon">${uiIcon("bell-ring-outline", "◉")}</span>
          <div><strong>${escape(layout.name)}</strong><div class="alert-channels">
            <small>${uiIcon("monitor", "▣")} ${deliveryLabels[delivery.display] || tr("Unbekannt")}</small>
            <small>${uiIcon("volume-high", "♪")} ${deliveryLabels[delivery.sound] || tr("Unbekannt")}</small>
          </div></div>
          <span class="live-pill" data-state="${delivery.display === "showing" ? "effective" : "pending"}">${delivery.display === "showing" ? tr("Auf der Uhr") : tr("Ausgelöst")}</span>
          <div class="section-buttons">
            ${iconButton("warning-open", "pencil-outline", tr("Benachrichtigung bearbeiten"), "✎", `data-key="${key}"`)}
            <button data-action="warning-ack" data-key="${key}">${tr("Quittieren")}</button>
          </div></article>`;
      }).join("") : `<div class="alert-live alert-quiet"><span class="activity-icon">${uiIcon("bell-outline", "○")}</span>
        <div><strong>${this.hasStatus ? tr("Keine aktive Benachrichtigung") : tr("Status derzeit nicht verfügbar")}</strong></div></div>`;
    }
    const signature = JSON.stringify([this.data.warning_revision, states, deliveries, selected]);
    if (signature !== list.dataset.signature) {
      list.dataset.signature = signature;
      list.innerHTML = [...active, ...warnings.filter((warning) => !isActive(warning))].map((warning) => {
        const status = states[warning.id];
        const caption = isShowing(warning) ? tr("Auf der Uhr") : this.notificationStatus(warning, status);
        const key = escape(warning.id);
        return `<button class="notification-choice" data-action="warning-open" data-key="${key}"
          ${warning.id === selected ? 'aria-current="true"' : ""}><strong>${escape(warning.layout.name)}</strong>
          <small class="${isActive(warning) ? "status-active" : "muted"}">${caption}</small></button>`;
      }).join("") || `<p class="empty-state">${tr("Noch keine Benachrichtigungen.")}</p>`;
    }
    const editor = this.root.getElementById("warning-editor");
    editor.hidden = !this.warningDraft;
    this.root.getElementById("warning-empty").hidden = Boolean(this.warningDraft);
    if (reset && this.warningDraft) {
      this.root.getElementById("warning-form").innerHTML = warningFields(this.warningDraft, escape, this._hass?.states);
    }
    if (this.warningDraft) {
      const summary = editor.querySelector("[data-warning-summary]");
      if (summary) {
        const { entity, operator, threshold, conditions, match, hold_seconds: duration } = this.warningDraft;
        const names = { above: ">", below: "<", equals: "=" };
        const readings = [{ entity, operator, threshold }, ...(conditions || [])].filter((row) => row.entity && row.threshold !== "");
        const clauses = readings.map((row) => {
          const id = row.entity.trim();
          const state = this._hass?.states?.[id];
          const value = row.operator === "equals" ? stateLabel(id, state, row.threshold) :
            [row.threshold, state?.attributes?.unit_of_measurement].filter(Boolean).join(" ");
          return `${entityName(id, state)} ${names[row.operator]} ${value}`;
        });
        const text = clauses.length ? clauses.join(match === "any" ? tr(" oder ") : tr(" und ")) +
          (duration > 0 ? tr(" · Mindestens {0} s", duration) : "") : tr("Wähle eine Entität und einen Vergleichswert.");
        if (summary.textContent !== text) summary.textContent = text;
      }
      this.root.getElementById("notification-title").textContent = this.warningDraft.name || tr("Neue Benachrichtigung");
      this.root.getElementById("notification-status").textContent =
        this.warningDirty ? tr("Ungespeicherte Änderungen") : existing ? this.notificationStatus(existing, states[selected]) : tr("Entwurf");
      const delivery = this.data.warning_delivery?.[selected];
      for (const channel of ["display", "sound"]) {
        const badge = editor.querySelector(`[data-delivery-${channel}]`);
        badge.hidden = !delivery || !existing || this.warningDirty || !this.hasStatus;
        badge.textContent = badge.hidden ? "" : deliveryLabels[delivery[channel]] || tr("Unbekannt");
      }
      const automationId = this.root.getElementById("notification-id");
      automationId.dataset.key = selected;
      automationId.hidden = !existing;
      const remove = editor.querySelector('[data-action="warning-delete"]');
      remove.dataset.key = selected;
      remove.hidden = !existing;
      this.renderSounds();
    }
    const isSpeech = this.warningDraft?.sound === speechSound;
    const speechBytes = isSpeech ? new TextEncoder().encode(this.warningDraft.speech?.trim() || "").length : 0;
    const invalidSpeech = isSpeech && (!speechBytes || speechBytes > 512);
    const speechError = this.root.getElementById("speech-validation");
    if (speechError) speechError.hidden = speechBytes <= 512;
    for (const control of this.root.querySelectorAll('button[data-action^="warning-"], [data-warning], [data-warning-part], [data-channel-mode], [data-window-field], [data-window-day]')) {
      const action = control.dataset.action;
      control.disabled = this.busy || (!this.hasStatus && action !== "warning-close") ||
        (["warning-test", "warning-sound-test"].includes(action) && !this.clockReady()) ||
        (action === "warning-sound-test" && invalidSpeech) ||
        (action === "warning-sound-refresh" && this.soundsLoading) ||
        (action === "warning-save" && (!this.warningDirty || invalidSpeech ||
          (this.warningDraft?.display_timing.mode === "off" && !this.warningDraft.sound)));
    }
    updateEntityFields(editor, this._hass?.states || {});
    if (this.root.getElementById("warning-preview")) this.scheduleChartPreview();
    this.paint();
  }

  notificationStatus(warning, status) {
    if (!warning.enabled) return tr("Deaktiviert");
    if (status?.ended) return tr("Wartet auf erneute Auslösung");
    if (status?.started != null) return tr("Ausgelöst");
    if (status?.cooldown_until != null) return tr("Sperrzeit aktiv");
    return status?.matching_since != null ? tr("Mindestdauer läuft") : tr("Bereit");
  }

  renderSounds() {
    const select = this.root.querySelector('[data-warning="sound"]');
    if (!select) return;
    const selected = this.warningDraft.sound;
    const options = this.sounds || [];
    const signature = JSON.stringify([options, selected]);
    if (select.dataset.signature !== signature) {
      select.dataset.signature = signature;
      const missing = selected && !options.some(({ name }) => name === selected);
      select.innerHTML = `<option value="">${tr("Stumm")}</option>` +
        (missing ? `<option value="${escape(selected)}">${selected === speechSound ? tr("Sprachausgabe (TTS)") : escape(selected)}${tr(" (gespeichert)")}</option>` : "") +
        options.map(({ name, label, type }) => `<option value="${escape(name)}">${escape(label)}${type === tr("Signalton") || name === speechSound ? "" : ` · ${escape(type)}`}</option>`).join("");
      select.value = selected;
    }
    const hint = this.root.getElementById("notification-sound-status");
    hint.textContent = this.soundsLoading ? tr("Lade Töne von der Uhr …") : this.soundsError ||
      (this.sounds && !options.length ? tr("Auf der Uhr sind keine abspielbaren Töne gespeichert.") :
      this.sounds && selected && !options.some(({ name }) => name === selected) ?
        selected === speechSound ? tr("Die Uhr meldet keine installierte Stimme.") : tr("Der gespeicherte Ton fehlt auf der Uhr.") : "");
  }

  async loadSounds() {
    if (this.soundsLoading) return;
    this.soundsLoading = true;
    this.soundsError = "";
    this.renderWarnings();
    try {
      this.sounds = await this.call("warning_sounds");
    } catch (error) {
      this.soundsError = error.message || tr("Die Tonliste konnte nicht geladen werden.");
    } finally {
      this.soundsLoading = false;
      this.renderWarnings();
    }
  }

  async performWarning(action, key) {
    if (action === "warning-sound-refresh") {
      await this.loadSounds();
      return;
    }
    if (action === "warning-new" || action === "warning-open") {
      if (action === "warning-open" && key === this.warningDraft?.id) return;
      if (this.warningDirty && !await this.discardChanges(tr("der Benachrichtigung"))) return;
      const existing = this.data.warnings?.[key];
      if (action === "warning-open" && !existing) return;
      this.warningDraft = existing ? warningFromRecord(existing) : {
        id: `tcw-${Array.from(crypto.getRandomValues(new Uint32Array(2)), (part) => part.toString(16)).join("-")}`,
        name: "", entity: "", operator: "above", threshold: "", end: "condition", seconds: 15,
        enabled: true, wake: false, layout: null, layout_follows_trigger: true,
        sound: "", speech: "", display_timing: emptyChannel(), sound_timing: emptyChannel(),
      };
      this.warningRevision = this.data.warning_revision ?? 0;
      this.warningScroll.clear();
      this.warningDirty = false;
      this.renderWarnings(true);
      if (!this.sounds) this.loadSounds();
      if (!existing) this.root.querySelector('[data-warning="name"]').focus();
      return;
    }
    if (action === "warning-close") {
      if (this.warningDirty && !await this.discardChanges(tr("der Benachrichtigung"))) return;
      this.warningDraft = null;
      this.warningDirty = false;
      this.renderWarnings();
      return;
    }
    if (action === "warning-delete" && !await this.confirmChange(
      tr("Benachrichtigung entfernen?"),
      tr("«{0}» wird gelöscht. Die Uhr zeigt sie anschliessend nicht mehr an.", this.data.warnings[key].layout.name),
      tr("Entfernen"),
    )) return;
    let fields = { key, revision: this.data.warning_revision ?? 0 };
    if (action === "warning-test" || action === "warning-save") {
      if (!this.warningDraft) return;
      if (action === "warning-save") {
        const missing = ["name", "entity", "threshold"].find((field) => !this.warningDraft[field]?.trim());
        if (missing) {
          this.renderWarnings();
          this.root.querySelector(`[data-warning="${missing}"]`).focus();
          this.notice(tr("Ergänze Name, Entität und Vergleichswert für den Auslöser."), true);
          return;
        }
      }
      fields = { warning: { ...this.warningDraft, entity: this.warningDraft.entity.trim(),
        layout: notificationDocument(this.warningDraft) }, revision: this.warningRevision };
    }
    if (action === "warning-sound-test") fields = { sound: this.warningDraft.sound,
      ...(this.warningDraft.sound === speechSound ? { speech: this.warningDraft.speech } : {}) };
    this.stateEpoch++;
    this.busy = true;
    this.renderWarnings();
    try {
      const result = await this.call(action.replaceAll("-", "_"), fields);
      if (action === "warning-test") {
        this.notice(tr("Vorschau für fünf Sekunden an die Uhr gesendet."));
      } else if (action === "warning-sound-test") {
        this.notice(tr("Ton auf der Uhr gestartet."));
      } else {
        this.data = result;
        if (action === "warning-save") {
          this.warningDraft = warningFromRecord(result.warnings[this.warningDraft.id]);
          this.warningRevision = result.warning_revision;
          this.warningDirty = false;
          this.renderWarnings(true);
        } else if (key === this.warningDraft?.id && action === "warning-delete") {
          this.warningDraft = null;
          this.warningDirty = false;
        }
        this.notice(action === "warning-ack" ? tr("Benachrichtigung quittiert.") :
          action === "warning-delete" ? tr("Benachrichtigung entfernt.") : tr("Benachrichtigung gespeichert."));
      }
    } catch (error) {
      this.notice(error.message || tr("Die Benachrichtigung konnte nicht übernommen werden."), true);
    } finally {
      this.busy = false;
      this.renderWarnings();
      this.refresh();
    }
  }

  renderDisplayControls() {
    const controls = this.root.getElementById("display-controls");
    const display = this.data.display || {};
    const ready = this.clockReady() && !this.busy;
    if (controls) {
    const power = controls.querySelector('[data-action="display-power"]');
    const label = display.power === true ? tr("Display ausschalten") : display.power === false ? tr("Display einschalten") : "Display";
    power.setAttribute("aria-label", label);
    power.setAttribute("aria-pressed", String(display.power === true));
    power.title = label;
    power.querySelector("ha-icon").setAttribute("icon", display.power === false ? "mdi:monitor-off" : "mdi:monitor");
    power.disabled = !ready || display.power == null;
    const slider = controls.querySelector('[data-manual-brightness]');
    const brightness = this.manualBrightness ?? display.brightness;
    slider.disabled = !ready || display.brightness == null;
    if (brightness != null) slider.value = String(brightness);
    controls.querySelector('#manual-brightness-label').textContent = brightness == null ? '—' : `${brightness} %`;
    const save = controls.querySelector('[data-action="display-brightness"]');
    save.hidden = this.manualBrightness == null;
    save.disabled = slider.disabled || save.hidden;
    }
    const mode = this.root.getElementById("brightness-mode");
    if (mode) {
      mode.textContent = display.mode === "sensor"
        ? (display.sensor_available ? tr("Helligkeit folgt dem Sensor") : tr("Warte auf einen Lux-Wert")) : tr("Feste Helligkeit");
      const useSensor = this.root.querySelector('[data-action="display-sensor"]');
      useSensor.hidden = !this.data.plan?.sensor.entity || display.mode === "sensor";
      useSensor.disabled = !ready || (this.planDraft != null &&
        JSON.stringify(this.planDraft.sensor) !== JSON.stringify(this.data.plan?.sensor));
    }
  }

  planApps() {
    return [...new Map(this.data.inventory.filter((row) => row.editable).map((row) => [row.name, this.appName(row.name)]))];
  }

  renderIndicators(rebuild = null) {
    const cards = this.root.getElementById("indicator-cards");
    if (!cards) return;
    const rows = this.data.indicators || [];
    const available = this.hasStatus && rows.length === 3;
    const ready = available && this.clockReady();
    cards.hidden = !this.hasStatus;
    this.root.getElementById("indicator-unavailable").hidden = ready;
    for (const card of cards.children) {
      const id = Number(card.dataset.indicatorId);
      const current = rows[id - 1] || { on: false, color: "#000000", blinkMs: 0, fadeMs: 0 };
      const light = this.root.querySelector(`[data-indicator-live="${id}"]`);
      light.style.setProperty("--indicator-light", available && current.on ? current.color : "#424b58");
      const saved = this.data.plan?.indicators?.[id] || { enabled: false, rules: [] };
      const ruleDraft = this.indicatorRuleDrafts.get(id);
      const setup = ruleDraft?.config || saved;
      const mode = card.querySelector("[data-indicator-mode]");
      mode.value = setup.enabled ? "rules" : "manual";
      mode.disabled = !this.hasStatus || this.busy;
      const match = card.querySelector("[data-indicator-match]");
      const activeRule = this.data.indicator_matches?.[id];
      match.hidden = !saved.enabled || Boolean(ruleDraft);
      match.textContent = activeRule ? tr("Regel {0} trifft zu", activeRule) : tr("Keine Regel trifft zu");
      const automation = card.querySelector("[data-indicator-automation]");
      automation.hidden = !setup.enabled;
      const form = card.querySelector("[data-indicator-rules]");
      if (setup.enabled && (id === rebuild || !form.hasAttribute("data-ready") ||
          (!ruleDraft && form.dataset.signature !== JSON.stringify(saved)))) {
        form.innerHTML = setup.rules.map((rule, index) => indicatorRuleFields(rule, index, setup.rules.length, id, escape)).join("");
        form.setAttribute("data-ready", "");
        form.dataset.signature = JSON.stringify(saved);
      }
      for (const [index, rule] of setup.rules.entries()) {
        const strip = form.children[index]?.querySelector("[data-indicator-gradient]");
        if (!strip || !rule.gradient) continue;
        const points = [...rule.gradient.stops].sort((a, b) => a.value - b.value);
        const min = points[0].value, range = points.at(-1).value - min;
        const colors = points.map(({ color, value }, i) =>
          `${color} ${range > 0 && Number.isFinite(value) ? 100 * (value - min) / range : 100 * i / (points.length - 1)}%`);
        strip.style.background = `linear-gradient(90deg,${colors.join(",")})`;
      }
      for (const input of form.querySelectorAll("input,select,button")) input.disabled = this.busy || input.hasAttribute("data-edge");
      card.querySelector('[data-action="indicator-rule-add"]').disabled = this.busy || setup.rules.length >= indicatorRuleLimit;
      card.querySelector("[data-indicator-rule-actions]").hidden = !ruleDraft;
      card.querySelector('[data-action="indicator-rules-discard"]').disabled = this.busy;
      card.querySelector('[data-action="indicator-rules-save"]').disabled = this.busy || (setup.enabled && !setup.rules.length);
      card.querySelector("[data-indicator-manual]").hidden = saved.enabled || setup.enabled;
      const draft = this.indicatorDrafts.get(id);
      const config = draft || initialIndicator(current);
      const fields = card.querySelector("[data-indicator-controls]");
      const signature = JSON.stringify(current);
      if (id === rebuild || !fields.firstElementChild || (!draft && fields.dataset.signature !== signature)) {
        fields.innerHTML = indicatorFields(config);
        fields.dataset.signature = signature;
      }
      const status = card.querySelector("[data-indicator-state]");
      status.textContent = ready ? (current.on ? tr("An") : tr("Aus")) : "—";
      status.dataset.state = ready && current.on ? "effective" : "";
      const save = card.querySelector('[data-action="indicator-save"]');
      const off = card.querySelector('[data-action="indicator-off"]');
      const discard = card.querySelector('[data-action="indicator-discard"]');
      save.textContent = current.on ? tr("Übernehmen") : tr("Einschalten");
      const periodOk = config.effect === "steady" || (Number.isInteger(config.period) && config.period >= 1 && config.period <= 65535);
      save.disabled = !ready || this.busy || (current.on && !draft) || !periodOk || config.color === "#000000";
      off.hidden = !current.on;
      off.disabled = !ready || this.busy;
      discard.hidden = !draft;
      discard.disabled = this.busy;
      for (const field of fields.querySelectorAll("input,select")) field.disabled = !ready || this.busy;
    }
    updateEntityFields(cards, this._hass?.states || {});
  }

  indicatorRuleDraft(id) {
    if (!this.indicatorRuleDrafts.has(id)) {
      this.indicatorRuleDrafts.set(id, {
        config: copy(this.data.plan?.indicators?.[id] || { enabled: false, rules: [] }), revision: this.data.plan_revision ?? 0,
      });
    }
    return this.indicatorRuleDrafts.get(id);
  }

  editIndicatorRule(input) {
    const card = input.closest("[data-indicator-id]");
    const id = Number(card.dataset.indicatorId);
    const { config } = this.indicatorRuleDraft(id);
    const field = input.dataset.indicatorRuleField;
    const index = Number(input.closest("[data-indicator-rule]")?.dataset.indicatorRule);
    const rule = config.rules[index];
    if (input.hasAttribute("data-indicator-mode")) {
      config.enabled = input.value === "rules";
      if (config.enabled && !config.rules.length) config.rules.push(newIndicatorRule());
      this.renderIndicators(id);
      return;
    }
    if (!rule) return;
    if (field === "power") rule.power = input.value === "on";
    else if (field === "color-mode") {
      rule.gradient ??= newIndicatorGradient();
      rule.gradient.enabled = input.value === "gradient";
    } else if (field === "period") rule.period = input.valueAsNumber;
    else if (field === "color") rule.color = input.value.toUpperCase();
    else if (field === "value") rule.gradient.stops[Number(input.dataset.stop)].value = input.valueAsNumber;
    else if (field === "stop-color") rule.gradient.stops[Number(input.dataset.stop)].color = input.value.toUpperCase();
    else rule[field] = input.value;
    const rebuild = ["power", "effect", "color-mode"].includes(field);
    this.renderIndicators(rebuild ? id : null);
    if (rebuild) card.querySelector(`[data-indicator-rule="${index}"] [data-indicator-rule-field="${field}"]`)?.focus();
  }

  async performIndicatorRules(action, id, button) {
    if (action === "indicator-rules-discard") {
      this.indicatorRuleDrafts.delete(id);
      this.renderIndicators(id);
      this.root.querySelector(`[data-indicator-id="${id}"] [data-indicator-mode]`)?.focus();
      return;
    }
    const { config, revision } = this.indicatorRuleDraft(id);
    if (action === "indicator-rules-save") {
      const plan = this.data.plan || emptyPlan();
      const rules = config.rules.map((rule) => ({
        ...rule, entity: rule.entity.trim(),
        threshold: ["equals", "not_equals"].includes(rule.operator) ? rule.threshold.trim() : rule.threshold.trim().replace(",", "."),
        ...(rule.power && rule.effect === "steady" ? { period: 500 } : {}),
      }));
      const indicators = { ...plan.indicators, [id]: { enabled: config.enabled, rules } };
      this.busy = true;
      this.stateEpoch++;
      this.renderIndicators();
      try {
        this.data = await this.call("plan_save", { plan: { ...plan, indicators }, revision });
        this.indicatorRuleDrafts.delete(id);
        this.indicatorDrafts.delete(id);
        for (const draft of this.indicatorRuleDrafts.values()) {
          if (draft.revision === revision) draft.revision = this.data.plan_revision;
        }
        if (this.planDraft && this.planRevision === revision) {
          this.planDraft.indicators = copy(this.data.plan.indicators);
          this.planRevision = this.data.plan_revision;
        }
        this.notice(tr("Indikatorsteuerung gespeichert."));
      } catch (error) {
        this.notice(error.message || tr("Die Indikatorsteuerung konnte nicht gespeichert werden."), true);
      } finally {
        this.busy = false;
        this.renderIndicators(id);
        this.refresh();
      }
      return;
    }
    let index = Number(button.dataset.ruleIndex);
    if (action === "indicator-rule-add") {
      if (config.rules.length >= indicatorRuleLimit) return;
      config.rules.push(newIndicatorRule());
      index = config.rules.length - 1;
    } else if (action === "indicator-rule-delete") {
      config.rules.splice(index, 1);
      index = Math.min(index, config.rules.length - 1);
    } else if (action === "indicator-rule-up" || action === "indicator-rule-down") {
      const next = index + (action === "indicator-rule-up" ? -1 : 1);
      [config.rules[index], config.rules[next]] = [config.rules[next], config.rules[index]];
      index = next;
    } else {
      const stops = config.rules[index].gradient.stops;
      if (action === "indicator-rule-stop-delete") stops.splice(Number(button.dataset.stop), 1);
      if (action === "indicator-rule-stop-add") {
        stops.push({ value: (stops[0].value + stops[1].value) / 2, color: "#F8AB29" });
      }
    }
    this.renderIndicators(id);
    const card = this.root.querySelector(`[data-indicator-id="${id}"]`);
    const focus = action.includes("-stop-") ? "[data-stop][type=color]" : '[data-indicator-rule-field="entity"]';
    (card?.querySelector(`[data-indicator-rule="${index}"] ${focus}`) || card?.querySelector('[data-action="indicator-rule-add"]'))?.focus();
  }

  editIndicator(input) {
    const id = Number(input.closest("[data-indicator-id]").dataset.indicatorId);
    const field = input.dataset.indicatorField;
    const draft = this.indicatorDrafts.get(id) || initialIndicator(this.data.indicators[id - 1]);
    draft[field] = field === "period" ? input.valueAsNumber : field === "color" ? input.value.toUpperCase() : input.value;
    this.indicatorDrafts.set(id, draft);
    this.renderIndicators(field === "effect" ? id : null);
    if (field === "effect") this.root.querySelector(`[data-indicator-id="${id}"] [data-indicator-field="effect"]`)?.focus();
  }

  async performIndicator(action, id) {
    if (action === "indicator-discard") {
      this.indicatorDrafts.delete(id);
      this.renderIndicators(id);
      return;
    }
    const current = this.data.indicators?.[id - 1];
    if (!current) return;
    const power = action === "indicator-save";
    const config = this.indicatorDrafts.get(id) || initialIndicator(current);
    const indicator_config = { indicator: id, power, ...(power ? {
      ...config, period: config.effect === "steady" ? 500 : config.period,
    } : {}) };
    this.stateEpoch++;
    this.busy = true;
    this.renderIndicators();
    try {
      this.data = await this.call("indicator_edit", { indicator_config });
      this.indicatorDrafts.delete(id);
      this.notice(tr("Indikator auf der Uhr aktualisiert."));
    } catch (error) {
      this.notice(error.message || tr("Der Indikator konnte nicht eingestellt werden."), true);
    } finally {
      this.busy = false;
      this.renderIndicators(id);
      this.refresh();
    }
  }

  renderDisplay(force = false, openRule = null) {
    const form = this.root.getElementById("light-sensor-form");
    if (!form) return;
    this.renderDisplayControls();
    this.renderRotationData();
    const display = this.hasStatus ? this.data.display : null;
    this.root.getElementById("display-current-power").textContent = typeof display?.power === "boolean" ? (display.power ? tr("An") : tr("Aus")) : "—";
    this.root.getElementById("display-current-source").textContent = typeof display?.power === "boolean" ?
      powerSources[display.source] || tr("Manuelle Steuerung") : "—";
    this.root.getElementById("display-current-brightness").textContent = display?.brightness == null ? "—" : `${display.brightness} %`;
    const brightnessSource = display?.mode === "sensor" ?
      (display.sensor_available ? tr("Helligkeitssensor") : tr("Warte auf einen Lux-Wert")) : tr("Fester Wert");
    const brightnessState = display?.automation?.brightness?.state;
    this.root.getElementById("display-current-brightness-source").textContent = display?.brightness == null ? "" :
      brightnessState === "manual" ? tr("Manuelle Änderung") :
        brightnessState === "effective" ? tr("Zeitplan · {0}", brightnessSource) : brightnessSource;
    if (display?.motion_deadline) this.root.getElementById("display-current-source").textContent =
      tr("Bewegungspause · Aus um {0}", new Intl.DateTimeFormat(uiLocale(), { hour: "2-digit", minute: "2-digit", second: "2-digit" }).format(new Date(display.motion_deadline)));
    const plan = this.planDraft || this.data.plan || emptyPlan();
    const control = plan.power_control || emptyPowerControl();
    const revision = String(this.planDraft ? this.planRevision : this.data.plan_revision ?? 0);
    const rules = this.root.getElementById("plan-rules");
    const power = this.root.getElementById("power-control-form");
    if (force || form.dataset.revision !== revision) {
      form.innerHTML = sensorForm(plan.sensor, escape);
      form.dataset.revision = revision;
    }
    form.querySelector("#lux-range").hidden = !plan.sensor.entity;
    const powerSignature = JSON.stringify([revision, control.mode]);
    if (force || power.dataset.signature !== powerSignature) {
      power.dataset.signature = powerSignature;
      power.innerHTML = powerForm(control, escape);
    }
    if (force || rules.dataset.revision !== revision) {
      const open = new Set(Array.from(rules.querySelectorAll("details[open]"), (rule) => rule.dataset.ruleId));
      if (openRule) open.add(openRule);
      for (const kind of ["power", "brightness", "volume", "alertVolume"]) {
        this.root.getElementById(`${kind}-rules`).innerHTML = ruleForms(plan.rules.filter((rule) => rule.kind === kind), escape, open);
      }
      rules.dataset.revision = revision;
    }
    for (const kind of ["power", "brightness", "volume", "alertVolume"]) {
      const live = display?.automation?.[kind];
      for (const row of this.root.getElementById(`${kind}-rules`).querySelectorAll("[data-rule-id]")) {
        const badge = row.querySelector("[data-plan-live]");
        const match = live?.rule === row.dataset.ruleId;
        badge.hidden = !match;
        badge.dataset.state = match ? live.state : "";
        const caption = { effective: live?.phase === "end" ? tr("Rückschaltung wirksam") : tr("Wirksam"),
          manual: tr("Manuell übersteuert"), pending: tr("Wechsel offen") }[live?.state];
        if (badge.textContent !== (match ? caption : "")) badge.textContent = match ? caption : "";
      }
    }
    const save = this.root.querySelector('[data-action="plan-save"]');
    const cancel = this.root.querySelector('[data-action="plan-cancel"]');
    save.disabled = !this.planDraft || this.busy || !this.hasStatus;
    cancel.hidden = !this.planDraft;
    cancel.disabled = this.busy;
    const saveBar = this.root.getElementById("plan-save-bar");
    saveBar.hidden = !this.planDraft;
    saveBar.classList.toggle("has-changes", Boolean(this.planDraft));
    for (const input of this.root.querySelectorAll('[data-power-control], [data-sensor], [data-plan-field], [data-weekday], [data-action="plan-remove"], [data-action="plan-add"]')) {
      input.disabled = this.busy || !this.hasStatus;
    }
    updateEntityFields(this.root, this._hass?.states || {});
  }

  editPlan() {
    if (!this.planDraft) {
      this.planDraft = copy(this.data.plan || emptyPlan());
      this.planDraft.power_control ??= emptyPowerControl();
      this.planRevision = this.data.plan_revision ?? 0;
    }
    return this.planDraft;
  }

  onPlanInput(input) {
    if (input.dataset.powerControl) {
      const field = input.dataset.powerControl;
      const control = this.editPlan().power_control;
      control[field] = input.type === "number" ? input.valueAsNumber : input.value;
      this.renderDisplay();
      if (field === "mode") this.root.querySelector('[data-power-control="mode"]:checked')?.focus();
      return;
    }
    if (input.dataset.sensor) {
      this.editPlan().sensor[input.dataset.sensor] = input.type === "number" ? input.valueAsNumber : input.value;
      this.renderDisplay();
      return;
    }
    const id = input.closest('[data-rule-id]')?.dataset.ruleId;
    const rule = this.editPlan().rules.find((candidate) => candidate.id === id);
    if (!rule) return;
    const field = input.dataset.planField;
    if (input.dataset.weekday !== undefined) {
      const day = Number(input.dataset.weekday);
      rule.days = input.checked ? [...new Set([...rule.days, day])] : rule.days.filter((item) => item !== day);
    } else if (field === "power") rule.value = input.value === "on";
    else if (field === "brightness" || field === "volume") rule.value = input.valueAsNumber;
    else if (field === "brightness-mode") rule.value = input.value === "sensor" ? "sensor" : 50;
    else rule[field] = input.value;
    const row = input.closest("details[data-rule-id]");
    if (row) {
      const summary = planRuleSummary(rule);
      row.querySelector("[data-plan-summary-label]").textContent = summary.label;
      row.querySelector("[data-plan-summary-time]").textContent = summary.when;
    }
    this.renderDisplay(field === "brightness-mode");
    if (field === "brightness-mode") this.root.querySelector(`[data-rule-id="${id}"] [data-plan-field="brightness-mode"]`)?.focus();
  }

  async performDisplay(action, key) {
    switch (action) {
      case "display-volume":
        if (this.volumeDraft == null) return;
        this.busy = true;
        this.renderVolume();
        try {
          this.stateEpoch++;
          this.data = await this.call("display_edit", { display: { volume: this.volumeDraft } });
          this.volumeDraft = null;
          this.notice(tr("Lautstärke gespeichert."));
        } catch (error) {
          this.notice(error.message || tr("Die Lautstärke konnte nicht gespeichert werden."), true);
        } finally {
          this.busy = false;
          this.renderVolume();
          this.refresh();
        }
        return;
      case "plan-add": {
        const rule = newRule(key);
        this.editPlan().rules.push(rule);
        this.renderDisplay(true, rule.id);
        this.root.querySelector(`[data-rule-id="${rule.id}"] [data-plan-field="at"]`)?.focus();
        return;
      }
      case "plan-remove": {
        const plan = this.editPlan();
        plan.rules = plan.rules.filter((rule) => rule.id !== key);
        this.renderDisplay(true);
        return;
      }
      case "plan-cancel":
        this.planDraft = null;
        this.renderDisplay(true);
        return;
    }
    const saving = action === "plan-save";
    const fields = saving ? { plan: this.planDraft, revision: this.planRevision } : {
      display: action === "display-power" ? { power: !this.data.display.power }
        : { brightness: action === "display-sensor" ? "sensor" : this.manualBrightness },
    };
    this.stateEpoch++;
    this.busy = true;
    this.renderDisplay();
    this.renderDisplayControls();
    try {
      this.data = await this.call(saving ? "plan_save" : "display_edit", fields);
      if (saving) this.planDraft = null;
      else if (action !== "display-power") this.manualBrightness = null;
      this.notice(saving ? tr("Anzeige und Zeitpläne gespeichert.") : tr("Anzeige auf der Uhr angepasst."));
    } catch (error) {
      this.notice(error.message || tr("Die Änderung konnte nicht übernommen werden."), true);
    } finally {
      this.busy = false;
      if (saving && !this.planDraft) {
        for (const row of this.root.querySelectorAll("#plan-rules details[open]")) row.open = false;
      }
      this.renderDisplay(saving && !this.planDraft);
      this.renderDisplayControls();
      this.refresh();
    }
  }

  rotationRows() {
    return this.data.inventory.filter(inAppRotation);
  }

  clockReady() {
    return this.hasStatus && this.data.rotation?.running != null &&
      !["offline", "wrong_device", "auth"].includes(this.data.error?.code);
  }

  renderOrder() {
    const order = this.root.getElementById("rotation-order");
    if (!order) return;
    const ready = this.clockReady();
    const conflict = this.orderConflict();
    if (this.dragSlot === null) {
      const current = this.rotationRows();
      const slots = new Map(current.map((app) => [slotKey(app), app]));
      const rows = !conflict && this.orderDraft
        ? this.orderDraft.rows.map((app) => slots.get(slotKey(app)) || app) : current;
      const signature = JSON.stringify([rows, rows.map((app) => [this.appName(app.name),
        this.appDuration(app.name)]), this.data.plan_revision, this.busy, ready, conflict]);
      if (order.dataset.signature !== signature && !this.root.activeElement?.matches("[data-app-duration]")) {
        order.dataset.signature = signature;
        this.replaceAppTiles(order, rows.map((row, index) => this.rotationTile(row, index, rows.length, ready, conflict))
          .join("") || `<li class="muted">${ready ? tr("Keine App nimmt an der Rotation teil.") : this.hasStatus
            ? tr("Die App-Liste ist gerade nicht verfügbar.") : tr("Die App-Liste wird geladen.")}</li>`);
      }
    }
    this.updateActiveName();
    const actions = this.root.getElementById("order-actions");
    actions.hidden = !this.orderDraft;
    actions.querySelector("#order-status").textContent = conflict
      ? tr("Die Rotation wurde anderweitig geändert. Verwirf deine Sortierung, um die aktuelle Liste zu bearbeiten.")
      : tr("Ungespeicherte Reihenfolge");
    actions.querySelector('[data-action="order-save"]').disabled = this.busy || !ready || conflict;
    actions.querySelector('[data-action="order-cancel"]').disabled = this.busy;
  }

  renderRotationData() {
    this.renderOrder();
    const native = this.data.rotation || {};
    const ready = this.clockReady();
    if (this.root.getElementById("timing-actions")) {
      this.renderTiming(native, ready);
    }
    if (this.page !== "overview") return;
    const count = this.rotationRows().filter((app) => app.inLoop).length;
    this.root.getElementById("rotation-count").textContent = this.hasStatus ? `· ${tr("{0} {1} aktiv", count, count === 1 ? "App" : "Apps")}` : "";
    this.root.getElementById("rotation-mode").textContent = native.running === false ? tr("Rotation pausiert") : native.running ? tr("Rotation läuft") : tr("Warte auf die Uhr");
    const undo = this.root.getElementById("program-undo");
    undo.hidden = !this.programUndo || this.programUndo.until <= Date.now();
    undo.firstElementChild.disabled = this.busy || !ready;
    const resume = this.root.querySelector('[data-action="rotation-resume"]');
    resume.hidden = native.running !== false;
    resume.disabled = this.busy || !ready;
    const hidden = [...new Map(this.data.inventory.filter((app) => app.editable && !inAppRotation(app) && app.enabled === false)
      .map((item) => [item.name, item])).values()];
    const hiddenPanel = this.root.getElementById("hidden-apps");
    hiddenPanel.hidden = !hidden.length;
    this.root.getElementById("hidden-count").textContent = hidden.length ? `(${hidden.length})` : "";
    const hiddenList = this.root.getElementById("rotation-hidden");
    const hiddenSignature = JSON.stringify([hidden, hidden.map((row) => this.appName(row.name)), this.data.plan_revision, this.busy, ready]);
    if (hiddenList.dataset.signature !== hiddenSignature) {
      hiddenList.dataset.signature = hiddenSignature;
      this.replaceAppTiles(hiddenList, hidden.map((app) => this.rotationTile(app, -1, 0, ready, false)).join(""));
    }
    const occupied = new Set(this.data.inventory.filter((app) => app.present).map((app) => app.name));
    const drafts = Object.entries(this.data.apps).filter(([key, record]) => !record.published || !occupied.has(key));
    const draftsSection = this.root.getElementById("dashboard-drafts");
    draftsSection.hidden = !drafts.length;
    const list = this.root.getElementById("dashboard-draft-list");
    const signature = JSON.stringify([this.busy, drafts.map(([key, record]) => [key, record.revision, record.operation])]);
    if (list.dataset.signature !== signature) {
      list.dataset.signature = signature;
      list.innerHTML = drafts.map(([key, record]) => `<li class="app-tile" data-app-search-label="${escape(`${record.draft.name} ${key}`)}">
        ${appThumbnail(key, record.draft.name, escape)}
        <div class="app-tile-info"><strong>${escape(record.draft.name)}</strong><small>
          ${record.operation ? tr("Übertragung offen") : record.published ? tr("Wartet auf die Uhr") : tr("Entwurf")}
        </small></div><div class="app-tile-footer">${iconButton("open", "pencil-outline", tr("Entwurf bearbeiten"), "✎",
          `data-key="${escape(key)}"`)}
          ${!record.published && !record.operation ? `<span class="draft-remove">${iconButton("draft-delete", "trash-can-outline",
            tr("Entwurf löschen"), "×", `data-key="${escape(key)}" ${this.busy ? "disabled" : ""}`)}</span>` : ""}</div></li>`).join("");
    }
    this.filterOverviewApps();
    this.paintAppThumbnails();
  }

  filterOverviewApps() {
    const area = this.root.querySelector(".dashboard-apps");
    if (!area) return;
    const query = this.appQuery.trim();
    area.toggleAttribute("data-filtering", Boolean(query));
    let matches = 0;
    for (const [groupId, listId] of [["rotation-results", "rotation-order"], ["hidden-apps", "rotation-hidden"],
      ["dashboard-drafts", "dashboard-draft-list"]]) {
      const tiles = [...this.root.getElementById(listId).querySelectorAll("[data-app-search-label]")];
      const group = this.root.getElementById(groupId);
      let shown = 0;
      for (const tile of tiles) {
        tile.hidden = Boolean(query) && !matchesWords(tile.dataset.appSearchLabel, query);
        if (!tile.hidden) shown++;
      }
      matches += shown;
      group.hidden = !shown && (groupId !== "rotation-results" || (Boolean(query) && !this.orderDraft));
    }
    const feedback = this.root.getElementById("app-search-feedback");
    feedback.hidden = !query;
    if (query) {
      const message = tr("{0} Treffer · Zum Sortieren die Suche leeren", matches);
      if (feedback.textContent !== message) feedback.textContent = message;
    }
    this.root.getElementById("app-search-empty").hidden = !query || matches > 0;
  }

  replaceAppTiles(list, markup) {
    const active = this.root.activeElement;
    const focusedTile = list.contains(active) ? active.closest("[data-tile-id]") : null;
    const target = focusedTile ? [focusedTile.dataset.tileId, active.dataset.action, active.tagName] : null;
    const openMenus = new Set([...list.querySelectorAll("details[open]")].map((menu) => menu.closest("[data-tile-id]")?.dataset.tileId));
    list.innerHTML = markup;
    for (const tile of list.querySelectorAll("[data-tile-id]")) {
      if (openMenus.has(tile.dataset.tileId)) tile.querySelector("details").open = true;
      if (target && target[0] === tile.dataset.tileId) {
        const control = target[2] === "SUMMARY" ? tile.querySelector("summary") :
          [...tile.querySelectorAll("[data-action]")].find((item) => item.dataset.action === target[1]);
        if (control && !control.disabled) control.focus({ preventScroll: true });
      }
    }
  }

  rotationTile(app, index, count, ready, conflict) {
    const name = this.appName(app.name);
    const key = escape(app.name);
    const disabled = this.busy || !ready;
    const disabledSort = disabled || conflict;
    const duration = this.appDuration(app.name);
    const durationInput = this.durationEdits.get(app.name);
    const zone = this._hass?.config?.time_zone;
    const nextWindow = app.nextShow ? new Intl.DateTimeFormat(uiLocale(), {
      weekday: "short", hour: "2-digit", minute: "2-digit", ...(zone ? { timeZone: zone } : {}),
    }).format(new Date(app.nextShow)) : "";
    const inOrder = index >= 0;
    const enabled = manualAppEnabled(app);
    const statuses = appVisibilityStatuses(app, nextWindow);
    const visibilityConfigured = app.visibilityRule || this.data.plan?.rules.some((rule) => rule.kind === "app" && rule.app === app.name);
    const editAction = this.data.apps[app.name] ? "open" : app.configurable ? "app-config-open" :
      app.origin === "pushed" ? "layout-native-open" : "";
    return `<li class="app-tile ${app.scheduledHidden ? "scheduled-hidden" : ""} ${app.ruleHidden ? "rule-hidden" : ""}"
      data-tile-id="${escape(slotKey(app))}" data-app-search-label="${escape(`${name} ${app.name}`)}" ${inOrder ? `data-slot-index="${index}"` : ""}>
        ${appThumbnail(app.name, name, escape, app.origin)}
      <div class="app-tile-info"><div class="app-tile-title"><strong>${escape(name)}</strong>
        <span class="app-live-badge" data-current-app="${key}" hidden>${tr("Auf der Uhr")}</span></div><small>
        ${app.origin === "builtin" ? tr("Eingebaut") : app.origin === "script" ? tr("Skript") : tr("Eigene App")}
        ${this.data.apps[app.name]?.operation ? tr(" · Übertragung offen") : ''}</small></div>
      ${statuses.length ? `<div class="app-tile-status">${statuses.map(({ label, icon, fallback }) =>
        `<button class="tile-schedule with-icon" data-action="app-times-open" data-key="${key}"
          title="${tr("Regel und Zeitfenster bearbeiten")}">${uiIcon(icon, fallback)}${escape(label)}</button>`).join("")}</div>` : ""}
      <div class="app-tile-settings"><div class="app-tile-duration">
        ${duration === null ? `<small class="muted">${app.origin === "builtin" ? tr("Standarddauer") :
            this.data.apps[app.name]?.operation ? tr("Übertragung offen") : tr("Dauer extern verwaltet")}</small>` :
          `<label class="app-duration"><input data-app-duration="${key}" aria-label="${tr("Dauer für {0} in Sekunden, 0 für Standard", escape(name))}"
            title="${tr("0 verwendet die Standarddauer")}" type="number" min="0" max="3600" step="1" value="${escape(durationInput?.value ?? duration)}" ${disabled ? "disabled" : ""}>
            <span title="${tr("0 verwendet die Standarddauer")}">s</span></label>
          ${iconButton("rotation-duration", "check", tr("Anzeigedauer speichern"), "✓", `data-key="${key}" ${!durationInput ? "hidden" : ""} ${disabled || !durationInput ||
            durationInput.value === "" || !Number.isInteger(Number(durationInput.value)) ||
            Number(durationInput.value) < 0 || Number(durationInput.value) > 3600 ? "disabled" : ""}`)}`}</div>
        ${inOrder ? `<div class="rotation-order-tools" role="group" aria-label="${tr("Rotation sortieren")}">
          ${iconButton("order-up", "chevron-left", escape(name) + tr(" eine Position nach vorne"), "‹", `data-index="${index}" ${disabledSort || index === 0 ? "disabled" : ""}`)}
          <span class="grip" draggable="${!disabledSort && count > 1}" data-slot-grip="${index}" title="${tr("Ziehen zum Sortieren")}" aria-hidden="true">${uiIcon("drag", "⠿")}</span>
          ${iconButton("order-down", "chevron-right", escape(name) + tr(" eine Position nach hinten"), "›", `data-index="${index}" ${disabledSort || index === count - 1 ? "disabled" : ""}`)}</div>` : ""}
      </div>
      <div class="app-tile-footer" role="group" aria-label="${tr("Aktionen für {0}", escape(name))}">
        <div class="app-quick-actions">
          ${inOrder ? `<button class="with-icon" data-action="rotation-show" data-key="${key}" title="${tr("Jetzt auf der Uhr anzeigen")}"
            ${disabled || !app.inLoop ? "disabled" : ""}>${uiIcon("play", "▶")} ${tr("Anzeigen")}</button>` : ""}
          ${editAction ? `<button class="with-icon" data-action="${editAction}" data-key="${key}">
            ${uiIcon(editAction === "layout-native-open" ? "file-import-outline" : "pencil-outline", "✎")}
            ${editAction === "layout-native-open" ? tr("Importieren") : tr("Bearbeiten")}</button>` : ""}
        </div>
        <div class="app-visibility-actions">
        <button class="with-icon" data-action="${enabled ? "rotation-disable" : "rotation-enable"}" data-key="${key}"
          title="${enabled ? tr("App manuell ausblenden") : tr("App manuell einblenden")}" ${disabled ? "disabled" : ""}>
          ${uiIcon(enabled ? "eye-off-outline" : "eye-outline", enabled ? "⊘" : "◉")} ${enabled ? tr("Jetzt ausblenden") : tr("Manuell einblenden")}</button>
        <button class="with-icon app-visibility-button" data-action="app-times-open" data-key="${key}"
          title="${tr("Regel und Zeitfenster bearbeiten")}" ${visibilityConfigured ? 'data-configured="true"' : ""}>
          ${uiIcon("filter-variant", "◇")} ${tr("Regeln & Zeiten")}</button>
        <details class="rotation-more"><summary aria-label="${tr("Weitere Aktionen für {0}", escape(name))}" title="${tr("Weitere Aktionen")}">${uiIcon("dots-vertical", "⋮")}</summary>
          <div class="rotation-menu">${app.inLoop ? `<button data-action="rotation-fix" data-key="${key}" ${disabled ? 'disabled' : ''}>${tr("Fixieren")}</button>` : ""}
          ${this.data.apps[app.name] ? `<button data-action="app-duplicate" data-key="${key}">${tr("Duplizieren")}</button>` : ""}
          <button data-action="automation-id" data-kind="app" data-key="${key}">${tr("Automations-ID")}</button>
          ${this.data.apps[app.name]?.published ? `<button class="with-icon danger" data-action="app-delete" data-key="${key}"
            ${disabled ? "disabled" : ""}>${uiIcon("trash-can-outline", "×")} ${tr("App löschen")}</button>` : ""}</div></details>
        </div></div></li>`;
  }

  appDuration(key) {
    const record = this.data.apps[key];
    return record?.operation ? null : record?.published?.duration ?? null;
  }

  renderTiming(native, ready) {
    const inputs = [...this.root.querySelectorAll('[data-timing]')];
    const options = [...new Set([...(native.transitions || []), native.transitionEffect].filter(Boolean))];
    const select = this.root.querySelector('[data-timing="transitionEffect"]');
    if (!select) return;
    const key = JSON.stringify(options);
    if (select.dataset.options !== key) {
      select.dataset.options = key;
      select.innerHTML = options.map((name) => `<option value="${escape(name)}">${escape(name)}</option>`).join("");
    }
    for (const input of inputs) {
      const name = input.dataset.timing;
      const value = this.timingDraft?.[name] ?? (name === "transitionEffect" ? native[name] : native[name] == null ? "" : native[name] / 1000);
      if (this.root.activeElement !== input && input.value !== String(value ?? "")) input.value = value ?? "";
      input.disabled = !ready || this.busy || (input === select && !options.length);
    }
    const save = this.root.querySelector('[data-action="timing-save"]');
    const cancel = this.root.querySelector('[data-action="timing-cancel"]');
    this.root.getElementById("timing-actions").hidden = !this.timingDraft;
    const instant = ["none", "instant", "off"].includes(String(select.value).toLowerCase());
    this.root.getElementById("transition-duration").hidden = instant;
    save.disabled = !this.timingDraft || this.busy || !ready;
    cancel.disabled = this.busy;
  }

  async moveSlot(from, to) {
    if (this.busy || this.orderConflict() || !this.clockReady()) return;
    const rows = [...(this.orderDraft?.rows || this.rotationRows())];
    if (from === to || !rows[from] || !rows[to]) return;
    const base = this.orderDraft?.base || rows.map((app) => app.name);
    const [item] = rows.splice(from, 1);
    rows.splice(to, 0, item);
    this.orderDraft = sameOrder(rows.map((row) => row.name), base) ? null : { rows, base };
    if (this.orderDraft) await this.performRotation("order-save");
    else this.renderRotationData();
  }

  orderConflict() {
    return Boolean(this.orderDraft && (this.orderRejected ||
      !sameOrder(this.orderDraft.base, this.rotationRows().map((row) => row.name))));
  }

  rebaseVisibility(key) {
    if (!this.orderDraft || this.orderRejected) return;
    const current = this.rotationRows();
    const otherNames = (keys) => keys.filter((name) => name !== key);
    const base = current.map((row) => row.name);
    if (!sameOrder(otherNames(this.orderDraft.base), otherNames(base))) return;

    const slots = new Map(current.map((row) => [slotKey(row), row]));
    const remaining = this.orderDraft.rows.filter((row) => row.name !== key);
    if (remaining.some((row) => !slots.has(slotKey(row)))) {
      this.orderRejected = true;
      return;
    }
    const rows = remaining.map((row) => slots.get(slotKey(row)));
    current.forEach((row, index) => { if (row.name === key) rows.splice(index, 0, row); });
    this.orderDraft = sameOrder(rows.map((row) => row.name), base) ? null : { rows, base };
  }

  startSlotDrag(event) {
    const grip = event.target.closest("[data-slot-grip]");
    if (!grip || !grip.draggable || this.busy || this.appQuery.trim()) return;
    this.dragSlot = Number(grip.dataset.slotGrip);
    event.dataTransfer.setData("text/plain", grip.dataset.slotGrip);
    event.dataTransfer.effectAllowed = "move";
  }

  dragOverSlot(event) {
    const row = event.target.closest("[data-slot-index]");
    if (this.dragSlot === null || !row) return;
    event.preventDefault();
    this.root.querySelector(".drop-slot")?.classList.remove("drop-slot");
    row.classList.add("drop-slot");
    event.dataTransfer.dropEffect = "move";
  }

  dropSlot(event) {
    const row = event.target.closest("[data-slot-index]");
    if (this.dragSlot === null || !row) return;
    event.preventDefault();
    const from = this.dragSlot;
    this.endSlotDrag();
    this.moveSlot(from, Number(row.dataset.slotIndex));
  }

  endSlotDrag() {
    this.dragSlot = null;
    this.root.querySelector(".drop-slot")?.classList.remove("drop-slot");
  }

  renderWorkspace() {
    const workspace = this.root.getElementById("workspace");
    const previewArea = this.root.getElementById("preview-area");
    const settingsArea = this.root.getElementById("editor-settings-area");
    previewArea.hidden = settingsArea.hidden = !this.draft;
    if (!this.draft) {
      workspace.innerHTML = `<div class="empty"><h2>${tr("App auswählen oder erstellen")}</h2><button class="primary" data-action="new">${tr("Neue App")}</button></div>`;
      this.root.getElementById("inspector").hidden = true;
      return;
    }
    const draft = this.draft;
    const notification = Boolean(this.warningLayout);
    const zoomOptions = [100, 125, 150, 200].map((value) =>
      `<option value="${value}" ${value === this.zoom ? "selected" : ""}>${value === 100 ? tr("Einpassen") : `${value} %`}</option>`).join("");
    previewArea.innerHTML = `<div class="section-heading editor-card-heading"><div><h2 id="editor-app-title" tabindex="-1">${escape(draft.name)}</h2><small id="editor-app-status"></small></div>
      <details class="rotation-more editor-options"><summary aria-label="${tr("Weitere Layout-Aktionen")}" title="${tr("Weitere Layout-Aktionen")}">${uiIcon("dots-vertical", "⋮")}</summary>
        <div class="rotation-menu">
          <button class="with-icon" data-action="layout-template-save">${uiIcon("bookmark-plus-outline", "+")} ${tr("Als Vorlage speichern")}</button>
          <button class="with-icon" data-action="layout-app-export">${uiIcon("download-outline", "↓")} ${tr("Exportieren")}</button>
          ${notification || !this.key ? "" : `<button data-action="package-open">${tr("App als Paket teilen")}</button>`}
          ${notification ? "" : `<button class="with-icon" data-action="automation-id" data-kind="app" data-key="${escape(this.key)}">${uiIcon("identifier", "#")} ${tr("Automations-ID")}</button>
          <button class="with-icon danger" data-action="delete">${uiIcon("trash-can-outline", "×")} <span>${this.deleteLabel()}</span></button>`}
        </div></details></div>
      <div id="editor-conflict" class="editor-conflict" role="group" aria-label="${tr("Abweichender Entwurf")}" hidden>
        <p data-conflict-description>${tr("Die App wurde in einer anderen Ansicht geändert.")}</p><div class="section-buttons">
          <button data-action="editor-conflict-copy">${tr("Als Kopie weiterarbeiten")}</button>
          <button data-action="editor-conflict-reload">${tr("Aktuellen Stand laden")}</button></div></div>
      <div class="section-heading preview-tools"><div class="canvas-view-switch" role="group" aria-label="${tr("Ansicht der Anzeige")}">
        <button class="with-icon" data-action="canvas-view" data-key="edit">${uiIcon("pencil-outline", "✎")} ${tr("Gestalten")}</button>
        <button class="with-icon" data-action="canvas-view" data-key="preview">${uiIcon("eye-outline", "◉")} ${tr("Vorschau")}</button>
      </div><div class="section-buttons canvas-tools">
        <div class="section-buttons" role="group" aria-label="${tr("Bearbeitungsverlauf")}">
          ${iconButton("editor-undo", "undo", tr("Rückgängig (Ctrl+Z)"), "↶", 'aria-keyshortcuts="Control+Z Meta+Z"')}
          ${iconButton("editor-redo", "redo", tr("Wiederholen (Ctrl+Y)"), "↷", 'aria-keyshortcuts="Control+Y Control+Shift+Z Meta+Y Meta+Shift+Z"')}</div>
        ${iconButton("editor-grid", "grid", tr("Raster im Editor ein- oder ausblenden"), "▦", `aria-pressed="${this.editorGrid !== false}"`)}
        <label class="zoom-control">${uiIcon("magnify", "⌕")}<select data-zoom aria-label="Zoom">${zoomOptions}</select></label>
      </div></div>
      <div class="studio-board"><div class="screen stage"><div class="grid" id="grid" style="width:${this.zoom}%" tabindex="0" role="group" aria-label="${tr("Elemente auf dem Pixelraster")}"
        aria-describedby="editor-keyboard-help" aria-keyshortcuts="ArrowLeft ArrowRight ArrowUp ArrowDown Delete Control+D Meta+D"><canvas id="preview" width="52" height="16" aria-label="${tr("Pixelvorschau des Entwurfs")}"></canvas>
        <div id="editor-grid-overlay" class="grid-overlay" aria-hidden="true"></div><div id="boxes" class="boxes"></div></div></div></div>
      <div class="editor-selection-bar" id="editor-selection-bar" hidden><div class="editor-selection-name">
        <span class="selection-icon" data-selection-icon aria-hidden="true"></span><div><strong data-selection-name></strong><small data-selection-meta></small></div></div>
        <div class="section-buttons"><button class="with-icon compact-editor-jumps" data-action="editor-jump-properties">
          ${uiIcon("tune-variant", "≡")} ${tr("Eigenschaften")}</button>
        <button class="with-icon editor-copy-button" data-action="editor-copy-layer" aria-keyshortcuts="Control+D Meta+D" title="${tr("Element duplizieren (Ctrl+D)")}">
          ${uiIcon("content-copy", "⧉")} ${tr("Duplizieren")}</button></div></div>
      <div class="editor-canvas-meta"><small id="editor-keyboard-help" class="muted">${tr("Pfeiltasten zum Verschieben · Entf zum Löschen")}</small>
        <details class="editor-limit-details"><summary>${tr("Uhr-Limits")}</summary><div class="editor-budget" aria-label="${tr("Layoutgrenzen der Uhr")}">
          <span>52 × 16 px</span><span data-budget-areas></span><span data-budget-icons></span><span data-budget-scroll></span></div></details></div>
      <p id="editor-budget-error" class="input-error" role="status" hidden></p>
      <div class="editor-actions">
        <button class="with-icon" data-action="test">${uiIcon("play-outline", "▷")} ${tr("Auf der Uhr testen")}</button>
        ${notification ? `<button class="primary with-icon" data-action="warning-layout-apply">${uiIcon("check", "✓")} ${tr("Layout übernehmen")}</button>` :
          `<button class="with-icon" data-action="save">${uiIcon("content-save-outline", "◇")} ${tr("Entwurf speichern")}</button>
           <button data-action="publish" class="primary with-icon">${uiIcon("upload", "↑")} ${tr("Veröffentlichen")}</button>`}</div>`;
    const pages = draft.pages || [];
    settingsArea.innerHTML = `<div class="app-settings" aria-labelledby="editor-settings-title">
      <h2 id="editor-settings-title">${notification ? tr("Layout-Einstellungen") : tr("App-Einstellungen")}</h2>
      ${notification ? "" : `<div class="form settings">
        <label>${tr("Seite")}<select data-editor-page>${[draft, ...pages].map((_, index) =>
          `<option value="${index}" ${this.editorPage === index ? "selected" : ""}>${tr("Seite {0}", index + 1)}</option>`
        ).join("")}</select></label>
        <div class="section-buttons">
          <button data-action="page-add" ${pages.length >= 7 ? "disabled" : ""}>${tr("Seite hinzufügen")}</button>
          ${this.editorPage ? `<button data-action="page-remove">${tr("Seite entfernen")}</button>` : ""}
        </div>
        ${pages.length ? `<label>${tr("Wechselintervall (s)")}<input data-doc="page_interval" type="number" min="1" max="120" value="${draft.page_interval || 5}"></label>` : ""}
      </div>`}
      <div class="form ${notification ? "" : "settings"}">${notification ? "" : `
        <label>${tr("App-Name")}<input data-doc="name" maxlength="80" value="${escape(draft.name)}"></label>
        <label>${tr("Dauer in s")}<input data-doc="duration" type="number" title="${tr("0 verwendet die Standarddauer")}" min="0" max="3600" value="${draft.duration}"></label>`}
        ${backgroundMode(this.layoutDraft, "app", notification ? tr("Hintergrund") : undefined)}</div>
      <div class="app-background-options" data-app-background-options>${backgroundOptions(this.layoutDraft, "app", escape)}</div>
      ${notification ? "" : `<div class="inline">
        <label>${tr("Farbstil")}<select data-doc="palette">${options([["", tr("Eigene Farben der App")],
          ...[...new Set([...Object.keys(this.data.palettes || {}), this.draft.palette])].filter(Boolean).map((key) => [key, key])],
        this.draft.palette || "", escape)}</select></label>
        <button data-action="app-palette-open">${tr("Farbstile verwalten")}</button>
      </div>${appRuleFields(this.draft, escape)}`}
      <details class="studio-details" ${this.layoutDraft.weather_effect ? "open" : ""}><summary>${tr("Wettereffekt")}</summary>
        <div class="form"><label>${tr("Wettereffekt")}<select data-page-field="weather_effect">${options([
          ["", tr("Keiner")], ["rain", tr("Regen")], ["snow", tr("Schnee")], ["thunder", tr("Gewitter")],
          ["auto", tr("Nach Wetterzustand")],
        ], this.layoutDraft.weather_effect || "", escape)}</select></label>
        ${entityField(tr("Wetterentität (optional)"), this.layoutDraft.weather_entity || "", 'data-page-field="weather_entity"', escape)}
      </div></details></div>`;
    workspace.innerHTML = `<div class="studio-tool-section"><h2>${tr("Bausteine")}</h2>
      <div class="element-tools" role="group" aria-label="${tr("Element hinzufügen")}">
        <button class="with-icon" data-action="add-text">${uiIcon(...layerIcons.text)} Text</button>
        <button class="with-icon" data-action="add-bar">${uiIcon(...layerIcons.bar)} ${tr("Balken")}</button>
        <button class="with-icon" data-action="add-chart">${uiIcon(...layerIcons.chart)} ${tr("Diagramm")}</button>
        <button class="with-icon" data-action="add-line">${uiIcon(...layerIcons.line)} ${tr("Trennlinie")}</button>
        <button class="with-icon" data-action="icon-open">${uiIcon(...layerIcons.icon)} Icon</button></div></div>
      <div class="studio-layers-header"><h2>${tr("Ebenen")}</h2><small id="studio-layer-count"></small></div>
      <div id="layers" class="layers" role="group" aria-label="${tr("Ebenen, von vorne nach hinten")}"></div>
      <div id="layer-actions" class="layer-actions" role="group" aria-label="${tr("Ausgewählte Ebene")}"></div>`;
    this.updateCanvasView();
    this.renderSelection();
    this.updateButtons();
  }

  updateCanvasView() {
    const preview = this.canvasView === "preview";
    this.root.getElementById("preview-area").dataset.canvasView = this.canvasView;
    this.root.getElementById("editor-grid-overlay").hidden = preview || this.editorGrid === false;
    this.root.getElementById("boxes").hidden = preview;
    this.root.querySelector('[data-action="editor-grid"]').hidden = preview;
    for (const button of this.root.querySelectorAll('[data-action="canvas-view"]')) {
      button.setAttribute("aria-pressed", String(button.dataset.key === this.canvasView));
    }
  }

  get layoutDraft() {
    return this.draft?.pages?.[this.editorPage - 1] || this.draft;
  }

  get selectedRegion() { return this.layoutDraft?.regions.find((region) => region.id === this.selected); }

  resetEditorHistory(clean = null) {
    this.editorHistory = { undo: [], redo: [], group: null, clean };
  }

  editorSignature() {
    return JSON.stringify([this.draft, this.warningLayout?.followsTrigger]);
  }

  editorSnapshot() {
    return { draft: copy(this.draft), selected: this.selected, page: this.editorPage, followsTrigger: this.warningLayout?.followsTrigger,
      signature: this.editorSignature() };
  }

  rememberEditorEdit(before, group = null) {
    const signature = this.editorSignature();
    const history = this.editorHistory;
    this.dirty = signature !== history.clean;
    if (signature === before.signature) return;
    if (group && group === history.group && history.undo.length) {
      if (history.undo.at(-1).signature === signature) history.undo.pop();
    } else {
      history.undo.push(before);
      if (history.undo.length > editorHistoryLimit) history.undo.shift();
    }
    history.group = group;
    history.redo.length = 0;
  }

  restoreEditorEdit(action, fromToolbar = false) {
    if (!this.draft || this.busy || this.drag || this.dragLayer || this.data.apps[this.key]?.operation === "delete") return;
    const history = this.editorHistory;
    const undo = action === "editor-undo";
    const stored = (undo ? history.undo : history.redo).pop();
    if (!stored) return;
    (undo ? history.redo : history.undo).push(this.editorSnapshot());
    history.group = null;
    this.draft = stored.draft;
    this.editorPage = stored.page || 0;
    this.selected = stored.selected;
    if (this.warningLayout) this.warningLayout.followsTrigger = stored.followsTrigger;
    this.dirty = stored.signature !== history.clean;
    this.scrollStarts.clear();
    this.renderWorkspace();
    const button = fromToolbar && this.root.querySelector(`[data-action="${action}"]:not(:disabled)`);
    (button || this.root.getElementById("grid"))?.focus({ preventScroll: true });
  }

  renderSelectedReading() {
    const target = this.root.querySelector("[data-element-reading]");
    if (!target) return;
    const region = this.selectedRegion;
    const key = region?.entity?.trim();
    const state = this._hass?.states?.[key];
    const picker = this.root.querySelector("[data-source-name]");
    const name = key ? entityName(key, state) : tr("Messwert wählen");
    if (picker.textContent !== name) picker.textContent = name;
    const reading = key ? tr("Aktuell {0}", entityValue(state)) : "";
    if (target.textContent !== reading) target.textContent = reading;
    target.hidden = !key;
  }

  renderLayers(layers, region) {
    const regions = this.layoutDraft.regions;
    const index = regions.indexOf(region);
    layers.innerHTML = [...regions].reverse().map((item) => {
      const key = escape(item.id);
      const name = escape(layerTitle(item, this._hass?.states));
      const blocked = layoutBudget(this.layoutDraft, item).reason;
      return `<div class="layer-item" data-layer-id="${key}">
        <span class="layer-grip" data-layer-grip draggable="${regions.length > 1}"
          title="${tr("Ziehen, um die Ebene zu verschieben")}" aria-hidden="true">${uiIcon("drag", "⠿")}</span>
        <button class="layer-row" data-action="select" data-key="${key}" title="${escape(item.entity || elementNames[item.type])}"
          aria-pressed="${item === region}" ${item === region ? 'aria-current="true"' : ""}>
          ${uiIcon(...layerIcons[item.type])}<span class="layer-name" title="${name}">${name}</span>
          <small>${elementNames[item.type]}</small></button>
        ${iconButton("layer-duplicate", "content-copy", tr("Ebene {0} duplizieren", name), "⧉",
          `data-key="${key}" ${blocked ? "disabled" : ""}`)}
        ${iconButton("remove-region", "trash-can-outline", tr("Ebene {0} löschen", name), "×", `data-key="${key}"`)}
        </div>`;
    }).join("") || `<p class="muted layer-empty">${tr("Füge ein Element zur Anzeige hinzu.")}</p>`;
    const toolbar = this.root.getElementById("layer-actions");
    toolbar.hidden = !region;
    toolbar.innerHTML = region ? [
      iconButton("layer-forward", "arrange-bring-forward", tr("Eine Ebene nach vorne"), "↑", index === regions.length - 1 ? "disabled data-editor-disabled" : ""),
      iconButton("layer-backward", "arrange-send-backward", tr("Eine Ebene nach hinten"), "↓", index === 0 ? "disabled data-editor-disabled" : ""),
    ].join("") : "";
  }

  changeLayer(action, key) {
    const regions = this.layoutDraft.regions;
    const region = action === "remove-region" || action === "layer-duplicate"
      ? regions.find((item) => item.id === key) : this.selectedRegion;
    const index = regions.indexOf(region);
    if (index < 0) return;
    if (action === "layer-duplicate") {
      const reason = layoutBudget(this.layoutDraft, region).reason;
      if (reason) {
        this.notice(reason, true);
        return;
      }
    }
    const before = this.editorSnapshot();
    if (action === "remove-region") {
      this.scrollStarts.delete(region.id);
      regions.splice(index, 1);
      if (this.selected === region.id) this.selected = regions[Math.min(index, regions.length - 1)]?.id;
    } else if (action === "layer-duplicate") {
      const duplicate = copy(region);
      duplicate.id = newRegionId();
      duplicate.box = moveBox(duplicate.box, 1, 1);
      regions.splice(index + 1, 0, duplicate);
      this.selected = duplicate.id;
    } else {
      const next = index + (action === "layer-forward" ? 1 : -1);
      if (!regions[next]) return;
      [regions[index], regions[next]] = [regions[next], region];
    }
    this.rememberEditorEdit(before);
    this.renderSelection();
    this.updateButtons();
    this.paint();
    if (action === "layer-duplicate" && ["bar", "chart", "text"].includes(region.type)) {
      this.root.querySelector('[data-action="editor-source-open"]')?.focus({ preventScroll: true });
      return;
    }
    const target = this.root.querySelector(`#layer-actions [data-action="${action}"]:not(:disabled)`)
      || this.root.querySelector("#layers [aria-current]")
      || this.root.querySelector("#workspace [data-action='add-text']");
    target?.focus({ preventScroll: true });
  }

  startLayerDrag(event) {
    const grip = event.target.closest("[data-layer-grip]");
    if (this.busy || !grip?.draggable) return;
    const row = grip.closest("[data-layer-id]");
    this.dragLayer = row.dataset.layerId;
    row.classList.add("layer-dragging");
    event.dataTransfer.setData("text/plain", this.dragLayer);
    event.dataTransfer.effectAllowed = "move";
  }

  dragOverLayer(event) {
    const row = event.target.closest("[data-layer-id]");
    const previous = this.root.querySelector("[data-layer-edge]");
    if (previous && previous !== row) delete previous.dataset.layerEdge;
    if (!row || row.dataset.layerId === this.dragLayer || this.busy) return;
    event.preventDefault();
    event.dataTransfer.dropEffect = "move";
    const bounds = row.getBoundingClientRect();
    row.dataset.layerEdge = event.clientY < bounds.top + bounds.height / 2 ? "before" : "after";
  }

  endLayerDrag() {
    this.dragLayer = null;
    this.root.querySelector(".layer-dragging")?.classList.remove("layer-dragging");
    const marked = this.root.querySelector("[data-layer-edge]");
    if (marked) delete marked.dataset.layerEdge;
  }

  dropLayer(event) {
    const row = event.target.closest("[data-layer-id]");
    const source = this.dragLayer;
    const edge = row?.dataset.layerEdge;
    this.endLayerDrag();
    if (!edge || this.busy || !this.draft) return;
    event.preventDefault();
    const regions = this.layoutDraft.regions;
    const from = regions.findIndex(({ id }) => id === source);
    const anchor = regions.findIndex(({ id }) => id === row.dataset.layerId);
    if (from < 0 || anchor < 0 || anchor === from) return;
    // The layer list is front first. The document paints from back to front.
    const to = anchor - Number(from < anchor) + Number(edge === "before");
    if (from === to) return;
    const before = this.editorSnapshot();
    const [moved] = regions.splice(from, 1);
    regions.splice(to, 0, moved);
    this.rememberEditorEdit(before);
    this.renderSelection();
    this.updateButtons();
    this.paint();
  }

  editableRules(region) {
    region.rules = regionRules(region);
    delete region.rule;
    return region.rules;
  }

  editRegionRule(input) {
    const region = this.selectedRegion;
    const index = Number(input.closest("[data-rule-index]").dataset.ruleIndex);
    const rule = this.editableRules(region)[index];
    const field = input.dataset.regionRule;
    const property = input.dataset.effectValue;
    const animationField = input.dataset.ruleAnimation;
    if (animationField) {
      const current = rule.effects.animation;
      if (animationField === "mode") {
        rule.effects.animation = input.value ? { mode: input.value, period: current?.period ?? 2400,
          ...(input.value === "color" ? { color: current?.color ?? "#FFAA42" } : {}) } : null;
        this.renderSelection();
        this.root.querySelector(`[data-rule-index="${index}"] [data-rule-animation="mode"]`)?.focus({ preventScroll: true });
      } else if (current) {
        current[animationField] = animationField === "period" ? Number(input.value) : input.value;
      }
    } else if (property) {
      rule.effects[property] = ["hide", "scroll"].includes(property) ? input.value === "on" : input.value;
    } else if (field === "source") {
      if (input.value === "own") rule.entity = "";
      else delete rule.entity;
    } else if (field === "add-effect") {
      if (!input.value) return;
      rule.effects[input.value] = defaultRuleValue(region, input.value);
    } else if (input.hasAttribute("data-effect-original")) {
      rule.effects.tint = input.checked ? null : defaultRuleValue(region, "tint");
    } else {
      rule[field] = input.value;
    }
    if (field === "entity") {
      const id = input.value.trim();
      const list = input.closest("[data-rule-index]").querySelector("datalist[id^='element-rule-state-']");
      if (list) list.innerHTML = stateOptions(id, this._hass?.states?.[id], escape);
    }
    if (["source", "add-effect"].includes(field) || input.hasAttribute("data-effect-original")) {
      this.renderSelection();
      const focus = field === "source" && Object.hasOwn(rule, "entity") ? '[data-region-rule="entity"]' :
        field === "add-effect" ? `[data-effect-value="${input.value}"], [data-rule-animation="mode"]` :
          field === "source" ? '[data-region-rule="source"]' : "[data-effect-original]";
      this.root.querySelector(`[data-rule-index="${index}"]`)?.querySelector(focus)?.focus();
    }
  }

  changeRegionRules(action, button, key) {
    const region = this.selectedRegion;
    if (!region) return;
    const rules = regionRules(region);
    let index = Number(button.closest("[data-rule-index]")?.dataset.ruleIndex);
    if (action === "region-rule-preset-save") {
      this.rulePreset = copy(rules);
      try { localStorage.setItem("tc002-rule-preset", JSON.stringify(this.rulePreset)); }
      catch { this.notice(tr("Regelvorgabe ist für diese Sitzung verfügbar.")); }
      this.renderSelection();
      return;
    }
    const before = this.editorSnapshot();
    if (action === "region-rule-preset-load") {
      const compatible = copyRules(this.rulePreset, region).slice(0, maxRules - rules.length);
      if (!compatible.length) {
        this.notice(tr("Diese Regelvorgabe enthält keine passenden Änderungen für das Element."), true);
        return;
      }
      index = rules.length;
      rules.push(...compatible);
    } else if (action === "region-rule-add" && rules.length < maxRules) {
      index = rules.length;
      rules.push(newRegionRule(region, this._hass?.states[region.entity]?.state));
    } else if (action === "region-rule-copy" && rules.length < maxRules) {
      rules.splice(index + 1, 0, copy(rules[index]));
      index++;
    } else if (action === "region-rule-up" || action === "region-rule-down") {
      const target = index + (action === "region-rule-up" ? -1 : 1);
      if (!rules[index] || !rules[target]) return;
      [rules[target], rules[index]] = [rules[index], rules[target]];
      index = target;
    } else if (action === "region-rule-remove") rules.splice(index, 1);
    else if (action === "region-rule-effect-remove" && Object.keys(rules[index].effects).length > 1) delete rules[index].effects[key];
    else return;
    region.rules = rules;
    delete region.rule;
    this.rememberEditorEdit(before);
    this.renderSelection();
    this.updateButtons();
    const rows = this.root.querySelectorAll("[data-rule-index]");
    const row = rows[Math.min(index, rows.length - 1)];
    const move = action === "region-rule-up" || action === "region-rule-down";
    const focus = (move && row?.querySelector(`[data-action="${action}"]:not(:disabled)`)) ||
      row?.querySelector('[data-region-rule="threshold"]') ||
      this.root.querySelector('[data-action="region-rule-add"]');
    focus?.focus();
  }

  paintRuleStatus(region) {
    const { trace, effects } = resolveRules(region, this._hass?.states || {});
    const labels = ruleActions[region.type];
    this.root.querySelectorAll("[data-region-rule-status]").forEach((badge, index) => {
      const { state, match, applied, overridden } = trace[index];
      const result = match === null ? tr("Bedingung offen") : match === false ? tr("Bedingung nicht erfüllt") :
        [applied.length && tr("Wirksam: {0}", applied.map((key) => labels[key]).join(", ")),
          overridden.length && tr("Übersteuert: {0}", overridden.map((key) => labels[key]).join(", "))].filter(Boolean).join(" · ");
      const label = [state, result].filter(Boolean).join(" · ");
      if (badge.textContent !== label) badge.textContent = label;
      badge.classList.toggle("rule-active", applied.length > 0);
    });
    const source = this.root.querySelector("[data-icon-color-source]");
    if (source) {
      const index = trace.findIndex((row) => row.applied.includes("tint"));
      const tint = Object.hasOwn(effects, "tint") ? effects.tint : region.tint;
      const label = tr("Aktuell · {0} · {1}", tint || tr("Originalfarben"), index < 0 ? tr("Grundeinstellung") : tr("Regel ") + (index + 1));
      if (source.textContent !== label) source.textContent = label;
    }
  }

  renderSelection() {
    const layers = this.root.getElementById("layers");
    if (!layers) return;
    const aside = this.root.getElementById("inspector");
    const region = this.selectedRegion;
    this.renderLayers(layers, region);
    aside.hidden = !region;
    if (!region) {
      this.renderBoxes();
      return;
    }
    const geometryOpen = aside.dataset.region === region.id && aside.querySelector('[data-editor-geometry]')?.open;
    const sourceOpen = aside.dataset.region === region.id && aside.querySelector('[data-editor-source-id]')?.open;
    const gradientOpen = aside.dataset.region === region.id && aside.querySelector('[data-editor-gradient]')?.open;
    const rangeOpen = aside.dataset.region === region.id && aside.querySelector('[data-bar-range]')?.open;
    aside.dataset.region = region.id;
    const number = (label, name, value) => `<label>${label}<input data-field="${name}" type="number" value="${value}" step="any"></label>`;
    const color = (label, field) => editorColorField(label, region[field] ?? "#FFFFFF", `data-field="${field}"`, escape);
    const option = (value, label, field) => `<option value="${value}" ${region[field] === value ? "selected" : ""}>${label}</option>`;
    const alignment = (field, legend, options) => `<fieldset class="align-modes"><legend>${legend}</legend>
      ${options.map(([value, name, icon, fallback]) => `<label title="${name}"><input type="radio" name="layer-${field}" data-field="${field}"
          value="${value}" ${(region[field] ?? "center") === value ? "checked" : ""}><span>${uiIcon(icon, fallback)}<span class="sr-only">${name}</span></span></label>`).join("")}
    </fieldset>`;
    const horizontal = alignment("align", region.type === "icon" ? "Horizontal" : tr("Ausrichtung"), [
      ["start", tr("Links"), "format-align-left", "⇤"], ["center", tr("Zentriert"), "format-align-center", "↔"],
      ["end", tr("Rechts"), "format-align-right", "⇥"],
    ]);
    const decimalOptions = [null, 0, 1, 2, 3, 4, 5, 6].map((value) =>
      `<option value="${value ?? ""}" ${(region.decimals ?? null) === value ? "selected" : ""}>${value ?? tr("Automatisch")}</option>`).join("");
    aside.innerHTML = `<div class="surface-header inspector-heading"><span class="inspector-symbol">${uiIcon(...layerIcons[region.type])}</span>
      <h2 id="editor-inspector-title" tabindex="-1">${elementNames[region.type]}</h2>
      <button class="with-icon compact-editor-jumps" data-action="editor-jump-preview">
        ${uiIcon("eye-outline", "◉")} ${tr("Vorschau")}</button></div><div class="form studio-inspector-form">
      <div class="editor-source-control"><button class="editor-source-tile" type="button" data-action="editor-source-open"
        aria-haspopup="dialog" aria-describedby="editor-element-reading">
        ${uiIcon("pulse", "∿")}<span><small>${["icon", "line"].includes(region.type) ? tr("Messwert für Regeln") : tr("Datenquelle")}</small>
          <strong data-source-name></strong></span>${uiIcon("chevron-right", "›")}</button>
        <small id="editor-element-reading" class="editor-source-value" data-element-reading role="status" hidden></small>
        <details class="editor-source-id" data-editor-source-id ${sourceOpen ? "open" : ""}><summary>${tr("Entitäts-ID eingeben")}</summary>
          <label class="sr-only" for="editor-entity-id">${tr("Home-Assistant-Entitäts-ID")}</label><input id="editor-entity-id" data-field="entity"
            maxlength="255" spellcheck="false" autocomplete="off" placeholder="sensor.…" value="${escape(region.entity)}"></details></div>
      ${region.type === "icon" ? `<div class="pair"><strong>${escape(region.bitmap.name)}</strong>
        <button data-action="icon-open" data-key="${escape(region.id)}">${tr("Icon wechseln")}</button></div>
        <label>${tr("Icon-Grösse")}<select data-field="icon_size">${[0, ...iconSizes].map((size) =>
          `<option value="${size}" ${(region.icon_size || 0) === size ? "selected" : ""}>${size ? size + " px" : tr("In Rahmen einpassen")}</option>`).join("")}
        </select></label>
        <div class="icon-alignment" role="group" aria-label="${tr("Icon-Ausrichtung")}">${horizontal}${alignment("valign", tr("Vertikal"), [
          ["start", tr("Oben"), "format-vertical-align-top", "↑"], ["center", tr("Mittig"), "format-vertical-align-center", "↕"],
          ["end", tr("Unten"), "format-vertical-align-bottom", "↓"],
        ])}</div>
        <label>${tr("Icon-Farbmodus")}<select data-icon-tint-mode>
          <option value="original" ${region.tint ? "" : "selected"}>${tr("Originalfarben")}</option>
          <option value="tint" ${region.tint ? "selected" : ""}>${tr("Eigene Farbe")}</option></select></label>
        ${region.tint ? color(tr("Grundfarbe"), "tint") : ""}<small data-icon-color-source></small>` : ""}
      ${region.type === "text" ? `<label><span data-text-label>${region.entity ? tr("Präfix (optional)") : tr("Fester Text")}</span><input data-field="text" maxlength="120" value="${escape(region.text)}"></label>
        <div class="form entity-format" ${region.entity ? "" : "hidden"}>
          <label>${tr("Dezimalstellen")}<select data-field="decimals">${decimalOptions}</select></label>
          ${textUnitFields(region, "data-field", escape)}</div>
        <h3 class="form-divider">${tr("Darstellung")}</h3>
        <button type="button" data-action="font-open" class="font-trigger" aria-label="${tr("Pixelschrift wählen · {0}", escape(fontNames[region.font]))}">
          <canvas data-current-font width="52" height="16" aria-hidden="true"></canvas>
          <span><small>${tr("Pixelschrift")}</small><strong>${escape(fontNames[region.font])}</strong></span>${uiIcon("chevron-right", "›")}</button>
        ${horizontal}
        <label class="check"><input type="checkbox" data-field="fit_text" ${region.fit_text ? "checked" : ""}> ${tr("Schrift bei Überlänge verkleinern")}</label>
        <div class="inline">${color(region.gradient?.enabled ? tr("Grundfarbe") : tr("Textfarbe"), "color")}${region.animation ?
          `<small>${tr("Animierter Text bleibt an seiner Position.")}</small>` : rasterFonts[region.font] ?
          `<small>${tr("Grosse Schrift für kurze Werte · statische Anzeige")}</small>` :
          `<label class="check"><input type="checkbox" data-field="scroll" ${region.scroll ? "checked" : ""}> ${tr("Lauftext bei Überlänge")}</label>`}</div>`
        : region.type === "bar" ? `<details class="studio-details" data-bar-range ${region.entity ? "" : "hidden"} ${rangeOpen ? "open" : ""}>
          <summary>${uiIcon("tune-variant", "↔")} ${tr("Wertebereich")}</summary><div class="pair">${number("Minimum", "min", region.min)}${number("Maximum", "max", region.max)}</div></details>
          <label data-bar-fixed ${region.entity ? "hidden" : ""}>${tr("Fester Wert in %")}<input type="number" data-field="fixed" min="0" max="100" step="1" value="${region.fixed ?? ""}"></label>
          <div class="pair">${color(tr("Füllfarbe"), "color")}${region.background || region.background_gradient?.enabled ||
            region.background_animation ? "" : color(tr("Spurfarbe"), "track")}</div>` : ""}
      ${region.type === "chart" ? chartFields(region, escape) : ""}
      ${["text", "bar", "chart"].includes(region.type) ?
        readingFields(region, this._hass?.states?.[region.entity], escape) : ""}
      ${region.type === "text" && !region.animation && !rasterFonts[region.font] ? scrollFields(region, escape) : ""}
      ${region.type === "line" ? `<div class="inline">${!region.background && !region.background_gradient?.enabled &&
        !region.background_animation ? color(tr("Linienfarbe"), "color") : ""}
        <button class="with-icon" data-action="line-rotate">${uiIcon("rotate-right", "↻")} ${tr("Richtung wechseln")}</button></div>` : ""}
      ${["text", "icon"].includes(region.type) ? animationFields(region.animation, "foreground", escape) : ""}
      ${region.type === "icon" && region.animation && region.bitmap.frames ?
        `<small>${tr("Für diesen Effekt wird das Standbild des Icons verwendet.")}</small>` : ""}
      ${["text", "bar", "chart"].includes(region.type) ? `<details class="studio-details" data-editor-gradient ${gradientOpen ? "open" : ""}>
        <summary>${uiIcon("gradient-horizontal", "▰")} ${tr("Farbverlauf")}${region.gradient?.enabled ? ` <span class="studio-detail-active">${tr("Aktiv")}</span>` : ""}</summary>
        ${gradientFields(region, escape)}</details>` : ""}
      ${backgroundMode(region, "element", region.type === "line" ? tr("Linienfläche") : undefined) + backgroundOptions(region, "element", escape)}
      <details class="region-geometry studio-geometry" data-editor-geometry ${geometryOpen ? "open" : ""}>
        <summary>${uiIcon("crop-free", "⊞")} ${tr("Exakte Position und Grösse")}</summary>
        <div class="quad">${region.box.map((value, index) => `<label>${["X", "Y", tr("Breite"), tr("Höhe")][index]}
        <input type="number" data-box="${index}" value="${value}" min="${index > 1 ? 1 : 0}"></label>`).join("")}</div></details>
      ${rasterFonts[region.font] ? '<small class="large-font-fit" data-large-font-fit hidden></small>' : ""}
      ${regionRuleForm(region, escape, this.rulePreset.length > 0, this._hass?.states || {})}</div>`;
    const fontPreview = aside.querySelector("[data-current-font]");
    if (fontPreview) paintFontExample(fontPreview, region.font);
    this.renderSelectedReading();
    updateEntityFields(aside, this._hass?.states || {});
    this.renderBoxes();
    this.scheduleChartPreview();
  }

  changeGradient(action, input) {
    const target = input.closest("[data-gradient-target]").dataset.gradientTarget;
    const scope = target === "app" ? this.layoutDraft : this.selectedRegion;
    const property = target === "value" ? "gradient" : "background_gradient";
    if (!scope) return;
    const before = this.editorSnapshot();
    if (action === "gradient-enable") {
      const history = this.chartPreview.get(regionChartKey(scope))?.data;
      scope.gradient ??= defaultGradient(scope, history);
      scope.gradient.enabled = input.checked;
    } else if (action === "gradient-add") {
      const points = gradientStops(scope[property]);
      if (!points || points.length !== 2) return;
      const middle = points[0].value + (points[1].value - points[0].value) / 2;
      if (middle <= points[0].value || middle >= points[1].value) return;
      scope[property].stops = [points[0], { value: middle, color: target === "value" ? "#FFD166" : "#242A51" }, points[1]];
    } else if (action === "gradient-remove") {
      if (scope[property]?.stops.length !== 3) return;
      const index = Number(input.closest("[data-gradient-index]").dataset.gradientIndex);
      scope[property].stops.splice(index, 1);
    }
    this.rememberEditorEdit(before);
    this.renderBackgroundOptions(target);
    this.updateButtons();
    const focus = action === "gradient-add" ? '[data-gradient-index="1"] input[type="number"]' :
      action === "gradient-remove" ? '[data-action="gradient-add"]' : "[data-gradient-enable]";
    this.root.querySelector(`[data-gradient-target="${target}"]`)?.querySelector(focus)?.focus({ preventScroll: true });
    this.paint();
  }

  renderBackgroundOptions(target) {
    if (target === "app") {
      this.root.querySelector("[data-app-background-options]").innerHTML = backgroundOptions(this.layoutDraft, "app", escape);
    } else this.renderSelection();
  }

  changeBackgroundMode(input) {
    const target = input.dataset.backgroundMode;
    const scope = target === "app" ? this.layoutDraft : this.selectedRegion;
    if (!scope) return;
    const before = this.editorSnapshot();
    const mode = input.value;
    if (mode === "gradient" && !scope.background_gradient) {
      const base = scope.background || scope.track;
      const start = base && base.toLowerCase() !== "#000000" ? base : "#585858";
      const end = start.toLowerCase() === "#226877" ? "#303F89" : "#226877";
      scope.background_gradient = { direction: "horizontal", stops: [
        { value: 0, color: start }, { value: 100, color: end },
      ] };
    }
    if (mode === "none") delete scope.background;
    else scope.background ??= scope.type === "line" ? scope.color : scope.track || "#202020";
    if (scope.background_gradient) scope.background_gradient.enabled = mode === "gradient";
    const effect = scope.background_animation?.mode;
    if ((mode === "none" && effect !== "rainbow") || (effect === "gradient" && mode !== "gradient")) {
      delete scope.background_animation;
    }
    this.rememberEditorEdit(before);
    this.renderBackgroundOptions(target);
    this.updateButtons();
    this.root.querySelector(`[data-background-mode="${target}"]`)?.focus({ preventScroll: true });
  }

  changeAnimation(input) {
    const target = input.closest("[data-animation-target]").dataset.animationTarget;
    const scope = target === "app" ? this.layoutDraft : this.selectedRegion;
    if (!scope) return;
    const key = target === "foreground" ? "animation" : "background_animation";
    const before = this.editorSnapshot();
    const field = input.dataset.animationField;
    if (field === "mode") {
      const mode = input.value;
      if (mode) {
        const previous = scope[key];
        scope[key] = { mode, period: previous?.period ?? 2400,
          ...(["color", "blend"].includes(mode) ? { color: previous?.color ?? "#FFAA42" } : {}),
          ...(mode === "rainbow" ? { direction: previous?.direction ?? "right" } : {}) };
        if (key === "background_animation" && mode !== "rainbow" && !scope.background && !scope.background_gradient?.enabled) {
          scope.background = scope.type === "line" ? scope.color : "#226877";
        }
      } else delete scope[key];
      this.renderBackgroundOptions(target);
      this.root.querySelector(`[data-animation-target="${target}"] [data-animation-field="mode"]`)?.focus({ preventScroll: true });
    } else if (scope[key]) {
      scope[key][field] = field === "period" ? Number(input.value) : input.value;
    }
    this.rememberEditorEdit(before, input.type === "color" && this.root.activeElement === input ? input : null);
    this.updateButtons();
    this.paint();
  }

  paintGradients() {
    for (const area of this.root.querySelectorAll("[data-gradient-target]")) {
      const preview = area.querySelector("[data-gradient-preview]");
      if (!preview) continue;
      const target = area.dataset.gradientTarget;
      const scope = target === "app" ? this.layoutDraft : this.selectedRegion;
      const gradient = target === "value" ? scope?.gradient : scope?.background_gradient;
      const css = gradientPreview(gradient, target !== "value");
      if (preview.dataset.preview !== css) {
        preview.dataset.preview = css;
        preview.style.backgroundImage = css;
      }
      area.querySelector("[data-gradient-error]").hidden = Boolean(css);
      const add = area.querySelector('[data-action="gradient-add"]');
      if (add) add.disabled = this.busy || !css || this.data.apps[this.key]?.operation === "delete";
    }
  }

  showFontPicker() {
    const region = this.selectedRegion;
    if (region?.type !== "text") return;
    const featured = new Set(fontGroups.flatMap(([, fonts]) => fonts));
    const tiles = (fonts) => `<div class="font-grid">${fonts.map((font) => `<button data-action="font-select"
      class="font-tile" data-key="${font}" aria-pressed="${font === region.font}">
        <canvas data-font-sample="${font}" width="52" height="16" aria-hidden="true"></canvas>
        <span>${escape(fontNames[font])}</span></button>`).join("")}</div>`;
    this.showLayoutDialog(`<div class="layout-dialog-body font-library"><div class="section-heading"><h2 id="dialog-title">${tr("Pixelschrift wählen")}</h2>
      ${iconButton("font-close", "close", tr("Schliessen"), "×")}</div>
      <p id="dialog-description" class="muted">${tr("Die grossen Chunky-Schriften eignen sich für kurze, statische Werte.")}</p>
      ${fontGroups.map(([label, fonts]) => `<section><h3>${label}</h3>${tiles(fonts)}</section>`).join("")}
      <details><summary>${tr("Weitere AWTRIX-Schriften")}</summary>${tiles(Object.keys(fontNames).filter((name) => !featured.has(name)))}</details>
      </div>`);
    for (const canvas of this.root.querySelectorAll("[data-font-sample]")) paintFontExample(canvas, canvas.dataset.fontSample);
  }

  renderBoxes() {
    const boxes = this.root.getElementById("boxes");
    if (!boxes) return;
    const fontFit = this.root.querySelector("[data-large-font-fit]");
    if (fontFit && this.selectedRegion) {
      const capHeight = Number(this.selectedRegion.font.split("-").at(-1));
      fontFit.hidden = this.selectedRegion.box[3] >= capHeight;
      if (this.selectedRegion.fit_text) fontFit.hidden = true;
      if (!fontFit.hidden) fontFit.textContent = tr("Grossbuchstaben brauchen {0} px Höhe.", capHeight);
    }
    boxes.innerHTML = this.layoutDraft.regions.map(({ id, box: [x, y, w, h] }) => {
      const selected = id === this.selected;
      return `<div class="box${selected ? " selected" : ""}" data-region="${id}"
        style="left:${x/WIDTH*100}%;top:${y/HEIGHT*100}%;width:${w/WIDTH*100}%;height:${h/HEIGHT*100}%">
        ${selected ? handles.map(([edge, left, top]) => `<span class="handle" data-edge="${edge}" style="left:${left}%;top:${top}%"></span>`).join("") : ""}</div>`;
    }).join("");
    this.paint();
  }

  scheduleChartPreview() {
    clearTimeout(this.chartPreviewTimer);
    this.chartPreviewTimer = setTimeout(() => this.loadChartPreview(), 200);
  }

  async loadChartPreview() {
    if (!this._hass || !this.isConnected || document.hidden || this.chartLoading) return;
    const layoutPreview = this.root.getElementById("layout-preview");
    const current = layoutPreview && this.layoutShare?.prepared && this.root.getElementById("panel-dialog").open
      ? this.layoutImportPage(layoutDocument(this.layoutShare.prepared)) : this.page === "editor" ? this.layoutDraft :
        this.page === "warnings" && this.warningDraft && this.root.getElementById("warning-preview")
          ? notificationDocument(this.warningDraft) :
        this.page === "overview" ? { regions: Object.values(this.data.apps).flatMap((item) =>
          (item.published || item.draft)?.regions || []) } : null;
    const now = Date.now();
    const keys = Array.from(chartQueries(current)).slice(0, 48);
    const missing = keys.filter(([key]) => (this.chartPreview.get(key)?.expires || 0) <= now).slice(0, 16);
    if (!missing.length) return;
    this.chartLoading = true;
    let result = {};
    try {
      result = await this.call("chart_preview", { queries: missing.map(([, query]) => query) });
    } catch {
      // Treat a failed request as unavailable and retry on the normal refresh.
    } finally {
      for (const [key] of missing) {
        const data = result[key] || { status: "unavailable", values: [] };
        this.chartPreview.delete(key);
        this.chartPreview.set(key, { data, expires: Date.now() + (data.status === "unavailable" ? 15000 : 60000) });
      }
      while (this.chartPreview.size > 64) this.chartPreview.delete(this.chartPreview.keys().next().value);
      this.chartLoading = false;
      this.paint();
      if (this.page === "overview") this.paintAppThumbnails();
      if (this.isConnected) this.scheduleChartPreview();
    }
  }

  paintKitchenTimer() {
    const countdown = this.root.getElementById("kitchen-countdown");
    const end = this.data.kitchen_timer?.until;
    if (!countdown || !Number.isFinite(end)) return;
    const seconds = Math.max(0, Math.ceil(end - Date.now() / 1000));
    const remaining = `${String(Math.floor(seconds / 60)).padStart(2, "0")}:${String(seconds % 60).padStart(2, "0")}`;
    if (countdown.textContent !== remaining) countdown.textContent = remaining;
  }

  paint() {
    if (this.page === "controls") this.paintKitchenTimer();
    if (this.iconPicked?.frames && !document.hidden) this.paintIconSamples(performance.now() - this.iconPreviewStart);
    const imported = this.root.getElementById("layout-preview");
    if (imported && this.layoutShare?.prepared && this.root.getElementById("panel-dialog").open && !document.hidden) {
      const { prepared, sample } = this.layoutShare;
      const states = this._hass?.states || {};
      const readings = sample ? { ...sample.states } : states;
      if (sample) {
        for (const entity of prepared.choices) if (entity && states[entity]) readings[entity] = states[entity];
      }
      drawDraft(imported, this.layoutImportPage(sample?.document || layoutDocument(prepared)), readings,
        performance.now(), this.data.scroll, this.layoutScroll,
        sample?.series.size ? new Map([...this.chartPreview, ...sample.series]) : this.chartPreview, this.data.display_colors);
      this.paintLayoutMapping();
    }
    const canvas = this.root.getElementById("preview");
    if (canvas && this.draft && !document.hidden) {
      drawDraft(canvas, this.styledLayout(this.layoutDraft, this.draft.palette), this._hass?.states || {}, performance.now(), this.data.scroll, this.scrollStarts, this.chartPreview,
        this.data.display_colors);
      const chart = this.root.querySelector("[data-chart-status]");
      if (chart) {
        const region = this.selectedRegion;
        const label = chartStatus(region, this.chartPreview.get(regionChartKey(region))?.data);
        if (chart.textContent !== label) chart.textContent = label;
      }
      const region = this.selectedRegion;
      if (region) this.paintRuleStatus(region);
      this.paintGradients();
    }
    const warning = this.warningDraft;
    const preview = this.root.getElementById("warning-preview");
    if (preview && warning && !document.hidden) {
      drawDraft(preview, notificationDocument(warning), this._hass?.states || {}, performance.now(),
        this.data.scroll, this.warningScroll, this.chartPreview, this.data.display_colors);
    }
  }

  onInput(event) {
    const input = event.target;
    if (this.busy) return;
    if (input.hasAttribute("data-entity-input")) updateEntityFields(this.root, this._hass?.states || {});
    if (input.id === "palette-existing") {
      const dialog = this.root.getElementById("panel-dialog");
      const palette = this.data.palettes?.[input.value];
      dialog.querySelector("[data-palette-name]").value = input.value;
      for (const item of dialog.querySelectorAll("[data-palette-color]")) {
        if (palette) item.value = palette[item.dataset.paletteColor];
      }
      dialog.querySelector('[data-action="app-palette-delete"]').disabled = !palette;
      return;
    }
    if (input.dataset.indicatorField) {
      this.editIndicator(input);
      return;
    }
    if (input.dataset.indicatorRuleField || input.hasAttribute("data-indicator-mode")) {
      this.editIndicatorRule(input);
      return;
    }
    if (input.id === "workspace-query") {
      this.renderWorkspaceSearch();
      return;
    }
    if (input.id === "editor-source-query" || input.id === "entity-picker-filter") {
      this.renderSourcePicker();
      return;
    }
    if (input.id === "app-query") {
      this.appQuery = input.value;
      this.filterOverviewApps();
      return;
    }
    if (input.id === "template-query") {
      filterTemplates(input.closest(".template-gallery"), input.value);
      return;
    }
    if (input.hasAttribute("data-app-setting")) {
      this.editAppConfig(input);
      return;
    }
    if (input.id === "icon-filter") {
      if (this.iconSearch && this.iconSearch.term !== input.value.trim()) this.resetOnlineIcons();
      this.iconPageLimit = 28;
      this.renderLocalIcons();
      return;
    }
    if (input.dataset.backupReference) {
      this.restoreChoices[input.dataset.backupReference] = input.value.trim();
      this.renderBackup();
      return;
    }
    if (input.dataset.layoutBinding !== undefined && this.layoutShare?.prepared) {
      this.layoutShare.prepared.choices[Number(input.dataset.layoutBinding)] = input.value.trim();
      this.updateLayoutSample();
      this.paint();
      this.scheduleChartPreview();
      return;
    }
    if (input.matches("[data-input-action], [data-input-target]")) {
      this.editInput(input);
      return;
    }
    if (input.matches("[data-warning], [data-warning-part], [data-channel-mode], [data-window-field], [data-window-day]")) {
      this.onWarningInput(input);
      return;
    }
    if (input.dataset.appDuration) {
      const key = input.dataset.appDuration;
      const value = input.value;
      if (value !== "" && Number(value) === this.appDuration(key)) this.durationEdits.delete(key);
      else this.durationEdits.set(key, { value, revision: this.durationEdits.get(key)?.revision ?? this.data.apps[key].revision });
      for (const button of this.root.querySelectorAll('[data-action="rotation-duration"]')) {
        if (button.dataset.key === key) {
          button.hidden = !this.durationEdits.has(key);
          button.disabled = !input.validity.valid || value === "";
        }
      }
      return;
    }
    if (input.hasAttribute("data-manual-brightness")) {
      this.manualBrightness = input.valueAsNumber;
      this.renderDisplayControls();
      return;
    }
    if (input.hasAttribute("data-dashboard-volume")) {
      this.volumeDraft = input.valueAsNumber;
      this.renderVolume();
      return;
    }
    if (input.closest("#app-times") && this.appTimes) {
      if (input.dataset.appVisibilityField) {
        this.editAppVisibility(input);
        return;
      }
      const rule = this.appTimes.rules.find(({ id }) => id === input.closest("[data-rule-id]")?.dataset.ruleId);
      if (!rule) return;
      if (input.dataset.weekday !== undefined) {
        rule.days = Array.from(input.closest("fieldset").querySelectorAll("[data-weekday]:checked"), (day) => Number(day.dataset.weekday));
      } else rule[input.dataset.planField] = input.value;
      return;
    }
    if (input.matches("[data-sensor], [data-plan-field], [data-weekday], [data-power-control]")) {
      this.onPlanInput(input);
      return;
    }
    if (input.dataset.timing) {
      this.timingDraft = { ...this.timingDraft, [input.dataset.timing]: input.value };
      this.renderRotationData();
      return;
    }
    if (!this.draft) return;
    if (input.hasAttribute("data-editor-page")) {
      this.selectEditorPage(Number(input.value));
      return;
    }
    if (input.hasAttribute("data-zoom")) {
      this.zoom = Number(input.value);
      this.root.getElementById("grid").style.width = `${this.zoom}%`;
      return;
    }
    if (input.hasAttribute("data-gradient-enable")) {
      this.changeGradient("gradient-enable", input);
      return;
    }
    if (input.dataset.backgroundMode) {
      this.changeBackgroundMode(input);
      this.paint();
      return;
    }
    if (input.dataset.animationField) {
      this.changeAnimation(input);
      return;
    }
    const before = this.editorSnapshot();
    const group = this.root.activeElement === input && ["text", "number", "color"].includes(input.type) ? input : null;
    if (input.hasAttribute("data-duration-rule-toggle")) {
      if (input.checked) this.draft.duration_when = { entity: "", operator: "equals", threshold: "on", seconds: 15 };
      else delete this.draft.duration_when;
      this.renderWorkspace();
      this.root.querySelector("[data-duration-rule-toggle]")?.focus();
    } else if (input.dataset.durationRule) {
      this.draft.duration_when[input.dataset.durationRule] = input.type === "number" ? input.valueAsNumber : input.value;
    } else if (input.dataset.pageField) this.layoutDraft[input.dataset.pageField] = input.value;
    else if (input.dataset.doc) this.draft[input.dataset.doc] = input.type === "number" ? input.valueAsNumber : input.value;
    else if (input.dataset.gradientField) {
      const target = input.closest("[data-gradient-target]").dataset.gradientTarget;
      const scope = target === "app" ? this.layoutDraft : this.selectedRegion;
      const gradient = target === "value" ? scope?.gradient : scope?.background_gradient;
      if (!gradient) return;
      const field = input.dataset.gradientField;
      if (field === "direction") gradient.direction = input.value;
      else {
        const index = Number(input.closest("[data-gradient-index]").dataset.gradientIndex);
        gradient.stops[index][field] = field === "value" ? input.valueAsNumber : input.value;
      }
    }
    else if (input.dataset.field && this.selectedRegion) {
      if (input.dataset.field === "decimals") this.selectedRegion.decimals = input.value === "" ? null : Number(input.value);
      else if (input.dataset.field === "window") this.selectedRegion.window = Number(input.value);
      else if (input.dataset.field === "icon_size") {
        resizeIconRegion(this.selectedRegion, Number(input.value));
        this.root.querySelectorAll("[data-box]").forEach((field, index) => { field.value = this.selectedRegion.box[index]; });
        this.renderBoxes();
      }
      else if (["fixed", "scroll_speed", "scroll_hold"].includes(input.dataset.field) && input.value === "") {
        delete this.selectedRegion[input.dataset.field];
      }
      else this.selectedRegion[input.dataset.field] = input.type === "number" ? input.valueAsNumber
          : input.type === "checkbox" ? input.checked : input.value;
      const layer = this.root.querySelector("#layers button[aria-current]");
      layer.title = this.selectedRegion.entity || elementNames[this.selectedRegion.type];
      const label = layer.querySelector(".layer-name");
      label.title = label.textContent = layerTitle(this.selectedRegion, this._hass?.states);
      if (input.dataset.field === "entity") {
        if (this.warningLayout && this.selectedRegion.id === "reading") this.warningLayout.followsTrigger = false;
        this.renderSelectedReading();
        const field = this.root.querySelector('[data-field="attribute"]');
        if (field) {
          delete this.selectedRegion.attribute;
          field.innerHTML = attributeOptions(this._hass?.states?.[input.value]?.attributes, "", escape);
        }
      }
      if (["entity", "attribute", "summary", "secondary_entity", "window", "bar_gap", "bar_width", "chart_type"].includes(input.dataset.field)) this.scheduleChartPreview();
      if (input.dataset.field === "entity" && this.selectedRegion.type === "text") {
        this.root.querySelector(".entity-format").hidden = !input.value;
        this.root.querySelector("[data-text-label]").textContent = input.value ? tr("Präfix (optional)") : tr("Fester Text");
      }
      if (["show_unit", "unit_source"].includes(input.dataset.field)) syncTextUnitFields(this.root, this.selectedRegion);
      if (input.dataset.field === "entity" && this.selectedRegion.type === "bar") {
        this.root.querySelector("[data-bar-range]").hidden = !input.value;
        this.root.querySelector("[data-bar-fixed]").hidden = Boolean(input.value);
      }
      if (this.selectedRegion.type === "chart") {
        if (input.dataset.field === "scale" || input.dataset.field === "chart_type") {
          if (input.dataset.field === "scale") {
            this.selectedRegion.min ??= 0;
            this.selectedRegion.max ??= 100;
          }
          this.renderSelection();
          this.root.querySelector(`[data-field="${input.dataset.field}"]`).focus();
        }
        if (["entity", "window"].includes(input.dataset.field)) this.scheduleChartPreview();
      }
    } else if (input.hasAttribute("data-icon-tint-mode") && this.selectedRegion) {
      this.selectedRegion.tint = input.value === "tint" ? "#FFFFFF" : null;
      this.renderSelection();
      this.root.querySelector("[data-icon-tint-mode]")?.focus();
    } else if (input.closest("[data-rule-index]") && this.selectedRegion) {
      this.editRegionRule(input);
    } else if (input.dataset.box !== undefined && Number.isInteger(input.valueAsNumber)) {
      const limits = [WIDTH, HEIGHT];
      const index = Number(input.dataset.box);
      const box = this.selectedRegion.box;
      const opposite = (index + 2) % 4;
      box[index] = clamp(input.valueAsNumber, index > 1 ? 1 : 0, limits[index % 2] - box[opposite]);
      input.value = box[index];
      if (this.selectedRegion.type === "line") this.renderLayers(this.root.getElementById("layers"), this.selectedRegion);
      this.renderBoxes();
    } else return;
    this.rememberEditorEdit(before, group);
    this.updateButtons();
    this.paint();
  }

  onWarningInput(input) {
    const draft = this.warningDraft;
    if (!draft) return;
    this.warningDirty = true;
    const part = input.dataset.warningPart;
    if (part) {
      const index = Number(input.closest("[data-warning-condition]").dataset.warningCondition);
      draft.conditions[index][part] = input.value.trim();
      if (part === "operator") {
        this.renderWarnings(true);
        this.root.querySelector(`[data-warning-condition="${index}"] [data-warning-part="operator"]`)?.focus();
      } else if (part === "entity") {
        const row = draft.conditions[index];
        this.root.getElementById(`warning-state-${index}`).innerHTML = row.operator === "equals" ?
          stateOptions(row.entity, this._hass?.states?.[row.entity], escape) : "";
        this.renderWarnings();
      } else this.renderWarnings();
      return;
    }
    if (input.dataset.channelMode) {
      const channel = input.dataset.channelMode;
      const timing = draft[channel];
      timing.mode = input.value;
      if (timing.mode === "scheduled" && !timing.windows.length) timing.windows.push(newNotificationWindow());
      this.renderWarnings(true);
      this.root.querySelector(`[data-channel-mode="${channel}"]:checked`)?.focus();
      return;
    }
    const field = input.dataset.warning;
    if (field) {
      draft[field] = field === "wake" ? input.value === "wake" :
        input.type === "number" ? input.valueAsNumber : input.type === "checkbox" ? input.checked : input.value;
      if (field === "end") this.root.getElementById("warning-duration").hidden = input.value !== "duration";
      if (field === "operator" && draft.operator === "equals") draft.clear_threshold = "";
      if (field === "entity") this.root.getElementById("warning-state-main").innerHTML = draft.operator === "equals" ?
        stateOptions(draft.entity.trim(), this._hass?.states?.[draft.entity.trim()], escape) : "";
      const rebuild = field === "sound" || field === "operator";
      this.renderWarnings(rebuild);
      if (rebuild) this.root.querySelector(`[data-warning="${field}"]`)?.focus();
      return;
    }
    const row = input.closest("[data-window-index]");
    const window = draft[row.dataset.channel].windows[Number(row.dataset.windowIndex)];
    if (input.dataset.windowField) window[input.dataset.windowField] = input.value;
    else {
      const day = Number(input.dataset.windowDay);
      window.days = input.checked ? [...new Set([...window.days, day])] : window.days.filter((value) => value !== day);
    }
    this.renderWarnings();
  }

  onEditorKey(event) {
    const modified = event.ctrlKey || event.metaKey;
    const key = event.key.toLowerCase();
    let historyAction;
    if (modified) {
      if (key === "z") historyAction = event.shiftKey ? "editor-redo" : "editor-undo";
      else if (key === "y" && !event.shiftKey) historyAction = "editor-redo";
    }
    const move = arrowMoves.get(event.key);
    const duplicate = modified && key === "d" && !event.shiftKey;
    if (!historyAction && !move && !duplicate && event.key !== "Delete") return;
    const region = this.selectedRegion;
    if (this.page !== "editor" || !this.draft || this.busy || this.drag || this.dragLayer ||
        this.data.apps[this.key]?.operation === "delete" || this.root.getElementById("panel-dialog").open ||
        event.defaultPrevented || event.isComposing || event.altKey ||
        event.target.closest("input, select, textarea, [contenteditable], [role='textbox']") || !event.target.closest(".editor")) return;
    if (historyAction) {
      event.preventDefault();
      if (!event.repeat) this.restoreEditorEdit(historyAction);
      return;
    }
    if (duplicate && region) {
      event.preventDefault();
      if (!event.repeat) this.changeLayer("layer-duplicate", region.id);
      return;
    }
    if (!region || modified || event.shiftKey) return;
    event.preventDefault();
    if (move) {
      if (!event.repeat) this.editorHistory.group = null;
      this.setSelectedBox(moveBox(region.box, ...move), event.key);
    } else if (!event.repeat) this.changeLayer("remove-region", region.id);
  }

  startDrag(event) {
    const target = event.target.closest("#boxes > [data-region]");
    if (!target || event.button !== 0 || this.busy || this.drag || this.data.apps[this.key]?.operation === "delete") return;
    const grid = this.root.getElementById("grid");
    const edge = event.target.dataset.edge || "";
    this.selected = target.dataset.region;
    this.drag = { edge, pointerId: event.pointerId, before: this.editorSnapshot(), box: [...this.selectedRegion.box],
      x: event.clientX, y: event.clientY, rect: grid.getBoundingClientRect() };
    grid.setPointerCapture(event.pointerId);
    this.renderSelection();
    this.updateButtons();
    grid.focus({ preventScroll: true });
    event.preventDefault();
  }

  moveDrag(event) {
    if (this.drag?.pointerId !== event.pointerId) return;
    const { edge, box: [x, y, w, h], rect } = this.drag;
    const dx = Math.round((event.clientX - this.drag.x) * WIDTH / rect.width);
    const dy = Math.round((event.clientY - this.drag.y) * HEIGHT / rect.height);
    let box;
    if (!edge) box = moveBox(this.drag.box, dx, dy);
    else {
      const left = edge.includes("w") ? clamp(x + dx, 0, x+w-1) : x;
      const top = edge.includes("n") ? clamp(y + dy, 0, y+h-1) : y;
      const right = edge.includes("e") ? clamp(x+w+dx, x+1, WIDTH) : x+w;
      const bottom = edge.includes("s") ? clamp(y+h+dy, y+1, HEIGHT) : y+h;
      box = [left, top, right-left, bottom-top];
    }
    this.setSelectedBox(box);
  }

  finishDrag(event) {
    if (this.drag?.pointerId !== event.pointerId) return;
    const { before } = this.drag;
    this.drag = null;
    this.rememberEditorEdit(before);
    this.updateButtons();
  }

  setSelectedBox(box, group = null) {
    if (box.every((value, index) => this.selectedRegion.box[index] === value)) return;
    const before = this.drag ? null : this.editorSnapshot();
    this.selectedRegion.box = box;
    this.root.querySelectorAll("[data-box]").forEach((input, index) => { input.value = box[index]; });
    if (before) this.rememberEditorEdit(before, group);
    else this.dirty = true;
    this.renderBoxes();
    this.updateButtons();
  }

  updateButtons() {
    if (!this.draft) return;
    const record = this.data.apps[this.key];
    const removing = record?.operation === "delete";
    const conflict = Boolean(this.key && this.hasStatus && (!record || (this.dirty && this.revision !== record.revision)));
    const title = this.root.getElementById("editor-app-title");
    let budget;
    if (title) {
      title.textContent = this.draft.name || tr("Unbenannte App");
      this.root.getElementById("editor-app-status").textContent = this.warningLayout ?
        (this.dirty ? tr("Benachrichtigung · Layout geändert") : tr("Benachrichtigung · Layout")) :
        this.dirty ? tr("Ungespeicherter Entwurf") :
        !record?.published ? tr("Entwurf gespeichert") :
        JSON.stringify(record.published) === JSON.stringify(record.draft) ? tr("App auf der Uhr veröffentlicht") : tr("Entwurf wartet auf Veröffentlichung");
      this.root.getElementById("editor-conflict").hidden = !conflict;
      if (conflict) {
        this.root.querySelector("[data-conflict-description]").textContent = record ? tr("Die App wurde in einer anderen Ansicht geändert.") :
          tr("Die App ist in Home Assistant nicht mehr vorhanden.");
        this.root.querySelector('[data-action="editor-conflict-reload"]').hidden = !record;
      }
      budget = this.updateEditorCanvas();
    }
    for (const field of this.root.querySelectorAll(":is(#preview-area, #editor-settings-area, #inspector) :is(input, select, button)")) {
      field.disabled = this.busy || removing || field.hasAttribute("data-editor-disabled");
    }
    for (const grip of this.root.querySelectorAll("[data-layer-grip]")) {
      grip.draggable = !this.busy && !removing && this.layoutDraft.regions.length > 1;
    }
    for (const button of this.root.querySelectorAll(":is(#workspace, #preview-area, #editor-settings-area) button")) {
      const action = button.dataset.action;
      const adds = action?.startsWith("add-") ? action.slice(4) : action === "icon-open" && !button.dataset.key ? "icon" : "";
      const duplicate = action === "layer-duplicate" || action === "editor-copy-layer";
      const region = action === "layer-duplicate" ? this.layoutDraft.regions.find((item) => item.id === button.dataset.key) : this.selectedRegion;
      const expected = duplicate ? region : adds ? { type: adds } : null;
      const limit = expected ? layoutBudget(this.layoutDraft, expected).reason : "";
      if (duplicate || adds) button.title = limit || (action === "editor-copy-layer" ? tr("Element duplizieren (Ctrl+D)") :
        (duplicate ? button.getAttribute("aria-label") : ""));
      if (action === "delete") button.querySelector("span").textContent = this.deleteLabel();
      if (action === "automation-id") {
        button.hidden = !this.data.apps[this.key]?.published;
        button.dataset.key = this.key || "";
      }
      button.disabled = this.busy || (removing && action !== "delete") || button.hasAttribute("data-editor-disabled") ||
        (action === "editor-undo" && !this.editorHistory.undo.length) ||
        (action === "editor-redo" && !this.editorHistory.redo.length) ||
        (conflict && ["save", "publish"].includes(action)) ||
        (budget?.reason && ["test", "save", "publish", "warning-layout-apply"].includes(action)) ||
        Boolean(limit) || (duplicate && !region) ||
        (["test", "publish"].includes(action) && !this.clockReady()) ||
        (action === "save" && !this.dirty) ||
        (["test", "publish", "warning-layout-apply"].includes(action) && !this.layoutDraft.regions.length);
    }
    const propertiesJump = this.root.querySelector('.editor-nav [data-action="editor-jump-properties"]');
    if (propertiesJump) propertiesJump.disabled = this.busy || !this.selectedRegion;
  }

  updateEditorCanvas() {
    const budget = layoutBudget(this.layoutDraft);
    this.root.getElementById("studio-layer-count").textContent = this.layoutDraft.regions.length;
    this.root.querySelector("[data-budget-areas]").textContent = tr("{0}/{1} Renderbereiche", budget.areas, budget.areaLimit);
    this.root.querySelector("[data-budget-areas]").title = budget.extraAreas ?
      tr("{0} zusätzliche Bereiche für Hintergründe", budget.extraAreas) : tr("Jedes Element belegt einen Renderbereich");
    this.root.querySelector("[data-budget-icons]").textContent = `${budget.icons}/${budget.iconLimit} Icons`;
    this.root.querySelector("[data-budget-scroll]").textContent = tr("{0}/{1} Lauftexte", budget.scrolling, budget.scrollLimit);
    const error = this.root.getElementById("editor-budget-error");
    error.hidden = !budget.reason;
    if (error.textContent !== budget.reason) error.textContent = budget.reason;
    const region = this.selectedRegion;
    const selection = this.root.getElementById("editor-selection-bar");
    selection.hidden = !region;
    if (region) {
      const icon = selection.querySelector("[data-selection-icon]");
      if (icon.dataset.kind !== region.type) {
        icon.dataset.kind = region.type;
        icon.innerHTML = uiIcon(...layerIcons[region.type]);
      }
      selection.querySelector("[data-selection-name]").textContent = layerTitle(region, this._hass?.states);
      selection.querySelector("[data-selection-meta]").textContent = elementNames[region.type];
    }
    return budget;
  }

  async onClick(event) {
    const button = event.target.closest("button[data-action]");
    if (!button || this.busy) return;
    if (!button.closest(".device-menu")) this.root.querySelector(".device-menu")?.removeAttribute("open");
    this.root.querySelector(".editor-options[open]")?.removeAttribute("open");
    const { action, key } = button.dataset;
    button.closest(".rotation-more")?.removeAttribute("open");
    if (action.startsWith("app-palette-") || action.startsWith("package-")) {
      await this.performAppSharing(action);
      return;
    }
    if (action === "workspace-search") {
      this.openWorkspaceSearch();
      return;
    }
    if (action === "template-filter") {
      const gallery = button.closest(".template-gallery");
      for (const filter of gallery.querySelectorAll('[data-action="template-filter"]')) {
        filter.setAttribute("aria-pressed", String(filter === button));
      }
      filterTemplates(gallery, gallery.querySelector("#template-query").value);
      return;
    }
    if (action === "layout-preview-page" && this.layoutShare?.prepared) {
      this.layoutShare.page = Number(key);
      this.layoutScroll.clear();
      this.paint();
      this.scheduleChartPreview();
      return;
    }
    if (button.hasAttribute("data-workspace-result") && !["layout-library", "layout-template-open"].includes(action)) {
      this.root.getElementById("panel-dialog").close();
    }
    if (action === "editor-undo" || action === "editor-redo") {
      this.restoreEditorEdit(action, true);
      return;
    }
    if (action === "editor-copy-layer") {
      this.changeLayer("layer-duplicate", this.selected);
      return;
    }
    if (action === "editor-jump-preview" || action === "editor-jump-properties") {
      const preview = action === "editor-jump-preview";
      if (preview) {
        this.canvasView = "preview";
        this.updateCanvasView();
      }
      const heading = this.root.getElementById(preview ? "editor-app-title" : "editor-inspector-title");
      heading?.focus({ preventScroll: true });
      heading?.scrollIntoView({ block: "start" });
      return;
    }
    if (action === "editor-conflict-copy") {
      this.openEditor(null, { ...this.draft, name: this.draft.name.slice(0, 72) + tr(" (Kopie)") }, 0);
      return;
    }
    if (action === "editor-conflict-reload") {
      if (!await this.discardChanges(tr("der App"))) return;
      const record = this.data.apps[this.key];
      if (record) this.openEditor(this.key, record.draft, record.revision);
      return;
    }
    if (action === "color-palette-open") {
      this.openColorPalette(button);
      return;
    }
    if (action === "color-palette-select") {
      this.applyPaletteColor(key);
      return;
    }
    if (action === "gradient-add" || action === "gradient-remove") {
      this.changeGradient(action, button);
      return;
    }
    if (action === "editor-grid") {
      this.editorGrid = this.editorGrid === false;
      this.updateCanvasView();
      button.setAttribute("aria-pressed", String(this.editorGrid));
      return;
    }
    if (action === "canvas-view") {
      this.canvasView = key;
      this.updateCanvasView();
      return;
    }
    if (action === "editor-source-open") {
      this.openEntityPicker(button, this.root.getElementById("editor-entity-id"),
        this.selectedRegion?.type === "chart" ? "numeric" : "all", tr("Ohne Messwert verwenden"));
      return;
    }
    if (action === "entity-picker-open") {
      const group = button.closest("[data-entity-field]");
      this.openEntityPicker(button, group.querySelector("[data-entity-input]"), group.dataset.entityFilter, tr("Auswahl leeren"));
      return;
    }
    if (action === "editor-source-choose") {
      const { button: trigger, field } = this.entityPicker;
      this.root.getElementById("entity-dialog").close();
      if (field.isConnected && !field.disabled && field.value !== key) {
        field.value = key;
        field.dispatchEvent(new Event("input", { bubbles: true }));
      }
      trigger.focus({ preventScroll: true });
      return;
    }
    if (action.startsWith("app-times-")) {
      await this.performAppTimes(action, key, button);
      return;
    }
    if (action.startsWith("app-config-")) {
      await this.performAppConfig(action, key);
      return;
    }
    if (action === "app-duplicate") {
      const record = this.data.apps[key];
      if (!record || (this.dirty && !await this.discardChanges(tr("der App")))) return;
      const draft = copy(record.draft);
      draft.name = draft.name.slice(0, 72) + tr(" (Kopie)");
      this.openEditor(null, draft, 0);
      return;
    }
    if (action === "live-warning") {
      this.page = "warnings";
      this.renderPage();
      await this.performWarning("warning-open", key);
      return;
    }
    if (action.startsWith("icon-")) {
      await this.performIcon(action, key, button.closest("[data-rule-index]")?.dataset.ruleIndex);
      return;
    }
    if (action === "font-open") {
      this.showFontPicker();
      return;
    }
    if (action === "font-select" || action === "font-close") {
      this.root.getElementById("panel-dialog").close();
      if (action === "font-select" && this.selectedRegion?.type === "text") {
        const before = this.editorSnapshot();
        this.selectedRegion.font = key;
        this.rememberEditorEdit(before);
        this.renderSelection();
        this.updateButtons();
        this.root.querySelector('[data-action="font-open"]')?.focus();
      }
      return;
    }
    if (action.startsWith("layout-")) {
      await this.performLayoutShare(action, key);
      return;
    }
    if (action === "automation-id") {
      this.showAutomationId(key, button.dataset.kind);
      return;
    }
    if (action === "program-timing") {
      this.showLayoutDialog(timingDialog);
      this.renderTiming(this.data.rotation || {}, this.clockReady());
      this.root.querySelector('[data-timing="transitionEffect"]')?.focus();
      return;
    }
    if (action === "timing-close") {
      this.timingDraft = null;
      this.root.getElementById("panel-dialog").close();
      return;
    }
    if (["overview", "display", "indicators", "warnings", "controls", "editor", "diagnostics", "backup"].includes(action)) {
      if (this.warningLayout && action !== "editor") {
        await this.closeWarningLayout(false, action);
        return;
      }
      if (action !== this.page) this.notice("");
      this.editorHistory.group = null;
      this.endSlotDrag();
      this.endLayerDrag();
      button.closest("details")?.removeAttribute("open");
      this.page = action;
      this.renderPage();
      return;
    }
    if (action.startsWith("backup-")) {
      await this.performBackup(action);
      return;
    }
    if (action === "diagnostics-sync") {
      await this.syncDiagnostics();
      return;
    }
    if (action.startsWith("profile-") || action === "kitchen-action") {
      await this.performProfileOrTimer(action, button);
      return;
    }
    if (action.startsWith("inputs-")) {
      if (action === "inputs-select") {
        this.selectedInput = key;
        this.renderControls(true);
        this.root.querySelector(`[data-action="inputs-select"][data-key="${key}"]`)?.focus();
      } else if (action === "inputs-profile") {
        if (!this.controlsDraft) {
          this.controlsDraft = copy(this.data.controls?.bindings || {});
          this.controlsRevision = this.data.controls?.revision ?? 0;
        }
        this.controlsDraft = { ...this.controlsDraft, ...rotaryProfile(key) };
        this.selectedInput = "knob";
        this.renderControls(true);
      } else if (action === "inputs-step-add" || action === "inputs-step-remove") {
        if (!this.controlsDraft) {
          this.controlsDraft = copy(this.data.controls?.bindings || {});
          this.controlsRevision = this.data.controls?.revision ?? 0;
        }
        const steps = this.controlsDraft[key].actions;
        if (action === "inputs-step-add" && steps.length < 5) steps.push({ action: "none", target: "" });
        else if (action === "inputs-step-remove") steps.splice(Number(button.dataset.index), 1);
        this.renderControls(true);
      } else await this.performControls(action);
      return;
    }
    if (action === "page-add" || action === "page-remove") {
      const before = this.editorSnapshot();
      const pages = this.draft.pages ||= [];
      if (action === "page-add" && pages.length < 7) {
        this.draft.page_interval ||= 5;
        pages.push({ name: tr("Seite {0}", pages.length + 2), duration: 0, background: this.layoutDraft.background, regions: [] });
        this.selectEditorPage(pages.length);
      } else if (action === "page-remove" && this.editorPage) {
        pages.splice(this.editorPage - 1, 1);
        if (!pages.length) {
          delete this.draft.pages;
          delete this.draft.page_interval;
        }
        this.selectEditorPage(Math.min(this.editorPage, pages.length));
      }
      this.rememberEditorEdit(before);
      this.updateButtons();
      return;
    }
    if (action.startsWith("warning-")) {
      if (action === "warning-layout-open") {
        this.openWarningLayout();
      } else if (action === "warning-layout-back" || action === "warning-layout-apply") {
        await this.closeWarningLayout(action === "warning-layout-apply");
      } else if (action === "warning-condition-add" || action === "warning-condition-remove") {
        const conditions = this.warningDraft.conditions ||= [];
        if (action === "warning-condition-add" && conditions.length < 5) {
          conditions.push({ entity: "", operator: "equals", threshold: "" });
        } else if (action === "warning-condition-remove") {
          conditions.splice(Number(button.closest("[data-warning-condition]").dataset.warningCondition), 1);
        }
        this.warningDirty = true;
        this.renderWarnings(true);
      } else if (action === "warning-window-add") {
        this.warningDraft[key].windows.push(newNotificationWindow());
        this.warningDirty = true;
        this.renderWarnings(true);
        this.root.querySelector(`[data-channel="${key}"]:last-child [data-window-field="at"]`)?.focus();
      } else if (action === "warning-window-remove") {
        const row = button.closest("[data-window-index]");
        this.warningDraft[row.dataset.channel].windows.splice(Number(row.dataset.windowIndex), 1);
        this.warningDirty = true;
        this.renderWarnings(true);
      } else await this.performWarning(action, key);
      return;
    }
    if (action.startsWith("indicator-")) {
      if (action.startsWith("indicator-rule")) await this.performIndicatorRules(action, Number(key), button);
      else await this.performIndicator(action, Number(key));
      return;
    }
    if (action.startsWith("display-") || action.startsWith("plan-")) {
      await this.performDisplay(action, key);
      return;
    }
    if (action.startsWith("rotation-") || action.startsWith("order-") || action.startsWith("timing-")) {
      const index = Number(button.dataset.index);
      if (action === "order-up" || action === "order-down") await this.moveSlot(index, index + (action === "order-up" ? -1 : 1));
      else if (action === "order-cancel" || action === "timing-cancel") {
        if (action === "order-cancel") {
          this.orderDraft = null;
          this.orderRejected = false;
        }
        else this.timingDraft = null;
        this.renderRotationData();
      } else await this.performRotation(action, key);
      return;
    }
    if (["new", "open", "editor-resume"].includes(action)) {
      if (action === "editor-resume" || (action === "open" && key === this.key && !this.warningLayout)) {
        this.page = "editor";
        this.renderPage();
        this.root.getElementById("grid")?.focus({ preventScroll: true });
        return;
      }
      if (this.warningLayout) {
        await this.closeWarningLayout(false);
        if (this.warningLayout) return;
      }
      if (this.dirty && !await this.discardChanges(tr("der App"))) return;
      const selected = action === "open" ? key : null;
      const record = this.data.apps[selected];
      let draft = record?.draft;
      if (!draft) {
        const text = regionOf("text");
        text.box = [0, 0, 52, 16];
        draft = { name: tr("Neue App"), duration: 0, background: "#000000", regions: [text] };
      }
      this.openEditor(selected, draft, record?.revision || 0);
      return;
    }
    if (action === "draft-delete" || action === "app-delete") {
      button.closest("details")?.removeAttribute("open");
      await this.deleteListedApp(key, action === "draft-delete");
      return;
    }
    if (action === "select") {
      this.selected = key;
      this.renderSelection();
      this.updateButtons();
      this.root.querySelector("#layers [aria-current]")?.focus({ preventScroll: true });
    } else if (action.startsWith("region-rule-")) {
      this.changeRegionRules(action, button, key);
    } else if (action.startsWith("layer-") || action === "remove-region") {
      this.changeLayer(action, key);
    } else if (action === "line-rotate" && this.selectedRegion?.type === "line") {
      const before = this.editorSnapshot();
      const [x, y, width, height] = this.selectedRegion.box;
      const rotatedWidth = Math.min(WIDTH, height);
      const rotatedHeight = Math.min(HEIGHT, width);
      this.selectedRegion.box = [Math.min(x, WIDTH - rotatedWidth), Math.min(y, HEIGHT - rotatedHeight), rotatedWidth, rotatedHeight];
      this.rememberEditorEdit(before);
      this.renderSelection();
      this.updateButtons();
      this.paint();
      this.root.querySelector('[data-action="line-rotate"]')?.focus();
    } else if (["add-text", "add-bar", "add-chart", "add-line"].includes(action)) {
      const before = this.editorSnapshot();
      const region = regionOf(action.slice(4));
      this.layoutDraft.regions.push(region);
      this.selected = region.id;
      this.rememberEditorEdit(before);
      this.renderSelection();
      this.updateButtons();
    } else await this.perform(action);
  }

  async performRotation(action, key) {
    let request;
    let fields = {};
    let notice;
    let undo;
    switch (action) {
      case "order-undo":
        if (!this.programUndo || this.programUndo.until <= Date.now()) return;
        ({ request, fields } = this.programUndo);
        notice = tr("Änderung rückgängig gemacht.");
        break;
      case "order-save":
        if (!this.orderDraft || this.orderConflict()) return;
        request = "rotation_order";
        fields = { expected: this.orderDraft.base, order: this.orderDraft.rows.map((row) => row.name) };
        undo = { request, fields: { expected: fields.order, order: fields.expected } };
        notice = tr("Reihenfolge auf der Uhr gespeichert.");
        break;
      case "timing-save":
        if (!this.timingDraft) return;
        request = "rotation_timing";
        fields = { timing: {} };
        for (const name of timingNames) {
          if (!(name in this.timingDraft)) continue;
          const value = this.timingDraft[name];
          if (name !== "transitionEffect" && (value === "" || !Number.isFinite(Number(value)) || Number(value) < 0 || Number(value) > 2147483.647)) {
            this.notice(tr("Gib für beide Dauern gültige Sekundenwerte ein."), true);
            return;
          }
          fields.timing[name] = name === "transitionEffect" ? value : Math.round(Number(value) * 1000);
        }
        notice = tr("Zeiten und Übergang auf der Uhr gespeichert.");
        break;
      case "rotation-enable":
      case "rotation-disable":
        request = "rotation_visibility";
        fields = { key, enabled: action === "rotation-enable", expected_enabled: action !== "rotation-enable" };
        undo = { request, fields: { key, enabled: !fields.enabled, expected_enabled: fields.enabled } };
        notice = action === "rotation-enable" ? tr("App eingeblendet.") : tr("App ausgeblendet.");
        break;
      case "rotation-duration": {
        const edit = this.durationEdits.get(key);
        if (!edit || edit.value === "" || !Number.isInteger(Number(edit.value)) || Number(edit.value) < 0 || Number(edit.value) > 3600) return;
        request = "rotation_duration";
        fields = { key, revision: edit.revision, duration: Number(edit.value) };
        notice = tr("App-Dauer auf der Uhr gespeichert.");
        break;
      }
      case "rotation-show":
      case "rotation-fix":
        request = action.replace("-", "_");
        fields = { key };
        notice = action === "rotation-fix" ? tr("App fixiert. Die Rotation pausiert.") : tr("App angezeigt. Die Rotation läuft weiter.");
        break;
      case "rotation-resume":
        request = "rotation_resume";
        notice = tr("Rotation fortgesetzt.");
        break;
      default:
        return;
    }
    const focused = this.root.activeElement;
    const refocusVisibility = request === "rotation_visibility" && focused?.dataset.key === fields.key &&
      ["rotation-enable", "rotation-disable"].includes(focused.dataset.action);
    this.stateEpoch++;
    this.busy = true;
    this.renderRotationData();
    try {
      this.data = await this.call(request, fields);
      if (request === "rotation_visibility") {
        this.rebaseVisibility(fields.key);
        const current = this.data.inventory.find((app) => app.name === fields.key);
        if (fields.enabled && current && !current.inLoop) {
          notice = tr("App manuell freigegeben. Regel und Zeitfenster bestimmen, wann sie mitläuft.");
        }
        if (this.orderDraft && !this.orderConflict()) notice += tr(" Die geänderte Reihenfolge ist weiterhin ungespeichert.");
      }
      if (action === "order-save") this.orderDraft = null;
      if (undo || action === "order-undo") this.setProgramUndo(undo);
      if (action === "timing-save") {
        this.timingDraft = null;
        this.root.getElementById("panel-dialog").close();
      }
      if (action === "rotation-duration") {
        this.durationEdits.delete(key);
        if (key === this.key && !this.dirty) this.applyRecord({ key, record: this.data.apps[key] });
      }
      this.notice(notice);
    } catch (error) {
      if (action === "order-save" && error.code === "conflict") this.orderRejected = true;
      if (action === "order-undo" && error.code === "conflict") this.setProgramUndo(null);
      if (action === "rotation-duration" && error.code === "conflict") this.durationEdits.delete(key);
      this.notice(error.message || tr("Die Änderung konnte nicht übernommen werden."), true);
    } finally {
      this.busy = false;
      this.renderStatus();
      this.renderRotationData();
      if (refocusVisibility && !this.root.activeElement) {
        const current = this.data.inventory.find((app) => app.name === fields.key);
        const action = manualAppEnabled(current) ? "rotation-disable" : "rotation-enable";
        [...this.root.querySelectorAll('[data-action^="rotation-"][data-key]')]
          .find((control) => control.dataset.action === action && control.dataset.key === fields.key)?.focus({ preventScroll: true });
      }
      this.refresh();
    }
  }

  setProgramUndo(undo) {
    clearTimeout(this.programUndoTimer);
    this.programUndo = undo ? { ...undo, until: Date.now() + 15000 } : null;
    if (undo) this.programUndoTimer = setTimeout(() => {
      this.programUndo = null;
      if (this.page === "overview") this.renderRotationData();
    }, 15000);
  }

  notice(text, error = false) {
    const notice = this.root.getElementById("notice");
    notice.textContent = text;
    notice.toggleAttribute("data-error", error);
  }

  styledLayout(document, name = document.palette) {
    const palette = this.data.palettes?.[name];
    if (!palette || typeof palette !== "object") return document;
    return { ...document, background: palette.background, regions: document.regions.map((region) =>
      region.type === "icon" ? region : { ...region, color: palette[["text", "line"].includes(region.type) ? "foreground" : "accent"] }) };
  }

  async performAppSharing(action) {
    const dialog = this.root.getElementById("panel-dialog");
    if (action === "app-palette-open") {
      const name = this.draft.palette || "";
      const palettes = this.data.palettes || {};
      const colors = palettes[name] || { background: "#000000", foreground: "#FFFFFF", accent: "#74DCCC" };
      this.showLayoutDialog(`<div class="layout-dialog-body form"><h2 id="dialog-title">${tr("Farbstile verwalten")}</h2>
        <label>${tr("Farbstil")}<select id="palette-existing">${options([["", tr("Neuer Farbstil")],
          ...Object.keys(palettes).map((key) => [key, key])], name, escape)}</select></label>
        <label>${tr("Name")}<input data-palette-name maxlength="40" value="${escape(name)}"></label>
        ${[["background", tr("Hintergrund")], ["foreground", tr("Textfarbe")], ["accent", tr("Akzentfarbe")]].map(([key, label]) =>
          `<label>${label}<input type="color" data-palette-color="${key}" value="${escape(colors[key])}"></label>`).join("")}
        <p id="app-sharing-status" role="status"></p>
        <div class="editor-actions"><button form="app-sharing-close">${tr("Schliessen")}</button>
          <button data-action="app-palette-delete" ${palettes[name] ? "" : "disabled"}>${tr("Entfernen")}</button>
          <button class="primary" data-action="app-palette-save">${tr("Speichern")}</button></div>
        <form id="app-sharing-close" method="dialog"></form></div>`);
      return;
    }
    if (action === "package-open") {
      if (this.dirty) {
        this.notice(tr("Speichere den Entwurf vor dem Teilen als Paket."), true);
        return;
      }
      const choices = Object.values(this.data.warnings || {}).map((warning) =>
        `<label class="check"><input type="checkbox" data-package-warning="${escape(warning.id)}"> ${escape(warning.layout.name)}</label>`);
      const indicators = Object.keys(this.data.plan?.indicators || {}).map((key) =>
        `<label class="check"><input type="checkbox" data-package-indicator="${escape(key)}"> ${tr("Indikator {0}", key)}</label>`);
      this.showLayoutDialog(`<div class="layout-dialog-body form"><h2 id="dialog-title">${tr("App als Paket teilen")}</h2>
        <p class="muted">${escape(this.draft.name)}</p>
        <label class="check"><input type="checkbox" id="package-visibility" checked> ${tr("Sichtbarkeitsregeln")}</label>
        ${choices.length ? `<fieldset><legend>${tr("Benachrichtigungen")}</legend>${choices.join("")}</fieldset>` : ""}
        ${indicators.length ? `<fieldset><legend>${tr("Indikatorregeln")}</legend>${indicators.join("")}</fieldset>` : ""}
        <label class="check"><input type="checkbox" id="package-entities"> ${tr("Mit Entitäts-IDs für diese Installation")}</label>
        <p id="app-sharing-status" role="status"></p>
        <div class="editor-actions"><button form="app-sharing-close">${tr("Schliessen")}</button>
          <button class="primary" data-action="package-download">${tr("App-Paket herunterladen")}</button></div>
        <form id="app-sharing-close" method="dialog"></form></div>`);
      return;
    }
    const status = dialog.querySelector("#app-sharing-status");
    try {
      if (action === "package-download") {
        const checked = (field) => [...dialog.querySelectorAll(`[data-package-${field}]:checked`)]
          .map((input) => input.getAttribute(`data-package-${field}`));
        const data = await this.call("package_export", { key: this.key, include_entities: dialog.querySelector("#package-entities").checked,
          package_selection: { visibility: dialog.querySelector("#package-visibility").checked,
            warnings: checked("warning"), indicators: checked("indicator") } });
        this.downloadJson(data, "TC002-" + this.key + "-Paket.json");
        status.textContent = tr("App-Paket wurde zum Download bereitgestellt.");
      } else {
        const deleting = action === "app-palette-delete";
        const name = dialog.querySelector(deleting ? "#palette-existing" : "[data-palette-name]").value.trim();
        const palette = deleting ? {} : Object.fromEntries([...dialog.querySelectorAll("[data-palette-color]")].map(
          (field) => [field.dataset.paletteColor, field.value],
        ));
        if (!name) throw new Error(tr("Gib dem Farbstil einen Namen."));
        this.data = await this.call("palette_save", { key: name, palette });
        const before = this.editorSnapshot();
        if (deleting) {
          if (this.draft.palette === name) delete this.draft.palette;
        } else this.draft.palette = name;
        this.rememberEditorEdit(before);
        dialog.close();
        this.renderWorkspace();
      }
    } catch (error) {
      status.textContent = error.message;
    }
  }

  selectEditorPage(index) {
    this.editorPage = index;
    this.selected = this.layoutDraft.regions[0]?.id;
    this.scrollStarts.clear();
    this.editorHistory.group = null;
    this.renderWorkspace();
    this.root.querySelector("[data-editor-page]")?.focus({ preventScroll: true });
  }

  openEditor(key, document, revision) {
    this.page = "editor";
    this.scrollStarts.clear();
    this.key = key;
    this.revision = revision;
    this.draft = copy(document);
    this.editorPage = 0;
    this.canvasView = "edit";
    this.selected = this.layoutDraft.regions[0]?.id;
    this.dirty = !key && !this.warningLayout;
    this.resetEditorHistory(this.dirty ? null : this.editorSignature());
    this.notice("");
    this.renderPage();
    this.root.getElementById("grid")?.focus({ preventScroll: true });
  }

  openWarningLayout() {
    if (!this.warningDraft || this.warningLayout) return;
    this.editorHistory.group = null;
    this.warningLayout = {
      appEditor: { key: this.key, draft: this.draft, revision: this.revision, selected: this.selected, dirty: this.dirty,
        editorHistory: this.editorHistory, canvasView: this.canvasView, editorPage: this.editorPage },
      followsTrigger: this.warningDraft.layout_follows_trigger,
    };
    this.openEditor(null, notificationDocument(this.warningDraft), 0);
    this.root.querySelector('[data-action="warning-layout-back"]')?.focus();
  }

  async closeWarningLayout(apply, page = "warnings") {
    if (!this.warningLayout) return;
    if (!apply && this.dirty && !await this.discardChanges(tr("am Layout der Benachrichtigung"))) return;
    const changed = apply && this.dirty;
    if (changed) {
      const trigger = this.warningDraft.entity.trim();
      const reading = this.layoutDraft.regions.find((region) => region.id === "reading" && region.type === "text");
      this.warningDraft.layout = copy(this.draft);
      this.warningDraft.layout_follows_trigger = this.warningLayout.followsTrigger && reading?.entity === trigger;
      this.warningDirty = true;
      this.warningScroll.clear();
    }
    this.endLayerDrag();
    this.scrollStarts.clear();
    Object.assign(this, this.warningLayout.appEditor);
    this.warningLayout = null;
    this.page = page;
    this.notice(changed ? tr("Layout übernommen. Speichere jetzt die Benachrichtigung.") : "");
    this.renderPage();
    this.root.querySelector('[data-action="warning-layout-open"]')?.focus();
  }

  showLayoutDialog(content) {
    const dialog = this.root.getElementById("panel-dialog");
    dialog.innerHTML = content;
    if (!dialog.open) dialog.showModal();
    this.paint();
  }

  openColorPalette(button) {
    const field = button.closest(".editor-color")?.querySelector('input[type="color"]');
    const palette = this.data.color_palette;
    if (!field || field.disabled || !palette) return;
    const target = field.closest("[data-gradient-target]")?.dataset.gradientTarget;
    const backgroundsFirst = (target === "app" || target === "element") ||
      [field.dataset.doc, field.dataset.field, field.dataset.effectValue]
        .some((name) => name === "background" || name === "track");
    this.paletteTrigger = button;
    this.showLayoutDialog(colorPaletteDialog(palette, field.value, backgroundsFirst, escape));
    const swatch = this.root.querySelector('.palette-swatch[aria-pressed="true"]') || this.root.querySelector(".palette-swatch");
    swatch?.focus({ preventScroll: true });
  }

  applyPaletteColor(color) {
    const field = this.paletteTrigger?.closest(".editor-color")?.querySelector('input[type="color"]');
    if (field?.isConnected && !field.disabled && /^#[a-f0-9]{6}$/i.test(color)) {
      field.value = color;
      field.dispatchEvent(new Event("input", { bubbles: true, composed: true }));
    }
    this.root.getElementById("panel-dialog").close();
  }

  async showTemplateGallery() {
    this.showLayoutDialog(layoutHub(this.data.templates || {}, escape));
    const gallery = this.root.querySelector(".template-gallery");
    filterTemplates(gallery, "");
    try {
      const previews = await this.call("layout_thumbnails");
      if (!gallery.isConnected || !gallery.closest("dialog")?.open) return;
      for (const canvas of gallery.querySelectorAll("[data-template-preview]")) {
        const preview = previews?.[canvas.dataset.templatePreview];
        if (!preview) continue;
        const { document, states, series } = templateExample(preview);
        drawDraft(canvas, document, states, 0, {}, new Map(), series, this.data.display_colors);
        canvas.hidden = false;
        canvas.nextElementSibling.hidden = true;
      }
    } catch (error) {
      if (gallery.isConnected && gallery.closest("dialog")?.open) this.layoutError(error);
    }
  }

  openAppTimes(key, slot) {
    const plan = this.data.plan || emptyPlan();
    this.appTimes = {
      key, slot, revision: this.data.plan_revision ?? 0,
      rules: copy(plan.rules.filter((rule) => rule.kind === "app" && rule.app === key)),
      visibility: copy(plan.visibility_rules?.find((rule) => rule.app === key) ||
        { app: key, mode: "", match: "all", conditions: [newVisibilityCondition()] }),
    };
    this.renderAppTimes('[data-app-visibility-field="mode"]');
  }

  renderAppTimes(focus) {
    const { key, rules, visibility } = this.appTimes;
    const current = this.data.inventory.find((app) => app.name === key);
    const reasons = appVisibilityStatuses(current);
    this.showLayoutDialog(`<div class="layout-dialog-body" id="app-times">
      <div class="section-heading"><h2 id="dialog-title">${tr("Sichtbarkeit ·")} ${escape(this.appName(key))}</h2>
        <button type="submit" value="close" form="app-times-close">${tr("Abbrechen")}</button></div>
      <div class="visibility-scroll"><p id="dialog-description"><strong>${tr("Aktueller Status")}</strong>
        <span id="app-visibility-status">${escape(reasons.map(({label}) => label).join(" · ") ||
          (current?.inLoop ? tr("Teil der Rotation") : tr("Gerade ausserhalb der Rotation")))}</span></p>
      <section class="app-visibility-section" aria-labelledby="app-condition-title"><h3 id="app-condition-title">${tr("Regel nach Entitätszustand")}</h3>
        <div class="form">${visibilityRuleFields(visibility, escape, this._hass?.states || {})}</div></section>
      <section class="app-visibility-section" aria-labelledby="app-window-title">
        <div class="section-heading"><h3 id="app-window-title">${tr("Zeitfenster")}</h3>
          <button class="with-icon" data-action="app-times-add">${uiIcon("plus", "+")} ${tr("Zeitfenster")}</button></div>
        <p class="muted">${rules.length
          ? tr("Die Wochentage gelten für den Beginn. Zeitfenster können über Mitternacht laufen.")
          : tr("Ohne Zeitfenster gilt die Regel jederzeit.")}</p>
        ${rules.length ? `<div class="plan-rules">${appTimeFields(rules, escape)}</div>` : ""}
      </section>
      <p class="muted">${tr("«Jetzt ausblenden» entfernt die App sofort aus der Rotation. Solange sie manuell eingeblendet ist, müssen Zeitfenster und Entitätsregeln sie freigeben.")}</p></div>
      <footer class="visibility-footer"><p id="app-times-status" class="input-error" role="status"></p>
        <div class="editor-actions"><button data-action="app-times-reload" hidden>${tr("Aktuellen Stand laden")}</button>
          <button class="primary" data-action="app-times-save">${tr("Sichtbarkeit speichern")}</button></div></footer>
      <form id="app-times-close" method="dialog"></form></div>`);
    this.renderVisibilityReadings();
    if (focus) this.root.querySelector(focus)?.focus();
  }

  renderVisibilityReadings() {
    const dialog = this.root.getElementById("panel-dialog");
    if (!dialog.open || !this.appTimes || !dialog.querySelector("#app-times")) return;
    const { key } = this.appTimes;
    const current = this.data.inventory.find((app) => app.name === key);
    const status = appVisibilityStatuses(current).map(({ label }) => label).join(" · ") ||
      (current?.inLoop ? tr("Teil der Rotation") : tr("Gerade ausserhalb der Rotation"));
    const overview = dialog.querySelector("#app-visibility-status");
    if (overview.textContent !== status) overview.textContent = status;
    updateEntityFields(dialog, this._hass?.states || {});
  }

  editAppVisibility(input) {
    const { visibility } = this.appTimes;
    const field = input.dataset.appVisibilityField;
    const index = input.closest("[data-visibility-condition]")?.dataset.visibilityCondition;
    if (index === undefined) {
      visibility[field] = input.value;
      if (field === "mode") this.renderAppTimes('[data-app-visibility-field="mode"]');
    } else {
      const condition = visibility.conditions[Number(index)];
      condition[field] = input.value;
      if (field === "entity") {
        const list = this.root.getElementById(`visibility-values-${index}`);
        if (list) list.innerHTML = stateOptions(condition.entity, this._hass?.states?.[condition.entity], escape);
      }
      if (field === "operator") {
        this.renderAppTimes(`[data-visibility-condition="${index}"] [data-app-visibility-field="operator"]`);
      }
    }
    this.renderVisibilityReadings();
  }

  async performAppTimes(action, key, button) {
    if (action === "app-times-open") {
      this.openAppTimes(key, button?.closest("[data-tile-id]")?.dataset.tileId);
      return;
    }
    if (!this.appTimes) return;
    if (action === "app-times-reload") {
      const { key, slot } = this.appTimes;
      await this.refresh();
      if (this.root.getElementById("panel-dialog").open) this.openAppTimes(key, slot);
      return;
    } else if (action === "app-times-add") {
      const rule = newRule("app", this.appTimes.key);
      this.appTimes.rules.push(rule);
      this.renderAppTimes(`[data-rule-id="${rule.id}"] [data-plan-field="at"]`);
      return;
    } else if (action === "app-times-remove") {
      this.appTimes.rules = this.appTimes.rules.filter((rule) => rule.id !== key);
      this.renderAppTimes('[data-action="app-times-add"]');
      return;
    } else if (action === "app-times-condition-add" || action === "app-times-condition-remove") {
      const conditions = this.appTimes.visibility.conditions;
      if (action === "app-times-condition-add" && conditions.length < 6) conditions.push(newVisibilityCondition());
      if (action === "app-times-condition-remove" && conditions.length > 1) conditions.splice(Number(key), 1);
      const index = action === "app-times-condition-add" ? conditions.length - 1 : Math.min(Number(key), conditions.length - 1);
      this.renderAppTimes(`[data-visibility-condition="${index}"] [data-app-visibility-field="entity"]`);
      return;
    }
    if (action === "app-times-save") {
      const { revision, key, rules, visibility } = this.appTimes;
      const plan = this.data.plan || emptyPlan();
      const replace = (source) => [...source.filter((rule) => rule.kind !== "app" || rule.app !== key), ...rules];
      const nextRule = visibility.mode ? { ...visibility, conditions: visibility.conditions.map(({ entity, operator, threshold = "" }) => {
        const condition = { entity: entity.trim(), operator };
        if (operator === "is_today") return condition;
        const value = threshold.trim();
        return { ...condition, threshold: ["equals", "not_equals"].includes(operator) ? value : value.replace(",", ".") };
      }) } : null;
      const replaceVisibility = (source = []) => [...source.filter((rule) => rule.app !== key), ...(nextRule ? [nextRule] : [])];
      const status = this.root.getElementById("app-times-status");
      const invalid = nextRule?.conditions.findIndex(({ entity, operator, threshold }) => {
        if (!/^[a-z0-9_]+\.[a-z0-9_]+$/.test(entity)) return true;
        if (operator === "is_today") return false;
        const numeric = !["equals", "not_equals"].includes(operator);
        return !threshold || (numeric && (!numericState.test(threshold) || !Number.isFinite(Number(threshold))));
      });
      if (invalid >= 0) {
        status.textContent = nextRule.conditions[invalid].operator === "is_today"
          ? tr("Bedingung {0} braucht eine Entität.", invalid + 1)
          : tr("Bedingung {0} braucht eine Entität und einen passenden Vergleichswert.", invalid + 1);
        this.root.querySelector(`[data-visibility-condition="${invalid}"] [data-app-visibility-field="entity"]`)?.focus();
        return;
      }
      const controls = this.root.querySelectorAll("#app-times button, #app-times input, #app-times select");
      const alreadyDisabled = new Set([...controls].filter((control) => control.disabled));
      status.textContent = "";
      this.stateEpoch++;
      this.busy = true;
      controls.forEach((control) => { control.disabled = true; });
      try {
        this.data = await this.call("plan_save", {
          plan: { ...plan, rules: replace(plan.rules), visibility_rules: replaceVisibility(plan.visibility_rules) }, revision,
        });
        if (this.planDraft && this.planRevision === revision) {
          this.planDraft.rules = replace(this.planDraft.rules);
          this.planDraft.visibility_rules = replaceVisibility(this.planDraft.visibility_rules);
          this.planRevision = this.data.plan_revision;
        }
        this.root.getElementById("panel-dialog").close();
        this.notice(tr("Sichtbarkeit gespeichert."));
      } catch (error) {
        status.textContent = error.message || tr("Die Sichtbarkeit konnte nicht gespeichert werden.");
        if (error.code === "conflict") this.root.querySelector('[data-action="app-times-reload"]').hidden = false;
      } finally {
        this.busy = false;
        controls.forEach((control) => { control.disabled = alreadyDisabled.has(control); });
        this.renderOverviewData();
        this.refresh();
      }
    }
  }

  appConfigStatus(message, error = false) {
    const status = this.root.querySelector("[data-app-config-message]");
    if (status) {
      status.textContent = message;
      status.classList.toggle("input-error", error);
    }
  }

  editAppConfig(input) {
    if (this.appConfigBusy || !this.appConfig) return;
    const key = input.dataset.appSetting;
    const field = this.appConfig.fields.find((field) => field.key === key);
    let value;
    if (field.type === "days") {
      value = Array.from(input.closest("[data-config-days]").querySelectorAll("input:checked"), (day) => day.value);
    } else if (field.type === "bool") {
      value = input.checked;
    } else if (field.type === "color") {
      const group = input.closest("[data-config-color]");
      const color = group.querySelector('input[type="color"]');
      color.disabled = group.querySelector("[data-config-global]")?.checked || false;
      value = color.disabled ? null : Number.parseInt(color.value.slice(1), 16);
    } else if (field.type === "number" || field.type === "slider") {
      value = input.valueAsNumber;
      const reading = input.closest("label").querySelector("[data-config-reading]");
      if (reading) reading.textContent = input.value;
    } else {
      value = input.value;
    }
    if (JSON.stringify(value) === JSON.stringify(field.value)) this.appConfigChanges.delete(key);
    else this.appConfigChanges.set(key, value);
    this.appConfigStatus(this.appConfigChanges.size ? tr("Ungespeicherte Änderungen") : "");
    this.root.querySelector('[data-action="app-config-save"]').disabled = !this.appConfigChanges.size ||
      Boolean(this.root.querySelector("[data-app-setting]:invalid"));
  }

  async performAppConfig(action, key) {
    const dialog = this.root.getElementById("panel-dialog");
    if (action === "app-config-close") {
      if (!this.appConfigBusy || !this.appConfig) dialog.close();
      return;
    }
    if (this.appConfigBusy) return;
    const apps = [...new Map(this.data.inventory.filter((app) => app.configurable)
      .map((app) => [app.name, app])).values()];
    if (action === "app-config-list") {
      this.appConfig = null;
      this.appConfigChanges.clear();
      this.showLayoutDialog(appSettingsList(apps, escape));
      return;
    }
    this.appConfigBusy = true;
    try {
      if (action === "app-config-open") {
        this.appConfig = null;
        this.appConfigChanges.clear();
        this.showLayoutDialog(appSettingsLoading(apps.find((app) => app.name === key) || { name: key }, escape));
        const config = await this.call("app_config_read", { key });
        if (!dialog.open || !this.root.getElementById("app-config-content")) return;
        this.appConfig = config;
        this.showLayoutDialog(appSettingsForm(config, escape));
      } else if (action === "app-config-save" && this.appConfigChanges.size) {
        const controls = [...dialog.querySelectorAll("input,select,button")].filter((input) => !input.disabled);
        controls.forEach((input) => { input.disabled = true; });
        this.appConfigStatus(tr("Wird auf der Uhr gespeichert …"));
        try {
          const fields = this.appConfig.fields.filter((field) => this.appConfigChanges.has(field.key));
          const config = await this.call("app_config_save", {
            key: this.appConfig.name, app_config: Object.fromEntries(this.appConfigChanges),
            app_config_expected: Object.fromEntries(fields.map((field) => [field.key, field.value])),
          });
          this.appConfig = config;
          this.appConfigChanges.clear();
          this.showLayoutDialog(appSettingsForm(config, escape));
          this.appConfigStatus(config.restart_error ? tr("Gespeichert. Das Skript meldet beim Neustart einen Fehler.") :
            tr("Auf der Uhr gespeichert."), config.restart_error === true);
        } finally {
          controls.forEach((input) => { input.disabled = false; });
        }
      }
    } catch (error) {
      if (dialog.open && this.root.getElementById("app-config-content")) {
        this.appConfigStatus(error.message || tr("Die App-Einstellungen konnten nicht gelesen oder gespeichert werden."), true);
        const retry = dialog.querySelector("[data-app-config-retry]");
        if (retry) retry.hidden = false;
      }
    } finally {
      this.appConfigBusy = false;
    }
  }

  iconMessage(message, error = false) {
    const status = this.root.getElementById("icon-message");
    if (!status) return;
    status.textContent = message;
    status.classList.toggle("input-error", error);
  }

  renderIconPicker() {
    this.iconPicked = null;
    this.onlineIcons = {};
    this.iconSearch = null;
    this.iconCategory = "all";
    this.iconPageLimit = 28;
    const current = this.layoutDraft?.regions.find((region) => region.id === this.iconEdit);
    this.iconLibrarySize = current?.icon_size || 8;
    this.showLayoutDialog(iconPicker(this.iconLibrarySize));
    this.renderLocalIcons();
    void loadSharedOfflineIcons().then(() => this.renderLocalIcons());
  }

  openIconDesigner(icon = null) {
    this.showLayoutDialog('<div class="layout-dialog-body icon-designer"></div>');
    const designer = new IconDesigner(icon);
    designer.mount(this.root.querySelector(".icon-designer"), escape, {
      back: () => {
        this.renderIconPicker();
        this.root.querySelector('[data-action="icon-design-new"]').focus({ preventScroll: true });
      },
      use: (bitmap) => this.addIcon(bitmap),
      store: async (draft) => {
        const { key, bitmap } = await this.call("icon_save", { bitmap: draft });
        this.iconLibrary[key] = bitmap;
        this.renderLocalIcons();
      },
    });
  }

  resetOnlineIcons() {
    this.iconSearch = null;
    this.onlineIcons = {};
    const section = this.root.getElementById("icon-online-section");
    if (section) section.hidden = true;
    if (this.iconPicked?.source) {
      this.iconPicked = null;
      this.root.getElementById("icon-selected").hidden = true;
    }
    this.iconMessage("");
  }

  async loadOnlineIcons(fresh) {
    const field = this.root.getElementById("icon-filter");
    const term = field?.value.trim();
    if (!term || this.iconSearch?.loading) return;
    if (fresh) {
      this.resetOnlineIcons();
      this.iconSearch = { term, keys: [], offset: 0 };
    }
    const search = this.iconSearch;
    if (!search || search.term !== term) return;
    const current = () => this.iconSearch === search && this.root.getElementById("icon-filter") === field &&
      this.root.getElementById("panel-dialog").open;
    const more = this.root.querySelector('[data-action="icon-more"]');
    search.loading = true;
    more.disabled = true;
    this.iconMessage(fresh ? tr("Suche online …") : tr("Lade mehr Icons …"));
    try {
      if (fresh) search.keys = await searchIconify(term);
      if (!current()) return;
      const page = search.keys.slice(search.offset, search.offset + 16);
      const rendered = await Promise.allSettled(page.map(fetchIconify));
      if (!current()) return;
      search.offset += page.length;
      for (const result of rendered) {
        if (result.status === "fulfilled") this.onlineIcons[result.value.source] = result.value;
      }
      const grid = this.root.getElementById("icon-online-results");
      this.root.getElementById("icon-online-section").hidden = false;
      grid.innerHTML = iconTiles(Object.entries(this.onlineIcons), escape);
      for (const canvas of grid.querySelectorAll("[data-icon-preview]")) {
        drawIconBitmap(canvas.getContext("2d"), this.onlineIcons[canvas.dataset.iconPreview], [0, 0, 16, 16], null, 12);
      }
      more.hidden = search.offset >= search.keys.length;
      this.iconMessage(rendered.some((result) => result.status === "rejected") ?
        tr("Einzelne Online-Vorschauen konnten nicht geladen werden.") : "");
    } catch (error) {
      if (current()) this.iconMessage(error.message || tr("Der Online-Katalog ist gerade nicht erreichbar."), true);
    } finally {
      search.loading = false;
      if (current()) more.disabled = false;
    }
  }

  renderLocalIcons() {
    const input = this.root.getElementById("icon-filter");
    if (!input) return;
    const searchKey = (value) => value.toLowerCase().normalize("NFKD").replace(/\p{M}/gu, "").replaceAll("ß", "ss");
    const words = searchKey(input.value.trim()).split(/[\s-]+/).filter(Boolean);
    const items = Object.entries({ ...offlineIcons, ...this.iconLibrary })
      .filter(([key, bitmap]) => (this.iconLibrarySize !== 6 || !offlineIcons[key] || smallStatusIcons.has(key)) &&
        (this.iconCategory === "all" || (bitmap.category || "own") === this.iconCategory ||
        (this.iconCategory === "home" && homeIconCategories.includes(bitmap.category)) ||
        (this.iconCategory === "animated" && bitmap.frames) ||
        (this.iconCategory === "colorful" && new Set(bitmap.pixels.filter((color) => color !== null)).size > 1)) &&
        words.every((word) => searchKey(`${bitmap.name} ${bitmap.tags || ""}`).includes(word)));
    if (!words.length && this.iconCategory === "all") {
      const priority = [...new Set([...(this.recentIcons ?? []), ...featuredIcons])];
      const ranks = new Map(priority.map((key, index) => [key, index]));
      const rank = (key) => ranks.get(key) ?? (this.iconLibrary[key] ? priority.length : priority.length + 1);
      items.sort(([a], [b]) => rank(a) - rank(b));
    }
    this.root.getElementById("icon-count").textContent = tr("{0} Motive", items.length);
    for (const button of this.root.querySelectorAll('[data-action="icon-category"]')) {
      button.setAttribute("aria-pressed", String(button.dataset.key === this.iconCategory));
    }
    for (const button of this.root.querySelectorAll('[data-action="icon-library-size"]')) {
      button.setAttribute("aria-pressed", String(Number(button.dataset.key) === this.iconLibrarySize));
    }
    this.root.getElementById("icon-results").innerHTML = iconTiles(items.slice(0, this.iconPageLimit), escape);
    this.root.querySelector('[data-action="icon-local-more"]').hidden = this.iconPageLimit >= items.length;
    for (const canvas of this.root.getElementById("icon-results").querySelectorAll("[data-icon-preview]")) {
      const icon = offlineIcons[canvas.dataset.iconPreview] || this.iconLibrary[canvas.dataset.iconPreview];
      drawIconBitmap(canvas.getContext("2d"), icon, [0, 0, 16, 16], null, icon.variants ? this.iconLibrarySize : Math.min(12, Math.max(icon.width, icon.height)));
    }
  }

  showIconCandidate(bitmap) {
    const card = this.root.getElementById("icon-selected");
    if (!card || !this.root.getElementById("panel-dialog").open) return;
    this.iconPicked = bitmap;
    this.iconPreviewStart = performance.now();
    card.innerHTML = iconCandidate(bitmap, escape);
    card.hidden = false;
    this.paintIconSamples(0);
  }

  paintIconSamples(elapsed) {
    for (const canvas of this.root.querySelectorAll("[data-icon-sample]")) {
      const context = canvas.getContext("2d");
      context.clearRect(0, 0, 16, 16);
      drawIconBitmap(context, this.iconPicked, [0, 0, 16, 16], null, Number(canvas.dataset.iconSample), elapsed);
    }
  }

  addIcon(bitmap, nativeSize = null) {
    const before = this.editorSnapshot();
    let region = this.layoutDraft.regions.find((item) => item.id === this.iconEdit && item.type === "icon");
    if (!region) {
      const reason = layoutBudget(this.layoutDraft, { type: "icon", bitmap }).reason;
      if (reason) throw new Error(reason);
      const longest = Math.max(bitmap.width, bitmap.height);
      const size = nativeSize ?? (longest <= 8 ? 8 : longest <= 12 ? 12 : 0);
      const width = nativeSize ?? Math.max(bitmap.width, size), height = nativeSize ?? Math.max(bitmap.height, size);
      region = { id: newRegionId(), type: "icon", entity: "", color: "#FFFFFF",
        icon_size: size, box: [0, Math.floor((HEIGHT - height) / 2), width, height] };
      this.layoutDraft.regions.push(region);
    }
    const { name, width, height, pixels, source, variants, frames } = bitmap;
    const selectedBitmap = copy({ name, width, height, pixels, source, ...(variants ? { variants } : {}), ...(frames ? { frames } : {}) });
    if (this.iconEditRule !== null) this.editableRules(region)[this.iconEditRule].effects.bitmap = selectedBitmap;
    else {
      region.bitmap = selectedBitmap;
      if (nativeSize !== null) resizeIconRegion(region, nativeSize);
    }
    this.selected = region.id;
    this.rememberEditorEdit(before);
    this.root.getElementById("panel-dialog").close();
    this.renderSelection();
    this.updateButtons();
  }

  async openIconFile(file) {
    if (this.iconBusy) return;
    this.iconBusy = true;
    try {
      if (file.size > 2 * 1024 * 1024 || !["image/png", "image/jpeg", "image/gif", "image/webp"].includes(file.type)) {
        throw new Error(tr("Wähle eine PNG-, JPEG-, GIF- oder WebP-Datei bis 2 MB."));
      }
      const name = file.name.replace(/\.[^.]+$/, "");
      const gif = file.type === "image/gif";
      const animation = gif ? await rasterizeGif(file, name).catch(() => null) : null;
      const bitmap = animation || await rasterizeIcon(file, name);
      this.showIconCandidate(bitmap);
      this.iconMessage(gif && !animation ? tr("GIF als Standbild importiert. Animationen brauchen 2 bis 16 Bilder und Browser-Unterstützung.") : "");
    } catch (error) {
      this.iconMessage(error.message || tr("Das Bild konnte nicht gelesen werden."), true);
    } finally {
      this.iconBusy = false;
      const field = this.root.getElementById("icon-upload");
      if (field) field.value = "";
    }
  }

  async performIcon(action, key, ruleIndex) {
    if (action === "icon-search" || action === "icon-more") {
      await this.loadOnlineIcons(action === "icon-search");
      return;
    }
    if (action === "icon-local-more") {
      const start = this.iconPageLimit;
      this.iconPageLimit += 28;
      this.renderLocalIcons();
      this.root.querySelectorAll('#icon-results [data-action="icon-choice"]')[start]?.focus();
      return;
    }
    if (action === "icon-category" || action === "icon-library-size") {
      if (action === "icon-category") this.iconCategory = key;
      else this.iconLibrarySize = Number(key);
      this.iconPageLimit = 28;
      this.renderLocalIcons();
      return;
    }
    if (!this.draft) return;
    if (action === "icon-design-new" || (action === "icon-design-edit" && this.iconLibrary[key])) {
      this.openIconDesigner(action === "icon-design-edit" ? this.iconLibrary[key] : null);
      return;
    }
    if (this.iconBusy) return;
    this.iconBusy = true;
    try {
      if (action === "icon-open" || action === "icon-rule") {
        this.iconEdit = key || null;
        this.iconEditRule = action === "icon-rule" ? Number(ruleIndex) : null;
        this.renderIconPicker();
        this.iconLibrary = await this.call("icon_list");
        this.renderLocalIcons();
      } else if (action === "icon-choice") {
        const icon = offlineIcons[key] || this.iconLibrary[key] || this.onlineIcons[key];
        if (!icon) return;
        if (offlineIcons[key] || this.iconLibrary[key]) {
          this.recentIcons = [key, ...(this.recentIcons ?? []).filter((id) => id !== key)].slice(0, 8);
        }
        if (icon.frames || this.onlineIcons[key]) {
          this.showIconCandidate(icon);
          this.root.querySelector('#icon-selected [data-action="icon-use"]')?.focus();
        }
        else this.addIcon(icon, offlineIcons[key] ? this.iconLibrarySize : null);
        this.iconMessage("");
      } else if (action === "icon-use" && this.iconPicked) {
        this.addIcon(this.iconPicked, this.iconPicked.category ? this.iconLibrarySize : null);
      } else if (action === "icon-store" && this.iconPicked) {
        const { key: id, bitmap } = await this.call("icon_save", { bitmap: this.iconPicked });
        this.iconLibrary[id] = bitmap;
        if (this.root.getElementById("panel-dialog").open) this.addIcon(bitmap, this.iconPicked.category ? this.iconLibrarySize : null);
      } else if (action === "icon-delete") {
        const dialog = this.root.getElementById("panel-dialog");
        dialog.close();
        if (await this.confirmChange(tr("Icon entfernen?"), tr("Das Icon wird aus der Bibliothek entfernt. In Apps eingebettete Kopien bleiben erhalten."), tr("Entfernen"))) {
          await this.call("icon_delete", { key });
          delete this.iconLibrary[key];
        }
        this.renderIconPicker();
      }
    } catch (error) {
      this.iconMessage(error.message === "Failed to fetch" ? tr("Der Online-Katalog ist gerade nicht erreichbar.") :
        error.message || tr("Das Icon konnte nicht verarbeitet werden."), true);
    } finally {
      this.iconBusy = false;
    }
  }

  downloadJson(data, filename) {
    const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2) + "\n"], { type: "application/json" }));
    const link = document.createElement("a");
    link.download = filename;
    link.href = url;
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  layoutError(error) {
    const caption = this.root.getElementById("layout-error");
    const message = error.message || tr("Das Layout konnte nicht verarbeitet werden.");
    if (caption && this.root.getElementById("panel-dialog").open) caption.textContent = message;
    else this.notice(message, true);
  }

  async openLayoutFile(file) {
    if (this.layoutBusy) return;
    if (file.size > 128 * 1024) {
      this.layoutError(new Error(tr("Die JSON-Datei ist grösser als 128 KB.")));
      return;
    }
    try {
      const raw = JSON.parse((await file.text()).replace(/^\uFEFF/, ""));
      if (raw?.format === "tc002-layout") await this.prepareLayout({ shared: raw });
      else await this.prepareLayout({ shared: raw, key: file.name.replace(/\.json$/i, "") }, "native_prepare");
    } catch (error) {
      this.layoutError(error instanceof SyntaxError ? new Error(tr("Die Datei enthält kein gültiges JSON.")) : error);
      if (this.root.getElementById("layout-file")) this.root.getElementById("layout-file").value = "";
    }
  }

  async prepareLayout(args, action = "layout_prepare") {
    this.layoutBusy = true;
    const dialog = this.root.getElementById("panel-dialog");
    const origin = dialog.firstElementChild;
    try {
      const prepared = await this.call(action, args);
      if (!dialog.open || dialog.firstElementChild !== origin) return;
      this.layoutShare = { prepared, key: args.key, page: 0 };
      this.updateLayoutSample();
      this.layoutScroll.clear();
      this.showLayoutDialog(layoutMapping(prepared, this._hass?.states || {}, escape, Boolean(this.warningLayout), args.key));
      this.paint();
      this.scheduleChartPreview();
    } finally {
      this.layoutBusy = false;
    }
  }

  updateLayoutSample() {
    const { prepared } = this.layoutShare;
    this.layoutShare.document = layoutDocument(prepared);
    if (prepared.examples?.length) {
      this.layoutShare.sample = templateExample({ ...prepared.file, examples: prepared.examples }, prepared.choices);
    }
  }

  layoutImportPage(document) {
    const page = this.layoutShare.page ?? 0;
    return page ? document.pages?.[page - 1] ?? document : document;
  }

  paintLayoutMapping() {
    const { prepared, page } = this.layoutShare;
    const states = this._hass?.states || {};
    const current = this.layoutImportPage(this.layoutShare.document);
    const dialog = this.root.getElementById("panel-dialog");
    for (const button of dialog.querySelectorAll('[data-action="layout-preview-page"]')) {
      button.setAttribute("aria-pressed", String(Number(button.dataset.key) === page));
    }
    let incomplete = false;
    prepared.file.bindings.forEach((binding, index) => {
      const entity = prepared.choices[index];
      const state = states[entity];
      const valid = validLayoutSource(binding, entity, state);
      if (binding.required && !valid) incomplete = true;
      const feeds = current.regions.filter((region) => region.entity === entity && region.attribute?.startsWith("tc002_"));
      const available = feeds.map((region) => this.chartPreview.get(chartKey(entity, region.attribute))?.data);
      let label = "";
      if (!entity) label = prepared.examples?.length ? tr("Beispielwert") : tr("Keine Entität zugeordnet");
      else if (!valid || ["unknown", "unavailable"].includes(state.state)) label = tr("Entität liefert gerade keinen Wert");
      else if (available.some((feed) => !feed)) label = tr("Lade Daten …");
      else if (available.some((feed) => feed.status !== "ready")) label = tr("Auf dieser Seite fehlen Daten");
      else label = tr("Werte aus Home Assistant");
      const status = dialog.querySelector(`[data-layout-source-status="${index}"]`);
      if (status && status.textContent !== label) status.textContent = label;
    });
    for (const button of dialog.querySelectorAll('[data-action="layout-import-draft"], [data-action="layout-import-template"]')) {
      button.disabled = incomplete;
    }
    const detail = dialog.querySelector("[data-layout-details]");
    const notes = current.regions.flatMap((region) => {
      if (region.type === "chart") {
        const window = { 60: tr("1 Stunde"), 360: tr("6 Stunden"), 1440: tr("24 Stunden") }[region.window];
        return [region.chart_type === "bar" ? tr("Spitze je Intervall · {0}", window) : tr("Verlauf · {0}", window)];
      }
      if (region.type === "bar") {
        const binding = prepared.file.bindings.find((item) => item.regions.includes(page ? `${page}/${region.id}` : region.id));
        const unit = region.scale_unit || binding?.unit;
        const range = tr("Skala {0}–{1}{2}", region.min, region.max, unit ? " " + unit : "");
        return [binding?.label ? tr("{0} · {1}", prepared.examples ? tr(binding.label) : binding.label, range) : range];
      }
      return [];
    });
    const label = [...new Set(notes)].join(" · ");
    if (detail && detail.textContent !== label) detail.textContent = label;
  }

  async performLayoutShare(action, key) {
    if (this.layoutBusy || !this.hasStatus) return;
    const dialog = this.root.getElementById("panel-dialog");
    try {
      switch (action) {
        case "layout-library":
          this.layoutShare = null;
          await this.showTemplateGallery();
          return;
        case "layout-template-open":
          await this.prepareLayout({ key });
          return;
        case "layout-native-open":
          this.layoutShare = null;
          this.showLayoutDialog(nativeImportForm(key ? this.appName(key) : "", escape));
          return;
        case "layout-native-preview": {
          const text = this.root.getElementById("native-app-json").value;
          if (text.length > 131072) throw new Error(tr("Der JSON-Inhalt ist grösser als 128 KB."));
          let shared;
          try { shared = JSON.parse(text); }
          catch { throw new Error(tr("Füge gültiges JSON für eine einzelne AWTRIX-App ein.")); }
          await this.prepareLayout({ shared, key: this.root.getElementById("native-app-name").value }, "native_prepare");
          return;
        }
        case "layout-app-export":
        case "layout-template-export": {
          this.layoutShare = key ? { key } : { document: copy(this.draft) };
          const name = key ? this.data.templates[key].name : this.draft.name;
          this.showLayoutDialog(layoutExportOptions(name, escape));
          return;
        }
      }
      this.layoutBusy = true;
      if (action === "layout-template-delete") {
        const name = this.data.templates[key].name;
        dialog.close();
        if (await this.confirmChange(tr("Vorlage entfernen?"), tr("«{0}» wird aus der Vorlagenliste entfernt.", name), tr("Entfernen"))) {
          this.stateEpoch++;
          this.data = await this.call("template_delete", { key });
        }
        await this.showTemplateGallery();
        return;
      }
      if (action === "layout-download") {
        const include_entities = dialog.querySelector('[name="layout-privacy"]:checked').value === "original";
        const file = await this.call("layout_export", { ...this.layoutShare, include_entities });
        const filename = file.document.name.replace(/[^a-z0-9äöü_-]+/gi, "-").replace(/^-|-$/g, "") || "tc002";
        this.downloadJson(file, `${filename}.json`);
        dialog.close();
        return;
      }
      const prepared = this.layoutShare?.prepared;
      const data = prepared ? { shared: prepared.file, choices: prepared.choices } : { document: this.draft };
      this.stateEpoch++;
      if (action === "layout-import-draft") {
        if (this.dirty) {
          dialog.close();
          if (!await this.discardChanges(this.warningLayout ? tr("am Layout der Benachrichtigung") : tr("der App"))) {
            this.showLayoutDialog(layoutMapping(prepared, this._hass?.states || {}, escape, Boolean(this.warningLayout), this.layoutShare.key));
            this.paint();
            return;
          }
        }
        if (this.warningLayout) {
          if (prepared.choices.some((entity) => entity && (entity.length > 255 || !/^[a-z0-9_]+\.[a-z0-9_]+$/.test(entity)))) {
            this.showLayoutDialog(layoutMapping(prepared, this._hass?.states || {}, escape, true));
            throw new Error(tr("Gib gültige Home-Assistant-Entitäts-IDs ein."));
          }
          const before = this.editorSnapshot();
          const page = this.layoutImportPage(layoutDocument(prepared));
          this.draft = { ...copy(page), pages: [], name: this.draft.name, duration: 0 };
          this.selected = this.layoutDraft.regions[0]?.id;
          this.warningLayout.followsTrigger = false;
          this.rememberEditorEdit(before);
          if (dialog.open) dialog.close();
          this.renderWorkspace();
          this.notice(tr("Vorlage ins Layout übernommen."));
          return;
        }
        const { key: appKey, record } = await this.call("layout_import", data);
        this.data.apps[appKey] = record;
        if (dialog.open) dialog.close();
        this.openEditor(appKey, record.draft, record.revision);
        this.notice(tr("Als App-Entwurf importiert."));
      } else {
        this.data = await this.call("template_save", action === "layout-template-save" ? { document: this.draft } : data);
        if (dialog.open) dialog.close();
        this.notice(tr("Als eigene Vorlage gespeichert."));
      }
    } catch (error) {
      this.layoutError(error);
    } finally {
      this.layoutBusy = false;
      this.refresh();
    }
  }

  confirmChange(title, description, confirmLabel) {
    const dialog = this.root.getElementById("panel-dialog");
    if (dialog.open) return Promise.resolve(false);
    dialog.innerHTML = `<h2 id="dialog-title">${escape(title)}</h2>
      <p id="dialog-description" class="muted">${escape(description)}</p>
      <form method="dialog" class="editor-actions"><button value="cancel" autofocus>${tr("Abbrechen")}</button>
        <button value="confirm" class="dialog-danger">${escape(confirmLabel)}</button></form>`;
    return new Promise((resolve) => {
      const finish = (confirmed) => {
        dialog.removeEventListener("close", onClose);
        dialog.removeEventListener("cancel", onCancel);
        resolve(confirmed);
      };
      const onClose = () => { if (!dialog.open) finish(false); };
      const onCancel = (event) => {
        event.preventDefault();
        finish(false);
        dialog.close();
      };
      dialog.addEventListener("close", onClose);
      dialog.addEventListener("cancel", onCancel);
      dialog.querySelector("form").addEventListener("submit", (event) => {
        event.preventDefault();
        finish(event.submitter?.value === "confirm");
        dialog.close(event.submitter?.value || "");
      }, { once: true });
      dialog.showModal();
    });
  }

  discardChanges(item) {
    return this.confirmChange(tr("Änderungen verwerfen?"), tr("Ungespeicherte Änderungen {0} gehen verloren.", item), tr("Verwerfen"));
  }

  showAutomationId(key, kind) {
    const dialog = this.root.getElementById("panel-dialog");
    if (!key || dialog.open) return;
    const app = kind === "app";
    const action = app ? tr("App anzeigen") : tr("Benachrichtigung quittieren");
    const field = app ? "App" : tr("Benachrichtigung");
    dialog.innerHTML = `<h2 id="dialog-title">${tr("Automations-ID")}</h2>
      <p id="dialog-description" class="muted">${tr("Füge diese ID in Home Assistant bei «{0}» ins Feld «{1}» ein.", action, field)}</p>
      <label class="automation-field">ID<input readonly value="${escape(key)}"></label>
      <p id="copy-status" class="muted" role="status"></p>
      <form method="dialog" class="editor-actions"><button value="close">${tr("Schliessen")}</button>
        <button type="button" class="primary" id="copy-id" autofocus>${tr("Automations-ID kopieren")}</button></form>`;
    const input = dialog.querySelector("input");
    const status = dialog.querySelector("#copy-status");
    dialog.querySelector("#copy-id").addEventListener("click", async () => {
      let copied = false;
      if (navigator.clipboard?.writeText) {
        try {
          await navigator.clipboard.writeText(key);
          copied = true;
        } catch {
          // Local Home Assistant installations can use HTTP.
        }
      }
      if (!copied) {
        input.focus();
        input.select();
        try {
          copied = document.execCommand("copy");
        } catch {
          // Leave the ID selected for manual copying.
        }
      }
      status.textContent = copied ? tr("Automations-ID kopiert.") : tr("Die ID ist markiert. Kopiere sie mit Ctrl+C oder ⌘C.");
    });
    dialog.showModal();
  }

  deleteLabel() {
    const record = this.data.apps[this.key];
    return !this.key ? tr("Entwurf verwerfen") : record?.published || record?.operation ? tr("App löschen") : tr("Entwurf löschen");
  }

  async deleteListedApp(key, draftOnly) {
    const record = this.data.apps[key];
    if (!record || this.busy || (draftOnly ? record.published || record.operation : !record.published || !this.clockReady())) return;
    const title = draftOnly ? tr("Entwurf löschen?") : tr("App löschen?");
    const detail = draftOnly ? tr("wird aus der App-Liste entfernt.") : tr("wird von der Uhr und aus der App-Liste entfernt.");
    if (!await this.confirmChange(title, `«${record.draft.name}» ${detail}`, tr("Löschen"))) return;
    this.stateEpoch++;
    this.busy = true;
    this.renderRotationData();
    try {
      await this.call(draftOnly ? "delete_draft" : "delete", { key, revision: record.revision });
      delete this.data.apps[key];
      if (this.key === key) {
        this.key = null;
        this.draft = null;
        this.dirty = false;
        this.resetEditorHistory();
      }
      this.notice(draftOnly ? tr("Entwurf gelöscht.") : tr("App gelöscht."));
    } catch (error) {
      this.notice(error.message || (draftOnly ? tr("Der Entwurf konnte nicht gelöscht werden.") : tr("Die App konnte nicht gelöscht werden.")), true);
    } finally {
      this.busy = false;
      this.renderRotationData();
      this.refresh();
    }
  }

  async perform(action) {
    if (action === "delete") {
      const published = this.data.apps[this.key]?.published;
      const title = this.deleteLabel() + "?";
      const details = published ? tr("«{0}» wird aus der Rotation und dem App-Editor entfernt.", published.name) :
        tr("Der Entwurf wird aus dem App-Editor entfernt.");
      if (!await this.confirmChange(title, details, this.key ? tr("Löschen") : tr("Verwerfen"))) return;
    }
    this.stateEpoch++;
    this.busy = true;
    this.updateButtons();
    try {
      if (action === "test") {
        if (this.warningLayout) {
          await this.call("warning_test", { warning: { layout: this.draft, wake: this.warningDraft.wake } });
        } else await this.call("test", { document: {
          ...this.layoutDraft, pages: [], name: this.draft.name, palette: this.draft.palette || "",
        } });
        this.notice(tr("Uhrtest angenommen · 5 Sekunden Anzeigedauer."));
      } else if (action === "delete") {
        if (this.key) {
          await this.call("delete", { key: this.key, revision: this.revision });
          delete this.data.apps[this.key];
        }
        this.key = null;
        this.draft = null;
        this.dirty = false;
        this.resetEditorHistory();
        this.renderPage();
        this.notice(tr("App entfernt."));
      } else {
        if (this.dirty) {
          const fields = { document: this.draft, revision: this.revision };
          if (this.key) fields.key = this.key;
          this.applyRecord(await this.call("save", fields), { keepHistory: true });
        }
        if (action === "publish") {
          this.applyRecord(await this.call("publish", { key: this.key, revision: this.revision }), { keepHistory: true });
          this.notice(tr("App auf der Uhr veröffentlicht."));
        } else this.notice(tr("Entwurf gespeichert."));
      }
    } catch (error) {
      this.notice(error.message || tr("Der Vorgang konnte nicht abgeschlossen werden."), true);
    } finally {
      this.busy = false;
      this.updateButtons();
      this.refresh();
    }
  }

  applyRecord({ key, record }, { keepHistory = false } = {}) {
    if (!keepHistory && (key !== this.key || JSON.stringify(record.draft) !== JSON.stringify(this.draft))) this.resetEditorHistory();
    this.data.apps[key] = record;
    this.key = key;
    this.revision = record.revision;
    this.draft = copy(record.draft);
    this.editorPage = Math.min(this.editorPage || 0, this.draft.pages?.length || 0);
    this.dirty = false;
    this.editorHistory.clean = this.editorSignature();
    this.editorHistory.group = null;
  }
}

if (!customElements.get("tc002-control-center-panel")) {
  customElements.define("tc002-control-center-panel", TC002ControlCenterPanel);
}
