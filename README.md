# TC002 Control Center

Design and manage AWTRIX NG apps for an Ulanzi TC002 from the Home Assistant sidebar.

[Deutsch](docs/README.de.md) · [Development and testing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md) · [Authors](AUTHORS.md)

- See the live display and active app. Reorder rotation and change app visibility, duration, and transitions.
- Design apps and notifications on a 52 × 16 pixel canvas. Bind elements to Home Assistant entities and use conditional formatting, charts, gradients, or animated icons.
- Control display power, brightness, and sound. Use schedules, motion or switch state, and entity rules.
- Configure the three indicator lights and assign actions to the buttons and rotary knob.
- Back up the Control Center configuration and share layouts with optional entity ID anonymization.

## Requirements

- One Ulanzi TC002 running AWTRIX NG **1.2.3 or newer**. The setup wizard checks the model, firmware and required device capabilities.
- Home Assistant Core **2026.11.2 or newer**. Version 2026.11.2 with AWTRIX NG 1.2.3 is the baseline verified on hardware with integration version 0.4.5.
- Home Assistant's MQTT integration connected to the clock's broker, and a local HTTP connection from Home Assistant to the clock. You may need the clock's IP address, MQTT prefix and any HTTP credentials configured on the device.
- A Home Assistant administrator account to set up and open the sidebar panel.

## Install from a local checkout

1. Back up your Home Assistant configuration. If you already use TC002 Control Center, export a Control Center backup as well.
2. Copy `custom_components/tc002_control_center` into the same relative directory under your Home Assistant configuration. Keep the whole directory, including the frontend and translations.
3. Restart Home Assistant. Go to **Settings → Devices & services** and confirm the detected TC002 or add **TC002 Control Center** manually.
4. Open **TC002 Control Center** in the sidebar. To check the connection, open the diagnostics view from the device menu.

For an existing installation, keep the integration entry and update its files in the same directory. This preserves your app drafts and entity bindings. Use **Reconfigure** under **Devices & services** if the address, MQTT prefix or credentials change.

## Data and privacy

The editor, entity data, backups and rendering run within your Home Assistant setup and browser. The optional online icon search sends the search term and requested icon identifiers to Iconify. Text-to-speech uses the provider you choose in Home Assistant. Backups can include entity IDs. Review names, text and uploaded artwork before sharing a backup or layout with others.

## License

The project code uses the [MIT license](LICENSE). See the [third-party notices](docs/THIRD_PARTY_NOTICES.md) for the bundled font data and online icon sources.
