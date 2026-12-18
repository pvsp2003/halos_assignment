# Standup Action Tracker — Architecture

This describes the system as built. Section 8 lists how it differs from the first proposal and why.

## 1. The core idea

**The model doesn't rewrite the list. It proposes changes to it, and a person approves them.**

For each standup the model gets the current approved ticket list (with our own IDs, T-001…) and the
day's transcript with its date. It returns a list of **changes**, and every change must quote the
transcript word for word. Code then checks those changes, the lead reviews and edits them, and only
approved changes reach the ticket list. That approved list is what the next standup builds on.

```
 transcript + date
        │
        ▼
 ┌──────────────┐  prompt = team + current tickets (owners, reviewers, due, last quotes) + transcript
 │  Extractor   │── one LLM call, structured JSON output ──▶ proposed changes
 └──────────────┘
        │
        ▼
 ┌──────────────┐  • every quote really in the transcript?
 │  Validator   │  • ticket exists, and the action makes sense for its state?
 │              │  • names: aliases (Devansh → Dev), new people flagged
 │              │  • dates recomputed from the spoken words where possible
 └──────────────┘  • possible duplicate of an existing ticket?
        │            → each change gets a list of flags (nothing is dropped silently)
        ▼
 ┌──────────────┐
 │ Pending      │  saved in the tickets file, not applied yet
 │ standup      │
 └──────────────┘
        │
        ▼
 ┌──────────────┐  lead unticks changes, edits title / owners / reviewers / due / status
 │ Review page  │
 └──────────────┘
        │ Approve
        ▼
 ┌──────────────┐  apply changes, record the quotes in each ticket's history
 │ Store (JSON) │  this list is the input for the next standup
 └──────────────┘
```

## 2. Actions

Six actions, no more:

| Action | Meaning |
|---|---|
| `create` | New work, or a problem raised that needs doing |
| `update` | Progress, a status change, new context, or a reviewer being asked |
| `update_timeline` | The due date changed or was set for the first time |
| `close` | Done, or the team decided it isn't needed |
| `reassign` | Different owner(s), or an unowned ticket got an owner |
| `reopen` | A closed ticket came back |

One statement that changes two things (say owner and date) produces two changes.

## 3. Matching tickets across days

People rarely say ticket numbers, so tickets are matched by **what the work is**, not by IDs.

- The prompt lists every ticket with its title, description, owners, reviewers, status, due date, and its
  last three supporting quotes. The model decides whether something new is said about existing work.
- Spoken tracker IDs ("PAY-231", "APP-402") are treated as words, kept in the description, and never taken
  as proof of new work.
- When unsure, the model is told to prefer updating an existing ticket and say so in its reasoning.
- Code backs this up. A `create` whose title shares most of its meaningful words with an existing ticket is
  flagged "Duplicate?". Generic words like "fix", "investigate", "bug" and "PR" are ignored, so two different
  investigations don't look alike.

## 4. Data model (`tracker/models.py`)

```python
Ticket:
  id               # "T-001", ours, stable
  title, description
  status           # open | in_progress | in_review | blocked | closed
  assignees        # list: owners (Falcon is Priya + Dev)
  reviewers        # list: people asked to review it (PR, doc); cleared on reopen
  started_on       # date it was first raised
  due_date, closed_on
  history          # every change: date, action, quotes, note, source (llm | lead)

ProposedChange (what the model returns):
  action, ticket_id, title, description, assignees, reviewers, status,
  due_phrase (the spoken words), due_date, evidence (verbatim quotes), reasoning

Standup:          date, transcript, state (pending | approved), changes, model
ReviewedChange:   change, flags, include (the lead can untick)
TrackerState:     team, lead, next_id, tickets, standups
```

A ticket "belongs to" everyone in `assignees` or `reviewers`. The Tickets tab filters by either.

**Storage:** a single JSON file, `data/runtime/tickets.json` (gitignored; override with `TICKETS_FILE`).
It holds the tickets and every standup with its transcript and proposed changes. It is written atomically
(temp file, then rename). No database, as the brief allows.

## 5. Validation rules (`tracker/validate.py`, `tracker/dates.py`)

Nothing is rejected automatically. Each problem becomes a flag shown on the change, and the lead decides.

| Check | Flag |
|---|---|
| No quote, or a quote not found in the transcript | "Quote not found in transcript" |
| Change refers to a ticket that doesn't exist | "Refers to unknown ticket; it will be skipped" |
| Reopen of a ticket that isn't closed / close of one already closed | flagged |
| Reassign with no owner, or to the same owners | flagged |
| Owner or reviewer not on the team | "not on the team list yet; approving adds them" |
| New ticket with no owner | "No owner was named" |
| Possible duplicate on create | "Looks like existing T-00x … Duplicate?" |
| Model's date disagrees with the resolved date | "Model said X for 'Monday'; using Y" |
| Date for a vague phrase ("next week", "two weeks") | "is the model's guess; please check" |

**Dates.** The model returns the spoken phrase and a date. Code recomputes what it can:
today/tonight/EOD = the standup date; tomorrow = +1; a weekday name = the next such day **after** the
standup (Monday said on a Monday = the following Monday); "Wednesday next week" = that day of next week.
Where code can resolve the phrase, its answer wins. Where it can't, the model's date is kept and flagged.

## 6. Handling the uncertain cases in the sample week

