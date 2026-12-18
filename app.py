"""Standup Action Tracker — Streamlit UI.

Run:  streamlit run app.py
"""
from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

load_dotenv(override=True)  # re-read on every rerun, so editing .env (e.g. GEMINI_MODEL) applies on refresh

from tracker import extractor, store, validate  # noqa: E402  (after load_dotenv)
from tracker.models import STATUSES, Standup  # noqa: E402

SAMPLES = Path(__file__).parent / "data" / "transcripts"
ACTION_ORDER = ["create", "update", "update_timeline", "reassign", "close", "reopen"]
ACTION_LABEL = {
    "create": "🆕 Create",
    "update": "✏️ Update",
    "update_timeline": "📅 Update timeline",
    "reassign": "👤 Reassign",
    "close": "✅ Close",
    "reopen": "♻️ Reopen",
}
UNASSIGNED = "— unassigned —"

st.set_page_config(page_title="Standup Action Tracker", page_icon="🗂️", layout="wide")
state = store.load()


def _d(s: str | None) -> date | None:
    return date.fromisoformat(s) if s else None


def _iso(d: date | None) -> str | None:
    return d.isoformat() if d else None


def _owner_options(*extra: list[str]) -> list[str]:
    names = list(state.team)
    for group in extra:
        for n in group:
            if n and n not in names:
                names.append(n)
    return names


def _status_after(c, t) -> str:
    """The status a ticket will have once this change is applied (mirrors store.apply_change)."""
    if c.action == "close":
        return "closed"
    if c.action == "reopen":
        return c.status if c.status and c.status != "closed" else "in_progress"
    if c.status:
        return c.status
    return t.status if t else "open"


def _owners_text(names: list[str]) -> str:
    return ", ".join(names) or "unassigned"


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("Settings")
    st.write(f"**Provider:** {extractor.provider()} · **Model:** `{extractor.model_name()}`")
    if extractor.credentials_present():
        st.success("API key loaded from environment")
    else:
        st.warning("No API key for this provider. Add it to `.env` (see `.env.example`).")
    st.caption(f"Tickets file: `{store.data_path()}`")
    st.write(f"**Team:** {', '.join(state.team)}")
    with st.expander("Reset all data"):
        st.caption("Deletes every ticket and standup in the tickets file.")
        sure = st.checkbox("I understand", key="reset_ok")
        if st.button("Reset", type="primary", disabled=not sure):
            had_data = store.data_path().exists()
            store.data_path().unlink(missing_ok=True)
            # Clear the page too (transcript, date, review widgets, this checkbox).
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.session_state.flash = (
                "All tickets and standups were deleted." if had_data else "There was no saved data to delete."
            )
            st.rerun()

tab_post, tab_tickets = st.tabs(["📝 Post standup", "🎫 Tickets"])

