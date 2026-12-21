import hashlib
import logging

import httpx2

logger = logging.getLogger(__name__)

RANGE_URL = "https://api.pwnedpasswords.com/range"
PREFIX_LENGTH = 5


class LeakedPasswordError(Exception):
    pass


def new_client() -> httpx2.Client:
    return httpx2.Client(timeout=3)


def refuse_leaked(password: str) -> None:
    # Only the first 5 characters of the hash are sent, which match hundreds of passwords.
    digest = hashlib.sha1(password.encode(), usedforsecurity=False).hexdigest().upper()
    prefix, rest = digest[:PREFIX_LENGTH], digest[PREFIX_LENGTH:]
    try:
        with new_client() as client:
            # Padding hides the real length of the answer from anyone watching the connection.
            response = client.get(f"{RANGE_URL}/{prefix}", headers={"Add-Padding": "true"})
            response.raise_for_status()
    except httpx2.HTTPError as error:
        # An outage there must not stop people from signing up.
        logger.warning("Leaked passwords were not checked: %s", type(error).__name__)
        return
    for line in response.text.splitlines():
        found, _, count = line.partition(":")
        if found == rest and count.strip() != "0":
            raise LeakedPasswordError
