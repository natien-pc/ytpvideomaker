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

# Basic helper: build a simple ffmpeg command that takes an input path and outputs a processed clip
def _build_ffmpeg_base(ffmpeg, input_path, output_path, filterchain, extra_audio_filters=None, overwrite=True):
    cmd = [ffmpeg]
    if overwrite:
        cmd += ["-y"]
    cmd += ["-i", input_path]
    vf = filterchain if filterchain else "null"
    cmd += ["-vf", vf]
    if extra_audio_filters:
        cmd += ["-af", extra_audio_filters]
    # use libx264 baseline for old players
    cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k"]
    cmd += [output_path]
    return cmd

def build_preview_ffmpeg_command(ffmpeg, clip, output_path):
    # Short preview: 4 seconds starting from clip.start
    input_path = clip.source
    start = max(0.0, float(clip.start or 0.0))
    duration = min(4.0, float(clip.duration) if clip.duration else 4.0)
    # Build filterchain from enabled effects (apply random choices based on prob)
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
    # Create a temporary trimmed input segment using -ss and -t for speed
    cmd = [ffmpeg, "-y", "-ss", str(start), "-i", input_path, "-t", str(duration)]
    if filterchain:
        cmd += ["-vf", filterchain]
    if audio_chain:
        cmd += ["-af", audio_chain]
    cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "28", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", output_path]
    return cmd

def build_full_project_ffmpeg_command(ffmpeg, project, output_path):
    # Simple sequential processing: process each clip to a temp file with effects, then concat demuxer
    tmpdir = tempfile.mkdtemp(prefix="ytp_")
    temp_files = []
    try:
        for i, clip in enumerate(project.clips):
            out = os.path.join(tmpdir, "clip_%03d.mp4" % i)
            cmd = build_preview_ffmpeg_command(ffmpeg, clip, out)
            # run immediately (but here we return the list of commands in a shell script style)
            temp_files.append((out, cmd))
        # Build a single shell command string that runs each filter then does concat.
        # For simple portability, we will return a single command that uses a temporary concat list file.
        concat_list = os.path.join(tmpdir, "concat.txt")
        # We'll write the files when running; here we return a small wrapper script command for the caller to execute
        # But for simplicity for subprocess, we return a list that executes a small batch via cmd /c on Windows or sh on *nix.
        # Create a batch/sh file content generator:
        if os.name == "nt":
            script = os.path.join(tmpdir, "render.bat")
            lines = []
            for out, cmd in temp_files:
                # join args into a safe command
                lines.append(" ".join(['"%s"' % c if " " in c else c for c in cmd]))
            # create concat file
            lines.append('echo Creating concat list...')
            lines.append('> "%s" (%s)' % (concat_list, " & ".join([])))  # placeholder for Windows echo commands
            # Instead of complex quoting, we will use ffmpeg concat filter in one call if possible:
            # fallback: simply call ffmpeg -f concat -safe 0 -i concat.txt -c copy out
            # We'll write the file with python at runtime. So to keep the returned command simple, just return a command that
            # runs each temp processing step and then the concat using concat demuxer.
            # To keep API simple: return the list of commands as a "wrapper" that utils.run_subprocess can understand: a list of lists
            # But main expects single command list. So best to raise a helpful NotImplementedError to tell the GUI to process sequentially.
            raise NotImplementedError("Full project render requires sequential execution in runtime. The GUI will process clips one by one.")
        else:
            raise NotImplementedError("Full project render only tested on Windows in this legacy build.")
    finally:
        # The caller is responsible for cleaning the tmpdir after sequential RTL runs
        pass

