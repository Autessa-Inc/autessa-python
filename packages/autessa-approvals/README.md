# autessa-approvals

Part of the official [Autessa Python SDK](https://github.com/Autessa-Inc/autessa-python) for the Autessa enterprise AI agent platform. Needs an Autessa API key: [get a free developer key](https://builder.autessa.com/get-api-key), or see [which key each package needs](https://github.com/Autessa-Inc/autessa-python#keys).

Ask a person to approve an agent's action, then wait for their answer.

## Quickstart

1. **Install:**

   ```bash
   pip install autessa-approvals
   ```

2. **Set your key.** A developer key from [Get a free API key](https://builder.autessa.com/get-api-key) works ([which key for which package](https://github.com/Autessa-Inc/autessa-python/blob/main/README.md#keys)).

   ```bash
   export AUTESSA_API_KEY="<keyId>:<secret>"
   ```

   On Windows (PowerShell):

   ```powershell
   $env:AUTESSA_API_KEY = "<keyId>:<secret>"
   ```

3. **Ask and wait:**

   ```python
   from autessa.approvals import Approvals

   approvals = Approvals()
   ask = approvals.request("Refund $120 to order 1042?", approvers=["Supervisors"], timeout=900)
   decision = approvals.wait(ask.approval_id)
   print(decision.decision, "by", decision.by)
   ```

   Output (once a supervisor approves in Autessa):

   ```
   APPROVED by Dana Supervisor
   ```

## Reference

- `request(title, *, details=None, approvers=None, timeout=3600, session_id=None)`: returns `approval_id`.
  `approvers` are member emails or group names. The request expires after `timeout` seconds (the decision is then `EXPIRED`).
- `request_and_wait(title, *, details=None, approvers=None, timeout=3600, wait_timeout=None)`: both in one call.
  `wait_timeout` stops waiting before the request expires.
- `get(approval_id)`: the decision now: `PENDING`, `APPROVED`, `DENIED` or `EXPIRED`.
- `wait(approval_id, *, timeout=None, interval=2.0)`: wait for `APPROVED`, `DENIED` or `EXPIRED`.
  Here `timeout` is how long to wait: past it, `AutessaTimeoutError` is raised and the request stays open.
- `tools`: the agent tools on the same client (`approvals.tools.list()`, `approvals.tools.run(name, input)`), for other agent tools.
- `AsyncApprovals`: the same, as coroutines.

## License

Apache License 2.0.
