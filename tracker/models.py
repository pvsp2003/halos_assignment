"""Data shapes shared by the extractor, validator, store and UI."""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field, model_validator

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
    assignees: list[str] = Field(
        description="Everyone who owns the work (usually one person, sometimes several). For create, reassign, "
        "and reopen if the owner changed. Short names. Empty list if nobody owns it or the owner is unchanged."
    )
    reviewers: list[str] = Field(
        default_factory=list,
        description="People asked to review this work (a PR, a doc, a draft), for create or update. "
        "Short names. Empty list if nobody was asked to review it today.",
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
    assignees: list[str] = []
    reviewers: list[str] = []           # people asked to review it (PR, doc); cleared on reopen
    started_on: str                    # YYYY-MM-DD, date it was first raised
    due_date: Optional[str] = None      # YYYY-MM-DD
    closed_on: Optional[str] = None
    history: list[EvidenceEntry] = []

    @model_validator(mode="before")
    @classmethod
    def _upgrade_single_assignee(cls, data):
        # Files saved before multi-owner support have "assignee": "Dev".
        if isinstance(data, dict) and "assignee" in data and "assignees" not in data:
            data = dict(data)
            one = data.pop("assignee")
            data["assignees"] = [one] if one else []
        return data

    @property
    def owners(self) -> str:
        return ", ".join(self.assignees)

    @property
    def people(self) -> set[str]:
        """Everyone this ticket is on the list of: owners and reviewers."""
        return set(self.assignees) | set(self.reviewers)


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