def effect_to_filters(name, level):
    """
    Map effect name + level to (video_filter, audio_filter)
    Many effects return None for audio filter.
    """
    name = name or ""
    lvl = int(level or 50)
    # Invert — simple lutrgb negative
    if name == "Invert":
        # negate using lutrgb (works in many ffmpeg builds)
        return ("lutrgb=r=negval:g=negval:b=negval".replace("negval", "-1"), None)
    if name == "Mirror" or name == "Mirror Mode":
        # hflip or fancy mirror — we'll hflip and overlay
        return ("hflip", None)
    if name == "Screen Flip":
        # randomly choose horizontal or vertical flip
        if random.choice([True, False]):
            return ("hflip", None)
        else:
            return ("vflip", None)
    if name == "Rainbow":
        # "Rainbow" — overlay a subtle color gradient by using colorchannelmixer animated via lut
        # Simple approach: use hue filter modulated by level
        shift = max(10, int(lvl / 2))
        return ("hue=h=" + str(shift), None)
    if name == "SuS":
        # SuS: append reversed copy. This needs concat; placeholder: speed up then reverse overlay
        return ("reverse,scale=iw:ih,reverse", None)
    if name == "Stutter Loop":
        # Duplicate frames a few times using tpad or select; simple approach: loop filter (loop requires -stream_loop)
        loops = 1 + (lvl % 3)  # 1..3
        return ("tblend=all_mode=average,framestep=1", None)
    if name == "Loop Frames":
        # gentle frame duplicate with min/max frames
        frames = 2 + (lvl % 8)
        return ("tblend=all_mode=average,framestep=1", None)
    if name == "Shuffle Frames" or name == "Frame Shuffle":
        # Placeholder: apply framerate sampler to create choppy/random feel
        return ("select='not(mod(n,2))',setpts=N/FRAME_RATE/TB", None)
    if name == "Audio Crust":
        # add gain and light distortion: acompressor + volume
        gain = 1.0 + (lvl / 50.0)
        af = "volume=%f,acrusher=level_in=8:level_out=8" % gain if lvl > 30 else "volume=%f" % gain
        return (None, af)
    if name == "Reverse Clip":
        return ("reverse", "areverse")
    if name == "Speed Change":
        # speed factor from level (0.5x to 2.0x)
        factor = 0.5 + (float(lvl) / 100.0) * 1.5
        # atempo supports 0.5 - 2.0 in many older ffmpeg builds; for >2 we chain
        atempo = "atempo=%f" % (factor if factor <= 2.0 else 2.0)
        vf = "setpts=%f*PTS" % (1.0 / factor)
        return (vf, atempo)
    if name == "Chorus":
        # approximate with aecho multiple delays
        return (None, "aecho=0.8:0.9:100:0.3, aecho=0.6:0.7:200:0.2")
    if name == "Vibrato" or name == "Vibrato / Pitch Bend":
        # approximate via asetrate + atempo (rough)
        semitone = (lvl - 50) / 50.0 * 2.0
        asr = "asetrate=44100*%f,atempo=1" % (1.0 + semitone * 0.01)
        return (None, asr)
    if name == "Earrape":
        gain = 5.0 + (lvl / 10.0)
        return (None, "volume=%f" % gain)
    if name == "AutoTuneChaos":
        # Placeholder - external autotune required. Apply heavy chorus + pitch shift approximation.
        return (None, "asetrate=44100*1.25,atempo=0.9,aecho=0.8:0.9:100:0.3")
    if name == "Dance":
        # fast strobe effect
        return ("tblend=all_mode=addition,framestep=1,transpose=1", None)
    if name == "Squidward":
        # big color desaturation + warping
        return ("eq=saturation=0.2,curves=vintage", None)
    if name == "Rainbow Overlay":
        # placeholder for overlaying a PNG/GIF — user must provide in advanced UI
        return ("lutyuv='u=128:v=128'", None)
    if name == "Sus Effect":
        # random pitch/tempo: small atempo jitter
        jitter = 0.9 + random.random() * 0.3
        return (None, "atempo=%f" % jitter)
    if name == "Explosion Spam":
        # repeated overlay placeholder
        return ("overlay", None)
    if name == "Meme Injection":
        # overlay static image at 25% opacity — user-supplied asset required; placeholder
        return ("movie=meme.png [m]; [in][m] overlay=10:10:format=auto", None)
    # default: no-op
    return (None, None)