import { onLanguageChange, tr } from "./i18n.js";
export let backupPage;
onLanguageChange(() => {
  backupPage = `<div class="backup-layout">
  <section class="surface form" id="backup-pending" hidden><h2>${tr("Wiederherstellung unterbrochen")}</h2>
    <p class="muted">${tr("Wähle Fortsetzen oder stelle den Stand vor dem Import wieder her.")}</p><div class="section-buttons">
    <button class="primary" data-action="backup-resume">${tr("Fortsetzen")}</button>
    <button data-action="backup-rollback">${tr("Vorherigen Stand wiederherstellen")}</button></div></section>
  <section class="surface form"><h2>${tr("Gesamtsicherung")}</h2>
    <p class="muted">${tr("Sichert Apps, Vorlagen, eigene Bibliotheks-Icons, Zeitpläne, Benachrichtigungen, Tastenbelegungen, Rotation und die in der Kontrollzentrale verwalteten Uhr-Einstellungen.")}</p>
    <fieldset class="layout-privacy"><legend>${tr("Entitäten in der Sicherung")}</legend>
      <label><input type="radio" name="backup-privacy" value="original" checked> ${tr("Mit Entitäts-IDs für diese Installation")}</label>
      <label><input type="radio" name="backup-privacy" value="portable"> ${tr("Ohne Entitäts-IDs zum Teilen")}</label>
    </fieldset>
    <button class="primary backup-cta" data-action="backup-download">${tr("Sicherung herunterladen")}</button>
    <details class="region-geometry"><summary>${tr("Umfang der Datei")}</summary>
      <p class="muted">${tr("Die Datei enthält keine Zugangsdaten, Firmware, auf der Uhr separat installierte Skripte, Icon- oder Tondateien und keine anderen Home-Assistant-Integrationen.")}</p></details>
  </section>
  <section class="surface form"><h2>${tr("Sicherung wiederherstellen")}</h2>
    <p class="muted">${tr("Wähle deine JSON-Sicherung aus. Vor der Übernahme kannst du ihren Inhalt und die Entitätszuordnung prüfen.")}</p>
    <label class="layout-file">${tr("Sicherungsdatei")}<input type="file" id="backup-file" accept=".json,application/json"></label>
    <div id="backup-previous" hidden><button data-action="backup-rollback">${tr("Vorherigen Stand wiederherstellen")}</button></div>
  </section>
  <section class="surface form backup-preview" id="backup-preview" hidden></section>
</div>`;
});

export function backupPreview(inspection, name, states, choices, escape) {
  const labels = { apps: "Apps", published: tr("Davon veröffentlicht"), templates: tr("Eigene Vorlagen"), icons: tr("Eigene Icons"),
    builtin_configs: tr("Einstellungen eingebauter Apps"),
    plans: tr("Zeitpläne und Sichtbarkeitsregeln"), warnings: tr("Benachrichtigungen"), inputs: tr("Tastenbelegungen") };
  const entities = Object.entries(states).sort(([a], [b]) => a.localeCompare(b))
    .map(([id, state]) => `<option value="${escape(id)}">${escape(state.attributes?.friendly_name || id)}</option>`).join("");
  const entries = inspection.references.map((reference, index) => {
    const label = reference.source || [tr("Platzhalter {0}", index + 1), reference.device_class, reference.unit].filter(Boolean).join(" · ");
    return `<label class="backup-reference"><span>${escape(label)}${reference.required ? " · erforderlich" : ""}</span>
       <input list="backup-entities" data-backup-reference="${escape(reference.key)}" spellcheck="false" autocomplete="off"
        placeholder="${tr("Entität auswählen")}" value="${escape(choices[reference.key])}"></label>`;
  }).join("");
  return `<div class="surface-header"><div><h2>${tr("Vorschau der Wiederherstellung")}</h2><p class="muted">${escape(name)}</p></div></div>
    <dl class="backup-counts">${Object.entries(labels).map(([key, label]) =>
      `<div><dt>${label}</dt><dd>${escape(String(inspection.counts[key] ?? 0))}</dd></div>`).join("")}</dl>
    ${entries ? `<h3>${tr("Entitäten zuordnen")}</h3><div class="backup-entities">${entries}</div><datalist id="backup-entities">${entities}</datalist>` : ""}
    <p class="muted">${tr("Die Übernahme ersetzt die aktuelle Konfiguration und stellt veröffentlichte Apps auf der Uhr wieder her. Fällige Zeitpläne und aktive Benachrichtigungen greifen wieder. Der jetzige Stand wird zuvor lokal gesichert.")}</p>
    <div class="editor-actions"><button data-action="backup-clear">${tr("Verwerfen")}</button>
      <button class="primary" data-action="backup-restore">${tr("Sicherung wiederherstellen")}</button></div>`;
}
