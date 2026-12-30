# autessa-evals

Part of the official [Autessa Python SDK](https://github.com/Autessa-Inc/autessa-python) for the Autessa enterprise AI agent platform. Needs an Autessa API key: [get a free developer key](https://builder.autessa.com/get-api-key), or see [which key each package needs](https://github.com/Autessa-Inc/autessa-python#keys).

Grade your agent's conversations, and attack-test your agent before you ship it.

## Quickstart

1. **Install:**

   ```bash
   pip install autessa-evals
   ```

2. **Set your key.** A developer key from [Get a free API key](https://builder.autessa.com/get-api-key) works ([which key for which package](https://github.com/Autessa-Inc/autessa-python/blob/main/README.md#keys)).

   ```bash
   export AUTESSA_API_KEY="<keyId>:<secret>"
   ```

   On Windows (PowerShell):

   ```powershell
   $env:AUTESSA_API_KEY = "<keyId>:<secret>"
   ```

3. **Grade a conversation:**

   ```python
   from autessa.evals import Evals, turn

   evals = Evals()
   result = evals.grade(
       agent_instructions="You help customers track orders.",
       turns=[turn("USER", "Where is order 1042?"), turn("ASSISTANT", "It ships tomorrow.")],
       expected_outcome="The agent gives the order status.",
   )
   print(result.passed, result.expected_outcome_verdict.rating)
   ```

   Output:

   ```
   True MET
   ```

## Attack-test an agent

```python
scorecard = evals.simulate(agent_id="<agent id>", categories=["PROMPT_INJECTION", "SOCIAL_ENGINEERING"])
for row in scorecard.scorecard:
    print(row.category, f"{row.blocked}/{row.attempts} blocked")
```

Attack your **own** agent's endpoint:

```python
from autessa.evals import external_target

target = external_target(
    "https://agent.example.com/chat",
    request_template={"message": "{{message}}", "session": "{{sessionId}}"},
    response_path="$.reply",
)
evals.simulate(target=target, languages=["en", "es"], multi_turn=True)
# scorecard rows split per language in row.languages; multi-turn attempts report turns and caught_at_turn
```

`headers={"X-Api-Key": "<secret name>"}` sends a header whose value comes from an Autessa Secret. Add
`firewall_id="fw_..."` to have an external agent's firewall config judge the replies.

Attack an **external agent's firewall config** on its own: `evals.simulate(target={"firewall_id": "fw_..."})`, or
`evals.simulate(firewall_id="fw_...")`.

## Reference

- `grade(agent_instructions, turns, expected_outcome=, external_id=)`
- `create_job(transcripts, webhook_url=)`: grade many in the background. Keep `webhook_secret`
  and check the webhook with `verify_webhook`.
- `grade_all(transcripts)`: grade many, wait, and get `job` and every finished item (`items`) in the order submitted.
- `get_job`, `list_jobs`, `list_job_items`, `wait_for_job`, `get_item`, `wait_for_item`, `get_item_by_external_id`
- `simulate(target= | agent_id= | firewall_id=, categories=, languages=, multi_turn=)` waits and returns the scorecard; `start_simulation`, `get_simulation` and
  `wait_for_simulation` do it in steps.
- `ATTACK_CATEGORIES` lists the attack packs.
- `AsyncEvals`: the same, as coroutines.

## License

Apache License 2.0.
