"""Safe local operations for the Sanju Windows Companion. Standard library only."""
from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path
from typing import Iterable


WORKFLOWS = {
    "git_status": {
        "label": "Git status (read-only)",
        "program": "git",
        "args": ["status", "--short", "--branch"],
        "runs_project_code": False,
    },
    "git_diff_stat": {
        "label": "Git diff summary (read-only)",
        "program": "git",
        "args": ["diff", "--stat"],
        "runs_project_code": False,
    },
    "rust_fmt": {
        "label": "Rust formatting check",
        "program": "cargo",
        "args": ["fmt", "--check"],
        "runs_project_code": False,
    },
    "rust_tests": {
        "label": "Run Rust tests",
        "program": "cargo",
        "args": ["test"],
        "runs_project_code": True,
    },
    "python_compile": {
        "label": "Python syntax compile",
        "program": sys.executable,
        "args": ["-m", "compileall", "-q", "."],
        "runs_project_code": False,
    },
    "python_tests": {
        "label": "Run Python pytest suite",
        "program": sys.executable,
        "args": ["-m", "pytest"],
        "runs_project_code": True,
    },
}


class PermissionErrorSafe(ValueError):
    """Raised when a requested path is outside a user-approved folder."""


def canonical_existing_path(value: str | os.PathLike[str]) -> Path:
    path = Path(value).expanduser()
    try:
        return path.resolve(strict=True)
    except (OSError, RuntimeError) as exc:
        raise ValueError("The selected path does not exist or cannot be resolved.") from exc


def ensure_within_approved_folder(
    candidate: str | os.PathLike[str],
    approved_roots: Iterable[str | os.PathLike[str]],
    *,
    must_be_file: bool | None = None,
) -> Path:
    """Resolve a path and reject traversal/symlink escapes from approved roots."""
    path = canonical_existing_path(candidate)
    if must_be_file is True and not path.is_file():
        raise ValueError("A file must be selected.")
    if must_be_file is False and not path.is_dir():
        raise ValueError("A folder must be selected.")

    for raw_root in approved_roots:
        try:
            root = canonical_existing_path(raw_root)
        except ValueError:
            continue
        if root.is_dir() and (path == root or root in path.parents):
            return path

    raise PermissionErrorSafe("Access denied: this path is outside all approved folders.")


def list_approved_entries(
    root: str | os.PathLike[str],
    approved_roots: Iterable[str | os.PathLike[str]],
    *,
    limit: int = 250,
) -> list[dict[str, str]]:
    folder = ensure_within_approved_folder(root, approved_roots, must_be_file=False)
    entries: list[dict[str, str]] = []
    for item in sorted(folder.iterdir(), key=lambda p: (not p.is_dir(), p.name.casefold())):
        try:
            resolved = item.resolve(strict=True)
            ensure_within_approved_folder(resolved, approved_roots)
        except (OSError, ValueError):
            continue
        entries.append({
            "name": item.name,
            "kind": "folder" if item.is_dir() else "file",
        })
        if len(entries) >= max(1, min(limit, 250)):
            break
    return entries


def approved_executable_path(
    candidate: str | os.PathLike[str],
    approved_apps: Iterable[str | os.PathLike[str]],
) -> Path:
    path = canonical_existing_path(candidate)
    if not path.is_file() or path.suffix.casefold() != ".exe":
        raise PermissionErrorSafe("Only a user-selected Windows .exe may be launched.")
    allowed = {str(Path(p).expanduser().resolve()).casefold() for p in approved_apps}
    if str(path).casefold() not in allowed:
        raise PermissionErrorSafe("This application has not been approved.")
    return path


def build_workflow_command(
    workflow_id: str,
    project_root: str | os.PathLike[str],
    approved_roots: Iterable[str | os.PathLike[str]],
) -> tuple[list[str], bool, str]:
    """Return a fixed executable+argument vector. No shell or user-supplied command text."""
    if workflow_id not in WORKFLOWS:
        raise ValueError("Unknown developer workflow.")
    root = ensure_within_approved_folder(project_root, approved_roots, must_be_file=False)
    spec = WORKFLOWS[workflow_id]
    program = spec["program"]

    if program == sys.executable:
        executable = sys.executable
    else:
        executable = shutil.which(program)
        if not executable:
            raise FileNotFoundError(f"{program} is not installed or is not on PATH.")

    command = [str(executable), *list(spec["args"])]
    return command, bool(spec["runs_project_code"]), str(root)


def launch_approved_application(
    candidate: str | os.PathLike[str],
    approved_apps: Iterable[str | os.PathLike[str]],
) -> tuple[str, str]:
    path = approved_executable_path(candidate, approved_apps)
    return str(path), str(path.parent)
