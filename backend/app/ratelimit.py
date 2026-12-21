from app.redis_client import redis_client

MAX_ATTEMPTS = 5
WINDOW_SECONDS = 15 * 60


def allow_attempt(key: str, limit: int = MAX_ATTEMPTS, window: int = WINDOW_SECONDS) -> bool:
    # Counting before the check means parallel requests can't slip past the limit.
    with redis_client.pipeline() as pipe:
        pipe.set(key, 0, ex=window, nx=True)
        pipe.incr(key)
        attempts = int(pipe.execute()[1])
    if attempts == limit:
        # The block lasts the full window from the last allowed attempt, not from the first.
        redis_client.expire(key, window)
    return attempts <= limit


def give_back_attempt(key: str) -> None:
    redis_client.decr(key)


def clear_attempts(key: str) -> None:
    redis_client.delete(key)
