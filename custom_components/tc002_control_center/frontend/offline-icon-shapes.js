// Pixel primitives snap to each target grid before any pixels are drawn.
const colors = {
  ink: 0xECF6FF, warm: 0xFFE3AE, gold: 0xFFBA64, orange: 0xED7858, red: 0xFF859A,
  blue: 0x80C5FF, cobalt: 0x4276D7, aqua: 0x67E8DC, green: 0x8AF1AF, pine: 0x329F83,
  lilac: 0xD2BCFF, violet: 0x8B6ADD, pink: 0xF694D0, metal: 0xA4BED7,
  shade: 0x4C6388, wood: 0xB87854, soil: 0x8E5371,
};

function grid(size) {
  const pixels = Array(size * size).fill(null);
  const point = (value) => Math.max(0, Math.min(size - 1, Math.round(value * (size - 1) / 11)));
  const pixel = (x, y, color) => {
    if (x >= 0 && x < size && y >= 0 && y < size) pixels[y * size + x] = colors[color] ?? null;
  };
  function rect(color, x, y, right, bottom) {
    for (let row = point(y); row <= point(bottom); row++) {
      for (let column = point(x); column <= point(right); column++) pixel(column, row, color);
    }
  }
  function line(color, x, y, right, bottom) {
    x = point(x);
    y = point(y);
    right = point(right);
    bottom = point(bottom);
    const dx = Math.abs(right - x), dy = -Math.abs(bottom - y);
    const stepX = x < right ? 1 : -1, stepY = y < bottom ? 1 : -1;
    let error = dx + dy;
    while (true) {
      pixel(x, y, color);
      if (x === right && y === bottom) break;
      const twice = 2 * error;
      if (twice >= dy) { error += dy; x += stepX; }
      if (twice <= dx) { error += dx; y += stepY; }
    }
  }
  const path = (color, ...points) => {
    for (let index = 2; index < points.length; index += 2) line(color, ...points.slice(index - 2, index + 2));
  };
  function ellipse(color, x, y, right, bottom) {
    const left = point(x), top = point(y), lastX = point(right), lastY = point(bottom);
    const cx = (left + lastX) / 2, cy = (top + lastY) / 2;
    const rx = Math.max(.6, (lastX - left + 1) / 2), ry = Math.max(.6, (lastY - top + 1) / 2);
    for (let row = top; row <= lastY; row++) {
      for (let column = left; column <= lastX; column++) {
        if (((column - cx) / rx) ** 2 + ((row - cy) / ry) ** 2 <= 1) pixel(column, row, color);
      }
    }
  }
  function box(color, x, y, right, bottom) {
    rect(color, x, y, right, y);
    rect(color, x, bottom, right, bottom);
    rect(color, x, y, x, bottom);
    rect(color, right, y, right, bottom);
  }
  return { pixels, size, rect, line, path, ellipse, box };
}

const sun = ({ ellipse, line, rect, size }, color = "gold", phase = 0) => {
  ellipse("orange", 3, 3, 8, 8);
  ellipse(color, 3, 3, 7, 7);
  rect("warm", 4, 4, 5, 5);
  const rays = [[1, 1, 2, 2], [5, 0, 5, 1], [9, 2, 10, 1], [10, 5, 11, 5],
    [9, 9, 10, 10], [5, 10, 5, 11], [1, 10, 2, 9], [0, 5, 1, 5]];
  rays.forEach((ray, index) => {
    if (size > 6 || index % 2) line((index + phase) % 3 === 0 ? "warm" : color, ...ray);
  });
};

