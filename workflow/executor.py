"""Stage planning, run, adoption and status inspection."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from . import __version__
from .artifacts import check_all, expanded_commands, fingerprint
from .model import Project, Release, Stage, WorkflowError, topo_order
from .state import load_state, new_run_dir, now, rel, write_state


def _inputs_state(project: Project, release: Release, stage: Stage) -> tuple[bool, str, str | None]:
    ok, message, _ = check_all(stage.inputs, project.root, release.variables)
    if not ok:
        return False, message, None
    try:
        return True, "ok", fingerprint(stage, project.root, release.variables)
    except WorkflowError as exc:
        return False, str(exc), None


def assess(project: Project, release: Release, stage: Stage, state: dict[str, Any]) -> dict[str, Any]:
    """Compute the current status of a stage without running anything."""
    output_ok, output_message, output_results = check_all(
        stage.outputs, project.root, release.variables
    )
    input_ok, input_message, signature = _inputs_state(project, release, stage)
    record = state.get("stages", {}).get(stage.id)
    record_status = record.get("status") if record else None
    up_to_date = False

    if record_status in ("ok", "adopted"):
        if not output_ok:
            status = "missing"
        elif not input_ok:
            status = "input missing"
        elif signature != record.get("signature"):
            status = "stale"
        else:
            status = record_status
            up_to_date = True
    elif record_status == "failed":
        status = "failed"
    elif record_status == "running":
        status = "running"
    else:
        status = "unregistered" if output_ok else "pending"

    return {
        "id": stage.id,
        "title": stage.title,
        "needs": list(stage.needs),
        "status": status,
        "up_to_date": up_to_date,
        "output_ok": output_ok,
        "output_message": output_message,
        "output_results": output_results,
        "input_ok": input_ok,
        "input_message": input_message,
        "signature": signature,
        "record": record,
    }


def _resolve_executable(argv: list[str], root: Path) -> list[str]:
    if not argv:
        return argv
    exe = argv[0]
    path = Path(exe)
    if not path.is_absolute():
        candidate = root / path
        if candidate.is_file():
            argv = [str(candidate), *argv[1:]]
            return argv
    found = shutil.which(exe)
    if found:
        argv = [found, *argv[1:]]
    return argv


def _run_command(
    argv: list[str],
    project: Project,
    log_path: Path | None,
    quiet: bool,
) -> int:
    env = os.environ.copy()
    env.update({"PYTHONUTF8": "1", "PYTHONUNBUFFERED": "1", "PYTHONIOENCODING": "utf-8"})
    argv = _resolve_executable(argv, project.root)
    display = subprocess.list2cmdline(argv)
    if log_path is not None:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        log = log_path.open("a", encoding="utf-8", errors="replace")
        log.write(f"$ {display}\n")
        log.flush()
    else:
        log = None
    if not quiet:
        print(f"$ {display}", flush=True)
    proc = subprocess.Popen(
        argv,
        cwd=str(project.root),
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
    )
    assert proc.stdout is not None
    try:
        for line in proc.stdout:
            if not quiet:
                sys.stdout.write(line)
                sys.stdout.flush()
            if log is not None:
                log.write(line)
                log.flush()
        code = proc.wait()
    except KeyboardInterrupt:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
        raise
    finally:
        proc.stdout.close()
        if log is not None:
            log.write(f"\n[exit code {proc.returncode}]\n")
            log.close()
    return code


def run_stages(
    project: Project,
    release: Release,
    targets: list[str],
    *,
    force: bool = False,
    dry_run: bool = False,
    quiet: bool = False,
) -> int:
    """Run selected stages and their dependencies. Return a process exit code."""
    by_id = release.stage_map()
    plan = topo_order(release, targets)
    if not plan:
        raise WorkflowError("No stages selected")
    if "all" in targets and len(targets) > 1:
        raise WorkflowError("'all' must be used alone")
    explicit = set(by_id) if "all" in targets else set(targets)
    unknown = [target for target in targets if target != "all" and target not in by_id]
    if unknown:
        raise WorkflowError(f"Unknown stage(s): {unknown}. Available: {list(by_id)}")
    forced = set(plan) if force and "all" in explicit else (set(targets) & set(plan) if force else set())
    state = load_state(project, release)
    run_dir = None if dry_run else new_run_dir(project, release)
    outcomes: list[dict[str, Any]] = []

    for stage_id in plan:
        stage = by_id[stage_id]
        assessment = assess(project, release, stage, state)
        if assessment["up_to_date"] and stage_id not in forced:
            if not quiet:
                print(f"[SKIP] {stage.id} — {stage.title}（{assessment['status']}）", flush=True)
            outcomes.append({"stage": stage.id, "action": "skip", "status": assessment["status"]})
            continue

        commands = expanded_commands(stage, release.variables)
        if not dry_run:
            if not assessment["input_ok"]:
                raise WorkflowError(
                    f"Stage {stage.id} has missing/invalid inputs: {assessment['input_message']}"
                )
        if dry_run:
            print(f"[PLAN] {stage.id} — {stage.title}", flush=True)
            for argv in commands:
                print(f"       {subprocess.list2cmdline(_resolve_executable(argv, project.root))}", flush=True)
            outcomes.append({"stage": stage.id, "action": "plan", "status": assessment["status"]})
            continue

        assert run_dir is not None
        log_path = run_dir / f"{stage.id}.log"
        started = now()
        started_clock = time.monotonic()
        record: dict[str, Any] = {
            "status": "running",
            "title": stage.title,
            "signature": assessment["signature"],
            "started": started,
            "log": rel(project, log_path),
            "commands": commands,
            "engine_version": __version__,
        }
        state.setdefault("stages", {})[stage.id] = record
        write_state(project, release, state)
        print(f"[RUN] {stage.id} — {stage.title}", flush=True)
        exit_code = 0
        try:
            for argv in commands:
                code = _run_command(argv, project, log_path, quiet)
                if code != 0:
                    exit_code = code
                    break
        except KeyboardInterrupt:
            exit_code = 130
            record.update({"status": "failed", "exit_code": exit_code, "finished": now(),
                           "error": "interrupted"})
            record["duration_seconds"] = round(time.monotonic() - started_clock, 2)
            state["stages"][stage.id] = record
            write_state(project, release, state)
            print(f"\n[INTERRUPTED] {stage.id}", flush=True)
            return 130

        duration = round(time.monotonic() - started_clock, 2)
        if exit_code == 0:
            out_ok, out_message, _ = check_all(stage.outputs, project.root, release.variables)
            if not out_ok:
                exit_code = 1
                error = f"Output validation failed: {out_message}"
            else:
                error = None
        else:
            error = f"Command failed with exit code {exit_code}"
        if exit_code == 0:
            # Re-read the signature after commands. This matters when a stage
            # depends on files produced by another command in the same stage.
            _, _, final_signature = _inputs_state(project, release, stage)
            record.update({
                "status": "ok",
                "signature": final_signature or assessment["signature"],
                "finished": now(),
                "duration_seconds": duration,
                "exit_code": 0,
                "output_summary": "ok",
            })
            print(f"[OK] {stage.id}（{duration:.1f}s）", flush=True)
            outcomes.append({"stage": stage.id, "action": "run", "status": "ok"})
        else:
            record.update({
                "status": "failed",
                "finished": now(),
                "duration_seconds": duration,
                "exit_code": exit_code,
                "error": error,
            })
            state["stages"][stage.id] = record
            write_state(project, release, state)
            print(f"[FAIL] {stage.id} — {error}", flush=True)
            outcomes.append({"stage": stage.id, "action": "run", "status": "failed"})
            _write_summary(project, run_dir, release, targets, outcomes, state)
            return 1 if exit_code != 130 else 130
        state["stages"][stage.id] = record
        write_state(project, release, state)
        _write_summary(project, run_dir, release, targets, outcomes, state)

    if run_dir is not None:
        _write_summary(project, run_dir, release, targets, outcomes, state)
    print("dry-run 完成（未执行）。" if dry_run else "完成。", flush=True)
    return 0


def _write_summary(
    project: Project,
    run_dir: Path,
    release: Release,
    targets: list[str],
    outcomes: list[dict[str, Any]],
    state: dict[str, Any],
) -> None:
    data = {
        "started_release": release.id,
        "targets": targets,
        "written_at": now(),
        "outcomes": outcomes,
        "state_updated": state.get("updated"),
    }
    (run_dir / "summary.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def adopt_stages(project: Project, release: Release, targets: list[str]) -> int:
    by_id = release.stage_map()
    unknown = [target for target in targets if target not in by_id]
    if unknown:
        raise WorkflowError(f"Unknown stage(s): {unknown}. Available: {list(by_id)}")
    state = load_state(project, release)
    failed = False
    for stage_id in targets:
        stage = by_id[stage_id]
        out_ok, out_message, _ = check_all(stage.outputs, project.root, release.variables)
        if not out_ok:
            print(f"[FAIL] {stage.id} — outputs incomplete: {out_message}", flush=True)
            failed = True
            continue
        input_ok, input_message, signature = _inputs_state(project, release, stage)
        if not input_ok:
            print(f"[FAIL] {stage.id} — inputs invalid: {input_message}", flush=True)
            failed = True
            continue
        state.setdefault("stages", {})[stage.id] = {
            "status": "adopted",
            "title": stage.title,
            "signature": signature,
            "adopted": now(),
            "output_summary": "ok",
            "engine_version": __version__,
        }
        write_state(project, release, state)
        print(f"[ADOPT] {stage.id} — {stage.title}", flush=True)
    return 1 if failed else 0


def verify_release(project: Project, release: Release, *, quiet: bool = False) -> int:
    if not release.verify_stage:
        raise WorkflowError(f"Release {release.id} does not define verify_stage")
    return run_stages(project, release, [release.verify_stage], force=True, quiet=quiet)


def status_report(project: Project, release: Release) -> dict[str, Any]:
    state = load_state(project, release)
    stages = []
    for stage in release.stages:
        assessment = assess(project, release, stage, state)
        stages.append({
            "id": assessment["id"],
            "title": assessment["title"],
            "needs": assessment["needs"],
            "status": assessment["status"],
            "up_to_date": assessment["up_to_date"],
            "output_ok": assessment["output_ok"],
            "output_message": assessment["output_message"],
            "input_ok": assessment["input_ok"],
            "input_message": assessment["input_message"],
            "log": assessment["record"].get("log") if assessment["record"] else None,
            "started": assessment["record"].get("started") if assessment["record"] else None,
            "finished": assessment["record"].get("finished") if assessment["record"] else None,
        })
    return {
        "release": release.id,
        "title": release.title,
        "output_root": release.output_root,
        "state_path": str(project.state_dir / release.id / "state.json"),
        "verify_stage": release.verify_stage,
        "stages": stages,
    }
