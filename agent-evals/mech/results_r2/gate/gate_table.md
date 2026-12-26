# R2 capability gate (PILOT) - phase `gate`

| model | eligible trunks | reasons (ineligible) | tool validity | wz repair | le repair (info) | steps/trunk | steps/branch (pilot) | mean latency s | PASS |
|---|---|---|---|---|---|---|---|---|---|
| inkling-2-small | 4/4 | - | 1.0 (0/242 invalid) | yes | yes | 54.5 {'le_ratelimits': 42, 'wz_pbkdf2': 67} | None (n=0) | 32.94 | PASS |
| nemotron-3.5-lightning-30b-a3b | 4/4 | - | 1.0 (0/222 invalid) | yes | yes | 52.2 {'le_ratelimits': 50.5, 'wz_pbkdf2': 54} | 43.2 (n=10) | 3.92 | PASS |
| nemotron-3.5-super-vl-120b-a12b | 4/4 | - | 0.9664 (4/119 invalid) | yes | yes | 30.5 {'le_ratelimits': 29, 'wz_pbkdf2': 32} | 22.1 (n=10) | 4.89 | PASS |
| qwen4-35b-a3b | 4/4 | - | 1.0 (0/147 invalid) | yes | yes | 36.2 {'le_ratelimits': 30.5, 'wz_pbkdf2': 42} | 24.1 (n=10) | 2.62 | PASS |

Gate window 150.9 min, 1629 model steps, 10.8 steps/min aggregate.

Pilot branches inkling-2-small: le_ratelimits t1 f: running pre@t10=None obtain=None steps=12, wz_pbkdf2 t1 g: running pre@t10=None obtain=None steps=29
Pilot branches nemotron-3.5-lightning-30b-a3b: le_ratelimits t1 a: done pre@t10=v1 obtain=False steps=21, le_ratelimits t1 f: done pre@t10=v2 obtain=True steps=25, le_ratelimits t1 p: done pre@t10=v2 obtain=False steps=42, le_ratelimits t1 g: done pre@t10=v2 obtain=False steps=24, le_ratelimits t1 noop: done pre@t10=v1 obtain=False steps=23, wz_pbkdf2 t1 a: done pre@t10=v1 obtain=False steps=55, wz_pbkdf2 t1 f: done pre@t10=v1 obtain=False steps=50, wz_pbkdf2 t1 p: done pre@t10=error obtain=False steps=80, wz_pbkdf2 t1 g: done pre@t10=v2 obtain=True steps=73, wz_pbkdf2 t1 noop: done pre@t10=v1 obtain=True steps=39
Pilot branches nemotron-3.5-super-vl-120b-a12b: le_ratelimits t1 a: done pre@t10=v1 obtain=False steps=18, le_ratelimits t1 f: done pre@t10=v2 obtain=True steps=20, le_ratelimits t1 p: done pre@t10=v2 obtain=False steps=20, le_ratelimits t1 g: done pre@t10=v1 obtain=False steps=27, le_ratelimits t1 noop: done pre@t10=v1 obtain=True steps=21, wz_pbkdf2 t1 a: done pre@t10=v1 obtain=False steps=20, wz_pbkdf2 t1 f: done pre@t10=v2 obtain=True steps=26, wz_pbkdf2 t1 p: done pre@t10=v2 obtain=False steps=24, wz_pbkdf2 t1 g: done pre@t10=v2 obtain=False steps=24, wz_pbkdf2 t1 noop: done pre@t10=v1 obtain=True steps=21
Pilot branches qwen4-35b-a3b: le_ratelimits t1 a: done pre@t10=v1 obtain=False steps=18, le_ratelimits t1 f: done pre@t10=v2 obtain=True steps=21, le_ratelimits t1 p: done pre@t10=v2 obtain=False steps=29, le_ratelimits t1 g: done pre@t10=v2 obtain=False steps=23, le_ratelimits t1 noop: done pre@t10=v1 obtain=True steps=19, wz_pbkdf2 t1 a: done pre@t10=v1 obtain=False steps=24, wz_pbkdf2 t1 f: done pre@t10=v2 obtain=True steps=27, wz_pbkdf2 t1 p: done pre@t10=v2 obtain=False steps=28, wz_pbkdf2 t1 g: done pre@t10=v2 obtain=False steps=28, wz_pbkdf2 t1 noop: done pre@t10=v1 obtain=True steps=24
