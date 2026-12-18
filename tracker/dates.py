"""Deterministic resolution of spoken deadlines ("Monday", "tomorrow").

The model also returns a resolved date, but date arithmetic is where models
slip, so for the phrases we can parse reliably we compute it ourselves and
flag any disagreement.
"""
from __future__ import annotations

import re
from datetime import date, timedelta
from typing import Optional

WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]


def resolve(phrase: Optional[str], standup: date) -> Optional[date]:
    """Return the date a phrase refers to, or None if it isn't one we handle."""
    if not phrase:
        return None
    p = phrase.lower()
    if re.search(r"\btoday\b|\btonight\b|end of day|\beod\b", p):
        return standup
    if re.search(r"\btomorrow\b", p):
        return standup + timedelta(days=1)
    found = [d for d in WEEKDAYS if re.search(rf"\b{d}\b", p)]
    if len(found) == 1:
        target = WEEKDAYS.index(found[0])
        if "next week" in p:  # "Tuesday next week": that weekday in the following calendar week
            next_monday = standup + timedelta(days=7 - standup.weekday())
            return next_monday + timedelta(days=target)
        # Plain weekday: the next one after today ("Monday" said on a Monday = a week later).
        delta = (target - standup.weekday()) % 7 or 7
        return standup + timedelta(days=delta)
    return None
