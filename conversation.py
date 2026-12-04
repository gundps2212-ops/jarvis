"""Turn-taking voice session: speak, listen, execute, speak again."""
import datetime
import os
import subprocess
import webbrowser
from urllib.parse import urlencode
from voice import parse_command, resolve_app

PHRASES = {
    "mr-IN": ("नमस्कार सर. मी जार्विस. तुमच्यासाठी काय करू?",
              "आणखी काय करू?", "मला समजले नाही. पुन्हा सांगा.",
              "हे ॲप सापडले नाही. कृपया पूर्ण नाव सांगा.",
              "ठीक आहे सर.", "क्षमस्व, काम करता आले नाही.",
              "ठीक आहे. ऐकणे बंद करत आहे."),
    "hi-IN": ("नमस्ते सर। मैं जार्विस हूँ। आपके लिए क्या करूँ?",
              "और क्या करूँ?", "समझ नहीं आया। फिर से बोलिए।",
              "ऐप नहीं मिला। पूरा नाम बताइए।",
              "ठीक है सर।", "माफ कीजिए, काम नहीं हो पाया।",
              "ठीक है। सुनना बंद कर रहा हूँ।"),
    "en-IN": ("Hello sir. I am Jarvis. What can I do for you?",
              "What else can I do for you?", "I did not understand. Please say it again.",
              "I could not find a unique app. Please say its full name.",
              "Certainly, sir.", "Sorry, I could not complete that task.",
              "Okay. I will stop listening."),
}

class Speaker:
    def __init__(self, language):
        self.engine = None
        self.language = "en-IN"
        try:
            import pyttsx3
            self.engine = pyttsx3.init()
            self.engine.setProperty("rate", 165)
            tags = {"mr-IN": ("marathi", "mr-in", "mr_in"),
                    "hi-IN": ("hindi", "hi-in", "hi_in"),
                    "en-IN": ("english", "en-in", "en-us", "en-gb")}
            for voice in self.engine.getProperty("voices"):
                info = (str(voice.id) + " " + str(voice.name) + " " +
                        str(voice.languages)).casefold()
                if any(tag in info for tag in tags[language]):
                    self.engine.setProperty("voice", voice.id)
                    self.language = language
                    break
        except Exception:
            self.engine = None

    def say(self, words):
        if not self.engine:
            return
        try:
            self.engine.say(words)
            self.engine.runAndWait()
        except Exception:
            self.engine = None

def launch(kind, target):
    if kind == "web":
        if not webbrowser.open(target):
            raise RuntimeError("Browser could not open")
    elif kind == "shortcut":
        os.startfile(target)
    elif kind == "app":
        os.startfile("shell:AppsFolder\\" + target)
    elif kind == "exe":
        subprocess.Popen([target])
    else:
        raise ValueError("Unknown app target")

def run_session(events, stop, language, discover, web_apps):
    def put(kind, value):
        events.put((kind, value))
    try:
        import speech_recognition as sr
        put("status", "INITIALIZING")
        speaker = Speaker(language)
        p = PHRASES[speaker.language]
        display = PHRASES[language]
        def say(spoken, shown=None):
            if stop.is_set():
                return
            put("reply", shown or spoken)
            put("status", "SPEAKING")
            speaker.say(spoken)
            if speaker.engine is None:
                put("status", "Speech output unavailable; showing replies as text")
        recognizer = sr.Recognizer()
        recognizer.operation_timeout = 10
        apps = {name: ("web", url) for name, url in web_apps.items()}
        apps.update(discover())
        if stop.is_set():
            return
        with sr.Microphone() as source:
            recognizer.adjust_for_ambient_noise(source, duration=0.7)
        say(p[0], display[0])
        while not stop.is_set():
            put("status", "LISTENING")
            try:
                with sr.Microphone() as source:
                    audio = recognizer.listen(source, timeout=6, phrase_time_limit=8)
            except sr.WaitTimeoutError:
                continue
            if stop.is_set():
                break
            put("status", "PROCESSING")
            try:
                words = recognizer.recognize_google(audio, language=language)
            except sr.UnknownValueError:
                say(p[2], display[2])
                continue
            except sr.RequestError as exc:
                put("reply", "Speech recognition unavailable. Check Internet and press Resume.")
                break
            if stop.is_set():
                break
            put("heard", words)
            normalized = words.casefold().strip(" .,!।?")
            command = parse_command(words, require_wake=False)
            if normalized in ("stop", "pause", "bye", "बंद कर", "थांब", "बस", "रुको"):
                command = ("stop", "")
            if command and command[0] == "stop":
                say(p[6], display[6])
                break
            if command and command[0] == "open":
                name = resolve_app(command[1], apps)
                if not name:
                    say(p[3], display[3])
                    continue
                try:
                    if stop.is_set():
                        break
                    launch(*apps[name])
                    say(p[4] + " " + name + ". " + p[1],
                        display[4] + " " + name + ". " + display[1])
                except (OSError, RuntimeError, ValueError):
                    say(p[5], display[5])
                continue
            if normalized in ("time", "what time is it", "किती वाजले", "वेळ किती झाली", "समय क्या है"):
                now = datetime.datetime.now().strftime("%I:%M %p")
                say(now + ". " + p[1], now + ". " + display[1])
                continue
            # Only explicit web search prefixes; search text is encoded as data.
            search = next((normalized[len(prefix):].strip() for prefix in
                           ("search google for ", "google search ", "गूगल सर्च ", "गुगल सर्च ")
                           if normalized.startswith(prefix)), None)
            if search:
                try:
                    if not stop.is_set():
                        launch("web", "https://www.google.com/search?" + urlencode({"q": search}))
                        say(p[4] + " " + p[1], display[4] + " " + display[1])
                except RuntimeError:
                    say(p[5], display[5])
                continue
            if normalized in ("hi", "hello", "नमस्कार", "हॅलो", "हेलो"):
                say(p[0], display[0])
            else:
                say(p[2], display[2])
    except Exception as exc:
        put("reply", f"Microphone or setup error: {exc}. Check setup and press Resume.")
    finally:
        put("done", None)
