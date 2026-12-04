# JARVIS AI – Windows voice app launcher

Windows 10/11, Python 3.11. Run `setup_windows.bat` once, then `run_windows.bat`. Or run `py -3.11 -m pip install -r requirements.txt` then `py -3.11 jarvis.py`.

Choose mr-IN (Marathi), hi-IN (Hindi), or en-IN (English). Speak once accepts a single spoken command. Hey JARVIS mode listens until stopped and requires the wake phrase and command in the same utterance, e.g. `Hey Jarvis open YouTube`. Stop mic disables listening. Voice launches unambiguous known apps without a click. Typed commands retain confirmation.

Online speech recognition sends audio to Google while the microphone is active, including speech without a wake phrase. Explicit opt-in required. No speaker verification; anyone nearby may issue a command. Internet and microphone permissions required. No arbitrary shell commands. Apps discovered through Start Menu or Get-StartApps; portable apps may not appear. Web shortcuts require independent sign-in. No AI brain, speech replies, account integration or 3D UI yet. Windows runtime testing pending.
