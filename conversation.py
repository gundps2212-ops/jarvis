"""Turn-taking voice session: speak, listen, execute, speak again."""
import datetime
import os
import queue
import re
import subprocess
import webbrowser
from urllib.parse import urlencode
from voice import parse_command, resolve_app, NAMES
from media import media_intent
from browser_control import browser_intent
from brain import ai_intent
from windows_control import windows_action, execute
from natural_search import search_intent, clean, search_category, google_url
from pc_control import pc_intent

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

SMALL_TALK = {
    "greeting": ("hi", "hey", "hello", "हाय", "हाई", "हॅलो", "हेलो", "हॅय", "हे", "नमस्कार", "नमस्ते", "नमस्कार सर"),
    "wellbeing": ("how are you", "कसा आहेस", "कसे आहात", "कसा आहे", "तू कसा आहेस", "कैसे हो", "आप कैसे हैं"),
    "identity": ("who are you", "what is your name", "तू कोण आहेस", "तू कोण आहे", "तुझे नाव काय", "तुझं नाव काय", "तुझं नाव काय आहे", "तुम कौन हो", "तुम्हारा नाम क्या है"),
    "thanks": ("thanks", "thank you", "थँक्यू", "थँक यू", "धन्यवाद", "शुक्रिया"),
    "help": ("what can you do", "what can you do for me", "तू काय करू शकतोस", "तू काय करू शकतो", "काय करू शकतोस", "तुम क्या कर सकते हो", "help", "मदत"),
}
SMALL_REPLIES = {
    "mr-IN": {"wellbeing": "मी छान आहे सर.", "identity": "मी जार्विस, तुमचा वैयक्तिक संगणक सहाय्यक आहे.", "thanks": "तुमचे स्वागत आहे सर.", "help": "मी ॲप्स उघडू शकतो, गुगलवर शोध घेऊ शकतो आणि वेळ सांगू शकतो."},
    "hi-IN": {"wellbeing": "मैं ठीक हूँ सर।", "identity": "मैं जार्विस, आपका निजी कंप्यूटर सहायक हूँ।", "thanks": "आपका स्वागत है सर।", "help": "मैं ऐप खोल सकता हूँ, गूगल पर खोज सकता हूँ और समय बता सकता हूँ।"},
    "en-IN": {"wellbeing": "I am doing well, sir.", "identity": "I am Jarvis, your personal desktop assistant.", "thanks": "You are welcome, sir.", "help": "I can open apps, search Google and tell you the time."},
}

def small_talk_intent(words):
    text = " ".join(re.sub(r"[,.!?।]+", " ", words.casefold()).split())
    names = NAMES
    text = re.sub(r"^" + names + r"\s+", "", text)
    text = re.sub(r"\s+" + names + r"$", "", text)
    if re.fullmatch(names, text):
        return "greeting"
    return next((key for key, variants in SMALL_TALK.items() if text in variants), None)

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

