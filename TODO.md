# TODO / ideas

Loosely ordered by "how much better does this make the dashboard per hour of work".

---

## 🐞 Fix first

- [x] ~~**The "Live · via Bluetooth" pill is hardcoded.**~~ Now driven by `sensor.inkbird_int_14_active_transport` + `binary_sensor.inkbird_int_14_ble_connected`: green *Live*, pulsing amber *Connecting* (transport is `ble_waiting`, or claims `ble` while the BLE binary sensor is `off`), red *Offline*.
- [x] ~~**"BLE 5.4" in the base-station card is still static text.**~~ The duplicate base-station card is gone; the compact header reads the configured model, active transport, active probes, base battery and sound status.
- [x] ~~**`ready` can flicker.**~~ Ready and rest-reminder triggers now require the state to remain stable for 30 seconds before firing.
- [x] ~~**Recipe buttons always print `°C`.**~~ They convert with the unit toggle now, like the probe cards.
- [x] ~~**The 6-column recipe row does not fold on mobile.**~~ Both the recipe row and the probe grid use `repeat(auto-fit, minmax(…))` via card-mod, so they reflow instead of squeezing.
- [x] **Warn when an active probe stops reporting.** Show the age of its last reading on Cook Control, hide the ETA while data is stale, and send one configurable alert per outage. Test reconnection without repeating a ready alert for the same cook.
- [x] **Tie snooze, dismiss and rest reminders to the current cook.** Ignore actions from an earlier cook on the same probe, allow one pending snooze per probe, and define what happens to pending reminders after a Home Assistant restart.
- [ ] **Run a physical target-crossing test on both probe models.** Both control channels passed an isolated Home Assistant test with simulated probe readings. See the [test record and physical checks](docs/TESTING.md).

## 📊 Worth adding

- [x] ~~**Probe battery levels.**~~ A colour-coded percentage under each card's P1–P4 badge, plus a compact Settings entity list.
- [x] ~~**Low probe battery warning.**~~ Automation with a threshold slider and an on/off toggle, both on the Settings page.
- [x] **Temperature history on Cook Control.** A 12-hour graph shows all four control temperatures together.
- [x] ~~**ETA to target.**~~ Four `derivative` sensors feed an "≈ 1 h 40 m" line on each probe card. Hidden when the probe is not actually climbing, rather than showing a nonsense number.
- [x] ~~**Stall detection.**~~ Fires on ±1 °C/h for 45 minutes while the probe is still `heating`.
- [x] ~~**Surface the ambient and extra food channels.**~~ The Probes page shows Internal + Ambient for INT-14-BW or all five channels for INT-14S-BW.
- [ ] **Act on the ambient reading, don't just show it.** Displaying pit temperature is not the same as alerting on it — a "grate above 150 °C" or "fire is dying" notification is where the value is.
- [ ] **Verify the middle physical channel mapping.** Upstream confirms `food_4` as the tip and Cook Control now uses it. `food_1`–`food_3` are parsed but their exact positions remain approximate; an ice-bath / boiling-water test would still improve the diagnostic labels.
- [x] ~~**Rest reminder.**~~ `input_number.bbq_rest_minutes`, 0 = off, set in the custom recipe form.
- [x] ~~**Actionable notifications.**~~ Snooze / Dismiss buttons, with a handler automation. The snooze duration is a Settings slider and is echoed in the button label; snooze re-checks the probe is still `ready` before re-notifying.
- [x] ~~**Doneness presets for steak.**~~ Superseded by the custom recipe form — any target, any name, any probe.

## 🧹 Structure & maintainability

