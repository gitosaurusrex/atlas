"""Synthetic scenario projects with ground truth, for fine-tuning and evaluation (Ask ATLAS §6).

- `builder.py`: calendar helpers and the event-writing primitives (tickets, PRs, Slack).
- `names.py`: invented people, companies, vendors and work domains.
- `stories.py`: the story library. Each story writes one epic's events and declares its truth.
- `generate.py`: one project from (seed, story mix), the manifest and the splits.

Generated projects use ATLAS's fixture format, so `pewa ingest --fixtures scn-001` works unchanged.
"""
