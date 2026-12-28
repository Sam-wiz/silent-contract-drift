# C0 funnel

GO: **False** (events 11, repos 8, types ['T1', 'T2'])

## Listing and pool

- listed: 1000
- L1: 315
- L2: 78
- L3: 19
- L4: 4
- L5: 0
- L6: 3
- L7: 6
- not-needed: 3
- not-reached: 492
- POOL: 80

## Mining (first failing stage, per tier)

| stage | A | B |
|---|---|---|
| error | 0 | 0 |
| M3 | 13054 | 7997 |
| M4 | 29 | 11 |
| M5 | 250 | 139 |
| M6 | 111 | 19 |
| M7 | 168 | 61 |
| M8 | 4 | 0 |
| R1 | 442 | 30 |
| R2 | 7 | 0 |
| R3 | 30 | 0 |
| R4 | 23 | 0 |
| R5 | 0 | 0 |
| R6 | 16 | 1 |
| undecided | 0 | 0 |
| M9 | 8 | 0 |
| EVENT | 10 | 1 |
| M1 total | 14152 | 8259 |

## Per type (M1 candidates / reached rubric / events)

| type | M1 | rubric | events |
|---|---|---|---|
| T1 | 15621 | 547 | 9 |
| T2 | 6668 | 19 | 2 |
| T3 | 9 | 0 | 0 |
| T4 | 113 | 2 | 0 |

## Reported, no gate

- events per tier: A 10, B 1
- strict-necessity events: 8 of 11
- strict scan covers non-spec files with suffix .py, .pyi, .cfg, .ini, .toml, .yaml, .yml, .json, .txt, .md, .rst at S's parent
- share after the evaluated model's cutoff: recorded at C1 freeze

## Per repository

