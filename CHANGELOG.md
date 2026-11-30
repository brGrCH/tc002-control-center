# Changelog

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
