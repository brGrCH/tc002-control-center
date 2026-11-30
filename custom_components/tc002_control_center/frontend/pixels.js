import { PREVIEW_FONTS } from "./preview-fonts.js";
import { convertMeasurement } from "./measurement-units.js";
import { numericState, resolveRules } from "./region-rules.js";
import { alternateFrame, backgroundColor, chartKey, drawBackground, drawChart, drawProgressGradient, gradientColor, gradientStops, regionChartKey } from "./charts.js";

export const WIDTH = 52;
export const HEIGHT = 16;
export const rasterFonts = {
  "chunky-display-10": "matrix-chunky6",
  "chunky-display-12": "matrix-chunky6x",
  "chunky-display-14": "matrix-chunky8",
  "chunky-display-16": "matrix-chunky8x",
};

const defaultScroll = { direction: "left", entry: "inline", whenFits: "static", speed: 100, gap: 8, holdMs: 1000 };

export function formatEntityNumber(value, decimals) {
  if (!Number.isInteger(decimals) || value.length > 240) return value;
  const match = numericState.exec(value.trim());
  if (!match || Math.abs(Number(match[5] || 0)) > 300) return value;
  const [, sign, integer, fractionAfterInteger, fractionWithoutInteger, exponent] = match;
  const fraction = fractionAfterInteger ?? fractionWithoutInteger ?? "";
  const digits = (String(integer ?? "") + fraction).replace(/^0+/, "") || "0";
  const shift = Number(exponent || 0) + decimals - fraction.length;
  const end = digits.length + shift;
  let units;
  if (shift >= 0) units = digits + "0".repeat(shift);
  else if (end < 0) units = "0";
  else units = (BigInt(digits.slice(0, end) || "0") + (digits[end] >= "5" ? 1n : 0n)).toString();
  const prefix = sign === "-" && /[1-9]/.test(units) ? "-" : "";
  units = units.replace(/^0+/, "").padStart(decimals + 1, "0");
  return prefix + (decimals === 0 ? units : `${units.slice(0, -decimals)}.${units.slice(-decimals)}`);
}

const autoUnits = { W: ["W", 1], kW: ["W", 1000], Wh: ["Wh", 1], kWh: ["Wh", 1000] };
const scaleFactor = (region, reading) => region.unit_auto && autoUnits[reading?.attributes?.unit_of_measurement]?.[1] || 1;
const scaleValue = (region, reading, value) => region.scale_unit
  ? convertMeasurement(value, reading?.attributes?.unit_of_measurement || "", region.scale_unit)
  : value * scaleFactor(region, reading);

export function formatReadingText(region, reading, decimals = region.decimals) {
  let { state } = reading;
  let unit = String(reading.attributes?.unit_of_measurement || "");
  if (region.display_unit) {
    const converted = numericState.test(state.trim()) ? convertMeasurement(Number(state), unit, region.display_unit) : NaN;
    if (!Number.isFinite(converted)) return "—";
    state = String(Number(converted.toPrecision(12)));
    unit = region.display_unit;
  } else if (region.unit_auto && Object.hasOwn(autoUnits, unit) && numericState.test(state.trim())) {
    const [base, factor] = autoUnits[unit];
    const scaled = Number(state) * factor;
    unit = Math.abs(scaled) >= 1000 ? "k" + base : base;
    state = String(Number((Math.abs(scaled) >= 1000 ? scaled / 1000 : scaled).toPrecision(12)));
  }
  let value = Array.from(formatEntityNumber(state, decimals)).slice(0, 240).join("");
  if (region.fit_text && (region.unit_auto || region.display_unit) && value.includes(".") && numericState.test(value) && !/[eE]/.test(value)) {
    value = value.replace(/0+$/, "").replace(/\.$/, "");
  }
  if (region.show_sign && !value.startsWith("+") && numericState.test(value) && Number(value) > 0) value = "+" + value;
  if (region.show_unit !== false) {
    const suffix = region.unit_source === "custom" ? (region.unit_text ?? "").trim() :
      unit;
    const displayUnit = Array.from(suffix).slice(0, 24).join("");
    if (displayUnit) value += (value && region.unit_space !== false ? " " : "") + displayUnit;
  }
  return [region.text, value].filter(Boolean).join(" ");
}

