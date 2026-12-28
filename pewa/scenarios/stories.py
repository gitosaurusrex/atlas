"""The story library (Ask ATLAS §6.1).

Each story writes one epic's events through the Builder and returns its ground truth:
- `onset`: the first moment the risk is visible in the data (slipping stories, and late_scare's
  blocker); None for stories that stay healthy.
- `evidence`: handles of the events that carry the story (turned into evidence ids later).
- `facts`: short statements, each with the moment it became known, for chat questions.
- `planned` / `actual`: the original due date and the delivery date, as in outcomes.json.

Stories only ever write events; ratings are derived from this truth in `pewa/labels.py`.
"""

import math
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Any

from pewa.scenarios.builder import Builder, add_bdays, at, bdays, next_bday

SLIPPING = ("blocked_review", "scope_growth", "due_date_churn", "owner_overload", "vendor_dependency", "quiet_drift")
ON_TIME = ("noisy_healthy", "late_scare", "healthy")
STORIES = SLIPPING + ON_TIME
HELD_OUT = "vendor_dependency"  # never in training data; the new-story-type test set (§6.4)
# Business days after the original due date that a slipping story may need, at most.
MAX_SLIP_BDAYS = 15


@dataclass
class Fact:
    kind: str  # owner | waiting_on | blocked | added | moved | changed | slow | noise | shipped
    text: str  # with {t:slug} / {pr:slug} placeholders until the generator fills them
    known_from: datetime
    evidence: list[int] = field(default_factory=list)


@dataclass
class Truth:
    story: str
    planned: date
    actual: date
    onset: datetime | None = None
    resolved: datetime | None = None  # late_scare: when its blocker cleared
    pushes: list[datetime] = field(default_factory=list)  # due date moves
    evidence: list[int] = field(default_factory=list)
    facts: list[Fact] = field(default_factory=list)
    vars: dict[str, str] = field(default_factory=dict)  # template values for labels (may hold placeholders)
    var_times: dict[str, datetime] = field(default_factory=dict)  # when a var became known; default: onset

    @property
    def slipped(self) -> bool:
        return self.actual > self.planned


@dataclass
class EpicCtx:
    slug: str  # "E1".. ; the epic ticket's slug
    title: str
    owner: str
    helper: str | None
    tpm: str
    designer: str | None
    team: list[str]  # all engineers (reviewers come from here)
    titles: list[str]  # unused ticket titles for this epic, consumed in order
    start: date
    due: date
    end: date  # last day of the project; nothing may be delivered after it
    repos: list[str]
    external: dict[str, str]  # other team, its reviewer, vendor, ...
    created: datetime  # when the epic and its backlog were created
    extra_titles: int = 0

    def window(self) -> list[date]:
        return bdays(self.start, self.due)


# ----- shared helpers ---------------------------------------------------------------------------


def _tickets(b: Builder, ctx: EpicCtx, count: int, assignee: str, created: datetime, tag: str) -> list[str]:
    slugs = []
    for i in range(count):
        title = _title(ctx)
        slug = f"{ctx.slug}.{tag}{i}"
        b.ticket(slug, ctx.slug, title, assignee, created + timedelta(minutes=2 * len(b.tickets) % 50))
        slugs.append(slug)
    return slugs


def _title(ctx: EpicCtx) -> str:
    if ctx.titles:
        return ctx.titles.pop(0)
    ctx.extra_titles += 1
    return f"{ctx.title}: follow-up {ctx.extra_titles}"


def _n(b: Builder, a: date, z: date, per: tuple[float, float] = (2.2, 3.2)) -> int:
    """Ticket count for one person working full time across [a, z]: one ticket per 2-3 business days,
    like Atlas, so throughput is steady enough that a healthy epic doesn't trip burn_gap."""
    return max(2, round(len(bdays(a, z)) / b.rng.uniform(*per)))


def _helper(b: Builder, ctx: EpicCtx, window: tuple[date, date]) -> list[tuple[str, date, date]]:
    """A part-time helper's tickets, spread evenly across the window."""
    if not ctx.helper or window[1] <= window[0]:
        return []
    slugs = _tickets(b, ctx, _n(b, *window, per=(4.0, 6.0)), ctx.helper, ctx.created + timedelta(minutes=20), "h")
    return _work(b, ctx, slugs, window)


def _reviewer(b: Builder, ctx: EpicCtx, author: str) -> str:
    return b.rng.choice([e for e in ctx.team if e != author])


def _repo(b: Builder, ctx: EpicCtx) -> str | None:
    return None if b.rng.random() < 0.15 else b.rng.choice(ctx.repos)


def _work(b: Builder, ctx: EpicCtx, slugs: list[str], window: tuple[date, date], *, set_in_progress: bool = True,
          ci: dict[str, int] | None = None, chan: str = "eng") -> list[tuple[str, date, date]]:
    """Work tickets back to back across the window (each in proportion to its points)."""
    sched = b.schedule(slugs, window)
    for slug, s, e in sched:
        repo = _repo(b, ctx)
        if ci and slug in ci and repo is None:
            repo = ctx.repos[0]
        b.work_ticket(slug, s, e, repo, reviewer=_reviewer(b, ctx, b.tickets[slug].assignee),
                      ci_failures=(ci or {}).get(slug, 0), set_in_progress=set_in_progress, eng_channel=chan)
    return sched


def _done_ids(b: Builder, slugs: list[str]) -> list[int]:
    return [c.h for s in slugs for c in b.tickets[s].changes if c.field == "status" and c.to == "Done"]


def _push(b: Builder, ctx: EpicCtx, truth: Truth, when: datetime, new_due: date, text: str) -> None:
    change = b.change(ctx.slug, when, "due", new_due, actor=ctx.tpm)
    msg = b.msg("eng", when + timedelta(minutes=5), ctx.tpm, text)
    truth.pushes.append(when)
    truth.evidence += [change.h, msg.h]
    truth.facts.append(Fact("moved", f"The due date of {{t:{ctx.slug}}} moved to {new_due:%Y-%m-%d}.", when,
                            [change.h, msg.h]))


