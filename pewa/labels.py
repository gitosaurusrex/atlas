"""Ground-truth assessments per epic per weekly step, derived from scenario truth (Ask ATLAS §6.3).

Ratings come from the story's declared timeline, never from a model or a detector:
- green before `onset`; amber from `onset`;
- red when the epic is within 10 business days of its due date with the risk unresolved, or once
  its due date has already been pushed;
- on-time stories are green throughout, except `late_scare`, which is amber during its blocker.

The steps just before and just after `onset` (and, for late_scare, around the blocker's
resolution) are `ambiguous`: they're left out of training and either rating scores as correct.

Rationale, key risks and actions are filled from per-story templates that only use what was
known at the step, and cite the story's evidence ids that are in that step's evidence packet.
Every label must pass ATLAS's own validator and thin-history guard; one that doesn't is a bug.
"""

import hashlib
import json
import random
import re
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

from pewa import assess, snapshot
from pewa import signals as signals_mod
from pewa.config import Settings, get_settings
from pewa.schemas import status_category

DUE_SOON_BDAYS = 10
ON_TIME = ("healthy", "noisy_healthy", "late_scare")

# Signal types that carry each story, used only when none of the story's own evidence is in the packet.
STORY_SIGNALS = {
    "blocked_review": ("stale_review", "blocker_language", "stale_ticket"),
    "late_scare": ("stale_review", "blocker_language"),
    "scope_growth": ("scope_growth", "burn_gap"),
    "due_date_churn": ("due_date_pushed", "burn_gap"),
    "owner_overload": ("owner_overload", "stale_ticket"),
    "vendor_dependency": ("blocker_language", "stale_ticket"),
    "quiet_drift": ("burn_gap", "due_date_pushed"),
}


@dataclass
class Label:
    project: str
    epic_key: str
    story: str
    as_of: datetime
    rating: str
    ambiguous: bool
    output: dict[str, Any] | None = None  # the target assessment JSON (None for done epics)
    skipped: str | None = None  # "done": ATLAS doesn't assess finished epics
    problems: list[str] = field(default_factory=list)
    packet: assess.EpicPacket | None = None

    @property
    def usable(self) -> bool:
        return self.output is not None and not self.problems


# ----- text templates ---------------------------------------------------------------------------
# {placeholders}: title, key, owner, due, orig_due, days_left, since, done, total, open_points, plus the
# story's own vars (team, reviewer, ticket, pr, deps, added, count, pct, vendor, need, interrupts, thing).
# A template is used only when every placeholder in it was known at the step.

