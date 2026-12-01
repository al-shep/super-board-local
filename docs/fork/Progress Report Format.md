# Progress Report Format

*The two records the builder keeps: the `PROGRESS.md` ledger in the repo, and the report Alec uploads to the Pulsar project. Written November 26, 2026. Keep both formats fixed so reports can be compared. Companion to "Agent Working Rules".*

## The ledger: `PROGRESS.md`

One file at the repo root. It is the only memory that carries between sessions, so update it before stopping.

```markdown
# Fork Progress

Last updated: <date> by <session>
Upstream base: <version> (<commit>)
Active milestone: <number and name>

## Waiting on a human
- <what>, <which pull request or question>, since <date>

## Milestones
| # | Name | Status | Pull requests | Report |
| --- | --- | --- | --- | --- |
| 0 | Baseline | done / active / blocked / not started | #.. | reports/.. |

## This session's plan
- <what will be finished and how it will be proved>

## Pinned versions
| Tool | Version | Checked how |
| --- | --- | --- |

## To verify
- <claim not yet tested>, <which milestone will test it>

## Later
- <ideas outside the active milestone>

## Log
- <date>: <one line per session: what changed>
```

Rules:

- "Waiting on a human" is read first in every session. Work never goes around an entry in it.
- Keep the log to one line per session. Roll entries older than the last three milestones into one summary line each.
- Never put a token, address or personal detail in the ledger.

## The report

Write one when a milestone finishes, when a human gate is reached, or when Alec asks. Save it as `reports/<date>-<milestone>.md`. Keep it under two pages.

```markdown
# Fork Report: Milestone <number> <name>

Date: <date>
Status: done / waiting on a human / blocked
Upstream base: <version> (<commit>)

## Bottom line
<Two or three sentences: what works now that did not before, and what is needed from the founders.>

## Finish line
<The finish line from the Build Plan, word for word.>
Met: yes / no / partly, because <reason>

## Proof
| Check | Command | Result |
| --- | --- | --- |
| Offline suite | bash tests/run-safety.sh | <final line> |

Suites passing before: <n>. After: <n>.

## What changed
- <pull request number>: <one line>

## Needs a founder
- <decision or action>, <who>, <what it blocks>

## Surprises and risks
- <anything that contradicts the docs, with which doc>

## To verify
- <claims not tested, and when they will be>

## Usage
<Sessions and rough usage for this milestone, if known. Label estimates.>

## Next
<The next milestone and its first step.>
```

Rules:

- Lead with the bottom line. A founder may read only that part.
- "Surprises and risks" must name the doc that turned out wrong, so it can be fixed.
- Paste real output in Proof. If a check was not run, write "not run" and why.
- No secrets, tokens or lab addresses.

## Sending a report to the Pulsar project

Alec uploads the report file to the Pulsar project chat. The Pulsar project then:

- checks it against Pulsar's own docs and rules,
- says which Pulsar docs would need updating, and
- answers any "Needs a founder" item that is a Pulsar decision.

Decisions made there come back as a short note Alec pastes into the fork project. If a decision changes a fork doc, the doc is updated before work continues.
