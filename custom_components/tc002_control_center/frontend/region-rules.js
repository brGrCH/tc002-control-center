import { onLanguageChange, tr } from "./i18n.js";
import { entityField } from "./entity-fields.js";
import { editorColorField, iconButton, uiIcon } from "./ui.js";
import { animationFields } from "./charts.js";

import { stateOptions } from "./entity-fields.js";

export const numericState = /^([+-]?)(?:([0-9]+)(?:\.([0-9]*))?|\.([0-9]+))(?:[eE]([+-]?[0-9]+))?$/;
export const maxRules = 12;

let comparisons;
onLanguageChange(() => {
  comparisons = {
  equals: tr("Ist gleich"), not_equals: tr("Ist ungleich"), above: tr("Grösser als"),
  at_least: tr("Grösser oder gleich"), below: tr("Kleiner als"), at_most: tr("Kleiner oder gleich"),
};
});
export let ruleActions;
onLanguageChange(() => {
  ruleActions = {
  text: { color: tr("Textfarbe"), text: tr("Ersatztext"), scroll: tr("Lauftext"), hide: tr("Sichtbarkeit"), animation: "Animation" },
  bar: { color: tr("Füllfarbe"), track: tr("Spurfarbe"), hide: tr("Sichtbarkeit") },
  chart: { color: tr("Diagrammfarbe"), hide: tr("Sichtbarkeit") },
  line: { color: tr("Linienfarbe"), hide: tr("Sichtbarkeit") },
  icon: { tint: tr("Icon-Farbe"), bitmap: tr("Icon-Motiv"), hide: tr("Sichtbarkeit") },
};
});

export function regionRules(region) {
  if (region.rules) return region.rules;
  const rule = region.rule;
  return rule ? [{ operator: rule.operator, threshold: rule.threshold, effects: { [rule.action]: rule.value ?? true } }] : [];
}

export function regionRuleStatus(rule, state) {
  if (state == null || ["unknown", "unavailable", ""].includes(state)) return null;
  const threshold = rule.threshold.trim();
  if (!threshold) return null;
  if (rule.operator === "equals") return state === threshold;
  if (rule.operator === "not_equals") return state !== threshold;
  const value = state.trim();
  if (!numericState.test(value) || !numericState.test(threshold)) return null;
  const number = Number(value);
  const limit = Number(threshold);
  if (!Number.isFinite(number) || !Number.isFinite(limit)) return null;
  if (rule.operator === "above") return number > limit;
  if (rule.operator === "at_least") return number >= limit;
  if (rule.operator === "below") return number < limit;
  return number <= limit;
}

export function resolveRules(region, states) {
  const effects = {};
  const trace = regionRules(region).map((rule) => {
    const state = states[rule.entity ?? region.entity]?.state;
    const match = regionRuleStatus(rule, state);
    const applied = [];
    const overridden = [];
    if (match) {
      for (const [property, value] of Object.entries(rule.effects)) {
        if (Object.hasOwn(effects, property)) overridden.push(property);
        else {
          effects[property] = value;
          applied.push(property);
        }
      }
    }
    return { state, match, applied, overridden };
  });
  return { effects, trace };
}

export function newRegionRule(region, state) {
  const numeric = numericState.test(state?.trim() || "");
  const action = region.type === "icon" ? "tint" : "color";
  return { operator: numeric ? "above" : "equals", threshold: "", effects: { [action]: defaultRuleValue(region, action) } };
}

export function defaultRuleValue(region, action) {
  if (action === "color" || action === "tint") return "#FF5533";
  if (action === "track") return "#602010";
  if (action === "text") return "";
  if (action === "scroll") return !region.scroll;
  if (action === "hide") return true;
  if (action === "bitmap") return structuredClone(region.bitmap);
  if (action === "animation") return { mode: "blink", period: 2400 };
}

function compatibleChange(property, kind) {
  if ((property === "color" || property === "tint") && kind === "icon") return "tint";
  if (property === "tint" && kind !== "icon") return "color";
  return property;
}

export function copyRules(source, region) {
  return source.flatMap((rule) => {
    const effects = {};
    for (const [property, value] of Object.entries(rule.effects)) {
      const key = compatibleChange(property, region.type);
      if (key in ruleActions[region.type] && (key !== "color" || value !== null)) effects[key] = structuredClone(value);
    }
    return Object.keys(effects).length ? [{ ...rule, effects }] : [];
  });
}

