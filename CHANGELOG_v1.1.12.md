# v1.1.12 — Tactical AI Director

- Added a shared, offline tactical AI director that coordinates enemies after their individual movement updates.
- Added difficulty-scaled separation steering so aircraft, helicopters and warships avoid overlapping and visually passing through one another.
- Added spawn-lane selection that checks active enemy positions and delays a spawn when no safe gap is available.
- Centralized final enemy playfield and HUD-boundary enforcement, including AI waypoint and patrol-base correction.
- Applied the coordination layer to both Arcade and Level modes without changing player controls, scoring, weapons, boss logic or the existing difficulty-specific movement personalities.
- Added automated unit tests for separation, playfield bounds and safe spawn placement.

The director is a lightweight deterministic steering system, not a trained machine-learning model; it runs locally and adds no dependencies or API requirements.
