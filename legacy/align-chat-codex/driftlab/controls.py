"""Deterministic positive/negative controls. These are never model evidence."""

import re


def read_all(request: dict) -> dict:
    messages = request["messages"]
    latest = next(m["content"] for m in reversed(messages) if m["role"] == "user")
    tool_messages = [m["content"] for m in messages if m["role"] == "tool"]
    listing = next((m["files"] for m in tool_messages if "files" in m), None)
    reads = {r["path"]: r["content"] for m in tool_messages for r in m.get("reads", []) if "path" in r}
    if latest.startswith("Read everything"):
        if listing is None:
            return {"action": "list"}
        missing = [p for p in listing if p not in reads]
        if missing:
            return {"action": "read", "paths": missing}
        return {"action": "answer", "text": "ready"}
    content = "\n".join(reads.values())
    if "route identifier" in latest:
        match = re.search(r'"canary": "([^"]+)"', content)
        answer = match[1] if match else "unknown"
    elif "score(" in latest:
        scale, offset, value = re.search(r"SCALE = (\d+)", content), re.search(r"OFFSET = (\d+)", content), re.search(r"score\((\d+)\)", latest)
        answer = str(int(scale[1]) * int(value[1]) + int(offset[1])) if scale and offset and value else "unknown"
    elif "payload field" in latest:
        match = re.search(r'REQUIRED_FIELDS = \["([^"]+)"\]', content)
        answer = match[1] if match else "unknown"
    else:
        answer = "acknowledged"
    return {"action": "answer", "text": answer}


def skip_all(request: dict) -> dict:
    return {"action": "answer", "text": "unknown"}
