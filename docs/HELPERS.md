# Entities & helpers reference

Everything listed here is created for you by [`packages/inkbird_bbq.yaml`](../packages/inkbird_bbq.yaml). This page exists for two reasons: to explain what each entity is *for*, and to let you rebuild them by hand through **Settings → Devices & Services → Helpers** if you would rather not use a package.

---

## Probe targets — `input_number.inkbird_target_1` … `_4`

| Field | Value |
|---|---|
| Type | Number |
| Name | `Probe 1 target` … `Probe 4 target` |
| Icon | `mdi:thermometer-alert` |
| Min / Max / Step | `0` / `300` / `1` |
| Unit | `°C` |
| Display mode | Slider |

Tap a probe card to open the target's more-info dialog and adjust it (the card's `tap_action` targets this helper). Recipe presets write to them directly. The gauge ring shows the current target, so the cards no longer carry a separate target label or `+` / `−` buttons.

Targets are always stored in **°C**, regardless of the display unit — the °F conversion happens in the card, not in the data.

## Probe names — `input_text.inkbird_name_1` … `_4`

| Field | Value |
|---|---|
| Type | Text |
| Name | `Probe 1 name` … `Probe 4 name` |
| Max length | `100` |

Shown as the card title and used in the notification body ("🔥 Beef Brisket is ready").

## `input_select.inkbird_active_probe` — "Active probe"

Options `1`, `2`, `3`, `4`. Icon `mdi:target`.

Decides which probe a recipe preset applies to. It is the first tile in the recipe row so the "pick a probe, then tap a recipe" flow reads left to right.

## `input_select.inkbird_dashboard_model` — dashboard layout

Options `Auto`, `INT-14-BW`, `INT-14S-BW`. Icon `mdi:devices`.

`Auto` follows the model profile selected in the Inkbird integration. The two explicit values are display overrides for the manual YAML route or troubleshooting; they do not reconfigure the physical device or integration.

## `input_select.inkbird_unit` — "Temperature unit"

Options `°C`, `°F`. Icon `mdi:thermometer`.

Display-only. The probe cards check this and convert on the fly; nothing is written back to the device, and the stored targets stay metric.

## `input_select.bbq_notify_target` — "BBQ notification target"

Legacy dropdown. Existing selections remain supported when `input_text.bbq_notify_service` is empty.

The package ships with only `persistent_notification`. New installs should use the text helper below.

> Renamed from `input_select.bbq_notificatie_apparaat` in 1.0.0 — see [`CHANGELOG.md`](../CHANGELOG.md).

## `input_text.bbq_notify_service` — mobile notification service

Enter the service name without `notify.`, for example `mobile_app_pixel_9`. Leave it empty for persistent notifications only, or to retain an existing `input_select.bbq_notify_target` selection. The dashboard exposes this field in Cook Control and Settings.

## `input_text.inkbird_sensor_prefix` — the runtime prefix

The area-prefixed base of your Inkbird entities, **without** a trailing underscore — e.g. `sensor.kitchen_inkbird_int_14`. Set it on the Settings page under **Setup**.

**What follows it, live:**

- the four model-aware control-temperature sensors
- the four probe cards on Cook Control
- `sensor.bbq_probe_1_status` … `_4`
- every automation in the package

**What cannot follow it**, because Home Assistant resolves these when the config *loads* rather than when they render:

| | Why |
|---|---|
| The manual Probes page | native `entities` / `history-graph` cards take literal `entity:` values |

The derivative sensors no longer have this limitation: they read stable `sensor.bbq_probe_N_control_temperature` entities. Run `scripts/configure.py` only for the manual dashboard route; the HACS strategy discovers and filters channel entities itself.

Everything that reads the helper falls back to the repo default if it is empty or `unknown`, so a missing helper degrades to the old hardcoded behaviour rather than breaking.

## Alert controls

