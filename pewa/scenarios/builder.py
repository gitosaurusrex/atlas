"""Event-writing primitives for scenario projects.

Everything is written with placeholders (`{t:slug}`, `{tl:slug}`, `{pr:slug}`) because ticket
keys and PR numbers are assigned only at the end, in creation order, like a real tracker.
Every emitted record gets a *handle* when it is created, so stories can tag the events that
carry them and the generator can turn those handles into ATLAS evidence ids afterwards.
"""

import re
from collections import Counter
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from typing import Any

from pewa.schemas import make_event_id, status_category

# ----- calendar ---------------------------------------------------------------------------------


def at(day: date, hour: int, minute: int = 0) -> datetime:
    return datetime(day.year, day.month, day.day, hour, minute, tzinfo=UTC)


def is_bday(day: date) -> bool:
    return day.weekday() < 5


def bdays(a: date, b: date) -> list[date]:
    """Business days from a to b inclusive."""
    return [a + timedelta(days=i) for i in range((b - a).days + 1) if is_bday(a + timedelta(days=i))]


def add_bdays(day: date, n: int) -> date:
    step = 1 if n >= 0 else -1
    while n:
        day += timedelta(days=step)
        if is_bday(day):
            n -= step
    return day


def next_bday(day: date) -> date:
    return day if is_bday(day) else add_bdays(day, 1)


def split_days(total: int, weights: list[float]) -> list[int]:
    """Split `total` days into consecutive chunks proportional to weights, each at least one day."""
    raw = [w / sum(weights) * total for w in weights]
    lengths = [max(1, round(r)) for r in raw]
    while sum(lengths) > total:
        shrinkable = [i for i in range(len(lengths)) if lengths[i] > 1]
        lengths[max(shrinkable, key=lambda i: (lengths[i] - raw[i], lengths[i]))] -= 1
    while sum(lengths) < total:
        lengths[max(range(len(lengths)), key=lambda i: raw[i] - lengths[i])] += 1
    assert min(lengths) >= 1 and sum(lengths) == total, (total, weights)
    return lengths


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:40].rstrip("-")


# ----- records ----------------------------------------------------------------------------------


@dataclass
class Change:
    when: datetime
    field: str  # status | due | assignee
    to: Any
    actor: str
    h: int


@dataclass
class Ticket:
    slug: str
    epic: str | None
    issue_type: str
    title: str
    assignee: str
    reporter: str
    created: datetime
    h: int
    points: int | None = None
    due: date | None = None
    changes: list[Change] = field(default_factory=list)
    key: str = ""


@dataclass
class TimelineItem:
    when: datetime
    kind: str
    actor: str
    payload: dict[str, Any]
    h: int


@dataclass
class PR:
    slug: str
    repo: str
    author: str
    opened: datetime
    title: str
    branch: str
    body: str
    h: int
    timeline: list[TimelineItem] = field(default_factory=list)
    number: int = 0


@dataclass
class Msg:
    channel: str
    when: datetime
    user: str
    text: str
    h: int
    root: "Msg | None" = None
    ts: str = ""


# ----- builder ----------------------------------------------------------------------------------


