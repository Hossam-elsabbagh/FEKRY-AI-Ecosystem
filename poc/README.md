# FEKRY desktop proof of concept

FEKRY takes a bounded text command, proposes a plan, validates permissions and approval, and executes against local SQLite or simulated Google providers. SQLite stores tasks, reminder details, preferences, pending revisions and action receipts. English, Egyptian Arabic, code-switching and typed Arabizi have scripted input patterns. Reminders persist as records.

```mermaid
flowchart LR
    T[Text] --> R[Normalize and route]
    R --> P[Proposed action plan]
    R --> C[Clarification]
    P --> G[Validate fields, scopes and approval]
    G --> L[SQLite transaction]
    G --> E[Durable dispatch claim]
    E --> M[Mock Gmail or Calendar]
    L --> S[Recorded result]
    M --> S
```

The entry point and tests use a temporary or local database. The mock has distinct attempted and dispatched call counters. Consequential writes require approval for the exact stored action ID, revision and payload. A revision clears approval. An uncertain dispatch remains recorded for reconciliation. A failure the connector can prove happened before dispatch can be retried explicitly. The ordered plan stops at a failed or blocked step and returns completed steps. A durable dependency blocks out-of-order execution.

## Windows setup and evaluation

From the repository root, with Python 3.11:

```powershell
python -m venv .venv
& ./.venv/Scripts/python.exe -m pip install -r poc/requirements.txt
./poc/run_poc.ps1 -Python ./.venv/Scripts/python.exe
& ./.venv/Scripts/python.exe -m pytest -q tests/poc
& ./.venv/Scripts/python.exe -m poc.report
```

The complete runner writes JSON, CSV, test output, JUnit and coverage XML to `poc/results`, and a routing latency figure to `poc/figures`. It runs the repository regression suite. The GitHub workflow publishes the same evidence without local model weights or Google credentials.

## Try a text workflow

```powershell
& ./.venv/Scripts/python.exe -m poc.poc submit 'add task review notes and then complete it'
& ./.venv/Scripts/python.exe -m poc.poc --offline run <first-action-id> <second-action-id>
& ./.venv/Scripts/python.exe -m poc.poc submit 'list tasks'
& ./.venv/Scripts/python.exe -m poc.poc run <list-action-id>
```

For a simulated email, pass `--mock-connected` before the subcommand on the execution call. Submit `send email to qa@example.invalid | Review | Example`, use `approve <action-id> 1` after reviewing the proposal, then run that ID. Add `--offline` to test the offline state. A date or time follow-up updates the stored action and requires fresh approval when applicable.

## Optional local model evaluation

```powershell
& ./.venv/Scripts/python.exe -m poc.evaluate_ai
& ./.venv/Scripts/python.exe -m poc.evaluate_ai --workspace D:/Fekery --speech --llm
```

The first command measures intent and entity extraction using the committed, scenario-grouped synthetic corpus. The second also requires the existing local Egyptian Casablanca download, pinned whisper.cpp models, llama.cpp executable and Qwen weights. `submit` can consult a locally produced, trusted classifier bundle or the local Qwen model using `--trusted-classifier` and `--local-llm-root` before the subcommand. Their output leads to clarification and cannot execute or approve an action.

See [results](reports/PoC_Results_Table.md), [limits](reports/Limitations_and_Next_Steps.md), and the [historical audit](audit/verification_report.md).