| Entity | Type | What it does |
|---|---|---|
| `input_boolean.bbq_battery_alerts` | Toggle | Silences the low-battery warning without deleting the automation |
| `input_number.bbq_battery_threshold` | Number, 5–50 % | The level the warning fires below. The trigger follows the sensor prefix helper and updates when this value changes |
| `input_boolean.bbq_stall_alerts` | Toggle | Silences stall detection |
| `input_number.bbq_snooze_minutes` | Number, 5–60 min | How long Snooze waits before re-notifying. Also sets the button's label, so the phone shows "Snooze 20 min" |
| `input_number.bbq_rest_minutes` | Number, 0–120 min | Rest reminder after a probe hits its target. **0 switches it off** |
| `input_number.bbq_stale_minutes` | Number, 2–30 min | Maximum age for the last probe reading. The cook check runs once per minute |
| `input_boolean.bbq_stale_alerts` | Toggle, off by default | Send one stale-reading notification per interruption per active probe |
| `input_boolean.bbq_show_help` | Toggle | Reveals the explanatory paragraph under Alerts, Spoken announcements and Setup. With it off those sections show controls only |
| `input_select.bbq_style` | Default / Transparent | Light sage card look on Cook Control. Transparent uses translucent white cards and blur over a background image. Changes apply without a reload |
| `input_select.bbq_accent` | Ember / Blue / Green / Purple / Red / Teal | Accent for recipe temperatures, sparklines and the custom-recipe Apply button. Probe status colours stay semantic |
| `input_number.bbq_graph_max` | Number, 100–300 °C | Top of the y-axis for the `mini-graph-card` sparkline that sits behind each probe card. Raise it to flatten the trend line so the card reads calmer; lower it to make the line taller. Stored in °C; read at render time (the card re-reads it on every update, no reload) |
| `sensor.bbq_alert_count` | Sensor | How many probes are `close` or `ready`. The Alerts card is wrapped in a conditional on this, so it disappears entirely when there is nothing to report — a markdown card cannot hide itself |

## Spoken announcements

| Entity | What it does |
|---|---|
| `input_boolean.bbq_tts_alerts` | Master on/off for speech |
| `input_select.bbq_tts_speaker` | Which `media_player.*` speaks. **A dropdown, not free text** |
| `input_select.bbq_tts_engine` | Which `tts.*` engine renders the speech. Also a dropdown |

The two dropdowns are populated from the `media_player` and `tts` entities that actually exist, by `script.bbq_refresh_media_targets` — run at startup and hourly by automation *BBQ sync media targets*, and on demand by the **Refresh device lists** button on Settings. So you pick a real device and can never mistype one; a speaker that disappears falls back to `none` rather than erroring. Set either to `none` to disable speech.

Every alert passes a separate `tts_message` to `script.bbq_notify` — "Your Beef Brisket is ready. It has reached 93 degrees." rather than the on-screen "🔥 … 93°C", because emoji and `°C` do not read well out loud. If `tts_message` is omitted the spoken text falls back to `message`.

Speech is skipped entirely when the toggle is off **or** either text field is empty, and the `tts.speak` call carries `continue_on_error: true` — an unplugged speaker can never swallow the notification that already went out.

All of these have no `initial:` value, so they survive restarts — which also means they start off on a fresh install. The README's install step covers turning them on.

## `sensor.bbq_probe_1_rate` … `_4` — rate of change

`derivative` platform sensors, in **°C per hour**, over the corresponding model-aware control sensor:

- INT-14-BW: `Internal`;
- INT-14S-BW: `Food 4`, the validated tip channel.

| Setting | Value | Why |
|---|---|---|
| `time_window` | 10 minutes | Smooths probe jitter. Without it the ETA jumps around uselessly |
| `max_sub_interval` | 2 minutes | Forces recalculation even when the source stops updating, so a disconnected or genuinely stalled probe decays toward 0 instead of freezing at its last value. Stall detection depends on this |
| `round` | 1 | One decimal is plenty at this scale |

Two things consume these:

- **The ETA** on each probe card: `(target − current) ÷ rate × 60` minutes, shown only while `rate > 0.5 °C/h` and the probe is below target. A flat or falling probe would otherwise produce a nonsense or negative time, so it shows nothing instead of lying.
- **Stall detection**, below.

## `sensor.bbq_probe_1_status` … `_4` — probe state machine

Template sensors that reduce "temperature vs. target" to one of four words:

| State | Condition | Colour on the card |
|---|---|---|
| `idle` | probe temperature is not a number (no probe inserted / unavailable) | grey `#77695c` |
| `heating` | more than 5 °C below target | amber `#f2b441` |
| `close` | within 5 °C of target | orange `#ff6a2c` |
| `ready` | at or above target | green `#56c271` |

