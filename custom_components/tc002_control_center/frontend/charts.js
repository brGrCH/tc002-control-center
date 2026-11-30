import { onLanguageChange, tr } from "./i18n.js";
import { editorColorField, iconButton, uiIcon } from "./ui.js";

let chartWindowLabels;
onLanguageChange(() => {
  chartWindowLabels = { 60: tr("1 Stunde"), 360: tr("6 Stunden"), 1440: tr("24 Stunden") };
});
const chartEntityId = /^[a-z0-9_]+\.[a-z0-9_]+$/;
const tc002FirstLight = 918 / 65535;

export function chartKey(entity, window, columns) {
  return columns ? entity + "/" + window + "/" + columns : entity + "/" + window;
}

export function barColumns(region) {
  const width = region.box[2];
  const barWidth = Math.min(width, region.bar_width ?? 1);
  return Math.floor((width - barWidth) / (barWidth + (region.bar_gap ?? 1))) + 1;
}

export function regionChartKey(region, entity = region.entity) {
  return chartKey(entity, region.window, region.chart_type === "bar" && entity === region.entity ? barColumns(region) : null);
}

export function chartQueries(document) {
  const queries = new Map();
  for (const region of document?.regions || []) {
    const { entity, window } = region;
    if (region.type === "chart" && window in chartWindowLabels) {
      for (const id of [entity, region.secondary_entity]) if (id && chartEntityId.test(id)) {
        const columns = region.chart_type === "bar" && id === entity ? barColumns(region) : null;
        queries.set(chartKey(id, window, columns), { entity: id, window, ...(columns && { columns }) });
      }
    } else if (region.attribute?.startsWith("tc002_") && entity && chartEntityId.test(entity)) {
      queries.set(chartKey(entity, region.attribute), { entity, window: region.attribute });
    } else if (region.summary && !region.attribute && entity && chartEntityId.test(entity)) {
      const period = region.summary === "trend" ? 60 : 0;
      queries.set(chartKey(entity, period), { entity, window: period });
    }
  }
  return queries;
}

export function chartFields(region, escape) {
  const options = (values, current) => Object.entries(values).map(([value, label]) =>
    '<option value="' + value + '"' + (value === String(current) ? ' selected' : '') + '>' + label + '</option>').join("");
  return `<label>${tr("Diagrammtyp")}<select data-field="chart_type">` +
    options({ line: tr("Linie"), bar: tr("Säulen") }, region.chart_type) + '</select></label>' +
    `<label>${tr("Zeitraum")}<select data-field="window">` + options(chartWindowLabels, region.window) + '</select></label>' +
    (region.chart_type === "bar" ? `<small>${tr("Jede Säule zeigt den höchsten Messwert im Zeitintervall.")}</small><div class="pair">
      <label>${tr("Balkenbreite in px")}<input data-field="bar_width" type="number" min="1" max="16" step="1" value="${region.bar_width ?? 1}"></label>
      <label>${tr("Abstand in px")}<input data-field="bar_gap" type="number" min="0" max="16" step="1" value="${region.bar_gap ?? 1}"></label>
      </div>` : `<label>${tr("Linienstärke in px")}<input data-field="line_width" type="number" min="1" max="5" step="1" value="${region.line_width ?? 1}"></label>`) +
    `<label>${tr("Skalierung")}<select data-field="scale">` + options({ auto: tr("Automatisch"), fixed: tr("Feste Grenzen") }, region.scale) +
    '</select></label><div class="pair" ' + (region.scale === "fixed" ? '' : 'hidden') + '>' +
    '<label>Minimum<input data-field="min" type="number" step="any" value="' + (region.min ?? 0) + '"></label>' +
    '<label>Maximum<input data-field="max" type="number" step="any" value="' + (region.max ?? 100) + '"></label></div>' +
    editorColorField(tr("Diagrammfarbe"), region.color, 'data-field="color"', escape) +
    '<small data-chart-status></small>';
}

