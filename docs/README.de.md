# TC002 Control Center

Eigenständige Home-Assistant-Integration für einen Ulanzi TC002 mit AWTRIX NG.

[English](../README.md) · [Entwicklung und Tests](../CONTRIBUTING.md)

![Übersicht mit CO₂-Livebild und App-Kacheln für Luftqualität, Raumklima und Solarleistung](images/overview-de.png)

Die Screenshots zeigen Beispieldaten. Auf jeder App-Kachel siehst du das Layout und erreichst Anzeigedauer, Sichtbarkeit und Zeitplan.

## Manuelle Installation

1. Das Verzeichnis `custom_components/tc002_control_center` aus dem Archiv in das gleichnamige Verzeichnis der Home-Assistant-Konfiguration kopieren.
2. Home Assistant neu starten. Die vorhandene MQTT-Integration und die Uhr müssen über das lokale Netz erreichbar sein.
3. Unter **Einstellungen → Geräte & Dienste** den erkannten TC002 bestätigen oder **TC002 Control Center** als Integration hinzufügen. Bei manueller Einrichtung IP-Adresse oder Hostname und MQTT-Präfix der Uhr eingeben. Bei aktivem HTTP-Login auch die Zugangsdaten der Uhr angeben.
4. Als Administrator **TC002 Control Center** in der Seitenleiste öffnen.

## Die erste App

Öffne **Übersicht & Apps**. Das Livebild und der App-Name zeigen, was gerade auf der Uhr läuft. Erstelle eine App aus einer Vorlage, wähle in der Entitätssuche einen Messwert und kontrolliere dessen Einheit auf der Pixelvorschau. Mit **Entwurf speichern** bleibt der Stand auch nach dem Schliessen des Panels erhalten.

**Auf Uhr testen** zeigt das Layout fünf Sekunden lang. Mit **Veröffentlichen** nimmst du die App in die Rotation auf. Auf ihrer Kachel blendest du sie sofort aus oder legst Zeitfenster und Entitätsregeln fest. Manuell ausgeblendete Apps findest du unter der aktiven Rotation. Wenn du während der Arbeit an einer neuen App innerhalb des Panels den Bereich wechselst, bringt dich **Entwurf fortsetzen** zu deiner Bearbeitung zurück.

Beim ersten Entwurf bietet ein Desktopbrowser am meisten Platz. Auf einem schmalen Bildschirm kannst du im Editor direkt zwischen Vorschau und Elementeigenschaften springen.

![Pixeleditor mit ausgewähltem CO₂-Wert, seinen Ebenen links und den Einstellungen für Entität und Einheit rechts](images/editor-de.png)

Im Beispiel folgen die Zahl und der Balken demselben CO₂-Sensor. Wähle die Zahl, um Einheit oder Schrift zu ändern. Wähle den Balken, um Wertebereich und Farben anzupassen.

## Was im Paket steckt

