"""Local Ollama model discovery and bounded natural-language action planning."""
import json
import os
from urllib.request import Request, urlopen

BASE = "http://127.0.0.1:11434"

def request(path, payload=None, timeout=5):
    req = Request(BASE + path, data=None if payload is None else json.dumps(payload).encode(),
                  headers={"Content-Type": "application/json"})
    with urlopen(req, timeout=timeout) as response:
        return json.load(response)

def choose_model(models, preferred=None):
    entries = [m for m in models if isinstance(m, dict) and isinstance(m.get("name"), str)]
    names = [m["name"] for m in entries]
    if preferred:
        if preferred in names:
            return preferred
        if preferred + ":latest" in names:
            return preferred + ":latest"
        raise RuntimeError("Configured model is not installed: " + preferred)
    usable = [m for m in entries if not any(x in m["name"].lower() for x in
              ("embed", "rerank", "whisper", "vision", "llava", ":cloud"))]
    if not usable:
        raise RuntimeError("No local chat model installed. Use ollama list or pull a chat model.")
    # Prefer a small general-purpose chat model on an 8 GB PC; use coding model if it is all we have.
    def score(m):
        name = m["name"].lower()
        size = m.get("size") or 0
        return (size > 3_200_000_000, "coder" in name or "code" in name, size or 10**12)
    return min(usable, key=score)["name"]

def installed_model():
    return choose_model(request("/api/tags").get("models", []), os.getenv("JARVIS_MODEL"))

SAFE_SIMPLE = {"skip the ad", "pause video", "resume video", "mute video", "unmute video",
               "volume up", "volume down", "show desktop", "switch window",
               "open wifi settings", "open bluetooth settings", "open display settings",
               "go to images tab", "go to videos tab", "go to news tab", "go to all results",
               "scroll down", "scroll up", "go back", "reload page", "open first result",
               "open second result", "open third result", "system status", "read screen",
               "list windows", "open downloads", "open documents", "minimize window", "maximize window"}

def validated_plan(value, apps):
    if not isinstance(value, dict):
        return None
    kind, target = value.get("action"), value.get("target")
    if not isinstance(target, str) or not 0 < len(target.strip()) <= 500:
        return None
    target = target.strip()
    if kind == "open_app":
        match = next((a for a in apps if a.casefold() == target.casefold()), None)
        return ("open", match) if match else None
    if kind in ("search", "play"):
        return kind, target
    if kind == "control" and target.casefold() in SAFE_SIMPLE:
        return "control", target.casefold()
    return None

def plan_prompt(apps, language):
    return (
        "You are JARVIS, a local assistant. The user may speak English, Hindi, Marathi or mixed transliteration. "
        "Return JSON only: {\"action\":\"answer|open_app|search|play|control\",\"target\":\"...\"}. "
        "For questions, conversation, coding or unclear requests use answer with helpful concise text in " + language + ". "
        "Use an action only when the user explicitly requests it, never for hypothetical, negated or quoted commands. "
        "For open_app choose an exact name from this list: " + json.dumps(list(apps)[:60], ensure_ascii=False) + ". "
        "For search use a Google query, for play use a YouTube song/video query. "
        "For control use exactly one of: " + ", ".join(sorted(SAFE_SIMPLE)) + ". "
        "Do not produce shell commands, URLs, file deletion or code execution actions. "
        "If the action is unsupported explain that in an answer. Do not claim it has been executed."
    )