export function chartStatus(region, history) {
  if (!region.entity) return tr("Wähle eine numerische Entität.");
  if (!chartEntityId.test(region.entity)) return tr("Wähle eine gültige Entität.");
  if (region.scale === "fixed" && !(region.max > region.min)) return tr("Das Maximum muss grösser als das Minimum sein.");
  if (!history) return tr("Lade den Verlauf …");
  if (history.status === "no_recorder") return tr("Home Assistant Recorder ist nicht eingerichtet.");
  if (history.status === "unavailable") return tr("Der Verlauf ist gerade nicht erreichbar.");
  if (history.status === "empty") return tr("Kein numerischer Verlauf in diesem Zeitraum.");
  return tr("Verlauf aus Home Assistant");
}

export function gradientStops(gradient) {
  if (!gradient?.enabled || !Array.isArray(gradient.stops) || gradient.stops.length < 2) return null;
  const stops = [...gradient.stops].sort((a, b) => a.value - b.value);
  return stops.every((stop, index) => Number.isFinite(stop.value) && (!index || stop.value > stops[index - 1].value)) ? stops : null;
}

export function defaultGradient(region, history) {
  const readings = (history?.values || []).filter(Number.isFinite);
  const limits = region.type === "bar" ? (region.entity ? [region.min, region.max] : [0, 100]) :
    region.scale === "fixed" ? [region.min, region.max] :
      readings.length ? [Math.min(...readings), Math.max(...readings)] : [0, 100];
  if (!limits.every(Number.isFinite) || limits[0] > limits[1]) limits.splice(0, 2, 0, 100);
  if (limits[0] === limits[1]) {
    limits[0] = Math.max(-1e12, limits[0] - 1);
    limits[1] = Math.min(1e12, limits[1] + 1);
  }
  return { enabled: true, stops: [{ value: limits[0], color: region.color }, { value: limits[1], color: "#FF866A" }] };
}

export function gradientPreview(gradient, background = false) {
  const stops = gradientStops(gradient);
  if (!stops) return "";
  if (background && stops.some(({ value }) => value < 0 || value > 100)) return "";
  const first = background ? 0 : stops[0].value;
  const span = background ? 100 : stops.at(-1).value - first;
  const colours = stops.map((stop) => `${stop.color} ${(stop.value - first) * 100 / span}%`);
  return `linear-gradient(${background && gradient.direction === "vertical" ? "180deg" : "90deg"}, ${colours.join(", ")})`;
}

function gradientControls(gradient, escape, background = false) {
  const rows = gradient.stops.map((stop, index) => `<div class="gradient-point" data-gradient-index="${index}">
    ${editorColorField(tr("Farbe {0}", index + 1), stop.color, 'data-gradient-field="color"', escape)}
    <label>${background ? tr("Position in %") : tr("Farbe bei Wert")}<input type="number" data-gradient-field="value" step="any"
      min="${background ? 0 : -1e12}" max="${background ? 100 : 1e12}"
      value="${Number.isFinite(stop.value) ? escape(stop.value) : ""}"></label>
    ${iconButton("gradient-remove", "close", tr("Farbstützpunkt entfernen"), "×", gradient.stops.length < 3 ? "hidden" : "")}
  </div>`).join("");
  return `<div data-gradient-preview class="gradient-preview" role="img" aria-label="${tr("Vorschau des Farbverlaufs")}"></div>
    <small data-gradient-error hidden>${background ? tr("Jede Farbe braucht eine eigene Position zwischen 0 und 100 %.") :
      tr("Gib für jede Farbe einen eigenen gültigen Wert ein.")}</small>
    ${rows}${gradient.stops.length < 3 ? `<button class="with-icon gradient-add" data-action="gradient-add">${uiIcon("plus", "+")} ${tr("Dritte Farbe")}</button>` : ""}`;
}

