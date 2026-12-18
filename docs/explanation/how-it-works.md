# How a long run works

An audit of a documentation set takes hundreds of steps: cloning repositories, reading every page, running tutorials, recording each place a reader stops. A single agent session can't hold all of that. Its context fills up, responses slow down, a free model hits a limit, or the session simply crashes. The kit doesn't try to keep one session alive. It runs many short ones and makes each of them easy to replace.

## Short sessions

Every session does the same thing: read the run prompt, read `PROGRESS.md`, do at most 12 units of work, save, and print a status line. A unit is small and well defined, such as one page read and recorded, one step of a sandbox run, or one phase step from the audit method. After each unit the agent updates `audit.json`, validates it, and appends a line to `PROGRESS.md`.

Twelve units keep a session well inside a model's context window, so it rarely needs compacting, and compaction is where agents tend to lose track of what they were doing. A crash costs at most the unit in progress.

## The disk is the memory

No session remembers the one before. Everything that has to survive lives in files: `audit.json` holds what the audit has established, `PROGRESS.md` holds where the work is and what comes next, and the run records hold what happened in the sandbox. A new session, even on a different model, reads those files and carries on.

That's also why the agent is told not to re-read what it has already recorded. The point of recording it was so nobody has to read it again.

## The supervisor

`kit/supervise.py` doesn't understand the audit. It runs sessions and watches two signals: the status line at the end of each session's output, and whether `PROGRESS.md` changed. A session that says it's done and saved progress is a success. Anything else is a failure, and three failures in a row move the run to the next free model.

The supervisor also handles the waiting that makes unattended runs on free models practical. It backs off on rate limits, sleeps through a daily limit until midnight UTC, and cycles through the model list. The agent never has to reason about any of it.

## The method sets the order

The agent doesn't decide what to do next from scratch. The audit method in `skills/docs-audit-to-roadmap` divides an audit into phases with gates between them, and its `audit.py status` command names the open phase and what it still needs. Each session starts by asking it, then reads only that phase's reference file. The order of work comes from the method, and the agent's job is to do the next unit well.

## Where it stops

The method's later phases need direction from people: which readers matter, what to build first, who owns what. An unattended run can prepare those decisions but can't make them. So the run goes as far as the method allows without a person, which is the end of phase 2 and the questions for phase 3, writes a packet for each gate, and stops. {doc}`evidence` explains what the results can and can't tell you.
