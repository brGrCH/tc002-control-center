# Changelog

## 0.5.1

- Correct weekly schedules at spring and autumn clock changes, including overlapping and overnight windows.
- Export saved Home Assistant data while the clock is unavailable. Complete backups now capture manual indicator states. The restore preview distinguishes the two scopes and accepts older files.
- Before publishing or deleting an app, check its origin on the clock. Restore and recovery stop if an existing script uses the same ID. A rollback restores manually configured indicators that the imported rules took over.
- Resume an unsaved new app from the overview. Native app tiles show recognisable icons before the first live image arrives.
- Find entities by name or ID and see the current reading in the editor and rule forms. Jump between preview and properties on narrow screens.
- Translate common German online icon searches locally and explain which information is retained in shared files.
- Release a button lock acquired by the integration when removing its entry. Read back the setting to verify the clock accepted the change.

## 0.5.0 — local release candidate

- Added repository metadata, installation documentation and repeatable source, backend and browser checks.
- Separated indicator rendering and payload helpers from display scheduling code.
- Use the integration manifest version for the browser's asset cache path.
- Declared single-device setup in the Home Assistant integration manifest.

## 0.4.5 — installed pilot baseline

- Added a shared **Notifications & indicators** section and ordered rules for each hardware indicator.
- Added indicator colour gradients driven by sensor values, blinking and breathing, with rule backup and restore.
- The preceding pilot updates added animated layout backgrounds, the icon designer, status on the controls page and layouts with two progress bars.