def _ship(b: Builder, ctx: EpicCtx, truth: Truth) -> None:
    when = at(truth.actual, 17, b.minute(0, 30))
    msg = b.msg("eng", when, ctx.owner, b.rng.choice([
        "{title} ({{t:{e}}}) is live 🎉", "{title} ({{t:{e}}}) shipped ✅", "Done: {title} ({{t:{e}}}) is out. Thanks all!",
    ]).format(title=ctx.title, e=ctx.slug))
    truth.facts.append(Fact("shipped", f"{{t:{ctx.slug}}} shipped on {truth.actual:%Y-%m-%d}.", when, [msg.h]))


def _intro(b: Builder, ctx: EpicCtx, truth: Truth) -> None:
    epic = b.tickets[ctx.slug]
    truth.facts.append(Fact("owner", f"{ctx.owner} owns {{t:{ctx.slug}}} ({ctx.title}), due {ctx.due:%Y-%m-%d}.",
                            ctx.created, [epic.h]))


def _standups(b: Builder, person: str, days: list[date], lines: list[str]) -> list[date]:
    for i, day in enumerate(days):
        b.standup_overrides[(person, day)] = lines[i % len(lines)]
    return days


def _mature(ctx: EpicCtx, spans: list[tuple[str, date, date]], day: date) -> date:
    """`day`, or later if needed so the epic has two weeks of history and three finished tickets.

    ATLAS's thin-history guard keeps earlier amber/red ratings green, so a story whose risk becomes
    visible before then would produce labels the guard overrides."""
    done = sorted(e for _, _, e in spans)
    third = add_bdays(done[2], 1) if len(done) >= 3 else day
    return max(day, add_bdays(ctx.start, 11), third)


def _split(n: int, share: float) -> tuple[int, int]:
    a = max(1, round(n * share))
    return a, n - a


# ----- on-time stories --------------------------------------------------------------------------


