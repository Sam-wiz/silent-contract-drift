"""Opt-in public data acquisition and offline, provenance-preserving analysis."""

from __future__ import annotations

import json
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import urlopen

from .adapters import normalize_nebius, normalize_swe
from .coverage import analyze
from .events import Timeline, digest, write_events


def fetch_blob(url: str, sha256: str, cache: Path, max_bytes: int = 20_000_000) -> Path:
    if urlparse(url).scheme != "https" or len(sha256) != 64 or any(c not in "0123456789abcdef" for c in sha256):
        raise ValueError("Downloads require HTTPS and an expected SHA-256")
    cache.mkdir(parents=True, exist_ok=True)
    target = cache / sha256
    if target.exists():
        if digest(target.read_bytes()) != sha256:
            raise ValueError("Cached artifact failed integrity check")
        return target
    with urlopen(url, timeout=30) as response:
        if urlparse(response.url).scheme != "https":
            raise ValueError("Refusing non-HTTPS redirect")
        content = response.read(max_bytes + 1)
    if len(content) > max_bytes or digest(content) != sha256:
        raise ValueError("Artifact is oversized or its SHA-256 does not match")
    # Content-addressed exclusive writes tolerate concurrent identical downloads.
    try:
        with target.open("xb") as stream:
            stream.write(content)
    except FileExistsError:
        if digest(target.read_bytes()) != sha256:
            raise ValueError("Concurrent cache write failed integrity check")
    return target


def fetch_manifest(manifest_path: Path, cache: Path) -> dict:
    manifest = json.loads(manifest_path.read_text())
    for entry in manifest["instances"]:
        for name in ("trajectory", "task", "snapshot"):
            artifact = entry[name]
            fetch_blob(artifact["url"], artifact["sha256"], cache)
    return {"instances": len(manifest["instances"]), "cache": str(cache)}


def analyze_corpus(manifest_path: Path, cache: Path, output: Path) -> dict:
    manifest = json.loads(manifest_path.read_text())
    if manifest.get("schema_version") != 1:
        raise ValueError("Unsupported corpus manifest version")
    entries = manifest["instances"]
    identifiers = [e.get("trajectory_id", e["instance_id"]) for e in entries]
    if len(set(identifiers)) != len(identifiers):
        raise ValueError("Duplicate corpus instances")
    loaded = []
    for entry in entries:
        blobs = {}
        for name in ("trajectory", "task", "snapshot"):
            expected = entry[name]["sha256"]
            if len(expected) != 64 or any(c not in "0123456789abcdef" for c in expected):
                raise ValueError("Invalid artifact SHA-256")
            path = cache / expected
            content = path.read_bytes()
            if digest(content) != expected:
                raise ValueError(f"Integrity failure for {entry['instance_id']} {name}")
            selected = json.loads(content)
            for key in entry[name].get("json_path", []):
                selected = selected[key]
            blobs[name] = selected
        task = blobs["task"]
        if not task.get("patch") or not task.get("problem_statement") or not task.get("base_commit") or task.get("instance_id") != entry["instance_id"]:
            raise ValueError("Corpus needs matching task, gold patch, and base commit")
        snapshot = blobs["snapshot"]
        if "tree" in snapshot:
            if snapshot.get("truncated"):
                raise ValueError("Truncated GitHub tree is not a complete inventory")
            snapshot = {"base_commit": entry["snapshot"]["base_commit"],
                        "files": {item["path"]: "git_blob:" + item["sha"] for item in snapshot["tree"] if item["type"] == "blob" and item.get("mode") != "120000"}}
            blobs["snapshot"] = snapshot
        if snapshot.get("base_commit") != task["base_commit"]:
            raise ValueError("Snapshot must match the task base commit")
        loaded.append((entry, blobs))
    output.mkdir(parents=True, exist_ok=False)
    timeline = Timeline(output / "timeline.sqlite")
    reports = []
    for index, (entry, blobs) in enumerate(loaded):
        session = entry.get("trajectory_id", entry["instance_id"])
        if entry.get("format") == "nebius":
            events = normalize_nebius(blobs["trajectory"], session, entry["root"])
        else:
            events = normalize_swe(blobs["trajectory"], session, entry["root"], blobs["task"]["problem_statement"])
        report = analyze(events, blobs["snapshot"]["files"])
        report["instance_id"] = entry["instance_id"]
        report["provenance"] = entry
        report["gold_patch_used_as_scope"] = False
        reports.append(report)
        write_events(output / f"instance_{index:04d}.events.jsonl", events)
        timeline.append(events)
        timeline.snapshot(blobs["snapshot"]["files"])
    assessed = sum(r["assessed_scopes"] for r in reports)
    gaps = sum(r["gap_scopes"] for r in reports)
    summary = {"schema_version": 1, "instances": len(reports), "assessed_scopes": assessed, "gap_scopes": gaps,
               "unique_tasks": len({e["instance_id"] for e in entries}),
               "observed_gap_rate": gaps / assessed if assessed else None,
               "sessions_without_scope": sum(r["sessions_without_scope"] for r in reports),
               "unassessable_scopes": sum(r["unassessable_scopes"] for r in reports),
               "sampling": manifest.get("sampling", "unspecified"), "reports": reports,
               "interpretation": "No inferred requirement from a gold patch. Null rate means insufficient evidence, not zero skipping."}
    (output / "report.json").write_text(json.dumps(summary, indent=2) + "\n")
    return summary
