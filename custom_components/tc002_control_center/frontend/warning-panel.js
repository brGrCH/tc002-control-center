import { onLanguageChange, tr } from "./i18n.js";
import { entityField, stateOptions } from "./entity-fields.js";
import { allDays, weekdayPicker } from "./display-panel.js";
import { iconButton, uiIcon } from "./ui.js";

export const emptyChannel = () => ({ mode: "always", windows: [] });
export const speechSound = "tc002:speech";
export const newNotificationWindow = () => ({ at: "08:00", until: "22:00", days: [...allDays] });

export function notificationTabs(active) {
  return `<nav class="notification-tabs" aria-label="${tr("Benachrichtigungen & Indikatoren")}">
    ${[["warnings", "bell-outline", "♢", "Benachrichtigungen"], ["indicators", "circle-medium", "●", "Indikatoren"]]
      .map(([route, icon, fallback, label]) => `<button class="with-icon" data-action="${route}"
        ${active === route ? 'aria-current="page"' : ""}>${uiIcon(icon, fallback)} ${tr(label)}</button>`).join("")}
  </nav>`;
}

export let warningPage;
onLanguageChange(() => {
  warningPage = `<div class="notification-layout">
  <header class="surface device-now notification-now">
    <div class="surface-header"><h2>${tr("Benachrichtigungen")}</h2>
      <button class="primary with-icon" data-action="warning-new">${uiIcon("plus", "+")} ${tr("Neue Benachrichtigung")}</button>
    </div>
    <div id="notification-now" class="notification-activity" aria-label="${tr("Aktuelle Benachrichtigungen")}"></div>
  </header>
  <aside class="surface notification-list">
    <div class="surface-header"><h3>${tr("Gespeichert")}</h3></div>
    <div id="warning-list" class="stack" aria-label="${tr("Gespeicherte Benachrichtigungen")}"></div>
  </aside>
  <div id="warning-empty" class="surface empty notification-empty">
    <div><h2>${tr("Benachrichtigung auswählen")}</h2><p class="muted">${tr("Wähle links eine Benachrichtigung oder erstelle eine neue.")}</p></div>
  </div>
  <section class="surface notification-workspace" id="warning-editor" hidden>
    <header class="surface-header notification-header"><div><h2 id="notification-title"></h2>
      <small id="notification-status" class="muted"></small></div>
      <div class="section-buttons"><button data-action="automation-id" data-kind="notification" id="notification-id" hidden>${tr("Automations-ID")}</button>
        ${iconButton("warning-close", "close", tr("Schliessen"), "×")}</div></header>
    <div id="warning-form" class="form"></div>
    <div class="save-bar notification-save"><button class="danger" data-action="warning-delete" hidden>${tr("Entfernen")}</button>
      <div class="section-buttons"><button class="primary" data-action="warning-save" disabled>${tr("Benachrichtigung speichern")}</button></div></div>
  </section>
</div>`;
});

