from fastapi import HTTPException, status


def too_many_attempts() -> HTTPException:
    return HTTPException(
        status.HTTP_429_TOO_MANY_REQUESTS, "Too many attempts, try again in 15 minutes"
    )
