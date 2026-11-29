# Development

The runtime, Home Assistant setup and command handlers live under `custom_components/tc002_control_center`. The browser panel is included there as JavaScript modules with no production build step. Keep its command names, saved data and config-entry identity compatible with existing installations.

## Local checks

Run from the repository root with Python 3.13 or later, Node.js and a Chromium-based browser such as Chrome or Edge. The backend and browser runners use the Python standard library. They use simulated devices and sample entities and work without Home Assistant or an internet connection.

```sh
python tests/repository_checks.py
python tests/backend_checks.py
python tests/backup_checks.py
python tests/browser_checks.py
```

The browser runner serves `qa-panel.html` on a dynamic localhost port, uses a temporary profile for each run, and checks German, English, fallback languages, desktop and compact layouts. Set `TC002_BROWSER` to the full browser executable path to select a specific browser.

The Core check uses the supported Home Assistant Container image with synthetic MQTT and clock data. Run the same command as CI from the repository root with Docker in Linux-container mode.

```sh
docker run --rm --network none --read-only --tmpfs /tmp:rw,nosuid,nodev \
  --mount "type=bind,source=${PWD},destination=/repo,readonly" \
  -e PYTHONDONTWRITEBYTECODE=1 -e PYTHONPATH=/repo -w /repo --entrypoint python3 \
  ghcr.io/home-assistant/home-assistant:2026.11.2 tests/core_checks.py
```

## Updating the font data

Run `python tools/generate-preview-fonts.py /path/to/awtrix-ng-v1.2.3-source.zip` using the matching source archive. Review the generated Python and JavaScript files together, keep the license notices, and run the backend and browser checks.

## Preparing a public release

1. Confirm the license and release version. The integration manifest names `@brGrCH` as maintainer and points to the planned repository `brGrCH/tc002-control-center`.
2. Run `python tests/repository_checks.py --release`. This verifies that the manifest points to a GitHub repository and its issue tracker, and that maintainer handles are set.
3. Run the GitHub validation jobs on the public repository. Use an actual Home Assistant installation with the documented minimum version to check a fresh setup and an update from 0.4.5 with retained data. Repeat the device checks on the physical TC002.
4. Create the GitHub release using the same version as the integration manifest. Keep the release notes user-facing and test **Add from link** in the Home Assistant Marketplace before applying for the catalog. [Marketplace publishing guide](https://contributors.home-assistant.io/marketplace/guides/catalog/)
