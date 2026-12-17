"""Artifact expansion, validation and stage fingerprints."""
from __future__ import annotations

import glob as globlib
import hashlib
import json
from pathlib import Path
from typing import Any

from . import __version__
from .model import Artifact, Stage, WorkflowError, expand_variables


def _expanded(spec: Artifact, variables: dict[str, str]) -> str:
    raw = spec.path if spec.path is not None else spec.glob if spec.glob is not None else spec.template
    assert raw is not None
    return expand_variables(raw, variables, context=spec.display())


def display(spec: Artifact, variables: dict[str, str]) -> str:
    if spec.label:
        return expand_variables(spec.label, variables, context=spec.display())
    raw = _expanded(spec, variables)
    if spec.path is not None:
        return raw + ("/" if spec.kind == "dir" else "")
    if spec.glob is not None:
        suffix = f" x{spec.count}" if spec.count is not None else ""
        return raw + suffix
    return f"{raw} [{spec.start}..{spec.end}]"


def resolve(spec: Artifact, root: Path, variables: dict[str, str]) -> list[Path]:
    """Resolve one artifact spec to paths in deterministic order."""
    pattern = _expanded(spec, variables)
    if spec.path is not None:
        target = Path(pattern)
        return [target if target.is_absolute() else root / target]
    if spec.glob is not None:
        search = pattern if Path(pattern).is_absolute() else str(root / pattern)
        return sorted(Path(p) for p in globlib.glob(search, recursive=True))
    assert spec.template is not None and spec.start is not None and spec.end is not None
    try:
        return [root / (pattern % i) for i in range(spec.start, spec.end + 1)]
    except (TypeError, ValueError) as exc:
        raise WorkflowError(
            f"Invalid printf template {spec.template!r} (use e.g. f%04d.png): {exc}"
        ) from None


def _relative(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def check(spec: Artifact, root: Path, variables: dict[str, str]) -> dict[str, Any]:
    paths = resolve(spec, root, variables)
    result: dict[str, Any] = {
        "label": display(spec, variables),
        "ok": True,
        "found": 0,
        "expected": None,
        "missing": [],
        "too_small": [],
        "message": "",
    }
    existing = [path for path in paths if path.exists()]
    result["found"] = len(existing)
    if spec.optional and not existing:
        return result

    if spec.kind == "dir":
        result["expected"] = spec.count if spec.count is not None else None
        wrong_type = [p for p in paths if not p.is_dir()]
        result["missing"] = [_relative(p, root) for p in paths if not p.exists()]
        if spec.path is not None and not result["missing"]:
            children = list(paths[0].iterdir())
            result["found"] = len(children)
            if spec.count is not None and len(children) != spec.count:
                result["ok"] = False
            elif spec.min_count is not None and len(children) < spec.min_count:
                result["ok"] = False
            result["expected"] = spec.count if spec.count is not None else (
                f">={spec.min_count}" if spec.min_count is not None else None
            )
        elif spec.glob is not None or spec.template is not None:
            if spec.count is not None and len(paths) != spec.count:
                result["ok"] = False
            elif spec.min_count is not None and len(paths) < spec.min_count:
                result["ok"] = False
            result["expected"] = spec.count if spec.count is not None else (
                f">={spec.min_count}" if spec.min_count is not None else None
            )
        if wrong_type:
            result["ok"] = False
            result["message"] = f"not a directory: {_relative(wrong_type[0], root)}"
        return result

    if spec.template is not None:
        result["expected"] = spec.end - spec.start + 1  # type: ignore[operator]
        if spec.count is not None and spec.count != result["expected"]:
            raise WorkflowError(
                f"{spec.display()}: count={spec.count} conflicts with template range"
            )
    elif spec.count is not None:
        result["expected"] = spec.count
    elif spec.min_count is not None:
        result["expected"] = f">={spec.min_count}"

    result["missing"] = [_relative(p, root) for p in paths if not p.exists()]
    non_files = [p for p in paths if p.exists() and not p.is_file()]
    if non_files:
        result["ok"] = False
        result["message"] = f"not a file: {_relative(non_files[0], root)}"
    if result["missing"] or non_files:
        result["ok"] = False
    if spec.count is not None and len(existing) != spec.count:
        result["ok"] = False
    if spec.min_count is not None and len(existing) < spec.min_count:
        result["ok"] = False
    for path in existing:
        if path.is_file() and path.stat().st_size < spec.min_bytes:
            result["too_small"].append(_relative(path, root))
    if result["too_small"]:
        result["ok"] = False
    if spec.path is not None and not paths[0].exists():
        result["ok"] = False
    return result


def summarize(results: list[dict[str, Any]]) -> tuple[bool, str]:
    if not results:
        return True, "no declared outputs"
    if all(r["ok"] for r in results):
        return True, "ok"
    parts = []
    for r in results:
        if r["ok"]:
            continue
        detail = []
        if r["expected"] is not None and r["found"] != r["expected"]:
            detail.append(f"{r['found']}/{r['expected']}")
        if r["missing"]:
            detail.append(f"missing {len(r['missing'])}")
        if r["too_small"]:
            detail.append(f"too small {len(r['too_small'])}")
        if r["message"]:
            detail.append(r["message"])
        parts.append(f"{r['label']}: {', '.join(detail) or 'failed'}")
    return False, "; ".join(parts)


def check_all(specs: tuple[Artifact, ...], root: Path, variables: dict[str, str]) -> tuple[bool, str, list[dict[str, Any]]]:
    results = [check(spec, root, variables) for spec in specs]
    ok, message = summarize(results)
    return ok, message, results


def _input_stats(specs: tuple[Artifact, ...], root: Path, variables: dict[str, str]) -> list[list[Any]]:
    stats: list[list[Any]] = []
    for spec in specs:
        paths = resolve(spec, root, variables)
        for path in paths:
            if not path.exists():
                if spec.optional:
                    continue
                raise WorkflowError(f"Missing required input: {spec.display()} ({path})")
            if path.is_dir():
                for child in sorted(path.rglob("*")):
                    if child.is_file():
                        st = child.stat()
                        stats.append([_relative(child, root), st.st_size, st.st_mtime_ns])
                continue
            if not path.is_file():
                raise WorkflowError(f"Input is not a regular file: {path}")
            st = path.stat()
            stats.append([_relative(path, root), st.st_size, st.st_mtime_ns])
    stats.sort(key=lambda item: item[0])
    return stats


def expanded_commands(stage: Stage, variables: dict[str, str]) -> list[list[str]]:
    return [
        [expand_variables(part, variables, context=f"stage {stage.id}") for part in command]
        for command in stage.commands
    ]


def fingerprint(stage: Stage, root: Path, variables: dict[str, str]) -> str:
    """Stable signature of commands + input file metadata.

    The signature intentionally uses file size and mtime, not a content hash, so
    it remains cheap for the hundreds of rendered frames. Content hashes of the
    release deliverables live in ``release.json``.
    """
    commands = expanded_commands(stage, variables)
    inputs = _input_stats(stage.inputs, root, variables)
    payload = {
        "engine": __version__,
        "stage": stage.id,
        "commands": commands,
        "inputs": inputs,
    }
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def input_status(specs: tuple[Artifact, ...], root: Path, variables: dict[str, str]) -> tuple[bool, str, list[dict[str, Any]]]:
    return check_all(specs, root, variables)
