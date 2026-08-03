from __future__ import annotations

import hashlib
import json
import threading
import time
from collections import OrderedDict
from dataclasses import dataclass
from typing import Any


CACHE_VERSION = "1.0.0"


@dataclass
class CacheItem:
    key: str
    value: dict[str, Any]
    created_at: float
    expires_at: float


class AICache:

    def __init__(
        self,
        ttl_seconds: int = 30,
        max_items: int = 5000,
    ):
        self.ttl_seconds = ttl_seconds
        self.max_items = max_items

        self._lock = threading.RLock()
        self._cache: OrderedDict[str, CacheItem] = OrderedDict()

        self.hits = 0
        self.misses = 0
        self.evictions = 0

    def _normalize(self, value):

        if isinstance(value, dict):
            return {
                k: self._normalize(v)
                for k, v in sorted(value.items())
            }

        if isinstance(value, list):
            return [
                self._normalize(v)
                for v in value
            ]

        return value

    def build_key(
        self,
        surebet: dict[str, Any],
    ) -> str:

        normalized = self._normalize(surebet)

        payload = json.dumps(
            normalized,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        )

        return hashlib.sha256(
            payload.encode("utf8")
        ).hexdigest()

    def get(
        self,
        key: str,
    ) -> dict[str, Any] | None:

        with self._lock:

            item = self._cache.get(key)

            if item is None:
                self.misses += 1
                return None

            if item.expires_at < time.time():

                self._cache.pop(key, None)

                self.misses += 1

                return None

            self._cache.move_to_end(key)

            self.hits += 1

            return item.value

    def put(
        self,
        key: str,
        value: dict[str, Any],
    ):

        with self._lock:

            now = time.time()

            item = CacheItem(
                key=key,
                value=value,
                created_at=now,
                expires_at=now + self.ttl_seconds,
            )

            self._cache[key] = item

            self._cache.move_to_end(key)

            while len(self._cache) > self.max_items:

                self._cache.popitem(last=False)

                self.evictions += 1

    def clear(self):

        with self._lock:

            self._cache.clear()

    def cleanup(self):

        with self._lock:

            now = time.time()

            remover = [
                k
                for k, v in self._cache.items()
                if v.expires_at < now
            ]

            for chave in remover:
                self._cache.pop(chave, None)

    def stats(self):

        with self._lock:

            total = self.hits + self.misses

            hit_rate = (
                self.hits / total * 100
                if total
                else 0
            )

            return {
                "version": CACHE_VERSION,
                "items": len(self._cache),
                "hits": self.hits,
                "misses": self.misses,
                "evictions": self.evictions,
                "hit_rate": round(hit_rate, 2),
                "ttl_seconds": self.ttl_seconds,
                "max_items": self.max_items,
            }


CACHE = AICache()