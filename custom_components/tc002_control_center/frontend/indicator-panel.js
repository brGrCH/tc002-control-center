import { tr } from "./i18n.js";
import { iconButton, uiIcon } from "./ui.js";
import { visibilityOperators } from "./dashboard.js";

export const initialIndicator = ({ color, blinkMs, fadeMs } = { color: "#FFFFFF", blinkMs: 0, fadeMs: 0 }) => ({
  color: color === "#000000" ? "#FFFFFF" : color,
  effect: fadeMs ? "fade" : blinkMs ? "blink" : "steady", period: fadeMs || blinkMs || 500,
});

const indicatorEffects = () => [["steady", tr("Dauerhaft")], ["blink", tr("Blinken")], ["fade", tr("Pulsieren")]];
const indicatorOptions = (options, selected) => options.map(([value, label]) =>
  `<option value="${value}" ${value === selected ? "selected" : ""}>${label}</option>`).join("");
export const indicatorRuleLimit = 6;
export const newIndicatorGradient = () => ({ enabled: true, stops: [
  { value: 0, color: "#20B858" }, { value: 100, color: "#F04432" },
] });
export const newIndicatorRule = () => ({
  entity: "", operator: "equals", threshold: "", power: true, color: "#FFFFFF", effect: "steady", period: 500,
});

export function indicatorsPage() {
  return `<div class="indicator-layout">
    <header class="surface device-now"><div class="surface-header"><h2>${tr("Indikatoren")}</h2></div>
      <p class="muted">${tr("Drei Statuslichter am rechten Rand der Uhr.")}</p>
      <div class="indicator-clock" aria-hidden="true">
        ${[1, 2, 3].map((id) => `<span data-indicator-live="${id}"></span>`).join("")}
      </div>
    </header>
    <p id="indicator-unavailable" class="surface muted" hidden>${tr("Die Indikatorzustände sind gerade nicht verfügbar.")}</p>
    <datalist id="indicator-entities"></datalist>
    <div class="indicator-cards" id="indicator-cards">
      ${[tr("Oben"), tr("Mitte"), tr("Unten")].map((position, index) => `
        <section class="surface control-deck" data-indicator-id="${index + 1}">
          <div class="section-heading"><h3 class="with-icon">${uiIcon("circle-medium", "●")} ${position}</h3>
            <span data-indicator-state class="live-pill"></span></div>
          <label class="indicator-mode">${tr("Steuerung")}<select data-indicator-mode>
            <option value="manual">${tr("Manuell")}</option><option value="rules">${tr("Nach Regeln")}</option>
          </select></label>
          <p data-indicator-match class="muted" role="status" hidden></p>
          <div data-indicator-automation hidden>
            <p class="muted">${tr("Die erste passende Regel gilt. Ohne Treffer bleibt das Licht aus.")}</p>
            <div data-indicator-rules></div>
            <button class="with-icon" data-action="indicator-rule-add" data-key="${index + 1}">
              ${uiIcon("plus", "+")} ${tr("Regel hinzufügen")}</button>
          </div>
          <div data-indicator-rule-actions class="section-buttons" hidden>
            <button data-action="indicator-rules-discard" data-key="${index + 1}">${tr("Verwerfen")}</button>
            <button data-action="indicator-rules-save" data-key="${index + 1}" class="primary">${tr("Steuerung speichern")}</button>
          </div>
          <div data-indicator-manual>
            <div data-indicator-controls class="form"></div>
            <div class="section-buttons">
              <button data-action="indicator-off" data-key="${index + 1}">${tr("Ausschalten")}</button>
              <button data-action="indicator-discard" data-key="${index + 1}" hidden>${tr("Verwerfen")}</button>
              <button data-action="indicator-save" data-key="${index + 1}" class="primary"></button>
            </div>
          </div>
        </section>`).join("")}</div></div>`;
}

