# autessa-connectors

Part of the official [Autessa Python SDK](https://github.com/Autessa-Inc/autessa-python) for the Autessa enterprise AI agent platform. Needs a poweruser key or an Autessa app's credential: see [which key each package needs](https://github.com/Autessa-Inc/autessa-python#keys).

Connect Autessa to any service that has an API, and call it with the sign-in handled for you. Autessa keeps the credential, renews it, and adds it to each request.

## Quickstart

1. **Install:**

   ```bash
   pip install autessa-connectors
   ```

2. **Set your key.** Make a poweruser key under **Developer → Poweruser keys**. It acts as you. An Autessa app's credential works too if the app may use connectors; developer keys and API keys from Settings don't.

   ```bash
   export AUTESSA_API_KEY="pwrusr:<keyId>:<secret>"
   ```

   On Windows (PowerShell):

   ```powershell
   $env:AUTESSA_API_KEY = "pwrusr:<keyId>:<secret>"
   ```

3. **Connect a service and call it:**

   ```python
   from autessa.connectors import Connectors

   connectors = Connectors()
   setup = connectors.setups.create(
       name="NinjaOne",
       method="CLIENT_CREDENTIALS",
       api_base_url="https://app.ninjarmm.com",
       token_url="https://app.ninjarmm.com/ws/oauth/token",
       scopes="monitoring",
       client_id="your-client-id",
       secret="your-client-secret",
   )
   connection = connectors.connect(setup.provider_id).connection

   res = connectors.request(connection.connector_id, "/v2/devices", query={"pageSize": 50})
   for device in res.data():
       print(device["systemName"])
   ```

   Output:

   ```
   FRONT-DESK
   ```

Create the setup and connect once. After that, find the connection with `connectors.list()`.

## Setups and connections

- **A setup** says how to connect to one service. **A connection** is made with a setup, and is what you call the service through.
- **Both are private to you** until you share them with people, teams, company roles or the whole company. `READ` uses it, `WRITE` also changes it, `ADMIN` also shares it.
- **Sharing a setup** lets people connect with it. Nobody sees the saved secret or key, not even you.
- **Sharing a connection** lets people call the service as that connection, with everything its credential can do. Share it only with people who should have that access.
- **They are the same everywhere.** What you make here also shows under **Connectors → Custom API** in Autessa, in the CLI, and to scripts as `connector.request`.

## Five ways to connect

| `method` | Use it when |
|---|---|
| `SIGN_IN` | Each person signs in to the service (OAuth) |
| `CLIENT_CREDENTIALS` | The service gives you a client ID and secret, and nobody signs in |
| `SIGNED_KEY` | The service trusts a private key, such as a Google service account |
| `API_KEY` | The service gives you a fixed key or token |
| `BASIC` | The service takes a username and password |

With `SIGN_IN`, connecting gives you an address to open in a browser. Register the redirect address with the service first: `connectors.setups.redirect_url()`.

## Each person's own key

Set `own_credentials=True` on an `API_KEY`, `BASIC` or `CLIENT_CREDENTIALS` setup and it holds no key of its own. Share it, and each person gives theirs when they connect:

```python
connectors.connect(setup.provider_id, secret=my_key)
```

## Files

```python
connectors.request(connector_id, "/files", method="POST", form=[
    {"name": "file", "file_name": "report.pdf", "content_type": "application/pdf", "content": pdf_bytes},
])
data = connectors.request(connector_id, "/files/42", binary=True).content
```

Files can be up to 25 MB.

## Custom logic

For a service that signs in or takes requests in its own way, give the setup a `script`: JavaScript with any of these functions.

| Function | What it does |
|---|---|
| `signInUrl(ctx)` | Returns the address people sign in at, or `{ url, values }` to carry values through the sign-in |
| `getToken(ctx)` | Gets or renews the token from anything the service sent back (`ctx.callback`), and returns `{ accessToken, refreshToken, expiresIn, baseUrl, values }` |
| `prepareRequest(ctx)` | Changes each request before it is sent, and returns it |

```python
connectors.setups.create(
    name="Acme", method="API_KEY", api_base_url="https://api.acme.example", secret=acme_key,
    script="""function prepareRequest(ctx) {
      ctx.request.headers['X-Tenant'] = 'main';
      return ctx.request;
    }""",
)
```

The script can use the `api`, `cryptoUtils`, `mathUtils` and `waitUtils` helpers. It runs once when you save, so a mistake shows up right away.

## Methods

`AsyncConnectors` has the same methods as coroutines.

| Method | What it does |
|---|---|
| `connectors.list()`, `get(connector_id)` | The connections you can use |
| `connectors.connect(provider_id, *, name=, client_id=, secret=)` | Connects with a setup. Gives `authorization_url` for `SIGN_IN`, `connection` for the rest |
| `connectors.reconnect(connector_id, *, client_id=, secret=)` | Connects again, keeping the ID and sharing |
| `connectors.request(connector_id, path, *, method=, query=, headers=, json=, file=, form=, binary=, timeout_seconds=)` | Calls the service |
| `connectors.update(connector_id, *, name=, is_active=)`, `delete(connector_id)` | Renames, turns on or off, or deletes a connection |
| `connectors.share(connector_id, changes, *, replace=)` | Shares a connection |
| `connectors.setups.list()`, `get`, `create`, `update`, `delete`, `redirect_url()` | The setups |
| `connectors.setups.share(provider_id, changes, *, replace=)` | Shares a setup |

```python
connectors.setups.share(setup.provider_id, [{"type": "TEAM", "id": team_id, "level": "READ"}])
connectors.share(connection.connector_id, [{"type": "COMPANY", "level": "READ"}])
```

## Good to know

- `request` returns the service's own answer, so check `res.ok`. It raises an `AutessaError` only when the service couldn't be reached or you can't use the connection.
- `request`, `connect` and saving a setup are never retried for you, so nothing reaches the service twice because of the SDK. The one exception is a 401, when Autessa renews the credential and tries again.
- `setups.update` needs every setting. One you leave out is cleared, except `secret`, `private_key` and `client_certificate`.
- For a service that asks for a certificate (mutual TLS), set `client_certificate` to PEM text with the certificate and its private key.
- When `connection.needs_reconnect` is true, its owner connects it again with `reconnect`.

## License

Apache-2.0.
