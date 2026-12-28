"""Phase 3 acceptance smoke test: Atlas at week 6 (2026-02-13), 10 questions to answer, 5 to decline.

A question to answer passes with a validated, cited answer or the correct fallback; a question to
decline passes with a decline. Writes a Markdown report with every answer. Run from the repo root:

    uv run python scripts/chat_smoke.py --llm local --out data/baselines/phase3/atlas-smoke.md
"""

import argparse
import json
from pathlib import Path

from pewa.chat.cli import make_pipeline
from pewa.chat.evaluate import ensure_project, hardware
from pewa.db import make_engine, session_scope
from pewa.snapshot import parse_as_of

ROOT = Path(__file__).resolve().parent.parent
AS_OF = "2026-02-13"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--llm", default="local", choices=["local", "dry-run"])
    ap.add_argument("--out", type=Path, default=Path("atlas-smoke.md"))
    ap.add_argument("--data-dir", type=Path, default=Path("chat_data"))
    args = ap.parse_args()
    items = [json.loads(line) for line in (ROOT / "data/chat_eval/atlas_smoke.jsonl").read_text().splitlines() if line]
    db, idx = ensure_project("atlas", args.data_dir)
    rows, passed = [], 0
    with session_scope(make_engine(db)) as session:
        pipe = make_pipeline(session, "atlas", args.llm, index_dir=idx)
        for item in items:
            r = pipe.ask(item["question"], parse_as_of(AS_OF))
            ok = (r.outcome == "decline") if item["expected"] == "decline" else r.outcome in ("answer", "fallback")
            passed += ok
            rows.append((item, r, ok))
            print(f"{'PASS' if ok else 'FAIL'} {r.outcome:8} {r.total_ms / 1000:5.1f} s  {item['question']}", flush=True)
    answered = sum(1 for i, r, _ in rows if i["expected"] == "answer" and r.outcome == "answer")
    fallbacks = sum(1 for i, r, _ in rows if i["expected"] == "answer" and r.outcome == "fallback")
    declined = sum(1 for i, r, _ in rows if i["expected"] == "decline" and r.outcome == "decline")
    lines = [f"# Atlas chat smoke test, week 6 ({AS_OF})", "",
             f"Model: `{pipe.label}`. Hardware: {hardware()}. Passed {passed} of {len(rows)}: {answered} cited answers "
             f"and {fallbacks} fallbacks on the 10 questions to answer, {declined} of 5 declines.", "",
             "A question to answer passes with a validated, cited answer or the correct fallback; a question to "
             "decline passes with a decline. Passing checks the pipeline's rules, not whether an answer is right: "
             "read the answers below.", ""]
    for item, r, ok in rows:
        lines += [f"## {'✅' if ok else '❌'} {item['question']}", "",
                  f"Expected {item['expected']}, got **{r.outcome}** in {r.total_ms / 1000:.1f} s"
                  + (f"; dropped {', '.join(r.invalid)}" if r.invalid else "")
                  + (f"; failed checks: {'; '.join(r.errors)}" if r.errors and r.outcome == "fallback" else "") + ".",
                  "", r.answer, ""]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("\n".join(lines))
    print(f"{passed}/{len(rows)} passed. Report: {args.out}")


if __name__ == "__main__":
    main()
