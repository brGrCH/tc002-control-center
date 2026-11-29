import { onLanguageChange, tr } from "./i18n.js";
let nativeLabels;
onLanguageChange(() => {
  nativeLabels = {
  clockFace: tr("Zifferblatt"), time24h: tr("24-Stunden-Format"), timeLeadingZero: tr("Führende Null"),
  timeShowSeconds: tr("Sekunden anzeigen"), timeSeparatorMode: tr("Doppelpunkt"), timeColor: tr("Farbe der Uhrzeit"),
  calendarHeaderColor: tr("Kopffarbe"), calendarTextColor: tr("Textfarbe"), calendarBodyColor: tr("Hintergrundfarbe"),
  calendarAnimation: tr("Kalender animieren"), dateOrder: tr("Datumsreihenfolge"), dateSeparator: tr("Datumstrennzeichen"),
  dateYearMode: tr("Jahr anzeigen"), dateMonthNames: tr("Monatsnamen verwenden"), dateColor: tr("Datumsfarbe"),
  "weekdayBar.show": tr("Leiste anzeigen"), "weekdayBar.startOnMonday": tr("Woche beginnt am Montag"),
  "weekdayBar.weekendDays": tr("Wochenendtage"), "weekdayBar.activeColor": tr("Aktiver Werktag"),
  "weekdayBar.inactiveColor": tr("Übrige Werktage"), "weekdayBar.weekendActiveColor": tr("Aktiver Wochenendtag"),
  "weekdayBar.weekendInactiveColor": tr("Übrige Wochenendtage"),
};
});
let nativeGroupLabels;
onLanguageChange(() => {
  nativeGroupLabels = { time: tr("Uhrzeit"), calendar: tr("Kalender und Datum"), date: tr("Datum"), weekday: tr("Wochentagsleiste") };
});
let nativeOptionLabels;
onLanguageChange(() => {
  nativeOptionLabels = {
  sheet: tr("Kalenderblatt (Sheet)"), ring: "Ring", flap: tr("Klappzahlen"), month: tr("Monatskalender"), big: tr("Grosse Ziffern"),
  steady: tr("Dauerhaft"), blink: tr("Blinkend"), pulse: tr("Pulsierend"),
  dayMonthYear: tr("Tag – Monat – Jahr"), monthDayYear: tr("Monat – Tag – Jahr"), yearMonthDay: tr("Jahr – Monat – Tag"),
  dot: tr("Punkt"), slash: tr("Schrägstrich"), dash: tr("Bindestrich"), none: tr("Ausblenden"), twoDigit: tr("Zweistellig"), fourDigit: tr("Vierstellig"),
};
});
const configDays = Object.entries({ monday: "Mo", tuesday: "Di", wednesday: "Mi", thursday: "Do", friday: "Fr", saturday: "Sa", sunday: "So" });

export function clockAppTitle(app) {
  return app.name === "Time" && app.origin === "builtin" ? tr("Uhrzeit (Time)") : app.title || app.name;
}

function appSettingsHeader(title, escape) {
  return `<div class="section-heading"><h2 id="dialog-title">${escape(title)}</h2>
    <button data-action="app-config-close">${tr("Schliessen")}</button></div>`;
}

export function appSettingsList(apps, escape) {
  const rows = apps.map((app) => `<li class="layout-item"><div><strong>${escape(clockAppTitle(app))}</strong>
    <small>${app.origin === "script" ? tr("Skript") : tr("Eingebaut")}</small></div>
    <button data-action="app-config-open" data-key="${escape(app.name)}">${tr("Einstellungen öffnen")}</button></li>`).join("");
  return `<div class="layout-dialog-body" id="app-config-content">${appSettingsHeader(tr("Uhr-App-Einstellungen"), escape)}
    <p id="dialog-description" class="muted">${rows ? tr("Werte aus den vorhandenen Apps auf der Uhr.") :
      tr("Sobald die Uhr erreichbar ist, erscheinen hier Apps mit bearbeitbaren Einstellungen.")}</p>
    <ul class="layout-library">${rows}</ul></div>`;
}

