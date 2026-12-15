# autessa-rag

Part of the official [Autessa Python SDK](https://github.com/Autessa-Inc/autessa-python) for the Autessa enterprise AI agent platform. Needs an Autessa API key: [get a free developer key](https://builder.autessa.com/get-api-key), or see [which key each package needs](https://github.com/Autessa-Inc/autessa-python#keys).

Search your Autessa tables and Drive files, to give your agent the right facts.

## Quickstart

1. **Install:**

   ```bash
   pip install autessa-rag
   ```

2. **Set your key.** A developer key from [Get a free API key](https://builder.autessa.com/get-api-key) works. It acts as you, so it reaches only the tables and Drives you can open ([which key for which package](https://github.com/Autessa-Inc/autessa-python/blob/main/README.md#keys)).

   ```bash
   export AUTESSA_API_KEY="<keyId>:<secret>"
   ```

   On Windows (PowerShell):

   ```powershell
   $env:AUTESSA_API_KEY = "<keyId>:<secret>"
   ```

3. **Search:**

   ```python
   from autessa.rag import Rag

   rag = Rag()
   result = rag.search("How do I reset my PIN?", drive="<drive id>", top_k=2)
   for hit in result.hits:
       print(round(hit.score, 2), hit.source)
       print("  ", hit.text)
   ```

   Output:

   ```
   0.87 /Help/Security/pin-reset.pdf
      To reset your PIN, open Settings, then Security, then Reset PIN.
   0.71 /Help/Security/locked-out.pdf
      If you are locked out after three wrong PINs, call support.
   ```

## One result shape for tables and Drive

Every hit has `id`, `score`, `text`, `source` and `metadata`.

```python
rag.search("late delivery refund", table="<table id>", column="answer", top_k=5)
rag.search("late delivery refund", drive="<drive id>", glob="*.pdf", mode="semantic")
```

For a table, `column` is the text column to search. `filters={"status": "published"}` keeps only
matching hits.

## Query rows

```python
from autessa.rag import where

for row in rag.query("<table id>", filter={"status": "open"},
                     where=[where("total", "GREATER_THAN", 100)], order_by=["-createdAt"]):
    print(row.id, row.values["orderId"])
```

Rows come back with plain Python values. Pages are fetched as you loop.
`get_row`, `insert_row`, `update_row` and `index_record` work on single rows.

## Drive

`rag.drive.ls`, `find`, `stat`, `grep`, `read` (`pages="1-3"` or `lines="10-40"`), `search` and
`download_url`.

## Notes

- These endpoints answer 401 when a key may not use a table. The error's `hint` says which key works.
- `AsyncRag` has the same methods, as coroutines.

## License

Apache License 2.0.
