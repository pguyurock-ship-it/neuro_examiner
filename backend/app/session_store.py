import threading
import time

_sessions = {}          # { user_id: {"api_key": ..., "api_url": ..., "ts": ...} }
_lock = threading.Lock()
TTL_SECONDS = 7200      # 2 часа

def set_user_keys(user_id: int, api_key: str, api_url: str):
    with _lock:
        _sessions[user_id] = {
            "api_key": api_key,
            "api_url": api_url,
            "ts": time.time()
        }

def get_user_keys(user_id: int) -> dict | None:
    with _lock:
        data = _sessions.get(user_id)
        if not data:
            return None
        if time.time() - data["ts"] > TTL_SECONDS:
            del _sessions[user_id]
            return None
        return data

def clear_user_keys(user_id: int):
    with _lock:
        _sessions.pop(user_id, None)