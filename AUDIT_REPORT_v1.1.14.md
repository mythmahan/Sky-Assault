# SKY ASSAULT — Code and Gameplay-Logic Audit

## Scope
Reviewed the current v1.1.13 project source across game state/update flow, enemy movement, AI coordination, projectile tracking/collision, difficulty targeting, boss flow, pickups, player movement, menus, save handling, and packaging configuration.

## Defects found and corrected

1. **Enemy homing projectiles did not track the player.** The player sprite is not in a Pygame sprite group, so `Sprite.alive()` returns false even while the player is active. Projectile target validation now explicitly recognizes the player target.
2. **Enemy aim-cone settings were unused.** The four difficulty presets defined `enemy_cone`, but enemy firing always aimed toward the predicted player position. Enemies now fire straight down when the player is outside their firing cone; predictive aim and homing are enabled only inside that cone.
3. **AI edge recovery accumulated velocity.** The edge-recovery code added inward velocity on every frame while an enemy was near a side boundary. This could create excessive speed. It now enforces a minimum inward speed without repeatedly accelerating an already-inward-moving enemy.
4. **Documentation contained an obsolete displayed-version statement.** Updated it to match the currently requested in-game display (`1.1.3`).

## Automated checks

- Python bytecode compilation: passed (`python -m compileall -q .`).
- Unit/regression suite: passed, **11 tests**.
- AI stress simulation: 500 update/coordination iterations per difficulty with 11 simulated enemies; all positions remained finite and inside the combat bounds.
- AI separation checks: passed across all four difficulties.
- Spawn-clearance and edge-recovery regression checks: passed.
- Targeting checks: player target recognition, inactive target rejection, cone behavior, normalized aim vectors, and zero-distance fallback all passed.
- ZIP archive integrity: checked after packaging.

## Important gameplay-test limitation

This environment does not have Pygame installed, and package installation is unavailable because network access is blocked. Therefore, a real graphical launch, rendered-frame inspection, keyboard/mouse interaction test, audio-device test, and full live gameplay session could not be performed here. The AI stress simulation and automated logic tests are not a substitute for those runtime tests. The project still needs a final interactive playtest on the target Mac/Windows environment with Pygame installed.

## Recommended next runtime checks

1. Play one short run in Easy, Medium, Hard, and Iran Mode; observe enemy firing angles and projectile homing.
2. Keep the player stationary and then move laterally to verify enemy predictive shots remain fair and difficulty-scaled.
3. Hold enemies near both side boundaries and check that they turn inward without sudden speed spikes.
4. Test sustained fire against planes, helicopters, ships, and each campaign boss; verify hit registration and health bars.
5. Test pause/resume/restart, game over, high-score persistence, all ten campaign transitions, and final victory.
6. Resize the window, toggle fullscreen, test letterbox mouse hitboxes, and verify intro/menu navigation.
7. Check sound/music toggles and packaged app save paths on macOS and Windows.
