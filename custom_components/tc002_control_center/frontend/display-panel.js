import { onLanguageChange, tr, uiLocale } from "./i18n.js";
import { iconButton, uiIcon } from "./ui.js";

const weekdays = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"];
export const allDays = [0, 1, 2, 3, 4, 5, 6];
export const emptyPowerControl = () => ({ mode: "schedule", entity: "", off_delay: 60 });
export const emptyPlan = () => ({
  sensor: { entity: "", full_lux: 300, min: 8, max: 100 }, power_control: emptyPowerControl(), rules: [], visibility_rules: [],
});

export let displayControls;
onLanguageChange(() => {
  displayControls = `<div id="display-controls" class="display-controls">
  ${iconButton("display-power", "monitor", "Display", "⏻", 'disabled aria-pressed="false"')}
  <label class="brightness-slider">${uiIcon("brightness-6", "☼")}<span class="sr-only">${tr("Helligkeit")}</span>
    <input data-manual-brightness type="range" aria-label="${tr("Helligkeit")}" min="0" max="100" value="50" disabled>
    <output id="manual-brightness-label">—</output></label>
  ${iconButton("display-brightness", "check", tr("Helligkeit übernehmen"), "✓", "disabled hidden")}
</div>`;
});

export let displayPage;
onLanguageChange(() => {
  displayPage = `<section class="display-workspace">
  <header class="surface device-now">
    <div class="surface-header"><h2>${tr("Display &amp; Zeitpläne")}</h2>${displayControls}</div>
    <div class="now-strip" aria-label="${tr("Aktueller Displayzustand")}">
    <div class="metric">${uiIcon("monitor", "▣")}<span>Display</span><strong id="display-current-power">—</strong><small id="display-current-source"></small></div>
    <div class="metric">${uiIcon("brightness-6", "☼")}<span>${tr("Helligkeit")}</span><strong id="display-current-brightness">—</strong><small id="display-current-brightness-source"></small></div>
    </div>
  </header>
  <div id="plan-rules" class="control-decks">
    <section id="power-automation" class="surface control-deck">
      <h3 class="with-icon">${uiIcon("monitor", "▣")} ${tr("Ein / Aus")}</h3>
      <div id="power-control-form" class="form"></div>
      <div class="deck-calendar">
        <div class="section-heading"><h4>${tr("Schaltzeiten")}</h4><button class="with-icon" data-action="plan-add" data-key="power">${uiIcon("plus", "+")} ${tr("Hinzufügen")}</button></div>
        <div id="power-rules" class="plan-rules"></div>
      </div>
    </section>
    <section id="brightness-automation" class="surface control-deck">
      <h3 class="with-icon">${uiIcon("brightness-6", "☼")} ${tr("Helligkeit")}</h3>
      <div class="inline"><p id="brightness-mode" class="display-current" role="status"></p>
        <button data-action="display-sensor" hidden>${tr("Sensor jetzt verwenden")}</button></div>
      <div id="light-sensor-form" class="form"></div>
      <div class="deck-calendar">
        <div class="section-heading"><h4>${tr("Helligkeitszeiten")}</h4><button class="with-icon" data-action="plan-add" data-key="brightness">${uiIcon("plus", "+")} ${tr("Hinzufügen")}</button></div>
        <div id="brightness-rules" class="plan-rules"></div>
      </div>
    </section>
  </div>
  <div class="surface save-bar" id="plan-save-bar" hidden>
    <span class="muted">${tr("Ungespeicherte Änderungen")}</span>
    <div class="section-buttons"><button data-action="plan-cancel">${tr("Verwerfen")}</button>
      <button data-action="plan-save" class="primary" disabled>${tr("Speichern")}</button></div></div>
</section>`;
});

export let timingDialog;
onLanguageChange(() => {
  timingDialog = `<div class="timing-card">
  <div class="section-heading"><h2 id="dialog-title">${tr("Rotation · Dauer und Übergang")}</h2>
    ${iconButton("timing-close", "close", tr("Schliessen"), "×")}</div>
  <p id="dialog-description" class="muted">${tr("Die Standarddauer gilt für Apps ohne eigene Anzeigedauer.")}</p>
  <div class="form">
    <label>${tr("Standard-Anzeigedauer in Sekunden")}<input data-timing="appDurationMs" type="number" min="0" max="2147483.647" step="0.001"></label>
    <label>${tr("Übergangseffekt")}<select data-timing="transitionEffect"></select></label>
    <label id="transition-duration">${tr("Übergangsdauer in Sekunden")}<input data-timing="transitionDurationMs" type="number" min="0" max="2147483.647" step="0.001"></label>
    <div class="editor-actions" id="timing-actions" hidden><button data-action="timing-cancel">${tr("Verwerfen")}</button>
      <button class="primary" data-action="timing-save">${tr("Speichern")}</button></div>
  </div>
</div>`;
});

