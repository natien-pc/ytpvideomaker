#!/usr/bin/env python
# -*- coding: utf-8 -*-
# YTP Video Maker (Beta) — main GUI (Python 2.7 friendly)

import os
import sys
import json
import threading
import tempfile
import time
import random

try:
    import Tkinter as tk
    import tkFileDialog as filedialog
    import tkMessageBox as messagebox
except Exception:
    # For Python 3 compatibility (optional)
    import tkinter as tk
    from tkinter import filedialog, messagebox

from project import Project, Clip
import effects
import utils

APP_TITLE = "YTP Video Maker (Beta) - Legacy"

# Basic config
CONFIG = {
    "ffmpeg": "ffmpeg"  # assume on PATH; change if necessary
}


class App(object):
    def __init__(self, master):
        self.master = master
        master.title(APP_TITLE)
        self.project = Project()
        self._build_ui()
        self._refresh_clip_list()
        self.ffmpeg = CONFIG.get("ffmpeg", "ffmpeg")

    def _build_ui(self):
        frame = tk.Frame(self.master)
        frame.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)

        left = tk.Frame(frame)
        left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        tk.Label(left, text="Clips").pack(anchor="w")
        self.clip_listbox = tk.Listbox(left, width=50, height=12)
        self.clip_listbox.pack(fill=tk.BOTH, expand=True)
        btn_frame = tk.Frame(left)
        btn_frame.pack(fill=tk.X)
        tk.Button(btn_frame, text="Add Clip", command=self.add_clip).pack(side=tk.LEFT)
        tk.Button(btn_frame, text="Remove", command=self.remove_clip).pack(side=tk.LEFT)
        tk.Button(btn_frame, text="Move Up", command=lambda: self.move_clip(-1)).pack(side=tk.LEFT)
        tk.Button(btn_frame, text="Move Down", command=lambda: self.move_clip(1)).pack(side=tk.LEFT)

        right = tk.Frame(frame)
        right.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        tk.Label(right, text="Effect Controls").pack(anchor="w")
        # Effects checklist
        self.effect_vars = {}
        self.effect_prob_scales = {}
        row = tk.Frame(right)
        row.pack(fill=tk.X)
        for effect_name in effects.AVAILABLE_EFFECTS:
            var = tk.IntVar()
            chk = tk.Checkbutton(right, text=effect_name, variable=var, command=self.update_selected_clip_effects)
            chk.pack(anchor="w")
            self.effect_vars[effect_name] = var
            # probability scale
            prob_scale = tk.Scale(right, from_=0, to=100, orient=tk.HORIZONTAL, label="Prob (%) - "+effect_name)
            prob_scale.set(100)
            prob_scale.pack(fill=tk.X)
            self.effect_prob_scales[effect_name] = prob_scale

        # intensity slider (generic)
        tk.Label(right, text="Global intensity (for some effects)").pack(anchor="w")
        self.intensity_scale = tk.Scale(right, from_=0, to=100, orient=tk.HORIZONTAL)
        self.intensity_scale.set(50)
        self.intensity_scale.pack(fill=tk.X)

        # bottom controls
        bottom = tk.Frame(self.master)
        bottom.pack(fill=tk.X, padx=6, pady=6)
        tk.Button(bottom, text="Preview (short)", command=self.preview).pack(side=tk.LEFT)
        tk.Button(bottom, text="Render", command=self.render).pack(side=tk.LEFT)
        tk.Button(bottom, text="Save Project", command=self.save_project).pack(side=tk.LEFT)
        tk.Button(bottom, text="Load Project", command=self.load_project).pack(side=tk.LEFT)
        tk.Button(bottom, text="Check ffmpeg", command=self.check_ffmpeg).pack(side=tk.LEFT)

        self.status = tk.Label(self.master, text="Ready", anchor="w")
        self.status.pack(fill=tk.X)

        # bind listbox selection
        self.clip_listbox.bind("<<ListboxSelect>>", self.on_clip_select)

    def add_clip(self):
        paths = filedialog.askopenfilenames(title="Select video files")
        if not paths:
            return
        for p in self.master.tk.splitlist(paths):
            clip = Clip(source=p)
            self.project.clips.append(clip)
        self._refresh_clip_list()

    def remove_clip(self):
        sel = self.clip_listbox.curselection()
        if not sel:
            return
        idx = int(sel[0])
        del self.project.clips[idx]
        self._refresh_clip_list()

    def move_clip(self, delta):
        sel = self.clip_listbox.curselection()
        if not sel:
            return
        idx = int(sel[0])
        new = idx + delta
        if new < 0 or new >= len(self.project.clips):
            return
        self.project.clips[idx], self.project.clips[new] = self.project.clips[new], self.project.clips[idx]
        self._refresh_clip_list()
        self.clip_listbox.selection_set(new)
        self.on_clip_select(None)

    def _refresh_clip_list(self):
        self.clip_listbox.delete(0, tk.END)
        for i, c in enumerate(self.project.clips):
            name = os.path.basename(c.source)
            label = "%d: %s" % (i + 1, name)
            self.clip_listbox.insert(tk.END, label)
        self.on_clip_select(None)

    def on_clip_select(self, event):
        sel = self.clip_listbox.curselection()
        if not sel:
            # clear checks
            for e in self.effect_vars:
                self.effect_vars[e].set(0)
            return
        idx = int(sel[0])
        clip = self.project.clips[idx]
        # populate checkboxes
        for e in self.effect_vars:
            if e in clip.effects:
                self.effect_vars[e].set(1)
                self.effect_prob_scales[e].set(int(clip.effects[e].get("prob", 1.0) * 100))
            else:
                self.effect_vars[e].set(0)
                self.effect_prob_scales[e].set(100)
        self.intensity_scale.set(clip.meta.get("intensity", 50))

    def update_selected_clip_effects(self):
        sel = self.clip_listbox.curselection()
        if not sel:
            return
        idx = int(sel[0])
        clip = self.project.clips[idx]
        clip.effects = {}
        for e in self.effect_vars:
            if self.effect_vars[e].get():
                prob = max(0.0, min(1.0, self.effect_prob_scales[e].get() / 100.0))
                clip.effects[e] = {"prob": prob, "level": self.intensity_scale.get()}
        clip.meta["intensity"] = self.intensity_scale.get()
        self.project.clips[idx] = clip
        self.status["text"] = "Updated effects for clip %d" % (idx + 1)

    def preview(self):
        sel = self.clip_listbox.curselection()
        if not sel:
            messagebox.showinfo("Preview", "Select a clip to preview.")
            return
        idx = int(sel[0])
        clip = self.project.clips[idx]
        # run preview render in background
        t = threading.Thread(target=self._do_preview, args=(clip,))
        t.start()

    def _do_preview(self, clip):
        self._set_status("Rendering preview...")
        try:
            preview_path = utils.get_temp_file(suffix=".mp4")
            # Build command: apply effects with effects.build_preview_command
            cmd = effects.build_preview_ffmpeg_command(self.ffmpeg, clip, preview_path)
            self._set_status("Running ffmpeg for preview...")
            utils.run_subprocess(cmd, shell=False)
            # open with system player (Windows Media Player if default)
            self._set_status("Opening preview in system player...")
            try:
                os.startfile(preview_path)
            except Exception:
                # fallback: try to open via utils.open_with_default
                utils.open_with_default(preview_path)
            self._set_status("Preview done.")
        except Exception as e:
            messagebox.showerror("Preview error", "Error during preview: %s" % str(e))
            self._set_status("Preview failed: %s" % str(e))

    def render(self):
        if not self.project.clips:
            messagebox.showinfo("Render", "Add at least one clip.")
            return
        out = filedialog.asksaveasfilename(title="Save rendered video as", defaultextension=".mp4",
                                           filetypes=[("MP4 files", "*.mp4"), ("All files", "*.*")])
        if not out:
            return
        # background render
        t = threading.Thread(target=self._do_render, args=(out,))
        t.start()

    def _do_render(self, out_path):
        self._set_status("Preparing full render...")
        try:
            # Build ffmpeg complex/concat command for the whole project
            cmd = effects.build_full_project_ffmpeg_command(self.ffmpeg, self.project, out_path)
            self._set_status("Running ffmpeg for full render (this can take a while)...")
            utils.run_subprocess(cmd, shell=False)
            self._set_status("Render finished: %s" % out_path)
            messagebox.showinfo("Render finished", "Rendered to: %s" % out_path)
        except Exception as e:
            messagebox.showerror("Render error", "Error during render: %s" % str(e))
            self._set_status("Render failed: %s" % str(e))

    def save_project(self):
        out = filedialog.asksaveasfilename(title="Save project", defaultextension=".ytpproj",
                                           filetypes=[("YTP Project", "*.ytpproj"), ("All files", "*.*")])
        if not out:
            return
        with open(out, "w") as f:
            f.write(self.project.to_json())
        self._set_status("Project saved: %s" % out)

    def load_project(self):
        path = filedialog.askopenfilename(title="Load project", filetypes=[("YTP Project", "*.ytpproj"), ("All files", "*.*")])
        if not path:
            return
        with open(path, "r") as f:
            data = f.read()
        self.project = Project.from_json(data)
        self._refresh_clip_list()
        self._set_status("Project loaded: %s" % path)

    def check_ffmpeg(self):
        try:
            ver = utils.ffmpeg_version(self.ffmpeg)
            messagebox.showinfo("ffmpeg", "Detected ffmpeg: %s" % ver)
            self._set_status("ffmpeg: %s" % ver)
        except Exception as e:
            messagebox.showerror("ffmpeg", "ffmpeg not found or error: %s" % str(e))
            self._set_status("ffmpeg check failed")

    def _set_status(self, text):
        def _update():
            self.status["text"] = text
        try:
            self.master.after(1, _update)
        except Exception:
            self.status["text"] = text


def main():
    root = tk.Tk()
    app = App(root)
    root.geometry("900x700")
    root.mainloop()

if __name__ == "__main__":
    main()