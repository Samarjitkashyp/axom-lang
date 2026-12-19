from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Dict, List


def _read_manifest(project_dir: Path) -> Dict:
    manifest = project_dir / "axom.json"
    if manifest.is_file():
        return json.loads(manifest.read_text(encoding="utf-8"))
    return {
        "name": project_dir.name,
        "version": "1.0.0",
        "lang": "axom",
        "dependencies": {},
    }


def _write_manifest(project_dir: Path, data: Dict) -> None:
    (project_dir / "axom.json").write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def _write_lockfile(project_dir: Path, deps: Dict[str, Dict[str, str]]) -> None:
    lock = {
        "lockfileVersion": 1,
        "packages": deps,
    }
    (project_dir / "axom-lock.json").write_text(
        json.dumps(lock, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def _read_lockfile(project_dir: Path) -> Dict[str, Dict[str, str]]:
    lock_path = project_dir / "axom-lock.json"
    if lock_path.is_file():
        data = json.loads(lock_path.read_text(encoding="utf-8"))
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
    modules_dir = project_dir / "axom_modules"
    modules_dir.mkdir(parents=True, exist_ok=True)

    if src_path.exists():
        src_resolved = src_path.resolve()
        pkg_name = src_resolved.stem if src_resolved.is_file() else src_resolved.name
        dest_dir = modules_dir / pkg_name
        dest_dir.mkdir(parents=True, exist_ok=True)
        if src_resolved.is_file():
            content = src_resolved.read_text(encoding="utf-8")
            (dest_dir / "index.ax").write_text(content, encoding="utf-8")
        else:
            import shutil
            shutil.copytree(src_resolved, dest_dir, dirs_exist_ok=True)
            if not (dest_dir / "index.ax").is_file():
                (dest_dir / "index.ax").write_text(f'// Package {pkg_name}\n', encoding="utf-8")
        digest = hashlib.sha256((dest_dir / "index.ax").read_bytes()).hexdigest()[:16]
        deps[pkg_name] = f"local:{spec}"
        lock_pkgs[pkg_name] = {"version": "1.0.0", "integrity": f"sha256-{digest}", "source": str(spec)}
    else:
        pkg_name = spec.split("@")[0].strip()
        version = spec.split("@")[1].strip() if "@" in spec else "1.0.0"
        dest_dir = modules_dir / pkg_name
        dest_dir.mkdir(parents=True, exist_ok=True)
        stub = (
            f'// AXOM Package: {pkg_name}@{version}\n'
            f'pakdo version = "{version}"\n'
            f'bhejoBahar version\n'
        )
        index_file = dest_dir / "index.ax"
        if not index_file.is_file():
            index_file.write_text(stub, encoding="utf-8")
        digest = hashlib.sha256(index_file.read_bytes()).hexdigest()[:16]
        deps[pkg_name] = f"^{version}"
        lock_pkgs[pkg_name] = {"version": version, "integrity": f"sha256-{digest}", "source": "registry"}

    data["dependencies"] = deps
    _write_manifest(project_dir, data)
    _write_lockfile(project_dir, lock_pkgs)
    return pkg_name


def pkg_remove(project_dir: Path, pkg_name: str) -> bool:
    project_dir = Path(project_dir)
    data = _read_manifest(project_dir)
    deps: Dict[str, str] = dict(data.get("dependencies", {}))
    removed = pkg_name in deps
    deps.pop(pkg_name, None)
    data["dependencies"] = deps
    _write_manifest(project_dir, data)

    lock_pkgs = _read_lockfile(project_dir)
    lock_pkgs.pop(pkg_name, None)
    _write_lockfile(project_dir, lock_pkgs)

    dest_dir = project_dir / "axom_modules" / pkg_name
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
