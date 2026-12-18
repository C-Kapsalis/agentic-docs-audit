# Allow the agent to fetch from a site

The agent may fetch web pages only from the hosts listed in its audit's `opencode.jsonc`. Every other address is denied, search engines included. When a page the agent needs is on a host that isn't listed, it records the fetch as a limit and carries on.

`github.com` and `raw.githubusercontent.com` are always allowed, so the agent can read repositories.

## When you create the audit

Pass each host with `--allow-domain`:

```bash
python3 new-audit.py lantern --product "Lantern" \
    --allow-domain docs.example.org --allow-domain "*.readthedocs.io"
```

Give host names only, without `https://` or a path. A leading `*.` allows every subdomain; quote it so your shell doesn't expand it.

## In an existing audit

Open `audits/<name>/opencode.jsonc` and find the `webfetch` rules. Add a line after the deny rule, in the same form as the others:

```javascript
    { "action": "webfetch", "resource": "*", "effect": "deny" },
    { "action": "webfetch", "resource": "https://github.com/*", "effect": "allow" },
    { "action": "webfetch", "resource": "https://docs.example.org/*", "effect": "allow" },
```

The order matters: the last rule that matches wins, so allow rules must come after the deny rule.

The change applies from the next session. You don't need to stop the supervisor.

## In an example

Each example in `examples/` lists its hosts in `domains.txt`, one per line. `new-audit.py --example` reads that file.

## Related

- {doc}`../reference/permissions`
