"""Restricted, local Python workspace for agent-authored code and tests.

This module intentionally does not expose a shell.  It is a defence-in-depth
guardrail for trusted local use, not a replacement for a container or VM.
"""

from __future__ import annotations

import ast
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from typing import Iterable
import venv


SANDBOX_ROOT = (Path(__file__).parent / "sandbox_workspace").resolve()
SANDBOX_VENV = SANDBOX_ROOT / ".venv"
IMPORTS_MANIFEST = SANDBOX_ROOT / ".sandbox_imports.json"
MAX_FILE_BYTES = 32_000
MAX_OUTPUT_CHARS = 12_000
RUN_TIMEOUT_SECONDS = 5
INSTALL_TIMEOUT_SECONDS = 120

_SAFE_STDLIB_IMPORTS = {
    "collections", "dataclasses", "datetime", "decimal", "fractions", "functools",
    "itertools", "json", "math", "random", "re", "statistics", "string", "typing",
}
_PACKAGE_SPEC_PATTERN = re.compile(
    r"^[A-Za-z0-9][A-Za-z0-9._-]*(?:\[[A-Za-z0-9,._-]+\])?"
    r"(?:\s*(?:===|==|!=|<=|>=|~=|<|>)\s*[A-Za-z0-9.*+!_-]+(?:\s*,\s*"
    r"(?:===|==|!=|<=|>=|~=|<|>)\s*[A-Za-z0-9.*+!_-]+)*)?$"
)

_DISALLOWED_NAMES = {
    "__import__", "breakpoint", "compile", "delattr", "dir", "eval", "exec",
    "exit", "getattr", "globals", "help", "input", "locals", "open", "quit",
    "setattr", "vars",
}


def setup_sandbox() -> None:
    """Ensure the isolated workspace exists."""
    SANDBOX_ROOT.mkdir(parents=True, exist_ok=True)


def _safe_path(relative_path: str, *, require_python: bool = False) -> Path:
    if not isinstance(relative_path, str) or not relative_path.strip():
        raise ValueError("A non-empty relative path is required.")

    candidate = Path(relative_path.strip())
    if candidate.is_absolute():
        raise ValueError("Absolute paths are not allowed in the sandbox.")
    if any(part in {".venv", IMPORTS_MANIFEST.name} for part in candidate.parts):
        raise ValueError("The sandbox environment and internal configuration are not directly accessible.")

    target = (SANDBOX_ROOT / candidate).resolve(strict=False)
    if not target.is_relative_to(SANDBOX_ROOT):
        raise ValueError("Path traversal outside the sandbox is not allowed.")
    if require_python and target.suffix.lower() != ".py":
        raise ValueError("Only .py files can be executed in the sandbox.")
    return target


def list_sandbox_files(subdirectory: str = ".") -> list[str]:
    """Return a bounded recursive listing of the workspace."""
    setup_sandbox()
    folder = _safe_path(subdirectory)
    if not folder.exists():
        raise ValueError(f"Folder '{subdirectory}' does not exist.")
    if not folder.is_dir():
        raise ValueError(f"'{subdirectory}' is not a folder.")

    files: list[str] = []
    for path in sorted(folder.rglob("*")):
        if SANDBOX_VENV in path.parents or path == SANDBOX_VENV or path == IMPORTS_MANIFEST:
            continue
        if len(files) >= 200:
            files.append("... listing truncated after 200 items")
            break
        label = path.relative_to(SANDBOX_ROOT).as_posix()
        files.append(f"[Folder] {label}" if path.is_dir() else f"[File] {label}")
    return files


def read_sandbox_file(relative_path: str) -> str:
    setup_sandbox()
    path = _safe_path(relative_path)
    if not path.is_file():
        raise ValueError(f"File '{relative_path}' does not exist.")
    if path.stat().st_size > MAX_FILE_BYTES:
        raise ValueError(f"File exceeds the {MAX_FILE_BYTES}-byte sandbox read limit.")
    return path.read_text(encoding="utf-8", errors="replace")


