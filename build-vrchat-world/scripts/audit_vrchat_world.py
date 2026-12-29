#!/usr/bin/env python3
"""Check saved Unity 6 Editor and VRChat Worlds SDK versions without starting Unity."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable


SCHEMA_VERSION = 2
EXCLUDED_DIRS = {"Library", "Temp", "Logs"}

# Reviewed Open Beta pairs, not a minimum-version check. See references/unity6.md.
UNITY6_EDITOR = "6000.0.67f1"
UNITY6_SDKS = ("3.11.0-beta.1", "3.11.0-beta.2", "3.11.0-beta.3")
WORLD_PACKAGES = ("com.vrchat.worlds", "com.vrchat.base")


def normalize_relative(path: str | Path) -> str:
    return Path(path).as_posix().lstrip("./")


def is_excluded(relative_path: str | Path) -> bool:
    return any(part in EXCLUDED_DIRS for part in Path(relative_path).parts)


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig", errors="replace")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def utc_mtime(path: Path) -> str:
    return (
        datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc)
        .isoformat(timespec="microseconds")
        .replace("+00:00", "Z")
    )


def file_record(project: Path, relative_path: str | Path) -> dict[str, Any]:
    relative = normalize_relative(relative_path)
    record: dict[str, Any] = {"path": relative, "excluded": is_excluded(relative)}
    if record["excluded"]:
        record.update({"exists": False, "reason": "excluded_directory"})
        return record

    path = project / Path(relative)
    record["exists"] = path.is_file()
    if not record["exists"]:
        return record

    stat = path.stat()
    record.update(
        {
            "bytes": stat.st_size,
            "mtimeUTC": utc_mtime(path),
            "sha256": sha256_file(path),
        }
    )
    return record


def parse_project_version(project: Path, *, summary: bool = False) -> dict[str, Any]:
    relative = "ProjectSettings/ProjectVersion.txt"
    result: dict[str, Any] = {} if summary else {"file": file_record(project, relative)}
    path = project / relative
    if not path.is_file():
        return result

    text = read_text(path)
    for key in ("m_EditorVersion", "m_EditorVersionWithRevision"):
        match = re.search(rf"^{re.escape(key)}:[ \t]*(.*)$", text, re.MULTILINE)
        if match:
            result[key] = match.group(1).strip()
    return result


def load_json(path: Path, relative: str, errors: list[str]) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        value = json.loads(read_text(path))
    except OSError as exc:
        errors.append(f"{relative}: {type(exc).__name__}")
        return None
    except json.JSONDecodeError as exc:
        errors.append(f"{relative}: invalid JSON at line {exc.lineno}, column {exc.colno}")
        return None
    if not isinstance(value, dict):
        errors.append(f"{relative}: top-level JSON must be an object")
        return None
    return value


def package_versions(
    project: Path, errors: list[str], *, summary: bool = False
) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for relative in ("Packages/manifest.json", "Packages/vpm-manifest.json"):
        package_file: dict[str, Any] = {} if summary else {"file": file_record(project, relative)}
        data = load_json(project / relative, relative, errors)
        sections = {"dependencies": "vrchatPackages"}
        if relative == "Packages/vpm-manifest.json":
            sections["locked"] = "lockedPackages"
        for section, field in sections.items():
            if not data or section not in data:
                continue
            dependencies = data[section]
            if not isinstance(dependencies, dict):
                errors.append(f"{relative}: {section} must be an object")
                continue
            versions: dict[str, str] = {}
            for name, value in sorted(dependencies.items()):
                package_name = str(name)
                if not package_name.startswith("com.vrchat."):
                    continue
                if isinstance(value, str):
                    versions[package_name] = value
                elif isinstance(value, dict) and isinstance(value.get("version"), str):
                    versions[package_name] = value["version"]
                else:
                    errors.append(
                        f"{relative}: {section}.{package_name} has unsupported dependency shape"
                    )
            package_file[field] = versions
        result[relative] = package_file
    return result


def check_unity6(
    project: Path, version: dict[str, Any], packages: dict[str, Any], errors: list[str]
) -> dict[str, Any]:
    """Compare saved project metadata only. VPM requirements can be ranges."""
    unverified: list[str] = []
    editor = version.get("m_EditorVersion")
    revision = version.get("m_EditorVersionWithRevision", "").split()
    if not editor:
        unverified.append("Missing m_EditorVersion in ProjectSettings/ProjectVersion.txt")
    elif editor.startswith("2022."):
        errors.append(f"Unity {editor} is a migration source only. Target {UNITY6_EDITOR}.")
    elif editor != UNITY6_EDITOR:
        errors.append(f"Editor {editor} differs from the Unity 6 beta target {UNITY6_EDITOR}")
    if editor and revision and revision[0] != editor:
        errors.append("ProjectVersion.txt has conflicting Editor versions")

    locked = packages["Packages/vpm-manifest.json"].get("lockedPackages", {})
    installed: dict[str, str] = {}
    resolved: dict[str, str] = {}
    for name in WORLD_PACKAGES:
        relative = f"Packages/{name}/package.json"
        metadata = load_json(project / relative, relative, errors)
        if metadata is not None:
            local = metadata.get("version")
            if metadata.get("name") != name or not isinstance(local, str) or not local:
                errors.append(f"{relative}: expected {name} with a version")
            else:
                installed[name] = local
        if name in locked and name in installed and locked[name] != installed[name]:
            errors.append(f"{name}: VPM lock {locked[name]} conflicts with package {installed[name]}")
            continue
        actual = installed.get(name) or locked.get(name)
        if not actual:
            unverified.append(f"{name}: need VPM locked version or {relative}")
            continue
        resolved[name] = actual
        for manifest, data in packages.items():
            declared = data.get("vrchatPackages", {}).get(name, "")
            if declared != actual and re.fullmatch(r"\d+\.\d+\.\d+(?:-[\w.-]+)?", declared):
                unverified.append(
                    f"{manifest}: verify {name} declaration {declared} against resolved {actual}"
                )
        if re.fullmatch(r"3\.10\.\d+", actual):
            errors.append(f"{name} {actual} targets Unity 2022.3")
        elif actual not in UNITY6_SDKS:
            unverified.append(f"{name} {actual}: check release notes for this unreviewed version")
    if len(set(resolved.values())) > 1:
        errors.append("VRChat Worlds and Base versions differ")

    return {
        "scope": "SAVED_VERSIONS_ONLY",
        "targetEditor": UNITY6_EDITOR,
        "reviewedSdkVersions": list(UNITY6_SDKS),
        "localPackages": installed,
        "resolvedVersions": resolved,
        "unverified": unverified,
        "activeBuildProfile": "NOT_CHECKED",
    }


def decode_scene_path(raw: str) -> str:
    """Read a one-line Unity YAML path, preserving plain paths verbatim."""
    if len(raw) < 2:
        return raw
    if raw[0] == raw[-1] == "'":
        path = raw[1:-1].replace("''", "'")
    elif raw[0] == raw[-1] == '"':
        # Unity 6 uses JSON-compatible Unicode escapes for e.g. Chinese names.
        try:
            path = json.loads(raw)
            path.encode("utf-8")  # Reject an unpaired surrogate before reporting.
        except (json.JSONDecodeError, UnicodeEncodeError):
            return raw
    else:
        return raw
    # Decoding must not turn a quoted value into an external file lookup.
    if not path.startswith(("Assets/", "Packages/")) or "\\" in path or ".." in path.split("/"):
        return raw
    if any(ord(char) < 32 for char in path):
        return raw
    return path


def parse_build_settings(project: Path) -> dict[str, Any]:
    relative = "ProjectSettings/EditorBuildSettings.asset"
    result: dict[str, Any] = {
        "file": file_record(project, relative),
        "sceneScope": "GLOBAL_ONLY",
        "scenes": [],
    }
    path = project / relative
    if not path.is_file():
        return result

    current: dict[str, Any] | None = None
    in_scenes = False
    for raw_line in read_text(path).splitlines():
        line = raw_line.strip()
        if not in_scenes:
            in_scenes = line == "m_Scenes:"
            continue
        if line.startswith("m_"):
            break
        if line.startswith("- enabled:"):
            if current is not None:
                result["scenes"].append(current)
            current = {"enabled": line.split(":", 1)[1].strip() == "1"}
        elif current is not None and line.startswith("path:"):
            current["path"] = decode_scene_path(line.split(":", 1)[1].strip())
        elif current is not None and line.startswith("guid:"):
            current["guid"] = line.split(":", 1)[1].strip()
    if current is not None:
        result["scenes"].append(current)
    result["scenePaths"] = [
        scene["path"] for scene in result["scenes"] if isinstance(scene.get("path"), str)
    ]
    return result


def git_validity(project: Path) -> dict[str, Any]:
    command = ["git", "-C", str(project), "rev-parse", "--is-inside-work-tree"]
    try:
        completed = subprocess.run(
            command,
            check=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=10,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"valid": False, "error": type(exc).__name__}

    output = completed.stdout.strip()
    return {
        "valid": completed.returncode == 0 and output == "true",
        "returncode": completed.returncode,
        "output": output,
    }


def unique_paths(paths: Iterable[str]) -> list[str]:
    return sorted({normalize_relative(path) for path in paths})


def build_audit(project: Path, *, summary: bool = False) -> dict[str, Any]:
    errors: list[str] = []
    version = parse_project_version(project, summary=summary)
    vrchat_packages = package_versions(project, errors, summary=summary)
    check = check_unity6(project, version, vrchat_packages, errors)
    status = "BLOCKED" if check["unverified"] else "PASS"
    report = {
        "status": "FAIL" if errors else status,
        "errors": sorted(errors),
        "schemaVersion": SCHEMA_VERSION,
        "project": str(project),
        "projectVersion": version,
        "vrchatPackages": vrchat_packages,
        "unity6": check,
    }
    if summary:
        return report

    build_settings = parse_build_settings(project)
    scene_paths = [
        path for path in build_settings.get("scenePaths", []) if isinstance(path, str)
    ]
    core_paths = unique_paths(
        [
            "AGENTS.md",
            "ProjectSettings/ProjectVersion.txt",
            "ProjectSettings/EditorBuildSettings.asset",
            "Packages/manifest.json",
            "Packages/vpm-manifest.json",
            *(f"Packages/{name}/package.json" for name in WORLD_PACKAGES),
            *scene_paths,
        ]
    )
    scene_existence = [
        {"path": path, "exists": (project / Path(path)).is_file()}
        for path in scene_paths
        if not is_excluded(path)
    ]
    return {
        **report,
        "buildSettings": build_settings,
        "agentsAndScenes": {
            "agents": file_record(project, "AGENTS.md"),
            "majorScenes": sorted(scene_existence, key=lambda item: item["path"]),
        },
        "git": git_validity(project),
        "coreFiles": [file_record(project, path) for path in core_paths],
    }


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True, type=Path, help="VRChat project directory")
    parser.add_argument(
        "--unity6",
        action="store_true",
        help="Accepted for existing callers. Every run checks the Unity 6 target.",
    )
    parser.add_argument(
        "--summary",
        action="store_true",
        help="Read only version metadata. Skip scene inventory, file hashes and Git.",
    )
    parser.add_argument(
        "--output",
        required=False,
        type=Path,
        help="JSON output path; omit it to write only to stdout",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])
    project = args.project.expanduser().resolve()
    if not project.is_dir():
        print(f"project directory does not exist: {project}", file=sys.stderr)
        return 2

    audit = build_audit(project, summary=args.summary)
    payload = json.dumps(audit, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.output is not None and str(args.output) != "-":
        output = args.output.expanduser().resolve()
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("w", encoding="utf-8", newline="\n") as stream:
            stream.write(payload)
    sys.stdout.write(payload)
    return 0 if audit["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
