"""Data shapes shared by the extractor, validator, store and UI."""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field

Action = Literal["create", "update", "update_timeline", "close", "reassign", "reopen"]
Status = Literal["open", "in_progress", "in_review", "blocked", "closed"]
ACTIONS: tuple[str, ...] = ("create", "update", "update_timeline", "close", "reassign", "reopen")
STATUSES: tuple[str, ...] = ("open", "in_progress", "in_review", "blocked", "closed")


# ---------------------------------------------------------------------------
# What the LLM returns (structured output schema)
# ---------------------------------------------------------------------------
class ProposedChange(BaseModel):
    """One change the model proposes to the ticket list."""

    action: Action
    ticket_id: Optional[str] = Field(
        description="ID of the existing ticket this change applies to (e.g. 'T-003'). "
        "null only for action=create."
    )
    title: Optional[str] = Field(
        description="Short ticket title. Required for create; for other actions only if the title should change."
    )
    description: Optional[str] = Field(
        description="1-3 sentence description of the work and its context. For create, or when an update adds useful context."
    )
    assignee: Optional[str] = Field(
        description="Person who owns the work. For create/reassign. Use the team member's short name. null if nobody owns it."
    )
    status: Optional[Status] = Field(
        description="New status for create/update. Leave null for close/reopen (implied) or if unchanged."
    )
    due_phrase: Optional[str] = Field(
        description="The exact words that set the deadline, e.g. 'Monday', 'tomorrow', 'rolls to Monday'. null if none."
    )
    due_date: Optional[str] = Field(
        description="Deadline as YYYY-MM-DD, resolved relative to the standup date. null if no deadline was given."
    )
    evidence: list[str] = Field(
        description="Verbatim sentences copied from the transcript that justify this change, each prefixed "
        "with the speaker, e.g. 'Dev: Yeah, I had context. I'll take it.'"
    )
    reasoning: str = Field(description="One sentence: why this change, and any uncertainty.")


class Extraction(BaseModel):
    changes: list[ProposedChange]


# ---------------------------------------------------------------------------
# Stored shapes
# ---------------------------------------------------------------------------
class EvidenceEntry(BaseModel):
    date: str                  # standup date (or edit date for lead changes)
    action: str                # create / update / ... / lead_edit
    quotes: list[str] = []
    note: str = ""             # model reasoning or lead comment
    source: Literal["llm", "lead"] = "llm"


class Ticket(BaseModel):
    id: str
    title: str
    description: str = ""
    status: Status = "open"
    assignee: Optional[str] = None
    started_on: str                     # YYYY-MM-DD, date it was first raised
    due_date: Optional[str] = None      # YYYY-MM-DD
    closed_on: Optional[str] = None
    history: list[EvidenceEntry] = []


class ReviewedChange(BaseModel):
    """A proposed change after validation, as the lead sees and edits it."""

    change: ProposedChange
    flags: list[str] = []         # warnings for the lead
    include: bool = True          # lead can untick to remove it


class Standup(BaseModel):
    date: str
    transcript: str
    state: Literal["pending", "approved"] = "pending"
    changes: list[ReviewedChange] = []
    model: str = ""


class TrackerState(BaseModel):
    team: list[str] = ["Arjun", "Priya", "Dev", "Sana"]
    lead: str = "Arjun"
    next_id: int = 1
    tickets: list[Ticket] = []
    standups: dict[str, Standup] = {}
