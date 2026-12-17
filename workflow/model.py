"""Project and release configuration models for the local workflow runner."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


class WorkflowError(RuntimeError):
    """A configuration, planning or execution error shown to the user."""


_PLACEHOLDER = re.compile(r"\{([A-Za-z_][A-Za-z0-9_]*)\}")
_ARTIFACT_KEYS = {
    "path", "glob", "template", "start", "end", "count", "min_count",
    "min_bytes", "kind", "optional", "label",
}
_STAGE_KEYS = {"id", "title", "needs", "commands", "inputs", "outputs"}
_RELEASE_KEYS = {
    "schema", "id", "title", "output_root", "vars", "stages", "verify_stage",
    "prerequisites", "docs", "description",
}
_PROJECT_KEYS = {
    "schema", "project", "paths", "variables", "environments", "tools",
    "state_dir", "release_dir", "minimum_free_gb",
}


def expand_variables(value: str, variables: dict[str, str], *, context: str = "") -> str:
    """Replace {name} placeholders, failing loudly on unknown names."""
    def replace(match: re.Match[str]) -> str:
        name = match.group(1)
        if name not in variables:
            where = f" in {context}" if context else ""
            raise WorkflowError(f"Unknown variable {{{name}}}{where}")
        return str(variables[name])

    return _PLACEHOLDER.sub(replace, str(value))


def _require_str(value: Any, where: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise WorkflowError(f"{where} must be a non-empty string")
    return value


def read_yaml(path: Path) -> dict[str, Any]:
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise WorkflowError(f"Config file not found: {path}") from None
    except yaml.YAMLError as exc:
        raise WorkflowError(f"Invalid YAML in {path}: {exc}") from None
    if not isinstance(data, dict):
        raise WorkflowError(f"{path} must contain a YAML mapping")
    return data


@dataclass(frozen=True)
class Artifact:
    path: str | None = None
    glob: str | None = None
    template: str | None = None
    start: int | None = None
    end: int | None = None
    count: int | None = None
    min_count: int | None = None
    min_bytes: int = 0
    kind: str = "file"
    optional: bool = False
    label: str | None = None

    @classmethod
    def from_dict(cls, data: Any, where: str) -> "Artifact":
        if not isinstance(data, dict):
            raise WorkflowError(f"{where} must be a mapping")
        unknown = set(data) - _ARTIFACT_KEYS
        if unknown:
            raise WorkflowError(f"{where}: unknown field(s) {sorted(unknown)}")
        selectors = [name for name in ("path", "glob", "template") if data.get(name) is not None]
        if len(selectors) != 1:
            raise WorkflowError(f"{where}: specify exactly one of path, glob or template")
        selector = selectors[0]
        value = _require_str(data[selector], f"{where}.{selector}")
        kind = data.get("kind", "file")
        if kind not in {"file", "dir"}:
            raise WorkflowError(f"{where}.kind must be 'file' or 'dir'")
        if selector == "template":
            start, end = data.get("start"), data.get("end")
            if not isinstance(start, int) or not isinstance(end, int) or start > end:
                raise WorkflowError(f"{where}: template needs integer start <= end")
            if kind != "file":
                raise WorkflowError(f"{where}: template artifacts are files")
        else:
            start = data.get("start")
            end = data.get("end")
            if start is not None or end is not None:
                raise WorkflowError(f"{where}: start/end are only valid with template")
        for field_name in ("count", "min_count"):
            value_i = data.get(field_name)
            if value_i is not None and (not isinstance(value_i, int) or value_i < 0):
                raise WorkflowError(f"{where}.{field_name} must be a non-negative integer")
        min_bytes = data.get("min_bytes", 0)
        if not isinstance(min_bytes, int) or min_bytes < 0:
            raise WorkflowError(f"{where}.min_bytes must be a non-negative integer")
        return cls(
            path=data.get("path"),
            glob=data.get("glob"),
            template=data.get("template"),
            start=data.get("start"),
            end=data.get("end"),
            count=data.get("count"),
            min_count=data.get("min_count"),
            min_bytes=min_bytes,
            kind=kind,
            optional=bool(data.get("optional", False)),
            label=data.get("label"),
        )

    def display(self) -> str:
        if self.label:
            return self.label
        if self.path is not None:
            return self.path + ("/" if self.kind == "dir" else "")
        if self.glob is not None:
            suffix = f" x{self.count}" if self.count is not None else ""
            return self.glob + suffix
        return f"{self.template} [{self.start}..{self.end}]"


@dataclass(frozen=True)
class Stage:
    id: str
    title: str
    needs: tuple[str, ...]
    commands: tuple[tuple[str, ...], ...]
    inputs: tuple[Artifact, ...]
    outputs: tuple[Artifact, ...]

    @classmethod
    def from_dict(cls, data: Any, where: str) -> "Stage":
        if not isinstance(data, dict):
            raise WorkflowError(f"{where} must be a mapping")
        unknown = set(data) - _STAGE_KEYS
        if unknown:
            raise WorkflowError(f"{where}: unknown field(s) {sorted(unknown)}")
        stage_id = _require_str(data.get("id"), f"{where}.id")
        commands_raw = data.get("commands")
        if not isinstance(commands_raw, list) or not commands_raw:
            raise WorkflowError(f"{where}.commands must be a non-empty list")
        commands: list[tuple[str, ...]] = []
        for i, command in enumerate(commands_raw):
            if not isinstance(command, list) or not command:
                raise WorkflowError(f"{where}.commands[{i}] must be a non-empty argv list")
            if not all(isinstance(part, str) for part in command):
                raise WorkflowError(f"{where}.commands[{i}] must contain only strings")
            commands.append(tuple(command))
        needs_raw = data.get("needs", [])
        if not isinstance(needs_raw, list) or not all(isinstance(x, str) for x in needs_raw):
            raise WorkflowError(f"{where}.needs must be a list of stage ids")
        artifacts = {}
        for key in ("inputs", "outputs"):
            value = data.get(key, [])
            if not isinstance(value, list):
                raise WorkflowError(f"{where}.{key} must be a list")
            artifacts[key] = tuple(
                Artifact.from_dict(item, f"{where}.{key}[{i}]") for i, item in enumerate(value)
            )
        return cls(
            id=stage_id,
            title=str(data.get("title") or stage_id),
            needs=tuple(needs_raw),
            commands=tuple(commands),
            inputs=artifacts["inputs"],
            outputs=artifacts["outputs"],
        )


@dataclass
class Release:
    id: str
    title: str
    output_root: str
    variables: dict[str, str]
    stages: list[Stage]
    verify_stage: str | None
    prerequisites: list[Artifact]
    docs: list[str]
    description: str | None = None
    config_path: Path | None = None

    def stage_map(self) -> dict[str, Stage]:
        return {stage.id: stage for stage in self.stages}


@dataclass
class Environment:
    name: str
    python: str
    modules: tuple[str, ...]


@dataclass
class Tool:
    name: str
    executable: str
    version: str | None


@dataclass
class Project:
    root: Path
    config_path: Path
    raw: dict[str, Any]
    active_release: str
    base_variables: dict[str, str]
    environments: list[Environment]
    tools: list[Tool]
    state_dir: Path
    release_dir: Path
    minimum_free_gb: float = 10.0
    variables: dict[str, str] = field(default_factory=dict)


def load_project(config_path: str | Path = "workflow.yaml") -> Project:
    config_path = Path(config_path)
    if not config_path.is_absolute():
        config_path = Path.cwd() / config_path
    config_path = config_path.resolve()
    data = read_yaml(config_path)
    unknown = set(data) - _PROJECT_KEYS
    if unknown:
        raise WorkflowError(f"{config_path}: unknown field(s) {sorted(unknown)}")
    root = config_path.parent
    project_data = data.get("project") or {}
    if not isinstance(project_data, dict):
        raise WorkflowError("project must be a mapping")
    active_release = project_data.get("active_release")
    if not active_release:
        raise WorkflowError("project.active_release is required")
    env_data = data.get("environments") or {}
    if not isinstance(env_data, dict):
        raise WorkflowError("environments must be a mapping")
    path_data = data.get("paths") or {}
    variables_data = data.get("variables") or {}
    if not isinstance(path_data, dict) or not isinstance(variables_data, dict):
        raise WorkflowError("paths and variables must be mappings")
    base = {str(k): str(v) for k, v in variables_data.items()}
    base.update({str(k): str(v) for k, v in path_data.items()})
    base["root"] = str(root)
    base["project_name"] = str(project_data.get("name", "project"))

    environments: list[Environment] = []
    for name, env in env_data.items():
        if not isinstance(env, dict):
            raise WorkflowError(f"environment {name} must be a mapping")
        python = expand_variables(
            _require_str(env.get("python"), f"environments.{name}.python"),
            base, context=f"environments.{name}.python",
        )
        modules = env.get("modules", [])
        if not isinstance(modules, list) or not all(isinstance(m, str) for m in modules):
            raise WorkflowError(f"environments.{name}.modules must be a list of module names")
        environments.append(Environment(name=name, python=python, modules=tuple(modules)))

    tools: list[Tool] = []
    tool_data = data.get("tools") or {}
    if not isinstance(tool_data, dict):
        raise WorkflowError("tools must be a mapping")
    for name, tool in tool_data.items():
        if not isinstance(tool, dict):
            raise WorkflowError(f"tools.{name} must be a mapping")
        executable = expand_variables(
            _require_str(tool.get("executable"), f"tools.{name}.executable"),
            base, context=f"tools.{name}.executable",
        )
        tools.append(Tool(name=name, executable=executable, version=tool.get("version")))

    return Project(
        root=root,
        config_path=config_path,
        raw=data,
        active_release=str(active_release),
        base_variables=base,
        environments=environments,
        tools=tools,
        state_dir=(root / str(data.get("state_dir", "logs/workflow"))).resolve(),
        release_dir=(root / str(data.get("release_dir", "workflow/releases"))).resolve(),
        minimum_free_gb=float(data.get("minimum_free_gb", 10.0)),
        variables=base,
    )


def release_path(project: Project, release_id: str) -> Path:
    return project.release_dir / f"{release_id}.yaml"


def list_release_ids(project: Project) -> list[str]:
    if not project.release_dir.is_dir():
        return []
    ids = []
    for path in sorted(project.release_dir.glob("*.yaml")):
        try:
            data = read_yaml(path)
        except WorkflowError:
            continue
        ids.append(str(data.get("id") or path.stem))
    return ids


def load_release(project: Project, release_id: str | None = None) -> Release:
    release_id = release_id or project.active_release
    path = release_path(project, release_id)
    data = read_yaml(path)
    unknown = set(data) - _RELEASE_KEYS
    if unknown:
        raise WorkflowError(f"{path}: unknown field(s) {sorted(unknown)}")
    config_id = str(data.get("id") or release_id)
    if config_id != release_id:
        raise WorkflowError(f"{path}: id {config_id!r} does not match filename {release_id!r}")
    title = _require_str(data.get("title"), f"{path}.title")
    output_root = _require_str(data.get("output_root"), f"{path}.output_root")
    stages_raw = data.get("stages")
    if not isinstance(stages_raw, list) or not stages_raw:
        raise WorkflowError(f"{path}.stages must be a non-empty list")
    stages = [Stage.from_dict(item, f"{path}.stages[{i}]") for i, item in enumerate(stages_raw)]
    ids = [stage.id for stage in stages]
    if len(ids) != len(set(ids)):
        raise WorkflowError(f"{path}: duplicate stage ids")
    known = set(ids)
    for stage in stages:
        missing = [need for need in stage.needs if need not in known]
        if missing:
            raise WorkflowError(f"{path}: stage {stage.id} needs unknown stage(s) {missing}")
    _assert_acyclic(stages, path)
    verify_stage = data.get("verify_stage")
    if verify_stage is not None and verify_stage not in known:
        raise WorkflowError(f"{path}: verify_stage {verify_stage!r} is not a stage")
    for key in ("prerequisites",):
        value = data.get(key, [])
        if not isinstance(value, list):
            raise WorkflowError(f"{path}.{key} must be a list")
    variables = dict(project.base_variables)
    variables["release"] = release_id
    variables["out"] = output_root
    release_vars = data.get("vars") or {}
    if not isinstance(release_vars, dict):
        raise WorkflowError(f"{path}.vars must be a mapping")
    for key, value in release_vars.items():
        variables[str(key)] = str(value)
    docs_raw = data.get("docs") or []
    if not isinstance(docs_raw, list) or not all(isinstance(v, str) for v in docs_raw):
        raise WorkflowError(f"{path}.docs must be a list of paths")
    prerequisites = [
        Artifact.from_dict(item, f"{path}.prerequisites[{i}]")
        for i, item in enumerate(data.get("prerequisites") or [])
    ]
    return Release(
        id=release_id,
        title=title,
        output_root=output_root,
        variables=variables,
        stages=stages,
        verify_stage=verify_stage,
        prerequisites=prerequisites,
        docs=docs_raw,
        description=data.get("description"),
        config_path=path,
    )


def _assert_acyclic(stages: list[Stage], path: Path) -> None:
    by_id = {stage.id: stage for stage in stages}
    visiting: set[str] = set()
    done: set[str] = set()

    def visit(stage_id: str) -> None:
        if stage_id in done:
            return
        if stage_id in visiting:
            raise WorkflowError(f"{path}: dependency cycle involving {stage_id}")
        visiting.add(stage_id)
        for need in by_id[stage_id].needs:
            visit(need)
        visiting.remove(stage_id)
        done.add(stage_id)

    for stage in stages:
        visit(stage.id)


def topo_order(release: Release, targets: list[str] | None = None) -> list[str]:
    """Return a stable dependency-first order for the selected stages."""
    by_id = release.stage_map()
    selected = set(by_id) if not targets or "all" in targets else set()
    if targets and "all" not in targets:
        unknown = [t for t in targets if t not in by_id]
        if unknown:
            raise WorkflowError(f"Unknown stage(s): {unknown}. Available: {list(by_id)}")
        selected = set(targets)

    needed: set[str] = set()

    def add_needs(stage_id: str) -> None:
        if stage_id in needed:
            return
        needed.add(stage_id)
        for need in by_id[stage_id].needs:
            add_needs(need)

    for stage_id in selected:
        add_needs(stage_id)
    ordered: list[str] = []

    def visit(stage_id: str) -> None:
        if stage_id in ordered:
            return
        for need in by_id[stage_id].needs:
            if need in needed:
                visit(need)
        ordered.append(stage_id)

    for stage in release.stages:
        if stage.id in needed:
            visit(stage.id)
    return ordered

