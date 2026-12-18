# autessa-agents

Part of the official [Autessa Python SDK](https://github.com/Autessa-Inc/autessa-python) for the Autessa enterprise AI agent platform. Needs an Autessa API key: [get a free developer key](https://builder.autessa.com/get-api-key), or see [which key each package needs](https://github.com/Autessa-Inc/autessa-python#keys).

Talk to the agents you deployed on Autessa: start a conversation, send messages, attach files.

```python
from autessa.agents import Agents

agents = Agents()                                   # reads AUTESSA_API_KEY
first = agents.start("agt_7Qk2", "Where is order A1?")
print(first.reply)
print(agents.send(first.conversation_id, "When will it arrive?").reply)
```

## Quickstart

1. **Install:**

   ```bash
   pip install autessa-agents
   ```

2. **Set your key.** A developer key from [Get a free API key](https://builder.autessa.com/get-api-key) works. It acts as you, so it reaches only the agents you can open ([which key for which package](https://github.com/Autessa-Inc/autessa-python/blob/main/README.md#keys)).

   ```bash
   export AUTESSA_API_KEY="<keyId>:<secret>"
   ```

   On Windows (PowerShell):

   ```powershell
   $env:AUTESSA_API_KEY = "<keyId>:<secret>"
   ```

3. **Have a conversation:**

   ```python
   from autessa.agents import Agents

   agents = Agents()
   with agents.conversation("agt_7Qk2") as chat:
       print(chat.send("Where is order A1?").reply)
       print(chat.send("When will it arrive?").reply)
   ```

   Output:

   ```
   Order A1 shipped on Monday.
   It should arrive on Thursday.
   ```

## Reference

- `start(agent_id, message, external_id=None, metadata=None, attachments=None)`: opens a conversation and sends
  its first message. Returns an `AgentReply` with `conversation_id`, `reply` (the text) and `output` (every part).
- `send(conversation_id, message, attachments=None, prompt_variables=None, environment_variables=None, output_mode=None, agent_id=None)`: one turn. `agent_id`
  is needed only for a conversation this client didn't start.
- `get(conversation_id)`, `status(conversation_id)` (`IN_PROGRESS`, `CLOSED` or `NOT_FOUND`),
  `close(conversation_id)`, `revive(conversation_id)`.
- `create(agent_id)`: opens a conversation with no first message and returns its id.
- `upload_file(agent_id, path_or_bytes)`, `upload_image(...)`, `upload_audio(agent_id, wav, sample_rate=None)`:
  upload, then pass the result in `attachments=[...]`. Bytes need `file_name=` or `extension=`.
- `conversation(agent_id)`: a `Conversation` with `send`, `get`, `status`, `revive` and `close`; leaving a `with`
  block closes it.
- `AsyncAgents` and `AsyncConversation`: the same, as coroutines.

The agent's own firewall policy runs on Autessa on every turn. A failed call raises `AutessaError` (or a subtype);
a turn the agent answers with errors raises `AgentError`.

## License

Apache License 2.0.
