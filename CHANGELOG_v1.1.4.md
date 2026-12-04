# Sky Assault v1.1.4 — 16:9 & Iran Mode AI Movement

## Display
- Changed the logical game resolution from 960×720 (4:3) to 1280×720 (16:9).
- Kept proportional scaling and centered letterboxing for displays/windows that are not 16:9.
- Updated mouse-coordinate and rendering comments for the new logical resolution.

## Iran Mode
- Changed Iran Mode enemy spawn altitude so enemies enter within the visible playfield.
- Replaced rapid random lateral bursts and large vertical oscillations with a smooth tactical waypoint controller.
- Enemies periodically select new positions, accelerate smoothly toward them, make occasional feints, and perform occasional dives.
- Movement is level-scaled while remaining bounded to the visible combat area. This is procedural AI-style behavior, not a trained machine-learning model.

## Validation
- Python source compilation passed with `python -m compileall`.
- Pygame runtime testing was not performed in this environment.
