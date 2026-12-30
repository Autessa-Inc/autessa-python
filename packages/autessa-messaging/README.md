# autessa-messaging

Part of the official [Autessa Python SDK](https://github.com/Autessa-Inc/autessa-python) for the Autessa enterprise AI agent platform. Needs an Autessa API key: [get a free developer key](https://builder.autessa.com/get-api-key), or see [which key each package needs](https://github.com/Autessa-Inc/autessa-python#keys).

Send SMS and email from your company's Autessa numbers and addresses.

## Quickstart

1. **Install:**

   ```bash
   pip install autessa-messaging
   ```

2. **Set your key.** A developer key from [Get a free API key](https://builder.autessa.com/get-api-key) works ([which key for which package](https://github.com/Autessa-Inc/autessa-python/blob/main/README.md#keys)).

   ```bash
   export AUTESSA_API_KEY="<keyId>:<secret>"
   ```

   On Windows (PowerShell):

   ```powershell
   $env:AUTESSA_API_KEY = "<keyId>:<secret>"
   ```

3. **Send a text:**

   ```python
   from autessa.messaging import Messaging

   messaging = Messaging()
   sent = messaging.send_sms(to="+15555550123", body="Your order has shipped.")
   print(sent)
   ```

   Output:

   ```
   {'messageId': 'msg_7Qk2', 'status': 'QUEUED'}
   ```

## Reference

- `send_sms(to, body, *, from_=None, session_id=None)`: `to` is an E.164 number.
- `send_email(to, subject, body, *, html=None, session_id=None)`: `to` is one address or a list.
- `tools`: the agent tools on the same client (`messaging.tools.list()`, `messaging.tools.run(name, input)`), for other agent tools.
- `AsyncMessaging`: the same, as coroutines.

`session_id` ties the message to a conversation. To have an external agent's firewall config apply, send it with
`firewall.run_autessa_tool(conversation_id, "send_sms", {"to": to, "body": body}, subject_id=...)` from `autessa-firewall`
instead.

If sending fails, you get `AgentToolError` with the reason. Messages go through your
company's message tools, so the same rules and logs apply as in Autessa.

## License

Apache License 2.0.
