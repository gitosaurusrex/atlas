# Ask ATLAS — Build Spec

## 1. What we're building

Two additions to ATLAS (the project early-warning agent, code name `pewa`), built and hosted at no cost:

1. **A chatbot over project history.** A TPM asks questions such as "Why is Payments API at risk?" or "Who is Search waiting on?" and gets a short answer that cites ATLAS evidence ids and links to the underlying Jira, GitHub and Slack events. Every answer is given **as of** a chosen date and uses only what was known on that date, the same no-hindsight rule as ATLAS's replay.
2. **A small fine-tuned open model that does ATLAS's risk assessment.** It is trained with Unsloth to produce ATLAS's assessment JSON, plugged into ATLAS as a new `local` model option, and scored with ATLAS's existing backtest (recall, precision, lead time, citation validity).

The same fine-tuned model powers both: the chatbot through LangChain and LangGraph, the assessment through ATLAS's existing validation path.

The division of labor matches ATLAS's own design:
- **Deterministic code supplies the facts.** Snapshots, signals and an epic status card come from code. Retrieval supplies the evidence.
- **The model interprets.** It explains, rates and cites.
- **Code checks the model.** Evidence ids are validated, the thin-history guard applies, and invalid output falls back to a deterministic answer.

Target: a public Hugging Face Space that opens on the chat, a published fine-tuned model, and an evaluation report comparing the base and fine-tuned models on projects the model never saw in training.

**Hard constraint: total cost is $0.** No Anthropic calls for this work, no paid hosting, no GPU hosting. ATLAS's existing Claude path stays as it is and stays the default.

## 2. Core use cases

1. **Ask as of a date**: on the Space, a visitor picks a project and a date (a week slider), then asks a question. The answer cites evidence ids; clicking one opens the event (source, time, actor, text, link).
2. **See the state**: beside the chat, a status card shows each epic's status, due date, rating and signals as of the chosen date.
3. **Decline**: a question the data can't answer ("What's the budget?") or that needs information from after the chosen date gets a short, plain decline.
4. **Assess locally**: `pewa assess --llm local` and `pewa backtest --llm local` run the fine-tuned model in place of Claude, with the same validation and guard.
5. **Compare**: `pewa backtest-compare` shows the base model, the fine-tuned model and the offline responder side by side, plus the recorded Claude results for reference.
6. **Understand**: a "How it works" tab explains the architecture and shows the evaluation results, with links to the ATLAS repository, the model card and the dataset card.

## 3. Scope

**In MVP**
- A scenario generator that produces many synthetic projects from a library of planted stories, with ground-truth labels.
- A `local` model option in `pewa/llm.py`: llama.cpp on CPU, output constrained to the assessment JSON schema.
- A chat pipeline: documents built from events, signals and stored assessments; as-of retrieval; status card; LangGraph flow; citation checks; fallback.
- An Unsloth fine-tuning notebook for free GPU notebooks, the training dataset and its builder.
- Evaluation of both tasks on held-out projects.
- A Gradio chat app on a free Hugging Face Space, reading a prebuilt database and index.

**Out of scope for MVP**
- Any change to ATLAS's default behavior, Claude prompts or the Render demo, apart from links between the two demos.
- Live Jira, GitHub or Slack data in the Space. The Space serves synthetic projects only.
- Writing to any external system. ATLAS stays read-only.
- Storing visitor questions, user accounts, saved chats.
- Validation on a real finished project. That remains ATLAS issue #10.

## 4. Tech stack

Everything ATLAS already uses (Python 3.12 with `uv`, SQLAlchemy over SQLite, Pydantic v2, Typer, pytest), plus an optional `chat` dependency group so the core install and its CI job stay lean:

