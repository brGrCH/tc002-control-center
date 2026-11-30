# TC002 Control Center

Turn Home Assistant readings into pixel apps for your Ulanzi TC002 running AWTRIX NG. Design a layout, try it on the clock and add it to the rotation, all from the Home Assistant sidebar.

[Deutsch](docs/README.de.md) · [User guide](docs/guide.md) · [Changelog](CHANGELOG.md)

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/images/templates-en.png">
  <img src="docs/images/templates-en.gif" alt="Three 52 × 16 displays show CO₂ history, separate room temperature and humidity gauges, and live solar power with battery charge.">
</picture>

Three of the 43 built-in templates, shown with example readings on the TC002’s 52 × 16 pixel grid.

## Highlights

- **Live display and rotation.** See which app is on the clock. Drag tiles into order, change their duration, hide an app or schedule it by weekday, time and sensor state.
- **Pixel editor.** Layer text, icons, gauges and history charts on a 52 × 16 canvas. Bind states or attributes, combine two readings and use rules for colours and animation. An app can have up to eight pages in one rotation slot.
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

Back up Home Assistant first. If you are updating, export a Control Center backup as well.

### Install from the Marketplace

1. Open **Settings → Marketplace**, search for **TC002 Control Center**, and open its listing. On first use, review and accept the community-content notice.
2. Select **Install**, review the release version and confirm. Select **Set up** when it appears. If Home Assistant asks for a restart, restart it and follow the setup steps below.

For future releases, open **Settings → Updates** and restart Home Assistant after installing the update. [Home Assistant Marketplace guide](https://www.home-assistant.io/integrations/marketplace/)

### Add from a GitHub link

If the listing is missing from your Marketplace search, add the repository by link.

1. In **Settings → Marketplace**, select **Add from link** in the upper-right corner. If prompted to connect GitHub, follow the device-code instructions.
2. Paste the repository URL below and select **Add**. Home Assistant detects the repository type. If it asks for a type, choose **Integration**.

   ```text
   https://github.com/brGrCH/tc002-control-center
   ```

3. Open the listing and continue with the installation and setup steps above.

### Install manually from a ZIP

Download and extract **Source code (zip)** from the [GitHub release](https://github.com/brGrCH/tc002-control-center/releases/latest). Copy the entire `custom_components/tc002_control_center` folder into `custom_components` in your Home Assistant configuration directory and restart Home Assistant. For a manual update, replace the same folder and keep the existing configuration entry.

### Set up the clock

1. Open **Settings → Devices & services**. If the TC002 appears under **Discovered**, confirm it there. You can also choose **Add integration → TC002 Control Center**. If the setup dialog finds one TC002 on the MQTT broker, it fills in its local address and topic prefix. You can enter or edit both fields yourself. The optional credentials are for the clock's HTTP login.
2. Open **TC002 Control Center** in the sidebar. If the live image is missing, **Device → Diagnostics** shows the broker, clock MQTT and HTTP connections separately. You can change the connection later with **Reconfigure**.

## Your first app

Open **Overview & apps → Templates → Ready-made apps** for hourly weather, now playing and next waste collection. Select the matching Home Assistant entity and open the app as an editable draft. **Add page** keeps every page in the same rotation slot.

1. Open **Overview & apps → Templates** and choose **Room climate with gauges**. Assign a temperature sensor and a humidity sensor. The preview shows their current readings.
2. Open the template as an app draft. Select a reading to adjust its font or unit, or select a gauge to edit its own range and colours.
3. Use **Test on clock** for a five-second preview. Save the draft to keep editing later or choose **Publish** to add it to the rotation.

![Dark pixel editor with the room-climate template and temperature settings selected](docs/images/editor-en.png)

## Data and support

Entity values, previews and offline icon searches stay local. An online icon search sends the search terms and requested icon IDs to Iconify. Shared layouts can omit entity IDs, but still include names, text and artwork. [Iconify search API](https://iconify.design/docs/api/search.html)

The user guide covers schedules, notification sounds, backup and recovery, and troubleshooting. Project code is licensed under MIT. Separate notices apply to the bundled fonts and icon sources. [User guide](docs/guide.md) · [Development and testing](CONTRIBUTING.md) · [MIT license](LICENSE) · [Third-party notices](docs/THIRD_PARTY_NOTICES.md)

## How this project was built

I’m brGr.ch, the author and maintainer of TC002 Control Center. I built it through vibe coding with OpenAI Codex. I designed the features and tested them on my clock, and Codex helped write the code, tests and documentation.
