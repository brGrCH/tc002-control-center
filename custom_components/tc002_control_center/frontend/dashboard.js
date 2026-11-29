import { onLanguageChange, tr } from "./i18n.js";
import { iconButton, uiIcon } from "./ui.js";

export let volumeControls;
onLanguageChange(() => {
  volumeControls = `<div class="display-controls dashboard-volume">
  <label class="brightness-slider">${uiIcon("volume-high", "♪")}<span class="sr-only">${tr("Lautstärke")}</span>
    <input data-dashboard-volume type="range" aria-label="${tr("Lautstärke")}" min="0" max="100" value="50">
    <output id="dashboard-volume-label">—</output></label>
  ${iconButton("display-volume", "check", tr("Lautstärke übernehmen"), "✓", "hidden")}
</div>`;
});

export function appThumbnail(key, name, escape) {
  return `<div class="app-thumb" data-thumb="${escape(key)}">
    ${uiIcon("dots-grid", "▦")}<canvas width="52" height="16" hidden aria-label="${tr("Vorschau für {0}", escape(name))}"></canvas>
  </div>`;
}

export function manualAppEnabled(app) {
  return app?.visibilityRule && typeof app.manualEnabled === "boolean" ? app.manualEnabled : app?.enabled !== false;
}

export function inAppRotation(app) {
  return app.editable && (app.inLoop || app.scheduledHidden || app.ruleHidden);
}

export function appVisibilityStatuses(app, nextWindow = "") {
  if (!app) return [];
  const manuallyHidden = app.visibilityRule ? !manualAppEnabled(app) :
    app.enabled === false && !app.scheduledHidden;
  if (manuallyHidden) return [{ label: app.inLoop ? tr("Manuelle Ausblendung noch offen") : tr("Manuell ausgeblendet"),
    icon: "eye-off-outline", fallback: "⊘" }];
  const result = [];
  if (app.scheduledHidden) result.push({ label: tr("Durch Zeitplan ausgeblendet") + (nextWindow ? " bis " + nextWindow : ""),
    icon: "calendar-clock", fallback: "◷" });
  if (app.ruleHidden) result.push({ label: app.ruleUnavailable ? tr("Durch Regel ausgeblendet · Zustand fehlt") : tr("Durch Regel ausgeblendet"),
    icon: "filter-outline", fallback: "◇" });
  else if (app.ruleUnavailable) result.push({ label: tr("Regel wartet auf Entitätszustand"), icon: "filter-outline", fallback: "◇" });
  if (app.visibilityRule && !app.inLoop && !result.length) {
    result.push({ label: tr("Einblendung auf der Uhr noch offen"), icon: "clock-outline", fallback: "◷" });
  }
  return result;
}

export let visibilityOperators;
onLanguageChange(() => {
  visibilityOperators = {
  equals: tr("Ist gleich"), not_equals: tr("Ist ungleich"), above: tr("Grösser als"), at_least: tr("Mindestens"),
  below: tr("Kleiner als"), at_most: tr("Höchstens"),
};
});

export function newVisibilityCondition() {
  return { entity: "", operator: "equals", threshold: "" };
}

export function visibilityRuleFields(rule, states, escape) {
  const option = (value, label, current) => `<option value="${value}" ${value === current ? "selected" : ""}>${label}</option>`;
  const mode = `<label>${tr("Wann ist die App sichtbar?")}
    <select data-app-visibility-field="mode">
      ${option("", tr("Ohne Bedingung"), rule.mode)}
      ${option("show_when", tr("Nur einblenden, wenn …"), rule.mode)}
      ${option("hide_when", tr("Ausblenden, wenn …"), rule.mode)}
    </select></label>`;
  if (!rule.mode) return mode;
  const entityOptions = Object.entries(states).sort(([a], [b]) => a.localeCompare(b)).map(([id, state]) =>
    `<option value="${escape(id)}">${escape(state.attributes?.friendly_name || id)}</option>`).join("");
  const rows = rule.conditions.map((condition, index) => {
    const numeric = !["equals", "not_equals"].includes(condition.operator);
    return `<fieldset class="visibility-condition" data-visibility-condition="${index}">
      <legend>${tr("Bedingung")} ${index + 1}</legend>
      <div class="section-heading">
        <label>${tr("Entität")}<input data-app-visibility-field="entity" list="visibility-entities" maxlength="255"
          spellcheck="false" autocomplete="off" placeholder="${tr("z. B. binary_sensor.anwesenheit")}"
          value="${escape(condition.entity)}"></label>
        ${iconButton("app-times-condition-remove", "trash-can-outline", tr("Bedingung {0} entfernen", index + 1), "×",
          `data-key="${index}" ${rule.conditions.length <= 1 ? "disabled" : ""}`)}
      </div>
      <small data-visibility-current></small>
      <div class="pair">
        <label>${tr("Vergleich")}<select data-app-visibility-field="operator">${Object.entries(visibilityOperators)
          .map(([value, label]) => option(value, label, condition.operator)).join("")}</select></label>
        <label>${numeric ? tr("Schwellenwert") : tr("Zustand")}<input data-app-visibility-field="threshold" maxlength="120"
          ${numeric ? `inputmode="decimal" placeholder="${tr("z. B. 1200")}"` : `list="visibility-values" placeholder="${tr("z. B. on")}"`}
          value="${escape(condition.threshold)}"></label>
      </div>
    </fieldset>`;
  }).join("");
  return `${mode}
    ${rule.conditions.length > 1 ? `<label>${tr("Bedingungen verknüpfen")}<select data-app-visibility-field="match">
      ${option("all", tr("Alle müssen zutreffen (UND)"), rule.match)}${option("any", tr("Mindestens eine muss zutreffen (ODER)"), rule.match)}
    </select></label>` : ""}
    <datalist id="visibility-entities">${entityOptions}</datalist>
    <datalist id="visibility-values"><option value="on">${tr("Ein")}</option><option value="off">${tr("Aus")}</option></datalist>
    ${rows}
    <div><button class="with-icon" data-action="app-times-condition-add" ${rule.conditions.length >= 6 ? "disabled" : ""}>
      ${uiIcon("plus", "+")} ${tr("Bedingung hinzufügen")}</button></div>
    <p class="muted">${tr("Schalter und Binärsensoren melden meist")} <code>on</code> ${tr("(ein) oder")} <code>off</code> ${tr("(aus).")}
      ${rule.mode === "show_when" ? tr("Eine fehlende Entität kann die App nicht einblenden.") :
        tr("Eine fehlende Entität löst das Ausblenden nicht aus.")}</p>`;
}

export function rememberedThumbnails(device) {
  try {
    const items = JSON.parse(localStorage.getItem(`tc002-thumbnails-${device}`) || "{}");
    return new Map(Object.entries(items).filter(([, pixels]) => Array.isArray(pixels) && pixels.length === 832));
  } catch {
    return new Map();
  }
}

export function rememberThumbnail(device, items, key, pixels) {
  items.delete(key);
  items.set(key, pixels);
  while (items.size > 50) items.delete(items.keys().next().value);
  try {
    localStorage.setItem(`tc002-thumbnails-${device}`, JSON.stringify(Object.fromEntries(items)));
  } catch {
    // The last frames are still available for this open panel.
  }
}
