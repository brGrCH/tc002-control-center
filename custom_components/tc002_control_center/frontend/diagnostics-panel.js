import { onLanguageChange, tr, uiLocale } from "./i18n.js";
let channelNames;
onLanguageChange(() => {
  channelNames = { broker: tr("MQTT in Home Assistant"), clock_mqtt: tr("MQTT auf der Uhr"), http: tr("Lokale Verbindung zur Uhr") };
});
let statusNames;
onLanguageChange(() => {
  statusNames = {
  connected: tr("Verbunden"), offline: tr("Nicht erreichbar"), unknown: tr("Noch keine Meldung"),
  auth: tr("Zugriff verweigert"), wrong_device: tr("Andere Uhr an dieser Adresse"), protocol: tr("Ungültige Antwort"),
};
});
let operations;
onLanguageChange(() => {
  operations = {
  publish: tr("App veröffentlichen"), delete: tr("App löschen"), test: tr("App testen"), rotation_order: tr("Reihenfolge speichern"),
  rotation_visibility: tr("App-Sichtbarkeit ändern"), rotation_show: tr("App anzeigen"), rotation_fix: tr("App fixieren"),
  rotation_resume: tr("Rotation fortsetzen"), rotation_timing: tr("Standarddauer und Übergang einstellen"),
  rotation_duration: tr("App-Dauer einstellen"), display_edit: tr("Anzeige steuern"), plan: tr("Zeitplan anwenden"),
  indicator_edit: tr("Indikator einstellen"), set_indicator: tr("Indikator einstellen"),
  indicator_rule: tr("Indikatorregel anwenden"),
  app_visibility_rule: tr("App-Sichtbarkeitsregel anwenden"),
  warnings: tr("Benachrichtigung ausführen"), warning_test: tr("Benachrichtigung testen"), warning_sound_test: tr("Ton testen"),
  warning_sounds: tr("Tonliste laden"), inputs_navigation: tr("Standardbedienung einstellen"),
  restore_app: tr("Veröffentlichte App wiederherstellen"), screen: tr("Livebild lesen"), sync: tr("Abgleich mit der Uhr"),
  settings: tr("Uhr-Einstellungen lesen"), show_app: tr("Automation · App anzeigen"), resume_rotation: tr("Automation · Rotation fortsetzen"),
  send_message: tr("Automation · Meldung senden"), "input/display": tr("Taste/Drehknopf · Display umschalten"),
  backup_export: tr("Gesamtsicherung erstellen"), backup_restore: tr("Gesamtsicherung wiederherstellen"),
  backup_resume: tr("Wiederherstellung fortsetzen"), backup_rollback: tr("Vorherigen Stand wiederherstellen"),
  "input/next": tr("Taste/Drehknopf · Nächste App"), "input/previous": tr("Taste/Drehknopf · Vorherige App"),
  "input/app": tr("Taste/Drehknopf · App anzeigen"), "input/brighter": tr("Taste/Drehknopf · Heller"),
  "input/dimmer": tr("Taste/Drehknopf · Dunkler"), "input/louder": tr("Taste/Drehknopf · Lauter"),
  "input/quieter": tr("Taste/Drehknopf · Leiser"),
};
});

export let diagnosticsPage;
onLanguageChange(() => {
  diagnosticsPage = `<div class="diagnostics-layout">
  <section class="surface">
    <div class="surface-header"><div><h2>${tr("Verbindungen")}</h2><p class="muted">${tr("Home Assistant, MQTT und die lokale Uhr-API im Überblick.")}</p></div>
      <button data-action="diagnostics-sync" class="primary">${tr("Jetzt abgleichen")}</button></div>
    <div id="diagnostic-links" class="diagnostic-links"></div>
    <a id="diagnostic-device-url" target="_blank" rel="noopener noreferrer" hidden>${tr("Uhr-Weboberfläche öffnen")}</a>
    <div id="diagnostic-sync"></div>
  </section>
  <section class="surface"><div class="surface-header"><div><h2>${tr("Verlauf")}</h2>
    <p class="muted">${tr("Die letzten 30 Abbrüche, Ablehnungen und Wiederherstellungen.")}</p></div></div>
    <ul id="diagnostics-history" class="diagnostics-history" aria-label="${tr("Diagnoseverlauf")}"></ul>
  </section>
</div>`;
});

