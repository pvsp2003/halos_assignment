"""JSON-file persistence and applying approved changes to tickets."""
from __future__ import annotations

import os
from datetime import date
from pathlib import Path
from typing import Optional

from .models import EvidenceEntry, ProposedChange, Ticket, TrackerState

DEFAULT_PATH = Path(__file__).resolve().parent.parent / "data" / "runtime" / "tickets.json"


def data_path() -> Path:
    return Path(os.environ.get("TICKETS_FILE", DEFAULT_PATH))


def load(path: Optional[Path] = None) -> TrackerState:
    path = path or data_path()
    if not path.exists():
        return TrackerState()
    return TrackerState.model_validate_json(path.read_text(encoding="utf-8"))


def save(state: TrackerState, path: Optional[Path] = None) -> None:
    path = path or data_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(state.model_dump_json(indent=2), encoding="utf-8")
    tmp.replace(path)  # atomic on the same filesystem


def get_ticket(state: TrackerState, ticket_id: Optional[str]) -> Optional[Ticket]:
    return next((t for t in state.tickets if t.id == ticket_id), None)


def last_approved_date(state: TrackerState) -> Optional[str]:
    dates = [d for d, s in state.standups.items() if s.state == "approved"]
    return max(dates) if dates else None


# ---------------------------------------------------------------------------
# Applying changes
# ---------------------------------------------------------------------------
def apply_change(state: TrackerState, c: ProposedChange, standup_date: str) -> Optional[Ticket]:
    """Apply one approved change. Returns the ticket touched."""
    entry = EvidenceEntry(date=standup_date, action=c.action, quotes=c.evidence, note=c.reasoning)

    if c.action == "create":
        t = Ticket(
            id=f"T-{state.next_id:03d}",
            title=c.title or "(untitled)",
            description=c.description or "",
            status=c.status or "open",
            assignees=list(c.assignees),
            reviewers=list(c.reviewers),
            started_on=standup_date,
            due_date=c.due_date,
        )
        state.next_id += 1
        if t.status == "closed":
            t.closed_on = standup_date
        t.history.append(entry)
        state.tickets.append(t)
        _add_to_team(state, c.assignees + c.reviewers)
        return t

    t = get_ticket(state, c.ticket_id)
    if t is None:
        return None

    if c.title:
        t.title = c.title
    if c.description:
        t.description = c.description

    if c.action == "update":
        if c.status:
            t.status = c.status
        if c.due_date:
            t.due_date = c.due_date
        if c.reviewers:
            # Someone was asked to review it: the ticket now shows on their list too.
            t.reviewers = list(dict.fromkeys(t.reviewers + c.reviewers))
            _add_to_team(state, c.reviewers)
    elif c.action == "update_timeline":
        t.due_date = c.due_date
    elif c.action == "reassign":
        t.assignees = list(c.assignees)
        _add_to_team(state, c.assignees)
    elif c.action == "close":
        t.status = "closed"
        t.closed_on = standup_date
    elif c.action == "reopen":
        t.status = c.status if c.status and c.status != "closed" else "in_progress"
        t.closed_on = None
        # The old deadline belonged to the work that was finished; a reopened ticket
        # only has a due date if one was given today.
        t.due_date = c.due_date
        t.reviewers = []  # the old review was of the old fix
        if c.assignees:
            t.assignees = list(c.assignees)
            _add_to_team(state, c.assignees)

    t.history.append(entry)
    return t


def approve_standup(state: TrackerState, standup_date: str) -> int:
    """Apply every included change of a pending standup. Returns count applied."""
    s = state.standups[standup_date]
    if s.state == "approved":
        return 0
    applied = 0
    for rc in s.changes:
        if rc.include and apply_change(state, rc.change, standup_date):
            applied += 1
    s.state = "approved"
    return applied


def lead_edit(state: TrackerState, ticket_id: str, note: str = "", **fields) -> Ticket:
    """Admin edit by the lead. Records what changed in the ticket history."""
    t = get_ticket(state, ticket_id)
    if t is None:
        raise KeyError(ticket_id)
    diffs = []
    for k, v in fields.items():
        old = getattr(t, k)
        if old != v:
            setattr(t, k, v)
            diffs.append(f"{k}: {old!r} → {v!r}")
    if not diffs:
        return t
    if t.status == "closed" and not t.closed_on:
        t.closed_on = date.today().isoformat()
    if t.status != "closed":
        t.closed_on = None
    _add_to_team(state, t.assignees + t.reviewers)
    t.history.append(
        EvidenceEntry(
            date=date.today().isoformat(),
            action="lead_edit",
            note="; ".join(diffs) + (f" — {note}" if note else ""),
            source="lead",
        )
    )
    return t


def delete_ticket(state: TrackerState, ticket_id: str) -> None:
    state.tickets = [t for t in state.tickets if t.id != ticket_id]


def _add_to_team(state: TrackerState, names: list[str]) -> None:
    for name in names:
        if name and name not in state.team:
            state.team.append(name)
