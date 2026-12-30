# Bedienungsanleitung

[Zur Übersicht](README.de.md) · [English](guide.md)

## Kacheln und Rotation

Ziehe die Kacheln oder nutze ihre Pfeile zum Sortieren. Ausblenden und Sortieren wirken sofort und lassen sich 15 Sekunden lang rückgängig machen. Manuell ausgeblendete Apps findest du unter der Rotation. Bei zeitplangesteuerten Apps bleibt der Platz mit dem Grund fürs Ausblenden sichtbar. Eine veröffentlichte App löschst du über das Kachelmenü, einen Entwurf über den Papierkorb.

Für jedes veröffentlichte Layout kannst du die Dauer in Sekunden einstellen. Bei `0` gilt die Standarddauer der Uhr. **Anzeigen** wechselt zur App und setzt die Rotation fort. Fixieren pausiert die Rotation, bis du sie wieder freigibst. Die verfügbaren Übergänge liefert die Uhr. Über **Schnellzugriff** (`Ctrl+K`) findest du Apps, Vorlagen und Bereiche.

## Layout, Ebenen und Regeln

Ziehe ein Element zum Verschieben oder seine Kanten und Ecken zum Skalieren. Die oberste Ebene in der Liste liegt im Vordergrund. Mit `Ctrl+D` duplizierst du das ausgewählte Element, mit den Pfeiltasten verschiebst du es pixelweise und mit `Entf` löschst du es. `Ctrl+Z` und `Ctrl+Y` machen bis zu 30 Änderungen am geöffneten Layout rückgängig oder stellen sie wieder her. Speichere den Entwurf vor dem Schliessen. Nach einem Seitenwechsel lässt sich ein neuer ungespeicherter Entwurf aus der Übersicht fortsetzen.

Wähle einen Sensor nach Name oder ID. Bei Zahlen kannst du die Dezimalstellen automatisch oder von 0 bis 6 festlegen, die Einheit der Entität übernehmen oder eine eigene mit optionalem Leerzeichen angeben. Ein Verlauf interpoliert zwischen zwei oder drei Schwellwerten. Bis zu zwölf geordnete Regeln können Text, Motiv, Sichtbarkeit, Farbe oder Animation ändern. Für jede Eigenschaft gilt die erste passende Regel. App- und Elementhintergründe können blinken, die Farbe wechseln oder einen Verlauf bewegen.

Diagramme nutzen den Recorder-Verlauf über 1, 6 oder 24 Stunden. Eine Linie zeigt die zeitliche Entwicklung. Jede Säule zeigt den höchsten Messwert ihres Intervalls. Lücken im Verlauf bleiben sichtbar. Die TC002-Palette bietet Hintergründe und Akzente für niedrige Helligkeit. Im Uhrtest beurteilst du die Farben bei deiner tatsächlichen Displayhelligkeit.

## Icons, Schriften und Vorlagen

Wähle unter **Vorlagen** ein Layout, ordne die Entitäten zu und prüfe die Vorschau jeder Seite. Stundenwetter braucht eine Wetterentität mit Stundenprognose. Der aktuelle Titel braucht einen Mediaplayer und die nächste Abfallabholung einen Kalender. Füge im Editor bis zu acht Seiten hinzu, um mehrere Anzeigen im selben Rotationsplatz zu nutzen.

Nutze die Offline-Bibliothek, suche über Iconify oder importiere PNG-, JPEG-, WebP- oder GIF-Dateien. Richte ein Icon horizontal und vertikal in seinem Rahmen aus. Bei festen Grössen von 6, 8 und 12 px bleibt das Motiv beim Vergrössern des Rahmens scharf. Der Icon-Designer bietet ein Raster mit 6, 8, 12 oder 16 Pixeln und Animationen mit bis zu 16 Bildern. Kann der Browser ein animiertes GIF nicht dekodieren, ist der Import als Standbild möglich.

Die Vorschau nutzt die Originalglyphen der zwölf nativen AWTRIX-Schriften. Die grösseren Chunky-Varianten werden mit 10, 12, 14 oder 16 px als Pixelgrafik gerendert. Für Lauftext eignet sich eine native Schrift. Importiere eine App oder Vorlage als JSON, ordne die Entitäten zu und prüfe den Entwurf vor der Veröffentlichung. Beim Import von nativem AWTRIX-JSON nennt der Dialog Felder, die du im Editor ergänzen musst.

## Zeitpläne und Display

Lege Wochentage und Zeitfenster auf der App-Kachel fest. Eine Sichtbarkeitsregel kann alle oder mindestens eine von bis zu sechs Entitätsbedingungen verlangen. Der manuelle Schalter und das Wochenzeitfenster gelten zusätzlich. Displayzeitfenster dürfen über Mitternacht laufen. Der gewählte Wochentag ist der Starttag. Eine Regel ohne Endzeit schaltet einmal. Manuelle Eingriffe gelten bis zum nächsten geplanten oder sensorgesteuerten Wechsel.

Für eine App, die nur am Tag eines Termins in der Rotation stehen soll, öffne **Regeln & Zeiten** und wähle **Nur einblenden, wenn …**. Wähle die Entität mit dem Termin und den Vergleich **Datum ist heute**. Die Entität muss ein Datum oder einen ISO-Zeitstempel liefern. Für den Vergleich gilt die Zeitzone von Home Assistant. Ist die App manuell ausgeblendet, aktiviere sie auf der App-Kachel mit **Manuell einblenden**.

