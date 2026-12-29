"""Read-only help from local runbooks. Works with no model at all.

If OLLAMA_URL is set, a local model may summarise the retrieved passages.
If it is not set or does not answer, the passages are returned as they are.
"""
import json
import os
import pathlib
import re
import urllib.request

RUNBOOKS = pathlib.Path(os.environ.get("RUNBOOKS", pathlib.Path(__file__).parent.parent / "docs" / "runbooks"))
STOP = set("a an and are as at be by do does for from how i if in is it of on or the to what when why with my".split())


def words(text):
    return {w for w in re.findall(r"[a-z]+", text.lower()) if w not in STOP and len(w) > 2}


def passages():
    for path in sorted(RUNBOOKS.glob("*.md")):
        for block in re.split(r"\n(?=## )", path.read_text()):
            if block.startswith("## "):
                yield f"{path.name}: {block.splitlines()[0][3:]}", block


def answer(question, ask_model=None):
    q = words(question)
    ranked = sorted(((len(q & words(body)), src, body) for src, body in passages()), reverse=True)
    hits = [(src, body) for score, src, body in ranked[:2] if score >= 2]
    if not hits:
        return {"mode": "unknown", "answer": "No runbook covers this.", "sources": []}
    result = {"mode": "runbook", "answer": hits[0][1], "sources": [s for s, _ in hits]}
    ask_model = ask_model or (ollama if os.environ.get("OLLAMA_URL") else None)
    if ask_model:
        try:
            text = ask_model(question, "\n\n".join(b for _, b in hits))
            if text:
                result.update(mode="model", answer=text)
        except (OSError, ValueError, KeyError):
            pass
    return result


def ollama(question, context):
    body = {"model": os.environ.get("OLLAMA_MODEL", "llama3.2"), "stream": False,
            "prompt": f"Answer only from this runbook text. Say unknown if it is not there.\n\n{context}\n\nQuestion: {question}"}
    req = urllib.request.Request(os.environ["OLLAMA_URL"] + "/api/generate", json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)["response"].strip()
