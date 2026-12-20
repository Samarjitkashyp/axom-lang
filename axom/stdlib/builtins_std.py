from __future__ import annotations

import base64
import datetime
import hashlib
import math
import os
import time
import uuid
from pathlib import Path
from typing import Any, Callable, Dict


class StdlibNamespace:
    def __init__(self, name: str, members: Dict[str, Any]) -> None:
        self.name = name
        self._stdlib_members = members


def json_response(data: Any, status: int = 200, headers: Dict[str, str] | None = None) -> Dict[str, Any]:
    return {
        "__axom_json__": True,
        "body": data,
        "status": int(status),
        "headers": {str(k): str(v) for k, v in (headers or {}).items()},
    }


def text_response(data: Any, status: int = 200, headers: Dict[str, str] | None = None) -> Dict[str, Any]:
    return {
        "__axom_response__": True,
        "body": "" if data is None else str(data),
        "status": int(status),
        "headers": {str(k): str(v) for k, v in (headers or {}).items()},
    }


def build_stdlib_modules(fs_root: Path | str | None = None) -> Dict[str, StdlibNamespace]:
    from axom.security import safe_path_join
    sandbox_root = Path(fs_root).resolve() if fs_root is not None else None

    def _resolve_fs(p: Any) -> Path:
        if sandbox_root is not None:
            return safe_path_join(sandbox_root, str(p))
        return Path(str(p))

    math_members: Dict[str, Any] = {
        "PI": math.pi,
        "E": math.e,
        "sqrt": lambda x: math.sqrt(float(x)),
        "pow": lambda x, y: math.pow(float(x), float(y)),
        "abs": lambda x: abs(x),
        "min": lambda *xs: min(xs),
        "max": lambda *xs: max(xs),
        "floor": lambda x: math.floor(float(x)),
        "ceil": lambda x: math.ceil(float(x)),
    }

    def _file_read(p: str) -> str:
        return _resolve_fs(p).read_text(encoding="utf-8")

    def _file_write(p: str, data: Any) -> bool:
        target = _resolve_fs(p)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(str(data), encoding="utf-8")
        return True

    def _file_exists(p: str) -> bool:
        return _resolve_fs(p).exists()

    def _file_delete(p: str) -> bool:
        target = _resolve_fs(p)
        if target.is_file():
            target.unlink()
            return True
        return False

    file_members: Dict[str, Any] = {
        "read": _file_read,
        "padho": _file_read,
        "write": _file_write,
        "likho": _file_write,
        "exists": _file_exists,
        "haiKya": _file_exists,
        "delete": _file_delete,
        "hatao": _file_delete,
    }

    date_members: Dict[str, Any] = {
        "now": lambda: datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "abhi": lambda: datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "timestamp": lambda: int(time.time() * 1000),
        "formatDate": lambda ms: datetime.datetime.fromtimestamp(
            float(ms) / 1000.0, tz=datetime.timezone.utc
        ).strftime("%Y-%m-%d %H:%M:%S"),
    }

    crypto_members: Dict[str, Any] = {
        "sha256": lambda txt: hashlib.sha256(str(txt).encode("utf-8")).hexdigest(),
        "uuid": lambda: str(uuid.uuid4()),
        "base64Encode": lambda txt: base64.b64encode(str(txt).encode("utf-8")).decode("ascii"),
        "base64Decode": lambda txt: base64.b64decode(str(txt).encode("ascii")).decode("utf-8"),
    }

    env_members: Dict[str, Any] = {
        "get": lambda key, default=None: os.environ.get(str(key), default),
    }

    math_ns = StdlibNamespace("math", math_members)
    file_ns = StdlibNamespace("file", file_members)
    date_ns = StdlibNamespace("date", date_members)
    crypto_ns = StdlibNamespace("crypto", crypto_members)
    env_ns = StdlibNamespace("env", env_members)

    return {
        "math": math_ns,
        "ganit": math_ns,
        "file": file_ns,
        "fayal": file_ns,
        "date": date_ns,
        "samay": date_ns,
        "crypto": crypto_ns,
        "gupt": crypto_ns,
        "env": env_ns,
        "mahaul": env_ns,
    }
