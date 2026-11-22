from collections.abc import Iterable
from datetime import datetime, timedelta

from django.utils import timezone

from .models import OpeningHours

DAY_ABBR = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]


def _label(row: OpeningHours) -> str:
    if row.opens is None or row.closes is None:
        return "Ruhetag"
    return f"{row.opens:%H:%M} – {row.closes:%H:%M}"


def group_opening_hours(rows: Iterable[OpeningHours]) -> list[dict[str, str]]:
    """Fasst aufeinanderfolgende Wochentage mit gleichen Zeiten zusammen.

    Beispiel: Mo–Do 11:00–22:00, Fr–Sa 11:00–23:00, So 12:00–21:00.
    """
    ordered = sorted(rows, key=lambda r: r.weekday)
    groups: list[list[OpeningHours]] = []
    for row in ordered:
        last = groups[-1] if groups else None
        if last and last[-1].weekday == row.weekday - 1 and _label(last[-1]) == _label(row):
            last.append(row)
        else:
            groups.append([row])

    result = []
    for group in groups:
        first, last = DAY_ABBR[group[0].weekday], DAY_ABBR[group[-1].weekday]
        result.append({"days": first if len(group) == 1 else f"{first} – {last}", "time": _label(group[0])})
    return result


def current_time() -> datetime:
    """Aktuelle Ortszeit. Eigene Funktion, damit Tests die Uhr festlegen können."""
    return timezone.localtime()


def _by_weekday(restaurant) -> dict[int, OpeningHours]:
    # Nutzt den Prefetch, wenn vorhanden (kein zusätzlicher Query pro Restaurant).
    return {row.weekday: row for row in restaurant.opening_hours.all()}


def is_open_at(restaurant, at: datetime) -> bool | None:
    """True/False, ob das Restaurant zu `at` geöffnet ist; None, wenn keine Öffnungszeiten hinterlegt sind."""
    rows = _by_weekday(restaurant)
    if not rows:
        return None
    at = timezone.localtime(at)
    row = rows.get(at.weekday())
    if row is None or row.opens is None or row.closes is None:
        return False
    return row.opens <= at.time() < row.closes


def opening_status(restaurant, now: datetime | None = None) -> dict:
    """Öffnungsstatus für die Anzeige: is_open, open_until („22:00“) oder next_open („Heute ab 11:00“)."""
    now = timezone.localtime(now) if now else current_time()
    rows = _by_weekday(restaurant)
    if not rows:
        return {"is_open": None, "open_until": None, "next_open": None}
    if is_open_at(restaurant, now):
        return {"is_open": True, "open_until": f"{rows[now.weekday()].closes:%H:%M}", "next_open": None}

    for offset in range(8):
        day = (now.weekday() + offset) % 7
        row = rows.get(day)
        if row is None or row.opens is None:
            continue
        if offset == 0 and row.opens <= now.time():
            continue  # heute schon vorbei
        when = "Heute" if offset == 0 else "Morgen" if offset == 1 else DAY_ABBR[day]
        return {"is_open": False, "open_until": None, "next_open": f"{when} ab {row.opens:%H:%M}"}
    return {"is_open": False, "open_until": None, "next_open": None}


def validate_schedule(restaurant, when: datetime, now: datetime | None = None) -> str | None:
    """Prüft eine Wunschzeit. Gibt eine verständliche Fehlermeldung zurück oder None, wenn sie passt."""
    now = timezone.localtime(now) if now else current_time()
    earliest = now + timedelta(minutes=max(restaurant.eta_min, 20))
    if when < earliest:
        return f"Die Wunschzeit muss mindestens {max(restaurant.eta_min, 20)} Minuten in der Zukunft liegen."
    if when > now + timedelta(days=7):
        return "Wunschzeiten sind bis zu 7 Tage im Voraus möglich."
    if is_open_at(restaurant, when) is False:
        return "Zur gewählten Zeit hat das Restaurant geschlossen."
    return None
