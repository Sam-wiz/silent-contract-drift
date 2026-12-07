"""Latency check: one remote generate on NDIF with a long prompt."""
import sys, time
from nnsight import TransformersModel
repo, ctx = sys.argv[1], int(sys.argv[2])
m = TransformersModel(repo, task="text-generation")
filler = ("def f(x):\n    return x + 1\n" * 4000)
ids = m.tokenizer(filler)["input_ids"][:ctx]
msgs = [{"role": "user", "content": m.tokenizer.decode(ids) + "\n\nSummarize the code above in one sentence."}]
prompt = m.tokenizer.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, enable_thinking=False)
t = time.time()
with m.generate(prompt, max_new_tokens=120, remote=True) as tr:
    out = m.generator.output.save()
print(repo, ctx, "tokens ->", round(time.time() - t, 1), "s")
print(repr(m.tokenizer.decode(out[0][-120:], skip_special_tokens=True)[:300]))
