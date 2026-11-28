# Review of Next Analysis.md

Reviewed `align-chat-RL/Next Analysis.md` in full on September 9, 2026, after completing the native GPT-5.5 study. This review checks its central decision-changing claims against primary sources; it is not a completed audit of every bibliography entry or every proposed prior-art search.

## Effect on the project

The new brief changes the question from measuring one planted-file failure to testing whether live, evidence-backed interventions improve constraint compliance. Our sixteen successful native cases are useful controls and a working test infrastructure. They do not validate or refute that broader intervention hypothesis. The original §9 build gate must not be treated as the sole research decision after this companion brief.

Capturing instructions immediately, recording their scope and filesystem versions, then checking at relevant actions and completion is a sensible experimental direction. Check deadlines should follow the instruction's semantics: a read required before an edit is due at that edit, while a request to inspect a directory before completion need not be declared violated after an arbitrary number of turns. Compaction remains a secondary checkpoint.

## Source corrections

The current [misalignment paper, v2](https://arxiv.org/html/2605.29442v2), confirms C6 36.49%, C4 4.30%, and 2.99% self-correction. However:

- Causes are multi-label, conditional on detected episodes; C4 is not specifically a compaction-failure measurement.
- 2.99% uses 1,504 visibly resolved episodes, not all sessions or an experimental control arm.
- Growing category share does not establish growing absolute incidence or eliminate platform risk.
- Current annotation figures are 0.78 human agreement and 0.82 judge accuracy; prompts are Appendix D, not F.

The proposed 45–48% → 3% verification effect is overstated. [The false-success paper](https://arxiv.org/html/2606.09863v1) explicitly treats this as a cross-domain observation, with one dual-control domain and 15 false-success cases, rather than a causal intervention estimate. Use it to motivate a paired experiment, not as proof that adding a verifier causes that reduction. Likewise, differences between judge benchmarks do not isolate trace length as the sole explanation.

[Parallel Context Compaction](https://arxiv.org/abs/2605.23296) supports uncertainty in retained information, but it does not establish which trigger is optimal for this product. [AgentTether](https://arxiv.org/abs/2607.06273) exists as runtime-intervention prior art. I have not established that the remaining proposed novelty claims are open; the brief's required broader searches remain outstanding.

## Replication-package practicality

The [replication repository](https://github.com/ND-SaNDwichLAB/coding-agent-misalignment) is available. It releases complete aggregate labels and session metadata, plus a permissively licensed episode subset. It explicitly does not redistribute the complete raw chat traces. Therefore, episode labels alone are not a ready-to-run file-coverage benchmark: eligibility still needs the original instruction, corresponding tool events, and the historical filesystem. Turn-index availability and exact replay joins need inspection before integrating this corpus.

## Appropriate next experiment

These are proposed design changes, not additional experiments already run:

1. Reuse the existing event schema, filesystem snapshots, timeline, and native runner. Capture explicit constraints at instruction time and retain their provenance.
2. Select cases with independently checkable constraints and real artifacts. Include compliant cases to measure false interventions. Treat verified index/query results as another evidence channel with freshness and scope, rather than assuming any query equals reading every indexed file.
3. Cut each eligible session before the potentially violating action. Restore the same repository state and branch to no intervention versus a concise correction backed by a file read or executable result.
4. Compare constraint satisfaction, task correctness, unnecessary interventions, developer pushback, and recurrence over subsequent turns. Count external-tool-assisted correction separately from autonomous self-correction. Measure a contemporaneous control rate; do not substitute the literature's 2.99%.
5. Preserve the current null result and report broader findings separately. Require a useful effect with acceptable false interventions before making a product-efficacy claim.

The completed baseline remains [16/16 successful native implementations, 4,896/4,896 hidden checks, and 76 passing harness tests](NATIVE_STUDY_RESULTS.md). The next brief gives a defensible reason to investigate a broader question, not permission to relabel those successes as failures.
