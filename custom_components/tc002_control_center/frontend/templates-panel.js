import { onLanguageChange, tr, uiLocale } from "./i18n.js";
import { iconButton, uiIcon } from "./ui.js";
import { matchesWords } from "./workspace-search.js";

let closeButton;
onLanguageChange(() => {
  closeButton = `<button value="close" form="layout-close">${tr("Schliessen")}</button>`;
});
const closeForm = '<form method="dialog" id="layout-close"></form>';

export function layoutHub(templates, escape) {
  const card = ([key, item]) => {
    const reference = `data-key="${escape(key)}"`;
    return `<li class="template-tile" data-template-search="${escape(`${item.name} ${item.description || ""}`)}">
      <button class="template-open" data-action="layout-template-open" ${reference}>
        <span class="template-preview"><canvas data-template-preview="${escape(key)}" width="52" height="16" hidden aria-hidden="true"></canvas>
          ${uiIcon("dots-grid", "▦")}</span>
        <span class="template-card-label"><strong>${escape(item.name)}</strong>${uiIcon("chevron-right", "›")}</span>
        ${item.description ? `<small class="template-description">${escape(item.description)}</small>` : ""}
      </button>
      <div class="template-tile-actions">${iconButton("layout-template-export", "download-outline", tr("Vorlage exportieren"), "↓", reference)}
        ${item.builtin ? "" : iconButton("layout-template-delete", "trash-can-outline", tr("Vorlage entfernen"), "×", reference)}</div>
    </li>`;
  };
  const entries = Object.entries(templates);
  const sections = [
    ["one", tr("Ein Wert")], ["two", tr("Zwei Werte")], ["three", tr("Drei Werte")], ["charts", tr("Diagramme")],
    ["states", tr("Zustände")], ["basics", tr("Grundlayouts")], ["own", tr("Meine Vorlagen")],
  ];
  const category = (item) => !item.builtin ? "own" : !item.designed ? "basics" :
    item.category === "charts" || item.category === "states" ? item.category :
    item.value_count === 3 ? "three" : item.value_count === 2 ? "two" : "one";
  const groups = sections.map(([key, label]) => [key, label, entries.filter(([, item]) => category(item) === key)])
    .filter(([, , items]) => items.length);
  return `<div class="layout-dialog-body template-gallery"><div class="section-heading"><h2 id="dialog-title">${tr("Vorlagenbibliothek")}</h2>${closeButton}</div>
    <p id="layout-error" class="input-error" role="status"></p>
    <div class="template-tools"><label class="search-box template-search">${uiIcon("magnify", "⌕")}<span class="sr-only">${tr("Vorlagen suchen")}</span>
      <input type="search" id="template-query" placeholder="${tr("Vorlagen suchen")}"></label>
    <details class="template-import"><summary>${tr("Datei importieren")}</summary>
      <div class="section-buttons"><label class="icon-upload with-icon">${uiIcon("file-import-outline", "↑")} ${tr("TC002-Datei öffnen")}
        <input type="file" id="layout-file" accept=".json,application/json" aria-describedby="layout-error"></label>
        <button class="with-icon" data-action="layout-native-open">${uiIcon("code-braces", "{}")} ${tr("AWTRIX-JSON einfügen")}</button></div>
    </details></div>
    <div class="template-filters" aria-label="${tr("Vorlagen filtern")}" role="group">
      <button data-action="template-filter" data-key="all" aria-pressed="true">${tr("Alle")}</button>
      ${groups.map(([key, label]) => `<button data-action="template-filter" data-key="${key}" aria-pressed="false">${label}</button>`).join("")}</div>
    <p id="template-search-feedback" class="muted" role="status" hidden></p>
    ${groups.map(([key, label, items]) => `<section data-template-group="${key}"><h3>${label}</h3><ul class="template-grid">${items.map(card).join("")}</ul></section>`).join("")}
    ${closeForm}</div>`;
}

