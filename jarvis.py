import os
import queue
import threading
from conversation import run_session
from browser_control import BrowserWorker
from brain import BrainWorker
from pc_control import PCWorker
from advanced import AdvancedWorker, capture_screen, checked_file, apply_edit
from hud3d import draw_hud
from ollama_router import installed_model
from personal_bridge import open_workspace, personal_status
import json
import subprocess
import webbrowser
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from pathlib import Path

WEB = {
    "WhatsApp": "https://web.whatsapp.com/",
    "Instagram": "https://www.instagram.com/",
    "YouTube": "https://www.youtube.com/",
    "Gmail": "https://mail.google.com/",
    "Google": "https://www.google.com/",
    "Google Drive": "https://drive.google.com/",
    "Google Calendar": "https://calendar.google.com/",
    "GitHub": "https://github.com/",
    "ChatGPT": "https://chatgpt.com/",
    "Gemini": "https://gemini.google.com/",
    "Spotify Web": "https://open.spotify.com/",
    "Microsoft 365": "https://www.microsoft365.com/",
    "Telegram Web": "https://web.telegram.org/",
    "LinkedIn": "https://www.linkedin.com/",
}

def discover():
    apps = {}
    if os.name != "nt":
        return apps
    roots = [Path(os.environ.get(k, "")) / "Microsoft/Windows/Start Menu/Programs"
             for k in ("APPDATA", "PROGRAMDATA") if os.environ.get(k)]
    for root in roots:
        for path in root.rglob("*.lnk"):
            apps[path.stem] = ("shortcut", str(path))
    try:
        proc = subprocess.run(
            ["powershell.exe", "-NoProfile", "-Command",
             "Get-StartApps | Select-Object Name,AppID | ConvertTo-Json -Compress"],
            capture_output=True, timeout=20, text=True, encoding="utf-8", errors="replace",
            creationflags=subprocess.CREATE_NO_WINDOW)
        data = json.loads(proc.stdout)
        for item in ([data] if isinstance(data, dict) else data or []):
            if item.get("Name") and item.get("AppID"):
                apps.setdefault(item["Name"], ("app", item["AppID"]))
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    for name, exe in {"Calculator": "calc.exe", "Notepad": "notepad.exe",
                      "File Explorer": "explorer.exe", "PowerShell": "powershell.exe",
                      "Task Manager": "taskmgr.exe"}.items():
        apps.setdefault(name, ("exe", exe))
    return apps

