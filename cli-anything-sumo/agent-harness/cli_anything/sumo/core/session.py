"""Stateful session: open project, undo/redo history, persistence.

Undo history lives in a sidecar `<project>.history.json` so undo works across
one-shot CLI invocations, not only inside the REPL.
"""

import copy
import json
from pathlib import Path

from .project import _locked_save_json, load_project, save_project

MAX_UNDO_DEPTH = 50


class Session:
    def __init__(self):
        self.project: dict | None = None
        self.project_path: str | None = None
        self._undo: list[dict] = []
        self._redo: list[dict] = []
        self._labels: list[str] = []
        self._modified = False

    def has_project(self) -> bool:
        return self.project is not None

    def require(self) -> dict:
        if self.project is None:
            raise RuntimeError("No project open. Use 'project new' or pass --project <file>.")
        return self.project

    @staticmethod
    def _history_path(path: str) -> str:
        return str(Path(path).with_suffix("")) + ".history.json"

    def set_project(self, proj: dict, path: str | None) -> None:
        self.project = proj
        self.project_path = str(Path(path).resolve()) if path else None
        self._undo, self._redo, self._labels = [], [], []
        self._modified = False
        if path and Path(self._history_path(path)).is_file():
            with open(self._history_path(path)) as f:
                h = json.load(f)
            self._undo, self._redo, self._labels = h.get("undo", []), h.get("redo", []), h.get("labels", [])

    def open(self, path: str) -> dict:
        self.set_project(load_project(path), path)
        return self.project

    def snapshot(self, label: str) -> None:
        """Call before every mutation."""
        self.require()
        self._undo.append(copy.deepcopy(self.project))
        self._labels.append(label)
        if len(self._undo) > MAX_UNDO_DEPTH:
            self._undo.pop(0)
            self._labels.pop(0)
        self._redo.clear()
        self._modified = True

    def undo(self) -> str:
        if not self._undo:
            raise RuntimeError("Nothing to undo")
        self._redo.append(copy.deepcopy(self.project))
        self.project = self._undo.pop()
        self._modified = True
        return self._labels.pop()

    def redo(self) -> None:
        if not self._redo:
            raise RuntimeError("Nothing to redo")
        self._undo.append(copy.deepcopy(self.project))
        self._labels.append("redo")
        self.project = self._redo.pop()
        self._modified = True

    def history(self) -> list[str]:
        return list(self._labels)

    def status(self) -> dict:
        return {"project": self.project["name"] if self.project else None,
                "path": self.project_path, "modified": self._modified,
                "undo_depth": len(self._undo), "redo_depth": len(self._redo)}

    def save_session(self, path: str | None = None) -> str:
        self.require()
        path = path or self.project_path
        if not path:
            raise RuntimeError("No project path; use 'project save -o <file>'")
        saved = save_project(self.project, path)
        _locked_save_json(self._history_path(path),
                          {"undo": self._undo, "redo": self._redo, "labels": self._labels})
        self.project_path = saved
        self._modified = False
        return saved
