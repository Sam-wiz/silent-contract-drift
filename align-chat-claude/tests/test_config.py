"""Tests for adrift.config (Project Context.md §6.3, §6.1)."""

from __future__ import annotations

import dataclasses
import json

import pytest

from adrift.config import Config


# ---------------------------------------------------------------------------
# defaults
# ---------------------------------------------------------------------------


def test_probes_enabled_defaults_to_false():
    # Probes are held back deliberately (Project Context.md §6.3): a fresh
    # Config must never generate/run/inject a probe unless someone opted in.
    cfg = Config()
    assert cfg.probes_enabled is False


def test_other_defaults():
    cfg = Config()
    assert cfg.injection_enabled is True
    assert cfg.max_scope_files == 200
    assert cfg.min_informative_bytes == 64
    assert cfg.quarantine_after_failures == 3
    assert cfg.seed == 0
    assert cfg.extra == {}


def test_config_is_frozen():
    cfg = Config()
    with pytest.raises(dataclasses.FrozenInstanceError):
        cfg.probes_enabled = True


# ---------------------------------------------------------------------------
# Config.load from disk
# ---------------------------------------------------------------------------


def test_load_reads_config_json_from_project_root(tmp_path):
    adrift_dir = tmp_path / ".adrift"
    adrift_dir.mkdir()
    (adrift_dir / "config.json").write_text(
        json.dumps({"probes_enabled": True, "seed": 42}), encoding="utf-8"
    )
    cfg = Config.load(project_root=tmp_path)
    assert cfg.probes_enabled is True
    assert cfg.seed == 42


def test_load_with_no_config_dir_returns_defaults(tmp_path):
    cfg = Config.load(project_root=tmp_path)
    assert cfg.probes_enabled is False
    assert cfg.seed == 0


def test_load_with_malformed_json_does_not_raise(tmp_path):
    adrift_dir = tmp_path / ".adrift"
    adrift_dir.mkdir()
    (adrift_dir / "config.json").write_text("{not valid json!!!", encoding="utf-8")
    cfg = Config.load(project_root=tmp_path)
    # A missing or malformed config file is not an error: this tool must
    # never be the reason a session fails to start.
    assert cfg.probes_enabled is False
    assert cfg.seed == 0


def test_load_with_non_dict_json_is_ignored(tmp_path):
    adrift_dir = tmp_path / ".adrift"
    adrift_dir.mkdir()
    (adrift_dir / "config.json").write_text(json.dumps([1, 2, 3]), encoding="utf-8")
    cfg = Config.load(project_root=tmp_path)
    assert cfg.probes_enabled is False
    assert cfg.seed == 0


def test_load_project_root_none_skips_file(tmp_path, monkeypatch):
    # No project_root given: nothing on disk should be consulted.
    monkeypatch.delenv("ADRIFT_PROBES", raising=False)
    cfg = Config.load()
    assert cfg.probes_enabled is False


# ---------------------------------------------------------------------------
# env kill switches
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "value,expected",
    [
        ("1", True),
        ("true", True),
        ("True", True),
        ("yes", True),
        ("on", True),
        ("enabled", True),
        ("0", False),
        ("false", False),
        ("no", False),
        ("off", False),
        ("garbage", False),
    ],
)
def test_env_adrift_probes(monkeypatch, value, expected):
    monkeypatch.setenv("ADRIFT_PROBES", value)
    cfg = Config.load()
    assert cfg.probes_enabled is expected


@pytest.mark.parametrize(
    "value,expected",
    [
        ("1", True),
        ("on", True),
        ("0", False),
        ("off", False),
    ],
)
def test_env_adrift_inject(monkeypatch, value, expected):
    monkeypatch.setenv("ADRIFT_INJECT", value)
    cfg = Config.load()
    assert cfg.injection_enabled is expected


def test_env_adrift_seed(monkeypatch):
    monkeypatch.setenv("ADRIFT_SEED", "1234")
    cfg = Config.load()
    assert cfg.seed == 1234


def test_env_adrift_seed_negative(monkeypatch):
    monkeypatch.setenv("ADRIFT_SEED", "-7")
    cfg = Config.load()
    assert cfg.seed == -7