# ---------------------------------------------------------------------------
# Tab 1: post a transcript and review the proposed changes
# ---------------------------------------------------------------------------
with tab_post:
    if msg := st.session_state.pop("flash", None):
        st.success(msg)
    last = store.last_approved_date(state)
    if "next_date" in st.session_state:
        st.session_state.standup_date = st.session_state.pop("next_date")
        st.session_state.transcript = ""
        st.session_state.sample = ""
    if "standup_date" not in st.session_state:
        st.session_state.standup_date = _d(last) + timedelta(days=1) if last else date.today()

    c1, c2 = st.columns([1, 2])
    with c1:
        standup_day = st.date_input("Standup date", key="standup_date", format="YYYY-MM-DD")
        samples = sorted(p.stem for p in SAMPLES.glob("*.txt"))

        def _load_sample():
            name = st.session_state.sample
            if name:
                st.session_state.transcript = (SAMPLES / f"{name}.txt").read_text(encoding="utf-8")
                st.session_state.standup_date = date.fromisoformat(name)

        st.selectbox("Load a sample transcript", [""] + samples, key="sample", on_change=_load_sample)
        up = st.file_uploader("…or upload a .txt file", type=["txt"])
        if up is not None and st.session_state.get("_uploaded") != up.file_id:
            st.session_state.transcript = up.getvalue().decode("utf-8", errors="replace")
            st.session_state._uploaded = up.file_id
    with c2:
        transcript = st.text_area(
            "Transcript", key="transcript", height=260,
            placeholder="Arjun: Okay, let's go...\nPriya: ...",
        )

    day = standup_day.isoformat()
    existing = state.standups.get(day)
    other_pending = [d for d, s in state.standups.items() if s.state == "pending" and d != day]

    if existing and existing.state == "approved":
        st.info(f"The standup for {day} is already approved. Its changes are below.")
    if last and day < last and not existing:
        st.warning(f"{day} is before the last approved standup ({last}). Changes will apply on top of the current list.")
    if other_pending:
        st.warning(f"Standup(s) {', '.join(other_pending)} are still waiting for approval. Approve them first so this one builds on reviewed data.")

    can_extract = bool(transcript.strip()) and not (existing and existing.state == "approved")
    if st.button("Extract changes", type="primary", disabled=not can_extract):
        with st.spinner("Reading the transcript…"):
            try:
                proposed = extractor.extract(state, transcript, standup_day)
            except extractor.ExtractionError as e:
                st.error(str(e))
                st.stop()
        reviewed = validate.review(proposed, state, transcript, standup_day)
        state.standups[day] = Standup(
            date=day, transcript=transcript, changes=reviewed, model=extractor.model_name()
        )
        store.save(state)
        st.rerun()

    # ---- review --------------------------------------------------------------
    s = state.standups.get(day)
    if s:
        st.divider()
        pending = s.state == "pending"
        changes = sorted(enumerate(s.changes), key=lambda p: ACTION_ORDER.index(p[1].change.action))
        n_flag = sum(1 for _, rc in changes if rc.flags)
        st.subheader(f"Changes from {day} — {'waiting for review' if pending else 'approved'}")
        m = st.columns(5)
        m[0].metric("New", sum(rc.change.action == "create" for _, rc in changes))
        m[1].metric("Updated", sum(rc.change.action in ("update", "update_timeline", "reassign") for _, rc in changes))
        m[2].metric("Closed", sum(rc.change.action == "close" for _, rc in changes))
        m[3].metric("Reopened", sum(rc.change.action == "reopen" for _, rc in changes))
        m[4].metric("Need attention", n_flag)

        with st.expander("Transcript"):
            st.text(s.transcript)

        for i, rc in changes:
            c = rc.change
            t = store.get_ticket(state, c.ticket_id)
            k = f"{day}-{i}"
            with st.container(border=True):
                head = f"**{ACTION_LABEL[c.action]}** · "
                head += f"`{t.id}` {t.title}" if t else (c.title or "(untitled)") if c.action == "create" else f"unknown ticket {c.ticket_id}"
                st.markdown(head)

                # what changes, old → new
                if t and c.action != "create":
                    bits = []
                    if c.action in ("reassign", "reopen") and c.assignees and set(c.assignees) != set(t.assignees):
                        bits.append(f"owner: ~~{_owners_text(t.assignees)}~~ → **{_owners_text(c.assignees)}**")
                    if c.due_date and c.due_date != t.due_date:
                        bits.append(f"due: ~~{t.due_date or 'none'}~~ → **{c.due_date}**")
                    new_status = _status_after(c, t)
                    if new_status != t.status:
                        bits.append(f"status: ~~{t.status}~~ → **{new_status}**")
                    if c.action == "reopen" and t.due_date and not c.due_date:
                        bits.append(f"due: ~~{t.due_date}~~ → **none** (old deadline dropped)")
                    added = [n for n in c.reviewers if n not in t.reviewers]
                    if added:
                        bits.append(f"reviewer: **+ {', '.join(added)}**")
                    if bits:
                        st.markdown(" · ".join(bits))

                for f in rc.flags:
                    st.warning(f, icon="⚠️")

                if pending:
                    cols = st.columns([1, 3, 2, 2, 2, 2])
                    cols[0].checkbox("Keep", value=rc.include, key=f"inc-{k}")
                    if c.action == "create":
                        cols[1].text_input("Title", value=c.title or "", key=f"title-{k}")
                    else:
                        cols[1].text_input("Title", value=t.title if t else "", key=f"title-{k}", disabled=True)
                    owners_now = c.assignees if c.action in ("create", "reassign") else (
                        c.assignees or (t.assignees if t else []))
                    cols[2].multiselect(
                        "Owners", _owner_options(owners_now), default=owners_now, key=f"own-{k}",
                        disabled=c.action not in ("create", "reassign", "reopen"),
                    )
                    due_now = c.due_date if c.action == "reopen" else c.due_date or (t.due_date if t else None)
                    cols[3].date_input(
                        "Due", value=_d(due_now), key=f"due-{k}", format="YYYY-MM-DD",
                        disabled=c.action not in ("create", "update", "update_timeline", "reopen"),
                    )
                    status_now = _status_after(c, t)
                    cols[4].selectbox(
                        "Status", list(STATUSES), index=STATUSES.index(status_now),
                        key=f"st-{k}", disabled=c.action not in ("create", "update", "reopen"),
                    )
                    reviewers_now = list(dict.fromkeys((t.reviewers if t and c.action == "update" else []) + c.reviewers))
                    cols[5].multiselect(
                        "Reviewers", _owner_options(reviewers_now), default=reviewers_now, key=f"rev-{k}",
                        disabled=c.action not in ("create", "update"),
                    )
                else:
                    st.caption(
                        f"{'Applied' if rc.include else 'Removed by lead'} · owners: {_owners_text(c.assignees)} · "
                        f"reviewers: {', '.join(c.reviewers) or '-'} · "
                        f"due: {c.due_date or '-'} · status: {c.status or '-'}"
                    )

                if c.description and c.action == "create":
                    st.caption(c.description)
                st.text_area(
                    "Transcript evidence", value="\n".join(c.evidence) or "(none)",
                    key=f"ev-{k}", disabled=True, height=68 + 22 * max(0, len(c.evidence) - 1),
                )
                st.caption(f"Why: {c.reasoning}")

        if pending:
            b1, b2 = st.columns([1, 5])
            if b1.button("✅ Approve", type="primary"):
                ss = st.session_state
                for i, rc in enumerate(s.changes):
                    k, c = f"{day}-{i}", rc.change
                    rc.include = ss.get(f"inc-{k}", rc.include)
                    if c.action == "create":
                        c.title = ss.get(f"title-{k}", c.title) or c.title
                    if c.action in ("create", "reassign", "reopen"):
                        c.assignees = list(ss.get(f"own-{k}", c.assignees))
                    if c.action in ("create", "update", "update_timeline", "reopen"):
                        c.due_date = _iso(ss.get(f"due-{k}"))
                    if c.action in ("create", "update", "reopen"):
                        c.status = ss.get(f"st-{k}", c.status)
                    if c.action in ("create", "update"):
                        c.reviewers = list(ss.get(f"rev-{k}", c.reviewers))
                applied = store.approve_standup(state, day)
                store.save(state)
                ss.flash = f"Approved {applied} change(s) for {day}. The list now carries into the next standup."
                ss.next_date = standup_day + timedelta(days=1)  # applied before the date widget on rerun
                st.rerun()
            if b2.button("Discard and extract again"):
                del state.standups[day]
                store.save(state)
                st.rerun()

