# SKY ASSAULT

A self-contained, original 8-bit-inspired 16:9 vertical arcade shooter built with Python and Pygame. It uses procedurally drawn sprites and generated sound effects; no third-party game art or audio is required.

## Features

- Two game types: **Arcade Mode** (endless survival/high-score chase) and **Level Mode** (a ten-stage campaign).
- Four selectable difficulty modes: **Easy**, **Medium**, **Hard**, and **Iran Mode**.
- Iran Mode is a deliberately over-the-top science-fiction challenge with faster enemies, more frequent attacks, and tighter supply drops.
- Responsive top-down fighter movement, continuous shooting, weapon upgrades, enemy aircraft, helicopters, and warships.
- Red heart pickups restore one life (up to five lives); if already at the cap, a heart awards bonus score.
- Green fuel pickups restore 28% fuel. Fuel drains during flight and is shown as a prominent labelled HUD bar with a numeric percentage.
- Score, persistent high score, lives, stage progression, pause menu, instructions, audio settings, and game-over flow.
- Difficulty-scaled aim assist and homing auto-aim: both are completely disabled in Easy, then become progressively stronger in Medium, Hard, and Iran Mode.
- Survival score bonuses are awarded every five seconds, so evading enemies is a valid way to build score.
- Scrolling ocean, islands, pixel-inspired sprites, arcade colors, and subtle CRT scanlines.
- Native 1280×720 (16:9) logical resolution with aspect-ratio-preserving window/fullscreen scaling.
- Delta-time movement and a 60 FPS frame cap.

## Requirements

- Python 3.10–3.13 recommended.
- Pygame 2.5.2 or newer (2.x).

Python 3.12 is a good choice on Apple Silicon Macs. Python 3.15 may require building Pygame from source and is not recommended for this project yet.

## Installation

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python main.py
```

### Windows

```powershell
py -3.12 -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python main.py
```

In PyCharm, open the `SkyAssault` folder as a project, select its `.venv` interpreter, then run `main.py`.

## Controls

| Key | Action |
|---|---|
| W / A / S / D or Arrow keys | Move |
| Space | Fire |
| Esc | Pause / resume |
| F11 or Alt+Enter | Toggle fullscreen (works in menus and gameplay) |
| R | Restart while paused |
| M | Return to the main menu while paused |
| Up / Down + Enter | Navigate menus |

## Difficulty modes

- **Easy:** slower enemies, less frequent attacks, more generous supply drops, and absolutely no aim assist or auto-aim; shots travel straight.
- **Medium:** intended classic arcade balance, with light aim correction and gentle homing.
- **Hard:** faster enemies, more frequent attacks, fewer supplies, stronger aim correction, and stronger homing.
- **Iran Mode:** extreme sci-fi challenge; expect dense waves, fast enemies, scarce supplies, and maximum aim correction/homing to balance the chaos.

Survival bonuses are added automatically every five seconds while actively playing (not while paused); the bonus increases with difficulty and campaign stage.

**Arcade Mode** is endless: the stage rises with score and enemy pressure continues to scale. **Level Mode** contains ten named stages. Each stage has a target number of enemies to defeat, followed by its own boss fight. Defeating the boss advances to the next stage; clearing the tenth boss completes the campaign. Difficulty selection applies to either game type.

## Project structure

```text
SkyAssault/
├── main.py
├── settings.py
├── requirements.txt
├── README.md
├── assets/
│   ├── fonts/
│   ├── images/
│   └── sounds/
├── src/
│   ├── ai_engine.py
│   ├── audio.py
│   ├── bullets.py
│   ├── bosses.py
│   ├── collision.py
│   ├── enemies.py
│   ├── explosions.py
│   ├── game.py
│   ├── hud.py
│   ├── menu.py
│   ├── pickups.py
│   └── player.py
├── tests/
│   └── test_ai_engine.py
└── saves/
    └── highscore.json
