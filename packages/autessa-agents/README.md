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

## Say who is using the agent

```python
reply = agents.start("agt_7Qk2", "Where is my order?", subject_id="customer-42")
```

`subject_id` is your own ID for the person, at most 200 characters. With it, they stay the same person in all their conversations with your agents: they can verify with the authenticator app they set up under this ID (`totp.enroll` in `autessa-firewall`), and wrong answers, lockouts and limits for each person count for them. Without it, each conversation counts by itself.

- **Only from your own server,** with an API key that isn't allowed on any website. Otherwise the call is refused (400). Take the ID from your own sign-in, never from the browser.
- **It can't change later in the conversation.** When the person changes, start a new one.
- **It isn't `external_id`.** That one only reaches the agent's tools, and doesn't tell Autessa who the person is.
- **Two of your apps that use the same ID** mean the same person.

## Reference

- `start(agent_id, message, subject_id=None, external_id=None, metadata=None, attachments=None)`: opens a conversation and sends
  its first message. Returns an `AgentReply` with `conversation_id`, `reply` (the text) and `output` (every part).
- `send(conversation_id, message, attachments=None, prompt_variables=None, environment_variables=None, output_mode=None, agent_id=None)`: one turn. `agent_id`
  is needed only for a conversation this client didn't start.
- `get(conversation_id)`, `status(conversation_id)` (`IN_PROGRESS`, `CLOSED` or `NOT_FOUND`),
  `close(conversation_id)`, `revive(conversation_id)`.
- `create(agent_id, subject_id=None)`: opens a conversation with no first message and returns its id.
- `upload_file(agent_id, path_or_bytes)`, `upload_image(...)`, `upload_audio(agent_id, wav, sample_rate=None)`:
  upload, then pass the result in `attachments=[...]`. Bytes need `file_name=` or `extension=`.
- `conversation(agent_id, subject_id=None)`: a `Conversation` with `send`, `get`, `status`, `revive` and `close`; leaving a `with`
  block closes it.
- `AsyncAgents` and `AsyncConversation`: the same, as coroutines.

The agent's own firewall runs on Autessa on every turn. A failed call raises `AutessaError` (or a subtype);
a turn the agent answers with errors raises `AgentError`.

## License

Apache License 2.0.
