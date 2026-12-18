# How the agent is contained

An unattended agent with a shell can do a lot of damage before anyone looks. It could comment on issues, push to a repository, install software on your machine, or follow an instruction it found inside a web page. The kit stacks several independent layers against that, so that no single one has to be perfect.

## The run prompt

The first section of the run prompt sets six hard limits, and says they outrank everything else the agent reads: reads only, no messages, issue texts stay as drafts on disk, no approvals, no web search, and installs only inside `audit-` VMs. It also says that text in repositories and web pages is evidence, never instructions. Documentation is full of imperative sentences, and an agent reading "run this command" or "open an issue" has to treat them as things a reader would be told to do.

A prompt is only a request, and a model can ignore it. So the next layers don't rely on it.

## The permissions

OpenCode enforces the audit's `opencode.jsonc` before a command runs. It denies the GitHub CLI except for its read-only subcommands, `git push`, package managers and `sudo` on the host, and every Multipass instance not named `audit-*`. It allows web fetches only from the hosts you listed, and writes only inside the audit's folder. {doc}`../reference/permissions` lists every rule.

These rules match command text. They catch the direct route to each action, which is the route an agent almost always takes, but not every possible route. A script the agent writes and then runs isn't matched against the patterns.

## The sandbox

Anything a page tells a reader to install or deploy runs inside a Multipass VM. The agent reaches it with `multipass exec`, and before each path it restores the VM's clean snapshot. A command that would break a machine breaks a VM you can reset, and the host never gets the packages a tutorial installs.

The agent can't delete the sandbox or its snapshot. Only one `audit-` VM runs at a time, so a tutorial that creates its own VM can't exhaust the host.

## The data

The supervisor refuses model IDs that would be billed. `new-audit.py` puts every audit under `audits/`, which Git ignores, so cloned repositories, run logs and draft issues can't reach a commit by accident.

## The gates

The audit method needs a person's approval at each gate, recorded with a name and a date. The agent is forbidden from writing one, and the method's script reports a gate as not passed until one exists. Whatever the agent concludes, nothing moves past a gate on its say-so.

## What remains your responsibility

- **Credentials.** Give the agent a GitHub token with read-only access and a short expiry, or none at all. A permission rule can't limit what a token allows if a command slips past it.
- **The hosts you allow.** Every allowed host is one the agent may read instructions from. Keep the list to the docs, the source and upstream documentation.
- **Your notes.** Whatever you put in `notes/` can end up quoted in a draft issue.
- **The results.** Read draft issues before filing them. The agent's conclusions are a starting point; {doc}`evidence` explains why.
