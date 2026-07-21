import pytest

from app.hr_zones import HrZoneConfig


def test_defaults_produce_expected_zones():
    z = HrZoneConfig()
    assert z.zone_for(90) == "blue"
    assert z.zone_for(110) == "green"
    assert z.zone_for(140) == "yellow"
    assert z.zone_for(170) == "red"


def test_none_bpm_has_no_zone():
    z = HrZoneConfig()
    assert z.zone_for(None) is None


def test_boundaries_are_inclusive_on_the_higher_zone():
    z = HrZoneConfig()
    assert z.zone_for(z.blue_max) == "green"
    assert z.zone_for(z.green_max) == "yellow"
    assert z.zone_for(z.yellow_max) == "red"
    assert z.zone_for(z.blue_max - 1) == "blue"


def test_set_thresholds_updates_zone_boundaries():
    z = HrZoneConfig()
    z.set_thresholds(blue_max=90, green_max=120, yellow_max=150)
    assert z.zone_for(85) == "blue"
    assert z.zone_for(100) == "green"
    assert z.zone_for(130) == "yellow"
    assert z.zone_for(160) == "red"
    assert z.snapshot() == {"blue_max": 90, "green_max": 120, "yellow_max": 150}


def test_set_thresholds_rejects_non_increasing_values():
    z = HrZoneConfig()
    with pytest.raises(ValueError):
        z.set_thresholds(blue_max=100, green_max=100, yellow_max=150)
    with pytest.raises(ValueError):
        z.set_thresholds(blue_max=150, green_max=120, yellow_max=100)


def test_set_thresholds_rejects_non_positive_blue_max():
    z = HrZoneConfig()
    with pytest.raises(ValueError):
        z.set_thresholds(blue_max=0, green_max=120, yellow_max=150)
    with pytest.raises(ValueError):
        z.set_thresholds(blue_max=-10, green_max=120, yellow_max=150)
