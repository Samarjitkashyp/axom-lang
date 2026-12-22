from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import shutil
from typing import Dict, List
from uuid import uuid4


def _package_digest(package_dir: Path) -> str:
    digest = hashlib.sha256()
    for file_path in sorted(p for p in package_dir.rglob("*") if p.is_file()):
        rel_path = file_path.relative_to(package_dir).as_posix().encode("utf-8")
        digest.update(len(rel_path).to_bytes(4, "big"))
        digest.update(rel_path)
        contents = file_path.read_bytes()
        digest.update(len(contents).to_bytes(8, "big"))
        digest.update(contents)
    return digest.hexdigest()[:16]


def _read_manifest(project_dir: Path) -> Dict:
    manifest = project_dir / "axom.json"
    if manifest.is_file():
        data = json.loads(manifest.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("AXOM manifest must contain a JSON object.")
        dependencies = data.get("dependencies", {})
        if not isinstance(dependencies, dict) or any(
            not isinstance(name, str) or not isinstance(spec, str)
            for name, spec in dependencies.items()
        ):
            raise ValueError("AXOM manifest 'dependencies' must map package names to strings.")
        return data
    return {
        "name": project_dir.name,
        "version": "1.0.0",
        "lang": "axom",
        "dependencies": {},
    }


def _atomic_write_json(path: Path, data: Dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_name(f".{path.name}.tmp-{uuid4().hex}")
    try:
        temp_path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        os.replace(temp_path, path)
    finally:
        if temp_path.exists():
            temp_path.unlink()


def _write_manifest(project_dir: Path, data: Dict) -> None:
    _atomic_write_json(project_dir / "axom.json", data)


def _write_lockfile(project_dir: Path, deps: Dict[str, Dict[str, str]]) -> None:
    lock = {
        "lockfileVersion": 1,
        "packages": deps,
    }
    _atomic_write_json(project_dir / "axom-lock.json", lock)


def _read_lockfile(project_dir: Path) -> Dict[str, Dict[str, str]]:
    lock_path = project_dir / "axom-lock.json"
    if lock_path.is_file():
        data = json.loads(lock_path.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or not isinstance(data.get("packages", {}), dict):
            raise ValueError("AXOM lock file must contain a 'packages' object.")
        return dict(data.get("packages", {}))
    return {}


def pkg_init(project_dir: Path) -> Path:
    project_dir = Path(project_dir)
    project_dir.mkdir(parents=True, exist_ok=True)
    data = _read_manifest(project_dir)
    data.setdefault("dependencies", {})
    _write_manifest(project_dir, data)
    _write_lockfile(project_dir, _read_lockfile(project_dir))
    return project_dir / "axom.json"


def pkg_install(project_dir: Path, spec: str) -> str:
    project_dir = Path(project_dir)
    data = _read_manifest(project_dir)
    deps: Dict[str, str] = dict(data.get("dependencies", {}))
    lock_pkgs = _read_lockfile(project_dir)

    src_path = Path(spec)
    if not src_path.is_absolute():
        project_relative = project_dir / src_path
        if project_relative.exists():
            src_path = project_relative
    modules_dir = project_dir / "axom_modules"
    modules_dir.mkdir(parents=True, exist_ok=True)

    if src_path.exists():
        src_resolved = src_path.resolve()
        pkg_name = src_resolved.stem if src_resolved.is_file() else src_resolved.name
        if not re.fullmatch(r"[A-Za-z0-9_-]+", pkg_name):
            raise ValueError(f"Invalid package name: {pkg_name!r}")
        dest_dir = modules_dir / pkg_name
        modules_root = modules_dir.resolve()
        if not dest_dir.resolve().is_relative_to(modules_root):
            raise ValueError(f"Package path escapes axom_modules/: {pkg_name!r}")
        stage_dir = modules_dir / f".{pkg_name}.stage-{uuid4().hex}"
        backup_dir = modules_dir / f".{pkg_name}.backup-{uuid4().hex}"
        if src_resolved.is_file():
            content = src_resolved.read_text(encoding="utf-8")
            stage_dir.mkdir()
            (stage_dir / "index.ax").write_text(content, encoding="utf-8")
        else:
            shutil.copytree(src_resolved, stage_dir)
            if not (stage_dir / "index.ax").is_file():
                (stage_dir / "index.ax").write_text(f'// Package {pkg_name}\n', encoding="utf-8")
        digest = _package_digest(stage_dir)
        try:
            if dest_dir.exists():
                os.replace(dest_dir, backup_dir)
            try:
                os.replace(stage_dir, dest_dir)
            except OSError:
                if backup_dir.exists() and not dest_dir.exists():
                    os.replace(backup_dir, dest_dir)
                raise
            if backup_dir.exists():
                shutil.rmtree(backup_dir, ignore_errors=True)
        finally:
            if stage_dir.exists():
                shutil.rmtree(stage_dir, ignore_errors=True)
        deps[pkg_name] = f"local:{spec}"
        lock_pkgs[pkg_name] = {"version": "1.0.0", "integrity": f"sha256-{digest}", "source": str(spec)}
    else:
        raise ValueError(
            "Registry packages are not supported yet. Install a local .ax file or package directory."
        )

    data["dependencies"] = deps
    _write_manifest(project_dir, data)
    _write_lockfile(project_dir, lock_pkgs)
    return pkg_name


def pkg_remove(project_dir: Path, pkg_name: str) -> bool:
    project_dir = Path(project_dir)
    if not re.fullmatch(r"[A-Za-z0-9_-]+", pkg_name):
        raise ValueError(f"Invalid package name: {pkg_name!r}")
    data = _read_manifest(project_dir)
    deps: Dict[str, str] = dict(data.get("dependencies", {}))
    removed = pkg_name in deps
    if not removed:
        return False
    deps.pop(pkg_name, None)
    data["dependencies"] = deps
    _write_manifest(project_dir, data)

    lock_pkgs = _read_lockfile(project_dir)
    lock_pkgs.pop(pkg_name, None)
    _write_lockfile(project_dir, lock_pkgs)

    modules_dir = (project_dir / "axom_modules").resolve()
    dest_dir = (modules_dir / pkg_name).resolve()
    if not dest_dir.is_relative_to(modules_dir):
        raise ValueError(f"Package path escapes axom_modules/: {pkg_name!r}")
    if dest_dir.exists():
        import shutil
        shutil.rmtree(dest_dir, ignore_errors=True)
    return removed


def pkg_list(project_dir: Path) -> List[Dict[str, str]]:
    project_dir = Path(project_dir)
    data = _read_manifest(project_dir)
    deps: Dict[str, str] = dict(data.get("dependencies", {}))
    lock_pkgs = _read_lockfile(project_dir)
    return [
        {
            "name": name,
            "spec": spec,
            "integrity": lock_pkgs.get(name, {}).get("integrity", "unlocked"),
        }
        for name, spec in sorted(deps.items())
    ]
