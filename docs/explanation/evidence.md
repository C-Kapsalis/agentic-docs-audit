# What the evidence can and can't tell you

An audit is only as useful as the trust people can put in it. A list of problems an agent "found" invites two bad reactions: accepting everything, or dismissing everything. The audit method avoids both by making every claim carry its evidence, so a reader can check any one of them.

## Every stop has a state, a reason and a label

When the agent follows a reader's job through the pages, each stop on the way gets a state: `Works`, `Interrupted`, `Missing`, `Wrong version`, `Unknown`, `Not applicable`, or `Unchecked`. Each state comes with a one-line reason, and with a label for how the agent knows:

- **`ran`**: the agent ran the page's commands in the sandbox, and the run record shows what happened.
- **`read`**: the agent read the page and the source it describes, and predicts what a reader would meet.
- **`unchecked`**: nobody has looked yet.

`audit.py validate` enforces the pairing. A `Missing` stop needs the search terms that turned up nothing. A `Works` resting on `read` raises a warning, and the method asks for it to be called a prediction wherever it's reported, because pages that read well often fail when run.

## Quotes come from the source, at a commit

A finding quotes the page's source file exactly, with the branch and line numbers. The rendered page isn't used for quotes: it drops link markup, so a quote taken from it won't match the file a fix has to change. Anyone can open the file at that commit and see the same words.

## A model in a VM isn't a newcomer

The method was written for people who run docs pages as a newcomer would. An agent runs them differently. It reads faster, knows many tools already, and can't be confused the way a person is. It also gives up in different places: it might stop at an interactive prompt a person would answer without thinking.

So the results describe what a capable reader, with no access to the team, meets when following the pages exactly. They're good evidence that a step is missing, a command fails, or two pages contradict each other. They're weak evidence about whether a page is clear to a person. Every run record says it was run by a model in a VM, and the audit's stated limits say so too.

## The readers are sketched

The reader cards start from the run prompt you wrote, marked `sketched`. Nobody interviewed those readers. The agent tests the docs against the jobs you think they bring. If you have interviews, support tickets or analytics, they belong in the gate 1 review, before anyone acts on the paths.

## The numbers come from the data

Every count in a packet or report comes from `audit.py count`, run against `audit.json`. If the agent's prose and the script disagree, the script is right, and you can run it yourself.
