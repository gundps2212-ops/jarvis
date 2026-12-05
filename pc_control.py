"""Explicit Windows desktop commands. No administrator or arbitrary shell access."""
import os
import re
import sys
import queue
import threading
import subprocess
from pathlib import Path
from datetime import datetime
from natural_search import clean
from voice import WAKE

SIMPLE = {
    "system status": "status", "computer status": "status", "check system": "status",
    "battery status": "status", "how much ram": "status", "बॅटरी किती आहे": "status",
    "लॅपटॉप स्टेटस": "status", "सिस्टम स्टेटस": "status",
    "take screenshot": "screenshot", "स्क्रीनशॉट घे": "screenshot", "स्क्रीनशॉट लो": "screenshot",
    "read screen": "screen", "what is on my screen": "screen", "what's on my screen": "screen",
    "स्क्रीन वाच": "screen", "स्क्रीन रीड कर": "screen",
    "list windows": "windows", "show open windows": "windows",
    "lock computer": "lock", "lock pc": "lock", "लॅपटॉप लॉक कर": "lock",
    "shutdown computer": "shutdown", "shutdown pc": "shutdown", "शटडाउन कर": "shutdown",
    "restart computer": "restart", "restart pc": "restart", "रीस्टार्ट कर": "restart",
    "cancel shutdown": "cancel_shutdown",
    "open downloads": "downloads", "open documents": "documents",
    "open desktop folder": "desktop", "open pictures": "pictures",
    "minimize window": "minimize", "maximize window": "maximize",
    "close current window": "close_window", "close window": "close_window",
    "scroll desktop down": "scroll_down", "scroll desktop up": "scroll_up",
}
KEYS = {"ctrl+s", "ctrl+c", "ctrl+v", "ctrl+z", "ctrl+a", "ctrl+f", "alt+tab",
        "enter", "escape", "tab", "up", "down", "left", "right", "f5", "pageup", "pagedown"}
APPROVAL = {"shutdown", "restart", "lock", "close_window", "type", "keys", "click", "mouse_click"}

def pc_intent(words):
    s = clean(words)
    if s in SIMPLE:
        return SIMPLE[s], ""
    # Preserve typed text and filenames rather than lowercasing their content.
    raw = re.sub(r"^" + WAKE + r"\s+", "", words.strip(), flags=re.I)
    if re.search(r"(?:^|\s)(?:don't|do not|never|नको|मत|नहीं)(?:\s|$)", s):
        return None
    m = re.fullmatch(r"(?:find file|search file|फाइल शोध|फाइल ढूंढो)\s+(.+)", s)
    if m:
        return "find", m[1][:150]
    m = re.fullmatch(r"(?:switch to window|focus window)\s+(.+)", s)
    if m:
        return "focus", m[1][:120]
    m = re.fullmatch(r"(?:press keys|press)\s+(.+)", s)
    if m:
        key = m[1].replace("control", "ctrl").replace(" plus ", "+")
        key = re.sub(r"^(ctrl|alt)\s+([a-z]+)$", r"\1+\2", key).replace(" ", "")
        if key in KEYS:
            return "keys", key
    m = re.match(r"^(?:type text|type|टाइप कर|टाइप करो)\s+(.+)$", raw, re.I)
    if m:
        return "type", m[1][:500]
    m = re.fullmatch(r"(?:click button|click on button|बटन क्लिक कर)\s+(.+)", s)
    if m:
        return "click", m[1][:100]
    m = re.fullmatch(r"(?:move mouse to|click at)\s+(\d{1,5})\s+(\d{1,5})", s)
    if m:
        return ("mouse_click" if s.startswith("click") else "mouse_move"), m[1]+","+m[2]
    return None

def roots():
    home = Path.home()
    return [p for p in [home/"Desktop", home/"Documents", home/"Downloads", home/"Pictures",
            Path("D:/study")] if p.is_dir()]

def find_files(query, cancel):
    matches = []
    visited = 0
    for root in roots():
        for folder, dirs, files in os.walk(root, followlinks=False):
            if cancel.is_set():
                return matches
            dirs[:] = [d for d in dirs if not d.startswith(".") and d.lower() not in
                       {"node_modules", "venv", "library", "__pycache__", "dist", "build"}]
            visited += len(files)
            for name in files:
                if query.casefold() in name.casefold():
                    matches.append(str(Path(folder)/name))
                    if len(matches) >= 20:
                        return matches
            if visited > 100000:
                return matches
    return matches

def active_window():
    from pywinauto import Desktop
    import ctypes
    hwnd = ctypes.windll.user32.GetForegroundWindow()
    return Desktop(backend="uia").window(handle=hwnd)

def foreground_handle():
    import ctypes
    return int(ctypes.windll.user32.GetForegroundWindow())