RATIONALE: dict[tuple[str, str], list[str]] = {
    ("blocked_review", "amber"): [
        "{pr} for {ticket} has waited on the {team} team's review since {since}, and dependent work is stalled "
        "behind it. With {days_left} business days left, the {due} date is at risk unless the review lands soon.",
        "{owner} has been blocked on a review from the {team} team ({reviewer}) for {ticket} since {since}. "
        "It's recoverable if the review happens this week, but the {due} date is at risk.",
        "{deps} can't proceed until {ticket} merges, and its PR has waited on the {team} team since {since}. "
        "That's a real risk to the {due} date.",
    ],
    ("blocked_review", "red"): [
        "The {team} team's review of {ticket} has held up {title} since {since}, and only {days_left} business "
        "days remain before {due}. The date is unlikely to hold without intervention.",
        "{title} has been stuck behind the {team} review of {ticket} since {since}, with dependent tickets idle "
        "and {days_left} business days to go. {due} is unlikely to hold.",
    ],
    ("scope_growth", "amber"): [
        "{count} tickets ({added}) were added to {title} after work started, about {pct}% more scope. With "
        "{days_left} business days left, the {due} date is at risk unless scope is cut or the date moves.",
        "Scope grew by about {pct}% mid-flight ({added}). The original plan for {due} likely can't absorb it "
        "without a trade-off.",
        "A product review on {since} asked for more scope in {title}. Unless something is cut, the {due} date "
        "is at risk.",
    ],
    ("scope_growth", "red"): [
        "{title} grew by about {pct}% mid-flight ({added}) and has {days_left} business days left before {due}. "
        "The date is unlikely to hold.",
        "With {count} tickets added after the start and {open_points} points still open, {title} is unlikely "
        "to make {due}.",
    ],
    ("due_date_churn", "amber"): [
        "{owner} reported on {since} that {ticket} is taking longer than planned because {thing} turned out messier "
        "than expected. That puts the {due} date at risk.",
        "{ticket} is running long ({thing} turned out harder than planned), which is a real risk to {due}.",
    ],
    ("due_date_churn", "red"): [
        "{ticket} has run long since {since} because {thing} turned out messier than expected, and only {days_left} "
        "business days remain before {due}. The date is unlikely to hold.",
    ],
    ("owner_overload", "amber"): [
        "{owner} has had more than three tickets in progress at once since {since}, including interrupt work "
        "({interrupts}). Progress on {title} is slowing, which puts the {due} date at risk.",
        "{owner} owns {title} but is spread across interrupts ({interrupts}) and several of the epic's own "
        "tickets at once. That's a real risk to {due}.",
    ],
    ("owner_overload", "red"): [
        "{owner} is still spread across interrupts ({interrupts}) and several {title} tickets, with only "
        "{days_left} business days left. The {due} date is unlikely to hold.",
    ],
    ("vendor_dependency", "amber"): [
        "{ticket} has been waiting on {vendor} for {need} since {since}, and the work can't proceed until it "
        "arrives. That's a real risk to the {due} date.",
        "{title} depends on {vendor} delivering {need}; {owner} has been waiting since {since}. The {due} date "
        "is at risk if it doesn't arrive this week.",
    ],
    ("vendor_dependency", "red"): [
        "{ticket} has waited on {vendor} for {need} since {since}, and only {days_left} business days remain "
        "before {due}. The date is unlikely to hold.",
    ],
    ("quiet_drift", "amber"): [
        "{title} is finishing work more slowly than its plan needs: {done} of {total} tickets are done with "
        "{days_left} business days left before {due}. There's no single blocker, but the pace puts the date at risk.",
        "No explicit blockers, but the pace on {title} ({done} of {total} tickets done, {open_points} points open) "
        "suggests {due} is at risk.",
    ],
    ("quiet_drift", "red"): [
        "At the current pace, {title} is unlikely to finish its {open_points} open points in the {days_left} "
        "business days left before {due}.",
    ],
    ("late_scare", "amber"): [
        "{pr} for {ticket} has waited on the {team} team's review since {since}. It's the one blocker so far; "
        "if it lands this week the {due} date should still hold.",
        "{owner} is blocked on the {team} team's review of {ticket} since {since}. Worth a nudge now, before it "
        "threatens {due}.",
    ],
}
# Used only when no story template fits, because the event that revealed a story fact (the reviewing team,
# the interrupt tickets, the date it started) is outside the packet. These state only what any packet shows.
FALLBACK: dict[tuple[str, str], str] = {
    ("blocked_review", "amber"): "{title} is waiting on another team's review, and dependent work is stalled behind "
                                 "it. With {days_left} business days left, the {due} date is at risk.",
    ("blocked_review", "red"): "{title} is held up waiting on another team's review, and only {days_left} business "
                               "days remain before {due}. The date is unlikely to hold without intervention.",
    ("scope_growth", "amber"): "Scope was added to {title} after work started. With {days_left} business days left, "
                               "the {due} date is at risk unless scope is cut or the date moves.",
    ("scope_growth", "red"): "Scope was added to {title} after work started, and {open_points} points are still open "
                             "with {days_left} business days left. {due} is unlikely to hold.",
    ("due_date_churn", "amber"): "{title} is running behind its plan, with {open_points} points open and {days_left} "
                                 "business days before {due}. The date is at risk.",
    ("due_date_churn", "red"): "{title} is running behind its plan, with {open_points} points open and only "
                               "{days_left} business days before {due}. The date is unlikely to hold.",
    ("owner_overload", "amber"): "{owner} owns {title} but is also carrying interrupt work, and progress on the epic "
                                 "is slowing. That's a real risk to {due}.",
    ("owner_overload", "red"): "{owner} is still split between interrupt work and {title}, with only {days_left} "
                               "business days left. The {due} date is unlikely to hold.",
    ("vendor_dependency", "amber"): "{title} is waiting on an outside vendor before the work can proceed. The {due} "
                                    "date is at risk if the delivery doesn't arrive this week.",
    ("vendor_dependency", "red"): "{title} is still waiting on an outside vendor, and only {days_left} business days "
                                  "remain before {due}. The date is unlikely to hold.",
}
# Tried in order when the story's push reason doesn't fit what the packet shows.
PUSH_REASON_FALLBACK = {
    "blocked_review": ["The {team} team's review of {ticket} held it up.", "It has been waiting on another team's review."],
    "scope_growth": ["Scope was added after work started."],
    "due_date_churn": ["{ticket} took longer than planned.", "More time was needed for {thing}.",
                       "The work has taken longer than planned."],
    "owner_overload": ["{owner} has been covering interrupt work."],
    "vendor_dependency": ["Work waited on {vendor} for {need}.", "It has been waiting on an outside vendor."],
}
# Story templates that don't need the start date, for when the event that revealed it is outside the packet.
NO_SINCE: dict[tuple[str, str], list[str]] = {
    ("blocked_review", "amber"): ["{ticket} is waiting on the {team} team's review, and dependent work is stalled "
                                  "behind it. With {days_left} business days left, the {due} date is at risk."],
    ("blocked_review", "red"): ["The {team} team's review of {ticket} is holding up {title}, and only {days_left} "
                                "business days remain before {due}. The date is unlikely to hold without intervention."],
    ("late_scare", "amber"): ["{ticket} is waiting on the {team} team's review. It's the one blocker so far; if it "
                              "lands this week the {due} date should still hold."],
    ("vendor_dependency", "amber"): ["{ticket} is waiting on {vendor} for {need}, and the work can't proceed until it "
                                     "arrives. That's a real risk to the {due} date."],
    ("vendor_dependency", "red"): ["{ticket} is still waiting on {vendor} for {need}, and only {days_left} business "
                                   "days remain before {due}. The date is unlikely to hold."],
}
RISK_NO_SINCE = {
    "blocked_review": "{ticket} is waiting on the {team} team's review",
    "late_scare": "{ticket} is waiting on the {team} team's review",
    "vendor_dependency": "{ticket} is waiting on {vendor} for {need}",
}
RISK_FALLBACK = {
    "blocked_review": "Work is waiting on another team's review",
    "late_scare": "Work is waiting on another team's review",
    "scope_growth": "Scope was added after work started",
    "due_date_churn": "Work is taking longer than planned",
    "owner_overload": "{owner} is splitting time between interrupts and the epic",
    "vendor_dependency": "Work is waiting on an outside vendor",
}
PUSHED = [
    "The due date has already moved from {orig_due} to {due}. {reason}",
    "{title} was re-planned from {orig_due} to {due}. {reason}",
]
PUSH_REASON = {
    "blocked_review": "The {team} team's review of {ticket} held it up from {since}.",
    "scope_growth": "About {pct}% more scope ({added}) was added after work started.",
    "due_date_churn": "{ticket} ran long because {thing} turned out messier than expected.",
    "owner_overload": "{owner} has been spread across interrupt work ({interrupts}).",
    "vendor_dependency": "Work waited on {vendor} for {need} from {since}.",
    "quiet_drift": "The pace fell short of the plan without a single blocker.",
}
GREEN = {
    "default": [
        "{title} is progressing steadily: {done} of {total} tickets done with {days_left} business days to {due}. "
        "Nothing threatens the date.",
        "No credible risk to {due}: {done} of {total} tickets are done and work is moving.",
    ],
    "not_started": [
        "Work on {title} has barely started, so there's no evidence of risk to {due} yet.",
    ],
    "noisy": [
        "Lots of activity on {title}, but nothing that threatens {due}: recent hiccups were fixed quickly.",
        "{title} looks busy, but the noise (quick fixes, flaky CI, design discussion) was resolved; {done} of "
        "{total} tickets are done and {due} looks fine.",
    ],
    "resolved": [
        "The {team} team approved and merged {pr}, so {ticket} is unblocked and {title} is back on pace for {due}.",
    ],
    # A strong detector signal on an epic that is fine: acknowledge it, say why it isn't a risk yet.
    "watch_early": [
        "The {signals} signal is worth watching, but with only {done} tickets done it's too early to read the "
        "pace as a risk to {due}.",
        "It's early for {title} ({done} of {total} tickets done), so the {signals} projection isn't reliable yet; "
        "no blocker threatens {due}.",
    ],
    "watch": [
        "The {signals} signal is worth watching, but there's no blocker on {title}: {done} of {total} tickets are "
        "done with {days_left} business days left before {due}.",
        "{title} shows a {signals} signal, which is worth a look, but nothing in the evidence points to a risk to "
        "{due} yet.",
    ],
}
SIGNAL_WORDS = {
    "burn_gap": "pace", "stale_ticket": "idle ticket", "stale_review": "slow review", "owner_overload": "owner load",
    "reopened": "reopened ticket", "ci_flaky": "flaky CI", "blocker_language": "blocker language",
    "scope_growth": "scope growth", "due_date_pushed": "due date",
}
RISK = {
    "blocked_review": ["{ticket} is waiting on the {team} team's review ({pr}) since {since}",
                       "PR {pr} has had no review from {reviewer} since {since}; {deps} wait on it"],
    "late_scare": ["{ticket} is waiting on the {team} team's review ({pr}) since {since}"],
    "scope_growth": ["{count} tickets added after the start (+{pct}%): {added}",
                     "Product review on {since} added scope to the epic"],
    "due_date_churn": ["{ticket} is taking longer than planned: {thing}"],
    "owner_overload": ["{owner} has more than three tickets in progress, including {interrupts}"],
    "vendor_dependency": ["{ticket} is waiting on {vendor} for {need} since {since}"],
    "quiet_drift": ["Pace is short of the plan: {done} of {total} tickets done, {open_points} points open"],
}
ACTIONS = {
    "blocked_review": ["Escalate the {ticket} review with the {team} team's lead and agree a review date.",
                       "Ask {owner} which dependent work can start before {ticket} merges.",
                       "Tell stakeholders the {due} date depends on the {team} review."],
    "late_scare": ["Nudge the {team} team's lead about the {ticket} review today."],
    "scope_growth": ["Review the added scope with product: cut, defer, or move the date explicitly.",
                     "Re-plan the remaining work against {due} with the added tickets included."],
    "due_date_churn": ["Ask {owner} for a re-estimate of the remaining work before agreeing another date.",
                       "Confirm the new date with stakeholders and what it depends on."],
    "owner_overload": ["Move interrupt work away from {owner} or pause it until the epic lands.",
                       "Rebalance {title} tickets to someone with capacity."],
    "vendor_dependency": ["Escalate with {vendor} through the account manager and get a delivery date for {need}.",
                          "Plan which work can proceed without {vendor}, and tell stakeholders about the dependency."],
    "quiet_drift": ["Re-plan the remaining work with {owner}: cut scope or add capacity.",
                    "Check with {owner} whether anything is slowing the work that isn't in the tracker."],
}

