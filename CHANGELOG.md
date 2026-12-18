# Changelog

## 2a7c8de+tabclick (2026-12-17)

Second light, sync tools, a new runner effect and several fixes. Built on top of "Cycle looks on a timer".

### New
- **Two lights.** Light 1 and Light 2 (both H616D). LAN Control is per light in the Govee Home app; a light must have it on to be found.
- **Sync button** (top right). Pick any light to copy its look to another: color, effect, speed, brightness and power. The picker shows each light's live animation.
- **Sync to all** button in the Live card. Copies the light you're viewing to every other light.
- **Single runner** effect and preset. One lit bulb travels from one end of the strip to the other. One lap every 2 seconds at speed 1.
- **Scene previews** on the Scenes page: each scene button animates its colors. Previews show colors only, not the scene's real motion or speed. A note on the page says so.
- **On/off labels** under each light tab on the Control page (green "on", red "off").
- **Model and ID** shown above each name box in Manage lights, so two lights of the same model can be told apart.

### Changed
- Scene cards sit in an equal-width grid, with a clearer border and shadow (stronger in dark mode).
- Scenes with a short color block (for example "Sweet") now get a palette too.

### Fixed
- House and Office tabs ignored clicks on their names. Clicks now register anywhere on the tab.
- Buttons on touch screens no longer wait for a double-tap zoom check (`touch-action: manipulation`).

### Known limits
- Scene previews are built from each scene's colors. Govee's scene data doesn't document its motion, so the animation shown does not match the light.
- The test suite has one failing test, `test_install_fixes`. It expects `install.ps1` in the Docker image; the image leaves it out.
