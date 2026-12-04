# Sky Assault v1.1.10 — Hard Mode Altitude & Projectile Bounds Fix

- Hard-mode enemies now spawn lower in the visible playfield (Y=210–285).
- Hard-mode vertical weaving is reduced and bounded to keep enemies visible.
- Fixed projectile cleanup using the old 990px horizontal boundary. The game canvas is 1280px wide, so player shots travelling through the right side were being removed prematurely.
- Projectile bounds now use the configured WIDTH and HEIGHT constants.
