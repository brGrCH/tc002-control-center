# TC002 Control Center

Gestalte aus deinen Home-Assistant-Messwerten Pixel-Apps für den Ulanzi TC002 mit AWTRIX NG. In der Home-Assistant-Seitenleiste entwirfst du das Layout, testest es auf der Uhr und nimmst es in die Rotation auf.

[English](../README.md) · [Bedienungsanleitung](guide.de.md) · [Changelog](../CHANGELOG.md)

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="images/templates-de.png">
  <img src="images/templates-de.gif" alt="Drei Pixelanzeigen zeigen die Solarleistung über sechs Stunden, Temperatur und Luftfeuchte mit Farbbalken sowie einen animierten Akku beim Laden.">
</picture>

Drei mitgelieferte Vorlagen mit Beispielwerten. Die Solarkurve zeigt die letzten sechs Stunden, die Farbbalken folgen dem Raumklima und das Akku-Icon bewegt sich beim Laden.

## Funktionen im Überblick

- **Livebild und Rotation.** Sieh, welche App gerade läuft. Ziehe Kacheln in die gewünschte Reihenfolge, ändere die Anzeigedauer oder blende Apps nach Wochentag, Uhrzeit und Sensorzustand ein und aus.
- **Pixel-Editor.** Starte mit einer Vorlage oder einem leeren Raster von 52 × 16 Pixeln. Kombiniere Text, Icons, Balken und Verlaufsdiagramme. Jedes Element kann eine eigene Entität haben und über Regeln seine Farbe oder Animation ändern.
- **Icons und Schriften.** Durchsuche die Offline-Bibliothek, suche online oder zeichne eigene animierte Icons. Die Pixelvorschau zeigt native Uhrenschriften und die grösseren Chunky-Varianten.
- **Benachrichtigungen und Indikatoren.** Gestalte Meldungen im selben Editor, wähle ihren Ton und lege getrennte Zeiten für Anzeige und Ton fest. Für jedes der drei Statuslichter kannst du Farben und Regeln definieren.
- **Display und Bedienung.** Stelle die Helligkeit fest ein oder nutze einen Lichtsensor. Lass das Display bei Bewegung angehen und nach einer Wartezeit ausgehen. Belege Tasten und Drehknopf mit Uhrfunktionen oder Home-Assistant-Aktionen.
- **Automationen und Sicherungen.** Lass eine Automation eine App anzeigen oder fixieren, eine Meldung senden oder eine Benachrichtigung quittieren. Teile einzelne Layouts oder sichere die gesamte Konfiguration der Kontrollzentrale.

![Dunkle Übersicht mit Livebild und drei Apps in der Rotation](images/overview-de.png)

## Vor der Installation

Du brauchst einen TC002 mit **AWTRIX NG ab 1.2.3**, **Home Assistant Core ab 2026.11.2** und ein Home-Assistant-Administratorkonto. Home Assistant muss die Uhr auch über lokales HTTP erreichen können.

**Verbinde zuerst Home Assistant und die Uhr mit demselben MQTT-Broker.** Sind beide bereits verbunden, kannst du deine Einstellungen behalten und direkt mit der Installation beginnen.