export function gradientFields(region, escape) {
  const gradient = region.gradient;
  return `<section class="gradient-settings form" data-gradient-target="value">
    <label class="check"><input type="checkbox" data-gradient-enable ${gradient?.enabled ? "checked" : ""}>
      ${region.type === "text" ? tr("Textfarbe nach Messwert") : region.type === "bar" ? tr("Verlauf für die Füllung") : tr("Diagrammfarbe nach Messwert")}</label>
    ${gradient?.enabled ? `${gradientControls(gradient, escape)}
      <small>${region.type === "text" ? tr("Eine numerische Entität bestimmt die Textfarbe. Sonst gilt die Grundfarbe. ") :
        region.type === "bar" && !region.entity ? tr("Gib die Werte in Prozent an. ") : ""}${tr("Zwischen den angegebenen Werten gehen die Farben fliessend ineinander über.")}${region.rules?.length || region.rule ?
        tr(" Eine passende Farbregel hat Vorrang.") : ""}</small>` : ""}
  </section>`;
}

export function backgroundMode(scope, target, label) {
  const element = target === "element";
  const options = element ? [["none", "Transparent"]] : [];
  const mode = scope.background_gradient?.enabled ? "gradient" : scope.background ? "solid" : "none";
  return `<label>${label || (element ? tr("Element-Hintergrund") : tr("App-Hintergrund"))}<select data-background-mode="${target}">
    ${[...options, ["solid", tr("Einfarbig")], ["gradient", tr("Verlauf")]].map(([value, name]) =>
      `<option value="${value}" ${mode === value ? "selected" : ""}>${name}</option>`).join("")}</select></label>`;
}

export function backgroundOptions(scope, target, escape) {
  const gradient = scope.background_gradient;
  const effect = scope.background_animation;
  const base = effect?.mode === "rainbow" ? "" : gradient?.enabled ? `<div class="gradient-settings form" data-gradient-target="${target}">
    <label>${tr("Richtung")}<select data-gradient-field="direction">
      <option value="horizontal" ${gradient.direction !== "vertical" ? "selected" : ""}>${tr("Waagrecht")}</option>
      <option value="vertical" ${gradient.direction === "vertical" ? "selected" : ""}>${tr("Senkrecht")}</option>
    </select></label>
    ${gradientControls(gradient, escape, true)}</div>` : scope.background ?
    editorColorField(tr("Hintergrundfarbe"), scope.background, `${target === "app" ? "data-doc" : "data-field"}="background"`, escape) : "";
  return `<div class="background-effect-settings">${animationFields(effect, target, escape, gradient?.enabled)}${base}</div>`;
}

export function animationFields(animation, target, escape, gradient = false) {
  const rule = target === "rule";
  const attribute = rule ? "data-rule-animation" : "data-animation-field";
  const background = target === "app" || target === "element";
  const title = background ? tr("Hintergrundanimation") : "Animation";
  const options = [["blink", tr("Blinken")], ["color", tr("Farbwechsel")]];
  if (background) {
    options.push(["blend", tr("Sanfter Farbwechsel")]);
    if (gradient) options.push(["gradient", tr("Verlauf bewegen")]);
    options.push(["rainbow", tr("Regenbogen")]);
  }
  return `<div class="animation-fields form" data-animation-target="${target}">
    <label>${title}<select ${attribute}="mode">
      <option value="">${tr("Aus")}</option>
      ${options.map(([value, label]) => `<option value="${value}" ${animation?.mode === value ? "selected" : ""}>${label}</option>`).join("")}
    </select></label>
    ${animation ? `<label>${tr("Geschwindigkeit")}<select ${attribute}="period">
      ${[[1200, tr("Schnell")], [2400, tr("Mittel")], [3600, tr("Langsam")]].map(([value, label]) =>
        `<option value="${value}" ${animation.period === value ? "selected" : ""}>${label}</option>`).join("")}
      </select></label>` : ""}
    ${["color", "blend"].includes(animation?.mode) ? editorColorField(tr("Zweite Farbe"), animation.color, `${attribute}="color"`, escape) : ""}
    ${animation?.mode === "rainbow" ? `<label>${tr("Laufrichtung")}<select ${attribute}="direction">
      ${[["right", tr("Nach rechts")], ["left", tr("Nach links")], ["down", tr("Nach unten")], ["up", tr("Nach oben")]].map(([value, label]) =>
        `<option value="${value}" ${(animation.direction ?? "right") === value ? "selected" : ""}>${label}</option>`).join("")}
      </select></label>` : ""}</div>`;
}

