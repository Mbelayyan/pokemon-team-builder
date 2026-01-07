from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional


@dataclass
class FileCache:
    root: Path
    ttl_seconds: int = 60 * 60 * 24 * 7

    def __post_init__(self) -> None:
        self.root.mkdir(parents=True, exist_ok=True)

    def _path_for_key(self, key: str) -> Path:
        safe = "".join(c if c.isalnum() or c in ("_", "-") else "_" for c in key)
        return self.root / f"{safe}.json"

    def get(self, key: str) -> Optional[dict[str, Any]]:
        p = self._path_for_key(key)
        if not p.exists():
            return None
        data = json.loads(p.read_text())
        if time.time() - data["_saved_at"] > self.ttl_seconds:
            return None
        return data["value"]

    def set(self, key: str, value: dict[str, Any]) -> None:
        self._path_for_key(key).write_text(
            json.dumps({"_saved_at": time.time(), "value": value})
        )