def healthy(b: Builder, ctx: EpicCtx) -> Truth:
    actual = add_bdays(ctx.due, -b.rng.randint(0, 2))
    truth = Truth("healthy", ctx.due, actual)
    _intro(b, ctx, truth)
    own = _tickets(b, ctx, _n(b, ctx.start, actual), ctx.owner, ctx.created, "o")
    _work(b, ctx, own, (ctx.start, actual))
    if ctx.helper:
        days = bdays(ctx.start, actual)
        _helper(b, ctx, (days[b.rng.randint(0, len(days) // 3)], add_bdays(actual, -b.rng.randint(0, 2))))
    truth.evidence.append(b.tickets[ctx.slug].h)
    return truth


def noisy_healthy(b: Builder, ctx: EpicCtx) -> Truth:
    """Lots of chatter, a reopened ticket fixed the next day and flaky CI that clears: ships on time."""
    actual = add_bdays(ctx.due, -b.rng.randint(0, 2))
    truth = Truth("noisy_healthy", ctx.due, actual)
    _intro(b, ctx, truth)
    own = _tickets(b, ctx, max(7, _n(b, ctx.start, actual)), ctx.owner, ctx.created, "o")
    flaky = own[len(own) // 3]
    sched = _work(b, ctx, own, (ctx.start, actual), ci={flaky: 2})
    if ctx.helper:
        _helper(b, ctx, (ctx.start, add_bdays(actual, -b.rng.randint(1, 3))))

    # Flaky CI that clears.
    pr = b.prs.get(f"{flaky}.pr")
    if pr:
        fails = [i for i in pr.timeline if i.kind == "ci_failed"]
        msgs = b.thread("eng", fails[-1].when + timedelta(minutes=10), ctx.owner,
                        f"CI is flaky on {{pr:{pr.slug}}} again, re-running.",
                        [(_reviewer(b, ctx, ctx.owner), "Known flaky test, there's a fix in review."),
                         (ctx.owner, "Green now ✅")])
        truth.evidence += [i.h for i in fails] + [m.h for m in msgs]
        truth.facts.append(Fact("noise", f"CI failed twice on {{pr:{pr.slug}}} ({{t:{flaky}}}) from a known flaky test, "
                                         "then passed.", msgs[-1].when, [fails[0].h, msgs[-1].h]))

    # A reopened ticket, fixed the next day.
    candidates = [(s, e) for s, _, e in sched if f"{s}.pr" in b.prs and s != flaky
                  and add_bdays(e, 4) < add_bdays(actual, -2)]
    if candidates:
        slug, closed = candidates[len(candidates) // 2]
        reopen = add_bdays(closed, b.rng.randint(2, 3))
        c1 = b.change(slug, at(reopen, 12, 40), "status", "In Progress")
        fix = b.open_pr(f"{slug}.fix", slug, ctx.repos[0], ctx.owner, at(reopen, 15, 30),
                        title=b.rng.choice(["handle empty input", "fix edge case found in QA", "fix rounding edge case"]))
        reviewer = _reviewer(b, ctx, ctx.owner)
        b.pr_event(fix, at(reopen, 15, 32), "pr_review_requested", ctx.owner, reviewer=reviewer)
        b.pr_event(fix, at(add_bdays(reopen, 1), 10, 10), "pr_reviewed", reviewer, state="approved")
        b.pr_event(fix, at(add_bdays(reopen, 1), 11, 0), "pr_merged", ctx.owner)
        b.change(slug, at(reopen, 15, 33), "status", "In Review")
        c2 = b.change(slug, at(add_bdays(reopen, 1), 11, 5), "status", "Done")
        msgs = b.thread("eng", at(reopen, 12, 45), ctx.owner,
                        f"Heads up: QA found an edge case in {{t:{slug}}}. Reopening, it's a small fix.",
                        [(ctx.tpm, "Thanks for catching it."), (ctx.owner, f"Fix is up: {{pr:{fix.slug}}}")])
        truth.evidence += [c1.h, c2.h, fix.h] + [m.h for m in msgs]
        truth.facts.append(Fact("noise", f"{{t:{slug}}} was reopened after QA found an edge case and was fixed the next day.",
                                c2.when, [c1.h, c2.h]))

    # Design chatter and a quick "waiting on design" that resolves the same day.
    voice = ctx.designer or ctx.tpm
    for slug, s, _ in sched[1::3][:3]:
        msgs = b.thread("design", at(s, 11, b.minute(0, 40)), voice, b.rng.choice([
            "New mockups for {{t:{s}}} are up. Feedback welcome!", "Two options for {{t:{s}}}, which do we like?",
            "Copy question on {{t:{s}}}: shorter or friendlier?",
        ]).format(s=slug), [(ctx.owner, b.rng.choice(["Second option for me.", "Love it.", "Shorter, please."])),
                            (_reviewer(b, ctx, ctx.owner), b.rng.choice(["+1", "Agree", "Looks great"])),
                            (voice, "Going with that, thanks all.")])
        truth.evidence.append(msgs[0].h)
    slug, s, _ = sched[-3] if len(sched) >= 3 else sched[-1]
    wait = b.msg("design", at(s, 10, 0), ctx.owner,
                 f"Waiting on design for the final {{t:{slug}}} assets. @{voice} any ETA?")
    r1 = b.msg("design", at(s, 10, 20), voice, "Uploading this afternoon!", root=wait)
    r2 = b.msg("design", at(s, 14, 10), voice, "Assets are in Figma ✅", root=wait)
    truth.evidence += [wait.h, r1.h, r2.h]
    truth.facts.append(Fact("noise", f"{ctx.owner} waited a few hours for design assets for {{t:{slug}}}; "
                                     "they arrived the same day.", r2.when, [wait.h, r2.h]))
    return truth


def late_scare(b: Builder, ctx: EpicCtx) -> Truth:
    """A real blocker (a review stuck with another team) resolved within a week; ships on time."""
    actual = add_bdays(ctx.due, -b.rng.randint(0, 2))
    truth = Truth("late_scare", ctx.due, actual)
    _intro(b, ctx, truth)
    own = _tickets(b, ctx, max(6, _n(b, ctx.start, actual)), ctx.owner, ctx.created, "o")
    sched = b.schedule(own, (ctx.start, actual))
    first_ok = add_bdays(ctx.start, 8)
    last_ok = add_bdays(actual, -8)
    picks = [i for i, (_, s, e) in enumerate(sched) if s >= first_ok and e <= last_ok]
    blocked_i = picks[len(picks) // 2] if picks else None
    team, ext = ctx.external["team"], ctx.external["reviewer"]
    for i, (slug, s, e) in enumerate(sched):
        if i != blocked_i:
            repo = _repo(b, ctx)
            b.work_ticket(slug, s, e, repo, reviewer=_reviewer(b, ctx, ctx.owner))
            continue
        b.work.append((ctx.owner, slug, s, e))
        b.change(slug, at(s, 10, b.minute()), "status", "In Progress")
        opened = at(e, 14, b.minute(0, 20))
        pr = b.open_pr(f"{slug}.pr", slug, ctx.repos[0], ctx.owner, opened)
        req = b.pr_event(pr, opened + timedelta(minutes=2), "pr_review_requested", ctx.owner, reviewer=ext)
        b.change(slug, opened + timedelta(minutes=3), "status", "In Review")
        wait = b.rng.randint(4, 5)
        reviewed = at(add_bdays(e, wait), 11, b.minute(0, 30))
        rv = b.pr_event(pr, reviewed, "pr_reviewed", ext, state="approved")
        merged = b.pr_event(pr, reviewed + timedelta(minutes=40), "pr_merged", ctx.owner)
        b.change(slug, merged.when + timedelta(minutes=4), "status", "Done")
        b.spans[slug] = (s, reviewed.date())

        d1 = add_bdays(e, 1)
        blocked = b.thread("eng", at(d1, 10, 25), ctx.owner,
                           f"Blocked on the {team} team's review of {{pr:{pr.slug}}} for {{t:{slug}}}. @{ext} could you take a look?",
                           [(ctx.tpm, "Want me to nudge their lead?"), (ctx.owner, "Yes please, it's the last piece for this part.")])
        nudge = b.msg("eng", at(add_bdays(e, 2), 15, 10), ctx.tpm, f"Pinged the {team} lead about {{pr:{pr.slug}}}.",
                      root=blocked[0])
        _standups(b, ctx.owner, bdays(add_bdays(e, 2), add_bdays(e, wait - 1)),
                  [f"Still waiting on the {team} review for {{t:{slug}}}. Working on the next ticket meanwhile."])
        done = b.msg("eng", merged.when + timedelta(minutes=10), ctx.owner,
                     f"{team.capitalize()} approved {{pr:{pr.slug}}}, merged. {{t:{slug}}} is unblocked ✅")
        truth.onset = blocked[0].when
        truth.resolved = merged.when
        truth.evidence += [req.h, blocked[0].h, nudge.h, rv.h, merged.h, done.h]
        truth.vars.update(team=team, reviewer=ext, ticket=f"{{t:{slug}}}", pr=f"{{prk:{pr.slug}}}")
        truth.facts += [
            Fact("waiting_on", f"{ctx.owner} was waiting on {ext} ({team} team) to review {{pr:{pr.slug}}} for {{t:{slug}}}.",
                 blocked[0].when, [req.h, blocked[0].h]),
            Fact("resolved", f"The {team} team approved {{pr:{pr.slug}}} and it merged, unblocking {{t:{slug}}}.",
                 done.when, [rv.h, merged.h, done.h]),
        ]
    if ctx.helper:
        _helper(b, ctx, (ctx.start, add_bdays(actual, -b.rng.randint(1, 3))))
    return truth


# ----- slipping stories -------------------------------------------------------------------------


def _finish_after(ctx: EpicCtx, earliest: date, needed: int, rng: Any) -> date:
    """Delivery date: after `needed` business days from `earliest`, and at least a week late."""
    actual = max(add_bdays(earliest, needed), add_bdays(ctx.due, rng.randint(5, 8)))
    return min(actual, ctx.end)


def blocked_review(b: Builder, ctx: EpicCtx) -> Truth:
    """A PR waits on another team's review for 7-10 business days; dependent work stalls; slips."""
    win = ctx.window()
    n = len(win)
    opened_day = win[int(n * b.rng.uniform(0.38, 0.48))]
    team, ext = ctx.external["team"], ctx.external["reviewer"]
    truth = Truth("blocked_review", ctx.due, ctx.due)
    _intro(b, ctx, truth)

    pre = _tickets(b, ctx, _n(b, ctx.start, add_bdays(opened_day, -4)), ctx.owner,
                   ctx.created, "o")
    _work(b, ctx, pre, (ctx.start, add_bdays(opened_day, -4)))
    key = _tickets(b, ctx, 1, ctx.owner, ctx.created, "key")[0]
    deps = _tickets(b, ctx, b.rng.randint(2, 3), ctx.owner, ctx.created, "dep")
    post = _tickets(b, ctx, b.rng.randint(1, 2), ctx.owner, ctx.created, "post")
    b.tickets[key].points = 5

    b.change(key, at(add_bdays(opened_day, -3), 10, 5), "status", "In Progress")
    pr = b.open_pr(f"{key}.pr", key, ctx.repos[0], ctx.owner, at(opened_day, 14, 10))
    pr.body = f"Needs sign-off from the {team} team before merge."
    req = b.pr_event(pr, at(opened_day, 14, 12), "pr_review_requested", ctx.owner, reviewer=ext)
    b.change(key, at(opened_day, 14, 13), "status", "In Review")
    wait = b.rng.randint(7, 10)
    changes_day = add_bdays(opened_day, wait)
    rv1 = b.pr_event(pr, at(changes_day, 11, 30), "pr_reviewed", ext, state="changes_requested")
    b.change(key, at(changes_day, 11, 45), "status", "In Progress")
    ci = b.pr_event(pr, at(changes_day, 16, 5), "ci_failed", b.ci_actor, check="integration-tests")
    rereq_day = add_bdays(changes_day, 1)
    b.pr_event(pr, at(rereq_day, 14, 0), "pr_review_requested", ctx.owner, reviewer=ext)
    b.change(key, at(rereq_day, 14, 2), "status", "In Review")
    approve_day = add_bdays(rereq_day, b.rng.randint(2, 3))
    rv2 = b.pr_event(pr, at(approve_day, 16, 0), "pr_reviewed", ext, state="approved")
    merge_day = add_bdays(approve_day, 1)
    merged = b.pr_event(pr, at(merge_day, 10, 0), "pr_merged", ctx.owner)
    b.change(key, at(merge_day, 10, 4), "status", "Done")
    b.work.append((ctx.owner, key, add_bdays(opened_day, -3), opened_day))
    b.spans[key] = (add_bdays(opened_day, -3), merge_day)

    # Dependent work starts, then sits idle until the change lands.
    for i, dep in enumerate(deps):
        b.change(dep, at(add_bdays(opened_day, 1 + i), 10, 20 + 10 * i), "status", "In Progress")
    rest = deps + post
    needed = sum(max(1, (b.tickets[s].points or 1) // 2) for s in rest) + 1
    truth.actual = _finish_after(ctx, merge_day, needed, b.rng)
    _work(b, ctx, rest, (add_bdays(merge_day, 1), truth.actual), set_in_progress=False)
    if ctx.helper:
        _helper(b, ctx, (ctx.start, add_bdays(ctx.due, -b.rng.randint(2, 5))))

    dep_keys = " and ".join(f"{{t:{d}}}" for d in deps)
    m0 = b.msg("eng", at(opened_day, 14, 16), ctx.owner,
               f"PR for {{t:{key}}} is up: {{pr:{pr.slug}}}. @{ext} could the {team} team take a look? We need your sign-off.")
    blocked = b.msg("eng", at(add_bdays(opened_day, 1), 10, 25), ctx.owner,
                    f"Blocked on the {team} team for {{t:{key}}}: still no review on {{pr:{pr.slug}}}.")
    b.msg("eng", at(add_bdays(opened_day, 1), 10, 41), ctx.tpm, "Want me to escalate to their EM?", root=blocked)
    b.msg("eng", at(add_bdays(opened_day, 1), 10, 52), ctx.owner, "Let's give it a day or two.", root=blocked)
    m3 = b.msg("eng", at(add_bdays(opened_day, 3), 15, 2), ctx.owner,
               f"Still waiting on {team}. {dep_keys} depend on it, so we can't proceed on those until it lands.",
               root=blocked)
    m4 = b.msg("eng", at(add_bdays(opened_day, 4), 9, 48), ctx.tpm,
               f"Escalated to the {team} EM, they're heads-down on {ctx.external['busy']}.", root=blocked)
    check_day = add_bdays(opened_day, 6)
    check = b.msg("eng", at(check_day, 11, 0), ctx.tpm,
                  f"@{ctx.owner} is {ctx.title} ({{t:{ctx.slug}}}) still on track for {ctx.due:%b %d}?")
    m6 = b.msg("eng", at(check_day, 11, 14), ctx.owner,
               f"Honestly not sure. We're waiting on the {team} team for {{t:{key}}}, and {len(deps)} tickets are "
               "stuck behind it.", root=check)
    b.msg("eng", at(add_bdays(changes_day, -1), 17, 5), ext,
          f"Sorry all, the {team} team is buried in {ctx.external['busy']}. Will review tomorrow.", root=blocked)
    m8 = b.msg("eng", at(changes_day, 11, 50), ctx.owner,
               f"{team.capitalize()} requested changes on {{pr:{pr.slug}}}. Reworking now.")
    _standups(b, ctx.owner, bdays(add_bdays(opened_day, 1), add_bdays(changes_day, -1)), [
        f"Blocked on the {team} team's review of {{t:{key}}}. Groundwork on {{t:{deps[0]}}} meanwhile.",
        f"Still waiting on {team} for {{t:{key}}}. {{t:{deps[0]}}} can't proceed without it.",
        f"No movement on the {team} review for {{t:{key}}} yet. Pinged {ext} again.",
    ])

    push_day = max(add_bdays(ctx.due, -3), add_bdays(merge_day, -2))
    if push_day < truth.actual:
        _push(b, ctx, truth, at(push_day, 15, 30), truth.actual,
              f"Heads up: {ctx.title} ({{t:{ctx.slug}}}) won't make {ctx.due:%b %d}. Moving the target to "
              f"{truth.actual:%b %d} because of the {team} review delay.")
    _ship(b, ctx, truth)

    truth.onset = blocked.when
    truth.evidence += [req.h, m0.h, blocked.h, m3.h, m4.h, m6.h, rv1.h, ci.h, m8.h, rv2.h, merged.h]
    truth.vars.update(team=team, reviewer=ext, ticket=f"{{t:{key}}}", pr=f"{{prk:{pr.slug}}}", deps=dep_keys)
    truth.var_times["deps"] = m3.when
    truth.facts += [
        Fact("waiting_on", f"{ctx.owner} is waiting on {ext} ({team} team) to review {{pr:{pr.slug}}} for {{t:{key}}}.",
             blocked.when, [req.h, blocked.h]),
        Fact("blocked", f"{dep_keys} can't proceed until {{t:{key}}} lands.", m3.when, [m3.h]),
        Fact("changed", f"The {team} team requested changes on {{pr:{pr.slug}}}.", rv1.when, [rv1.h, m8.h]),
        Fact("resolved", f"{{pr:{pr.slug}}} was approved and merged.", merged.when, [rv2.h, merged.h]),
    ]
    return truth


def scope_growth(b: Builder, ctx: EpicCtx) -> Truth:
    """Child tickets added mid-flight (25-50%); the date slips."""
    win = ctx.window()
    n = len(win)
    truth = Truth("scope_growth", ctx.due, ctx.due)
    _intro(b, ctx, truth)
    n0 = max(6, _n(b, ctx.start, ctx.due) + (_n(b, ctx.start, ctx.due) // 3 if ctx.helper else 0))
    n_own, n_help = _split(n0, 0.65) if ctx.helper else (n0, 0)
    base_end = add_bdays(ctx.due, -b.rng.randint(0, 2))
    own = _tickets(b, ctx, n_own, ctx.owner, ctx.created, "o")
    spans = _work(b, ctx, own, (ctx.start, base_end))
    helper_ = _tickets(b, ctx, n_help, ctx.helper, ctx.created + timedelta(minutes=20), "h") if n_help else []
    if helper_:
        spans += _work(b, ctx, helper_, (add_bdays(ctx.start, b.rng.randint(0, 3)), base_end))

    planned_day = win[int(n * b.rng.uniform(0.35, 0.48))]
    grow_day = _mature(ctx, spans, planned_day)
    batch1 = max(2, math.ceil(n0 * b.rng.uniform(0.25, 0.34)))
    if len(bdays(grow_day, ctx.due)) < 12:
        # Too late to wait for a mature history: grow earlier, by enough (>30%) for a severity-2 signal.
        grow_day, batch1 = planned_day, math.ceil(n0 * 0.34)
    batch2 = b.rng.choice([0, 1, 2]) if batch1 / n0 < 0.4 else 0
    a, c = ctx.titles[0], ctx.titles[1]
    thread = b.thread("eng", at(grow_day, 10, 30), ctx.tpm,
                      f"Product review outcome: {ctx.title} ({{t:{ctx.slug}}}) needs {a.lower()} and {c.lower()} before "
                      f"launch. @{ctx.owner} can you scope these?",
                      [(ctx.owner, "On it. That's a decent chunk of work, adding tickets now."),
                       (ctx.tpm, f"Thanks. Let's see how it affects the {ctx.due:%b %d} date.")])
    add_day = grow_day
    added: list[str] = []
    people = [ctx.owner] + ([ctx.helper] if ctx.helper else [])
    for i in range(batch1):
        slug = f"{ctx.slug}.add{i}"
        b.ticket(slug, ctx.slug, _title(ctx), people[i % len(people)], at(add_day, 11, 10 + 2 * i),
                 points=b.rng.choice([2, 3, 3, 5]))
        added.append(slug)
    m_added = b.msg("eng", at(add_day, 11, 20 + 2 * batch1), ctx.owner,
                    "Added " + ", ".join(f"{{t:{s}}}" for s in added) + " to the epic.")
    later: list[str] = []
    if batch2:
        day2 = add_bdays(add_day, b.rng.randint(4, 6))
        for i in range(batch2):
            slug = f"{ctx.slug}.late{i}"
            b.ticket(slug, ctx.slug, _title(ctx), people[i % len(people)], at(day2, 15, 20 + 2 * i),
                     points=b.rng.choice([2, 3]))
            later.append(slug)
        m_late = b.msg("eng", at(day2, 15, 30), ctx.owner,
                       "Also adding " + " and ".join(f"{{t:{s}}}" for s in later) + ", product asked for it as a late add.")
        truth.evidence.append(m_late.h)
        truth.facts.append(Fact("added", "Later " + " and ".join(f"{{t:{s}}}" for s in later) + " were also added.",
                                m_late.when, [m_late.h]))

    extra = added + later
    pace = n / max(1, sum(b.tickets[s].points or 1 for s in own + helper_))  # business days per point
    by_person: dict[str, list[str]] = {}
    for s in extra:
        by_person.setdefault(b.tickets[s].assignee, []).append(s)
    ends = []
    for person, slugs in by_person.items():
        days = max(len(slugs), round(sum(b.tickets[s].points or 1 for s in slugs) * pace * 0.8))
        ends.append((person, slugs, days))
    truth.actual = min(ctx.end, max(add_bdays(base_end, max(d for _, _, d in ends)), add_bdays(ctx.due, 4)))
    for person, slugs, days in ends:
        end = min(truth.actual, add_bdays(base_end, days))
        _work(b, ctx, slugs, (add_bdays(base_end, 1), end) if end > base_end else (base_end, truth.actual))

    behind_day = add_bdays(ctx.due, -b.rng.randint(5, 7))
    weeks = max(1, round(len(bdays(ctx.due, truth.actual)) / 5))
    behind = b.thread("eng", at(behind_day, 14, 0), ctx.owner,
                      f"{ctx.title} ({{t:{ctx.slug}}}) is tracking about {weeks} week{'s' if weeks > 1 else ''} behind "
                      "with the added scope.", [(ctx.tpm, "Understood. I'll take it to Monday's planning.")])
    push_day = add_bdays(ctx.due, -b.rng.randint(2, 4))
    _push(b, ctx, truth, at(push_day, 11, 0), truth.actual,
          f"Moving {ctx.title} ({{t:{ctx.slug}}}) target to {truth.actual:%b %d} to absorb the extra scope.")
    _ship(b, ctx, truth)

    created = [b.tickets[s].h for s in extra]
    truth.onset = thread[0].when
    truth.evidence += [thread[0].h, thread[1].h, m_added.h, behind[0].h] + created
    names = ", ".join(f"{{t:{s}}}" for s in added)
    truth.vars.update(added=names, count=str(len(added)), baseline=str(n0),
                      pct=str(round(100 * len(added) / n0)))
    truth.var_times.update(added=m_added.when, count=m_added.when, baseline=m_added.when, pct=m_added.when)
    if later:  # once the late add is known, labels count every added ticket
        truth.vars.update(added_all=", ".join(f"{{t:{s}}}" for s in extra), count_all=str(len(extra)),
                          pct_all=str(round(100 * len(extra) / n0)))
        truth.var_times.update(added_all=m_late.when, count_all=m_late.when, pct_all=m_late.when)
    truth.facts += [
        Fact("added", f"Product review added scope to {{t:{ctx.slug}}}: {names} ({len(added)} tickets on top of {n0}).",
             m_added.when, [thread[0].h, m_added.h] + [b.tickets[s].h for s in added]),
        Fact("behind", f"{ctx.owner} said {{t:{ctx.slug}}} is tracking about {weeks} week(s) behind with the added scope.",
             behind[0].when, [behind[0].h]),
    ]
    return truth


def due_date_churn(b: Builder, ctx: EpicCtx) -> Truth:
    """The due date is pushed more than once."""
    win = ctx.window()
    n = len(win)
    truth = Truth("due_date_churn", ctx.due, ctx.due)
    _intro(b, ctx, truth)
    slip = b.rng.randint(8, 14)
    truth.actual = min(ctx.end, add_bdays(ctx.due, slip))
    first = add_bdays(ctx.due, b.rng.randint(4, 6))
    own = _tickets(b, ctx, max(5, _n(b, ctx.start, truth.actual)), ctx.owner, ctx.created, "o")
    sched = _work(b, ctx, own, (ctx.start, truth.actual))
    if ctx.helper:
        _helper(b, ctx, (ctx.start, add_bdays(truth.actual, -b.rng.randint(2, 4))))

    hint_day = min(_mature(ctx, sched, win[int(n * b.rng.uniform(0.4, 0.5))]), add_bdays(ctx.due, -10))
    current = next((s for s, a, e in sched if a <= hint_day <= e), sched[len(sched) // 2][0])
    thing = b.rng.choice(["the data migration", "the third-party integration", "the edge cases in the API contract",
                          "the legacy code path", "the test environment setup"])
    hint = b.thread("eng", at(hint_day, 11, b.minute(0, 30)), ctx.owner,
                    f"{{t:{current}}} is taking longer than planned: {thing} turned out messier than expected.",
                    [(ctx.tpm, f"How much does that put the {ctx.due:%b %d} date at risk?"),
                     (ctx.owner, "Probably a few days. I'll know more by the end of the week.")])
    push1 = add_bdays(hint_day, b.rng.randint(3, 5))
    _push(b, ctx, truth, at(push1, 15, 30), first,
          f"Moving {ctx.title} ({{t:{ctx.slug}}}) to {first:%b %d}: {thing} needs more time.")
    push2 = max(add_bdays(push1, 3), add_bdays(first, -b.rng.randint(3, 5)))
    if push2 < truth.actual and truth.actual > first:
        reason = b.rng.choice(["QA found more issues than expected", "a dependency upgrade broke the build",
                               "review feedback needs another pass"])
        _push(b, ctx, truth, at(push2, 16, 0), truth.actual,
              f"Pushing {ctx.title} ({{t:{ctx.slug}}}) again, now {truth.actual:%b %d}: {reason}.")
    else:
        truth.actual = first
    _ship(b, ctx, truth)

    truth.onset = hint[0].when
    truth.evidence += [hint[0].h, hint[2].h]
    truth.vars.update(ticket=f"{{t:{current}}}", thing=thing)
    truth.facts.append(Fact("slow", f"{{t:{current}}} is taking longer than planned because {thing} turned out messier than "
                                    "expected.", hint[0].when, [hint[0].h]))
    return truth


def owner_overload(b: Builder, ctx: EpicCtx) -> Truth:
    """The owner carries too many in-progress tickets across epics and interrupts; slips."""
    win = ctx.window()
    n = len(win)
    truth = Truth("owner_overload", ctx.due, ctx.due)
    _intro(b, ctx, truth)
    over_day = win[int(n * b.rng.uniform(0.35, 0.45))]
    pre = _tickets(b, ctx, _n(b, ctx.start, add_bdays(over_day, -1)), ctx.owner,
                   ctx.created, "o")
    _work(b, ctx, pre, (ctx.start, add_bdays(over_day, -1)))
    post = _tickets(b, ctx, b.rng.randint(4, 5), ctx.owner, ctx.created, "p")
    truth.actual = min(ctx.end, add_bdays(ctx.due, b.rng.randint(5, 10)))
    # The first post ticket starts on over_day; the next two start early and then idle.
    sched = b.schedule(post, (over_day, truth.actual))
    for i, (slug, s, e) in enumerate(sched):
        if i in (1, 2):
            b.change(slug, at(add_bdays(over_day, 1), 10, 15 + 20 * i), "status", "In Progress")
        repo = _repo(b, ctx)
        b.work_ticket(slug, s, e, repo, reviewer=_reviewer(b, ctx, ctx.owner), set_in_progress=i not in (1, 2),
                      eng_channel="eng")
    if ctx.helper:
        _helper(b, ctx, (ctx.start, add_bdays(ctx.due, -b.rng.randint(1, 4))))

    interrupts = []
    titles = b.rng.sample(ctx.external["interrupts"].split("|"), 3)
    for i, title in enumerate(titles):
        slug = f"{ctx.slug}.int{i}"
        b.ticket(slug, None, title, ctx.owner, at(over_day, 9, 10 + 5 * i), reporter=ctx.tpm, issue_type="Task",
                 points=2)
        c = b.change(slug, at(over_day, 10, 0) + timedelta(minutes=40 * i), "status", "In Progress")
        done = add_bdays(over_day, 5 + 4 * i) if i < 2 else add_bdays(ctx.due, -3)
        if done < truth.actual:
            b.change(slug, at(done, 16, b.minute(0, 30)), "status", "Done")
        interrupts.append((slug, c))
    onset = None
    for when in sorted([c.when for _, c in interrupts] +
                       [ch.when for s, _, _ in sched[1:3] for ch in b.tickets[s].changes if ch.field == "status"]):
        if b.in_progress_count(ctx.owner, when) > 3:
            onset = when
            break
    assert onset is not None, "owner_overload never exceeded the in-progress limit"

    m1 = b.msg("eng", at(over_day, 12, 5), ctx.owner,
               f"Got pulled into {{t:{interrupts[0][0]}}} and {{t:{interrupts[1][0]}}} today, so {ctx.title} "
               f"({{t:{ctx.slug}}}) work will slow down a bit.")
    check = b.msg("eng", at(add_bdays(over_day, 2), 11, 30), ctx.tpm,
                  f"@{ctx.owner} how are you holding up? You have a lot in flight right now.")
    m3 = b.msg("eng", at(add_bdays(over_day, 2), 11, 50), ctx.owner,
               f"Spread thin: three interrupt tickets plus {{t:{post[0]}}}, {{t:{post[1]}}} and {{t:{post[2]}}} for "
               f"{ctx.title}. Doing my best.", root=check)
    ask = b.msg("eng", at(add_bdays(over_day, 3), 10, 0), ctx.tpm,
                f"Can anyone pick up {{t:{post[2]}}} from {ctx.owner}?")
    b.msg("eng", at(add_bdays(over_day, 3), 10, 25), _reviewer(b, ctx, ctx.owner), "I'm full this sprint, sorry.",
          root=ask)
    _standups(b, ctx.owner, bdays(add_bdays(over_day, 1), add_bdays(over_day, 7)), [
        "Mostly incident follow-ups again, little time for the epic.",
        f"Juggling {{t:{interrupts[2][0]}}} and {{t:{post[0]}}}.",
        f"Some progress on {{t:{post[0]}}}, then back to escalations.",
    ])
    status_day = add_bdays(ctx.due, -b.rng.randint(8, 10))
    day = add_bdays(over_day, 5)
    while day < add_bdays(status_day, -2):  # weekly: the load hasn't gone away
        weekly = b.thread("eng", at(day, 16, b.minute(0, 40)), ctx.tpm,
                          f"@{ctx.owner} any relief on the interrupt load? How is {ctx.title} ({{t:{ctx.slug}}}) doing?",
                          [(ctx.owner, b.rng.choice([
                              f"Not really, {{t:{interrupts[2][0]}}} is still on me. The epic is moving slowly.",
                              "Still juggling interrupts. Making some progress on the epic, slower than planned.",
                          ]))])
        truth.evidence += [weekly[0].h, weekly[1].h]
        day = add_bdays(day, 5)
    status = b.thread("eng", at(status_day, 10, 15), ctx.tpm,
                      f"Status check on {ctx.title} ({{t:{ctx.slug}}}): {ctx.due:%b %d} is two weeks out and several "
                      "tickets are still open. Where are we?",
                      [(ctx.owner, f"Still catching up after the incident work. {{t:{post[-1]}}} hasn't started.")])
    truth.evidence += [status[0].h, status[1].h]
    push_day = add_bdays(ctx.due, -b.rng.randint(2, 4))
    _push(b, ctx, truth, at(push_day, 15, 0), truth.actual,
          f"{ctx.title} ({{t:{ctx.slug}}}) moves to {truth.actual:%b %d}: {ctx.owner} has been covering incident "
          "follow-ups.")
    _ship(b, ctx, truth)

    truth.onset = onset
    truth.evidence += [c.h for _, c in interrupts] + [m1.h, m3.h, ask.h]
    truth.evidence += [ch.h for s, _, _ in sched[:3] for ch in b.tickets[s].changes
                       if ch.field == "status" and ch.to == "In Progress"]
    truth.vars.update(interrupts=", ".join(f"{{t:{s}}}" for s, _ in interrupts))
    truth.facts += [
        Fact("overload", f"{ctx.owner} has several tickets in progress at once, including interrupt work "
                         + ", ".join(f"{{t:{s}}}" for s, _ in interrupts) + ".", m1.when, [m1.h] + [c.h for _, c in interrupts]),
        Fact("asked", f"{ctx.tpm} asked for someone to take {{t:{post[2]}}}; nobody had capacity.", ask.when, [ask.h]),
    ]
    return truth


def vendor_dependency(b: Builder, ctx: EpicCtx) -> Truth:
    """Work waits on an external vendor, visible only in Slack; slips. Held out of all training data."""
    win = ctx.window()
    n = len(win)
    vendor, need = ctx.external["vendor"], ctx.external["need"]
    truth = Truth("vendor_dependency", ctx.due, ctx.due)
    _intro(b, ctx, truth)
    start_day = win[int(n * b.rng.uniform(0.35, 0.45))]
    pre = _tickets(b, ctx, _n(b, ctx.start, add_bdays(start_day, -1)), ctx.owner,
                   ctx.created, "o")
    _work(b, ctx, pre, (ctx.start, add_bdays(start_day, -1)))
    vt = f"{ctx.slug}.vendor"
    b.ticket(vt, ctx.slug, f"Integrate {vendor} API", ctx.owner, ctx.created + timedelta(minutes=30), points=5)
    deps = _tickets(b, ctx, 2, ctx.owner, ctx.created, "dep")
    side = _tickets(b, ctx, 1, ctx.owner, ctx.created, "side")
    post = _tickets(b, ctx, b.rng.randint(1, 2), ctx.owner, ctx.created, "post")

    c0 = b.change(vt, at(start_day, 10, 0), "status", "In Progress")
    for i, dep in enumerate(deps):
        b.change(dep, at(add_bdays(start_day, 2 + i), 10, 30), "status", "In Progress")
    resolved_day = add_bdays(start_day, b.rng.randint(8, 11))
    _work(b, ctx, side, (add_bdays(start_day, 1), add_bdays(start_day, 3)))
    b.work.append((ctx.owner, vt, start_day, resolved_day))
    vt_done = add_bdays(resolved_day, 2)
    pr = b.open_pr(f"{vt}.pr", vt, ctx.repos[0], ctx.owner, at(vt_done, 11, 0))
    reviewer = _reviewer(b, ctx, ctx.owner)
    b.pr_event(pr, at(vt_done, 11, 2), "pr_review_requested", ctx.owner, reviewer=reviewer)
    b.change(vt, at(vt_done, 11, 3), "status", "In Review")
    b.pr_event(pr, at(vt_done, 15, 0), "pr_reviewed", reviewer, state="approved")
    b.pr_event(pr, at(vt_done, 15, 40), "pr_merged", ctx.owner)
    b.change(vt, at(vt_done, 15, 44), "status", "Done")
    rest = deps + post
    needed = sum(max(1, (b.tickets[s].points or 1) // 2) for s in rest) + 1
    truth.actual = _finish_after(ctx, vt_done, needed, b.rng)
    _work(b, ctx, rest, (add_bdays(vt_done, 1), truth.actual), set_in_progress=False)
    if ctx.helper:
        _helper(b, ctx, (ctx.start, add_bdays(ctx.due, -b.rng.randint(1, 4))))

    m0 = b.msg("eng", at(start_day, 10, 30), ctx.owner, f"Requested {need} from {vendor} for {{t:{vt}}}.")
    wait = b.thread("eng", at(add_bdays(start_day, 2), 11, 15), ctx.owner,
                    f"Still waiting on {vendor} for {need}. Their support says early next week.",
                    [(ctx.tpm, f"Do we have an escalation contact at {vendor}?"),
                     (ctx.owner, "Asked our account manager to chase.")])
    m2 = b.msg("eng", at(add_bdays(start_day, 5), 14, 40), ctx.owner,
               f"{vendor} still hasn't sent {need}. Can't proceed on {{t:{vt}}} or {{t:{deps[0]}}} until it arrives.")
    m3 = b.thread("eng", at(add_bdays(start_day, 7), 10, 5), ctx.tpm, f"Any word from {vendor}?",
                  [(ctx.owner, "Nothing yet, chasing again today.")])
    m4 = b.msg("eng", at(resolved_day, 16, 10), ctx.owner, f"{vendor} finally sent {need}. Picking {{t:{vt}}} back up.")
    _standups(b, ctx.owner, bdays(add_bdays(start_day, 2), add_bdays(resolved_day, -1)), [
        f"Waiting on {vendor} for {need}. Small fixes meanwhile.",
        f"Still blocked by {vendor}; chased their support again.",
        f"No {need} from {vendor} yet.",
    ])
    push_day = add_bdays(ctx.due, -b.rng.randint(2, 4))
    if push_day < truth.actual:
        _push(b, ctx, truth, at(push_day, 15, 0), truth.actual,
              f"{ctx.title} ({{t:{ctx.slug}}}) moves to {truth.actual:%b %d}: we lost over a week waiting on {vendor}.")
    _ship(b, ctx, truth)

    truth.onset = wait[0].when
    truth.evidence += [c0.h, m0.h, wait[0].h, wait[1].h, m2.h, m3[0].h, m3[1].h, m4.h]
    truth.vars.update(vendor=vendor, need=need, ticket=f"{{t:{vt}}}", deps=f"{{t:{deps[0]}}}")
    truth.var_times["deps"] = m2.when
    truth.facts += [
        Fact("waiting_on", f"{ctx.owner} is waiting on {vendor} for {need} to continue {{t:{vt}}}.", wait[0].when,
             [m0.h, wait[0].h]),
        Fact("blocked", f"{{t:{vt}}} and {{t:{deps[0]}}} can't proceed until {vendor} delivers {need}.", m2.when, [m2.h]),
        Fact("resolved", f"{vendor} sent {need} and work on {{t:{vt}}} resumed.", m4.when, [m4.h]),
    ]
    return truth


def quiet_drift(b: Builder, ctx: EpicCtx) -> Truth:
    """Pace falls short of the plan with few explicit signals; slips."""
    n = len(ctx.window())
    truth = Truth("quiet_drift", ctx.due, ctx.due)
    _intro(b, ctx, truth)
    slip = max(5, round(n * b.rng.uniform(0.22, 0.35)))
    truth.actual = min(ctx.end, add_bdays(ctx.due, slip))
    own = _tickets(b, ctx, max(5, _n(b, ctx.start, truth.actual)), ctx.owner, ctx.created, "o")
    sched = _work(b, ctx, own, (ctx.start, truth.actual))
    spans = list(sched)
    if ctx.helper:
        spans += _helper(b, ctx, (add_bdays(ctx.start, b.rng.randint(0, 4)), truth.actual))

    # Visible once there's two weeks of history and three finished tickets behind the plan.
    earliest = add_bdays(ctx.start, 10)
    done_by = sorted(e for _, _, e in spans)
    third = add_bdays(done_by[2], 1) if len(done_by) >= 3 else earliest
    onset_day = next_bday(max(earliest, third))
    truth.onset = at(onset_day, 0, 0)
    if b.rng.random() < 0.6:
        hint_day = add_bdays(onset_day, b.rng.randint(3, 8))
        if hint_day < add_bdays(ctx.due, -3):
            h = b.thread("eng", at(hint_day, 15, 10), ctx.tpm,
                         f"Is {ctx.title} ({{t:{ctx.slug}}}) still looking ok for {ctx.due:%b %d}? Feels a bit slow.",
                         [(ctx.owner, "Should be ok, a few things took longer than estimated.")])
            truth.evidence += [h[0].h, h[1].h]
            truth.facts.append(Fact("slow", f"{ctx.tpm} asked whether {{t:{ctx.slug}}} is on track; {ctx.owner} said "
                                            "a few things took longer than estimated.", h[0].when, [h[0].h, h[1].h]))
    if b.rng.random() < 0.6:
        push_day = add_bdays(ctx.due, -b.rng.randint(1, 3))
        _push(b, ctx, truth, at(push_day, 16, 30), truth.actual,
              f"Re-planned {ctx.title} ({{t:{ctx.slug}}}): new target {truth.actual:%b %d}.")
    _ship(b, ctx, truth)
    truth.evidence += [b.tickets[ctx.slug].h] + _done_ids(b, [s for s, _, _ in spans])
    return truth


LIBRARY: dict[str, Callable[[Builder, EpicCtx], Truth]] = {
    "blocked_review": blocked_review,
    "scope_growth": scope_growth,
    "due_date_churn": due_date_churn,
    "owner_overload": owner_overload,
    "vendor_dependency": vendor_dependency,
    "quiet_drift": quiet_drift,
    "noisy_healthy": noisy_healthy,
    "late_scare": late_scare,
    "healthy": healthy,
}
assert set(LIBRARY) == set(STORIES)

