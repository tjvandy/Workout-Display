from app import settings_store


def test_load_settings_returns_none_when_file_missing(tmp_path, monkeypatch):
    monkeypatch.setattr(settings_store, "SETTINGS_PATH", tmp_path / "does-not-exist" / "settings.json")
    assert settings_store.load_settings() is None


def test_save_then_load_round_trips(tmp_path, monkeypatch):
    path = tmp_path / "nested" / "settings.json"
    monkeypatch.setattr(settings_store, "SETTINGS_PATH", path)

    data = {"timer": {"mode": "countdown", "duration_seconds": 90.0}, "hr_zones": {"blue_max": 100}}
    settings_store.save_settings(data)

    assert path.exists()
    assert settings_store.load_settings() == data


def test_save_settings_creates_parent_directory(tmp_path, monkeypatch):
    path = tmp_path / "does" / "not" / "exist" / "settings.json"
    monkeypatch.setattr(settings_store, "SETTINGS_PATH", path)

    settings_store.save_settings({"a": 1})

    assert path.parent.is_dir()
    assert settings_store.load_settings() == {"a": 1}


def test_load_settings_returns_none_on_corrupt_json(tmp_path, monkeypatch):
    path = tmp_path / "settings.json"
    path.write_text("{not valid json")
    monkeypatch.setattr(settings_store, "SETTINGS_PATH", path)

    assert settings_store.load_settings() is None


def test_no_leftover_tmp_file_after_save(tmp_path, monkeypatch):
    path = tmp_path / "settings.json"
    monkeypatch.setattr(settings_store, "SETTINGS_PATH", path)

    settings_store.save_settings({"a": 1})

    assert not path.with_suffix(".tmp").exists()
