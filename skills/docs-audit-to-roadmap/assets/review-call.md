# Review call for the docs outline: 30 minutes

**Send beforehand:** the sheet link, and one line: "Please read the rows marked Must-have. Everything else can wait for the call."

**Bring:** the sheet open on the target tab, the questions tab, and the deck closed.

| Min | What | Leave with |
|---|---|---|
| 0 to 3 | Frame the direction, in the words of whoever gave it | Nobody is surprised by the scope |
| 3 to 8 | Walk the target tab in sidebar order. Open the deck only if someone asks why a row is there | They know what every row means |
| 8 to 18 | The questions the must-haves wait for, one by one, from the questions tab | An answer, or a name and a date, for each |
| 18 to 25 | Confirm or change the must-haves. Fill Owner and Target live | Every must-have has an owner |
| 25 to 30 | Mechanics: who reviews docs changes, which branch gets what | A rule everyone heard |

**Afterwards, the same day:**

1. Copy answers, owners, targets and statuses from the sheet into `audit.json`.
2. `python3 scripts/audit.py validate` and `gate 5`.
3. Post three lines to the team: what was agreed, who owns what, what is still open.