- Der Editor stellt Bausteine, Pixelanzeige und Eigenschaften nebeneinander dar. **Vorschau** zeigt die Anzeige ohne Raster und Auswahlrahmen. Exakte Position, Farbverlauf und Rendergrenzen lassen sich gezielt aufklappen.
- Im Messwertdialog findest du Home-Assistant-Entitäten über ihren Anzeigenamen und siehst den aktuellen Wert. Die Entitäts-ID lässt sich bei Bedarf direkt eingeben.
- Die Übersicht bündelt Livebild, aktive App und Gerätesteuerung. Die Pixelvorschauen reichen bis an den Rand der App-Kacheln.
- **Schnellzugriff** öffnet mit **Ctrl+K** Bereiche, Apps und Vorlagen aus dem Panel. Eigene Suchfelder filtern App-Karten und die Vorlagengalerie.
- Unter der Pixelvorschau steht das ausgewählte Element mit der beschrifteten Aktion **Duplizieren** und dem Kürzel **Ctrl+D**. Das Budget direkt darunter zählt Renderbereiche, Icons und Lauftexte inklusive zusätzlicher Hintergrundbereiche.
- Die Displayseite zeigt den aktuellen Zustand und seine Steuerung. Gespeicherte Benachrichtigungen zeigen getrennt, ob Anzeige und Ton gerade bereit sind oder eine Einstellung die Ausgabe begrenzt.
- Die Sichtbarkeitseinstellung jeder App-Kachel bündelt Zeitfenster und Entitätsregeln. Eine App kann eingeblendet werden, wenn alle oder mindestens eine von bis zu sechs Bedingungen erfüllt sind, oder bei erfüllter Regel ausgeblendet werden. Bei einer App mit Entitätsregel bleiben der manuelle Schalter und das Wochenzeitfenster zusätzliche Voraussetzungen. Die Übersicht zeigt den Grund fürs Ausblenden. Die Regeln werden in Sicherungen übernommen und beim Wiederverbinden mit der Uhr neu ausgewertet.
- Text mit Entitätsbindung und Benachrichtigungen können die Entitätseinheit oder eine eigene Einheit verwenden. Das Leerzeichen zwischen Messwert und Einheit lässt sich separat einschalten.
- **Textfarbe nach Messwert** interpoliert zwischen zwei oder drei Farbstützpunkten. Bei einem fehlenden oder nicht numerischen Messwert gilt die Grundfarbe. Eine passende Farbregel hat Vorrang.
- App- und Element-Hintergründe können blinken, zwischen Farben wechseln oder einen Verlauf bewegen. **Regenbogen** hat vier Laufrichtungen. Die Animation ist unabhängig vom Vordergrund und läuft auf der Uhr.
- Balken und Hintergründe mischen die gewählten RGB-Werte ohne Pixelmuster. Bei dunklem Violett korrigiert die Ausgabe den Rotanteil minimal, wenn er bei der aktuellen Displayhelligkeit wegfallen würde. Gespeicherte Farben bleiben als gewählte RGB-Werte im Dokument. Diagramme berücksichtigen die Gamma-Einstellung der Uhr.
- Neben dem freien RGB-Farbwähler öffnet **TC002** die Palette mit acht dunklen Flächenfarben und neun Akzentfarben. Die Auswahl orientiert sich an den LED-Stufen bei rund 8, 13 und 20 % Helligkeit. Schwarz schaltet die Pixel aus. Ein neuer Hintergrundverlauf aus einer schwarzen Fläche beginnt bei Graphit.
- **Trennlinie** fügt eine frei positionierbare Linie mit eigener Farbe hinzu. Breite und Höhe legen Länge und Stärke fest. Im Editor lässt sich die Richtung wechseln.
- Icons können in der Elementbox horizontal links, mittig oder rechts und vertikal oben, mittig oder unten ausgerichtet werden. Beide Einstellungen sind unabhängig voneinander.
- Eigene veröffentlichte Apps lassen sich über das Drei-Punkte-Menü ihrer Kachel löschen. Bei Entwürfen öffnet das rote Papierkorb-Symbol die Bestätigung.
- **Vorlagen** bietet 40 mitgelieferte 52 × 16-Layouts. Unter **Zwei Werte** finden sich unter anderem Klima- und Energievorlagen mit zwei unabhängig gebundenen Balken. Sobald du eine Entität auswählst, erscheint ihr aktueller Wert in der Vorschau.
- Liniendiagramme haben eine einstellbare Linienstärke. Bei Balkendiagrammen lassen sich Balkenbreite und Abstand einstellen. Fortschrittsbalken sowie Linien- und Balkendiagramme können zwei oder drei Farbstützpunkte mit eigenen Schwellwerten verwenden. Zwischen den Schwellwerten werden die Farben interpoliert. Eine passende Farbregel hat Vorrang.