def run_session(events, stop, language, discover, web_apps, browser, brain, pc, vision_speech):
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
        local = None
        if os.environ.get("JARVIS_STT", "").lower() == "local":
            put("status", "LOADING LOCAL WHISPER")
            from local_stt import Transcriber, recognize_audio
            local = Transcriber(model=os.environ.get("JARVIS_WHISPER_MODEL", "base"),
                                device="cpu", compute_type="int8",
                                language=language.split("-")[0],
                                hints="Jarvis, YouTube, Chrome, VS Code, WhatsApp, Python")
        recognizer = sr.Recognizer()
        recognizer.operation_timeout = 10
        apps = {name: ("web", url) for name, url in web_apps.items()}
        apps.update(discover())
        if stop.is_set():
            return
        with sr.Microphone() as source:
            recognizer.adjust_for_ambient_noise(source, duration=0.7)
        spoken_answers = queue.Queue()
        planned_actions = queue.Queue()
        pending_plan = None
        plan_waiting = False
        pending_search = False
        last_google_query = None
        pending_category = 'all'
        def submit_ai(prompt, plan=False):
            nonlocal plan_waiting
            if plan and plan_waiting:
                put("task", "An AI action or answer is already being prepared.")
                return
            planner = (planned_actions, list(apps)) if plan else None
            if brain.submit(prompt, speaker.language, events, stop, spoken_answers, planner):
                if plan:
                    plan_waiting = True
                put("task", "AI request submitted. You can keep giving commands.")
                say("I am working on your question." if speaker.language == "en-IN" else p[4])
            else:
                put("task", "AI task queue is full.")
        say(p[0], display[0])
        while not stop.is_set():
            try:
                token, visual_reply = vision_speech.get_nowait()
                if token is stop:
                    say(visual_reply)
            except queue.Empty:
                pass
            try:
                response = spoken_answers.get_nowait()
                if not isinstance(response, tuple):
                    plan_waiting = False
                    say(response)
                else:
                    say(response[1])
            except queue.Empty:
                pass
            try:
                proposed = planned_actions.get_nowait()
                plan_waiting = False
                pending_plan = proposed
                action, target = proposed
                question = {"en-IN": "Should I", "mr-IN": "मी हे करू का", "hi-IN": "क्या मैं यह करूँ"}[speaker.language]
                say(question + " " + action + " " + target + "?",
                    "Confirm: " + action + " " + target + " — yes or no")
            except queue.Empty:
                pass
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
                if local is not None:
                    words = recognize_audio(local, audio)
                    if not words:
                        continue
                else:
                    words = recognizer.recognize_google(audio, language=language)
            except sr.UnknownValueError:
                # Ignore unintelligible background noise; don't overwrite successful replies.
                continue
            except sr.RequestError as exc:
                put("reply", "Speech recognition unavailable. Check Internet and press Resume.")
                break
            if stop.is_set():
                break
            put("heard", words)
            normalized = words.casefold().strip(" .,!।?")
            if pending_plan:
                action, target = pending_plan
                pending_plan = None
                if clean(words) in ("yes", "yes do it", "confirm", "हो", "हो कर", "हां", "हाँ", "हा", "येस", "करो", "हां करो"):
                    if stop.is_set():
                        break
                    if action == "open":
                        if target.casefold() == "youtube":
                            browser.submit("open", "https://www.youtube.com/", events, stop)
                        else:
                            try:
                                launch(*apps[target])
                                say(p[4], display[4])
                            except (OSError, RuntimeError, ValueError):
                                say(p[5], display[5])
                        continue
                    if action == "search":
                        if browser.submit("google", google_url(target), events, stop):
                            last_google_query = target
                            put("task", "Google search: " + target)
                        else:
                            put("task", "Browser task queue is full.")
                        continue
                    elif action == "play":
                        if not browser.submit("play", target, events, stop):
                            put("task", "Browser task queue is full.")
                        continue
                    elif action == "control":
                        words = target
                    normalized = clean(words)
                elif clean(words) in ("no", "cancel", "नको", "नाही", "नहीं", "नो", "रद्द कर"):
                    say(p[4], display[4])
                    continue
                else:
                    put("task", "Previous proposed action cancelled.")
            command = parse_command(words, require_wake=False)
            if normalized in ("stop", "pause", "bye", "बंद कर", "थांब", "बस", "रुको"):
                command = ("stop", "")
            if command and command[0] == "stop":
                say(p[6], display[6])
                break
            if pending_search and clean(words) in ('cancel', 'never mind', 'रद्द कर', 'रद्द करो', 'नको'):
                pending_search = False
                say(p[4], display[4])
                continue
            vision_words = clean(words)
            if vision_words in ("analyze screen", "describe screen", "explain screen", "look at my screen", "explain this error", "स्क्रीन समजावून सांग", "स्क्रीन बघ", "स्क्रीन देखो"):
                put("vision_request", words)
                continue
            if vision_words.startswith(("edit project ", "edit selected file ", "प्रोजेक्ट एडिट कर ", "फाइल एडिट कर ")):
                put("edit_request", words)
                continue
            desktop_action = pc_intent(words)
            if desktop_action:
                action, value = desktop_action
                if pc.submit(action, value, events, stop, spoken_answers):
                    put("task", "PC request: " + action.replace("_", " "))
                else:
                    put("task", "PC task queue is full.")
                continue
            category = search_category(words)
            if category is not None:
                pending_search = False
                if not last_google_query:
                    pending_search = True
                    pending_category = category
                    prompts = {"mr-IN": "काय शोधू?", "hi-IN": "क्या खोजूँ?", "en-IN": "What should I search for?"}
                    say(prompts[speaker.language], prompts[language])
                else:
                    try:
                        if not stop.is_set():
                            if not browser.submit("google", google_url(last_google_query, category), events, stop):
                                raise RuntimeError("Browser task queue is full")
                            put("task", "Google " + category + ": " + last_google_query)
                            say(p[4], display[4])
                    except (OSError, RuntimeError):
                        say(p[5], display[5])
                continue
            search = search_intent(words)
            if pending_search and search is None and not command and not browser_intent(words) and not windows_action(words):
                search = clean(words)
            selected_category = pending_category if pending_search else 'all'
            pending_search = False
            pending_category = 'all'
            if search is not None:
                if not search:
                    pending_search = True
                    prompts = {"mr-IN": "काय शोधू?", "hi-IN": "क्या खोजूँ?", "en-IN": "What should I search for?"}
                    say(prompts[speaker.language], prompts[language])
                else:
                    try:
                        if not stop.is_set():
                            if not browser.submit("google", google_url(search, selected_category), events, stop):
                                raise RuntimeError("Browser task queue is full")
                            last_google_query = search
                            put("task", "Google search: " + search)
                            say(p[4] + " " + p[1], display[4] + " " + search + ". " + display[1])
                    except (OSError, RuntimeError):
                        say(p[5], display[5])
                continue
            win = windows_action(words)
            if win:
                try:
                    if not stop.is_set():
                        execute(win)
                        say(p[4], display[4])
                except (OSError, RuntimeError, ValueError):
                    say(p[5], display[5])
                continue
            control = browser_intent(words)
            if control:
                if browser.submit(control, "", events, stop):
                    put("task", "Browser command requested: " + control)
                else:
                    put("task", "Browser task queue is full.")
                continue
            prompt = ai_intent(words)
            if prompt:
                submit_ai(prompt)
                continue
            if normalized in ("open latest answer", "open answer", "answer open kar", "उत्तर उघड", "आन्सर ओपन कर"):
                put("open_answer", None)
                continue
            media = media_intent(words)
            if media:
                action, query = media
                if browser.submit(action, query, events, stop):
                    put("task", "YouTube request submitted: " + query)
                else:
                    put("task", "Browser task queue is full.")
                continue
            if command and command[0] == "open":
                name = resolve_app(command[1], apps)
                if not name:
                    submit_ai(words, plan=True)
                    continue
                try:
                    if stop.is_set():
                        break
                    if name.casefold() == "youtube":
                        if not browser.submit("open", "https://www.youtube.com/", events, stop):
                            put("task", "Browser task queue is full.")
                        continue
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
            intent = small_talk_intent(words)
            if intent == "greeting":
                say(p[0], display[0])
            elif intent:
                say(SMALL_REPLIES[speaker.language][intent] + " " + p[1],
                    SMALL_REPLIES[language][intent] + " " + display[1])
            else:
                # Ollama can answer or propose an allowlisted action; confirmation is required.
                submit_ai(words, plan=True)
    except Exception as exc:
        put("reply", f"Microphone or setup error: {exc}. Check setup and press Resume.")
    finally:
        put("done", None)
