#!/usr/bin/env python3
"""Explicitly acquire a deterministic convenience sample, with immutable hashes.

Only this script and fetch-corpus download data. No model or transcript code runs.
"""

import argparse
import json
import re
import sys
import time
from pathlib import Path
from urllib.request import urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from driftlab.events import digest

TRAJECTORY_REVISION = "68195a1450865274106246d0d0296a1d6807b88e"
TASK_REVISION = "11dcbfb30e19552df2a2f8030bd764adc95c92a5"


def acquire(output: Path, manifest_path: Path, resume=False):
    output.mkdir(parents=True, exist_ok=resume)
    cache = output / "cache"
    cache.mkdir(exist_ok=resume)
    index_path = output / "downloads.json"
    downloaded = json.loads(index_path.read_text()) if index_path.exists() else {}

    def get(url, fresh=False):
        if url in downloaded and not fresh:
            sha = downloaded[url]
            content = (cache / sha).read_bytes()
            if digest(content) != sha:
                raise ValueError("Corrupted acquisition cache")
            return json.loads(content), {"url": url, "sha256": sha}
        for attempt in range(3):
            try:
                with urlopen(url, timeout=30) as response:
                    content = response.read(20_000_001)
                if len(content) > 20_000_000:
                    raise ValueError("Response too large")
                sha = digest(content)
                (cache / sha).write_bytes(content)
                downloaded[url] = sha
                index_path.write_text(json.dumps(downloaded, indent=2) + "\n")
                return json.loads(content), {"url": url, "sha256": sha}
            except OSError as exc:
                if attempt == 2:
                    raise
                time.sleep(30 if getattr(exc, "code", None) == 429 else 1)

    def revision(dataset, expected):
        metadata, _ = get("https://huggingface.co/api/datasets/" + dataset, fresh=True)
        if metadata["sha"] != expected:
            raise ValueError(f"Dataset {dataset} changed; review sampling before reacquisition")

    revision("nebius/SWE-agent-trajectories", TRAJECTORY_REVISION)
    revision("nebius/SWE-bench-extra", TASK_REVISION)

    def lookup_task(identifier):
        known_offsets = {"AnalogJ__lexicon-336": 42, "postlund__pyatv-978": 4601, "Parquery__icontract-137": 432, "iterative__dvc-8882": 3135}
        if identifier in known_offsets:
            offset = known_offsets[identifier]
            url = f"https://datasets-server.huggingface.co/rows?dataset=nebius%2FSWE-bench-extra&config=default&split=train&offset={offset}&length=1"
            page, artifact = get(url)
            row = page["rows"][0]["row"]
            if row["instance_id"] != identifier:
                raise ValueError("Pinned task row moved; review dataset revision")
            return row, {**artifact, "json_path": ["rows", 0, "row"], "dataset_revision": TASK_REVISION}
        low, high = 0, 6376
        while low < high:
            middle = (low + high) // 2
            url = f"https://datasets-server.huggingface.co/rows?dataset=nebius%2FSWE-bench-extra&config=default&split=train&offset={middle}&length=1"
            page, artifact = get(url)
            row = page["rows"][0]["row"]
            if row["instance_id"] == identifier:
                return row, {**artifact, "json_path": ["rows", 0, "row"], "dataset_revision": TASK_REVISION}
            if row["instance_id"] < identifier:
                low = middle + 1
            else:
                high = middle
        raise ValueError(f"No matched task for {identifier}; do not substitute a gold patch")

    entries = []
    tasks = {}
    for offset in [0, 20000, 40000, 60000]:
        url = f"https://datasets-server.huggingface.co/rows?dataset=nebius%2FSWE-agent-trajectories&config=default&split=train&offset={offset}&length=3"
        page, artifact = get(url)
        for index in range(2):
            row = page["rows"][index]["row"]
            identifier = row["instance_id"]
            if identifier not in tasks:
                task, task_artifact = lookup_task(identifier)
                tree, snapshot = get(f'https://api.github.com/repos/{task["repo"]}/git/trees/{task["base_commit"]}?recursive=1')
                if tree.get("truncated"):
                    raise ValueError("Cannot use truncated repository tree")
                tasks[identifier] = (task_artifact, {**snapshot, "base_commit": task["base_commit"]})
            task_artifact, snapshot = tasks[identifier]
            initial = next(m["text"] for m in row["trajectory"] if m["role"] == "user")
            root = re.search(r"\(Current directory: ([^\n]+)\)", initial)
            if not root:
                raise ValueError("Transcript does not establish repository root")
            entries.append({"instance_id": identifier, "trajectory_id": f"nebius-row-{offset + index}",
                            "root": root[1], "format": "nebius", "model": row["model_name"],
                            "trajectory": {**artifact, "json_path": ["rows", index, "row"], "dataset_revision": TRAJECTORY_REVISION},
                            "task": task_artifact, "snapshot": snapshot})
        print(f"Acquired rows {offset}, {offset + 1}", flush=True)
    # Rows API has no immutable-revision URL. Check revision stability across acquisition.
    revision("nebius/SWE-agent-trajectories", TRAJECTORY_REVISION)
    revision("nebius/SWE-bench-extra", TASK_REVISION)
    manifest = {"schema_version": 1, "sampling": "Convenience smoke sample: rows 0/1, 20000/20001, 40000/40001, 60000/60001 of Nebius SWE-agent-trajectories; repeated attempts are not independent tasks.", "instances": entries}
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    with manifest_path.open("x") as stream:
        stream.write(json.dumps(manifest, indent=2) + "\n")
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    acquire(args.output, args.manifest, args.resume)
