"""`pewa scenarios ...` and `pewa labels` commands."""

import json
import random
import tempfile
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from pewa.config import REPO_ROOT, get_settings
from pewa.db import make_engine, session_scope
from pewa.labels import Label, label_project
from pewa.llm import LLM, timing_summary
from pewa.scenarios import evaluate as eval_mod
from pewa.scenarios.check import run_checks
from pewa.scenarios.generate import (MANIFEST, SPLITS, generate, load_manifest, manifest_entry, parse_seeds,
                                     write_manifest, write_project)

app = typer.Typer(help="Synthetic scenario projects with ground truth (Ask ATLAS).", no_args_is_help=True)
console = Console()
err = Console(stderr=True, soft_wrap=True)
RATING_STYLE = {"green": "green", "amber": "yellow", "red": "red", "done": "dim"}
DEFAULT_REPORT_DIR = REPO_ROOT / "backtest_reports"


def _entries(seeds: str | None, split: str | None) -> list[dict]:
    entries = load_manifest()
    if not entries:
        err.print(f"[red]No manifest at {MANIFEST}.[/red] Run `pewa scenarios make --seeds 1-80` first.")
        raise typer.Exit(1)
    if seeds:
        wanted = set(parse_seeds(seeds))
        entries = [e for e in entries if e["seed"] in wanted]
    if split:
        entries = [e for e in entries if e["split"] == split]
    return entries


@app.command()
def make(
    seeds: str = typer.Option("1-80", help="Seeds to generate, e.g. 1-80 or 1,5,9-12."),
    no_manifest: bool = typer.Option(False, "--no-manifest", help="Don't update data/scenarios/manifest.json."),
) -> None:
    """Generate scenario projects into the fixtures folder and record them in the manifest."""
    base = get_settings().pewa_fixtures_dir
    by_seed = {e["seed"]: e for e in load_manifest()}
    counts: dict[str, int] = {}
    for seed in parse_seeds(seeds):
        entry = manifest_entry(seed)
        write_project(generate(seed, entry["stories"], entry["split"]), base / entry["project"])
        by_seed[seed] = entry
        counts[entry["split"]] = counts.get(entry["split"], 0) + 1
    if not no_manifest:
        write_manifest(list(by_seed.values()))
    console.print(f"Generated {sum(counts.values())} projects in {base} ("
                  + ", ".join(f"{k}: {v}" for k, v in counts.items()) + ")")


@app.command()
def check(
    seeds: str | None = typer.Option(None, help="Only these seeds (default: every project in the manifest)."),
) -> None:
    """Check determinism, story evidence, outcomes, labels (validator + guard) and split rules."""
    entries = _entries(seeds, None)
    result = run_checks(entries, get_settings().pewa_fixtures_dir)
    console.print(f"{result.projects} projects, {result.labels} labels ({result.ambiguous} ambiguous): "
                  + ", ".join(f"{k} {v}" for k, v in sorted(result.by_rating.items())))
    for p in result.problems[:50]:
        err.print(f"[red]problem:[/red] {p}")
    if not result.ok:
        err.print(f"[red]{len(result.problems)} problem(s).[/red]")
        raise typer.Exit(1)
    console.print("[green]All checks passed.[/green]")


@app.command()
def backtest(
    split: str = typer.Option("test", help=f"Which split to replay: {', '.join(SPLITS)}."),
    seeds: str | None = typer.Option(None, help="Only these seeds."),
    llm_opt: str = typer.Option("dry-run", "--llm", help="dry-run (offline responder) or local (GGUF via llama.cpp). "
                                                          "Claude runs stay with `pewa backtest`."),
    out: Path = typer.Option(DEFAULT_REPORT_DIR, "--out", help="Directory for the Markdown summary."),
) -> None:
    """Backtest every project in a split and pool ATLAS's metrics, plus label agreement."""
    entries = _entries(seeds, split)
    if llm_opt not in ("dry-run", "local"):
        err.print("[red]--llm must be dry-run or local here.[/red] This command never calls Claude "
                  "(scenario runs would cost money); use `pewa backtest` for Claude.")
        raise typer.Exit(1)
    results = []
    timings: list[dict] = []

    def make_llm(s):
        llm = LLM(backend=llm_opt, session=s)
        llm.timings = timings  # pool timings across projects
        return llm

    with tempfile.TemporaryDirectory() as tmp:
        for e in entries:
            r = eval_mod.run_project(e["project"], make_llm, db_dir=Path(tmp), split=e["split"])
            results.append(r)
            err.print(f"  {e['project']}: recall {r.evaluation.recall}, precision {r.evaluation.precision}, "
                      f"label agreement {r.agree}/{r.compared}")
    pooled = eval_mod.pooled(results)
    who = "offline responder" if llm_opt == "dry-run" else LLM(backend="local").label
    table = Table(title=f"{split}: {len(results)} projects, {who}")
    table.add_column("metric")
    table.add_column("value")
    for k, v in pooled.items():
        if k != "per story":
            table.add_row(k, str(v))
    console.print(table)
    if timings:
        console.print(timing_summary(timings))
    md = eval_mod.render_markdown(f"Scenario backtest: {split}", who, {split: results})
    if timings:
        md += f"\n\nTiming: {timing_summary(timings)}.\n"
    out.mkdir(parents=True, exist_ok=True)
    slug = "dry-run" if llm_opt == "dry-run" else "local"
    path = out / f"scenarios-{split}-{slug}.md"
    path.write_text(md)
    console.print(f"Report: {path}")


