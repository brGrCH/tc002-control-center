import { onLanguageChange, tr } from "./i18n.js";
export let backupPage;
onLanguageChange(() => {
  backupPage = `<div class="backup-layout">
  <section class="surface form" id="backup-pending" hidden><h2>${tr("Wiederherstellung unterbrochen")}</h2>
    <p class="muted">${tr("Wähle Fortsetzen oder stelle den Stand vor dem Import wieder her.")}</p><div class="section-buttons">
    <button class="primary" data-action="backup-resume">${tr("Fortsetzen")}</button>
    <button data-action="backup-rollback">${tr("Vorherigen Stand wiederherstellen")}</button></div></section>
  <section class="surface form"><h2>${tr("Sicherung erstellen")}</h2>
    <p class="muted">${tr("Die Sicherung enthält Apps, Vorlagen, eigene Icons, Zeitpläne, Sichtbarkeits- und Indikatorregeln, Benachrichtigungen und Tastenbelegungen.")}</p>
    <label class="check"><input type="checkbox" id="backup-include-native" checked> ${tr("Aktuelle Einstellungen der Uhr mitsichern")}</label>
    <p class="muted">${tr("Wenn die aktuellen Uhr-Einstellungen gerade nicht lesbar sind, erhältst du die vollständige Home-Assistant-Konfiguration.")}</p>
    <fieldset class="layout-privacy"><legend>${tr("Entitäten in der Sicherung")}</legend>
      <label><input type="radio" name="backup-privacy" value="original" checked> ${tr("Mit Entitäts-IDs für diese Installation")}</label>
      <label><input type="radio" name="backup-privacy" value="portable"> ${tr("Ohne Entitäts-IDs")}</label>
      <p class="muted">${tr("Namen und Texte bleiben erhalten.")}</p>
    </fieldset>
    <button class="primary backup-cta" data-action="backup-download">${tr("Sicherung herunterladen")}</button>
    <details class="region-geometry"><summary>${tr("Umfang der Datei")}</summary>
      <p class="muted">${tr("Von der Uhr kommen Rotation, Display-Einstellungen, Lautstärken, Einstellungen eingebauter Apps und manuelle Indikatorzustände hinzu.")}</p>
      <p class="muted">${tr("Die Datei enthält keine Zugangsdaten, Firmware, auf der Uhr separat installierte Skripte, Icon- oder Tondateien und keine anderen Home-Assistant-Integrationen.")}</p></details>
  </section>
  <section class="surface form"><h2>${tr("Sicherung wiederherstellen")}</h2>
    <p class="muted">${tr("Wähle eine Sicherung oder ein App-Paket aus. Vor der Übernahme kannst du den Inhalt und die Entitätszuordnung prüfen.")}</p>
    <label class="layout-file">${tr("Sicherungsdatei")}<input type="file" id="backup-file" accept=".json,application/json"></label>
    <div id="backup-previous" hidden><button data-action="backup-rollback">${tr("Vorherigen Stand wiederherstellen")}</button></div>
  </section>
  <section class="surface form backup-preview" id="backup-preview" hidden></section>
</div>`;
});

export function backupPreview(inspection, name, states, choices, escape) {
  const labels = { apps: "Apps", published: tr("Davon veröffentlicht"), templates: tr("Eigene Vorlagen"), icons: tr("Eigene Icons"),
    plans: tr("Zeitpläne und Regeln"), warnings: tr("Benachrichtigungen"), inputs: tr("Tastenbelegungen") };
  const packageFile = inspection.scope === "package";
  const withClock = inspection.scope === "complete";
  if (withClock) {
    labels.builtin_configs = tr("Einstellungen eingebauter Apps");
    labels.manual_indicators = tr("Manuelle Indikatoren");
  }
  const counts = { ...inspection.counts, manual_indicators: inspection.manual_indicators };
  const entities = Object.entries(states).sort(([a], [b]) => a.localeCompare(b))
    .map(([id, state]) => `<option value="${escape(id)}">${escape(state.attributes?.friendly_name || id)}</option>`).join("");
  const entries = inspection.references.map((reference, index) => {
    const label = reference.source || [tr("Platzhalter {0}", index + 1), reference.device_class, reference.unit].filter(Boolean).join(" · ");
    return `<label class="backup-reference"><span>${escape(label)}${reference.required ? ` · ${tr("erforderlich")}` : ""}</span>
       <input list="backup-entities" data-backup-reference="${escape(reference.key)}" spellcheck="false" autocomplete="off"
        placeholder="${tr("Entität auswählen")}" value="${escape(choices[reference.key])}"></label>`;
  }).join("");
  return `<div class="surface-header"><div><h2>${tr(packageFile ? "Vorschau des App-Pakets" : "Vorschau der Wiederherstellung")}</h2><p class="muted">${escape(inspection.app || name)}</p></div></div>
    <p class="muted">${packageFile ? tr("App und ausgewählte Regeln") : withClock ? tr("Home-Assistant-Konfiguration und Uhr-Einstellungen") : tr("Nur Home-Assistant-Konfiguration")}</p>
    <dl class="backup-counts">${Object.entries(labels).map(([key, label]) =>
      `<div><dt>${label}</dt><dd>${escape(String(counts[key] ?? 0))}</dd></div>`).join("")}</dl>
    ${entries ? `<h3>${tr("Entitäten zuordnen")}</h3><div class="backup-entities">${entries}</div><datalist id="backup-entities">${entities}</datalist>` : ""}
    ${packageFile ? `<p class="muted">${tr("Die App wird als Entwurf hinzugefügt. Neue Meldungen und Indikatorregeln lassen sich nach dem Import aktivieren.")}</p>` : `
    <p class="muted">${tr("Die Übernahme ersetzt die aktuelle Konfiguration und stellt veröffentlichte Apps auf der Uhr wieder her. Fällige Zeitpläne und aktive Benachrichtigungen greifen wieder. Der jetzige Stand wird zuvor lokal gesichert.")}</p>
    <p class="muted">${tr("Für die Übernahme muss die Uhr erreichbar sein.")}</p>`}
    ${inspection.manual_indicators ? `<p class="muted">${tr("Beim Wiederherstellen einer gespeicherten Farbe kann ein ausgeschalteter Indikator kurz aufleuchten.")}</p>` : ""}
    <div class="editor-actions"><button data-action="backup-clear">${tr("Verwerfen")}</button>
      <button class="primary" data-action="backup-restore">${tr(packageFile ? "App-Paket importieren" : "Sicherung wiederherstellen")}</button></div>`;
}
