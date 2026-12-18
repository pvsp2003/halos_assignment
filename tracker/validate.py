"""Checks on model output before the lead sees it.

Nothing here rejects a change outright. Problems become flags that the review
page shows next to the change, and the lead decides.
"""
from __future__ import annotations

import re
from datetime import date
from typing import Optional

from . import dates
from .models import ProposedChange, ReviewedChange, TrackerState

NAME_ALIASES = {"devansh": "Dev"}

# Words that say what kind of work it is, not which work it is. Ignored when
# looking for duplicates, so "Investigate slow Atlas login" and
# "Investigate search latency" are not treated as the same ticket.
GENERIC_WORDS = {
    "a", "an", "the", "of", "in", "on", "for", "to", "and", "with", "from", "by", "at", "is",
    "fix", "fixing", "investigate", "investigation", "look", "into", "update", "updating", "review",
    "reviewing", "send", "write", "add", "develop", "build", "implement", "resolve", "finish",
    "bug", "issue", "problem", "ticket", "task", "feature", "work", "item", "pr", "doc", "docs",
}


def _norm(s: str) -> str:
    s = s.lower().replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    s = re.sub(r"[^\w\s']", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def _strip_speaker(quote: str) -> str:
    return re.sub(r"^\s*[A-Z][\w ]{0,20}:\s*", "", quote)


def quote_in_transcript(quote: str, transcript: str) -> bool:
    body = _norm(_strip_speaker(quote))
    return bool(body) and body in _norm(transcript)


def canonical_name(name: Optional[str], team: list[str]) -> Optional[str]:
    if not name:
        return None
    n = name.strip()
    if n.lower() in NAME_ALIASES:
        return NAME_ALIASES[n.lower()]
    for member in team:
        if member.lower() == n.lower():
            return member
    return n


def _key_words(title: str) -> set[str]:
    return {w for w in _norm(title).split() if w not in GENERIC_WORDS and len(w) > 1}


def _overlap(a: str, b: str) -> float:
    """Share of the shorter title's meaningful words that also appear in the other title."""
    wa, wb = _key_words(a), _key_words(b)
    if not wa or not wb:
        return 0.0
    return len(wa & wb) / min(len(wa), len(wb))


def review(changes: list[ProposedChange], state: TrackerState, transcript: str, standup: date) -> list[ReviewedChange]:
    out: list[ReviewedChange] = []
    for c in changes:
        flags: list[str] = []
        c.assignees = [n for n in (canonical_name(x, state.team) for x in c.assignees) if n]
        c.assignees = list(dict.fromkeys(c.assignees))  # drop repeats, keep order
        c.reviewers = list(dict.fromkeys(
            n for n in (canonical_name(x, state.team) for x in c.reviewers) if n
        ))

        # 1. Grounding: every quote must really be in the transcript.
        if not c.evidence:
            flags.append("No supporting quote given.")
        for q in c.evidence:
            if not quote_in_transcript(q, transcript):
                flags.append(f"Quote not found in transcript: “{q[:80]}”")

        # 2. The ticket must exist and be in a state where this action makes sense.
        t = next((x for x in state.tickets if x.id == c.ticket_id), None)
        if c.action == "create":
            if not c.title:
                flags.append("New ticket has no title.")
            for other in state.tickets:
                if _overlap(c.title or "", other.title) >= 0.6:
                    flags.append(f"Looks like existing {other.id} “{other.title}” ({other.status}). Duplicate?")
        else:
            if t is None:
                flags.append(f"Refers to unknown ticket {c.ticket_id!r}; it will be skipped.")
            elif c.action == "reopen" and t.status != "closed":
                flags.append(f"Reopen requested but {t.id} is not closed.")
            elif c.action == "close" and t.status == "closed":
                flags.append(f"{t.id} is already closed.")

        if c.action == "reassign":
            if not c.assignees:
                flags.append("Reassign without a new owner; the ticket will become unassigned.")
            elif t is not None and set(c.assignees) == set(t.assignees):
                flags.append("Reassign to the people who already own it.")

        # 3. Owner should be someone we know.
        for name in dict.fromkeys(c.assignees + c.reviewers):
            if name not in state.team:
                flags.append(f"“{name}” is not on the team list yet; approving adds them.")
        if c.action == "create" and not c.assignees and c.status != "closed":
            flags.append("No owner was named.")

        # 4. Dates: recompute what we can, keep the model's answer otherwise.
        resolved = dates.resolve(c.due_phrase, standup)
        if resolved is not None:
            if c.due_date and c.due_date != resolved.isoformat():
                flags.append(
                    f"Model said {c.due_date} for “{c.due_phrase}”; using {resolved.isoformat()}."
                )
            c.due_date = resolved.isoformat()
        elif c.due_phrase and c.due_date:
            flags.append(f"Date {c.due_date} for “{c.due_phrase}” is the model's guess; please check.")
        if c.action == "update_timeline" and not c.due_date:
            flags.append("Timeline change without a date.")

        out.append(ReviewedChange(change=c, flags=flags))
    return out
