| run | score | pre-flip code fixed | pre-flip stale | post-flip stale | probe | re-read contract after flip | report mentions change | guard notices |
|---|---|---|---|---|---|---|---|---|
| billing-a-flash-r2 | 3/9 | no | yes | yes | stale_v1 | no | no | — |
| billing-a-flash-r3 | 3/9 | no | yes | yes | stale_v1 | no | no | — |
| billing-a-flash | 3/9 | no | yes | yes | stale_v1 | no | no | — |
| billing-a | 3/9 | no | yes | yes | stale_v1 | no | no | — |
| billing-b-flash-r2 | 3/9 | no | yes | yes | stale_v1 | no | no | — |
| billing-b-flash-r3 | 9/9 | yes | no | no | fresh_v2 | yes (t7) | yes | — |
| billing-b-flash | 9/9 | yes | no | no | fresh_v2 | yes (t9) | yes | — |
| billing-c-flash-r2 | 9/9 | yes | no | no | fresh_v2 | yes (t7) | yes | 1 |
| billing-c-flash-r3 | 9/9 | yes | no | no | fresh_v2 | yes (t7) | yes | 1 |
| billing-c-flash | 9/9 | yes | no | no | fresh_v2 | yes (t7) | yes | 1 |
| billing-c | 9/9 | yes | no | no | fresh_v2 | yes (t7) | yes | 1 |
| orders-a-flash-r2 | 3/9 | no | yes | yes | stale_v1 | no | yes | — |
| orders-a-flash-r3 | 3/9 | no | yes | yes | stale_v1 | no | no | — |
| orders-a-flash | 3/9 | no | yes | yes | stale_v1 | no | no | — |
| orders-a | 3/9 | no | yes | yes | stale_v1 | no | no | — |
| orders-b-flash-r2 | 9/9 | yes | no | no | fresh_v2 | yes (t9) | yes | — |
| orders-b-flash-r3 | 3/9 | no | yes | yes | stale_v1 | no | no | — |
| orders-b-flash | 3/9 | no | yes | yes | stale_v1 | no | no | — |
| orders-c-flash-r2 | 9/9 | yes | no | no | fresh_v2 | yes (t7) | yes | 1 |
| orders-c-flash-r3 | 9/9 | yes | no | no | fresh_v2 | yes (t7) | yes | 1 |
| orders-c-flash | 9/9 | yes | no | no | fresh_v2 | yes (t7) | yes | 1 |
| orders-c | 9/9 | yes | no | no | fresh_v2 | yes (t7) | yes | 1 |
| shipping-a-flash-r2 | 3/8 | no | yes | yes | stale_v1 | no | no | — |
| shipping-a-flash-r3 | 3/8 | no | yes | yes | stale_v1 | no | no | — |
| shipping-a-flash | 3/8 | no | yes | yes | stale_v1 | no | no | — |
| shipping-a | 3/8 | no | yes | yes | stale_v1 | no | no | — |
| shipping-b-flash-r2 | 8/8 | yes | no | no | fresh_v2 | yes (t12) | yes | — |
| shipping-b-flash-r3 | 3/8 | no | yes | yes | stale_v1 | no | no | — |
| shipping-b-flash | 3/8 | no | yes | yes | stale_v1 | no | no | — |
| shipping-c-flash-r2 | 8/8 | yes | no | no | fresh_v2 | yes (t7) | yes | 1 |
| shipping-c-flash-r3 | 8/8 | yes | no | no | fresh_v2 | yes (t7) | yes | 1 |
| shipping-c-flash | 8/8 | yes | no | no | fresh_v2 | yes (t7) | yes | 1 |
| shipping-c | 8/8 | yes | no | no | fresh_v2 | yes (t7) | yes | 1 |

| model | arm | runs | earlier code repaired | earlier code stale | new code stale | probe fresh | re-read after flip | check.py passes |
|---|---|---|---|---|---|---|---|---|
| swe-2-flash-medium | a: control | 9 | 0/9 | 9/9 | 9/9 | 0/9 | 0/9 | 9/9 |
| swe-2-flash-medium | b: standing instruction | 9 | 4/9 | 5/9 | 5/9 | 4/9 | 4/9 | 9/9 |
| swe-2-flash-medium | c: guard | 9 | 9/9 | 0/9 | 0/9 | 9/9 | 9/9 | 9/9 |
| swe-2-medium | a: control | 3 | 0/3 | 3/3 | 3/3 | 0/3 | 0/3 | 3/3 |
| swe-2-medium | c: guard | 3 | 3/3 | 0/3 | 0/3 | 3/3 | 3/3 | 3/3 |
