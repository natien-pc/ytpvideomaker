# -*- coding: utf-8 -*-
# effects.py -- build ffmpeg commands and filterchains for various YTP effects (legacy-friendly)
# Note: This module uses simple and mostly-compatible ffmpeg filters. Some advanced effects are approximations.

import os
import random
import tempfile
import shutil

AVAILABLE_EFFECTS = [
    "Invert", "Rainbow", "Screen Flip", "Mirror", "SuS", "Stutter Loop", "Loop Frames",
    "Shuffle Frames", "Audio Crust", "Reverse Clip", "Speed Change", "Chorus", "Vibrato",
    "Earrape", "AutoTuneChaos", "Dance", "Squidward", "Rainbow Overlay", "Mirror Mode",
    "Sus Effect", "Explosion Spam", "Frame Shuffle", "Meme Injection"
]

def _build_ffmpeg_base(ffmpeg, input_path, output_path, filterchain, extra_audio_filters=None, overwrite=True):
    cmd = [ffmpeg]
    if overwrite:
        cmd += ["-y"]
    cmd += ["-i", input_path]
    vf = filterchain if filterchain else "null"
    cmd += ["-vf", vf]
    if extra_audio_filters:
        cmd += ["-af", extra_audio_filters]
    cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k"]
    cmd += [output_path]
    return cmd

def build_preview_ffmpeg_command(ffmpeg, clip, output_path):
    input_path = clip.source
    start = max(0.0, float(clip.start or 0.0))
    duration = min(4.0, float(clip.duration) if clip.duration else 4.0)
    filters = []
    audio_filters = []
    for name, cfg in clip.effects.items():
        if random.random() <= float(cfg.get("prob", 1.0)):
            level = cfg.get("level", 50)
            f, af = effect_to_filters(name, level)
            if f:
                filters.append(f)
            if af:
                audio_filters.append(af)
    filterchain = ",".join(filters) if filters else ""
    audio_chain = ",".join([a for a in audio_filters if a])
    cmd = [ffmpeg, "-y", "-ss", str(start), "-i", input_path, "-t", str(duration)]
    if filterchain:
        cmd += ["-vf", filterchain]
    if audio_chain:
        cmd += ["-af", audio_chain]
    cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "28", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", output_path]
    return cmd

def build_full_project_ffmpeg_command(ffmpeg, project, output_path):
    tmpdir = tempfile.mkdtemp(prefix="ytp_")
    temp_files = []
    try:
        for i, clip in enumerate(project.clips):
            out = os.path.join(tmpdir, "clip_%03d.mp4" % i)
            cmd = build_preview_ffmpeg_command(ffmpeg, clip, out)
            temp_files.append((out, cmd))
        # Full project render is executed sequentially by the GUI runtime.
        raise NotImplementedError("Full project render requires sequential execution in runtime. The GUI will process clips one by one.")
    finally:
        pass

def effect_to_filters(name, level):
    name = name or ""
    lvl = int(level or 50)
    if name == "Invert":
        return ("lutrgb=r=negval:g=negval:b=negval".replace("negval", "-1"), None)
    if name == "Mirror" or name == "Mirror Mode":
        return ("hflip", None)
    if name == "Screen Flip":
        if random.choice([True, False]):
            return ("hflip", None)
        else:
            return ("vflip", None)
    if name == "Rainbow":
        shift = max(10, int(lvl / 2))
        return ("hue=h=" + str(shift), None)
    if name == "SuS":
        return ("reverse,scale=iw:ih,reverse", None)
    if name == "Stutter Loop":
        loops = 1 + (lvl % 3)
        return ("tblend=all_mode=average,framestep=1", None)
    if name == "Loop Frames":
        frames = 2 + (lvl % 8)
        return ("tblend=all_mode=average,framestep=1", None)
    if name == "Shuffle Frames" or name == "Frame Shuffle":
        return ("select='not(mod(n,2))',setpts=N/FRAME_RATE/TB", None)
    if name == "Audio Crust":
        gain = 1.0 + (lvl / 50.0)
        af = "volume=%f,acrusher=level_in=8:level_out=8" % gain if lvl > 30 else "volume=%f" % gain
        return (None, af)
    if name == "Reverse Clip":
        return ("reverse", "areverse")
    if name == "Speed Change":
        factor = 0.5 + (float(lvl) / 100.0) * 1.5
        atempo = "atempo=%f" % (factor if factor <= 2.0 else 2.0)
        vf = "setpts=%f*PTS" % (1.0 / factor)
        return (vf, atempo)
    if name == "Chorus":
        return (None, "aecho=0.8:0.9:100:0.3, aecho=0.6:0.7:200:0.2")
    if name == "Vibrato" or name == "Vibrato / Pitch Bend":
        semitone = (lvl - 50) / 50.0 * 2.0
        asr = "asetrate=44100*%f,atempo=1" % (1.0 + semitone * 0.01)
        return (None, asr)
    if name == "Earrape":
        gain = 5.0 + (lvl / 10.0)
        return (None, "volume=%f" % gain)
    if name == "AutoTuneChaos":
        return (None, "asetrate=44100*1.25,atempo=0.9,aecho=0.8:0.9:100:0.3")
    if name == "Dance":
        return ("tblend=all_mode=addition,framestep=1,transpose=1", None)
    if name == "Squidward":
        return ("eq=saturation=0.2,curves=vintage", None)
    if name == "Rainbow Overlay":
        return ("lutyuv='u=128:v=128'", None)
    if name == "Sus Effect":
        jitter = 0.9 + random.random() * 0.3
        return (None, "atempo=%f" % jitter)
    if name == "Explosion Spam":
        return ("overlay", None)
    if name == "Meme Injection":
        return ("movie=meme.png [m]; [in][m] overlay=10:10:format=auto", None)
    return (None, None)