export function regionRuleForm(region, escape, hasPreset, states = {}) {
  const rules = regionRules(region);
  const enabled = rules.length < maxRules;
  const labels = ruleActions[region.type];
  const option = (key, label, selected) =>
    '<option value="' + key + '"' + (key === selected ? " selected" : "") + '>' + label + '</option>';
  const disabled = (condition) => condition ? " disabled data-editor-disabled" : "";
  const rows = rules.map((rule, index) => {
    const effects = Object.entries(rule.effects).map(([action, value]) => {
      const field = ' data-effect-value="' + action + '"';
      let control;
      if (["color", "track", "tint"].includes(action)) {
        control = (action === "tint" ? '<label class="check"><input type="checkbox" data-effect-original' +
          (value == null ? " checked" : "") + `> ${tr("Originalfarben")}</label>` : "") + (value == null ? "" :
          editorColorField(labels[action], value, field, escape));
      } else if (action === "text") {
        control = `<label>${tr("Ersatztext")}<input` + field + ' maxlength="120" value="' + escape(value) + '"></label>';
      } else if (action === "animation") {
        control = animationFields(value, "rule", escape);
      } else if (action === "scroll" || action === "hide") {
        const names = action === "scroll" ? [tr("Bei Überlänge bewegen"), tr("Statisch")] : [tr("Ausblenden"), tr("Einblenden")];
        control = '<label>' + labels[action] + '<select' + field + '>' +
          option("on", names[0], value ? "on" : "off") + option("off", names[1], value ? "on" : "off") + '</select></label>';
      } else {
        control = `<button data-action="icon-rule" data-key="${escape(region.id)}">${tr("Motiv ändern · {0}", escape(value.name))}</button>`;
      }
      const removable = Object.keys(rule.effects).length > 1;
      return `<div class="rule-effect">${control}${removable ? iconButton("region-rule-effect-remove", "close",
        tr("{0} entfernen", labels[action]), "×", `data-key="${action}"`) : ""}</div>`;
    }).join("");
    const available = Object.entries(labels).filter(([key]) => !Object.hasOwn(rule.effects, key));
    const source = Object.hasOwn(rule, "entity") ? "own" : "element";
    return `<fieldset class="element-rule form" data-rule-index="${index}"><legend>${tr("Regel")} ${index + 1}</legend>
      <div class="rule-card-header">
        <small data-region-rule-status></small>
        <div class="rule-tools rule-row-tools" role="group" aria-label="${tr("Regel {0} verwalten", index + 1)}">
          ${iconButton("region-rule-up", "chevron-up", tr("Regel nach oben verschieben"), "↑", disabled(index === 0))}
          ${iconButton("region-rule-down", "chevron-down", tr("Regel nach unten verschieben"), "↓", disabled(index === rules.length - 1))}
          ${iconButton("region-rule-copy", "content-copy", tr("Regel duplizieren"), "⧉", disabled(!enabled))}
          ${iconButton("region-rule-remove", "trash-can-outline", tr("Regel entfernen"), "×")}
        </div></div>
      <div class="rule-part">
        <h4>${tr("Wenn")}</h4>
        <label>${tr("Entität")}<select data-region-rule="source">
          ${option("element", tr("Entität des Elements"), source)}${option("own", tr("Andere Entität"), source)}</select></label>
        ${source === "own" ? entityField(tr("Regel-Entität"), rule.entity, 'data-region-rule="entity"', escape) : ""}
        <div class="pair"><label>${tr("Vergleich")}<select data-region-rule="operator">
          ${Object.entries(comparisons).map(([key, label]) => option(key, label, rule.operator)).join("")}</select></label>
          <label>${tr("Vergleichswert")}<input data-region-rule="threshold" list="element-rule-state-${index}" maxlength="120" placeholder="${tr("z. B. 1200 oder on")}"
            value="${escape(rule.threshold)}"></label></div>
        <datalist id="element-rule-state-${index}">${stateOptions(rule.entity ?? region.entity, states[rule.entity ?? region.entity], escape)}</datalist>
      </div>
      <div class="rule-part"><h4>${tr("Dann")}</h4>${effects}
        ${available.length ? `<label class="rule-add-effect"><span class="sr-only">${tr("Weitere Änderung")}</span><select data-region-rule="add-effect">
          ${option("", tr("Weitere Änderung auswählen"), "")}${available.map(([key, label]) => option(key, label)).join("")}</select></label>` : ""}
      </div></fieldset>`;
  }).join("");
  return `<section class="region-rules form">
    <div class="section-heading"><h3>${tr("Elementregeln")}</h3><button class="with-icon" data-action="region-rule-add"${disabled(!enabled)}>${uiIcon("plus", "+")} ${tr("Regel hinzufügen")}</button></div>
    ${rules.length > 1 ? `<small>${tr("Bei gleicher Änderung gilt die erste passende Regel.")}</small>` : ""}
    ${rows}<div class="rule-tools">
    ${rules.length ? `<button class="with-icon" data-action="region-rule-preset-save">${uiIcon("bookmark-outline", "◇")} ${tr("Als Vorgabe merken")}</button>` : ""}
    ${hasPreset ? `<button class="with-icon" data-action="region-rule-preset-load"${disabled(!enabled)}>${uiIcon("bookmark-plus-outline", "+")} ${tr("Vorgabe hinzufügen")}</button>` : ""}
    </div></section>`;
}