export function warningFields(config, escape, states = {}) {
  const input = (field, label, type, limits = "") => `<label>${label}<input data-warning="${field}"
    type="${type}" ${limits} value="${escape(config[field] ?? (type === "number" ? 0 : ""))}"></label>`;
  const select = (field, label, options) => `<label>${label}<select data-warning="${field}">
    ${(Array.isArray(options) ? options : Object.entries(options)).map(([key, name]) =>
      `<option value="${key}" ${String(config[field] ?? "") === key ? "selected" : ""}>${escape(name)}</option>`).join("")}
    </select></label>`;
  const checkbox = (field, label) => `<label class="check"><input type="checkbox" data-warning="${field}" ${config[field] ? "checked" : ""}>${label}</label>`;
  const showDisplay = config.display_timing.mode !== "off";
  const elements = config.layout?.regions.length ?? 1;
  const comparisons = { above: tr("Zahl grösser als"), below: tr("Zahl kleiner als"), equals: tr("Zustand ist gleich") };
  return `<section class="notification-section" data-notification-section="trigger">
    <div class="surface-header"><h3 class="with-icon">${uiIcon("flash-outline", "ϟ")} ${tr("Auslöser")}</h3>${checkbox("enabled", tr("Aktiviert"))}</div>
    ${input("name", "Name", "text", tr("maxlength=\"80\" placeholder=\"z. B. CO₂ Wohnzimmer\""))}
    <div class="notification-condition">
      <div class="notification-fields notification-comparison">
        ${entityField(tr("Home-Assistant-Entität"), config.entity, 'data-warning="entity"', escape)}
        ${select("operator", tr("Vergleich"), comparisons)}
        ${input("threshold", tr("Vergleichswert"), "text", 'maxlength="120" list="warning-state-main"')}
        <datalist id="warning-state-main">${config.operator === "equals" ? stateOptions(config.entity, states[config.entity], escape) : ""}</datalist>
      </div>
      ${(config.conditions || []).map((row, index) => `<div class="notification-fields notification-comparison" data-warning-condition="${index}">
        ${entityField(tr("Home-Assistant-Entität"), row.entity, 'data-warning-part="entity"', escape)}
        <label>${tr("Vergleich")}<select data-warning-part="operator">${Object.entries(comparisons).map(([key, label]) =>
          `<option value="${key}" ${row.operator === key ? "selected" : ""}>${label}</option>`).join("")}</select></label>
        <label>${tr("Vergleichswert")}<input data-warning-part="threshold" type="text" maxlength="120"
          list="warning-state-${index}" value="${escape(row.threshold)}"></label>
        <datalist id="warning-state-${index}">${row.operator === "equals" ? stateOptions(row.entity, states[row.entity], escape) : ""}</datalist>
        ${iconButton("warning-condition-remove", "trash-can-outline", tr("Bedingung entfernen"), "×")}
      </div>`).join("")}
      ${(config.conditions || []).length ? select("match", tr("Bedingungen"), { all: tr("Alle"), any: tr("Mindestens eine") }) : ""}
      ${(config.conditions || []).length < 5 ? `<button data-action="warning-condition-add">${tr("Bedingung hinzufügen")}</button>` : ""}
    </div>
    <p data-warning-summary class="condition-summary" aria-live="polite"></p>
    <div class="notification-fields">
      ${input("hold_seconds", tr("Mindestdauer der Bedingung in Sekunden"), "number", 'min="0" max="86400"')}
      ${checkbox("urgent", tr("Dringend anzeigen"))}
      ${select("end", tr("Wann soll sie enden?"), { condition: tr("Sobald die Bedingung endet"), duration: tr("Nach einer festen Dauer"), ack: tr("Nach manueller Quittierung") })}
      <div id="warning-duration" ${config.end === "duration" ? "" : "hidden"}>
      ${input("seconds", tr("Dauer in Sekunden"), "number", 'min="1" max="86400"')}</div>
      ${config.operator !== "equals" ? input("clear_threshold", tr("Ausschaltschwelle (optional)"), "text", 'maxlength="120"') : ""}
      ${input("clear_message", tr("Entwarnungstext (optional)"), "text", 'maxlength="120"')}
      ${input("cooldown", tr("Frühestens nach so vielen Sekunden erneut melden"), "number", 'min="0" max="86400"')}
    </div>
  </section>
  <section class="notification-section" data-notification-section="display">
    <div class="section-heading"><h3 class="with-icon">${uiIcon("monitor", "▣")} ${tr("Anzeige")}</h3><span class="live-pill" data-delivery-display hidden></span></div>
    ${channelFields("display_timing", config.display_timing, escape)}
    ${showDisplay ? `<label>${tr("Bei ausgeschaltetem Display")}<select data-warning="wake">
        <option value="keep-off" ${config.wake ? "" : "selected"}>${tr("Nur bei eingeschaltetem Display anzeigen")}</option>
        <option value="wake" ${config.wake ? "selected" : ""}>${tr("Display vorübergehend einschalten")}</option>
      </select></label>
      <div class="notification-visual">
      <div class="notification-preview"><div class="clock-bezel">
        <div class="screen-viewport"><canvas id="warning-preview" width="52" height="16" aria-label="${tr("Pixelvorschau der Benachrichtigung")}"></canvas></div>
      </div></div>
      </div>
      <div class="stack notification-layout-actions">
        <button class="primary with-icon" data-action="warning-layout-open">${uiIcon("pencil-outline", "✎")} ${tr("Layout bearbeiten")}</button>
        <button class="with-icon" data-action="warning-test">${uiIcon("play-outline", "▷")} ${tr("Auf der Uhr testen")}</button>
        <small class="muted">${elements === 1 ? tr("1 Element") : tr("{0} Elemente", elements)}</small>
      </div></div>` : ""}
  </section>
  <section class="notification-section" data-notification-section="sound">
    <div class="section-heading"><h3 class="with-icon">${uiIcon("volume-high", "♪")} ${tr("Ton")}</h3><span class="live-pill" data-delivery-sound hidden></span></div>
    <div class="notification-audio">
      <label>${tr("Ton der Uhr")}<select data-warning="sound"></select></label>
      ${iconButton("warning-sound-test", "play-outline", tr("Ton testen"), "▷", config.sound ? "" : "hidden")}
      ${iconButton("warning-sound-refresh", "refresh", tr("Töne aktualisieren"), "↻")}</div>
    <p id="notification-sound-status" class="muted" role="status"></p>
    ${config.sound === speechSound ? `<label>${tr("Ansagetext")}<textarea data-warning="speech" maxlength="512" rows="3"
      placeholder="${tr("Die Eingangstür ist noch offen.")}">${escape(config.speech)}</textarea></label>
      <small id="speech-validation" class="input-error" hidden>${tr("Der Ansagetext ist zu lang.")}</small>` : ""}
    ${config.sound ? `<p class="muted rule-hint">${tr("Der Ton startet einmal pro Auslösung, sobald sein Zeitplan es erlaubt.")}</p>
      ${channelFields("sound_timing", config.sound_timing, escape)}` : (showDisplay ? "" :
      `<p class="input-error" role="status">${tr("Aktiviere die Anzeige oder wähle einen Ton.")}</p>`)}
  </section>`;
}