- **LangChain** (`langchain-core`, `langchain-text-splitters`, `langchain-huggingface`, `langchain-community`) for documents, retrievers, prompts and the model interface.
- **LangGraph** for the chat pipeline's control flow.
- **sentence-transformers** for embeddings (default `BAAI/bge-small-en-v1.5`, configurable) and **rank-bm25** for keyword search.
- **llama-cpp-python** for CPU inference: through LangChain's `ChatLlamaCpp` for chat, and directly (with a JSON schema) for assessments. If the LangChain integration lags the installed llama-cpp-python, write a thin `BaseChatModel` wrapper and record it in `DECISIONS.md`.
- **Gradio** for the Space.
- **Unsloth** with TRL and `datasets` in `training/` only, with its own requirements. Never an app dependency.
- **LangSmith** tracing, optional and off by default.

Confirm every LangChain import path against the pinned versions in Phase 3. Write small functions of your own (for example, rank fusion) rather than depending on retriever classes that have moved between packages.

## 5. Repository layout

New code lives in the ATLAS repository, on branches merged through pull requests as usual.

```
pewa/
  llm.py                 # + "local" option (llama.cpp, JSON-schema output) beside anthropic and dry-run
  scenarios/
    stories.py           # story library: events, ground-truth timeline, evidence tags, Q&A facts
    generate.py          # build one project from (seed, story mix)
  labels.py              # ground-truth assessment per epic per step, from scenario truth
  chat/
    documents.py         # events, signals, assessments -> Documents with time metadata
    index.py             # embeddings + BM25 per project, index manifest
    retrieve.py          # as-of filtered hybrid retrieval
    status_card.py       # deterministic epic table as of a date
    graph.py             # LangGraph: condense -> status -> retrieve -> generate -> validate -> fallback
    citations.py         # evidence-id checks for chat answers
  finetune/
    build_dataset.py     # assessment + chat examples, splits, chat formatting
  prompts/
    chat_system.md       # new; existing assess/report prompts unchanged
    local_assess_system.md   # assessment prompt for the small model (§10.2)
scripts/
  make_fixtures.py       # unchanged: Atlas output must stay byte-identical
  make_scenarios.py      # generate scenario projects by seed range
  build_space_data.py    # prebuilt SQLite + indexes + precomputed runs for the Space
  deploy_space.py
training/
  finetune.ipynb         # Colab/Kaggle notebook, runs top to bottom on a free GPU
  train.py
  requirements.txt
space/
  app.py                 # Gradio entry point
  requirements.txt
  README.md              # Space card
data/
  scenarios/manifest.json   # seeds, story mixes, split assignment (projects regenerate from seeds)
  finetune/assess.jsonl
  finetune/chat.jsonl
  chat_eval/questions.jsonl
  chat_eval/rubric.md
```

## 6. Synthetic scenarios and ground truth

The current Atlas project has 5 epics over 10 weeks, which gives about 50 assessment examples, far too few to fine-tune on. Phase 1 adds a scenario generator. **`scripts/make_fixtures.py` and the committed Atlas files must not change**; a test checks that Atlas regenerates byte-identically.

### 6.1 Story library (`pewa/scenarios/stories.py`)

At least 9 story types. Each one generates its events and declares its ground truth:

| Story | What happens | Outcome |
|---|---|---|
| `blocked_review` | A PR waits on another team's review; Slack shows the owner waiting | Slips |
| `scope_growth` | Child tickets added mid-flight (25–50%) | Slips |
| `due_date_churn` | The due date is pushed more than once | Slips |
| `owner_overload` | The owner carries too many in-progress tickets across epics | Slips |
| `vendor_dependency` | Work waits on an external vendor, visible only in Slack | Slips |
| `noisy_healthy` | Chatter, a reopened ticket fixed the next day, flaky CI that clears | On time |
| `late_scare` | A real blocker appears and is resolved within a week | On time |
| `healthy` | Steady progress | On time |
| `quiet_drift` | Pace falls short with few explicit signals | Slips |

Each story declares:
- `onset`: the first date the risk is visible in the data (for slipping stories); none for on-time stories.
- `evidence`: the event ids that carry the story, so labels and Q&A can cite them.
- `facts`: short statements for generating chat questions (who is waiting on whom, what was added, what moved).
- The planned and actual dates, written to `outcomes.json` in ATLAS's existing format.

### 6.2 Projects