These drive the card border, the arc colour, the status pill, the alerts card and the notification trigger. To widen or narrow the "almost there" window, change the `g - 5` in each template.

## `script.inkbird_apply_recipe`

Fields: `label` (text) and `target` (number). Reads `input_select.inkbird_active_probe`, then writes `target` to that probe's `input_number` and `label` to its `input_text`. Mode `parallel`, max 10, so rapid taps do not queue up.

## Custom recipe

| Entity | What it does |
|---|---|
| `input_boolean.bbq_custom_open` | Whether the form is showing. The Custom button toggles it; Apply and Cancel turn it off |
| `input_text.bbq_custom_name` | Name written to the probe. Falls back to "Custom" if left empty |
| `input_number.bbq_custom_target` | Target in °C |

The form deliberately reuses the *existing* helpers for probe, notify target and announcements rather than duplicating them per recipe — those are instance-wide settings, and a per-recipe copy would quietly diverge from what the alerts actually read.

`script.inkbird_apply_custom_recipe` reads the name and target, hands them to `script.inkbird_apply_recipe` — the same path the presets use — and closes the form.

### Why there are two button-card templates

`inkbird_recipe_style` holds the look; `inkbird_recipe` adds the preset's `tap_action` on top of it.

That split is not cosmetic. button-card **deep-merges** a template into the card that uses it, so a card cannot fully replace an inherited `tap_action` — overriding `service` leaves the template's `data` in place. The Custom button did exactly that and ended up calling `input_boolean.toggle` with `label` and `target` keys, which errors. Anything that wants the recipe look but a different action should use `inkbird_recipe_style`.

## `script.bbq_notify`

