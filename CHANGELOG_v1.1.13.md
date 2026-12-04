# Sky Assault v1.1.13 — Tactical AI Improvements

- Fixed enemies appearing stuck against the left or right combat boundary. The AI now detects edge pressure, repairs outward steering, and assigns an inward recovery waypoint.
- Hard and Iran Mode movement explicitly redirects its target and horizontal velocity when reaching a side boundary.
- Improved spawn selection: the director evaluates multiple candidate lanes and chooses the safest available position instead of taking the first acceptable random location.
- Retained enemy separation, HUD bounds, and difficulty-specific movement.

The tactical director is deterministic procedural game AI (steering, spatial coordination, and spawn scoring), not a trained machine-learning model.
