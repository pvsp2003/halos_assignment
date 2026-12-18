# Standup Action Tracker

Turns daily standup transcripts into a running list of tickets. The lead reviews each day's proposed changes before they are saved.

Work in progress. Design notes: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Run

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows  (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env          # then put your key in ANTHROPIC_API_KEY
streamlit run app.py
```

Instead of an API key you can sign in with `ant auth login`. The model defaults to `claude-opus-5-5`; set `CLAUDE_MODEL` in `.env` to change it.

Tickets are stored in `data/runtime/tickets.json` (gitignored). Set `TICKETS_FILE` to use a different file.

## Tests

```bash
pytest -q
```

These tests run offline with hand-written model responses. They cover date resolution, catching made-up quotes, duplicate flags, carrying tickets across days (close, then reopen), and lead edits.
