"""A dedicated browser worker. All Playwright calls stay on its own thread."""
import os
import queue
import re
import threading
from pathlib import Path
from urllib.parse import urlsplit
from media import video_url, search_url
from voice import WAKE

def browser_intent(words):
    s = " ".join(re.sub(r"[,.!?।]+", " ", words.casefold()).split())
    s = re.sub(r"^" + WAKE + r"\s+", "", s)
    s = re.sub(r"^(?:please|प्लीज|कृपया)\s+", "", s)
    s = re.sub(r"\s+(?:please|प्लीज|कृपया)$", "", s)
    groups = {
        "skip": ("skip ad", "skip ads", "skip the ad", "skip the add", "skip the ads", "skip add", "स्किप ऍड", "स्किप द ॲड", "स्किप द अॅड", "स्किप द एड", "स्किप द ॲड्स", "अॅड स्किप कर", "जाहिरात स्किप कर", "एड स्किप कर", "ॲड स्किप कर"),
        "pause": ("pause video", "pause music", "pause youtube", "pause song", "व्हिडिओ थांबव", "गाणं थांबव", "गाणे थांबव", "पॉज व्हिडिओ"),
        "resume": ("resume video", "resume music", "play video", "resume youtube", "गाणं चालू कर", "व्हिडिओ चालू कर", "प्ले व्हिडिओ"),
        "mute": ("mute video", "mute youtube", "म्यूट व्हिडिओ"),
        "unmute": ("unmute video", "unmute youtube", "अनम्यूट व्हिडिओ"),
    }
    return next((k for k, v in groups.items() if s in v), None)

def is_youtube(url):
    host = (urlsplit(url).hostname or "").lower()
    return host == "youtube.com" or host.endswith(".youtube.com")

class BrowserWorker:
    def __init__(self):
        self.jobs = queue.Queue(maxsize=12)
        self.closed = threading.Event()
        self.thread = None

    def submit(self, action, value, events, cancel):
        if self.closed.is_set():
            return False
        try:
            self.jobs.put_nowait((action, value, events, cancel))
        except queue.Full:
            return False
        if not self.thread or not self.thread.is_alive():
            self.thread = threading.Thread(target=self.run, daemon=True)
            self.thread.start()
        return True

    def close(self):
        self.closed.set()

    def run(self):
        pw = context = page = None
        try:
            while not self.closed.is_set():
                try:
                    action, value, events, cancel = self.jobs.get(timeout=0.4)
                except queue.Empty:
                    continue
                if cancel.is_set():
                    continue
                def report(message):
                    if not cancel.is_set():
                        events.put(("task", message))
                try:
                    if action in ("open", "play", "search"):
                        url = value
                        if action == "play":
                            url, _ = video_url(value)
                        elif action == "search":
                            url = search_url(value)
                        if cancel.is_set() or self.closed.is_set():
                            continue
                        if not is_youtube(url):
                            raise ValueError("Only YouTube URLs are allowed.")
                        if pw is None:
                            from playwright.sync_api import sync_playwright
                            pw = sync_playwright().start()
                        if context is None:
                            root = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "JarvisAI" / "browser"
                            root.mkdir(parents=True, exist_ok=True)
                            context = pw.chromium.launch_persistent_context(str(root), channel="msedge", headless=False, timeout=20000)
                            context.set_default_timeout(2500)
                        if page is None or page.is_closed():
                            page = context.pages[0] if context.pages else context.new_page()
                        page.goto(url, wait_until="domcontentloaded", timeout=15000)
                        report("YouTube opened in JARVIS browser.")
                        continue
                    if page is None or page.is_closed() or not is_youtube(page.url):
                        report("First open YouTube using JARVIS.")
                        continue
                    if action == "skip":
                        # Click only the site's own visible Skip button. Never bypass unskippable ads.
                        buttons = page.locator("button.ytp-ad-skip-button, button.ytp-ad-skip-button-modern, button.ytp-skip-ad-button")
                        candidates = [buttons.nth(i) for i in range(min(buttons.count(), 10))]
                        candidates += [page.get_by_role("button", name=re.compile(r"^(?:skip ad|skip ads|skip|जाहिरात वगळा|विज्ञापन छोड़ें)$", re.I)).first]
                        clicked = False
                        for button in candidates:
                            if button.is_visible() and button.is_enabled():
                                if cancel.is_set() or self.closed.is_set():
                                    break
                                button.click(timeout=1500)
                                clicked = True
                                break
                        report("Skip button clicked." if clicked else "No skippable ad button is available yet.")
                    elif action in ("pause", "resume", "mute", "unmute"):
                        video = page.locator("video").first
                        if not video.count():
                            report("No video is available.")
                            continue
                        if cancel.is_set() or self.closed.is_set():
                            continue
                        if action == "pause":
                            video.evaluate("(v) => v.pause()")
                        elif action == "resume":
                            video.evaluate("(v) => v.play()")
                        else:
                            video.evaluate("(v, muted) => { v.muted = muted; }", action == "mute")
                        report("Video control: " + action)
                except Exception as exc:
                    report("Browser action failed: " + str(exc)[:180])
                    if context is not None:
                        try:
                            if not context.pages:
                                context.close()
                                context = page = None
                        except Exception:
                            context = page = None
        finally:
            if context:
                try:
                    context.close()
                except Exception:
                    pass
            if pw:
                try:
                    pw.stop()
                except Exception:
                    pass
