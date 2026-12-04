"""Opt-in microphone commands. Google recognition requires Internet."""
import re
import threading

NAMES = r"(?:jarvis|जार्विस|जारविस|जर्विस|जार्व्हिस|जार्वीस|जारविस्|जर्नी|जार्वी|जार्विज|जार्विस्)"
GREET = r"(?:hey|hi|hello|हाय|हाई|हे|हॅलो|हेलो)"
WAKE = rf"(?:{GREET}\s+)?{NAMES}"

ALIASES = {
    "यूटूब": "youtube", "युट्यूब": "youtube", "यूट्यूब": "youtube", "यू ट्यूब": "youtube", "व्हाट्सअॅप": "whatsapp",
    "व्हॉट्सअॅप": "whatsapp", "व्हाट्सएप": "whatsapp", "व्हॉट्सअप": "whatsapp",
    "इंस्टाग्राम": "instagram", "जीमेल": "gmail", "गूगल": "google",
    "गुगल": "google", "क्रोम": "chrome", "एक्सेल": "excel",
    "वर्ड": "word", "कॅल्क्युलेटर": "calculator", "कैलकुलेटर": "calculator",
    "नोटपॅड": "notepad", "वी एस कोड": "vs code", "व्ही एस कोड": "vs code",
    "vs code": "visual studio code", "वीएस कोड": "visual studio code", "स्पॉटिफाय": "spotify",
    "फाइल एक्सप्लोरर": "file explorer", "चॅट जीपीटी": "chatgpt",
    "गिटहब": "github", "क्रोम ब्राउजर": "chrome", "गूगल क्रोम": "chrome", "व्हाट्सअप": "whatsapp", "पॉवरपॉइंट": "powerpoint",
}

def parse_command(transcript, require_wake=True):
    s = re.sub(r"[,.!?।]+", " ", transcript.casefold()).strip()
    s = " ".join(s.split())
    wake = re.match(WAKE + r"(?:\s+|$)", s)
    if wake:
        s = s[wake.end():].strip()
    elif require_wake:
        return None
    # Ignore only recognized polite prefixes/suffixes, never arbitrary text.
    s = re.sub(r"^(?:please|प्लीज|कृपया)\s+", "", s)
    s = re.sub(r"\s+(?:please|प्लीज|कृपया|करून दे|करून द्या)$", "", s)
    if re.search(r"(?:^|\s)(?:not|don't|do not|never|नको|नाही|मत|नहीं)(?:\s|$)", s):
        return None
    if s in {"show all apps", "all apps", "सगळे अॅप्स दाखव", "सर्व ॲप्स दाखव", "सारे ऐप दिखाओ"}:
        return ("list", "")
    if s in {"stop listening", "ऐकणे बंद कर", "सुनना बंद करो"}:
        return ("stop", "")
    # Explicit positive launch requests only; no shell commands or arbitrary URLs.
    match = re.fullmatch(r"(?:open|launch|start|ओपन कर|ओपन करा|ओपन|ओपेन|उघडा|उघड|खोलो|चालू कर)\s+(.+)", s)
    if not match:
        match = re.fullmatch(r"(.+?)\s+(?:ओपन कर|ओपन करा|चालू कर|चालू करा|उघड|उघडा|खोलो|खोल दो|ओपन करो|चालू करो|open kar|open kara|chalu kar|ughad|open karo)", s)
    if not match:
        return None
    name = match.group(1).strip()
    name = re.sub(r"\s+(?:करा|कर|karo|kar|खोलो|उघड|उघडा)$", "", name)
    name = re.sub(r"\s+" + NAMES + r"$", "", name)
    name = name.strip()
    if len(name) < 2:
        return None
    for alias in sorted(ALIASES, key=len, reverse=True):
        if name == alias:
            name = ALIASES[alias]
            break
    if name == "vs code":
        name = "visual studio code"
    return ("open", name) if name else None

def resolve_app(name, app_names):
    names = list(app_names)
    exact = [n for n in names if n.casefold() == name.casefold()]
    if len(exact) == 1:
        return exact[0]
    preferred = {"chrome": "google chrome", "vs code": "visual studio code",
                 "word": "microsoft word", "excel": "microsoft excel",
                 "powerpoint": "microsoft powerpoint"}
    canonical = preferred.get(name.casefold())
    if canonical:
        exact = [n for n in names if n.casefold() == canonical]
        if len(exact) == 1:
            return exact[0]
    matches = [n for n in names if name.casefold() in n.casefold()]
    return matches[0] if len(matches) == 1 else None

def listen_worker(events, stop, language, once):
    try:
        import speech_recognition as sr
        recognizer = sr.Recognizer()
        recognizer.operation_timeout = 8
        with sr.Microphone() as source:
            events.put(("status", "Calibrating microphone..."))
            recognizer.adjust_for_ambient_noise(source, duration=0.6)
            while not stop.is_set():
                events.put(("status", "Listening... speak your command"))
                try:
                    audio = recognizer.listen(source, timeout=4, phrase_time_limit=6)
                except sr.WaitTimeoutError:
                    if once:
                        events.put(("status", "No speech detected. Try again."))
                        break
                    continue
                if stop.is_set():
                    break
                try:
                    words = recognizer.recognize_google(audio, language=language)
                    if not stop.is_set():
                        events.put(("heard", words))
                except sr.UnknownValueError:
                    events.put(("status", "Could not understand. Try again."))
                except sr.RequestError as exc:
                    events.put(("status", f"Online recognition failed: {exc}"))
                    break
                if once:
                    break
    except Exception as exc:
        events.put(("status", f"Microphone unavailable: {exc}"))
    finally:
        events.put(("done", None))

def start_worker(events, stop, language, once):
    thread = threading.Thread(target=listen_worker,
                              args=(events, stop, language, once), daemon=True)
    thread.start()
    return thread
