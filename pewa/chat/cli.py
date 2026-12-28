"""CLI commands for Ask ATLAS chat: `chat-prepare`, `chat-index`, `ask`, `chat-eval`, `chat-eval-compare`.

Nothing from the optional `chat` dependency group is imported until a command runs, so the core
install keeps working without it.
"""

import json
from pathlib import Path

import typer
from rich.console import Console
from rich.markdown import Markdown

from pewa.config import get_settings
from pewa.db import make_engine, session_scope

console = Console()
err = Console(stderr=True, soft_wrap=True)


def _need_chat_group() -> None:
    try:
        import langgraph  # noqa: F401
        import sentence_transformers  # noqa: F401
    except ImportError:
        err.print("[red]Chat needs the optional chat dependencies:[/red] uv sync --group chat")
        raise typer.Exit(1) from None


def _db_path(project: str, db: Path | None) -> Path:
    return db or get_settings().pewa_db_path


def chat_prepare(
    project: str = typer.Option(..., help="Fixture project, e.g. atlas or scn-065."),
    db: Path = typer.Option(None, help="SQLite file to create (default: chat_data/<project>.db)."),
) -> None:
    """Create a database for a fixture project with weekly offline-responder runs, ready to index."""
    from pewa.chat import data

    path = data.prepare(project, db or Path("chat_data") / f"{project}.db")
    console.print(f"Prepared {project} in {path}")


def chat_index(
    project: str = typer.Option(None, help="Project name (defaults to PEWA_PROJECT)."),
    db: Path = typer.Option(None, help="SQLite file (defaults to PEWA_DB_PATH)."),
    runs_model: str = typer.Option(None, help="Only use stored runs from this model label for assessment documents."),
    out: Path = typer.Option(None, help="Index directory (defaults to PEWA_CHAT_INDEX_DIR)."),
) -> None:
    """Build the chat index for a project: documents, embeddings and a manifest."""
    _need_chat_group()
    from pewa.chat import documents
    from pewa.chat import index as index_mod

    project = project or get_settings().pewa_project
    with session_scope(make_engine(_db_path(project, db))) as session:
        docs = documents.build(session, project, runs_model)
    if not docs:
        err.print(f"[red]No data for '{project}'.[/red] Ingest it first.")
        raise typer.Exit(1)
    index = index_mod.build(project, docs, index_mod.shared_embedder())
    path = index_mod.save(index, out)
    console.print(f"Indexed {len(docs)} documents for {project} with {index.embed_model} in {path}")


def make_pipeline(session, project: str, llm_opt: str, index_dir: Path | None = None, runs_model: str | None = None):
    from pewa.chat import index as index_mod
    from pewa.chat.graph import ChatPipeline

    model = None
    if llm_opt == "local":
        from pewa.chat.model import LocalChatModel
        from pewa.local_llm import shared_model

        cfg = get_settings()
        if not (cfg.pewa_local_model_repo and cfg.pewa_local_model_file):
            err.print("[red]The local backend needs PEWA_LOCAL_MODEL_REPO and PEWA_LOCAL_MODEL_FILE[/red]")
            raise typer.Exit(1)
        model = LocalChatModel(local=shared_model(cfg))
    return ChatPipeline(session, index_mod.load(project, index_dir), index_mod.shared_embedder(), model,
                        runs_model=runs_model)


def ask(
    question: str = typer.Argument(..., help="The question, in quotes."),
    project: str = typer.Option(None, help="Project name (defaults to PEWA_PROJECT)."),
    as_of: str = typer.Option(..., "--as-of", help="Answer as of this date (end of day, UTC)."),
    llm_opt: str = typer.Option("local", "--llm", help="local (GGUF via llama.cpp) or dry-run (offline responder)."),
    epic: str = typer.Option(None, help="Limit retrieval to one epic key."),
    db: Path = typer.Option(None, help="SQLite file (defaults to PEWA_DB_PATH)."),
    show_evidence: bool = typer.Option(False, "--evidence", help="Also print the retrieved documents."),
) -> None:
    """Ask a question about a project as of a date. Answers cite ATLAS evidence ids, or decline."""
    _need_chat_group()
    from pewa.snapshot import parse_as_of

    if llm_opt not in ("local", "dry-run"):
        err.print("[red]--llm must be local or dry-run.[/red] Chat never calls Claude.")
        raise typer.Exit(1)
    project = project or get_settings().pewa_project
    with session_scope(make_engine(_db_path(project, db))) as session:
        try:
            pipe = make_pipeline(session, project, llm_opt)
        except FileNotFoundError as exc:
            err.print(f"[red]{exc}[/red]")
            raise typer.Exit(1) from None
        result = pipe.ask(question, parse_as_of(as_of), epic=epic)
    console.print(Markdown(result.answer))
    err.print(f"\n[dim]{result.outcome} · {len(result.docs)} documents retrieved · {result.total_ms / 1000:.1f} s"
              + (f" · dropped {', '.join(result.invalid)}" if result.invalid else "")
              + (f" · {'; '.join(result.errors)}" if result.errors else "") + "[/dim]")
    if show_evidence:
        for d in result.docs:
            err.print(f"[dim][{d.id}] {d.time:%Y-%m-%d} {d.text}[/dim]")


def chat_eval(
    questions: Path = typer.Option(Path("data/chat_eval/questions.jsonl"), help="Evaluation questions (JSONL)."),
    llm_opt: str = typer.Option("dry-run", "--llm", help="local or dry-run."),
    project: list[str] = typer.Option(None, help="Only these projects (repeatable)."),
    limit: int = typer.Option(0, help="Only the first N questions (0 = all)."),
    data_dir: Path = typer.Option(Path("chat_data"), help="Where prepared databases and indexes live."),
    nli: bool = typer.Option(True, help="Judge citation support with a local NLI model."),
    out: Path = typer.Option(Path("chat_eval_reports"), help="Directory for the report and raw results."),
    label: str = typer.Option("", help="Free-text label for the run."),
) -> None:
    """Run the chat evaluation set and write a Markdown report plus per-question results (JSONL)."""
    _need_chat_group()
    from pewa.chat import evaluate

    if llm_opt not in ("local", "dry-run"):
        err.print("[red]--llm must be local or dry-run.[/red]")
        raise typer.Exit(1)
    run = evaluate.run(questions, llm_opt, data_dir=data_dir, projects=project or None, limit=limit, nli=nli,
                       label=label, progress=lambda m: err.print(m))
    paths = evaluate.write(run, out)
    console.print(Markdown(evaluate.render(run)))
    console.print(f"Report: {', '.join(str(p) for p in paths)}")


def chat_eval_compare(
    run_a: Path = typer.Argument(..., help="Results JSON of the first run."),
    run_b: Path = typer.Argument(..., help="Results JSON of the second run."),
) -> None:
    """Compare two chat evaluation runs side by side."""
    from pewa.chat import evaluate

    a, b = (evaluate.EvalRun.from_json(json.loads(p.read_text())) for p in (run_a, run_b))
    console.print(Markdown(evaluate.render_compare(a, b)))


def register(app: typer.Typer) -> None:
    app.command("chat-prepare")(chat_prepare)
    app.command("chat-index")(chat_index)
    app.command("ask")(ask)
    app.command("chat-eval")(chat_eval)
    app.command("chat-eval-compare")(chat_eval_compare)