| Situation | Example | Handling |
|---|---|---|
| Offer then handoff | Mon: Priya asks about auth, Dev takes it | Whoever accepts owns it → Dev |
| Hedged date | "today, maybe tomorrow worst case" | Earlier date; the hedge goes in the reasoning |
| Weekday names | export "Monday" (Mon), "Say Wednesday?" (Thu) | 20 Oct, then 22 Oct |
| One sentence, many tickets | "anything of hers rolls to Monday" | One `update_timeline` per open ticket of hers |
| Unowned / parked | onboarding doc, "let's talk about it after" | Created with no owner, flagged |
| Done when first mentioned | CSV encoding reply | Created as closed, only if it's real work |
| External blocker | Hermes cert, with infra | Owner Sana, status `blocked` |
| Same work, other words | "auth bug" / "PAY-231" / "231"; "export" / "Atlas export" | One ticket each |
| Recurrence | Thu: "231 is back" | `reopen` the same ticket → `in_progress`; old deadline and reviewers dropped |
| New person | Rohan takes the onboarding doc | Allowed, flagged, added to the team on approval |
| Work handed out by the lead | "Priya and Dev are on it for the next two weeks" | One ticket, two owners, date flagged as a guess |
| Review requests | "need Priya to glance at the PR" | Priya added as **reviewer** on the ticket being reviewed, status `in_review`; no separate ticket |
| Proposal | "We should do a retro… next week" | Owner Arjun (the lead proposed it), date flagged as a guess |
| Events | "Falcon kickoff is Thursday 2pm" | Not a ticket. "I'll send something tonight" is one |

## 7. Components

```
halos-assignment/
  app.py                 # Streamlit UI: "Post standup" and "Tickets" tabs
  tracker/
    models.py            # Pydantic shapes (above); also the LLM output schema
    extractor.py         # system prompt, prompt building, Gemini and Claude calls
    validate.py          # grounding, names, duplicates, state checks, flags
    dates.py             # spoken phrase → date
    store.py             # load/save JSON, apply changes, approve, lead edits, delete
  scripts/run_week.py    # runs all five transcripts in order with auto-approve → report.md + tickets.json
  data/transcripts/      # the 5 sample standups (2025-10-13.txt … 2025-10-17.txt)
  runs/                  # saved reports from live model runs
  tests/test_core.py     # offline tests
  docs/ARCHITECTURE.md
```

### UI (`app.py`, Streamlit)

- **Post standup:** pick a date, paste/upload a transcript (or load a sample), "Extract changes".
  The review section shows counts (new / updated / closed / reopened / need attention) and one card per
  change: old → new values struck through, flags, the supporting quotes, and the model's reason. The
  lead can untick a change or edit its title, owners, reviewers, due date and status, then **Approve**.
  Warnings appear if the date is already approved, earlier than the last approved one, or if another
  standup is still pending.
- **Tickets:** a table (ticket, title, description, started on, due, assigned to, reviewers, status),
  filters by status and by person (owner or reviewer), and per ticket an edit form (the lead can change
  every field and add new people), the full transcript evidence history, and delete.
- **Sidebar:** provider and model in use, whether a key is loaded, the tickets file path, the team, and
  "Reset all data".
- The lead is the admin; there is no login (the brief says none is needed). Lead edits are recorded in
  the ticket history with `source: lead`.

### Model (`tracker/extractor.py`)

- Provider chosen by `LLM_PROVIDER` in `.env`: `gemini` (used for development) or `anthropic`.
  - Gemini: `google-genai`, JSON output against the `Extraction` schema, temperature 0. Model from
    `GEMINI_MODEL` (default `gemini-3.8-flash`).
  - Claude: `anthropic` SDK structured output (`messages.parse`), medium effort, server-side refusal
    fallback. Model from `CLAUDE_MODEL` (default `claude-opus-5-5`).
- **One extraction = one API request.** Server overload (500/503/504) is retried at most twice more with
  backoff. A 429 (rate limit / daily quota) is **not** retried, because each retry would use up more quota;
  the lead sees a clear message instead.
- `.env` is re-read on every page load, so switching `GEMINI_MODEL` takes effect on refresh.
- Keys live only in `.env` (gitignored). `.env.example` has empty placeholders.

## 8. Tests and verification

- **`tests/test_core.py` (offline, no key):** the model's output is hand-written in each test, standing in
  for a real response. Covered: weekday resolution, invented quotes flagged, wrong model date corrected,
  name alias and unknown person, create → close → reopen without duplicates, duplicate detection and
  generic-word false positives, lead edits recorded, reopen drops the stale due date and never stays
  closed, shared ownership, reviewers added and cleared on reopen, old single-owner files still load, and
  a 429 costing exactly one request (against a local fake server).
- **Live runs:** `scripts/run_week.py` runs the five sample days against the real model. Reports are kept in
  `runs/` (two Gemini runs; the second after fixing what the first one got wrong).
- **UI:** headless Streamlit `AppTest` checks with a fake extractor (extract, edit, approve, reset, reopen
  card, reviewer filter).

## 9. Changes from the first proposal

| Proposal | Built | Why |
|---|---|---|
| FastAPI + Jinja | Streamlit | Simpler UI for a take-home; two tabs were enough |
| Claude only | Gemini or Claude, chosen in `.env` | A Gemini key was available for testing |
| Items matched by stored ticket refs and aliases | Matched by what the work is; past quotes in the prompt | Teams don't say ticket numbers; quotes give the model the same context |
| `done` / `dropped` statuses | `closed` (the reason says why) | Fewer states; "not needed" is a close |
| `due_confidence` (firm/soft) | Hedge in the reasoning; vague dates flagged | Same information, less schema |
| Separate review items | `reviewers` on the ticket being reviewed | Keeps one ticket per piece of work; the reviewer still sees it in their list |
| State file + one file per day | One JSON file with tickets and standups | Simpler; still no database |
| Recorded fixtures + golden-list scoring | Hand-written responses in tests; live runs saved as reports | Time; see the README |

## 10. Out of scope

No login, database, deployment, tracker sync (Linear/Jira), multiple teams, speaker diarisation (the
transcripts are already labelled), or live audio.