def test_env_adrift_seed_non_numeric_is_ignored(monkeypatch):
    monkeypatch.setenv("ADRIFT_SEED", "not-a-number")
    cfg = Config.load()
    assert cfg.seed == 0


def test_env_absent_leaves_defaults(monkeypatch):
    monkeypatch.delenv("ADRIFT_PROBES", raising=False)
    monkeypatch.delenv("ADRIFT_INJECT", raising=False)
    monkeypatch.delenv("ADRIFT_SEED", raising=False)
    cfg = Config.load()
    assert cfg.probes_enabled is False
    assert cfg.injection_enabled is True
    assert cfg.seed == 0


# ---------------------------------------------------------------------------
# precedence: kwargs beat env beat file
# ---------------------------------------------------------------------------


def test_precedence_env_beats_file(tmp_path, monkeypatch):
    adrift_dir = tmp_path / ".adrift"
    adrift_dir.mkdir()
    (adrift_dir / "config.json").write_text(
        json.dumps({"probes_enabled": False, "seed": 1}), encoding="utf-8"
    )
    monkeypatch.setenv("ADRIFT_PROBES", "on")
    monkeypatch.setenv("ADRIFT_SEED", "99")
    cfg = Config.load(project_root=tmp_path)
    assert cfg.probes_enabled is True
    assert cfg.seed == 99


def test_precedence_kwargs_beat_env(monkeypatch):
    monkeypatch.setenv("ADRIFT_PROBES", "on")
    cfg = Config.load(probes_enabled=False)
    assert cfg.probes_enabled is False


def test_precedence_kwargs_beat_file(tmp_path):
    adrift_dir = tmp_path / ".adrift"
    adrift_dir.mkdir()
    (adrift_dir / "config.json").write_text(
        json.dumps({"seed": 1}), encoding="utf-8"
    )
    cfg = Config.load(project_root=tmp_path, seed=777)
    assert cfg.seed == 777


def test_precedence_full_chain_kwargs_env_file(tmp_path, monkeypatch):
    adrift_dir = tmp_path / ".adrift"
    adrift_dir.mkdir()
    (adrift_dir / "config.json").write_text(
        json.dumps({"seed": 1, "max_scope_files": 10}), encoding="utf-8"
    )
    monkeypatch.setenv("ADRIFT_SEED", "2")
    cfg = Config.load(project_root=tmp_path, seed=3)
    # file said 1, env said 2, kwarg said 3 -> kwarg wins
    assert cfg.seed == 3
    # untouched-by-env-or-kwarg file value still applies
    assert cfg.max_scope_files == 10


# ---------------------------------------------------------------------------
# unknown keys -> .extra
# ---------------------------------------------------------------------------


def test_unknown_file_keys_land_in_extra(tmp_path):
    adrift_dir = tmp_path / ".adrift"
    adrift_dir.mkdir()
    (adrift_dir / "config.json").write_text(
        json.dumps({"totally_unknown_key": "value", "another": 5}), encoding="utf-8"
    )
    cfg = Config.load(project_root=tmp_path)
    assert cfg.extra == {"totally_unknown_key": "value", "another": 5}


def test_unknown_kwargs_land_in_extra():
    cfg = Config.load(some_future_flag=True)
    assert cfg.extra == {"some_future_flag": True}


def test_unknown_keys_accumulate_across_sources(tmp_path, monkeypatch):
    adrift_dir = tmp_path / ".adrift"
    adrift_dir.mkdir()
    (adrift_dir / "config.json").write_text(
        json.dumps({"from_file": 1}), encoding="utf-8"
    )
    cfg = Config.load(project_root=tmp_path, from_kwargs=2)
    assert cfg.extra == {"from_file": 1, "from_kwargs": 2}


def test_excluded_dirs_from_file_become_tuple(tmp_path):
    adrift_dir = tmp_path / ".adrift"
    adrift_dir.mkdir()
    (adrift_dir / "config.json").write_text(
        json.dumps({"excluded_dirs": ["foo", "bar"]}), encoding="utf-8"
    )
    cfg = Config.load(project_root=tmp_path)
    assert cfg.excluded_dirs == ("foo", "bar")
    assert isinstance(cfg.excluded_dirs, tuple)


