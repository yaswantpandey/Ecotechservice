"""Cheap fact check: list numbers in the output that never appear in the sources."""
import re

NUM = re.compile(r"\d[\d,]*\.?\d*")


def _strings(o):
    if isinstance(o, str):
        yield o
    elif isinstance(o, dict):
        for v in o.values():
            yield from _strings(v)
    elif isinstance(o, list):
        for v in o:
            yield from _strings(v)


def _norm(n):
    return n.replace(",", "").rstrip(".")


def unmatched_numbers(content, sources):
    src = _norm(" ".join(s["title"] + " " + s["text"] for s in sources))
    src_nums = {_norm(n) for n in NUM.findall(src)}
    found = {_norm(n) for n in NUM.findall(" ".join(_strings({k: content[k] for k in ("blog", "video")})))}
    return sorted(n for n in found if len(n) > 1 and n not in src_nums)
