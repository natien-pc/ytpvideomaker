# utils.py -- helper utilities for running ffmpeg and managing temporary files
import os
import subprocess
import tempfile
import shutil
import sys

def run_subprocess(cmd, shell=False, check=True):
    """
    Run a command list (cmd) with subprocess, stream output to console.
    Returns the process return code.
    """
    if isinstance(cmd, (list, tuple)):
        args = cmd
    else:
        args = cmd
    # Print for debugging (legacy-era consoles)
    try:
        print("Running:", " ".join(args))
    except Exception:
        try:
            print("Running:", args)
        except Exception:
            pass
    p = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, shell=shell)
    # stream output
    for line in iter(p.stdout.readline, b''):
        try:
            sys.stdout.write(line.decode("utf-8", errors="ignore"))
        except Exception:
            try:
                sys.stdout.write(line)
            except Exception:
                pass
    p.wait()
    if check and p.returncode != 0:
        raise Exception("Command exited with code %d" % p.returncode)
    return p.returncode

def get_temp_file(prefix="ytp_", suffix=".mp4"):
    fd, path = tempfile.mkstemp(prefix=prefix, suffix=suffix)
    os.close(fd)
    # remove the zero-length file; ffmpeg will create output
    try:
        os.unlink(path)
    except Exception:
        pass
    return path

def open_with_default(path):
    if os.name == "nt":
        os.startfile(path)
    else:
        # try xdg-open or open
        try:
            subprocess.call(["xdg-open", path])
        except Exception:
            try:
                subprocess.call(["open", path])
            except Exception:
                raise

def ffmpeg_version(ffmpeg_exec="ffmpeg"):
    try:
        p = subprocess.Popen([ffmpeg_exec, "-version"], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        out, err = p.communicate()
        s = out.decode("utf-8", errors="ignore") if isinstance(out, bytes) else out
        # first line contains version
        first = s.splitlines()[0] if s else "unknown"
        return first
    except Exception as e:
        raise Exception("ffmpeg not found or error: %s" % str(e))