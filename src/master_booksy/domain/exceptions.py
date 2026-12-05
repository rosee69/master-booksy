class DomainError(Exception):
    """Base exception for business logic errors."""


class SlotUnavailableError(DomainError):
    """Raised when the requested time slot is unavailable."""


class AppointmentInPastError(DomainError):
    """Raised when an appointment is scheduled in the past."""


class OutsideWorkingHoursError(DomainError):
    """Raised when an appointment is outside the master's working hours."""


class ScheduleExceptionError(DomainError):
    """Raised when an appointment overlaps with a schedule exception."""


class MasterServiceMismatchError(DomainError):
    """Raised when a master does not provide the requested service."""


class InvalidAppointmentStateError(DomainError):
    """Raised when an appointment cannot transition to the requested state."""


class EmailAlreadyRegisteredError(DomainError):
    """Raised when an email address is already registered."""


class ServiceAlreadyExistsError(DomainError):
    """Raised when a service with the same name already exists."""


class ServiceNotFoundError(DomainError):
    """Raised when a service does not exist."""


class MasterNotFoundError(DomainError):
    """Raised when a master does not exist."""


class ScheduleAlreadyExistsError(DomainError):
    """Raised when an identical schedule already exists."""
