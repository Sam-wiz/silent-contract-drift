"""In-session samplers for ink-select-1. Free tier only; never samples a checkpoint outside its own session.

    with FreeSession() as s:          # one free LoRA session
        s.use_base()                  # step-0 checkpoint = untrained model
        ...run sessions...
        s.train(rows, epochs, lr, batch, seed)   # then trains in the same session
        s.use_trained("select-r1")    # and samples the new weights, still in-session
"""
import json
import os
import random
import threading
import time
from pathlib import Path

from fw_agent import BASE, RENDERER, TOK, Sampler


class FreeSession(Sampler):
    """Opens one free training session and samples only checkpoints it wrote itself."""

    def __init__(self, rank: int = 16):
        from fireworks.training.sdk import FiretitanServiceClient
        from transformers import AutoTokenizer
        from training.utils.supervised import build_renderer
        assert os.environ.get("FIREWORKS_TRAINING_TIER", "free") == "free", "free tier only"
        self._t0 = time.time()
        self.tok = AutoTokenizer.from_pretrained(TOK)
        self.renderer = build_renderer(self.tok, TOK, RENDERER)
        self.service = FiretitanServiceClient(api_key=os.environ["FIREWORKS_API_KEY"],
                                              base_url="https://api.fireworks.ai/training/v1/serverless")
        self.client, self.sampler, self.model_path = None, None, None
        self.lock = threading.Lock()
        self.tokens = {"prompt": 0, "sampled": 0}
        self._ntok_tok, self._ntok_lock = self._fresh_tok(), threading.Lock()
        try:
            self.client = self.service.create_lora_training_client(base_model=BASE, rank=rank, training_tier="free")
        except BaseException:
            self.cleanup_sessions()
            raise

    def _point(self, name: str):
        if self.sampler is not None:
            self.sampler.close()
        self.model_path = self.client.save_weights_for_sampler(name).result().path
        self.sampler = self.service.create_sampling_client(model_path=self.model_path,
                                                           tokenizer=self._fresh_tok())
        return self.model_path

    def _fresh_tok(self):
        from transformers import AutoTokenizer
        return AutoTokenizer.from_pretrained(TOK)

    def use_base(self):
        return self._point("s0")

    def use_trained(self, name: str):
        return self._point(name)

    def train(self, rows: list[dict], epochs: int, lr: float, batch: int, seed: int, log: Path,
              max_seq_len: int = 131072) -> dict:
        from fireworks.training import tinker
        from training.utils.supervised import render_messages_to_datums
        datums = []
        for r in rows:
            datums += [d.datum for d in render_messages_to_datums(r["messages"], renderer=self.renderer,
                                                                  tools=r["tools"], max_seq_len=max_seq_len)]
        rng = random.Random(seed)
        t0, step = time.time(), 0
        with log.open("a") as f:
            for epoch in range(epochs):
                order = list(range(len(datums)))
                rng.shuffle(order)
                for i in range(0, len(order), batch):
                    b = [datums[j] for j in order[i:i + batch]]
                    fb = self.client.forward_backward(b, "cross_entropy").result()
                    opt = self.client.optim_step(tinker.AdamParams(learning_rate=lr),
                                                 emit_grad_norm_metrics=True).result()
                    step += 1
                    rec = {"step": step, "epoch": epoch, "elapsed_s": round(time.time() - t0),
                           "fb": getattr(fb, "metrics", {}), "opt": getattr(opt, "metrics", {})}
                    f.write(json.dumps(rec, default=str) + "\n")
                    f.flush()
                    print(f"step {step} epoch {epoch} fb={rec['fb']}", flush=True)
        return {"sessions": len(rows), "datums": len(datums), "tokens": sum(d.model_input.length for d in datums),
                "steps": step}

    def prompt(self, messages: list[dict], tools=None):
        from training.utils.supervised import build_tool_prefixed_messages
        r = self._local_renderer()
        return r.build_generation_prompt(build_tool_prefixed_messages(messages, renderer=r, tools=tools))

    def generate(self, messages, temp, seed, tools=None):
        from fireworks.training.sdk import SamplingParams
        from fw_agent import MAX_NEW
        prompt = self.prompt(messages, tools)
        params = SamplingParams(temperature=temp, max_tokens=MAX_NEW, seed=seed,
                                stop=self.renderer.get_stop_sequences())
        for attempt in range(6):
            try:
                out = self.sampler.sample(prompt, num_samples=1, sampling_params=params).result(timeout=900)
                break
            except Exception as exc:
                print(f"sample error ({attempt + 1}/6): {type(exc).__name__}: {str(exc)[:200]}", flush=True)
                time.sleep(30 * (attempt + 1))
        else:
            raise RuntimeError("sampling failed 6 times")
        toks = out.sequences[0].tokens
        with self.lock:
            self.tokens["prompt"] += prompt.length
            self.tokens["sampled"] += len(toks)
        msg, term = self._local_renderer().parse_response(toks)
        text = "".join(p.get("text", "") for p in msg.get("content") or []
                       if isinstance(p, dict) and p.get("type") == "text")
        calls = []
        for c in msg.get("tool_calls") or []:
            try:
                calls.append({"name": c.function.name, "arguments": json.loads(c.function.arguments)})
            except json.JSONDecodeError:
                calls.append({"name": c.function.name, "arguments": {}})
        return {"text": text, "calls": calls}, str(term), prompt.length, len(toks)

    def ntok(self, s: str) -> int:
        """Inkling token count of a tool result (own tokenizer + lock: HF fast tokenizers are not thread-safe)."""
        with self._ntok_lock:
            return len(self._ntok_tok.encode(s, add_special_tokens=False))
