import { onLanguageChange, tr, uiLocale } from "./i18n.js";
import { uiIcon } from "./ui.js";

export let gestureNames;
onLanguageChange(() => {
  gestureNames = {
  left: tr("Linke Taste · kurz"), select: tr("Mittlere Taste · kurz"), right: tr("Rechte Taste · kurz"),
  left_hold: tr("Linke Taste · lang"), select_hold: tr("Mittlere Taste · lang"), right_hold: tr("Rechte Taste · lang"),
  knob: tr("Drehknopf · kurz"), knob_hold: tr("Drehknopf · lang"),
  counterclockwise: tr("Nach links drehen"), clockwise: tr("Nach rechts drehen"),
};
});

let bindingNames;
onLanguageChange(() => {
  bindingNames = {
  none: tr("Keine Zusatzaktion"), display: tr("Display umschalten"), next: tr("Nächste App"), previous: tr("Vorherige App"),
  app: tr("Bestimmte App anzeigen"), fix_app: tr("App fixieren"), resume: tr("Rotation fortsetzen"), brighter: tr("Display heller"),
  dimmer: tr("Display dunkler"), louder: tr("Lauter"), quieter: tr("Leiser"), mute: tr("Stumm / Ton wieder an"),
  stop_alert: tr("Benachrichtigungston stoppen"), ack_alert: tr("Eigene sichtbare Benachrichtigung quittieren"),
  toggle_entity: tr("Licht, Schalter oder Helfer umschalten"), run_script: tr("Skript starten"), scene: tr("Szene aktivieren"),
  dim_light: tr("Licht dimmen"), brighten_light: tr("Licht heller stellen"), cycle_knob: tr("Drehmodus wechseln"),
  turn_forward: tr("Im Drehmodus vorwärts"), turn_back: tr("Im Drehmodus rückwärts"),
  sequence: tr("Aktionsfolge"),
  timer_start_stop: tr("Küchentimer starten oder stoppen"), timer_longer: tr("Küchentimer länger"),
  timer_shorter: tr("Küchentimer kürzer"),
};
});

let keys;
onLanguageChange(() => {
  keys = {
  left: [tr("Linke Taste"), "chevron-left", "‹"], select: [tr("Mittlere Taste"), "circle-outline", "○"],
  right: [tr("Rechte Taste"), "chevron-right", "›"], knob: [tr("Drehknopf"), "knob", "◉"],
};
});
let actionGroups;
onLanguageChange(() => {
  actionGroups = [
  [tr("Uhr und Apps"), ["display", "next", "previous", "app", "fix_app", "resume", "brighter", "dimmer", "louder", "quieter", "mute", "sequence"]],
  [tr("Benachrichtigungen"), ["stop_alert", "ack_alert"]],
  ["Home Assistant", ["toggle_entity", "run_script", "scene", "dim_light", "brighten_light"]],
  [tr("Drehmodus"), ["cycle_knob", "turn_forward", "turn_back"]],
  [tr("Küchentimer"), ["timer_start_stop", "timer_longer", "timer_shorter"]],
];
});
let gestureLabels;
onLanguageChange(() => {
  gestureLabels = {
  left: tr("Kurz drücken"), select: tr("Kurz drücken"), right: tr("Kurz drücken"), knob: tr("Kurz drücken"),
  left_hold: tr("Lang drücken"), select_hold: tr("Lang drücken"), right_hold: tr("Lang drücken"), knob_hold: tr("Lang drücken"),
  counterclockwise: tr("Nach links drehen"), clockwise: tr("Nach rechts drehen"),
};
});
const gesturesFor = (key) => key === "knob" ? ["counterclockwise", "clockwise", "knob", "knob_hold"] : [key, key + "_hold"];
let rotaryLabels;
onLanguageChange(() => {
  rotaryLabels = { apps: "Apps", brightness: tr("Helligkeit"), volume: tr("Lautstärke") };
});
const profiles = {
  brightness: { clockwise: "brighter", counterclockwise: "dimmer", knob: "next", knob_hold: "mute" },
  apps: { clockwise: "next", counterclockwise: "previous", knob: "display", knob_hold: "mute" },
  modes: { clockwise: "turn_forward", counterclockwise: "turn_back", knob: "cycle_knob", knob_hold: "mute" },
  timer: { clockwise: "timer_longer", counterclockwise: "timer_shorter", knob: "timer_start_stop", knob_hold: "mute" },
};
export const rotaryProfile = key => Object.fromEntries(Object.entries(profiles[key])
  .map(([gesture, action]) => [gesture, { action, target: "" }]));
export const rotaryStatus = mode => rotaryLabels[mode] || "Apps";

export function assignedRotaryMode(bindings, mode) {
  if (bindings?.knob?.action === "cycle_knob") return rotaryStatus(mode);
  const pair = [bindings?.clockwise?.action, bindings?.counterclockwise?.action].join("/");
  return { "next/previous": "Apps", "brighter/dimmer": tr("Helligkeit"), "louder/quieter": tr("Lautstärke") }[pair] ||
    (pair !== "/" ? tr("Individuell belegt") : "");
}

