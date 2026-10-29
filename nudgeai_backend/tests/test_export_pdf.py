"""The "Download my data" PDF."""

from __future__ import annotations

from httpx import AsyncClient

from app.services import export_pdf

API = "/api/v1"
Headers = dict[str, str]

SAMPLE = {
    "exported_at": "2026-11-02T09:30:00+00:00",
    "profile": {
        "name": "Ada 🎉 Obi",
        "email": "ada@example.com",
        "timezone": "Africa/Lagos",
        "plan": "free",
        "created_at": "2026-10-01T10:00:00+00:00",
    },
    "onboarding": {
        "wake_time": "07:00",
        "sleep_time": "23:00",
        "goals": ["Fitness"],
        "nudge_style": "gentle",
        "tone": "mix",
    },
    "preferences": {"push_enabled": True, "quiet_start": "22:00", "quiet_days": []},
    "habits": [
        {
            "name": "Read <b>",
            "category": "Mind",
            "time_of_day": "morning",
            "frequency": "daily",
            "archived": False,
            "check_ins": ["2026-10-30", "2026-10-31"],
        }
    ],
    "tasks": [
        {
            "title": "Dentist",
            "notes": "bring card",
            "priority": "high",
            "date": "2026-11-02",
            "start_time": "15:00",
            "end_time": "16:00",
            "done_at": None,
            "deleted": False,
        }
    ],
    "conversations": [
        {
            "title": "Plan my day",
            "created_at": "2026-11-01T08:00:00+00:00",
            "messages": [
                {"role": "user", "content": "hi & hello", "at": "2026-11-01T08:00:00+00:00"},
                {
                    "role": "assistant",
                    "content": "Hey!\nHow can I help?",
                    "at": "2026-11-01T08:00:05+00:00",
                },
            ],
        }
    ],
    "notifications": [
        {
            "kind": "reminder",
            "title": "Dentist in 10 min",
            "body": "Hey Ada.",
            "sent_at": "2026-11-02T14:50:00+00:00",
        }
    ],
}


def test_the_pdf_renders_with_awkward_text_and_empty_data() -> None:
    pdf = export_pdf.render(SAMPLE)
    assert pdf.startswith(b"%PDF") and len(pdf) > 2000
    empty = export_pdf.render({"profile": {}, "exported_at": None})
    assert empty.startswith(b"%PDF")


def test_text_is_made_safe_for_the_fonts_and_markup() -> None:
    assert export_pdf.clean("Hi 🎉 <b>&") == "Hi  &lt;b&gt;&amp;"
    assert export_pdf.clean("a\nb") == "a<br/>b"
    assert export_pdf.day("2026-11-02T09:30:00+00:00") == "2 Nov 2026"
    assert export_pdf.day(None) == "-"


async def test_the_export_endpoint_can_return_a_pdf(
    client: AsyncClient, auth_headers: Headers
) -> None:
    await client.post(f"{API}/habits", json={"name": "Read"}, headers=auth_headers)
    r = await client.get(f"{API}/account/export", params={"format": "pdf"}, headers=auth_headers)
    assert r.status_code == 200 and r.headers["content-type"] == "application/pdf"
    assert r.content.startswith(b"%PDF") and "nudge-data.pdf" in r.headers["content-disposition"]
    j = await client.get(f"{API}/account/export", headers=auth_headers)
    assert j.headers["content-type"].startswith("application/json")
    assert (
        await client.get(f"{API}/account/export?format=docx", headers=auth_headers)
    ).status_code == 422
