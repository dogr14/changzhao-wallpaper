"""Environment and prerequisite checks for the workflow."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

from .artifacts import check_all, display
from .model import Environment, Project, Release, Tool
from .state import now


def _abs(project: Project, value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else project.root / path


def _python_probe(project: Project, environment: Environment) -> dict[str, Any]:
    executable = _abs(project, environment.python)
    if not executable.is_file():
        return {
            "name": environment.name,
            "python": str(executable),
            "status": "fail",
            "detail": "Python interpreter not found",
            "modules": {},
        }
    code = (
        "import importlib,json,sys\n"
        f"names={list(environment.modules)!r}\n"
        "out={}\n"
        "for n in names:\n"
        " try:\n"
        "  m=importlib.import_module(n)\n"
        "  out[n]={'ok':True,'version':str(getattr(m,'__version__','unknown'))}\n"
        " except Exception as e:\n"
        "  out[n]={'ok':False,'error':str(e)}\n"
        "print(json.dumps({'python':sys.version.split()[0],'modules':out}))\n"
    )
    try:
        proc = subprocess.run(
            [str(executable), "-c", code],
            cwd=str(project.root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {
            "name": environment.name,
            "python": str(executable),
            "status": "fail",
            "detail": f"Cannot run interpreter: {exc}",
            "modules": {},
        }
    lines = [line for line in proc.stdout.splitlines() if line.strip()]
    if proc.returncode != 0 or not lines:
        return {
            "name": environment.name,
            "python": str(executable),
            "status": "fail",
            "detail": (proc.stderr or proc.stdout).strip()[-500:] or "No probe output",
            "modules": {},
        }
    try:
        data = json.loads(lines[-1])
    except json.JSONDecodeError:
        return {
            "name": environment.name,
            "python": str(executable),
            "status": "fail",
            "detail": f"Cannot parse probe output: {lines[-1][:200]}",
            "modules": {},
        }
    modules = data.get("modules", {})
    bad = [name for name, info in modules.items() if not info.get("ok")]
    return {
        "name": environment.name,
        "python": str(executable),
        "python_version": data.get("python"),
        "status": "fail" if bad else "ok",
        "detail": ", ".join(
            f"{name} {info.get('version', '')}".strip() for name, info in modules.items()
        ),
        "modules": modules,
        "missing": bad,
    }


def _blender_probe(project: Project, tool: Tool) -> dict[str, Any]:
    executable = _abs(project, tool.executable)
    if not executable.is_file():
        return {"name": tool.name, "status": "fail", "exe": str(executable), "detail": "executable not found"}
    try:
        proc = subprocess.run(
            [str(executable), "--version"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"name": tool.name, "status": "fail", "exe": str(executable), "detail": str(exc)}
    first = (proc.stdout or proc.stderr).strip().splitlines()
    version_line = first[0] if first else ""
    if proc.returncode != 0:
        return {"name": tool.name, "status": "fail", "exe": str(executable), "detail": version_line}
    status = "ok"
    detail = version_line
    if tool.version and str(tool.version) not in version_line:
        status = "fail"
        detail = f"expected {tool.version}; got {version_line}"
    return {"name": tool.name, "status": status, "exe": str(executable), "version": version_line, "detail": detail}


def _ffmpeg_probe(project: Project) -> dict[str, Any]:
    env = next((e for e in project.environments if "imageio_ffmpeg" in e.modules), None)
    if env is None:
        return {"name": "ffmpeg", "status": "fail", "detail": "No environment declares imageio_ffmpeg"}
    python = _abs(project, env.python)
    if not python.is_file():
        return {"name": "ffmpeg", "status": "fail", "detail": f"Python not found: {python}"}
    probe = "import imageio_ffmpeg as f; print(f.get_ffmpeg_exe())"
    try:
        path_proc = subprocess.run(
            [str(python), "-c", probe], cwd=str(project.root),
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"name": "ffmpeg", "status": "fail", "detail": str(exc)}
    exe = path_proc.stdout.strip().splitlines()[-1] if path_proc.stdout.strip() else ""
    if path_proc.returncode != 0 or not exe or not Path(exe).is_file():
        return {"name": "ffmpeg", "status": "fail", "detail": "Cannot resolve FFmpeg from imageio-ffmpeg"}
    try:
        proc = subprocess.run(
            [exe, "-version"], capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=30,
        )
        enc = subprocess.run(
            [exe, "-hide_banner", "-encoders"], capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=30,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"name": "ffmpeg", "status": "fail", "exe": exe, "detail": str(exc)}
    first = (proc.stdout or proc.stderr).strip().splitlines()
    missing_encoders = [name for name in ("libx264", "libvpx-vp9") if name not in enc.stdout]
    return {
        "name": "ffmpeg",
        "status": "ok" if proc.returncode == 0 and not missing_encoders else "fail",
        "exe": exe,
        "version": first[0] if first else "",
        "missing_encoders": missing_encoders,
        "detail": ", ".join(missing_encoders) if missing_encoders else (first[0] if first else ""),
    }


def _nvidia_probe() -> dict[str, Any]:
    exe = shutil.which("nvidia-smi")
    if not exe:
        return {"name": "nvidia-smi", "status": "warn", "detail": "Not found; GPU load not reported"}
    try:
        proc = subprocess.run(
            [exe, "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"name": "nvidia-smi", "status": "warn", "detail": str(exc)}
    if proc.returncode != 0 or not proc.stdout.strip():
        return {"name": "nvidia-smi", "status": "warn", "detail": (proc.stderr or "No GPU reported").strip()}
    return {"name": "nvidia-smi", "status": "ok", "detail": proc.stdout.strip().replace("\r", "")}


def run_doctor(project: Project, release: Release) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []
    for environment in project.environments:
        checks.append(_python_probe(project, environment))
    for tool in project.tools:
        if tool.name == "blender":
            checks.append(_blender_probe(project, tool))
        else:
            exe = _abs(project, tool.executable)
            checks.append({
                "name": tool.name,
                "status": "ok" if exe.is_file() else "fail",
                "exe": str(exe),
                "detail": "" if exe.is_file() else "executable not found",
            })
    checks.append(_ffmpeg_probe(project))
    checks.append(_nvidia_probe())

    free_gb = shutil.disk_usage(project.root).free / (1024 ** 3)
    checks.append({
        "name": "disk",
        "status": "ok" if free_gb >= project.minimum_free_gb else "fail",
        "detail": f"{free_gb:.1f} GiB free (minimum {project.minimum_free_gb:g} GiB)",
    })

    for artifact in release.prerequisites:
        ok, message, _ = check_all((artifact,), project.root, release.variables)
        checks.append({
            "name": f"prerequisite: {display(artifact, release.variables)}",
            "status": "ok" if ok else "fail",
            "detail": "" if ok else message,
        })
    for stage in release.stages:
        if stage.needs:
            continue
        for artifact in stage.inputs:
            ok, message, _ = check_all((artifact,), project.root, release.variables)
            checks.append({
                "name": f"input: {display(artifact, release.variables)}",
                "status": "ok" if ok else "fail",
                "detail": "" if ok else message,
            })

    for doc in release.docs:
        exists = (project.root / doc).is_file()
        checks.append({
            "name": f"doc: {doc}",
            "status": "ok" if exists else "warn",
            "detail": "" if exists else "document not found",
        })

    overall = "fail" if any(c["status"] == "fail" for c in checks) else "ok"
    report = {"release": release.id, "generated_at": now(), "overall": overall, "checks": checks}
    out_dir = project.state_dir / release.id
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "doctor.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


def print_doctor(report: dict[str, Any]) -> None:
    print(f"Workflow doctor — {report['release']}")
    for check in report["checks"]:
        label = check["status"].upper()
        print(f"[{label:4s}] {check['name']}: {check.get('detail', '')}")
    print(f"overall: {report['overall']}")
