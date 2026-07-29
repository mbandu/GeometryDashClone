# Neon Apex

A 10-stage arcade racing game made with Pygame Community Edition. Choose from five realistic overhead car models, race rival drivers, and dodge barriers and rocks as the courses get faster and busier.

## Features

- Five selectable player cars with original sprite artwork
- Realistic top-down sprites used for the player and rival traffic
- 10 progressively faster and longer stages
- Traffic cars, road hazards, collisions, health, scoring, and passing bonuses
- Car-selection garage, countdown, pause, retry, stage-clear, and championship screens

## Run

```powershell
python -m pip install -r requirements.txt
python main.py
```

## Controls

- Garage: `Left` / `Right` or `A` / `D` selects a car; `Enter` starts
- Race: `Left` / `Right` or `A` / `D` steers
- `P`: pause or resume
- `R`: retry after wrecking
- `Esc`: return to the garage; press again to quit
- `Enter`: continue after completing a stage

The car can survive four collisions. Fill the race progress meter to unlock the next stage.

## Tests

Install the development dependencies and run both suites:

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

The tests use Pygame's headless display mode and cover assets, stages, spawning, collisions, car selection, pause/retry flows, rendering, and complete 10-stage progression.

## Difficulty algorithm

Difficulty follows a smooth stage curve from 1 through 10. Later stages increase road and rival speed, shorten traffic and obstacle spawn intervals, permit more simultaneous rivals, and raise the score multiplier. Spawn intervals and traffic counts have safety caps so the road remains playable.