export let controlsPage;
onLanguageChange(() => {
  controlsPage = `<div class="controls-layout">
  <header class="surface device-now controls-now">
    <div class="surface-header"><h2>${tr("Tasten &amp; Drehknopf")}</h2>
      <button data-action="inputs-navigation" hidden></button></div>
    <div class="now-strip" aria-label="${tr("Aktueller Bedienzustand")}">
      <div class="metric">${uiIcon("gesture-tap-button", "◉")}<span>${tr("Bedienung")}</span>
        <strong id="inputs-current-navigation">—</strong><small id="input-navigation-status"></small></div>
      <div class="metric">${uiIcon("knob", "⊙")}<span>${tr("Drehmodus")}</span>
        <strong id="inputs-current-rotary">—</strong><small id="rotary-mode-status" hidden></small></div>
      <div class="metric">${uiIcon("history", "◷")}<span>${tr("Letzte Eingabe")}</span>
        <strong id="inputs-current-last">—</strong><small id="inputs-current-result"></small></div>
    </div>
  </header>
  <section class="surface control-deck"><h3 class="with-icon">${uiIcon("tune-variant", "≡")} ${tr("Belegungen")}</h3>
    <p id="controls-active-profile" class="muted"></p>
    <div class="input-device" id="input-device" role="group" aria-label="${tr("Eingabe auswählen")}"></div>
    <section class="rotary-presets">
      <h4>${tr("Vorlagen für den Drehknopf")}</h4>
      <div class="rotary-preset-grid" role="group" aria-label="${tr("Vorlagen für den Drehknopf")}">
        ${[["apps", "view-carousel-outline", "▣", "Apps", tr("Durch die Rotation blättern")],
          ["brightness", "brightness-6", "☼", tr("Helligkeit"), tr("Display heller oder dunkler stellen")],
          ["modes", "tune-variant", "≡", tr("Kombiniert"), tr("Drücken wechselt zwischen Apps, Helligkeit und Lautstärke")],
          ["timer", "timer-outline", "◷", tr("Küchentimer"), tr("Drehen stellt die Zeit ein. Drücken startet oder stoppt.")]]
          .map(([key, icon, fallback, label, detail]) => `<button data-action="inputs-profile" data-key="${key}" aria-pressed="false">
            ${uiIcon(icon, fallback)}<span><strong>${label}</strong><small>${detail}</small></span></button>`).join("")}
      </div>
    </section>
    <div id="input-profiles"></div>
    <div id="input-bindings"></div>
    <div class="save-bar input-save-bar" id="inputs-save-bar" hidden><p class="muted">${tr("Ungespeicherte Belegung")}</p>
      <div class="section-buttons"><button data-action="inputs-cancel">${tr("Verwerfen")}</button>
        <button class="primary" data-action="inputs-save">${tr("Belegung speichern")}</button></div></div>
  </section>
  <div class="controls-side">
    <section class="surface control-deck"><h3>${tr("Küchentimer")}</h3><div id="kitchen-controls"></div></section>
    <section class="surface control-deck"><h3 class="with-icon">${uiIcon("history", "◷")} ${tr("Letzte Eingaben")}</h3>
      <ul id="input-recent" class="input-recent"></ul></section>
    <details class="surface control-help"><summary>${tr("Home-Assistant-Automationen")}</summary>
      <p class="muted">${tr("Wähle «TC002-Eingabe» als Auslöser und dann die gewünschte Taste oder Drehrichtung.")}</p></details>
  </div></div>`;
});

export function deviceKeys(selected, bindings = {}) {
  return Object.entries(keys).map(([key, [label, icon, fallback]]) => {
    const count = gesturesFor(key).filter((gesture) => bindings[gesture]?.action && bindings[gesture].action !== "none").length;
    const detail = count ? `${count} ${count === 1 ? tr("Belegung") : tr("Belegungen")}` : tr("Unbelegt");
    return `<button type="button" class="input-choice" data-action="inputs-select" data-key="${key}" aria-pressed="${key === selected}">
      ${uiIcon(icon, fallback)}<strong>${label}</strong><small>${detail}</small></button>`;
  }).join("");
}

