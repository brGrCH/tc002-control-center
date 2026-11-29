import { PREVIEW_FONTS } from "./preview-fonts.js";
import { numericState, resolveRules } from "./region-rules.js";
import { alternateFrame, backgroundColor, chartKey, drawBackground, drawChart, drawProgressGradient, gradientColor, gradientStops } from "./charts.js";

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

export function formatReadingText(region, reading) {
  let value = Array.from(formatEntityNumber(reading.state, region.decimals)).slice(0, 240).join("");
  if (region.show_unit !== false) {
    const suffix = region.unit_source === "custom" ? (region.unit_text ?? "").trim() :
      String(reading.attributes?.unit_of_measurement || "");
    const unit = Array.from(suffix).slice(0, 24).join("");
    if (unit) value += (value && region.unit_space !== false ? " " : "") + unit;
  }
  return [region.text, value].filter(Boolean).join(" ");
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
      period = Math.max(1, metrics.advance + scroll.gap);
      const elapsed = Math.max(0, now - started - (offscreen ? 0 : scroll.holdMs));
      const travelled = elapsed * (scroll.speed / 4.8) / 1000;
      origin = Math.floor(origin + (movingLeft ? -1 : 1) * (travelled % period));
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
  const scroll = { ...defaultScroll, ...scrollSettings };
  const wholeScreen = [0, 0, WIDTH, HEIGHT];
  context.fillStyle = "#000000";
  context.fillRect(...wholeScreen);
  drawBackground(context, wholeScreen, draft.background_gradient, draft.background, displayColors, draft.background_animation, now);
  for (let region of draft.regions) {
    const reading = states[region.entity];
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
      drawChart(context, region, series.get(chartKey(region.entity, region.window))?.data, gradient, displayColors.gamma ?? 1.9);
      continue;
    }
    const valid = reading && !["unknown", "unavailable", ""].includes(reading.state);
    const number = valid && numericState.test(reading.state.trim()) ? Number(reading.state) : NaN;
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
    const scaled = rasterFonts[region.font];
    const font = PREVIEW_FONTS[scaled || region.font] ?? PREVIEW_FONTS["matrix-light6"];
    const metrics = measureText(value, font, scaled ? 2 : 1);
    const signature = JSON.stringify([value, region.font, region.box, scroll]);
    paintText(context, region, metrics, scroll, now, scrollStarts, signature);
  }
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