export function indicatorFields(config) {
  return `<label>${tr("Farbe")}<input type="color" data-indicator-field="color" value="${config.color}"></label>
    <label>${tr("Effekt")}<select data-indicator-field="effect">
      ${indicatorOptions(indicatorEffects(), config.effect)}
    </select></label>
    ${config.effect === "steady" ? "" : `<label>${tr("Periode in ms")}<input data-indicator-field="period"
      type="number" min="1" max="65535" step="1" value="${Number.isInteger(config.period) ? config.period : ""}"></label>`}`;
}

export function indicatorRuleFields(rule, index, count, number, escape) {
  const config = { ...newIndicatorRule(), ...rule };
  const gradient = config.gradient;
  const controls = [
    ["up", "chevron-up", "Regel nach oben verschieben", "↑", index === 0],
    ["down", "chevron-down", "Regel nach unten verschieben", "↓", index === count - 1],
    ["delete", "trash-can-outline", "Regel entfernen", "×", false],
  ].map(([action, icon, label, fallback, disabled]) => iconButton(`indicator-rule-${action}`, icon, tr(label), fallback,
    `data-key="${number}" data-rule-index="${index}" ${disabled ? "data-edge disabled" : ""}`)).join("");
  const effectFields = `<div class="pair">
      <label>${tr("Effekt")}<select data-indicator-rule-field="effect">${indicatorOptions(indicatorEffects(), config.effect)}</select></label>
      ${config.effect === "steady" ? "" : `<label>${tr("Periode in ms")}<input type="number" min="1" max="65535"
        data-indicator-rule-field="period" value="${escape(config.period)}"></label>`}</div>`;
  const stops = gradient?.stops.map(({ value, color }, stop) => `<div class="indicator-stop">
    <label>${tr("Schwellenwert")}<input data-indicator-rule-field="value" data-stop="${stop}" type="number" step="any" value="${escape(value)}"></label>
    <label>${tr("Farbe")}<input data-indicator-rule-field="stop-color" data-stop="${stop}" type="color" value="${escape(color)}"></label>
    ${gradient.stops.length > 2 ? iconButton("indicator-rule-stop-delete", "minus", tr("Farbstützpunkt entfernen"), "−",
      `data-key="${number}" data-rule-index="${index}" data-stop="${stop}"`) : ""}</div>`).join("");
  return `<fieldset class="indicator-rule" data-indicator-rule="${index}">
    <legend>${tr("Regel {0}", index + 1)}</legend>
    <div class="section-buttons indicator-order">${controls}</div>
    <label>${tr("Entität")}<input list="indicator-entities" data-indicator-rule-field="entity"
      value="${escape(config.entity)}" maxlength="255" autocomplete="off" spellcheck="false"></label>
    <div class="pair">
      <label>${tr("Vergleich")}<select data-indicator-rule-field="operator">${indicatorOptions(Object.entries(visibilityOperators), config.operator)}</select></label>
      <label>${tr("Vergleichswert")}<input maxlength="120" data-indicator-rule-field="threshold" value="${escape(config.threshold)}"></label>
    </div>
    <label>${tr("Aktion")}<select data-indicator-rule-field="power">
      ${indicatorOptions([["on", tr("Einschalten")], ["off", tr("Ausschalten")]], config.power ? "on" : "off")}
    </select></label>
    ${config.power ? `${effectFields}<label>${tr("Farbmodus")}<select data-indicator-rule-field="color-mode">
      ${indicatorOptions([["solid", tr("Einzelfarbe")], ["gradient", tr("Verlauf nach Messwert")]], gradient?.enabled ? "gradient" : "solid")}
    </select></label>
    ${gradient?.enabled ? `<div class="indicator-gradient">
      <div data-indicator-gradient class="indicator-gradient-strip" aria-hidden="true"></div>
      <p class="muted">${tr("Der Messwert dieser Entität bestimmt die Farbe zwischen den Farbstützpunkten.")}</p>
      ${stops}${gradient.stops.length >= 3 ? "" : `<button data-action="indicator-rule-stop-add" data-key="${number}"
        data-rule-index="${index}">${tr("Farbe hinzufügen")}</button>`}</div>` :
      `<label>${tr("Farbe")}<input data-indicator-rule-field="color" type="color" value="${escape(config.color)}"></label>`}` : ""}
  </fieldset>`;
}
