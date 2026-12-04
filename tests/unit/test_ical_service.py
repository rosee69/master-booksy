from datetime import datetime
from uuid import uuid4

import pytest

from master_booksy.services.ical_service import parse_ical

MASTER_ID = uuid4()


def test_parse_ical_datetime_event() -> None:
    content = b"""BEGIN:VCALENDAR
VERSION:2.0
BEGIN:VEVENT
DTSTART:20261201T030000Z
DTEND:20261201T050000Z
SUMMARY:Personal appointment
END:VEVENT
END:VCALENDAR
"""

    result = parse_ical(
        content=content,
        master_id=MASTER_ID,
        timezone="Asia/Bangkok",
    )

    assert len(result) == 1
    assert result[0].master_id == MASTER_ID
    assert result[0].starts_at == datetime.fromisoformat("2026-12-01T10:00:00+07:00")
    assert result[0].ends_at == datetime.fromisoformat("2026-12-01T12:00:00+07:00")
    assert result[0].reason == "Personal appointment"


def test_parse_ical_all_day_event() -> None:
    content = b"""BEGIN:VCALENDAR
VERSION:2.0
BEGIN:VEVENT
DTSTART;VALUE=DATE:20261201
DTEND;VALUE=DATE:20261203
SUMMARY:Vacation
END:VEVENT
END:VCALENDAR
"""

    result = parse_ical(
        content=content,
        master_id=MASTER_ID,
        timezone="Asia/Bangkok",
    )

    assert len(result) == 1
    assert result[0].starts_at.isoformat() == "2026-12-01T00:00:00+07:00"
    assert result[0].ends_at.isoformat() == "2026-12-03T00:00:00+07:00"
    assert result[0].reason == "Vacation"


def test_parse_ical_skips_recurring_events() -> None:
    content = b"""BEGIN:VCALENDAR
VERSION:2.0
BEGIN:VEVENT
DTSTART:20261201T100000Z
DTEND:20261201T110000Z
RRULE:FREQ=WEEKLY
SUMMARY:Weekly event
END:VEVENT
END:VCALENDAR
"""

    result = parse_ical(
        content=content,
        master_id=MASTER_ID,
        timezone="Asia/Bangkok",
    )

    assert result == []


def test_parse_ical_empty_file() -> None:
    with pytest.raises(ValueError, match="empty"):
        parse_ical(
            content=b"",
            master_id=MASTER_ID,
            timezone="Asia/Bangkok",
        )
