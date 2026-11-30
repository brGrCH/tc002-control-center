import { onLanguageChange, tr } from "./i18n.js";
import { iconButton, uiIcon } from "./ui.js";
export { offlineIcons } from "./offline-icons.js";

export let iconCategories;
onLanguageChange(() => {
  iconCategories = [
  ["all", tr("Alle"), "apps", "▦"], ["colorful", tr("Mehrfarbig"), "palette-outline", "◐"],
  ["weather", tr("Wetter"), "weather-partly-cloudy", "☼"],
  ["climate", tr("Raumklima"), "thermometer", "♨"], ["home", tr("Zuhause"), "home-outline", "⌂"],
  ["rooms", tr("Räume"), "floor-plan", "▤"], ["furniture", tr("Möbel"), "sofa-outline", "▰"],
  ["smart-home", "Smart Home", "home-automation", "⌂"], ["household", tr("Haushalt"), "washing-machine", "▣"],
  ["power", tr("Energie"), "lightning-bolt-outline", "ϟ"], ["status", "Status", "check-circle-outline", "✓"],
  ["time", tr("Zeit & Medien"), "clock-outline", "◷"], ["own", tr("Eigene"), "folder-outline", "▱"],
  ["animated", tr("Animiert"), "play-circle-outline", "▶"],
  ["motion", tr("Bewegte Pixel"), "movie-open-outline", "▶"],
];
});

const iconCatalogs = {
  mdi: { name: "Material Design Icons", credit: "Pictogrammers · Apache 2.0" },
  "material-symbols": { name: "Material Symbols", credit: "Google · Apache 2.0" },
  tabler: { name: "Tabler Icons", credit: "Paweł Kuna · MIT" },
  ph: { name: "Phosphor", credit: "Phosphor Icons · MIT" },
  "fluent-emoji-flat": { name: "Fluent Emoji Flat", credit: "Microsoft · MIT", color: true },
  "fluent-emoji": { name: "Fluent Emoji", credit: "Microsoft · MIT", color: true },
  noto: { name: "Noto Emoji", credit: "Google · Apache 2.0", color: true },
};
const catalogIconId = /^([a-z0-9-]+):([a-z0-9-]{1,96})$/;

export function iconPicker(size = 8) {
  return `<div class="layout-dialog-body"><div class="section-heading"><h2 id="dialog-title">${tr("Icon auswählen")}</h2>
    <button form="icon-close" value="close">${tr("Schliessen")}</button></div>
    <div class="icon-search"><label class="search-box"><span class="sr-only">${tr("Icons suchen")}</span><input id="icon-filter" type="search" maxlength="80"
      aria-describedby="dialog-description" placeholder="${tr("z. B. Sofa, Küche oder Bewegungsmelder")}" autofocus></label>
      <details class="icon-sources"><summary>${tr("Weitere Quellen")}</summary><div class="section-buttons">
        <button class="with-icon" data-action="icon-search">${uiIcon("web", "◎")} ${tr("Online suchen")}</button>
        <label class="icon-upload with-icon">${uiIcon("tray-arrow-up", "↑")} ${tr("Eigene Datei")}<input type="file" id="icon-upload" accept="image/png,image/jpeg,image/gif,image/webp"></label>
        <button class="with-icon" data-action="icon-design-new">${uiIcon("pencil-plus-outline", "✎")} ${tr("Icon entwerfen")}</button>
      </div><small id="dialog-description" class="muted">${tr("Mit «Online suchen» sendest du den Suchbegriff an Iconify.")}</small></details></div>
    <div id="icon-selected" hidden></div><p id="icon-message" class="muted" role="status"></p>
    <section id="icon-online-section" hidden><h3>${tr("Online-Treffer")}</h3><div id="icon-online-results"></div>
      <button class="with-icon icon-more" data-action="icon-more" hidden>${uiIcon("plus", "+")} ${tr("Mehr Online-Icons")}</button></section>
    <section class="icon-library"><div class="icon-library-tools">
      <div class="icon-library-size subtabs" role="group" aria-label="${tr("Icon-Grösse")}">
        ${[6, 8, 12].map((pixels) => `<button data-action="icon-library-size" data-key="${pixels}"
          aria-pressed="${pixels === size}">${pixels} px</button>`).join("")}
      </div>
      <details class="icon-category-filter"><summary>${tr("Kategorien")}</summary>
      <div class="icon-categories subtabs" role="group" aria-label="${tr("Icon-Kategorien")}">${iconCategories.map(([key, label, icon, fallback]) =>
        `<button class="with-icon" data-action="icon-category" data-key="${key}" aria-pressed="${key === "all"}">${uiIcon(icon, fallback)}${label}</button>`).join("")}</div>
      </details></div>
      <small id="icon-count"></small>
      <div id="icon-results"></div>
      <button class="with-icon icon-more" data-action="icon-local-more" hidden>${uiIcon("plus", "+")} ${tr("Weitere Icons")}</button></section>
    <form method="dialog" id="icon-close"></form></div>`;
}