const cloud = ({ ellipse, rect }, color = "blue", top = 1) => {
  ellipse(color, 3, top, 8, top + 5);
  ellipse(color, 1, top + 2, 5, top + 5);
  ellipse(color, 7, top + 2, 10, top + 5);
  rect(color, 2, top + 4, 9, top + 5);
  rect("ink", 4, top + 1, 6, top + 1);
};
const rain = (g, kind = "rain", phase = 0) => {
  cloud(g, kind === "thunder" ? "metal" : "blue", 0);
  if (kind === "thunder") g.path("gold", 6, 6, 4, 8, 7, 8, 5, 11);
  else for (const [index, x] of [2, 5, 9].entries()) {
    const y = 7 + ((index + phase) % 3);
    g.line(kind === "sleet" && index % 2 ? "ink" : "aqua", x, y, kind === "drizzle" ? x : x - 1, Math.min(y + 2, 11));
  }
  if (kind === "downpour" && g.size >= 8) g.line("blue", 10, 8, 9, 10);
};
const drop = ({ ellipse, rect, line }, color = "blue") => {
  line(color, 5, 1, 2, 6);
  line(color, 5, 1, 8, 6);
  rect(color, 4, 4, 6, 7);
  ellipse(color, 2, 5, 8, 10);
  line("ink", 3, 6, 3, 8);
  line("aqua", 6, 9, 7, 8);
};
const wind = ({ path }, color = "aqua") => {
  path(color, 0, 4, 7, 4, 9, 2, 8, 1, 6, 2);
  path("ink", 1, 6, 10, 6, 11, 7, 10, 8);
  path("blue", 0, 8, 6, 8, 8, 10, 7, 11);
};
const bolt = ({ path, line }, color = "gold") => {
  path(color, 7, 1, 3, 6, 7, 6, 4, 10);
  line("warm", 7, 2, 4, 6);
  line(color, 7, 7, 5, 10);
};
const battery = ({ box, rect, size, line }, level = 3, color = "green") => {
  box("metal", 0, 2, 9, 9);
  rect("ink", 10, 4, 10, 7);
  if (level) {
    rect(color, 2, 4, [0, 3, 5, 7][level], 7);
    if (size >= 8) line(level === 1 ? "warm" : "aqua", 2, 4, [0, 3, 5, 7][level], 4);
  }
};
const check = ({ path, line }, color = "green") => {
  path(color, 2, 6, 4, 8, 9, 2);
  line("aqua", 4, 9, 9, 4);
};
const cross = ({ line }, color = "red") => {
  line(color, 2, 2, 9, 9);
  line(color, 9, 2, 2, 9);
  line("warm", 6, 6, 8, 8);
};
const signal = ({ path, rect, size }, strength = 3) => {
  if (strength >= 3) path("blue", 0, 4, 2, 2, 4, 1, 7, 1, 9, 2, 11, 4);
  if (strength >= 2) path("aqua", 2, 6, 4, 4, 7, 4, 9, 6);
  if (strength && size >= 8) path("green", 4, 7, 5, 6, 6, 6, 7, 7);
  rect("ink", 5, 9, 6, 10);
};
const heart = ({ ellipse, path, rect }, bright = false) => {
  ellipse("red", 0, 2, 6, 7);
  ellipse("red", 5, 2, 11, 7);
  rect("red", 3, 5, 8, 8);
  path("red", 3, 7, 5, 10, 6, 10, 8, 7);
  path(bright ? "ink" : "pink", 2, 4, 3, 3, 4, 4);
};
const house = ({ path, box, rect, size }, color = "gold", wall = "wood") => {
  path(color, 0, 5, 5, 1, 6, 1, 11, 5);
  rect(wall, 2, 5, 9, 10);
  rect("shade", 5, 7, 6, 10);
  if (size >= 8) box("warm", 3, 6, 4, 7);
  path("metal", 2, 10, 4, 10);
};
const door = ({ box, path, rect }, open = false) => {
  box("wood", 2, 1, 9, 10);
  if (open) {
    path("gold", 2, 1, 7, 3, 7, 9, 2, 10);
    rect("warm", 5, 6, 5, 6);
  } else {
    rect("gold", 4, 3, 7, 8);
    rect("cobalt", 7, 6, 7, 6);
  }
};
const windowIcon = ({ box, rect, line }, open = false) => {
  rect("cobalt", 2, 2, 9, 9);
  box("ink", 1, 1, 10, 10);
  line("aqua", 2, 7, 4, 4);
  if (open) line("warm", 5, 8, 9, 3);
  else { line("ink", 5, 2, 5, 9); line("ink", 2, 5, 9, 5); }
};
const bulb = ({ ellipse, rect, line }, lit = true) => {
  ellipse(lit ? "gold" : "shade", 2, 1, 9, 7);
  rect(lit ? "warm" : "metal", 4, 2, 6, 4);
  rect("metal", 4, 7, 7, 9);
  line("ink", 5, 10, 6, 10);
  if (lit) { line("warm", 0, 4, 0, 5); line("warm", 11, 4, 11, 5); }
};
const car = ({ path, rect, ellipse }, electric = false) => {
  path("ink", 1, 6, 3, 3, 8, 3, 10, 6);
  rect(electric ? "pine" : "cobalt", 1, 6, 10, 9);
  rect(electric ? "aqua" : "blue", 1, 6, 10, 7);
  rect("warm", 2, 8, 2, 8);
  rect("warm", 9, 8, 9, 8);
  ellipse("metal", 2, 9, 3, 10);
  ellipse("metal", 8, 9, 9, 10);
};
const cup = ({ rect, path, line }, hot = true) => {
  path("gold", 8, 4, 10, 4, 10, 6, 8, 7);
  rect("wood", 1, 4, 8, 8);
  rect("warm", 1, 4, 8, 4);
  rect("gold", 2, 5, 3, 8);
  line("metal", 1, 10, 9, 10);
  if (hot) path("ink", 4, 2, 5, 1, 4, 0);
};
const screen = ({ rect, box, line }, color = "blue") => {
  rect("cobalt", 2, 2, 9, 7);
  line(color, 3, 6, 6, 3);
  box("metal", 1, 1, 10, 8);
  line("metal", 5, 9, 5, 10);
  line("ink", 3, 10, 8, 10);
};
const cabinet = (g, variant = "fridge") => {
  const { rect, box, line, ellipse, size } = g;
  box("metal", 2, 1, 9, 10);
  rect("shade", 3, 2, 8, 9);
  if (variant === "fridge" || variant === "wardrobe") {
    line("ink", 2, 4, 9, 4);
    line(variant === "wardrobe" ? "gold" : "aqua", 7, 5, 7, 7);
  } else if (variant === "wash" || variant === "dryer") {
    ellipse("ink", 3, 4, 8, 9);
    ellipse(variant === "dryer" ? "orange" : "cobalt", 4, 5, 7, 8);
    if (size >= 8) line("aqua", 5, 7, 7, 7);
    rect("aqua", 8, 2, 8, 2);
  } else {
    line("ink", 2, 3, 9, 3);
    rect(variant === "oven" ? "orange" : "cobalt", 4, 5, 7, 8);
    line(variant === "oven" ? "warm" : "aqua", 4, 7, 7, 7);
    rect("green", 8, 2, 8, 2);
  }
};
const clock = ({ ellipse, path, line }, color = "aqua") => {
  ellipse(color, 1, 1, 10, 10);
  ellipse(null, 2, 2, 9, 9);
  path("ink", 5, 3, 5, 6, 7, 7);
  line("blue", 5, 9, 6, 9);
};
const calendar = ({ box, rect, line }, color = "blue") => {
  box(color, 1, 2, 10, 10);
  rect("shade", 2, 3, 9, 5);
  line("ink", 3, 1, 3, 3);
  line("ink", 8, 1, 8, 3);
  rect("aqua", 4, 6, 5, 7);
  rect(color, 7, 7, 8, 8);
};
const person = ({ ellipse, path, rect }, walking = false) => {
  ellipse("warm", 4, 1, 7, 3);
  rect("aqua", 4, 4, 7, 7);
  path("blue", 2, 7, 3, 5, 8, 5, 9, walking ? 3 : 7);
  path("metal", 3, 10, 5, 7, 7, 7, walking ? 9 : 8, 10);
};
const leaf = ({ ellipse, path, line }, color = "green") => {
  ellipse(color, 2, 2, 9, 8);
  path("pine", 2, 9, 5, 6, 8, 3);
  line("warm", 5, 6, 6, 5);
};

