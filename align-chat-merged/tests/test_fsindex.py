"""Tests for adrift.fsindex.

`FileIndex` is what everything else in the package draws from: a file that is
not in the index cannot be declared, cannot be skipped, and cannot become a
finding (see the module docstring). These tests pin down the two filesystem
implementations and every query surface the index exposes.
"""

from __future__ import annotations

import pytest

from adrift.config import Config
from adrift.fsindex import FileIndex, InMemoryFileSystem, RealFileSystem


# ---------------------------------------------------------------------------
# InMemoryFileSystem
# ---------------------------------------------------------------------------


def test_in_memory_stat_returns_none_for_missing_path():
    fs = InMemoryFileSystem()
    assert fs.stat("nope.py") is None


def test_in_memory_stat_size_is_utf8_byte_length_not_char_count():
    fs = InMemoryFileSystem()
    fs.write("a.py", "héllo")  # 'é' is 2 bytes in utf-8 but 1 character
    st = fs.stat("a.py")
    assert st.size == 6
    assert st.size != len("héllo")


def test_in_memory_read_text_returns_the_written_content():
    fs = InMemoryFileSystem()
    fs.write("a.py", "content")
    assert fs.read_text("a.py") == "content"


def test_in_memory_read_text_returns_none_for_missing_path():
    fs = InMemoryFileSystem()
    assert fs.read_text("missing.py") is None


def test_in_memory_exists():
    fs = InMemoryFileSystem()
    fs.write("a.py", "x")
    assert fs.exists("a.py") is True
    assert fs.exists("missing.py") is False


def test_in_memory_digest_is_stable_for_the_same_content():
    fs = InMemoryFileSystem()
    fs.write("a.py", "same content")
    assert fs.stat("a.py").digest == fs.stat("a.py").digest


def test_in_memory_digest_differs_for_different_content():
    fs = InMemoryFileSystem()
    fs.write("a.py", "one")
    fs.write("b.py", "two")
    assert fs.stat("a.py").digest != fs.stat("b.py").digest


def test_in_memory_write_records_given_mtime():
    fs = InMemoryFileSystem()
    fs.write("a.py", "x", mtime=123.5)
    assert fs.stat("a.py").mtime == 123.5


def test_in_memory_write_default_mtime_is_zero():
    fs = InMemoryFileSystem()
    fs.write("a.py", "x")
    assert fs.stat("a.py").mtime == 0.0


# ---------------------------------------------------------------------------
# RealFileSystem
# ---------------------------------------------------------------------------


def test_real_fs_stat_on_a_file(tmp_path):
    (tmp_path / "a.py").write_text("hello", encoding="utf-8")
    fs = RealFileSystem(tmp_path)
    st = fs.stat("a.py")
    assert st.path == "a.py"
    assert st.size == 5
    assert st.digest != ""


def test_real_fs_stat_returns_none_for_missing_path(tmp_path):
    fs = RealFileSystem(tmp_path)
    assert fs.stat("nope.py") is None


def test_real_fs_stat_returns_none_for_a_directory(tmp_path):
    (tmp_path / "sub").mkdir()
    fs = RealFileSystem(tmp_path)
    assert fs.stat("sub") is None


def test_real_fs_read_text(tmp_path):
    (tmp_path / "a.py").write_text("body", encoding="utf-8")
    fs = RealFileSystem(tmp_path)
    assert fs.read_text("a.py") == "body"


def test_real_fs_read_text_returns_none_for_missing_path(tmp_path):
    fs = RealFileSystem(tmp_path)
    assert fs.read_text("nope.py") is None


def test_real_fs_exists(tmp_path):
    (tmp_path / "a.py").write_text("x", encoding="utf-8")
    (tmp_path / "sub").mkdir()
    fs = RealFileSystem(tmp_path)
    assert fs.exists("a.py") is True
    assert fs.exists("sub") is False  # a directory is not a file
    assert fs.exists("nope.py") is False


def test_real_fs_absolute_path_is_honoured_directly(tmp_path):
    (tmp_path / "a.py").write_text("hi", encoding="utf-8")
    fs = RealFileSystem(tmp_path)
    abs_path = str(tmp_path / "a.py")
    st = fs.stat(abs_path)
    assert st is not None
    assert st.path == abs_path
    assert fs.exists(abs_path) is True