def write_sandbox_file(relative_path: str, content: str) -> str:
    setup_sandbox()
    if not isinstance(content, str):
        raise ValueError("Sandbox file content must be text.")
    if len(content.encode("utf-8")) > MAX_FILE_BYTES:
        raise ValueError(f"Content exceeds the {MAX_FILE_BYTES}-byte sandbox write limit.")

    path = _safe_path(relative_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return f"Wrote {path.relative_to(SANDBOX_ROOT).as_posix()}."


def _allowed_imports() -> set[str]:
    if not IMPORTS_MANIFEST.is_file():
        return set(_SAFE_STDLIB_IMPORTS)
    try:
        installed = json.loads(IMPORTS_MANIFEST.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return set(_SAFE_STDLIB_IMPORTS)
    return set(_SAFE_STDLIB_IMPORTS) | set(installed.get("import_names", []))


def _validate_python(source: str, allowed_imports: set[str]) -> None:
    """Reject syntax that can reach host files, processes, or the network."""
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        raise ValueError(f"Python syntax error: {exc.msg} (line {exc.lineno}).") from exc

    for node in ast.walk(tree):
        if isinstance(node, (ast.Global, ast.Nonlocal)):
            raise ValueError("Global/nonlocal declarations are not allowed in sandbox code.")
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            modules = [alias.name for alias in node.names] if isinstance(node, ast.Import) else [node.module or ""]
            for module in modules:
                root_module = module.split(".")[0]
                if root_module not in allowed_imports:
                    raise ValueError(f"Import '{root_module}' is not allowed in sandbox code.")
        if isinstance(node, ast.Name) and node.id in _DISALLOWED_NAMES:
            raise ValueError(f"'{node.id}' is not allowed in sandbox code.")
        if isinstance(node, ast.Attribute) and node.attr.startswith("__"):
            raise ValueError("Dunder attribute access is not allowed in sandbox code.")


def _limit_resources() -> None:
    """Apply POSIX process limits immediately before the child Python starts."""
    import resource

    resource.setrlimit(resource.RLIMIT_CPU, (RUN_TIMEOUT_SECONDS, RUN_TIMEOUT_SECONDS + 1))
    resource.setrlimit(resource.RLIMIT_AS, (256 * 1024 * 1024, 256 * 1024 * 1024))
    resource.setrlimit(resource.RLIMIT_FSIZE, (MAX_FILE_BYTES, MAX_FILE_BYTES))
    resource.setrlimit(resource.RLIMIT_NOFILE, (32, 32))


def _trim_output(text: str) -> str:
    if len(text) <= MAX_OUTPUT_CHARS:
        return text
    return text[:MAX_OUTPUT_CHARS] + "\n... output truncated"


def _venv_python() -> Path:
    return SANDBOX_VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def _validate_package_spec(package: str) -> str:
    if not isinstance(package, str) or not _PACKAGE_SPEC_PATTERN.fullmatch(package.strip()):
        raise ValueError(f"Invalid package specification: {package!r}")
    return package.strip()


def install_python_packages(packages: Iterable[str], import_names: Iterable[str]) -> str:
    """Install validated PyPI packages only into the sandbox virtual environment."""
    setup_sandbox()
    normalized_packages = [_validate_package_spec(package) for package in packages]
    if not normalized_packages:
        raise ValueError("At least one Python package is required.")

    normalized_imports: list[str] = []
    for name in import_names:
        if not isinstance(name, str) or not name.isidentifier():
            raise ValueError(f"Invalid Python import name: {name!r}")
        normalized_imports.append(name)

    python_executable = _venv_python()
    if not python_executable.is_file():
        venv.EnvBuilder(with_pip=True, clear=False).create(SANDBOX_VENV)

    try:
        result = subprocess.run(
            [str(python_executable), "-m", "pip", "install", "--disable-pip-version-check", "--no-input", *normalized_packages],
            cwd=SANDBOX_ROOT,
            env={"PATH": os.environ.get("PATH", ""), "PYTHONIOENCODING": "utf-8"},
            capture_output=True,
            text=True,
            timeout=INSTALL_TIMEOUT_SECONDS,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return f"Package installation timed out after {INSTALL_TIMEOUT_SECONDS} seconds."

    output = _trim_output((result.stdout + result.stderr).strip())
    if result.returncode != 0:
        return f"Package installation failed with exit code {result.returncode}:\n{output or '(no output)'}"

    existing_imports = _allowed_imports() - _SAFE_STDLIB_IMPORTS
    IMPORTS_MANIFEST.write_text(
        json.dumps({"import_names": sorted(existing_imports | set(normalized_imports))}, indent=2),
        encoding="utf-8",
    )
    return f"Installed in the sandbox virtual environment: {', '.join(normalized_packages)}."


def run_python_file(relative_path: str) -> str:
    """Run a self-contained Python file and return its bounded test output."""
    setup_sandbox()
    path = _safe_path(relative_path, require_python=True)
    if not path.is_file():
        raise ValueError(f"Python file '{relative_path}' does not exist.")
    if path.stat().st_size > MAX_FILE_BYTES:
        raise ValueError(f"File exceeds the {MAX_FILE_BYTES}-byte execution limit.")

    source = path.read_text(encoding="utf-8", errors="strict")
    _validate_python(source, _allowed_imports())
    try:
        result = subprocess.run(
            [str(_venv_python()) if _venv_python().is_file() else sys.executable, "-I", str(path)],
            cwd=SANDBOX_ROOT,
            env={"PATH": "", "PYTHONIOENCODING": "utf-8"},
            capture_output=True,
            text=True,
            timeout=RUN_TIMEOUT_SECONDS,
            check=False,
            preexec_fn=_limit_resources if os.name == "posix" else None,
        )
    except subprocess.TimeoutExpired:
        return f"Timed out after {RUN_TIMEOUT_SECONDS} seconds."

    output = _trim_output((result.stdout + result.stderr).strip())
    if not output:
        output = "(no output)"
    status = "passed" if result.returncode == 0 else f"failed with exit code {result.returncode}"
    return f"Sandbox run {status}:\n{output}"
