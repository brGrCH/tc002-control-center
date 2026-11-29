import { tr } from "./i18n.js";
export function uiIcon(name, fallback = "") {
  return `<ha-icon class="ui-icon" icon="mdi:${name}" aria-hidden="true">${fallback}</ha-icon>`;
}

export function iconButton(action, name, label, fallback, attributes = "") {
  return `<button type="button" class="icon-button" data-action="${action}" aria-label="${label}"
    title="${label}" ${attributes}>${uiIcon(name, fallback)}</button>`;
}

export function editorColorField(label, value, attributes, escape) {
  return `<div class="editor-color"><label>${escape(label)}
    <input type="color" ${attributes} value="${escape(value)}"></label>
    <button type="button" class="with-icon palette-open" data-action="color-palette-open"
      aria-label="${tr("TC002-Farbpalette · {0}", escape(label))}" title="${tr("TC002-Farbpalette")}">
      ${uiIcon("palette-outline", "◐")} TC002</button></div>`;
}

export function colorPaletteDialog(groups, selected, backgroundsFirst, escape) {
  const sections = [["background", tr("Dunkle Flächen")], ["accent", tr("Akzentfarben")]];
  if (!backgroundsFirst) sections.reverse();
  return `<div class="layout-dialog-body color-palette">
    <div class="section-heading"><h2 id="dialog-title">${tr("TC002-Farbpalette")}</h2>
      <button form="color-palette-close" value="close">${tr("Schliessen")}</button></div>
    <p id="dialog-description" class="muted">${tr("Farben für gedimmte TC002-Displays.")}</p>
    ${sections.map(([key, label]) => `<section><h3>${label}</h3><div class="palette-grid">
      ${groups[key].map(({ name, color }) => {
        const black = color === "#000000";
        const detail = black ? tr(" · LEDs aus") : "";
        return `<button type="button" class="palette-swatch" data-action="color-palette-select"
          data-key="${escape(color)}" title="${escape(color)}${detail}" aria-pressed="${color.toLowerCase() === selected}"
          aria-label="${escape(name)} · ${escape(color)}${detail}">
          <span class="palette-chip" style="--swatch:${escape(color)}" aria-hidden="true"></span>
          <span>${escape(name)}${black ? tr(" · aus") : ""}</span></button>`;
      }).join("")}</div></section>`).join("")}
    <form method="dialog" id="color-palette-close"></form></div>`;
}

export function textUnitFields(config, attribute, escape) {
  const visible = config.show_unit !== false;
  const custom = config.unit_source === "custom";
  return `<label class="check"><input type="checkbox" ${attribute}="show_unit" ${visible ? "checked" : ""}> ${tr("Einheit anzeigen")}</label>
    <div class="unit-options" data-unit-options ${visible ? "" : "hidden"}>
      <label>${tr("Einheit")}<select ${attribute}="unit_source">
        <option value="entity" ${custom ? "" : "selected"}>${tr("Einheit der Entität")}</option>
        <option value="custom" ${custom ? "selected" : ""}>${tr("Eigener Text")}</option>
      </select></label>
      <label data-unit-custom ${custom ? "" : "hidden"}>${tr("Eigene Einheit")}<input ${attribute}="unit_text" maxlength="24"
        placeholder="${tr("z. B. °C, ppm oder W")}" value="${escape(config.unit_text)}"></label>
      <label class="check"><input type="checkbox" ${attribute}="unit_space" ${config.unit_space !== false ? "checked" : ""}>
        ${tr("Leerzeichen zwischen Wert und Einheit")}</label>
    </div>`;
}

export function syncTextUnitFields(container, config) {
  const options = container.querySelector("[data-unit-options]");
  if (!options) return;
  options.hidden = config.show_unit === false;
  options.querySelector("[data-unit-custom]").hidden = config.unit_source !== "custom";
}