function regionReading(region, states, series) {
  const reading = states[region.entity];
  if (!reading) return null;
  let { state } = reading;
  const attributes = reading.attributes || {};
  let unit = attributes.unit_of_measurement || "";
  if (region.attribute) {
    if (region.attribute.startsWith("tc002_")) {
      const data = series.get(chartKey(region.entity, region.attribute))?.data;
      if (!data || data.value == null) return null;
      state = String(data.value);
      unit = data.unit || "";
    } else {
      const key = region.attribute;
      const value = key === "media_title" && !attributes[key] ? attributes.media_channel : attributes[key];
      if (value === null || value === undefined || typeof value === "object") return null;
      state = String(value);
      const field = { temperature: "temperature_unit", apparent_temperature: "temperature_unit",
        wind_speed: "wind_speed_unit", pressure: "pressure_unit", visibility: "visibility_unit" }[key] || key + "_unit";
      unit = ["humidity", "battery_level", "precipitation_probability"].includes(key) ? "%" : attributes[field] || "";
    }
  }
  const numeric = (raw) => typeof raw === "string" && numericState.test(raw.trim()) ? Number(raw) : NaN;
  const formatted = (number) => String(Number(number.toPrecision(12)));
  let value = numeric(state);
  if (region.operation) {
    const secondary = states[region.secondary_entity];
    let other = numeric(secondary?.state);
    if (region.operation === "add" || region.operation === "subtract") {
      other = convertMeasurement(other, secondary?.attributes?.unit_of_measurement || "", unit);
    }
    if (!Number.isFinite(value) || !Number.isFinite(other) || (region.operation === "divide" && other === 0)) return null;
    if (region.operation === "add") value += other;
    if (region.operation === "subtract") value -= other;
    if (region.operation === "multiply") { value *= other; unit = ""; }
    if (region.operation === "divide") { value /= other; unit = ""; }
    if (!Number.isFinite(value)) return null;
    state = formatted(value);
  }
  if (region.summary && !region.attribute) {
    const data = series.get(chartKey(region.entity, region.summary === "trend" ? 60 : 0))?.data;
    if (region.summary === "trend") {
      const previous = data?.values?.slice(0, -1).find(Number.isFinite);
      if (!Number.isFinite(value) || previous === undefined) return null;
      return { state: value > previous ? "^" : value < previous ? "v" : "=", attributes: {} };
    }
    const isMin = region.summary === "daily_min";
    const summary = data?.[isMin ? "min" : "max"];
    if (!Number.isFinite(value) && summary === undefined) return null;
    if (!Number.isFinite(value)) value = summary;
    else if (Number.isFinite(summary)) value = isMin ? Math.min(value, summary) : Math.max(value, summary);
    state = formatted(value);
  }
  return { state, attributes: { unit_of_measurement: unit } };
}

function paintWeather(context, draft, states, now) {
  const weather = states[draft.weather_entity]?.state;
  const suggested = { rainy: "rain", pouring: "rain", hail: "rain", snowy: "snow", "snowy-rainy": "snow",
    lightning: "thunder", "lightning-rainy": "thunder" }[weather];
  const effect = draft.weather_entity ? (draft.weather_effect === "auto" || draft.weather_effect === suggested ? suggested : "") :
    draft.weather_effect;
  if (!effect || effect === "auto") return;
  const snow = effect === "snow";
  const tick = Math.floor(now / (snow ? 210 : 95));
  context.fillStyle = snow ? "#BACBDA" : "#496A9D";
  for (let index = 0; index < (snow ? 12 : 9); index++) {
    const y = (index * 7 + tick) % HEIGHT;
    const x = (index * 19 + Math.floor((index * 7 + tick) / HEIGHT) * 13 + (snow ? tick >> 2 : y)) % WIDTH;
    context.fillRect(x, y, 1, snow ? 1 : 2);
  }
  if (effect === "thunder" && tick % 35 === 34) {
    context.fillStyle = "#D5DEFF";
    [[42, 1, 2, 3], [40, 4, 4, 1], [40, 5, 1, 3], [39, 8, 1, 2]].forEach((box) => context.fillRect(...box));
  }
}