Stelle die Helligkeit fest ein oder ordne den Luxwerten eines Sensors eine Displayhelligkeit zu. Das Display kann einem Schalter folgen oder bei Bewegung mit einstellbarer Ausschaltverzögerung aufwachen. Eine geplante Abschaltung hat Vorrang vor Bewegung. Zeitpläne nutzen die Zeitzone von Home Assistant. Im Frühjahr rutscht eine fehlende Uhrzeit auf die erste gültige Minute, ein ganz übersprungenes Fenster entfällt. Im Herbst gilt für einen doppelten Start die erste Uhrzeit, für ein doppeltes Ende die zweite.

## Benachrichtigungen, Ton und Indikatoren

Lege den Auslöser fest, gestalte das Layout und wähle, ob die Meldung das Display wecken darf. Mehrere aktive Meldungen wechseln sich ab. Als Ende wählst du das Ende der Bedingung, eine Anzeigedauer oder die Quittierung. Eine quittierte Bedingung kann beim nächsten Eintreten erneut auslösen. Anzeige und Ton haben je einen eigenen Wochenplan. Wähle stumm, einen Signalton, eine gespeicherte Melodie oder Sprache, wenn die Uhr eine installierte Stimme unterstützt. [AWTRIX-Audio-API](https://github.com/Blueforcer/awtrix-ng/blob/main/docs/reference/http.md#post-apiv1audioplay)

Jedes der drei Statuslichter lässt sich manuell oder mit bis zu sechs geordneten Entitätsregeln steuern. Der erste Treffer bestimmt Zustand, Farbe und Effekt (dauerhaft, blinkend oder pulsierend). Ohne Treffer geht das Licht aus. Ein Farbverlauf kann die Farbe aus einem Messwert ableiten.

## Tasten, Drehknopf und Automationen

Belege kurze und lange Tastendrücke sowie beide Drehrichtungen mit Uhrfunktionen, Szenen, Skripten oder Lampen. Ein Drehknopfprofil kann eine feste Aufgabe übernehmen oder zwischen Apps, Helligkeit und Lautstärke wechseln. Gesten stehen auch als Geräteauslöser im Home-Assistant-Automationseditor bereit.

Mit `show_app` zeigst du eine App kurz an oder fixierst sie. `resume_rotation` gibt sie frei, `send_message` sendet Text, `acknowledge_notification` quittiert eine Meldung und `set_indicator` steuert ein manuell betriebenes Statuslicht. Die Aktionen gehören zu `tc002_control_center`.

## Sicherung und Wiederherstellung

Wähle unter **Sicherung**, ob du die Geräteeinstellungen mitnehmen willst. Ist die Uhr offline, kannst du gespeicherte Layouts, Regeln, Zeitpläne, Icons und Entitätszuordnungen aus Home Assistant exportieren. Eine vollständige Sicherung enthält zusätzlich unterstützte Uhr-Einstellungen, Rotation sowie Farben und Effekte manueller Indikatoren. Firmware, Zugangsdaten und separat auf der Uhr installierte Skripte oder Medien brauchen eine eigene Sicherung.

Verbinde die Uhr vor der Wiederherstellung. Prüfe in der Vorschau Umfang und Entitätszuordnungen. Bei einer reinen HA-Sicherung bleiben die nativen Einstellungen und die Rotationsreihenfolge bestehen. Übernommene Zeitpläne und Regeln werden wieder wirksam. Nach einer Unterbrechung kannst du unter **Sicherung** fortsetzen oder zum Rückkehrpunkt zurückkehren. Beim Wiederherstellen der Farbe einer ausgeschalteten LED kann diese kurz aufleuchten. Sicherungen aus 0.5.0 werden unterstützt.

## Diagnose und Entfernen

Öffne **Gerät → Diagnose**, um die Brokerverbindung von Home Assistant, den MQTT-Status der Uhr und die lokale HTTP-API einzeln zu prüfen. Im Verlauf siehst du Verbindungsabbrüche, abgelehnte Befehle und automatische Wiederherstellungen. Nach dem Wiederverbinden prüft die Integration veröffentlichte Apps, fällige Zeitpläne und Benachrichtigungen. Du kannst den Abgleich auch manuell starten.

Kann die Einrichtung die Uhr nicht bestätigen, vergleiche den Gerätepräfix auf der Uhr mit dem Eintrag im Formular. Die gespeicherte MQTT-Nachricht unter `<präfix>/state/device` identifiziert die Uhr. Prüfe ihre lokale HTTP-Adresse und die HTTP-Zugangsdaten separat. Ändern sich Adresse oder Login, wähle **Neu konfigurieren**.

Vor dem Entfernen kannst du auf der Tastenseite zur Firmware-Bedienung wechseln. Beim Entfernen gibt die Integration eine von ihr gesetzte und vermerkte Tastensperre frei. Bei älteren Sperren oder einer offline entfernten Uhr schaltest du im Webinterface der Uhr unter **Display → App rotation** die Option **Block buttons** aus. [Tastensteuerung in AWTRIX](https://blueforcer.github.io/awtrix-ng/tc002/guides/pushed-apps/#lock-the-buttons)