export function filterTemplates(gallery, query) {
  const filtering = Boolean(query.trim());
  const category = gallery.querySelector('[data-action="template-filter"][aria-pressed="true"]')?.dataset.key ?? "all";
  let count = 0;
  for (const group of gallery.querySelectorAll("[data-template-group]")) {
    let matches = 0;
    for (const tile of group.querySelectorAll("[data-template-search]")) {
      tile.hidden = (category !== "all" && group.dataset.templateGroup !== category) ||
        (filtering && !matchesWords(tile.dataset.templateSearch, query));
      if (!tile.hidden) matches++;
    }
    count += matches;
    group.hidden = matches === 0;
  }
  const feedback = gallery.querySelector("#template-search-feedback");
  feedback.hidden = !filtering;
  if (filtering) feedback.textContent = count ? tr("{0} Treffer", count) : tr("Keine passende Vorlage gefunden.");
}

export function templateExample(preview, choices = []) {
  const mapped = preview.bindings.map((_, index) => choices[index] || `__tc002_preview__${index}`);
  const document = layoutDocument({ file: preview, choices: mapped });
  const byId = new Map(document.regions.map((region) => [region.id, region]));
  const states = {};
  const series = new Map();
  const samples = { temperature: ["22.4", "°C"], humidity: ["54", "%"], carbon_dioxide: ["925", "ppm"], battery: ["78", "%"] };
  for (const [index, binding] of preview.bindings.entries()) {
    if (choices[index]) continue;
    const entity = mapped[index];
    const example = preview.examples?.[index];
    const [reading, unit] = samples[binding.device_class] || ["42", binding.unit || ""];
    states[entity] = { state: example?.state ?? reading, attributes: { unit_of_measurement: binding.unit || unit } };
    for (const id of binding.regions) {
      const region = byId.get(id);
      if (region?.type === "chart") {
        const values = example?.values || Array.from({ length: 52 }, (_, x) => Math.round(12 + x * .65 + Math.sin(x * .24) * 7));
        series.set(`${entity}/${region.window}`, { data: { values } });
      }
    }
  }
  return { document, states, series };
}

export function layoutMapping(prepared, states, escape, notification = false) {
  const { file, choices } = prepared;
  const regions = Object.fromEntries(file.document.regions.map((region) => [region.id, region]));
  const entityLabel = (id, state) => state.attributes?.friendly_name || id;
  const options = Object.entries(states).sort(([a, left], [b, right]) =>
    entityLabel(a, left).localeCompare(entityLabel(b, right), uiLocale()) || a.localeCompare(b))
    .map(([id, state]) => `<option value="${escape(id)}">${escape(entityLabel(id, state))}</option>`).join("");
  const mappings = file.bindings.map((binding, index) => {
    const labels = binding.label || binding.regions.map((id) => {
      const [regionId, ruleIndex] = id.split(":");
      const item = regions[regionId];
      if (ruleIndex !== undefined) return binding.device_class === "battery_charging" ? tr("Ladesensor für die Animation") :
        tr("Regel {0} · {1}", Number(ruleIndex) + 1, item.bitmap?.name || item.text || regionId);
      if (item.type === "icon") return tr("Regel für {0}", item.bitmap.name);
      if (item.type === "chart") return tr("Diagramm");
      if (item.type === "line") return tr("Trennlinie");
      return item.type === "bar" ? tr("Balken") : item.text.trim() || "Text";
    }).join(tr(" und "));
    const original = binding.source && binding.source !== choices[index] ? tr("Ursprünglich {0}", binding.source) : "";
    const hint = [binding.unit, original].filter(Boolean).join(" · ");
    return `<label class="layout-binding"><strong>${escape(labels)}</strong><input type="text" autocomplete="off" spellcheck="false"
      list="layout-entities" data-layout-binding="${index}" value="${escape(choices[index])}" placeholder="${tr("Entität auswählen")}">
      ${hint ? `<small>${escape(hint)}</small>` : ""}</label>`;
  }).join("");
  return `<div class="layout-dialog-body"><div class="section-heading"><h2 id="dialog-title">${escape(file.document.name)}</h2>${closeButton}</div>
    <p id="dialog-description" class="muted">${file.bindings.length ? tr("Ordne die Entitäten zu und prüfe die Vorschau. ") : ""}
      ${notification ? tr("Die Vorlage ersetzt das aktuelle Benachrichtigungslayout.") : tr("Die App wird als neuer Entwurf gespeichert.")}</p>
    <div class="screen layout-screen"><canvas id="layout-preview" width="52" height="16" aria-label="${tr("Pixelvorschau des Imports")}"></canvas></div>
    ${prepared.examples?.length ? `<small class="muted" data-layout-example ${choices.every(Boolean) ? "hidden" : ""}>${tr("Beispielwerte für Felder ohne Entität")}</small>` : ""}
    ${prepared.notes?.length ? `<div class="native-notes"><h3>${tr("Beim Import prüfen")}</h3><ul>${prepared.notes.map((note) => `<li>${escape(note)}</li>`).join("")}</ul></div>` : ""}
    ${mappings ? `<section class="layout-bindings"><h3>${tr("Entitäten zuordnen")}</h3>
      <div class="form layout-map">${mappings}<datalist id="layout-entities">${options}</datalist></div></section>` : ""}
    <p id="layout-error" class="input-error" role="status"></p>
    <div class="editor-actions"><button data-action="layout-library">${tr("Zur Vorlagenliste")}</button>
      <button data-action="layout-import-template">${tr("Als Vorlage speichern")}</button>
      <button class="primary" data-action="layout-import-draft">${notification ? tr("Für Benachrichtigung verwenden") : tr("Als App-Entwurf öffnen")}</button></div>${closeForm}</div>`;
}

