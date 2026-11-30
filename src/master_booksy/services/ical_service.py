from datetime import date, datetime, time
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

from icalendar import Calendar

from master_booksy.domain.entities.time_off import TimeOff


def parse_ical(
    content: bytes,
    master_id: UUID,
    timezone: str,
) -> list[TimeOff]:
    """Parse ordinary iCalendar events into unavailable periods."""

    if not content:
        raise ValueError("The calendar file is empty.")

    try:
        calendar = Calendar.from_ical(content)
        tz = ZoneInfo(timezone)
    except Exception as exc:
        raise ValueError("Invalid iCalendar file.") from exc

    time_offs: list[TimeOff] = []

    for event in calendar.walk("VEVENT"):
        # Recurring events are not supported.
        if event.get("RRULE") is not None:
            continue

        start_property = event.get("DTSTART")
        end_property = event.get("DTEND")

        if start_property is None or end_property is None:
            raise ValueError("Every event must have DTSTART and DTEND.")

        start_value = start_property.dt
        end_value = end_property.dt

        def to_datetime(value: date | datetime) -> datetime:
            if isinstance(value, datetime):
                if value.tzinfo is None:
                    return value.replace(tzinfo=tz)
                return value.astimezone(tz)

            return datetime.combine(value, time.min, tzinfo=tz)

        starts_at = to_datetime(start_value)
        ends_at = to_datetime(end_value)

        if starts_at >= ends_at:
            raise ValueError("Event end must be later than its start.")

        summary = event.get("SUMMARY")

        time_offs.append(
            TimeOff(
                id=uuid4(),
                master_id=master_id,
                starts_at=starts_at,
                ends_at=ends_at,
                reason=str(summary) if summary else None,
            )
        )

    return time_offs
