import re

PRECISION_OF_WIKIDATA_CODE = {11: "day", 10: "month", 9: "year", 8: "decade", 7: "century", 6: "millennium"}
ISO_DATE = re.compile(r"^(-?\d+)-\d{2}-\d{2}$")


def date_from_iso(iso: str | None, wikidata_precision: int | None) -> dict | None:
    match = ISO_DATE.match(iso or "")
    if not match:
        return None
    return {"iso": iso, "year": int(match.group(1)), "precision": PRECISION_OF_WIKIDATA_CODE.get(wikidata_precision)}


def date_from_year(year: int | None, precision: str | None = "year") -> dict | None:
    return None if year is None else {"year": int(year), "precision": precision}