- [x] ~~**Entity ids are repeated ~20 times.**~~ Probe cards now take only `num` + `prefix` and derive the rest in JS; `scripts/configure.py` rewrites the remaining ~175 ids across all three files in one command. The Probes page still spells them out because native cards cannot derive ids — that is what the script is for.
- [ ] **Turn the notification automation into a Blueprint.** Then adding a phone is a dropdown in the UI instead of hand-editing a `choose:` block, and the °C margin becomes an input. Blueprints import with a single click from a raw GitHub URL via `my.home-assistant.io/redirect/blueprint_import/` — no HACS needed — so this is the cheapest real "one-click install" win available. Cheap to do, high payoff.
- [x] ~~**Ship the dashboard as a HACS-installable Lovelace *strategy*.**~~ `dist/inkbird-bbq-strategy.js`, generated from the dashboard JSON so it cannot drift, with runtime entity discovery. Install is four lines of YAML. It still needs button-card and card-mod — see below.
- [x] ~~**Finish the language cleanup.**~~ Views and dashboard-owned helpers are English; `input_select.bbq_notificatie_apparaat` became `input_select.bbq_notify_target`. Recorded as a breaking change in `CHANGELOG.md`. The integration's own entity ids stay as the integration names them.
- [x] ~~**CI check.**~~ `.github/workflows/validate.yml` checks dashboard parity, a stale `dist/`, strategy entity discovery, `configure.py` reversibility and broken markdown links.
- [x] ~~**Version the dashboard.**~~ `CHANGELOG.md`, a version badge and a `v1.0.0` tag.
- [x] **Add a manually triggered GitHub release workflow.** Build from a commit that passed CI, verify that the tag, changelog, README badge and strategy bundle use the same version, and publish release notes with any YAML package update instructions.

## 📸 Presentation

- [x] **Add the screenshots** for Cook Control, Probes and Settings. The images are in `docs/images/` and CI checks the README screenshot block.
- [x] **Refresh the screenshots for the current layout.** The README now includes a phone view and a close-up of the Alexa and TV settings.
- [ ] **A short GIF** of tapping a recipe preset and watching the gauge and status pill change would sell the dashboard in three seconds.
- [x] **Light theme variant.** Cook Control now uses a light sage palette and native sections, in line with the Test dashboard and Omnibatterij view.
- [ ] **Post it to the community.** The Home Assistant forum "Share your Projects" section and r/homeassistant are where dashboards like this find users — and it repays the integration author with visibility.

## 📦 HACS compatibility

**A Lovelace dashboard config cannot be distributed through HACS as-is.** HACS has exactly six repository types and none of them carries a view/card YAML layout:

| HACS type | What it actually installs | Where it lands |
|---|---|---|
| Integration | Python custom component | `custom_components/` |
| **Dashboard** | **JavaScript** frontend resources (cards, views, strategies) | `www/community/` |
| Theme | Theme YAML (CSS variables) | `themes/` |
| Template | Jinja2 macro files | `custom_templates/` |
| AppDaemon | AppDaemon apps | `appdaemon/apps/` |
| Python Script | `python_script` snippets | `python_scripts/` |

The "Dashboard" type is the confusing one — it means *custom cards you register under Settings → Dashboards → Resources*, i.e. `.js` files. It does not mean "a dashboard someone designed".

**The strategy route is now taken.** `dist/inkbird-bbq-strategy.js` installs through the Dashboard category, generates all three views at render time, and discovers the Inkbird entity ids from the entity registry — so nobody search-and-replaces `overig_` any more. The YAML remains as route B for people who prefer to see what they are pasting.

What the strategy did **not** solve:

- [ ] **button-card and card-mod are still required.** The strategy generates a config that uses them; it does not render anything itself. Dropping them means writing real custom card elements for the probe gauge and the recipe buttons — a genuine frontend project, and the only remaining reason this cannot be a zero-dependency install.
- [ ] **Blueprint for the automation.** Still worth doing: native HA, one-click import from a raw GitHub URL, no HACS. Covers the notification half.
- [x] **Make frontend and package version mismatches visible.** Show both versions in Settings and link to the matching package download and upgrade instructions when the backend package is missing or outdated.
- [ ] **Submit to the HACS default repository list**, so people can find it without adding a custom repository first.

## 🤔 Maybe

- [ ] Cook session logging: an `input_boolean` + start timestamp per cook, so you can look back at "the 9 October brisket".
- [x] ~~TTS announcement to a speaker when a probe is ready.~~ Every alert speaks, not just the ready one, with its own speech-friendly wording.
- [ ] Meat-specific safe-temperature warnings (poultry below 74 °C, etc.).