1. Öffne in Home Assistant **Einstellungen → Geräte & Dienste → MQTT** und prüfe die Brokerverbindung. Wenn du neu beginnst, richte einen Broker wie Mosquitto ein und füge die MQTT-Integration hinzu. [MQTT in Home Assistant einrichten](https://www.home-assistant.io/integrations/mqtt/)
2. Öffne die IP-Adresse der Uhr im Browser. Aktiviere unter **System → MQTT** die MQTT-Verbindung und trage Adresse und Port desselben Brokers ein, bei Bedarf auch dessen Zugangsdaten. Speichere geänderte Brokerdaten und starte die Uhr neu. [MQTT auf der Uhr einrichten](https://blueforcer.github.io/awtrix-ng/tc002/guides/mqtt/)
3. Prüfe auf der MQTT-Seite der Uhr den Status **Connection**. Die Kontrollzentrale erkennt den TC002 an seiner Meldung unter `<präfix>/state/device`. Für die manuelle Einrichtung brauchst du den Gerätepräfix der Uhr. Die separate AWTRIX-Option **HA discovery** veröffentlicht die HA-Entitäten der Firmware und ist für die Kontrollzentrale optional.

## Installation und Updates

1. Sichere Home Assistant. Exportiere bei einem Update zusätzlich eine Sicherung der Kontrollzentrale.
2. Lade **Source code (zip)** vom [GitHub-Release](https://github.com/brGrCH/tc002-control-center/releases/latest) herunter und entpacke es. Kopiere den vollständigen Ordner `custom_components/tc002_control_center` nach `custom_components` in deinem Home-Assistant-Konfigurationsverzeichnis.
3. Starte Home Assistant neu. Bestätige unter **Einstellungen → Geräte & Dienste** den erkannten TC002 oder wähle **Integration hinzufügen → TC002 Control Center**. Gib bei der manuellen Einrichtung die lokale Adresse der Uhr und ihren Gerätepräfix an. Die optionalen Zugangsdaten hier gehören zum HTTP-Login der Uhr.
4. Öffne **TC002 Control Center** in der Seitenleiste. Fehlt das Livebild, zeigt **Gerät → Diagnose** die Verbindungen zum Broker, zu MQTT auf der Uhr und zur HTTP-Schnittstelle einzeln an.

Bei einem Update ersetzt du die Integrationsdateien im selben Ordner und behältst den bestehenden Konfigurationseintrag. Über **Neu konfigurieren** kannst du die Verbindung später anpassen.

## Deine erste App

1. Öffne **Übersicht & Apps → Vorlagen**. Wähle **CO₂ mit Luftskala** und ordne deinen CO₂-Sensor zu. In der Vorschau siehst du seinen aktuellen Wert.
2. Öffne die Vorlage als App-Entwurf. Wähle die Zahl aus, um Einheit oder Schrift zu ändern, oder den Balken, um Wertebereich und Farben anzupassen.
3. Wähle **Entwurf speichern** und dann **Auf der Uhr testen** für eine fünfsekündige Vorschau. Mit **Veröffentlichen** nimmst du die App in die Rotation auf.

![Dunkler Pixel-Editor mit ausgewähltem CO₂-Wert und den Einstellungen für Entität, Einheit und Schrift](images/editor-de.png)

## Daten und Hilfe

Entitätswerte, Vorschauen und die Offline-Iconsuche bleiben lokal. Bei der Online-Iconsuche gehen Suchbegriffe und angeforderte Icon-IDs an Iconify. Geteilte Layouts lassen sich ohne Entitäts-IDs exportieren. Namen, Texte und Bildinhalte bleiben enthalten. [Iconify-Such-API](https://iconify.design/docs/api/search.html)

Die Bedienungsanleitung erklärt Zeitpläne, Benachrichtigungstöne, Sicherung, Wiederherstellung und Fehlerdiagnose. Für den Projektcode gilt die MIT-Lizenz. Für mitgelieferte Schriften und Icon-Quellen gelten eigene Hinweise. [Bedienungsanleitung](guide.de.md) · [Entwicklung und Tests](../CONTRIBUTING.md) · [MIT-Lizenz](../LICENSE) · [Drittanbieter-Hinweise](THIRD_PARTY_NOTICES.md)

## Wie das Projekt entstanden ist

Ich bin brGr.ch, Autor und Maintainer von TC002 Control Center. Das Projekt ist durch Vibe Coding mit OpenAI Codex entstanden. Ich habe die Funktionen gestaltet und auf meiner Uhr getestet. Codex hat mir beim Schreiben des Codes, der Tests und der Dokumentation geholfen.
