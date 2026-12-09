"""Free-tier smoke test: open a free serverless LoRA session on GLM-5.3-Flash, save the
untrained (step-0) weights for sampling, sample one short tool-calling reply, delete the session.

Only free usage: training_tier="free" and sampling from the run's own checkpoint (no inference API).
    source river-keys/fireworks_env; <fwvenv>/bin/python fw_smoke.py
"""
import os
import time

from fireworks.training.sdk import FiretitanServiceClient, ModelInput, SamplingParams
from transformers import AutoTokenizer

from training.utils.supervised import build_renderer

BASE = "accounts/fireworks/models/glm-5p3-flash"
TOK = "zai-org/GLM-5.3-Flash"
TOOLS = [{"type": "function", "function": {"name": "read_file", "description": "Return a file's contents.",
          "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}}}]


def main():
    t0 = time.time()
    tok = AutoTokenizer.from_pretrained(TOK)
    renderer = build_renderer(tok, TOK, "glm53_flash")
    service = FiretitanServiceClient(api_key=os.environ["FIREWORKS_API_KEY"],
                                     base_url="https://api.fireworks.ai/training/v1/serverless")
    client = service.create_lora_training_client(base_model=BASE, rank=16, training_tier="free")
    try:
        path = client.save_weights_for_sampler("s0").path
        print("sampler checkpoint:", path, f"({time.time() - t0:.0f}s)", flush=True)
        sampler = service.create_sampling_client(model_path=path, tokenizer=tok)
        msgs = renderer.create_conversation_prefix_with_tools(TOOLS, "You are a coding agent. Use tools.")
        msgs.append({"role": "user", "content": "What does docs/SPEC.md say? Read it first."})
        prompt = renderer.build_generation_prompt(msgs)
        params = SamplingParams(temperature=0.0, max_tokens=300, stop=renderer.get_stop_sequences())
        resp = sampler.sample(prompt, num_samples=1, sampling_params=params).result(timeout=600)
        toks = resp.sequences[0].tokens
        msg, ok = renderer.parse_response(toks)
        print("parsed ok:", ok, "| tool_calls:", msg.get("tool_calls"), "| content:", str(msg.get("content"))[:300])
        sampler.close()
    finally:
        client.delete_training_session()
        print(f"session deleted ({time.time() - t0:.0f}s)")


if __name__ == "__main__":
    main()
