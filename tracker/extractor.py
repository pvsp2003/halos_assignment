"""Turns a transcript + the current ticket list into proposed changes, using Claude."""
from __future__ import annotations

import os
from datetime import date

import anthropic

from .models import Extraction, ProposedChange, TrackerState

DEFAULT_MODEL = "claude-opus-5-5"

SYSTEM_PROMPT = """\
You maintain the action-item list for a small engineering team, based on their daily standup.
You receive the current ticket list and today's standup transcript. You return only the CHANGES
today's standup makes to the list. You never rewrite or repeat tickets that nothing said today touches.

Allowed actions:
- create: new work someone will do, or a problem someone raised that needs doing.
- update: progress or status change on an existing ticket (e.g. now in review, blocked, unblocked),
  or useful new context for its description.
- update_timeline: the deadline of an existing ticket changed or was set for the first time.
- close: the work is done, or the team decided it is not needed.
- reassign: a different person now owns an existing ticket, or an unowned ticket got an owner.
- reopen: a closed ticket came back (e.g. a fixed bug recurred).
If one statement changes several things (say, new owner and new date), emit one change per action.

Matching to existing tickets (most important):
- People rarely use ticket numbers and refer to the same work in different words
  ("the auth bug", "the auth one", "231", "export", "the Atlas export").
  Decide by what the work IS, using the title, description, owner and earlier quotes.
- Spoken tracker IDs like PAY-231 or APP-402 are just words; note them in the description,
  but never assume a number that is new to you means new work.
- Our own ticket IDs (T-001...) are internal. Use them in ticket_id when you refer to an existing ticket.
- If you are unsure whether something is new or an existing ticket, prefer updating the existing one
  and say so in reasoning.

What counts as an action item:
- Include: work someone committed to, bugs someone owns, problems raised that need an owner,
  blockers being chased, reviews someone was asked to do, follow-ups someone promised (e.g. "I'll send a doc").
- Include work the lead hands out, even when the people only answer "yeah"
  (e.g. "Priya and Dev are on it for the next two weeks" is a ticket owned by both).
  Projects and multi-week efforts count; a deadline like "for the next two weeks" is a due date.
- Include proposals for future work ("we should do a retro next week"). The owner is whoever
  will drive it: the person proposing it if they are the lead, otherwise nobody.
- Include things raised but parked ("let's talk about it after") as an open ticket with no owner,
  and say it was parked in reasoning.
- Include work reported as already finished when first mentioned only if it is a real task worth
  recording; create it with status closed.
- Exclude: greetings, introductions, meetings/events themselves (a kickoff time is not a task),
  general chatter.

Owners:
- The owner is whoever ends up accepting the work. When one person offers and another takes it,
  the person who takes it is the owner.
- A ticket can have several owners when the work is explicitly shared; list all of them.
- Use short names: Arjun, Priya, Dev (also called Devansh), Sana, or a new person if they take work.
- "Someone should" means no owner (empty list).

Reviews:
- When someone is asked to review work, or says they will review it ("I need Priya to glance at the PR",
  "I'll review Arjun's search PR"), put that person in reviewers on the ticket for the work being
  reviewed, usually with an update to status in_review. Do not create a separate ticket for the review,
  and do not change the owners: the author still owns the work.

Dates:
- The standup date is given. Copy the spoken words for a deadline into due_phrase, and resolve them
  to due_date (YYYY-MM-DD). A bare weekday means the next such day after the standup date.
- Hedged dates ("today, maybe tomorrow") take the earlier date; mention the hedge in reasoning.
- A statement that moves several people's or tickets' work (e.g. "anything of hers rolls to Monday")
  produces one update_timeline per affected open ticket.
- No date said means due_date null. Never invent one.
- When you reopen a ticket, its old deadline no longer applies: give a new due_date only if one was said.
- A relative period ("next week", "for the next two weeks") resolves to its last working day;
  put the words in due_phrase so the lead can check.

Evidence:
- For every change, copy the exact sentences from the transcript that justify it, prefixed with
  the speaker ("Dev: Yeah, I had context. I'll take it."). Copy them word for word; do not
  paraphrase or merge sentences from different speakers into one quote.

Status values: open, in_progress, in_review, blocked, closed.
"""