export function iconTiles(items, escape) {
  if (!items.length) return `<p class="empty-state">${tr("Keine Icons gefunden.")}</p>`;
  return `<div class="icon-grid">${items.map(([key, icon]) => `<article class="icon-tile">
    <button data-action="icon-choice" data-key="${escape(key)}" title="${escape(icon.name)}">
      ${icon.pixels ? `<canvas data-icon-preview="${escape(key)}" width="16" height="16" aria-hidden="true"></canvas>` : ""}
      <span>${escape(icon.name)}</span>${icon.frames ? '<small class="with-icon">' + uiIcon("play-circle-outline", "▶") + ` ${tr("Animiert")}</small>` : ""}</button>
    ${key.startsWith("icon-") ? `<div class="icon-tile-tools">
      ${!icon.source && icon.width <= 16 && icon.height <= 16 ?
        iconButton("icon-design-edit", "pencil-outline", tr("Im Icon-Designer öffnen"), "✎", 'data-key="' + escape(key) + '"') : ""}
      ${iconButton("icon-delete", "trash-can-outline", tr("{0} entfernen", escape(icon.name)), "×", 'data-key="' + escape(key) + '"')}
      </div>` : ""}
    </article>`).join("")}</div>`;
}

export function iconCandidate(bitmap, escape) {
  const catalog = iconCatalogs[bitmap.source?.split(":")[0]];
  return `<div class="icon-candidate"><div class="icon-samples">${[6, 8, 12].map((size) =>
      `<div><canvas data-icon-sample="${size}" width="16" height="16" aria-hidden="true"></canvas><small>${size} px</small></div>`).join("")}</div>
    <div><strong>${escape(bitmap.name)}</strong>
    ${bitmap.frames ? `<p class="muted">${tr("Animiert")}</p>` : ""}
    ${catalog ? `<small>${catalog.name} · ${catalog.credit}</small>` : ""}</div>
    <div class="section-buttons"><button class="primary" data-action="icon-use">${tr("Icon einsetzen")}</button>
      <button data-action="icon-store">${tr("In Bibliothek speichern und einsetzen")}</button></div></div>`;
}

function readIconPixels(image, sourceBox, width, height, smooth) {
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  const context = canvas.getContext("2d", { willReadFrequently: true });
  context.imageSmoothingEnabled = smooth;
  context.imageSmoothingQuality = "high";
  context.drawImage(image, ...sourceBox, 0, 0, width, height);
  const rgba = context.getImageData(0, 0, width, height).data;
  const pixels = Array.from({ length: width * height }, (_, index) => {
    const offset = 4 * index;
    return rgba[offset + 3] < (smooth ? 96 : 128) ? null : rgba[offset] * 65536 + rgba[offset + 1] * 256 + rgba[offset + 2];
  });
  return new Set(pixels.filter((value) => value !== null)).size > 255
    ? pixels.map((value) => value === null ? null : value & 0xe0e080) : pixels;
}

