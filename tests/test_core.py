"""Offline tests for the deterministic parts (no model call).

The model's output here is hand-written, standing in for what Claude returns.
"""
from datetime import date

from tracker import dates, store, validate
from tracker.models import ProposedChange, Standup, TrackerState

MON = date(2025, 10, 13)
THU = date(2025, 10, 16)
FRI = date(2025, 10, 17)

MONDAY = (
    "Dev: Yeah, I had context. I'll take it. Pretty sure it's the token refresh, same area.\n"
    "Priya: Yeah, so I'm free now. I'll start on the export feature. We said Friday for that, "
    "but honestly with the auth thing moving around and me losing this morning to it, Monday is more realistic.\n"
)


def change(**kw):
    base = dict(ticket_id=None, title=None, description=None, assignees=[], status=None,
                due_phrase=None, due_date=None, evidence=[], reasoning="test")
    base.update(kw)
    return ProposedChange(**base)


# --- dates: weekday words resolve relative to the standup date ---------------
def test_weekday_resolution():
    assert dates.resolve("Monday is more realistic", MON) == date(2025, 10, 20)  # same weekday -> next week
    assert dates.resolve("Say Wednesday?", THU) == date(2025, 10, 22)
    assert dates.resolve("rolls to Monday", FRI) == date(2025, 10, 20)
    assert dates.resolve("tomorrow", THU) == date(2025, 10, 17)
    assert dates.resolve("next week", FRI) is None  # too vague: left to the lead


# --- grounding: made-up quotes are flagged ------------------------------------
def test_invented_quote_is_flagged():
    real = change(action="create", title="Export feature", assignees=["Priya"],
                  evidence=["Priya: I'll start on the export feature."])
    fake = change(action="create", title="Write the release notes", assignees=["Sana"],
                  evidence=["Sana: I'll write the release notes today."])
    out = validate.review([real, fake], TrackerState(), MONDAY, MON)
    assert not any("not found" in f for f in out[0].flags)
    assert any("not found" in f for f in out[1].flags)


def test_model_date_is_corrected_and_flagged():
    c = change(action="create", title="Export feature", assignees=["Priya"],
               due_phrase="Monday", due_date="2025-10-13",  # model picked "today"
               evidence=["Priya: Monday is more realistic."])
    out = validate.review([c], TrackerState(), MONDAY, MON)
    assert out[0].change.due_date == "2025-10-20"
    assert any("using 2025-10-20" in f for f in out[0].flags)


def test_alias_and_unknown_person():
    c1 = change(action="create", title="Auth bug", assignees=["Devansh"], evidence=["Dev: I'll take it."])
    c2 = change(action="create", title="Onboarding doc", assignees=["Rohan"], evidence=["Dev: I'll take it."])
    out = validate.review([c1, c2], TrackerState(), MONDAY, MON)
    assert out[0].change.assignees == ["Dev"]
    assert any("not on the team" in f for f in out[1].flags)


# --- carry-over: approve, then close and reopen the same ticket ---------------
def test_lifecycle_across_days():
    s = TrackerState()
    s.standups["2025-10-13"] = Standup(date="2025-10-13", transcript=MONDAY, changes=validate.review(
        [change(action="create", title="Fix auth bug (token refresh)", assignees=["Dev"], status="in_progress",
                evidence=["Dev: I'll take it."])], s, MONDAY, MON))
    assert store.approve_standup(s, "2025-10-13") == 1
    t = s.tickets[0]
    assert t.id == "T-001" and t.started_on == "2025-10-13"

    store.apply_change(s, change(action="close", ticket_id="T-001", evidence=["Dev: Auth is done"]), "2025-10-15")
    assert t.status == "closed" and t.closed_on == "2025-10-15"

    store.apply_change(s, change(action="reopen", ticket_id="T-001", evidence=["Dev: 231 is back."]), "2025-10-16")
    assert t.status == "in_progress" and t.closed_on is None
    assert len(s.tickets) == 1  # reopened, not duplicated
    assert [h.action for h in t.history] == ["create", "close", "reopen"]


def test_duplicate_create_is_flagged():
    s = TrackerState()
    store.apply_change(s, change(action="create", title="Export feature", assignees=["Priya"]), "2025-10-13")
    out = validate.review([change(action="create", title="Atlas export feature", assignees=["Priya"],
                                  evidence=["Priya: I'll start on the export feature."])], s, MONDAY, MON)
    assert any("Duplicate?" in f for f in out[0].flags)


