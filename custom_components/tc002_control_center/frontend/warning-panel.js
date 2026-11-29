import { onLanguageChange, tr, uiLocale } from "./i18n.js";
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

export function warningFields(config, states, escape) {
  const input = (field, label, type, limits = "") => `<label>${label}<input data-warning="${field}"
    type="${type}" ${limits} value="${escape(config[field])}"></label>`;
  const select = (field, label, options) => `<label>${label}<select data-warning="${field}">
    ${(Array.isArray(options) ? options : Object.entries(options)).map(([key, name]) =>
      `<option value="${key}" ${String(config[field] ?? "") === key ? "selected" : ""}>${escape(name)}</option>`).join("")}
    </select></label>`;
  const checkbox = (field, label) => `<label class="check"><input type="checkbox" data-warning="${field}" ${config[field] ? "checked" : ""}>${label}</label>`;
  const stateName = (id, state) => state.attributes?.friendly_name || id;
  const entities = Object.entries(states).sort(([leftId, left], [rightId, right]) =>
    stateName(leftId, left).localeCompare(stateName(rightId, right), uiLocale()))
    .map(([id, state]) => `<option value="${escape(id)}">${escape(stateName(id, state))}</option>`).join("");
  const showDisplay = config.display_timing.mode !== "off";
  const elements = config.layout?.regions.length ?? 1;
  return `<section class="notification-section" data-notification-section="trigger">
    <div class="surface-header"><h3 class="with-icon">${uiIcon("flash-outline", "ϟ")} ${tr("Auslöser")}</h3>${checkbox("enabled", tr("Aktiviert"))}</div>
    ${input("name", "Name", "text", tr("maxlength=\"80\" placeholder=\"z. B. CO₂ Wohnzimmer\""))}
    <div class="notification-condition">
      <div class="notification-fields notification-comparison">
        ${input("entity", tr("Home-Assistant-Entität"), "text", tr("list=\"warning-entities\" autocomplete=\"off\" spellcheck=\"false\" placeholder=\"Entität auswählen\""))}
        <datalist id="warning-entities">${entities}</datalist>
        ${select("operator", tr("Vergleich"), { above: tr("Zahl grösser als"), below: tr("Zahl kleiner als"), equals: tr("Zustand ist gleich") })}
        ${input("threshold", tr("Vergleichswert"), "text", tr("maxlength=\"120\" placeholder=\"z. B. 1200 oder on\""))}
      </div>
      <p id="notification-reading" class="muted"></p>
    </div>
    <div class="notification-fields">
      ${select("end", tr("Wann soll sie enden?"), { condition: tr("Sobald die Bedingung endet"), duration: tr("Nach einer festen Dauer"), ack: tr("Nach manueller Quittierung") })}
      <div id="warning-duration" ${config.end === "duration" ? "" : "hidden"}>
      ${input("seconds", tr("Dauer in Sekunden"), "number", 'min="1" max="86400"')}</div>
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
    sound: "", speech: "", display_timing: emptyChannel(), sound_timing: emptyChannel(), ...config,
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
