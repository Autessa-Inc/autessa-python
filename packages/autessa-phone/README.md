# autessa-phone

Part of the official [Autessa Python SDK](https://github.com/Autessa-Inc/autessa-python) for the Autessa enterprise AI agent platform. Needs an Autessa API key: [get a free developer key](https://builder.autessa.com/get-api-key), or see [which key each package needs](https://github.com/Autessa-Inc/autessa-python#keys).

Give an Autessa agent, or your own agent, a phone number. Autessa handles the phone line and the
voice; your agent can be the brain.

## Quickstart

1. **Install:**

   ```bash
   pip install autessa-phone
   ```

2. **Set your key.** A developer key from [Get a free API key](https://builder.autessa.com/get-api-key) works when a company admin made it (you are one in the company you get when you sign up). Otherwise use an API key from Settings → API keys with the Phone numbers permission ([which key for which package](https://github.com/Autessa-Inc/autessa-python/blob/main/README.md#keys)).

   ```bash
   export AUTESSA_API_KEY="<keyId>:<secret>"
   ```

   On Windows (PowerShell):

   ```powershell
   $env:AUTESSA_API_KEY = "<keyId>:<secret>"
   ```

3. **Send a number's calls to your agent.** List the numbers your company already has, then route one
   to your agent's websocket:

   ```python
   from autessa.phone import Phone

   phone = Phone()
   for number in phone.list_numbers():
       print(number.number_id, number.phone_number)

   number = phone.connect_external_agent("num_01", "wss://agent.example.com/call", mode="TEXT", firewall_id="fw_...")
   print("Call", number.phone_number, "to reach your agent")
   ```

   Output:

   ```
   num_01 +14155550142
   Call +14155550142 to reach your agent
   ```

4. **No number yet? Buy one.** This costs money, so look first, then buy. Buying needs a key from a
   company admin:

   ```python
   found = phone.search_numbers(area_code="415", limit=3)
   number = phone.setup_assistant(external_agent={"url": "wss://agent.example.com/call", "mode": "TEXT"},
                                  area_code="415")   # buys the first available number and routes it
   ```

## Two modes for your own agent

| Mode | Autessa sends you | You send back |
|---|---|---|
| `TEXT` | What the caller said, as text (`prompt`). Autessa does speech to text, text to speech and turn-taking. | `text`, `transfer`, `hangup` |
| `AUDIO` | The caller's audio (`media`, mu-law 8 kHz, base64) and keypad digits (`dtmf`). | `media`, `clear`, `mark`, `transfer`, `hangup` |

Every call starts with a `start` message and ends with `stop`. `autessa.phone.protocol` parses and
builds these messages:

```python
from autessa.phone import protocol

msg = protocol.parse_message(raw)            # checks the event and its fields
if msg["event"] == "prompt":
    await ws.send_text(protocol.text("Your order ships tomorrow."))
```

### Refused transfers

A `transfer` to a number that is not on the company's or the number's transfer allow-list is
refused. Autessa sends `{"event": "error", "code": "TRANSFER_NOT_ALLOWED", "message": ...}` and the
call goes on; the connection stays open. Tell your agent so it can say so to the caller:

```python
msg = protocol.parse_message(raw)
refused = protocol.error_event(msg)          # an ErrorEvent, or None for other events
if refused and refused.transfer_not_allowed:
    await ws.send_text(protocol.text("I can't transfer you to that number. How else can I help?"))
```

Set `auth_secret_name` to the name of an Autessa Secret. Its value arrives in the `start`
message's `auth` field; check it with `protocol.check_auth(start, secret)`.

## Reference

- `setup_assistant(agent_id= | external_agent=, area_code=, country="US", voice=, greeting=)`: buy and route a number.
- `connect_external_agent(number_id, url, mode="AUDIO", firewall_id=, redact_after_call=, auth_secret_name=)`.
- `list_numbers()`, `search_numbers(...)`, `purchase_number(phone_number, routing=)`, `set_routing(number_id, routing)`.
- `agent_routing(agent_id)` and `external_agent_routing(url, mode)` build routing.
- `firewall_id=` names the external agent that answers the number: its firewall config then checks the caller's voice and
  caller ID, and in `TEXT` mode whether they press the agent. Pass the `callId` of the `start` message, and `voice=True`,
  with every step you check with [`autessa-firewall`](https://github.com/Autessa-Inc/autessa-python/tree/main/packages/autessa-firewall)
  (`call_id=msg["callId"]`).
- `redact_after_call=True` redacts the recording after the call.
- `AsyncPhone`: the same, as coroutines.

## License

Apache License 2.0.