```

All sprites and sound effects are generated in code. The `assets` folders are reserved for optional future custom assets. The high score is stored in `saves/highscore.json`.

## Notes

The game is designed for macOS and Windows. If the audio device is unavailable, gameplay continues without sound. If you encounter an installation issue, use Python 3.12 and install dependencies inside the project's virtual environment.


## Enemy families and movement by difficulty

SKY ASSAULT features three enemy families: fixed-wing aircraft, helicopters, and warships. All three are available from the beginning, with tougher modes spawning a higher proportion of armoured units.

- **Easy:** predictable, straight left-to-right patrols that reverse at the screen edges.
- **Medium:** mostly straight sweeps with a gentle side-to-side drift.
- **Hard:** wider weaving, faster steering, and occasional direction changes.
- **Iran Mode:** layered rapid weaving, sudden lateral target changes, and short movement bursts.

Enemy movement remains bounded to the playfield, and each family has its own sprite, durability, score value, and movement speed.

## Enemy damage and movement (v4 update)

- Enemy projectiles now remove a destroyed enemy from its sprite groups immediately. This fixes the previous bug where an enemy could reach zero HP but remain visible and active.
- Every enemy displays a small health bar, and taking a hit triggers a brief visual flash.
- Enemy durability is family-specific and increases a little on every campaign level: fixed-wing aircraft gain 0.25 HP per level, helicopters 0.45 HP, and warships 0.60 HP. The increases are capped to keep enemies beatable.
- The triple-shot weapon deals 2 damage per projectile to help counter later-stage armour.
- **Easy:** enemies patrol strictly left and right at a fixed vertical position; they reverse at the horizontal edges.
- **Medium:** enemies keep a mostly horizontal patrol with a small, gentle vertical drift.
- **Hard:** enemies make broader arcs, change direction more often, and weave vertically.
- **Iran Mode:** enemies rapidly change lateral targets and combine several vertical movement patterns. Movement becomes more demanding as the campaign level rises.

## Game types

- **Arcade Mode:** endless survival with score-driven stage scaling. The run ends when the player loses all lives or runs out of fuel.
- **Level Mode:** a structured ten-stage campaign. Each stage has its own title, an enemy-clear objective, and a named boss. Bosses have individual color schemes, health pools, movement patterns, and increasingly demanding projectile spreads. Stages 1–9 award a small between-stage recovery; Stage 10 ends with a campaign victory screen.

Choose **ARCADE MODE** or **LEVEL MODE (10 STAGES)** from the main menu, then select a difficulty.


## Fullscreen and window sizing

Press **F11** or **Alt+Enter** at any time to toggle fullscreen. The game renders
at its native 1280×720 logical resolution and scales proportionally to fit the
window or display, preserving the 16:9 arcade composition. In windowed
mode, the window can be resized; unused space is letterboxed rather than
stretching sprites or the HUD.

## Exporting the game

See [BUILDING.md](BUILDING.md) for the complete packaging instructions. Run
`./build_macos.sh` on macOS to create `dist/Sky-Assault-macOS.dmg`, or run
`build_windows.bat` on Windows to create
`dist\SkyAssault\SkyAssault.exe`. Build each format on its target operating
system; PyInstaller does not cross-compile macOS and Windows applications.


## Targeting balance
Player and enemy targeting scale in opposite directions:
- Easy: strongest player aim assist/auto-aim; enemy aim is very weak.
- Medium: moderate assistance for both sides.
- Hard: weak player assistance; strong enemy predictive aim and projectile tracking.
- Iran Mode: minimal player assistance; strongest enemy predictive aim and tracking.
- In both Arcade and Campaign, later stages reduce player assistance and increase enemy targeting strength.

## Pixel-art title screen

On launch, the game opens with a 16:9 animated pixel-art title screen using `assets/images/sky_assault_logo.png`. The intro animation runs for approximately 6.5 seconds and then remains on screen until **START** is clicked (or Enter/Space is pressed). It does not launch a game automatically; START opens the existing main menu, where Arcade or Level Mode can be selected. The main menu shows `DEV: MythMahan` and `v1.1.3` in its lower-right corner; clicking the developer credit opens the GitHub profile. The square pixel-art cover is used as the application icon, including packaged Windows and macOS builds.

The intro and main menu retain the requested developer credit and displayed version `1.1.3`.

## Tactical AI director (v1.1.12)

A shared offline steering director coordinates all active enemies. It resolves close-range crowding, maintains a clear spawn gap, and enforces the HUD-safe combat envelope after each enemy has run its own difficulty-specific movement. The system is procedural steering logic rather than a trained ML model, so it requires no network connection or additional package. Run its regression tests with `python -m unittest discover -s tests`.


## Tactical AI (v1.1.13)

The procedural AI director coordinates enemy spacing, safe spawn-lane selection, HUD/playfield limits, and edge recovery. Enemies that reach either side boundary are redirected toward the interior instead of remaining pinned against the clamp. This is lightweight local steering logic; it does not require an online service or ML model.

## Gameplay logic audit (v1.1.14)

Enemy projectiles now correctly recognize the ungrouped player sprite as a
valid homing target. Enemy aim cones are enforced by difficulty, and AI edge
recovery no longer accumulates extra inward velocity every frame. Run the
expanded regression suite with `python -m unittest discover -s tests -v`.
