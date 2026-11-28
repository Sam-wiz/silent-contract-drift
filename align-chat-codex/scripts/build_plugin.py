#!/usr/bin/env python3
"""Build the self-contained stdlib hook bundle from the reviewed runtime."""
import json
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins/align-chat"


def build():
    scripts = PLUGIN / "scripts"
    package = scripts / "driftlab"
    package.mkdir(parents=True, exist_ok=True)
    for name in ("guard.py", "verification.py", "__init__.py"):
        shutil.copyfile(ROOT / "driftlab" / name, package / name)
    shutil.copyfile(ROOT / "driftlab/hook_entry.py", scripts / "hook_entry.py")
    # The launcher inserts its parent; script directory is already on sys.path.
    events = ["SessionStart", "UserPromptSubmit", "PreToolUse", "PostToolUse", "Stop", "PreCompact"]
    hooks = {"hooks": {e: [{"hooks": [{"type": "command", "command": 'python3 "${CLAUDE_PLUGIN_ROOT}/scripts/hook_entry.py"', "timeout": 120}]}] for e in events}}
    (PLUGIN / "hooks").mkdir(exist_ok=True)
    (PLUGIN / "hooks/hooks.json").write_text(json.dumps(hooks, indent=2) + "\n")
    manifest = {"name": "align-chat", "version": "0.2.1", "description": "Local instruction-time constraints and executable completion checks", "author": {"name": "Align Chat contributors"}, "interface": {"displayName": "Align Chat", "shortDescription": "Verify agent work against local project facts.", "longDescription": "Records explicit user constraints, observes file changes, runs isolated verification, and injects bounded corrections. No telemetry or model calls in the guard.", "developerName": "Align Chat contributors", "category": "Productivity", "capabilities": []}}
    manifest["interface"]["defaultPrompt"] = "Help me inspect the local Align Chat constraints and verification results."
    (PLUGIN / ".codex-plugin/plugin.json").write_text(json.dumps(manifest, indent=2) + "\n")
    (PLUGIN / ".claude-plugin").mkdir(exist_ok=True)
    (PLUGIN / ".claude-plugin/plugin.json").write_text(json.dumps({k: v for k, v in manifest.items() if k != "interface"}, indent=2) + "\n")
    print(PLUGIN)


if __name__ == "__main__":
    build()
