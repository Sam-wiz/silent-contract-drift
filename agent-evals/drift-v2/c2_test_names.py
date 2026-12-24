"""C2_AMENDMENT_01 §4 run-name guard test. Prints `ok` or exits non-zero."""
import c2_envs

for bad in ("c2feas-billing-g-sonnet", "billingx-1", "billing"):
    try:
        c2_envs.check_run_name(bad)
    except SystemExit:
        continue
    raise SystemExit(f"guard accepted {bad!r}")
for good, env in (("billing-c2-x", "billing"), ("billing_static-c2-x", "billing_static"),
                  ("billing_sham-c2-x", "billing_sham"), ("c2conflict_up-c2-x", "c2conflict_up")):
    assert c2_envs.check_run_name(good) == env, good
print("ok")