export async function rasterizeIcon(imageBlob, name, source = "") {
  const url = URL.createObjectURL(imageBlob);
  const image = new Image();
  try {
    image.src = url;
    await image.decode();
    if (!image.naturalWidth || !image.naturalHeight || image.naturalWidth * image.naturalHeight > 16000000) {
      throw new Error(tr("Die Bilddatei hat eine ungültige oder zu grosse Auflösung."));
    }
    let sourceBox = [0, 0, image.naturalWidth, image.naturalHeight];
    if (source) {
      const pixels = readIconPixels(image, sourceBox, image.naturalWidth, image.naturalHeight, false);
      let minX = image.naturalWidth, minY = image.naturalHeight, maxX = -1, maxY = -1;
      pixels.forEach((pixel, index) => {
        if (pixel !== null) {
          const x = index % image.naturalWidth, y = Math.floor(index / image.naturalWidth);
          minX = Math.min(minX, x);
          minY = Math.min(minY, y);
          maxX = Math.max(maxX, x);
          maxY = Math.max(maxY, y);
        }
      });
      if (maxX === -1) throw new Error(tr("Das Icon enthält keine sichtbaren Pixel."));
      const left = Math.max(0, minX - 1), top = Math.max(0, minY - 1);
      sourceBox = [left, top, Math.min(image.naturalWidth, maxX + 2) - left, Math.min(image.naturalHeight, maxY + 2) - top];
    }
    const fit = (maxWidth, maxHeight) => {
      const [, , w, h] = sourceBox;
      const ratio = Math.min(source ? Infinity : 1, maxWidth / w, maxHeight / h);
      const width = Math.max(1, Math.floor(w * ratio + 1e-9)), height = Math.max(1, Math.floor(h * ratio + 1e-9));
      return { width, height, pixels: readIconPixels(image, sourceBox, width, height, Boolean(source)) };
    };
    const variants = source ? Object.fromEntries([6, 8, 12].map((size) => [size, fit(size, size)])
      .filter(([, variant]) => variant.pixels.some((color) => color !== null))) : null;
    const base = variants?.[12] || fit(52, 16);
    if (!base.pixels.some((value) => value !== null)) throw new Error(tr("Das Icon enthält keine sichtbaren Pixel."));
    return { name: name.slice(0, 80) || tr("Eigenes Icon"), ...base, source, ...(variants ? { variants } : {}) };
  } finally {
    URL.revokeObjectURL(url);
  }
}

export async function rasterizeGif(file, name) {
  if (!globalThis.ImageDecoder || !await ImageDecoder.isTypeSupported("image/gif")) return null;
  const data = await file.arrayBuffer();
  if (data.byteLength < 13) return null;
  const header = new DataView(data);
  const sourceWidth = header.getUint16(6, true), sourceHeight = header.getUint16(8, true);
  if (!sourceWidth || !sourceHeight || sourceWidth * sourceHeight > 1000000) return null;
  const decoder = new ImageDecoder({ data, type: "image/gif", preferAnimation: true });
  try {
    await decoder.tracks.ready;
    const count = decoder.tracks.selectedTrack?.frameCount;
    if (!count || count < 2 || count > 16) return null;
    const ratio = Math.min(1, 12 / sourceWidth, 12 / sourceHeight);
    const width = Math.max(1, Math.floor(sourceWidth * ratio + 1e-9));
    const height = Math.max(1, Math.floor(sourceHeight * ratio + 1e-9));
    const frames = [];
    for (let frameIndex = 0; frameIndex < count; frameIndex++) {
      const { image } = await decoder.decode({ frameIndex });
      try {
        frames.push({
          pixels: readIconPixels(image, [0, 0, image.displayWidth, image.displayHeight], width, height, ratio < 1),
          delay_ms: Math.max(40, Math.min(2000, Math.round((image.duration || 100000) / 10000) * 10)),
        });
      } finally {
        image.close();
      }
    }
    const poster = frames.find((frame) => frame.pixels.some((pixel) => pixel !== null));
    return poster ? { name: name.slice(0, 80) || tr("Eigenes Icon"), width, height, pixels: poster.pixels, source: "", frames } : null;
  } finally {
    decoder.close();
  }
}

