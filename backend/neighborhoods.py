"""Lagjet e detajuara — vetëm për Prishtinë."""

PRISHTINA_CITY = "Prishtinë"

CITIES = [
    "Prishtinë",
    "Prizren",
    "Pejë",
    "Ferizaj",
    "Gjakovë",
    "Gjilan",
]

PRISHTINA_NEIGHBORHOODS = [
    "Rruga A",
    "Rruga B",
    "Rruga C",
    "Muharrem Fejza",
    "Bregu i Diellit",
    "Dardani",
    "Emshir",
    "Dragodan",
    "Pejton",
    "Lakrishtë",
    "Qendra",
    "Dardania",
    "Sofali",
    "Ulpiana",
]


def is_prishtina(city: str) -> bool:
    normalized = city.strip().casefold().replace("ë", "e")
    return normalized == "prishtine"


def list_cities() -> list[str]:
    return sorted(CITIES)


def list_neighborhoods(city: str) -> list[str]:
    if is_prishtina(city):
        return PRISHTINA_NEIGHBORHOODS.copy()
    return []
