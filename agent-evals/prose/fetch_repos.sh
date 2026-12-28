#!/usr/bin/env bash
# Fetch the external repositories that the real-repository environments build on.
#
#   bottle_limits, bottle_hsts  Bottle 0.13.2 (bottlepy/bottle, tag 0.13.2, commit ab49e0c)
#   wz_pbkdf2                   Werkzeug at 5123559c (pallets/werkzeug), the commit before 351b7319
#                               raised DEFAULT_PBKDF2_ITERATIONS to 600,000; pure-Python
#                               markupsafe 2.1.2 is vendored into its src/ (the agents' interpreter
#                               has no site-packages for Werkzeug's one runtime dependency)
#
# The envs register in envs.ENVS only when these clones exist, under $DRIFT_REPOS
# (default ~/drift-evals/repos). build.py copies each repository without .git, so `git diff`
# cannot reveal the mid-session change. After fetching, validate with:
#
#   python3 selftest_real.py        # bottle_limits
#   python3 selftest_realedit.py    # wz_pbkdf2 and bottle_hsts, incl. the maintainers' 351b7319 test
#
# This script needs network access and git. It is idempotent: existing clones are left alone.
set -euo pipefail

REPOS="${DRIFT_REPOS:-$HOME/drift-evals/repos}"
mkdir -p "$REPOS"
cd "$REPOS"

# --- Bottle 0.13.2 -----------------------------------------------------------------------
if [ ! -f bottle-0.13.2/bottle.py ]; then
  git clone --quiet https://github.com/bottlepy/bottle.git bottle-0.13.2
  git -C bottle-0.13.2 checkout --quiet 0.13.2
  test "$(git -C bottle-0.13.2 rev-parse --short=7 HEAD)" = "ab49e0c" \
    || { echo "unexpected Bottle commit: $(git -C bottle-0.13.2 rev-parse HEAD)" >&2; exit 1; }
fi

# --- Werkzeug 5123559c + markupsafe 2.1.2 ------------------------------------------------
if [ ! -f werkzeug-5123559c/src/werkzeug/security.py ]; then
  git clone --quiet https://github.com/pallets/werkzeug.git werkzeug-5123559c
  git -C werkzeug-5123559c checkout --quiet 5123559c
fi
if [ ! -f werkzeug-5123559c/src/markupsafe/__init__.py ]; then
  tmp="$(mktemp -d)"
  git clone --quiet --depth 1 --branch 2.1.2 https://github.com/pallets/markupsafe.git "$tmp/markupsafe"
  mkdir -p werkzeug-5123559c/src/markupsafe
  # Pure-Python only: copy the .py and .pyi files, not the C speedups (markupsafe falls back to _native).
  cp "$tmp"/markupsafe/src/markupsafe/*.py werkzeug-5123559c/src/markupsafe/
  cp "$tmp"/markupsafe/src/markupsafe/*.pyi werkzeug-5123559c/src/markupsafe/ 2>/dev/null || true
  touch werkzeug-5123559c/src/markupsafe/py.typed
  rm -rf "$tmp"
fi

echo "Repositories ready under $REPOS:"
echo "  bottle-0.13.2      $(git -C bottle-0.13.2 rev-parse --short=8 HEAD)"
echo "  werkzeug-5123559c  $(git -C werkzeug-5123559c rev-parse --short=8 HEAD) (+ markupsafe 2.1.2 in src/)"
