"""Unit tests for Neon Apex game mechanics and assets."""
import os
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pytest
import main


@pytest.fixture
def game():
    instance = main.Game()
    yield instance
    pygame.quit()


def key_event(key):
    return pygame.event.Event(pygame.KEYDOWN, key=key)


def test_stage_configuration_has_ten_increasing_stages():
    assert len(main.STAGES) == 10
    assert [stage.goal for stage in main.STAGES] == sorted(stage.goal for stage in main.STAGES)
    assert [stage.speed for stage in main.STAGES] == sorted(stage.speed for stage in main.STAGES)
    assert main.STAGES[0].cars > main.STAGES[-1].cars
    assert main.STAGES[0].hazards > main.STAGES[-1].hazards


def test_car_sprite_sheet_loads_five_uniform_sprites(game):
    assert len(game.sprites) == 5
    assert all(sprite.get_size() == (58, 104) for sprite in game.sprites)
    assert all(sprite.get_flags() & pygame.SRCALPHA for sprite in game.sprites)


def test_obstacle_sheet_loads_four_uniform_sprites(game):
    assert len(game.obstacle_sprites) == 4
    assert all(sprite.get_size() == (58, 58) for sprite in game.obstacle_sprites)
    assert all(sprite.get_flags() & pygame.SRCALPHA for sprite in game.obstacle_sprites)


def test_lane_positions_are_even_and_inside_road():
    positions = [main.lx(i) for i in range(main.LANES)]
    assert all(main.L < x < main.R for x in positions)
    assert positions[1] - positions[0] == pytest.approx(main.LW)


def test_start_uses_selected_car_and_resets_race(game):
    game.selected = 3
    game.start(4)
    assert game.state == "play"
    assert game.stage == 4
    assert game.player.model == 3
    assert game.health == 100
    assert game.distance == 0
    assert game.rivals == []
    assert game.blocks == []


def test_spawned_rival_never_uses_selected_model(game, monkeypatch):
    game.selected = 2
    monkeypatch.setattr(main.random, "choice", lambda values: list(values)[0])
    monkeypatch.setattr(main.random, "uniform", lambda low, high: low)
    game.spawn()
    assert len(game.rivals) == 1
    assert game.rivals[0].model != game.selected
    assert game.rivals[0].lane in range(main.LANES)


def test_collision_removes_health_and_applies_invincibility(game):
    game.start()
    hitbox = pygame.Rect(0, 0, 20, 20)
    game.crash(hitbox)
    assert game.health == 75
    assert game.inv > 0
    assert game.score == 0
    game.crash(hitbox)
    assert game.health == 75, "invincibility must prevent immediate repeated damage"


def test_four_separated_collisions_end_race(game):
    game.start()
    hitbox = pygame.Rect(0, 0, 20, 20)
    for _ in range(4):
        game.inv = 0
        game.crash(hitbox)
    assert game.health == 0
    assert game.state == "dead"


def test_reaching_goal_clears_nonfinal_stage(game):
    game.start(0)
    game.count = 0
    game.distance = main.STAGES[0].goal
    game.update(0)
    assert game.state == "clear"
    assert game.best == 2


def test_reaching_final_goal_wins_championship(game):
    game.start(9)
    game.count = 0
    game.distance = main.STAGES[9].goal
    game.update(0)
    assert game.state == "victory"
    assert game.best == 10


def test_obstacle_kind_always_maps_to_sprite(game):
    for _ in range(100):
        hazard = main.Hazard(0)
        assert 0 <= hazard.kind < len(game.obstacle_sprites)


def test_difficulty_algorithm_scales_monotonically():
    levels = [main.difficulty_for(i) for i in range(10)]
    assert all(a.speed < b.speed for a, b in zip(levels, levels[1:]))
    assert all(a.traffic_interval > b.traffic_interval for a, b in zip(levels, levels[1:]))
    assert all(a.hazard_interval > b.hazard_interval for a, b in zip(levels, levels[1:]))
    assert all(a.rival_max < b.rival_max for a, b in zip(levels, levels[1:]))
    assert all(a.score_multiplier < b.score_multiplier for a, b in zip(levels, levels[1:]))
    assert levels[0].max_rivals < levels[-1].max_rivals


def test_difficulty_algorithm_rejects_invalid_stage():
    with pytest.raises(ValueError):
        main.difficulty_for(-1)
    with pytest.raises(ValueError):
        main.difficulty_for(10)


def test_rival_count_is_capped_by_stage_difficulty(game):
    game.start(0)
    limit = main.difficulty_for(0).max_rivals
    game.rivals = [main.Car(i % main.LANES, 500, 1) for i in range(limit)]
    game.spawn()
    assert len(game.rivals) == limit
