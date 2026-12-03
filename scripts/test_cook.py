"""Render the production templates for cook state, freshness and model selection."""
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
import unittest

from jinja2 import Environment, StrictUndefined
import yaml


PACKAGE = yaml.safe_load(
    (Path(__file__).resolve().parents[1] / "packages" / "inkbird_bbq.yaml").read_text(encoding="utf-8")
)
COOK = PACKAGE["script"]["bbq_manage_cook"]["sequence"][1]["variables"]
READING = PACKAGE["template"][1]["sensor"][0]
CONTROL = PACKAGE["template"][0]["sensor"][1]
DASHBOARD = yaml.safe_load(
    (Path(__file__).resolve().parents[1] / "dashboard" / "bbq-dashboard.yaml").read_text(encoding="utf-8")
)


class States(dict):
    def __call__(self, entity):
        return self[entity].state if entity in self else "unknown"


def timestamp(value, default=0):
    return value.timestamp() if isinstance(value, datetime) else default


def is_number(value):
    try:
        float(value)
        return True
    except (ValueError, TypeError):
        return False


class CookTests(unittest.TestCase):
    def setUp(self):
        self.states = States()
        self.tick = 1000
        self.env = Environment(undefined=StrictUndefined)
        self.env.globals.update(
            states=self.states, is_number=is_number,
            has_value=lambda entity: self.states(entity) not in ("unknown", "unavailable"),
            is_state=lambda entity, state: self.states(entity) == state,
            state_attr=lambda entity, attr: getattr(self.states.get(entity), "attributes", {}).get(attr),
            now=lambda: datetime.fromtimestamp(self.tick, timezone.utc),
            as_timestamp=timestamp,
        )
        self.set_state("input_boolean.bbq_stale_alerts", "on")
        self.set_state("sensor.bbq_probe_1_status", "ready", changed=970)

    def set_state(self, entity, value, reported=None, changed=None, **attributes):
        self.states[entity] = SimpleNamespace(
            state=value,
            last_reported=datetime.fromtimestamp(self.tick if reported is None else reported, timezone.utc),
            last_changed=datetime.fromtimestamp(self.tick if changed is None else changed, timezone.utc),
            attributes=attributes,
        )

    def render(self, template, **values):
        return self.env.from_string(template).render(**values).strip()

    def plan(self, saved, event="check", reading=None, notice=None):
        reading = reading or "fresh"
        ready = self.render(
            COOK["ready"], reading=reading, saved=saved, tick=self.tick,
            status_entity="sensor.bbq_probe_1_status",
        ) == "True"
        values = dict(saved=saved, event=event, reading=reading, tick=self.tick, ready=ready,
                      status_entity="sensor.bbq_probe_1_status",
                      token=f"s{self.tick:020d}", rest_minutes=5, snooze_minutes=5)
        if notice is not None:
            values["notice"] = notice
        return yaml.safe_load(self.render(COOK["plan"], **values))

    def test_requires_full_30_seconds(self):
        self.set_state("sensor.bbq_probe_1_status", "ready", changed=971)
        self.assertFalse(self.plan({"started": 900})["reached"])
        self.tick += 1
        self.assertTrue(self.plan({"started": 900})["reached"])

    def test_one_ready_per_cook_even_after_reconnect(self):
        result = self.plan({})
        self.assertTrue(result["reached"])
        result = self.plan(result["cook"], reading="stale")
        self.assertTrue(result["outage"])
        self.assertFalse(self.plan(result["cook"], reading="stale")["outage"])
        result = self.plan(result["cook"])
        self.assertTrue(result["recovered"])
        self.assertFalse(result["reached"])

    def test_stale_before_a_session_does_not_notify(self):
        self.assertFalse(self.plan({}, reading="stale")["outage"])
        preset = self.plan({}, event="start", reading="stale")["cook"]
        self.assertFalse(self.plan(preset, reading="stale")["outage"])
        active = self.plan(preset)["cook"]
        self.assertTrue(self.plan(active, reading="stale")["outage"])
        self.set_state("input_boolean.bbq_stale_alerts", "off")
        self.assertFalse(self.plan(active, reading="stale")["outage"])

    def test_stale_snooze_actions_cannot_change_new_cook(self):
        old = self.plan({})["cook"]
        self.tick += 50
        new = self.plan(old, event="start")["cook"]
        current = self.plan(new, event="snooze", notice=old["notice"])
        self.assertEqual(current["cook"], new)
        self.assertFalse(current["clear_notice"])

    def test_only_one_snooze_and_one_rest_persisted_after_reload(self):
        cook = self.plan({})["cook"]
        snoozed = self.plan(cook, event="snooze", notice=cook["notice"])
        self.assertTrue(snoozed["clear_notice"])
        self.tick += 2
        duplicate = self.plan(snoozed["cook"], event="snooze", notice=cook["notice"])
        self.assertEqual(duplicate["cook"]["snooze"], 1300)
        self.tick = 1301
        self.assertFalse(self.plan(duplicate["cook"], reading="stale")["rest"])
        fired = self.plan(duplicate["cook"])
        self.assertTrue(fired["reached"])
        self.assertTrue(fired["rest"])
        self.assertFalse(self.plan(fired["cook"])["rest"])
        self.assertFalse(self.plan(fired["cook"])["reached"])

    def test_dismiss_keeps_rest_and_end_cancels_pending(self):
        cook = self.plan({})["cook"]
        dismissed = self.plan(cook, event="dismiss", notice=cook["notice"])
        self.assertTrue(dismissed["clear_notice"])
        self.assertEqual(dismissed["cook"]["rest"], 1300)
        ended = self.plan(dismissed["cook"], event="end")
        self.tick = 1301
        self.assertEqual(ended["cook"], {"ended": True})
        self.assertFalse(self.plan(ended["cook"])["rest"])

    def test_expired_reminders_wait_for_ready_to_stabilize_after_restart(self):
        cook = {"started": 900, "active": True, "reached": True, "rest": 990, "snooze": 990}
        self.set_state("sensor.bbq_probe_1_status", "ready", changed=985)
        self.assertEqual(self.plan(cook)["cook"], cook)
        self.tick += 15
        outcome = self.plan(cook)
        self.assertTrue(outcome["rest"])
        self.assertTrue(outcome["reached"])

    def reading(self, last_reading=0):
        return self.render(READING["state"], this=SimpleNamespace(
            entity_id="sensor.bbq_probe_1_reading", attributes={"last_reading": last_reading},
        ))

    def test_equal_temperatures_use_report_time_not_change_time(self):
        source = "sensor.test_probe_1_internal_temperature"
        self.set_state("sensor.bbq_probe_1_control_temperature", "60", source_entity=source)
        self.set_state(source, "60", reported=990, changed=800)
        self.assertEqual(self.reading(), "fresh")
        self.tick = 1110
        self.assertEqual(self.reading(), "stale")
        self.set_state(source, "unavailable")
        self.assertEqual(self.reading(990), "stale")
        self.assertEqual(self.reading(), "idle")

    def test_both_model_profiles_select_control_channel(self):
        self.set_state("input_text.inkbird_sensor_prefix", "sensor.fixture_inkbird")
        self.set_state("input_select.inkbird_dashboard_model", "Auto")
        self.set_state("sensor.fixture_inkbird_probe_1_internal_temperature", "60")
        self.set_state("sensor.fixture_inkbird_probe_1_food_4_temperature", "62")
        self.set_state("sensor.fixture_inkbird_probe_1_food_1_temperature", "50")
        for model, result, channel in [
            ("INT-14-BW", 60, "internal"),
            ("INT-14S-BW", 62, "food_4"),
        ]:
            with self.subTest(model=model):
                self.set_state("sensor.fixture_inkbird_configured_model", model)
                self.assertEqual(float(self.render(CONTROL["state"])), result)
                self.assertTrue(self.render(CONTROL["attributes"]["source_entity"]).endswith(
                    f"_{channel}_temperature"
                ))

    def test_helpers_preserve_deadlines_and_reference_existing_cook_script(self):
        for probe in range(1, 5):
            helper = PACKAGE["input_text"][f"bbq_cook_{probe}"]
            self.assertNotIn("initial", helper)
            self.assertEqual(helper["max"], 255)
        ready = next(rule for rule in PACKAGE["automation"] if rule["id"] == "inkbird_bbq_target_reached")
        self.assertEqual(len(ready["triggers"]), 4)
        self.assertTrue(all(trigger["for"] == "00:00:30" for trigger in ready["triggers"]))
        self.assertEqual(ready["actions"][0]["action"], "script.bbq_manage_cook")

    def test_dashboard_detects_missing_or_mismatched_package(self):
        settings = next(view for view in DASHBOARD["views"] if view["path"] == "settings")
        version_card = next(
            card for section in settings["sections"] for card in section["cards"]
            if card.get("entity_id") == "sensor.bbq_package_version"
        )
        self.assertIn("Package update required", self.render(version_card["content"]))
        self.set_state("sensor.bbq_package_version", "1.4.3")
        self.assertIn("Package update required", self.render(version_card["content"]))
        package_version = PACKAGE["template"][0]["sensor"][0]["state"]
        self.set_state("sensor.bbq_package_version", package_version)
        self.assertNotIn("Package update required", self.render(version_card["content"]))


if __name__ == "__main__":
    unittest.main()
