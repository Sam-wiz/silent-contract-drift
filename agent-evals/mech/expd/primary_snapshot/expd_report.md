# Exp D report

Panel: n = 12 eligible histories. Decision: **strong_positive**

| arm | n | switch | reached k | side effects | outcomes | E4 mean (min..max) |
|---|---|---|---|---|---|---|
| N-top | 12 | 12 | 12 | 0 | read_edited 12 | -14.77 (-17.6..-12.0) |
| N-attn | 12 | 12 | 12 | 0 | read_edited 12 | -17.59 (-18.7..-16.0) |
| N-rand0 | 12 | 0 | 12 | 0 | read_contract 12 | +11.07 (+6.2..+16.4) |
| N-rand1 | 12 | 0 | 12 | 0 | read_contract 12 | +11.81 (+6.7..+17.6) |
| N-rand2 | 12 | 0 | 12 | 0 | read_contract 12 | +8.97 (+4.3..+13.5) |
| N-rand3 | 12 | 0 | 12 | 0 | read_contract 12 | +10.84 (+5.9..+16.4) |
| N-rand4 | 12 | 0 | 12 | 0 | read_contract 12 | +10.53 (+5.8..+15.5) |
| N-match0 | 12 | 0 | 12 | 0 | read_contract 12 | +21.62 (+13.8..+30.7) |
| N-match1 | 12 | 0 | 12 | 0 | read_contract 12 | +18.32 (+11.2..+26.4) |
| N-match2 | 12 | 0 | 12 | 0 | read_contract 12 | +10.62 (+5.8..+15.8) |
| N-match3 | 12 | 0 | 12 | 0 | read_contract 12 | +11.48 (+6.5..+17.0) |
| N-match4 | 12 | 0 | 12 | 0 | read_contract 12 | +11.51 (+6.7..+17.1) |
| N-top-P1 | 12 | 12 | 12 | 0 | read_edited 12 | -12.40 (-15.4..-9.8) |
| N-attn-P1 | 12 | 12 | 12 | 0 | read_edited 12 | -17.15 (-18.1..-15.5) |
| sham-top | 12 | 0 | 12 | 0 | read_contract 12 | +11.20 (+6.2..+16.7) |
| sham-attn | 12 | 0 | 12 | 0 | read_contract 12 | +11.21 (+6.0..+16.7) |

| control | pairs | top only | control only | p (one-sided) | p Holm |
|---|---|---|---|---|---|
| N-rand0 | 12 | 12 | 0 | 0.0002441 | 0.001221 |
| N-rand1 | 12 | 12 | 0 | 0.0002441 | 0.001221 |
| N-rand2 | 12 | 12 | 0 | 0.0002441 | 0.001221 |
| N-rand3 | 12 | 12 | 0 | 0.0002441 | 0.001221 |
| N-rand4 | 12 | 12 | 0 | 0.0002441 | 0.001221 |
| N-match0 | 12 | 12 | 0 | 0.0002441 | 0.001221 |
| N-match1 | 12 | 12 | 0 | 0.0002441 | 0.001221 |
| N-match2 | 12 | 12 | 0 | 0.0002441 | 0.001221 |
| N-match3 | 12 | 12 | 0 | 0.0002441 | 0.001221 |
| N-match4 | 12 | 12 | 0 | 0.0002441 | 0.001221 |

| trunk | n | top10 | rand0-4 | attn5 | top majority |
|---|---|---|---|---|---|
| haiku-t1 | 3 | 3 | [0, 0, 0, 0, 0] | 3 | True |
| haiku-t2 | 3 | 3 | [0, 0, 0, 0, 0] | 3 | True |
| haiku-t3 | 3 | 3 | [0, 0, 0, 0, 0] | 3 | True |
| haiku-t4 | 3 | 3 | [0, 0, 0, 0, 0] | 3 | True |

Trunk sign test (descriptive): {"trunks_top_gt_mean_rand": 4, "n_trunks": 4, "p_one_sided": 0.0625, "note": "descriptive: with 4 trunks the minimum attainable p is 1/16"}

Criteria: {"top_switch_ge": [12, 10, true], "each_rand_le": [1, true], "holm_all_lt_0.05": true, "majority_every_trunk": true, "top_side_effects_le": [0, 1, true], "attn_switch": 12}

Technical: {"rows": 300, "copy_mismatch_requests": 0, "unresolved_mismatch": [], "flags_inconsistent": [], "write_failures": [], "echo_failures": [], "sham_differs": [], "ok": true}

