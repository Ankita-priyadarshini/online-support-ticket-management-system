from copy import deepcopy
from threading import RLock
from time import monotonic

from config import settings
from logging_config import logger


class TicketCache:

    def __init__(self, ttl_seconds: int):
        self.ttl_seconds = ttl_seconds
        self._cache = {}
        self._lock = RLock()

    def get(self, user_id: int):
        with self._lock:
            entry = self._cache.get(user_id)

            if entry is None:
                logger.info(
                    "CACHE MISS | user_id=%s", user_id
                )
                return None

            expires_at, data = entry

            if monotonic() >= expires_at:
                self._cache.pop(user_id, None)

                logger.info(
                    "CACHE EXPIRED | user_id=%s", user_id
                )

                return None

            logger.info(
                "CACHE HIT | user_id=%s", user_id
            )

            return deepcopy(data)

    def set(self, user_id: int, data: list):
        with self._lock:
            self._cache[user_id] = (
                monotonic() + self.ttl_seconds,
                deepcopy(data)
            )

    def invalidate(self, user_id: int):
        with self._lock:
            self._cache.pop(user_id, None)

            logger.info(
                "CACHE INVALIDATED | user_id=%s",
                user_id
            )

    def clear(self):
        with self._lock:
            self._cache.clear()


ticket_cache = TicketCache(
    settings.CACHE_TTL_SECONDS
)