# autessa-synth

Part of the official [Autessa Python SDK](https://github.com/Autessa-Inc/autessa-python) for the Autessa enterprise AI agent platform. Needs an Autessa API key: [get a free developer key](https://builder.autessa.com/get-api-key), or see [which key each package needs](https://github.com/Autessa-Inc/autessa-python#keys).

Generate realistic synthetic data with Autessa, then use it as eval cases or as seed rows for local tests.

```python
from autessa.synth import Synth, to_seed

synth = Synth()                                     # reads AUTESSA_API_KEY
rows = synth.generate(description="Orders for a coffee shop", row_count=3).rows
print(to_seed(rows, table="Orders"))
```

## Quickstart

1. **Install:**

   ```bash
   pip install autessa-synth
   ```

2. **Set your key.** A developer key from [Get a free API key](https://builder.autessa.com/get-api-key) works ([which key for which package](https://github.com/Autessa-Inc/autessa-python/blob/main/README.md#keys)).

   ```bash
   export AUTESSA_API_KEY="<keyId>:<secret>"
   ```

   On Windows (PowerShell):

   ```powershell
   $env:AUTESSA_API_KEY = "<keyId>:<secret>"
   ```

3. **Make a few rows and turn them into eval cases:**

   ```python
   from autessa.synth import Synth, to_eval_cases

   synth = Synth()
   rows = synth.generate(description="Customer questions about orders, with the expected outcome", row_count=2).rows
   cases = to_eval_cases(rows, {"user": "question", "expected_outcome": "outcome"},
                         agent_instructions="Help customers with their orders.")
   for case in cases:
       print(case["turns"][0]["content"], "->", case["expected_outcome"])
   ```

   Output:

   ```
   Where is order A1? -> Gives the shipping status
   Can I cancel order B2? -> Cancels the order
   ```

   Each case goes straight to `Evals.grade(**case)` in `autessa-evals`.

## Reference

- `propose_schema(description, examples=None)`: suggested columns (`schema_.column_definitions`) and a table name.
- `generate(description=None, columns=None, row_count=None, examples=None)`: a few rows right away.
- `create_job(row_count=, description=None, columns=None, examples=None, name=None, table_id=None,
  create_table=None, target_type=None, write_mode=None, file_format=None)`: many rows in the background, into a
  table or a dataset file. `write_mode="REVIEW"` stops at `AWAITING_REVIEW`.
- `get_job`, `list_jobs`, `wait_for_job(job_id, stop_at_review=True)`.
- Review: `preview(job_id, batch_index=None)`, `exclude_rows(job_id, batch_id, row_indexes)`,
  `regenerate_batch(job_id, batch_id)`, `approve`, `discard`; also `append(job_id, n)` and `cancel`.
- `export(job_id, format=None)`: a download link for a dataset file; `download(url)` fetches it.
- `to_eval_cases(rows, mapping, agent_instructions=None)`: rows to grading cases. `mapping` names the columns for
  `user` (and `assistant`) or `turns`, plus `expected_outcome`, `external_id` and `agent_instructions`.
- `to_seed(rows, table=None)`: rows as plain values for a CDK test file's `seed:` block or `table(x).seed(*rows)`.
- `AsyncSynth`: the same, as coroutines.

A failed call raises `AutessaError` (or a subtype); an answer with errors raises `SynthError`.

## License

Apache License 2.0.
