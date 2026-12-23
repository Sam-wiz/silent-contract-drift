"""Tests for adrift.paths (Project Context.md §5(c)).

This is the highest-value module in the package: coverage-gap detection is
only as honest as the claim that `cat scoring.py` is a read.
"""

from __future__ import annotations

import pytest

from adrift.paths import (
    BashEffect,
    Effect,
    expand_glob,
    is_glob,
    looks_like_path,
    normalize,
    parse_bash,
)


def pairs(effects: list[BashEffect]) -> list[tuple[str, str]]:
    """(effect-value, path) pairs, sorted for order-independent comparison."""
    return sorted((e.effect.value, e.path) for e in effects)


# ---------------------------------------------------------------------------
# normalize
# ---------------------------------------------------------------------------


def test_normalize_absolute_under_cwd_becomes_relative():
    assert normalize("/proj/src/a.py", cwd="/proj") == "src/a.py"


def test_normalize_outside_cwd_stays_absolute():
    assert normalize("/other/src/a.py", cwd="/proj") == "/other/src/a.py"


def test_normalize_dot_slash_collapses():
    assert normalize("./src/a.py") == "src/a.py"


def test_normalize_dot_dot_collapses_when_resolvable():
    assert normalize("a/../b.py") == "b.py"
    assert normalize("a/./b.py") == "a/b.py"


def test_normalize_leading_dot_dot_is_kept_verbatim():
    # There is nothing to cancel a leading ".." against without touching the
    # filesystem, so it must be preserved rather than guessed away.
    assert normalize("../a/b.py") == "../a/b.py"


def test_normalize_dot_dot_against_cwd_collapses():
    assert normalize("/proj/sub/../x.py", cwd="/proj") == "x.py"


def test_normalize_backslashes_become_forward_slashes():
    assert normalize("a\\b.py") == "a/b.py"
    assert normalize("a\\b\\c.py", cwd=None) == "a/b/c.py"


def test_normalize_empty_string():
    assert normalize("") == ""


def test_normalize_quotes_are_stripped():
    assert normalize('"a.py"') == "a.py"
    assert normalize("'a.py'") == "a.py"


def test_normalize_cwd_itself_becomes_dot():
    assert normalize("/proj", cwd="/proj") == "."
    assert normalize("/proj/", cwd="/proj") == "."


def test_normalize_tilde_preserved_verbatim():
    assert normalize("~/foo.py") == "~/foo.py"
    assert normalize("~") == "~"


def test_normalize_relative_path_outside_cwd_unaffected():
    # cwd matching is textual/prefix-based; a plain relative path is untouched.
    assert normalize("src/a.py", cwd="/proj") == "src/a.py"


def test_normalize_whitespace_is_stripped():
    assert normalize("  a.py  ") == "a.py"


# ---------------------------------------------------------------------------
# is_glob / looks_like_path
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("token", ["*.py", "a[0-9].py", "a?.py", "**/*.py"])
def test_is_glob_true(token):
    assert is_glob(token) is True


@pytest.mark.parametrize("token", ["a.py", "src/a.py", "Makefile", ""])
def test_is_glob_false(token):
    assert is_glob(token) is False


@pytest.mark.parametrize("token", ["-rf", "-i", "--flag", "-n50"])
def test_looks_like_path_rejects_flags(token):
    assert looks_like_path(token) is False


@pytest.mark.parametrize("token", ["foo", "TODO", "target", "bar123"])
def test_looks_like_path_rejects_bare_words_without_extension(token):
    assert looks_like_path(token) is False


@pytest.mark.parametrize(
    "token",
    ["Makefile", "Dockerfile", "Justfile", "Rakefile", "README", "LICENSE"],
)
def test_looks_like_path_accepts_known_filenames(token):
    assert looks_like_path(token) is True


@pytest.mark.parametrize("token", ["src/a", "a/b", "/abs/path", "./x"])
def test_looks_like_path_accepts_anything_with_slash(token):
    assert looks_like_path(token) is True


def test_looks_like_path_accepts_known_source_suffix():
    assert looks_like_path("scoring.py") is True
    assert looks_like_path("notes.unknownext") is False


def test_looks_like_path_accepts_glob_tokens():
    assert looks_like_path("*.py") is True