def _render_tickets(state: TrackerState) -> str:
    if not state.tickets:
        return "(no tickets yet)"
    lines = []
    for t in state.tickets:
        recent = [q for h in t.history[-3:] for q in h.quotes][-3:]
        lines.append(
            f"- {t.id} | {t.title} | status={t.status} | owners={t.owners or 'none'} "
            f"| reviewers={', '.join(t.reviewers) or 'none'} | due={t.due_date or 'none'} | started={t.started_on}\n"
            f"  description: {t.description or '-'}\n"
            + "".join(f"  said earlier: {q}\n" for q in recent)
        )
    return "\n".join(lines)


def build_user_message(state: TrackerState, transcript: str, standup: date) -> str:
    return (
        f"Team: {', '.join(state.team)} (lead: {state.lead})\n"
        f"Standup date: {standup.isoformat()} ({standup.strftime('%A')})\n\n"
        f"<current_tickets>\n{_render_tickets(state)}\n</current_tickets>\n\n"
        f"<transcript>\n{transcript.strip()}\n</transcript>\n\n"
        "Return the changes this standup makes to the ticket list."
    )


DEFAULT_GEMINI_MODEL = "gemini-3.8-flash"


def provider() -> str:
    return os.environ.get("LLM_PROVIDER", "anthropic").strip().lower()


def model_name() -> str:
    if provider() == "gemini":
        return os.environ.get("GEMINI_MODEL") or DEFAULT_GEMINI_MODEL
    return os.environ.get("CLAUDE_MODEL") or DEFAULT_MODEL


def credentials_present() -> bool:
    key = "GEMINI_API_KEY" if provider() == "gemini" else "ANTHROPIC_API_KEY"
    return bool(os.environ.get(key))


class ExtractionError(RuntimeError):
    pass


def extract(state: TrackerState, transcript: str, standup: date) -> list[ProposedChange]:
    if provider() == "gemini":
        return _extract_gemini(state, transcript, standup)
    return _extract_claude(state, transcript, standup)


def _extract_gemini(state: TrackerState, transcript: str, standup: date) -> list[ProposedChange]:
    from google import genai
    from google.genai import errors, types

    # Reads GEMINI_API_KEY. One extraction = one request. Server overload (5xx) is retried at most
    # twice more; 429 is NOT retried, because it usually means the daily quota is used up and every
    # retry would spend another request from it.
    client = genai.Client(
        http_options=types.HttpOptions(
            retry_options=types.HttpRetryOptions(
                attempts=3, initial_delay=5.0, max_delay=30.0, http_status_codes=[500, 503, 504]
            )
        )
    )
    try:
        response = client.models.generate_content(
            model=model_name(),
            contents=build_user_message(state, transcript, standup),
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                response_mime_type="application/json",
                response_schema=Extraction,
                temperature=0,
            ),
        )
    except errors.APIError as e:
        if e.code == 429:
            raise ExtractionError(
                "Gemini rate limit or daily quota reached (429). Wait for the quota to reset, "
                "or switch GEMINI_MODEL / LLM_PROVIDER in .env."
            ) from e
        raise ExtractionError(f"Gemini API error {e.code}: {e.message}") from e

    parsed = response.parsed
    if parsed is None:
        try:
            parsed = Extraction.model_validate_json(response.text or "")
        except ValueError as e:
            reason = response.candidates[0].finish_reason if response.candidates else "unknown"
            raise ExtractionError(f"Gemini did not return valid structured output (finish reason: {reason}).") from e
    return parsed.changes


def _extract_claude(state: TrackerState, transcript: str, standup: date) -> list[ProposedChange]:
    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY or an `ant auth login` profile
    try:
        response = client.beta.messages.parse(
            model=model_name(),
            max_tokens=16000,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": build_user_message(state, transcript, standup)}],
            output_format=Extraction,
            output_config={"effort": "medium"},
            # If the safety classifier declines, retry on a fallback model inside the same call.
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
        )
    except anthropic.AuthenticationError as e:
        raise ExtractionError("No valid Anthropic credentials. Set ANTHROPIC_API_KEY in .env.") from e
    except anthropic.RateLimitError as e:
        raise ExtractionError("Rate limited by the Anthropic API; try again shortly.") from e
    except anthropic.APIStatusError as e:
        raise ExtractionError(f"Anthropic API error {e.status_code}: {e.message}") from e
    except anthropic.APIConnectionError as e:
        raise ExtractionError("Could not reach the Anthropic API.") from e

    if response.stop_reason == "refusal":
        raise ExtractionError("The model declined to process this transcript.")
    if response.stop_reason == "max_tokens":
        raise ExtractionError("The model's answer was cut off (max_tokens).")
    if response.parsed_output is None:
        raise ExtractionError("The model did not return valid structured output.")
    return response.parsed_output.changes