def execute_pc(action, value, cancel, expected_hwnd=None):
    if sys.platform != "win32":
        raise RuntimeError("Windows required.")
    if cancel.is_set():
        return "Cancelled."
    if action == "status":
        import psutil
        ram = psutil.virtual_memory()
        battery = psutil.sensors_battery()
        disk = psutil.disk_usage(Path.home().anchor)
        return f"CPU {psutil.cpu_percent(interval=0.3)}%. RAM {ram.percent}% used. System drive {disk.percent}% used. Battery " + (f"{battery.percent:.0f}%." if battery else "not available.")
    if action == "screenshot":
        from PIL import ImageGrab
        folder = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "JarvisAI" / "screenshots"
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / ("screen_"+datetime.now().strftime("%Y%m%d_%H%M%S_%f")+".png")
        ImageGrab.grab().save(path)
        return "Screenshot saved locally: " + str(path)
    if action == "find":
        results = find_files(value, cancel)
        return "\n".join(results) if results else "No matching files found in the configured folders."
    if action in ("downloads", "documents", "desktop", "pictures"):
        path = Path.home()/action.capitalize()
        if not path.is_dir():
            raise RuntimeError("Folder not found: " + str(path))
        os.startfile(str(path))
        return "Opened " + str(path)
    if action == "windows":
        from pywinauto import Desktop
        titles = [w.window_text() for w in Desktop(backend="uia").windows() if w.window_text()]
        return "Open windows:\n" + "\n".join(titles[:25])
    if action == "focus":
        from pywinauto import Desktop
        matches = [w for w in Desktop(backend="uia").windows() if value in w.window_text().casefold()]
        if len(matches) != 1:
            return "Window not found or ambiguous. Say its full title."
        matches[0].set_focus()
        return "Focused " + matches[0].window_text()
    if action == "screen":
        w = active_window()
        elements = []
        for element in w.descendants()[:250]:
            try:
                if not element.is_visible():
                    continue
                info = element.element_info
                if info.control_type in ("Text", "Button", "Hyperlink", "TabItem", "MenuItem", "CheckBox"):
                    text = (info.name or "").strip()
                    if text and text not in elements:
                        elements.append(text[:180])
            except Exception:
                continue
        return ("Active window: " + w.window_text() + "\n" + "\n".join(elements[:40]))[:3500]
    if action in ("shutdown", "restart", "cancel_shutdown"):
        args = {"shutdown":["/s","/t","0"], "restart":["/r","/t","0"], "cancel_shutdown":["/a"]}[action]
        subprocess.run(["shutdown.exe", *args], check=True, capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
        return "Shutdown cancelled." if action == "cancel_shutdown" else "Windows power action requested without forced app closure."
    if action == "lock":
        import ctypes
        if not ctypes.windll.user32.LockWorkStation():
            raise RuntimeError("Could not lock workstation.")
        return "Lock requested."
    if expected_hwnd is not None and foreground_handle() != expected_hwnd:
        return "Cancelled: the active window changed."
    if action in ("minimize", "maximize", "close_window"):
        w = active_window()
        if action == "minimize":
            w.minimize()
        elif action == "maximize":
            w.maximize()
        else:
            w.close()
        return action.replace("_", " ") + " requested."
    if action == "click":
        w = active_window()
        hits = [e for e in w.descendants(control_type="Button") if
                e.is_visible() and e.is_enabled() and e.window_text().strip().casefold() == value]
        if len(hits) != 1:
            return "No unique visible button matches that name."
        if not cancel.is_set() and (expected_hwnd is None or foreground_handle() == expected_hwnd):
            hits[0].click_input()
            return "Clicked " + value
        return "Cancelled."
    import pyautogui as pg
    pg.FAILSAFE = True
    if action == "keys" and value in KEYS:
        pg.hotkey(*value.split("+"))
    elif action == "type":
        if not value.isascii():
            return "Unicode dictation is not supported by this keyboard mode."
        pg.write(value, interval=0.025)
    elif action in ("scroll_down", "scroll_up"):
        pg.scroll(-5 if action == "scroll_down" else 5)
    elif action in ("mouse_move", "mouse_click"):
        x,y = map(int, value.split(","))
        width,height = pg.size()
        if not (0 <= x < width and 0 <= y < height):
            return "Coordinates outside the primary screen."
        pg.moveTo(x,y,duration=0.3)
        if action == "mouse_click" and not cancel.is_set():
            pg.click()
    else:
        raise ValueError("Unsupported PC action")
    return "Completed: " + action.replace("_", " ")

class PCWorker:
    def __init__(self):
        self.jobs = queue.Queue(maxsize=5)
        self.thread = threading.Thread(target=self.run, daemon=True)
        self.thread.start()

    def submit(self, action, value, events, cancel, spoken):
        try:
            hwnd = foreground_handle() if action in {"close_window","type","keys","click","mouse_click"} else None
            self.jobs.put_nowait((action,value,events,cancel,spoken,hwnd))
            return True
        except queue.Full:
            return False

    def run(self):
        while True:
            action,value,events,cancel,spoken,hwnd = self.jobs.get()
            if cancel.is_set():
                continue
            try:
                if action in APPROVAL:
                    accepted = threading.Event()
                    decision = []
                    events.put(("pc_approval", (action,value,accepted,decision)))
                    while not accepted.wait(0.2):
                        if cancel.is_set():
                            break
                    if cancel.is_set() or not decision or not decision[0]:
                        continue
                    if hwnd is not None and foreground_handle() != hwnd:
                        from pywinauto import Desktop
                        Desktop(backend="uia").window(handle=hwnd).set_focus()
                        if foreground_handle() != hwnd:
                            raise RuntimeError("Could not restore original target window.")
                result = execute_pc(action,value,cancel,hwnd)
                if not cancel.is_set():
                    events.put(("pc_result",result))
                    if action not in ("screen","find","windows"):
                        spoken.put(("pc", result[:220]))
                    else:
                        spoken.put(("pc", "The result is available in JARVIS. Open PC result to view it."))
            except Exception as exc:
                if not cancel.is_set():
                    events.put(("pc_result","PC action failed: "+str(exc)[:250]))
                    spoken.put(("pc", "The computer action failed. Check the displayed result."))
