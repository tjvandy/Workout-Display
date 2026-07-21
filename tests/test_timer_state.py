import pytest

from app import timer_state as timer_state_module
from app.timer_state import TimerState


class FakeClock:
    def __init__(self, start: float = 0.0):
        self.now = start

    def advance(self, seconds: float) -> None:
        self.now += seconds

    def __call__(self) -> float:
        return self.now


@pytest.fixture
def clock(monkeypatch):
    fake = FakeClock()
    monkeypatch.setattr(timer_state_module.time, "monotonic", fake)
    return fake


def test_stopwatch_counts_up_while_running(clock):
    t = TimerState()
    t.start()
    clock.advance(5)
    snap = t.snapshot()
    assert snap["mode"] == "stopwatch"
    assert snap["running"] is True
    assert snap["seconds"] == 5.0


def test_pause_freezes_elapsed_time(clock):
    t = TimerState()
    t.start()
    clock.advance(3)
    t.pause()
    clock.advance(10)
    snap = t.snapshot()
    assert snap["running"] is False
    assert snap["seconds"] == 3.0


def test_resume_after_pause_continues_accumulating(clock):
    t = TimerState()
    t.start()
    clock.advance(3)
    t.pause()
    clock.advance(100)
    t.start()
    clock.advance(2)
    assert t.snapshot()["seconds"] == 5.0


def test_reset_clears_elapsed_time(clock):
    t = TimerState()
    t.start()
    clock.advance(30)
    t.reset()
    snap = t.snapshot()
    assert snap["running"] is False
    assert snap["seconds"] == 0.0


def test_countdown_counts_down_from_duration(clock):
    t = TimerState()
    t.set_mode("countdown")
    t.set_duration(10)
    t.start()
    clock.advance(4)
    snap = t.snapshot()
    assert snap["mode"] == "countdown"
    assert snap["seconds"] == 6.0
    assert snap["duration_seconds"] == 10


def test_countdown_stops_at_zero_and_does_not_go_negative(clock):
    t = TimerState()
    t.set_mode("countdown")
    t.set_duration(5)
    t.start()
    clock.advance(9)
    snap = t.snapshot()
    assert snap["seconds"] == 0.0
    assert snap["running"] is False


def test_countdown_restarts_fresh_after_finishing(clock):
    t = TimerState()
    t.set_mode("countdown")
    t.set_duration(5)
    t.start()
    clock.advance(9)
    t.snapshot()  # let it auto-stop at zero
    t.start()
    clock.advance(2)
    assert t.snapshot()["seconds"] == 3.0


def test_cannot_set_duration_while_running(clock):
    t = TimerState()
    t.set_mode("countdown")
    t.start()
    with pytest.raises(ValueError):
        t.set_duration(20)


def test_set_duration_rejects_non_positive_values(clock):
    t = TimerState()
    t.set_mode("countdown")
    with pytest.raises(ValueError):
        t.set_duration(0)


def test_set_mode_rejects_unknown_mode(clock):
    t = TimerState()
    with pytest.raises(ValueError):
        t.set_mode("bogus")


def test_starting_twice_does_not_reset_elapsed(clock):
    t = TimerState()
    t.start()
    clock.advance(4)
    t.start()  # no-op, already running
    clock.advance(1)
    assert t.snapshot()["seconds"] == 5.0


def test_beep_enabled_defaults_true_and_appears_in_every_mode_snapshot(clock):
    t = TimerState()
    assert t.snapshot()["beep_enabled"] is True
    t.set_mode("countdown")
    assert t.snapshot()["beep_enabled"] is True
    t.set_mode("emom")
    assert t.snapshot()["beep_enabled"] is True


def test_set_beep_enabled_toggles_and_persists_across_mode_changes(clock):
    t = TimerState()
    t.set_beep_enabled(False)
    assert t.snapshot()["beep_enabled"] is False
    t.set_mode("countdown")
    assert t.snapshot()["beep_enabled"] is False
    t.set_beep_enabled(True)
    assert t.snapshot()["beep_enabled"] is True


def make_emom(round_duration=3, rest=2, rounds=3):
    t = TimerState()
    t.set_mode("emom")
    t.set_emom_config(round_duration_seconds=round_duration, rest_duration_seconds=rest, total_rounds=rounds)
    return t


def test_emom_starts_in_work_phase_of_round_1(clock):
    t = make_emom(round_duration=40, rest=20, rounds=10)
    snap = t.snapshot()
    assert snap["mode"] == "emom"
    assert snap["phase"] == "work"
    assert snap["current_round"] == 1
    assert snap["total_rounds"] == 10
    assert snap["seconds"] == 40.0


def test_emom_transitions_to_rest_after_round_duration(clock):
    t = make_emom(round_duration=3, rest=2, rounds=3)
    t.start()
    clock.advance(3)
    snap = t.snapshot()
    assert snap["phase"] == "rest"
    assert snap["current_round"] == 1
    assert snap["seconds"] == 2.0


def test_emom_transitions_to_next_round_work_after_rest(clock):
    t = make_emom(round_duration=3, rest=2, rounds=3)
    t.start()
    clock.advance(3)
    t.snapshot()
    clock.advance(2)
    snap = t.snapshot()
    assert snap["phase"] == "work"
    assert snap["current_round"] == 2
    assert snap["seconds"] == 3.0