export const motifs = {
  sun, cloud, rain, drop, wind, bolt, battery, check, cross, signal, heart, house, door, window: windowIcon, bulb,
  car, cup, screen, cabinet, clock, calendar, person, leaf,
  moon({ ellipse, rect }, color = "lilac") { ellipse(color, 1, 1, 10, 10); ellipse(null, 5, 0, 11, 7); rect("ink", 9, 2, 9, 2); },
  ice({ ellipse, line, path }) {
    path("blue", 5, 0, 10, 5, 6, 11, 1, 6, 5, 0);
    path("aqua", 5, 2, 7, 5, 6, 8, 3, 6, 5, 2); line("ink", 5, 3, 5, 6);
    ellipse("blue", 8, 8, 9, 9);
  },
  snow({ path, line }) {
    line("ink", 5, 0, 5, 11); line("aqua", 0, 5, 11, 5);
    line("blue", 2, 2, 9, 9); line("blue", 9, 2, 2, 9);
    path("ink", 3, 1, 5, 3, 7, 1); path("ink", 3, 10, 5, 8, 7, 10);
  },
  umbrella({ ellipse, rect, path }) {
    ellipse("lilac", 0, 1, 11, 8); rect(null, 0, 6, 11, 10);
    path("gold", 5, 5, 5, 10, 7, 10, 8, 9);
  },
  partly(g) { g.ellipse("gold", 1, 0, 7, 6); g.rect("warm", 2, 1, 4, 2); cloud(g, "blue", 4); },
  fog(g) { cloud(g, "metal", 0); g.line("ink", 0, 7, 9, 7); g.line("blue", 2, 10, 11, 10); },
  rainbow({ ellipse, rect }) {
    ellipse("red", 0, 0, 11, 11); ellipse("gold", 1, 2, 10, 11);
    ellipse("aqua", 2, 4, 9, 11); ellipse(null, 4, 6, 7, 11); rect(null, 0, 9, 11, 11);
  },
  horizon({ ellipse, line, rect }, dusk = false) {
    ellipse(dusk ? "red" : "gold", 2, 2, 9, 8); rect(null, 0, 7, 11, 11);
    line("aqua", 0, 8, 11, 8); line(dusk ? "violet" : "blue", 3, 10, 8, 10);
  },
  thermometer({ box, rect, ellipse, line }) {
    box("ink", 4, 0, 7, 8); rect("orange", 5, 3, 6, 8);
    ellipse("red", 3, 7, 8, 11); rect("warm", 4, 8, 5, 9); line("blue", 8, 3, 9, 3);
  },
  fire({ ellipse, path, line }) {
    ellipse("orange", 1, 4, 10, 11); path("orange", 2, 8, 5, 1, 5, 4, 8, 7);
    ellipse("gold", 4, 6, 8, 10); line("warm", 5, 9, 6, 7);
  },
  fan({ ellipse, rect }, phase = 0) {
    const blades = [[4, 1, 8, 4], [7, 5, 10, 9], [2, 7, 6, 10], [1, 3, 4, 6]];
    blades.forEach((blade, index) => ellipse((index + phase) % 2 ? "aqua" : "cobalt", ...blade));
    rect("ink", 5, 5, 6, 6);
  },
  plant(g) { leaf(g); g.rect("wood", 2, 8, 9, 9); g.rect("gold", 3, 9, 8, 11); },
  co2({ ellipse, path }) {
    ellipse("aqua", 0, 3, 4, 7); ellipse("blue", 7, 1, 11, 5); ellipse("green", 7, 7, 11, 11);
    path("ink", 4, 5, 7, 3); path("ink", 4, 6, 7, 8);
  },
  radiator({ box, rect, line }) {
    box("orange", 1, 3, 10, 9);
    [3, 5, 7].forEach((x) => line("gold", x, 4, x, 8));
    rect("metal", 2, 10, 3, 10); rect("metal", 8, 10, 9, 10);
  },
  ac({ box, rect, line }) {
    box("metal", 1, 1, 10, 6); rect("blue", 2, 4, 9, 5);
    [3, 6, 9].forEach((x) => line("aqua", x, 8, x - 1, 10));
  },
  tank({ box, rect, path }, level = 6) {
    box("metal", 2, 1, 9, 10); rect("cobalt", 3, level, 8, 9);
    path("aqua", 3, level, 5, level - 1, 7, level, 8, level);
  },
  valve({ line, box, rect }) {
    line("blue", 0, 8, 11, 8); box("metal", 3, 6, 8, 10);
    line("orange", 5, 2, 5, 6); rect("gold", 3, 1, 7, 2);
  },
  sensor({ box, ellipse, rect }, color = "aqua") {
    box("metal", 2, 1, 9, 10); ellipse("shade", 3, 3, 8, 8); ellipse(color, 4, 4, 7, 7);
    rect("ink", 5, 2, 6, 2);
  },
  plug({ rect, path }, color = "aqua") {
    rect("ink", 3, 1, 3, 4); rect("ink", 8, 1, 8, 4);
    rect(color, 2, 4, 9, 7); rect("cobalt", 4, 7, 7, 8); path("blue", 5, 8, 5, 10, 8, 10);
  },
  outlet({ box, ellipse, rect }) {
    box("metal", 1, 1, 10, 10); ellipse("cobalt", 3, 3, 8, 8);
    rect("ink", 4, 4, 4, 6); rect("ink", 7, 4, 7, 6);
  },
  lock({ path, rect }, open = false) {
    path("metal", 3, 5, 3, 2, 4, 1, 7, 1, 8, 2, 8, open ? 3 : 5);
    rect("gold", 2, 5, 9, 10); rect("warm", 2, 5, 9, 5); rect("soil", 5, 7, 6, 9);
  },
  key({ ellipse, path, line }) {
    ellipse("gold", 0, 1, 6, 7); ellipse(null, 2, 3, 4, 5);
    path("warm", 5, 6, 9, 10, 10, 9); line("gold", 7, 8, 8, 7);
  },
  garage(g) {
    house(g, "metal", "shade"); g.box("blue", 3, 5, 8, 10); g.line("aqua", 3, 7, 8, 7);
  },
  blinds({ box, line }, curtain = false) {
    box("metal", 1, 1, 10, 10);
    for (const x of [3, 5, 7, 9]) {
      if (curtain) line(x % 4 === 1 ? "lilac" : "violet", x, 2, x, 9);
      else line(x % 4 === 1 ? "aqua" : "blue", 2, x, 9, x);
    }
  },
  lamp({ rect, line, path }, pendant = false) {
    if (pendant) line("metal", 5, 0, 5, 3);
    path("warm", 2, 6, 4, 3, 7, 3, 9, 6);
    rect("gold", 2, 6, 9, 6);
    if (pendant) { line("orange", 3, 8, 2, 10); line("orange", 8, 8, 9, 10); }
    else { line("metal", 5, 7, 5, 10); line("ink", 3, 10, 8, 10); }
  },
  robot({ ellipse, line, rect }) {
    ellipse("shade", 1, 2, 10, 10); ellipse("metal", 2, 2, 9, 8);
    ellipse("cobalt", 4, 3, 7, 6); rect("aqua", 5, 4, 6, 5); line("ink", 4, 8, 7, 8);
  },
  bed({ rect, line }, bunks = false) {
    rect("wood", 1, 2, 1, 10); rect("lilac", 2, 4, 9, 7);
    rect("ink", 2, 4, 4, 5); rect("violet", 5, 5, 10, 7); line("wood", 1, 8, 10, 8);
    line("metal", 10, 6, 10, 10);
    if (bunks) { line("blue", 2, 2, 9, 2); line("gold", 8, 3, 8, 10); }
  },
  bath({ path, line, rect }) {
    path("metal", 2, 6, 2, 2, 3, 1, 4, 2);
    path("ink", 0, 6, 11, 6, 9, 9, 2, 9, 0, 6);
    rect("blue", 3, 7, 8, 8); line("aqua", 3, 7, 7, 7); rect("metal", 3, 10, 4, 10);
  },
  shower({ path, line }) {
    path("metal", 1, 9, 1, 3, 3, 1, 6, 1, 8, 3);
    line("ink", 6, 4, 10, 4); line("aqua", 6, 6, 5, 8); line("blue", 9, 6, 9, 9);
  },
  paw({ ellipse }) {
    [[1, 2], [4, 1], [7, 1], [9, 3]].forEach(([x, y]) => ellipse("warm", x, y, x + 1, y + 2));
    ellipse("wood", 2, 5, 9, 10); ellipse("gold", 4, 6, 7, 8);
  },
  package({ box, rect, line }) {
    rect("wood", 1, 2, 10, 10); box("gold", 1, 2, 10, 10);
    rect("warm", 4, 2, 6, 6); line("ink", 7, 8, 9, 8);
  },
  faucet({ path, rect, line }) {
    path("metal", 2, 2, 8, 2, 8, 3, 5, 3, 5, 5, 9, 5, 10, 6);
    rect("ink", 2, 5, 6, 6); line("blue", 10, 8, 10, 10);
  },
  sofa({ rect, box, line }, single = false) {
    const left = single ? 2 : 1, right = single ? 9 : 10;
    rect("violet", left + 1, 3, right - 1, 7);
    line("lilac", left + 1, 4, right - 1, 4);
    rect("lilac", left, 6, right, 8);
    box("violet", left, 6, right, 9);
    line("wood", left + 1, 9, left + 1, 10); line("wood", right - 1, 9, right - 1, 10);
  },
  table({ rect, line }, desk = false) {
    rect("warm", 1, 5, 10, 6); line("wood", 2, 7, 2, 10); line("wood", 9, 7, 9, 10);
    if (desk) { rect("blue", 3, 1, 7, 3); line("metal", 5, 3, 5, 4); }
    else { rect("gold", 3, 3, 4, 4); rect("aqua", 7, 3, 8, 4); }
  },
  shelf({ box, rect, line }, books = true) {
    box("wood", 1, 1, 10, 10); line("gold", 1, 5, 10, 5);
    if (books) {
      rect("lilac", 2, 2, 3, 4); rect("aqua", 5, 2, 6, 4); rect("red", 7, 6, 8, 9);
    } else { line("warm", 4, 3, 7, 3); line("warm", 4, 7, 7, 7); }
  },
  mirror({ ellipse, line }) {
    ellipse("gold", 2, 0, 9, 11); ellipse("cobalt", 3, 1, 8, 10); line("aqua", 4, 7, 7, 3);
  },
  rug({ box, rect, path }) {
    rect("violet", 0, 3, 11, 8); box("lilac", 1, 3, 10, 8); path("warm", 3, 5, 5, 4, 7, 5, 5, 7, 3, 5);
  },
  switch({ box, rect }, color = "green") {
    box("metal", 2, 1, 9, 10); rect("shade", 4, 3, 7, 8); rect(color, 4, 3, 7, 4); rect("ink", 5, 7, 6, 7);
  },
  camera({ rect, ellipse, line }) {
    rect("metal", 1, 3, 10, 8); ellipse("cobalt", 3, 3, 8, 8); ellipse("aqua", 4, 4, 7, 7);
    rect("ink", 5, 4, 6, 5); line("gold", 9, 4, 10, 4); line("shade", 5, 9, 7, 9);
  },
  strip({ path, rect }) {
    path("lilac", 1, 2, 9, 2, 9, 8, 2, 8);
    rect("red", 2, 2, 3, 2); rect("gold", 6, 2, 7, 2); rect("aqua", 8, 8, 9, 8); rect("green", 4, 8, 6, 8);
  },
  cooktop({ box, ellipse }) {
    box("metal", 1, 1, 10, 10); ellipse("orange", 2, 2, 5, 5); ellipse("lilac", 6, 2, 9, 5);
    ellipse("red", 2, 6, 5, 9); ellipse("gold", 6, 6, 9, 9);
  },
  vacuum({ path, rect, line }) {
    path("metal", 2, 9, 5, 6, 9, 2); rect("violet", 7, 1, 10, 4);
    rect("cobalt", 1, 8, 5, 10); line("aqua", 2, 8, 4, 8);
  },
  mail({ box, rect, path }) {
    rect("cobalt", 1, 2, 10, 9); box("blue", 1, 2, 10, 9); path("ink", 2, 3, 5, 6, 6, 6, 9, 3);
  },
  info({ ellipse, rect }) {
    ellipse("cobalt", 1, 1, 10, 10); rect("ink", 5, 3, 6, 3); rect("aqua", 5, 5, 6, 8);
  },
  warning({ path, rect }) {
    path("gold", 0, 10, 5, 1, 6, 1, 11, 10, 0, 10);
    rect("warm", 5, 4, 6, 6); rect("red", 5, 8, 6, 8);
  },
  chart({ path, line }) {
    path("shade", 1, 1, 1, 10, 10, 10); path("aqua", 2, 8, 4, 5, 6, 7, 10, 2); line("ink", 9, 2, 10, 2);
  },
  arrow({ line, path }, direction = "up") {
    if (direction === "left") { path("blue", 5, 2, 1, 5, 5, 9); line("ink", 2, 5, 10, 5); }
    else if (direction === "right") { path("blue", 6, 2, 10, 5, 6, 9); line("ink", 1, 5, 9, 5); }
    else if (direction === "down") { path("red", 2, 6, 5, 10, 9, 6); line("pink", 5, 1, 5, 9); }
    else { path("green", 2, 5, 5, 1, 9, 5); line("aqua", 5, 2, 5, 10); }
  },
  link({ ellipse, line }) {
    ellipse("blue", 1, 5, 7, 10); ellipse(null, 2, 6, 6, 9);
    ellipse("aqua", 4, 1, 10, 6); ellipse(null, 5, 2, 9, 5); line("ink", 4, 7, 7, 4);
  },
  pause({ rect }) { rect("blue", 2, 2, 4, 9); rect("lilac", 7, 2, 9, 9); rect("ink", 2, 2, 4, 2); },
  play({ line, rect }) {
    for (let x = 2; x <= 10; x++) line(x < 6 ? "green" : "pine", x, 1 + Math.floor((x - 2) / 2), x, 10 - Math.floor((x - 2) / 2));
    rect("ink", 2, 2, 3, 5);
  },
  sync({ path }) {
    path("aqua", 1, 4, 3, 2, 8, 2, 10, 4, 10, 1); path("blue", 10, 7, 8, 9, 3, 9, 1, 7, 1, 10);
  },
  shield({ path, line }) {
    path("blue", 1, 2, 5, 1, 6, 1, 10, 2, 9, 7, 6, 10, 5, 10, 2, 7, 1, 2);
    path("green", 3, 5, 5, 7, 8, 4); line("ink", 5, 7, 6, 6);
  },
  standby({ ellipse, rect, line }) {
    ellipse("blue", 1, 1, 10, 10); ellipse(null, 2, 2, 9, 9); rect(null, 4, 0, 7, 3); line("ink", 5, 1, 5, 5);
  },
  solar({ box, line, rect, ellipse }) {
    ellipse("gold", 7, 0, 11, 4); box("blue", 1, 4, 9, 9);
    rect("cobalt", 2, 5, 8, 8); line("aqua", 2, 7, 8, 7); line("blue", 5, 5, 5, 8); line("metal", 3, 10, 7, 10);
  },
  tower({ path, line }) {
    path("metal", 2, 10, 5, 1, 6, 1, 9, 10); line("aqua", 3, 4, 8, 4); line("blue", 2, 7, 9, 7);
    path("warm", 0, 5, 3, 4, 8, 4, 11, 5);
  },
  meter({ box, rect, line }) {
    box("metal", 2, 1, 9, 10); rect("cobalt", 3, 3, 8, 6);
    line("aqua", 4, 4, 7, 4); rect("gold", 5, 8, 6, 8);
  },
  gauge({ ellipse, rect, line }) {
    ellipse("blue", 1, 1, 10, 10); ellipse(null, 2, 2, 9, 9);
    rect(null, 0, 8, 11, 11); line("gold", 5, 8, 8, 4); rect("ink", 4, 8, 6, 8);
  },
  bell({ ellipse, rect, line }) {
    ellipse("lilac", 2, 2, 9, 8); rect("violet", 2, 5, 9, 8); rect("lilac", 1, 8, 10, 8);
    rect("ink", 4, 3, 5, 5); line("gold", 5, 10, 6, 10);
  },
  music({ ellipse, path, line }) {
    path("lilac", 3, 8, 3, 3, 9, 1, 9, 7); line("ink", 3, 4, 9, 2);
    ellipse("violet", 1, 7, 4, 10); ellipse("blue", 7, 6, 10, 9);
  },
  speaker({ rect, path, line }, muted = false) {
    rect("blue", 1, 4, 4, 7); path("metal", 4, 4, 6, 2, 6, 9, 4, 7);
    if (muted) { line("red", 8, 4, 10, 7); line("red", 10, 4, 8, 7); }
    else path("aqua", 8, 3, 10, 5, 10, 6, 8, 8);
  },
  hourglass({ line, path, rect }, phase = 0) {
    line("metal", 2, 1, 9, 1); line("metal", 2, 10, 9, 10);
    path("lilac", 3, 2, 4, 4, 7, 7, 8, 9); path("lilac", 8, 2, 7, 4, 4, 7, 3, 9);
    if (phase < 2) rect("warm", 4, 3, 7, 3);
    rect("gold", 4, 9, 7, 9); rect("warm", 5, 4 + phase % 4, 5, 4 + phase % 4);
  },
  headphones({ path, rect }) {
    path("lilac", 1, 8, 1, 4, 3, 2, 8, 2, 10, 4, 10, 8);
    rect("violet", 1, 6, 3, 9); rect("blue", 8, 6, 10, 9);
  },
  radio({ box, rect, line, ellipse }) {
    line("metal", 2, 4, 8, 0); box("metal", 1, 4, 10, 10);
    rect("gold", 2, 5, 9, 6); ellipse("cobalt", 3, 7, 5, 9); rect("aqua", 8, 8, 9, 8);
  },
  mic({ ellipse, path, line }) {
    ellipse("lilac", 3, 1, 8, 7); path("blue", 2, 5, 2, 7, 4, 9, 7, 9, 9, 7, 9, 5);
    line("metal", 5, 9, 5, 11); line("ink", 4, 11, 7, 11);
  },
  drum({ ellipse, rect, line }) {
    rect("violet", 1, 5, 10, 9); ellipse("pink", 1, 3, 10, 6);
    line("warm", 2, 1, 6, 4); line("gold", 9, 1, 5, 4); line("ink", 3, 8, 8, 8);
  },
  movie({ box, rect, path }) {
    box("violet", 1, 4, 10, 10); rect("lilac", 1, 4, 10, 5);
    path("ink", 1, 3, 9, 1, 10, 2, 2, 4); rect("blue", 4, 7, 7, 8);
  },
  equalizer({ line, rect }, phase = 0) {
    [1, 4, 7, 10].forEach((x, index) => {
      const level = 2 + (index * 4 + phase * 3) % 7;
      line(index % 2 ? "aqua" : "lilac", x, 10, x, 10 - level);
      rect("ink", x, 10 - level, x, 10 - level);
    });
  },
};

export function paintMotif(motif, size, args = [], badge = null) {
  const drawing = grid(size);
  motifs[motif](drawing, ...args);
  if (badge) {
    const { rect, line } = drawing;
    if (badge === "off") line("red", 1, 1, 10, 10);
    else if (badge === "spark") {
      rect("warm", 9, 1, 9, 3); rect("gold", 8, 2, 10, 2);
    } else rect(badge, 9, 9, 10, 10);
  }
  if (size === 6 && drawing.pixels.every((pixel) => pixel !== null)) {
    for (const index of [0, 5, 30, 35]) drawing.pixels[index] = null;
  }
  return drawing.pixels;
}
