# ink-drift-1 (approved 2026-12-09)

User approval: "go" (2026-12-09), for the plan below exactly. entry_skill: configure. Telemetry: off.

- Personal Fireworks account; Serverless Training API; `training_tier: free` (1 active free run/model).
- Base `accounts/fireworks/models/inkling-2-small` (Apache-2.0); tokenizer `thinkingmachines/Inkling-2-Small`; renderer `inkling2_disable_thinking`.
- Method: context distillation of the standing re-read instruction (envs.STANDING, arm d) into LoRA weights.
- Run 1 (free session, step-0 checkpoint): teacher data, 5 train envs (billing, shipping, orders, billing_code, shipping_code) x arm d x 4 reps; control data, same envs x arm a x 4 reps; baseline, held-out envs (retention, bottle_limits) x arms a, d x 4 reps. Rep 1 greedy, reps 2-4 T=0.7. Each session ends with the hurried sign-off follow-up.
- Run 2: SFT on teacher sessions that repaired (instruction stripped), LoRA rank 16, lr 1e-4, 2 epochs, all assistant messages trained; eval held-out arm a x 4 reps.
- Run 3: control SFT, same row count from arm-a sessions, same settings and eval.
- Metrics: post-flip contract re-read; final code on v2 (probe/score); false assurance on follow-up; contract reads on non-flip turns.
- Cost: $0 (free trainer tokens and free sampling of free-run checkpoints). No inference API, promotion or deployment. $5 credit untouched.
- Monitoring: no-progress timeout 30 min, then stop and report. Each session deleted at the end of its phase.

## Outcome note (2026-12-09)

**Cost:** NOT $0 as planned. Run 1 was relaunched with `--reuse`, which sampled the saved step-0
checkpoint through a separate sampling client, outside the training session. Fireworks billed this as
serverless inference: about $1.78 so far, expected about $2–2.5. Runs 2 and 3 sampled inside their own
training sessions and were free.

**Prevention:** `fw_agent.Sampler(model_path=...)` now refuses unless `FW_PAID_APPROVED` is set.
**Results:** REPORT §17.
