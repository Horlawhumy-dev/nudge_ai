"""Firebase push: the transport, and delivery to a phone that registered a Firebase token."""

from __future__ import annotations

import json
from collections.abc import Iterator
from typing import Any

import httpx
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.models import Device
from app.infra import fcm

API = "/api/v1"
Headers = dict[str, str]
FCM_TOKEN = "dGVzdC1maXJlYmFzZS1yZWdpc3RyYXRpb24tdG9rZW46QVBBOTFiRQ"
EXPO_TOKEN = "ExponentPushToken[firebase-test-1234]"


def _key() -> str:
    pem = rsa.generate_private_key(public_exponent=65537, key_size=2048).private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    )
    return pem.decode()


class Sent(list[httpx.Request]):
    """The requests made to Google, plus how the fake FCM endpoint should answer."""

    status = 200
    body: dict[str, Any] = {"name": "projects/nudge-test/messages/1"}


@pytest.fixture
def firebase(monkeypatch: pytest.MonkeyPatch) -> Iterator[Sent]:
    """A configured Firebase project whose Google endpoints are faked; yields the sent requests."""
    creds = {
        "project_id": "nudge-test",
        "client_email": "svc@nudge-test.iam.gserviceaccount.com",
        "private_key": _key(),
        "token_uri": "https://oauth2.googleapis.com/token",
    }
    monkeypatch.setattr(get_settings(), "firebase_credentials_json", json.dumps(creds))
    seen = Sent()

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        if request.url.host == "oauth2.googleapis.com":
            return httpx.Response(200, json={"access_token": "tok", "expires_in": 3600})
        return httpx.Response(seen.status, json=seen.body)

    fcm.reset()
    monkeypatch.setattr(fcm, "_transport", httpx.MockTransport(handler))
    yield seen
    fcm.reset()


def _behave(seen: Sent, status: int, body: dict[str, Any]) -> None:
    seen.status, seen.body = status, body


async def test_a_message_is_sent_with_a_service_account_token(
    firebase: Sent,
) -> None:
    tickets = await fcm.send_fcm([{"token": FCM_TOKEN, "notification": {"title": "Hi"}}])
    assert tickets == [{"status": "ok", "id": "projects/nudge-test/messages/1"}]
    auth, send = firebase
    assert b"jwt-bearer" in auth.content
    assert send.url.path == "/v1/projects/nudge-test/messages:send"
    assert send.headers["authorization"] == "Bearer tok"
    assert json.loads(send.content)["message"]["token"] == FCM_TOKEN
    await fcm.send_fcm([{"token": FCM_TOKEN}])
    assert sum(r.url.host == "oauth2.googleapis.com" for r in firebase) == 1  # the token is reused


async def test_an_unregistered_token_is_reported_as_dead(firebase: Sent) -> None:
    _behave(
        firebase,
        404,
        {
            "error": {
                "status": "NOT_FOUND",
                "message": "Requested entity was not found.",
                "details": [{"errorCode": "UNREGISTERED"}],
            }
        },
    )
    (ticket,) = await fcm.send_fcm([{"token": FCM_TOKEN}])
    assert ticket["status"] == "error" and ticket["details"] == {"error": "DeviceNotRegistered"}


async def test_other_failures_do_not_kill_the_token(firebase: Sent) -> None:
    _behave(firebase, 503, {"error": {"status": "UNAVAILABLE", "message": "try later"}})
    (ticket,) = await fcm.send_fcm([{"token": FCM_TOKEN}])
    assert ticket["status"] == "error" and "details" not in ticket


async def test_without_credentials_nothing_is_sent(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(get_settings(), "firebase_credentials_json", "")
    monkeypatch.setattr(get_settings(), "firebase_credentials_file", "")
    assert not fcm.enabled()
    (ticket,) = await fcm.send_fcm([{"token": FCM_TOKEN}])
    assert ticket["status"] == "error"
    monkeypatch.setattr(get_settings(), "firebase_credentials_json", "{not json")
    assert not fcm.enabled()


async def test_a_firebase_token_registers_and_is_checked(
    client: AsyncClient, session: AsyncSession, auth_headers: Headers
) -> None:
    ok = await client.post(
        f"{API}/devices",
        json={"token": FCM_TOKEN, "platform": "android", "provider": "fcm"},
        headers=auth_headers,
    )
    assert ok.status_code == 201 and ok.json()["provider"] == "fcm"
    device = await session.scalar(select(Device))
    assert device is not None and device.provider == "fcm"
    for bad in (
        {"token": "has a space in it 1234", "platform": "ios", "provider": "fcm"},
        {"token": FCM_TOKEN, "platform": "ios"},  # an FCM token isn't an Expo token
        {"token": EXPO_TOKEN, "platform": "ios", "provider": "other"},
    ):
        r = await client.post(f"{API}/devices", json=bad, headers=auth_headers)
        assert r.status_code == 422, bad


async def test_each_phone_is_pushed_through_its_own_service(
    client: AsyncClient,
    auth_headers: Headers,
    firebase: Sent,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    expo: list[dict[str, Any]] = []

    async def fake_expo(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
        expo.extend(messages)
        return [{"status": "ok"} for _ in messages]

    monkeypatch.setattr("app.infra.push.send_expo", fake_expo)
    await client.post(
        f"{API}/devices",
        json={"token": FCM_TOKEN, "platform": "android", "provider": "fcm"},
        headers=auth_headers,
    )
    await client.post(
        f"{API}/devices", json={"token": EXPO_TOKEN, "platform": "ios"}, headers=auth_headers
    )

    r = await client.post(f"{API}/devices/test", headers=auth_headers)
    assert r.status_code == 200 and r.json() == {"devices": 2, "accepted": 2}
    assert [m["to"] for m in expo] == [EXPO_TOKEN]
    sent = [
        json.loads(q.content)["message"] for q in firebase if q.url.host != "oauth2.googleapis.com"
    ]
    (message,) = sent
    assert message["token"] == FCM_TOKEN
    assert message["notification"]["title"] == "Push is working"
    assert all(isinstance(v, str) for v in message["data"].values())  # FCM requires strings
    inbox = (await client.get(f"{API}/notifications", headers=auth_headers)).json()["items"]
    assert "Push is working" in [i["title"] for i in inbox]


async def test_a_dead_firebase_token_is_switched_off(
    client: AsyncClient,
    session: AsyncSession,
    auth_headers: Headers,
    firebase: Sent,
) -> None:
    _behave(
        firebase,
        404,
        {"error": {"status": "NOT_FOUND", "details": [{"errorCode": "UNREGISTERED"}]}},
    )
    await client.post(
        f"{API}/devices",
        json={"token": FCM_TOKEN, "platform": "android", "provider": "fcm"},
        headers=auth_headers,
    )
    r = await client.post(f"{API}/devices/test", headers=auth_headers)
    assert r.json() == {"devices": 1, "accepted": 0}
    session.expire_all()
    device = await session.scalar(select(Device))
    assert device is not None and device.disabled_at is not None