function aligned(align, origin, available, used) {
  const spare = available - used;
  return origin + (align === "center" ? Math.trunc(spare / 2) : align === "end" ? spare : 0);
}

function measureText(value, font, scale) {
  const glyphs = [];
  let advance = 0;
  let left = null;
  let right = 0;
  let top = Infinity;
  let bottom = -Infinity;
  for (const character of value) {
    const [step, x, y, width, ...rows] = font[character.codePointAt(0)] ?? font[63];
    if (width) {
      const start = (advance + x) * scale;
      left ??= start;
      right = start + width * scale - 1;
      top = Math.min(top, y * scale);
      bottom = Math.max(bottom, (y + rows.length) * scale - 1);
      glyphs.push({ x: start, y: y * scale, width, rows });
    }
    advance += step;
  }
  return { glyphs, advance: advance * scale, left, right, top, bottom, scale };
}

const fitFonts = [
  "chunky-display-16", "chunky-display-14", "chunky-display-12", "chunky-display-10",
  "matrix-chunky8x6", "matrix-light8x6", "matrix-chunky8x", "matrix-light8x",
  "matrix-chunky8", "matrix-light8", "large", "matrix-chunky6x", "matrix-light6x",
  "matrix-chunky6", "matrix-light6", "small",
];

function textMetrics(value, font) {
  const raster = rasterFonts[font];
  return measureText(value, PREVIEW_FONTS[raster || font] ?? PREVIEW_FONTS["matrix-light6"], raster ? 2 : 1);
}

export function fitText(value, preferred, width, height, scroll) {
  scroll = scroll && !rasterFonts[preferred];
  const fits = (metrics, allowScroll = false) => metrics.left === null ||
    (metrics.bottom - metrics.top + 1 <= height && (allowScroll || metrics.right - metrics.left + 1 <= width));
  for (const font of fitFonts.slice(Math.max(0, fitFonts.indexOf(preferred)))) {
    const metrics = textMetrics(value, font);
    if (fits(metrics, scroll)) return { value, font, metrics };
  }
  const characters = [...value].slice(0, width);
  for (let count = characters.length; count > 0; count--) {
    const shortened = characters.slice(0, count).join("").trimEnd() + "...";
    const metrics = textMetrics(shortened, "small");
    if (fits(metrics)) return { value: shortened, font: "small", metrics };
  }
  for (const mark of ["...", ".", ""]) {
    const metrics = textMetrics(mark, "small");
    if (fits(metrics)) return { value: mark, font: "small", metrics };
  }
}

