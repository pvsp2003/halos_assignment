# Standup Action Tracker

Turns daily standup transcripts into a running list of action items (tickets). For each standup an
LLM proposes changes to the list: new tickets, updates, new due dates, closes, reassignments and
reopens. Each change quotes the transcript words behind it. Code checks the changes, the team lead
reviews and edits them, and only approved changes are saved. The approved list carries into the next
standup.

Design: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)

---

## 1. Setup

Needs **Python 3.10+** and **Git**.

```bash
git clone https://github.com/pvsp2003/halos_assignment.git
cd halos_assignment

python -m venv .venv
.venv\Scripts\activate            # Windows
# source .venv/bin/activate       # macOS / Linux

pip install -r requirements.txt
```

## 2. Get the `.env` file (API key)

The app needs an LLM API key in a file called **`.env`** in the project folder (next to `app.py`).
It is never committed. You can either decrypt the one we emailed you, or write your own.

### Option A: decrypt the emailed file (recommended)

You received two things separately:
- **`halos_env.gpg`**, the encrypted settings file (email attachment, AES-256);
- **the password**, sent through a different channel.

1. Save `halos_env.gpg` into the project folder (or anywhere, and give its path below).
2. From the project folder, run:

   ```bash
   python scripts/decrypt_env.py halos_env.gpg --key "<password>"
   ```

   This writes **`.env`** into the project folder, where the app looks for it.

- **Password not in your shell history:** leave out `--key` and you will be asked for it.
- **A `.env` already exists:** the script won't overwrite it unless you add `--force`.
- **GPG needed:** the script uses GPG. It comes with Git for Windows and the script finds it on its own.
  macOS: `brew install gnupg`. Linux: `sudo apt install gnupg`.
- **Without the script:** `gpg -d -o .env halos_env.gpg` does the same thing and asks for the password.

### Option B: use your own key

```bash
copy .env.example .env            # Windows
# cp .env.example .env            # macOS / Linux
```

Then fill in `.env`:

| Variable | Value |
|---|---|
| `LLM_PROVIDER` | `gemini` or `anthropic` |
| `GEMINI_API_KEY` | your Google AI Studio key (if `gemini`) |
| `ANTHROPIC_API_KEY` | your Anthropic key (if `anthropic`) |
| `GEMINI_MODEL` | optional, default `gemini-3.8-flash` |
| `CLAUDE_MODEL` | optional, default `claude-opus-5-5` |

`.env` is re-read every time the page loads, so after you change the model, refresh the browser.

## 3. Run the app

```bash
streamlit run app.py
```

Open http://localhost:8501. The sidebar shows the provider and model in use and whether a key was found.

**Try the sample week:**
1. **Post standup** tab: pick a sample in "Load a sample transcript". This fills in the text and the date.
2. Click **Extract changes**. One request goes to the model; this usually takes 20–90 seconds.
3. Review the proposed changes:
   - each card shows old → new values, the transcript quotes, the model's reason, and warnings (⚠️) to check;
   - untick a change to drop it, or edit its title, owners, reviewers, due date or status.
4. Click **Approve**. The date moves to the next day. Load the next sample and repeat.
5. **Tickets** tab: all tickets, with filters by status and by person (owner or reviewer). Open a ticket to
   edit any field, see every transcript quote behind it, or delete it.

To start again, use **Reset all data** in the sidebar.

Tickets are stored in `data/runtime/tickets.json` (gitignored). Set `TICKETS_FILE` in `.env` to use
another file.

## 4. Tests

```bash
python -m pytest -q
```

**No API key needed.** All 14 tests run offline, and **the model's responses in them are hand-written**,
standing in for real ones. They cover:
- **Dates:** weekday words resolved from the standup date ("Monday" said on a Monday = next Monday);
- **Quotes and corrections:** made-up quotes flagged; the model's wrong dates corrected and flagged;
- **People:** name aliases (Devansh → Dev) and new people flagged; shared ownership;
- **Ticket lifecycle:** one ticket across create → close → reopen; a reopen never stays closed and drops
  the old due date and reviewers;
- **Duplicates:** duplicate tickets flagged, without false alarms from generic words like "fix" or "investigate";
- **Reviewers:** reviewers added to the ticket being reviewed;
- **Lead edits:** recorded in the ticket history;
- **Old files:** files saved before multi-owner support still load;
- **API usage:** a rate-limit error (429) costs exactly one API request, checked against a local fake server.

## 5. Tested against a real model

`scripts/run_week.py` runs all five sample transcripts in order through the real model, auto-approving
each day, and writes a report:

```bash
python scripts/run_week.py --out runs/my-run
```

This makes **5 API requests**, one per day. Two runs with Gemini (`gemini-3.8-flash`) are saved in
[runs/](runs/):
- [runs/gemini-3.8-flash-1/report.md](runs/gemini-3.8-flash-1/report.md) is the first run.
- [runs/gemini-3.8-flash-2/report.md](runs/gemini-3.8-flash-2/report.md) is the run after fixing what the first one missed:
  - the Falcon migration owned by two people;
  - the retro;
  - a false duplicate warning;
  - a reopened ticket keeping its old deadline.

What the second run got right:
- **One ticket per piece of work:** the auth bug stayed one ticket through "the auth bug", "PAY-231" and
  "231 is back" (reopened, then closed again), and "Atlas export" updated the existing export ticket.
- **Due dates:**
  - export moved 20 Oct → 22 Oct;
  - "anything of hers rolls to Monday" moved Sana's ticket to 20 Oct;
  - vague dates ("next week", "for the next two weeks") were flagged for the lead to check.
- **No invented quotes.**

The Claude path (`LLM_PROVIDER=anthropic`) uses the same prompt and schema but was not run end to end;
only the API call was checked against the SDK.

## 6. Important choices

- **The model proposes changes; it never rewrites the list.** Changes are checked by code and approved by the lead.
- **Every change must quote the transcript word for word.** Code checks the quotes; missing ones are flagged.
- **Tickets are matched by what the work is, not by ticket numbers.** People rarely say numbers; "PAY-231" is
  kept as a note, not used as a key.
- **Code works out dates.** "Monday", "tomorrow", "Wednesday next week" are recomputed from the standup date;
  if the model disagrees, code wins and the change is flagged.
- **Nothing is dropped silently.** Problems become warnings on the review page and the lead decides.
- **Six actions:** create, update, update timeline, close, reassign, reopen.
- **Owners and reviewers are separate.** "I need Priya to glance at the PR" adds Priya as a reviewer, and the
  ticket shows in her list.
- **Streamlit and a JSON file:** the simplest UI and storage for one team and one lead. No login; the lead is the admin.
- **One extraction is one API request.** Quota errors are not retried.

## 7. Left out

Login and roles, a database, deployment, syncing with Jira/Linear, multiple teams, audio/speaker
detection (the transcripts are already labelled), and offline tests that replay recorded real-model
responses.

## 8. With one more day

- Save the real model responses from a live run and replay them in tests, scored against a hand-written
  expected ticket list for the week.
- Run the full week on Claude and compare it with Gemini.
- Show the quote highlighted inside the full transcript on the review page.
- Flag when a model change would undo something the lead edited by hand.

## 9. Time spent

About 4 hours.