class Jarvis(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("JARVIS | Advanced AI v1.0")
        self.geometry("900x780")
        self.minsize(720, 650)
        self.configure(bg="#06131e")
        self.events = queue.Queue()
        self.integration_events = queue.Queue()
        self.stop = threading.Event()
        self.worker = None
        self.browser = BrowserWorker()
        self.brain = BrainWorker()
        self.pc = PCWorker()
        self.advanced = AdvancedWorker()
        self.advanced_cancel = threading.Event()
        self.vision_speech = queue.Queue()
        self.project_root = None
        self.project_file = None
        self.project_label = tk.StringVar(value='No project file selected')
        self.edit_preview = None
        self.pc_result = ''
        self.latest_text = ''
        self.latest_answer = None
        self.task = tk.StringVar(value="No active task")
        self.model_status = tk.StringVar(value="Checking local AI...")
        self.restart_requested = False
        self.language = tk.StringVar(value="mr-IN")
        self.status = tk.StringVar(value="INITIALIZING")
        self.heard = tk.StringVar(value="")
        self.reply = tk.StringVar(value="Hello sir. What can I do for you?")
        self.config_path = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "JarvisAI" / "settings.json"
        self.local_mode = os.environ.get("JARVIS_STT", "").lower() == "local"
        self.consent_key = "local_mic_consent" if self.local_mode else "online_mic_consent"
        self.settings = {}
        self.consent = False
        try:
            settings = json.loads(self.config_path.read_text(encoding="utf-8"))
            self.settings = settings if isinstance(settings, dict) else {}
            self.consent = self.settings.get(self.consent_key) is True
            if settings.get("language") in ("mr-IN", "hi-IN", "en-IN"):
                self.language.set(settings["language"])
        except (OSError, ValueError, AttributeError):
            pass
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TButton", background="#123449", foreground="#e3f8ff", bordercolor="#28536a", padding=6)
        style.map("TButton", background=[("active", "#20536a")])
        tk.Label(self, text="J A R V I S", font=("Segoe UI", 24, "bold"),
                 bg="#06131e", fg="#47e9ff").pack(pady=(8, 0))
        tk.Label(self, text="LOCAL AI   /   DESKTOP COMMAND CENTER", bg="#06131e",
                 fg="#9ccbd7").pack(pady=4)
        self.canvas = tk.Canvas(self, width=520, height=230, bg="#06131e", highlightthickness=0)
        self.canvas.pack(fill="x", padx=20)
        self.angle = 0
        tk.Label(self, textvariable=self.status, bg="#06131e", fg="#47e9ff",
                 font=("Segoe UI", 12, "bold"), wraplength=660).pack(pady=4)
        tk.Label(self, textvariable=self.reply, bg="#06131e", fg="#e3f8ff",
                 font=("Segoe UI", 12), wraplength=760).pack(pady=3)
        tk.Label(self, textvariable=self.heard, bg="#06131e", fg="#9ccbd7",
                 wraplength=650).pack(pady=4)
        controls = tk.Frame(self, bg="#06131e")
        controls.pack(pady=4)
        selector = ttk.Combobox(controls, textvariable=self.language, state="readonly",
                     values=("mr-IN", "hi-IN", "en-IN"), width=9)
        selector.pack(side="left", padx=5)
        selector.bind("<<ComboboxSelected>>", self.change_language)
        ttk.Button(controls, text="Resume", command=self.start).pack(side="left", padx=5)
        ttk.Button(controls, text="Pause microphone", command=self.pause).pack(side="left", padx=5)
        ttk.Button(controls, text="Revoke mic consent", command=self.revoke).pack(side="left", padx=5)
        tk.Label(self, textvariable=self.task, bg="#06131e", fg="#a5e7ec",
                 wraplength=740).pack(pady=6)
        tk.Label(self, textvariable=self.model_status, bg="#06131e", fg="#9ccbd7", wraplength=720).pack(pady=2)
        tools = tk.Frame(self, bg="#06131e")
        tools.pack(pady=4)
        ttk.Button(tools, text="Open latest answer", command=self.open_answer).pack(side="left", padx=4)
        ttk.Button(tools, text="View PC result", command=self.view_pc_result).pack(side="left", padx=4)
        ttk.Button(tools, text="Save code draft", command=self.save_code).pack(side="left", padx=4)
        ttk.Button(tools, text="Analyze screen", command=lambda: self.vision("Describe the visible screen and explain any errors.")).pack(side="left", padx=4)
        project = tk.Frame(self, bg="#06131e")
        project.pack(pady=3)
        ttk.Button(project, text="Select project file", command=self.select_project).pack(side="left", padx=4)
        ttk.Button(project, text="Edit selected file", command=lambda: self.request_edit(self.prompt.get())).pack(side="left", padx=4)
        tk.Label(self, textvariable=self.project_label, bg="#06131e", fg="#9ccbd7", wraplength=760).pack()
        tk.Label(self, text="AI / coding request (optional keyboard input)", bg="#06131e", fg="#9ccbd7").pack()
        self.prompt = tk.StringVar()
        entry = ttk.Entry(self, textvariable=self.prompt, width=65)
        entry.pack(pady=4)
        entry.bind("<Return>", lambda event: self.ask_ai())
        ttk.Button(self, text="Ask local AI", command=self.ask_ai).pack()
        integrations = tk.Frame(self, bg="#06131e")
        integrations.pack(pady=4)
        ttk.Button(integrations, text="Open PersonalJarvis workspace", command=self.open_personal).pack(side="left", padx=4)
        ttk.Button(integrations, text="Check PersonalJarvis", command=self.check_personal).pack(side="left", padx=4)
        self.protocol("WM_DELETE_WINDOW", self.close_window)
        self.after(60, self.animate)
        self.after(100, self.poll)
        self.after(350, self.start)
        self.after(100, self.check_model)

    def save(self):
        try:
            self.config_path.parent.mkdir(parents=True, exist_ok=True)
            self.config_path.write_text(json.dumps({
                **self.settings, self.consent_key: self.consent, "language": self.language.get()
            }), encoding="utf-8")
        except OSError:
            pass

    def change_language(self, event=None):
        self.save()
        if self.consent and self.worker and self.worker.is_alive():
            self.restart_requested = True
            self.stop.set()
            self.status.set("SWITCHING LANGUAGE")
        elif self.consent:
            self.start()

    def start(self):
        if self.worker and self.worker.is_alive():
            return
        if not self.consent:
            notice = ("Allow local microphone recognition? The initial Whisper model download requires Internet. "
                      "Audio is processed locally." if self.local_mode else
                      "Allow automatic online voice listening whenever JARVIS opens? "
                      "Microphone audio is sent to Google's speech recognition service.")
            self.consent = messagebox.askyesno("JARVIS microphone permission",
                notice + " Anyone nearby can issue commands. Pause or revoke anytime.")
            if not self.consent:
                self.status.set("MICROPHONE OFF")
                return
        self.save()
        self.stop = threading.Event()
        self.events = queue.Queue()
        self.worker = threading.Thread(target=run_session,
            args=(self.events, self.stop, self.language.get(), discover, WEB, self.browser, self.brain, self.pc, self.vision_speech),
            daemon=True)
        self.worker.start()

    def pause(self):
        self.restart_requested = False
        self.stop.set()
        self.advanced_cancel.set()
        self.edit_preview = None
        self.status.set("PAUSED")

    def revoke(self):
        self.pause()
        self.consent = False
        self.save()

    def open_personal(self):
        if not messagebox.askyesno("Separate coding workspace", "Open PersonalJarvis? JARVIS microphone will be paused to avoid overlap."):
            return
        self.pause()
        try:
            open_workspace()
        except (OSError, RuntimeError) as exc:
            self.task.set(str(exc))

    def check_model(self):
        def check():
            try:
                value = "Ollama ready • " + installed_model()
            except Exception as exc:
                value = "Ollama unavailable • " + str(exc)[:140]
            self.integration_events.put(("model_status", value))
        threading.Thread(target=check, daemon=True).start()

    def check_personal(self):
        def check():
            try:
                result = personal_status()
            except Exception as exc:
                result = str(exc)
            self.integration_events.put(result)
        threading.Thread(target=check, daemon=True).start()

    def ask_ai(self):
        prompt = self.prompt.get().strip()
        if not prompt:
            return
        if self.brain.submit(prompt, self.language.get(), self.events, self.stop):
            self.task.set("AI request submitted.")
            self.prompt.set("")
        else:
            self.task.set("AI queue full.")

    def view_pc_result(self):
        window = tk.Toplevel(self)
        window.title("JARVIS | PC result")
        window.geometry("700x440")
        output = tk.Text(window, wrap="word")
        output.pack(fill="both", expand=True)
        output.insert("1.0", self.pc_result or "No PC result yet.")
        output.config(state="disabled")

    def save_code(self):
        import re
        blocks = re.findall(r"```[^\n]*\n([\s\S]*?)```", self.latest_text)
        if len(blocks) != 1:
            messagebox.showinfo("Code draft", "A single fenced code block is required. Open the latest answer to review multiple files.")
            return
        path = filedialog.asksaveasfilename(title="Save reviewed code draft", defaultextension=".txt")
        if not path:
            return
        target = Path(path)
        if target.exists():
            messagebox.showwarning("Code draft", "Existing files are protected. Choose a new filename.")
            return
        try:
            with target.open("x", encoding="utf-8") as f:
                f.write(blocks[0])
            self.task.set("Code draft saved: " + str(target))
        except OSError as exc:
            self.task.set(str(exc))

    def advanced_token(self):
        if self.advanced_cancel.is_set():
            self.advanced_cancel = threading.Event()
        return self.advanced_cancel

    def vision(self, question):
        if not messagebox.askyesno("Local screen analysis", "Capture the primary screen once and send it to your local Ollama vision model? Hide sensitive information first."):
            return
        # Minimize so the screenshot captures the desktop rather than the assistant.
        self.iconify()
        token = self.advanced_token()
        def capture():
            if token.is_set():
                return
            try:
                image = capture_screen()
                if not self.advanced.submit("vision", (image, question, self.language.get()), self.integration_events, token):
                    self.task.set("Advanced task queue full.")
                else:
                    self.task.set("Analyzing screen locally...")
            except Exception as exc:
                self.task.set(str(exc))
            finally:
                self.deiconify()
        self.after(650, capture)

    def select_project(self):
        root = filedialog.askdirectory(title="Select the project folder")
        if not root:
            return
        file = filedialog.askopenfilename(title="Choose one source file", initialdir=root)
        if not file:
            return
        try:
            relative = str(Path(file).absolute().relative_to(Path(root).absolute()))
            checked_file(root, relative)
        except (OSError, ValueError) as exc:
            messagebox.showerror("Project", str(exc))
            return
        self.advanced_cancel.set()
        self.project_root, self.project_file = root, relative
        self.project_label.set("Project: " + Path(root).name + " / " + relative)
        self.edit_preview = None

    def request_edit(self, instruction):
        if not self.project_file:
            self.select_project()
        if not self.project_file or not instruction.strip():
            self.task.set("Select a project file and describe the desired edit.")
            return
        if not messagebox.askyesno("Local project edit", "Send this selected source file to local Ollama for a proposed edit? Review the diff before applying.\n\n" + self.project_file):
            return
        self.edit_preview = None
        if self.advanced.submit("edit", (self.project_root, self.project_file, instruction), self.integration_events, self.advanced_token()):
            self.task.set("Preparing project edit preview...")
        else:
            self.task.set("Advanced task queue full.")

    def show_edit(self, edit):
        self.edit_preview = edit
        win = tk.Toplevel(self)
        win.title("JARVIS | Review proposed changes")
        win.geometry("900x580")
        text = tk.Text(win, wrap="none", bg="#081923", fg="#d5f5ff")
        text.pack(fill="both", expand=True)
        text.insert("1.0", edit.diff() or "No changes")
        text.config(state="disabled")
        def apply():
            if self.edit_preview is not edit or self.advanced_cancel.is_set():
                messagebox.showwarning("Edit", "This preview is no longer active.")
                return
            if not messagebox.askyesno("Apply source changes", "Replace the selected file with this reviewed version? A backup will be saved. No code will be executed.", parent=win):
                return
            try:
                backup = apply_edit(edit)
                self.edit_preview = None
                self.task.set("Project file updated. Backup: " + backup)
                win.destroy()
            except Exception as exc:
                messagebox.showerror("Edit failed", str(exc), parent=win)
        ttk.Button(win, text="Apply reviewed changes + backup", command=apply).pack(pady=5)

    def open_answer(self):
        if self.latest_answer:
            try:
                os.startfile(self.latest_answer)
            except OSError as exc:
                self.task.set(str(exc))
        else:
            self.task.set("No AI answer yet.")

    def close_window(self):
        self.browser.close()
        self.advanced_cancel.set()
        self.stop.set()
        self.destroy()

    def poll(self):
        try:
            while True:
                item = self.integration_events.get_nowait()
                if isinstance(item, tuple) and item[0] == "model_status":
                    self.model_status.set(item[1])
                elif isinstance(item, tuple) and item[0] == "vision_result":
                    token, result = item[1]
                    if token is self.advanced_cancel and not token.is_set():
                        self.pc_result = result
                        self.task.set("Visual analysis complete • View PC result")
                        self.view_pc_result()
                        if self.worker and self.worker.is_alive() and not self.stop.is_set():
                            self.vision_speech.put((self.stop, result[:500]))
                elif isinstance(item, tuple) and item[0] == "edit_preview":
                    token, result = item[1]
                    if token is self.advanced_cancel and not token.is_set():
                        self.show_edit(result)
                elif isinstance(item, tuple) and item[0] == "advanced_error":
                    token, result = item[1]
                    if token is self.advanced_cancel and not token.is_set():
                        self.task.set(result)
                else:
                    self.task.set(item)
        except queue.Empty:
            pass
        try:
            while True:
                kind, value = self.events.get_nowait()
                if kind == "done":
                    if not self.restart_requested:
                        self.status.set("MICROPHONE OFF")
                elif not self.stop.is_set():
                    if kind == "status":
                        self.status.set(value)
                    elif kind == "reply":
                        self.reply.set(value)
                    elif kind == "heard":
                        self.heard.set("You: " + value)
                    elif kind == "task":
                        self.task.set(value)
                    elif kind == "model":
                        self.model_status.set("Ollama ready • " + value)
                    elif kind == "answer":
                        self.latest_answer = value[0]
                        self.latest_text = value[1]
                    elif kind == "pc_result":
                        self.pc_result = value
                        self.task.set(value.splitlines()[0][:160] + (" • View PC result" if "\n" in value else ""))
                    elif kind == "pc_approval":
                        action, target, accepted, decision = value
                        try:
                            decision.append(messagebox.askyesno("JARVIS | Confirm PC action",
                                "Allow this action on the original target window?\n\n" + action.replace("_", " ") + " " + target +
                                "\n\nOnly approve if the intended window and action are correct. Save your work before shutdown or restart."))
                        finally:
                            accepted.set()
                    elif kind == "vision_request":
                        self.vision(value)
                    elif kind == "edit_request":
                        self.request_edit(value)
                    elif kind == "open_answer":
                        self.open_answer()
        except queue.Empty:
            pass
        if self.restart_requested and (not self.worker or not self.worker.is_alive()):
            self.restart_requested = False
            if self.consent:
                self.start()
        self.after(100, self.poll)

    def animate(self):
        self.angle = (self.angle + 3) % 360
        draw_hud(self.canvas, self.angle, self.status.get())
        self.after(85, self.animate)

if __name__ == "__main__":
    Jarvis().mainloop()
