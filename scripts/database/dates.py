def date_from_year(year: int | None, precision: str | None = "year") -> dict | None:
    return None if year is None else {"year": int(year), "precision": precision}
