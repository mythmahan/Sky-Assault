# Sky Assault v1.1.14 — Gameplay Logic Audit

- Fixed enemy projectile homing: the player is not a member of a Pygame sprite group, so `Sprite.alive()` incorrectly reported the player as inactive. Player targets are now explicitly recognized by the projectile tracker.
- Activated the per-difficulty enemy aiming cone. Enemies outside their firing arc now fire straight down instead of aiming across the full screen; predictive assist and homing are applied only inside that cone.
- Fixed edge-recovery acceleration: AI steering now enforces a minimum inward velocity instead of adding more velocity every frame, preventing runaway acceleration near screen edges.
- Added regression coverage for player target tracking, enemy firing cones, normalized aim vectors, edge recovery, and long-run randomized AI bounds.
