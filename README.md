# TC002 Control Center

Turn Home Assistant readings into pixel apps for your Ulanzi TC002 running AWTRIX NG. Design a layout, try it on the clock and add it to the rotation, all from the Home Assistant sidebar.

[Deutsch](docs/README.de.md) · [User guide](docs/guide.md) · [Changelog](CHANGELOG.md)

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/images/templates-en.png">
  <img src="docs/images/templates-en.gif" alt="Three pixel displays show solar power over six hours, temperature and humidity with colour bars, and an animated charging battery.">
</picture>

Three built-in layouts with example readings. The solar curve shows the last six hours, the colour bars track the room climate, and the battery icon animates while charging.

## Highlights

- **Live display and rotation.** See which app is on the clock. Drag tiles into order, change their duration, hide an app or schedule it by weekday, time and sensor state.
- **Pixel editor.** Start from a template or a blank 52 × 16 canvas. Layer text, icons, bars and history charts. Bind each element to an entity and change its colour or animation with rules.
- **Icons and type.** Browse the offline icon library, search online or draw your own animated icon. Preview native clock fonts and larger Chunky lettering at pixel resolution.
- **Notifications and indicators.** Design a notification in the same editor, choose its sound and schedule the display and audio separately. Give each of the three indicator lights its own colours and rules.
- **Display and controls.** Set brightness manually or from a light sensor. Wake the display on motion and switch it off after a delay. Assign the buttons and rotary knob to clock functions or Home Assistant actions.
- **Automations and backups.** Show or pin an app, send a message or acknowledge a notification from an automation. Share individual layouts or back up the whole Control Center configuration.

![Dark overview showing the live clock and three apps in rotation](docs/images/overview-en.png)

## Before installation

You need one TC002 running **AWTRIX NG 1.2.3 or later**, **Home Assistant Core 2026.11.2 or later** and a Home Assistant administrator account. Home Assistant must also be able to reach the clock over local HTTP.

**Connect Home Assistant and the clock to the same MQTT broker first.** If both are already connected, keep your existing settings and go straight to installation.

1. In Home Assistant, open **Settings → Devices & services → MQTT** and check the broker connection. If you are starting from scratch, set up a broker such as Mosquitto and add the MQTT integration. [Home Assistant MQTT setup](https://www.home-assistant.io/integrations/mqtt/)
2. Open the clock's IP address in a browser. Under **System → MQTT**, enable MQTT, enter the same broker's address and port, and provide its login if required. Save and reboot the clock after changing broker settings. [AWTRIX MQTT setup](https://blueforcer.github.io/awtrix-ng/tc002/guides/mqtt/)
3. Check **Connection** on the clock's MQTT page. The Control Center listens for the clock's `<prefix>/state/device` message. Use the clock's device topic prefix for manual setup. AWTRIX's separate **HA discovery** option publishes the firmware's own Home Assistant entities and is optional for the Control Center.

## Installation and updates

1. Back up Home Assistant. If you are updating, export a Control Center backup as well.
2. Download and extract **Source code (zip)** from the [GitHub release](https://github.com/brGrCH/tc002-control-center/releases/latest). Copy the entire `custom_components/tc002_control_center` folder into `custom_components` in your Home Assistant configuration directory.
3. Restart Home Assistant. Under **Settings → Devices & services**, confirm the discovered TC002 or choose **Add integration → TC002 Control Center**. For manual setup, enter the clock's local address and device topic prefix. The optional username and password here are for the clock's HTTP login.
4. Open **TC002 Control Center** in the sidebar. If the live image is missing, **Device → Diagnostics** shows the broker, clock MQTT and HTTP connections separately.

For an update, replace the integration files in the same folder and keep the existing configuration entry. You can change the connection later with **Reconfigure**.

## Your first app

1. Open **Overview & apps → Templates**. Choose **CO₂ with air quality bar** and select your CO₂ sensor. The preview shows its current reading.
2. Open the template as an app draft. Select the number to adjust its unit or font, or select the bar to change its range and colours.
3. Choose **Save draft**, then **Test on clock** for a five-second preview. Choose **Publish** when you want the app to join the rotation.

![Dark pixel editor with the CO₂ reading selected and its entity, unit and font settings visible](docs/images/editor-en.png)

## Data and support

Entity values, previews and offline icon searches stay local. An online icon search sends the search terms and requested icon IDs to Iconify. Shared layouts can omit entity IDs, but still include names, text and artwork. [Iconify search API](https://iconify.design/docs/api/search.html)

The user guide covers schedules, notification sounds, backup and recovery, and troubleshooting. Project code is licensed under MIT. Separate notices apply to the bundled fonts and icon sources. [User guide](docs/guide.md) · [Development and testing](CONTRIBUTING.md) · [MIT license](LICENSE) · [Third-party notices](docs/THIRD_PARTY_NOTICES.md)

## How this project was built

I’m brGr.ch, the author and maintainer of TC002 Control Center. I built it through vibe coding with OpenAI Codex. I designed the features and tested them on my clock, and Codex helped write the code, tests and documentation.
