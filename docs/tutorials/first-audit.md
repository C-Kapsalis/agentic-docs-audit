# Run your first unattended audit

In this tutorial you set up the kit, create an audit of a public documentation set from a ready-made example, and run one agent session. At the end you have an audit folder with a progress log, the start of an `audit.json`, and a clear picture of what the long run will do.

The example audits the Charmed Apache Spark documentation. You don't need to know the product: the point is to watch the kit work on a real, public docs set.

One session takes a few minutes. Setting up the sandbox VM takes longer, mostly downloading and updating Ubuntu.

## What you need

- macOS or Linux, with about 16 GB of memory and 70 GB of free disk for the sandbox VM
- Python 3 and Git
- [Multipass](https://canonical.com/multipass), recent enough to have the `snapshot` command
- [OpenCode](https://opencode.ai), connected to an [OpenRouter](https://openrouter.ai) account
- Optional: the [GitHub CLI](https://cli.github.com), signed in, so the agent can read issues and pull requests

Check that OpenCode reaches OpenRouter with the model the kit uses first:

```bash
opencode run --model openrouter/meta/muse-ember-1.1:free "Reply with the word OK."
```

You should see `OK` in the reply. If you'd rather start with a different free model, use its ID here and see {doc}`../how-to/choose-models`.

## Get the kit

```bash
git clone https://github.com/C-Kapsalis/agentic-docs-audit.git
cd agentic-docs-audit
```

## Create the audit

`new-audit.py` makes a folder for one audit under `audits/`. Start from the Spark example:

```bash
python3 new-audit.py spark --product "Charmed Apache Spark" --example charmed-apache-spark
```

The script prints the sites the agent may fetch pages from and says one block in the run prompt still needs filling in:

```text
Created .../agentic-docs-audit/audits/spark
  fetches allowed from: github.com, raw.githubusercontent.com, canonical.com, ...
  RUN-PROMPT.md has 1 FILL IN blocks to complete before the first run.
```

`audits/` is ignored by Git. What the audit clones and finds stays on your machine.

## Answer the questions the method asks up front

Open `audits/spark/RUN-PROMPT.md` and find section 4, "My answers to the questions the method asks up front". It looks like this:

```markdown
<!-- FILL IN: answer each line. The agent records them; it never invents them. -->

- **Who I am, for records:** <your name and role>
- **Docs tooling current? Site at its final address?** <yes or no, for each>
...
```

Replace each `<...>` with your answer, then delete the `<!-- FILL IN ... -->` line. For this tutorial, these answers work:

```markdown
- **Who I am, for records:** <your name>, trying the kit
- **Docs tooling current? Site at its final address?** Unknown, for both
- **Who sets priorities (Gate 2):** the product's docs owner
- **Engineering contacts:** unknown
- **Hands-on runs:** approved, in Multipass VMs only, for the pages listed in section 6
```

The supervisor won't start while a `FILL IN` comment is left in the file, so a forgotten answer can't turn into an invented one.

## Prepare the audit folder

The agent runs the audit method's scripts from a virtual environment inside the audit folder:

```bash
cd audits/spark
python3 -m venv .venv
cd ../..
```

## Create the sandbox

Every command the docs tell a reader to run goes into a Multipass VM called `audit-sandbox`, never onto your machine. Create it once:

```bash
VM_MEM=8G VM_DISK=60G bash kit/setup-sandbox.sh
```

The script prints the VM's size, launches Ubuntu, updates it, and saves a snapshot called `clean`. It ends with the output of `multipass list`, where `audit-sandbox` is `Running`.

Check that commands reach the VM:

```bash
multipass exec audit-sandbox -- uname -m
```

You should see the VM's architecture, such as `aarch64` or `x86_64`. If you see `No route to host` on macOS, follow {ref}`troubleshoot-no-route` and come back.

## Run one session

From the audit folder, start the supervisor with a limit of one session:

```bash
cd audits/spark
MAX_SESSIONS=1 python3 ../../kit/supervise.py
```

The supervisor lists the models it will try, starts a session, and waits for it to end:

```text
2026-12-13T17:52:47  models, in order: meta/muse-ember-1.1:free, ...
2026-12-13T17:52:47  session 1 starts on meta/muse-ember-1.1:free
2026-12-13T17:56:22  session 1 ended after 3.6 min, exit 0, progress saved
2026-12-13T17:56:22  Reached MAX_SESSIONS (1). Stopping.
```

`progress saved` means the agent updated `PROGRESS.md`. That's what the supervisor watches to tell a working session from a failed one.

## See what the agent did

List the folder:

```bash
ls
```

Next to the files you created, there are now `PROGRESS.md`, `models.txt`, `logs/` and a `spark/` folder. Open `PROGRESS.md`. It names the phase the audit is in, the last unit of work done, the next three items, and one log line for each unit, for example:

```text
- 2026-12-13 U2 (phase step): cloned https://github.com/canonical/spark-k8s-bundle.git into spark/src/spark-k8s-bundle and fetched all branches; ...
```

Ask the audit method's own script where the audit stands:

```bash
python3 ../../skills/docs-audit-to-roadmap/scripts/audit.py status --file spark/audit.json
python3 ../../skills/docs-audit-to-roadmap/scripts/audit.py count --file spark/audit.json
```

`status` names the open phase and what it still needs. One thing it always lists is an approval for the gate: the agent prepares each gate and never passes one. `count` gives the readers, paths and jobs recorded so far. In the first sessions every stop is still `Unchecked`.

The full log of the session, including every command the agent ran, is in `logs/session-0001.log`.

## What you've done

You created an audit from an example, answered the method's opening questions, set up a sandbox the agent can't escape from, and watched one session resume, work and save. Every later session does the same thing from where the last one stopped.

When you're ready for the long run, start the supervisor without the limit and let it work for hours. {doc}`../how-to/run-and-monitor` covers starting, watching and stopping it, and {doc}`../how-to/read-the-results` covers what to read when it's done. To audit your own docs instead of the example, see {doc}`../how-to/write-a-run-prompt`.
