import { onLanguageChange, tr, uiLocale } from "./i18n.js";
import { uiIcon } from "./ui.js";

function searchable(text) {
  return String(text ?? "").normalize("NFKD").replace(/\p{Diacritic}/gu, "").toLowerCase().replace(/ß/g, "ss");
}

export function matchesWords(text, query) {
  const haystack = searchable(text);
  return searchable(query).trim().split(/\s+/).every((word) => haystack.includes(word));
}

export let workspaceSearch;
onLanguageChange(() => {
  workspaceSearch = `<div class="layout-dialog-body workspace-search">
  <div class="section-heading"><h2 id="dialog-title">${tr("Schnellzugriff")}</h2>
    <form method="dialog"><button value="close">${tr("Schliessen")}</button></form></div>
  <label class="search-box">${uiIcon("magnify", "⌕")}<span class="sr-only">${tr("Bereich, App oder Aktion suchen")}</span>
    <input type="search" id="workspace-query" placeholder="${tr("Bereich, App oder Aktion suchen")}" aria-describedby="dialog-description" autofocus></label>
  <p id="dialog-description" class="muted">${tr("Mit ↑ und ↓ wählen, mit Enter öffnen.")}</p>
  <p id="layout-error" class="input-error" role="status"></p>
  <div id="workspace-results"></div></div>`;
});

export let sourcePicker;
onLanguageChange(() => {
  sourcePicker = `<div class="layout-dialog-body editor-source-picker">
  <div class="section-heading"><h2 id="dialog-title">${tr("Messwert wählen")}</h2>
    <form method="dialog"><button value="close">${tr("Schliessen")}</button></form></div>
  <label class="search-box">${uiIcon("magnify", "⌕")}<span class="sr-only">${tr("Messwerte suchen")}</span>
    <input type="search" id="editor-source-query" placeholder="${tr("Nach Name oder Sensor suchen")}" aria-describedby="dialog-description" autofocus></label>
  <p id="dialog-description" class="muted">${tr("Wähle einen Messwert von Home Assistant.")}</p>
  <div id="editor-source-results"></div>
  <button class="text-button" data-action="editor-source-choose" data-key="">${tr("Ohne Messwert verwenden")}</button></div>`;
});

export function sourceMatches(states, query, current, escape) {
  const entries = Object.entries(states).flatMap(([key, state]) => {
    const label = state.attributes?.friendly_name || key;
    return matchesWords(`${label} ${key}`, query) ? [{ key, label, state }] : [];
  });
  entries.sort((left, right) => Number(right.key === current) - Number(left.key === current) ||
    Number(right.key.startsWith("sensor.")) - Number(left.key.startsWith("sensor.")) || left.label.localeCompare(right.label, uiLocale()));
  if (!entries.length) return `<p class="muted workspace-more" role="status">${tr("Keine passenden Messwerte.")}</p>`;
  return `<div class="workspace-results-list">${entries.slice(0, 18).map(({ key, label, state }) => {
    const unit = state.attributes?.unit_of_measurement;
    const value = ["unavailable", "unknown", ""].includes(state.state) ? tr("Nicht verfügbar") :
      [state.state, unit].filter(Boolean).join(" ");
    return `<button type="button" class="workspace-result source-result" data-source-result data-action="editor-source-choose" data-key="${escape(key)}"
      ${current === key ? 'aria-current="true"' : ""}>${uiIcon(current === key ? "check-circle-outline" : "pulse", current === key ? "✓" : "∿")}
      <span><strong>${escape(label)}</strong><small>${escape(key)}</small></span><span class="source-result-value">${escape(value)}</span></button>`;
  }).join("")}</div>${entries.length > 18 ? `<p class="muted workspace-more">${entries.length} ${tr("Treffer. Präzisiere deine Suche.")}</p>` : ""}`;
}

let destinations;
onLanguageChange(() => {
  destinations = [
  ["overview", tr("Übersicht & Apps"), "view-grid-outline", "▦", tr("Rotation Livebild Uhr")],
  ["new", tr("Neue App"), "plus", "+", tr("Editor Layout Entwurf erstellen")],
  ["layout-library", tr("Vorlagen öffnen"), "folder-open-outline", "▱", "Layout Import Export Designs"],
  ["warnings", tr("Benachrichtigungen & Indikatoren"), "bell-outline", "♢", tr("Warnung Alarm Ton Auslöser")],
  ["display", tr("Display & Zeitpläne"), "calendar-clock", "◷", tr("Helligkeit Sensor Display Ein Aus Wochenplan")],
  ["indicators", tr("Indikatoren"), "circle-medium", "●", tr("Statuslicht Rand LED blinken pulsieren")],
  ["controls", tr("Tasten & Drehknopf"), "knob", "◉", tr("Knopf Geste Bedienung Automation")],
  ["program-timing", tr("Dauer & Übergang"), "swap-horizontal", "↔", tr("Rotation Sekunden")],
  ["app-config-list", tr("Uhr-Apps"), "apps", "▦", tr("Firmware native Apps konfigurieren Uhrzeit")],
  ["diagnostics", tr("Verbindungsdiagnose"), "stethoscope", "◇", tr("Verbindung HTTP MQTT offline")],
  ["backup", tr("Sicherung"), "backup-restore", "↶", tr("Backup Export Import Wiederherstellung")],
];
});

export function workspaceMatches(query, apps, configured, templates, escape) {
  const actions = destinations.map(([action, label, icon, fallback, tags]) =>
    ({ action, label, icon, fallback, tags, detail: tr("Bereich") }));
  const ownApps = Object.entries(apps).map(([key, record]) => ({ action: "open", key, label: record.draft.name,
    icon: "pencil-outline", fallback: "✎", detail: record.published ? tr("App bearbeiten") : tr("Entwurf öffnen") }));
  const native = configured.filter((item) => item.configurable && !apps[item.name]).map((item) => ({
    action: "app-config-open", key: item.name, label: item.title || item.name,
    icon: "cog-outline", fallback: "⚙", detail: tr("Uhr-App") }));
  const designs = Object.entries(templates).map(([key, template]) => ({ action: "layout-template-open", key, label: template.name,
    icon: "folder-open-outline", fallback: "▱", detail: tr("Vorlage"), tags: template.description }));
  const order = query.trim() ? [...actions, ...ownApps, ...native, ...designs] : actions;
  const matches = order.filter((item) => matchesWords([item.label, item.detail, item.key, item.tags].filter(Boolean).join(" "), query));
  const results = matches.slice(0, 12);
  return results.length ? `<div class="workspace-results-list">${results.map((item) =>
    `<button type="button" class="workspace-result" data-workspace-result data-action="${item.action}" data-key="${escape(item.key || "")}">
      ${uiIcon(item.icon, item.fallback)}<span><strong>${escape(item.label)}</strong><small>${item.detail}</small></span>
      ${uiIcon("chevron-right", "›")}</button>`).join("")}</div>${matches.length > results.length ?
      `<p class="muted workspace-more">${matches.length} ${tr("Treffer. Präzisiere deine Suche.")}</p>` : ""}` :
    `<p class="muted workspace-more" role="status">${tr("Keine passenden Bereiche, Apps oder Vorlagen.")}</p>`;
}