- Im Editor stehen die Elemente direkt unter der Vorschau. Die oberste Ebene liegt beim Rendern vorne. Der Griff verschiebt sie per Drag-and-drop. Neben jeder Ebene stehen die Aktionen zum Duplizieren und Löschen. Beim Duplizieren bleiben Abmessungen, Datenbindung, Verläufe und Regeln erhalten. Bei einem Balken, Diagramm oder Text springt der Fokus ins Entitätsfeld der Kopie.
- Im App- und Benachrichtigungseditor verschieben die Pfeiltasten das ausgewählte Element um einen Pixel. **Entf** löscht genau dieses Element aus dem Entwurf. In Eingabefeldern gelten die üblichen Tastaturfunktionen.
- **Ctrl+Z** und **Ctrl+Y** sowie die Pfeilsymbole über der Vorschau machen Änderungen rückgängig oder stellen sie wieder her. Ein Ziehvorgang zählt als ein Schritt. Der Verlauf speichert die letzten 30 Änderungen am geöffneten Layout in der laufenden Sitzung.

- Das Bedienpanel übernimmt das Home-Assistant-Theme. Häufige Aktionen erscheinen als Symbolbuttons mit eindeutigen Beschriftungen.
- **Display & Zeitpläne** und **Benachrichtigungen & Indikatoren** sind eigene Seiten. Display-Ein/Aus und Helligkeit haben getrennte Ansichten. **Dauer und Übergang** öffnet sich unter **Übersicht & Apps**.
- Vorlagen zeigen eine gerasterte Vorschau mit Beispielwerten. Die Offline-Bibliothek bietet 205 handgerasterte 8×8-Icons mit Kategorien und Suche. **Zuhause** bündelt unter anderem 59 mehrfarbige Motive aus den Kategorien **Räume**, **Möbel**, **Smart Home** und **Haushalt**. Unter **Mehrfarbig** findest du alle farbigen Motive. Die Online-Suche zeigt farbige Treffer bevorzugt an.
- Die Schriftauswahl zeigt visuelle Muster. Vier zusätzliche Chunky-Grössen (10, 12, 14 und 16 px Versalhöhe) erscheinen als statische Pixelgrafik. Für Lauftext eignen sich die nativen Firmware-Schriften.