function dateLabel(value) {
  return value ? new Date(value).toLocaleString(uiLocale(), { day: "2-digit", month: "2-digit",
    hour: "2-digit", minute: "2-digit", second: "2-digit" }) : "—";
}

export function diagnosticLinks(diagnostic, escape) {
  return Object.entries(channelNames).map(([channel, label]) => {
    const status = diagnostic.connections?.[channel] || "unknown";
    const tone = status === "connected" ? "good" : status === "unknown" ? "" : "error";
    return `<div class="diagnostic-link"><strong>${escape(label)}</strong>
      <span class="badge" data-status="${tone}">${escape(statusNames[status] || status)}</span></div>`;
  }).join("");
}

export function diagnosticSummary(diagnostic, escape) {
  const rejection = diagnostic.last_rejection;
  return `<dl class="diagnostic-summary">
    <div><dt>${tr("Letzte Prüfung der Uhr")}</dt><dd>${escape(dateLabel(diagnostic.last_check))}</dd></div>
    <div><dt>${tr("Letzter erfolgreicher Abgleich")}</dt><dd>${escape(dateLabel(diagnostic.last_sync))}</dd></div></dl>
    ${rejection ? `<p class="diagnostic-rejection"><strong>${tr("Letzte Ablehnung")}</strong>
      <span>${escape(operations[rejection.operation] || rejection.operation)} · ${escape(dateLabel(rejection.at))}</span>
      <span>${escape(rejection.detail)}</span></p>` : ""}`;
}

export function diagnosticHistory(events, escape) {
  return events.map((event) => {
    let heading, details = "", severity = "";
    switch (event.kind) {
      case "connection_issue":
        heading = channelNames[event.channel];
        details = statusNames[event.code] || event.code;
        severity = "error";
        break;
      case "connected":
        heading = channelNames[event.channel];
        details = tr("Verbindung wiederhergestellt");
        severity = "good";
        break;
      case "rejected":
        heading = tr("Befehl abgelehnt");
        details = `${operations[event.operation] || event.operation} · ${event.detail}${event.count > 1 ? ` · ${event.count}×` : ""}`;
        severity = "error";
        break;
      case "reconciled": {
        heading = event.manual ? tr("Manueller Abgleich abgeschlossen") : tr("Automatischer Abgleich abgeschlossen");
        details = event.restored === 1 ? tr("1 App wiederhergestellt") : event.restored ? tr("{0} Apps wiederhergestellt", event.restored) : "";
        const sources = event.channels.map((channel) => channelNames[channel]).filter(Boolean).join(", ");
        if (sources) details = [sources, details].filter(Boolean).join(" · ");
        severity = "good";
        break;
      }
      case "storage_issue":
        heading = event.operation === "warnings" ? tr("Benachrichtigungsstatus konnte nicht gespeichert werden") :
          tr("Zeitpläne und App-Sichtbarkeit konnten nicht gespeichert werden");
        severity = "error";
        break;
      case "backup_restored":
        heading = tr("Gesamtsicherung wiederhergestellt");
        severity = "good";
        break;
      default:
        return "";
    }
    return `<li><div><strong class="badge" data-status="${severity}">${escape(heading)}</strong>
      ${details ? `<p class="muted">${escape(details)}</p>` : ""}</div>
      <small><time datetime="${escape(event.at)}">${escape(dateLabel(event.at))}</time></small></li>`;
  }).join("") || `<li class="muted">${tr("Seit der Einrichtung der Diagnose wurden keine Vorfälle erfasst.")}</li>`;
}
