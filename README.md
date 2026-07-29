# Prism Rush

A colorful, self-contained Geometry-Dash-style rhythm platformer made with Pygame. Dash through ten increasingly fast stages, each designed as a one-minute run, while dodging spikes, blocks, energy orbs, and animated fireballs.

## Features

- 10 themed, progressively harder stages
- 60 seconds of play per stage
- Auto-running cube with responsive jumping and rotation
- Spikes, blocks, bounce orbs, and animated fireball hazards
- Neon parallax scenery, particle trails, explosions, and grid effects
- A randomized neon color palette on every attempt
- Animated cube flame trails, fireballs, and larger collision explosions
- Built-in synthesized music plus jump, orb, explosion, and victory sounds
- Persistent custom cube pictures chosen from PNG, JPG, or WebP files
- User-selected animated GIF backgrounds behind the neon scenery
- Animated city structures, ocean waves and boats, rolling hills, wind turbines, and hover vehicles
- A scrolling course with curved hills, valleys, ramps, and elevated segments
- Stage selection with unlock progression
- Keyboard and mouse controls
- No external art or audio assets required

## Run

```powershell
python -m pip install -r requirements.txt
python main.py
```

## Controls

- `Space`, `Up`, `W`, or left click: jump
- `P`: pause or resume
- `M`: toggle music and sound effects
- `C` on the menu: choose a picture for the cube
- `B` on the menu: choose an animated GIF background
- `X` on the menu: restore the default cube and background
- `Esc`: return to the stage menu; press again to quit
- `Left` / `Right` or `A` / `D`: choose an unlocked stage
- `Enter`: start or continue

Survive until the progress bar reaches 100% to unlock the next stage. A collision automatically restarts the current stage after the explosion animation.

Prism Rush is an original fan-made game inspired by one-button rhythm platformers. It does not include assets from Geometry Dash.
