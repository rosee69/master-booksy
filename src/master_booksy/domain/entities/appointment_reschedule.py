from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass(frozen=True, slots=True)
class AppointmentReschedule:
    """Represents a change in an appointment's start time."""

    id: UUID
    appointment_id: UUID
    old_starts_at: datetime
    new_starts_at: datetime
    rescheduled_at: datetime

    def __post_init__(self) -> None:
        timestamps = (
            self.old_starts_at,
            self.new_starts_at,
            self.rescheduled_at,
        )

        for timestamp in timestamps:
            if timestamp.tzinfo is None or timestamp.utcoffset() is None:
                raise ValueError("Reschedule datetimes must be timezone-aware.")

        if self.old_starts_at == self.new_starts_at:
            raise ValueError("New appointment time must differ from the old time.")
