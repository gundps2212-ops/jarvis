"""Explicit opt-in Windows startup, current user only, no administrator needed."""
import sys
import subprocess
from pathlib import Path

def main():
    if sys.platform != "win32":
        raise SystemExit("Windows only")
    import winreg
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode not in ("enable", "disable"):
        raise SystemExit("Usage: startup.py enable|disable")
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", 0, winreg.KEY_SET_VALUE) as key:
        if mode == "enable":
            exe = Path(sys.executable)
            windowed = exe.with_name("pythonw.exe")
            if not windowed.exists():
                windowed = exe
            command = subprocess.list2cmdline([str(windowed), str(Path(__file__).resolve().with_name("jarvis.py"))])
            winreg.SetValueEx(key, "JarvisAI", 0, winreg.REG_SZ, command)
            print("JARVIS enabled at Windows sign-in.")
        else:
            try:
                winreg.DeleteValue(key, "JarvisAI")
            except FileNotFoundError:
                pass
            print("JARVIS startup disabled.")

if __name__ == "__main__":
    main()
