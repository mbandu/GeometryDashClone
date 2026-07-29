"""Functional state-flow tests for Neon Apex."""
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


def press(key):
    return pygame.event.Event(pygame.KEYDOWN, key=key)


def test_player_can_choose_car_start_pause_resume_and_return(game):
    assert game.state == "menu"
    assert game.selected == 0

    game.event(press(pygame.K_RIGHT))
    game.event(press(pygame.K_RIGHT))
    assert game.selected == 2

    game.event(press(pygame.K_RETURN))
    assert game.state == "play"
    assert game.player.model == 2

    game.event(press(pygame.K_p))
    assert game.state == "paused"
    game.event(press(pygame.K_p))
    assert game.state == "play"

    game.event(press(pygame.K_ESCAPE))
    assert game.state == "menu"
    assert game.selected == 2


def test_car_selection_wraps_in_both_directions(game):
    game.event(press(pygame.K_LEFT))
    assert game.selected == 4
    game.event(press(pygame.K_RIGHT))
    assert game.selected == 0


def test_wreck_retry_keeps_stage_and_selected_car(game):
    game.selected = 4
    game.start(6)
    game.state = "dead"
    game.event(press(pygame.K_r))
    assert game.state == "play"
    assert game.stage == 6
    assert game.player.model == 4
    assert game.health == 100


def test_complete_functional_progression_through_all_ten_stages(game):
    game.selected = 1
    game.event(press(pygame.K_RETURN))

    for stage_index in range(10):
        assert game.stage == stage_index
        assert game.player.model == 1
        game.count = 0
        game.distance = main.STAGES[stage_index].goal
        game.update(0)

        if stage_index < 9:
            assert game.state == "clear"
            game.event(press(pygame.K_RETURN))
            assert game.state == "play"
        else:
            assert game.state == "victory"

    assert game.best == 10
    game.event(press(pygame.K_RETURN))
    assert game.state == "menu"


def test_render_all_major_screens_without_error(game):
    game.garage()
    game.start()
    game.world()
    for state in ("paused", "dead", "clear", "victory"):
        game.state = state
        game.world()
        game.overlay(state.upper(), "test", main.CYAN)
    assert pygame.display.get_surface().get_size() == (main.W, main.H)
