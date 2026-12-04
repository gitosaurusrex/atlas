"""Build scenario projects from (seed, story mix), and the manifest that records them (Ask ATLAS §6.2, §6.4).

    pewa scenarios make --seeds 1-80

Each project is written in ATLAS's fixture format to `data/fixtures/scn-NNN/` (not committed), plus a
`truth.json` with every epic's story, onset, evidence ids and facts. Generation is deterministic per
seed, so `data/scenarios/manifest.json` (committed) is enough to regenerate everything.
"""

import json
import random
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

from pewa.config import REPO_ROOT
from pewa.scenarios import names
from pewa.scenarios.builder import Builder, add_bdays, at, bdays, slugify
from pewa.scenarios.stories import HELD_OUT, LIBRARY, ON_TIME, SLIPPING, STORIES, EpicCtx, Truth

MANIFEST = REPO_ROOT / "data" / "scenarios" / "manifest.json"
FIRST_MONDAY = date(2026, 1, 5)
GENERIC_TITLES = ["integration tests", "error handling pass", "metrics and alerts", "runbook", "performance pass",
                  "accessibility pass", "rollout plan", "edge case fixes", "admin tooling", "migration script",
                  "load test", "security review fixes", "cleanup", "QA sign-off"]
BUSY = ["quarter close", "a migration freeze", "an incident review", "their own launch"]

# Split by project, never by step or epic (§6.4). Seeds outside these ranges are training projects.
SPLITS = {"train": range(1, 57), "val": range(57, 65), "test": range(65, 75), "test_new": range(75, 81)}
TRAINING_SPLITS = ("train", "val")


def project_name(seed: int) -> str:
    return f"scn-{seed:03d}"


def split_for(seed: int) -> str:
    return next((name for name, seeds in SPLITS.items() if seed in seeds), "train")


def story_mix(seed: int, split: str) -> list[str]:
    """4-6 distinct stories, at least one slip and one on-time; vendor_dependency only in test_new."""
    rng = random.Random(f"mix-{seed}")
    n = rng.randint(4, 6)
    pool = [s for s in STORIES if s != HELD_OUT]
    while True:
        mix = rng.sample(pool, n - 1 if split == "test_new" else n)
        if split == "test_new":
            mix.insert(rng.randrange(len(mix) + 1), HELD_OUT)
        if any(s in SLIPPING for s in mix) and any(s in ON_TIME for s in mix):
            return mix


def parse_seeds(text: str) -> list[int]:
    """'1-80' or '1,4,9-12' -> sorted unique seeds."""
    seeds: set[int] = set()
    for part in text.split(","):
        part = part.strip()
        if not part:
            continue
        lo, _, hi = part.partition("-")
        seeds.update(range(int(lo), int(hi or lo) + 1))
    return sorted(seeds)


def manifest_entry(seed: int) -> dict[str, Any]:
    split = split_for(seed)
    return {"seed": seed, "project": project_name(seed), "split": split, "stories": story_mix(seed, split)}


def load_manifest(path: Path = MANIFEST) -> list[dict[str, Any]]:
    return json.loads(path.read_text())["projects"] if path.exists() else []


def write_manifest(entries: list[dict[str, Any]], path: Path = MANIFEST) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = {
        "about": "Scenario projects for Ask ATLAS. Projects regenerate from these seeds with "
                 "`pewa scenarios make --seeds ...`; only this manifest is committed.",
        "splits": {k: f"{v.start}-{v.stop - 1}" for k, v in SPLITS.items()},
        "held_out_story": HELD_OUT,
        "projects": sorted(entries, key=lambda e: e["seed"]),
    }
    path.write_text(json.dumps(data, indent=1) + "\n")


# ----- one project ------------------------------------------------------------------------------


def _people(rng: random.Random, count: int, taken: set[str]) -> list[str]:
    out = []
    while len(out) < count:
        handle = f"{rng.choice(names.FIRST).lower()}.{rng.choice(names.LAST).lower()}"
        if handle not in taken:
            taken.add(handle)
            out.append(handle)
    return out


