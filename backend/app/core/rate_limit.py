import threading
import time
from collections import defaultdict, deque

from fastapi import HTTPException


_requests: dict[str, deque[float]] = defaultdict(deque)
_lock = threading.Lock()


def check_rate_limit(key: str, limit: int, window_seconds: int) -> None:
    now = time.monotonic()
    cutoff = now - window_seconds

    with _lock:
        timestamps = _requests[key]
        while timestamps and timestamps[0] <= cutoff:
            timestamps.popleft()
        if len(timestamps) >= limit:
            raise HTTPException(
                status_code=429,
                detail="Too many requests. Please try again later.",
            )
        timestamps.append(now)