# ---------------------------------------------------------------------------
# Tab 2: all tickets, fully editable by the lead
# ---------------------------------------------------------------------------
with tab_tickets:
    if not state.tickets:
        st.info("No tickets yet. Post a standup and approve it.")
    else:
        f1, f2 = st.columns(2)
        show_status = f1.multiselect("Status", list(STATUSES), default=[x for x in STATUSES if x != "closed"])
        people = sorted({n for t in state.tickets for n in (t.people or {UNASSIGNED})})
        show_people = set(f2.multiselect(
            "Person (owner or reviewer)", people, default=people,
            help="A ticket shows for someone if they own it or were asked to review it.",
        ))
        shown = [
            t for t in state.tickets
            if t.status in show_status and show_people & (t.people or {UNASSIGNED})
        ]

        st.dataframe(
            [
                {
                    "Ticket": t.id, "Title": t.title, "Description": t.description,
                    "Started on": t.started_on, "Due": t.due_date or "", "Assigned to": t.owners,
                    "Reviewers": ", ".join(t.reviewers), "Status": t.status,
                }
                for t in shown
            ],
            hide_index=True, width="stretch",
        )

        for t in shown:
            rv = f" (review: {', '.join(t.reviewers)})" if t.reviewers else ""
            with st.expander(f"{t.id} · {t.title} — {_owners_text(t.assignees)}{rv} · {t.status}"):
                with st.form(f"edit-{t.id}"):
                    title = st.text_input("Title", t.title)
                    desc = st.text_area("Description", t.description, height=80)
                    a, b, c_, d = st.columns(4)
                    owners_sel = a.multiselect("Assigned to", _owner_options(t.assignees), default=t.assignees)
                    reviewers_sel = a.multiselect("Reviewers", _owner_options(t.reviewers), default=t.reviewers)
                    new_people = a.text_input("Add new owners (comma separated)", "")
                    status = b.selectbox("Status", list(STATUSES), index=STATUSES.index(t.status))
                    started = c_.date_input("Started on", _d(t.started_on), format="YYYY-MM-DD")
                    due = d.date_input("Due (clear for none)", _d(t.due_date), format="YYYY-MM-DD")
                    note = st.text_input("Note for the history (optional)", "")
                    if st.form_submit_button("Save changes", type="primary"):
                        store.lead_edit(
                            state, t.id, note=note,
                            title=title.strip() or t.title, description=desc.strip(),
                            assignees=list(dict.fromkeys(
                                owners_sel + [n.strip() for n in new_people.split(",") if n.strip()]
                            )),
                            reviewers=list(reviewers_sel),
                            status=status, started_on=_iso(started) or t.started_on, due_date=_iso(due),
                        )
                        store.save(state)
                        st.rerun()

                history = "\n".join(
                    f"[{h.date}] {h.action}{' (lead)' if h.source == 'lead' else ''}: "
                    + (" | ".join(h.quotes) if h.quotes else h.note)
                    for h in t.history
                )
                st.text_area("Transcript evidence for this ticket", history, key=f"hist-{t.id}", disabled=True, height=140)

                if st.checkbox("Delete this ticket", key=f"delchk-{t.id}"):
                    if st.button("Confirm delete", key=f"del-{t.id}", type="primary"):
                        store.delete_ticket(state, t.id)
                        store.save(state)
                        st.rerun()
