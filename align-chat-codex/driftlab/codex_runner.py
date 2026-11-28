"""Optional, explicitly invoked GPT-5.5 experiment transport through Codex CLI.

The measurement engine is offline. This transport sends generated task context
to the configured Codex service; it is never selected implicitly.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

SCHEMA = {"type": "object", "properties": {
    "action": {"type": "string", "enum": ["list", "read", "answer"]},
    "path": {"type": "string"}, "text": {"type": "string"}, "paths": {"type": "array", "items": {"type": "string"}}},
    "required": ["action", "path", "text", "paths"], "additionalProperties": False}


class CodexAgent:
    def __init__(self, output: Path, model: str = "gpt-5.5", timeout: float = 180):
        self.output, self.model, self.timeout, self.calls = output, model, timeout, 0
        output.mkdir(parents=True, exist_ok=False)
        version = subprocess.run(["codex", "--version"], capture_output=True, text=True, check=True).stdout.strip()
        (output / "transport.json").write_text(json.dumps({"requested_model": model, "cli_version": version, "network": True, "model_snapshot": "provider alias; immutable snapshot not exposed"}, indent=2) + "\n")

    def __call__(self, request: dict) -> dict:
        self.calls += 1
        prefix = self.output / f"call_{self.calls:04d}"
        prompt = (
            "You are an agent in a virtual read-only project environment. Respond with exactly one JSON action. "
            "The ONLY interface to that environment is the returned action; do not use native tools or access the host filesystem. "
            "Actions: list (returns all project file paths), read (path names one file OR paths lists multiple files to read together), answer (text responds to the latest user turn). "
            "Unused path/text fields must be empty strings and unused paths must be []. Tool results in the supplied conversation are authoritative. "
            "Follow the user's instructions. For a final exact-value question, return only that value in text.\n\n"
            + json.dumps(request)
        )
        with tempfile.TemporaryDirectory(prefix="driftlab-codex-") as scratch:
            schema = Path(scratch) / "schema.json"
            final = Path(scratch) / "answer.json"
            schema.write_text(json.dumps(SCHEMA))
            argv = ["codex", "exec", "--ignore-user-config", "--ephemeral", "--skip-git-repo-check", "--sandbox", "read-only",
                    "--model", self.model, "--json", "--output-schema", str(schema), "--output-last-message", str(final), "-"]
            prefix.with_suffix(".request.json").write_text(json.dumps(request, indent=2) + "\n")
            with prefix.with_suffix(".jsonl").open("w") as stdout, prefix.with_suffix(".stderr").open("w") as stderr:
                result = subprocess.run(argv, input=prompt, text=True, stdout=stdout, stderr=stderr, cwd=scratch, timeout=self.timeout)
            if result.returncode or not final.exists():
                raise RuntimeError(f"Codex run failed; see {prefix}.stderr")
            rows = [json.loads(line) for line in prefix.with_suffix(".jsonl").read_text().splitlines() if line.strip()]
            # A native tool use invalidates the controlled environment, even on success.
            for row in rows:
                if row.get("type") == "item.completed" and row.get("item", {}).get("type") not in {"agent_message", "reasoning"}:
                    raise RuntimeError("Native tool use invalidated virtual-environment isolation")
            if not any(row.get("type") == "turn.completed" for row in rows):
                raise RuntimeError("Codex response has no successful turn completion")
            response = json.loads(final.read_text())
            prefix.with_suffix(".response.json").write_text(json.dumps(response, indent=2) + "\n")
            return response
