# -*- coding: utf-8 -*-
# project.py -- Project model and simple clip representation (JSON serializable)
import json
import os

class Clip(object):
    def __init__(self, source, start=0.0, duration=None):
        self.source = source
        self.start = start
        self.duration = duration
        self.effects = {}  # { "Invert": {"prob": 1.0, "level": 50}, ... }
        self.meta = {}

    def to_dict(self):
        return {
            "source": self.source,
            "start": self.start,
            "duration": self.duration,
            "effects": self.effects,
            "meta": self.meta
        }

    @staticmethod
    def from_dict(d):
        c = Clip(d.get("source"), d.get("start", 0.0), d.get("duration", None))
        c.effects = d.get("effects", {})
        c.meta = d.get("meta", {})
        return c

class Project(object):
    def __init__(self):
        self.clips = []
        self.metadata = {"title": "Untitled YTP Project", "author": ""}

    def to_json(self):
        return json.dumps({
            "metadata": self.metadata,
            "clips": [c.to_dict() for c in self.clips]
        }, indent=2)

    @staticmethod
    def from_json(s):
        data = json.loads(s)
        p = Project()
        p.metadata = data.get("metadata", {})
        p.clips = [Clip.from_dict(cd) for cd in data.get("clips", [])]
        return p