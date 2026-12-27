from dataclasses import dataclass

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


@dataclass
class Guesses:
    """Tries at a password or code, counted per visitor and for all visitors together.

    With only one counter per email, anyone could block the owner by guessing wrong.
    """

    name: str
    visitor: str | None
    limit_for_all: int

    @property
    def _own(self) -> str:
        return f"{self.name}:{self.visitor}" if self.visitor else self.name

    @property
    def _all(self) -> str:
        return f"{self.name}:all"

    def allow(self) -> bool:
        # A visitor who is already blocked must not use up the tries of everyone else.
        return allow_attempt(self._own) and allow_attempt(self._all, self.limit_for_all)

    def give_back(self) -> None:
        give_back_attempt(self._own)
        give_back_attempt(self._all)

    def clear(self) -> None:
        clear_attempts(self._own)
        clear_attempts(self._all)
