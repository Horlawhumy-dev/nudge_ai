"""Firebase Cloud Messaging transport (HTTP v1).

Authenticates as a Firebase service account: a short RS256-signed JWT is exchanged at Google's
token endpoint for an OAuth access token (cached until shortly before it expires), and each
message is POSTed to ``projects/{id}/messages:send``. Like the Expo transport it is best effort:
:func:`send_fcm` never raises, and returns one ticket per message in the Expo ticket shape
(``{"status": "ok"}`` or ``{"status": "error", "details": {"error": "DeviceNotRegistered"}}``) so
the caller treats both services the same way.
"""

from __future__ import annotations

import asyncio
import json
import logging
import time
from pathlib import Path
from typing import Any

import httpx
import jwt

from app.core.config import get_settings

log = logging.getLogger(__name__)

SCOPE = "https://www.googleapis.com/auth/firebase.messaging"
SEND_URL = "https://fcm.googleapis.com/v1/projects/{project}/messages:send"
CONCURRENCY = 10

# Tests point this at an ``httpx.MockTransport``.
_transport: httpx.AsyncBaseTransport | None = None
_token: tuple[str, float] | None = None  # (access token, expires at)


def credentials() -> dict[str, Any] | None:
    """The service account key, or None when Firebase isn't configured (or the key is unusable)."""
    s = get_settings()
    try:
        raw = s.firebase_credentials_json or (
            Path(s.firebase_credentials_file).read_text() if s.firebase_credentials_file else ""
        )
        if not raw:
            return None
        data = json.loads(raw)
    except (OSError, ValueError) as exc:
        log.warning("firebase credentials unreadable: %s", type(exc).__name__)
        return None
    needed = ("project_id", "client_email", "private_key")
    return data if isinstance(data, dict) and all(data.get(k) for k in needed) else None


def enabled() -> bool:
    return credentials() is not None


def reset() -> None:
    """Forget the cached access token (tests, and after a rejected one)."""
    global _token
    _token = None


async def _access_token(http: httpx.AsyncClient, creds: dict[str, Any]) -> str:
    global _token
    if _token and _token[1] - 60 > time.time():
        return _token[0]
    now = int(time.time())
    uri = creds.get("token_uri") or "https://oauth2.googleapis.com/token"
    assertion = jwt.encode(
        {"iss": creds["client_email"], "scope": SCOPE, "aud": uri, "iat": now, "exp": now + 3600},
        creds["private_key"],
        algorithm="RS256",
    )
    resp = await http.post(
        uri,
        data={"grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer", "assertion": assertion},
    )
    resp.raise_for_status()
    body = resp.json()
    _token = (body["access_token"], time.time() + float(body.get("expires_in", 3600)))
    return _token[0]


def _ticket(resp: httpx.Response) -> dict[str, Any]:
    if resp.is_success:
        return {"status": "ok", "id": resp.json().get("name")}
    try:
        err = resp.json().get("error", {})
    except ValueError:
        err = {}
    codes = {d.get("errorCode") for d in err.get("details", []) if isinstance(d, dict)}
    message = str(err.get("message", resp.text[:200]))
    dead = (
        "UNREGISTERED" in codes
        or err.get("status") == "NOT_FOUND"
        or (err.get("status") == "INVALID_ARGUMENT" and "token" in message.lower())
    )
    ticket: dict[str, Any] = {"status": "error", "message": message}
    if dead:
        ticket["details"] = {"error": "DeviceNotRegistered"}
    return ticket


async def send_fcm(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Send FCM message bodies (each with its own token); one ticket per message, in order."""
    if not messages:
        return []
    creds = credentials()
    if creds is None:
        return [{"status": "error", "message": "firebase is not configured"} for _ in messages]
    url = SEND_URL.format(project=creds["project_id"])
    timeout = get_settings().push_timeout_seconds
    gate = asyncio.Semaphore(CONCURRENCY)

    async with httpx.AsyncClient(timeout=timeout, transport=_transport) as http:

        async def one(message: dict[str, Any]) -> dict[str, Any]:
            async with gate:
                try:
                    for attempt in (1, 2):
                        token = await _access_token(http, creds)
                        resp = await http.post(
                            url,
                            json={"message": message},
                            headers={"Authorization": f"Bearer {token}"},
                        )
                        if resp.status_code == 401 and attempt == 1:
                            reset()  # the cached access token was rejected; fetch a fresh one
                            continue
                        return _ticket(resp)
                except Exception as exc:  # noqa: BLE001 - best-effort delivery
                    log.warning("fcm send failed: %s", type(exc).__name__)
                return {"status": "error", "message": "fcm request failed"}

        return list(await asyncio.gather(*(one(m) for m in messages)))
