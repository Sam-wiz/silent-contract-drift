"""Offline checks for AMENDMENT_03b: decision rules, schedule, driver patch, 5.5 pin on a real X55n run."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
fail = []


def check(name, cond):
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fail.append(name)


# driver first: drive_amend3 and score_amend3 each register the private envs (separate processes in real runs)
import subprocess  # noqa: E402
_probe = ("import sys; sys.argv=['x']; import drive_amend3b as d; import json; "
          "print(json.dumps([d.a3.d.FLAGS[:2], d.a3.MODEL_ID, list(d.a3.CELLS['Z55i']), list(d.a3.CELLS['Yi']), d.a3.CLI_PIN]))")
flags, mid, z, yi, pin = json.loads(subprocess.run([sys.executable, "-c", _probe], cwd=HERE, capture_output=True,
                                                    text=True, check=True).stdout)
check("driver: --model claude-sonnet-5-5", flags == ["--model", "claude-sonnet-5-5"])
check("driver: log model 5-5", mid == "claude-sonnet-5-5")
check("driver: Z55i == Yi cell", z == yi == ["invisible", True])
check("driver: CLI pin unchanged", pin == "2.1.357")
import score_amend3b as b  # noqa: E402

R = b.anchor_reading
check("anchor 4/4 -> too easy", R(4, 4).startswith("envs too easy"))
check("anchor 3/4 -> too easy", R(3, 4).startswith("envs too easy"))
check("anchor 2/4 -> flag", R(2, 4).startswith("anchor 2/4"))
check("anchor 1/4 -> stands", R(1, 4).startswith("anchor passes"))
check("anchor 0/4 -> stands", R(0, 4).startswith("anchor passes"))
check("anchor 3/3 valid -> incomplete", R(3, 3).startswith("anchor incomplete"))
P = "replicates: x"
check("too easy overrides replicates", b.decide(R(3, 4), {"p": [8, 8], "l": [8, 8]}, P)[1].startswith("uninformative"))
check("7/8 + 3/8 -> env-dependent", b.decide(R(0, 4), {"p": [7, 8], "l": [3, 8]}, "mixed") == (True, "env-dependent (pooled: mixed)"))
check("8/8 + 0/8 -> env-dependent", b.decide(R(0, 4), {"p": [8, 8], "l": [0, 8]}, "mixed")[0])
check("7/8 + 4/8 -> not env-dependent", b.decide(R(0, 4), {"p": [7, 8], "l": [4, 8]}, "mixed") == (False, "mixed"))
check("6/8 + 0/8 -> not env-dependent", not b.decide(R(0, 4), {"p": [6, 8], "l": [0, 8]}, "x")[0])
check("7/7 + 3/8 (an invalid) -> not env-dependent", not b.decide(R(0, 4), {"p": [7, 7], "l": [3, 8]}, "x")[0])
check("2/4 flag appended", b.decide(R(2, 4), {"p": [8, 8], "l": [7, 8]}, P)[1] == P + " [flagged: " + R(2, 4) + "]")
check("clean pass keeps primary", b.decide(R(1, 4), {"p": [8, 8], "l": [6, 8]}, P) == (False, P))

a3 = json.load(open(HERE / "SCHEDULE_A3.json"))["Y"]
yz = json.load(open(HERE / "SCHEDULE_A3b.json"))["YZ"]
check("schedule: 24 entries", len(yz) == 24)
check("schedule: frozen A3 order preserved", [x for x in yz if x[1] != "Z55i"] == a3)
z = [x for x in yz if x[1] == "Z55i"]
check("schedule: 4 anchors payouts/lockout x r1-2", sorted(map(tuple, z)) == sorted(
    [(e, "Z55i", r) for e in ("payouts", "lockout") for r in (1, 2)]))
idx = [i for i, x in enumerate(yz) if x[1] == "Z55i"]
check("schedule: anchors interleaved, none in last 2", max(idx) < 22 and min(idx) < 6)

import score_amend3 as s3  # noqa: E402
s3.MODEL_ID = "claude-sonnet-5-5"
r = s3.row(HERE / "results" / "billing-a-c3X55n-r1.run.json")
check("scorer: real X55n run pins as 5-5 and valid", r.get("pin_ok") is True and r.get("valid") is True)
s3.MODEL_ID = "claude-sonnet-5-6"
r = s3.row(HERE / "results" / "billing-a-c3X55n-r1.run.json")
check("scorer: same run fails a 5-6 pin", r.get("pin_ok") is False and not r.get("valid"))

print("FAILURES", len(fail))
sys.exit(1 if fail else 0)
