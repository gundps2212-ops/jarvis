import os
import json
import subprocess
import webbrowser
import tkinter as tk
from tkinter import ttk, messagebox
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
        self.title("JARVIS | App Control")
        self.geometry("760x580")
        self.configure(bg="#06131e")
        self.apps = {}
        self.query = tk.StringVar()
        self.status = tk.StringVar(value="Ready")
        tk.Label(self, text="J A R V I S", font=("Segoe UI", 32, "bold"),
                 bg="#06131e", fg="#47e9ff").pack(pady=18)
        tk.Label(self, text="PERSONAL DESKTOP ASSISTANT", bg="#06131e",
                 fg="#9ccbd7").pack()
        bar = tk.Frame(self, bg="#06131e")
        bar.pack(fill="x", padx=24, pady=16)
        entry = ttk.Entry(bar, textvariable=self.query)
        entry.pack(side="left", fill="x", expand=True)
        entry.bind("<Return>", lambda e: self.command())
        ttk.Button(bar, text="Execute", command=self.command).pack(side="left")
        ttk.Button(bar, text="Refresh apps", command=self.refresh).pack(side="left")
        self.listbox = tk.Listbox(self, bg="#102738", fg="#e3f8ff",
                                  selectbackground="#176b88", font=("Segoe UI", 12))
        self.listbox.pack(fill="both", expand=True, padx=24, pady=8)
        self.listbox.bind("<Double-1>", lambda e: self.open_selected())
        ttk.Button(self, text="Open selected app", command=self.open_selected).pack(pady=8)
        tk.Label(self, textvariable=self.status, bg="#06131e", fg="#47e9ff",
                 wraplength=700).pack(pady=12)
        self.query.trace_add("write", lambda *_: self.filter())
        self.after(100, self.refresh)

    def refresh(self):
        self.status.set("Discovering installed apps...")
        self.update_idletasks()
        self.apps = {name: ("web", url) for name, url in WEB.items()}
        self.apps.update(discover())
        self.filter()
        self.status.set(f"{len(self.apps)} shortcuts available")

    def filter(self):
        q = self.query.get().strip().casefold()
        for prefix in ("jarvis ", "open "):
            if q.startswith(prefix):
                q = q[len(prefix):].strip()
        if q in ("show all apps", "all apps"):
            q = ""
        self.listbox.delete(0, tk.END)
        for name in sorted(self.apps, key=str.casefold):
            if q in name.casefold():
                self.listbox.insert(tk.END, name)

    def command(self):
        if self.query.get().strip().casefold() in ("show all apps", "all apps"):
            self.query.set("")
            return
        if self.listbox.size() == 1:
            self.launch(self.listbox.get(0))
        elif self.listbox.size():
            self.status.set("Select the matching app from the list.")
        else:
            self.status.set("No matching app. Try Refresh apps.")

    def open_selected(self):
        selection = self.listbox.curselection()
        if selection:
            self.launch(self.listbox.get(selection[0]))

    def launch(self, name):
        kind, target = self.apps[name]
        if not messagebox.askyesno("JARVIS", f"Open {name}?"):
            return
        try:
            if kind == "web":
                webbrowser.open(target)
            elif kind == "shortcut":
                os.startfile(target)
            elif kind == "app":
                os.startfile("shell:AppsFolder\\" + target)
            else:
                subprocess.Popen([target])
            self.status.set(f"Launch requested: {name}")
        except OSError as exc:
            self.status.set(f"Could not open {name}: {exc}")

if __name__ == "__main__":
    Jarvis().mainloop()