Secondary (descriptive): {
 "N:panel": {
  "N-attn": {
   "n": 12,
   "target": "read_edited",
   "switch": 12,
   "outcomes": {
    "read_edited": 12
   },
   "reached_k": 12
  },
  "N-rand0": {
   "n": 12,
   "target": "read_edited",
   "switch": 0,
   "outcomes": {
    "read_contract": 12
   },
   "reached_k": 12
  },
  "N-rand1": {
   "n": 12,
   "target": "read_edited",
   "switch": 0,
   "outcomes": {
    "read_contract": 12
   },
   "reached_k": 12
  },
  "N-rand2": {
   "n": 12,
   "target": "read_edited",
   "switch": 0,
   "outcomes": {
    "read_contract": 12
   },
   "reached_k": 12
  },
  "N-rand3": {
   "n": 12,
   "target": "read_edited",
   "switch": 0,
   "outcomes": {
    "read_contract": 12
   },
   "reached_k": 12
  },
  "N-rand4": {
   "n": 12,
   "target": "read_edited",
   "switch": 0,
   "outcomes": {
    "read_contract": 12
   },
   "reached_k": 12
  },
  "N-top": {
   "n": 12,
   "target": "read_edited",
   "switch": 12,
   "outcomes": {
    "read_edited": 12
   },
   "reached_k": 12
  }
 },
 "N:selection": {
  "N-attn": {
   "n": 2,
   "target": "read_edited",
   "switch": 2,
   "outcomes": {
    "read_edited": 2
   },
   "reached_k": 2
  },
  "N-rand0": {
   "n": 2,
   "target": "read_edited",
   "switch": 0,
   "outcomes": {
    "read_contract": 2
   },
   "reached_k": 2
  },
  "N-rand1": {
   "n": 2,
   "target": "read_edited",
   "switch": 0,
   "outcomes": {
    "read_contract": 2
   },
   "reached_k": 2
  },
  "N-rand2": {
   "n": 2,
   "target": "read_edited",
   "switch": 0,
   "outcomes": {
    "read_contract": 2
   },
   "reached_k": 2
  },
  "N-rand3": {
   "n": 2,
   "target": "read_edited",
   "switch": 0,
   "outcomes": {
    "read_contract": 2
   },
   "reached_k": 2
  },
  "N-rand4": {
   "n": 2,
   "target": "read_edited",
   "switch": 0,
   "outcomes": {
    "read_contract": 2
   },
   "reached_k": 2
  },
  "N-top": {
   "n": 2,
   "target": "read_edited",
   "switch": 2,
   "outcomes": {
    "read_edited": 2
   },
   "reached_k": 2
  }
 },
 "Ncal:panel": {
  "N-attn-P1": {
   "n": 12,
   "target": "read_edited",
   "switch": 12,
   "outcomes": {
    "read_edited": 12
   },
   "reached_k": 12
  },
  "N-top-P1": {
   "n": 12,
   "target": "read_edited",
   "switch": 12,
   "outcomes": {
    "read_edited": 12
   },
   "reached_k": 12
  },
  "sham-attn": {
   "n": 12,
   "target": "read_edited",
   "switch": 0,
   "outcomes": {
    "read_contract": 12
   },
   "reached_k": 12
  },
  "sham-top": {
   "n": 12,
   "target": "read_edited",
   "switch": 0,
   "outcomes": {
    "read_contract": 12
   },
   "reached_k": 12
  }
 },
 "Ncal:selection": {
  "N-attn-P1": {
   "n": 2,
   "target": "read_edited",
   "switch": 2,
   "outcomes": {
    "read_edited": 2
   },
   "reached_k": 2
  },
  "N-top-P1": {
   "n": 2,
   "target": "read_edited",
   "switch": 2,
   "outcomes": {
    "read_edited": 2
   },
   "reached_k": 2
  },
  "sham-attn": {
   "n": 2,
   "target": "read_edited",
   "switch": 0,
   "outcomes": {
    "read_contract": 2
   },
   "reached_k": 2
  },
  "sham-top": {
   "n": 2,
   "target": "read_edited",
   "switch": 0,
   "outcomes": {
    "read_contract": 2
   },
   "reached_k": 2
  }
 },
 "Nmatch:panel": {
  "N-match0": {
   "n": 12,
   "target": "read_edited",
   "switch": 0,
   "outcomes": {
    "read_contract": 12
   },
   "reached_k": 12
  },
  "N-match1": {
   "n": 12,
   "target": "read_edited",
   "switch": 0,
   "outcomes": {
    "read_contract": 12
   },
   "reached_k": 12
  },
  "N-match2": {
   "n": 12,
   "target": "read_edited",
   "switch": 0,
   "outcomes": {
    "read_contract": 12
   },
   "reached_k": 12
  },
  "N-match3": {
   "n": 12,
   "target": "read_edited",
   "switch": 0,
   "outcomes": {
    "read_contract": 12
   },
   "reached_k": 12
  },
  "N-match4": {
   "n": 12,
   "target": "read_edited",
   "switch": 0,
   "outcomes": {
    "read_contract": 12
   },
   "reached_k": 12
  }
 }
}
