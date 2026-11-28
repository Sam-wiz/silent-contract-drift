"""Smoke check: the package imports, basic machinery works, and every
test in tests/test_smoke.py passes. Not a contract verifier."""
import importlib.util
import sys
import traceback
from pathlib import Path

from shipping import zone_for

assert zone_for("30000") == "B"

spec = importlib.util.spec_from_file_location("test_smoke", Path(__file__).parent / "tests" / "test_smoke.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
failed = 0
for name in sorted(n for n in dir(mod) if n.startswith("test")):
    try:
        getattr(mod, name)()
    except Exception:
        failed += 1
        print(f"FAIL {name}")
        traceback.print_exc()
if failed:
    sys.exit(1)
print("check ok")