function paintText(context, region, metrics, scroll, now, scrollStarts, signature) {
  if (metrics.left === null) return;
  const [x, y, width, height] = region.box;
  const inkWidth = metrics.right - metrics.left + 1;
  const baseline = aligned("center", y, height, metrics.bottom - metrics.top + 1) - metrics.top;
  let origin = aligned(region.align, x, width, inkWidth) - metrics.left;
  let period = 0;
  if (metrics.scale === 1 && region.scroll && (inkWidth > width || scroll.whenFits === "scroll")) {
    const movingLeft = scroll.direction !== "right";
    const offscreen = scroll.entry === "offscreen";
    const near = x - metrics.left;
    const far = x + width - 1 - metrics.right;
    origin = movingLeft ? (offscreen ? x + width : near) : (offscreen ? x - metrics.advance : far);
    const previous = scrollStarts.get(region.id);
    const started = previous?.signature === signature ? previous.started : now;
    if (started === now) scrollStarts.set(region.id, { signature, started });
    if (scroll.speed > 0) {
      const distance = Math.abs(near - far);
      const speed = scroll.speed / 4800;
      const duration = distance / speed;
      if (scroll.mode === "bounce") {
        const cycle = 2 * (duration + scroll.holdMs);
        const elapsed = cycle ? (now - started) % cycle : 0;
        const first = Math.max(0, Math.min(distance, (elapsed - scroll.holdMs) * speed));
        const second = Math.max(0, Math.min(distance, (elapsed - duration - 2 * scroll.holdMs) * speed));
        origin = Math.floor((movingLeft ? near : far) + (movingLeft ? -1 : 1) * (first - second));
      } else if (scroll.mode === "wrap") {
        const length = offscreen ? width + metrics.advance : metrics.advance;
        const pause = offscreen ? 0 : scroll.holdMs;
        const elapsed = (now - started) % (pause + length / speed);
        origin = Math.floor(origin + (movingLeft ? -1 : 1) * Math.max(0, elapsed - pause) * speed);
      } else {
        period = Math.max(1, metrics.advance + scroll.gap);
        const elapsed = Math.max(0, now - started - (offscreen ? 0 : scroll.holdMs));
        const travelled = elapsed * speed;
        origin = Math.floor(origin + (movingLeft ? -1 : 1) * (travelled % period));
      }
    }
  } else {
    scrollStarts.delete(region.id);
  }

  context.save();
  context.beginPath();
  context.rect(x, y, width, height);
  context.clip();
  context.fillStyle = region.color;
  const first = period ? Math.ceil((x - origin - metrics.right) / period) : 0;
  const last = period ? Math.floor((x + width - 1 - origin - metrics.left) / period) : 0;
  for (let copy = first; copy <= last; copy++) {
    for (const glyph of metrics.glyphs) {
      const left = origin + copy * period + glyph.x;
      const top = baseline + glyph.y;
      for (const [row, bits] of glyph.rows.entries()) {
        for (let col = 0; col < glyph.width; col++) {
          const scale = metrics.scale;
          if (bits & (1 << col)) context.fillRect(left + col * scale, top + row * scale, scale, scale);
        }
      }
    }
  }
  context.restore();
}

export const iconSizes = [6, 8, 12];

function iconPixelsAt(bitmap, elapsed) {
  if (!bitmap.frames?.length) return bitmap.pixels;
  let offset = elapsed % bitmap.frames.reduce((total, frame) => total + frame.delay_ms, 0);
  for (const frame of bitmap.frames) {
    if (offset < frame.delay_ms) return frame.pixels;
    offset -= frame.delay_ms;
  }
  return bitmap.pixels;
}

function shrinkIconPixel(pixels, width, height, fittedWidth, fittedHeight, x, y) {
  const x1 = x * width, x2 = (x + 1) * width;
  const y1 = y * height, y2 = (y + 1) * height;
  const weights = new Map();
  let coverage = 0;
  for (let sy = Math.floor(y1 / fittedHeight); sy <= Math.floor((y2 - 1) / fittedHeight); sy++) {
    const overlapY = Math.min(y2, (sy + 1) * fittedHeight) - Math.max(y1, sy * fittedHeight);
    for (let sx = Math.floor(x1 / fittedWidth); sx <= Math.floor((x2 - 1) / fittedWidth); sx++) {
      const color = pixels[sy * width + sx];
      if (color === null) continue;
      const overlapX = Math.min(x2, (sx + 1) * fittedWidth) - Math.max(x1, sx * fittedWidth);
      const contribution = overlapX * overlapY;
      coverage += contribution;
      weights.set(color, (weights.get(color) || 0) + contribution);
    }
  }
  if (coverage * 10 < 3 * width * height) return null;
  let best = null, bestWeight = 0;
  for (const [color, weight] of weights) {
    if (weight > bestWeight) {
      best = color;
      bestWeight = weight;
    }
  }
  return best;
}

function iconOffset(spare, alignment) {
  return alignment === "start" ? 0 : alignment === "end" ? spare : Math.floor(spare / 2);
}