_FIELD = re.compile(r"\{(\w+)\}")


def _fits(template: str, values: dict[str, str]) -> bool:
    return all(name in values for name in _FIELD.findall(template))


def _pick(rng: random.Random, templates: list[str], values: dict[str, str]) -> str | None:
    usable = [t for t in templates if _fits(t, values)]
    return rng.choice(usable).format(**values) if usable else None


# ----- rating rules -----------------------------------------------------------------------------


def _parse(value: str | None) -> datetime | None:
    return datetime.fromisoformat(value) if value else None


def rating_for(truth: dict[str, Any], as_of: datetime, business_days_left: int | None) -> str:
    story = truth["story"]
    onset, resolved = _parse(truth.get("onset")), _parse(truth.get("resolved"))
    if story == "late_scare":
        return "amber" if onset and onset <= as_of and not (resolved and resolved <= as_of) else "green"
    if story in ON_TIME or onset is None or as_of < onset:
        return "green"
    pushed = any(_parse(p) <= as_of for p in truth.get("pushes", []))
    if pushed or (business_days_left is not None and business_days_left <= DUE_SOON_BDAYS):
        return "red"
    return "amber"


def ambiguous_steps(truth: dict[str, Any], steps: list[datetime]) -> set[datetime]:
    """The step just before and just after each transition (onset; late_scare's resolution)."""
    out: set[datetime] = set()
    for key in ("onset", "resolved"):
        moment = _parse(truth.get(key))
        if moment is None:
            continue
        before = [s for s in steps if s < moment]
        after = [s for s in steps if s >= moment]
        if before:
            out.add(before[-1])
        if after:
            out.add(after[0])
    return out


