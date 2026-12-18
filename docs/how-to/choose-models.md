# Choose the models

The supervisor runs every session on a free OpenRouter model. It starts with the primary model and moves to the next one in its list when a model fails three sessions in a row. It never uses a model that would be billed.

## Let the supervisor pick fallbacks

On its first run in an audit folder, if there's no `models.txt` there, the supervisor reads OpenRouter's public model catalog. It keeps free models that support tool calls and offer at least a 128K-token context window, sorts them by window size, takes the six largest, and writes the list to `models.txt` with the primary model first.

That's usually enough. Look at the list in `logs/supervisor.log` after the first session.

## Change the primary model

Set `PRIMARY_MODEL` to an OpenRouter model ID before you create the audit, so the OpenCode config uses it too:

```bash
export PRIMARY_MODEL=<provider>/<model>:free
python3 new-audit.py lantern --product "Lantern"
```

If the audit already has a `models.txt`, put the model on its first line instead.

## Choose the fallbacks yourself

Edit `models.txt` in the audit folder: one model ID per line, in the order to try them. Lines that start with `#` are ignored.

```text
# Free models tried in this order.
<provider>/<model-a>:free
<provider>/<model-b>:free
```

Every ID must end in `:free`. If one doesn't, the supervisor stops before the first session, naming the IDs that would be billed.

The new list applies the next time you start the supervisor.

## Daily limits

OpenRouter limits how many free-model requests an account can make each day, and the limit depends on the account. See OpenRouter's documentation for the current numbers. When a session fails with a daily-limit error, the supervisor sleeps until five minutes past midnight UTC and then carries on, so a long run spans days on its own.

## Related

- {doc}`../reference/supervisor`