export function bindingFields(bindings, apps, states, escape, selected) {
  const option = (value, label, selected) =>
    `<option value="${escape(value)}" ${selected ? "selected" : ""}>${escape(label)}</option>`;
  const entityOptions = (domains) => Object.entries(states)
    .filter(([id]) => domains.includes(id.split(".")[0]))
    .sort(([a, left], [b, right]) => (left.attributes?.friendly_name || a).localeCompare(right.attributes?.friendly_name || b, uiLocale()))
    .map(([id, state]) => option(id, state.attributes?.friendly_name || id, false)).join("");
  const allowed = (key, value) => value === "cycle_knob" ? key === "knob" :
    !["turn_back", "turn_forward"].includes(value) || ["clockwise", "counterclockwise"].includes(key);
  const choices = (key, action, step) => option("none", bindingNames.none, action === "none") + actionGroups.map(([label, values]) => {
    const options = values.filter((value) => allowed(key, value) && (!step || value !== "sequence"))
      .map((value) => option(value, bindingNames[value], action === value));
    return options.length ? `<optgroup label="${label}">${options.join("")}</optgroup>` : "";
  }).join("");
  const field = (key, binding = bindings[key], index = null) => {
    const { action, target } = binding || { action: "none", target: "" };
    const step = index !== null;
    const attrs = step ? `data-input-step="${index}"` : "";
    let targetField = "";
    if (action === "app" || action === "fix_app") {
      targetField = `<label>App<select data-input-target="${key}" ${attrs}>
        ${!apps.some(([id]) => id === target) ? option(target, target || tr("App auswählen"), true) : ""}
        ${apps.map(([id, name]) => option(id, name, target === id)).join("")}</select></label>
        <small class="muted">${tr("Die App muss bei der Eingabe in der Rotation sichtbar sein.")}</small>`;
    } else if (["run_script", "toggle_entity", "scene", "dim_light", "brighten_light"].includes(action)) {
      const domain = { run_script:"script", toggle_entity:"switches", scene:"scene", dim_light:"light", brighten_light:"light" }[action];
      targetField = `<label>${{ script:tr("Skript"), switches:tr("Licht, Schalter oder Helfer"), scene:tr("Szene"), light:tr("Dimmbare Leuchte") }[domain]}
        <input data-input-target="${key}" ${attrs} list="input-${domain}"
          value="${escape(target)}" placeholder="${tr("Entität auswählen")}" spellcheck="false" autocomplete="off"></label>`;
    } else if (action === "sequence") {
      const actions = binding.actions || [];
      targetField = actions.map((item, i) => field(key, item, i)).join("") + (actions.length < 5 ?
        `<button data-action="inputs-step-add" data-key="${key}">${tr("Schritt hinzufügen")}</button>` : "");
    }
    return `<article class="input-binding">
      <label><strong>${step ? tr("Schritt {0}", index + 1) : gestureLabels[key]}</strong><span class="sr-only"> ${tr("· Aktion")}</span>
        <select data-input-action="${key}" ${attrs}>${choices(key, action, step)}</select></label>${targetField}
        ${step ? `<button data-action="inputs-step-remove" data-key="${key}" data-index="${index}">${tr("Entfernen")}</button>` : ""}</article>`;
  };
  const gestures = gesturesFor(selected);
  return `<datalist id="input-script">${entityOptions(["script"])}</datalist>
    <datalist id="input-scene">${entityOptions(["scene"])}</datalist>
    <datalist id="input-light">${entityOptions(["light"])}</datalist>
    <datalist id="input-switches">${entityOptions(["light", "switch", "input_boolean"])}</datalist>
    <div class="input-group"><h3>${keys[selected][0]}</h3><div class="input-grid">${gestures.map((key) => field(key)).join("")}</div></div>`;
}

export function profileFields(names, active, escape) {
  return `<div class="form"><h4>${tr("Tastenprofile")}</h4><div class="pair">
    <label>${tr("Profilname")}<input data-profile-name maxlength="40"></label>
    <button data-action="profile-save">${tr("Aktuelle Einstellungen speichern")}</button>
    ${names.length ? `<label>${tr("Gespeichert")}<select data-profile-select>${names.map((name) =>
      `<option ${name === active ? "selected" : ""} value="${escape(name)}">${escape(name)}</option>`).join("")}</select></label>
      <div class="section-buttons"><button data-action="profile-apply">${tr("Anwenden")}</button>
      <button data-action="profile-delete">${tr("Entfernen")}</button></div>` : ""}</div></div>`;
}

export function recentInputs(rows, escape) {
  return rows.map((row) => `<li><span class="activity-icon">${uiIcon(
    ["clockwise", "counterclockwise"].includes(row.gesture) ? "rotate-right" : "gesture-tap-button", "◉")}</span>
    <div><strong>${escape(gestureNames[row.gesture] || row.gesture)}</strong>
    <small>${row.action !== "none" ? escape(bindingNames[row.action] || row.action) : ""}${row.steps > 1 ? tr(" · {0} Schritte", row.steps) : ""}</small>
    ${row.sequence?.length ? `<ol class="input-step-results">${row.sequence.map((item) =>
      `<li>${escape(bindingNames[item.action] || item.action)} · ${escape(inputResult(item.status))}</li>`).join("")}</ol>` : ""}
    ${row.error ? `<p class="input-error">${escape(row.error)}</p>` : ""}</div>
    <div class="input-event-result"><span class="live-pill" data-state="${row.status === "done" || row.status === "received" ? "effective" : row.status === "failed" ? "failed" : ""}">${inputResult(row.status)}</span>
    <small><time datetime="${escape(row.at)}">${escape(new Date(row.at).toLocaleTimeString(uiLocale()))}</time></small></div></li>`).join("") ||
    `<li class="muted">${tr("Drücke eine Taste oder drehe den Knopf, um den Empfang zu prüfen.")}</li>`;
}

export function inputResult(status) {
  return { received: tr("Empfangen"), pending: tr("Wartet"), done: tr("Ausgeführt"),
    merged: tr("Gebündelt"), skipped: tr("Übersprungen"), failed: tr("Fehlgeschlagen") }[status] || "";
}
