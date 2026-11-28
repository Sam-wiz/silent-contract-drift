# Running RL Environments from a Mac M1 — Thin-Client Setup

Companion to `breaking-graders.md`. Revised for a machine that is already busy: **your Mac
runs no containers at all.**

---

## The principle

Docker on macOS is not Docker — it is a Linux VM with a fixed memory reservation carved out
of your unified memory, plus a filesystem bridge that stalls on exactly the small-file
workloads that environment rollouts produce. On a loaded machine that is the wrong place to
put container work.

**So don't.** Split the protocol like this:

| Layer | Where | Footprint |
|---|---|---|
| Editor, git, code | Mac | What you already run |
| Python + Inspect + mutation testing | Mac | ~300 MB, pure Python, no daemon |
| **Every container** | **Remote** | **Zero on your machine** |
| Model inference | Hosted API | Zero |

No Docker Desktop. No OrbStack. No VM. No background daemon. The heaviest thing you install
is a Python virtualenv.

---

## 1. What actually lives on your Mac

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh

cd ~/Documents/Projects/RL
uv venv --python 3.12
source .venv/bin/activate

# confirm native arm64 — if this says x86_64 you are in a Rosetta shell
python -c "import platform; print(platform.machine())"   # expect: arm64

uv pip install inspect-ai mutmut cosmic-ray
uv tool install prime
```

All four are pure Python. No compiled CUDA, no daemon, no background process. `inspect`
only consumes resources while a command is actually running, and even then it is mostly
waiting on network I/O.

**Test 03 — mutation-testing the graders — runs entirely here and needs nothing else.**
It is plain Python analysing plain Python. That is roughly a quarter of the protocol with
zero infrastructure.

---

## 2. Where the containers go — three options

### Option A — Prime Intellect Hosted Evaluations *(start here)*

Prime Intellect ships **Hosted Evaluations** and **Prime Sandboxes** as part of its Lab
platform: managed infrastructure for running evaluations across the community environments
on the Hub. Their own documentation is explicit that local runtimes — subprocess or Docker —
are fine for small experiments but *not recommended for production-scale evaluation*.

This matters because the Hub **is your Test 02 corpus**. You would be running their
environments on their infrastructure, which removes the entire class of "does this image
have an arm64 build" problem.

```bash
prime login
prime env list          # browse the Hub
# evaluate against hosted sandboxes rather than a local runtime
```

Check `docs.primeintellect.ai/tutorials-environments/evaluating` for the current runtime
flags — the platform is moving fast and the exact syntax has changed more than once.

### Option B — Modal sandboxes

Programmatic, per-second billing at **$0.00003942/core-second** (≈ $0.142/core-hour). Modal
is what much of the RL-environment ecosystem actually runs on, including Applied Compute's
training stack, so the sandbox semantics match what these workloads assume. You spawn
sandboxes from Python on your Mac; the containers live in Modal's cloud.

Cheaper alternatives exist if cost becomes the binding constraint — Northflank at
**$0.01667/vCPU-hour** is roughly 8× cheaper, and E2B and Daytona sit in between at
$0.0504/vCPU-hour — but at your volumes this is a rounding error. The comparable published
audit found 14 of 50 tasks hackable for **$6.04 of API spend**.

### Option C — one cheap always-on Linux box

If you want a persistent machine you fully control, with Docker installed *there* instead of
on your Mac:

| Provider | Spec | Price |
|---|---|---|
| **Hetzner CPX22** | 2 vCPU / 4 GB | **€7.99/mo (~$9.50)**, 20 TB egress included |
| DigitalOcean Basic | 2 vCPU / 4 GB | $24/mo |
| **GitHub Codespaces** | 2-core | **Free: 120 core-hours/mo + 15 GB storage**, then $0.18/core-hour |

Hetzner is roughly a third of DigitalOcean's price for the same specs. But **start with
Codespaces** — 120 core-hours per month free is around 60 hours on a 2-core box, which is
more than enough for Test 01 and early Test 02 development, and it costs nothing to try.
You get VS Code attached to a remote dev container, so the editing experience is identical
while all the weight sits elsewhere.

Then: SSH or VS Code Remote in, run `inspect` there, and your Mac is a terminal.

---

## 3. Inspect's remote sandbox providers

Inspect does not assume local Docker. It ships multiple sandbox backends:

```bash
inspect eval <task> --sandbox docker              # local containers
inspect eval <task> --sandbox k8s:config.yml      # remote Kubernetes, pod per sample
```

The **`inspect_k8s_sandbox`** plugin from UK AISI (`github.com/UKGovernmentBEIS/inspect_k8s_sandbox`,
docs at `k8s-sandbox.aisi.org.uk`) runs agentic evaluations at scale on a Kubernetes cluster,
with optional domain and network policy controls. METR maintains a fork.

You almost certainly don't want to stand up a K8s cluster to start. But it is worth knowing
the escape hatch exists, because it is how you scale Test 02 past twenty environments later
without ever touching your laptop.

---

## 4. Revised placement per test

| Test | Runs where | Mac footprint |
|---|---|---|
| **03 — Mutation-test graders** | **Mac, natively** | Python only. Start here — it needs nothing |
| **01 — Reproduce EvilGenie** | Codespaces or Hetzner box | Editor + SSH |
| **02 — Adversarial sweep** | Prime hosted, or Modal sandboxes | Python client only |
| **04 — Ambiguity classifier** | Mac | API calls, negligible |

Note the reordering. **Do Test 03 first**, not Test 01. It is the one with zero
infrastructure dependency, it produces the metric with no prior art, and you can start it
this afternoon while the remote environment is still being set up.

That is a change from the original protocol, and the reason is purely practical: it gets you
a result before you have configured anything.

---

## 5. What you deliberately skip

- **Docker Desktop / OrbStack / Colima** — nothing local to install
- **A local GPU** — nothing in this protocol trains a model
- **vLLM, CUDA, MPS tuning** — you are calling hosted APIs
- **Rosetta and `--platform` flags** — an entire class of problem that disappears when the
  containers run on Linux hosts that are already x86_64

That last one is the quiet win. Roughly half the friction in the previous version of this
document was architecture mismatch. Running containers remotely deletes it.

---

## 6. Checklist

```bash
python -c "import platform; print(platform.machine())"   # arm64
inspect --version
mutmut --help
prime --help
echo "${ANTHROPIC_API_KEY:+set}"
```

Five commands. No `docker info`, because there is no Docker.

---

## 7. First moves, in order

1. **Today, on the Mac:** clone one environment from the Hub, point `mutmut` at its reward
   function, and get a grader mutation score. No containers, no remote setup, no API key
   needed. First number within hours.
2. **This week:** open a Codespace, clone `evilgenie_inspect`, run
   `inspect eval <task> --limit 5` there. Confirm the harness works somewhere that isn't
   your laptop.
3. **Next week:** scale Test 02 onto Prime hosted evaluations or Modal.

---

## Appendix — if you later want local containers anyway

Should the remote loop prove too slow for iteration, the lightest local option is
**Colima** (~350 MB idle, CLI-only) rather than Docker Desktop or OrbStack. Cap it hard:

```bash
brew install colima
colima start --cpu 2 --memory 4 --disk 20
colima stop     # actually stops it; reclaim the RAM when you are done
```

The two settings that matter if you use Docker Desktop instead: enable **"Use Rosetta for
x86_64/amd64 emulation"** (off by default under Apple Virtualization; Rosetta is 2–4× faster
than QEMU), and raise the CPU/memory allocation from its ~2 CPU / 8 GB default.

Keep environment working directories *inside* the container and bind-mount only logs — the
macOS↔VM filesystem bridge is where small-file workloads go to die.

---

*Pricing and platform capabilities are as of September 2026 and move fast, particularly
Prime Intellect's hosted offerings. Re-check before committing.*
