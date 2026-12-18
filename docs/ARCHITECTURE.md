# Standup Action Tracker — Architecture (draft for discussion)

## 0. Decisions so far

- **Python + Streamlit**: two tabs, *Post standup* (paste/upload a transcript with its date, review, approve) and *Tickets* (all tickets, everything editable by the lead).
- **Tickets are matched by what the work is (title, description, earlier quotes), not by spoken tracker numbers.** Our own IDs (T-001…) are internal; a spoken "PAY-231" is just context in the description.
- **Six actions only:** `create`, `update` (status/context), `update_timeline`, `close`, `reassign`, `reopen`. "Not needed any more" is a `close` whose reason says so. One statement that changes owner and date gives two changes.
- **Ticket fields:** ID, title, description, status, assigned to, started on, due, and a history of the transcript sentences behind every change.
- **Storage:** `data/runtime/tickets.json` (gitignored). The UI reads and writes only that file.
- **Model:** Claude Opus 5.5 (`claude-opus-5-5`) at medium effort, set through `CLAUDE_MODEL`.
- The lead is the admin. There is no login (the brief says none is needed), so whoever opens the app can edit everything.

The sections below are the original proposal. Where they mention ticket refs or `item_id`, read them with the decisions above in mind.

## 1. The core idea

**The model doesn't rewrite the list. It proposes a changeset against it.**

Each day the model gets: (a) the approved list from the day before, with stable item IDs, and (b) today's transcript and its date.
It returns a list of **operations**, and each one must quote its evidence word for word:

```
create   { title, owner?, due_phrase?, status, evidence }
update   { item_id, field changes..., evidence }       # status / owner / due / notes
close    { item_id, resolution, evidence }
reopen   { item_id, reason, evidence }
```

Deterministic code then **validates, grounds and resolves** the operations before the lead sees them.
This one choice handles most of the failure modes the brief lists:

| Model failure (from the brief)          | Structural defence                                                                                      |
|-----------------------------------------|---------------------------------------------------------------------------------------------------------|
| Makes things up                         | Every op needs an `evidence` quote, checked as an exact (whitespace-normalised) substring of the transcript. A quote that isn't found gets flagged, never auto-applied. |
| Treats Tuesday's mention as a new item  | Open items with IDs, ticket refs (PAY-231) and aliases go into the prompt. The model must choose `update` vs `create`. Code also checks each `create` for a near-duplicate of an open item (ticket ID / fuzzy title) and flags it. |
| Gives the item to the wrong person      | Owner must be a known roster member (or a name the transcript introduces, which gets flagged). The evidence quote must show who took it. |
| Skips things                            | Hard to defend against in code. Covered by a golden-set recall test and by the lead's review (the transcript is shown next to the changes). |
| Wrong dates                             | The model returns the **spoken phrase** ("Monday", "tomorrow", "rolls to Monday"). Code turns it into a date relative to the standup date. Phrases it can't resolve are flagged. |

## 2. Pipeline

```
 transcript + date
        │
        ▼
 ┌──────────────┐   prompt = roster + approved items (with IDs) + transcript
 │  Extractor   │── LLM call, structured output (tool/JSON schema) ──▶ raw ops
 └──────────────┘
        │
        ▼
 ┌──────────────┐   • evidence quote exists in transcript?
 │  Validator / │   • item_id exists & is in a valid state for the op?
 │  Grounder    │   • owner in roster? (else flag "new person")
 │              │   • resolve due_phrase → ISO date (deterministic)
 └──────────────┘   • dedupe check on creates
        │            → each op gets: ok | flagged(reason)
        ▼
 ┌──────────────┐
 │  Proposal    │   pending changeset for date D (stored, not applied)
 └──────────────┘
        │
        ▼
 ┌──────────────┐   lead edits owner/date, removes ops, approves
 │  Review UI   │
 └──────────────┘
        │ approve
        ▼
 ┌──────────────┐   apply ops → new snapshot of list; append to event log
 │  Store       │   this snapshot is the input for day D+1
 └──────────────┘
```

**Rule:** day D+1 can only be processed once day D is approved, so the list always builds on reviewed data.
(A lead edit is just one more op, with `source: "lead"`. When a later model op would undo a lead correction, it is flagged instead of applied silently.)

## 3. Data model

```python
Item:
  id: str                 # "AI-007", stable across days
  title: str
  owners: list[str]       # list: Falcon is Priya + Dev
  due: date | None
  due_confidence: "firm" | "soft" | None    # "today, maybe tomorrow" → soft
  status: open | in_progress | in_review | blocked | done | dropped
  refs: list[str]         # ["PAY-231"], ["APP-402"]
  aliases: list[str]      # "auth bug", "the auth one", "231"
  history: list[Event]    # every change with date, source(model|lead), evidence quote

Proposal (per standup date):
  date, transcript, ops: list[Op], state: pending | approved

Op:
  kind, item_id?, fields, evidence, flags: list[str], source: model|lead
```

Storage is JSON files: `data/runtime/state.json` (current approved list) and `data/runtime/days/2025-10-13.json` (transcript, proposal, what the lead changed).
No DB, per the brief.

## 4. Handling uncertainty: proposed rules

These come straight from the five transcripts. Each one is a product decision we can change.