- **Übersicht & Apps** zeigt oben über die ganze Breite das Livebild mit aktiver App, Akkustand, Firmware sowie den Reglern für Display, Helligkeit und Lautstärke. Darunter zeigen App-Kacheln die Vorschau, direkte Aktionen und Zeitfenster je App. Manuell ausgeblendete Apps stehen unterhalb der Rotation. Bei eingebauten und externen Apps speichert der Browser ein eindeutig beobachtetes Livebild für die jeweilige Uhr.
- Freier 52 × 16-Editor für Text und Balken mit breiter Vorschau und Zoom bis 200 %. Elemente lassen sich ziehen, an den Kanten und Ecken skalieren oder numerisch positionieren. Jede Region kann eine eigene Entität verwenden.
- Entwürfe speichern, fünf Sekunden auf der Uhr testen, bewusst veröffentlichen und löschen. Text verwendet den aktuellen Zustand mit optionaler Einheit. Zahlen sind automatisch oder mit 0 bis 6 Dezimalstellen darstellbar. Balken nutzen einen einstellbaren Wertebereich. Änderungen an Entwürfen und laufende Werteaktualisierungen veröffentlichter Apps sind getrennt.
- Native AWTRIX-Layouts mit eigener Anzeigedauer in Sekunden. Eine Dauer von `0` übernimmt die globale Anzeigedauer der Uhr. Veröffentlichte Apps werden bei Bedarf aus dem letzten veröffentlichten Stand wiederhergestellt.
- App-Kacheln lassen sich per Ziehen oder über Pfeiltasten sortieren. Sortieren und Ein- und Ausblenden werden sofort übernommen und bieten 15 Sekunden lang **Rückgängig**. App-Layouts bleiben bis **Veröffentlichen** als Entwürfe gespeichert.
- **Jetzt anzeigen** schaltet zur gewählten App und aktiviert die Rotation. **Fixieren** pausiert die automatische Rotation auf der Uhr. **Rotation fortsetzen** aktiviert sie wieder. Die Übergangsliste stammt vom Gerät. Standard-Anzeigedauer und Übergangsdauer werden in Sekunden eingegeben.
- Unter **Display & Zeitpläne** lässt sich eine Home-Assistant-Entität in Lux für die automatische Helligkeit auswählen. Voreingestellt ist eine lineare Zuordnung von 8 bis 100 % bei 0 bis 300 lx.
- Wochenzeitpläne steuern Display, Helligkeit oder die Sichtbarkeit einzelner Apps. Bei App-Zeitfenstern gilt der ausgewählte Wochentag für den Beginn, auch über Mitternacht. Änderungen an Display und Helligkeit von Hand gelten bis zum nächsten geplanten Wechsel. Beim Wiederverbinden werden inzwischen fällige Änderungen verarbeitet.
- In der Rotation kann die Dauer veröffentlichter Apps aus der Kontrollzentrale direkt geändert werden. Eingebaute Apps verwenden die Standarddauer. Vorübergehend durch einen Zeitplan ausgeblendete Apps bleiben grau markiert und sortierbar.
- Bei einer Display-Regel gibt die optionale Endzeit an, wann der Display-Zustand wieder wechselt. Zeitfenster können über Mitternacht laufen. Eine Regel ohne Ende bleibt ein einzelner Schaltpunkt.
- Unter **Benachrichtigungen → Anzeige → Layout bearbeiten** steht derselbe 52 × 16-Editor wie für Apps zur Verfügung. Dazu gehören mehrere Ebenen und Datenbindungen, Regeln, Verläufe, Vorlagen und der Uhrtest. Der Auslöser, die Anzeigezeiten und der Ton werden in der Benachrichtigung eingestellt. Mehrere aktive Anzeigen wechseln sich ab. Als Ende stehen Bedingung, Dauer und manuelle Quittierung zur Wahl. Quittierte Benachrichtigungen lösen nach dem nächsten Eintreten der Bedingung wieder aus.
- Anzeige und Ton haben eigene Wochenzeitfenster. Für den Ton stehen Stumm, drei von der Uhr erzeugte Signaltöne und bereits gespeicherte Melodien und MP3s zur Auswahl. Der Ton startet einmal pro Auslösung, sobald sein Zeitfenster es erlaubt. Anzeige und Ton lassen sich separat testen.
- Die Display-Automatik folgt einem Ein/Aus-Zustand (z. B. Schalterhelfer) oder schaltet bei Bewegung ein und nach einer einstellbaren Ruhezeit wieder aus. Bei geplanter Display-Abschaltung hat der Wochenzeitplan Vorrang. Manuelle Eingriffe gelten bis zum nächsten Wechsel des Zeitplans oder der Entität.
- In **Benachrichtigungen → Anzeige** legt eine eigene Auswahl fest, ob eine Benachrichtigung nur bei eingeschaltetem Display angezeigt wird oder ein ausgeschaltetes Display vorübergehend aufwecken darf. Der Ton hat einen eigenen Zeitplan.
- Im Home-Assistant-Automationseditor stehen die Aktionen **App anzeigen**, **Rotation fortsetzen**, **Benachrichtigung quittieren** und **Meldung an die Uhr senden** zur Verfügung. Die App kann vorübergehend angezeigt oder bis zur Freigabe fixiert werden. App und Benachrichtigung lassen sich über ihren eindeutigen Namen oder die Automations-ID aus dem Panel ansprechen.
- Unter **Benachrichtigungen & Indikatoren → Indikatoren** steuerst du die drei nativen Statuslichter am rechten Rand. Pro Licht kannst du Farbe und Effekt manuell einstellen oder bis zu sechs Entitätsregeln in eigener Reihenfolge anlegen. Die erste passende Regel schaltet das Licht ein oder aus. Ohne Treffer geht es aus. Ein Messwert bestimmt bei einem Verlauf die aktuelle Farbe zwischen zwei oder drei Stützpunkten. Das Licht kann dabei dauerhaft leuchten, blinken oder pulsieren. Indikatorregeln sind Teil der Gesamtsicherung. Im manuellen Modus ist auch die Home-Assistant-Aktion **Indikator einstellen** verfügbar.
- Unter **Tasten & Drehknopf** haben vier Tasten jeweils einen kurzen und langen Druck sowie der Drehknopf zwei Drehrichtungen. Der Druck wird beim Loslassen eingeordnet. Zusätzlich zu Uhr- und App-Funktionen lassen sich Szenen, Skripte, dimmbare Lampen und Benachrichtigungsaktionen belegen. Die Drehknopf-Vorlagen verwenden eine feste Aufgabe oder wechseln zwischen Apps, Helligkeit und Lautstärke. Das feste Helligkeitsprofil wirkt ab dem ersten Rastschritt. Mehrere schnell empfangene Drehschritte werden gebündelt.
- Der Automationseditor bietet alle Gesten über **TC002-Eingabe** an. Bereits vorhandene Belegungen bleiben erhalten. Der Wechsel von Firmware-Bedienung zu eigener Steuerung wird ausdrücklich auf der Uhr aktiviert. Die mittlere Taste schliesst auch in diesem Modus die sichtbare Firmware-Benachrichtigung.
- Jedes Layout-Element unterstützt bis zu zwölf geordnete Regeln mit eigener oder vom Element übernommener Entität und mehreren Änderungen. Bei mehreren Treffern gewinnt je Eigenschaft die erste Regel. Der Editor erklärt wirksame und übersteuerte Änderungen. Eine kopierte Regelvorgabe lässt sich im selben Browser über mehrere Apps hinweg einfügen. Icons verwenden Originalfarben oder eine individuelle Einfärbung, bei der transparente Pixel erhalten bleiben. Regeln können Farbe und Motiv unabhängig ändern.
- Unter **Diagnose** werden MQTT in Home Assistant, MQTT auf der Uhr und die lokale Uhr-API getrennt geprüft. Der lokale Verlauf speichert bis zu 30 Verbindungsprobleme, Ablehnungen und Wiederherstellungen. Der Abgleich prüft veröffentlichte Apps, aktuell fällige Zeitplanwechsel und Benachrichtigungen. **Jetzt abgleichen** startet dieselbe Prüfung direkt.
- Im App-Editor öffnet **Vorlagen & Import** mitgelieferte Vorlagen, gespeicherte eigene Vorlagen und JSON-Importe. Beim Öffnen lassen sich Entitäten zuordnen und in der Pixelvorschau prüfen. Die App wird als eigener Entwurf gespeichert. **Veröffentlichen** ist der separate Schritt zur Übertragung auf die Uhr.
- **AWTRIX-JSON einfügen** übernimmt Text, Fortschrittswerte und unterstützte Pixel-Zeichenbefehle aus einem AWTRIX-Payload. Der Import zeigt Hinweise zu Feldern, die im Editor ergänzt werden müssen. Der feste Text bleibt erhalten, solange keine Home-Assistant-Entität zugeordnet wird.
- Einzelne Entwürfe und Vorlagen lassen sich als JSON mit ursprünglichen Entitäts-IDs oder ohne Entitäts-IDs exportieren. Namen und frei eingegebene Texte bleiben in beiden Dateivarianten erhalten.
- Unter **Sicherung** kann die gesamte Konfiguration der Kontrollzentrale als JSON mit oder ohne Entitäts-IDs gesichert werden. Sie enthält App-Entwürfe und Veröffentlichungen, eigene Vorlagen, Zeitpläne, Benachrichtigungen, Tastenbelegung, Rotation und die verwalteten Anzeige- und Uhr-Einstellungen. Die Wiederherstellung zeigt eine Vorschau und erlaubt die Neuzuordnung von Entitäten. Sie beginnt nach ausdrücklicher Bestätigung und speichert einen lokalen Rückkehrpunkt. Bei einer unterbrochenen Übertragung lässt sich die Wiederherstellung fortsetzen oder der vorherige Stand zurückholen.
- Die Gesamtsicherung ersetzt keine Firmware-Sicherung. Zugangsdaten, separat installierte Uhr-Skripte, Icon- und Tondateien sowie andere HA-Integrationen gehören nicht zur Layout- und Konfigurationsdatei.
- Mit **+ Icon** kannst du ein Motiv aus der durchsuchbaren Offline-Bibliothek wählen, eine eigene PNG-, JPEG-, GIF- oder WebP-Datei importieren oder online suchen. Die Bibliothek bietet auch mehrfarbige Motive und Animationen. Mit 6, 8 oder 12 px bleibt das Icon beim Ändern des Rahmens gleich gross. Ein zu kleiner Rahmen schneidet das Icon am Rand ab. **In Rahmen einpassen** skaliert wie bisher.
- Unter **Icon entwerfen** zeichnest du eigene Icons mit transparenten Pixeln auf einem Raster von 6, 8, 12 oder 16 Pixeln. Für Animationen kannst du bis zu 16 Bilder mit eigener Anzeigedauer erstellen, umsortieren und als Schleife ansehen. Zum Schluss kannst du das Icon lokal in der Bibliothek speichern oder direkt in das Layout einsetzen.
- Online-Motive werden für 6, 8 und 12 px einzeln gerastert. Die gemeinsame Suche verwendet über [Iconify](https://icon-sets.iconify.design/) die Sammlungen Material Design Icons, Material Symbols, Tabler, Phosphor, Fluent Emoji Flat, Fluent Emoji und Noto Emoji. Die Quelle und Lizenz stehen beim ausgewählten Motiv. Entitätswerte und gerenderte Layouts verbleiben in der Kontrollzentrale.
- Der GIF-Import übernimmt bis zu 16 Bilder, sofern der Browser GIF-Dekodierung via WebCodecs unterstützt. Andernfalls bietet die Integration ein Standbild an. Animierte Motive werden auf der Uhr als native GIFs im Loop abgespielt. Die eingebetteten Icon-Daten bleiben in exportierten Apps, Vorlagen und Sicherungen erhalten.
- Im Editor hat jedes Element eine optionale Hintergrundfarbe. Bei Balken bildet die Farbe die Spur. Hintergründe für native Schrift und animierte Icons benötigen je einen zusätzlichen der 16 Layout-Bereiche auf der Uhr.
- Mit **+ Regel hinzufügen** wertet ein Element seine Entität anhand eines Zustands oder Zahlenwerts aus. Ist die Bedingung erfüllt, ändert sich je nach Element Farbe, Anzeigetext, Lauftext, Balkenspur oder Icon. Jedes Element kann per Regel ausgeblendet werden. Bei nicht verfügbaren Werten gilt die normale Darstellung. App-Exporte und Sicherungen enthalten die Regeln.
- **+ Diagramm** zeigt den Recorder-Verlauf einer numerischen Entität als Linie oder Säulen. Verfügbar sind 1, 6 oder 24 Stunden, automatische oder feste Skalierung und eine eigene Farbe. Lücken bleiben sichtbar. Die Vorlage **Messwert mit Verlauf** verbindet eine Zahl und ihr Diagramm. Exporte enthalten die Diagrammeinstellungen und Entitätszuordnungen.
- Unter **Gerät → Uhr-App-Einstellungen** stehen die vorhandenen Einstellwerte zum Beispiel für Zifferblatt, Sekunden, Farben, Datum und Wochentagsleiste. Der Dialog zeigt die von bereits installierten Skripten angebotenen Felder an. Beim Speichern eines Skriptfelds startet dieses Skript neu. Die Gesamtsicherung enthält die Einstellungen eingebauter Apps.
- Der App-Editor zeigt die Einstellungen des ausgewählten Elements direkt neben der Vorschau. Bei **+ Icon** verwenden Offline-Bibliothek und Online-Suche dasselbe Suchfeld. Online-Treffer bieten eine gerasterte Vorschau. Benachrichtigungen zeigen Auslöser, Anzeige und Ton auf einer Seite.
- Unter **Einstellungen → Geräte & Dienste** lässt sich die bestehende TC002-Verbindung neu konfigurieren. Die manuelle Einrichtung prüft die Geräteidentität auch anhand einer MQTT-Meldung. Bei einer ausbleibenden Meldung kann die Prüfung im Formular übersprungen werden.

## Voraussetzungen und Hinweise zur Uhr

- Die Mindestversionen sind Home Assistant Core 2026.11.2 und AWTRIX NG 1.2.3. Einrichtung, Adminzugriff und Rücksicherung von 0.5.1 wurden mit Core 2026.11.2 und einer simulierten Uhr geprüft. Der Hardwarepilot läuft auf Core 2026.11.3. Die Einrichtung prüft Modell, Firmware und Layout-Unterstützung.
- MQTT übernimmt in diesem Stand Erkennung und Gerätezustand. Die Schreibvorgänge für Veröffentlichung, Uhrtest und Löschen gehen über die lokale AWTRIX-HTTP-API, damit jede Änderung eine eindeutige Antwort erhält. Der Installationsdialog braucht deshalb den MQTT-Präfix und die lokale Geräteadresse.
- Vorschau und Uhr unterstützen zwölf native Schriften, inklusive der kräftigeren Matrix-Chunky-Varianten. Die Vorschau nutzt die Original-Glyphen und Textmetriken aus AWTRIX NG 1.2.3. Die Fontdaten stehen unter SIL Open Font License 1.1. Die Lizenzhinweise liegen in `frontend/preview-fonts-license.txt`. `tools/generate-preview-fonts.py` erzeugt die Daten aus dem offiziellen Quellarchiv der Firmware.
- Ein Uhrtest verwendet eine kurze native Benachrichtigung. Bei einer bereits laufenden Meldung hängt die Uhr den Test an ihre Warteschlange.
- Matrix Chunky 8×6 liefert die Grundglyphen des grossen nativen Zifferblatts ohne Sekunden. Die Firmware streckt dessen Ziffern zusätzlich. Die anderen Zifferblätter und das grosse Zifferblatt mit Sekunden verwenden kleine Glyphen.

## Sicherung und Wiederherstellung

Unter **Sicherung** wählst du, ob du die aktuellen Werte der Uhr mitnehmen möchtest. Bei ausgeschalteter oder unerreichbarer Uhr kannst du weiterhin die in Home Assistant gespeicherten Apps, Vorlagen, Icons, Regeln und Einstellungen exportieren. Der Dialog zeigt an, ob die Uhrendaten in der Datei enthalten sind.

Mit erreichbarer Uhr umfasst eine vollständige Sicherung auch Rotation, native Einstellungen und den Zustand manuell gesteuerter Indikatoren samt Farbe und Effekt. Bei automatisch gesteuerten Indikatoren gilt die gesicherte Regel. Beim Wiederherstellen der gespeicherten Farbe einer ausgeschalteten LED kann diese kurz aufleuchten.

Für die Wiederherstellung muss die Uhr erreichbar sein. Die Vorschau zeigt Umfang und Entitätszuordnung. Nach Bestätigung gleicht die Integration veröffentlichte Apps mit der Uhr ab. Bei einer reinen HA-Sicherung überspringt sie die nativen Einstellungen und die Rotationsreihenfolge. Übernommene Zeitpläne und Regeln können die Uhr anschliessend wieder steuern. Bei einer Unterbrechung kannst du fortsetzen oder den Rückkehrpunkt wählen. Sicherungen aus 0.5.0 lassen sich weiterhin einlesen.

**Ohne Entitäts-IDs** entfernt die ursprünglichen Zuordnungen. Namen, Freitexte und Bildinhalte sind vor dem Teilen weiterhin zu prüfen. Die Online-Iconsuche übermittelt den ausdrücklich eingegebenen Suchbegriff und angeforderte Icon-Kennungen an Iconify. Häufige deutsche Begriffe werden dafür lokal übersetzt. Sprachausgabe nutzt die installierte Stimme der Uhr, wenn die Firmware diese Funktion meldet. [AWTRIX NG Audio](https://github.com/Blueforcer/awtrix-ng/blob/main/docs/reference/http.md#post-apiv1audioplay)

## Zeitumstellung und Gerätebedienung

Wochenpläne verwenden die Zeitzone von Home Assistant. Im Frühjahr wird ein Zeitpunkt in der übersprungenen Stunde auf die erste gültige Minute verschoben. Ein Fenster von 02:30 bis 03:15 läuft in Zürich dann von 03:00 bis 03:15. Ein vollständig übersprungenes Fenster entfällt in dieser Woche. Bei der Herbstumstellung gilt für einen doppelt vorkommenden Start die erste Uhrzeit, für das Fensterende die zweite.

Vor dem Entfernen kannst du unter **Tasten & Drehknopf** die Firmware-Bedienung aktivieren. Beim Entfernen gibt die Integration eine von ihr gesetzte und vermerkte Tastensperre automatisch frei. Bei einer früheren, unzugeordneten Sperre oder nach dem Entfernen bei unerreichbarer Uhr kannst du im AWTRIX-Webinterface unter **Display → App rotation** die Option **Block buttons** ausschalten. [Bedienung in AWTRIX NG](https://blueforcer.github.io/awtrix-ng/tc002/guides/pushed-apps/#lock-the-buttons)

## Abnahme auf dem TC002

1. In **Neue App** den Entitätswert des Wohnzimmer-CO₂-Sensors als Textelement auswählen. Einheit und gewünschte Anzeigedauer kontrollieren.
2. **Auf Uhr testen** wählen. Der Entwurf soll fünf Sekunden erscheinen. Danach soll die Uhr zur vorherigen Anzeige bzw. Rotation zurückkehren. Den Test zusätzlich bei ausgeschaltetem Display durchführen.
3. **Veröffentlichen** wählen. Die App soll als eigener Eintrag in der Rotation auftauchen. Eine Änderung des Sensorwerts soll den dort angezeigten Wert aktualisieren.
4. Hintergrund oder Position im Entwurf ändern und speichern. Das veröffentlichte Layout soll erst beim nächsten Klick auf **Veröffentlichen** wechseln.
5. In einem freigegebenen Gerätetest die Uhr neu starten. Sobald sie wieder erreichbar ist, soll die veröffentlichte App mit dem aktuellen Sensorwert wieder erscheinen. Danach den App-Eintrag bei Bedarf über den Editor löschen.

## Projektaufbau

- `config_flow.py` erkennt das Gerät und prüft die Verbindung.
- `client.py` kapselt den lokalen Gerätezugriff.
- `model.py` validiert Entwürfe und erzeugt native AWTRIX-Layouts.
- `rotation.py` prüft Zeiten und übersetzt die Reihenfolge aus dem Editor in die native App-Liste. Bereits vorhandene wiederholte Plätze und Hintergrund- oder reservierte Einträge bleiben erhalten.
- `schedule.py` prüft Wochenpläne und berechnet fällige Wechsel in der lokalen Home-Assistant-Zeit.
- `runtime.py` speichert Entwürfe und Veröffentlichungen, beobachtet Entitäten und stellt veröffentlichte Apps wieder her.
- `frontend/` enthält das Seitenleistenpanel und den Pixel-Editor. Alle Frontend-Dateien werden lokal von Home Assistant geladen.

Die Firmware-Schnittstellen sind in der [AWTRIX-NG-Dokumentation für den TC002](https://blueforcer.github.io/awtrix-ng/tc002/) beschrieben. Hinweise zur manuellen Installation von Integrationen stehen bei den [Home Assistant Contributors](https://contributors.home-assistant.io/glossary/custom-integration/).
