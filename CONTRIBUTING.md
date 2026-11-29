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

Develop and commit locally. As user-visible changes accumulate, record them under **Unreleased** in [CHANGELOG.md](CHANGELOG.md). A milestone is ready for review when the changes work together and the relevant tests pass.

Credit the people who authored each change in Git. Acknowledge development tools in [AUTHORS.md](AUTHORS.md).

1. Prepare the candidate locally. Agree on a version, collect its changelog entries and record the commit, test results, known limitations and any action an existing user must take. Run `python tests/repository_checks.py --release`. Exercise fresh setup on the minimum supported Home Assistant version and upgrades from the previous supported release with saved apps, rules and settings. Repeat the affected device checks on the TC002.
2. Send the candidate and the exact proposed release notes to brGr.ch for approval. A push makes the selected code, files and commit history visible in the public repository. A GitHub Release publishes a tagged version and its release notes. The maintainer can approve a push alone or approve the push and release together subject to passing CI.
3. For the first approved push, create or use `brGrCH/tc002-control-center`. When creating an empty repository, leave GitHub's README, license and gitignore templates unchecked. The local repository supplies them. Connect the remote, push the approved history and check the GitHub validation jobs.
4. On release approval and passing checks, tag the reviewed commit with the integration manifest's version and publish the approved notes. Catalog submission has its own approval. Before the first submission, test **Add from link** in the Home Assistant Marketplace. [Marketplace publishing guide](https://contributors.home-assistant.io/marketplace/guides/catalog/)
