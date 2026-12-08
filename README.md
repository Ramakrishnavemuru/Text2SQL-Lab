![Text2SQL Lab — one question, two model passes, inspectable SQL](docs/assets/banner.svg)

# Text2SQL Lab

Compare Qwen2.5-1.5B-Instruct with its supplied LoRA adapter, inspect each SQL response and explicitly execute safe queries against a synthetic demo database.

**Qwen2.5 · PEFT · PyTorch · SQLGlot · FastAPI · React**

## Compare, validate, inspect

```mermaid
flowchart LR
  Prompt[Question and schema] --> Service[Serialized model service]
  Service --> Base[Base model with adapter disabled]
  Service --> LoRA[Same base with LoRA enabled]
  Base --> SQL[SQL cleanup and validation]
  LoRA --> SQL
  SQL --> Review[Side-by-side inspection]
  Review --> Execute[Explicit demo-only execution]
  Execute --> DB[(Read-only SQLite connection)]
```

Both passes use the same prompt, tokenizer and decoding settings. A lock serializes model access. Inference is lazy; the saved evaluation browser and demo SQL tools can be explored without loading the base model.

![Actual Text2SQL-Lab application](docs/assets/application.jpg)

*Actual saved evaluation browser. This screen displays supplied artifacts, not a fresh model benchmark.*

## Recorded evaluation

The supplied CSV contains **30 examples**. The percentages below were checked against its saved exact-match and parse-valid flags.

| Saved artifact measure | Base | With adapter |
| --- | ---: | ---: |
| Normalized exact match | 1/30 · 3.33% | 26/30 · 86.67% |
| Parse-valid SQL | 30/30 · 100% | 30/30 · 100% |

These are recorded artifact results. The training notebook, normalization implementation and an execution-accuracy benchmark were not supplied. The numbers do not establish generalization or correctness on unseen databases. [Evaluation details](docs/EVALUATION.md) separate recorded results from this portfolio verification.

## Local setup

Use **Python 3.11**, **Node 22.12+** and npm. Live generation also requires the Qwen base weights, downloaded from Hugging Face or available at a local model path. The included 70.5 MiB adapter is not a standalone model.

```bash
cd backend
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
cp .env.example .env
.venv/bin/python -m uvicorn app.main:app --env-file .env --host 127.0.0.1 --port 8000
```

In a second terminal, from the repository root:

```bash
cd frontend
npm ci
npm run dev -- --host 127.0.0.1
```

Open `http://127.0.0.1:5173`. API docs: `http://127.0.0.1:8000/docs`. Startup creates a synthetic SQLite database. Select a demo schema, compare model outputs, review syntax and references, then explicitly execute an allowed query.

<details>
<summary>Model and environment configuration</summary>

`TEXT2SQL_BASE_MODEL` defaults to `Qwen/Qwen2.5-1.5B-Instruct`. `TEXT2SQL_ADAPTER_PATH` can select a different adapter; use an absolute path and the exact matching base model.

`TEXT2SQL_DEVICE=auto|cpu|cuda` and `TEXT2SQL_QUANTIZATION=auto|4bit|none` control loading. Explicit 4-bit mode requires CUDA and a compatible separately installed `bitsandbytes`. CPU defaults to float16; float32 is configurable. `TEXT2SQL_MAX_NEW_TOKENS` defaults to 96. Large-model inference requires sufficient RAM or VRAM.

Query history is disabled unless `TEXT2SQL_SAVE_HISTORY=true`. The app reads environment variables directly; use `--env-file .env` or export them. See [backend/.env.example](backend/.env.example).

</details>

## SQL execution boundary

The validator checks a single SELECT-family statement with SQLGlot. Demo execution adds schema resolution with `EXPLAIN`, a read-only SQLite URI, an authorizer, a two-second progress deadline and a 100-row return limit. Arbitrary user schemas support generation; execution is limited to `schema_id: demo`. Syntax and schema validity do not prove semantic correctness.

`backend/app/services/` separates inference, saved evaluation, demo data and SQL policy. `text2sql_qlora_results/` retains the adapter, tokenizer, predictions and exported charts without changing their bytes.

[API reference](docs/API.md) · [Verification and dependency advisories](docs/VERIFICATION.md)

This is a local single-user workbench with no authentication or production database connector. The existing adapter model card is retained; no new project license has been assigned.