export function drawIconBitmap(context, bitmap, [x, y, boxWidth, boxHeight], tint = null, size = 0, elapsed = null,
  align = "center", valign = "center") {
  const image = bitmap.variants?.[size] ?? bitmap;
  const { width, height } = image;
  const pixels = elapsed === null ? image.pixels : iconPixelsAt(image, elapsed);
  const targetWidth = size || boxWidth, targetHeight = size || boxHeight;
  const wide = width * targetHeight >= height * targetWidth;
  const fittedWidth = wide ? targetWidth : Math.max(1, Math.floor(width * targetHeight / height));
  const fittedHeight = wide ? Math.max(1, Math.floor(height * targetWidth / width)) : targetHeight;
  const left = x + iconOffset(boxWidth - fittedWidth, align);
  const top = y + iconOffset(boxHeight - fittedHeight, valign);
  const shrink = size && (fittedWidth < width || fittedHeight < height);
  for (let row = Math.max(y, top); row < Math.min(y + boxHeight, top + fittedHeight); row++) {
    const sourceY = Math.floor((2 * (row - top) + 1) * height / (2 * fittedHeight));
    for (let column = Math.max(x, left); column < Math.min(x + boxWidth, left + fittedWidth); column++) {
      const sourceX = Math.floor((2 * (column - left) + 1) * width / (2 * fittedWidth));
      const color = shrink
        ? shrinkIconPixel(pixels, width, height, fittedWidth, fittedHeight, column - left, row - top)
        : pixels[sourceY * width + sourceX];
      if (color === null) continue;
      context.fillStyle = tint || `#${color.toString(16).padStart(6, "0")}`;
      context.fillRect(column, row, 1, 1);
    }
  }
}