def _display(handle: str) -> str:
    return " ".join(part.capitalize() for part in handle.split("."))


class Project:
    """Everything needed to generate one scenario project."""

    def __init__(self, seed: int, stories: list[str], split: str):
        self.seed, self.stories, self.split = seed, stories, split
        self.name = project_name(seed)
        rng = self.rng = random.Random(f"scenario-{seed}")
        self.codename, self.key = rng.choice(names.CODENAMES)
        self.company = rng.choice(names.COMPANIES)
        cslug = slugify(self.company)
        self.weeks = rng.randint(8, 12)
        self.start = FIRST_MONDAY + timedelta(weeks=rng.randint(0, 30))
        self.end = self.start + timedelta(weeks=self.weeks - 1, days=4)
        taken: set[str] = set()
        n_eng = rng.randint(max(5, len(stories)), max(8, len(stories)))
        self.engineers = _people(rng, n_eng, taken)
        self.tpm = _people(rng, 1, taken)[0]
        self.designer = _people(rng, 1, taken)[0] if rng.random() < 0.7 else None
        self.externals: dict[str, str] = {}  # handle -> role
        self.repos = [f"{cslug}/{self.codename.lower()}-api", f"{cslug}/{self.codename.lower()}-web"]
        code = self.key
        self.builder = Builder(
            self.name, rng, jira_key=self.key, jira_host=f"{cslug}.atlassian.example", gh_host="github.example",
            slack_host=f"{cslug}.slack.example",
            channels={"eng": (f"C0{code}ENG", f"{self.codename.lower()}-eng"),
                      "standup": (f"C0{code}STD", f"{self.codename.lower()}-standup"),
                      "design": (f"C0{code}DSN", f"{self.codename.lower()}-design")},
        )
        self.taken = taken
        self.truths: dict[str, Truth] = {}
        self.ctxs: dict[str, EpicCtx] = {}

    def _window(self, story: str) -> tuple[date, date]:
        reserve = 3 if story in SLIPPING else 0  # weeks after the due date a slip may need
        max_k = max(0, min(2, self.weeks - 5 - reserve))
        k = self.rng.randint(0, max_k)
        dw = self.rng.randint(5, self.weeks - k - reserve)
        start = self.start + timedelta(weeks=k)
        return start, start + timedelta(weeks=dw, days=-3)

    def build(self) -> None:
        rng, b = self.rng, self.builder
        domains = rng.sample(names.DOMAINS, len(self.stories))
        owners = rng.sample(self.engineers, len(self.stories))
        helping: Counter[str] = Counter()
        for i, (story, (title, titles), owner) in enumerate(zip(self.stories, domains, owners), start=1):
            slug = f"E{i}"
            start, due = self._window(story)
            pool = [e for e in self.engineers if e != owner and helping[e] == 0]
            helper = rng.choice(pool) if pool and rng.random() < 0.75 else None
            if helper:
                helping[helper] += 1
            external: dict[str, str] = {"interrupts": "|".join(names.INTERRUPTS)}
            if story in ("blocked_review", "late_scare"):
                team = rng.choice(names.OTHER_TEAMS)
                reviewer = _people(rng, 1, self.taken)[0]
                self.externals[reviewer] = f"engineer, {team} team (another team)"
                external.update(team=team, reviewer=reviewer, busy=rng.choice(BUSY))
            if story == "vendor_dependency":
                vendor, need = rng.choice(names.VENDORS)
                external.update(vendor=vendor, need=need)
            extra = [f"{title}: {g}" for g in rng.sample(GENERIC_TITLES, len(GENERIC_TITLES))]
            ctx = EpicCtx(slug=slug, title=title, owner=owner, helper=helper, tpm=self.tpm, designer=self.designer,
                          team=self.engineers, titles=rng.sample(titles, len(titles)) + extra, start=start, due=due,
                          end=self.end, repos=self.repos, external=external,
                          created=at(self.start, 7, 30) + timedelta(minutes=10 * i))
            b.ticket(slug, None, title, owner, at(self.start, 7, 30 + 2 * i), issue_type="Epic", reporter=self.tpm,
                     due=due)
            b.change(slug, at(start, 9, 55), "status", "In Progress")
            truth = LIBRARY[story](b, ctx)
            assert truth.actual <= self.end, f"{self.name}/{slug} {story}: delivered after the project ends"
            assert truth.slipped == (story in SLIPPING), f"{self.name}/{slug} {story}: outcome contradicts the story"
            b.change(slug, at(truth.actual, 17, 0), "status", "Done")
            self.truths[slug], self.ctxs[slug] = truth, ctx
        self._chores()
        self._standups()
        self._chatter()

    def _chores(self) -> None:
        b = self.builder
        for title in self.rng.sample(["Bump dependencies", "Fix lint config", "Update CODEOWNERS", "Tidy CI cache"], 3):
            day = self.rng.choice(bdays(self.start, self.end))
            author = self.rng.choice(self.engineers)
            opened = at(day, 11, b.minute(0, 30))
            pr = b.open_pr(f"chore:{title}", None, self.repos[0], author, opened)
            reviewer = self.rng.choice([e for e in self.engineers if e != author])
            b.pr_event(pr, opened + timedelta(minutes=1), "pr_review_requested", author, reviewer=reviewer)
            b.pr_event(pr, opened + timedelta(minutes=90), "pr_reviewed", reviewer, state="approved")
            b.pr_event(pr, opened + timedelta(minutes=120), "pr_merged", author)

    def _standups(self) -> None:
        b, rng = self.builder, self.rng
        tails = ["Should have a PR up by end of day.", "On track.", "Writing tests now.", "All good.",
                 "Pairing with {pair} after lunch.", "Mostly reviews this afternoon.", ""]
        openers = ["Today: {t} ({title}).", "Continuing on {t}.", "Wrapped up some reviews, now on {t}.",
                   "Working on {t}, {title}."]
        for day in bdays(self.start, self.end):
            root = b.msg("standup", at(day, 9, 0), "standup-bot", f"Daily standup for {day:%a %b %d}. Reply in thread 🧵")
            when = root.when
            for user in rng.sample(self.engineers, len(self.engineers)):
                override = b.standup_overrides.get((user, day))
                active = [slug for (u, slug, a, z) in b.work if u == user and a <= day <= z]
                if override is None and rng.random() < 0.3:
                    continue
                if override:
                    text = override
                elif active:
                    slug = active[0]
                    opener = rng.choice(openers).format(t=f"{{t:{slug}}}", title=b.tickets[slug].title.lower())
                    pair = _display(rng.choice([e for e in self.engineers if e != user])).split()[0]
                    text = f"{opener} {rng.choice(tails).format(pair=pair)}".strip()
                else:
                    text = rng.choice(["Reviews and small fixes today.", "Picking up the next ticket from the board.",
                                       "Helping out with code reviews today."])
                when += timedelta(minutes=b.minute(2, 6))
                b.msg("standup", when, user, text, root=root)

    def _chatter(self) -> None:
        b, rng = self.builder, self.rng
        for week in range(self.weeks):
            monday = self.start + timedelta(weeks=week)
            b.msg("eng", at(monday + timedelta(days=3), 14, 30), self.tpm, "Reminder: retro at 4pm today.")
            oncall = b.msg("eng", at(monday, 9, 40), self.tpm, "Who has the on-call pager this week?")
            b.msg("eng", at(monday, 9, 52), rng.choice(self.engineers), "Me this week.", root=oncall)
            if week % 2 == 0:
                b.msg("eng", at(add_bdays(monday, rng.randint(1, 3)), 16, b.minute()), rng.choice(self.engineers),
                      rng.choice(["Deploying to staging now.", "Staging deploy is out.",
                                  "Staging looks slow today, anyone else seeing that?"]))
            if week % 3 == 1:
                b.thread("eng", at(add_bdays(monday, 2), 11, 30), rng.choice(self.engineers),
                         "Lunch order going in at 12, reply with your pick 🌯",
                         [(u, rng.choice(["Burrito bowl", "Same as last time", "Veggie wrap please", "Pass today"]))
                          for u in rng.sample(self.engineers, 3)])

    # ----- output -------------------------------------------------------------------------------

    def records(self) -> dict[str, Any]:
        b = self.builder
        b.assign_ids()
        files: dict[str, Any] = {"jira.json": b.jira_events(), "github.json": b.github_events(),
                                 "slack.json": b.slack_events()}
        last = at(self.end, 23, 59).isoformat()
        for name, records in files.items():
            records.sort(key=lambda r: (r["occurred_at"], r["kind"], r["entity_id"]))
            identities = Counter((r["kind"], r["entity_id"], r["occurred_at"]) for r in records)
            dupes = [k for k, v in identities.items() if v > 1]
            assert not dupes, f"{self.name} {name}: duplicate event identity {dupes[:3]}"
            assert all(r["occurred_at"] <= last for r in records), f"{self.name} {name}: event after the end"
        files["outcomes.json"] = [
            {"epic_key": b.tickets[slug].key, "title": self.ctxs[slug].title, "planned_date": t.planned.isoformat(),
             "actual_date": t.actual.isoformat(), "slipped": t.slipped}
            for slug, t in self.truths.items()
        ]
        people = {e: {"name": _display(e), "role": "engineer"} for e in self.engineers}
        people[self.tpm] = {"name": _display(self.tpm), "role": "technical program manager"}
        if self.designer:
            people[self.designer] = {"name": _display(self.designer), "role": "product designer"}
        for handle, role in self.externals.items():
            people[handle] = {"name": _display(handle), "role": role}
        people["standup-bot"] = {"name": "Standup Bot", "role": "bot"}
        files["meta.json"] = {
            "project": self.name,
            "name": self.codename,
            "company": f"{self.company} (fictional)",
            "jira_project_key": self.key,
            "start": self.start.isoformat(),
            "end": self.end.isoformat(),
            "repos": self.repos,
            "channels": {name: cid for cid, name in b.channels.values()},
            "people": people,
            "epics": [{"slug": s, "key": b.tickets[s].key, "title": c.title, "owner": c.owner}
                      for s, c in self.ctxs.items()],
            "scenario": {"seed": self.seed, "split": self.split, "stories": self.stories},
        }
        files["truth.json"] = {"project": self.name, "seed": self.seed, "split": self.split,
                               "epics": [self._truth_record(s, t) for s, t in self.truths.items()]}
        return files

    def _truth_record(self, slug: str, t: Truth) -> dict[str, Any]:
        b = self.builder

        def iso(value: datetime | None) -> str | None:
            return value.isoformat() if value else None

        return {
            "epic_key": b.tickets[slug].key,
            "slug": slug,
            "story": t.story,
            "title": self.ctxs[slug].title,
            "owner": self.ctxs[slug].owner,
            "planned_date": t.planned.isoformat(),
            "actual_date": t.actual.isoformat(),
            "slipped": t.slipped,
            "onset": iso(t.onset),
            "resolved": iso(t.resolved),
            "pushes": [iso(p) for p in t.pushes],
            "evidence": [{"id": b.handle_ids[h], "at": iso(b.handle_times[h])}
                         for h in dict.fromkeys(t.evidence)],
            "facts": [{"kind": f.kind, "text": b.fill(f.text), "known_from": iso(f.known_from),
                       "evidence": [b.handle_ids[h] for h in f.evidence]} for f in t.facts],
            "vars": {k: b.fill(v) for k, v in t.vars.items()},
            "var_times": {k: iso(v) for k, v in t.var_times.items()},
        }


def generate(seed: int, stories: list[str] | None = None, split: str | None = None) -> dict[str, Any]:
    """All files for one project, as {filename: JSON data}."""
    split = split or split_for(seed)
    project = Project(seed, stories or story_mix(seed, split), split)
    project.build()
    return project.records()


def write_project(files: dict[str, Any], out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    for name, data in files.items():
        (out / name).write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")


def load_truth(fixture_dir: Path) -> dict[str, Any]:
    return json.loads((fixture_dir / "truth.json").read_text())