export function newRule(kind, app) {
  const suffix = Array.from(crypto.getRandomValues(new Uint32Array(2)), (part) => part.toString(16)).join("-");
  const rule = { id: `zeit-${suffix}`, kind, days: [...allDays], at: "07:00" };
  if (kind === "app") return { ...rule, app: app || "", until: "22:00" };
  if (kind === "power") return { ...rule, value: true, until: "22:00" };
  return { ...rule, value: 50 };
}

export function appTimeFields(rules, escape) {
  return rules.map((rule) => `<article class="plan-rule" data-rule-id="${escape(rule.id)}">
    <div class="pair"><label>${tr("Beginn")}<input data-plan-field="at" type="time" value="${escape(rule.at)}"></label>
    <label>${tr("Ende")}<input data-plan-field="until" type="time" value="${escape(rule.until)}"></label></div>
    ${weekdayPicker(rule.days, "data-weekday", tr("Wochentage des Beginns"))}
    <button data-action="app-times-remove" data-key="${escape(rule.id)}">${tr("Zeitfenster entfernen")}</button>
  </article>`).join("") || `<p class="muted">${tr("Kein Zeitfenster hinterlegt.")}</p>`;
}

export function sensorForm(sensor, options, escape) {
  return `<label>${tr("Helligkeitssensor (Lux)")}<input data-sensor="entity" list="lux-entities" placeholder="${tr("Entität auswählen")}"
    autocomplete="off" spellcheck="false" value="${escape(sensor.entity)}"></label>
    <datalist id="lux-entities">${options}</datalist>
    <div id="lux-range" class="sensor-settings" ${sensor.entity ? "" : "hidden"}>
      <div class="sensor-range">
        <label>${tr("Bei Dunkelheit (%)")}<input data-sensor="min" type="number" min="0" max="100" value="${sensor.min}"></label>
        <label>${tr("Maximale Helligkeit (%)")}<input data-sensor="max" type="number" min="0" max="100" value="${sensor.max}"></label>
        <label>${tr("Maximum ab (Lux)")}<input data-sensor="full_lux" type="number" min="0.1" step="any" value="${sensor.full_lux}"></label>
      </div>
      <small class="muted">${tr("Speichere den Sensor. Danach kannst du ihn direkt oder über einen Helligkeitszeitplan verwenden.")}</small>
    </div>`;
}

export function powerForm(control, states, escape) {
  const relevant = Object.entries(states).filter(([id, state]) =>
    /^(binary_sensor|input_boolean|switch|light)\./.test(id) || ["on", "off"].includes(state.state));
  const rank = (state) => control.mode === "motion" && ["motion", "occupancy", "presence"].includes(state.attributes?.device_class) ? 0 : 1;
  const entityLabel = (id, state) => state.attributes?.friendly_name || id;
  const options = relevant.sort(([a, left], [b, right]) =>
    rank(left) - rank(right) || entityLabel(a, left).localeCompare(entityLabel(b, right), uiLocale()))
    .map(([id, state]) => `<option value="${escape(id)}">${escape(entityLabel(id, state))}</option>`).join("");
  const choices = [
    ["schedule", "calendar-clock", "◷", tr("Manuell und nach Zeitplan"), tr("Schalte selbst oder lege Uhrzeiten fest.")],
    ["entity", "toggle-switch-outline", "⊙", tr("Schalter oder Helfer"), tr("Das Display folgt dem Zustand einer Entität.")],
    ["motion", "motion-sensor", "≋", tr("Bewegung oder Präsenz"), tr("Bei Bewegung ein, nach einer Wartezeit aus.")],
  ];
  return `<fieldset class="power-modes" aria-label="${tr("Was schaltet das Display?")}">
    ${choices.map(([value, icon, fallback, label, description]) => `<label><input type="radio" name="power-mode" data-power-control="mode"
      value="${value}" ${control.mode === value ? "checked" : ""}><span>${uiIcon(icon, fallback)}
      <span class="power-mode-copy"><strong>${label}</strong><small>${description}</small></span></span></label>`).join("")}
    </fieldset>
    ${control.mode === "schedule" ? "" : `<label>${control.mode === "motion" ? tr("Bewegungs- oder Präsenzsensor") : tr("Entität für Ein und Aus")}
      <input data-power-control="entity" list="power-entities" placeholder="${control.mode === "motion" ? "binary_sensor.…" : "input_boolean.…"}"
        autocomplete="off" spellcheck="false" value="${escape(control.entity)}"></label><datalist id="power-entities">${options}</datalist>
      ${control.mode === "motion" ? `<label>${tr("Ohne Bewegung ausschalten nach (Sekunden)")}
        <input data-power-control="off_delay" type="number" min="0" max="86400" step="1" value="${control.off_delay}"></label>` : ""}
      <p class="muted">${tr("Ein «Aus»-Zeitfenster hat Vorrang vor der Entität. Manuelles Schalten gilt bis zum nächsten Wechsel.")}</p>`}`;
}

