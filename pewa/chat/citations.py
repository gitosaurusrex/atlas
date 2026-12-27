"""Code checks on chat answers (Ask ATLAS spec §10.1 and §10.3).

An answer is plain Markdown of at most 200 words in which every paragraph cites at least one
retrieved evidence id in brackets (`[evt_1a2b3c4d5e6f]`) or `[status]`. A decline is one sentence
starting "ATLAS doesn't have that" or "As of <date>, ATLAS doesn't know that yet", with no citations.
Ids that weren't retrieved are dropped and recorded; failing any rule sends the pipeline to its
fallback, so raw invalid output is never shown.
"""

import re
from dataclasses import dataclass, field
from datetime import datetime

STATUS = "status"
_CITE = re.compile(r"\[((?:evt|sig|asm)_[A-Za-z0-9]+|status)\]")
_ID = re.compile(r"\b(?:evt|sig|asm)_[A-Za-z0-9]+\b")
_THINK = re.compile(r"<think>.*?</think>", re.DOTALL)
DECLINE_NONE = "ATLAS doesn't have that"
_DECLINE_NONE = re.compile(r"^ATLAS (?:doesn't|does not) have that")
# "As of <date>, ATLAS doesn't know that yet", or the model's own wording of it
# ("... doesn't know when Payments shipped"); only that first sentence is kept.
_DECLINE_LATER = re.compile(r"^As of [^,]{4,40}, ATLAS (?:doesn't|does not) (?:yet )?know\b")
_ONLY_CITES = re.compile(r"^(?:\s*\[(?:(?:evt|sig|asm)_[A-Za-z0-9]+|status)\][.,;]?)+\s*$")


def normalise(text: str) -> str:
    """Strip any reasoning block and curly apostrophes, trim whitespace, and join a paragraph that
    holds only citations to the paragraph before it (small models often put them on their own line)."""
    text = _THINK.sub("", text)
    text = text.replace("\u2019", "'").replace("\u2018", "'").strip()
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    joined: list[str] = []
    for p in paragraphs:
        if joined and _ONLY_CITES.match(p):
            joined[-1] = f"{joined[-1]} {p}"
        else:
            joined.append(p)
    return "\n\n".join(joined)


def is_decline(text: str) -> str | None:
    """'none' (outside the data), 'later' (after the date) or None."""
    if _DECLINE_NONE.match(text):
        return "none"
    if _DECLINE_LATER.match(text):
        return "later"
    return None


def first_sentence(text: str) -> str:
    return re.split(r"(?<=[.!?])\s+", text.strip(), maxsplit=1)[0]


def word_count(text: str) -> int:
    return len(_CITE.sub("", text).split())


@dataclass
class Checked:
    ok: bool
    text: str  # the answer with unknown citations removed (only meaningful when ok)
    decline: str | None = None
    cited: list[str] = field(default_factory=list)  # every id cited, valid or not, in order
    invalid: list[str] = field(default_factory=list)  # cited but not retrieved, or after the date
    errors: list[str] = field(default_factory=list)


def check(raw: str, retrieved: dict[str, datetime], as_of: datetime, max_words: int = 200) -> Checked:
    """Validate an answer against the retrieved documents' ids and times."""
    text = normalise(raw)
    cited = _CITE.findall(text)
    # Bare ids outside brackets count as citations too, so they can't slip past the checks.
    bare = [m for m in _ID.findall(_CITE.sub("", text))]
    cited += bare
    invalid = [c for c in cited if c != STATUS and (c not in retrieved or retrieved[c] > as_of)]
    result = Checked(ok=False, text=text, cited=cited, invalid=invalid)
    if not text:
        result.errors.append("empty answer")
        return result
    result.decline = is_decline(text)
    if result.decline:
        # Only the decline sentence is shown: anything the model added after it is dropped unread,
        # so its citations and claims never reach the user.
        result.text = first_sentence(text)
        if _CITE.search(result.text) or _ID.search(result.text):
            result.errors.append("a decline must not cite evidence")
        result.ok = not result.errors
        return result

    if bare:
        result.errors.append("evidence ids must be in brackets")
    for c in set(invalid):
        text = text.replace(f"[{c}]", "")
    text = re.sub(r"[ \t]+([.,;:])", r"\1", re.sub(r"[ \t]{2,}", " ", text)).strip()
    result.text = text
    if word_count(text) > max_words:
        result.errors.append(f"answer is over {max_words} words")
    paragraphs = [p for p in re.split(r"\n\s*\n", text) if p.strip()]
    if not _CITE.search(text):
        result.errors.append("no valid citation")
    elif any(not _CITE.search(p) for p in paragraphs):
        result.errors.append("a paragraph has no valid citation")
    result.ok = not result.errors
    return result


def citation_ids(text: str) -> list[str]:
    return _CITE.findall(text)
