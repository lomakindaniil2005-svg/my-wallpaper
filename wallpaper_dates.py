"""Shared Moscow publication-date rules for the wallpaper pipeline."""
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

MOSCOW = ZoneInfo("Europe/Moscow")
PUBLICATION_CUTOFF = time(23, 10)


def target_date(now=None):
    """Return today's date before 23:10 Moscow, otherwise tomorrow's."""
    now = now or datetime.now(MOSCOW)
    if now.tzinfo is None:
        now = now.replace(tzinfo=MOSCOW)
    local = now.astimezone(MOSCOW)
    result = local.date()
    if local.time().replace(tzinfo=None) >= PUBLICATION_CUTOFF:
        result += timedelta(days=1)
    return result


def is_newer_date(candidate, target):
    """True only when candidate is a valid ISO date later than target."""
    return date.fromisoformat(candidate) > date.fromisoformat(target)