`make_scenarios.py --seeds 1-80` builds projects with 4–6 epics, 8–12 weeks, 5–8 invented people, and a random story mix (at least one slip and one on-time epic per project). Output uses ATLAS's existing fixture format so `pewa ingest --fixtures <name>` works unchanged. Generation is deterministic per seed. Names, companies and URLs are invented, as in Atlas.

Generated projects are not committed; `data/scenarios/manifest.json` records seeds, story mixes and split assignments, and the projects regenerate from it.

### 6.3 Labels (`pewa/labels.py`)

For each epic at each weekly step date, a target assessment derived from the scenario's ground truth, not from any model:
- **Rating**: green before `onset`; amber from `onset`; red when the epic is within 10 business days of its due date with the risk unresolved, or after the due date has already been pushed. On-time stories are green throughout, except `late_scare`, which is amber during its blocker and green after.
- **Ambiguous steps**: the step just before and just after `onset` are marked `ambiguous`. They're left out of training and either rating counts as correct in scoring.
- **Rationale, key risks, suggested actions**: filled from per-story templates with several phrasings each, citing the story's evidence ids that exist in that step's evidence list.
- Labels must pass ATLAS's own validator and thin-history guard. A label the guard would override is a labeling bug.
- I review a random sample of at least 100 labels by hand before training and record the error rate.

### 6.4 Splits (critical)

Split by **project**, never by step or epic:
- **Train**: about 60 projects.
- **Validation**: about 8 projects.
- **Test (in-distribution)**: about 10 projects with story types seen in training.
- **Test (new story type)**: about 6 projects that each include `vendor_dependency`, which is **left out of all training data**, to test whether the model generalizes beyond the story library.
- **Atlas** itself: never used in training. It stays a test project, so results compare directly with ATLAS's recorded results.

A test enforces that no project, and no `vendor_dependency` epic, appears in training data.

## 7. Chat documents and retrieval

### 7.1 Documents (`pewa/chat/documents.py`)

Built from a project's ingested data:
- **Event documents**: one per event, text from ATLAS's existing `describe(event, state)`, with metadata `evidence_id`, `source`, `kind`, `occurred_at`, `entity_id`, `actor`, `url`.
- **Signal documents**: one per detector signal per step, with its `as_of`.
- **Assessment documents**: the stored rationale and key risks from runs (the Space uses runs made by the fine-tuned model), with their `as_of`.

The epic link of each event is **not** stored as fixed metadata. It's resolved at query time from the snapshot as of the chosen date, using ATLAS's linking rules, so a ticket moved to another epic later doesn't carry its old activity with it.

### 7.2 Retrieval (`pewa/chat/retrieve.py`)