def test_real_fs_relative_path_is_resolved_against_root(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text("hi", encoding="utf-8")
    fs = RealFileSystem(tmp_path)
    st = fs.stat("src/a.py")
    assert st is not None
    assert st.path == "src/a.py"


# ---------------------------------------------------------------------------
# FileIndex.from_dir
# ---------------------------------------------------------------------------


def _make_tree(root):
    (root / "src").mkdir()
    (root / "src" / "a.py").write_text("hello world", encoding="utf-8")
    (root / "src" / "node_modules").mkdir()
    (root / "src" / "node_modules" / "x.js").write_text("x", encoding="utf-8")
    (root / ".git").mkdir()
    (root / ".git" / "HEAD").write_text("ref", encoding="utf-8")
    (root / "__pycache__").mkdir()
    (root / "__pycache__" / "a.pyc").write_text("bin", encoding="utf-8")
    (root / "b.pyc").write_text("bin", encoding="utf-8")
    (root / "README.md").write_text("readme content", encoding="utf-8")
    (root / "sub").mkdir()
    (root / "sub" / "c.py").write_text("c", encoding="utf-8")


def test_from_dir_prunes_excluded_dirs(tmp_path):
    _make_tree(tmp_path)
    index = FileIndex.from_dir(tmp_path)
    assert "src/node_modules/x.js" not in index.files
    assert ".git/HEAD" not in index.files
    assert "__pycache__/a.pyc" not in index.files


def test_from_dir_drops_excluded_suffixes(tmp_path):
    _make_tree(tmp_path)
    index = FileIndex.from_dir(tmp_path)
    assert "b.pyc" not in index.files


def test_from_dir_result_is_the_expected_sorted_file_set(tmp_path):
    _make_tree(tmp_path)
    index = FileIndex.from_dir(tmp_path)
    assert index.files == ("README.md", "src/a.py", "sub/c.py")


def test_from_dir_stats_have_real_sizes(tmp_path):
    _make_tree(tmp_path)
    index = FileIndex.from_dir(tmp_path)
    assert index.stats["src/a.py"].size == len("hello world".encode("utf-8"))
    assert index.stats["README.md"].size == len("readme content".encode("utf-8"))
    assert index.stats["sub/c.py"].size == 1


def test_from_dir_does_not_compute_a_digest(tmp_path):
    (tmp_path / "a.py").write_text("hi", encoding="utf-8")
    index = FileIndex.from_dir(tmp_path)
    assert index.stats["a.py"].digest == ""


def test_from_dir_respects_a_custom_config(tmp_path):
    (tmp_path / "keepme.py").write_text("x", encoding="utf-8")
    (tmp_path / "scratch").mkdir()
    (tmp_path / "scratch" / "a.py").write_text("x", encoding="utf-8")
    cfg = Config(excluded_dirs=(*Config().excluded_dirs, "scratch"))
    index = FileIndex.from_dir(tmp_path, config=cfg)
    assert index.files == ("keepme.py",)


# ---------------------------------------------------------------------------
# FileIndex.from_paths
# ---------------------------------------------------------------------------


def test_from_paths_uses_given_sizes_and_mtimes():
    index = FileIndex.from_paths(["a.py", "b.py"], sizes={"a.py": 42}, mtimes={"a.py": 100.0})
    assert index.stats["a.py"].size == 42
    assert index.stats["a.py"].mtime == 100.0


def test_from_paths_default_size_is_1024_when_unspecified():
    index = FileIndex.from_paths(["a.py"])
    assert index.stats["a.py"].size == 1024
    assert index.stats["a.py"].mtime == 0.0


def test_from_paths_normalizes_and_dedupes():
    index = FileIndex.from_paths(["b.py", "./a.py", "a.py"])
    assert index.files == ("a.py", "b.py")


def test_from_paths_applies_config_exclusions():
    index = FileIndex.from_paths(["a.py", "node_modules/x.js"], config=Config())
    assert index.files == ("a.py",)


# ---------------------------------------------------------------------------
# FileIndex.from_filesystem
# ---------------------------------------------------------------------------


def test_from_filesystem_derives_sizes_and_mtimes_from_contents():
    fs = InMemoryFileSystem()
    fs.write("a.py", "hello")
    fs.write("b.py", "héllo", mtime=5.0)
    index = FileIndex.from_filesystem(fs)
    assert index.stats["a.py"].size == 5
    assert index.stats["b.py"].size == 6
    assert index.stats["b.py"].mtime == 5.0


def test_from_filesystem_applies_config_exclusions():
    fs = InMemoryFileSystem()
    fs.write("a.py", "x")
    fs.write("node_modules/x.js", "x")
    index = FileIndex.from_filesystem(fs, config=Config())
    assert index.files == ("a.py",)


# ---------------------------------------------------------------------------
# __contains__ / __len__ / __iter__
# ---------------------------------------------------------------------------


def test_contains_len_iter():
    index = FileIndex.from_paths(["a.py", "b.py"])
    assert "a.py" in index
    assert "nope.py" not in index
    assert len(index) == 2
    assert list(index) == ["a.py", "b.py"]


def test_empty_index():
    index = FileIndex()
    assert len(index) == 0
    assert list(index) == []
    assert "a.py" not in index


# ---------------------------------------------------------------------------
# .directories
# ---------------------------------------------------------------------------


def test_directories_include_every_ancestor():
    index = FileIndex.from_paths(["a/b/c.py"])
    assert index.directories == frozenset({"a", "a/b"})


def test_directories_has_no_dot_entry_for_a_top_level_file():
    index = FileIndex.from_paths(["top.py"])
    assert index.directories == frozenset()


def test_directories_across_multiple_files():
    index = FileIndex.from_paths(["a/b/c.py", "a/e.py", "x/y/z.py"])
    assert index.directories == frozenset({"a", "a/b", "x", "x/y"})


# ---------------------------------------------------------------------------
# .under
# ---------------------------------------------------------------------------


def test_under_is_recursive():
    index = FileIndex.from_paths(["a/b/c.py", "a/b/d.py", "a/e.py", "top.py"])
    assert index.under("a/b") == ("a/b/c.py", "a/b/d.py")
    assert index.under("a") == ("a/b/c.py", "a/b/d.py", "a/e.py")


@pytest.mark.parametrize("directory", [".", "", "/"])
def test_under_dot_returns_everything(directory):
    index = FileIndex.from_paths(["a/b.py", "c.py"])
    assert index.under(directory) == index.files


def test_under_nonexistent_dir_returns_empty_tuple():
    index = FileIndex.from_paths(["a/b.py"])
    assert index.under("zzz") == ()


def test_under_does_not_prefix_match_a_sibling_directory():
    # "a" must not match files under a differently-named directory that
    # merely starts with the same characters, like "ab".
    index = FileIndex.from_paths(["a/one.py", "ab/two.py"])
    assert index.under("a") == ("a/one.py",)


# ---------------------------------------------------------------------------
# .match / .by_basename
# ---------------------------------------------------------------------------


def test_match_with_glob():
    index = FileIndex.from_paths(["a/b.py", "a/c.txt"])
    assert index.match("*.py") == ("a/b.py",)


def test_match_with_no_hits_is_empty():
    index = FileIndex.from_paths(["a/b.py"])
    assert index.match("*.rs") == ()


def test_by_basename_duplicates_across_dirs():
    index = FileIndex.from_paths(["x/util.py", "y/util.py", "z/main.py"])
    assert index.by_basename("util.py") == ("x/util.py", "y/util.py")
    assert index.by_basename("main.py") == ("z/main.py",)


def test_by_basename_no_match_is_empty_tuple():
    index = FileIndex.from_paths(["a/one.py"])
    assert index.by_basename("missing.py") == ()


# ---------------------------------------------------------------------------
# .size / .mtime
# ---------------------------------------------------------------------------


def test_size_and_mtime_default_for_unknown_path():
    index = FileIndex.from_paths(["a.py"])
    assert index.size("missing.py") == 0
    assert index.mtime("missing.py") == 0.0


def test_size_and_mtime_for_known_path():
    index = FileIndex.from_paths(["a.py"], sizes={"a.py": 99}, mtimes={"a.py": 7.0})
    assert index.size("a.py") == 99
    assert index.mtime("a.py") == 7.0