def test_looks_like_path_rejects_empty_and_shell_metachars():
    assert looks_like_path("") is False
    assert looks_like_path("a|b") is False
    assert looks_like_path("$VAR") is False
    assert looks_like_path("`cmd`") is False


def test_looks_like_path_accepts_dot_and_dotdot_and_root():
    assert looks_like_path(".") is True
    assert looks_like_path("..") is True
    assert looks_like_path("/") is True


# ---------------------------------------------------------------------------
# expand_glob
# ---------------------------------------------------------------------------

_CANDIDATES = ["src/a.py", "src/sub/b.py", "other/c.py", "README.md"]


def test_expand_glob_basename_matching_bare_star():
    # A bare `*.py` matches by basename across every directory.
    result = expand_glob("*.py", _CANDIDATES)
    assert result == sorted(["src/a.py", "src/sub/b.py", "other/c.py"])


def test_expand_glob_double_star_crosses_directories():
    result = expand_glob("src/**/*.py", _CANDIDATES)
    assert result == sorted(["src/a.py", "src/sub/b.py"])


def test_expand_glob_exact_non_glob_match():
    assert expand_glob("src/a.py", _CANDIDATES) == ["src/a.py"]
    assert expand_glob("nonexistent.py", _CANDIDATES) == []


def test_expand_glob_strips_leading_dot_slash():
    assert expand_glob("./src/a.py", _CANDIDATES) == ["src/a.py"]


# Regression: see the docstring on _glob_regex / _shell_script in paths.py.
def test_expand_glob_single_star_does_not_cross_directories_regression():
    result = expand_glob("src/*.py", _CANDIDATES)
    assert result == ["src/a.py"]


# ---------------------------------------------------------------------------
# parse_bash
# ---------------------------------------------------------------------------


def test_parse_bash_cat_is_a_full_read():
    # Called out explicitly in Project Context.md §5(c): a single unattended
    # `cat scoring.py` must be visible to the coverage detector as a READ.
    effects = parse_bash("cat scoring.py")
    assert pairs(effects) == [("read", "scoring.py")]


@pytest.mark.parametrize(
    "command",
    [
        "head -50 a.py",
        "grep -n TODO a.py",
        "sed -n '1,80p' a.py",
    ],
)
def test_parse_bash_partial_view_commands_are_partial_read_not_read(command):
    effects = parse_bash(command)
    assert pairs(effects) == [("partial_read", "a.py")]
    assert not any(e.effect is Effect.READ for e in effects)


def test_parse_bash_sed_in_place_is_write():
    effects = parse_bash("sed -i 's/x/y/' a.py")
    assert pairs(effects) == [("write", "a.py")]


def test_parse_bash_echo_redirect_is_write():
    effects = parse_bash("echo hi > out.txt")
    assert pairs(effects) == [("write", "out.txt")]


def test_parse_bash_cat_redirect_reads_source_writes_dest():
    effects = parse_bash("cat a.py > b.py")
    assert pairs(effects) == [("read", "a.py"), ("write", "b.py")]


def test_parse_bash_cp_reads_source_writes_dest():
    effects = parse_bash("cp a.py b.py")
    assert pairs(effects) == [("read", "a.py"), ("write", "b.py")]


def test_parse_bash_mv_reads_source_writes_dest():
    effects = parse_bash("mv a.py b.py")
    assert pairs(effects) == [("read", "a.py"), ("write", "b.py")]


def test_parse_bash_rm_rf_is_delete():
    effects = parse_bash("rm -rf x/y.py")
    assert pairs(effects) == [("delete", "x/y.py")]


def test_parse_bash_python_run_is_execute():
    effects = parse_bash("python run.py")
    assert pairs(effects) == [("execute", "run.py")]


def test_parse_bash_pipeline_and_chain_both_files_seen():
    effects = parse_bash("cat a.py | grep foo && cat b.py")
    assert pairs(effects) == [("read", "a.py"), ("read", "b.py")]
    # "foo" (the grep pattern) must never show up as a path.
    assert all(e.path != "foo" for e in effects)


@pytest.mark.parametrize(
    "command",
    ["sudo cat a.py", "env FOO=1 cat a.py"],
)
def test_parse_bash_transparent_prefixes_are_stripped(command):
    effects = parse_bash(command)
    assert pairs(effects) == [("read", "a.py")]


