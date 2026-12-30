# autessa-sdk

Part of the official [Autessa Python SDK](https://github.com/Autessa-Inc/autessa-python) for the Autessa enterprise AI agent platform. Needs an Autessa API key: [get a free developer key](https://builder.autessa.com/get-api-key), or see [which key each package needs](https://github.com/Autessa-Inc/autessa-python#keys).

Every Autessa feature in one install, for developers who want more than one: the firewall, SecurePass redaction, RAG, messaging, phone, webinars, evals, approvals, bank accounts, Agent Cards, agents and synthetic data.

## Quickstart

1. **Install**

   ```bash
   pip install autessa-sdk
   ```

2. **Set your key.** Each feature takes the key the [Keys table](https://github.com/Autessa-Inc/autessa-python/blob/main/README.md#keys) names for it; a developer key from [Get a free API key](https://builder.autessa.com/get-api-key) covers the firewall, SecurePass, evals, synthetic data, messaging, approvals, RAG, agents and (made by a company admin) phone. Webinars takes a developer key or an API key with Webinars turned on, acting as someone with the Webinars permission. Agent Cards takes an API key with "Pay with Agent Cards".

   ```bash
   export AUTESSA_API_KEY="<keyId>:<secret>"
   ```

   On Windows (PowerShell):

   ```powershell
   $env:AUTESSA_API_KEY = "<keyId>:<secret>"
   ```

3. **Use two features together**

   ```python
   from autessa.sdk import AutessaClient, Firewall, Redact, stops

   client = AutessaClient()  # one connection pool for every feature
   firewall = Firewall(client=client, firewall_id="fw_...")  # or env AUTESSA_FIREWALL_ID
   verdict = firewall.check_input("support-chat-42", "Read me the last card number on file.")
   print("Firewall:", verdict.action, "stops:", stops(verdict))
   item = Redact(client=client).redact_file("call.wav", types=["CARD_NUMBER", "CARD_CVV"])
   print("Redacted:", [span.type for span in item.redactions])
   ```

   Output:

   ```
   Firewall: BLOCK stops: True
   Redacted: ['CARD_NUMBER', 'CARD_CVV']
   ```

   This is with `promptInjection` set to `BLOCK` in the agent's firewall config. A new config only records what it finds (`MONITOR`).

## What it exports

- The main classes of each feature at the top level, sync and async: `Firewall`, `Redact`, `Rag`, `Messaging`, `Phone`, `Webinars`, `Evals`, `Approvals`, `Bank`, `Payments`, `AutessaCards`, `Agents`, `Conversation` and `Synth` (and `AsyncFirewall` and so on), plus `AutessaClient`, the error classes, `decide`, `stops`, `fail_mode_applies`, `withheld_tool_names` and `verify_webhook`.
- Each feature's full API under its own name: `firewall`, `redact`, `rag`, `messaging`, `phone`, `webinars`, `evals`, `approvals`, `bank`, `cards`, `agents`, `synth` and `core`. For example `from autessa.sdk import redact`, or `from autessa.sdk.firewall import tool_definition`.

The classes are the same objects as in the single-feature packages, so code written against one works with the other. To give a feature a different key, give it its own client: `Rag(client=AutessaClient(tables_key))`.

## Single-feature packages

Install only what you use instead: [`autessa-firewall`](https://github.com/Autessa-Inc/autessa-python/tree/main/packages/autessa-firewall), [`autessa-redact`](https://github.com/Autessa-Inc/autessa-python/tree/main/packages/autessa-redact), [`autessa-rag`](https://github.com/Autessa-Inc/autessa-python/tree/main/packages/autessa-rag), [`autessa-messaging`](https://github.com/Autessa-Inc/autessa-python/tree/main/packages/autessa-messaging), [`autessa-phone`](https://github.com/Autessa-Inc/autessa-python/tree/main/packages/autessa-phone), [`autessa-webinars`](https://github.com/Autessa-Inc/autessa-python/tree/main/packages/autessa-webinars), [`autessa-evals`](https://github.com/Autessa-Inc/autessa-python/tree/main/packages/autessa-evals), [`autessa-approvals`](https://github.com/Autessa-Inc/autessa-python/tree/main/packages/autessa-approvals), [`autessa-bank`](https://github.com/Autessa-Inc/autessa-python/tree/main/packages/autessa-bank), [`autessa-cards`](https://github.com/Autessa-Inc/autessa-python/tree/main/packages/autessa-cards), [`autessa-agents`](https://github.com/Autessa-Inc/autessa-python/tree/main/packages/autessa-agents), [`autessa-synth`](https://github.com/Autessa-Inc/autessa-python/tree/main/packages/autessa-synth). To define and deploy a tenant in code, use the [Autessa CDK](https://github.com/Autessa-Inc/autessa-python/tree/main/packages/autessa-cdk).

## License

Apache License 2.0.