export function weekdayPicker(days, attribute, legend = tr("Wochentage")) {
  return `<fieldset class="weekdays"><legend>${legend}</legend>
    ${weekdays.map((name, index) => `<label><input type="checkbox" ${attribute}="${index}" ${days.includes(index) ? "checked" : ""}><span>${tr(name)}</span></label>`).join("")}
  </fieldset>`;
}

export function planRuleSummary(rule) {
  const when = [rule.at, rule.until].filter(Boolean).join("–") || tr("Uhrzeit wählen");
  const days = rule.days.length === 7 ? tr("Täglich") : weekdays.filter((_, index) => rule.days.includes(index)).map((day) => tr(day)).join(", ") || tr("Tage wählen");
  const label = rule.kind === "power" ? (rule.value ? tr("Display einschalten") : tr("Display ausschalten")) :
    rule.value === "sensor" ? tr("Helligkeit dem Sensor überlassen") : Number.isFinite(rule.value) ? tr("{0} % Helligkeit", rule.value) : tr("Helligkeit");
  return { label, when: `${days} · ${when}` };
}

export function ruleForms(rules, escape, openRules) {
  if (!rules.length) return `<p class="muted plan-empty">${tr("Noch keine Zeitpläne")}</p>`;
  const option = (value, label, selected) => `<option value="${escape(value)}" ${selected ? "selected" : ""}>${escape(label)}</option>`;
  return rules.map((rule) => {
    const shown = rule.kind === "power" ? `<label>Display<select data-plan-field="power">
        ${option("on", tr("Ein"), rule.value)}${option("off", tr("Aus"), !rule.value)}</select></label>
        <label>${tr("Ende (optional)")}<input data-plan-field="until" type="time" value="${escape(rule.until)}" aria-describedby="end-${escape(rule.id)}"></label>`
        : `<label>${tr("Helligkeitsmodus")}<select data-plan-field="brightness-mode">${option("fixed", tr("Fest"), rule.value !== "sensor")}
          ${option("sensor", tr("Helligkeitssensor"), rule.value === "sensor")}</select></label>
          ${rule.value === "sensor" ? "" : `<label>${tr("Helligkeit in %")}<input data-plan-field="brightness" type="number" min="0" max="100" value="${rule.value}"></label>`}`;
    const summary = planRuleSummary(rule);
    const key = escape(rule.id);
    return `<details class="plan-rule" data-rule-id="${key}" ${openRules.has(rule.id) ? "open" : ""}>
      <summary><span class="plan-summary-icon">${rule.kind === "power" ? uiIcon("monitor", "▣") : uiIcon("brightness-6", "☼")}</span>
        <span><strong data-plan-summary-label>${escape(summary.label)}</strong><small data-plan-summary-time>${escape(summary.when)}</small></span>
        <span class="live-pill" data-plan-live hidden></span>${uiIcon("chevron-down", "⌄")}</summary>
      <div class="plan-rule-editor">
      <div class="form plan-fields"><label>${rule.kind === "brightness" ? tr("Uhrzeit") : tr("Beginn")}<input data-plan-field="at" type="time" value="${escape(rule.at)}"></label>${shown}</div>
      ${weekdayPicker(rule.days, "data-weekday", tr("Wochentage des Beginns"))}
      <div class="plan-rule-footer">${rule.kind === "power" ? `<small id="end-${key}">${tr("Am Ende wechselt das Display zurück. Ohne Ende schaltet es einmal.")}</small>` : ""}
      ${iconButton("plan-remove", "trash-can-outline", tr("Zeitplan entfernen"), "×", 'data-key="' + key + '"')}</div>
      </div></details>`;
  }).join("");
}
