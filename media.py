"""YouTube voice actions. Resolve a public video link; never download media."""
import json
import re
import subprocess
import sys
from urllib.parse import urlencode
from voice import WAKE

YT = r"(?:youtube|you tube|यूट्यूब|युट्यूब|यूटूब|यू ट्यूब)"
OPEN = r"(?:open|launch|ओपन|ओपेन|उघड|उघडा)"
PLAY = r"(?:play|प्ले|पले|वाजव|लाव|चलाओ)"
SEARCH = r"(?:search(?: for)?|सर्च|शोध)"
JOIN = r"(?:and(?: then)?|then|अँड|एंड|अँड देन|आणि|और|मग)"
ON = r"(?:on|वर|पर)"
NEG = r"(?:^|\s)(?:not|don't|never|नको|नाही|मत|नहीं)(?:\s|$)"

def media_intent(words):
    s = " ".join(re.sub(r"[,.!?।]+", " ", words.casefold()).split())
    s = re.sub(r"^" + WAKE + r"\s+", "", s)
    s = re.sub(r"^(?:please|कृपया|प्लीज)\s+", "", s)
    if re.search(NEG, s):
        return None
    explicit_youtube = bool(re.search(r"(?:^|\s)" + YT + r"(?:\s|$)", s))
    s = re.sub(r"^" + OPEN + r"\s+" + YT + r"\s+" + JOIN + r"\s+", "", s)
    for action, verb in (("play", PLAY), ("search", SEARCH)):
        if action == "search" and not explicit_youtube:
            continue
        patterns = (
            verb + r"\s+(.+?)\s+" + ON + r"\s+" + YT,
            YT + r"\s+(?:(?:वर|पर)\s+)?" + verb + r"\s+(.+)",
            YT + r"\s+(?:वर|पर)\s+(.+?)\s+" + verb + r"(?: कर| करा| करो)?",
            r"(.+?)\s+" + verb + r"(?: कर| करा| करो)?",
            verb + r"\s+(.+)",
        )
        for pattern in patterns:
            match = re.fullmatch(pattern, s)
            if match:
                query = re.sub(r"\s+(?:please|प्लीज|कर|करा|करो)$", "", match[1]).strip()
                if query and len(query) <= 200:
                    return action, query
    return None

def search_url(query):
    return "https://www.youtube.com/results?" + urlencode({"search_query": query})

def video_url(query):
    """Return (URL, resolved_video). Fall back to search on any failure."""
    try:
        kwargs = {"creationflags": subprocess.CREATE_NO_WINDOW} if sys.platform == "win32" else {}
        p = subprocess.run(
            [sys.executable, "-m", "yt_dlp", "--ignore-config", "--no-warnings",
             "--flat-playlist", "--skip-download", "--dump-single-json",
             "--socket-timeout", "8", "--retries", "0", "--", "ytsearch1:" + query],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=20, **kwargs)
        if p.returncode == 0:
            data = json.loads(p.stdout)
            entries = data.get("entries") or []
            if entries:
                vid = (entries[0] or {}).get("id", "")
                if re.fullmatch(r"[A-Za-z0-9_-]{11}", vid):
                    return "https://www.youtube.com/watch?" + urlencode({"v": vid, "autoplay": 1}), True
    except (OSError, ValueError, TypeError, AttributeError, subprocess.SubprocessError):
        pass
    return search_url(query), False