# ---------------------------------------------------------------------------
# is_excluded
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "path",
    [
        "node_modules/left-pad/index.js",
        "src/node_modules/x.py",
        "a/.git/config",
        "__pycache__/mod.cpython-311.pyc",
        "src/__pycache__/mod.pyc",
        "build/out.py",
        "dist/bundle.js",
        "vendor/thing/main.go",
    ],
)
def test_is_excluded_dirs(path):
    cfg = Config()
    assert cfg.is_excluded(path) is True


def test_is_excluded_dotdir_when_not_at_string_start():
    # ".venv" as a *nested* excluded dir works correctly.
    cfg = Config()
    assert cfg.is_excluded("src/.venv/lib/foo.py") is True


@pytest.mark.parametrize(
    "path",
    [
        "foo.pyc",
        "src/foo.pyc",
        "image.png",
        "archive.tar.gz",
        "lib.so",
        "model.safetensors",
    ],
)
def test_is_excluded_suffixes(path):
    cfg = Config()
    assert cfg.is_excluded(path) is True


def test_is_excluded_package_lock_json():
    cfg = Config()
    assert cfg.is_excluded("package-lock.json") is True
    assert cfg.is_excluded("frontend/package-lock.json") is True


@pytest.mark.parametrize(
    "path",
    [
        "yarn.lock",
        "pnpm-lock.yaml",
        "poetry.lock",
        "uv.lock",
        "Cargo.lock",
        "go.sum",
        "nested/dir/.DS_Store",
    ],
)
def test_is_excluded_known_lockfile_names(path):
    cfg = Config()
    assert cfg.is_excluded(path) is True


@pytest.mark.parametrize(
    "path",
    [
        "src/.hidden",
        "src/.env",
        "a/b/.flake8",
        "a/b/.eslintrc",
    ],
)
def test_is_excluded_dotfiles(path):
    cfg = Config()
    assert cfg.is_excluded(path) is True


# ---------------------------------------------------------------------------
# BUG: is_excluded's `.lstrip("./")` strips leading dot/slash *characters*,
# not a "./" *prefix*. A path that itself starts with "." (a top-level
# dotfile/dotdir, e.g. ".git/HEAD", ".env", ".DS_Store", ".pytest_cache/x")
# has that leading dot silently eaten before any of the exclusion checks run,
# so the top-level form is NOT excluded even though the identical nested form
# (e.g. "src/.git/HEAD") is correctly excluded. See src/adrift/config.py:148.
# ---------------------------------------------------------------------------


# Regression: is_excluded once used lstrip("./"), which strips leading '.'
# and '/' characters rather than a "./" prefix, so a top-level dotfile lost
# its dot and sailed past the dotfile check. Fixed; this pins it.
@pytest.mark.parametrize(
    "path",
    [
        ".git/HEAD",
        ".DS_Store",
        ".env",
        ".flake8",
        ".pytest_cache/v/cache/lastfailed",
    ],
)
def test_is_excluded_top_level_dotdir_regression(path):
    cfg = Config()
    assert cfg.is_excluded(path) is True


def test_gitignore_is_deliberately_not_excluded():
    # .gitignore is a real, informative file; the dotfile rule carves out an
    # explicit exception for it (config.py line ~155).
    cfg = Config()
    assert cfg.is_excluded(".gitignore") is False
    assert cfg.is_excluded("nested/.gitignore") is False


def test_env_example_is_also_carved_out():
    cfg = Config()
    assert cfg.is_excluded(".env.example") is False


def test_nested_excluded_dir_anywhere_in_path():
    cfg = Config()
    assert cfg.is_excluded("a/b/c/node_modules/d/e.js") is True


@pytest.mark.parametrize(
    "path",
    [
        "src/adrift/config.py",
        "tests/test_config.py",
        "README.md",
        "a/b/c/normal_file.py",
        "pyproject.toml",
    ],
)
def test_is_excluded_false_for_normal_source_files(path):
    cfg = Config()
    assert cfg.is_excluded(path) is False