const gradientPhases = [0, 4, 12, 20, 28, 36, 40, 36, 28, 20, 12, 4];
const rainbow = ["#FF475E", "#FFDC4B", "#81E954", "#48E2E5", "#587FFF", "#D76BFF", "#FF475E"]
  .map((color, value) => ({ color, value }));
const rainbowSteps = 24;

export function alternateFrame(animation, now) {
  return animation && (now % animation.period) >= animation.period / 2;
}

const rgb = (color) => [1, 3, 5].map((offset) => parseInt(color.slice(offset, offset + 2), 16));
const rgbHex = (channels) => "#" + channels.map((channel) => Math.floor(channel + 0.5).toString(16).padStart(2, "0")).join("");

export function backgroundColor(color, { brightness = 255, gamma = 1.9, neutral = true } = {}) {
  if (!neutral || !brightness) return color;
  const [red, green, blue] = rgb(color);
  if (!(blue > red && red > green) || 5 * (red - green) < 2 * (blue - green)) return color;
  const redFloorCode = Math.ceil(blue * 0.5 ** (1 / gamma));
  if (red >= redFloorCode || (red / 255) ** gamma * brightness / 255 >= tc002FirstLight / 2 ||
    (blue / 255) ** gamma <= tc002FirstLight / 2) return color;
  return rgbHex([redFloorCode, green, blue]);
}

export function gradientColor(stops, value, gamma = 1) {
  if (value <= stops[0].value) return stops[0].color;
  for (let index = 1; index < stops.length; index++) {
    const right = stops[index];
    if (value > right.value) continue;
    const left = stops[index - 1];
    const ratio = (value - left.value) / (right.value - left.value);
    const rightChannels = rgb(right.color);
    return rgbHex(rgb(left.color).map((start, channel) => {
      const end = rightChannels[channel];
      if (gamma === 1) return start + (end - start) * ratio;
      return (((start / 255) ** gamma * (1 - ratio) + (end / 255) ** gamma * ratio) ** (1 / gamma)) * 255;
    }));
  }
  return stops.at(-1).color;
}

export function drawBackground(context, [left, top, width, height], gradient, color, displayColors, animation = null, now = 0) {
  let stops = gradientStops(gradient);
  if (stops?.some(({ value }) => value < 0 || value > 100)) stops = null;
  const mode = animation?.mode;
  if (alternateFrame(animation, now) && ["blink", "color"].includes(mode)) {
    if (mode === "color") {
      context.fillStyle = backgroundColor(animation.color, displayColors);
      context.fillRect(left, top, width, height);
    }
    return;
  }
  if (!stops && mode !== "rainbow" && mode !== "blend") {
    if (color) {
      context.fillStyle = backgroundColor(color, displayColors);
      context.fillRect(left, top, width, height);
    }
    return;
  }
  const direction = mode === "rainbow" ? animation.direction || "right" : gradient?.direction;
  const horizontal = !["vertical", "down", "up"].includes(direction);
  const length = horizontal ? width : height;
  const steps = animation ? Math.min(length, rainbowSteps) : length;
  const cycles = gradientPhases.length;
  const frame = animation ? Math.floor((now % animation.period) / (animation.period / cycles)) : 0;
  const band = Array.from({ length: steps }, (_, offset) => {
    let shade = color;
    if (mode === "rainbow") {
      const shift = ["right", "down"].includes(direction) ? -2 * frame : 2 * frame;
      const position = (Math.floor(offset * rainbowSteps / steps) + shift + rainbowSteps) % rainbowSteps;
      shade = gradientColor(rainbow, position / 4);
    } else if (stops) {
      const position = offset * 100 / Math.max(1, steps - 1) + (mode === "gradient" ? gradientPhases[frame] : 0);
      shade = gradientColor(stops, Math.min(position, 200 - position));
    }
    if (mode === "blend") {
      const ratio = Math.min(frame, cycles - frame) / (cycles / 2);
      shade = gradientColor([{ value: 0, color: shade }, { value: 1, color: animation.color }], ratio);
    }
    return backgroundColor(shade, displayColors);
  });
  for (let offset = 0; offset < length; offset++) {
    context.fillStyle = band[Math.floor(offset * (steps - 1) / Math.max(1, length - 1))];
    if (horizontal) context.fillRect(left + offset, top, 1, height);
    else context.fillRect(left, top + offset, width, 1);
  }
}