export function appSettingsLoading(app, escape) {
  return `<div class="layout-dialog-body" id="app-config-content">${appSettingsHeader(clockAppTitle(app), escape)}
    <p id="dialog-description" data-app-config-message role="status">${tr("Einstellungen werden gelesen …")}</p>
    <div class="editor-actions"><button data-action="app-config-list">${tr("Zurück")}</button>
    <button data-action="app-config-open" data-key="${escape(app.name)}" data-app-config-retry hidden>${tr("Erneut laden")}</button></div></div>`;
}

function configField(field, native, escape) {
  const value = field.value;
  const label = escape(native ? nativeLabels[field.key] || field.label || field.key : field.label || field.key);
  const key = `data-app-setting="${escape(field.key)}"`;
  const help = field.help ? `<small>${escape(field.help)}</small>` : "";
  if (field.type === "bool") {
    return `<label class="check"><input type="checkbox" ${key} ${value ? "checked" : ""}> ${label} ${help}</label>`;
  }
  if (field.type === "select") {
    const options = field.options.map((option) => `<option value="${escape(option)}" ${option === value ? "selected" : ""}>
      ${escape(native ? nativeOptionLabels[option] || option : option)}</option>`).join("");
    return `<label>${label}<select ${key}>${options}</select>${help}</label>`;
  }
  if (field.type === "days") {
    const days = configDays.map(([day, text]) => `<label class="check"><input type="checkbox" ${key} value="${day}"
      ${value.includes(day) ? "checked" : ""}> ${tr(text)}</label>`).join("");
    return `<fieldset class="app-config-days" data-config-days><legend>${label}</legend>${days}${help}</fieldset>`;
  }
  if (field.type === "color") {
    const color = `#${(value ?? 0xFFFFFF).toString(16).padStart(6, "0")}`;
    return `<div class="app-config-color" data-config-color><label>${label}
      <input type="color" ${key} value="${color}" ${value === null ? "disabled" : ""}></label>
      ${field.nullable ? `<label class="check"><input type="checkbox" ${key} data-config-global ${value === null ? "checked" : ""}>
      ${tr("Globale Textfarbe verwenden")}</label>` : ""}${help}</div>`;
  }
  if (field.type === "text") {
    return `<label>${label}<input type="text" ${key} value="${escape(value)}" placeholder="${escape(field.hint)}"
      maxlength="${field.maxlen ?? 4096}" autocomplete="off">${help}</label>`;
  }
  const range = field.type === "slider" && field.min !== undefined && field.max !== undefined;
  const limit = (key) => field[key] !== undefined ? `${key}="${field[key]}"` : "";
  const unit = escape(field.unit);
  return `<label>${label}${unit ? ` (${unit})` : ""}<input type="${range ? "range" : "number"}" ${key} value="${value}"
    ${limit("min")} ${limit("max")} step="${field.step ?? "any"}" required>
    ${range ? `<output data-config-reading>${value}</output>` : ""}${help}</label>`;
}

export function appSettingsForm(config, escape, message = "") {
  const native = config.origin === "builtin";
  const sections = new Map();
  for (const field of config.fields) {
    const label = (native ? nativeGroupLabels[field.group] : field.group) || tr("Allgemein");
    if (!sections.has(label)) sections.set(label, []);
    sections.get(label).push(configField(field, native, escape));
  }
  const body = Array.from(sections).map(([label, items], index) => `<details class="app-config-group" ${index === 0 ? "open" : ""}>
    <summary>${escape(label)}</summary><div class="form app-config-fields">${items.join("")}</div></details>`).join("");
  return `<div class="layout-dialog-body" id="app-config-content">${appSettingsHeader(clockAppTitle(config), escape)}
    <p id="dialog-description" class="muted">${native ? tr("Änderungen werden beim Speichern auf die Uhr übernommen.") :
      tr("Das Skript übernimmt die Änderungen beim Speichern und startet dabei neu.")}</p>
    ${body || `<p class="muted">${tr("Diese App bietet keine unterstützten Einstellungen.")}</p>`}
    ${config.omitted ? `<p class="muted">${tr("Einige von der Uhr gemeldete Felder konnten nicht dargestellt werden.")}</p>` : ""}
    <p data-app-config-message role="status">${escape(message)}</p>
    <div class="editor-actions"><button data-action="app-config-list">${tr("Zurück")}</button>
      <button data-action="app-config-open" data-key="${escape(config.name)}">${tr("Neu laden")}</button>
      <button class="primary" data-action="app-config-save" disabled>${tr("Auf der Uhr speichern")}</button></div></div>`;
}
