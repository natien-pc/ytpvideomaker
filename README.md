```markdown
YTP Video Maker (Beta) — Legacy edition
======================================

What this is
------------
A nostalgic YouTube Poop (YTP) video maker prototype aimed at older Windows systems (XP / Vista / 7) and older Python (target: Python 2.7). It uses ffmpeg (command-line) for all media transforms and the system's default video player (Windows Media Player on those systems) for quick previews.

This repository provides:
- A small Tkinter GUI to assemble clips, toggle effects, set probabilities and levels.
- A modular effects module that builds ffmpeg commands for many YTP-style effects (Invert, Rainbow, Mirror, SuS, Stutter, Frame loops, Shuffle Frames, Audio Crust, Reverse, Speed changes, Chorus approximations, Earrape, etc.).
- Project save/load (JSON .ytpproj)
- Simple preview render (short segment) and final render via ffmpeg.
- Placeholders & safe fallbacks for older ffmpeg builds.

Important notes
---------------
- This code is written for compatibility with older Python 2.7 environments (Tkinter, standard library). It should also work on newer Pythons with minor tweaks (module names).
- You must have ffmpeg available on PATH (old ffmpeg builds are OK; some advanced filters will fallback to placeholders).
- For preview, the code uses os.startfile() to launch the temporary preview file — on Windows this will typically open Windows Media Player.
- This is a beta / educational prototype — advanced effects (Auto-Tune Chaos, Frame Shuffle advanced algorithms, deep audio processing) are represented as placeholders or simple approximations.

Quick start (Windows XP/Vista/7)
-------------------------------
1. Install Python 2.7 and ensure it's added to PATH.
2. Install pywin32 if you want advanced WMP automation (optional).
3. Download ffmpeg.exe (compatible with your Windows) and put it on PATH or set ffmpeg path in config.
4. Run: python main.py
5. Add clips, choose effects, hit Preview or Render.

Project layout
--------------
- main.py — GUI, user interactions, project I/O
- effects.py — effect implementations (ffmpeg filter builders)
- project.py — Project data model, save/load
- utils.py — helpers: subprocess runner, ffmpeg detection, temp file management
- requirements.txt — optional dependencies for convenience

License
-------
MIT-style permissive license (sample). Use at your own risk.
```