def step_dates(meta: dict[str, Any]) -> list[datetime]:
    """Weekly steps (end of day UTC) from the project's first day to its last."""
    from pewa.backtest import step_dates as steps

    return [snapshot.parse_as_of(d) for d in steps(date.fromisoformat(meta["start"]), date.fromisoformat(meta["end"]), 7)]


# ----- building labels --------------------------------------------------------------------------


def _values(truth: dict[str, Any], packet: assess.EpicPacket, as_of: datetime) -> dict[str, str]:
    onset = _parse(truth.get("onset"))
    epic = packet.epic
    ch = packet.children
    values = {
        "title": epic.title, "key": epic.key, "owner": epic.owner or "the owner",
        "due": epic.due_date or "the due date", "days_left": str(packet.business_days_left or 0),
        "done": str(ch["done"]), "total": str(ch["done"] + ch["in_progress"] + ch["todo"]),
        "open_points": str(ch["points_open"]),
    }
    if epic.original_due_date and epic.original_due_date != epic.due_date:
        values["orig_due"] = epic.original_due_date
    if onset and onset <= as_of:
        # A story fact is stated only once it is known, and only if the event that revealed it is in
        # the packet (when such an event exists): a label must not claim what its citations can't show.
        evidence_at: dict[datetime, set[str]] = {}
        for e in truth.get("evidence", []):
            evidence_at.setdefault(datetime.fromisoformat(e["at"]), set()).add(e["id"])

        def visible(known: datetime) -> bool:
            ids = evidence_at.get(known)
            return not ids or bool(ids & packet.evidence_ids)

        if visible(onset):
            values["since"] = f"{onset:%b %d}"
        text = "\n".join(e.summary for e in packet.evidence).lower()
        known_vars = {name: value for name, value in truth.get("vars", {}).items()
                      if (_parse(truth.get("var_times", {}).get(name)) or onset) <= as_of}
        for suffix in ("", "_all"):  # scope_growth: the count and share follow the ticket list they describe
            if f"added{suffix}" in known_vars and not _shown(known_vars[f"added{suffix}"], text):
                for name in ("added", "count", "pct", "baseline"):
                    known_vars.pop(f"{name}{suffix}", None)
        for name, value in known_vars.items():
            if name in NUMERIC_VARS or _shown(value, text):
                values[name] = value
            elif name in PARTIAL_VARS and (shown := [i for i in _items(value) if _shown(i, text)]):
                values[name] = ", ".join(shown) if name == "interrupts" else " and ".join(shown)
        for name in ("added", "count", "pct"):  # a later batch of added tickets is known and shown
            if f"{name}_all" in values:
                values[name] = values.pop(f"{name}_all")
    return values


