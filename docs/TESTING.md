# Cook alarm verification

`python3 scripts/test_cook.py` covers the model profiles, the 30-second hold, interruption and recovery, snooze deduplication, obsolete action IDs and pending reminder deadlines. `python3 scripts/test_notifications.py` covers the notification routes and their availability checks.

To publish a version, run **Actions → Publish dashboard release** on `main` and enter the changelog version without the `v` prefix. The workflow re-runs validation, checks the frontend and package version markers, and attaches the JavaScript bundle and YAML package to the GitHub release. When a release has attachments, HACS downloads those assets for dashboard plugins, so the exact filename declared by `hacs.json` must be among them.

## Release 1.5.0

The package passed the Home Assistant 2026.12 configuration check. In an isolated Home Assistant Core instance, simulated INT-14-BW Internal and INT-14S-BW Food 4 readings crossed the target. For each profile, the mobile and TV test services recorded one alert after 30 seconds. Snooze deduplication, rest, dismissal, obsolete action IDs and one warning per interrupted probe were also verified. The native Alexa branch was covered by the routing tests.

## Physical checks still open

| Model | Channel | Probe crossing | Phone | Echo | TV |
|---|---|---|---|---|---|
| INT-14-BW | Internal | Pending | Pending | Pending | Pending |
| INT-14S-BW | Food 4 / tip | Pending | Pending | Pending | Pending |

1. Select the probe in Cook Control and apply a recipe. Set a target above its current temperature that it can reach in warm water.
2. Warm the probe according to its operating instructions. Keep it above target for 30 seconds and verify one ready alert in Home Assistant and the enabled phone, Echo and TV outputs.
3. Snooze and dismiss the phone alert. Confirm one reminder if the probe is still ready, and verify that dismissal clears the mobile and persistent alerts. Verify the separate rest notification if a rest duration is set.
4. Start a new cook and confirm that a saved action from the previous cook has no effect. If stale alerts are enabled, interrupt readings for longer than the configured threshold. Confirm one warning and no repeated ready alert when readings resume.