def test_emom_finishes_after_last_round_without_trailing_rest(clock):
    t = make_emom(round_duration=3, rest=2, rounds=2)
    t.start()
    clock.advance(3)  # round 1 work -> rest
    t.snapshot()
    clock.advance(2)  # rest -> round 2 work
    t.snapshot()
    clock.advance(3)  # round 2 (final) work completes -> done, no trailing rest
    snap = t.snapshot()
    assert snap["phase"] == "done"
    assert snap["running"] is False
    assert snap["seconds"] == 0.0


def test_emom_pause_freezes_current_phase(clock):
    t = make_emom(round_duration=3, rest=2, rounds=3)
    t.start()
    clock.advance(1)
    t.pause()
    clock.advance(100)
    snap = t.snapshot()
    assert snap["running"] is False
    assert snap["phase"] == "work"
    assert snap["seconds"] == 2.0


def test_emom_restart_after_finish_starts_fresh(clock):
    t = make_emom(round_duration=3, rest=2, rounds=1)
    t.start()
    clock.advance(3)
    t.snapshot()  # let it finish
    assert t.snapshot()["phase"] == "done"
    t.start()
    snap = t.snapshot()
    assert snap["phase"] == "work"
    assert snap["current_round"] == 1
    assert snap["seconds"] == 3.0


def test_emom_handles_multiple_phase_advances_in_a_single_snapshot(clock):
    # work1(2) rest1(1) work2(2) rest2(1) work3(2)=done -> boundaries at 2,3,5,6,8
    t = make_emom(round_duration=2, rest=1, rounds=3)
    t.start()
    clock.advance(4.5)  # lands inside round 2's work phase
    snap = t.snapshot()
    assert snap["phase"] == "work"
    assert snap["current_round"] == 2
    assert snap["seconds"] == 0.5


def test_emom_reset_returns_to_round_1_work(clock):
    t = make_emom(round_duration=3, rest=2, rounds=3)
    t.start()
    clock.advance(3)
    t.snapshot()
    clock.advance(2)
    t.snapshot()  # now in round 2, work
    t.reset()
    snap = t.snapshot()
    assert snap["running"] is False
    assert snap["phase"] == "work"
    assert snap["current_round"] == 1
    assert snap["seconds"] == 3.0


def test_emom_cannot_configure_while_running(clock):
    t = make_emom()
    t.start()
    with pytest.raises(ValueError):
        t.set_emom_config(total_rounds=5)


def test_emom_config_rejects_invalid_values(clock):
    t = make_emom()
    with pytest.raises(ValueError):
        t.set_emom_config(round_duration_seconds=0)
    with pytest.raises(ValueError):
        t.set_emom_config(rest_duration_seconds=-1)
    with pytest.raises(ValueError):
        t.set_emom_config(total_rounds=0)


def test_countdown_presets_have_sensible_defaults(clock):
    t = TimerState()
    t.set_mode("countdown")
    assert t.snapshot()["presets"] == [60.0, 300.0, 600.0]


def test_save_and_load_countdown_preset(clock):
    t = TimerState()
    t.set_mode("countdown")
    t.save_countdown_preset(1, 90)
    assert t.snapshot()["presets"] == [60.0, 90.0, 600.0]
    t.load_countdown_preset(1)
    assert t.snapshot()["duration_seconds"] == 90.0


def test_countdown_preset_rejects_invalid_index_or_value(clock):
    t = TimerState()
    with pytest.raises(ValueError):
        t.save_countdown_preset(3, 90)
    with pytest.raises(ValueError):
        t.save_countdown_preset(-1, 90)
    with pytest.raises(ValueError):
        t.save_countdown_preset(0, 0)
    with pytest.raises(ValueError):
        t.load_countdown_preset(3)


def test_cannot_load_countdown_preset_while_running(clock):
    t = TimerState()
    t.set_mode("countdown")
    t.start()
    with pytest.raises(ValueError):
        t.load_countdown_preset(0)


def test_emom_presets_have_sensible_defaults(clock):
    t = TimerState()
    t.set_mode("emom")
    presets = t.snapshot()["presets"]
    assert presets[0] == {"round_duration_seconds": 40.0, "rest_duration_seconds": 20.0, "total_rounds": 10}
    assert len(presets) == 3


def test_save_and_load_emom_preset(clock):
    t = TimerState()
    t.set_mode("emom")
    t.save_emom_preset(2, round_duration_seconds=20, rest_duration_seconds=10, total_rounds=5)
    assert t.snapshot()["presets"][2] == {
        "round_duration_seconds": 20.0,
        "rest_duration_seconds": 10.0,
        "total_rounds": 5,
    }
    t.load_emom_preset(2)
    snap = t.snapshot()
    assert snap["round_duration_seconds"] == 20.0
    assert snap["rest_duration_seconds"] == 10.0
    assert snap["total_rounds"] == 5


def test_emom_preset_rejects_invalid_index_or_values(clock):
    t = TimerState()
    with pytest.raises(ValueError):
        t.save_emom_preset(3, round_duration_seconds=20, rest_duration_seconds=10, total_rounds=5)
    with pytest.raises(ValueError):
        t.save_emom_preset(0, round_duration_seconds=0, rest_duration_seconds=10, total_rounds=5)
    with pytest.raises(ValueError):
        t.save_emom_preset(0, round_duration_seconds=20, rest_duration_seconds=-1, total_rounds=5)
    with pytest.raises(ValueError):
        t.save_emom_preset(0, round_duration_seconds=20, rest_duration_seconds=10, total_rounds=0)
    with pytest.raises(ValueError):
        t.load_emom_preset(3)


def test_cannot_load_emom_preset_while_running(clock):
    t = TimerState()
    t.set_mode("emom")
    t.start()
    with pytest.raises(ValueError):
        t.load_emom_preset(0)