NUMERIC_VARS = {"count", "pct", "baseline", "count_all", "pct_all"}


# Lists that still read correctly when only the items the packet shows are kept ("including ...", "... wait on it").
PARTIAL_VARS = {"interrupts", "deps"}


def _items(value: str) -> list[str]:
    return [i.strip() for i in re.split(r",| and ", value) if i.strip()]


def _shown(value: str, text: str) -> bool:
    """Whether the packet's evidence text shows a story fact: each listed item (ticket keys, a team, a PR)."""
    for item in _items(value):
        item = item.lower()
        repo, _, number = item.partition("#")
        if item not in text and not (number and f"{repo}/pull/{number}" in text):
            return False
    return True


def _rng(project: str, epic_key: str, as_of: datetime) -> random.Random:
    return random.Random(hashlib.sha256(f"{project}|{epic_key}|{as_of.isoformat()}".encode()).hexdigest())


def build_output(truth: dict[str, Any], packet: assess.EpicPacket, rating: str, as_of: datetime,
                 project: str) -> tuple[dict[str, Any], list[str]]:
    """The target assessment JSON for one epic at one step, and any problems building it."""
    story = truth["story"]
    rng = _rng(project, packet.epic.key, as_of)
    values = _values(truth, packet, as_of)
    problems: list[str] = []
    allowed = packet.evidence_ids

    if rating == "green":
        noise_known = any(f["kind"] == "noise" and _parse(f["known_from"]) <= as_of for f in truth.get("facts", []))
        resolved = _parse(truth.get("resolved"))
        if story == "late_scare" and resolved and resolved <= as_of:
            values.update({k: v for k, v in truth.get("vars", {}).items()})
            kind = "resolved"
        elif story == "noisy_healthy" and noise_known:
            kind = "noisy"
        elif packet.started_at is None or (packet.weeks_in_progress or 0) < 1:
            kind = "not_started"
        elif strong := [x for x in packet.signals if x.severity >= 2]:
            values["signals"] = " and ".join(dict.fromkeys(SIGNAL_WORDS.get(x.type, x.type) for x in strong))
            early = (packet.weeks_in_progress or 0) < 2 or packet.children["done"] < 3
            kind = "watch_early" if early else "watch"
        else:
            kind = "default"
        rationale = _pick(rng, GREEN[kind], values) or _pick(rng, GREEN["default"], values)
        return {
            "rating": "green",
            "confidence": round(rng.uniform(0.75, 0.88) if not packet.signals else rng.uniform(0.65, 0.78), 2),
            "rationale": rationale,
            "predicted_slip_days": 0,
            "key_risks": [],
            "suggested_actions": [],
        }, problems

    # Citations: the story's evidence known by now and present in the packet, strongest first.
    known = [e["id"] for e in truth["evidence"] if datetime.fromisoformat(e["at"]) <= as_of]
    cited = [i for i in dict.fromkeys(known) if i in allowed]
    if not cited:
        wanted = STORY_SIGNALS.get(story, ())
        cited = [i for s in sorted(packet.signals, key=lambda s: -s.severity) if s.type in wanted
                 for i in s.evidence if i in allowed]
        cited = list(dict.fromkeys(cited))
        if cited:
            problems.append("note: cited detector evidence (no story evidence in the packet)")
    if not cited:
        problems.append("no story evidence or matching signal evidence in the packet")

    pushed = "orig_due" in values and any(_parse(p) <= as_of for p in truth.get("pushes", []))
    if pushed:  # the due date move gets its own risk; keep the story's risk about the story
        push_times = [_parse(p) for p in truth.get("pushes", [])]
        # The Jira due-date change itself (the Slack note announcing it, 5 minutes later, says why and stays).
        changes = {e["id"] for e in truth["evidence"] if datetime.fromisoformat(e["at"]) in push_times}
        cited = [i for i in cited if i not in changes]
        if not cited:
            wanted = [t for t in STORY_SIGNALS.get(story, ()) if t != "due_date_pushed"]
            cited = list(dict.fromkeys(i for x in sorted(packet.signals, key=lambda x: -x.severity)
                                       if x.type in wanted for i in x.evidence if i in allowed))
    rationale = None
    if rating == "red" and packet.business_days_left == 0 and not pushed:
        rationale = (f"{values['title']} has reached its {values['due']} due date with {values['open_points']} "
                     "points still open, so the date has effectively slipped.")
    elif rating == "red" and pushed:
        reason = _pick(rng, [PUSH_REASON[story]], values) or next(
            (t.format(**values) for t in PUSH_REASON_FALLBACK.get(story, []) if _fits(t, values)), "")
        rationale = (_pick(rng, PUSHED, {**values, "reason": reason}) or "").strip()
    rationale = rationale or _pick(rng, RATIONALE.get((story, rating), []), values) \
        or _pick(rng, RATIONALE.get((story, "amber"), []), values) \
        or _pick(rng, NO_SINCE.get((story, rating), []), values) \
        or _pick(rng, NO_SINCE.get((story, "amber"), []), values) \
        or _pick(rng, [FALLBACK[(story, rating)]] if (story, rating) in FALLBACK else [], values)
    if not rationale:
        problems.append(f"no {rating} template fits the facts known at this step")
        rationale = ""

    risks = []
    summary = _pick(rng, RISK.get(story, []), values) or _pick(rng, [RISK_NO_SINCE.get(story, "")], values) \
        or _pick(rng, [RISK_FALLBACK.get(story, "")], values) or None
    if summary and cited:
        risks.append({"summary": summary, "evidence_ids": cited[:3]})
    pushes = [s for s in packet.signals if s.type == "due_date_pushed"]
    if pushed and pushes and story != "due_date_churn":
        ids = [i for i in pushes[0].evidence if i in allowed]
        if ids:
            risks.append({"summary": f"Due date already moved from {values['orig_due']} to {values['due']}",
                          "evidence_ids": ids[:2]})
    elif story == "due_date_churn" and pushed and pushes:
        ids = [i for i in pushes[0].evidence if i in allowed]
        if ids:
            risks.append({"summary": f"Due date pushed {len(ids)} time(s), now {values['due']} "
                                     f"(originally {values['orig_due']})", "evidence_ids": ids[:2]})
    if not risks and cited:
        risks.append({"summary": f"Risk to the {values['due']} date", "evidence_ids": cited[:3]})

    actions = [a for a in (ACTIONS.get(story, [])) if _fits(a, values)]
    rng.shuffle(actions)
    return {
        "rating": rating,
        "confidence": round(rng.uniform(0.6, 0.72) if rating == "amber" else rng.uniform(0.75, 0.88), 2),
        "rationale": rationale,
        "predicted_slip_days": None,
        "key_risks": risks,
        "suggested_actions": [a.format(**values) for a in actions[:2]],
    }, problems


