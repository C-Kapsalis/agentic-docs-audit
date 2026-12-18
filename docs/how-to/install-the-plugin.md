# Install the plugin

The repository is also a Claude plugin. Installing it gives Claude the `docs-audit-to-roadmap` skill, so you can run the audit method in a conversation, one phase at a time, and approve each gate yourself. You don't need OpenCode, OpenRouter or the sandbox for this.

## Add the plugin

In Claude Code, add the repository as a marketplace, then install the plugin from it:

```text
/plugin marketplace add C-Kapsalis/agentic-docs-audit
/plugin install agentic-docs-audit@agentic-docs-audit
```

Start a new session. The skill is listed as `agentic-docs-audit:docs-audit-to-roadmap`.

## Start an audit

Open the folder where the audit's files should live, and ask for the audit in your own words, for example "audit these docs" with the path or URL of the docs repository. Claude reads the skill, creates `audit.json`, and starts phase 1.

To check any step yourself, run the skill's scripts on that file:

```bash
python3 <plugin folder>/skills/docs-audit-to-roadmap/scripts/audit.py status --file audit.json
```

## Use the plugin and the kit together

The kit's unattended run stops before every decision and writes a packet for each gate. To take those decisions, open the audit's folder under `audits/` in Claude with the plugin installed, and continue from the same `audit.json`. The skill's `status` command names the phase that is open.

The skill reads pages more closely if the `second-read-editor` skill is installed too. It works without it.
