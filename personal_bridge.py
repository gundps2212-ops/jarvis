"""Optional bridge to separately installed PersonalJarvis (Apache-2.0).
Uses its documented CLI only; never passes --yes or executes AI-generated commands.
"""
import shutil
import subprocess
import os

def personal_status():
    exe = shutil.which("jarvis.exe") or shutil.which("jarvisctl.exe")
    if not exe:
        return "PersonalJarvis CLI not found. Install PersonalJarvis and restart this app."
    result = subprocess.run([exe, "--json", "system", "status"],
                            capture_output=True, text=True, timeout=12,
                            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
    return (result.stdout or result.stderr or "No response")[:1000]

def open_workspace():
    exe = shutil.which("jarvis.exe")
    if not exe:
        raise RuntimeError("PersonalJarvis CLI not found. Install it first.")
    subprocess.Popen([exe])