def _labels_for(project: str, epic: str | None) -> list[Label]:
    base = get_settings().pewa_fixtures_dir
    with session_scope(make_engine(":memory:")) as session:
        eval_mod.ingest_fixture(session, project, base)
        return label_project(session, project, base / project, epic=epic)


def labels_command(
    project: str = typer.Option(..., help="Scenario project, e.g. scn-001."),
    epic: str | None = typer.Option(None, help="Only this epic key."),
    as_json: bool = typer.Option(False, "--json", help="Print the full label JSON."),
) -> None:
    """Show the ground-truth label for each epic at each weekly step."""
    labels = _labels_for(project, epic)
    if as_json:
        console.print_json(json.dumps([
            {"epic": l.epic_key, "story": l.story, "as_of": l.as_of.isoformat(), "rating": l.rating,
             "ambiguous": l.ambiguous, "label": l.output, "problems": l.problems} for l in labels]))
        return
    table = Table(title=f"Labels for {project}")
    for col in ("as of", "epic", "story", "rating", "rationale"):
        table.add_column(col)
    for l in labels:
        style = RATING_STYLE.get(l.rating, "")
        rating = f"[{style}]{l.rating}[/{style}]" + (" (ambiguous)" if l.ambiguous else "")
        table.add_row(f"{l.as_of:%Y-%m-%d}", l.epic_key, l.story, rating,
                      (l.output or {}).get("rationale", "") + (f" [red]{'; '.join(l.problems)}[/red]" if l.problems else ""))
    console.print(table)


@app.command("review-sample")
def review_sample(
    size: int = typer.Option(100, help="How many labels to sample."),
    split: str = typer.Option("train", help="Sample from this split."),
    seed: int = typer.Option(7, help="Sampling seed."),
    out: Path = typer.Option(REPO_ROOT / "data" / "scenarios" / "label_review.md", "--out"),
) -> None:
    """Write a random sample of labels, with the evidence they cite, for review by hand."""
    entries = _entries(None, split)
    pool: list[Label] = []
    for e in entries:
        pool += [l for l in _labels_for(e["project"], None) if l.usable and not l.ambiguous]
    rng = random.Random(seed)
    sample = sorted(rng.sample(pool, min(size, len(pool))), key=lambda l: (l.project, l.epic_key, l.as_of))
    lines = [f"# Label review sample ({len(sample)} of {len(pool)} non-ambiguous labels, split `{split}`, seed {seed})",
             "",
             "Mark each label `ok` or `wrong` (and why) in the Verdict line. A label is wrong when its rating, "
             "rationale, a key risk or a cited event doesn't match what the evidence showed on that date.",
             ""]
    for i, l in enumerate(sample, 1):
        out_ = l.output or {}
        by_id = {e.id: e for e in l.packet.evidence} if l.packet else {}
        lines += [f"## {i}. {l.project} {l.epic_key} as of {l.as_of:%Y-%m-%d} ({l.story})", "",
                  f"- Epic: {l.packet.epic.title if l.packet else ''}, due {l.packet.epic.due_date if l.packet else ''}"
                  f", {l.packet.business_days_left if l.packet else ''} business days left",
                  f"- **Label: {l.rating}** ({out_.get('confidence')}): {out_.get('rationale')}"]
        for r in out_.get("key_risks", []):
            lines.append(f"- Risk: {r['summary']}")
            for i_ in r["evidence_ids"]:
                ev = by_id.get(i_)
                lines.append(f"  - `{i_}` {ev.when if ev else ''} {ev.summary if ev else '(not in packet)'}")
        for a in out_.get("suggested_actions", []):
            lines.append(f"- Action: {a}")
        if l.packet and l.packet.signals:
            lines.append("- Signals: " + "; ".join(f"{s.type} ({s.severity})" for s in l.packet.signals))
        lines += ["- Verdict: ", ""]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines))
    console.print(f"Wrote {len(sample)} labels to {out}")
