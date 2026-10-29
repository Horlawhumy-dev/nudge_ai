"""The "Download my data" PDF: the same data as the JSON export, laid out to be read.

Pure: takes the dict from ``account_service.export_data`` and returns PDF bytes, so it is tested
without a database. Colours are the app's palette (``nudgeai_mobile/src/theme/palette.ts``).
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from io import BytesIO
from typing import Any
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import (
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

PURPLE = colors.HexColor("#C15EFF")
PURPLE_DEEP = colors.HexColor("#9B3FE0")
PURPLE_TINT = colors.HexColor("#EDD0FF")
PURPLE_SOFT = colors.HexColor("#F4E8FF")
INK = colors.HexColor("#101010")
GRAY = colors.HexColor("#555555")
MUTED = colors.HexColor("#7A7A7A")
LINE = colors.HexColor("#EBEBEB")

MARGIN = 18 * mm
WIDTH = A4[0] - 2 * MARGIN

_BASE = ParagraphStyle("base", fontName="Helvetica", fontSize=9.5, leading=13, textColor=INK)
H1 = ParagraphStyle("h1", parent=_BASE, fontName="Helvetica-Bold", fontSize=13, leading=17)
CELL = ParagraphStyle("cell", parent=_BASE, fontSize=8.5, leading=11)
HEAD = ParagraphStyle("head", parent=CELL, fontName="Helvetica-Bold", textColor=colors.white)
SMALL = ParagraphStyle("small", parent=CELL, textColor=MUTED)
BUBBLE_ME = ParagraphStyle("me", parent=CELL, alignment=TA_LEFT)


def clean(value: object) -> str:
    """Text safe for the built-in PDF fonts (which have no emoji) and for the paragraph markup."""
    text = "" if value is None else str(value)
    text = text.encode("cp1252", "ignore").decode("cp1252")
    return escape(text).replace("\n", "<br/>")


def day(value: object) -> str:
    """'2026-11-02T09:30:00+00:00' -> '2 Nov 2026'; anything unparsable is shown as it came."""
    if not value:
        return "-"
    try:
        d = datetime.fromisoformat(str(value))
    except ValueError:
        return clean(value)
    return f"{d.day} {d:%b %Y}"


def moment(value: object) -> str:
    if not value:
        return "-"
    try:
        d = datetime.fromisoformat(str(value))
    except ValueError:
        return clean(value)
    return f"{d.day} {d:%b %Y, %H:%M}"


def _p(text: object, style: ParagraphStyle = CELL) -> Paragraph:
    return Paragraph(clean(text), style)


def _section(title: str, count: int | None = None) -> list[Any]:
    label = title if count is None else f"{title}  ({count})"
    bar = Table([[Paragraph(clean(label), H1)]], colWidths=[WIDTH])
    bar.setStyle(
        TableStyle(
            [
                ("LINEBEFORE", (0, 0), (0, 0), 3, PURPLE),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 2),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
            ]
        )
    )
    gap = Spacer(1, 14)
    after = Spacer(1, 6)
    for part in (gap, bar, after):
        part.keepWithNext = True  # a title is never left alone at the bottom of a page
    return [gap, bar, after]


def _table(head: list[str] | None, rows: list[list[object]], widths: list[float]) -> Table:
    first = 1 if head else 0
    data: list[list[Any]] = [[_p(h, HEAD) for h in head]] if head else []
    data += [[c if isinstance(c, Paragraph) else _p(c) for c in row] for row in rows]
    table = Table(data, colWidths=[w * WIDTH for w in widths], repeatRows=first)
    style = [
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LINEBELOW", (0, first), (-1, -1), 0.4, LINE),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
    ]
    if head:
        style.append(("BACKGROUND", (0, 0), (-1, 0), PURPLE))
    for i in range(first + 1, len(data), 2):
        style.append(("BACKGROUND", (0, i), (-1, i), PURPLE_SOFT))
    table.setStyle(TableStyle(style))
    return table


def _stats(items: list[tuple[str, int]]) -> Table:
    cells = [
        [Paragraph(f'<font size="18" color="#9B3FE0"><b>{n}</b></font><br/>{clean(label)}', CELL)]
        for label, n in items
    ]
    table = Table([[c[0] for c in cells]], colWidths=[WIDTH / len(items)] * len(items))
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), PURPLE_SOFT),
                ("BOX", (0, 0), (-1, -1), 0.6, PURPLE_TINT),
                ("INNERGRID", (0, 0), (-1, -1), 0.6, colors.white),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
            ]
        )
    )
    return table


def _page(name: str) -> Callable[[Canvas, Any], None]:
    def draw(canvas: Canvas, doc: Any) -> None:
        canvas.saveState()
        w, h = A4
        if doc.page == 1:
            canvas.setFillColor(PURPLE)
            canvas.rect(0, h - 46 * mm, w, 46 * mm, stroke=0, fill=1)
            canvas.setFillColor(PURPLE_DEEP)
            canvas.rect(0, h - 46 * mm, w, 2 * mm, stroke=0, fill=1)
            canvas.setFillColor(colors.white)
            canvas.setFont("Helvetica-Bold", 26)
            canvas.drawString(MARGIN, h - 22 * mm, "Nudge")
            canvas.setFont("Helvetica", 13)
            canvas.drawString(MARGIN, h - 31 * mm, "Your data")
            canvas.setFont("Helvetica", 9)
            canvas.drawString(MARGIN, h - 38 * mm, clean(name) if name else "")
        canvas.setStrokeColor(LINE)
        canvas.line(MARGIN, 14 * mm, w - MARGIN, 14 * mm)
        canvas.setFillColor(MUTED)
        canvas.setFont("Helvetica", 8)
        canvas.drawString(
            MARGIN, 9 * mm, "Nudge  |  Private: this file contains your personal data"
        )
        canvas.drawRightString(w - MARGIN, 9 * mm, f"Page {doc.page}")
        canvas.restoreState()

    return draw


def render(data: dict[str, Any]) -> bytes:
    profile = data.get("profile") or {}
    habits = data.get("habits") or []
    tasks = data.get("tasks") or []
    convos = data.get("conversations") or []
    notes = data.get("notifications") or []
    onboarding = data.get("onboarding") or {}
    prefs = data.get("preferences") or {}
    check_ins = sum(len(h.get("check_ins") or []) for h in habits)
    messages = sum(len(c.get("messages") or []) for c in convos)

    story: list[Any] = [Spacer(1, 40 * mm)]
    story.append(
        Paragraph(
            f"Exported {moment(data.get('exported_at'))}. Everything Nudge holds about you is "
            "below; passwords and sign-in tokens are never included.",
            SMALL,
        )
    )
    story.append(Spacer(1, 10))
    story.append(
        _stats(
            [
                ("Habits", len(habits)),
                ("Check-ins", check_ins),
                ("Tasks", len(tasks)),
                ("Chat messages", messages),
            ]
        )
    )

    story += _section("Profile")
    rows: list[list[object]] = [
        ["Name", profile.get("name") or "-"],
        ["Email", profile.get("email") or "-"],
        ["Time zone", profile.get("timezone") or "-"],
        ["Plan", str(profile.get("plan") or "-").title()],
        ["Member since", day(profile.get("created_at"))],
    ]
    if onboarding:
        rows += [
            [
                "Wake / sleep",
                f"{onboarding.get('wake_time') or '-'} / {onboarding.get('sleep_time') or '-'}",
            ],
            ["Nudge style", onboarding.get("nudge_style") or "-"],
            ["Tone", onboarding.get("tone") or "-"],
            ["Goals", ", ".join(onboarding.get("goals") or []) or "-"],
        ]
    story.append(_table(None, rows, [0.28, 0.72]))

    if prefs:
        story += _section("Settings")
        shown = [[k.replace("_", " ").capitalize(), _setting(v)] for k, v in sorted(prefs.items())]
        story.append(_table(["Setting", "Value"], shown, [0.45, 0.55]))

    story += _section("Habits", len(habits))
    if habits:
        story.append(
            _table(
                ["Habit", "Category", "When", "How often", "Check-ins", "Last"],
                [
                    [
                        h.get("name") + (" (archived)" if h.get("archived") else ""),
                        h.get("category") or "-",
                        h.get("time_of_day") or "-",
                        h.get("frequency") or "-",
                        len(h.get("check_ins") or []),
                        day((h.get("check_ins") or [None])[-1]),
                    ]
                    for h in habits
                ],
                [0.28, 0.16, 0.13, 0.15, 0.13, 0.15],
            )
        )
    else:
        story.append(Paragraph("No habits.", SMALL))

    story += _section("Tasks", len(tasks))
    if tasks:
        story.append(
            _table(
                ["Task", "Date", "Time", "Priority", "Status"],
                [
                    [
                        _task_title(t),
                        day(t.get("date")),
                        _times(t),
                        str(t.get("priority") or "-").title(),
                        "Deleted"
                        if t.get("deleted")
                        else ("Done" if t.get("done_at") else "To do"),
                    ]
                    for t in tasks
                ],
                [0.38, 0.15, 0.17, 0.15, 0.15],
            )
        )
    else:
        story.append(Paragraph("No tasks.", SMALL))

    story += _section("Conversations with Nudge", len(convos))
    if not convos:
        story.append(Paragraph("No conversations.", SMALL))
    for convo in convos:
        head = Paragraph(
            f"<b>{clean(convo.get('title') or 'Conversation')}</b>"
            f'  <font color="#7A7A7A">{moment(convo.get("created_at"))}</font>',
            _BASE,
        )
        lines = convo.get("messages") or []
        rows = [
            [
                _p("You" if m.get("role") == "user" else "Nudge", SMALL),
                _p(m.get("content") or ""),
                _p(moment(m.get("at")), SMALL),
            ]
            for m in lines
        ]
        story.append(Spacer(1, 6))
        story.append(KeepTogether([head, Spacer(1, 3)]))
        if rows:
            chat = Table(rows, colWidths=[0.1 * WIDTH, 0.68 * WIDTH, 0.22 * WIDTH])
            chat.setStyle(
                TableStyle(
                    [
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("LINEBELOW", (0, 0), (-1, -1), 0.4, LINE),
                        ("TOPPADDING", (0, 0), (-1, -1), 3),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                    ]
                )
            )
            story.append(chat)

    story += _section("Notifications sent to you", len(notes))
    if notes:
        story.append(
            _table(
                ["When", "Type", "Message"],
                [
                    [
                        moment(n.get("sent_at")),
                        str(n.get("kind") or "").title(),
                        f"{n.get('title') or ''}. {n.get('body') or ''}".strip(". "),
                    ]
                    for n in notes
                ],
                [0.22, 0.12, 0.66],
            )
        )
    else:
        story.append(Paragraph("No notifications.", SMALL))

    out = BytesIO()
    doc = SimpleDocTemplate(
        out,
        pagesize=A4,
        leftMargin=MARGIN,
        rightMargin=MARGIN,
        topMargin=18 * mm,
        bottomMargin=20 * mm,
        title="Your Nudge data",
        author="Nudge",
    )
    draw = _page(str(profile.get("name") or profile.get("email") or ""))
    doc.build(story, onFirstPage=draw, onLaterPages=draw)
    return out.getvalue()


def _setting(value: object) -> str:
    if value is True:
        return "On"
    if value is False:
        return "Off"
    if value is None or value == "" or value == []:
        return "-"
    if isinstance(value, list):
        return ", ".join(str(v) for v in value)
    return str(value)


def _times(task: dict[str, Any]) -> str:
    start, end = task.get("start_time"), task.get("end_time")
    if not start:
        return "All day"
    return f"{start} - {end}" if end else str(start)


def _task_title(task: dict[str, Any]) -> Paragraph:
    note = task.get("notes")
    text = clean(task.get("title") or "")
    if note:
        text += f'<br/><font color="#7A7A7A">{clean(note)}</font>'
    return Paragraph(text, CELL)