class Builder:
    """Collects one project's tickets, PRs and messages, then writes ATLAS fixture records."""

    def __init__(self, project: str, rng: Any, *, jira_key: str, jira_host: str, gh_host: str, slack_host: str,
                 channels: dict[str, tuple[str, str]], ci_actor: str = "github-actions"):
        self.project = project
        self.rng = rng
        self.jira_key = jira_key
        self.jira_host, self.gh_host, self.slack_host = jira_host, gh_host, slack_host
        self.channels = channels  # alias -> (channel id, channel name)
        self.ci_actor = ci_actor
        self.tickets: dict[str, Ticket] = {}
        self.prs: dict[str, PR] = {}
        self.msgs: list[Msg] = []
        self.work: list[tuple[str, str, date, date]] = []  # assignee, ticket slug, start, done
        self.spans: dict[str, tuple[date, date]] = {}
        self.standup_overrides: dict[tuple[str, date], str] = {}
        self._next_h = 0
        self.handle_ids: dict[int, str] = {}  # filled by emit()
        self.handle_times: dict[int, datetime] = {}

    def handle(self) -> int:
        self._next_h += 1
        return self._next_h

    def minute(self, lo: int = 0, hi: int = 59) -> int:
        return self.rng.randint(lo, hi)

    # ----- tickets ------------------------------------------------------------------------------

    def ticket(self, slug: str, epic: str | None, title: str, assignee: str, created: datetime, **kw: Any) -> Ticket:
        assert slug not in self.tickets, f"duplicate ticket slug {slug}"
        kw.setdefault("issue_type", "Story")
        kw.setdefault("reporter", assignee)
        if kw["issue_type"] != "Epic":
            kw.setdefault("points", self.rng.choices([1, 2, 3, 5], weights=[1, 3, 3, 2])[0])
        ticket = Ticket(slug=slug, epic=epic, title=title, assignee=assignee, created=created, h=self.handle(), **kw)
        self.tickets[slug] = ticket
        return ticket

    def change(self, slug: str, when: datetime, fld: str, to: Any, actor: str | None = None) -> Change:
        ticket = self.tickets[slug]
        assert when > ticket.created, f"{slug}: change before creation"
        change = Change(when, fld, to, actor or ticket.assignee, self.handle())
        ticket.changes.append(change)
        return change

    def status_at(self, slug: str, when: datetime) -> str | None:
        """Ticket status at `when` (None before it exists)."""
        ticket = self.tickets[slug]
        if ticket.created > when:
            return None
        status = "To Do"
        for c in sorted(ticket.changes, key=lambda c: c.when):
            if c.field == "status" and c.when <= when:
                status = c.to
        return status

    def in_progress_count(self, person: str, when: datetime) -> int:
        return sum(1 for t in self.tickets.values()
                   if t.issue_type != "Epic" and t.assignee == person
                   and status_category(self.status_at(t.slug, when)) == "in_progress")

    # ----- Slack --------------------------------------------------------------------------------

    def msg(self, channel: str, when: datetime, user: str, text: str, root: Msg | None = None) -> Msg:
        assert root is None or when > root.when, f"reply before root: {text}"
        message = Msg(channel=channel, when=when, user=user, text=text, h=self.handle(), root=root)
        self.msgs.append(message)
        return message

    def thread(self, channel: str, when: datetime, user: str, text: str, replies: list[tuple[str, str]]) -> list[Msg]:
        root = self.msg(channel, when, user, text)
        out, t = [root], when
        for reply_user, reply_text in replies:
            t += timedelta(minutes=self.minute(3, 25))
            out.append(self.msg(channel, t, reply_user, reply_text, root=root))
        return out

    # ----- GitHub -------------------------------------------------------------------------------

    def open_pr(self, slug: str, ticket_slug: str | None, repo: str, author: str, opened: datetime,
                title: str | None = None) -> PR:
        """A PR linked to its ticket through the title, branch name or body (varied on purpose)."""
        handle = author.split(".")[0]
        if ticket_slug is None:
            title = title or slug.split(":", 1)[1]
            pr = PR(slug, repo, author, opened, title, f"{handle}/{slugify(title)}", "Housekeeping, no ticket.",
                    self.handle())
        else:
            t = self.tickets[ticket_slug]
            style = self.rng.choice(["title", "branch", "body"])
            ref = f"{{t:{ticket_slug}}}"
            base = title or t.title
            pr_title = f"{ref}: {base}" if style == "title" else base
            branch = (f"{handle}/{{tl:{ticket_slug}}}-{slugify(base)}" if style == "branch"
                      else f"{handle}/{slugify(base)}")
            body = (f"Closes {ref}.\n\nSee ticket for context." if style == "body"
                    else "Implements the change described in the ticket.")
            pr = PR(slug, repo, author, opened, pr_title, branch, body, self.handle())
        assert slug not in self.prs, f"duplicate PR slug {slug}"
        self.prs[slug] = pr
        return pr

    def pr_event(self, pr: PR, when: datetime, kind: str, actor: str, **payload: Any) -> TimelineItem:
        assert when > pr.opened, f"{pr.slug}: {kind} before open"
        item = TimelineItem(when, kind, actor, payload, self.handle())
        pr.timeline.append(item)
        return item

    # ----- work patterns ------------------------------------------------------------------------

    def work_ticket(self, slug: str, start: date, done: date, repo: str | None, *, reviewer: str,
                    ci_failures: int = 0, announce: bool | None = None, set_in_progress: bool = True,
                    eng_channel: str = "eng") -> PR | None:
        """Normal flow: In Progress -> PR -> quick review -> merge -> Done."""
        t = self.tickets[slug]
        self.work.append((t.assignee, slug, start, done))
        self.spans[slug] = (start, done)
        if set_in_progress:
            self.change(slug, at(start, 10, self.minute()), "status", "In Progress")
        if repo is None:
            self.change(slug, at(done, 16, self.minute()), "status", "Done")
            return None

        same_day = start == done
        open_day = done if same_day else add_bdays(done, -1)
        opened = at(open_day, 13 if same_day else 14, self.minute(0, 20))
        reviewed = opened + timedelta(minutes=self.minute(100, 130)) if same_day else at(done, 10, self.minute())
        merged = reviewed + timedelta(minutes=self.minute(30, 60))

        pr = self.open_pr(f"{slug}.pr", slug, repo, t.assignee, opened)
        self.pr_event(pr, opened + timedelta(minutes=2), "pr_review_requested", t.assignee, reviewer=reviewer)
        for i in range(ci_failures):
            self.pr_event(pr, opened + timedelta(minutes=20 + 25 * i), "ci_failed", self.ci_actor, check="test")
        self.pr_event(pr, reviewed, "pr_reviewed", reviewer, state="approved")
        self.pr_event(pr, merged, "pr_merged", t.assignee)
        self.change(slug, opened + timedelta(minutes=3), "status", "In Review")
        self.change(slug, merged + timedelta(minutes=4), "status", "Done")

        if announce if announce is not None else self.rng.random() < 0.3:
            root = self.msg(eng_channel, opened + timedelta(minutes=6), t.assignee,
                            f"PR up for {{t:{slug}}}: {{pr:{pr.slug}}}")
            if self.rng.random() < 0.6:
                self.msg(eng_channel, reviewed - timedelta(minutes=8), reviewer,
                         self.rng.choice(["On it 👀", "Looking now", "Will review shortly"]), root=root)
        return pr

    def schedule(self, slugs: list[str], window: tuple[date, date]) -> list[tuple[str, date, date]]:
        """Back-to-back spans across the window, each in proportion to the ticket's points."""
        days = bdays(*window)
        assert len(days) >= len(slugs), f"window {window} too short for {len(slugs)} tickets"
        lengths = split_days(len(days), [self.tickets[s].points or 1 for s in slugs])
        out, i = [], 0
        for slug, n in zip(slugs, lengths):
            out.append((slug, days[i], days[i + n - 1]))
            i += n
        return out

    # ----- output -------------------------------------------------------------------------------

    def assign_ids(self) -> None:
        for n, t in enumerate(sorted(self.tickets.values(), key=lambda t: (t.created, t.slug)), start=1):
            t.key = f"{self.jira_key}-{n}"
        repos = sorted({p.repo for p in self.prs.values()})
        for repo in repos:
            prs = sorted((p for p in self.prs.values() if p.repo == repo), key=lambda p: (p.opened, p.slug))
            for n, pr in enumerate(prs, start=101):
                pr.number = n
        seen: Counter[str] = Counter()
        for m in sorted(self.msgs, key=lambda m: (m.when, m.h)):
            base = int(m.when.timestamp())
            m.ts = f"{base}.{seen[f'{m.channel}{base}']:06d}"
            seen[f"{m.channel}{base}"] += 1

    def pr_url(self, pr: PR) -> str:
        return f"https://{self.gh_host}/{pr.repo}/pull/{pr.number}"

    def fill(self, text: str) -> str:
        def repl(match: re.Match[str]) -> str:
            kind, slug = match.groups()
            if kind == "pr":
                return self.pr_url(self.prs[slug])
            if kind == "prk":
                pr = self.prs[slug]
                return f"{pr.repo}#{pr.number}"
            key = self.tickets[slug].key
            return key.lower() if kind == "tl" else key

        return re.sub(r"\{(t|tl|prk|pr):([\w.:-]+)\}", repl, text)

    def _event(self, h: int, when: datetime, kind: str, source: str, entity_id: str, actor: str, url: str,
               payload: dict[str, Any]) -> dict[str, Any]:
        self.handle_ids[h] = make_event_id(self.project, source, kind, entity_id, when)
        self.handle_times[h] = when
        return {"kind": kind, "occurred_at": when.isoformat(), "entity_id": entity_id, "actor": actor, "url": url,
                "payload": payload}

    def jira_events(self) -> list[dict[str, Any]]:
        out = []
        for t in self.tickets.values():
            url = f"https://{self.jira_host}/browse/{t.key}"
            state = {"status": "To Do", "due": t.due.isoformat() if t.due else None, "assignee": t.assignee}
            out.append(self._event(t.h, t.created, "ticket_created", "jira", t.key, t.reporter, url, {
                "issue_type": t.issue_type,
                "title": t.title,
                "status": "To Do",
                "assignee": t.assignee,
                "parent": self.tickets[t.epic].key if t.epic else None,
                "points": t.points,
                "due_date": state["due"],
            }))
            for c in sorted(t.changes, key=lambda c: c.when):
                to = c.to.isoformat() if isinstance(c.to, date) else c.to
                kind = {"status": "status_changed", "due": "due_date_changed", "assignee": "assignee_changed"}[c.field]
                out.append(self._event(c.h, c.when, kind, "jira", t.key, c.actor, url, {"from": state[c.field], "to": to}))
                state[c.field] = to
        return out

    def github_events(self) -> list[dict[str, Any]]:
        out = []
        for pr in self.prs.values():
            key, url = f"{pr.repo}#{pr.number}", self.pr_url(pr)
            out.append(self._event(pr.h, pr.opened, "pr_opened", "github", key, pr.author, url, {
                "repo": pr.repo, "number": pr.number, "title": self.fill(pr.title),
                "branch": self.fill(pr.branch), "body": self.fill(pr.body),
            }))
            for item in sorted(pr.timeline, key=lambda x: x.when):
                out.append(self._event(item.h, item.when, item.kind, "github", key, item.actor, url, item.payload))
        return out

    def slack_events(self) -> list[dict[str, Any]]:
        out = []
        for m in self.msgs:
            channel, name = self.channels[m.channel]
            out.append(self._event(m.h, m.when, "message", "slack", f"{channel}:{m.ts}", m.user,
                                   f"https://{self.slack_host}/archives/{channel}/p{m.ts.replace('.', '')}", {
                                       "channel": channel,
                                       "channel_name": name,
                                       "ts": m.ts,
                                       "thread_ts": m.root.ts if m.root else None,
                                       "text": self.fill(m.text),
                                   }))
        return out