def test_lead_edit_is_recorded():
    s = TrackerState()
    store.apply_change(s, change(action="create", title="Onboarding doc"), "2025-10-13")
    store.lead_edit(s, "T-001", assignees=["Rohan"], due_date="2025-10-24")
    t = s.tickets[0]
    assert t.assignees == ["Rohan"] and "Rohan" in s.team
    assert t.history[-1].source == "lead"


# --- fixes after the first Gemini run -----------------------------------------
def test_generic_words_do_not_make_duplicates():
    s = TrackerState()
    store.apply_change(s, change(action="create", title="Investigate search latency", assignees=["Arjun"]), "2025-10-13")
    out = validate.review([change(action="create", title="Investigate slow Atlas login", assignees=["Dev"],
                                  evidence=["Dev: I'll take it."])], s, MONDAY, MON)
    assert not any("Duplicate?" in f for f in out[0].flags)


def test_reopen_drops_stale_due_date():
    s = TrackerState()
    store.apply_change(s, change(action="create", title="Auth bug", assignees=["Dev"], due_date="2025-10-14"), "2025-10-13")
    store.apply_change(s, change(action="close", ticket_id="T-001"), "2025-10-15")
    store.apply_change(s, change(action="reopen", ticket_id="T-001"), "2025-10-16")
    assert s.tickets[0].due_date is None


def test_shared_ownership():
    s = TrackerState()
    out = validate.review([change(action="create", title="Falcon payments DB migration",
                                  assignees=["Priya", "Devansh", "Dev"],
                                  evidence=["Dev: I'll take it."])], s, MONDAY, MON)
    assert out[0].change.assignees == ["Priya", "Dev"]  # alias resolved, repeat dropped
    store.apply_change(s, out[0].change, "2025-10-16")
    assert s.tickets[0].owners == "Priya, Dev"


def test_old_single_owner_file_still_loads():
    from tracker.models import Ticket
    t = Ticket.model_validate({"id": "T-001", "title": "x", "started_on": "2025-10-13", "assignee": "Dev"})
    assert t.assignees == ["Dev"]


# --- fixes after the lead tried the UI ------------------------------------------
def test_reviewer_is_added_and_reopen_clears_it():
    s = TrackerState()
    store.apply_change(s, change(action="create", title="Auth bug", assignees=["Dev"]), "2025-10-13")
    out = validate.review([change(action="update", ticket_id="T-001", status="in_review", reviewers=["priya"],
                                  evidence=["Dev: I'll take it."])], s, MONDAY, MON)
    assert out[0].change.reviewers == ["Priya"]  # name canonicalised
    store.apply_change(s, out[0].change, "2025-10-14")
    t = s.tickets[0]
    assert t.assignees == ["Dev"] and t.reviewers == ["Priya"]  # owner unchanged, Priya on it as reviewer
    assert "Priya" in t.people
    store.apply_change(s, change(action="close", ticket_id="T-001"), "2025-10-15")
    store.apply_change(s, change(action="reopen", ticket_id="T-001"), "2025-10-16")
    assert t.status == "in_progress" and t.reviewers == []


def test_reopen_never_stays_closed():
    s = TrackerState()
    store.apply_change(s, change(action="create", title="Auth bug", assignees=["Dev"]), "2025-10-13")
    store.apply_change(s, change(action="close", ticket_id="T-001"), "2025-10-15")
    # even if the model (or a stale form value) says "closed", a reopen makes it active again
    store.apply_change(s, change(action="reopen", ticket_id="T-001", status="closed"), "2025-10-16")
    assert s.tickets[0].status == "in_progress"


def test_gemini_does_not_retry_quota_errors():
    """A 429 must cost one request, not six: count requests against a fake local server."""
    import http.server, json, os, threading
    from google.genai import types
    from tracker import extractor

    hits = []

    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_POST(self):
            self.rfile.read(int(self.headers.get("Content-Length", 0)))
            hits.append(1)
            self.send_response(429)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"error": {"code": 429, "message": "quota", "status": "RESOURCE_EXHAUSTED"}}).encode())

    srv = http.server.HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    real = types.HttpOptions
    old_env = {k: os.environ.get(k) for k in ("LLM_PROVIDER", "GEMINI_API_KEY")}
    try:
        types.HttpOptions = lambda **kw: real(base_url=f"http://127.0.0.1:{srv.server_port}", **kw)
        os.environ.update(LLM_PROVIDER="gemini", GEMINI_API_KEY="not-a-real-key")
        try:
            extractor.extract(TrackerState(), "Dev: I'll take it.", MON)
            raised = None
        except extractor.ExtractionError as e:
            raised = str(e)
    finally:
        types.HttpOptions = real
        srv.shutdown()
        for k, v in old_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    assert len(hits) == 1
    assert raised and "429" in raised