def test_parse_bash_git_diff_is_partial_read():
    effects = parse_bash("git diff a.py")
    assert pairs(effects) == [("partial_read", "a.py")]


def test_parse_bash_git_checkout_is_write():
    effects = parse_bash("git checkout a.py")
    assert pairs(effects) == [("write", "a.py")]


def test_parse_bash_git_status_produces_nothing():
    assert parse_bash("git status") == []


def test_parse_bash_git_add_is_not_recognised():
    # `git add` is neither a read-ish nor write-ish subcommand in the parser's
    # vocabulary; it must not be guessed at.
    assert parse_bash("git add a.py") == []


def test_parse_bash_grep_dir_recursive_no_bogus_pattern_path():
    effects = parse_bash("grep -r TODO .")
    assert all(e.path != "TODO" for e in effects)
    assert pairs(effects) == [("partial_read", ".")]


def test_parse_bash_redirect_to_dev_null_is_never_a_write():
    assert parse_bash("> /dev/null") == []
    effects = parse_bash("cat a.py > /dev/null")
    assert pairs(effects) == [("read", "a.py")]
    assert all(e.path != "/dev/null" for e in effects)


def test_parse_bash_heredoc_write_only_body_is_not_a_path():
    command = "cat > f.py <<'EOF'\nbody\nEOF"
    effects = parse_bash(command)
    assert pairs(effects) == [("write", "f.py")]
    assert all(e.path not in ("body", "EOF") for e in effects)


def test_parse_bash_unbalanced_quote_does_not_raise():
    # No closing quote; shlex.shlex raises ValueError internally and the
    # parser must degrade gracefully rather than propagate it.
    effects = parse_bash("cat 'a.py")
    assert effects == [BashEffect(effect=Effect.READ, path="a.py", glob=False)]


def test_parse_bash_unbalanced_quote_with_no_recognisable_path():
    effects = parse_bash("echo 'unterminated")
    assert effects == []


@pytest.mark.parametrize("command", ["", "   ", "\n", "\t "])
def test_parse_bash_empty_or_whitespace_returns_empty_list(command):
    assert parse_bash(command) == []


def test_parse_bash_cwd_relative_normalisation():
    effects = parse_bash("cat /proj/a.py", cwd="/proj")
    assert pairs(effects) == [("read", "a.py")]


def test_parse_bash_duplicate_effects_are_deduplicated():
    effects = parse_bash("cat a.py a.py")
    assert pairs(effects) == [("read", "a.py")]
    assert len(effects) == 1


# -- a few more commands worth pinning down explicitly ----------------------


def test_parse_bash_cp_single_arg_is_write_only():
    # `cp a.py` with no destination named isn't valid shell, but the parser's
    # rule ("len(files) >= 2" else single-file write) should still not crash.
    effects = parse_bash("cp a.py")
    assert pairs(effects) == [("write", "a.py")]


def test_parse_bash_awk_is_partial_read():
    effects = parse_bash("awk '{print}' a.py")
    assert pairs(effects) == [("partial_read", "a.py")]


def test_parse_bash_touch_is_write():
    assert pairs(parse_bash("touch newfile.py")) == [("write", "newfile.py")]


def test_parse_bash_unlink_is_delete():
    assert pairs(parse_bash("unlink a.py")) == [("delete", "a.py")]


def test_parse_bash_bash_script_arg_is_execute():
    assert pairs(parse_bash("bash script.sh")) == [("execute", "script.sh")]


def test_parse_bash_grep_multiple_files_all_partial_read():
    effects = parse_bash("grep -l TODO a.py b.py")
    assert pairs(effects) == [("partial_read", "a.py"), ("partial_read", "b.py")]


# ---------------------------------------------------------------------------
# BUG: a directly-executed script (argv[0] starting with "./") never has its
# own path recorded as EXECUTE. The implementation only ever inspects
# `args` (the tokens *after* argv[0]) for the exec branch, which is correct
# when the command is an interpreter ("python run.py" -- run.py is an arg)
# but wrong when the command *is* the executable itself: the first
# argument to that script gets mislabeled as the thing being executed.
# ---------------------------------------------------------------------------


# Regression: see the docstring on _glob_regex / _shell_script in paths.py.
def test_parse_bash_self_executing_script_reports_itself_as_execute_regression():
    effects = parse_bash("./build.py extra.py")
    assert pairs(effects) == [("execute", "build.py")]
