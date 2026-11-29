# TC002 Control Center

Design and manage AWTRIX NG apps for an Ulanzi TC002 from the Home Assistant sidebar.

[Deutsch](docs/README.de.md) · [Development and testing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md) · [Authors](AUTHORS.md)

- See the live display and active app. Reorder rotation and change app visibility, duration, and transitions.
- Design apps and notifications on a 52 × 16 pixel canvas. Bind elements to Home Assistant entities and use conditional formatting, charts, gradients, or animated icons.
- Control display power, brightness, and sound. Use schedules, motion or switch state, and entity rules.
- Configure the three indicator lights and assign actions to the buttons and rotary knob.
- Back up the Control Center configuration and share layouts with or without entity IDs.

![Overview with a live CO₂ reading and app tiles for air quality, room climate and solar power](docs/images/overview-en.png)

The screenshots use sample entities. Each tile shows its app's layout and gives you access to its duration, visibility and schedule.

## Requirements

- One Ulanzi TC002 running AWTRIX NG **1.2.3 or newer**. The setup wizard checks the model, firmware and required device capabilities.
- Home Assistant Core **2026.11.2 or newer**. Setup, administrator access and backup recovery were tested against Core 2026.11.2 with a simulated clock. The hardware pilot uses Core 2026.11.3 and AWTRIX NG 1.2.3.
- Home Assistant's MQTT integration connected to the clock's broker, and a local HTTP connection from Home Assistant to the clock. You may need the clock's IP address, MQTT prefix and any HTTP credentials configured on the device.
- A Home Assistant administrator account to set up and open the sidebar panel.

## Install from a local checkout

1. Back up your Home Assistant configuration. If you already use TC002 Control Center, export a Control Center backup as well.
2. Copy `custom_components/tc002_control_center` into the same relative directory under your Home Assistant configuration. Keep the whole directory, including the frontend and translations.
3. Restart Home Assistant. Go to **Settings → Devices & services** and confirm the detected TC002 or add **TC002 Control Center** manually.
4. Open **TC002 Control Center** in the sidebar. To check the connection, open the diagnostics view from the device menu.

For an existing installation, keep the integration entry and update its files in the same directory. This preserves your app drafts and entity bindings. Use **Reconfigure** under **Devices & services** if the address, MQTT prefix or credentials change.

## Your first app

1. Open **Overview & apps**. The live preview and the active app name show what is on the clock. Check the connection in **Diagnostics** if the preview is unavailable.
2. Create an app from a template, select a Home Assistant entity and check its current reading on the pixel canvas. Use **Save draft** to keep your work.
3. Test the layout on the clock for five seconds. Choose **Publish** when it is ready to join the rotation.
4. On the app tile you can hide it immediately or set the days, times and conditions that control its visibility. Apps hidden manually appear below the rotation.

![Pixel editor with the CO₂ value selected, its layers on the left and its entity and unit settings on the right](docs/images/editor-en.png)

In this layout the number and the bar follow the same CO₂ sensor. Select the number to change its unit or font. Select the bar to change its range and colours.

Desktop browsers offer the most room for the pixel editor. The compact layout also provides access to the preview and element properties. A Chromium-based browser supports the project's automated UI tests. Animated GIF import depends on the browser's image decoder.

## Backup, recovery and removal

In **Backup**, choose whether to include the clock's settings. Home Assistant can export all saved layouts, rules, schedules and bindings while the clock is offline. If the clock cannot supply its settings, the export identifies itself as a configuration-only backup.

A complete backup also captures supported device settings, rotation and the colours and effects of manually controlled indicators. The restore preview shows the file's scope and entity assignments. Restore with the clock connected so the integration can check for conflicting app IDs and synchronise published apps. A configuration-only restore skips the native settings and rotation. Its restored automations take effect after the restore. If a transfer is interrupted, reopen **Backup** to resume or return to the saved recovery point.

To give the clock its standard button and knob controls, select firmware control on the inputs page before removing the integration. On removal, the integration also releases a button lock it recorded as its own. For an older lock or an offline clock, turn off **Block buttons** in the clock's web interface under **Display → App rotation**. [AWTRIX NG button controls](https://blueforcer.github.io/awtrix-ng/tc002/guides/pushed-apps/#lock-the-buttons)

Weekly schedules use the Home Assistant time zone. A time in a spring-forward gap moves to the first valid minute. A window that loses its entire duration is skipped that week. When the clocks go back, a repeated start or one-off weekly action runs at the first occurrence, and a repeated end closes at the second.

## Data and privacy

Layout editing, local icon search, entity values and previews stay in Home Assistant and your browser. Choosing **Search online** sends the search words and requested icon identifiers to Iconify. The panel translates common German icon names locally before searching. [Iconify search API](https://iconify.design/docs/api/search.html)

MQTT supplies discovery, device state and input events. The integration sends device changes through the local AWTRIX HTTP API. For spoken notifications, it sends the message to the clock and uses the clock's installed voice when the firmware reports speech support. [AWTRIX NG audio API](https://github.com/Blueforcer/awtrix-ng/blob/main/docs/reference/http.md#post-apiv1audioplay)

Exports can include original entity IDs or omit them for sharing. Names, free text and artwork remain visible in either export. Check these fields before sharing a file.

## License

The project code uses the [MIT license](LICENSE). See the [third-party notices](docs/THIRD_PARTY_NOTICES.md) for the bundled font data and online icon sources.