| Situation | Example | Proposed handling |
|---|---|---|
| Offer then handoff | Mon: Priya offers auth, Dev takes it | Last explicit acceptance wins → **Dev**. Evidence = Dev's "I'll take it". |
| Hedged date | Mon: search "today, maybe tomorrow worst case" | Due = earlier date, `due_confidence: soft`. Soft dates show with a "~". |
| Weekday names | Mon: export "Monday"; Thu: "Say Wednesday?" | Next occurrence **after** the standup date: 20 Oct, 22 Oct. |
| Indirect date change | Fri: "Sana's out sick… anything of hers rolls to Monday" | One sentence, many items: the model emits an `update` for each open Sana item (APP-402 → 20 Oct). The ops share one evidence quote; the review UI groups them. |
| Unowned item | Mon: onboarding doc, "Someone should fix that" | Create with `owner: null`, flag `needs_owner`. |
| Deferred discussion | Mon: flaky CI, "Let's talk about it after" | Create as `open`, unowned, flag `parked`, so the lead decides whether it's real. **(Discuss: create or skip?)** |
| Already done when mentioned | Mon: CSV encoding reply "that's done" | Create + close right away, so the day's record is complete. **(Discuss: or skip?)** |
| External blocker | Mon: Hermes cert, with infra | Owner Sana (chasing), status `blocked`, note "waiting on infra". |
| Same thing, different name | "auth bug" / "PAY-231" / "231"; "export feature" / "Atlas export" | Matched via aliases + ticket refs in the prompt. When the model adds a ticket ref to an item, that's an update. |
| Reopened | Thu: "231 is back" | `reopen` on the existing item, not a new one. |
| New person | Thu: Rohan joins, takes the onboarding doc | Allowed as owner, flagged `new_person` the first time. Added to the roster once approved. |
| Speculative link | Tue: Atlas login "might be related to 231" | Separate item, owner Dev; the link goes in notes, not a merge. |
| Events vs action items | Wed: "Falcon kickoff is Thursday 2pm" | Not an action item. Arjun's "I'll send something tonight" **is** one (due 15 Oct). |
| Implied review tasks | Tue: "need Priya to glance at the PR"; Wed: Dev reviews search PR | Separate small review items with their own owner. Closed when the review is mentioned as done. |
| Vague future | Fri: "We should do a retro… next week" | Owner Arjun (proposer, lead), due = week of 20 Oct (soft). |

## 5. Review page (the lead's view)

A single page per standup date:

- **Header:** date, "Process transcript" (paste box or file upload), state badge (pending/approved).
- **Changes today**, grouped: **New · Updated · Closed/Reopened · Needs attention** (anything flagged).
  - Each row: title, owner, due, status. For updates, the old value is struck through next to the new one (`Monday 20 Oct → Wed 22 Oct`).
  - Evidence quote under each row. Clicking it highlights the line in the transcript panel.
  - Inline: owner dropdown (roster + free text), date picker, ✕ remove op.
- **Full list** (collapsed): the whole list after the changes are applied, so the lead can spot omissions.
- **Approve** button. Writes the snapshot and unlocks the next date.

Stack: server-rendered HTML + a little vanilla JS (or HTMX). No build step.

## 6. Tests: what we check and why

Two modes:
- **Replay (default, offline):** recorded model responses saved in `tests/fixtures/`. Deterministic, no key needed. Tests the pipeline and validators.
- **Live (`--live`, needs key):** runs the real model over all 5 days and scores the result against a hand-written golden list. Results go in the README.

Chosen checks (one per failure mode):

1. **No fabrication:** feed in an op with an invented quote → rejected or flagged. Live: every applied op's evidence is found in the transcript.
2. **Identity across days:** after Tuesday, the auth item has `refs: [PAY-231]` and there is **one** auth item. Thursday's "231 is back" reopens it. "Atlas export" updates the export item rather than creating a new one.
3. **Right owner:** auth → Dev (not Priya, who spoke first); onboarding doc → unowned Mon, Rohan Thu.
4. **Dates:** export: Fri→Mon 20 Oct (Mon) → Wed 22 Oct (Thu); APP-402 → 20 Oct after Friday's "rolls to Monday".
5. **Lead edits stick:** the lead changes an owner, and the next day's replayed model op doesn't silently revert it.
6. **Recall (live):** the golden-list items present at end of week, as a score, not pass/fail.

## 7. Proposed stack

- **Python 3.11, FastAPI, Pydantic, Jinja2**, plain JS. One `uvicorn` command to run.
- **LLM:** Anthropic Claude via the official SDK, using tool-use/JSON-schema output so ops are typed. Behind a `Extractor` interface so the replay fixture and the real model are interchangeable. Model set by env var. Key read from `.env` (gitignored, `.env.example` committed).
- **pytest** for tests; `scripts/run_week.py` CLI runs all five days end to end (auto-approve option).

```
halos-assignment/
  app/
    main.py            # FastAPI routes
    models.py          # Item, Op, Proposal (pydantic)
    extractor.py       # prompt + LLM call; ReplayExtractor for tests
    validate.py        # grounding, roster, dedupe, state checks
    dates.py           # phrase → date resolution
    store.py           # JSON persistence, apply ops, event log
    templates/review.html
  data/transcripts/    # the 5 sample standups (2025-10-13.txt …)
  tests/
    fixtures/          # recorded model outputs per day
    golden.yaml        # expected end-of-week list
    test_*.py
  scripts/run_week.py
  README.md
```

## 8. Deliberately out of scope

No auth, DB, deployment, Linear sync, multi-team support, speaker diarisation (transcripts are already labelled), or real-time audio.

## 9. Open questions to decide together

1. **Stack:** Python/FastAPI as proposed, or TypeScript (Next.js) if you're more comfortable there?
2. **Parked/done-on-arrival items** (flaky CI, CSV reply): create them (flagged/closed), or leave them out?
3. **Review tasks** ("Priya, glance at the PR"): separate items, or notes on the parent item?
4. **Approval gating:** must day D be approved before D+1 can be processed (proposed), or allow queueing?
5. **Status set:** is `in_review` and `blocked` worth having, or keep open/done/dropped only?
6. **Model:** Claude (proposed) or another provider you already have a key for?
