# JARVIS AI v0.3 – Automatic conversation

Windows 10/11 and Python 3.11. Run `setup_windows.bat` then `run_windows.bat`, or `py -3.11 -m pip install -r requirements.txt` then `py -3.11 jarvis.py`.

The app list is hidden. On startup, JARVIS asks permission to listen online. Permission is remembered locally; later startups automatically discover apps, speak a greeting and listen. Say `YouTube उघड`, `open Chrome`, `Excel ओपन कर`, `किती वाजले`, `search Google for Python`, or `stop listening`. No wake word is required. After each app launch, it asks what to do next. The microphone is closed while speaking. Pause, Resume and Revoke mic consent controls remain available. Select language while paused, then Resume.

Microphone audio is sent to Google while listening, and anyone nearby can issue commands. Pause stops new capture; an in-flight request may finish. Revoking consent disables automatic microphone activation on future launches. Speech output uses local Windows installed voices via pyttsx3. Marathi/Hindi voices may be unavailable; in that case speech falls back to English while the UI shows localized prompts. If TTS fails, replies remain visible. Apps are detected from Windows Start menu; portable apps may be missing. Web apps require sign-in. No AI brain, arbitrary shell execution, messaging, or speaker verification yet. Runtime testing on Windows is pending.

## YouTube voice controls
Say `open YouTube and play Believer`, `play Believer on YouTube`, or `YouTube वर मराठी गाणी लाव`. JARVIS uses yt-dlp for search metadata only, not media downloads, and opens the first public video in the browser. If lookup fails it opens search results instead. Playback depends on browser autoplay and YouTube availability. Song queries go to YouTube. Run `py -3.11 -m unittest test_voice test_media` for parser tests.
