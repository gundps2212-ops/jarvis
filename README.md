# JARVIS AI v0.6 – Open-source integration
Windows 10/11, Python 3.11, Microsoft Edge installed. Run setup_windows.bat or `py -3.11 -m pip install -r requirements.txt`. Start with `py -3.11 jarvis.py`.

## Startup
Opt in with `py -3.11 startup.py enable`. Starts at Windows user sign-in, no admin required. Disable with `py -3.11 startup.py disable`. Keep project at its existing path. Minimize to keep working; closing exits JARVIS. Microphone consent is remembered locally; revoke it any time.

## Browser
Say Open YouTube, Play Believer, Skip the ad, Pause video, Resume video, Mute video, Unmute video. YouTube opens in a separate visible Edge browser profile controlled by Playwright. Normal browser tabs are not controlled. Skip clicks the site's existing skip button only when available; unskippable ads cannot be skipped. Selectors may change. yt-dlp only looks up public video metadata; if it fails, search results open instead. Autoplay may be blocked by the browser. Browser jobs run independently of the microphone. Use headphones to reduce feedback. Web account login is separate.

## AI coding
Install Ollama for Windows from https://ollama.com/download/windows and start it. Run `ollama pull qwen2.5-coder:1.5b`. Then ask JARVIS "write code for a Python calculator" or "explain Python loops" or use the optional text input. The local AI worker saves Markdown drafts under %LOCALAPPDATA%/JarvisAI/answers. Use Open latest answer (or say it) to view the file. AI output is not executed or injected into projects. Set JARVIS_MODEL before launching to select another locally installed model. Small model may produce incorrect answers; no live research within the model. Google search opens results in the browser.

## Privacy and limits
Speech recognition uses Google online; microphone consent is required and anyone nearby may issue commands. Speech output uses Windows installed voices with English fallback. Microphone stops capturing during speech output. Pause cancels pending jobs where possible, but in-flight requests may finish. Browser profile is separate. No speaker verification, arbitrary shell execution, or automatic code execution. Windows runtime testing pending. Parser tests: `py -3.11 -m unittest test_voice test_media test_controls`.

## Optional offline voice
Install `py -3.11 -m pip install -r requirements_offline.txt` and run `run_offline.bat`. First launch downloads multilingual Whisper base; later speech transcription is local. CPU int8 is selected for modest hardware. Local and online mic consent are separate. No automatic Google fallback. Normal `jarvis.py` and the existing startup entry still use online recognition unless JARVIS_STT=local is configured in the launch environment. Browser searches still use the internet. Recognition accuracy and latency need testing on your device.

## Windows actions
Say `volume up`, `volume down`, `mute system` (toggle), `show desktop`, `switch window`, `open wifi settings`, `open bluetooth settings`, or `open display settings`. Only explicit allowlisted actions are enabled.

## PersonalJarvis workspace (optional)
Install separately from https://github.com/tbckdev/PersonalJarvis following upstream instructions; its CLI must be on PATH. Click Check PersonalJarvis to query status, or Open PersonalJarvis workspace to pause this assistant's microphone and open the separate app. Coding agents and screen automation require configuration in that app; no automatic mission dispatch or agent merge is implemented. On an 8 GB machine avoid running both assistants and multiple models simultaneously. 

## Third-party credits
MIT-licensed `local_stt.py` and keyboard helpers in `windows_control.py` are adapted from https://github.com/Theycallmeinsane/jarvis at f23879c35472bfdbb8fc49ecb7333ee0539d8980; see licenses/Theycallmeinsane-Jarvis-MIT.txt. PersonalJarvis (Apache-2.0) is a separate optional application accessed via its documented CLI, not vendored. See https://github.com/tbckdev/PersonalJarvis/blob/main/docs/jarvis-cli.md. Windows runtime and model downloads remain untested in this environment.

## Natural-language search and questions
Say `search artificial intelligence`, `सर्च एआय`, `गूगल पर एआय सर्च करो`, or just `search` followed by a topic when asked. Google search does not need Ollama. Ordinary questions such as `What is AI?` automatically go to local Ollama; replies are spoken in the installed TTS language and full answers saved. If Ollama is unavailable JARVIS explains this instead of silently failing. Run `py -3.11 -m unittest test_natural_search` to check the search parser. Windows end-to-end testing remains pending.

## Search context and result categories
After a Google search, say `Go to Images tab`, `गो टू इमेज तब`, `go to videos tab`, `open news tab`, or `go to all results`. The previous query is remembered for the current listening session. The requested Google result category opens via its URL in the default browser (possibly a new tab), not by clicking the existing browser UI. Without a prior search, Jarvis asks for a topic. Background speech recognition failures no longer overwrite the last reply. Run `py -3.11 -m unittest test_search_context` for parser tests. Direct control of arbitrary existing browser tabs remains unsupported.

## v0.7 local Ollama assistant
An existing Ollama installation can be reused: launch Ollama, run `ollama list`, then start Jarvis. Jarvis queries localhost `/api/tags` and selects an installed chat model, favoring smaller general-purpose models. Set `JARVIS_MODEL` to an exact installed model name if desired. Startup displays the detected model or an error; no automatic model download. Explicit known commands remain local deterministic actions. Other requests go to Ollama for a natural-language reply or a structured, allowlisted action proposal. Say yes/हो/हाँ to confirm the proposal; other commands cancel the pending confirmation. No arbitrary shell, file modification or code execution through the model. Coding drafts are saved and can be opened. AI is local, but online speech recognition and web searches still use the Internet unless offline STT is selected.
Google and YouTube now open in separate tabs of the dedicated JARVIS Edge profile. Say `scroll down`, `scroll up`, `go back`, `reload page`, `open first result` (visible organic-style result links on Google only), or `go to images tab`. Existing unrelated browser windows are not controlled. Google page layouts, browser autoplay, network access and model quality may affect success. Run `py -3.11 -m unittest discover -p 'test_*.py'` to run parser tests. Windows and live Ollama/Playwright integration testing remains pending.
