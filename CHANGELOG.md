# Changelog

## 0.6.7

- **App visibility.** Use **Date is today** to include an app in the normal rotation only on the calendar day reported by a Home Assistant entity. The rule accepts a date or an ISO timestamp and reevaluates at midnight in Home Assistant’s time zone. [Issue #1](https://github.com/brGrCH/tc002-control-center/issues/1)

Install the update and restart Home Assistant. Keep your existing configuration entry.

## 0.6.6

- **Kitchen timer.** Turning the dial updates the duration in a compact timer view without switching back to the rotating apps. After you start the timer, the clock and Home Assistant panel show the live countdown in minutes and seconds. The clock returns to its apps after you stop the timer or it finishes.

Install the update and restart Home Assistant. Keep your existing configuration entry.

## 0.6.4

- **Template library.** Start with 43 bundled layouts, including room climate with separate temperature and humidity gauges, indoor air and ventilation, solar surplus and soil moisture. Preview each page and check the selected entities before opening an editable draft. Ready-made apps include hourly weather, now playing and next waste collection.
- **52 × 16 pixel editor.** Use up to eight pages in one rotation slot. Bind entity attributes, combine two readings with compatible units, and show trends, daily minima and maxima or two chart series. Set scrolling behaviour, weather effects and shared colours. Bundled layouts leave at least one free pixel between text and icons, gauges or charts.
- **Icons and readings.** Browse original offline artwork and animations in 8 and 12 pixels, with 6-pixel presets for simple status marks. Power charts preserve short peaks, large readings stay legible and timed calendar countdowns handle midnight.
- **Notifications and timing.** Set urgency, multiple conditions, hold time, cooldown, separate clear thresholds and all-clear text. Adjust an app’s duration by condition and schedule speaker or notification volume. Weekly schedules accept up to 128 rules.
- **Buttons, dial and automations.** Save button profiles, run action sequences and use the dial as a kitchen timer. Home Assistant activity identifies the clock as the source of button and dial actions. Use Control Center switches and status entities in automations, or open the firmware interface from diagnostics.
- **Sharing and documentation.** Export an app with selected visibility, notification and indicator rules. Review entity mappings before importing. The English and German guides start with Marketplace search, with installation from a GitHub link as an alternative.

This updates 0.5.2. Export a Control Center backup before updating, then install the update and restart Home Assistant. Keep the existing configuration entry. The integration supports one Ulanzi TC002 with AWTRIX NG 1.2.3 or later and Home Assistant Core 2026.11.2 or later.

## 0.5.2

- **Marketplace setup.** Choose **Set up** after installing. When the broker announces a single TC002, the dialog fills in its address and MQTT prefix. Manual entry remains available, including when Home Assistant already has a separate discovery confirmation open for the clock.
- **MQTT instructions.** The setup dialog explains how to check the clock's broker connection and which login credentials to use.
- **Updated guides and previews.** The Marketplace description includes the GitHub-link installation guide, updated dark-mode screenshots and an animated preview of three built-in templates. The project documentation is available in English and German.

If you are updating from 0.5.1, install the update and restart Home Assistant. Your clock setup and saved content carry over.

## 0.5.1

TC002 Control Center brings the clock's live display, app rotation and 52 × 16 pixel editor into the Home Assistant sidebar.

- **Schedules.** Weekly schedules handle both daylight-saving time changes, including overlapping windows and windows that cross midnight.
- **Backups.** Export your saved Home Assistant configuration while the clock is offline. Full backups include manual indicator states. The restore preview shows what the file contains and supports older backups.
- **Recovery.** The integration checks app ownership before publishing or deleting. Restore and recovery stop on a conflicting script ID. Rolling back also restores manual indicator settings taken over by imported rules.
- **App editing.** Resume a new, unsaved app after switching panel pages. Built-in apps have recognisable tiles before their first live image arrives.
- **Entity selection.** Find an entity by name or ID and see its current value in the editor and rule forms. On narrow screens, jump between the preview and element properties.
- **Icons and sharing.** Common German icon search terms are translated locally. Export dialogs explain that names and text remain visible when sharing without entity IDs.
- **Device controls.** Removing the integration releases a button lock it acquired and checks that the clock accepted the change.
- **Getting started.** The English and German guides now show the app overview and pixel editor with sample data.

## 0.5.0 — local release candidate

- Added repository metadata, installation documentation and repeatable source, backend and browser checks.
- Separated indicator rendering and payload helpers from display scheduling code.
- Use the integration manifest version for the browser's asset cache path.
- Declared single-device setup in the Home Assistant integration manifest.

## 0.4.5 — installed pilot baseline

- Added a shared **Notifications & indicators** section and ordered rules for each hardware indicator.
- Added indicator colour gradients driven by sensor values, blinking and breathing, with rule backup and restore.
- The preceding pilot updates added animated layout backgrounds, the icon designer, status on the controls page and layouts with two progress bars.
