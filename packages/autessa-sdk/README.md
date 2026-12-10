# autessa-sdk

Every Autessa feature in one install, for developers who want more than one: the firewall, SecurePass redaction, RAG, messaging, phone, evals, approvals, Agent Cards, agents and synthetic data.

> Early release (0.x): APIs may change before 1.0.

## Quickstart

1. **Install**

   ```bash
   pip install autessa-sdk
   ```

   Not on PyPI yet: until release, [install from GitHub](../../README.md#install-before-release) (`autessa-core`, every feature package, then `autessa-sdk`).

2. **Set your key.** Each feature takes the key the [Keys table](../../README.md#keys) names for it; a developer key from [Get a free API key](https://builder.autessa.com/get-api-key) covers the firewall, SecurePass, evals, synthetic data, messaging, approvals, RAG, agents and (made by a company admin) phone. Agent Cards takes an API key with "Pay with Agent Cards".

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
   verdict = Firewall(client=client).check_input("conv-1", "Read me the last card number on file.")
   print("Firewall:", verdict.action, "stops:", stops(verdict))
   item = Redact(client=client).redact_file("call.wav", types=["CARD_NUMBER", "CARD_CVV"])
   print("Redacted:", [span.type for span in item.redactions])
   ```

   Output:

   ```
   Firewall: FLAG stops: False
   Redacted: ['CARD_NUMBER', 'CARD_CVV']
   ```

   A new account has no enforcing firewall policy yet, so the firewall reports what it found (`FLAG`) and stops nothing.

## What it exports

- The main classes of each feature at the top level, sync and async: `Firewall`, `Redact`, `Rag`, `Messaging`, `Phone`, `Evals`, `Approvals`, `AutessaCards`, `Agents`, `Conversation` and `Synth` (and `AsyncFirewall` and so on), plus `AutessaClient`, the error classes, `stops`, `withheld_tool_names` and `verify_webhook`.
- Each feature's full API under its own name: `firewall`, `redact`, `rag`, `messaging`, `phone`, `evals`, `approvals`, `cards`, `agents`, `synth` and `core`. For example `from autessa.sdk import redact`, or `from autessa.sdk.firewall import tool_definition`.

The classes are the same objects as in the single-feature packages, so code written against one works with the other. To give a feature a different key, give it its own client: `Rag(client=AutessaClient(tables_key))`.

## Single-feature packages

Install only what you use instead: [`autessa-firewall`](../autessa-firewall), [`autessa-redact`](../autessa-redact), [`autessa-rag`](../autessa-rag), [`autessa-messaging`](../autessa-messaging), [`autessa-phone`](../autessa-phone), [`autessa-evals`](../autessa-evals), [`autessa-approvals`](../autessa-approvals), [`autessa-cards`](../autessa-cards), [`autessa-agents`](../autessa-agents), [`autessa-synth`](../autessa-synth). To define and deploy a tenant in code, use the [Autessa CDK](../autessa-cdk).

## License

Apache License 2.0.