// Iconify indexes English icon names. Only translate the user's explicit search.
const catalogKeywords = new Map(Object.entries({
  kueche: "kitchen", wohnzimmer: "sofa", schlafzimmer: "bed", bad: "bath", badezimmer: "bath",
  arbeitszimmer: "desk", kinderzimmer: "baby", flur: "door", balkon: "balcony", garten: "garden",
  haus: "home", wohnung: "home", moebel: "furniture", stuhl: "chair", tisch: "table",
  bett: "bed", schrank: "wardrobe", kuehlschrank: "fridge", herd: "stove", ofen: "oven",
  waschmaschine: "washing machine", saugroboter: "robot vacuum", geschirrspueler: "dishwasher",
  bewegung: "motion", bewegungsmelder: "motion sensor", bewegungssensor: "motion sensor",
  praesenzmelder: "motion sensor", tuer: "door", fenster: "window", fensterkontakt: "window sensor",
  schalter: "switch", steckdose: "power plug", lampe: "lamp", licht: "light", helligkeit: "brightness",
  heizung: "radiator", temperatur: "thermometer", luftfeuchte: "humidity", feuchtigkeit: "humidity",
  lueftung: "fan", luefter: "fan", luftqualitaet: "air quality", strom: "electricity",
  stromzaehler: "meter electric", solaranlage: "solar panel", akku: "battery", laden: "charging",
  "tuer offen": "door open", "licht an": "lightbulb on", "licht aus": "lightbulb off",
  uhr: "clock", wecker: "alarm clock", wetter: "weather", sonne: "sun", regen: "rain",
  wolke: "cloud", schnee: "snow", musik: "music", lautstaerke: "volume", warnung: "alert",
}));

function catalogQuery(term) {
  const key = term.trim().toLowerCase().replaceAll("ä", "ae").replaceAll("ö", "oe")
    .replaceAll("ü", "ue").replaceAll("ß", "ss").replace(/\s+/g, " ");
  return catalogKeywords.get(key) ?? term.trim();
}

export async function searchIconify(term) {
  const groups = [false, true].map((color) => Object.keys(iconCatalogs)
    .filter((key) => Boolean(iconCatalogs[key].color) === color));
  const responses = await Promise.allSettled(groups.map(async (catalogs, index) => {
    const limit = index === 0 ? 32 : 64;
    const url = new URL("https://api.iconify.design/search");
    url.search = new URLSearchParams({ query: catalogQuery(term), prefixes: catalogs.join(","), limit: String(limit) });
    const response = await fetch(url, { credentials: "omit", referrerPolicy: "no-referrer", signal: AbortSignal.timeout(8000) });
    if (!response.ok) throw new Error(tr("Online-Katalog nicht erreichbar"));
    const data = await response.json();
    return Array.isArray(data.icons) ? data.icons.filter((key) =>
      typeof key === "string" && catalogs.includes(catalogIconId.exec(key)?.[1])).slice(0, limit) : [];
  }));
  if (responses.every((response) => response.status === "rejected")) {
    throw new Error(tr("Der Online-Katalog ist gerade nicht erreichbar."));
  }
  const [mono, color] = responses.map((response) => response.value || []);
  const mixed = Array.from({ length: Math.max(mono.length, Math.ceil(color.length / 2)) }, (_, index) =>
    [color[index * 2], color[index * 2 + 1], mono[index]]).flat().filter(Boolean);
  return [...new Set(mixed)];
}

export async function fetchIconify(key) {
  const match = catalogIconId.exec(key);
  if (!match || !Object.hasOwn(iconCatalogs, match[1])) throw new Error(tr("Unbekanntes Katalog-Icon."));
  const [, catalog, name] = match;
  const url = new URL(`https://api.iconify.design/${catalog}/${name}.svg`);
  url.search = new URLSearchParams({ height: "48" });
  if (!iconCatalogs[catalog].color) url.searchParams.set("color", "#ffffff");
  const response = await fetch(url, { credentials: "omit", referrerPolicy: "no-referrer", signal: AbortSignal.timeout(8000) });
  if (!response.ok) throw new Error(tr("Das Icon konnte nicht geladen werden."));
  const blob = await response.blob();
  if (blob.size > 100000 || blob.type.split(";")[0].trim() !== "image/svg+xml") throw new Error(tr("Der Katalog hat kein gültiges Icon geliefert."));
  return rasterizeIcon(blob, name.replaceAll("-", " "), key);
}
