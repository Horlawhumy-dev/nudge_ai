"""Seed the demo shots for an existing, verified account, through the running API.

Creates a 10:00-11:00 "Deep work" task for today, turns on a quiet-hours window that
contains the current time, adds a habit due inside that window, and then asks the
engine (dry run) what it would do. The habit is suppressed by the quiet-hours rule,
and the printed rule log is the "why didn't it nudge me?" shot.

    python scripts/seed_demo.py you@example.com 'password'
    python scripts/seed_demo.py you@example.com 'password' --api http://192.168.1.5:8079/api/v1
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import httpx


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("email")
    ap.add_argument("password")
    ap.add_argument("--api", default="http://127.0.0.1:8079/api/v1")
    args = ap.parse_args()

    with httpx.Client(base_url=args.api, timeout=30) as http:
        login = http.post("/auth/login", json={"email": args.email, "password": args.password})
        if login.status_code != 200:
            print(f"login failed ({login.status_code}): {login.text}", file=sys.stderr)
            return 1
        http.headers["Authorization"] = f"Bearer {login.json()['access_token']}"

        me = http.get("/auth/me").json()
        tz = ZoneInfo(me.get("timezone") or "UTC")
        now = datetime.now(tz)
        # A window that started an hour ago and ends in two hours, so "now" is inside it.
        # (Crosses midnight when needed; the engine supports overnight windows.)
        q_start = (now - timedelta(hours=1)).strftime("%H:%M")
        q_end = (now + timedelta(hours=2)).strftime("%H:%M")
        due = (now + timedelta(minutes=5)).strftime("%H:%M")

        calls = [
            (
                "task",
                "POST",
                "/tasks",
                {
                    "title": "Deep work",
                    "notes": "Demo: the 10am block to push to 11.",
                    "priority": "high",
                    "date": now.strftime("%Y-%m-%d"),
                    "start_time": "10:00",
                    "end_time": "11:00",
                },
            ),
            (
                "quiet hours",
                "PATCH",
                "/preferences",
                {
                    "quiet_enabled": True,
                    "quiet_start": q_start,
                    "quiet_end": q_end,
                    "quiet_allow_priority": False,
                    "quiet_repeat_days": [0, 1, 2, 3, 4, 5, 6],
                },
            ),
            (
                "late habit",
                "POST",
                "/habits",
                {
                    "name": "Plan tomorrow",
                    "emoji": "📝",
                    "preferred_time": due,
                    "time_of_day": "evening",
                },
            ),
        ]
        for label, method, path, body in calls:
            r = http.request(method, path, json=body)
            if r.status_code >= 300:
                print(f"{label} failed ({r.status_code}): {r.text}", file=sys.stderr)
                return 1
            print(f"ok  {label}")

        print(f"\nQuiet hours {q_start}-{q_end} ({tz.key}); habit due {due}. Engine dry run:\n")
        report = http.post("/nudges/evaluate", params={"dry_run": "true"})
        print(json.dumps(report.json(), indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except httpx.ConnectError:
        print("Cannot reach the API. Start it with `make run`, or pass --api.", file=sys.stderr)
        raise SystemExit(1)