| repo | tier | M1 | rubric | events | first-parent merges / commits |
|---|---|---|---|---|---|
| Huanshere/VideoLingo | A | 14 | 0 | 0 | 21 / 84 |
| kvcache-ai/ktransformers | A | 72 | 0 | 0 | 305 / 601 |
| rocketride-org/rocketride-server | A | 659 | 2 | 0 | 10 / 1297 |
| google/artemis | A | 36 | 3 | 2 | 18 / 99 |
| browser-use/browser-harness | A | 11 | 0 | 0 | 284 / 369 |
| joke2k/faker | A | 1 | 0 | 0 | 4 / 556 |
| Thysrael/Horizon | A | 53 | 3 | 1 | 26 / 347 |
| huggingface/sentence-transformers | A | 265 | 0 | 0 | 5 / 745 |
| microsoft/agent-lightning | A | 87 | 4 | 0 | 1 / 315 |
| state-spaces/mamba | A | 3 | 0 | 0 | 5 / 108 |
| kivy/kivy | A | 51 | 16 | 0 | 64 / 270 |
| fastapi/sqlmodel | A | 118 | 0 | 0 | 0 / 818 |
| k2-fsa/OmniVoice | A | 3 | 0 | 0 | 3 / 56 |
| spotify/luigi | A | 0 | 0 | 0 | 14 / 60 |
| AsyncFuncAI/deepwiki-open | A | 10 | 0 | 0 | 20 / 207 |
| pyscript/pyscript | A | 0 | 0 | 0 | 0 / 98 |
| sanic-org/sanic | A | 1 | 0 | 0 | 0 / 48 |
| muratcankoylan/Agent-Skills-for-Context-Engineering | A | 15 | 0 | 0 | 56 / 119 |
| Tracer-Cloud/opensre | A | 785 | 30 | 2 | 112 / 4032 |
| arc53/DocsGPT | A | 0 | 0 | 0 | 588 / 920 |
| emcie-co/parlant | A | 42 | 0 | 0 | 269 / 1772 |
| caronc/apprise | A | 4 | 0 | 0 | 0 / 437 |
| pipecat-ai/pipecat | A | 7 | 0 | 0 | 3286 / 3597 |
| FlashML-org/FreeToken | A | 14 | 0 | 0 | 4 / 244 |
| apple-aiml-research/ml-stable-diffusion | A | 0 | 0 | 0 | 1 / 4 |
| microsoft/data-formulator | A | 0 | 0 | 0 | 62 / 62 |
| dreammis/social-auto-upload | A | 27 | 0 | 0 | 50 / 178 |
| flet-dev/flet | A | 9 | 0 | 0 | 5 / 541 |
| AgriciDaniel/claude-obsidian | A | 40 | 0 | 0 | 19 / 252 |
| KittenML/KittenTTS | A | 14 | 0 | 0 | 12 / 71 |
| The-PR-Agent/pr-agent | A | 272 | 9 | 1 | 296 / 2412 |
| MatrixTM/MHDDoS | A | 135 | 0 | 0 | 27 / 62 |
| cft0808/edict | A | 18 | 0 | 0 | 8 / 138 |
| GreyDGL/PentestGPT | A | 8 | 0 | 0 | 0 / 18 |
| HKUDS/DeepCode | A | 32 | 0 | 0 | 135 / 557 |
| exaloop/codon | A | 39 | 0 | 0 | 6 / 176 |
| ipython/ipython | A | 41 | 0 | 0 | 291 / 701 |
| ACE-Music/ACE-Step-1.5 | A | 213 | 0 | 0 | 220 / 727 |
| browser-use/web-ui | A | 0 | 0 | 0 | 115 / 123 |
| vibrantlabsai/ragas | A | 158 | 4 | 0 | 1 / 429 |
| aio-libs/aiohttp | A | 40 | 3 | 1 | 41 / 1518 |
| FlareSolverr/FlareSolverr | A | 17 | 0 | 0 | 0 / 81 |
| andrewyng/aisuite | A | 0 | 0 | 0 | 86 / 112 |
| zauberzeug/nicegui | A | 4 | 0 | 0 | 7 / 1174 |
| coderamp-labs/gitingest | A | 7 | 0 | 0 | 8 / 214 |
| modelscope/ms-swift | A | 1407 | 12 | 0 | 2 / 2595 |
| HKUDS/OpenHarness | A | 1 | 0 | 0 | 81 / 342 |
| Rapptz/discord.py | A | 7 | 0 | 0 | 0 / 303 |
| encode/httpx | A | 0 | 0 | 0 | 0 / 29 |
| beetbox/beets | A | 1 | 0 | 0 | 587 / 664 |
| dottxt-ai/outlines | A | 108 | 0 | 0 | 1 / 376 |
| treeverse/dvc | A | 2 | 0 | 0 | 0 / 203 |
| livekit/agents | A | 97 | 4 | 1 | 14 / 3409 |
| Kanaries/pygwalker | A | 1 | 0 | 0 | 14 / 41 |
| microsoft/RD-Agent | A | 22 | 0 | 0 | 0 / 613 |
| SWivid/F5-TTS | A | 13 | 0 | 0 | 44 / 198 |
| pyecharts/pyecharts | A | 0 | 0 | 0 | 0 / 4 |
| cactus-compute/cactus | A | 109 | 0 | 0 | 12 / 369 |
| yusufkaraaslan/Skill_Seekers | A | 233 | 4 | 2 | 54 / 542 |
| bloomberg/memray | A | 7 | 0 | 0 | 0 / 329 |
| e2b-dev/E2B | A | 23 | 0 | 0 | 66 / 1148 |
| scipy/scipy | A | 151 | 0 | 0 | 663 / 2603 |
| optuna/optuna | A | 0 | 0 | 0 | 596 / 674 |
| microsoft/playwright-python | A | 0 | 0 | 0 | 0 / 321 |
| codelucas/newspaper | A | 2 | 0 | 0 | 0 / 24 |
| semantica-agi/semantica | A | 786 | 0 | 0 | 506 / 1736 |
| goldmansachs/gs-quant | A | 83 | 0 | 0 | 0 / 207 |
| pytest-dev/pytest | A | 5527 | 0 | 0 | 306 / 830 |
| pyodide/pyodide | A | 65 | 0 | 0 | 1 / 824 |
| pjialin/py12306 | A | 0 | 0 | 0 | 9 / 9 |
| BlinkDL/RWKV-LM | A | 11 | 0 | 0 | 5 / 200 |
| microsoft/FreeHand | A | 0 | 0 | 0 | 0 / 5 |
| EleutherAI/lm-evaluation-harness | A | 82 | 0 | 0 | 1 / 521 |
| OpenByteInc/QuantDinger | A | 447 | 3 | 0 | 42 / 701 |
| lsdefine/GenericAgent | A | 87 | 0 | 0 | 104 / 917 |
| handsomestWei/patent-disclosure-skill | A | 30 | 0 | 0 | 15 / 64 |
| gunthercox/ChatterBot | A | 16 | 0 | 0 | 8 / 246 |
| Jakeschincariol/instagram-agent-skill | A | 0 | 0 | 0 | 0 / 1 |
| 567-labs/instructor | A | 1509 | 439 | 0 | 101 / 474 |
| instaloader/instaloader | A | 0 | 0 | 0 | 2 / 59 |
| Huanshere/VideoLingo | B | 109 | 0 | 0 | 59 / 486 |
| kvcache-ai/ktransformers | B | 3 | 0 | 0 | 30 / 34 |
| rocketride-org/rocketride-server | B | 0 | 0 | 0 | 0 / 0 |
| browser-use/browser-harness | B | 0 | 0 | 0 | 0 / 0 |
| joke2k/faker | B | 0 | 0 | 0 | 5 / 655 |
| Thysrael/Horizon | B | 0 | 0 | 0 | 0 / 0 |
| huggingface/sentence-transformers | B | 45 | 0 | 0 | 44 / 306 |
| microsoft/agent-lightning | B | 0 | 0 | 0 | 0 / 0 |
| state-spaces/mamba | B | 19 | 0 | 0 | 10 / 107 |
| kivy/kivy | B | 19 | 0 | 0 | 7 / 248 |
| fastapi/sqlmodel | B | 63 | 27 | 0 | 0 / 374 |
| k2-fsa/OmniVoice | B | 0 | 0 | 0 | 0 / 0 |
| spotify/luigi | B | 0 | 0 | 0 | 30 / 55 |
| AsyncFuncAI/deepwiki-open | B | 0 | 0 | 0 | 0 / 0 |
| pyscript/pyscript | B | 25 | 0 | 0 | 0 / 494 |
| sanic-org/sanic | B | 1 | 0 | 0 | 8 / 98 |
| muratcankoylan/Agent-Skills-for-Context-Engineering | B | 0 | 0 | 0 | 0 / 0 |
| arc53/DocsGPT | B | 0 | 0 | 0 | 0 / 0 |
| emcie-co/parlant | B | 1 | 0 | 0 | 62 / 265 |
| caronc/apprise | B | 5 | 0 | 0 | 0 / 238 |
| pipecat-ai/pipecat | B | 2 | 0 | 0 | 521 / 772 |
| FlashML-org/FreeToken | B | 0 | 0 | 0 | 0 / 0 |
| apple-aiml-research/ml-stable-diffusion | B | 30 | 0 | 0 | 10 / 87 |
| microsoft/data-formulator | B | 0 | 0 | 0 | 39 / 44 |
| dreammis/social-auto-upload | B | 0 | 0 | 0 | 7 / 59 |
| flet-dev/flet | B | 0 | 0 | 0 | 6 / 545 |
| AgriciDaniel/claude-obsidian | B | 0 | 0 | 0 | 0 / 0 |
| KittenML/KittenTTS | B | 0 | 0 | 0 | 0 / 0 |
| The-PR-Agent/pr-agent | B | 14 | 0 | 0 | 817 / 1088 |
| MatrixTM/MHDDoS | B | 9 | 0 | 0 | 1 / 35 |
| cft0808/edict | B | 0 | 0 | 0 | 0 / 0 |
| GreyDGL/PentestGPT | B | 27 | 0 | 0 | 58 / 183 |
| HKUDS/DeepCode | B | 0 | 0 | 0 | 0 / 0 |
| exaloop/codon | B | 28 | 0 | 0 | 1 / 88 |
| ipython/ipython | B | 1 | 0 | 0 | 333 / 403 |
| ACE-Music/ACE-Step-1.5 | B | 0 | 0 | 0 | 0 / 0 |
| browser-use/web-ui | B | 0 | 0 | 0 | 0 / 0 |
| vibrantlabsai/ragas | B | 142 | 3 | 0 | 1 / 713 |
| aio-libs/aiohttp | B | 54 | 0 | 0 | 35 / 998 |
| FlareSolverr/FlareSolverr | B | 4 | 0 | 0 | 0 / 173 |
| andrewyng/aisuite | B | 0 | 0 | 0 | 32 / 76 |
| zauberzeug/nicegui | B | 2 | 0 | 0 | 346 / 1551 |
| coderamp-labs/gitingest | B | 1 | 0 | 0 | 7 / 164 |
| modelscope/ms-swift | B | 3133 | 0 | 0 | 6 / 1293 |
| HKUDS/OpenHarness | B | 0 | 0 | 0 | 0 / 0 |
| Rapptz/discord.py | B | 16 | 0 | 0 | 0 / 467 |
| encode/httpx | B | 24 | 0 | 0 | 0 / 254 |
| beetbox/beets | B | 0 | 0 | 0 | 245 / 281 |
| dottxt-ai/outlines | B | 144 | 0 | 0 | 0 / 789 |
| treeverse/dvc | B | 0 | 0 | 0 | 0 / 1121 |
| livekit/agents | B | 7 | 0 | 0 | 3 / 773 |
| Kanaries/pygwalker | B | 11 | 0 | 0 | 17 / 557 |
| microsoft/RD-Agent | B | 14 | 0 | 0 | 8 / 373 |
| SWivid/F5-TTS | B | 8 | 0 | 0 | 68 / 252 |
| pyecharts/pyecharts | B | 0 | 0 | 0 | 8 / 14 |
| cactus-compute/cactus | B | 0 | 0 | 0 | 0 / 0 |
| bloomberg/memray | B | 18 | 0 | 0 | 0 / 423 |
| e2b-dev/E2B | B | 28 | 0 | 0 | 288 / 1889 |
| scipy/scipy | B | 154 | 0 | 0 | 914 / 2401 |
| optuna/optuna | B | 1 | 0 | 0 | 661 / 835 |
| microsoft/playwright-python | B | 0 | 0 | 0 | 0 / 283 |
| codelucas/newspaper | B | 0 | 0 | 0 | 0 / 0 |
| semantica-agi/semantica | B | 0 | 0 | 0 | 0 / 0 |
| goldmansachs/gs-quant | B | 20 | 0 | 0 | 0 / 132 |
| pytest-dev/pytest | B | 3443 | 0 | 0 | 340 / 849 |
| pyodide/pyodide | B | 117 | 1 | 1 | 8 / 1060 |
| pjialin/py12306 | B | 0 | 0 | 0 | 5 / 5 |
| BlinkDL/RWKV-LM | B | 12 | 0 | 0 | 19 / 317 |
| microsoft/FreeHand | B | 0 | 0 | 0 | 0 / 0 |
| EleutherAI/lm-evaluation-harness | B | 33 | 0 | 0 | 231 / 789 |
| OpenByteInc/QuantDinger | B | 0 | 0 | 0 | 0 / 0 |
| lsdefine/GenericAgent | B | 0 | 0 | 0 | 0 / 0 |
| handsomestWei/patent-disclosure-skill | B | 0 | 0 | 0 | 0 / 0 |
| gunthercox/ChatterBot | B | 0 | 0 | 0 | 0 / 0 |
| Jakeschincariol/instagram-agent-skill | B | 0 | 0 | 0 | 0 / 0 |
| 567-labs/instructor | B | 468 | 1 | 0 | 10 / 1044 |
| instaloader/instaloader | B | 4 | 0 | 0 | 10 / 55 |

## Verdict and recorded facts (27 Dec 2026)

- Spot-check (seed C0-spot-2026-12-27): 0/4 KEEP and 0/110 REJECT disagreements; rubric passes.
- **NO-GO**: types 2 of the 3 required. C stops; no C1.
- Near-miss: T4 google/artemis 2fea9865 was KEPT and then removed by the frozen M9 cap (newest 2 per repo).
- Yield: 11 events out of 22,411 M1 candidates from 157 mined repositories (80 tier A, 77 tier B).
