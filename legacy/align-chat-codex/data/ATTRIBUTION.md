# Public corpus provenance

The offline pilot includes model trajectories from [Nebius SWE-agent-trajectories](https://huggingface.co/datasets/nebius/SWE-agent-trajectories), dataset revision `68195a1450865274106246d0d0296a1d6807b88e`, and matching issues/gold patches from [Nebius SWE-bench-extra](https://huggingface.co/datasets/nebius/SWE-bench-extra), revision `11dcbfb30e19552df2a2f8030bd764adc95c92a5`.

The [trajectory dataset card](https://huggingface.co/datasets/nebius/SWE-agent-trajectories/blob/68195a1450865274106246d0d0296a1d6807b88e/README.md) describes the trajectory representation and identifies a Creative Commons Attribution 4.0 license. Repository code remains under its source repository license; task metadata retains the original license information where supplied. The dataset card also identifies applicable model-output licensing. No upstream source code is claimed as original work here.

The selected rows are 0, 1, 20000, 20001, 40000, 40001, 60000, and 60001. They form a convenience integration sample, not a random population sample. Repeated trajectories from one task are retained with separate trajectory IDs.

| Task | Historical base commit |
|---|---|
| `AnalogJ__lexicon-336` | `27106bded0bfa8d44ffe3f449ca2e4871588be0f` |
| `postlund__pyatv-978` | `b0eaaef67115544e248d219629c8171d5221d687` |
| `Parquery__icontract-137` | `0bf4b66fd1590fc18a73208b69a0a17b228dd79b` |
| `iterative__dvc-8882` | `5165fb67a17b3c3549af4a496d5812d68407951f` |

[public-pilot.manifest.json](public-pilot.manifest.json) records every URL, SHA-256, row selector, original repository root, dataset revision, and base commit. JSON responses are stored unmodified in `evidence/public-corpus/cache` under their hashes. GitHub recursive trees provide file inventories at the gold task’s base commit; repository code is never executed by corpus analysis.

The Hugging Face rows API does not expose immutable dataset revisions in its URL. The acquisition script checks known dataset revisions and stores response hashes. Re-downloading changed bytes fails verification. The bundled cache provides exact offline reproduction even if the upstream API changes.

For adapter conventions, consult the [SWE-agent trajectory documentation](https://swe-agent.com/latest/usage/trajectories/). For the optional GPT-5.5 test transport, the implementation follows [OpenAI’s non-interactive Codex documentation](https://developers.openai.com/codex/noninteractive/), checked against the installed CLI’s help. No external research percentages from the source document are used as measured results of this implementation.