def label_project(session: Session, project: str, fixture_dir: Path, cfg: Settings | None = None,
                  max_evidence: int | None = None, epic: str | None = None) -> list[Label]:
    """Labels for every epic at every weekly step of an ingested scenario project."""
    cfg = cfg or get_settings()
    max_evidence = max_evidence or cfg.pewa_local_max_evidence
    truth = json.loads((fixture_dir / "truth.json").read_text())
    meta = json.loads((fixture_dir / "meta.json").read_text())
    truths = {t["epic_key"]: t for t in truth["epics"]}
    steps = step_dates(meta)
    ambiguous = {k: ambiguous_steps(t, steps) for k, t in truths.items()}
    labels: list[Label] = []
    for as_of in steps:
        state = snapshot.build(session, project, as_of)
        detected = signals_mod.detect(state, cfg)
        for key, epic_state in state.epics.items():
            if epic and key != epic:
                continue
            t = truths[key]
            if status_category(epic_state.status) == "done":
                labels.append(Label(project, key, t["story"], as_of, "done", False, skipped="done"))
                continue
            packet = assess.build_packet(state, epic_state, detected.get(key, []), max_evidence)
            rating = rating_for(t, as_of, packet.business_days_left)
            output, problems = build_output(t, packet, rating, as_of, project)
            problems = [p for p in problems if not p.startswith("note:")] + check_label(output, packet, cfg)
            labels.append(Label(project, key, t["story"], as_of, rating, as_of in ambiguous[key], output,
                                problems=problems, packet=packet))
    return labels


def check_label(output: dict[str, Any], packet: assess.EpicPacket, cfg: Settings) -> list[str]:
    """Run ATLAS's own validator and thin-history guard on a label."""
    try:
        parsed, dropped = assess.validate(json.dumps(output), packet.evidence_ids)
    except assess.InvalidAssessment as exc:
        return [f"validator: {exc}"]
    problems = [f"validator dropped ids {dropped}"] if dropped else []
    if guard := assess.thin_history_guard(packet, parsed, cfg):
        problems.append(f"guard: {guard}")
    return problems

