"""Persistent workflow state, kept under logs/workflow/<release>/."""
from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any

from .model import Project, Release, WorkflowError


def now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def state_path(project: Project, release: Release) -> Path:
    return project.state_dir / release.id / "state.json"


def load_state(project: Project, release: Release) -> dict[str, Any]:
    path = state_path(project, release)
    if not path.exists():
        return {"schema": 1, "release": release.id, "stages": {}}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise WorkflowError(f"Cannot read workflow state {path}: {exc}") from None
    if not isinstance(data, dict):
        raise WorkflowError(f"Workflow state must be a mapping: {path}")
    data.setdefault("stages", {})
    data["release"] = release.id
    data.setdefault("schema", 1)
    return data


def write_state(project: Project, release: Release, state: dict[str, Any]) -> None:
    path = state_path(project, release)
    path.parent.mkdir(parents=True, exist_ok=True)
    state["release"] = release.id
    state["updated"] = now()
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, path)


def new_run_dir(project: Project, release: Release) -> Path:
    base = project.state_dir / release.id / "runs"
    base.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    candidate = base / stamp
    suffix = 1
    while candidate.exists():
        suffix += 1
        candidate = base / f"{stamp}-{suffix}"
    candidate.mkdir()
    return candidate


def rel(project: Project, path: Path) -> str:
    try:
        return path.resolve().relative_to(project.root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()

