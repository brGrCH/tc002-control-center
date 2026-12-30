import { onLanguageChange, tr } from "./i18n.js";
import { stateOptions, entityField } from "./entity-fields.js";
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

const nativeIcons = Object.freeze({
  Time: ["clock-outline", "◷"], Date: ["calendar-month-outline", "▣"],
  Temperature: ["thermometer", "♨"], Humidity: ["water-percent", "◈"],
  Battery: ["battery", "▱"], Status: ["information-outline", "ⓘ"],
});

export function appThumbnail(key, name, escape, origin) {
  const nativeIcon = origin === "builtin" && Object.hasOwn(nativeIcons, key) && nativeIcons[key];
  const fallback = nativeIcon || (origin === "script" ? ["script-text-outline", "▤"] : ["dots-grid", "▦"]);
  const words = String(name || key).match(/[\p{L}\p{N}]+/gu) || [];
  const initials = words.length > 1 ? words[0][0] + words[1][0] : (words[0] || "").slice(0, 2);
  const placeholder = !nativeIcon && origin && initials
    ? `<span class="app-placeholder" aria-hidden="true">${uiIcon(...fallback)}${escape(initials.toUpperCase())}</span>`
    : uiIcon(...fallback);
  return `<div class="app-thumb" data-thumb="${escape(key)}">
    ${placeholder}<canvas width="52" height="16" hidden aria-label="${tr("Vorschau für {0}", escape(name))}"></canvas>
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

export function visibilityRuleFields(rule, escape, states = {}) {
  const option = (value, label, current) => `<option value="${value}" ${value === current ? "selected" : ""}>${label}</option>`;
  const mode = `<label>${tr("Wann ist die App sichtbar?")}
    <select data-app-visibility-field="mode">
      ${option("", tr("Ohne Bedingung"), rule.mode)}
      ${option("show_when", tr("Nur einblenden, wenn …"), rule.mode)}
      ${option("hide_when", tr("Ausblenden, wenn …"), rule.mode)}
    </select></label>`;
  if (!rule.mode) return mode;
  const rows = rule.conditions.map((condition, index) => {
    const numeric = !["equals", "not_equals"].includes(condition.operator);
    const valueField = condition.operator === "is_today"
      ? `<p class="muted">${tr("Es gilt das Datum in der Zeitzone von Home Assistant.")}</p>`
      : `<label>${numeric ? tr("Schwellenwert") : tr("Zustand")}<input data-app-visibility-field="threshold" maxlength="120"
          ${numeric ? `inputmode="decimal" placeholder="${tr("z. B. 1200")}"` : `list="visibility-values-${index}" placeholder="${tr("z. B. on")}"`}
          value="${escape(condition.threshold ?? "")}"></label>
        ${numeric ? "" : `<datalist id="visibility-values-${index}">${stateOptions(condition.entity, states[condition.entity], escape)}</datalist>`}`;
    return `<fieldset class="visibility-condition" data-visibility-condition="${index}">
      <legend>${tr("Bedingung")} ${index + 1}</legend>
      <div class="section-heading">
        ${entityField(tr("Entität"), condition.entity, 'data-app-visibility-field="entity"', escape)}
        ${iconButton("app-times-condition-remove", "trash-can-outline", tr("Bedingung {0} entfernen", index + 1), "×",
          `data-key="${index}" ${rule.conditions.length <= 1 ? "disabled" : ""}`)}
      </div>
      <div class="pair">
        <label>${tr("Vergleich")}<select data-app-visibility-field="operator">${Object.entries(visibilityOperators)
          .map(([value, label]) => option(value, label, condition.operator)).join("")}
          ${option("is_today", tr("Datum ist heute"), condition.operator)}</select></label>
        ${valueField}
      </div>
    </fieldset>`;
  }).join("");
  return `${mode}
    ${rule.conditions.length > 1 ? `<label>${tr("Bedingungen verknüpfen")}<select data-app-visibility-field="match">
      ${option("all", tr("Alle müssen zutreffen (UND)"), rule.match)}${option("any", tr("Mindestens eine muss zutreffen (ODER)"), rule.match)}
    </select></label>` : ""}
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