function channelFields(channel, timing, escape) {
  const modes = channel === "display_timing"
    ? { always: tr("Immer"), scheduled: tr("Nach Zeitplan"), off: tr("Aus") }
    : { always: tr("Jederzeit"), scheduled: tr("Nach Zeitplan") };
  return `<fieldset class="channel-modes"><legend>${channel === "display_timing" ? tr("Wann anzeigen?") : tr("Wann abspielen?")}</legend>
    ${Object.entries(modes).map(([mode, label]) =>
      `<label><input type="radio" name="${channel}" data-channel-mode="${channel}" value="${mode}" ${mode === timing.mode ? "checked" : ""}><span>${label}</span></label>`).join("")}
    </fieldset>
    ${timing.mode === "scheduled" ? `<div class="notification-windows">${timing.windows.map((window, index) =>
      `<article class="plan-rule" data-channel="${channel}" data-window-index="${index}">
        <div class="section-heading"><h4>${tr("Zeitfenster")} ${index + 1}</h4>
          ${timing.windows.length > 1 ? iconButton("warning-window-remove", "trash-can-outline", tr("Zeitfenster entfernen"), "×") : ""}</div>
        <div class="pair plan-fields">
          <label>${tr("Beginn")}<input data-window-field="at" type="time" value="${escape(window.at)}"></label>
          <label>${tr("Ende")}<input data-window-field="until" type="time" value="${escape(window.until)}"></label></div>
        ${weekdayPicker(window.days, "data-window-day", tr("Wochentage des Beginns"))}
      </article>`).join("")}</div>
      ${timing.windows.length < 14 ? `<button class="add-window" data-action="warning-window-add" data-key="${channel}">${tr("+ Zeitfenster")}</button>` : ""}` : ""}`;
}

export function warningFromRecord(record) {
  const config = structuredClone(record);
  return {
    sound: "", speech: "", match: "all", conditions: [], display_timing: emptyChannel(), sound_timing: emptyChannel(), ...config,
    name: config.layout.name, layout_follows_trigger: config.layout_follows_trigger ?? true,
  };
}

export function notificationDocument(config) {
  const layout = config.layout || { background: "#FF0000", regions: [{
    id: "reading", type: "text", box: [0, 0, 52, 16], text: "", entity: config.entity.trim(),
    color: "#FFFFFF", font: "matrix-chunky8x6", align: "center", scroll: true, show_unit: true, decimals: null,
  }] };
  return { ...layout, name: config.name.trim() || tr("Neue Benachrichtigung"), duration: 0,
    regions: config.layout_follows_trigger ? layout.regions.map((region) =>
      region.id === "reading" && region.type === "text" ? { ...region, entity: config.entity.trim() } : region) : layout.regions,
  };
}