export function nativeImportForm(name, escape) {
  return `<div class="layout-dialog-body"><div class="section-heading"><h2 id="dialog-title">${tr("AWTRIX-JSON importieren")}</h2>${closeButton}</div>
    <p id="dialog-description" class="muted">${tr("Füge den JSON-Inhalt einer einzelnen App aus deiner Automation ein.")}</p>
    <div class="form"><label>${tr("App-Name")}<input id="native-app-name" maxlength="80" value="${escape(name)}"></label>
      <label>${tr("AWTRIX-JSON")}<textarea id="native-app-json" class="native-json" spellcheck="false"></textarea></label></div>
    <p id="layout-error" class="input-error" role="status"></p>
    <div class="editor-actions"><button data-action="layout-library">${tr("Zurück")}</button>
      <button class="primary" data-action="layout-native-preview">${tr("Vorschau öffnen")}</button></div>${closeForm}</div>`;
}

export function layoutExportOptions(name, escape) {
  return `<div class="layout-dialog-body"><div class="section-heading"><h2 id="dialog-title">${tr("Layout exportieren")}</h2>${closeButton}</div>
    <p id="dialog-description" class="muted">${escape(name)} ${tr("· JSON-Datei für TC002 Control Center")}</p>
    <fieldset class="layout-privacy"><legend>${tr("Entitäten in der Datei")}</legend>
      <label><input type="radio" name="layout-privacy" value="portable" checked> ${tr("Anonym ohne Entitäts-IDs")}</label>
      <label><input type="radio" name="layout-privacy" value="original"> ${tr("Mit ursprünglichen Entitäts-IDs")}</label></fieldset>
    <p class="muted">${tr("Name, Texte und Layout bleiben in beiden Varianten erhalten. Ohne IDs lassen sich die Entitäten beim Import neu zuordnen.")}</p>
    <p id="layout-error" class="input-error" role="status"></p>
    <div class="editor-actions"><button class="primary" data-action="layout-download">${tr("JSON herunterladen")}</button></div>${closeForm}</div>`;
}

export function layoutDocument(prepared) {
  const entities = new Map();
  const replaceText = new Set();
  prepared.file.bindings.forEach((binding, index) => {
    for (const id of binding.regions) {
      entities.set(id, prepared.choices[index]);
      if (binding.replace_text && prepared.choices[index]) replaceText.add(id);
    }
  });
  return { ...prepared.file.document,
    regions: prepared.file.document.regions.map((region) => ({ ...region, entity: entities.get(region.id) || "",
      ...(region.rules && { rules: region.rules.map((rule, index) => Object.hasOwn(rule, "entity")
        ? { ...rule, entity: entities.get(`${region.id}:${index}`) || "" } : rule) }),
      ...(region.type === "text" && replaceText.has(region.id) ? { text: "" } : {}) })) };
}
