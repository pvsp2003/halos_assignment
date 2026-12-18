"""Run every sample transcript in date order through the real model, auto-approving each day.

Usage:  python scripts/run_week.py [--out runs/<name>]
Writes  <out>/tickets.json (final state, all proposals and flags) and <out>/report.md.
Does not touch the app's own tickets file.
"""
from __future__ import annotations

import argparse
import sys
import time
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv  # noqa: E402

load_dotenv(ROOT / ".env")

from tracker import extractor, store, validate  # noqa: E402
from tracker.models import Standup, TrackerState  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    out = Path(args.out) if args.out else ROOT / "runs" / f"{extractor.model_name()}-{time.strftime('%Y%m%d-%H%M%S')}"
    out.mkdir(parents=True, exist_ok=True)

    state = TrackerState()
    lines = [f"# Week run: {extractor.provider()} / {extractor.model_name()}\n"]
    for f in sorted((ROOT / "data" / "transcripts").glob("*.txt")):
        day = date.fromisoformat(f.stem)
        transcript = f.read_text(encoding="utf-8")
        t0 = time.time()
        proposed = extractor.extract(state, transcript, day)
        reviewed = validate.review(proposed, state, transcript, day)
        state.standups[f.stem] = Standup(date=f.stem, transcript=transcript, changes=reviewed, model=extractor.model_name())
        applied = store.approve_standup(state, f.stem)
        lines.append(f"\n## {f.stem} ({day.strftime('%A')}) — {len(reviewed)} changes, {applied} applied, {time.time()-t0:.0f}s\n")
        for rc in reviewed:
            c = rc.change
            t = store.get_ticket(state, c.ticket_id) if c.ticket_id else None
            target = f"{c.ticket_id} {t.title if t else '(?)'}" if c.action != "create" else f"NEW “{c.title}”"
            extra = ", ".join(x for x in [
                f"owners={', '.join(c.assignees)}" if c.assignees else "", f"due={c.due_date}" if c.due_date else "",
                f"status={c.status}" if c.status else "",
            ] if x)
            lines.append(f"- **{c.action}** {target} {('(' + extra + ')') if extra else ''}")
            lines.append(f"  - why: {c.reasoning}")
            for q in c.evidence:
                lines.append(f"  - > {q}")
            for fl in rc.flags:
                lines.append(f"  - ⚠️ {fl}")
        print(f"{f.stem}: {len(reviewed)} changes, {applied} applied", flush=True)

    lines.append("\n## Final ticket list\n")
    lines.append("| ID | Title | Owner | Started | Due | Status |\n|---|---|---|---|---|---|")
    for t in state.tickets:
        lines.append(f"| {t.id} | {t.title} | {t.owners or '-'} | {t.started_on} | {t.due_date or '-'} | {t.status} |")
    store.save(state, out / "tickets.json")
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Report: {out / 'report.md'}")


if __name__ == "__main__":
    main()