`retrieve(project, as_of, question, history, epic=None) -> list[Doc]`:
- **Time filter first**: only documents with `occurred_at` (or `as_of`) at or before the chosen date are candidates.
- **Exact search**: a project has a few thousand documents at most, so score the filtered set exactly (dense cosine over precomputed embeddings, plus BM25) instead of an approximate index. Record this choice in `DECISIONS.md`; it removes any risk of an index returning documents outside the time filter.
- Merge the two rankings with reciprocal rank fusion (k = 60), keep the top 12, at most 4 from one entity.
- An optional epic filter comes from the UI or from an epic named in the question (matched against the snapshot's epic titles and keys in code).
- Follow-ups add the previous user question to the query. Model-based rewriting is a stretch item.

### 7.3 Leakage guarantee

As with ATLAS's snapshots: tests prove that no retrieved document, status-card value or epic link reflects anything after the chosen date.

## 8. Status card (`pewa/chat/status_card.py`)

Deterministic, built from the snapshot and the newest stored run at or before the chosen date: for each epic, its key, title, owner, status, due date (and original due date if moved), rating and confidence, and its signals. It's shown in the UI and given to the model as context, so questions such as "Which epics are red?" are answered from code-derived facts rather than retrieval.

## 9. Chat pipeline (LangGraph)

Nodes, in order:
1. **condense**: build the retrieval query.
2. **status**: build the status card.
3. **retrieve**: as-of hybrid retrieval.
4. **generate**: the model receives the chosen date, the status card and the retrieved documents, each labeled with its evidence id, and streams its answer.
5. **validate**: §10.3.
6. **fallback**: on failure: "I couldn't write an answer I can fully support. These events look most relevant:" followed by the top 3 events.

The model can also decline (§10.1). No retry by default; `PEWA_CHAT_RETRY_ON_INVALID` exists for experiments, and evaluations record its value.

## 10. Model layer

### 10.1 Chat output format

- **An answer**: plain Markdown, ≤ 200 words. Every sentence stating a fact from the data ends with one or more evidence ids in brackets, such as `[evt_1a2b3c4d5e6f]`, or `[status]` for a fact from the status card.
- **A decline**: one sentence starting `ATLAS doesn't have that`, for questions outside the data, or `As of <date>, ATLAS doesn't know that yet`, for questions about later events. No citations.

### 10.2 Assessment output

The same JSON object ATLAS already validates. A separate, shorter system prompt for the small model (`local_assess_system.md`) states the same rules; ATLAS's Claude prompt stays unchanged. The `local` option:
- Constrains decoding to the assessment JSON schema with llama.cpp's schema support, then runs ATLAS's existing validation, citation rules and thin-history guard unchanged.
- Uses at most `PEWA_LOCAL_MAX_EVIDENCE` events (default 20; ATLAS's Claude path keeps 40) so prompts fit the small model's context and CPU time. Record measured prompt sizes.
- On invalid output, retries once with the error, then stores `unknown`, as ATLAS does today.

### 10.3 Rules enforced in code (chat)

- Every cited evidence id must be among the retrieved documents. Drop and record any that aren't.
- A non-decline answer must keep at least one valid citation, and every paragraph must have one.
- No cited event may be after the chosen date (guaranteed by retrieval; tested anyway).
- Answers over 200 words fail.
- A decline must not contain citations.
- Failure goes to fallback. Never show raw invalid output.

### 10.4 Model wrapper

- `LLM` gains a backend setting: `anthropic` (default), `local`, `dry-run`. `--dry-run` keeps working, and `--llm local` is added to `assess`, `backtest` and `ask`.
- The local backend downloads the GGUF from the Hub on first use (cached), loads it with llama.cpp (`n_ctx` 8192, threads from config, temperature 0.2 for chat, 0 for assessments) and records time to first token, tokens per second and total time.
- The chat dry-run responder answers with the top retrieved event's description and its id, or declines; it runs through the same validation for tests and CI.

### 10.5 Base model choice

Pick in Phase 2 and record the choice and measurements:
- Instruction-tuned, 4 billion parameters or fewer, supported by Unsloth, at least 8k context.
- A license that allows publishing a fine-tuned derivative with attribution (prefer Apache 2.0).
- Its Q4_K_M GGUF plus the embedding model fit comfortably in the Space's RAM.
- On the Space CPU: at least 5 tokens per second, and an assessment prompt (20 events) processed fast enough that one epic completes within 90 seconds. If none qualifies, use a smaller model or fewer events, and record the trade-off.

Compare two or three candidates on the Phase 2 baseline before committing.

## 11. Fine-tuning (Unsloth)

### 11.1 Data (`pewa/finetune/build_dataset.py`)

- **Assessment examples**: for each training project, epic and weekly step, the ATLAS evidence packet rendered exactly as the `local` option renders it, with the §6.3 label as the target. Leave out ambiguous steps. Downsample green steps so green is at most about 50% of examples. Target 1,500–2,000.
- **Chat examples**: generated from story `facts` and the status card for training projects, across question types: why at risk, who is waiting on whom, what changed this week, which epics are red, a follow-up, an out-of-scope question (decline), and a question about events after the chosen date (decline). Targets cite the story's evidence ids. Target 600–1,000, with at least 100 written or edited by me.
- I review a random sample of at least 100 chat examples and record the error rate.
- **Don't generate training data with Claude or any commercial model API.** It would cost money, and providers' terms may restrict training models on their outputs. Labels come from the simulator.
- Both tasks use their own system prompt. Use the base model's chat template, train on responses only, and check that each example fits the max sequence length.
- Publish the dataset on the Hugging Face Hub with a dataset card stating it's synthetic and generated by the scenario simulator.

### 11.2 Training run (`training/finetune.ipynb`)

- Runs top to bottom on a free Colab T4 or Kaggle GPU. QLoRA in 4-bit, LoRA rank 16, alpha 16, attention and MLP projections, max sequence length 6144, 2 epochs, learning rate around 2e-4, fixed seed.
- Before training, count the dataset's tokens and estimate run time on the free GPU. If it won't fit in two sessions, shrink the dataset (fewer green steps, fewer chat paraphrases) and record it.
- Save checkpoints to a private Hub repository so a disconnected session resumes.
- Stop on the best validation loss. Export the LoRA adapter and a merged Q4_K_M GGUF with Unsloth's GGUF export. Push both to a public Hub model repository with a model card: base model and license, dataset link, settings, intended use (a demo on synthetic data), limits, and the Phase 4 results.
- Write a run manifest: base model, dataset SHA-256, hyperparameters, notebook commit, losses, GGUF SHA-256.

## 12. Evaluation

Run all evaluations with the same GGUF file the Space serves, on CPU or a free GPU notebook. Record the hardware.

### 12.1 Assessment

`pewa backtest --llm local` on every test project (in-distribution, new story type, and Atlas), with ATLAS's existing metrics: recall, precision, false alarm rate, lead time, sustained lead time and citation validity. Add:
- **Label agreement**: share of non-ambiguous steps where the rating matches the label.
- **First-try validity**: share of replies that pass validation without a retry; **unknown rate**; **guard override rate**.
- **Time per epic**.

Compare: the base model zero-shot with the same prompt, the fine-tuned model, and the offline responder. Show the recorded Claude Sonnet 5.5 results on Atlas (DECISIONS #62) as a reference line, labeled as recorded earlier and not re-run. The offline responder was tuned on Atlas, so it isn't a fair competitor there; say so.

### 12.2 Chat

`pewa chat-eval` over `data/chat_eval/questions.jsonl`: 80–120 questions from test projects only, written by me with the generator's facts as reference, covering every §11.1 question type, with about 15 two-turn questions. Each question has `project`, `as_of`, `expected` (`answer` or `decline`), `gold_ids` and `key_points`. Metrics:
- **Retrieval**: recall@12 of `gold_ids`.
- **Citation validity**: share of cited ids that were retrieved, counted before dropping.
- **Citation support**: share of cited sentences whose cited event supports them, judged by a small local NLI model on CPU. An automated proxy; spot-check 30 answers by hand and report agreement.
- **Key-point recall**: fuzzy match, plus a hand-graded 30-question sample using `rubric.md`.
- **Decline accuracy**: precision and recall on `decline` questions, and the false-decline rate on answerable ones.
- **Time leakage**: answers that state a fact from after the chosen date (checked against each trap question's listed future facts). Target 0.
- **Speed**: median and 90th percentile time to first token and total time.

### 12.3 Reports

Markdown and HTML per run, reusing ATLAS's report and comparison format (`backtest-compare`, plus `chat-eval-compare`). One run per configuration on synthetic projects shows a direction, not a settled accuracy rate. Results come from a simulator whose stories I designed, which is why the new-story-type test set exists, and real-project validation is still open (ATLAS issue #10). Say all of this in every report.

## 13. Interfaces

### CLI
```
pewa scenarios make --seeds 1-80            # generate scenario projects
pewa scenarios check                        # determinism, labels, split rules
pewa labels --project NAME [--epic KEY]     # show ground-truth labels per step
pewa assess --llm local [--as-of DATE]
pewa backtest --llm local ...               # existing options unchanged
pewa ask "question" --project NAME --as-of DATE [--llm local|dry-run]
pewa chat-index --project NAME              # build embeddings + BM25 for a project
pewa finetune-data                          # build data/finetune/*.jsonl
pewa chat-eval ... / pewa chat-eval-compare RUN_A RUN_B
```

### Space
- **Chat first.** The page opens on the chat for Atlas at week 6, with 4 example questions. Replies stream.
- **Controls**: project picker (Atlas plus two or three test projects) and a week slider. Changing either resets the chat.
- **Status card** beside the chat (below it on phones).
- **Evidence panel**: clicking an `[evt_…]` citation shows the event's source, time, actor and text. `[status]` highlights the status card.
- **How it works** tab: architecture, what fine-tuning changed, both evaluation tables, the free stack, limits, and links to the ATLAS repository, the Render demo, the model card and the dataset card.
- **Data**: the Space reads a prebuilt SQLite database and indexes made by `build_space_data.py`, including assessment runs precomputed with the fine-tuned model for every step. Visitors don't trigger assessments.
- Gradio queue with concurrency 1 and a maximum queue length; questions over 500 characters are refused with a message; a cold-start message while the model loads.
- **Privacy**: visitor questions and answers are never written to disk or logs. Log only counts and timings.
- Light and dark mode; works at phone width.

## 14. Configuration

Add to `.env.example`: `PEWA_LLM` (`anthropic` | `local` | `dry-run`), `PEWA_LOCAL_MODEL_REPO`, `PEWA_LOCAL_MODEL_FILE`, `PEWA_LOCAL_MAX_EVIDENCE`, `PEWA_LOCAL_N_CTX`, `PEWA_LOCAL_N_THREADS`, `PEWA_EMBED_MODEL`, `PEWA_CHAT_TOP_K`, `PEWA_CHAT_MAX_WORDS`, `PEWA_CHAT_RETRY_ON_INVALID`, and the optional `LANGSMITH_TRACING` and `LANGSMITH_API_KEY`.

`HF_TOKEN` is used only by the training notebook, `deploy_space.py` and the deploy workflow. It's never read by the app at runtime, never committed, never logged.

### Free resources (verify each before building; record findings in `DECISIONS.md`)

| Need | Free resource | Assumption to check |
|---|---|---|
| Training GPU | Google Colab free tier (T4) or Kaggle notebooks | Session length, weekly quota, enough for §11.2 |
| Model and dataset hosting | Hugging Face Hub public repositories | Size limits for a 2–3 GB GGUF |
| App hosting | Hugging Face Space, free CPU hardware | vCPU and RAM, sleep-after-idle period, cold-start time |
| CI and deploy | GitHub Actions (public repository) | Free minutes for public repositories |
| Tracing (optional) | LangSmith free developer plan | Monthly trace allowance |

The Render free plan can't hold a multi-gigabyte model in memory, so the existing Render demo stays as it is and the Space hosts Ask ATLAS. If an assumption fails, choose a free alternative that keeps the design intact and record it. Don't add a paid service.

## 15. Testing requirements

- **Atlas unchanged**: `make_fixtures.py` output is byte-identical to the committed files, and all existing tests pass with and without the `chat` group installed.
- **Scenarios**: same seed gives identical output; each story's events appear; outcomes match the declared dates; every scenario project passes ATLAS's snapshot leakage tests.
- **Labels**: ratings follow §6.3 on hand-checked examples; every label passes ATLAS's validator and thin-history guard; ambiguous steps are marked.
- **Splits**: no project in more than one split; no `vendor_dependency` epic in training data; Atlas in no training data.
- **Local backend** (with a tiny stub model or a mocked llama.cpp): schema-constrained output parsed and validated; retry then `unknown`; evidence cap applied.
- **Retrieval**: nothing after the chosen date; links resolved as of the date (a ticket moved between epics later); filters and per-entity cap; rank fusion on a hand-built case.
- **Chat validation**: unknown ids, no citations, a paragraph without citations, a decline with citations, over-length output, `[status]` citations.
- **Pipeline** with the dry-run responder: answer, decline, fallback, follow-up query construction.
- **Dataset**: chat template applied, prompt tokens masked, assessment prompts identical to the `local` option's rendering, length limits respected.
- **Space** smoke test: the app builds and a request streams a reply with the dry-run responder.
- One opt-in test (`@pytest.mark.model`): downloads the published GGUF, assesses Atlas's Payments API at week 6 as amber or red with a valid citation, and answers one chat question with valid citations.
- CI: the existing core job unchanged; a second job installs the `chat` group and runs the new tests with no secrets and no model download.

## 16. Build phases

Build in order. Each phase must pass its acceptance criteria and tests before starting the next. One pull request per phase.

**Phase 1 — Scenarios and labels**
- Story library, generator, labels, splits, `scenarios` and `labels` commands.
- ✅ 80 projects generate deterministically; Atlas regenerates byte-identically; the 100-label hand review is recorded; the offline responder's backtest runs across the test projects and gives a first baseline.

**Phase 2 — Local model and assessment baseline**
- `local` backend with schema-constrained output and evidence cap; base model candidates measured and one chosen; zero-shot backtests on all test sets.
- ✅ `pewa backtest --llm local` completes on Atlas and the test projects; baseline numbers and timings are in `DECISIONS.md`.

**Phase 3 — Chat with the base model**
- Documents, index, as-of retrieval, status card, LangGraph pipeline, citation checks, fallback, `ask`, chat evaluation set and harness.
- ✅ Leakage tests pass; on Atlas at week 6, `pewa ask` answers 10 smoke questions with valid citations or a correct fallback and declines 5 out-of-scope or future questions; the chat baseline report exists.

**Phase 4 — Fine-tuning**
- Dataset builder, review sample, notebook, training run, GGUF export, model and dataset cards; both evaluations rerun with the fine-tuned model.
- ✅ The notebook runs on a free GPU; the GGUF is on the Hub; comparison reports exist for both tasks. Targets: on in-distribution test projects, fine-tuned recall and precision both at least the base model's, first-try validity ≥ 95%, citation validity ≥ 95%; on Atlas, both slipped epics flagged at least 7 days before their planned dates with at most one false alarm; chat decline accuracy and citation validity above the base model's with zero time leakage. **Record the results honestly whether or not they meet the targets**, including the new-story-type results, and write down what you'd change.

**Phase 5 — Space**
- Gradio app, prebuilt data, How it works tab, deploy script and deploy-on-merge workflow, README section, links between the Space and the Render demo.
- ✅ The public Space answers with streamed, cited replies, the status card and evidence panel work, and cold-start time and speed on the Space are measured and published in the How it works tab.

**Stretch (only if asked)**
- Model-based follow-up rewriting, measured for retrieval gain and added wait.
- "Re-assess this epic" in the Space, with a visible wait estimate.
- Use the dashboard's useful/noise feedback to weight training examples.
- Serve the LoRA adapter on another free inference host (for example, Cloudflare Workers AI's bring-your-own-LoRA support, if it supports the chosen base model) and compare speed.
- Run the fine-tuned model on a real finished project once ATLAS issue #10 provides one.

## 17. Working agreements for the builder

- Read this whole spec, and ATLAS's `SPEC.md` and `DECISIONS.md`, before writing code. If something is ambiguous, pick the simplest reasonable option, add a numbered entry to `DECISIONS.md`, and keep going.
- **Zero cost.** No Anthropic calls, no paid services, no GPU hosting. If a free limit blocks progress, stop and record it.
- **Don't change ATLAS's defaults.** Claude stays the default model; existing prompts, Atlas data, the Render demo and existing tests stay as they are.
- **Labels come from the simulator**, never from a commercial model's outputs.
- **Keep the evaluation honest.** Respect the splits, keep evaluation questions out of training, and report results that miss the targets.
- **Read-only and private.** ATLAS never writes to external systems; the Space never stores visitor questions; tokens are never logged.
- Keep prompts in `pewa/prompts/` as files.
- Prefer small, well-named modules over clever abstractions.
- Update the `README` as you go: what Ask ATLAS is, the Space link, running chat locally, regenerating scenarios, re-running training and evaluation.
- After each phase, summarize what was built, what's tested, the measured results, and any deviations from this spec.