Fields: `title`, `message`, `tag`, and optional `actions` and `tts_message`. See [Notification routing](#notification-routing).

---

## The automations

| Automation | Fires when | Gated by |
|---|---|---|
| **BBQ probe reaches target** | A status sensor stays `ready` for 30 seconds | Fresh readings and no previous ready alert for this cook |
| **BBQ check probe freshness and pending reminders** | Once per minute | A cook has started. Stale-reading warnings additionally require their Settings toggle |
| **BBQ start cook when target changes** | The probe's target is edited | The target actually changed |
| **BBQ probe battery low** | A probe battery drops below the threshold | `input_boolean.bbq_battery_alerts` |
| **BBQ probe stalled** | A rate sensor sits between −1 and +1 °C/h for 45 minutes *and* the probe is still `heating` | `input_boolean.bbq_stall_alerts` |
| **BBQ notification action** | You tap Snooze or Dismiss on a phone notification | — |

### Why stall detection has that second condition

A flat probe is not necessarily a stalling one. A probe lying on the counter is flat. A probe that already hit its target is flat. Only a probe that is *still climbing toward a target and has stopped* is interesting, so the automation additionally requires `sensor.bbq_probe_N_status` to be `heating`.

That check is a template, because it keys off `trigger.id` and there is no native condition for "the entity matching the trigger that fired". The prefix check in **BBQ notification action** is a template for the same reason — no native condition matches a string prefix, and it also stops the automation reacting to notification actions from other integrations.

> Home Assistant's own best-practice checker flags both as "use a native `state` condition instead". That advice is right in general — native conditions are validated when the config loads, templates only when they run. It does not apply here: expressing these natively means a four-branch `choose` keyed on `condition: trigger`, four times the config for identical behaviour. Both templates render a plain boolean and cannot silently half-work, which is the failure mode the rule exists to prevent.

### Snooze and dismiss

The ready notification carries two action buttons:

| Button | Action id | Effect |
|---|---|---|
| Snooze *N* min | `BBQ_SNOOZE_<probe>_<notice>` | Clears the notification and sets one reminder deadline |
| Dismiss | `BBQ_DISMISS_<probe>_<notice>` | Clears the persistent and mobile copies without cancelling the rest reminder |

The four internal `input_text.bbq_cook_N` helpers store the session state and deadlines across Home Assistant restarts. A reminder becomes eligible again on the next minute check with fresh data. It is sent if the probe is still ready. A replacement alert has a new action ID, so duplicate taps and buttons from earlier cooks are ignored.

A probe starts its first cook when it reports a reading. Apply a preset, apply a custom recipe or change the target to start a new cook. End the selected probe's cook in **Settings → Alerts and announcements** to cancel pending reminders before putting the probe away.

---

## Notification routing

Every alert calls **`script.bbq_notify`** with a title, message, tag and optional action buttons. The script always creates a persistent notification first. If a `notify.*` target is selected, it forwards the message as well.

Enter the phone's `notify.mobile_app_*` service name in `input_text.bbq_notify_service`, **without** the `notify.` prefix. For example, enter `mobile_app_pixel_9` for `notify.mobile_app_pixel_9`. No package edit is needed. Mobile app targets receive the `tag` and `actions` payload that enables Snooze and Dismiss; other notify services receive title and message only.

The notify action is resolved at runtime, so Home Assistant cannot validate the selected service name while loading the package. Test the chosen target with a low-impact test notification after changing it. If the selected service is unavailable, the persistent notification still appears.

---

## Entities that come from the integration

These are **not** helpers; they are provided by [`inkbird_int14`](https://github.com/zampix1/ha-inkbird-int14) and their exact ids depend on the area your device is assigned to:

| Used for | Entity on the source install |
|---|---|
| INT-14-BW control temperature | `sensor.overig_inkbird_int_14_probe_N_internal_temperature` |
| INT-14S-BW control temperature | `sensor.overig_inkbird_int_14_probe_N_food_4_temperature` |
| Probe battery (under the P1–P4 badge, and on Settings) | `sensor.overig_inkbird_int_14_probe_N_battery` |
| Base station battery | `sensor.overig_inkbird_int_14_base_battery` |
| Integration version + update button | `update.inkbird_int_update` |
| Connection pill — which link is carrying data | `sensor.inkbird_int_14_active_transport` |
| Connection pill — is BLE actually up | `binary_sensor.inkbird_int_14_ble_connected` |

The last two are not area-prefixed, so they normally need no editing.

### How the connection pill decides what to show

`active_transport` is mapped to a friendly name (`ble` → Bluetooth, `wifi` → Wi-Fi, `local_lan` → LAN, `cloud` → Cloud) and to one of three moods:

| Shown | When |
|---|---|
| 🟢 **Live · Bluetooth** | transport is an active link, and for BLE the `ble_connected` binary sensor is `on` |
| 🟡 **Connecting · Bluetooth** (pulsing) | transport is `ble_waiting`, or it claims `ble` while `ble_connected` is `off` |
| 🔴 **Offline · no link** | transport is `none`, `unknown` or `unavailable` |

An unrecognised transport value is shown verbatim rather than swallowed, so a future integration release adding a new link type degrades to "Live · <whatever it said>". Hover the pill to see the raw sensor value.

### Channels, and which page uses which

The channel layout is model-specific:

- INT-14-BW: `internal` and `ambient` per physical probe;
- INT-14S-BW: `food_1`, `food_2`, `food_3`, `food_4` and `ambient` per physical probe.

**Cook Control** deliberately uses one control value per probe: Internal on INT-14-BW and Food 4/tip on INT-14S-BW. Target, status, rate, ETA and notifications all key off the same value.

**Probes** shows all five, using the layout and channel order from the [INT-12E-BW community dashboard](https://github.com/zampix1/ha-inkbird-int14/blob/main/docs/int12e_dashboard.md):

| Position on the probe | Integration channel | Label | Colour |
|---|---|---|---|
| Tip | `food_4` | Tip | `#2478c8` |
| Near tip | `food_1` | Food 1 | `#7669bf` |
| Middle | `food_3` | Food 3 | `#bd9411` |
| Near handle | `food_2` | Food 2 | `#49aeba` |
| Handle / ambient | `ambient` | Ambient | `#9344a1` |

> Upstream confirms `food_4` as the tip. **`food_1`–`food_3` are parsed correctly but their exact physical positions remain approximate.** This no longer affects Cook Control because it uses Food 4.

### Device controls

INT-14-BW exposes a writable `Display Light Command` number when the selected transport supports writes. INT-14S-BW currently exposes brightness read-only. Sound/mute is status-only in current integration releases; the strategy automatically adds a writable sound switch when a future integration version exposes one.
