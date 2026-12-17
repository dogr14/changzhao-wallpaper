"""Command line interface for the local workflow runner."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from . import __version__
from .doctor import print_doctor, run_doctor
from .executor import adopt_stages, run_stages, status_report, verify_release
from .model import (
    Project,
    Release,
    WorkflowError,
    list_release_ids,
    load_project,
    load_release,
)


def _add_common(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--config", dest="sub_config", default=None,
                        help="Path to workflow.yaml (default: ./workflow.yaml)")
    parser.add_argument("--release", dest="sub_release", default=None,
                        help="Release id under workflow/releases (default: active release)")


def _project_and_release(args: argparse.Namespace) -> tuple[Project, Release]:
    config = args.sub_config or args.config
    project = load_project(config)
    release = load_release(project, args.sub_release or args.release)
    return project, release


def _status_human(report: dict[str, Any]) -> None:
    print(f"{report['title']}　release={report['release']}")
    print(f"output_root: {report['output_root']}")
    if report.get("verify_stage"):
        print(f"verify_stage: {report['verify_stage']}")
    print()
    width = max(21, max(len(stage["id"]) for stage in report["stages"]) + 2)
    for stage in report["stages"]:
        stage_id = stage["id"].ljust(width)
        status = stage["status"]
        notes = []
        if not stage["output_ok"]:
            notes.append(stage["output_message"])
        elif not stage["input_ok"]:
            notes.append("inputs: " + stage["input_message"])
        if stage["log"]:
            notes.append("log: " + stage["log"])
        note = "　·　" + "　".join(notes) if notes else ""
        print(f"[{status:13s}] {stage_id} {stage['title']}{note}")
    print()
    print(f"state: {report['state_path']}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="workflow",
        description="Local stage runner for the wallpaper project. "
                    "Use `python -m workflow` or the root wf.cmd wrapper.",
    )
    parser.add_argument("--config", default="workflow.yaml")
    parser.add_argument("--release", default=None)
    parser.add_argument("-V", "--version", action="version", version=f"workflow {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("doctor", help="Check tools, environments, disk and entry inputs")
    _add_common(p)
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("status", help="Show stage state and output completeness")
    _add_common(p)
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("releases", help="List release definitions")
    _add_common(p)

    p = sub.add_parser("run", help="Run stages and their dependencies")
    _add_common(p)
    p.add_argument("targets", nargs="+", help="Stage id(s), or 'all'")
    p.add_argument("--force", action="store_true",
                   help="Re-run the explicitly named target(s), even if up to date")
    p.add_argument("--dry-run", action="store_true", help="Print actions without running")
    p.add_argument("--quiet", action="store_true", help="Do not echo child process output")

    p = sub.add_parser("adopt", help="Register existing outputs as completed (no execution)")
    _add_common(p)
    p.add_argument("stages", nargs="+", help="Stage id(s) whose outputs already exist")

    p = sub.add_parser("verify", help="Force-run the release verification stage")
    _add_common(p)
    p.add_argument("--quiet", action="store_true", help="Do not echo child process output")

    args = parser.parse_args(argv)

    try:
        if args.command == "releases":
            project = load_project(args.sub_config or args.config)
            for rid in list_release_ids(project):
                marker = "*" if rid == project.active_release else " "
                print(f"{marker} {rid}")
            return 0

        project, release = _project_and_release(args)

        if args.command == "doctor":
            report = run_doctor(project, release)
            if args.json:
                print(json.dumps(report, ensure_ascii=False, indent=2))
            else:
                print_doctor(report)
            return 0 if report["overall"] == "ok" else 1

        if args.command == "status":
            report = status_report(project, release)
            if args.json:
                print(json.dumps(report, ensure_ascii=False, indent=2))
            else:
                _status_human(report)
            return 0

        if args.command == "run":
            print(f"{release.title}　release={release.id}", flush=True)
            return run_stages(
                project, release, args.targets,
                force=args.force, dry_run=args.dry_run, quiet=args.quiet,
            )

        if args.command == "adopt":
            return adopt_stages(project, release, args.stages)

        if args.command == "verify":
            print(f"{release.title}　release={release.id}", flush=True)
            return verify_release(project, release, quiet=args.quiet)

        raise WorkflowError(f"Unhandled command: {args.command}")
    except WorkflowError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
