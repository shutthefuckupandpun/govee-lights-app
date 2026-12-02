"""Cycle looks: validation, timing, skipping, saving. No device calls."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

os.environ["GOVEE_DRY"] = "1"
import server as app


class RotationChecks(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old_save = app.SAVE
        app.SAVE = Path(self.tmp.name) / "state.json"
        for d in (app.lights, app.st, app.schedule, app.themes, app.found):
            d.clear()
        app.paused.clear()
        app.add_light("a", "First", "H805D"); app.add_light("b", "Second", "H805D")
        app.themes["Mine"] = app.clean({"effect": "solid", "colors": [[1, 2, 3]]})
        app.rotation.update(on=False, target="all", every=60, items=[])
        app.rot_run.update(index=-1, next=0.0)
        self.settings = dict(on=True, target="all", every=60,
                             items=[{"kind": "effect", "name": "march"}, {"kind": "effect", "name": "breathe"}])

    def tearDown(self):
        app.SAVE = self.old_save
        self.tmp.cleanup()

    def test_validation(self):
        for change in (dict(every=0), dict(every=1441), dict(every=1.5), dict(every=True), dict(on="yes"), dict(target="nope"),
                       dict(items=[{"kind": "effect", "name": "march"}]),  # on needs two
                       dict(items=[{"kind": "effect", "name": "paint"}] * 2), dict(items=[{"kind": "theme", "name": "Gone"}] * 2),
                       dict(items=[{"kind": "x", "name": "y"}] * 2), dict(items=[{"kind": "effect", "name": "march"}] * 13), dict(items="x")):
            with self.assertRaises(ValueError, msg=change):
                app.clean_rotation(dict(self.settings, **change))
        ok = app.clean_rotation(dict(self.settings, items=[{"kind": "theme", "name": "Mine"}, {"kind": "theme", "name": "Candlelight"}]))
        self.assertEqual(ok["every"], 60)
        self.assertTrue(app.clean_rotation(dict(self.settings, on=False, items=[])))  # off may keep any list

    def test_plays_in_turn_and_waits_for_the_interval(self):
        app.save_rotation(self.settings)
        with patch.object(app, "push") as push:
            app.rotation_tick(1000.0)
            self.assertEqual(sorted(c.args[0] for c in push.call_args_list), ["a", "b"])
            self.assertEqual(push.call_args_list[0].args[1], {"effect": "march"})
            self.assertTrue(all(c.kwargs == {"remember": False} for c in push.call_args_list))
            push.reset_mock()
            app.rotation_tick(1000.0 + 3599)  # not yet
            push.assert_not_called()
            app.rotation_tick(1000.0 + 3600)
            self.assertEqual(push.call_args_list[0].args[1], {"effect": "breathe"})
            push.reset_mock()
            app.rotation_tick(1000.0 + 7200)  # back to the first
            self.assertEqual(push.call_args_list[0].args[1], {"effect": "march"})

    def test_theme_items_play_their_own_settings(self):
        app.save_rotation(dict(self.settings, items=[{"kind": "theme", "name": "Mine"}, {"kind": "theme", "name": "Candlelight"}]))
        with patch.object(app, "push") as push:
            app.rotation_tick(10.0)
            self.assertEqual(push.call_args_list[0].args[1]["colors"], [[1, 2, 3]])
            push.reset_mock()
            app.rotation_tick(10.0 + 3600)
            self.assertEqual(push.call_args_list[0].args[1]["effect"], "fire")

    def test_skips_lights_that_are_off_or_taken_over_and_deleted_themes(self):
        app.save_rotation(dict(self.settings, items=[{"kind": "theme", "name": "Mine"}, {"kind": "effect", "name": "march"}]))
        app.st["a"]["on"] = False
        app.paused.add("b")
        del app.themes["Mine"]
        with patch.object(app, "push") as push:
            app.rotation_tick(5.0)  # "Mine" is gone: plays the next look, to nobody
            push.assert_not_called()
            self.assertEqual(app.rot_run["index"], 1)
        app.st["a"]["on"] = True
        with patch.object(app, "push") as push:
            app.rotation_tick(5.0 + 3600)
            self.assertEqual([c.args[0] for c in push.call_args_list], ["a"])

    def test_one_light_and_off_do_nothing(self):
        app.save_rotation(dict(self.settings, target="b"))
        with patch.object(app, "push") as push:
            app.rotation_tick(1.0)
            self.assertEqual([c.args[0] for c in push.call_args_list], ["b"])
        app.save_rotation(dict(self.settings, on=False))
        with patch.object(app, "push") as push:
            app.rotation_tick(1e9)
            push.assert_not_called()

    def test_saved_and_loaded(self):
        app.save_rotation(self.settings)
        self.assertEqual(json.loads(app.SAVE.read_text())["_rotation"]["items"][0], {"kind": "effect", "name": "march"})
        app.rotation.update(on=False, items=[], every=5)
        app.load()
        self.assertTrue(app.rotation["on"])
        self.assertEqual((app.rotation["every"], len(app.rotation["items"])), (60, 2))
        self.assertGreater(app.rot_run["next"], 0)  # a restart waits one interval

    def test_bad_saved_settings_are_ignored(self):
        app.save_rotation(self.settings)
        data = json.loads(app.SAVE.read_text()); data["_rotation"]["every"] = "soon"; app.SAVE.write_text(json.dumps(data))
        app.rotation.update(on=False, items=[], every=5)
        app.load()
        self.assertEqual((app.rotation["on"], app.rotation["every"]), (False, 5))

    def test_view_names_what_is_playing(self):
        app.save_rotation(self.settings)
        with patch.object(app, "push"):
            app.rotation_tick()
        view = app.rotation_view()
        self.assertEqual(view["now"], {"kind": "effect", "name": "march"})
        self.assertTrue(3500 < view["next_in"] <= 3600)

    def test_levels_validation_in_saved_themes(self):
        p = app.clean({"effect": "paint", "bulbs": [[9, 9, 9]] * 3, "levels": [50, 20]}, 3)
        self.assertEqual(p["levels"], [50, 20, 100])


if __name__ == "__main__":
    unittest.main()
