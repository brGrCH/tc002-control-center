import { tr } from "./i18n.js";
import { entityField } from "./entity-fields.js";

export function options(entries, current, escape) {
  return entries.map(([key, label]) => `<option value="${escape(key)}" ${current === key ? "selected" : ""}>${escape(label)}</option>`).join("");
}

export function attributeOptions(attributes, current, escape) {
  const list = Object.entries(attributes || {}).filter(([key, value]) => key !== "friendly_name" &&
    key !== "unit_of_measurement" && ["string", "number", "boolean"].includes(typeof value)).map(([key]) => [key, key]);
  if (current && !list.some(([key]) => key === current)) list.push([current, current]);
  list.sort(([left], [right]) => left.localeCompare(right));
  return options([["", tr("Zustand der Entität")], ...list], current || "", escape);
}

export function readingFields(region, state, escape) {
  const chart = region.type === "chart";
  const units = [["", tr("Einheit der Entität")], ...["°C", "°F", "K", "W", "kW", "Wh", "kWh"].map((unit) => [unit, unit])];
  return `<details class="studio-details" data-advanced-reading ${(region.attribute || region.operation || region.summary ||
    region.secondary_entity || region.unit_auto || region.display_unit || region.scale_unit) ? "open" : ""}>
    <summary>${chart ? tr("Zweite Datenreihe") : tr("Messwert und Berechnung")}</summary>
    ${chart ? "" : `<label>${tr("Wert anzeigen")}<select data-field="attribute">${attributeOptions(state?.attributes, region.attribute, escape)}</select></label>
    <label>${tr("Auswertung")}<select data-field="summary">${options([
      ["", tr("Aktueller Wert")], ["trend", tr("Trend der letzten Stunde")], ["daily_min", tr("Tagesminimum")], ["daily_max", tr("Tagesmaximum")],
    ], region.summary || "", escape)}</select></label>
    <label>${tr("Berechnung")}<select data-field="operation">${options([
      ["", tr("Ohne Berechnung")], ["add", "+"], ["subtract", "−"], ["multiply", "×"], ["divide", "÷"],
    ], region.operation || "", escape)}</select></label>
    <label class="check"><input type="checkbox" data-field="unit_auto" ${region.unit_auto ? "checked" : ""}> ${tr("Einheit automatisch umschalten (W/kW, Wh/kWh)")}</label>`}
    ${entityField(tr("Zweite Entität"), region.secondary_entity || "", 'data-field="secondary_entity"', escape)}
    ${region.type === "text" ? `<label>${tr("Angezeigte Einheit")}<select data-field="display_unit">${options(units, region.display_unit || "", escape)}</select></label>
    <label class="check"><input type="checkbox" data-field="show_sign" ${region.show_sign ? "checked" : ""}> ${tr("Pluszeichen bei positiven Werten")}</label>` : ""}
    <label>${tr("Einheit der Skala und Farbgrenzen")}<select data-field="scale_unit">${options(units, region.scale_unit || "", escape)}</select></label>
    ${chart ? `<label class="check"><input type="checkbox" data-field="unit_auto" ${region.unit_auto ? "checked" : ""}> ${tr("Diagrammskala in W oder Wh")}</label>
    <label>${tr("Farbe der zweiten Datenreihe")}<input type="color" data-field="secondary_color" value="${escape(region.secondary_color || "#FFAE55")}"></label>` : ""}
    </details>`;
}

export function scrollFields(region, escape) {
  return `<details class="studio-details" data-scroll-options><summary>${tr("Lauftext einstellen")}</summary>
    <div class="form">
    <label>${tr("Bewegung")}<select data-field="scroll_mode">${options([
      ["loop", tr("Fortlaufend")], ["bounce", tr("Hin und her")], ["wrap", tr("Einmal durchlaufen")],
    ], region.scroll_mode || "loop", escape)}</select></label>
    <label>${tr("Geschwindigkeit (%)")}<input type="number" data-field="scroll_speed" min="1" max="500" value="${region.scroll_speed ?? ""}" placeholder="${tr("Uhreinstellung")}"></label>
    <label>${tr("Pause (ms)")}<input type="number" data-field="scroll_hold" min="0" max="10000" value="${region.scroll_hold ?? ""}" placeholder="${tr("Uhreinstellung")}"></label>
    </div></details>`;
}

export function appRuleFields(draft, escape) {
  const rule = draft.duration_when;
  return `<details class="studio-details" ${rule || draft.hide_when_zero ? "open" : ""}>
    <summary>${tr("Dauer- und Sichtbarkeitsregeln")}</summary>
    <label class="check"><input type="checkbox" data-duration-rule-toggle ${rule ? "checked" : ""}> ${tr("Andere Anzeigedauer bei passender Bedingung")}</label>
    ${rule ? `<div class="form">
      ${entityField(tr("Entität"), rule.entity, 'data-duration-rule="entity"', escape)}
      <label>${tr("Vergleich")}<select data-duration-rule="operator">${options([
        ["equals", "="], ["not_equals", "≠"], ["above", ">"], ["at_least", "≥"], ["below", "<"], ["at_most", "≤"],
      ], rule.operator, escape)}</select></label>
      <label>${tr("Vergleichswert")}<input data-duration-rule="threshold" value="${escape(rule.threshold)}" maxlength="120"></label>
      <label>${tr("Dauer in s")}<input data-duration-rule="seconds" type="number" min="1" max="3600" value="${rule.seconds}"></label>
    </div>` : ""}
    ${entityField(tr("Bei 0 ausblenden"), draft.hide_when_zero || "", 'data-doc="hide_when_zero"', escape)}
    </details>`;
}
