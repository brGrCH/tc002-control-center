import { tr } from "./i18n.js";
import { uiIcon } from "./ui.js";

export function entityField(label, value, attributes, escape, filter = "all") {
  return `<div class="entity-field" data-entity-field data-entity-filter="${filter}">
    <div class="entity-field-controls">
      <label>${label}<input ${attributes} data-entity-input type="text" maxlength="255" spellcheck="false"
        autocomplete="off" placeholder="${tr("Entitäts-ID eingeben")}" value="${escape(value)}"></label>
      <button type="button" class="with-icon" data-action="entity-picker-open" aria-haspopup="dialog"
        aria-label="${tr("{0} suchen", label)}">${uiIcon("magnify", "⌕")} ${tr("Suchen")}</button>
    </div>
    <small class="muted" data-entity-reading role="status"></small>
  </div>`;
}

export function entityName(id, state) {
  return state?.attributes?.friendly_name || id;
}

export function entityValue(state) {
  if (!state || state.state == null || ["unavailable", "unknown", ""].includes(state.state)) return tr("Nicht verfügbar");
  return [state.state, state.attributes?.unit_of_measurement].filter(Boolean).join(" ");
}

function stateChoices(id, state) {
  const deviceClass = state?.attributes?.device_class;
  const pairs = id.startsWith("person.") || id.startsWith("device_tracker.") ? [["home", "Zuhause"], ["not_home", "Abwesend"]] :
    id.startsWith("binary_sensor.") && ["door", "garage_door", "window", "opening"].includes(deviceClass) ?
      [["on", "Offen"], ["off", "Geschlossen"]] :
    /^(binary_sensor|switch|light|input_boolean)\./.test(id) ? [["on", "Ein"], ["off", "Aus"]] : [];
  const choices = new Map(pairs.map(([value, label]) => [value, tr(label)]));
  const options = state?.attributes?.options;
  if (Array.isArray(options)) {
    for (const value of options) if (typeof value === "string" && !choices.has(value)) choices.set(value, value);
  }
  if (state?.state && !["unknown", "unavailable"].includes(state.state) && !choices.has(state.state)) {
    choices.set(state.state, state.state);
  }
  return choices;
}

export function stateLabel(id, state, value) {
  return stateChoices(id, state).get(value) ?? value;
}

export function stateOptions(id, state, escape) {
  return Array.from(stateChoices(id, state), ([value, label]) =>
    `<option value="${escape(value)}" label="${escape(label)}"></option>`).join("");
}

export function updateEntityFields(area, states) {
  for (const field of area.querySelectorAll("[data-entity-field]")) {
    const input = field.querySelector("[data-entity-input]");
    const button = field.querySelector('[data-action="entity-picker-open"]');
    const status = field.querySelector("[data-entity-reading]");
    const id = input.value.trim();
    button.disabled = input.disabled;
    const state = states[id];
    const message = id ? tr("{0} · Aktuell {1}", entityName(id, state), entityValue(state)) : "";
    if (status.textContent !== message) status.textContent = message;
  }
}
