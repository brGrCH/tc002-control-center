# TC002 Control Center

Gestalte aus deinen Home-Assistant-Messwerten Pixel-Apps für den Ulanzi TC002 mit AWTRIX NG. In der Home-Assistant-Seitenleiste entwirfst du das Layout, testest es auf der Uhr und nimmst es in die Rotation auf.

[English](../README.md) · [Bedienungsanleitung](guide.de.md) · [Changelog](../CHANGELOG.md)

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="images/templates-de.png">
  <img src="images/templates-de.gif" alt="Drei Anzeigen mit 52 × 16 Pixeln zeigen den CO₂-Verlauf, Raumtemperatur und Luftfeuchte mit eigenen Skalen sowie Solarleistung und Akkuladung.">
</picture>

Drei der 43 mitgelieferten Vorlagen mit Beispielwerten im 52 × 16-Pixelraster des TC002.

## Funktionen im Überblick

- **Livebild und Rotation.** Sieh, welche App gerade läuft. Ziehe Kacheln in die gewünschte Reihenfolge, ändere die Anzeigedauer oder blende Apps nach Wochentag, Uhrzeit und Sensorzustand ein und aus.
- **Pixel-Editor.** Kombiniere Text, Icons, Skalen und Verlaufsdiagramme auf 52 × 16 Pixeln. Nutze Zustände oder Attribute, verrechne zwei Messwerte und steuere Farben und Animationen über Regeln. Eine App kann bis zu acht Seiten im selben Rotationsplatz haben.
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

Sichere zuerst Home Assistant. Exportiere bei einem Update zusätzlich eine Sicherung der Kontrollzentrale.

### Aus dem Marketplace installieren

1. Öffne **Einstellungen → Marketplace**, suche nach **TC002 Control Center** und öffne den Eintrag. Lies und bestätige beim ersten Öffnen den Hinweis zu Community-Inhalten.
2. Wähle **Installieren**, prüfe die angezeigte Release-Version und bestätige. Wähle **Einrichten**, sobald die Schaltfläche erscheint. Falls Home Assistant einen Neustart verlangt, starte es neu und folge den Schritten unten.

Künftige Versionen findest du unter **Einstellungen → Updates**. Starte Home Assistant nach der Aktualisierung neu. [Marketplace-Anleitung von Home Assistant](https://www.home-assistant.io/integrations/marketplace/)

### Per GitHub-Link hinzufügen

Falls die Marketplace-Suche keinen Treffer zeigt, füge das Repository per Link hinzu.

1. Wähle unter **Einstellungen → Marketplace** oben rechts die Option zum Hinzufügen per Link (englisch **Add from link**). Falls du GitHub verbinden sollst, folge den Anweisungen für den Gerätecode.
2. Füge die folgende Repository-Adresse ein und wähle **Hinzufügen**. Home Assistant erkennt den Typ selbst. Falls eine Auswahl erscheint, wähle **Integration**.

   ```text
   https://github.com/brGrCH/tc002-control-center
   ```

3. Öffne den Eintrag und folge den Schritten zur Installation und Einrichtung oben.

### Manuell aus einer ZIP-Datei installieren

Lade **Source code (zip)** vom [GitHub-Release](https://github.com/brGrCH/tc002-control-center/releases/latest) herunter und entpacke es. Kopiere den vollständigen Ordner `custom_components/tc002_control_center` nach `custom_components` in deinem Home-Assistant-Konfigurationsverzeichnis und starte Home Assistant neu. Bei einem manuellen Update ersetzt du denselben Ordner und behältst den bestehenden Konfigurationseintrag.

### Uhr einrichten

1. Öffne **Einstellungen → Geräte & Dienste**. Erscheint der TC002 unter **Entdeckt**, bestätige ihn dort. Du kannst auch **Integration hinzufügen → TC002 Control Center** wählen. Findet der Dialog genau eine TC002 am MQTT-Broker, füllt er die lokale Adresse und den Gerätepräfix aus. Du kannst beide Felder selbst eingeben oder bearbeiten. Die optionalen Zugangsdaten gehören zum HTTP-Login der Uhr.
2. Öffne **TC002 Control Center** in der Seitenleiste. Fehlt das Livebild, zeigt **Gerät → Diagnose** die Verbindungen zum Broker, zu MQTT auf der Uhr und zur HTTP-Schnittstelle einzeln an. Über **Neu konfigurieren** kannst du die Verbindung später anpassen.

## Deine erste App

Unter **Übersicht & Apps → Vorlagen → Fertige Apps** findest du Stundenwetter, den aktuellen Musiktitel und die nächste Abfallabholung. Wähle die passende Home-Assistant-Entität und öffne die App als bearbeitbaren Entwurf. Mit **Seite hinzufügen** bleiben alle Seiten im selben Rotationsplatz.

1. Öffne **Übersicht & Apps → Vorlagen** und wähle **Raumklima mit Skalen**. Ordne je einen Sensor für Temperatur und Luftfeuchte zu. Ihre aktuellen Werte erscheinen in der Vorschau.
2. Öffne die Vorlage als App-Entwurf. Wähle einen Messwert aus, um Schrift oder Einheit zu ändern. Bei jedem Balken kannst du Wertebereich und Farben separat einstellen.
3. Wähle **Auf der Uhr testen** für eine fünfsekündige Vorschau. Speichere den Entwurf zum Weiterbearbeiten oder nimm die App über **Veröffentlichen** in die Rotation auf.

![Dunkler Pixel-Editor mit der Raumklima-Vorlage und ausgewählten Temperatureigenschaften](images/editor-de.png)

## Daten und Hilfe

Entitätswerte, Vorschauen und die Offline-Iconsuche bleiben lokal. Bei der Online-Iconsuche gehen Suchbegriffe und angeforderte Icon-IDs an Iconify. Geteilte Layouts lassen sich ohne Entitäts-IDs exportieren. Namen, Texte und Bildinhalte bleiben enthalten. [Iconify-Such-API](https://iconify.design/docs/api/search.html)

Die Bedienungsanleitung erklärt Zeitpläne, Benachrichtigungstöne, Sicherung, Wiederherstellung und Fehlerdiagnose. Für den Projektcode gilt die MIT-Lizenz. Für mitgelieferte Schriften und Icon-Quellen gelten eigene Hinweise. [Bedienungsanleitung](guide.de.md) · [Entwicklung und Tests](../CONTRIBUTING.md) · [MIT-Lizenz](../LICENSE) · [Drittanbieter-Hinweise](THIRD_PARTY_NOTICES.md)

## Wie das Projekt entstanden ist

Ich bin brGr.ch, Autor und Maintainer von TC002 Control Center. Das Projekt ist durch Vibe Coding mit OpenAI Codex entstanden. Ich habe die Funktionen gestaltet und auf meiner Uhr getestet. Codex hat mir beim Schreiben des Codes, der Tests und der Dokumentation geholfen.
