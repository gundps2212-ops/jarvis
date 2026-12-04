"""Optional local AI: answers and code drafts, never executes generated code."""
import json
import os
import queue
import re
import threading
from datetime import datetime
from pathlib import Path
from urllib.request import Request, urlopen
from voice import WAKE
from ollama_router import installed_model, validated_plan, plan_prompt

def ai_intent(words):
    s = re.sub(r"^" + WAKE + r"\s+", "", words.strip(), flags=re.I)
    match = re.match(r"^(?:ask ai|ask jarvis|write code|generate code|create code|coding|explain|कोड लिही|कोड बनव|कोड तयार कर|समजावून सांग|ए आय|आस्क ए आय|राइट कोड|राईट कोड)(?:\s+|$)(.*)", s, re.I)
    return s if match else None

class BrainWorker:
    def __init__(self):
        self.jobs = queue.Queue(maxsize=3)
        self.thread = None
        self.history = []

    def submit(self, prompt, language, events, cancel, spoken=None, planner=None):
        try:
            self.jobs.put_nowait((prompt, language, events, cancel, spoken, planner))
        except queue.Full:
            return False
        if not self.thread or not self.thread.is_alive():
            self.thread = threading.Thread(target=self.run, daemon=True)
            self.thread.start()
        return True

    def run(self):
        while True:
            try:
                prompt, language, events, cancel, spoken, planner = self.jobs.get()
            except queue.Empty:
                return
            if cancel.is_set():
                continue
            try:
                lang = {"mr-IN":"Marathi", "hi-IN":"Hindi", "en-IN":"English"}[language]
                system = {"role":"system","content":f"Be a helpful personal coding and research assistant. Answer in {lang} unless the user requests otherwise. Clearly distinguish uncertainty. You cannot browse or control the computer. For ordinary questions give a concise answer suitable for speech. For code requests provide code drafts only; never claim execution."}
                model = installed_model()
                events.put(('model', model))
                messages = [system] + self.history[-4:] + [{"role":"user","content":prompt}]
                payload = {"model":model,"messages":messages,"stream":False,"options":{"num_ctx":2048,"num_predict":1024}}
                if planner is not None:
                    plans, apps = planner
                    payload["messages"] = [{"role":"system","content":plan_prompt(apps, lang)}] + self.history[-2:] + [{"role":"user","content":prompt}]
                    payload["format"] = "json"
                    payload["options"]["temperature"] = 0
                req = Request("http://127.0.0.1:11434/api/chat",
                              data=json.dumps(payload).encode(),
                              headers={"Content-Type":"application/json"})
                with urlopen(req, timeout=180) as response:
                    answer = json.load(response)["message"]["content"]
                if cancel.is_set():
                    continue
                if planner is not None:
                    try:
                        result = json.loads(answer)
                    except (ValueError, TypeError):
                        result = None
                    plan = validated_plan(result, apps)
                    if plan:
                        plans.put(plan)
                        events.put(("task", "Action proposed. Waiting for voice confirmation."))
                        continue
                    if isinstance(result, dict) and result.get("action") == "answer" and isinstance(result.get("target"), str):
                        answer = result["target"]
                    else:
                        answer = {"en-IN":"I could not safely interpret that request. Please describe what you want.", "hi-IN":"अनुरोध समझ नहीं आया। फिर से बताइए।", "mr-IN":"विनंती नीट समजली नाही. पुन्हा सांगा."}[language]
                root = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "JarvisAI" / "answers"
                root.mkdir(parents=True, exist_ok=True)
                path = root / ("answer_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f") + ".md")
                path.write_text("# Request\n\n" + prompt + "\n\n# AI draft\n\n" + answer, encoding="utf-8")
                self.history += [{"role":"user","content":prompt},{"role":"assistant","content":answer}]
                self.history = self.history[-4:]
                events.put(("answer", (str(path), answer)))
                events.put(("task", "AI answer ready. Use Open latest answer."))
                if spoken is not None:
                    summary = re.sub(r"```[\s\S]*?```", " ", answer).strip()
                    summary = re.sub(r"[*#`]", "", summary)
                    if len(summary) > 700:
                        summary = summary[:700].rsplit(" ", 1)[0] + "..."
                    spoken.put(summary or {"en-IN":"Your code draft is saved.", "hi-IN":"कोड तैयार है।", "mr-IN":"कोड तयार आहे."}[language])
            except Exception as exc:
                if not cancel.is_set():
                    events.put(("task", "AI unavailable. Check Ollama and installed models. " + str(exc)[:100]))
                    if spoken is not None:
                        spoken.put({"en-IN":"The local AI is unavailable. Please start Ollama, or ask me to search Google.", "hi-IN":"स्थानीय ए आई उपलब्ध नहीं है। गूगल पर खोजने को कहें।", "mr-IN":"स्थानिक ए आय उपलब्ध नाही. गुगलवर शोधायला सांगा."}[language])
