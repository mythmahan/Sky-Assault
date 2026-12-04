# Targeting balance correction

The targeting settings now follow the requested inverse difficulty curve.

| Mode | Player aim assist | Player auto-aim | Enemy aim assist | Enemy auto-aim |
|---|---:|---:|---:|---:|
| Easy | 90% | 2.40 rad/s | 8% | 0 rad/s |
| Medium | 55% | 1.20 rad/s | 38% | 0.65 rad/s |
| Hard | 25% | 0.45 rad/s | 72% | 1.45 rad/s |
| Iran Mode | 8% | 0.12 rad/s | 96% | 2.80 rad/s |

The percentages for aim assist are correction-blend strengths; auto-aim values are steering rates, not hit probabilities. Enemy aim predicts player movement before firing. Campaign and Arcade stage progression further decreases player help and increases enemy tracking.

## Gameplay systems pass (v1.1.3)

- Added swept projectile collision checks for both player and enemy shots. Fast bullets are now tested along their full frame-to-frame path, preventing tunnelling through small targets.
- Added difficulty- and progression-scaled concurrent enemy caps to keep wave density and update cost bounded.
- Smoothed spawn pacing at later levels, prevented spawning outside safer horizontal margins, and retained difficulty-specific entry lanes.
- Refined HARD / IRAN MODE steering intervals so enemy movement becomes less predictable as progression increases.
- Tuned enemy lead-aim scaling and capped prediction time to reduce implausible long-range leading; enemy projectile homing still rises with difficulty and level.
- Kept player targeting assistance strongest on EASY and progressively reduced it through later stages.
- Rebalanced survival awards: arcade receives a steady baseline, while campaign awards scale more conservatively with stage progression.
- Fixed a level-transition timer being decremented twice per update, which shortened the clear screen by half.

Validation: all Python files pass `compileall`. Runtime gameplay tests could not be run in this environment because Pygame is not installed.
