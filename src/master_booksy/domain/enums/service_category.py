from enum import StrEnum


class ServiceCategory(StrEnum):
    """Categories of services offered by the salon."""

    NAIL_STUDIO = "nail_studio"
    HAIR_ATELIER = "hair_atelier"
    MAKEUP_STUDIO = "makeup_studio"
    SKIN_CARE_STUDIO = "skin_care_studio"
