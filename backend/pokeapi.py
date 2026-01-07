from __future__ import annotations
import requests
from dataclasses import dataclass
from typing import Any
from cache import FileCache

BASE = "https://pokeapi.co/api/v2"


@dataclass
class PokeAPI:
    cache: FileCache

    def _get(self, url: str, key: str) -> dict[str, Any]:
        cached = self.cache.get(key)
        if cached:
            return cached
        r = requests.get(url, timeout=15)
        r.raise_for_status()
        data = r.json()
        self.cache.set(key, data)
        return data

    def pokemon(self, name: str) -> dict[str, Any]:
        name = name.lower().strip()
        return self._get(f"{BASE}/pokemon/{name}", f"pokemon_{name}")

    def type(self, t: str) -> dict[str, Any]:
        t = t.lower().strip()
        return self._get(f"{BASE}/type/{t}", f"type_{t}")
