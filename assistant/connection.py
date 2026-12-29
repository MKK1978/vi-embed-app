"""One sign-in to one Visual Investigator server. Kept in memory for the current chat only."""

from __future__ import annotations

from typing import Any
from urllib.parse import urlsplit

import httpx2
from sasvi import SVIClient
from sasvi.auth import UsernamePasswordTokenProvider
from sasvi.errors import NetworkError, SVIError, TLSError

ENTITIES = "/svi-datahub/admin/storedObjects/listAll"
HEADERS = {"SAS-Application-Name": "SAS Visual Investigator"}


class ConnectionProblem(RuntimeError):
    """The message is safe to show to the user."""


def clean_url(address: str) -> str:
    """Accepts a pasted page address and keeps only https://server[:port]."""
    address = address.strip()
    try:
        parts = urlsplit(address if "://" in address else f"https://{address}")
        port = f":{parts.port}" if parts.port else ""
    except ValueError:
        raise ConnectionProblem("That server address is not valid.") from None
    if parts.scheme != "https" or not parts.hostname:
        raise ConnectionProblem("The server address must look like https://your-viya-server")
    return f"https://{parts.hostname}{port}"


class VIConnection:
    def __init__(self, address: str, user: str, password: str, *, verify: bool = True,
                 transport: httpx2.BaseTransport | None = None) -> None:
        self.url, self.user = clean_url(address), user.strip()
        if not self.user or not password:
            raise ConnectionProblem("Enter your user ID and password.")
        extra = {"sync_httpx_args": {"transport": transport}} if transport else {}
        self._auth = UsernamePasswordTokenProvider(
            username=self.user, password=password, base_url=self.url, verify_ssl=verify, **extra
        )
        self.sdk = SVIClient(base_url=self.url, auth=self._auth, verify_ssl=verify, timeout=30.0,
                             max_retries=0, **extra)

    def __repr__(self) -> str:
        return f"VIConnection({self.url})"

    def get(self, path: str) -> Any:
        """Read from VI. Tools should use this or the sasvi client in self.sdk."""
        try:
            reply = self.sdk.custom.get(path, headers=HEADERS)
        except SVIError as error:
            raise ConnectionProblem(f"Could not reach Visual Investigator ({type(error).__name__}).") from error
        if reply.status_code == 401:
            raise ConnectionProblem("Visual Investigator did not accept the sign-in.")
        if reply.status_code == 403:
            raise ConnectionProblem("Your user is not allowed to do this in Visual Investigator.")
        if reply.status_code >= 400:
            raise ConnectionProblem(f"Visual Investigator answered with error {reply.status_code}.")
        try:
            return reply.json()
        except ValueError:
            raise ConnectionProblem("The server answered, but not as Visual Investigator would.") from None

    def check(self) -> None:
        """Signs in and calls VI. Returning without an error is what turns the light green."""
        try:
            self._auth.get_token()
        except TLSError as error:
            raise ConnectionProblem("The server's security certificate could not be trusted.") from error
        except NetworkError as error:
            raise ConnectionProblem(
                "Could not reach that server. Check the address, and whether it is behind a VPN or firewall."
            ) from error
        except SVIError as error:
            raise ConnectionProblem(
                "Sign-in failed. Check the user ID and password. If your site uses single "
                f"sign-on, password sign-in may be switched off. ({type(error).__name__})"
            ) from error
        self.get(ENTITIES)

    def close(self) -> None:
        self.sdk.close()
        self._auth.close()
