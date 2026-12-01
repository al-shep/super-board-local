# Test Plan

*How the super-board fork is tested and what counts as proof. Written November 26, 2026. Facts about upstream's tests come from its `tests/run-safety.sh`, `RELEASING.md` and `evals/README.md` at v3.3.0. Companion to "Build Plan" and "Agent Working Rules".*

## Five tiers

| Tier | What | Needs | Runs when |
| --- | --- | --- | --- |
| 1 | Offline suite | Nothing but the repo | Every pull request |
| 2 | Live Gitea suite | A throwaway Gitea on the same machine | Milestones 3, 4, 5, 7 |
| 3 | Fake agent host | A fake OpenCode program | Milestones 6, 7 |
| 4 | Lab end-to-end | Pulsar's lab server | Milestones 8, 9 |
| 5 | Paid evaluations | A model and a budget | Only when a founder approves |

## Tier 1: the offline suite

- Upstream's gate is `bash tests/run-safety.sh`. It finds every `tests/test-*.sh` and `tests/test_*.py`, runs them all, and fails if any fails.
- It needs bash, python3, git, jq, node, curl and tar.
- A new file with a matching name joins the gate automatically. So anything placed in `tests/` must be offline and deterministic.
- Upstream tests fake the code host by putting a fake `gh` first on `PATH`, and fake the agent with `tests/fixtures/fake_codex.py`. New offline tests use the same two tricks.
- The Gitea layer's offline tests run against recorded answers: real responses captured from the throwaway Gitea, with invented names, saved as fixtures.

**Rule:** the count of passing upstream suites never goes down. Report the count before and after every pull request.

## Tier 2: the live Gitea suite

- Lives outside `tests/`, in `tests-live/`, with its own runner, so it never joins the offline gate.
- Starts a throwaway Gitea from the official release binary: one pinned version, checksum checked, SQLite database, a temporary folder, a local port, no outside network. It is deleted at the end.
- A seeding script creates an admin, a robot account, a human-like account, a repo, the status labels, issues and a pull request.
- Gitea's release downloads were reachable from a cloud build session when this was written. If a session cannot download it, say so in the report and run this tier on the recorded fixtures only.
- Pin to Gitea 1.27.3 first. When a release with the board API ships, add it as a second pinned version and test both board modes.

**Covers:** every read and write in the inventory, the exclusive-label behaviour, draft pull requests, the pinned merge and its mismatch case, branch-protection refusal, and the approval flow with a robot and a human-like account.

## Tier 3: the fake agent host

- A small program that stands in for OpenCode: it accepts the same command line the backend builds and returns a chosen lane result, a malformed result, or a failure.
- Mirrors upstream's Codex tests: `test-codex-lane.sh`, `test-codex-wave-contract.sh` and `test_codex_lane_schema.py` each get an OpenCode twin.
- Milestone 7 combines tiers 2 and 3: fake lanes on a real throwaway Gitea, driving a three-card board to Done.

## Tier 4: lab end-to-end

- Real Gitea, real OpenCode, a real model through the LiteLLM gateway, inside Pulsar's agent VM and container.
- The builder cannot reach the lab. It writes numbered steps, each with the command, the expected result, and what to paste back.
- Use a throwaway repo with invented content. Never a Pulsar product repo for the first run.
- Record for each card: the model alias, time taken, cost if the gateway reports it, bounces, and every human step.

## Tier 5: paid evaluations

- Upstream's `evals/` run real agents with `claude plugin eval` and cost money (its README estimates roughly $3 for three cases at three runs each).
- They are not part of any gate here. Ask before running one, with an estimated cost.

## The parity table

Milestone 5 produces a table with one row per merge-gate outcome and approval rule, and a passing test name in each of two columns, GitHub and Gitea. It is the main evidence that the Gitea gates mean the same thing. Start from upstream's merge-gate and approval tests (`tests/test-merge-gate.sh`, `tests/test_approval.py`) and the gate's own exit codes.

A row with an empty Gitea cell means the milestone is not done.

## What counts as proof in a report

- The exact command and its real final lines of output.
- Counts: suites passed, tests added, fixtures added.
- For live runs: the Gitea version, and the final state read back from Gitea, not assumed.
- For anything skipped: "not run", and why.

Screenshots and summaries without command output do not count.
