# VENDORED — do not edit. Update by re-vendoring from upstream only.
# upstream: html-entities v2.0.7
ENTITIES = {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}


def escape(text: str) -> str:
    for k, v in ENTITIES.items():
        text = text.replace(k, v)
    return text