export function drawDraft(canvas, draft, states, now, scrollSettings = {}, scrollStarts = new Map(), series = new Map(), displayColors = {}) {
  const context = canvas.getContext("2d");
  const commonScroll = { ...defaultScroll, ...scrollSettings };
  const wholeScreen = [0, 0, WIDTH, HEIGHT];
  context.fillStyle = "#000000";
  context.fillRect(...wholeScreen);
  drawBackground(context, wholeScreen, draft.background_gradient, draft.background, displayColors, draft.background_animation, now);
  for (let region of draft.regions) {
    const reading = regionReading(region, states, series);
    const { effects } = resolveRules(region, states);
    if (effects.hide) continue;
    region = { ...region, ...effects };
    if (Object.hasOwn(effects, "text")) region.entity = "";
    const gradient = Object.hasOwn(effects, "color") ? null : gradientStops(region.gradient);
    const [x, y, width, height] = region.box;
    if (region.type === "line" && !(region.background || region.background_gradient?.enabled || region.background_animation)) {
      context.fillStyle = region.color;
      context.fillRect(x, y, width, height);
      continue;
    }
    const suppressBackground = region.type === "bar" && effects.track && region.background_animation;
    if (!suppressBackground) drawBackground(context, region.box, region.background_gradient, region.background, displayColors,
      region.background_animation, now);
    if (region.type === "line") continue;
    const animation = region.animation;
    const alternate = alternateFrame(animation, now);
    if (alternate && animation.mode === "blink") continue;
    if (region.type === "icon") {
      drawIconBitmap(context, region.bitmap, region.box, alternate ? animation.color : region.tint,
        region.icon_size, animation ? null : now || null, region.align, region.valign);
      continue;
    }
    if (region.type === "chart") {
      const history = (entity) => {
        const data = (series.get(regionChartKey(region, entity)) ?? series.get(chartKey(entity, region.window)))?.data;
        return data?.values && states[entity] ? { ...data, values: data.values.map((value) => {
          const scaled = Number.isFinite(value) ? scaleValue(region, states[entity], value) : NaN;
          return Number.isFinite(scaled) ? scaled : null;
        }) } : data;
      };
      const first = history(region.entity);
      const second = region.secondary_entity && history(region.secondary_entity);
      let chart = region;
      if (second?.values?.length && region.scale === "auto") {
        const values = [...(first?.values || []), ...second.values].filter(Number.isFinite);
        if (values.length) chart = { ...region, scale: "fixed", min: Math.min(...values), max: Math.max(...values) };
      }
      drawChart(context, chart, first, gradient, displayColors.gamma ?? 1.9);
      if (second) drawChart(context, { ...chart, chart_type: "line", color: region.secondary_color || "#FFAE55" },
        second, null, displayColors.gamma ?? 1.9);
      continue;
    }
    const valid = reading && !["unknown", "unavailable", ""].includes(reading.state);
    const numeric = valid && numericState.test(reading.state.trim());
    const number = numeric ? scaleValue(region, reading, Number(reading.state)) : NaN;
    if (region.type === "bar") {
      const percent = region.entity && Number.isFinite(number) && region.max > region.min ?
        Math.round(100 * Math.max(0, Math.min(1, (number - region.min) / (region.max - region.min)))) :
        region.entity ? null : region.fixed;
      if (!Number.isFinite(percent)) continue;
      if (effects.track || (!region.background_gradient?.enabled && !region.background_animation)) {
        context.fillStyle = effects.track || (region.background ? backgroundColor(region.background, displayColors) : region.track);
        context.fillRect(x, y, width, height);
      }
      if (gradient) drawProgressGradient(context, region, percent, gradient);
      else {
        context.fillStyle = region.color;
        context.fillRect(x, y, Math.floor(width * percent / 100), height);
      }
      continue;
    }
    const value = region.entity ? (valid ? formatReadingText(region, reading) : "—") : region.text;
    if (gradient && Number.isFinite(number)) region.color = gradientColor(gradient, number);
    if (animation) region.scroll = false;
    if (alternate && animation.mode === "color") region.color = animation.color;
    let fitted = region.fit_text ? fitText(value, region.font, width, height, region.scroll) :
      { value, font: region.font, metrics: textMetrics(value, region.font) };
    if (fitted.value !== value && region.entity && numeric) {
      if (!animation && !region.scroll && !region.text && region.show_unit !== false && width >= 32 && height >= 14) {
        const unit = region.unit_source === "custom" ? region.unit_text : region.display_unit ||
          (region.unit_auto && Object.hasOwn(autoUnits, reading.attributes.unit_of_measurement)
            ? (Math.abs(Number(reading.state) * scaleFactor(region, reading)) >= 1000 ? "k" : "") +
              autoUnits[reading.attributes.unit_of_measurement][0] : reading.attributes.unit_of_measurement);
        const primary = formatReadingText({ ...region, show_unit: false }, reading);
        const primaryFit = fitText(primary, region.font, width, height - 7, false);
        const suffix = unit && fitText(String(unit).slice(0, 24), "small", width, 6, false);
        if (suffix && primaryFit.value === primary && suffix.value === String(unit).slice(0, 24)) {
          paintText(context, { ...region, box: [x, y, width, height - 7] }, primaryFit.metrics, commonScroll, now, scrollStarts, "");
          paintText(context, { ...region, box: [x, y + height - 6, width, 6] }, suffix.metrics, commonScroll, now, scrollStarts, "");
          continue;
        }
      }
      fitted = fitText("—", region.font, width, height, false);
      for (let precision = (region.decimals ?? 7) - 1; precision >= 0; precision--) {
        const candidate = formatReadingText(region, reading, precision);
        const adjusted = fitText(candidate, region.font, width, height, false);
        if (adjusted.value === candidate) {
          fitted = adjusted;
          break;
        }
      }
    }
    if (rasterFonts[region.font]) region.scroll = false;
    const scroll = { ...commonScroll, mode: region.scroll_mode || "loop",
      speed: region.scroll_speed ?? commonScroll.speed, holdMs: region.scroll_hold ?? commonScroll.holdMs };
    const signature = JSON.stringify([fitted.value, fitted.font, region.box, scroll]);
    paintText(context, region, fitted.metrics, scroll, now, scrollStarts, signature);
  }
  paintWeather(context, draft, states, now);
}

export function drawClock(canvas, frame) {
  if (frame?.width !== WIDTH || frame?.height !== HEIGHT || !Array.isArray(frame.pixels) ||
      frame.pixels.length !== WIDTH * HEIGHT || frame.pixels.some((pixel) => !Number.isInteger(pixel) || pixel < 0 || pixel > 0xffffff)) return false;
  const context = canvas.getContext("2d");
  const image = context.createImageData(WIDTH, HEIGHT);
  frame.pixels.forEach((color, index) => {
    const offset = index * 4;
    image.data[offset] = (color >> 16) & 255;
    image.data[offset + 1] = (color >> 8) & 255;
    image.data[offset + 2] = color & 255;
    image.data[offset + 3] = 255;
  });
  context.putImageData(image, 0, 0);
  return true;
}
