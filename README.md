# JARVIS AI v0.5 – Windows desktop assistant
Windows 10/11, Python 3.11, Microsoft Edge installed. Run setup_windows.bat or `py -3.11 -m pip install -r requirements.txt`. Start with `py -3.11 jarvis.py`.

## Startup
Opt in with `py -3.11 startup.py enable`. Starts at Windows user sign-in, no admin required. Disable with `py -3.11 startup.py disable`. Keep project at its existing path. Minimize to keep working; closing exits JARVIS. Microphone consent is remembered locally; revoke it any time.

## Browser
Say Open YouTube, Play Believer, Skip the ad, Pause video, Resume video, Mute video, Unmute video. YouTube opens in a separate visible Edge browser profile controlled by Playwright. Normal browser tabs are not controlled. Skip clicks the site's existing skip button only when available; unskippable ads cannot be skipped. Selectors may change. yt-dlp only looks up public video metadata; if it fails, search results open instead. Autoplay may be blocked by the browser. Browser jobs run independently of the microphone. Use headphones to reduce feedback. Web account login is separate.

## AI coding
Install Ollama for Windows from https://ollama.com/download/windows and start it. Run `ollama pull qwen2.5-coder:1.5b`. Then ask JARVIS "write code for a Python calculator" or "explain Python loops" or use the optional text input. The local AI worker saves Markdown drafts under %LOCALAPPDATA%/JarvisAI/answers. Use Open latest answer (or say it) to view the file. AI output is not executed or injected into projects. Set JARVIS_MODEL before launching to select another locally installed model. Small model may produce incorrect answers; no live research within the model. Google search opens results in the browser.

## Privacy and limits
Speech recognition uses Google online; microphone consent is required and anyone nearby may issue commands. Speech output uses Windows installed voices with English fallback. Microphone stops capturing during speech output. Pause cancels pending jobs where possible, but in-flight requests may finish. Browser profile is separate. No speaker verification, arbitrary shell execution, or automatic code execution. Windows runtime testing pending. Parser tests: `py -3.11 -m unittest test_voice test_media test_controls`.