export function drawProgressGradient(context, region, percent, stops) {
  const [left, top, width, height] = region.box;
  const [min, max] = region.entity ? [region.min, region.max] : [0, 100];
  for (let x = 0; x < Math.min(width, Math.floor(width * percent / 100)); x++) {
    context.fillStyle = gradientColor(stops, min + x / Math.max(1, width - 1) * (max - min));
    context.fillRect(left + x, top, 1, height);
  }
}

function drawChartLine(plot, x, y, targetX, targetY) {
  const rise = Math.abs(targetY - y);
  const run = targetX - x;
  const step = y < targetY ? 1 : -1;
  let error = run - rise;
  while (x !== targetX || y !== targetY) {
    plot(x, y);
    const twice = 2 * error;
    if (twice > -rise) {
      error -= rise;
      x++;
    }
    if (twice < run) {
      error += run;
      y += step;
    }
  }
  plot(targetX, targetY);
}

export function drawChart(context, region, history, stops = null, gamma = 1) {
  let values = history?.values;
  if (!values?.length) return;
  const [left, top, width, height] = region.box;
  const bars = region.chart_type === "bar";
  const barWidth = Math.min(width, region.bar_width ?? 1);
  const stride = barWidth + (region.bar_gap ?? 1);
  const columns = bars ? Math.floor((width - barWidth) / stride) + 1 : width;
  if (bars && values.length > columns) {
    const source = values;
    values = Array.from({ length: columns }, (_, column) => {
      const group = source.slice(Math.floor(column * source.length / columns),
        Math.floor((column + 1) * source.length / columns)).filter(Number.isFinite);
      return group.length ? Math.max(...group) : null;
    });
  }
  const indices = Array.from({ length: columns }, (_, i) => columns === 1 ? values.length - 1 :
    Math.floor(i * (values.length - 1) / (columns - 1) + 0.5));
  const visible = indices.map((index) => values[index]).filter(Number.isFinite);
  if (!visible.length || (region.scale === "fixed" && region.max < region.min)) return;
  const min = region.scale === "fixed" ? region.min : Math.min(...visible);
  const max = region.scale === "fixed" ? region.max : Math.max(...visible);
  const pixels = new Uint8Array(width * height);
  const thickness = region.line_width ?? 1;
  const offset = -Math.floor((thickness - 1) / 2);
  const plot = (x, y) => {
    for (let dx = offset; dx < offset + thickness; dx++) {
      const column = x + dx;
      if (column < 0 || column >= width || !Number.isFinite(values[indices[column]])) continue;
      for (let dy = offset; dy < offset + thickness; dy++) {
        if (y + dy >= 0 && y + dy < height) pixels[(y + dy) * width + column] = 1;
      }
    }
  };
  let previous = null;
  for (const [column, index] of indices.entries()) {
    const value = values[index];
    if (value === null) {
      previous = null;
      continue;
    }
    const ratio = max === min ? 0.5 : (value - min) / (max - min);
    const level = height - 1 - Math.floor(Math.max(0, Math.min(1, ratio)) * (height - 1) + 0.5);
    if (bars) {
      for (let row = level; row < height; row++) {
        const start = row * width + column * stride;
        pixels.fill(1, start, start + barWidth);
      }
    } else if (previous && !values.slice(previous.index, index + 1).includes(null)) {
      drawChartLine(plot, previous.x, previous.y, column, level);
    } else {
      plot(column, level);
    }
    previous = { x: column, y: level, index };
  }
  for (let y = 0; y < height; y++) {
    context.fillStyle = stops ? gradientColor(stops, max - y / Math.max(1, height - 1) * (max - min), gamma) : region.color;
    for (let x = 0; x < width; x++) {
      if (pixels[y * width + x]) context.fillRect(left + x, top + y, 1, 1);
    }
  }
}
